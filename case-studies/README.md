# Field Case Playbooks · AI Agent 评估工程实证案例库

**[English Playbooks (`case-studies/en/`)](en/README.md) | [中文实战案例库 (`case-studies/zh/`)](zh/README.md) | [Live Interactive Case Explorer (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/)**

> **Master the Complete Evaluation Engineering System Through 10 Empirical Production Blueprints**
> Every playbook is anchored in **published peer-reviewed benchmarks, legal rulings, or official engineering postmortems**—never invented hypothetical problems. Together, the 10 cases map onto the entire **Analyze → Measure → Improve & Guard** evaluation lifecycle, pairing a verified failure mechanism with runnable Python 3.12 assertions and copy-paste launch gates.
>
> **用 10 个有据可查的工程实证切口，快速打通 AI Agent 评估工程完整体系**
> 拒绝凭空想象“假问题”：本目录每篇案例均锚定公开学术基准、司法判例或一线大厂工程复盘（如 Spider 2.0、Uber QueryGPT、Stanford RegLab、BFCL、SWE-bench、UC Berkeley MAST 等），按 **“Analyze 误差定界 → Measure 分层量化 → Improve 生产护栏与降本”** 串联起评估工程的十大核心方法论支柱。

---

## 10 Empirical Production Scenarios & System Coordinates · 十大实证场景与方法论坐标

| # | Scenario (English · 简体中文) | Evaluation Engineering Pillar | Documented Empirical Evidence | Read Playbook |
| :-: | :--- | :--- | :--- | :--- |
| **01** | **Text-to-SQL & Data Analyst Agent**<br>数据分析与 Text-to-SQL Agent | **Pillar 01**: Sandboxed Result-Set Invariants & Adversarial Fixtures ([Ch 1](../docs/en/ch01-introduction.md), [Ch 5](../docs/en/ch05-automated-evaluators.md)) | **Spider 2.0** (ICLR 2025, `15%–21%` enterprise pass rate) · **Uber `QueryGPT`** (2024) | [English](en/01-text-to-sql-and-data-agent.md) · [中文](zh/01-text-to-sql-and-data-agent.md) |
| **02** | **Customer Refund & Write-Action Agent**<br>客服售后与资金写操作 Agent | **Pillar 02**: Host Offloading, Split Binary Rubrics ($\kappa > 0.80$) & Rogan-Gladen 95% CI ([Ch 4](../docs/en/ch04-collaborative-evaluation.md), [Ch 5](../docs/en/ch05-automated-evaluators.md)) | ***Moffatt v. Air Canada*** (`2024 BCCRT 149`) · **RLHF Sycophancy** (ICLR 2024) | [English](en/02-refund-and-action-agent.md) · [中文](zh/02-refund-and-action-agent.md) |
| **03** | **Enterprise RAG Knowledge Assistant**<br>企业知识库 RAG 四象限定责 | **Pillar 03**: 4-Quadrant Decoupled Attribution, Graded `NDCG@k` & Context Swapping ([Ch 7](../docs/en/ch07-evaluating-rag.md)) | **Stanford RegLab Legal RAG Audit** (`17%–33%` hallucination) · **LegalBench-RAG** | [English](en/03-enterprise-rag-attribution.md) · [中文](zh/03-enterprise-rag-attribution.md) |
| **04** | **Multi-Step MCP & 40+ Tool Agent**<br>多步 MCP 与 40+ 工具编排 Agent | **Pillar 04**: Tool Allowlist Scoping, 4-Stage Audit & **6×6 State-Transition Heatmap** ([Ch 8](../docs/en/ch08-tool-use-and-agents.md)) | **Berkeley `BFCL`** (ICML 2025) · **Microsoft MCP Tool-Space Interference** (2025) · **τ-bench** | [English](en/04-mcp-multistep-tool-agent.md) · [中文](zh/04-mcp-multistep-tool-agent.md) |
| **05** | **Coding & Multi-File Refactoring Agent**<br>Coding 与多文件代码重构 Agent | **Pillar 05**: Immutable Held-Out `F2P`/`P2P` Sandboxes & AST/SAST Static Gates ([Ch 5](../docs/en/ch05-automated-evaluators.md), [Ch 8](../docs/en/ch08-tool-use-and-agents.md)) | **SWE-bench Reward-Hacking Audits** (Anthropic / METR) · **UTBoost** (ACL 2025) | [English](en/05-coding-and-refactoring-agent.md) · [中文](zh/05-coding-and-refactoring-agent.md) |
| **06** | **Deep Research & Long-Document Agent**<br>长文档 Deep Research 与引文核验 | **Pillar 06**: Atomic-Claim NLI Entailment, Multi-Depth Recall & 30s Dual-Pane UI ([Ch 7](../docs/en/ch07-evaluating-rag.md), [Ch 10](../docs/en/ch10-human-review-interfaces.md)) | ***Lost in the Middle*** (Liu et al., TACL 2024) · **Princeton `ALCE`** (EMNLP 2023) | [English](en/06-deep-research-long-doc-agent.md) · [中文](zh/06-deep-research-long-doc-agent.md) |
| **07** | **Multi-Turn Copilot & Long-Term Memory**<br>多轮对话与跨会话长期记忆助手 | **Pillar 07**: Single-Turn Compression Diagnostics & 4D Memory Lifecycle Suite ([Ch 6](../docs/en/ch06-multiturn-conversations.md)) | **MSFT/Salesforce Multi-Turn Study** (`200k+` chats, `-39%` drop) · **LongMemEval** (ICLR 2025) | [English](en/07-multiturn-and-memory-agent.md) · [中文](zh/07-multiturn-and-memory-agent.md) |
| **08** | **Browser & GUI Computer-Use Agent**<br>浏览器与 GUI 自动化操作 Agent | **Pillar 08**: Replayable DOM Sandboxes, World-State Postconditions & Click Interlocks ([Ch 8](../docs/en/ch08-tool-use-and-agents.md), [Ch 9](../docs/en/ch09-cicd-and-monitoring.md)) | **WebArena** (ICLR 2024) · **OSWorld** (NeurIPS 2024) · **Indirect DOM Injection** (Greshake et al.) | [English](en/08-browser-and-gui-automation-agent.md) · [中文](zh/08-browser-and-gui-automation-agent.md) |
| **09** | **Multi-Agent Orchestrator (`Planner–Worker`)**<br>多智能体协同编排系统 | **Pillar 09**: Mandatory Single-Agent Baseline, Typed Handoffs & Step-Oracle Audit ([Ch 2](../docs/en/ch02-llm-and-eval-basics.md), [Ch 12](../docs/en/ch12-improving-agents.md)) | **UC Berkeley `MAST`** (NeurIPS 2025, `1,642` traces, `41%–86.7%` failure rate) | [English](en/09-multi-agent-orchestration.md) · [中文](zh/09-multi-agent-orchestration.md) |
| **10** | **High-Traffic Agent Cost Slash (`-60%+`)**<br>高并发 Agent 推理降本 60%+ 实战 | **Pillar 10**: Static-Prefix KV Cache Audit & Offline `logprobs`-Calibrated Cascades ([Ch 12](../docs/en/ch12-improving-agents.md)) | **Stanford `FrugalGPT`** (TMLR 2024) · **LMSYS `RouteLLM`** (ICLR 2025) · **Tian et al.** | [English](en/10-cost-latency-model-cascade.md) · [中文](zh/10-cost-latency-model-cascade.md) |

---

## Two-Track Learning Path · 双轨学习路径

- **Fast Track (You are here)**: Master all 10 pillars of Evaluation Engineering through concrete industry failure patterns in **3–5 minutes per case**, copy the Python 3.12 deterministic evaluators, and deploy the Section 4 production launch scorecards.
- **Deep Track ([Main Repository README](../README.md) · [中文主门面](../README.zh-CN.md))**: Study the complete mathematical derivations, 18 vector architecture diagrams, 3 browser simulators, and `< 2s` deterministic Python lab suite across the 12-chapter Print PDF and EPUB 3.0 monograph.
