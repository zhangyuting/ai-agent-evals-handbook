# Chapter 12  Systematically Improving Agents: Accuracy and Cost

Everything we built across Chapters 1 through 11—constructing a grounded failure taxonomy, aligning human annotators, calibrating automated evaluators, decomposing multi-turn, retrieval, and tool-calling pipelines, and wiring up CI/CD guardrails alongside population-scale trace radars—exists to serve this moment. When it is time to improve the agent, you no longer guess in the dark. You inspect exact failure coordinates and cost bottlenecks, change one variable at a time, and measure whether it worked.

The optimization toolbox spans prompt refinement, workflow decomposition, retrieval tuning, parameter-efficient fine-tuning, KV prefix caching, model distillation, and multi-tier model cascades. The costliest mistake teams make is inverting the order of operations: launching a three-week fine-tuning run to patch an ambiguity that two lines of prompt instructions would eliminate, or swapping in a cheap small model without a safety net for high-stakes requests.

Whether raising accuracy or lowering cost and latency, climb strictly from lowest engineering effort to highest. Change one variable, verify the delta against Chapter 5's calibrated evaluators and Chapter 9's golden regression suite, harvest deterministic low-hanging wins first, and save heavy infrastructure commitments for narrow long-tail bottlenecks.

> **Where This Chapter Fits**
>
> - **System Role**: Capstone of Part IV and the Entire Monograph (The *Improve* Phase) — Converts the failure distributions and cost bottlenecks diagnosed in Chapters 1–11 into measurable accuracy gains and inference cost reductions.
> - **Pain Point Solved**: Prevents inverted prioritization—spending weeks fine-tuning weights to fix two-line prompt specification gaps, or blindly downgrading models while sacrificing reliability.
> - **Lean Start vs. Scale-Up**: For accuracy, fix prompt ambiguities first and purify noisy context second, leaving fine-tuning last; for cost, pin static instructions at the prompt prefix to unlock KV cache discounts today, then add an offline-calibrated model cascade once traffic scales.

## 12.1 The Three-Tier Accuracy Optimization Ladder

Whenever evaluations expose an accuracy gap or a cluster of user complaints, walk up a three-tier intervention ladder ordered by engineering effort and ongoing maintenance cost.

### Tier 1 (Low Effort): Prompt Refinement

Prompt refinement is almost always the fastest accuracy fix available. Before writing complex evaluators or re-architecting components, pull the ten worst failure traces, read them end to end, and ask: **Did our prompt actually specify what we wanted?**

Roughly half of early production failures stem from Chapter 1's specification gap—not a reasoning deficit in the base model, but an underspecified instruction where the model filled in the blank with a plausible pretraining prior that clashed with business policy. During OpsPilot's initial rollout, the agent counted sixty-minute scheduled maintenance windows toward SLA breach totals and offered credits to free-tier accounts simply because the initial prompt (v0.1) omitted both rules. Adding two explicit clauses eliminated both errors that afternoon.

Once baseline rules are explicit, three lightweight prompting techniques offer reliable lift:

