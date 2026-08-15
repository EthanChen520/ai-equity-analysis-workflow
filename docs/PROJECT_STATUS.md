# Project Status

## 当前阶段

V1 production financial-data ingestion layer、Financial Metric Engine、Core Peer Comparison Engine、deterministic Finding Candidate Engine、Research Group preparation、CL 全部六个 V1 Research Groups 的 official Evidence Pipeline、deterministic 5-year FCFF DCF Engine V1.1、Company Analysis Dashboard 与求职展示型 README / GitHub packaging 已完成。Dashboard 形成 `Data → Metrics → Peer Comparison → Findings → AI Research Evidence → DCF → Human Review` 的求职展示闭环，不调用 LLM 或重新计算 production logic。

## 当前正式架构

- SimFin 是 primary structured data source：PL / BS / CF、Debt、Shares、CL/SPY prices。
- Alpha Vantage 是 limited fallback：CapEx 支持 annual + quarterly；gross Interest Expense 只支持 annual。
- Quarterly gross Interest Expense / Interest Coverage 在 V1 不实现；不使用 net Interest Expense 猜测或替代。
- SEC Company Facts / XBRL normalization 不再属于正式 V1 pipeline，也不作为自动 fallback。
- Structured data 缺失或异常时标记 `unavailable` / warning，由人工决定是否进一步调查。
- SEC/company filings 后续可作为独立 AI Research / Evidence source，与 structured financial-data pipeline 分离。

## 已完成

