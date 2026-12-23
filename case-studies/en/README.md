# AI Agent Evaluation Case Studies: 10 Practical Production Blueprints

**[<- Back to Main Repository README](../../README.md) · [简体中文实战案例集](../zh/README.md) · [Open Online Case Reader (Web)](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/)**

While the 12-chapter monograph develops the complete methodological and statistical foundations of evaluation engineering, engineers and architects often want to start from a concrete production problem they are solving today.

Each case study below is a **complete, standalone engineering tutorial requiring zero prior reading of the 12-chapter book**. Every concept is explained from first principles in plain language, walking through a clear analytical arc: **1. How the Failure Happens in Practice → 2. Why Instinctive Evaluation Shortcuts Fall Short → 3. Thinking Through and Building the Evaluation Architecture (with runnable Python 3.12 code) → 4. Reference Checklist & Methodology Takeaway**.

---

## Ten Production Scenarios

| # | Scenario | Core Evaluation Question | Core Analytical Approach | Related Chapters |
| :-: | :--- | :--- | :--- | :--- |
| **01** | [**Text-to-SQL & Data Analyst Agents**](01-text-to-sql-and-data-agent.md) | How do you catch 2x metric inflation from join fan-out or missing status filters when every query executes cleanly? | Read-only SQL safety gate + edge-case test-DB result comparison + Pass/Fail ambiguity check | [Ch 1](../../docs/en/ch01-introduction.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **02** | [**Customer Refund & Write-Action Agents**](02-refund-and-action-agent.md) | How do you prevent social-engineered unauthorized payouts while keeping refusals accurate and empathetic? | Move eligibility & caps into backend Python + split into two simple Pass/Fail checks + judge-error adjustment | [Ch 4](../../docs/en/ch04-collaborative-evaluation.md) · [Ch 5](../../docs/en/ch05-automated-evaluators.md) |
| **03** | [**Enterprise RAG Knowledge Assistants**](03-enterprise-rag-attribution.md) | When answers blend valid clauses with outdated ones, how do you separate retrieval misses from model grounding errors? | 2×2 retrieval-vs-generation blame table + version-aware ranking checks + fake-number fact-swapping tests | [Ch 7](../../docs/en/ch07-evaluating-rag.md) |
| **04** | [**Multi-Step MCP & Tool-Calling Workflows**](04-mcp-multistep-tool-agent.md) | When multi-tool workflows stall at 60% success across 40+ endpoints, how do you pinpoint the exact bottleneck? | Prune tool list in backend code + lock remote schema hashes + count only the first broken step transition | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **05** | [**Coding & Multi-File Refactoring Agents**](05-coding-and-refactoring-agent.md) | How do you stop coding agents from passing CI by weakening unit tests, introducing vulnerabilities, or breaking layering? | Clean read-only test restoration + AST security & layering checks + helper-reuse check + edit-loop early stop | [Ch 5](../../docs/en/ch05-automated-evaluators.md) · [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) |
| **06** | [**Deep Research & Long-Document Synthesis**](06-deep-research-long-doc-agent.md) | How do you verify citation accuracy and catch middle-of-document omissions across 3,000-word reports at scale? | Sentence-level number/exception check + 300-word local-span verification + start/middle/end recall probes | [Ch 7](../../docs/en/ch07-evaluating-rag.md) · [Ch 10](../../docs/en/ch10-human-review-interfaces.md) |
| **07** | [**Multi-Turn Copilots & Long-Term Memory**](07-multiturn-and-memory-agent.md) | Why do agents nail 2-turn demos yet forget early bans by turn 8 or save temporary settings as permanent habits? | Single-turn compression diagnostic + turn-length bucketing + 4-stage memory write/reject/overwrite/expiry checks | [Ch 6](../../docs/en/ch06-multiturn-conversations.md) |
| **08** | [**Browser & GUI Automation Agents**](08-browser-and-gui-automation-agent.md) | How do you evaluate dynamic web workflows without brittle CSS selectors, and guard against hidden text & risky clicks? | Local web snapshot sandbox + backend DB end-state check + strip hidden DOM nodes & pre-click approval gate | [Ch 8](../../docs/en/ch08-tool-use-and-agents.md) · [Ch 9](../../docs/en/ch09-cicd-and-monitoring.md) |
| **09** | [**Multi-Agent Orchestration Systems**](09-multi-agent-orchestration.md) | When splitting a task across 4 agents multiplies token spend 5x without lifting accuracy, how do you find who hurts? | Strong single-agent baseline + typed handoff constraint fields + Verifier rescued-minus-spoiled accounting | [Ch 2](../../docs/en/ch02-llm-and-eval-basics.md) · [Ch 12](../../docs/en/ch12-improving-agents.md) |
| **10** | [**Reducing Agent Inference Cost & Latency**](10-cost-latency-model-cascade.md) | How do you cut inference spend by 60%+ while proving objectively that production quality has not regressed? | Pin static prompt prefix for caching + calibrate routing on offline token probabilities + daily shadow audits | [Ch 12](../../docs/en/ch12-improving-agents.md) |

---

## How to Use These Case Studies

- **Solving an Immediate Production Problem**: Jump directly to the scenario closest to your system, adapt the Section 3 Python evaluator into your CI suite, and calibrate thresholds from the Section 4 reference table.
- **Building a Complete Mental Model**: Reading Cases `01 -> 02 -> 03 -> 04 -> 09 -> 10` in order connects deterministic invariants, binary rubric design, RAG attribution, multi-step tool diagnostics, multi-agent trade-offs, and cost optimization into one cohesive workflow.
