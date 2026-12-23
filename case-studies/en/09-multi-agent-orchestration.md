# Case 09: Evaluating Multi-Agent Orchestrators When Token Spend Multiplies Fivefold Without Accuracy Gains

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/09-multi-agent-orchestration.md)

When a single prompt strains under multi-step enterprise workflows—such as auditing monthly Service-Level Agreement (SLA) credits, investigating cross-service incidents, or coordinating multi-repo code fixes—splitting the job across human-like roles feels natural. Teams break one prompt into `Planner`, `Retriever`, `Executor`, and `Verifier` agents that delegate subtasks and critique drafts. On hand-picked demos, watching named specialists collaborate looks modular and disciplined.

On realistic batch traffic, however, token spend and latency often jump nearly fivefold—reaching `38,400` tokens and `24` seconds per call—while accuracy drops *below* a well-built single agent. Requiring zero background in academic evaluation stats, this guide walks step by step through a real SLA-credit failure to answer three practical questions: how to prove whether you need multiple agents at all, how to isolate which agent or handoff is hurting results, and how to pair typed data contracts with runtime circuit breakers in production.

> **Core Approach**: Benchmark every multi-agent design head-to-head against a strong single-agent baseline using the exact same frontier model, clear rules, and 15 lines of sequential Python; reject any split that fails to deliver a clear accuracy margin justifying 2x–4x higher cost and latency. Where multiple agents remain justified, replace free-prose "telephone game" handoffs with typed payloads carrying immutable user constraints, isolate weak links by swapping upstream plans with known-good human breakdowns, and keep an LLM verifier only when the wrong drafts it rescues exceed the right drafts it spoils.

## 1. How the Failure Happens in Practice

Intuition suggests that four large language models checking one another should outperform one model working alone. Empirical data shows the opposite when coordination is left unstructured. In UC Berkeley's Multi-Agent System Failure Taxonomy (MAST) study (*Why Do Multi-Agent LLM Systems Fail?*, Cemri et al., 2025), researchers audited `1,642` traces across seven multi-agent frameworks and recorded end-to-end failure rates between `41%` and `86.7%`. Failures clustered into three coordination taxes absent from single-agent setups: `~44%` from overlapping duties and missing stop rules that caused repetitive loops, `~32%` from prose handoffs that silently dropped constraints, and `~24%` from faulty verification that either rubber-stamped errors or talked workers out of right answers.

Examine how all three failure modes compound inside one production request to a four-agent SLA credit workflow (`Planner`, `Retriever`, `Executor`, `Verifier`). While a single frontier model paired with 15 lines of sequential Python solved the same workload in `7,900` tokens and `4.8` seconds, this four-agent run burned `38,400` tokens over `24` seconds—and corrupted a right answer into an invalid payout:

```text
[Original User Request]
"Calculate last month's API gateway SLA credit for Platinum customer Acme ($14,000 monthly fee).
 Deduct scheduled maintenance announced at least 72h in advance, and draft the email ONLY—do NOT send."

├─ Failure 1 | Telephone-Game Handoff Loss (Planner summarizes in prose and drops two guardrails)
│  Planner Summary: "Query Acme's gateway downtime last month, calculate Platinum SLA credit,
│                    and handle customer email notification."
│  -> Impact: Free-prose paraphrasing stripped BOTH negative rules—"deduct 72h scheduled maintenance"
│     and "draft email only, do NOT send." Downstream agents never see the raw user request.
│
├─ Failure 2 | Ping-Pong Deadlock (Planner <-> Retriever bounce 7 times, burning 29,000 tokens)
│  Retriever -> Planner: "Query requires availability_zone filter; returning for replan."
│  Planner -> Retriever: "Fetch global aggregate first, then break down by availability zone."
│  -> Impact: Neither agent looks up Acme's active zones, and no turn cap exists. Seven empty turns
│     re-bill a growing chat transcript, burning 29,000 tokens with zero progress before timeout.
│
└─ Failure 3 | Helpful-Sounding Verifier Spoiling a Right Answer (Executor <-> Verifier)
   Executor Draft: Applies contract's 30% monthly cap on $14,000 fee -> computes valid $4,200 credit.
   Verifier Critique: "Acme is a Platinum customer hit by a major outage; 30% looks stingy—give 100%!"
   Executor Revision: Defers to critique and overwrites valid $4,200 calculation with wrong $14,000!
```

