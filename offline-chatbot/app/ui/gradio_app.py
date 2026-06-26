"""Gradio Blocks 界面 — 银河星空背景 + 深色科技风"""

from __future__ import annotations

import logging

import gradio as gr

from app.ui.handlers import (
    load_roles, load_models, load_conversations,
    handle_send, handle_new_chat, handle_select_conversation,
    handle_delete_conversation,
)

logger = logging.getLogger(__name__)


def build_gradio_ui() -> gr.Blocks:
    """构建聊天界面"""

    with gr.Blocks(title="离线聊天机器人 — 本地大模型对话") as demo:

        # ── 状态变量 ──────────────────────────────────────────────
        current_conv_id = gr.State(None)
        current_role_id = gr.State(None)
        current_temp = gr.State(0.7)
        current_max_tokens = gr.State(1024)
        current_model = gr.State(None)

        # ── 标题栏 ────────────────────────────────────────────────
        gr.Markdown(
            """
            # 🤖 离线聊天机器人
            **基于本地大模型 · 完全离线运行 · 数据私密不外流**
            """
        )

        # ── 主体布局 ──────────────────────────────────────────────
        with gr.Row():
            # ====== 侧边栏 ======
            with gr.Column(scale=1, min_width=260, elem_classes="sidebar-col"):
                gr.Markdown("### ⚙️ 设置")

                role_dropdown = gr.Dropdown(
                    label="🎭 角色 / 人设",
                    choices=[], value=None, interactive=True,
                    info="切换角色改变 AI 回复风格",
                )
                model_dropdown = gr.Dropdown(
                    label="🧠 模型选择",
                    choices=[], value=None, interactive=True,
                    info="选择本地 Ollama 模型",
                )
                temperature_slider = gr.Slider(
                    label="🌡️ 温度", minimum=0.0, maximum=2.0,
                    value=0.7, step=0.1, interactive=True,
                    info="低=严谨，高=创意",
                )
                max_tokens_slider = gr.Slider(
                    label="📝 最大输出长度", minimum=64, maximum=8192,
                    value=1024, step=64, interactive=True,
                    info="单次回复最大 token 数",
                )

                gr.Markdown("---")
                gr.Markdown("### 💬 对话列表")

                new_chat_btn = gr.Button("➕ 新对话", variant="primary", size="sm")
                conv_radio = gr.Radio(
                    label="", choices=[], value=None, interactive=True,
                )
                delete_conv_btn = gr.Button("🗑️ 删除选中", variant="stop", size="sm")

                gr.Markdown("*💡 切换角色自动同步参数 · 修改即生效*")

            # ====== 主聊天区 ======
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(height=520)

                with gr.Row():
                    msg_input = gr.Textbox(
                        placeholder="输入消息... (Enter 发送，Shift+Enter 换行)",
                        scale=8, lines=1, max_lines=4,
                    )
                    with gr.Column(scale=1, min_width=80):
                        send_btn = gr.Button("发送", variant="primary", size="lg")
                        stop_btn = gr.Button("停止", variant="secondary", size="lg")

                clear_btn = gr.Button("🧹 清屏", variant="secondary", size="sm")

                # ── 上传文档 + 搜索历史 ──────────────────────────
                with gr.Row():
                    doc_upload = gr.File(
                        label="📁 上传文档", file_count="multiple",
                        file_types=[".txt", ".md", ".pdf", ".docx"],
                        scale=1,
                    )
                    conv_search = gr.Textbox(
                        label="🔍 搜索历史", placeholder="输入关键词搜索...",
                        lines=1, max_lines=1, scale=1,
                    )

        status_text = gr.Markdown("✅ **就绪** — 选择角色后开始对话")

        # ══════════════════════════════════════════════════════════
        #  事件绑定
        # ══════════════════════════════════════════════════════════

        def on_page_load():
            roles = load_roles()
            models = load_models()
            convs = load_conversations()
            default_role = roles[0][1] if roles else None
            default_model = models[0] if models else None
            return (
                gr.Dropdown(choices=roles, value=default_role),
                gr.Dropdown(choices=models, value=default_model),
                gr.Radio(choices=convs),
                default_role, default_model,
            )

        demo.load(
            fn=on_page_load,
            outputs=[role_dropdown, model_dropdown, conv_radio,
                     current_role_id, current_model],
        )

        def on_role_change(role_id):
            if not role_id: return role_id, gr.skip(), gr.skip()
            from app.api.deps import get_session_factory
            from app.database.repository import RoleRepository
            db = get_session_factory()()
            try:
                role = RoleRepository(db).get_by_id(role_id)
                if role: return role_id, role.temperature, role.max_tokens
            finally: db.close()
            return role_id, gr.skip(), gr.skip()

        role_dropdown.change(
            fn=on_role_change,
            inputs=[role_dropdown],
            outputs=[current_role_id, temperature_slider, max_tokens_slider],
        )

        temperature_slider.change(
            fn=lambda v: v, inputs=[temperature_slider], outputs=[current_temp])
        max_tokens_slider.change(
            fn=lambda v: v, inputs=[max_tokens_slider], outputs=[current_max_tokens])
        model_dropdown.change(
            fn=lambda v: v, inputs=[model_dropdown], outputs=[current_model])

        def on_send(message, history, conv_id, role_id, temp, max_tok, model):
            if not message or not message.strip():
                yield history, conv_id, gr.skip(), "⚠️ 请输入消息", message
                return
            if not history: history = []
            # 立即清空输入框
            first = True
            for new_history, new_conv_id in handle_send(
                message, history, conv_id, role_id,
                temperature=temp, max_tokens=max_tok, model=model,
            ):
                convs = load_conversations()
                status = "💬 生成中..."
                if new_history and new_history[-1]["role"] == "assistant":
                    c = new_history[-1].get("content", "")
                    if c.startswith("❌"): status = "⚠️ 出错"
                    elif len(c) > 0: status = "✅ 完成"
                yield new_history, new_conv_id, gr.Radio(choices=convs, value=new_conv_id), status, "" if first else gr.skip()
                first = False

        inputs = [msg_input, chatbot, current_conv_id, current_role_id,
                  current_temp, current_max_tokens, current_model]
        outputs = [chatbot, current_conv_id, conv_radio, status_text]

        msg_event = msg_input.submit(fn=on_send, inputs=inputs, outputs=outputs + [msg_input])
        send_event = send_btn.click(fn=on_send, inputs=inputs, outputs=outputs + [msg_input])

        new_chat_btn.click(
            fn=lambda: handle_new_chat(),
            outputs=[chatbot, current_conv_id, conv_radio],
        ).then(fn=lambda: (None, None), outputs=[current_role_id, msg_input])

        def on_select_conv(conv_id):
            if not conv_id: return [], None, gr.skip(), gr.skip(), gr.skip()
            history, new_conv_id, role_id = handle_select_conversation(conv_id)
            temp_val, tok_val = gr.skip(), gr.skip()
            if role_id:
                from app.api.deps import get_session_factory
                from app.database.repository import RoleRepository
                db = get_session_factory()()
                try:
                    role = RoleRepository(db).get_by_id(role_id)
                    if role: temp_val, tok_val = role.temperature, role.max_tokens
                finally: db.close()
            return history, new_conv_id, role_id or gr.skip(), temp_val, tok_val

        conv_radio.select(
            fn=on_select_conv, inputs=[conv_radio],
            outputs=[chatbot, current_conv_id, role_dropdown,
                     temperature_slider, max_tokens_slider],
        )

        delete_conv_btn.click(
            fn=lambda cid: handle_delete_conversation(cid),
            inputs=[current_conv_id],
            outputs=[chatbot, current_conv_id, conv_radio],
        )

        clear_btn.click(
            fn=lambda: ([], "🧹 已清屏"),
            outputs=[chatbot, status_text],
        )

        # --- 上传文档 ---
        def on_doc_upload(files):
            import os, shutil
            doc_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "docs")
            os.makedirs(doc_dir, exist_ok=True)
            if files:
                for f in files:
                    src = f.name if hasattr(f, 'name') else str(f)
                    if os.path.isfile(src):
                        shutil.copy2(src, os.path.join(doc_dir, os.path.basename(src)))
            return "✅ 文档已上传"

        doc_upload.upload(fn=on_doc_upload, inputs=[doc_upload], outputs=[status_text])

        # --- 搜索历史 ---
        def on_search(keyword):
            convs = load_conversations()
            if not keyword or not keyword.strip():
                return gr.Radio(choices=convs)
            filtered = [(t, i) for t, i in convs if keyword.strip().lower() in t.lower()]
            return gr.Radio(choices=filtered if filtered else [("无匹配结果", "")])

        conv_search.submit(
            fn=on_search, inputs=[conv_search], outputs=[conv_radio],
        )

    return demo
