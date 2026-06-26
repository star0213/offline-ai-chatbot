"""主题系统 — 银河星云背景 + 深色科技风"""

from __future__ import annotations

BASE_CSS = r"""
/* ================================================================
   深色科技主题
   ================================================================ */
:root {
    --bg-deep: #0a0e1f;
    --bg-surface: #0f1528;
    --bg-card: rgba(15, 20, 42, 0.55);
    --bg-glass: rgba(18, 25, 50, 0.35);
    --border-sub: rgba(100, 130, 200, 0.12);
    --border-glow: rgba(130, 160, 230, 0.2);
    --text-main: #d0d8f0;
    --text-sub: #8898c0;
    --accent: #6088d0;
    --accent2: #80a8f0;
    --btn-grad: linear-gradient(135deg, #4a60a0, #6080c8, #7098e0);
    --btn-hover-glow: 0 0 16px rgba(100, 140, 220, 0.4);
    --slider-grad: linear-gradient(90deg, #4a60a0, #6080c8, #7098e0);
    --user-msg-bg: rgba(65, 125, 225, 0.25);
    --ai-msg-bg: rgba(130, 165, 200, 0.16);
}

/* 银河星云背景 */
html {
    background: radial-gradient(ellipse at 30% 20%, rgba(80,60,160,0.35) 0%, transparent 55%),
                radial-gradient(ellipse at 70% 60%, rgba(140,80,180,0.3) 0%, transparent 50%),
                radial-gradient(ellipse at 50% 80%, rgba(60,80,180,0.35) 0%, transparent 55%),
                radial-gradient(ellipse at 20% 70%, rgba(160,100,200,0.2) 0%, transparent 45%),
                linear-gradient(180deg, #080c22 0%, #0d1330 30%, #111840 60%, #0c1030 100%) !important;
    margin: 0; padding: 0;
}

body {
    background: transparent !important;
    color: var(--text-main) !important;
    margin: 0; padding: 0;
    font-family: 'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif !important;
    overflow-x: hidden;
}

.gradio-container, [class*="gradio"], [class*="block"], [class*="row"], [class*="col"] {
    background: transparent !important;
}

#starfield-canvas {
    position: fixed !important;
    top: 0 !important; left: 0 !important;
    width: 100vw !important; height: 100vh !important;
    z-index: 0 !important;
    pointer-events: none !important;
    opacity: 0.55 !important;
}

/* ================================================================
   侧边栏 — 磨砂玻璃
   ================================================================ */
[class*="sidebar"], [class*="Sidebar"],
[class*="column"][class*="260"], [class*="min_width"],
[data-testid="column"] {
    background: var(--bg-glass) !important;
    backdrop-filter: blur(16px) saturate(130%) !important;
    -webkit-backdrop-filter: blur(16px) saturate(130%) !important;
    border: none !important;
    border-radius: 14px !important;
    padding: 12px !important;
    margin: 6px !important;
    box-shadow: 0 6px 24px rgba(0,0,0,0.16) !important;
}

/* ================================================================
   气泡对话框 — 单层无阴影，宽气泡 70%
   先粗暴清除 Gradio 默认所有消息相关边框/阴影
   ================================================================ */
[class*="message"],
[class*="Message"],
[class*="bubble"],
[class*="Bubble"],
[class*="chatbot"] [class*="msg"],
[class*="chatbot"] > div > div,
[data-testid="chatbot"] div {
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    background: transparent !important;
}

/* 用户气泡 — 单层圆角 */
[class*="message"][class*="user"],
[class*="user"][class*="message"],
[data-role="user"] {
    background: var(--user-msg-bg) !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    border-radius: 12px 12px 4px 12px !important;
    padding: 8px 16px !important;
    margin: 2px 0 !important;
    width: 70% !important;
    max-width: 70% !important;
    margin-left: auto !important;
    margin-right: 0 !important;
    font-size: 14px !important;
    line-height: 1.5 !important;
    color: #c0d4f8 !important;
    word-wrap: break-word !important;
    overflow-wrap: break-word !important;
    white-space: normal !important;
    text-align: left !important;
    display: block !important;
}

/* AI气泡 — 单层圆角 */
[class*="message"][class*="bot"],
[class*="message"][class*="assistant"],
[data-role="assistant"] {
    background: var(--ai-msg-bg) !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    border-radius: 12px 12px 12px 4px !important;
    padding: 8px 16px !important;
    margin: 2px 0 !important;
    width: 70% !important;
    max-width: 70% !important;
    margin-right: auto !important;
    margin-left: 0 !important;
    font-size: 14px !important;
    line-height: 1.5 !important;
    color: #d8e0f0 !important;
    word-wrap: break-word !important;
    overflow-wrap: break-word !important;
    white-space: normal !important;
    text-align: left !important;
    display: block !important;
}

/* 聊天区 */
[class*="chatbot"], [class*="Chatbot"], [data-testid="chatbot"] {
    background: transparent !important;
    max-height: calc(100vh - 200px) !important;
    overflow-y: auto !important;
}

/* ================================================================
   按钮
   ================================================================ */
button, [class*="button"], [class*="Button"], [class*="btn"],
.gr-button {
    border-radius: 8px !important;
    font-weight: 600 !important;
    border: none !important;
    cursor: pointer !important;
    transition: all 0.25s ease !important;
}
button { background: var(--btn-grad) !important; color: #fff !important; }
button:hover, [class*="button"]:hover {
    transform: translateY(-1px) !important;
    box-shadow: var(--btn-hover-glow) !important;
}

/* 滑块 */
input[type="range"] { accent-color: var(--accent) !important; height: 5px !important; }

/* 下拉框 + 输入框 */
select, [class*="dropdown"], [class*="Dropdown"] {
    border-radius: 8px !important;
    border: 1px solid var(--border-sub) !important;
    background: var(--bg-card) !important;
    color: var(--text-main) !important;
}
textarea, input[type="text"], [class*="textbox"], [class*="Textbox"], [class*="input"] {
    border-radius: 10px !important;
    border: 1px solid var(--border-sub) !important;
    background: var(--bg-card) !important;
    color: var(--text-main) !important;
    font-size: 14px !important;
}
textarea:focus, input:focus {
    border-color: var(--border-glow) !important;
    box-shadow: 0 0 8px rgba(100,140,220,0.1) !important;
    outline: none !important;
}

/* 对话列表 */
[class*="radio"] label, [class*="Radio"] label {
    border-radius: 6px !important;
    padding: 5px 10px !important;
    font-size: 13px !important;
}
[class*="radio"] label:hover, [class*="Radio"] label:hover {
    background: var(--bg-glass) !important;
    border-color: var(--border-glow) !important;
}

/* 标题 */
h1, h2, [class*="markdown"] h1 { font-size: 18px !important; }

/* 滚动条 */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-thumb { background: var(--accent); border-radius: 3px; }

* { transition: background-color 0.4s ease, color 0.4s ease; }
"""


def get_theme_css() -> str:
    return BASE_CSS


def get_theme_head() -> str:
    """空 — JS 由 main.py 的 launch(head=) 直接注入"""
    return ""


def get_all_assets() -> str:
    return '<style>\n' + BASE_CSS + '\n</style>\n'

LOADING_HTML = ''