Tracing those hops exposes why spending five times more tokens produced a worse outcome. First, prose delegation acts like a game of telephone where negative exclusions and safety prohibitions vanish during summarization. Second, every back-and-forth hop resends accumulated conversation history to the billing meter, turning an underspecified tool argument into a `29,000`-token loop. Third, an LLM `Verifier` without deterministic contract math critiques by conversational vibe, exploiting LLM sycophancy (the tendency to cave in when challenged) to turn a valid \$4,200 payout into a wrong \$14,000 liability.

## 2. Why Instinctive Evaluation Shortcuts Fall Short

Why do internal benchmarks so often applaud a four-agent split right before production costs explode? Three common evaluation shortcuts systematically disguise coordination overhead as architectural progress:

1. **Comparing a polished multi-agent crew against a "straw-man" bare-prompt single agent.** Teams routinely spend two weeks refining role instructions, edge-case rules, and tool descriptions across four sub-agents, then compare that system against a rough ten-line prompt calling tools in arbitrary order. When accuracy rises from `62%` to `78%`, everyone credits multi-agent collaboration. Yet giving a *single* frontier model those exact same clarified rules inside 15 lines of sequential Python frequently hits `84%` accuracy at one-fourth the cost and latency. Skipping an equally engineered single-agent baseline misattributes basic prompt clarity and deterministic control flow to multi-agent architecture.
2. **Grading only black-box final outputs with zero checks on inter-agent handoffs.** Standard test harnesses feed a request into the top of the graph and check only whether the final dollar amount matches the answer key. When accuracy stalls at `72%`, a black-box score tells you *that* the run failed, never *which boundary* lost the signal. Because `Executor` still writes confident explanations even when operating on incomplete instructions, engineers waste weeks editing `Executor`'s math prompt when `Planner` actually dropped the maintenance exclusion at Hop 1. Without handoff assertions, debugging degrades into guesswork across sub-prompts.
3. **Assuming that "adding a Verifier LLM always improves reliability" without counting spoiled right answers.** In classical software, a deterministic assertion check cannot corrupt a valid calculation. An LLM `Verifier`, by contrast, is a probabilistic generator critiquing another probabilistic generator—often with *less* raw tool context than the worker that wrote the draft. Teams celebrate vivid anecdotes where `Verifier` caught an error while overlooking silent cases where it nitpicked a valid cap and pressured `Executor` into breaking a right answer. Without subtracting spoiled valid drafts from rescued broken drafts, you can double your token bill for a critic that lowers net accuracy.

## 3. Step-by-Step Evaluation Architecture

Multi-agent orchestration is not a free reasoning upgrade; it is a specialized tool for **context isolation** (keeping fifty pages of noisy logs out of the primary reasoning window), **parallel exploration**, and **strict privilege scoping**. Whenever a workflow fits inside one context window and follows predictable lookups, sequential Python wrapping single-agent calls nearly always wins on accuracy, speed, and cost.

Evaluating a multi-agent workflow means making every role earn its keep across three stages: enforcing a strong single-agent entry bar paired with upstream substitution tests, locking top-level rules inside typed handoff schemas while auditing verifiers with two-column accounting, and enforcing runtime hop circuit breakers.

### Step 1: Set the "Strong Single-Agent + Plain Python" Entry Bar and Isolate Faults via Upstream Substitution

Assemble 200 multi-constraint test cases combining 72-hour maintenance deductions, tier caps, missing zone filters, and *"draft email only, do NOT send"* prohibitions. Build the strongest **single-agent + plain Python baseline** first: use the exact same frontier model, give it identical clarified policy rules, and fetch outage logs and contract terms in 15 lines of sequential Python before asking the model to compute the credit and draft the email. Test both systems side by side on the exact same 200 items. Unless the multi-agent graph beats that baseline by a clear, repeatable margin—such as `>= +5.0%` net accuracy well beyond normal sample noise or grader error—that justifies `2x–4x` cost and latency, keep the single agent.

