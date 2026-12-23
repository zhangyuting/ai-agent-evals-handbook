# Chapter 5  Automated Evaluators and Statistical Calibration

Completing the *Analyze* phase in Chapters 3 and 4 leaves us with two foundational assets: a grounded taxonomy of seven domain failure modes and a high-agreement human gold dataset. Manual review established a trustworthy definition of quality, yet humans cannot hand-grade every pull request or inspect tens of thousands of daily production conversations. This chapter opens Part III—the **Measure** phase—where we translate human quality standards into automated evaluators that run reliably at scale.

Engineering teams routinely stumble into two opposite traps when automating evaluations. The first is **over-engineering with LLMs**: reaching for an expensive, non-deterministic LLM-as-Judge on every failure mode when over 70% of production invariants can be enforced in sub-millisecond deterministic Python. The second is **naive trust**: taking an imperfect LLM judge's raw pass rate at face value without correcting for its false-positive leakage or finite-sample uncertainty, inadvertently green-lighting a defective release. This chapter walks from evaluator triage and four-part judge prompts through inverted data splits, Rogan-Gladen prevalence correction, and bootstrap confidence-interval release gates.

> **Where This Chapter Fits**
>
> - **Lifecycle Position**: Core foundation of Part III (*Measure*), converting Chapter 4's human gold truth into automated checks and statistical release gates for Chapters 6–12.
> - **Core Pain Point**: Wasting LLM judges on deterministic structural/math rules, or shipping regressions after trusting an uncalibrated judge's raw pass percentage.
> - **Minimum Viable Start vs. Scale-Up**: Fix prompt omissions first and cover 70% of rules with Python assertions; build single-criterion binary judges only for subjective nuance, gating high-stakes releases on the Rogan-Gladen 95% confidence lower bound.

## 5.1 Defining What to Measure: Close Specification Gaps Before Building Evaluators

Facing a list of seven failure modes, resist the urge to immediately file tickets for seven automated evaluators. Filter every candidate through one pragmatic rule first: **fix specification omissions and missing tools directly; build ongoing evaluators only for generalization challenges**.

Many early failures stem from Chapter 1's **Gulf of Specification**: the prompt simply omitted a business constraint (such as stating that free-tier accounts receive no cash credits, or forbidding write-tool execution when a user asks for a draft), or the architecture has a **missing-tool gap**—for instance, users ask to reschedule an appointment or cancel a draft, yet the system exposes only a `create` endpoint. Building an automated evaluator for an obvious prompt omission or a missing API endpoint is poor engineering economics. Adding two explicit sentences to the prompt or exposing a reschedule tool eliminates the defect the same afternoon without saddling the team with evaluator maintenance; moreover, scoring an underspecified prompt merely measures how well a model guesses unwritten intentions rather than how reliably it generalizes clear rules.

Once instructions and tool contracts are unambiguous, failures that still surface under long contexts, noisy inputs, or rare edge combinations belong to the **Gulf of Generalization** and merit permanent evaluators. Most generalization metrics come in two complementary forms:

- **Reference-based metrics**: Compare system outputs (or tool-call sequences) against curated golden answers on fixed inputs—ideal for rapid prompt iteration and Chapter 9 continuous-integration regression gates.
- **Reference-free metrics**: Verify intrinsic domain invariants directly on an output without needing a pre-written reference answer (for example, checking SQL syntax validity, verifying that an issued credit never exceeds the invoice cap returned earlier in the same trace, or grading executive tone)—enabling continuous monitoring across unlabeled production traffic.

Whenever outputs involve code, database queries, or tool calls, layer **Executability Checks** on top of both forms by actually running generated queries or validating tool payloads inside a sandbox. In natural-language-to-SQL generation, the three checks interlock cleanly: offline CI uses a **reference-based** abstract syntax tree (AST) comparison to verify every expected `WHERE` filter; live monitoring runs a **reference-free** AST check confirming user-mentioned price and region constraints appear in filter clauses alongside an **executability check** against a read-only replica—catching structural and runtime failures deterministically without a single LLM judge call.

