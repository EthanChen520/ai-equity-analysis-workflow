# Agent Instructions

## 强制原则
1. 只读取当前任务所需的最小上下文。
2. 除非任务明确要求，不读取整个仓库。
3. 未经明确记录的决策，不扩大 V1 范围。
4. 绝不编造缺失的财务数据。
5. 确定性计算必须由代码完成，不交给 LLM。
6. AI 生成的解释必须保留可追溯证据。
7. 修改 metric 定义或 DCF 方法时，必须同步相关 specification 和决策记录。
8. SEC 是 fundamentals 和 filings 的主要数据源。
9. 不得提交受许可限制的 market data 原始文件或 API keys。
10. 优先采用简单、可测试的方案，避免不必要的 multi-agent 复杂度。

## 实现前
读取：
- `docs/PROJECT_STATUS.md`
- `docs/specs/` 中与任务直接相关的 specification

## 实现后
- 运行相关测试。
- 报告修改的文件。
- 如果项目阶段发生变化，更新 `docs/PROJECT_STATUS.md`。
- 必要时将有意义的设计或工程经验追加到 `docs/CAREER_NOTES.md`。

## 语言规范
- 文件名和目录名使用英文。
- Python 变量、函数、类、DataFrame columns、canonical fields 和 XBRL tags 使用英文。
- `FCFF`、`WACC`、`ROIC`、`Operating Margin` 等金融标准术语保持英文。
- Python 注释和 docstring 使用中文；其中涉及数据字段、变量、XBRL tag 或金融指标时保留英文原名。
- Markdown 的解释性正文以中文为主；字段名、公式、代码对象和金融标准术语保持英文。
- 日志、异常信息和测试函数名保持英文。
- 不得为了中文化而修改代码标识符。