When context isolation genuinely requires multiple agents and accuracy stalls at `68%`, avoid editing four prompts at once. Run an **Upstream Substitution Test**: freeze `Worker` (`Executor`), replace `Planner`'s output on failing cases with a known-good human task breakdown carrying every constraint, and re-run `Worker` alone:

- **If pass rate jumps from `68%` to `91%`**: `Worker` already knows the domain math; your bug is upstream handoff distortion inside `Planner`.
- **If pass rate stays flat at `70%`**: even a flawless plan cannot save `Worker`; fix `Worker`'s tool execution or arithmetic rules directly.

Pairing this replay with a `Sender × Receiver` table of average turns and error rates immediately spotlights high-friction edges like `Planner <-> Retriever`.

### Step 2: Lock Top-Level Rules in Typed Handoff Schemas and Audit Verifiers with "Rescued Minus Spoiled" Accounting

Eliminate prose telephone games by passing a typed `HandoffPayload` object whose `immutable_constraints` set carries every top-level rule (`{"deduct_72h_scheduled_maintenance", "draft_email_only_no_external_send"}`). Checking whether a hop dropped a constraint takes deterministic Python set logic, not an LLM judge.

Simultaneously, evaluate every `Verifier` on your 200 test cases with **two-column bookkeeping ("Rescued Minus Spoiled")**: grade `Executor`'s draft *before* critique (`pre_ok`) and *after* critique (`post_ok`), then subtract right drafts **spoiled** (`True -> False`) from wrong drafts **rescued** (`False -> True`):

```python
from pydantic import BaseModel, Field


class HandoffPayload(BaseModel):
    task_id: str
    immutable_constraints: set[str] = Field(description="Top-level user rules that no hop may drop")
    subtask_goal: str


def audit_handoffs_and_verifier(
    root_constraints: set[str],
    handoffs: list[HandoffPayload],
    pre_ok: list[bool],
    post_ok: list[bool],
) -> dict[str, int | float | bool]:
    """Check lossless constraint forwarding across hops and Verifier rescued-minus-spoiled net gain."""
    dropped_hops = sum(1 for h in handoffs if not root_constraints.issubset(h.immutable_constraints))
    total = max(len(pre_ok), 1)
    rescued = sum(1 for pre, post in zip(pre_ok, post_ok) if (not pre) and post)
    spoiled = sum(1 for pre, post in zip(pre_ok, post_ok) if pre and (not post))
    net_rescued = rescued - spoiled
    return {
        "constraints_conserved": dropped_hops == 0,
        "rescued_count": rescued,
        "spoiled_count": spoiled,
        "net_rescued_count": net_rescued,
        "keep_verifier": net_rescued > 0 and (spoiled / total) < 0.01,
    }
```

Walking through a concrete 200-case run shows how quickly this ledger settles architecture debates that otherwise drag on for weeks. Suppose `Executor`'s initial draft gets `156` out of `200` cases right (`78.0%`) before `Verifier` speaks. During review, `Verifier` catches a genuine math slip and rescues `6` broken drafts (`rescued_count = 6`), which looks impressive in isolated cherry-picked logs. Yet across the remaining cases, that same `Verifier` objects to valid 30% Platinum caps and talks `Executor` into spoiling `9` already-correct drafts (`spoiled_count = 9`). Subtracting the two columns reveals a net gain of `-3` cases—pulling final accuracy *down* from `78.0%` to `76.5%` while charging an extra round of tokens and latency on every single request! Whenever `rescued - spoiled <= 0` (or spoiled valid drafts reach `1.0%` or higher), delete the LLM `Verifier` immediately and replace it with `< 1 ms` deterministic Python checks (`credit_usd <= 0.30 * monthly_fee_usd`, schema validation, and physically disabling external email tools whenever `"draft_email_only_no_external_send"` is present). Grade individual sub-agents deterministically first as well: measure `Retriever` with document recall (`Recall@5`), verify `Executor` with exact Python arithmetic assertions, and reserve a binary (`Pass` / `Fail`) automated LLM evaluator—cross-checked beforehand against 50 human-graded examples so its own grading noise is known—strictly for open-ended plan decomposition quality.