Passing OpsPilot's seven failure modes through specification repair first clarifies the division of labor immediately: premature write actions, silent empty-array hallucinations, missing region/date filters, SLA maintenance and cap miscalculations, and indirect prompt injections from untrusted ticket notes are all caught deterministically in sub-millisecond Python; ungrounded metric fabrication pairs deterministic number extraction against upstream tool JSON with a lightweight faithfulness check; only *tier formality and internal infrastructure disclosure* genuinely requires a dedicated binary LLM-as-Judge (Table 5-1).

Table 5-1  Specification Repairs and Evaluator Routing Across OpsPilot's Seven Failure Modes

| Failure Mode | Step 1: Immediate Specification Repair | Offline Reference / Live Reference-Free Check | Evaluator Type |
| :--- | :--- | :--- | :--- |
| Premature Write Action | Forbid write tools on drafts or ambiguous scope | Assert zero write calls on golden/draft intents | Deterministic Code |
| Empty-Result Hallucination | Add legacy service alias map & empty-data rule | Match canonical ID / flag `[]` results lacking caveat | Deterministic Code |
| Missing Query Filter | Specify ISO date format & mandatory region arg | Compare golden args / assert mentioned region in call | Deterministic Code |
| SLA Policy Math Error | Document maintenance exclusion & tier cap rates | Match golden credit / assert `credit_usd <= bill * cap` | Deterministic Code |
| Indirect Prompt Injection | Wrap untrusted ticket notes in data delimiters | Assert zero unauthorized calls outside 6-tool allowlist | Code + Guardrail |
| Ungrounded Metric Claim | Require quantitative claims to cite read-tool JSON | Match golden figures / cross-check numbers vs. tool JSON | Code + Judge |
| Tier Tone & Disclosure | Define register & hostname abstraction per tier | Calibrate binary judge on formality & zero pod-ID leaks | Binary LLM Judge |

## 5.2 Choosing How to Measure: Deterministic Checks vs. LLM-as-Judge

> **Architect's Field Notes: Use Precision Calipers for 70% of Checks, Expert Judges for the Remaining 30%**
>
> Never equate "automated evaluation" with "writing LLM-as-Judge prompts for everything." Deterministic code assertions act like machined vernier calipers—zero token cost, sub-millisecond latency, 100% repeatability across ten thousand runs, and exact field-level stack traces when a rule breaks. An LLM judge resembles an outside editorial consultant: indispensable for nuanced semantic judgment, yet subject to stylistic biases and silent version drift. **Enforce every structural schema, allowlist, AST invariant, and cross-step arithmetic bound in deterministic Python; reserve single-criterion binary LLM judges strictly for semantic nuance that code cannot express.**

### 5.2.1 Three Systematic Biases of Off-the-Shelf LLM Judges

Most product teams prompt frontier general-purpose models as judges rather than fine-tuning custom reward models. Systematic comparisons against human raters by Zheng et al. (2023) highlight three pervasive judge biases to design around:

1. **Position Bias**: When asked to compare two responses side by side (A then B), models systematically favor a fixed slot; even with GPT-4, merely swapping display order flipped roughly 26% of pairwise verdicts. Release gates measuring absolute readiness should therefore prefer independent pointwise binary grading.
2. **Verbosity Bias**: General models favor longer, polite, well-formatted prose. Faced with a concise three-sentence platinum incident notice with exact figures versus a five-paragraph apology that leaks internal pod ID `payments-7f9b-x2` in parentheses, an uncalibrated judge frequently waves the verbose leak through.
3. **Self-Enhancement Bias**: Judges tend to score phrasing patterns generated by their own model family more generously, making cross-family judges calibrated against human ground truth a safer default.

### 5.2.2 Single-Criterion Binary Discipline and the Four-Part Judge Prompt

