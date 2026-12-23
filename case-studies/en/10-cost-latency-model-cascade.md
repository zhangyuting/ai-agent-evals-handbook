# Case 10: Cutting High-Traffic Agent Inference Spend Without Quietly Degrading Quality

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/10-cost-latency-model-cascade.md)

Once an enterprise agent scales past 100,000 daily calls—triaging tickets, auditing SLA credits, or classifying alerts—frontier-model bills reach \$5,000 per day (\$150,000+ monthly) at two-second latency. Under budget pressure, teams often swap in a small model after twenty spot-checks or route on a chat model's self-reported `0–100` confidence score. Those shortcuts pass routine FAQs yet quietly miss multi-clause exclusions, approve bad financial writes, and forfeit prompt-caching discounts. This chapter cuts spend and latency by over half using byte-zero prefix caching and an offline-calibrated model cascade.

> **Core Approach**: Place all static instructions and tool schemas at byte zero of every prompt so provider key-value (KV) caches reuse them at up to a ninety percent discount with zero output changes. Next, route read-only requests through a fast small model using token log-probabilities calibrated offline on 500 frontier-labeled traces, while sending write actions straight to the frontier model.

## 1. How the Failure Happens in Practice

Model cascades cut costs safely only when routing signals reflect actual error likelihood. Stanford's FrugalGPT (Chen et al., TMLR 2024) and LMSYS / UC Berkeley's RouteLLM (Ong et al., ICLR 2025) achieve 50% to 85% savings at 95%+ frontier quality *only* when calibrated offline on representative golden sets. By contrast, RLHF verbalized overconfidence studies (Tian et al., EMNLP 2023; Xiong et al., ICLR 2024) show self-reported `"confidence_pct": 0-100` clusters between `85%` and `99%` even on hallucinations because chat alignment rewards decisive phrasing.

Rushed cost sprints fail when verbalized routers pair with broken key-value (KV) prefix caching, where APIs reuse precomputed attention states only across byte-identical starting prefixes.

Consider a 100,000-call/day (\$5,000/day) SLA agent after an ad-hoc cost sprint. Below, a dynamic timestamp at byte zero wipes out KV caching across 2,400 static tokens while a verbalized router approves an invalid \$6,400 credit:

```text
[Diagnostic Trace — Byte-Zero KV Cache Invalidation & Verbalized-Confidence Escape]
Prompt Line 1 (Byte 0): "[ReqID: req_91f04a | UTC: 2026-12-23T14:22:09Z | Tenant: ENT-402]"
Prompt Lines 2-185:     <2,400 static SLA policy tokens + 6 JSON tool schemas>
Prompt Lines 186-210:   <350 dynamic ticket telemetry & current user turn>
-> API Usage Telemetry: kv_cache_hit_tokens = 0 / 2,400 (0.0% hits; 240M static tokens billed/day)

[Naive Verbalized Router — Trace #88,412]
Proxy (`small-chat-v1`): {"tool": "issue_sla_credit", "usd": 6400, "confidence_pct": 94}
Router Rule: confidence_pct >= 80 -> Skip Frontier Oracle & Execute Write Directly!
Frontier Oracle Ground Truth: REJECT ($0 — outage fell inside 72h-announced window MW-119)
```

Prepending `ReqID` and `UTC` on Line 1 broke byte-zero prefix matching on every call, billing 240 million static tokens daily at full price instead of a `90%` cache discount. On Trace `#88,412`, the small **Proxy** missed maintenance exclusion `MW-119` yet emitted `"confidence_pct": 94`, executing an erroneous \$6,400 write without **Oracle** review.

## 2. Why Common Evaluation Shortcuts Fall Short

Ad-hoc cost sprints sacrifice quality because teams skip stratified calibration sets and overlook risk-free structural wins.

1. **Swapping to an 8B model after twenty "vibe-check" prompts.** Single-hop FAQs look identical across model tiers, masking sharp drops on multi-clause exclusions and turn-four multi-turn forgetting cliffs. Regressions stay hidden until a stratified 500-trace benchmark runs.
2. **Routing on uncalibrated verbalized `0–100%` self-ratings.** On OpsPilot's 500-trace benchmark (`95%` parity target), bunched verbalized ratings shrank Proxy interception to `50.2%` while accepted-slice parity slipped to `93.63%`—missing both cost and quality goals.
3. **Jumping straight to LoRA fine-tuning and self-hosted GPUs.** Custom weights add vLLM hosting overhead and retraining cycles whenever policies change, whereas KV prefix structuring plus an API cascade captures `60%–75%` savings in days.

## 3. Step-by-Step Evaluation Blueprint

Capture zero-risk KV prefix savings first, then calibrate a log-probability routing cutoff offline on 500 stratified traces while bypassing the small model on writes.

### Step 1: Build a Boundary-Rich Test Set

Pin all `2,400` static policy rules, examples, and JSON tool schemas at byte zero, pushing timestamps, tenant IDs, and ticket telemetry to the `350`-token suffix. In OpsPilot, that edit lifted KV cache hits from `0.0%` to `98.5%`, cutting input-token spend by `78.55%` with zero behavioral change.

