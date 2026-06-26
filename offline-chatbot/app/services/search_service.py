"""联网搜索服务 — 支持自定义接口 + 代理"""

from __future__ import annotations

import json
import logging
import re

import httpx
from bs4 import BeautifulSoup

from app.config import settings

logger = logging.getLogger(__name__)


class SearchService:
    """搜索 + 网页正文提取，支持代理和自定义 SearXNG"""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout

    def _client(self) -> httpx.AsyncClient:
        kwargs = {
            "timeout": self.timeout,
            "headers": {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            "follow_redirects": True,
        }
        if settings.search_proxy:
            kwargs["proxy"] = settings.search_proxy
        return httpx.AsyncClient(**kwargs)

    async def search_and_fetch(self, query: str, max_results: int = 3) -> list[dict]:
        """搜索并抓取网页正文"""
        # 1. 自定义 SearXNG 接口优先
        if settings.search_api_url:
            results = await self._search_searxng(query, max_results)
        else:
            # 2. DDG Lite / HTML 备用
            results = await self._search_lite(query, max_results)
            if not results:
                results = await self._search_html(query, max_results)

        fetched = []
        async with self._client() as client:
            for r in results:
                try:
                    content = await self._fetch_page(client, r["url"])
                    if content:
                        fetched.append({
                            "title": r["title"],
                            "url": r["url"],
                            "snippet": r.get("snippet", ""),
                            "content": content[:3000],
                        })
                except Exception:
                    pass
        return fetched

    async def _search_searxng(self, query: str, max_results: int) -> list[dict]:
        """通过自定义 SearXNG/hayai 接口搜索"""
        try:
            url = settings.search_api_url
            if "?" in url:
                sep = "&"
            elif url.endswith("/"):
                sep = "search?format=json&q="
            else:
                sep = "?format=json&q="
            full_url = f"{url}{sep}{query}"
            async with self._client() as client:
                resp = await client.get(full_url)
                resp.raise_for_status()
                data = resp.json()
                results = []
                for r in data.get("results", [])[:max_results]:
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "snippet": r.get("content", "")[:300],
                    })
                return results
        except Exception as e:
            logger.warning("SearXNG 搜索失败: %s", e)
            return []

    async def _search_lite(self, query: str, max_results: int) -> list[dict]:
        """DuckDuckGo Lite（轻量版，更不容易被墙）"""
        url = "https://lite.duckduckgo.com/lite/"
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                follow_redirects=True,
            ) as client:
                resp = await client.post(url, data={"q": query})
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                results = []
                for row in soup.select("table tr")[1:]:  # 跳过表头
                    links = row.select("a")
                    if not links:
                        continue
                    title_el = links[0]
                    snippet_el = row.select_one(".result-snippet")
                    url_el = row.select_one(".result-link")
                    if title_el:
                        results.append({
                            "title": title_el.get_text(strip=True),
                            "url": title_el.get("href", ""),
                            "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                        })
                    if len(results) >= max_results:
                        break
                return results
        except Exception as e:
            logger.warning("Lite 搜索失败: %s", e)
            return []

    async def _search_html(self, query: str, max_results: int) -> list[dict]:
        """DuckDuckGo HTML 搜索（备用）"""
        url = "https://html.duckduckgo.com/html/"
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                follow_redirects=True,
            ) as client:
                resp = await client.post(url, data={"q": query})
                resp.raise_for_status()
                soup = BeautifulSoup(resp.text, "html.parser")
                results = []
                for item in soup.select(".result")[:max_results]:
                    title_el = item.select_one(".result__title a")
                    snippet_el = item.select_one(".result__snippet")
                    if title_el:
                        href = title_el.get("href", "")
                        results.append({
                            "title": title_el.get_text(strip=True),
                            "url": href,
                            "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                        })
                return results
        except Exception as e:
            logger.warning("HTML 搜索失败: %s", e)
            return []

    async def _fetch_page(self, client: httpx.AsyncClient, url: str) -> str:
        """抓取网页正文"""
        if not url or not url.startswith("http"):
            return ""
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()
            body = soup.find("body")
            if not body:
                return ""
            text = body.get_text(separator=" ", strip=True)
            text = re.sub(r"\s+", " ", text)
            return text[:3000]
        except Exception:
            return ""

    def build_context(self, results: list[dict]) -> str:
        """拼接搜索结果到 prompt"""
        if not results:
            return ""
        parts = ["\n【你已联网，以下是实时搜索结果，请基于这些信息回答用户问题】\n"]
        for i, r in enumerate(results, 1):
            parts.append(f"{i}. {r['title']}\n   {r['snippet']}\n   来源: {r['url']}")
            if r.get("content"):
                parts.append(f"   正文摘要: {r['content'][:500]}")
        return "\n".join(parts)


search_service = SearchService()
