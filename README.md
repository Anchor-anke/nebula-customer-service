# 🌟 星云市集 · 智能客服

<div align="center">

**基于双模型架构的智能电商客服系统**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

纯文本对话 | 图片识别 | 会话记忆 | 流式响应 | 多形态对话

</div>

---

## 📖 项目简介

星云市集是一个**智能电商客服系统 Demo**，模拟真实在线客服场景，支持产品信息咨询、售后服务和技术支持。系统采用**双模型架构**：

- **DeepSeek** 处理纯文本对话，提供自然流畅的问答体验
- **智谱 GLM-4V-Flash** 负责图片识别，实现多模态交互

### ✨ 核心特性

- 🎯 **四种对话形态**：一问一答、一问多答、多问多答、多问一答，自动识别并适配
- 💬 **拟人化交互**：口语化表达、防抖思考、分段发送，更像真人客服
- 🖼️ **图片理解**：支持拖拽上传 JPG/PNG/WebP（≤4MB），智能识图回复
- 🧠 **会话记忆**：本地 JSON 持久化，保留最近 12 轮上下文
- ⚡ **流式响应**：SSE 实时推送，打字机效果 + 随机间隔气泡
- 🔍 **知识检索**：融合公司文档、官网、工单历史等多源知识
- 🛡️ **资料不足处理**：经验回复、留联系方式、人工转接占位

---

## 🎨 界面预览

### 主聊天界面

![聊天界面](docs/screenshots/chat-interface.png)
*图 1：星云市集智能客服主界面 - 展示一问多答的对话形态*

### 图片识别功能

![图片识别](docs/screenshots/image-upload.png)
*图 2：拖拽上传商品图片进行智能识别*

### 多模态交互

![图片识别过程](docs/screenshots/multi-chunk.png)
*图 3：图片上传后系统正在识图分析*

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- Windows / macOS / Linux

### 安装步骤

#### 1. 克隆仓库

```bash
git clone https://github.com/YOUR_USERNAME/nebula-customer-service.git
cd nebula-customer-service
```

#### 2. 创建虚拟环境

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -e ".[dev]"
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

#### 3. 配置 API Key

复制配置文件模板：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的 API Key：

```env
# DeepSeek（文本对话）
DEEPSEEK_API_KEY=your_deepseek_api_key_here

# 智谱 GLM-4V（图片识别）
GLM_VISION_API_KEY=your_glm_api_key_here
```

> ⚠️ **安全提示**：`.env` 文件已加入 `.gitignore`，请勿提交到版本控制系统。
> 
> 🔑 **获取 API Key**：
> - DeepSeek: https://platform.deepseek.com/api_keys
> - 智谱 GLM: https://open.bigmodel.cn/usercenter/apikeys

#### 4. 启动服务

```bash
uvicorn nebula_cs.web.app:app --host 127.0.0.1 --port 8765
```

可选：缩短思考/分段延迟（开发调试用）：

```powershell
# Windows PowerShell
$env:NEBULA_THINK_MIN_MS="0"
$env:NEBULA_THINK_MAX_MS="0"
$env:NEBULA_CHUNK_DELAY_MIN_MS="0"
$env:NEBULA_CHUNK_DELAY_MAX_MS="0"
uvicorn nebula_cs.web.app:app --host 127.0.0.1 --port 8765
```

#### 5. 访问应用

浏览器打开：**http://127.0.0.1:8765/**

---

## 📦 项目结构

