# AI Agent Evaluation Engineering — 10 Empirical Field Case Playbooks

**[<- Back to Main Repository README](../../README.md) · [简体中文实战案例库](../zh/README.md) · [Open Interactive Case Explorer (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/)**

> **Why These 10 Playbooks Build Systematic Evaluation Mastery Fast**
> 1. **Zero Invented Problems — 100% Grounded in Published Industry Evidence**: Every scenario is anchored in peer-reviewed benchmarks, legal rulings, or production engineering postmortems (*Spider 2.0*, Uber *QueryGPT*, *Moffatt v. Air Canada*, Stanford RegLab Legal RAG Audit, *BFCL*, *SWE-bench* reward-hacking audits, *Lost in the Middle*, *ALCE*, *WebArena*, UC Berkeley *MAST*, and *RouteLLM*).
> 2. **10 Scenarios = Complete Evaluation Engineering Curriculum**: Each playbook teaches one foundational pillar across **Analyze → Measure → Improve & Guard**, giving developers and AI Agent Architects both immediate production blueprints and a cohesive mental model of the entire discipline.

---

## 10 Empirical Scenarios & Evaluation Engineering Coordinates

| # | Production Scenario | Evaluation Engineering Pillar | Empirical Industry Evidence | Monograph Deep Dive |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL & Data Analyst Agents**](01-text-to-sql-and-data-agent.md) | **Pillar 01**: Sandboxed Result-Set Invariants & Adversarial Fixtures | **Spider 2.0** (ICLR 2025, `15%–21%` enterprise pass rate) · **Uber `QueryGPT`** | [Ch 1](../../docs/en/ch01-introduction.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **02** | [**Customer Refund & State-Mutating Agents**](02-refund-and-action-agent.md) | **Pillar 02**: Host Offloading, Split Binary Rubrics ($\kappa > 0.80$) & Rogan-Gladen CI | ***Moffatt v. Air Canada*** (`2024 BCCRT 149`) · **RLHF Sycophancy** (ICLR 2024) | [Ch 4](../../docs/en/ch04-collaborative-evaluation.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **03** | [**Enterprise RAG Knowledge Assistants**](03-enterprise-rag-attribution.md) | **Pillar 03**: 4-Quadrant Decoupled Attribution, Graded `NDCG@k` & Context Swapping | **Stanford RegLab Legal RAG Study** (`17%–33%` hallucinations) · **LegalBench-RAG** | [Ch 7](../../docs/en/ch07-evaluating-rag.md) |
| **04** | [**Multi-Step MCP & 40+ Tool Workflows**](04-mcp-multistep-tool-agent.md) | **Pillar 04**: Allowlist Scoping, 4-Stage Audit & **6×6 State-Transition Heatmap** | **Berkeley `BFCL`** (ICML 2025) · **MSFT MCP Tool-Space Interference** · **τ-bench** | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **05** | [**Coding & Multi-File Refactoring Agents**](05-coding-and-refactoring-agent.md) | **Pillar 05**: Immutable Held-Out `F2P`/`P2P` Sandboxes & AST/SAST Static Gates | **SWE-bench Reward-Hacking Audits** (Anthropic / METR) · **UTBoost** (ACL 2025) | [Ch 5](../../docs/en/ch05-automated-evaluators.md) · [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **06** | [**Deep Research & Long-Document Agents**](06-deep-research-long-doc-agent.md) | **Pillar 06**: Atomic-Claim NLI Entailment, Multi-Depth Recall & 30s Dual-Pane UI | ***Lost in the Middle*** (TACL 2024) · **Princeton `ALCE`** (EMNLP 2023) | [Ch 7](../../docs/en/ch07-evaluating-rag.md) · [Ch 10](../../docs/en/ch10-human-review-interfaces.md) |
| **07** | [**Multi-Turn Copilots & Long-Term Memory**](07-multiturn-and-memory-agent.md) | **Pillar 07**: Single-Turn Compression Diagnostics & 4D Memory Lifecycle Suite | **MSFT/Salesforce Multi-Turn Study** (`200k+` chats, `-39%` drop) · **LongMemEval** | [Ch 6](../../docs/en/ch06-multiturn-conversations.md) |
| **08** | [**Browser & GUI Computer-Use Agents**](08-browser-and-gui-automation-agent.md) | **Pillar 08**: Replayable DOM Sandboxes, World-State Postconditions & Click Gates | **WebArena** (ICLR 2024) · **OSWorld** (NeurIPS 2024) · **Indirect DOM Injection** | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) · [Ch 9](../../docs/en/ch09-cicd-and-monitoring.md) |
| **09** | [**Multi-Agent Orchestrators (`Planner–Worker`)**](09-multi-agent-orchestration.md) | **Pillar 09**: Mandatory Single-Agent Baseline, Typed Handoffs & Step-Oracle Audit | **UC Berkeley `MAST`** (NeurIPS 2025, `1,642` traces, `41%–86.7%` failure rate) | [Ch 2](../../docs/en/ch02-llm-and-eval-basics.md) · [Ch 12](../../docs/en/ch12-improving-agents.md) |
| **10** | [**Slashing Agent Inference Spend by 60%+**](10-cost-latency-model-cascade.md) | **Pillar 10**: Static-Prefix KV Cache Audit & Offline `logprobs`-Calibrated Cascades | **Stanford `FrugalGPT`** (TMLR 2024) · **LMSYS `RouteLLM`** · **Tian et al.** | [Ch 12](../../docs/en/ch12-improving-agents.md) |

---

## Suggested Workflows

1. **Shipping a Production Eval Harness**: Open the playbook matching your architecture, adapt the **Section 3 Python 3.12 deterministic assertion** into your CI suite, and paste the **Section 4 Production Scorecard** into your engineering review doc.
2. **30-Minute Systematic Evaluation Crash Course**: Read Cases `01 -> 02 -> 03 -> 04 -> 09 -> 10` to internalize deterministic invariants, calibrated binary judges, decoupled RAG attribution, 2D tool transition heatmaps, multi-agent ROI baselines, and calibrated cascades.
3. **Offline Verification**: Run `make labs` at the repository root (`< 2s` offline, zero API keys) or launch the [Live English Interactive Monograph](https://zhangyuting.github.io/ai-agent-evals-handbook/en/) to test the three interactive statistical simulators.
