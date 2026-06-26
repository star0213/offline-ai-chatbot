# 🤖 离线聊天机器人

基于本地大模型的智能对话系统 — 完全离线运行，对话数据不外流。

**技术栈**: Python · FastAPI · Ollama · LangChain · Gradio · SQLite

---

## 功能特性

| 功能 | 说明 |
|------|------|
| 🔒 **完全离线** | 基于 Ollama 本地推理，无需联网，数据不外流 |
| 💬 **多轮对话** | LangChain 驱动的上下文记忆，连贯理解整段对话 |
| 🎭 **角色切换** | 一键切换职场顾问/学习助手/文案编辑/代码导师等角色 |
| 🌐 **网页交互** | Gradio 可视化界面，浏览器直接聊天 |
| 🔌 **API 接口** | FastAPI RESTful API，支持第三方调用 |
| 📡 **Webhook** | 事件回调，对接飞书/钉钉/企业微信等平台 |
| 💾 **持久存储** | SQLite 保存聊天历史，支持查询回看 |
| 🛡️ **稳定可靠** | 参数校验 + 超时捕获 + 并发限流 |

---

## 快速开始

### 1. 环境要求

- Python ≥ 3.11
- [Ollama](https://ollama.com) 已安装并启动
- 至少一个 Ollama 模型已下载

```bash
# 下载模型（如未下载）
ollama pull qwen2.5:latest
```

### 2. 安装依赖

```bash
cd offline-chatbot
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，确认 OLLAMA_BASE_URL 和数据库路径
```

### 4. 启动服务

```bash
python -m app.main
```

启动后访问：
- **聊天界面**: http://localhost:7860/ui
- **API 文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/api/v1/health

---

## 项目结构

```
offline-chatbot/
├── app/
│   ├── main.py                  # 应用入口
│   ├── config.py                # 配置管理
│   ├── database/                # 数据库层
│   │   ├── models.py            # ORM 模型 (4张表)
│   │   ├── engine.py            # 引擎 + 会话工厂
│   │   └── repository.py        # CRUD 封装
│   ├── schemas/                 # Pydantic 模型
│   ├── services/                # 业务逻辑
│   │   ├── llm_service.py       # ChatOllama 工厂
│   │   ├── memory_service.py    # SQLite 对话历史
│   │   ├── chat_service.py      # 聊天编排核心
│   │   ├── role_service.py      # 角色管理
│   │   ├── conversation_service.py
│   │   └── webhook_service.py   # Webhook 分发
│   ├── api/                     # REST API
│   ├── middleware/              # 限流中间件
│   ├── ui/                     # Gradio 界面
│   └── utils/                  # 工具函数
├── data/                       # SQLite 数据库
├── requirements.txt
├── .env.example
└── README.md
```

---

## API 接口

Base URL: `http://localhost:8000/api/v1`

### 聊天
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/chat/send` | 发送消息 (非流式) |
| POST | `/chat/stream` | 发送消息 (SSE流式) |

### 对话管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/conversations` | 对话列表 |
| POST | `/conversations` | 创建对话 |
| GET | `/conversations/{id}` | 对话详情 |
| GET | `/conversations/{id}/messages` | 对话消息 |
| DELETE | `/conversations/{id}` | 删除对话 |

### 角色管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/roles` | 角色列表 |
| POST | `/roles` | 创建角色 |
| GET/PUT/DELETE | `/roles/{id}` | 角色CRUD |

### 系统
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/models` | Ollama 模型列表 |
| GET | `/health` | 健康检查 |

---

## 预设角色

| 角色 | 说明 | 特点 |
|------|------|------|
| 通用助手 | 全能 AI 助手 | temperature=0.7，平衡创意与准确 |
| 职场顾问 | 职业规划/简历/面试 | temperature=0.5，专业稳重 |
| 学习助手 | 费曼学习法讲解 | temperature=0.6，耐心详细 |
| 文案编辑 | 润色/营销文案 | temperature=0.8，富有创意 |
| 代码导师 | 编程/调试/架构 | temperature=0.3，严谨精确 |

---

## 配置说明

`.env` 关键配置：

```env
OLLAMA_BASE_URL=http://localhost:11434   # Ollama 服务地址
OLLAMA_DEFAULT_MODEL=qwen2.5:latest       # 默认模型
DATABASE_URL=sqlite:///./data/chatbot.db  # 数据库路径
HOST=0.0.0.0                              # 监听地址
PORT=8000                                 # API 端口
MAX_HISTORY_MESSAGES=50                   # 单次加载历史上限
```