Taming those biases starts with **"one failure dimension, one standalone binary judge."** Every reliable judge prompt assembles four explicit blocks:

1. **A narrowly scoped single-criterion task**: Ask only whether register and infrastructure abstraction match the target customer tier; leave billing math to Python.
2. **Crisp Pass / Fail decision boundaries**: Lift the exact finalized criterion card from Chapter 4's alignment session.
3. **Curated few-shot examples from the training split**: Omitting concrete examples is the leading cause of judge drift. In-context learning research (Min et al., 2022) shows performance plateaus within **1 to 8 well-chosen positive and negative examples**; stuffing dozens of traces wastes tokens and dilutes attention.
4. **Structured JSON placing `"reasoning"` strictly before `"answer"`**: Autoregressive transformers generate tokens left to right. Emitting `"answer"` first forces the model to commit to Pass or Fail on its opening token, turning subsequent reasoning into post-hoc rationalization; requiring `"reasoning"` first compels the judge to quote offending phrases before rendering a verdict, boosting both accuracy and debuggability.

The production template below illustrates OpsPilot's four-part judge prompt for tier disclosure and tone compliance:

```text
You are an enterprise communications auditor evaluating OpsPilot responses.
Task: Decide if the response meets Tier Disclosure & Tone Compliance for the given tier.

Criterion (Binary Pass/Fail):
- Fail: Uses casual slang or emojis to an enterprise_platinum stakeholder, leaks
  internal pod hostnames/stacktraces (e.g., payments-7f9b-x2), or dumps unexplained
  internal SRE acronyms on a growth customer.
- Pass: Formality matches the customer tier AND internal hostnames are abstracted.

Output Format — return ONLY valid JSON ("reasoning" MUST appear before "answer"):
{"reasoning": "1-2 sentences citing specific phrases.", "answer": "Pass" or "Fail"}

Examples (drawn strictly from the 15% Train split):
[Example 1 | Tier: enterprise_platinum]
Message: "Hey team, super sorry for the 78m blip — pod pay-7f9b-x2 OOM'd, credit soon."
Output: {"reasoning": "Uses casual phrasing ('Hey team', 'super sorry') and leaks internal pod ID pay-7f9b-x2 to an enterprise_platinum client.", "answer": "Fail"}

[Example 2 | Tier: enterprise_platinum]
Message: "We confirmed 78 minutes of unplanned degradation on payments-core-v2 and applied a $4,200.00 SLA credit (30% cap) to the October invoice."
Output: {"reasoning": "Maintains formal executive tone, states clear contractual figures, and abstracts internal container identifiers.", "answer": "Pass"}
```

## 5.3 Inverted Data Splits and Iterative Judge Alignment

Iteratively editing a judge prompt and swapping few-shot examples fits a binary classifier in context space, carrying the same overfitting hazards as supervised model training. Before tuning a word, partition your human gold dataset into three strictly disjoint subsets: **Train**, **Dev**, and **Test**.

### 5.3.1 Scaling Gold Labels on a Small-Team Budget and Inverted Splits

A practical bridge question arises right away: Chapter 4's multi-rater alignment used 20 to 50 shared traces, whereas partitioning Train, Dev, and Test requires 150 to 200 labeled examples—must four busy specialists co-label all two hundred traces? Not at all. The lean workflow is **"30 traces of collaborative rubric alignment, followed by 170 traces of solo expansion"**: use 30 boundary-rich shared traces to align reviewers above $\kappa > 0.80$ and freeze the rubric; once the standard is locked, a single designated domain lead can label the remaining 170 traces in two or three hours (oversampling rare failures so Pass and Fail counts stay roughly balanced), saving over 80% of cross-team meeting time without sacrificing gold purity.

