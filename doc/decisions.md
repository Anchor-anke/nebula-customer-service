# 工程决策（ADR 摘要）

> 自动化主 Agent 依据 `doc/prompt.md` §3 OPEN 项与任务文件填写；若与后续人工规格冲突，以可配置策略替换。

## 结构与包名

- Python 包名：`nebula_cs`（星云市集 Demo）。
- 布局：仓库根目录平铺包 `nebula_cs/`，非 `src/` 布局，便于 Windows 本地开发。

## OPEN 项默认（对齐 prompt §3）

| ID | 假设 / 占位 |
|----|-------------|
| O1 | 五类来源均为可插拔适配器；首期 **文档 + 工单 JSONL + SQLite 目录** 已实现；官网为静态 HTML 检索；**纯模型常识** 无独立索引文件，由 M4 在无命中路径生成并带不确定性话术。 |
| O2 | 多源命中 **并列返回来源列表**；若同一 SKU 出现冲突字段，在融合层打 `conflict` 标记并在片段中提示「不同来源数据不一致」。 |
| O3 | Demo：**不接人工**；`NEBULA_HUMAN_HANDOFF_ENABLED` 默认 `false`；留资为结构化占位（API 字段 `contact_prompt`）。 |
| O4 | 「经验」= 检索无足够命中时，由 LLM 基于常识生成，**禁止捏造库内具体 SKU 参数**；须含不确定性与下一步建议。 |
| O5 | `NEBULA_CHUNK_DELAY_MS=400`，`NEBULA_MAX_CHUNKS=12`，可在环境变量调整。 |
| O6 | 「8～10 并发」按 **并发会话请求** 理解；单进程 async + 可选简单限流；Demo 以文档说明验证方式。 |
| O7 | 默认绑定 **127.0.0.1**；局域网通过 `NEBULA_HOST=0.0.0.0`。 |
| O8 | 归档目录 `data/archive/`；会话关闭后满 30 天写入 JSON 归档文件；不做分布式检索。 |
| O9 | 质检与报表：**不实现**，仅预留 README 说明。 |

## 覆盖率门禁

- `pytest-cov` 对 `nebula_cs` **fail_under=78**（任务建议 80% 附近；集成后微调避免脆性）。

## Web 技术栈

- **FastAPI + Uvicorn**；前端为单页静态 HTML + **SSE** 实现「逐条出现」。

## LLM API 形态

- **OpenAI 兼容** HTTP：`POST {LLM_API_BASE}/chat/completions`，Bearer `LLM_API_KEY`；无密钥时使用 **FakeLLM**（确定性、可测）。

## M2 → M3 上下文 schema

- `ContextBundle`: `session_id`, `messages`（最近 N 条，role/content/ts），`summary_hints`（可选）；N 默认 30，token 截断未实现（Demo 以条数截断）。

## M3「过度道歉」等禁止项

- 轻量规则：回复模板层检测「实在抱歉」「非常抱歉」连续出现 ≥2 次则替换为单次致歉 + 解决方案引导；幽默/方言关键词拦截列表（可扩展）。

## M6 `InsufficientDecision` 映射

- `clarify`：需追问。
- `experience_answer`：资料不足但允许常识路径（Demo）。
- `collect_contact`：返回占位话术 / 表单字段说明（不真实外呼）。
- `deferred_human_placeholder`：转人工能力占位；feature flag 关闭时不下发到用户可见主流程。

## T08 四形态自动化

- 通过 `debug_dialog_mode`（仅 Demo/测试）强制：`one_one` | `one_many` | `many_many` | `many_one`；生产前端可不传，由启发式推断。

## 数据集路径

- `data/demo/docs/*.md`、`data/demo/site/*.html`、`data/demo/tickets.jsonl`、`data/demo/catalog.sqlite`。
