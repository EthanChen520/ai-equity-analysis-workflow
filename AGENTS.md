# Agent Instructions

## 强制原则

1. 只读取当前任务所需的最小上下文。
2. 除非任务明确要求，不读取整个仓库。
3. 未经明确记录的决策，不扩大 V1 范围。
4. 绝不编造缺失的财务数据。
5. 确定性计算必须由代码完成，不交给 LLM。
6. AI 生成的解释必须保留可追溯证据。
7. 修改 metric 定义或 DCF 方法时，必须同步相关 specification 和决策记录。
8. SimFin 是 V1 primary structured data source；Alpha Vantage 只用于已批准的有限 fallback。
9. V1 不实现 quarterly gross Interest Expense / Interest Coverage，不得使用 net Interest Expense 猜测或替代。
10. SEC fundamentals reconstruction / XBRL normalization 不属于正式 V1 pipeline，不得自动回 SEC 重建缺失 accounting data。
11. SEC/company filings 与 structured financial-data pipeline 分离；后续仅可作为独立 AI Research / Evidence source 使用。
12. 不得提交受许可限制的 market data 原始文件或 API keys。
13. 优先采用简单、可测试的方案，避免不必要的 multi-agent 复杂度。

## 上下文读取优先级

当前开发优先使用：

1. `docs/PROJECT_STATUS.md`
2. `docs/DECISIONS.md`
3. `docs/specs/` 中与任务直接相关的 specification

`docs/archive/` 默认不读取。除非用户明确要求回顾 SEC prototype，否则不得读取其中内容或把 archived decisions 当作当前架构。

## 实现后

- 运行相关测试。
- 报告修改、移动和删除的文件。
- 如果项目阶段发生变化，更新 `docs/PROJECT_STATUS.md`。
- 必要时将有意义的设计或工程经验追加到 `docs/CAREER_NOTES.md`。

## 语言规范

- 文件名和目录名使用英文。
- Python 变量、函数、类、DataFrame columns 和 canonical fields 使用英文。
- `FCFF`、`WACC`、`ROIC`、`Operating Margin` 等金融标准术语保持英文。
- Python 注释和 docstring 使用中文；其中涉及数据字段、变量或金融指标时保留英文原名。
- Markdown 的解释性正文以中文为主；字段名、公式、代码对象和金融标准术语保持英文。
- 日志、异常信息和测试函数名保持英文。
- 不得为了中文化而修改代码标识符。