- **Targeted and dynamic few-shot examples**: Add two or three input-output demonstrations addressing concrete failure modes from Chapter 3. With a larger demonstration library, retrieve the examples closest to each incoming query via embedding similarity (*dynamic few-shot prompting*) without bloating the context window. Keep prompt examples strictly disjoint from your CI golden dataset—never paste test cases into the prompt to inflate scores.
- **Specific professional personas**: Stating an explicit role ("You are a conservative financial compliance auditor" or "You are an SRE bound strictly by written SLA contracts") tightens tone, hedging discipline, and decision thresholds on open-ended tasks.
- **Generation-appropriate reasoning guidance**: On standard non-reasoning models, requesting explicit intermediate steps (*chain-of-thought prompting*) reduces multi-hop arithmetic and policy slips. On native reasoning models equipped with internal thinking chains (such as OpenAI's o-series or DeepSeek R1), forcing "think step by step" instructions often interferes with trained reasoning dynamics; tune the API's reasoning-effort budget parameter instead.

### Tier 2 (Medium Effort): Reshaping How the Agent Works

When phrasing edits hit diminishing returns, reshape component topology and context hygiene.

First, **decompose monolithic calls into single-responsibility steps**. Asking one call to parse intent, filter raw tool outputs, compute pro-rated SLA math, and polish an executive email invites compounding errors. Splitting that monolith into four focused stages—extract structured constraints, invoke tools, summarize raw payloads, and draft the response from clean facts—shrinks cognitive load and pinpoints failures to an exact step.

Second, **purify context and tune retrieval**. Many apparent hallucinations are context-overload failures caused by dumping raw logs straight into the prompt. DoorDash's engineering team documented a classic example: their delivery-driver support bot frequently fabricated refund policies and misread order details because the backend injected every raw order event—pickup timestamps, GPS pings, chat fragments, and state transitions—into the prompt. Without upgrading models or fine-tuning weights, the team added an upstream summarization step to distill raw events into a clean state summary and validated the change across thousands of LLM-simulated driver conversations. Hallucinations dropped by roughly 90%, and the gains held in production.

Third, **harden tool descriptions and parameter schemas**. Tool definitions *are* prompts. If a tool declares `date: string`, models inevitably pass `"next Saturday"`; requiring ISO-8601 dates with examples, Pydantic validation, and automatic normalization of legacy service aliases stops malformed arguments at the source.

Finally, on high-stakes decisions, layer **self-consistency voting** (majority vote across three `temperature > 0` samples) or a dedicated **verification call** (auditing invoice math before sending a high-value credit email), backed at the exit by Chapter 9's sub-millisecond code guardrails. Reserve multi-call patterns for high-risk junctions where accuracy outweighs extra latency.

### Tier 3 (High Effort): Model-Level Fine-Tuning and Automated Prompt Optimization

Model training belongs at the top of the ladder—unlocked only after prompt rules and context pipelines are clean, a narrow task still exhibits generalization gaps, and hundreds of high-agreement labeled examples are in hand.

Teams favor **Parameter-Efficient Fine-Tuning (PEFT)** over full retraining. LoRA freezes base weights and trains low-rank adapters in hours on a single A100 or H100 GPU; with 4-bit QLoRA, a 70B model fits on one 48 GB card, often improving narrow tasks with 50 to 200 curated examples. When defects involve verbosity or tone rather than factual logic, Direct Preference Optimization (DPO, using chosen/rejected pairs) or Kahneman-Tversky Optimization (KTO, using binary good/bad labels) provides targeted stylistic alignment.

Always audit **total lifecycle cost** before training. Training takes hours, whereas serving custom weights requires dedicated vLLM or TGI GPUs or managed deployments (Together AI, Fireworks, Modal) plus retraining whenever a stronger base model ships. Fine-tuning pays off only when long-term per-token savings exceed hosting and maintenance overhead. For high-volume prompts, **automated prompt optimizers** (DSPy, TextGrad, OPRO) offer a non-weight alternative once Tier 1 and Tier 2 foundations are solid.

> **Architect's Field Notes: Refine Prompts First, Reshape Workflows Second, Touch Weights Last**
>
> Inheriting an agent that is both inaccurate and expensive tempts teams into premature fine-tuning, yet disciplined sequencing avoids ninety percent of wasted effort. Spend day one fixing prompt ambiguities and missing boundaries; spend days two through four purifying noisy tool payloads into clean summaries and decomposing overloaded calls; and keep weight fine-tuning last because custom hosting and base-model upgrades carry permanent operational tax. Apply the same discipline to cost: pin static instructions at the prompt prefix to capture KV cache discounts today, then add an offline-calibrated lightweight cascade in front of your flagship model—cutting over half your inference bill without touching model weights.

## 12.2 Six Engineering Levers for Cost and Latency Optimization

Once accuracy clears your launch bar, optimize unit economics against your calibrated evaluators using six practical levers.

First, **match model size to subtask complexity**. Route mechanical steps—intent classification, sentiment tagging, fixed-schema extraction—to fast small models, saving frontier models for cross-document synthesis and write verification.

Second, **trim redundant input and output tokens**. Prune prompt boilerplate, cap retrieved chunk counts via Chapter 7 metrics, summarize recurring forty-page contracts once up front, and request compact YAML for machine-parsed intermediate outputs to avoid prose filler and nested JSON bracket overhead.

Third, **structure prompts for KV prefix cache hits**. Modern Transformer inference engines cache the computed Key-Value attention states of recent prompt prefixes across requests: whenever an incoming request begins with a **byte-for-byte identical token prefix**, the engine skips recomputing that prefix entirely, cutting cached input token pricing by up to 90% across major providers and reducing time-to-first-token on long prompts by up to 85%. The catch is strict prefix contiguity—a single changing character or dynamic username near the top invalidates everything after it. In OpsPilot, our initial prompt (v0.1) placed a dynamic timestamp at byte zero on line one, yielding a 0.0% cache hit rate. Restructuring the prompt (v0.2) to pin 2,400 tokens of static role instructions, SLA policy rules, and 6 authorized tool schemas at the very top—while moving all 350 tokens of dynamic tenant metadata, session date, and user query to the trailing suffix—pushed the prefix cache hit rate to 98.5%. Across 10,000 daily requests, daily input token spend plunged from \$68.75 to \$14.75, a 78.55% cost reduction achieved purely by reordering prompt sections.

Fourth, **route non-interactive workloads to asynchronous Batch APIs**. Nightly golden-set regressions, daily 5% production trace audits, and back-office document enrichment do not need sub-second interactive responses; submitting them through provider Batch APIs with a 24-hour completion window typically cuts per-token rates by 50% immediately.

Fifth, **apply teacher-student distillation for massive steady-state volume**. A frontier teacher model labels a large corpus of unlabeled production inputs offline, and a compact student model fine-tunes on those pseudo-labels to imitate the teacher at a fraction of serving cost. Guard against two failure boundaries with your evaluation suite: the student cannot exceed the teacher's ceiling (and faithfully absorbs teacher hallucinations), and student calibration degrades faster on rare long-tail or shifted inputs. Because distillation still incurs custom model-hosting overhead, small and mid-sized traffic tiers usually capture better ROI from our sixth, zero-training lever.

Sixth, **deploy a calibrated model cascade**. Suppose we run a binary LLM judge in production using a frontier reference model (the *Oracle*, such as `gpt-4o-2024-08-06`) at \$0.0200 and 1800.0 ms per trace—costing \$200.00 per day across 10,000 traces. To cut cost without sacrificing judgment fidelity, we place a fast lightweight *Proxy* model (`gpt-4o-mini-2024-07-18`, costing \$0.0008 and 160.0 ms per trace) in front of the Oracle. Every request hits the Proxy first, producing a provisional verdict and confidence score $c$: if $c \ge t^{\ast}$, the system returns the Proxy's answer immediately; if $c < t^{\ast}$, the request escalates automatically to the Oracle for authoritative adjudication (Figure 12-1 depicts this two-tier interception architecture). Note that the Oracle need not be infallible—it simply represents your strongest trusted baseline, and the cascade aims to match the Oracle's decisions at a target agreement rate (such as 95%) for a fraction of the cost.

![Figure 12-1  Two-tier model cascade architecture with calibrated confidence interception and escalation](assets/fig-12-01-model-cascade.svg)

## 12.3 Confidence Estimation and Offline Threshold Calibration for Model Cascades

The cardinal rule of building a model cascade is: **never take a model's raw confidence score at face value**. Small models routinely report high certainty on dead-wrong answers. Fortunately, a cascade does not require raw confidence to equal true probability of correctness; it only requires **monotonic rank ordering** on a held-out calibration set—when the Proxy reports higher confidence, does it agree with the Oracle more often than when it reports lower confidence? As long as higher scores correlate with higher Oracle agreement, offline calibration will locate a safe threshold $t^{\ast}$. Even if a Proxy's confidence scores are pure random noise with zero discriminative signal, the offline calibration scan simply finds no valid threshold below 1.0 and safely routes 100% of traffic to the Oracle—saving zero dollars, perhaps, but never degrading production accuracy. Two practical paths extract Proxy confidence depending on task structure.

### Approach 1: Binary Log-Probability Renormalization for Classification Tasks

Binary evaluators that output a single classification token (Pass or Fail) allow direct confidence extraction from output-layer token probabilities. Using raw `logprobs` returned by commercial APIs requires handling two small subtleties: stray whitespace or punctuation tokens claim tiny slivers of vocabulary probability mass, and we need a symmetric confidence score $c \in [0.50, 1.00]$ regardless of whether the Proxy predicts Pass or Fail. Exponentiating and renormalizing across the two valid label tokens solves both cleanly:

$$p_{\text{Pass}} = \frac{\exp(\ell_{\text{Pass}})}{\exp(\ell_{\text{Pass}}) + \exp(\ell_{\text{Fail}})}, \qquad c = \max(p_{\text{Pass}},\; 1 - p_{\text{Pass}})$$

Walking from left to right makes every symbol's job transparent:

- **Raw token log-probabilities $\ell_{\text{Pass}}$ and $\ell_{\text{Fail}}$**: The natural log-probabilities assigned to candidate tokens `"Pass"` and `"Fail"` in the top-5 to top-20 `logprobs` list (always $\le 0$, where values closer to 0 indicate higher probability).
- **Renormalized binary probability $p_{\text{Pass}}$**: Exponentiating via $\exp(\cdot)$ restores positive probability weights, and dividing by their sum strips away residual vocabulary noise so $p_{\text{Pass}}$ and $p_{\text{Fail}} = 1 - p_{\text{Pass}}$ sum cleanly to 1.
- **Unified decision confidence $c$**: Taking the maximum of the two probabilities selects the winning label (Pass when $p_{\text{Pass}} \ge 0.50$, Fail otherwise) and maps the Proxy's certainty onto a consistent scale from 0.50 (pure coin flip) to 1.00 (complete certainty).

Testing two extreme boundaries plus a live OpsPilot calculation cements the intuition:

1. **Dead-even coin flip ($\ell_{\text{Pass}} = \ell_{\text{Fail}}$)**: Both exponential weights match, yielding $p_{\text{Pass}} = 0.50$ and minimum confidence $c = 0.50$. Because 0.50 sits well below our calibrated threshold, uncertain borderline cases automatically escalate to the Oracle.
2. **Decisive Fail verdict (for instance, $\ell_{\text{Pass}} = -4.50,\; \ell_{\text{Fail}} = -0.01$)**: The left equation gives $p_{\text{Pass}} \approx 0.01$, while the right equation selects $1 - p_{\text{Pass}} \approx 0.99$. The Proxy outputs Fail with confidence $c \approx 0.99$, clearing the threshold and resolving the trace in 160.0 ms without waking the Oracle.
3. **OpsPilot empirical verification**: When the API returns $\ell_{\text{Pass}} = -0.1054$ and $\ell_{\text{Fail}} = -2.3026$, exponentiation yields weights of approximately 0.9000 and 0.1000, normalizing to $p_{\text{Pass}} = 0.9000$ (Pass) with confidence $c = 0.9000$.

Output-token `logprobs` provide crisp separation on single-token classification tasks, but they do not generalize to multi-sentence open-ended generation, where no single token's probability captures holistic semantic certainty.

### Approach 2: Structured Verbalized Confidence for Open-Ended Tasks (Use with Caution)

For open-ended text generation, teams fall back on structured outputs, constraining the Proxy to return a JSON object with `"answer"` (the generated prose) and `"confidence"` (an integer self-rating from 0 to 10), while using a trusted Chapter 5 evaluator or human labels offline to judge semantic agreement between Proxy and Oracle answers.

Treat verbalized self-confidence with healthy skepticism. Empirical calibration research by Tian et al. (2023) uncovered a striking mechanism: **unaligned pretrained base models are actually better calibrated than instruction-tuned chat models**, because post-training RLHF human-preference alignment rewards fluent, authoritative tone—training chat models to sound decisive and report 8 or 9 out of 10 confidence even when guessing blindly. In a head-to-head comparison across OpsPilot's 500 held-out traces at the same 95% target agreement bar, switching from `logprobs` to verbalized 0–10 self-ratings forced the threshold up to 0.90, shrank Proxy interception to 50.2% (\$107.60 daily cost), and saw actual agreement on the intercepted subset slip to 93.63%—substantially weaker on both savings and calibration stability.

### Offline Threshold Calibration Algorithm and OpsPilot Cost Audit

Before serving live traffic, lock the cascade threshold $t^{\ast}$ deterministically on a held-out calibration set ($N = 500$ traces) against your target agreement rate ($r = 0.95$) in four steps: (1) run both Proxy and Oracle across all $N$ traces, recording each Proxy verdict, confidence $c$, and binary Oracle match; (2) sort all $N$ traces by Proxy confidence in descending order; (3) scan downward from index 1 to $N$, computing cumulative Oracle agreement across the top $i$ traces at every prefix; and (4) pick the confidence at the furthest prefix whose cumulative agreement satisfies $\ge r$ (setting $t^{\ast} > 1$ for 100% Oracle fallback if no prefix qualifies).

Under thirty lines of Python implement both binary log-probability renormalization and vectorized prefix-agreement calibration:

```python
import math
import numpy as np

def logprobs_to_confidence(lp_pass: float, lp_fail: float) -> tuple[str, float]:
    p_pass, p_fail = math.exp(lp_pass), math.exp(lp_fail)
    norm_pass = p_pass / (p_pass + p_fail)
    return ("Pass", norm_pass) if norm_pass >= 0.5 else ("Fail", 1.0 - norm_pass)

def calibrate_cascade_threshold(
    proxy_ans: list[str], proxy_conf: list[float], oracle_ans: list[str], target: float = 0.95
) -> dict:
    conf = np.asarray(proxy_conf, dtype=float)
    matches = np.array([1.0 if p == o else 0.0 for p, o in zip(proxy_ans, oracle_ans)])
    order = np.argsort(-conf, kind="mergesort")
    prefix_rates = np.cumsum(matches[order]) / np.arange(1, len(conf) + 1, dtype=float)
    valid = np.where(prefix_rates >= target)[0]
    if len(valid) == 0:
        return {"threshold_found": False, "t_star": 1.0001, "interception_pct": 0.0}
    t_star = float(conf[order][int(valid[-1])])
    accepted = conf >= t_star
    n_acc = int(accepted.sum())
    e2e_match = float(matches[accepted].sum() + (len(conf) - n_acc)) / len(conf)
    return {
        "threshold_found": True,
        "t_star": round(t_star, 4),
        "interception_pct": round(100.0 * n_acc / len(conf), 2),
        "e2e_agreement_pct": round(100.0 * e2e_match, 2),
    }
```

Sweeping target agreement levels across OpsPilot's 500 held-out traces at a production volume of 10,000 daily traces (against an all-Oracle baseline of \$200.00/day and 1800.0 ms mean latency) reveals a transparent accuracy-versus-cost frontier. If a workload tolerates 90% target agreement, relaxing the threshold to $t^{\ast} = 0.5467$ lets the Proxy resolve 97.4% of traffic directly, cutting daily spend to \$13.20 (90.4% end-to-end agreement, 206.8 ms mean latency). At our flagship **95% target agreement** bar, calibration locks $t^{\ast} = 0.8818$: in live operation, the Proxy resolves 65.0% of straightforward traces in 160.0 ms (matching the Oracle on 95.08% of that intercepted slice) while escalating the trickiest 35.0% to the Oracle, achieving **96.8% end-to-end system agreement**. Daily judge spend drops from \$200.00 to \$78.00—saving \$122.00 per day (a 61.0% reduction, or \$44,530.00 annually)—while global mean latency drops from 1800.0 ms to 790.0 ms (-56.11%). Even at an ultra-strict 99% target ($t^{\ast} = 0.9660$), the Proxy still offloads 27.8% of clear-cut requests, delivering 99.8% end-to-end agreement while saving \$47.60 every day (Table 12-1 summarizes all five calibration tiers).

Table 12-1  Offline Model Cascade Calibration Across Target Agreement Levels on OpsPilot

| Target Agreement | Threshold $t^{\ast}$ | Proxy Interception Rate | End-to-End Agreement | Daily Cost and Mean Latency |
| :---: | :---: | :---: | :---: | :--- |
| 90% | 0.5467 | 97.4% | 90.4% | \$13.20 / 206.8 ms |
| 93% | 0.7647 | 81.0% | 94.4% | \$46.00 / 502.0 ms |
| **95%** | **0.8818** | **65.0%** | **96.8%** | **\$78.00 / 790.0 ms** |
| 97% | 0.9184 | 54.2% | 98.4% | \$99.60 / 984.4 ms |
| 99% | 0.9660 | 27.8% | 99.8% | \$152.40 / 1459.6 ms |
| Full Oracle Baseline | — | 0.0% | 100.0% | \$200.00 / 1800.0 ms |

Keep one latency trade-off in mind: the 35.0% of escalated requests traverse *both* Proxy and Oracle sequentially, experiencing a two-hop latency of 1960.0 ms compared with 1800.0 ms for calling the Oracle directly. So long as the first tier intercepts a healthy majority of routine traffic, mean latency still drops sharply. Cascades also generalize beyond two models—chaining three pricing tiers sequentially as in *FrugalGPT* (Chen et al., 2023), or running *task cascades* (Shankar et al., 2026) where a compact model attempts a simplified formulation first and escalates with full context only when uncertain.

### Model Cascades Versus Upfront Routing

**Upfront routing** differs structurally from cascading: instead of letting a small model attempt the task first, a lightweight classifier inspects the incoming query and makes a **one-shot dispatch decision** before any generator runs (exemplified by open-source routers such as RouteLLM trained on Chatbot Arena preference data, as well as managed routers like Microsoft Foundry Model Router and Martian). Routing avoids the two-hop latency penalty on complex queries, but forfeits a second-chance safety net—if the router misclassifies a subtle edge case and sends it to a weak model, the bad answer ships uncorrected. Production architectures frequently combine both patterns: an upfront router dispatches unmistakable extremes directly while sending ambiguous middle-band traffic through a calibrated cascade.

## 12.4 Selecting an Improvement Strategy and Sustaining the Evaluation Flywheel

When prioritizing engineering work across accuracy and cost options, **advance strictly from top to bottom by data and infrastructure prerequisites**: fix prompt ambiguities first with a dozen failure traces; decompose workflows, purify noisy context, and harden tool contracts once multi-step hotspots are clear; explore automated prompt optimizers (such as DSPy) or 50-to-200-example LoRA adapters only after manual prompting plateaus; reserve 500-plus-example full fine-tuning or DPO alignment for cross-task stylistic control; and deploy distillation or calibrated cascades once high steady-state traffic and a large held-out set justify unit-cost engineering (Table 12-2 provides the decision matrix).

Table 12-2  Effort Thresholds, Prerequisites, and Target Problems Across Agent Improvement Strategies

| Improvement Strategy | Engineering Effort | Data and Infrastructure Prerequisites | Best-Fit Failure Mode or Goal |
| :--- | :---: | :--- | :--- |
| Prompt refinement and few-shot examples | Low | 10–20 representative failure traces | Specification gaps, format slips, omitted constraints |
| Workflow decomposition, context & tool hygiene | Medium | Clear failure taxonomy and transition hotspots | Multi-step confusion, noisy raw payloads, bad arguments |
| Automated prompt optimization (DSPy, etc.) | Medium | 50+ labeled examples plus calibrated evaluator | Systematic phrasing search after manual edits plateau |
| Parameter-efficient fine-tuning (LoRA / QLoRA) | High | 50–200+ high-agreement labeled examples | Narrow, well-bounded tasks resisting prompt fixes |
| Full fine-tuning or preference alignment (DPO) | High | 500+ labeled examples or preference pairs | Cross-task tone control when lightweight PEFT plateaus |
| Distillation and calibrated model cascades | Medium–High | Large held-out calibration set plus trusted Oracle | Slashing unit cost at locked quality on high-volume tasks |

Reaching this point completes the full **Analyze — Measure — Improve** lifecycle introduced in Chapter 1. Every prompt edit, context summary, or cascade threshold alters the live failure distribution, and shifting user behavior gradually ages every golden dataset. Model upgrades and traffic drift inevitably erode yesterday's thresholds—**spending thirty minutes every week reading twenty fresh production traces and adding two golden test cases is the one engineering moat that never depreciates**.

Over the coming years, evaluating intermediate reasoning chains, multi-agent coordination dynamics, step-level process reward models, and long-horizon autonomous workflows will continue to evolve rapidly. Specific model snapshots, API flags, and vendor frameworks turn over every six months, yet the four foundational habits practiced throughout this book—looking directly at raw traces, organizing failures into grounded taxonomies, calibrating evaluators statistically, and proving improvements through controlled experiments—will carry across model generations to help you ship trustworthy AI systems.

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **High-Concurrency Code Completion and Pull-Request Review Agents**: Pin several thousand tokens of repository style guides and AST tool schemas at byte zero of the system prompt while appending dynamic PR diffs at the very end to capture 90% KV prefix cache discounts; pair that layout with a fast first-tier model calibrated via binary `logprobs` to clear routine lint and style checks, escalating only low-confidence concurrency or architectural diffs to a frontier reasoning model.
> - **Event-Heavy Logistics and Food-Delivery Support Agents**: When a support bot misreads parcel states or hallucinates refund eligibility, resist launching a LoRA fine-tuning project first; following DoorDash's architecture, insert a deterministic script or compact model upstream to condense dozens of noisy GPS and status pings into a ten-line chronological timeline—eliminating the bulk of hallucinations within days through workflow hygiene.
> - **Nightly Batch Contract Compliance and Media Archival Pipelines**: Submit all non-interactive overnight workloads through 50%-discounted asynchronous Batch APIs, and unlock parameter-efficient fine-tuning only after prompt clarity, context summarization, and Pydantic schema checks have been exhausted on a narrow classification bottleneck whose daily volume clearly amortizes GPU serving maintenance.
>
> *Reference implementation: `examples/06_prod_guardrails_cascade.py` (KV prefix cache cost accounting and offline cascade threshold calibration).*

## 12.5 Summary

Improving production agents systematically is an exercise in disciplined sequencing. On the accuracy axis, climb from prompt specification fixes to workflow decomposition and context purification, leaving high-maintenance weight fine-tuning as a final resort. On the cost and latency axis, harvest deterministic structural wins first—right-sizing models per step, pinning static prefixes to activate KV caching, batching offline workloads, and fronting expensive Oracle models with `logprobs`-calibrated model cascades—to achieve healthy unit economics without compromising reliability.

Shipping an improvement is never the finish line; it is the opening of the next observation cycle. Keep reading live traces every week, refreshing your golden set, and recalibrating your judges so the *Analyze — Measure — Improve* flywheel compounds steadily as your product grows.

## 12.6 Reflection Questions

1. ★ A production prompt begins on line one with `Session Timestamp: 2026-11-30T14:22:05Z | User: Alice`, followed immediately by 3,000 tokens of static policy rules and tool definitions. Explain why this layout destroys KV prefix caching, and show how to restructure the prompt so the model retains timestamp and user context while capturing cached input pricing.
2. ★★ Why does the offline cascade threshold calibration algorithm never degrade online accuracy even if a lightweight Proxy model's confidence scores turn out to be completely random noise? Why do RLHF-aligned chat models exhibit worse verbalized confidence overconfidence on 0–10 self-ratings than unaligned pretrained base models?
3. ★★★ Suppose you inherit an enterprise support agent handling 20,000 daily conversations with a low pass rate and a monthly LLM bill running at twice its budget. A teammate proposes labeling 1,000 examples immediately to fine-tune an open-weights 8B model to solve both accuracy and cost at once. Using this chapter's optimization ladder and Table 12-2, lay out a lower-risk four-week phased improvement plan along with concrete exit criteria for each phase.
