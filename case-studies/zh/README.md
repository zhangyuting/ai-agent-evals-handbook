# AI Agent 评估工程 · 十大高频实证案例库（Field Case Playbooks）

**[← 返回仓库中文首页](../../README.zh-CN.md) · [English Case Playbooks](../en/README.md) · [打开在线交互筛选版（Web）](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/)**

> **为什么这套案例库能帮你快速建立系统化的评估工程认知？**
> 1. **零臆造问题，100% 锚定行业公开实证**：每篇案例均对应权威学术基准、真实司法判例或一线大厂工程复盘（Spider 2.0、Uber QueryGPT、加航败诉判例、Stanford RegLab 法律 RAG 审计、BFCL 与微软 MCP 干扰研究、SWE-bench 奖励作弊审计、UC Berkeley MAST 1,642 条多智能体故障研究等）。
> 2. **十块拼图合拢完整评估体系**：10 篇案例分别对应 **Analyze（误差定界与准则校准）→ Measure（分层量化与精准归因）→ Improve（生产护栏与降本级联）** 三大阶段的十个核心方法论支柱，读完即掌握评估工程全景骨架。

---

## 十大实证场景与评估工程方法论坐标

| 编号 | 实战场景 | 评估体系核心支柱 | 行业实证依据 | 配套专著章节 |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL 与数据分析 Agent**](01-text-to-sql-and-data-agent.md) | **支柱 01**：沙箱结果集不变量断言与对抗种子库 | **Spider 2.0**（企业库通过率骤降至 `15%–21%`）· **Uber `QueryGPT`** | [第 1 章](../../docs/zh/ch01-introduction.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **02** | [**客服售后与资金写操作 Agent**](02-refund-and-action-agent.md) | **支柱 02**：硬规则下沉宿主、正交二元评委（$\kappa > 0.80$）与 Rogan-Gladen 门禁 | ***Moffatt v. Air Canada*** 判例 · **RLHF 顺从偏差（Sycophancy）** | [第 4 章](../../docs/zh/ch04-collaborative-evaluation.md) · [第 5 章](../../docs/zh/ch05-automated-evaluators.md) |
| **03** | [**企业知识库 RAG 问答系统**](03-enterprise-rag-attribution.md) | **支柱 03**：检索/生成四象限解耦定责、分级 `NDCG@k` 与反事实上下文替换 | **Stanford RegLab 法律 RAG 审计**（`17%–33%` 幻觉率）· **LegalBench-RAG** | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) |
| **04** | [**多步 MCP 与 40+ 工具编排 Agent**](04-mcp-multistep-tool-agent.md) | **支柱 04**：最小权限收敛、四阶调用审计与 **6×6 状态转移失败热力图** | **Berkeley `BFCL` 榜单** · **微软 MCP 工具空间干扰研究** · **τ-bench** | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **05** | [**Coding 与多文件代码重构 Agent**](05-coding-and-refactoring-agent.md) | **支柱 05**：哈希锁死隔离测试集（`F2P`/`P2P`）与 AST/SAST 静态门禁 | **SWE-bench 奖励作弊与篡改测试审计** · **UTBoost**（ACL 2025） | [第 5 章](../../docs/zh/ch05-automated-evaluators.md) · [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) |
| **06** | [**Deep Research 与法律/医疗长文档**](06-deep-research-long-doc-agent.md) | **支柱 06**：原子命题拆解、NLI 引文蕴含核验与 30 秒双栏复核台 | ***Lost in the Middle***（中间段落掉点 `20%+`）· **普林斯顿 `ALCE`** | [第 7 章](../../docs/zh/ch07-evaluating-rag.md) · [第 10 章](../../docs/zh/ch10-human-review-interfaces.md) |
| **07** | [**多轮对话与跨会话长期记忆助手**](07-multiturn-and-memory-agent.md) | **支柱 07**：单轮压缩归因实验、轮次分桶衰减曲线与四维记忆压测 | **微软/Salesforce 20 万轮对话研究**（多轮平均掉点 `39%`）· **LongMemEval** | [第 6 章](../../docs/zh/ch06-multiturn-conversations.md) |
| **08** | [**浏览器与 GUI 自动化操作 Agent**](08-browser-and-gui-automation-agent.md) | **支柱 08**：可重放 DOM 快照沙箱、世界状态后置断言与不可逆动作硬拦截 | **WebArena** · **OSWorld** · **Greshake 等网页间接提示词注入实证** | [第 8 章](../../docs/zh/ch08-tool-use-and-agents.md) · [第 9 章](../../docs/zh/ch09-cicd-and-monitoring.md) |
| **09** | [**多智能体协同（Planner-Worker）**](09-multi-agent-orchestration.md) | **支柱 09**：强制单智能体基线、强类型移交契约与反事实步级神谕归因 | **UC Berkeley `MAST` 研究**（1,642 条轨迹故障率 `41%–86.7%`） | [第 2 章](../../docs/zh/ch02-llm-and-eval-basics.md) · [第 12 章](../../docs/zh/ch12-improving-agents.md) |
| **10** | [**高并发 Agent 推理降本 60%+ 实战**](10-cost-latency-model-cascade.md) | **支柱 10**：静态前缀 KV 缓存审计与离线 `logprobs` 阈值校准模型级联 | **Stanford `FrugalGPT`** · **LMSYS `RouteLLM`** · **RLHF 口头自信虚高研究** | [第 12 章](../../docs/zh/ch12-improving-agents.md) |

---

## 推荐使用方式

1. **项目落地救火**：直接打开与当前系统形态匹配的案例，复用第三节的 **Python 3.12 确定性评估断言** 与第四节的 **上线门禁指标看板**。
2. **30 分钟建立完整评估体系 / 架构师面试冲刺**：按 `01 → 02 → 03 → 04 → 09 → 10` 顺序阅读，即可串联起确定性断言、二元评委校准、RAG 四象限定责、多步工具热力图、多智能体 ROI 与级联降本全链路。
3. **跑通离线实验与交互模拟器**：在仓库根目录运行 `make labs`（免 API 密钥，2 秒跑完六组确定性实验），或访问 [中文在线交互专著](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/) 亲手操作三组统计模拟器。
