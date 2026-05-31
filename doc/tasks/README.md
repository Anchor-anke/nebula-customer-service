# 任务划分（doc/tasks）

> **设计依据**：`doc/proposal.md`、`doc/high-level-design.md`（**作为本阶段的「详细设计」等同物**）。  
> **产品裁定（2026-05-15，由需求方确认）**  
> - **详细设计**：以 `high-level-design.md` 为准，不单独等待 `detailed-design.md`。  
> - **公网 API**：Demo **允许**调用公网大模型 API；密钥由需求方**稍后提供**，通过环境变量注入；**禁止**写入仓库。  
> - **数据集**：授权 Agent **自建虚构电商数据集**（脱敏、无真实品牌/用户可辨识信息），用于文档类/工单类/结构化数据等来源的 Demo。  
> - **技术栈**：**无指定框架**；以实现可演示的 Web + Python 后端为准，选型记入 `doc/decisions.md`。

## 任务索引与依赖

```mermaid
flowchart TB
  T01[T01 M7 工程基线]
  T02[T02 M2 会话]
  T03[T03 M5 知识检索]
  T04[T04 M3 编排]
  T05[T05 M6 资料不足]
  T06[T06 M4 生成与分段]
  T07[T07 M1 Web]
  T08[T08 集成验收]
  T01 --> T02
  T01 --> T03
  T02 --> T04
  T03 --> T04
  T04 --> T05
  T03 --> T05
  T05 --> T06
  T03 --> T06
  T04 --> T06
  T02 --> T07
  T06 --> T07
  T07 --> T08
```

| ID | 文件 | 模块 | 依赖 | 简述 |
|----|------|------|------|------|
| T01 | [T01-m7-foundation.md](./T01-m7-foundation.md) | M7 | — | 仓库骨架、pytest/mypy/ruff、`.env.example`、README |
| T02 | [T02-m2-session.md](./T02-m2-session.md) | M2 | T01 | 会话模型、上下文、1 个月保留与归档钩子 |
| T03 | [T03-m5-knowledge.md](./T03-m5-knowledge.md) | M5 | T01 | 五类来源适配器 + **虚构数据集**种子 |
| T04 | [T04-m3-orchestration.md](./T04-m3-orchestration.md) | M3 | T02,T03 | 理解/追问/风格策略编排 |
| T05 | [T05-m6-insufficient.md](./T05-m6-insufficient.md) | M6 | T03,T04 | 资料不足判定、Demo 经验路径、留资占位 |
| T06 | [T06-m4-generation.md](./T06-m4-generation.md) | M4 | T03,T04,T05 | LLM 客户端（**公网 API 可配置**）、分段下发 |
| T07 | [T07-m1-web.md](./T07-m1-web.md) | M1 | T02,T06 | Web 对话 UI、逐条发送呈现 |
| T08 | [T08-integration.md](./T08-integration.md) | — | T01–T07 | 四形态场景 + E2E（默认不依赖外网） |

**执行顺序（建议）**：T01 →（T02 ∥ T03）→ T04 → T05 → T06 → T07 → T08。

## 子 Agent 使用方式

1. 主 Agent 按依赖调度；每任务完成后更新 `doc/agent-progress.json`。  
2. 单任务 Agent 只读：本目录对应 `T*.md`、`proposal.md`、`high-level-design.md`、`doc/prompt.md`。  
3. **pytest**：业务单测一律 **mock LLM**；仅在明确标记的「可选集成测试」中读取 `LLM_API_KEY` 等环境变量，且 CI 默认跳过或 `pytest -m "not integration"`。  
4. 虚构数据集规格见 [DATASET.md](./DATASET.md)。

## 修订记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v0.1 | 2026-05-15 | 初版：T01–T08 + 产品裁定 + 数据集规格 |