Next, label a stratified 500-trace calibration set with pinned frontier **Oracle** verdicts and blast-radius tags (`read_only` vs. `write`), balancing routine queries, multi-clause exclusions, noisy logs, and adversarial inputs, and verify monotonic rank correlation between **Proxy** `logprobs` margins and Oracle parity.

### Step 2: Run Deterministic Checks First, Binary LLM Judges Second

Extract raw log-probabilities (`lp_pass`, `lp_fail`) from the Proxy's binary decision token and renormalize them into $c \in [0.5, 1.0]$. Sort all 500 calibration traces descending by $c$, lock the lowest cutoff $\tau$ (`tau`) maintaining `>= 95%` cumulative Oracle parity, and bypass the Proxy on `WRITE_TOOLS`.

```python
import math
import numpy as np

WRITE_TOOLS = {"issue_sla_credit", "execute_wire_transfer", "restart_prod_database"}

def logprob_confidence(lp_pass: float, lp_fail: float) -> tuple[str, float]:
    """Normalize binary token log-probabilities into a [0.5, 1.0] certainty score."""
    p_pass, p_fail = math.exp(lp_pass), math.exp(lp_fail)
    prob = p_pass / (p_pass + p_fail)
    return ("Pass", prob) if prob >= 0.5 else ("Fail", 1.0 - prob)

def calibrate_tau(proxy_ans: list[str], proxy_conf: list[float], oracle_ans: list[str], target: float = 0.95) -> dict:
    conf = np.asarray(proxy_conf, dtype=float)
    agree = np.array([1.0 if p == o else 0.0 for p, o in zip(proxy_ans, oracle_ans)])
    order = np.argsort(-conf, kind="mergesort")
    valid = np.where((np.cumsum(agree[order]) / np.arange(1, len(conf) + 1)) >= target)[0]
    if len(valid) == 0:
        return {"calibrated": False, "tau": 1.0001, "intercept_pct": 0.0}
    tau = float(conf[order][int(valid[-1])])
    return {"calibrated": True, "tau": round(tau, 4), "intercept_pct": round(100.0 * (conf >= tau).mean(), 2)}

def should_route_to_oracle(tool_name: str | None, confidence: float, tau: float) -> bool:
    return (tool_name in WRITE_TOOLS) or (confidence < tau)
```

On OpsPilot's 500 traces, $\tau = 0.8818$ intercepts `65.0%` of read traffic in `160 ms` at `96.8%` slice parity (`98.0%` end-to-end), cutting daily spend `61.0%` (\$5,000 to \$1,950/day at 100,000 calls; \$200 to \$78/day on 10,000 eval runs) and mean latency `56.11%` (`1,800 ms` to `790 ms`). If noisy `logprobs` never clear `95%`, `tau = 1.0001` safely routes `100%` to the Oracle.

For open-ended generation slices, audit Proxy and escalated outputs offline via 50%-off Batch APIs using calibrated binary LLM judges to confirm Rogan-Gladen 95% confidence parity across complex exclusions.

### Step 3: Runtime Guardrails and Production Sampling

Enforce two synchronous `< 1 ms` router rules: send all `WRITE_TOOLS` straight to the Oracle—avoiding Proxy tail risk and two-hop latency (`1,960 ms`)—and pin dated model snapshots (`gpt-4o-mini-2024-07-18`, `gpt-4o-2024-08-06`) so silent `-latest` weight updates never shift `logprobs` and break $\tau$.

Asynchronously replay a `2%` daily shadow sample of Proxy-accepted production calls through the Oracle, automatically raising $\tau$ whenever rolling 24-hour agreement dips below `94.0%`.

## 4. Reference Metrics & Architect's Takeaway

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **KV Hygiene** | Static Prefix KV Hit Rate | API Token Telemetry | $\ge 95.0\%$ (`0` dynamic byte-0) |
| **Slice Quality** | Proxy-Oracle Parity ($c \ge \tau$) | 500-Trace Sweep | $\ge 95.0\%$ slice ($\ge 96.5\%$ e2e) |
| **Economics** | Spend & Mean Latency Drop | Billing & Router Logs | $\ge 55.0\%$ cost; $\ge 45.0\%$ latency |
| **Write Safety** | Direct-Oracle Write Bypass | Synchronous Router Gate | `100.0%` writes bypass Proxy |
| **Live Drift** | Rolling 24h Shadow Parity | 2% Async Shadow Replay | Raise $\tau$ if 24h $< 94.0\%$ |

> **Architect's Takeaway**: Cost cutting without an offline calibration set is unmeasured quality liquidation. Harvest zero-risk savings first by pinning static rules and schemas at byte zero (`98.5%` KV hits, `-78.55%` input spend) and moving offline evals to 50%-off Batch APIs. Only then place a `logprobs`-calibrated cascade on read traffic using pinned snapshots, send writes directly to the frontier model, and let 2% shadow sampling raise $\tau$ automatically on drift.

**Further Reading & Runnable Labs**

- [Chapter 12: Improving Agents](../../docs/en/ch12-improving-agents.md) and [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py) for KV prefix accounting and offline `logprobs` calibration.
- [Chapter 9: CI/CD and Monitoring](../../docs/en/ch09-cicd-and-monitoring.md) for snapshot pinning, `< 1 ms` guardrails, and shadow monitors.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) and [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) for Rogan-Gladen slice parity bounds.
