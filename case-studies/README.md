# Field Case Playbooks · AI Agent 评估实战案例库

**[English Playbooks (`case-studies/en/`)](en/README.md) | [中文实战案例库 (`case-studies/zh/`)](zh/README.md) | [Live Interactive Case Explorer (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/)**

> **Need a concrete evaluation architecture in 3 minutes?**
> Start here if you have an urgent production agent problem or an upcoming **AI Agent Architect / Staff ML Engineer** system-design review. Each playbook is a self-contained **Battle Card** covering: a realistic silent production failure trace, 3 fatal evaluation anti-patterns, a 3-stage layered blueprint (deterministic code assertions + calibrated binary judges + `< 1ms` runtime guardrails), a copy-paste production scorecard, and a Staff-level trade-off clincher.
>
> **想在 3 分钟内拿到可直接抄作业的实战评估方案？**
> 如果你正面临具体的线上 Agent 质量痛点，或正在准备 **AI Agent 架构师 / 技术负责人** 的系统设计评审与高频面试题，请直接从这里切入。每篇案例均采用统一的 **“实战作战卡”** 结构：真实翻车轨迹 → 三个外行评估死穴 → 分步落地评估架构（附可直接复用的 Python 3.12 确定性断言代码）→ 上线红线指标看板 → 架构师点睛追问。

---

## 10 High-Frequency Production Scenarios · 十大高频实战场景速查表

| # | Scenario & Core Pain Point (English · 简体中文) | Primary Eval Architecture & Launch Gate | Read Playbook | Deep-Dive Chapter & Lab |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **Text-to-SQL & Data Analyst Agent**<br>SQL 语法零报错却因多表扇出/漏过滤算错核心口径 | Read-only AST gate + seeded fixture DB result-set invariants + ambiguity clarification judge | [English](en/01-text-to-sql-and-data-agent.md) · [中文](zh/01-text-to-sql-and-data-agent.md) | [Ch 1](../docs/en/ch01-introduction.md) / [Ch 3](../docs/en/ch03-error-analysis.md) / [Ch 5](../docs/en/ch05-automated-evaluators.md) |
| **02** | **Customer Refund & State-Mutating Agent**<br>客服退款写操作：防话术套现乱退钱 vs. 防死板拒赔 | Host deterministic eligibility caps + split binary rubrics ($\kappa > 0.80$) + Rogan-Gladen 95% CI gate | [English](en/02-refund-and-action-agent.md) · [中文](zh/02-refund-and-action-agent.md) | [Ch 4](../docs/en/ch04-collaborative-evaluation.md) / [Ch 5](../docs/en/ch05-automated-evaluators.md) · [Sim #1](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1) |
| **03** | **Enterprise RAG Knowledge Assistant**<br>企业 RAG 半真半假，检索与模型团队互相甩锅 | 4-quadrant decoupled attribution + `NDCG@5` chunk grid search + Context Swapping grounding test | [English](en/03-enterprise-rag-attribution.md) · [中文](zh/03-enterprise-rag-attribution.md) | [Ch 7](../docs/en/ch07-evaluating-rag.md) · [`05_multiturn_rag_diagnostics.py`](../examples/05_multiturn_rag_diagnostics.py) |
| **04** | **Multi-Step MCP & 40+ Tool Workflow Agent**<br>多工具长链路成功率卡在 60%，不知该修哪一环 | `40 → 6` host tool allowlist + 4-stage call audit + **6×6 2D State-Transition Failure Heatmap** | [English](en/04-mcp-multistep-tool-agent.md) · [中文](zh/04-mcp-multistep-tool-agent.md) | [Ch 8](../docs/en/ch08-tool-use-and-agents.md) · [Sim #2](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-2) |
| **05** | **Coding & Multi-File Refactoring Agent**<br>单测全绿却篡改测试断言、破坏架构或引入安全漏洞 | Hash-locked held-out tests (`F2P`/`P2P`) + AST/Semgrep static gates + scoped idiom binary judge | [English](en/05-coding-and-refactoring-agent.md) · [中文](zh/05-coding-and-refactoring-agent.md) | [Ch 5](../docs/en/ch05-automated-evaluators.md) / [Ch 8](../docs/en/ch08-tool-use-and-agents.md) / [Ch 11](../docs/en/ch11-trace-data-analysis.md) |
| **06** | **Deep Research & Legal/Clinical Long-Doc Agent**<br>输出三千字引述十余处，人工审一篇半小时审不过来 | Span-resolver + atomic claim NLI entailment + multi-depth key-fact recall + 30s dual-pane UI | [English](en/06-deep-research-long-doc-agent.md) · [中文](zh/06-deep-research-long-doc-agent.md) | [Ch 7](../docs/en/ch07-evaluating-rag.md) / [Ch 10](../docs/en/ch10-human-review-interfaces.md) |
| **07** | **Multi-Turn Copilot & Long-Term Memory Agent**<br>聊到第 8 轮忘掉开头约束，或跨会话记串/污染记忆 | Single-turn compression diagnostic + turn-bucket decay curves + 4D memory & perturbation suite | [English](en/07-multiturn-and-memory-agent.md) · [中文](zh/07-multiturn-and-memory-agent.md) | [Ch 6](../docs/en/ch06-multiturn-conversations.md) · [`05_multiturn_rag_diagnostics.py`](../examples/05_multiturn_rag_diagnostics.py) |
| **08** | **Browser & GUI Computer-Use Agent**<br>DOM 改版失效、弹窗死循环、网页隐藏注入与高危误点 | Replayable DOM sandbox + world-state milestone postconditions + `< 1ms` irreversible-click gate | [English](en/08-browser-and-gui-automation-agent.md) · [中文](zh/08-browser-and-gui-automation-agent.md) | [Ch 8](../docs/en/ch08-tool-use-and-agents.md) / [Ch 9](../docs/en/ch09-cicd-and-monitoring.md) / [Ch 10](../docs/en/ch10-human-review-interfaces.md) |
| **09** | **Multi-Agent Orchestrator (Planner–Worker–Verifier)**<br>Token 翻 5 倍效果却不如单 Agent，错误逐级传声放大 | Mandatory single-agent baseline + Pydantic handoff contracts + counterfactual oracle & Verifier net-flip | [English](en/09-multi-agent-orchestration.md) · [中文](zh/09-multi-agent-orchestration.md) | [Ch 2](../docs/en/ch02-llm-and-eval-basics.md) / [Ch 8](../docs/en/ch08-tool-use-and-agents.md) / [Ch 12](../docs/en/ch12-improving-agents.md) |
| **10** | **High-Traffic Agent Cost & Latency Slash (-60%+)**<br>日耗 \$5,000 要砍半且证明精度不掉，口头自信度失灵 | Static prefix KV caching (`-78.55%` input) + offline `logprobs`-calibrated Model Cascade (`96.8%` parity) | [English](en/10-cost-latency-model-cascade.md) · [中文](zh/10-cost-latency-model-cascade.md) | [Ch 12](../docs/en/ch12-improving-agents.md) · [Sim #3](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-3) |

---

## How These Playbooks Connect to the 12-Chapter Monograph

- **Fast Track (You are here)**: Grab a concrete evaluation blueprint for your domain in **3–5 minutes**, copy the production scorecard, and avoid fatal anti-patterns.
- **Deep Track ([Main Repository README](../README.md) · [中文主门面](../README.zh-CN.md))**: Master the underlying mathematical derivations (Cohen's $\kappa$, Krippendorff's $\alpha$, Rogan-Gladen prevalence correction, Bootstrap 95% CIs, graded NDCG@k, Tukey $1.5 \times \text{IQR}$ fences, and `logprobs` cascade thresholds) in the 12-chapter Print PDF, EPUB 3.0, and `< 2s` offline Python lab suite.
