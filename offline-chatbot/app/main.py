"""离线聊天机器人 — FastAPI + Gradio 入口"""

from __future__ import annotations

import logging
import threading
from contextlib import asynccontextmanager

import gradio as gr
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import get_session_factory
from app.api.router import api_router
from app.config import settings
from app.database.repository import RoleRepository
from app.middleware.rate_limit import RateLimitMiddleware
from app.services.role_service import RoleService
from app.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)


# ── 启动/关闭生命周期 ──────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭事件"""
    setup_logging()
    logger.info("=" * 50)
    logger.info("离线聊天机器人 启动中...")
    logger.info("Ollama: %s", settings.ollama_base_url)
    logger.info("默认模型: %s", settings.ollama_default_model)
    logger.info("数据库: %s", settings.database_url)

    # 种子角色
    db = get_session_factory()()
    try:
        role_repo = RoleRepository(db)
        role_service = RoleService(role_repo)
        created = role_service.seed_defaults()
        if created:
            names = [r.name for r in created]
            logger.info("已创建预设角色: %s", ", ".join(names))
        else:
            logger.info("预设角色已存在，跳过种子")
    except Exception as e:
        logger.warning("角色种子失败: %s", e)
    finally:
        db.close()

    # 检查 Ollama
    try:
        import httpx
        resp = httpx.get(f"{settings.ollama_base_url}/api/tags", timeout=5)
        if resp.status_code == 200:
            models = resp.json().get("models", [])
            model_names = [m["name"] for m in models]
            logger.info("Ollama 已连接 | 可用模型: %s", ", ".join(model_names[:5]))
    except Exception:
        logger.warning("Ollama 未连接 (%s)，请确认 Ollama 已启动",
                       settings.ollama_base_url)

    # 在后台线程启动 Gradio（独立端口 7861）
    _start_gradio_thread()

    logger.info("FastAPI API → http://%s:%s", settings.host, settings.port)
    logger.info("API 文档   → http://localhost:%s/docs", settings.port)
    logger.info("Gradio 聊天 → http://localhost:7861")
    logger.info("=" * 50)

    yield

    # === 关闭 ===
    logger.info("离线聊天机器人 已关闭")


def _start_gradio_thread():
    """在 daemon 线程中启动 Gradio，避免阻塞 FastAPI"""
    from app.ui.gradio_app import build_gradio_ui

    def _run():
        from app.ui.themes import get_theme_css, get_theme_head

        demo = build_gradio_ui()
        demo.launch(
            server_name="0.0.0.0",
            server_port=7861,
            share=False,
            show_error=True,
            quiet=True,
            # JS: 坠落星空
            head=r"""<script>
// 浩瀚银河星空 — 星云光晕 + 漫天繁星 + 明亮恒星
try {(function(){
    var c = document.createElement('canvas');
    c.id = 'starfield-canvas';
    c.style.cssText = 'position:fixed;top:0;left:0;z-index:0;pointer-events:none;';
    document.body.insertBefore(c, document.body.firstChild);
    var ctx = c.getContext('2d');
    var stars=[], nebulae=[], w, h, t=0;

    function rs(){ w=c.width=innerWidth; h=c.height=innerHeight; }
    addEventListener('resize',rs); rs();

    // 星云团
    for(var i=0;i<5;i++) nebulae.push({
        x: Math.random()*w, y: Math.random()*h*0.7,
        rx: 120+Math.random()*300, ry: 60+Math.random()*200,
        hue: [260,280,300,320,340][i],
        alpha: 0.04+Math.random()*0.06
    });

    // 满天繁星
    for(var i=0;i<200;i++) stars.push({
        x: Math.random()*w, y: Math.random()*h,
        r: Math.random()<0.08 ? 2.5+Math.random()*2.5 : 0.4+Math.random()*2,
        baseAlpha: Math.random()<0.08 ? 0.7+Math.random()*0.3 : 0.15+Math.random()*0.55,
        twinkle: Math.random()*6.28,
        twinkleSpeed: 0.003+Math.random()*0.03,
        driftX: (Math.random()-0.5)*0.15,
        driftY: (Math.random()-0.5)*0.15,
        hue: [200,210,220,240,260,280,300,320,340][Math.floor(Math.random()*9)],
        isBright: Math.random()<0.08
    });

    function draw(){
        t++;
        // 极低透明度覆盖制造拖尾
        ctx.fillStyle = 'rgba(8,12,34,0.12)';
        ctx.fillRect(0,0,w,h);

        // 星云光晕
        for(var i=0;i<nebulae.length;i++){
            var n = nebulae[i];
            var g = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, n.rx);
            g.addColorStop(0, 'hsla('+n.hue+',60%,50%,'+n.alpha+')');
            g.addColorStop(0.4, 'hsla('+n.hue+',50%,40%,'+(n.alpha*0.5)+')');
            g.addColorStop(1, 'transparent');
            ctx.fillStyle = g;
            ctx.fillRect(n.x-n.rx, n.y-n.ry, n.rx*2, n.ry*2);
        }

        // 繁星
        for(var i=0;i<stars.length;i++){
            var s = stars[i];
            s.x += s.driftX; s.y += s.driftY;
            if(s.x<0)s.x=w; if(s.x>w)s.x=0;
            if(s.y<0)s.y=h; if(s.y>h)s.y=0;
            s.twinkle += s.twinkleSpeed;
            var flicker = 0.5 + 0.5*Math.sin(s.twinkle);
            var alpha = s.baseAlpha * flicker;

            // 明亮恒星
            if(s.isBright && flicker>0.7){
                // 大光晕
                var hg = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, s.r*8);
                hg.addColorStop(0, 'hsla('+s.hue+',40%,85%,'+(alpha*0.3)+')');
                hg.addColorStop(0.5, 'hsla('+s.hue+',30%,70%,'+(alpha*0.1)+')');
                hg.addColorStop(1, 'transparent');
                ctx.fillStyle = hg;
                ctx.fillRect(s.x-s.r*8, s.y-s.r*8, s.r*16, s.r*16);
            }

            // 中等光晕
            if(s.r>1.5 && alpha>0.5){
                ctx.beginPath();
                ctx.arc(s.x, s.y, s.r*3, 0, 6.28);
                ctx.fillStyle = 'hsla('+s.hue+',30%,80%,'+(alpha*0.08)+')';
                ctx.fill();
            }

            // 星点
            ctx.beginPath();
            ctx.arc(s.x, s.y, s.r, 0, 6.28);
            ctx.fillStyle = 'hsla('+s.hue+',20%,90%,'+alpha+')';
            ctx.fill();
        }

        requestAnimationFrame(draw);
    }
    draw();
})();}catch(e){console.log('starfield skipped');}
</script>""",
            css=get_theme_css() + """
            footer { display: none !important; }
            .sidebar-col { min-width: 260px; max-width: 340px; }
            body { margin: 0; padding: 0; }
            """,
        )

    t = threading.Thread(target=_run, daemon=True, name="gradio-server")
    t.start()
    logger.info("Gradio 线程已启动（端口 7861）")


# ── 应用工厂 ───────────────────────────────────────────────────

def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    app = FastAPI(
        title="离线聊天机器人",
        description="基于本地大模型 (Ollama) 的智能对话系统 — 完全离线，数据不外流",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 限流 (30 req/min per IP)
    app.add_middleware(RateLimitMiddleware, max_requests=30, window_seconds=60)

    # 注册 API 路由
    app.include_router(api_router)

    return app


# ── 入口 ───────────────────────────────────────────────────────

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
    )