- 完成 CL SimFin free API PoC，确认其主要 statements、Debt、Shares 与 CL/SPY prices 的可用性及已知字段限制。
- 完成 CL Alpha Vantage free API PoC，确认 CapEx annual/quarterly 可用，gross Interest Expense 仅 annual 可靠。
- 实现 `SimFinClient`：批量 annual/quarterly PL / BS / CF、weighted shares、common shares 与 daily prices。
- 实现 `AlphaVantageClient`：仅访问 `CASH_FLOW` 与 `INCOME_STATEMENT`，包含 free-tier request spacing、limited retry 和 credential-safe errors。
- 实现 provider normalization 与 unified `FinancialRecord`；输出字段为 `field`、`value` 和必要 metadata：`ticker`、`period`、`fiscal_year`、`fiscal_quarter`、`frequency`、`source`、`status`。
- 从 SimFin 增加 `pretax_income` 与 `diluted_eps`；后者来自同一 statements request 的 `DERIVED / Earnings Per Share, Diluted`。
- 固化 fallback policy：CapEx annual/quarterly 使用 Alpha Vantage；annual gross Interest Expense 使用 Alpha Vantage；quarterly Interest Expense 始终 `unavailable`。
- Balance Sheet annual records 使用同 fiscal year 的 SimFin Q4 observation；PL/CF 使用 FY observation。
- `shares_outstanding` 保留 SimFin 真实 instant observation date，并额外保留 provider 最新 observation；不回填 fiscal date。
- 实现 CLI 与 CSV writer；本地 sample 输出为 `outputs/CL_FINANCIAL_DATA_SAMPLE.csv`，该目录由 Git ignore，不提交 provider/market data。
- 实现四个 derived fundamentals：`total_debt`、`net_debt`、`ebitda`、`fcf`。
- 实现 METRIC_SPEC 的 19 个 core metrics：15 个 annual/TTM operating metrics 与 4 个 current valuation metrics。
- Growth 在 base <= 0 或 sign change 时返回 `not_meaningful` / N/M 并保留 absolute change。
- Effective Tax Rate 使用 `-income_tax / pretax_income`；pretax loss、tax benefit 或 0%–100% 之外结果不猜测，返回 unavailable / warning。
- Latest TTM 使用最近四个已存在且连续的 standalone quarters；current TTM 为 2025 Q3–2026 Q2，period end 为 2026-06-30。
- Annual Interest Coverage 使用 Alpha Vantage validated gross Interest Expense；TTM Interest Coverage 固定 `unavailable`。
- Current valuation 使用 latest SimFin `close`、latest `shares_outstanding` 与 latest TTM fundamentals，计算 Market Cap、Enterprise Value、P/E、EV/EBITDA、EV/Sales 和 FCF Yield；不生成 historical multiple series。
- 本地人工审核文件为 `outputs/CL_METRIC_SAMPLE.csv`，包含 120 rows；`outputs/` 由 Git ignore。
- CL ingestion live smoke：100/100 annual records available；quarterly 380 available + 20 policy-defined unavailable。
- 实现 multi-ticker ingestion 与 metric execution；所有 ticker 复用同一 calculation contract，没有 CL-specific calculation logic。
- 实现 Core Peer Comparison：Current comparison 使用各公司 latest available TTM，不使用不同 fiscal-year label 直接比较。
- Valuation 使用共同 target market date；目标日无交易时选择最近前一可用交易日，并在输出中同时保留 target / actual market date。
- 比较 14 个 TTM operating metrics（排除 TTM Interest Coverage）、4 个 current valuation metrics，并单独输出 Latest FY Interest Coverage。
- Peer median 只使用 PG / CHD / KVUE 的 available values；unavailable 不进入 median 或 rank。CL 不进入自己的 peer median。
- 输出 shared peer median、CL vs peer median、数值降序 rank 与 percentile；rank 不表达 good / bad。
- 本地人工审核文件为 `outputs/CL_PEER_COMPARISON_SAMPLE.csv`，包含 4 tickers × 19 metrics = 76 rows；`outputs/` 由 Git ignore。
- 增加 FY→Q4 pragmatic derivation：当同 fiscal year 的 annual FY 与 standalone Q1/Q2/Q3 完整、Q4 缺失时，仅对批准的 additive PL / CF flow fields 与 CapEx 执行 `Q4 = FY - Q1 - Q2 - Q3`；record 使用 `source = derived_from_provider`、`status = derived`。Balance Sheet、EPS 与 weighted shares 不适用。
- 增加 CHD-specific quarterly `short_term_debt = 0` assumption，record 使用 `status = assumed_zero`；不影响其他 ticker、field、annual period 或尚未报告季度。
- CHD live SimFin payload 已验证 assumption 生效，恢复 ROIC、Net Debt / EBITDA、EV / EBITDA 与 EV / Sales。2026-08-14 sample coverage 更新为 19/19。
- CLX live SimFin payload 不仅缺少 FY2025 Q4 standalone PL / CF，也缺少 FY2025 annual PL / CF，因此不满足 FY→Q4 derivation 前提；未恢复 TTM metrics，coverage 仍为 1/19，仅 Latest FY Interest Coverage available（period 2024-06-30）。
- 当前 test suite 包含 62 个离线 tests 和 7 个 opt-in provider live tests。
- 完成 KVUE / KMB final peer evaluation。KVUE 在 Alpha Vantage quota 暂不可用时仍有 15/19：latest TTM 2026-06-30、actual market date 2026-08-13；缺少的 `fcf_growth`、`fcf_margin`、`fcf_yield` 与 Latest FY Interest Coverage 均依赖当前不可调用的 approved fallback。
- KMB 为 0/19：actual market date 2026-08-13，但 latest TTM unavailable。SimFin PL 缺少 FY2025 Q4 / annual 与 2026 Q2，季度序列不连续；未增加特殊修复。
- 最终 quantitative Core Peers 为 PG / CHD / KVUE；Reference Peers 为 CLX / KMB。KVUE 的 Oral Care、consumer health 与 skin/personal care overlap 高于 KMB；KMB 同时处于 IFP transaction 与 pending KVUE acquisition 的 portfolio transition。
- `outputs/CL_PEER_COMPARISON_SAMPLE.csv` 已按 PG / CHD / KVUE 重算 76 rows；coverage 为 CL 19/19、PG 19/19、CHD 19/19、KVUE 15/19，market date 均为 2026-08-13。
- 实现 deterministic Finding Candidate Engine：`historical_change` 严格比较 latest TTM 与 prior-year TTM，不使用 previous-quarter TTM；`peer_deviation` 使用锁定 Core Peers 的 current median，并要求至少 2 个 available peers。
- Business-materiality thresholds 集中配置；Growth / Margin / ROIC 使用 percentage-point difference，指定 ratios 使用 relative deviation，FCF Growth 使用独立的 15pp / 30pp threshold。Current valuation metrics 不生成 historical signal。
- 同一 metric 同时触发 historical 与 peer signal 时只输出一条优先级更高的 `combined` finding；结果不包含 good / bad、bullish / bearish、估值判断或原因解释。
- 本地人工审核文件 `outputs/CL_FINDING_CANDIDATES_SAMPLE.csv` 包含 11 个 candidates：4 combined、1 historical-only、6 peer-only；7 high、4 medium。样本按 combined、severity、threshold magnitude 排序。
- 2026-08-14 sample 生成时 Alpha Vantage free quota rate-limit 仍存在，因此 historical FCF Growth / FCF Margin signal 保持 unavailable；peer comparison 中已有的 approved-provider FCF observations 仍可参与 current peer signal，未补数或引入其他 provider。
- 修正 combined finding schema：通用 `reference_value` / difference 字段在 combined finding 中留空，同时完整保留 historical 与 peer 两套 reference、absolute difference、relative difference 及 `peer_count`；single-signal finding 只填适用的一套字段。
- 实现 deterministic Research Group preparation：固定映射为 `earnings_profitability`、`cash_conversion`、`growth`、`returns_efficiency`、`leverage_liquidity` 与 `valuation`，空 group 不输出，并保留每个 finding 到唯一 primary group 的映射。
- `outputs/CL_RESEARCH_GROUPS_SAMPLE.csv` 包含 6 个 pending groups、覆盖全部 11 个 CL findings；group 与 included metrics 均按 severity、combined signal 和 threshold magnitude 确定性排序。本阶段没有生成 WHY 或 causal conclusion。
- 实现仅限 CL `earnings_profitability` 的 AI Research Layer V1：research window 由 latest TTM period 动态生成最近五个 reporting quarters，不硬编码具体季度日期。
- Official Document Retriever 只读取 SEC submissions、10-Q / 10-K、results-related 8-K 与其官方 EX-99 earnings release；拒绝非 SEC host、非批准 form 和无关 8-K，不将 filings 用作 structured financial-data fallback。
- Live SEC retrieval 要求通过环境变量设置 `SEC_USER_AGENT`；User-Agent 不写入 artifact。
- Relevant Text Retriever 仅按 earnings/profitability keywords、preferred sections 与 supported metric co-occurrence 提取短 chunks；每 document 最多 3 条、每条最多 900 characters、LLM context 最多 30 条，并过滤明显 disclosure/table boilerplate。
- Evidence schema 保留 deterministic `evidence_id`、research group、source metadata、section、必要短原文、deterministic summary 与 supported metrics。
- LLM provider、model、base URL 与 credential 仅通过 `AI_RESEARCH_LLM_*` 环境变量配置。每个 driver 必须引用已知 evidence IDs，confidence 仅允许 high / medium / low；unsupported driver、无引用 driver 与无效 confidence 均被拒绝。
- `outputs/CL_EARNINGS_PROFITABILITY_RESEARCH.json` 使用 2025-06-30 至 2026-06-30 五个 reporting quarters，发现 15 份 official documents：5 earnings releases、4 10-Q、1 10-K、5 results 8-K；生成 30 条 evidence chunks。
- LLM adapter 的 evidence-id / confidence validation contract 已用 fixtures 验证；本阶段 batch Evidence Pipeline 不读取 LLM credential、不调用模型，artifact 统一记录 `research_status = llm_not_run`、drivers 为空。
- 新增 `docs/validation/CL_EARNINGS_PROFITABILITY_AI_VALIDATION.md`，固化 4 findings / 15 official documents / 30 evidence chunks 的 blind validation。Company evidence 支持 impairment、Strategic Growth and Productivity Program charges，以及 material costs 被 productivity / pricing / mix 部分抵消等 company-specific drivers；它不能自动解释 CL 相对 peers 的 margin gap。
- Evidence Pipeline 已泛化至全部六个非空 V1 groups：`earnings_profitability`、`cash_conversion`、`growth`、`returns_efficiency`、`leverage_liquidity`、`valuation`。各 group 使用独立 keyword family；空 group 不输出。
- 六组共享由 latest TTM quarter end 生成的五季度窗口和 15 份 official document candidates；valuation market date 不参与 reporting-window 计算。HTTP text 在单次运行内缓存，避免重复下载同一 filing。
- `outputs/research/` 已生成六个 CL evidence packages。Documents 均为 15；evidence counts 分别为 earnings 30、cash conversion 20、growth 26、returns efficiency 26、leverage/liquidity 23、valuation 30。
- Valuation package 明确 `context_only = true`，只检索 earnings / EPS / special items / growth / margin / guidance context，不直接解释或判断 P/E。全部六组均为 `research_status = llm_not_run`、drivers 为空。
- 实现 deterministic 5-year FCFF DCF Engine：固定使用 Revenue → EBIT → NOPAT → D&A → CapEx → ΔNWC → FCFF、WACC discount 与 Gordon Growth Terminal Value；所有 assumptions 均由显式输入提供，代码不生成 AI assumptions。
- DCF V1.1 Operating NWC 口径为 `(current_assets - cash) - (current_liabilities - short_term_debt)`，FCFF 使用 Change in Operating NWC。四个组成字段任一缺失即明确 validation error，不 silent zero-fill。
- WACC 使用 CAPM Cost of Equity 与税后 Cost of Debt；Cost of Debt 使用 latest FY gross Interest Expense / average debt。默认 valuation beta 使用 SimFin CL / SPY 五年 aligned weekly adjusted-close returns；short-window daily beta 只保留为 diagnostic。risk-free rate 与 ERP 保留 source/date metadata 的 external input。
- Beta output 同时保留 `raw_beta`、`valuation_beta`、`valuation_beta_source` 和 window/frequency/observations/benchmark metadata。valuation beta 小于等于零会产生强 warning；Human override 必须显式记录 value/date 与 `source = human_override`，不实施 beta floor 或 WACC floor。
- 最近三个完整且有效 FY 的 Effective Tax Rate median 仅作为 reference；CL FY2023–FY2025 reference 为 26.09%。Sample forecast tax 仍为明确输入的 22%，不会被历史 median 自动替换。
- Bear / Base / Bull 只使用集中配置的 growth、Operating Margin、WACC 与 terminal-growth adjustments；5×5 WACC × terminal-growth sensitivity grid 可配置。Equity bridge 固定为 EV - total debt + cash，并保留 shares observation date。
- DCF hard validation 覆盖 critical assumptions、Operating NWC inputs、tax rate、WACC、`WACC > terminal_growth` 与 positive shares；warnings 覆盖 extreme forecast/Operating NWC jump、negative FCFF、Terminal Value concentration、beta/WACC boundary、narrow terminal spread、extreme valuation output、debt/lease scope 与 stale anchors。
- `outputs/CL_DCF_SAMPLE.json` 与 `outputs/CL_DCF_SAMPLE.md` 明确标记为 `SAMPLE_USER_SUPPLIED_NOT_AI_RECOMMENDATION`。历史 anchor 为 FY2025：Revenue $20.382bn、EBIT $4.349bn、D&A $630m、CapEx $564m、Operating NWC -$1.315bn、cash $1.288bn、debt $7.988bn；shares 797.173m（2026-06-30），price $91.95（2026-08-14）。
- CL short-window diagnostic beta 仍为 -0.1283（288 daily returns）；五年 valuation beta 为 0.2940（260 weekly returns，2021-08-27 至 2026-08-14），sample WACC 从 3.5108% 升至 5.4149%。其他 sample forecast assumptions 未为贴近市价而调整；Bear/Base/Bull implied values 更新为 $81.85 / $114.22 / $169.47，Terminal Value concentration 分别为 79.80% / 83.66% / 87.65%。
- DCF 当前包含 16 个 deterministic tests；suite 合计 78 个离线 tests 与 7 个 opt-in provider live tests。
- 实现 Streamlit V1 Company Analysis Dashboard：单页 section navigation 包含 Executive Snapshot、Historical Performance、Peer Comparison、Finding Cards、AI Research Evidence、DCF 与 Human Review。界面使用克制的研究 dashboard 视觉层级、KPI cards、两张历史趋势图、单 metric peer chart 与紧凑 tables。
- Dashboard 使用独立 `dashboard.py` artifact adapter，只读取 `outputs/CL_FINANCIAL_DATA_SAMPLE.csv`、Metric、Peer、Finding、三组 Research Evidence packages 与 DCF JSON；不导入或调用 ingestion、Metric、Research 或 DCF calculation engine。缺失/损坏 artifact 会显示明确 issue，不 silent failure 或补值。
- AI Research section 仅展示 blind-validation 后的 `earnings_profitability`、`growth` 与 `cash_conversion`。前两组明确标记 `AI VALIDATION RESULT / HUMAN-REVIEWED` 并链接 official evidence；cash conversion 固定显示 `Insufficient direct evidence — Human Review required`。底层 package status 仍为 `llm_not_run`。
- DCF section 明确显示 `SAMPLE / USER-SUPPLIED ASSUMPTIONS` 与 `NOT INVESTMENT RECOMMENDATION`，保留 WACC、valuation beta、Bear/Base/Bull、5×5 sensitivity 与全部主要 warnings。
- Human Review 独立集中展示 peer evidence gap、cash evidence gap、beta/WACC、lease treatment、one-time normalization 与 final valuation judgment，明确 AI 不替代 analyst judgment。
- Dashboard adapter 新增 6 个 deterministic tests；suite 当前合计 84 个离线 tests 与 7 个 opt-in provider live tests。Streamlit `AppTest` 实际执行确认 7 个 sections、20 个 KPIs、3 个 dataframes、1 个 peer selector，且无 runtime exception。
- 完成求职展示型 README：首屏定位、manual-work baseline、Mermaid workflow、CL demo results、两个 supported Research cases 与一个 insufficient-evidence case、DCF V1.1、Human-in-the-Loop、Dashboard、validation、scope、Tech Stack、local run 和精简 repository structure 均已固化。未编造 efficiency percentage、live LLM result 或 screenshot。
- 完成 GitHub hygiene 检查：tracked/current 与 Git history 未发现高风险 credential pattern；未发现 tracked local absolute/user-machine paths、`.env`、private key、notebook checkpoint 或 raw/generated outputs。`outputs/` 仅跟踪 `.gitkeep`；`.gitignore` 补充 virtualenv、Streamlit secrets、notebook checkpoint 与 OS metadata。
- 将旧 SEC fundamentals availability / reconciliation 文档移入 `docs/archive/sec_data_prototype/`。
- 删除仅服务于 deprecated SEC Company Facts、XBRL normalization、reconciliation 和 canonical pipeline 的正式代码与测试。
- 保留 `docs/cases/FINANCIAL_DATA_CASES.md`，用于展示已发现的财务数据工程案例，而非当前生产 pipeline specification。
- 保留 Git history，旧实现无需在 production tree 中继续维护。