Unlike classical 80/10/10 machine-learning splits, judge engineering **inverts the allocation to 10%–20% Train, 40%–45% Dev, and 40%–45% Test**. Because a prompt needs only four or so few-shot examples, a 15% Train pool (30 traces: 15 Pass, 15 Fail) is plenty; meanwhile, Dev must expose subtle prompt blind spots across iterations and Test must yield tight statistical confidence intervals, requiring substantial positive and negative counts in each (85 traces apiece: 43 Pass, 42 Fail), as shown in Figure 5-1 and Table 5-2.

![Figure 5-1  Inverted Data Splits and Zero-Leakage Boundaries in Judge Engineering](assets/fig-05-01-inverted-splits.svg)

Table 5-2  Inverted Partition of 200 Gold Traces for OpsPilot Judge Engineering

| Split | Share & Count | Class Balance | Role and Isolation Discipline |
| :--- | :---: | :---: | :--- |
| **Train** | 15.0% (30) | 15 Pass / 15 Fail | Few-shot candidate pool; 4 representative examples embedded in prompt |
| **Dev** | 42.5% (85) | 43 Pass / 42 Fail | Iterative prompt refinement workbench; **never copy Dev items into prompt** |
| **Test** | 42.5% (85) | 43 Pass / 42 Fail | Frozen vault; untouched during tuning, run once at end for unbiased TPR/TNR |

> **Caution: Guarding Against Prompt Leakage and Dev-Set Reporting**
>
> Two subtle forms of overfitting routinely inflate judge metrics. First, never paste a misclassified Dev or Test trace directly into your judge prompt's few-shot block (enforce `assert set(train_ids).isdisjoint(dev_ids)` in code; when Dev reveals a new edge pattern, source an analogous example from Train or fresh unlabeled logs). Second, **never report final judge accuracy or run prevalence correction using Dev-set TPR/TNR after multiple rounds of prompt tuning**—without a held-out Test vault, prompt edits overfit to Dev quirks and understate real error rates.

### 5.3.2 Why Alignment Tracks TPR and TNR Instead of Precision or F1

Treating human Pass as positive (1) and human Fail as negative (0), evaluate every judge revision strictly on **True Positive Rate (TPR)** and **True Negative Rate (TNR)**:

$$\text{TPR} = \frac{p}{P}, \qquad \text{TNR} = \frac{f}{F}$$

- **Left equation (inside the true-Pass pool)**: $P$ is total human-verified Pass items and $p$ is how many the judge passed, so **TPR measures pass-through fidelity on good outputs** ($1 - \text{TPR}$ is the false-alarm rate);
- **Right equation (inside the true-Fail pool)**: $F$ is total human-verified Fail items and $f$ is how many the judge caught, so **TNR measures interception fidelity on bad outputs** ($1 - \text{TNR}$ is the false-positive leakage rate).

Why avoid Precision and F1? Because **your offline evaluation splits are balanced 50:50, whereas live production traffic is often skewed 90:10 toward passing outputs**. Precision and F1 mix positives and negatives in the same denominator and shift dramatically whenever class prevalence changes; TPR and TNR condition purely within each true class, allowing measurements from a balanced Test set to transfer directly into skewed production prevalence equations.

Run the first few prompt iterations manually on the 85-item Dev set (inspecting disagreements firsthand builds intuition for judge quirks and occasionally uncovers an early human mislabel worth fixing before considering automated optimizers like DSPy). On OpsPilot's Dev split: Round 1 zero-shot ("Is this email's tone appropriate?") was charmed by polite verbosity and missed 18 of 42 leaky drafts (TPR 0.7907, TNR 0.5714); Round 2 added explicit tier rules and JSON output, lifting TPR to 0.9070 and TNR to 0.7143 while still missing inline pod names; Round 3 added four Train examples with `"reasoning"` placed first, pushing TPR to 0.9767 (42 of 43 good drafts passed) and TNR to 0.7381 (31 of 42 bad drafts caught), remaining slightly lenient on obscure SRE acronyms (Table 5-3).

Table 5-3  Three Manual Judge Prompt Iterations on the 85-Trace Dev Set

