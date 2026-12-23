# AI Agent 评估实战案例集：十个真实业务场景的落地指南

**[← 返回仓库中文首页](../../README.zh-CN.md) · [English Case Studies](../en/README.md) · [打开在线阅读版（Web）](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/)**

十二章专著系统阐述了评估工程的底层方法与统计推导；而在日常研发与技术方案评审中，开发者往往更希望先从自己正在面对的具体业务形态切入，看清一套评估体系在真实项目里究竟怎么落地。

每篇案例都是**完全独立、零前置门槛**的实战教程——无需先读完十二章专著，也不会突然冒出未经解释的统计黑话。每篇都按清晰的分析脉络展开：**业务故障是怎么一步步发生的 → 为什么直觉上的常规测法会漏检 → 先理清拆解思路，再分三步搭起评估防线（附可运行的 Python 3.12 参考代码）→ 配套指标清单与可复用的方法论小结**。

---

## 十个业务场景导览

| 编号 | 业务场景 | 解决的核心评估问题 | 核心拆解思路 | 延伸章节 |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL 与数据分析 Agent**](01-text-to-sql-and-data-agent.md) | SQL 语法零报错也能跑出数字，如何自动发现多表关联翻倍与漏筛退款等口径错误？ | 只读权限拦截 + 预埋边界数据的测试库结果比对 + 模糊提问追问检查 | [第 1 章](../../docs/zh/ch01-introduction.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **02** | [**客服售后与资金写操作 Agent**](02-refund-and-action-agent.md) | 如何既防止被用户多轮施压诱导违规退钱，又避免把正常受损客户生硬怼走？ | 退款资格与上限收归后端代码 + 拆分为两项独立的“通过/不通过”检查 + 扣除评委误差的上线门槛 | [第 4 章](../../docs/zh/ch04-collaborative-evaluation.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **03** | [**企业知识库 RAG 问答系统**](03-enterprise-rag-attribution.md) | 回答半真半假时，如何快速分清是检索没找对文档切片，还是模型没按文档回答？ | 检索与生成四格定责表 + 区分新旧版本排名的分块测试 + 故意改假数字的防背诵测试 | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) |
| **04** | [**多步 MCP 与多工具编排 Agent**](04-mcp-multistep-tool-agent.md) | 挂载几十个工具后长链路成功率卡在六成，如何不靠逐条翻日志定位薄弱环节？ | 后端裁剪工具列表 + 锁定远端接口定义哈希 + 只抓首个出错交接点的状态转移统计 | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **05** | [**Coding 与多文件代码重构 Agent**](05-coding-and-refactoring-agent.md) | 单测全绿却可能是智能体偷偷放宽了测试断言，如何防范改测试作弊与架构劣化？ | 只读还原测试目录 + 语法树安全与分层扫描 + 代码抽象复用检查 + 死循环编辑早停 | [第 5 章](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **06** | [**长文档分析与 Deep Research Agent**](06-deep-research-long-doc-agent.md) | 单次输出数千字报告与十几处引文，人工逐篇核对太慢，如何自动化查漏验真？ | 拆成单句核对数字与转折词 + 仅读两三百字被引用段落做真伪判断 + 首中尾位置漏读测试 | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) · [第 10 章](../../docs/zh/ch10-human-review-interfaces.md) |
| **07** | [**多轮对话与跨会话记忆助手**](07-multiturn-and-memory-agent.md) | 前两轮回答很准，聊到第八轮却忘掉开头禁令或把临时参数记成永久习惯，怎么测？ | 合并成单轮提问先排查真假多轮退化 + 按轮次分桶看衰减 + 记忆写入/拒写/覆盖/过期四步核验 | [第 6 章](../../docs/zh/ch06-multiturn-conversations.md) |
| **08** | [**浏览器与 GUI 自动化操作 Agent**](08-browser-and-gui-automation-agent.md) | 前端一改样式脚本就碎、弹窗死循环、还可能被隐藏文字骗去点打款，怎么评估？ | 本地可控网页沙箱 + 只看后台数据库最终状态 + 剥离隐藏节点与高危点击前人工确认 | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) · [第 9 章](../../docs/zh/ch09-cicd-and-monitoring.md) |
| **09** | [**多智能体协同系统（Planner-Worker）**](09-multi-agent-orchestration.md) | 拆成多个子 Agent 后成本翻了五倍效果却不如单 Agent，怎么查清哪个角色帮倒忙？ | 先和强单 Agent 基线比净收益 + 结构化字段防传话丢约束 + 核算复核节点“救回减改坏”净账 | [第 2 章](../../docs/zh/ch02-llm-and-eval-basics.md) · [第 12 章](../../docs/zh/ch12-improving-agents.md) |
| **10** | [**高并发线上 Agent 推理降本与提速**](10-cost-latency-model-cascade.md) | 每天推理账单高昂，如何把成本砍掉六成以上，同时拿出客观证据证明质量没缩水？ | 固定提示词开头拿满前缀缓存折扣 + 按模型底层词概率校准大小模型分流线 + 每日后台抽样对账 | [第 12 章](../../docs/zh/ch12-improving-agents.md) |

---

## 阅读建议

- **按手头痛点直接选读**：任选一篇与你当前项目最接近的案例即可独立读懂，跟着第三节的拆解思路与 Python 代码就能在一天内搭起最小可行评估集。
- **通过六个案例快速串起整套评估方法论**：如果时间有限，按 `01 → 02 → 03 → 04 → 09 → 10` 的顺序读六篇，就能把客观结果校验、主观标准拆分与评委纠偏、RAG 检索与生成定责、多步工具瓶颈定位、多智能体架构取舍以及推理降本完整掌握。
