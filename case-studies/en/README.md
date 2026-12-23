# AI Agent Evaluation Case Studies: 10 Practical Production Blueprints

**[<- Back to Main Repository README](../../README.md) · [简体中文实战案例集](../zh/README.md) · [Open Online Case Reader (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/)**

While the 12-chapter monograph develops the complete methodological and statistical foundations of evaluation engineering, engineers and architects often want to start from a concrete production problem they are solving today.

Each case study below examines one high-frequency enterprise agent workflow in a clear, step-by-step arc: **1. How the Failure Happens in Practice → 2. Why Common Evaluation Shortcuts Fall Short → 3. A Three-Step Evaluation Blueprint (with runnable Python 3.12 code) → 4. Reference Metrics & Architect's Takeaway**.

---

## Ten Production Scenarios

| # | Scenario | Core Evaluation Question | Practical Blueprint | Related Chapters |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL & Data Analyst Agents**](01-text-to-sql-and-data-agent.md) | How do you catch 2x metric inflation from join fan-out or missing status filters when every query executes cleanly? | Read-only AST gate + seeded test-DB result-set comparison + ambiguity clarification binary judge | [Ch 1](../../docs/en/ch01-introduction.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **02** | [**Customer Refund & Write-Action Agents**](02-refund-and-action-agent.md) | How do you prevent social-engineered unauthorized payouts while keeping refusals accurate and empathetic? | Move eligibility & caps to host code + split orthogonal binary judges + 95% CI lower-bound gate | [Ch 4](../../docs/en/ch04-collaborative-evaluation.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **03** | [**Enterprise RAG Knowledge Assistants**](03-enterprise-rag-attribution.md) | When answers blend valid clauses with hallucinations, how do you separate retrieval misses from model grounding errors? | 4-quadrant retrieval vs. generation matrix + graded `NDCG@5` chunk search + context-swapping test | [Ch 7](../../docs/en/ch07-evaluating-rag.md) |
| **04** | [**Multi-Step MCP & Tool-Calling Workflows**](04-mcp-multistep-tool-agent.md) | When multi-tool workflows stall at 60% success across 40+ endpoints, how do you pinpoint the exact bottleneck? | Least-privilege tool allowlist + 4-stage call checks + 2D state-transition failure heatmap | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **05** | [**Coding & Multi-File Refactoring Agents**](05-coding-and-refactoring-agent.md) | How do you stop coding agents from passing CI by weakening unit tests, swallowing exceptions, or breaking layering? | Immutable held-out test sandboxes (`F2P`/`P2P`) + AST/static security gates + scoped idiom judge | [Ch 5](../../docs/en/ch05-automated-evaluators.md) · [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **06** | [**Deep Research & Long-Document Synthesis**](06-deep-research-long-doc-agent.md) | How do you verify citation accuracy and catch middle-of-document omissions across 3,000-word reports at scale? | Span resolver + atomic-claim support verification + multi-depth key-fact recall + dual-pane review UI | [Ch 7](../../docs/en/ch07-evaluating-rag.md) · [Ch 10](../../docs/en/ch10-human-review-interfaces.md) |
| **07** | [**Multi-Turn Copilots & Long-Term Memory**](07-multiturn-and-memory-agent.md) | Why do agents nail 2-turn demos yet forget early constraints by turn 8 or serve stale cross-session memories? | Single-turn compression diagnostic + turn-bucket decay curves + 4D memory lifecycle checks | [Ch 6](../../docs/en/ch06-multiturn-conversations.md) |
| **08** | [**Browser & GUI Automation Agents**](08-browser-and-gui-automation-agent.md) | How do you evaluate dynamic web workflows reliably without brittle CSS selectors, and guard irreversible clicks? | Replayable DOM sandboxes + backend end-state assertions + irreversible-action confirmation gates | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) · [Ch 9](../../docs/en/ch09-cicd-and-monitoring.md) |
| **09** | [**Multi-Agent Orchestration Systems**](09-multi-agent-orchestration.md) | When splitting a task across 4 agents multiplies token spend without lifting accuracy, how do you audit node ROI? | Tuned single-agent baseline + typed Pydantic handoff contracts + step-replacement & verifier net-gain checks | [Ch 2](../../docs/en/ch02-llm-and-eval-basics.md) · [Ch 12](../../docs/en/ch12-improving-agents.md) |
| **10** | [**Reducing Agent Inference Cost & Latency**](10-cost-latency-model-cascade.md) | How do you cut inference spend by 60%+ while proving statistically that production quality has not regressed? | Static-prefix KV cache auditing + offline `logprobs`-calibrated model cascades | [Ch 12](../../docs/en/ch12-improving-agents.md) |

---

## How to Use These Case Studies

- **Solving an Immediate Production Problem**: Jump directly to the scenario closest to your system, adapt the Section 3 Python evaluator into your CI suite, and calibrate thresholds from the Section 4 reference table.
- **Building a Complete Mental Model**: Reading Cases `01 -> 02 -> 03 -> 04 -> 09 -> 10` in order connects deterministic invariants, binary rubric design, RAG attribution, multi-step tool diagnostics, multi-agent trade-offs, and cost optimization into one cohesive workflow.
