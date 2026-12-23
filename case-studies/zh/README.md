# AI Agent 评估实战案例集：十个真实业务场景的落地指南

**[← 返回仓库中文首页](../../README.zh-CN.md) · [English Case Studies](../en/README.md) · [打开在线阅读版（Web）](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/)**

十二章专著系统阐述了评估工程的底层方法与统计推导；而在日常研发与技术方案评审中，开发者往往更希望先从自己正在面对的具体业务形态切入，看清一套评估体系在真实项目里究竟怎么落地。

本目录围绕企业应用中最典型的十类 Agent 场景展开。每篇案例都按统一、顺畅的脉络组织：**业务场景与线上故障是怎么发生的 → 为什么常见的直观测法会失灵 → 分三步搭建落地评估防线（附可运行的 Python 3.12 参考代码）→ 核心监控指标与架构师小结**。

---

## 十个业务场景导览

| 编号 | 业务场景 | 解决的核心评估问题 | 核心落地方案 | 延伸章节 |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL 与数据分析 Agent**](01-text-to-sql-and-data-agent.md) | SQL 语法零报错也能跑出数字，如何自动发现关联翻倍与漏筛退款等口径错误？ | 只读 AST 校验 + 小型陷阱测试库结果集比对 + 模糊问题澄清二元评委 | [第 1 章](../../docs/zh/ch01-introduction.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **02** | [**客服售后与资金写操作 Agent**](02-refund-and-action-agent.md) | 如何既防止被用户多轮施压诱导违规退钱，又避免把正常受损客户生硬怼走？ | 退款资格与上限外移至宿主代码 + 拆分为两把单一职责二元评委 + 置信下界门禁 | [第 4 章](../../docs/zh/ch04-collaborative-evaluation.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **03** | [**企业知识库 RAG 问答系统**](03-enterprise-rag-attribution.md) | 回答半真半假时，如何快速分清是检索没找对文档切片，还是模型没按文档回答？ | 检索与生成四象限解耦分析 + 分块网格搜索（`NDCG@5`）+ 上下文替换测试 | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) |
| **04** | [**多步 MCP 与多工具编排 Agent**](04-mcp-multistep-tool-agent.md) | 挂载几十个工具后长链路成功率卡在六成，如何不靠逐条翻日志定位薄弱环节？ | 最小权限工具收敛 + 单次调用四步检查 + 状态转移失败热力图 | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **05** | [**Coding 与多文件代码重构 Agent**](05-coding-and-refactoring-agent.md) | 单测全绿却可能是智能体删改了测试断言，如何防范测试篡改与架构劣化？ | 只读隔离测试沙箱（`F2P`/`P2P`）+ AST/静态安全检查 + 局部代码规范二元评委 | [第 5 章](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **06** | [**长文档分析与 Deep Research Agent**](06-deep-research-long-doc-agent.md) | 单次输出数千字报告与十几处引文，人工逐篇核对太慢，如何自动化查漏验真？ | 引文原文定位 + 拆分单句事实核对支持度 + 多位置关键条款召回 + 双栏复核界面 | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) · [第 10 章](../../docs/zh/ch10-human-review-interfaces.md) |
| **07** | [**多轮对话与跨会话记忆助手**](07-multiturn-and-memory-agent.md) | 前两轮回答很准，聊到第七八轮却忘掉开头限制或记串用户偏好，该如何量化？ | 单轮压缩对照测试 + 按轮次分桶追踪衰减 + 记忆写入/更新/过期四维检查 | [第 6 章](../../docs/zh/ch06-multiturn-conversations.md) |
| **08** | [**浏览器与 GUI 自动化操作 Agent**](08-browser-and-gui-automation-agent.md) | 前端一改样式脚本就碎、弹窗死循环、还可能误点高危按钮，动态界面怎么测？ | 可重放网页快照沙箱 + 后端最终状态校验 + 不可逆动作同步确认拦截 | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) · [第 9 章](../../docs/zh/ch09-cicd-and-monitoring.md) |
| **09** | [**多智能体协同系统（Planner-Worker）**](09-multi-agent-orchestration.md) | 拆成多个子 Agent 后 Token 翻了几倍效果却没提升，如何判断多智能体是否值得？ | 强单 Agent 对照基线 + 结构化交接契约校验 + 逐步替换排查与复核净收益审计 | [第 2 章](../../docs/zh/ch02-llm-and-eval-basics.md) · [第 12 章](../../docs/zh/ch12-improving-agents.md) |
| **10** | [**高并发线上 Agent 推理降本与提速**](10-cost-latency-model-cascade.md) | 每天推理成本高昂，如何通过缓存与大小模型级联把账单砍半且证明质量不掉？ | 固定静态系统前缀提升缓存命中 + 基于离线验证集对数概率校准模型级联阈值 | [第 12 章](../../docs/zh/ch12-improving-agents.md) |

---

## 阅读建议

- **针对当前项目查找方案**：直接打开上方与你业务最接近的 1～2 篇案例，参考第三节的三步落地防线与 Python 代码骨架搭建最小可行评估集。
- **在实践中串联整套评估方法论**：按 `01 → 02 → 03 → 04 → 09 → 10` 的顺序阅读，可以非常自然地把确定性结果校验、主观评分准则拆分、RAG 解耦归因、多步工具故障定位、多智能体架构取舍与推理降本串联成完整知识闭环。
