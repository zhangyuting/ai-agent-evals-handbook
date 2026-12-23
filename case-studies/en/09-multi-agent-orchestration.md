# Case 09 | Multi-Agent Orchestrators (Planner–Worker–Verifier): Proving Multi-Agent ROI and Stopping Error Amplification

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/09-multi-agent-orchestration.md)

> **30-Second Executive Snapshot**
>
> - **Category**: `Multi-Turn & Multi-Agent · Multi-Agent Crews · Handoff Contracts & Counterfactual Ablation`
> - **Production Constraint**: 4-agent orchestration graph (`Planner` -> `Retriever` -> `Executor` -> `Verifier`) handling enterprise SLA remediation under a 12-second p95 latency ceiling and strict unit economics, where uncontrolled delegation inflates token spend `4.8x` and p95 latency `3.5x`.
> - **The Classic Interview / Architecture Review Prompt**: *"An engineering squad replaced our single agent with a 4-agent Planner–Retriever–Executor–Verifier crew. Token spend jumped 4.8x and p95 latency hit 19 seconds, yet end-to-end accuracy barely moved from 74% to 75%. How do you prove whether multi-agent orchestration is justified, isolate which sub-agent limits the ceiling, and verify that the Verifier agent isn't corrupting valid answers?"*
> - **Core Architectural Thesis**: Require every multi-agent topology to beat an equally tuned **Single-Agent + deterministic workflow baseline** on Rogan-Gladen 95% confidence intervals per dollar and second, enforce lossless Pydantic handoff contracts across edges, isolate sub-agent ceilings via **Oracle Handoff Counterfactual Ablation**, and retain a `Verifier` agent only when its audited **Net-Flip Rate** (`Fail->Pass` minus `Pass->Fail`) is strictly positive.

---

## 1. Anatomy of a Production Failure: Why "Working" Agents Fail Silently

Splitting one prompt into four role-playing personas feels like clean microservice design, yet prose inter-agent handoffs act like a lossy game of telephone. Below is a staging trace where a 4-agent SLA remediation crew (`28,400` tokens, `18.6 s` latency) failed an enterprise payout audit that a single-agent workflow (`5,900` tokens, `5.3 s`) solved cleanly:

```json
{
  "trace_id": "crew_sla_9042",
  "user_prompt": "Audit Oct SLA credit for EU-Central Platinum tenant T-440. Exclude scheduled maintenance MW-204 (45m) and cap payout at 25% of the Kafka streaming line item ($12,400).",
  "handoffs": [
    {"hop": 1, "edge": "Planner -> Retriever", "payload": "Fetch Oct outage metrics and SLA cap rules for Platinum tenant T-440 in EU-Central."},
    {"hop": 2, "edge": "Retriever -> Executor", "payload": "Raw Kafka downtime: 72m. General Platinum cap: 30% monthly bill; Streaming addendum: 25%."},
    {"hop": 3, "edge": "Executor -> Planner", "status": "NEEDS_CLARIFICATION", "note": "Ping-pong #1: Missing invoice breakdown; requesting re-plan"},
    {"hop": 4, "edge": "Planner -> Executor", "note": "Ping-pong #2: Re-issued identical subtask without new tools (burned 11,200 tokens)"},
    {"hop": 5, "edge": "Executor -> Verifier", "draft_credit_usd": 3100.00, "note": "25% of $12,400 streaming line item (hit cap ceiling despite missing MW-204)"},
    {"hop": 6, "edge": "Verifier -> Executor", "verdict": "REJECT", "critique": "Payout looks aggressive; halve prorated window for conservative compliance -> $1,550.00"}
  ],
  "final_output_usd": 1550.00,
  "ground_truth_usd": 3100.00,
  "cost_vs_single_agent": "4.81x tokens (28,400 vs 5,900) | 3.51x latency (18.6s vs 5.3s) | Verdict: FAIL"
}
```

Three structural orchestration pathologies destroyed both unit economics and accuracy:

