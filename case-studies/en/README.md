# AI Agent Evaluation Engineering — 10 Production Field Case Playbooks

**[<- Back to Main Repository README](../../README.md) · [简体中文实战案例库](../zh/README.md) · [Open Interactive Case Explorer (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/)**

> **Why These 3-Minute Battle Cards Exist**
> The 12-chapter monograph builds your deep statistical and architectural foundation—error analysis, inter-annotator reliability, Rogan-Gladen bias correction, and calibrated cascades. In Monday-morning incident reviews or **Staff / AI Agent Architect system-design interviews**, however, you often need a concrete, end-to-end evaluation blueprint for a specific agent pattern in **under five minutes**.
>
> Each playbook below dissects one high-frequency production scenario in five sharp beats: **1. Silent Production Failure Trace → 2. Three Fatal Evaluation Anti-Patterns → 3. Three-Stage Layered Blueprint (with runnable Python 3.12 deterministic assertions) → 4. Copy-Paste Production Scorecard & Launch Gates → 5. Staff-Level Interview Clincher**.

---

## Scenario & Architect Interview Quick-Jump Matrix

| # | Production Scenario | Classic Interview / Architecture Review Prompt | Core Blueprint & Gate | Monograph Deep Dive |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL & Data Analyst Agents**](01-text-to-sql-and-data-agent.md) | *"Every generated SQL query executes cleanly in 40 ms—how do you catch silent 2.3x metric inflation from join fan-out or missing filters?"* | Read-only AST gate + seeded fixture DB result-set invariants + ambiguity clarification judge | [Ch 1](../../docs/en/ch01-introduction.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **02** | [**Customer Refund & State-Mutating Agents**](02-refund-and-action-agent.md) | *"How do you prevent social-engineered unauthorized refunds without turning the agent into a rigid refusal bot?"* | Host deterministic eligibility caps + split orthogonal rubrics ($\kappa > 0.80$) + Rogan-Gladen 95% CI gate | [Ch 4](../../docs/en/ch04-collaborative-evaluation.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **03** | [**Enterprise RAG Knowledge Assistants**](03-enterprise-rag-attribution.md) | *"Answers blend true clauses with hallucinations and retrieval vs. prompt teams blame each other—how do you settle attribution in one day?"* | 4-quadrant decoupled matrix + graded `NDCG@5` chunk grid search + Context Swapping grounding test | [Ch 7](../../docs/en/ch07-evaluating-rag.md) |
| **04** | [**Multi-Step MCP & 40+ Tool Workflow Agents**](04-mcp-multistep-tool-agent.md) | *"Your 40-tool agent stalls at 60% trajectory pass rate—how do you localize the exact bottleneck without reading 1,000 logs by hand?"* | `40 -> 6` least-privilege allowlist + 4-stage call audit + **6x6 2D State-Transition Failure Heatmap** | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **05** | [**Coding & Multi-File Refactoring Agents**](05-coding-and-refactoring-agent.md) | *"The coding agent turns CI green by weakening test assertions or duplicating helpers—how do you prevent reward hacking and architectural rot?"* | Hash-locked held-out tests (`F2P`/`P2P`) + AST/Semgrep static gates + scoped idiom binary judge | [Ch 5](../../docs/en/ch05-automated-evaluators.md) · [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **06** | [**Deep Research & Legal/Clinical Long-Doc Agents**](06-deep-research-long-doc-agent.md) | *"Each run synthesizes 15 documents into a 3,000-word report that takes 30 minutes for an expert to read—how do you verify citations and omissions at scale?"* | Span resolver + atomic claim NLI entailment + multi-depth key-clause recall + 30s dual-pane expert UI | [Ch 7](../../docs/en/ch07-evaluating-rag.md) · [Ch 10](../../docs/en/ch10-human-review-interfaces.md) |
| **07** | [**Multi-Turn Copilots & Long-Term Memory Agents**](07-multiturn-and-memory-agent.md) | *"It nails 2-turn demos, then drops hard constraints by turn 8 or poisons cross-session memory—how do you measure multi-turn decay?"* | Single-turn compression diagnostic + turn-bucket decay curves + 4D memory & perturbation suite | [Ch 6](../../docs/en/ch06-multiturn-conversations.md) |
| **08** | [**Browser & GUI Computer-Use Agents**](08-browser-and-gui-automation-agent.md) | *"Minor DOM changes break selectors, modals cause dead-loops, and hidden text hijacks clicks—how do you evaluate dynamic GUI agents safely?"* | Replayable DOM sandbox + world-state milestone postconditions + `< 1ms` irreversible-click gate | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) · [Ch 9](../../docs/en/ch09-cicd-and-monitoring.md) |
| **09** | [**Multi-Agent Orchestrators (Planner–Worker–Verifier)**](09-multi-agent-orchestration.md) | *"Splitting into 4 agents multiplied token spend 5x while accuracy stagnated—how do you prove multi-agent ROI and stop error amplification?"* | Mandatory single-agent baseline + Pydantic handoff contracts + counterfactual oracle & Verifier net-flip audit | [Ch 2](../../docs/en/ch02-llm-and-eval-basics.md) · [Ch 12](../../docs/en/ch12-improving-agents.md) |
| **10** | [**Slashing Agent Inference Spend by 60%+**](10-cost-latency-model-cascade.md) | *"Daily inference costs \$5,000 and leadership wants 60% savings with zero quality drop—why does verbalized confidence fail and how do you calibrate a cascade?"* | Static prefix KV caching (`-78.55%` input) + offline `logprobs`-calibrated Model Cascade (`96.8%` parity) | [Ch 12](../../docs/en/ch12-improving-agents.md) |

---

## Suggested Workflows

1. **Shipping a Production Eval Harness**: Open the playbook closest to your stack, copy the **Section 4 Production Scorecard** into your engineering design doc, and adapt the **Section 3 Python assertion snippet** into your CI suite.
2. **30-Minute Staff / Architect Interview Prep**: Read Cases `01 -> 04 -> 03 -> 02 -> 09 -> 10`, paying special attention to the opening **30-Second Executive Snapshot** and closing **Staff-Level Clincher**.
3. **Empirical Verification**: Run `make labs` at the repository root (`< 2s` offline, zero API keys) or launch the [Live English Interactive Monograph](https://zhangyuting.github.io/ai-agent-evals-handbook/en/) to explore the three interactive statistical simulators.
