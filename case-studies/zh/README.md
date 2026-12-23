# AI Agent 评估工程 · 十大高频实战案例库（Field Case Playbooks）

**[← 返回仓库中文首页](../../README.zh-CN.md) · [English Case Playbooks](../en/README.md) · [打开在线交互筛选版（Web）](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/)**

> **为什么单独做这套“3 分钟实战作战卡”？**
> 12 章专著负责帮你把评估工程的底层地基（误差分析、统计校准、置信区间与级联算法）彻底打牢；但在真实工作或架构师面试中，你往往需要在 **5 分钟内** 针对某个具体业务形态拿出立得住的落地方案。
>
> 本目录精选一线最具代表性的 **10 大高痛点 Agent 场景**。每篇均按 **“真实翻车轨迹 → 三个外行评估死穴 → 分步落地评估方案（含 Python 3.12 确定性断言代码）→ 上线红线指标看板 → 架构师点睛追问”** 撰写，既可直接复制到团队技术方案中落地，也是 AI Agent 架构师系统设计面试的高分答题模板。

---

## 按痛点与面试追问对号入座

| 编号 | 实战场景与核心痛点 | 你在面试或评审中最可能被问到的问题 | 核心破局手段 | 配套专著章节 |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL 与数据分析 Agent**](01-text-to-sql-and-data-agent.md) | “生成的 SQL 语法全对也能跑出数，怎么发现它悄悄算错了 GMV 口径？” | 只读 AST 门禁 + 种子库结果集不变量断言 + 模糊问句追问评委 | [第 1 章](../../docs/zh/ch01-introduction.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **02** | [**客服售后与资金写操作 Agent**](02-refund-and-action-agent.md) | “怎么既保证 Agent 绝不被用户话术套现乱退钱，又不变成死板拒赔机器？” | 硬资格规则下沉宿主代码 + 复合准则拆分为二元评委 + Rogan-Gladen 95% 下界门禁 | [第 4 章](../../docs/zh/ch04-collaborative-evaluation.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **03** | [**企业知识库 RAG 问答系统**](03-enterprise-rag-attribution.md) | “RAG 回答半真半假，检索组和模型组互相甩锅，怎么一天内拿出铁证定责？” | 四象限解耦归因 + 分块网格搜索（`NDCG@5`）+ 上下文替换反事实压测 | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) |
| **04** | [**多步 MCP 与 40+ 工具编排 Agent**](04-mcp-multistep-tool-agent.md) | “多工具长链路成功率卡在 60%，不靠大海捞针看日志，怎么精准定位修哪一步？” | `40→6` 最小权限白名单 + 四阶段解耦断言 + **二维状态转移失败热力图** | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **05** | [**Coding 与多文件代码重构 Agent**](05-coding-and-refactoring-agent.md) | “Agent 跑通了单测，但靠的是删改测试断言或硬编码，怎么防奖励黑客与架构腐化？” | 哈希锁死隔离测试集（`F2P`/`P2P`）+ AST/Semgrep 静态门禁 + 架构习语二元评委 | [第 5 章](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **06** | [**Deep Research 与法律/医疗长文档 Agent**](06-deep-research-long-doc-agent.md) | “单次输出三千字报告引述十几个信源，专家审一篇要半小时，怎么自动化查漏验真？” | 引用锚点解析 + 原子事实拆解 NLI 蕴含核验 + 多深度必查条款召回 + 30 秒双栏审阅台 | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) · [第 10 章](../../docs/zh/ch10-human-review-interfaces.md) |
| **07** | [**多轮对话与跨会话长期记忆助手**](07-multiturn-and-memory-agent.md) | “前两轮表现惊艳，聊到第 8 轮就忘掉前置约束或跨会话记串偏好，怎么测？” | 单轮压缩对照诊断 + 轮次分桶衰减曲线 + 四维长期记忆与自然扰动压测 | [第 6 章](../../docs/zh/ch06-multiturn-conversations.md) |
| **08** | [**浏览器与 GUI 自动化操作 Agent**](08-browser-and-gui-automation-agent.md) | “前端改个样式就点歪、遇弹窗死循环、还可能误点确认付款，怎么评动态 GUI 轨迹？” | 可重放 DOM 沙箱 + 世界状态里程碑后置断言 + `< 1ms` 不可逆动作人工确认门禁 | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) · [第 9 章](../../docs/zh/ch09-cicd-and-monitoring.md) |
| **09** | [**多智能体协同（Planner-Worker-Verifier）**](09-multi-agent-orchestration.md) | “拆成四个子 Agent 后 Token 涨了 5 倍效果却不如单 Agent，怎么拆解评估谁在拖后腿？” | 强制单 Agent 等效基线 + 节点交接 Pydantic 契约 + 反事实金标准注入与 Verifier 净纠错审计 | [第 2 章](../../docs/zh/ch02-llm-and-eval-basics.md) · [第 12 章](../../docs/zh/ch12-improving-agents.md) |
| **10** | [**高并发线上 Agent 推理降本 60%+ 实战**](10-cost-latency-model-cascade.md) | “每天推理账单 \$5,000 要砍半，怎么切小模型做级联，并从统计学上证明精度没掉？” | 静态前缀固定吃满 KV 缓存（输入费 `-78.55%`）+ 离线 `logprobs` 阈值校准模型级联 | [第 12 章](../../docs/zh/ch12-improving-agents.md) |

---

## 推荐使用方式

1. **救火 / 方案设计**：直接点进上方与你当前项目最接近的 1～2 个案例，把第四节的 **“指标看板与上线红线”** 和第三节的 **“分层评估器代码骨架”** 搬进你的代码库。
2. **架构师面试冲刺**：按 `01 → 04 → 03 → 02 → 09 → 10` 的顺序过一遍每篇开头的 **“30 秒场景速览”** 与文末的 **“架构师面试点睛回答”**（约 30 分钟即可覆盖 90% 的 Agent 评估系统设计追问）。
3. **验证底层数学与运行实验**：在仓库根目录运行 `make labs`（免 API 密钥，2 秒跑完六组确定性实验），或打开 [中文在线交互专著](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/) 亲手拖动第 5 / 8 / 12 章的三组实时模拟器。