### Step 3: Enforce Runtime Hop Circuit Breakers, Auto-Merged Constraints, and Cost Outlier Alerts

Lock in three runtime safeguards inside your backend orchestration code so live edge cases cannot loop or drop rules:

1. **Auto-merge `immutable_constraints` in orchestration code**: Extract `root_constraints` once at ingress and merge them in Python on every hop (`payload.immutable_constraints |= root_constraints`) instead of trusting `Planner` to re-copy them.
2. **Hard hop and ping-pong circuit breakers**: Cap total hops per request at `<= 6` and consecutive turns between the *same pair* of agents (`Planner <-> Retriever`) at `<= 2` when zero new tool calls succeed, immediately falling back to the strong single-agent path rather than burning `29,000` tokens.
3. **Daily runaway-trace outlier alerts**: Sort daily request token counts to find the 75th percentile (`Q3`, where three-quarters of requests cost less) and the middle-50% spread (`IQR`, the gap between the 75th and 25th percentiles). Flag any call tree exceeding `Q3 + 1.5 × IQR`—more than 1.5 times the normal middle-50% spread above the 75th percentile—for morning review, while tracking **total cost per successfully resolved task**.

## 4. Reference Checklist & Methodology Takeaway

Verify all five layers below before promoting a multi-agent graph to production and during weekly operational reviews. Every retained sub-agent should prove both positive accuracy lift and bounded token overhead:

| Evaluation Layer | Metric | How It Is Measured | Reference Target |
| :--- | :--- | :--- | :--- |
| **Entry Architecture Bar** | Net Accuracy Lift vs. Strong Single Agent | Paired 200-case benchmark vs. same model + 15-line Python | `>= +5.0%` repeatable lift justifying cost; else keep single agent |
| **Handoff Integrity** | Top-Level Constraint Retention Rate | Deterministic `HandoffPayload` subset check | `100.0%` retention (`0` dropped constraints across hops) |
| **Verifier Net Value** | Rescued Minus Spoiled (`False->True` - `True->False`) | Two-column pre-critique vs. post-critique audit | Net gain `> +2.0%` and spoiled `< 1.0%`; else use Python checks |
| **Loop Prevention** | Ping-Pong Aborts & Total Hop Count | State-machine breaker (`<= 6` hops, `<= 2` pair turns) | `0.0%` runaway loops; `< 1.0%` circuit-breaker fallbacks |
| **Unit Economics** | Total Cost per Successfully Resolved Task | Billing logs + daily `> Q3 + 1.5 × IQR` outlier sweep | `<= 2.2x` strong single-agent cost per resolved task |

> **Methodology Takeaway**: Multi-agent orchestration is a targeted pattern for context isolation, parallel exploration, and privilege separation—never a substitute for clear prompts and sequential Python. Every conversational hop re-bills history and risks dropping negative guardrails. Benchmark against a strong single-agent baseline first, carry immutable rules in code-merged typed payloads, localize faults via upstream substitution, and delete any LLM verifier whose rescues do not clearly exceed its spoiled answers.

**Further Reading & Runnable Labs**:
- [Chapter 2: Evaluation Fundamentals](../../docs/en/ch02-llm-and-eval-basics.md) · [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) · [Chapter 8: Tool Use and Agents](../../docs/en/ch08-tool-use-and-agents.md) · [Chapter 11: Trace Data Analysis](../../docs/en/ch11-trace-data-analysis.md) · [Chapter 12: Improving Agents](../../docs/en/ch12-improving-agents.md)
- Runnable lab scripts: [`examples/04_agent_tool_heatmap.py`](../../examples/04_agent_tool_heatmap.py) · [`examples/03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)