## 当前边界

- Production layer 当前包含 structured data、metrics、peer comparison、Finding Candidates、Research Group preparation 与 deterministic DCF；独立 Research/Evidence layer当前支持 CL 全部六个 V1 groups。Dashboard 是只读 presentation layer，不反向修改任何 calculation artifact。
- Quantitative peer scope 仅限 CL / PG / CHD / KVUE；CLX / KMB 是 Reference Peers，本阶段不进入计算。
- Peer document research、live LLM、deployment、authentication 与数据库不实现。Research Layer 不使用新闻、blogs、sell-side 或 unrestricted web search。
- 不自动回 SEC 重建 accounting data。
- 不引入新的 data provider。

## 下一步

README / GitHub packaging 与 V1 Company Analysis Dashboard 已完成；不进入 deployment、benchmark、AI assumption generation 或 peer research。

## 待后续确认

- market-data licensing 与 cache/retention 边界
- SimFin `shares_outstanding` 历史 observation 并非每季度完全规则；当前保留真实 instant series，不进行补齐。
- Ingestion 继续保留 provider 原始 units/sign；Metric Engine 已实现 tax expense sign、positive CapEx/D&A/gross Interest 和 ratio economic interpretation。展示层的 rounding/formatting contract 尚未定义。
- ROIC 与 Asset Turnover 依赖 SimFin period-end Balance Sheet 和 prior-period averages；缺失 prior balance 时保持 unavailable。
- Current valuation 使用 latest unadjusted `close`；historical multiple series 明确不在当前范围。
- Alpha Vantage free tier 存在 request pacing 与 daily quota；当前 client 已处理 burst spacing，但不提供持久 cache。
- DCF production risk-free rate / ERP source 与 forecast tax-rate policy；当前 sample 仅使用带 source/date metadata 的 user-supplied values，三年历史 median 只作 reference。
- DCF debt bridge 使用 provider `short_term_debt + long_term_debt`；Finance Lease inclusion 尚未独立确认，Operating Lease 也未作为单独 debt-like adjustment，当前均显式 warning。
- FY2026 CL TTM CapEx live refresh 受 Alpha Vantage free quota 限制；sample 因此使用最近完整 FY2025 financial anchor，并输出 stale-anchor warning。
- AI Research / Evidence source 的独立接口与证据保存方式
