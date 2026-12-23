# Case 09: Evaluating Multi-Agent Orchestrators When Token Spend Multiplies Without Accuracy Gains

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/09-multi-agent-orchestration.md)

When a single-agent prototype struggles with complex enterprise workflows—such as auditing SLA credits or coordinating incident remediation—teams often split the job across `Planner`, `Retriever`, `Executor`, and `Verifier` agents. In curated demos, watching named roles delegate subtasks and critique drafts looks modular and disciplined. On live traffic, however, prose handoffs multiply token spend nearly fivefold and push latency toward twenty seconds while accuracy barely moves—or trails a tuned single agent. This chapter shows how to prove multi-agent ROI, prevent lossy handoffs, and verify that critics fix more drafts than they break.

> **Core Approach**: Require every multi-agent graph to beat an equally tuned single-agent baseline on bias-adjusted accuracy relative to token spend and latency, passing user constraints inside typed data schemas rather than prose. Pinpoint bottlenecks by replaying traces with human-verified handoff packets substituted one edge at a time, and keep a verifier only when its repairs exceed its false rejections.

## 1. How the Failure Happens in Practice

Splitting tasks across conversational sub-agents introduces coordination bugs absent from single-prompt workflows. UC Berkeley's MAST study (*Why Do Multi-Agent LLM Systems Fail?*, Cemri et al., NeurIPS 2025) audited 1,642 traces across seven multi-agent frameworks and recorded 41% to 86.7% failure rates across fourteen modes—clustering into structural design flaws and empty loops (`~44%`), dropped handoff constraints (`~32%`), and faulty verification (`~24%`).

Unstructured prose handoffs behave like a lossy game of telephone: each role paraphrases instructions for the next agent, quietly dropping numeric exclusions while re-billing growing chat histories on every hop.

Consider a four-agent SLA credit crew (`28,400` tokens, `18.6 s` latency) auditing an outage claim that an equally tuned single agent solved cleanly in `5,900` tokens and `5.3 s`. All three MAST failure clusters surface in the six-hop trace below:

```json
{
  "prompt": "Audit Oct credit for EU-Central T-440. Exclude MW-204 (45m); cap 25% of Kafka ($12,400).",
  "hops": [
    {"hop": 1, "edge": "Planner->Retriever", "msg": "Fetch Oct outage & caps for T-440. [Dropped MW-204!]"},
    {"hop": 2, "edge": "Retriever->Executor", "msg": "Kafka down: 72m. General cap: 30%; Kafka: 25%."},
    {"hop": 3, "edge": "Executor->Planner", "status": "NEEDS_INFO", "note": "Ping-pong #1: missing invoice"},
    {"hop": 4, "edge": "Planner->Executor", "note": "Ping-pong #2: 0 new tool calls (+11,200 tokens)"},
    {"hop": 5, "edge": "Executor->Verifier", "draft_usd": 3100.0, "note": "25% of $12,400 Kafka cap"},
    {"hop": 6, "edge": "Verifier->Executor", "verdict": "REJECT", "note": "Apply 50% haircut -> $1,550.00"}
  ],
  "result": "Final: $1,550.00 (Ground Truth: $3,100.00) | 4.81x tokens | 3.51x latency | FAIL"
}
```

At Hop 1, `Planner` paraphrased the prompt into prose and omitted `exclude MW-204`, preventing downstream maintenance exclusion. At Hops 3–4, `Executor` and `Planner` looped without invoking a single new tool, burning `11,200` tokens. Finally, after `Executor` reached the right \$3,100.00 cap at Hop 5, `Verifier`—lacking raw invoice JSON—invented a 50% haircut at Hop 6 and corrupted \$3,100.00 into \$1,550.00.

## 2. Why Common Evaluation Shortcuts Fall Short

Teams frequently ship expensive multi-agent graphs because common evaluation habits never test whether added roles produce net lift.

1. **Comparing a tuned multi-agent crew against a rough first-draft prompt.** Refining four sub-agent prompts for two weeks and comparing them against an untuned `v0.1` single-agent prompt misattributes clearer instructions to multi-agent architecture, locking in a `3x–5x` token and latency tax.
2. **Grading only final outputs without per-handoff assertions.** An end-to-end `75%` pass rate hides whether `Planner` dropped `20%` of exclusions at Hop 1 or `Executor` fumbled math at Hop 5, sparking weeks of conflicting prompt edits.
3. **Assuming an LLM `Verifier` automatically improves accuracy.** Critics lacking raw tool evidence routinely second-guess valid edge-case drafts. Whenever false rejections (`Pass -> Fail`) match or exceed genuine repairs (`Fail -> Pass`), the verifier lowers net accuracy.

## 3. Step-by-Step Evaluation Blueprint

Pair an equally tuned single-agent baseline with controlled gold-handoff replays, deterministic Pydantic schema assertions across edges, and net-flip accounting on any verifier node.

### Step 1: Build a Boundary-Rich Test Set

Build an equally tuned **single-agent equivalence baseline**—one prompt wrapped in clean Python control flow with identical tools, retrieval, and tuning budget—across 200 multi-constraint traces. Compare Rogan-Gladen 95% confidence bounds alongside tokens per resolved task and p95 latency so every extra hop must prove return on investment.