1. **Telephone-Game Constraint Loss**: At Hop 1, `Planner` paraphrased the user prompt into prose and dropped `exclude scheduled maintenance MW-204 (45m)`. Downstream workers cannot enforce rules omitted from their handoff packet.
2. **Zero-Evidence `Planner <-> Executor` Ping-Pong**: At Hops 3–4, `Executor` bounced an ambiguity back to `Planner`, which re-issued the same subtask without new tool outputs—multiplying token spend `4.8x`.
3. **Verifier Sycophancy & Toxic Corruption (`Pass -> Fail`)**: Prompted to *"critique compliance strictly"* without direct access to raw invoice JSON, `Verifier` invented a phantom flaw at Hop 6, pressuring `Executor` to overwrite a valid \$3,100.00 draft with an erroneous \$1,550.00 answer.

---

## 2. Three Common Evaluation Anti-Patterns

1. **Launching a multi-agent crew without an equally tuned Single-Agent + deterministic Python baseline ([Chapter 2](../../docs/en/ch02-llm-and-eval-basics.md))**: Teams routinely benchmark a newly tuned 4-agent crew against an untuned v0.1 single prompt, misattributing basic prompt fixes to "emergent multi-agent intelligence" while locking in permanent `3x–5x` latency and token taxes.
2. **Grading only final merged outputs without inter-agent handoff assertions**: When a 4-agent graph scores `75%` end-to-end, black-box scoring gives zero signal on which prompt broke first. Tuning `Executor` while `Planner` silently drops `20%` of user constraints at Hop 1 wastes weeks.
3. **Assuming an LLM `Verifier` or `Critic` monotonically improves accuracy**: Every fallible `Verifier` introduces two competing flips. Whenever false rejections on valid drafts (**Toxic Corruptions: `Pass -> Fail`**) equal or exceed true repairs on broken drafts (**Beneficial Fixes: `Fail -> Pass`**), adding a `Verifier` degrades accuracy while adding a full extra inference hop.

---

## 3. Step-by-Step Evaluation Blueprint: From Cold Start to Launch Gate

### Step 1: High-Coverage Test Synthesis & First-Failure Attribution (Analyze)

Stand up a **Single-Agent Equivalence Baseline** first: equip one frontier model call loop with the exact same refined rules, deterministic Python pre/post-checks, and authorized tools. Compare both architectures across 200 golden traces using Rogan-Gladen bias-corrected 95% confidence intervals ([Chapter 5](../../docs/en/ch05-automated-evaluators.md), [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)), normalizing lift against cost-per-resolved-task and p95 latency.

To isolate internal bottlenecks without guessing, run **Oracle Handoff Counterfactual Ablation**: replay failed crew traces while substituting human-verified *gold* `Planner` packets at the `Planner -> Executor` edge.
- Jumping from `75%` to `93%` under Oracle plans proves `Planner` decomposition and constraint forwarding own the error budget.
- Stalling at `77%` proves `Planner` is near ceiling and `Executor` tool usage or arithmetic is the true bottleneck.

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Binary Judges Second (Measure)

Replace prose handoffs with typed Pydantic envelopes carrying immutable user constraints, and compute the exact `Verifier` net-flip audit deterministically in Python 3.12:

```python
from pydantic import BaseModel, Field

class HandoffEnvelope(BaseModel):
    tenant_id: str
    region: str
    excluded_maintenance_ids: list[str] = Field(default_factory=list)
    cap_scope: str

def audit_handoff_and_verifier(
    intake: HandoffEnvelope, forwarded: HandoffEnvelope, pre_pass: list[bool], post_pass: list[bool]
) -> dict[str, float | bool]:
    lossless = (
        (intake.tenant_id, intake.region, intake.cap_scope) == (forwarded.tenant_id, forwarded.region, forwarded.cap_scope)
        and set(intake.excluded_maintenance_ids).issubset(forwarded.excluded_maintenance_ids)
    )
    n = max(len(pre_pass), 1)
    fixes = sum((not pre) and post for pre, post in zip(pre_pass, post_pass))
    corruptions = sum(pre and (not post) for pre, post in zip(pre_pass, post_pass))
    net_flip = (fixes - corruptions) / n
    return {
        "handoff_lossless": lossless,
        "beneficial_fix_rate": round(fixes / n, 4),
        "toxic_corruption_rate": round(corruptions / n, 4),
        "verifier_net_flip_rate": round(net_flip, 4),
        "verifier_approved": net_flip > 0.02 and (corruptions / n) <= 0.015,
    }
```