```
nebula_cs/
├── web/                  # Web 层 (M1)
│   ├── static/          # 前端静态资源
│   │   ├── index.html   # 聊天界面
│   │   ├── app.js       # 主逻辑
│   │   └── chat_ui.js   # UI 组件
│   └── app.py           # FastAPI 应用
├── session/             # 会话管理 (M2)
│   ├── models.py        # 数据模型
│   ├── service.py       # 会话服务
│   └── store.py         # JSON 存储
├── orchestration/       # 对话编排 (M3)
│   ├── models.py        # 编排模型
│   └── pipeline.py      # 处理管道
├── generation/          # 生成与分段 (M4)
│   ├── llm.py           # 文本 LLM 客户端
│   ├── vision.py        # 视觉 LLM 客户端
│   ├── chunking.py      # 分段策略
│   └── prompts.py       # Prompt 模板
├── knowledge/           # 知识检索 (M5)
│   ├── engine.py        # 检索引擎
│   ├── adapters.py      # 数据适配器
│   └── demo_seed.py     # Demo 数据生成
├── insufficient/        # 资料不足处理 (M6)
│   └── decision.py      # 决策逻辑
├── config.py            # 配置管理
├── types.py             # 类型定义
└── clock.py             # 时间工具

data/
├── demo/                # Demo 知识库
│   ├── docs/            # 文档（退换货、发货等）
│   ├── site/            # 官网内容
│   ├── catalog.sqlite   # 商品数据库
│   └── tickets.jsonl    # 工单历史
└── sessions/            # 会话存档

tests/                   # 测试套件
├── test_*.py            # 单元测试
└── integration/         # 集成测试
```

---

## 🏗️ 技术架构

### 模块划分

<!-- TODO: 插入架构图 -->
![系统架构](docs/diagrams/architecture.png)
*图 4：星云市集系统架构概览*

| 模块 | 名称 | 职责 |
|------|------|------|
| **M1** | Web 展示与对话交互 | FastAPI 单页应用，SSE 流式响应 |
| **M2** | 会话与上下文管理 | JSON 持久化，会话归档，上下文提取 |
| **M3** | 对话理解与策略编排 | 意图识别，对话形态推断，追问澄清 |
| **M4** | 应答生成与分段下发 | LLM 调用，标点拆分，随机间隔发送 |
| **M5** | 知识接入与检索融合 | 多源知识检索，向量相似度匹配 |
| **M6** | 资料不足与升级路径 | 经验回复，留资收集，人工转接占位 |
| **M7** | 运行支撑 | 配置管理，日志，性能基线 |

### 对话流程

<!-- TODO: 插入流程图 -->
![对话流程](docs/diagrams/dialog-flow.png)
*图 5：用户消息处理完整流程*

```
用户输入 → 防抖等待 (1.5s) → 思考阶段 (10-20s) → 知识检索 → 
LLM 生成 → 分段处理 → SSE 逐条推送 → 会话存档
```

---

## 🔧 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `NEBULA_HOST` | 服务绑定地址 | `127.0.0.1` |
| `NEBULA_PORT` | 服务端口 | `8765` |
| `DEEPSEEK_API_KEY` | DeepSeek API Key | - |
| `DEEPSEEK_API_BASE` | DeepSeek API 地址 | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | DeepSeek 模型 | `deepseek-chat` |
| `GLM_VISION_API_KEY` | 智谱 GLM API Key | - |
| `GLM_VISION_API_BASE` | 智谱 API 地址 | `https://open.bigmodel.cn/api/paas/v4` |
| `GLM_VISION_MODEL` | 智谱模型 | `glm-4v-flash` |
| `NEBULA_THINK_MIN_MS` | 最小思考时间 | `10000` |
| `NEBULA_THINK_MAX_MS` | 最大思考时间 | `20000` |
| `NEBULA_USER_DEBOUNCE_MS` | 用户输入防抖 | `1500` |
| `NEBULA_CHUNK_DELAY_MIN_MS` | 分段最小间隔 | `600` |
| `NEBULA_CHUNK_DELAY_MAX_MS` | 分段最大间隔 | `1400` |
| `NEBULA_MAX_CHUNKS` | 最大分段数 | `12` |
| `NEBULA_IMAGE_MAX_BYTES` | 图片大小限制 | `4194304` (4MB) |

---

## 🧪 测试

### 运行全部测试

```bash
pytest -q --cov=nebula_cs --cov-report=term-missing
```

### 代码质量检查

```bash
# 类型检查
mypy nebula_cs

# 代码规范检查
ruff check nebula_cs tests
```

### 一键校验脚本

```powershell
.\scripts\check.ps1
```

### 真实 API 集成测试（可选）

```bash
# 设置 API Key 后运行
export DEEPSEEK_API_KEY="your_key"
pytest -m integration -q
```