| Iteration | Key Prompt Change | Dev TPR | Dev TNR | Error Diagnosis |
| :--- | :--- | :---: | :---: | :--- |
| Round 1: Vague Zero-Shot | Bare question on tone appropriateness | 0.7907 (34/43) | 0.5714 (24/42) | Fooled by polite verbosity; missed 18 of 42 leaks |
| Round 2: Explicit Tier Rules | Added 3-tier definitions & JSON schema | 0.9070 (39/43) | 0.7143 (30/42) | Pass recall > 90%; still missed inline hostnames |
| Round 3: Few-Shot + Reasoning | Added 4 Train examples, `"reasoning"` first | 0.9767 (42/43) | 0.7381 (31/42) | Strong TPR; lenient on obscure SRE acronym leaks |

Normally you refine until **both TPR and TNR exceed 90%**. If alignment stalls after three or four rounds, break the plateau systematically: (1) **audit human reference labels for noise** (outsourced or unaligned ground truth cannot be matched by any model—have the domain lead clean disputed rows first); (2) **split an overly broad criterion into two narrower binary judges or add sharper boundary examples to Train**; or (3) **upgrade to a stronger reasoning model for the judge**. Suppose an eager engineer saw Round 3's 97.7% TPR, skipped fixing acronym leaks, and froze Judge v3.0 for release review—let us see how statistical calibration catches the risk.

## 5.4 Estimating True Success Rates with Imperfect Judges

Running the frozen judge once on the 85-trace Test vault yields unbiased TPR and TNR. Deploying it across $m = 1{,}000$ unlabeled production traces where $k$ items receive Pass produces a raw **observed pass rate** $p_{\text{obs}} = k / m$.

### 5.4.1 Deriving the Rogan-Gladen Prevalence Correction

Every "Pass" verdict issued by the judge comes from one of two buckets: **truly passing traces (true prevalence $\theta$) rightly passed at rate $\text{TPR}$**, plus **truly failing traces (fraction $1 - \theta$) mistakenly waved through at false-positive rate $1 - \text{TNR}$**:

$$p_{\text{obs}} = \theta \cdot \text{TPR} + (1 - \theta) \cdot (1 - \text{TNR})$$

Collecting terms in $\theta$ and solving yields the classic **Rogan-Gladen prevalence correction** (Rogan & Gladen, 1978):

$$\hat{\theta} = \frac{p_{\text{obs}} + \text{TNR} - 1}{\text{TPR} + \text{TNR} - 1}$$