Localize sub-agent ceilings via **step-level gold replacement** (counterfactual step-oracle ablation): replay failing traces across `Planner -> Executor` while injecting a human-verified gold `Planner` packet. Jumping from `75%` to `93%` indicts `Planner`, whereas stalling at `77%` implicates `Executor`. Mapping first faults onto a 2D `Sender x Receiver` heatmap highlights weak edges across the entire graph.

### Step 2: Run Deterministic Checks First, Binary LLM Judges Second

Replace prose handoffs with typed Pydantic schemas carrying immutable user constraints (`tenant_id`, `region`, `excluded_ids`, `cap_scope`) across hops. In Python, verify lossless exclusion forwarding and score the `Verifier` via its **Net-Flip Rate**: broken drafts repaired (`Fail -> Pass`) minus valid drafts corrupted (`Pass -> Fail`).

```python
from pydantic import BaseModel, Field

class HandoffEnvelope(BaseModel):
    tenant_id: str
    region: str
    excluded_ids: list[str] = Field(default_factory=list)
    cap_scope: str

def audit_handoff_and_verifier(
    upstream: HandoffEnvelope, forwarded: HandoffEnvelope, pre_ok: list[bool], post_ok: list[bool]
) -> dict[str, float | bool]:
    """Verify lossless constraint forwarding and compute the Verifier's net accuracy lift."""
    lossless = ((upstream.tenant_id, upstream.region, upstream.cap_scope)
                == (forwarded.tenant_id, forwarded.region, forwarded.cap_scope)
                and set(upstream.excluded_ids).issubset(forwarded.excluded_ids))
    n = max(len(pre_ok), 1)
    repairs = sum((not pre) and post for pre, post in zip(pre_ok, post_ok)) / n
    corruptions = sum(pre and (not post) for pre, post in zip(pre_ok, post_ok)) / n
    net_flip = repairs - corruptions
    return {"lossless": lossless, "repair_rate": round(repairs, 4), "corrupt_rate": round(corruptions, 4),
            "net_flip": round(net_flip, 4), "keep_verifier": net_flip > 0.02 and corruptions <= 0.015}
```

Unless `keep_verifier` holds (`> +2.0%` net lift and `<= 1.5%` corruptions), deleting the `Verifier` simultaneously raises accuracy and cuts latency and cost.

Where `Retriever` condenses long unstructured runbooks, run two calibrated binary judges (Cohen's $\kappa \ge 0.80$): a **compression faithfulness judge** checking zero dropped `CRITICAL:` warnings or caps, and an **evidence critique judge** requiring `Verifier` rejections to cite concrete mismatches against raw tool JSON.

### Step 3: Runtime Guardrails and Production Sampling

Store the raw prompt, validated `HandoffEnvelope`, and pointers to raw tool JSON inside shared immutable graph state (`< 1 ms` lookup) so sub-agents inspect primary data without paraphrasing. Enforce a synchronous loop breaker (`max_handoff_hops = 6`) aborting `Planner <-> Worker` cycles whenever two consecutive hops run zero new tool calls.

In CI, ship a multi-agent graph only when its Rogan-Gladen 95% bounds beat the tuned single-agent baseline by `>= +5.0%` at `<= 2.5x` tokens. Asynchronously audit `5%` of weekly production traces to monitor token multipliers and `Verifier` net-flip drift.

## 4. Reference Metrics & Architect's Takeaway

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **ROI Gate** | Lift vs. Tuned Single Agent | Rogan-Gladen 95% CI | $\ge +5.0\%$ non-overlapping lift |
| **Handoffs** | Constraint Retention Rate | Deterministic Pydantic Diff | `100.0%` scope & exclusions |
| **Verifier Value** | Net-Flip (`Fail->Pass` - `Pass->Fail`) | Pre/Post Draft Audit | $> +2.0\%$; else drop `Verifier` |
| **Verifier Safety** | Valid Corruptions (`Pass->Fail`) | Pre/Post Draft Audit | $\le 1.5\%$ valid drafts flipped |
| **Cost Control** | Loop Aborts & Token Ratio | Graph Circuit Breaker | `< 1.0%` aborts; $\le 2.5\times$ tokens |

> **Architect's Takeaway**: Multi-agent orchestration is a pattern for **context isolation, parallel exploration, and privilege scoping**—not a free reasoning upgrade. On sequential tasks fitting inside one context window, Python control flow wrapping single-agent calls consistently beats conversational crews on accuracy, speed, and cost. Require statistically significant ROI over a tuned single-agent baseline, carry constraints inside Pydantic schemas, localize ceilings with gold handoff replays, and delete any verifier lacking positive net lift.

**Further Reading & Runnable Labs**

- [Chapter 2: Evaluation Fundamentals](../../docs/en/ch02-llm-and-eval-basics.md) and [Chapter 12: Improving Agents](../../docs/en/ch12-improving-agents.md) for single-agent baselines and cost-normalized architecture choices.
- [Chapter 8: Tool Use and Agents](../../docs/en/ch08-tool-use-and-agents.md) and [`04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) for 2D `Sender x Receiver` transition heatmaps.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) and [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) for Rogan-Gladen confidence interval comparisons.