---

## 📊 API 接口

### 创建会话

```http
POST /api/sessions
Content-Type: application/json

{}
```

**响应：**
```json
{
  "session_id": "abc123-def456-ghi789"
}
```

### 发送消息（SSE 流式）

```http
POST /api/sessions/{session_id}/messages/stream
Content-Type: application/json

{
  "content": "这个商品有保修吗？",
  "image_base64": null,
  "image_mime": null
}
```

**SSE 事件流：**
```
event: phase
data: {"type": "thinking"}

event: text
data: {"chunk": "您好！", "index": 0}

event: text
data: {"chunk": "我们的商品提供一年质保。", "index": 1}

event: done
data: {}
```

### 健康检查

```http
GET /api/health
```

---

## 🎯 使用场景

### 场景 1：产品咨询（一问一答）

```
用户：这款耳机续航多久？
客服：充满电可以连续播放约 20 小时哦～
```

### 场景 2：复杂问题（一问多答）

```
用户：我想了解一下退换货政策
客服：[气泡1] 我们支持 7 天无理由退货～
      [气泡2] 商品需要保持原包装完好
      [气泡3] 运费由我们承担呢！
```

### 场景 3：多图提问（多问多答）

```
用户：[上传图片1] [上传图片2] 这两个有什么区别？
客服：第一张是标准版，第二张是 Pro 版...
      （全面覆盖两个图片的内容对比）
```

### 场景 4：批量询问（多问一答）

```
用户：价格多少？有货吗？能发票吗？
客服：299 元，现货充足，支持开具电子发票～
```

---

## 🔐 安全说明

详见 [SECURITY.md](SECURITY.md)

**关键要点：**
- ✅ API Key 仅存储在服务端 `.env` 文件
- ✅ 前端不暴露任何密钥信息
- ✅ `.env` 已加入 `.gitignore`
- ❌ 切勿将 `.env` 提交到 Git

---

## 📝 开发指南

### 添加新的知识源

1. 在 `data/demo/` 下添加文档
2. 更新 `nebula_cs/knowledge/demo_seed.py`
3. 重新生成知识库：

```python
from nebula_cs.knowledge.demo_seed import ensure_demo_dataset
ensure_demo_dataset()
```

### 自定义 Prompt

编辑 `nebula_cs/generation/prompts.py` 中的模板：

```python
SYSTEM_PROMPT = """
你是星云市集的在线客服小林...
"""
```

### 调整对话节奏

修改 `.env` 中的时间参数：

```env
NEBULA_THINK_MIN_MS=5000   # 缩短思考时间
NEBULA_CHUNK_DELAY_MIN_MS=300  # 加快分段速度
```

---

## 🛣️ 路线图

### ✅ 已完成

- [x] M1: Web 聊天界面
- [x] M2: 会话管理与持久化
- [x] M3: 对话策略编排
- [x] M4: LLM 生成与分段
- [x] M5: 知识检索引擎
- [x] M6: 资料不足处理
- [x] 双模型集成（DeepSeek + GLM-4V）
- [x] SSE 流式响应
- [x] 四种对话形态支持
- [x] 图片上传与识别

### 🚧 规划中

- [ ] 会话历史分页加载
- [ ] 关键词搜索历史消息
- [ ] 质检报表功能
- [ ] 人工客服实时接入
- [ ] 多语言支持
- [ ] Docker 容器化部署
- [ ] 性能监控与日志分析

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [DeepSeek](https://deepseek.com/) - 强大的文本对话模型
- [智谱 AI](https://bigmodel.cn/) - 优秀的视觉理解能力
- [FastAPI](https://fastapi.tiangolo.com/) - 高性能 Web 框架
- [Pydantic](https://docs.pydantic.dev/) - 数据验证利器

---

## 📞 联系方式

- 📧 Email: your-email@example.com
- 🐛 Issues: [GitHub Issues](https://github.com/YOUR_USERNAME/nebula-customer-service/issues)
- 📖 文档: [doc/](doc/)

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star 支持一下！**

Made with ❤️ by Your Name

</div>
