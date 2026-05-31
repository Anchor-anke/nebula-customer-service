# T05 — M6 资料不足与升级路径

## 元数据

| 字段 | 值 |
|------|-----|
| 任务 ID | T05 |
| 模块 | M6 |
| 依赖 | T03, T04 |
| 阻塞 | 无 |

## 目标

在检索结果不足以回答时，选择 Demo 路径：**不接人工**；允许 **公网 LLM「经验/常识」补答**（由 T06 实际调用）；提供**留联系方式**的占位 UI 或结构化指令（可与 T07 对齐接口）。全局「转人工」以 **feature flag 默认关闭**。

## 范围

- 输入：M5 检索摘要 + M3 理解结果。  
- 输出：`InsufficientDecision` 类枚举/联合类型：`clarify` | `experience_answer` | `collect_contact` | `deferred_human_placeholder` 等（名称可调整，须在 `doc/decisions.md` 解释 Demo 映射）。  
- Demo：当选择 `experience_answer` 时，不得伪造具体 SKU 参数；若用户追问具体数字且库中无，应走追问或留资。

## 非范围

- 真实人工坐席队列、外呼、短信网关。

## 验收标准

1. 每种决策类型有单测覆盖（含「无检索命中」）。  
2. 与 T04/T03 的契约稳定。  
3. mypy / ruff 通过。

## 测试要求

- 不调用公网；对若存在的 LLM 客户端接口使用 mock。
