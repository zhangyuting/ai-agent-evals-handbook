# Production Case Studies · AI Agent 评估实战案例集

**[English Case Studies (`case-studies/en/`)](en/README.md) | [中文实战案例集 (`case-studies/zh/`)](zh/README.md) | [Online Reader (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/)**

Ten standalone, zero-prerequisite production tutorials examining real-world AI agent workflows where quality defects hide behind normal HTTP `200 OK` responses. You do **not** need to read the 12-chapter book first: every case explains its concepts from first principles in plain language, walks through the analytical reasoning step by step, and provides runnable Python 3.12 evaluation code.

十篇**完全独立、无需先读完十二章专著**的实战教程。每篇聚焦一类真实落地中最容易“暗中出错”的 Agent 场景，不冒未经解释的术语黑话，从故障成因、常见测法盲区一路讲到完整拆解思路与 Python 3.12 参考代码，读完一篇即可带走一套可迁移的评估方法论。

---

## Ten Production Scenarios · 十个真实业务场景目录

| # | Scenario · 业务场景 | Core Evaluation Approach · 核心评估思路 | Read Case Study | Related Chapters |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **Text-to-SQL & Data Analyst Agents**<br>Text-to-SQL 与数据分析 Agent | Read-only AST check + seeded test-database result-set comparison + binary ambiguity judge | [English](en/01-text-to-sql-and-data-agent.md) · [中文](zh/01-text-to-sql-and-data-agent.md) | [Ch 1](../docs/en/ch01-introduction.md) · [Ch 3](../docs/en/ch03-error-analysis.md) · [Ch 5](../docs/en/ch05-automated-evaluators.md) |
| **02** | **Customer Refund & Write-Action Agents**<br>客服售后与资金写操作 Agent | Host-code eligibility & amount caps + split orthogonal binary judges + 95% CI lower-bound gate | [English](en/02-refund-and-action-agent.md) · [中文](zh/02-refund-and-action-agent.md) | [Ch 4](../docs/en/ch04-collaborative-evaluation.md) · [Ch 5](../docs/en/ch05-automated-evaluators.md) · [Ch 9](../docs/en/ch09-cicd-and-monitoring.md) |
| **03** | **Enterprise RAG Knowledge Assistants**<br>企业知识库 RAG 问答系统 | Decoupled retrieval (`NDCG@5`) vs. generation faithfulness matrix + context-swapping tests | [English](en/03-enterprise-rag-attribution.md) · [中文](zh/03-enterprise-rag-attribution.md) | [Ch 7](../docs/en/ch07-evaluating-rag.md) · [`05_multiturn_rag_diagnostics.py`](../examples/05_multiturn_rag_diagnostics.py) |
| **04** | **Multi-Step MCP & Tool-Calling Workflows**<br>多步 MCP 与多工具编排 Agent | Least-privilege tool scoping + 4-stage call checks + 2D state-transition failure heatmap | [English](en/04-mcp-multistep-tool-agent.md) · [中文](zh/04-mcp-multistep-tool-agent.md) | [Ch 8](../docs/en/ch08-tool-use-and-agents.md) · [`04_agent_tool_heatmap.py`](../examples/04_agent_tool_heatmap.py) |
| **05** | **Coding & Multi-File Refactoring Agents**<br>Coding 与多文件代码重构 Agent | Read-only held-out test sandboxes (`F2P`/`P2P`) + AST/static security gates + scoped idiom judge | [English](en/05-coding-and-refactoring-agent.md) · [中文](zh/05-coding-and-refactoring-agent.md) | [Ch 5](../docs/en/ch05-automated-evaluators.md) · [Ch 8](../docs/en/ch08-tool-use-and-agents.md) · [Ch 11](../docs/en/ch11-trace-data-analysis.md) |
| **06** | **Deep Research & Long-Document Synthesis**<br>长文档分析与 Deep Research Agent | Citation span verification + atomic-claim entailment checks + multi-depth clause recall + dual-pane review UI | [English](en/06-deep-research-long-doc-agent.md) · [中文](zh/06-deep-research-long-doc-agent.md) | [Ch 7](../docs/en/ch07-evaluating-rag.md) · [Ch 10](../docs/en/ch10-human-review-interfaces.md) |
| **07** | **Multi-Turn Copilots & Long-Term Memory**<br>多轮对话与跨会话记忆助手 | Single-turn compression baseline + turn-bucket decay tracking + 4D memory lifecycle tests | [English](en/07-multiturn-and-memory-agent.md) · [中文](zh/07-multiturn-and-memory-agent.md) | [Ch 6](../docs/en/ch06-multiturn-conversations.md) · [`05_multiturn_rag_diagnostics.py`](../examples/05_multiturn_rag_diagnostics.py) |
| **08** | **Browser & GUI Automation Agents**<br>浏览器与 GUI 自动化操作 Agent | Deterministic DOM snapshot sandboxes + backend end-state assertions + irreversible-action confirmation gates | [English](en/08-browser-and-gui-automation-agent.md) · [中文](zh/08-browser-and-gui-automation-agent.md) | [Ch 8](../docs/en/ch08-tool-use-and-agents.md) · [Ch 9](../docs/en/ch09-cicd-and-monitoring.md) |
| **09** | **Multi-Agent Orchestration Systems**<br>多智能体协同系统（Planner-Worker） | Tuned single-agent baseline + typed Pydantic handoff contracts + step-replacement & verifier net-gain checks | [English](en/09-multi-agent-orchestration.md) · [中文](zh/09-multi-agent-orchestration.md) | [Ch 2](../docs/en/ch02-llm-and-eval-basics.md) · [Ch 8](../docs/en/ch08-tool-use-and-agents.md) · [Ch 12](../docs/en/ch12-improving-agents.md) |
| **10** | **Reducing Agent Inference Cost & Latency**<br>高并发线上 Agent 推理降本与提速 | Static-prefix KV cache auditing + offline `logprobs`-calibrated model cascades | [English](en/10-cost-latency-model-cascade.md) · [中文](zh/10-cost-latency-model-cascade.md) | [Ch 12](../docs/en/ch12-improving-agents.md) · [`06_prod_guardrails_cascade.py`](../examples/06_prod_guardrails_cascade.py) |

---

## Relationship to the 12-Chapter Monograph

- **Case Studies (You are here)**: Start from a concrete business problem you are facing right now, understand why it happens, and apply a tested three-layer evaluation blueprint immediately.
- **12-Chapter Monograph ([Main README](../README.md) · [中文首页](../README.zh-CN.md))**: Study the complete statistical foundations, 18 vector architecture diagrams, 3 browser simulators, and 6 deterministic Python labs across Print PDF, EPUB 3.0, and Web HTML.