Complement deterministic contract and net-flip checks with edge-level attribution ([Chapter 8](../../docs/en/ch08-tool-use-and-agents.md)):
- **2D Inter-Agent Edge Heatmap**: Plot a `SenderAgent x ReceiverAgent` first-failure matrix ([`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py)) across `Intake -> Planner`, `Planner -> Retriever`, `Retriever -> Executor`, and `Executor -> Verifier` so regressions localize to one edge immediately.
- **Evidence-Grounded Binary Edge Judges**: Where a handoff compresses unstructured text (such as `Retriever` summarizing 10 runbooks), run a calibrated binary faithfulness judge verifying zero `CRITICAL:` operational warnings or SLA exclusions were dropped before reaching `Executor`.

### Step 3: Release Gate, Sub-Millisecond Guardrails & Async Sampling (Ship & Guard)

Stop telephone-game loss structurally by attaching an **immutable shared state header** (raw user prompt, typed hard constraints, and by-reference tool payload IDs) to every sub-agent call instead of passing LLM prose summaries. Enforce hard host-loop circuit breakers: `max_handoff_hops = 6`, `max_total_tokens = 16,000`, and a **Zero-New-Evidence Ping-Pong Breaker** aborting `Planner <-> Worker` cycles whenever two consecutive handoffs execute zero new external tool calls. Finally, gate `Verifier` rewrites so `Verifier` can reject a draft *only* when citing a failed deterministic policy assertion or an explicit discrepancy against raw tool JSON.

---

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Architecture ROI Gate** | Accuracy Lift vs. Tuned Single-Agent Baseline | Rogan-Gladen 95% CI Comparison | Statistically significant $+5.0\%$ lift (non-overlapping CI) |
| **Handoff Fidelity** | Inter-Agent Constraint Retention Rate | Deterministic Pydantic Envelope Diff | `100.0%` preservation on scope, region & exclusion keys |
| **Verifier Efficacy** | Verifier Net-Flip Rate (`Fail->Pass` minus `Pass->Fail`) | Paired Pre/Post-Verifier Benchmark Audit | Strictly $> +2.0\%$ net lift; else delete `Verifier` hop |
| **Verifier Safety** | Toxic Corruption Rate (`Pass -> Fail` Regressions) | Paired Pre/Post-Verifier Benchmark Audit | $\le 1.5\%$ of passing drafts corrupted by `Verifier` |
| **Loop & Cost Containment** | Ping-Pong Loop Rate & Token Multiplier vs. Baseline | Orchestrator Host Circuit Breaker | `< 1.0%` hop-cap aborts; total crew tokens $\le 2.5\times$ baseline |

---

## 5. Staff-Architect Interview Clincher & Deep-Dive Links

> **Staff-Level Clincher**: Multi-agent orchestration is a **context-isolation and privilege-scoping mechanism**, not a free intelligence multiplier. Whenever sub-agents execute sequentially over moderate context sizes, deterministic Python control flow wrapping focused single-responsibility calls beats conversational agent crews on accuracy, latency, token spend, and debuggability. Make every multi-agent edge earn its keep empirically: demonstrate statistically significant lift over an equally tuned single-agent baseline, propagate immutable state across typed Pydantic envelopes to eliminate telephone-game loss, use counterfactual Oracle handoffs to pinpoint component ceilings, and strip out any `Verifier` whose audited `Fail->Pass` repairs do not decisively exceed its `Pass->Fail` toxic corruptions.

**Deep-Dive References in This Repository**:
- [Chapter 2: LLM & Evaluation Fundamentals — Deterministic Workflows vs. Multi-Agent Topologies](../../docs/en/ch02-llm-and-eval-basics.md)
- [Chapter 8: Evaluating Tool Use and Multi-Step Agents — Stage Decomposition (Uber QueryGPT) & 2D Transition Heatmaps](../../docs/en/ch08-tool-use-and-agents.md)
- [Chapter 5: Rogan-Gladen Bias Correction](../../docs/en/ch05-automated-evaluators.md), [Live Rogan-Gladen CI Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1), and runnable labs [`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) · [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)
