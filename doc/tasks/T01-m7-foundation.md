# T01 — M7 运行支撑与工程基线

## 元数据

| 字段 | 值 |
|------|-----|
| 任务 ID | T01 |
| 模块 | M7 |
| 依赖 | 无 |
| 阻塞 | 无 |

## 目标

建立可重复执行的 Python 工程骨架，使后续任务共享同一质量门禁与运行约定。

## 范围

- `pyproject.toml`（或等价）：依赖分组、**pytest**、**mypy**、**ruff** 配置；可选覆盖率阈值（若设定则写入 `doc/decisions.md`）。
- 源码包布局（名称由实现选定，须在 `doc/decisions.md` 记录），含 `src/` 或平铺结构之一。
- `.env.example`：列出后续公网 LLM 所需变量（如 `LLM_API_BASE`、`LLM_API_KEY`、`LLM_MODEL`），**不含真实值**。
- `README.md`：创建虚拟环境、安装依赖、运行 `pytest` / `mypy` / `ruff`、启动 Demo 服务（占位命令可在 T07 补全）。
- 可选：`Makefile` 或 `scripts/check.ps1` / `scripts/check.sh` 统一本地校验命令。

## 非范围

- 具体业务逻辑、Web 页面实现（T07）。

## 验收标准

1. 在干净环境中可按 README 完成安装。  
2. `pytest`、`mypy`、`ruff` 对**当前仓库**均可执行且通过（允许仅有「骨架」级测试，但不得为空文件凑数）。  
3. `doc/agent-progress.json` 初始结构可由主 Agent 在本任务末尾创建或更新为含 T01 `done`。

## 测试要求

- 至少 1 个可维护的「健康检查」测试（例如包可 import、配置可加载）。

## 决策记录

所有结构选型记入 `doc/decisions.md`。
