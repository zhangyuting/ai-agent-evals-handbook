# Case 09 | Multi-Agent Orchestrators (Planner–Worker–Verifier): Proving Multi-Agent ROI and Stopping Error Amplification

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/09-multi-agent-orchestration.md)

> **30-Second Executive Snapshot**
>
> - **Evaluation Pillar**: `Pillar 09 · Mandatory Single-Agent ROI Baselines, Typed Handoff Schemas & Counterfactual Step-Oracle Audits (Ch 2, Ch 8, Ch 12)`
> - **Where It Breaks in Production**: Multi-agent crews (`Planner -> Retriever -> Executor -> Verifier`) handling SLA remediation multiply token spend `4.8x` and latency `3.5x` while dropping constraints across prose handoffs.
> - **Architecture Review / Interview Prompt**: *"Replacing our single agent with a 4-agent crew multiplied token spend 4.8x and latency to 19s while accuracy barely moved from 74% to 75%—how do you prove multi-agent ROI and audit the Verifier?"*
> - **Core Architectural Blueprint**: Beat an equally tuned **Single-Agent Baseline** on Rogan-Gladen CIs, enforce Pydantic handoff schemas, localize ceilings via **Counterfactual Step-Oracle Ablation**, and keep a `Verifier` only when its **Net-Flip Rate** is positive.

## 1. Documented Industry Failure Mode & Empirical Evidence

**UC Berkeley's `MAST` Study (*Why Do Multi-Agent LLM Systems Fail?*, Cemri et al., NeurIPS 2025)** audited **1,642 traces** across 7 popular multi-agent frameworks, revealing **41%–86.7% failure rates** across 14 modes. Breakdowns clustered into **System Design Issues (`~44%`)**, **Inter-Agent Misalignment / dropped handoff constraints (`~32%`)**, and **Task Verification / rubber-stamp verifier failures (`~24%`)**.

Prose handoffs act like a lossy game of telephone that compounds cost and latency. All three `MAST` clusters appear below where a 4-agent crew (`28,400` tokens, `18.6 s`) fails an audit solved by a single agent (`5,900` tokens, `5.3 s`):

```json
{
  "trace_label": "Canonical Diagnostic Trace — 4-Agent SLA Crew vs. Single-Agent Baseline",
  "prompt": "Audit Oct credit for EU-Central T-440. Exclude MW-204 (45m); cap 25% of Kafka ($12,400).",
  "hops": [
    {"hop": 1, "edge": "Planner->Retriever", "msg": "Fetch Oct outage & caps for T-440. [Dropped MW-204!]"},
    {"hop": 2, "edge": "Retriever->Executor", "msg": "Kafka down: 72m. General cap: 30%; Kafka: 25%."},
    {"hop": 3, "edge": "Executor->Planner", "status": "NEEDS_INFO", "note": "Ping-pong #1: missing bill"},
    {"hop": 4, "edge": "Planner->Executor", "note": "Ping-pong #2: 0 new tool calls (+11,200 tok)"},
    {"hop": 5, "edge": "Executor->Verifier", "draft_usd": 3100.0, "note": "25% of $12,400 cap"},
    {"hop": 6, "edge": "Verifier->Executor", "verdict": "REJECT", "note": "Halve -> $1,550.00"}
  ],
  "result": "Final: $1,550.00 (Truth: $3,100.00) | 4.81x tokens | 3.51x latency | FAIL"
}
```

- **Dropped Constraints (`MAST ~32%`)**: At Hop 1, `Planner` paraphrased the prompt into prose and omitted `exclude MW-204`, preventing downstream enforcement.
- **Zero-Evidence Ping-Pong (`MAST ~44%`)**: At Hops 3–4, `Executor` and `Planner` looped with zero new tool calls, burning `11,200` extra tokens.
- **Toxic Verifier Corruption (`MAST ~24%`, `Pass -> Fail`)**: Lacking invoice JSON, `Verifier` invented a haircut at Hop 6 and corrupted \$3,100.00 into \$1,550.00.

## 2. Three Common Evaluation Anti-Patterns

1. **Shipping a crew without an equally tuned Single-Agent + Python baseline ([Chapter 2](../../docs/en/ch02-llm-and-eval-basics.md))**: Comparing a tuned crew against a rough v0.1 prompt misattributes prompt fixes to multi-agent design while locking in `3x–5x` cost taxes.
2. **Scoring only final outputs without per-edge handoff assertions**: End-to-end scores hide whether `Planner` dropped `20%` of exclusions at Hop 1 or `Executor` miscalculated credits at Hop 5.
3. **Assuming an LLM `Verifier` monotonically improves accuracy**: Whenever false rejections (`Pass -> Fail`) equal or exceed repairs (`Fail -> Pass`), the `Verifier` lowers net accuracy.

## 3. Step-by-Step Evaluation Blueprint: From Triage to Launch Gate

### Step 1: Test Set Construction & First-Failure Attribution (Analyze)

Stand up an equally tuned **Single-Agent Equivalence Baseline** across 200 golden traces and localize sub-agent ceilings via **Counterfactual Step-Oracle Ablation**:

- **Cost-Normalized ROI Baseline**: Compare crew vs. single-agent Rogan-Gladen 95% CIs ([Chapter 5](../../docs/en/ch05-automated-evaluators.md)), normalized by cost-per-resolved-task and p95 latency ([Chapter 12](../../docs/en/ch12-improving-agents.md)).
- **Step-Oracle Handoff Replay**: Inject human-verified *gold* `Planner` packets at `Planner -> Executor`; jumping from `75%` to `93%` indicts `Planner`, whereas stalling at `77%` implicates `Executor`.
- **2D Sender x Receiver Heatmap**: Map first failures across `Intake -> Planner -> Retriever -> Executor -> Verifier` ([`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py)).

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Judges Second (Measure)

Replace prose handoffs with typed Pydantic schemas carrying immutable user constraints across hops. Audit lossless schema retention alongside the `Verifier` **Net-Flip Rate** (`Fail -> Pass` minus `Pass -> Fail`) in Python 3.12:

```python
from pydantic import BaseModel, Field

class HandoffEnvelope(BaseModel):
    tenant_id: str
    region: str
    excluded_ids: list[str] = Field(default_factory=list)
    cap_scope: str

def audit_handoff_and_verifier(
    src: HandoffEnvelope, fwd: HandoffEnvelope, pre_ok: list[bool], post_ok: list[bool]
) -> dict[str, float | bool]:
    lossless = ((src.tenant_id, src.region, src.cap_scope) == (fwd.tenant_id, fwd.region, fwd.cap_scope)
                and set(src.excluded_ids).issubset(fwd.excluded_ids))
    n = max(len(pre_ok), 1)
    fix = sum((not a) and b for a, b in zip(pre_ok, post_ok)) / n
    bad = sum(a and (not b) for a, b in zip(pre_ok, post_ok)) / n
    net = fix - bad
    return {"lossless": lossless, "fix_rate": round(fix, 4), "corrupt_rate": round(bad, 4),
            "net_flip": round(net, 4), "keep_verifier": net > 0.02 and bad <= 0.015}
```

- **Compression Faithfulness Judge**: When `Retriever` condenses runbooks, a binary judge ($\kappa \ge 0.80$) verifies zero `CRITICAL:` warnings or SLA carve-outs dropped ([Chapter 8](../../docs/en/ch08-tool-use-and-agents.md)).
- **Evidence Critique Judge**: Require `Verifier` rejections to cite concrete mismatches against raw tool JSON rather than subjective prose critiques.

### Step 3: Statistical Launch Gate & Runtime Guardrails (Ship & Guard)

- **CI ROI Gate**: Ship multi-agent graphs only when Rogan-Gladen 95% bounds beat the tuned single-agent baseline by $\ge +5.0\%$ at $\le 2.5\times$ tokens.
- **Immutable State & Pointers**: Pass the raw prompt, Pydantic constraint envelope, and raw tool-output pointers to every sub-agent without paraphrasing.
- **Zero-Evidence Loop Breaker**: Set `max_handoff_hops = 6` and abort `Planner <-> Worker` cycles whenever two consecutive hops run zero new tool calls.

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **ROI Gate** | Lift vs. Single Agent | Rogan-Gladen CI | $\ge +5.0\%$ non-overlapping lift |
| **Handoffs** | Constraint Retention | Pydantic Diff | `100.0%` scope & exclusion match |
| **Net Lift** | `Fail->Pass` - `Pass->Fail` | Pre/Post Audit | $> +2.0\%$; else drop `Verifier` |
| **Safety** | `Pass -> Fail` Corruptions | Pre/Post Audit | $\le 1.5\%$ valid drafts corrupted |
| **Cost Cap** | Aborts & Token Ratio | Circuit Breaker | `< 1.0%` aborts; $\le 2.5\times$ tokens |

## 5. Architect's Systematic Takeaway & Deep-Dive Links

> **Staff-Level Clincher**: Multi-agent orchestration is a **context-isolation and privilege-scoping pattern**, not a free intelligence boost: on sequential moderate-context tasks, Python workflows wrapping single-agent calls beat crews on accuracy, cost, and latency. Demand statistically significant ROI over a tuned single-agent baseline, pass constraints via Pydantic schemas, localize ceilings with step-oracles, and delete any `Verifier` lacking positive net-flip lift.

- **Workflow vs. Crew ROI**: [Chapter 2: Evaluation Fundamentals](../../docs/en/ch02-llm-and-eval-basics.md) and [Chapter 12: Improving Agents](../../docs/en/ch12-improving-agents.md).
- **Edge Heatmaps**: [Chapter 8: Tool Use and Agents](../../docs/en/ch08-tool-use-and-agents.md), [`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py), and [Live 2D Transition Heatmap Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-2).
- **Statistical Gates**: [Chapter 5: Rogan-Gladen Correction](../../docs/en/ch05-automated-evaluators.md), [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py), and [Live Rogan-Gladen CI Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1).