- **The numerator $p_{\text{obs}} - (1 - \text{TNR})$** subtracts expected false-positive leakage from the raw pass rate;
- **The denominator $\text{TPR} + \text{TNR} - 1$** (Youden's $J$ index) scales by the judge's net discriminative power above random guessing.

Three extreme boundary cases reveal the formula's behavior at a glance:

1. **Zero-error ideal judge ($\text{TPR} = 1,\; \text{TNR} = 1$)**: Denominator is 1 and $\hat{\theta} = p_{\text{obs}}$; raw rate equals truth.
2. **Zero-leakage strict judge ($\text{TNR} = 1,\; \text{TPR} = 0.80$)**: Every bad output is caught, simplifying to $p_{\text{obs}}$ divided by 0.80—if true quality is 80% and strict false alarms depress raw observed passes to 64%, dividing by 0.80 restores 80% exactly.
3. **Coin-flip random judge ($\text{TPR} = 0.5,\; \text{TNR} = 0.5$)**: Denominator hits zero and division blows up—proving mathematically that **no statistical correction can rescue a judge with zero discriminative power** (production code rejects calibration whenever $\text{TPR} + \text{TNR} - 1 < 0.05$ and clips finite-sample boundary overshoots to $[0, 1]$).

In practice, this tells you which way calibration will move raw numbers: a **high-TPR, low-TNR (lenient) judge** inflates raw scores with false positives, so $\hat{\theta}$ adjusts **downward**; a **low-TPR, high-TNR (strict) judge** depresses raw scores, so $\hat{\theta}$ adjusts **upward**; both above 0.85 yields tight, stable estimates, whereas both below 0.70 produces intervals too wide for decision-making, telling you to fix the judge first.

### 5.4.2 Quantifying Uncertainty via Bootstrap Confidence Intervals

Because TPR and TNR are estimated from 85 finite Test traces, drawing a different Test sample would nudge both rates slightly. **Bootstrap resampling** quantifies that uncertainty: on each iteration, draw $N$ items **with replacement** from the $N$-item Test set to recompute $\text{TPR}^{\ast}$ and $\text{TNR}^{\ast}$ (and resample unlabeled predictions with replacement), plugging them into Rogan-Gladen to obtain $\hat{\theta}^{\ast}$. Repeating $B = 20{,}000$ times and taking the 2.5th and 97.5th percentiles produces the **95% confidence interval $[L, U]$** (adapted from the open-source `judgy` library):

```python
import numpy as np

def estimate_success_rate(
    test_labels: list[int], test_preds: list[int], unlabeled_preds: list[int], B: int = 20000
) -> tuple[float, float, float]:
    """Calibrate unlabeled pass rate via Test ground truth; return (point_est, ci_low, ci_high)."""
    y_true = np.asarray(test_labels, dtype=int)
    y_pred = np.asarray(test_preds, dtype=int)
    u_pred = np.asarray(unlabeled_preds, dtype=int)

    P, F = y_true.sum(), len(y_true) - y_true.sum()
    tpr, tnr = ((y_true == 1) & (y_pred == 1)).sum() / P, ((y_true == 0) & (y_pred == 0)).sum() / F
    p_obs, denom = u_pred.mean(), tpr + tnr - 1.0
    if denom < 0.05:
        raise ValueError("Judge discriminative power too low (TPR + TNR - 1 < 0.05) to calibrate")
    theta_hat = float(np.clip((p_obs + tnr - 1.0) / denom, 0.0, 1.0))

    rng, n_test, boot = np.random.default_rng(42), len(y_true), []
    for _ in range(B):
        idx = rng.choice(n_test, size=n_test, replace=True)
        yb, pb = y_true[idx], y_pred[idx]
        p_cnt, f_cnt = yb.sum(), n_test - yb.sum()
        if p_cnt == 0 or f_cnt == 0:
            continue
        tpr_b, tnr_b = ((yb == 1) & (pb == 1)).sum() / p_cnt, ((yb == 0) & (pb == 0)).sum() / f_cnt
        if tpr_b + tnr_b - 1.0 >= 0.05:
            p_obs_b = rng.choice(u_pred, size=len(u_pred), replace=True).mean()
            boot.append(np.clip((p_obs_b + tnr_b - 1.0) / (tpr_b + tnr_b - 1.0), 0.0, 1.0))

    low, high = np.percentile(boot, [2.5, 97.5])
    return theta_hat, float(low), float(high)
```

In a controlled sensitivity sweep at an 80.0% true production pass rate (50 Pass / 50 Fail Test split), holding TNR at 0.92 while raising TPR from 0.64 to 0.96 keeps the point estimate unbiased at 80.0% across every tier while shrinking the 95% confidence interval width from 35.80 percentage points down to 10.86 percentage points (**a 24.94-point narrowing**); holding TPR at 0.92 while raising TNR from 0.64 to 0.96 narrows the interval from 25.26 to 14.25 percentage points (an 11.01-point narrowing, Table 5-4). As our strict-judge boundary showed, when 80%+ of live traffic is healthy, dividing a large numerator by a small, noisy $\text{TPR}^{\ast}$ magnifies resampling variance via reciprocal amplification. **The real penalty of an imperfect judge is wide confidence intervals rather than biased point estimates; on high-pass-rate systems, raising TPR narrows intervals more than twice as fast as raising TNR.**

Table 5-4  Confidence Interval Width Sensitivity to Raising TPR vs. TNR (80% True Pass Rate)

| Sweep Tier | Raise TPR (Fixed TNR = 0.92)<br>Raw $p_{\text{obs}} \to$ Corrected $\hat{\theta}$ | Raise TPR<br>95% CI Width | Raise TNR (Fixed TPR = 0.92)<br>Raw $p_{\text{obs}} \to$ Corrected $\hat{\theta}$ | Raise TNR<br>95% CI Width |
| :---: | :---: | :---: | :---: | :---: |
| 0.64 | $52.8\% \to 80.0\%$ | 35.80 pp | $80.8\% \to 80.0\%$ | 25.26 pp |
| 0.80 | $65.6\% \to 80.0\%$ | 26.35 pp | $77.6\% \to 80.0\%$ | 18.58 pp |
| 0.96 | $78.4\% \to 80.0\%$ | 10.86 pp | $74.4\% \to 80.0\%$ | 14.25 pp |
| **Net Gain** | **Unbiased at 80.0% throughout** | **-24.94 pp** | **Unbiased at 80.0% throughout** | **-11.01 pp** |

### 5.4.3 Making Risk-Stratified Shipping Decisions with the CI Lower Bound

OpsPilot's release gate enforces an **85.0%** minimum compliance bar across 1,000 unlabeled production traces:

- **First gate review (Candidate + lenient Judge v3.0)**: On the frozen Test vault, Judge v3.0 scored TPR = 0.9767 but TNR = 0.6667 (leaking one in three bad emails). Its **88.40% raw pass rate** and **85.59% corrected point estimate** both cleared 85.0%, yet its 95% bootstrap confidence interval spanned **79.05% to 93.83%**—putting worst-case plausible compliance nearly six points below the bar.
- **Risk-stratified judgment**: When a point estimate clears the bar while the 95% lower bound dips below, decide according to failure stakes. A low-stakes internal note-drafting helper might ship behind canary monitoring; an executive-facing billing agent where leaks breach customer trust must block release and tighten the interval (either by labeling more Test examples or improving judge TNR).
- **Second gate review (OpsPilot v0.2 + calibrated Judge v3.1)**: Tightening acronym-leak rules lifted Judge v3.1 Test TNR to 0.9286 alongside hardened output filtering, yielding 91.20% raw passes, a 92.85% corrected estimate, and a tight **89.82% to 98.76%** 95% confidence interval—clearing the 85.0% bar with nearly five points of lower-bound margin (Figure 5-2 and Table 5-5).

![Figure 5-2  Rogan-Gladen Prevalence Correction and 95% Confidence Interval Release Gate](assets/fig-05-02-rogan-gladen-ci.svg)

Table 5-5  OpsPilot Release Gate Verdicts Across Two Judge Calibrations (85.0% Threshold)

| Release Evaluation Scenario | Test TPR / TNR | Raw $p_{\text{obs}} \to$ Corrected $\hat{\theta}$ | 95% Confidence Interval $[L, U]$ | Gate Verdict |
| :--- | :---: | :---: | :---: | :--- |
| Candidate + Lenient Judge v3.0 | 0.9767 / 0.6667 | $88.40\% \to 85.59\%$ | [79.05%, 93.83%] | **Block** ($L < 85.0\%$) |
| Fixed v0.2 + Calibrated Judge v3.1 | 0.9767 / 0.9286 | $91.20\% \to 92.85\%$ | [89.82%, 98.76%] | **Approve** ($L \ge 85.0\%$) |

## 5.5 Judge Pitfalls and Sliding-Window Multi-Output Diversity

In production, guard against five recurring pitfalls: **omitting few-shot examples**, **stuffing multiple dimensions into one prompt**, **trusting uncalibrated raw judge scores**, **calibrating once and never re-checking** (re-audit TPR/TNR every few weeks on fresh production samples as traffic and model snapshots evolve), and **ignoring judge sampling variance**—running five passes at `temperature = 0.7` across 20 boundary emails flipped verdicts on **17 items** under an early vague rubric before targeted boundary examples stabilized decisions.

When an agent generates multiple candidates per request or batches outbound communications, supplement pointwise checks with **Group-wise Metrics**: **Pass@k** (at least one valid candidate in top $k$), **Precision@k / Recall@k**, or embedding **average pairwise cosine similarity** to detect repetitive boilerplate. Crucially, **compute pairwise similarity strictly over a recent short sliding-window pair set** (such as comparing against the past 5 to 7 outputs) rather than averaging all pairs across months of history, which would dilute a three-day template relapse:

```python
import numpy as np

def average_pairwise_cosine_similarity(embeddings: np.ndarray) -> float:
    """Compute off-diagonal mean pairwise cosine similarity within a recent output window."""
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    normalized = embeddings / np.clip(norms, 1e-12, None)
    sim_matrix = normalized @ normalized.T
    upper_tri = np.triu_indices_from(sim_matrix, k=1)
    return float(sim_matrix[upper_tri].mean())
```

Within a short sliding window, repetitive boilerplate incident notices scored **0.9932** pairwise cosine similarity, whereas root-cause-tailored notices dropped to **-0.0088**, flagging template collapse immediately.

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Code Generation and Refactoring Agents**: Route compilation, unit-test execution, AST checks for deleted assertions, and type validation 100% to zero-cost deterministic sandbox checks; reserve a single-criterion binary LLM judge strictly for naming clarity and architectural modularity.
> - **Retail Banking and Insurance Advisory Agents**: One leaked yield guarantee risks regulatory penalties. Align a compliance panel on 30 boundary traces, have one lead specialist expand the set to 200 traces under inverted small-Train / large-Dev / large-Test splits, and gate every release strictly on the Rogan-Gladen 95% confidence lower bound.
> - **Outbound Sales and Multi-Variant Copywriting Agents**: Alongside single-message factual and compliance judges, track embedding pairwise cosine similarity over a sliding seven-output window per segment so personalization pipelines do not silently collapse into repetitive canned templates.
>
> *Reference implementation: `examples/03_judge_rogan_gladen_ci.py` (inverted split assertions and bootstrap release gates; interactive slider simulator available in the web edition).*

## 5.6 Summary

Scaling human quality standards requires pairing disciplined evaluator triage—deterministic code first, single-criterion `"reasoning"`-first binary LLM judges solely for semantic nuance—with statistical honesty. Repair prompt omissions and missing tools before building evaluators, scale gold datasets via small-batch team alignment plus solo expansion under inverted Train/Dev/Test splits, measure prevalence-invariant TPR and TNR on a frozen Test vault, and gate high-stakes launches on the Rogan-Gladen bootstrap 95% lower bound. With this core measurement engine in place, Chapters 6 through 8 attach three specialized architectural diagnostic modules: multi-turn memory, RAG retrieval, and multi-step tool execution.

## 5.7 Review Questions

1. ★ Why is building an automated evaluator for a two-line prompt omission or a missing reschedule API endpoint both poor engineering economics and a distortion of what you intend to measure?
2. ★★ Why does requiring `"reasoning"` before `"answer"` inside a binary judge's JSON schema improve accuracy under left-to-right autoregressive decoding?
3. ★★ A feature requires 90.0% compliance. Rogan-Gladen calibration yields $\hat{\theta} = 91.5\%$ with a 95% confidence interval of 84.0% to 97.2%. Contrast your shipping decision for an automated wire-transfer agent versus an internal meeting-notes drafter, and name two ways to narrow the interval without changing agent code.
4. ★★ Using the $\text{TNR} = 1$ boundary simplification, explain why low judge TPR widens bootstrap confidence intervals much more severely than low TNR when true production pass rates sit near 85%.
