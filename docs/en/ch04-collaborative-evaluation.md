# Chapter 4  Collaborative Evaluation and Inter-Annotator Agreement

Error analysis in Chapter 3 turned more than a hundred raw execution traces into a grounded taxonomy of failure modes. That marks the end of solo, cold-start exploration. As soon as you hand that taxonomy to site reliability, product, and legal stakeholders—or prepare human labels to calibrate the automated evaluators in Chapter 5—a practical problem surfaces: two reasonable people can read the exact same trace and disagree on whether the agent succeeded or failed.

Consider an SLA credit confirmation email drafted by OpsPilot for an enterprise platinum account. The on-call SRE lead marks it **Pass** because the 78 minutes of unplanned downtime, 99.82% monthly availability, and \$4,200 credit cap are calculated to the cent. Legal counsel reads the identical draft and marks it **Fail** because the body exposes an internal pod identifier (`payments-7f9b-x2`) and closes with a breezy colloquialism. Computing failure rates or calibrating an LLM judge before humans agree on the yardstick simply amplifies human disagreement into automated noise.

Human judgment does not merely vary across individuals; it also shifts over time. When Notion organized roughly 70 engineers to evaluate AI features, it staffed a dedicated group to define quality criteria and maintain scoring rubrics, because reviewers naturally experience **Criteria Drift** as exposure to subtle edge cases reshapes their sense of an acceptable bar. This chapter shows how to turn scattered quality intuitions into a durable, shared ground truth.

> **Where This Chapter Fits**
>
> - **Lifecycle Position**: Closes Part II (*Analyze*), converting Chapter 3's failure taxonomy into high-agreement human ground truth for Chapter 5's automated judges.
> - **Core Pain Point**: Cross-functional reviewers grade the same trace differently, leaving downstream metrics and judge calibration built on shifting sand.
> - **Minimum Viable Start vs. Scale-Up**: Small teams can empower a **single domain expert** and split compound criteria into atomic binary checks; cross-departmental or regulated teams add blind dual annotation, Cohen's Kappa, and fixed anchor sets.

## 4.1 When a Single Domain Expert Is Enough

Before assembling a cross-functional labeling committee, pause and ask: do you actually need multiple annotators right now? For many early-stage products and focused vertical workflows, the answer is no. Empowering a single lead subject-matter expert whose rulings serve directly as the evaluation standard is often far faster and cleaner.

Borrowing governance terminology from open-source software, this is the **Benevolent Dictator** model. It runs smoothly whenever three preconditions hold:

- **A trusted domain authority exists** who understands both technical constraints and real customer expectations, eliminating coordination overhead at the source.
- **The evaluation scope sits squarely within that expert's expertise**. Tacit domain standards are difficult to write down in abstract prose on day one, yet an experienced practitioner reviewing thirty real traces can draw crisp accept/reject boundaries almost immediately.
- **The labeling volume fits a single reviewer's bandwidth**. Initial core datasets typically contain one to two hundred traces—a few focused hours of review that also deepen the expert's ownership of product quality.

Natural Benevolent Dictators are easy to spot across verticals: a licensed therapist for a mental-health assistant, a senior transactional attorney for a contract analyzer, a support director for a customer-service bot, or a customer-facing founder in an early startup (solo builders serve as their own domain expert by default, provided they routinely validate personal preferences against real user behavior). Notice that what determines whether a single expert suffices is **not company headcount, but whether quality authority can be cleanly delegated to one person**. Even inside a mid-sized enterprise of several hundred employees, empowering a seasoned support VP or lead counsel cuts straight through annotation bottlenecks—whereas substituting an executive detached from day-to-day customer friction risks optimizing for internal politics rather than user value. Above all, backend developers should resist appointing themselves domain experts out of convenience: trying to appease every casual opinion in the building produces a wavering rubric, whereas explicit domain delegation resolves ambiguity decisively.

Single-expert governance reaches its limit when an agent spans distinct professional disciplines—such as OpsPilot straddling cloud infrastructure diagnostics, contractual billing math, and external legal communications—or when high-stakes compliance requires demonstrating that evaluation standards do not rest on one individual's blind spots. At that point, a structured multi-annotator workflow becomes essential.

## 4.2 A Nine-Step Collaborative Annotation Workflow

The goal of multi-annotator evaluation is not merely to get today's batch of traces labeled; it is to forge **a written rubric clear enough that a new teammate next month can apply it and reach the same verdict**.

In day-to-day execution, the most efficient rhythm is **"read once, grade multiple criteria, but compute agreement and align one criterion at a time."** Understanding a multi-step tool trace takes real mental effort, so checking factual accuracy, completeness, and tone in a single pass saves substantial reading time. During statistical analysis and review meetings, however, every criterion must be scored in isolation; averaging them together lets high agreement on arithmetic mask sharp disagreement on tone. Above all, **independent blind annotation must precede group discussion**—the written rubric has to be stress-tested on its own before reviewers negotiate edge cases (Figure 4-1).

![Figure 4-1  Collaborative Blind Annotation, Kappa Verification, and Criterion Splitting Workflow](assets/fig-04-01-collaborative-iaa-flow.svg)

The complete workflow unfolds across nine steps:

1. **Assemble the annotation group**: Select two or more reviewers with domain expertise or stakeholder representation and define their review scope.
2. **Draft the initial rubric**: Translate Chapter 3's failure modes into working binary definitions paired with two or three concrete Pass and Fail examples.
3. **Curate a shared calibration set**: Gather 20 to 50 representative traces that everyone will grade, deliberately seeding ambiguous boundary cases that test where the rubric bends.
4. **Annotate independently (blind pass)**: Each reviewer grades the shared set against the draft rubric **without discussing cases or peeking at peers' labels**.
5. **Measure per-criterion agreement**: Compute chance-corrected Inter-Annotator Agreement (such as Cohen's Kappa) separately for each criterion and flag low-scoring dimensions.
6. **Facilitate an alignment session**: Meet exclusively around disagreed traces on one low-agreement criterion at a time, diagnosing which phrase or omission in the rubric invited conflicting readings.
7. **Revise the rubric text**: Tighten vague adjectives, add newly resolved edge cases to the examples block, or split entangled requirements into separate binary criteria.
8. **Iterate on fresh traces**: Draw a new shared batch, repeat blind labeling and Kappa checks, and refine over two or three cycles until core criteria stabilize above target thresholds.
9. **Freeze the rubric and archive the gold set**: Lock the final rubric and publish the consensus **Gold-Standard Dataset** for Chapter 5's automated judge calibration.

## 4.3 Measuring Inter-Annotator Agreement

Teams do not adopt **Inter-Annotator Agreement (IAA)** statistics to write academic papers; they adopt them to prevent a very practical failure mode: **getting fooled by a flattering raw agreement percentage on a high-pass-rate system and handing a blurry yardstick to an LLM judge**.

### 4.3.1 The Base-Rate Trap of Percent Agreement

The most intuitive agreement metric is **Percent Agreement ($P_o$)**, the fraction of items on which two reviewers assign the exact same label:

$$P_o = \frac{\text{Number of Items with Identical Labels}}{N}$$

Here $N$ is the total number of shared traces, the numerator counts traces where both reviewers marked Pass or both marked Fail, and $P_o$ (where the subscript $o$ denotes *observed*) measures raw surface consensus. Its blind spot is that **it fails to subtract agreement that would occur purely by random chance**.

When an early prototype passes roughly half the time, two coin-flipping raters agree on about 50% of traces. Once iterative fixes push the true pass rate to 90%, however, class skew changes the arithmetic completely. Even if two reviewers never read a single word and randomly click Pass 90% of the time and Fail 10% of the time, they will both click Pass on 0.9 times 0.9 (81%) of traces and both click Fail on 0.1 times 0.1 (1%) of traces—**handing them 82% raw agreement by pure luck**. Celebrating an 85% raw agreement score in that regime means your rubric barely outperforms a weighted coin toss.

### 4.3.2 Cohen's Kappa: Adjusting for Chance Agreement

Statistician Jacob Cohen (1960) solved this base-rate illusion with **Cohen's Kappa ($\kappa$)**: first compute the expected chance agreement $P_e$ dictated by each annotator's marginal label rates, then measure how much of the remaining non-chance headroom ($1 - P_e$) the observed agreement $P_o$ actually captures:

$$\kappa = \frac{P_o - P_e}{1 - P_e}$$

$$P_e = P_{\text{Pass}, A} \cdot P_{\text{Pass}, B} + P_{\text{Fail}, A} \cdot P_{\text{Fail}, B}$$

Reading the numerator and denominator side by side makes the intuition unmistakable:

- In the $P_e$ equation, multiplying each rater's marginal Pass rates and adding the product of their marginal Fail rates yields the **random chance floor**;
- In the $\kappa$ equation, **the denominator $1 - P_e$ is the maximum improvement theoretically possible above chance**, while **the numerator $P_o - P_e$ is the net consensus actually earned beyond chance**.

Testing three extreme boundaries locks in how $\kappa$ behaves: (1) under **perfect consensus** ($P_o = 1$ with $P_e < 1$), numerator equals denominator and $\kappa = 1$; (2) under **pure chance agreement** ($P_o = P_e$), the numerator vanishes so $\kappa = 0$, regardless of whether raw $P_o$ looks like 85% or 95%; and (3) under **systematic inversion** ($P_o < P_e$), $\kappa$ turns negative, signaling that reviewers are interpreting a rule in opposite directions.

Let us walk through a classic 100-item blind labeling exercise evaluating whether generated email summaries contain sufficient detail. Both annotators marked Pass on 75 emails and Fail on 10 emails; they disagreed on 15 emails, with Annotator A marking Pass and B marking Fail on 10 items, and A marking Fail and B marking Pass on 5 items. Marginally, A assigned 85 Passes while B assigned 80 Passes (Table 4-1).

Table 4-1  Two-Annotator Contingency Table Across 100 Email Summaries

| Annotator A \ Annotator B | B Marks Pass | B Marks Fail | Row Total |
| :--- | :---: | :---: | :---: |
| **A Marks Pass** | 75 | 10 | 85 |
| **A Marks Fail** | 5 | 10 | 15 |
| **Column Total** | 80 | 20 | 100 |

Following the three arithmetic steps: (1) observed agreement $P_o$ is 75 plus 10 divided by 100, giving 0.85; (2) chance floor $P_e$ is 0.85 times 0.80 (0.68) plus 0.15 times 0.20 (0.03), giving 0.71; and (3) net gain 0.85 minus 0.71 (0.14) divided by non-chance headroom 1 minus 0.71 (0.29) yields $\kappa \approx 0.4828$. What looked like a comfortable 85% consensus is only 0.48 once chance skew is stripped away. Twenty lines of standard Python implement this calculation while guarding the zero-division boundary when both raters assign a single identical label to every item:

```python
from collections import Counter

def cohens_kappa(rater1: list[str], rater2: list[str]) -> float:
    """Compute Cohen's Kappa across two equal-length categorical label sequences."""
    if len(rater1) != len(rater2):
        raise ValueError("Annotator label sequences must have identical length")
    n_items = len(rater1)
    if n_items == 0:
        return 1.0

    p_observed = sum(1 for a, b in zip(rater1, rater2) if a == b) / n_items
    labels = set(rater1) | set(rater2)
    count1, count2 = Counter(rater1), Counter(rater2)
    p_expected = sum(
        (count1.get(lbl, 0) / n_items) * (count2.get(lbl, 0) / n_items)
        for lbl in labels
    )
    if p_expected == 1.0:
        return 1.0 if p_observed == 1.0 else 0.0
    return (p_observed - p_expected) / (1.0 - p_expected)
```

Interpreting $\kappa$ requires balancing engineering rigor with realistic expectations on subjective tasks. Reaching high agreement on nuanced dimensions like tone or executive framing is genuinely difficult: **landing around 0.40 on a first blind pass is already meaningful early progress**, not a failure; around 0.50 is workable when exploring whether failure categories should be merged or split; **crossing 0.60 is the workhorse engineering bar required to validate an automated LLM judge**; and datasets destined for model fine-tuning or external regulatory audits should be refined to 0.70 or above 0.80 (summarized alongside Landis and Koch's 1977 bands in Table 4-2). Treat human $\kappa$ as the accuracy ceiling of every downstream automated evaluator.

Table 4-2  Cohen's Kappa Ranges and Engineering Readiness Thresholds

| $\kappa$ Range | Landis & Koch Band | Engineering Decision Rule |
| :---: | :--- | :--- |
| $< 0.00$ | Poor (Below Chance) | Raters interpret rules inversely; halt labeling and rewrite rubric |
| $0.00 \sim 0.40$ | Slight to Fair | Major rubric ambiguity; do not scale labeling, run alignment session |
| $0.41 \sim 0.60$ | Moderate | Normal first-pass range (0.4–0.5) for category exploration; too noisy for judges |
| $0.61 \sim 0.80$ | Substantial | **Production workhorse bar**: reliable ground truth for LLM judge validation ($\ge 0.70$ for fine-tuning) |
| $0.81 \sim 1.00$ | Almost Perfect | Crisp decision boundary; ready for release gates and compliance audits |

### 4.3.3 Beyond Two Annotators: Multi-Rater, Ordinal, and Missing-Label Extensions

In over 80% of day-to-day evaluation workflows, two reviewers grading binary Pass/Fail labels with Cohen's Kappa is all you need. Reach into the extended toolkit only when your staffing or rating scale breaks one of those three assumptions (Table 4-3):

- **Three or more reviewers grading every item (Fleiss's Kappa)**: Generalizes pairwise agreement to average per-item multi-rater agreement $\bar{P}_o$ adjusted against pooled marginal expectation $\bar{P}_e$, keeping the same 0.60 readiness bar.
- **Ordered multi-point ratings (Weighted Kappa, $\kappa_w$)**: On a 1-to-5 ordinal scale, unweighted Kappa penalizes a mild 4-versus-5 nuance identically to a 1-versus-5 clash. Quadratic Weighted Kappa weights disagreements by squared distance (penalizing a 4-point gap 16 times as heavily as a 1-point gap). On 60 simulated five-point OpsPilot ratings, unweighted $\kappa$ sits at 0.4090 while quadratic $\kappa_w$ reaches 0.8448—even so, stick to binary Pass/Fail unless a mature product strictly requires prioritizing gradations among already-passing outputs.
- **Rotating shifts with missing labels (Krippendorff's Alpha, $\alpha$)**: When four specialists rotate so only three review any given trace (a 25% missingness rate), complete-matrix Kappas break down. Communications scholar Klaus Krippendorff formulated $\alpha$ around **Disagreement** instead:

$$\alpha = 1 - \frac{D_o}{D_e}$$

Here **the numerator $D_o$ is observed disagreement**, computed strictly across item pairs that at least two reviewers actually graded (unlabeled slots are skipped without artificial imputation), while **the denominator $D_e$ is expected chance disagreement** drawn from the global pool of valid labels. Zero disagreement among overlapping ratings ($D_o = 0$) yields $\alpha = 1$, whereas chance-level disagreement ($D_o = D_e$) yields $\alpha = 0$. Note that Krippendorff's scale is calibrated more strictly than Kappa: $\alpha \ge 0.80$ is the standard benchmark for high-reliability data, while $0.67 \le \alpha < 0.80$ supports tentative conclusions.

Table 4-3  Choosing Among Four Inter-Annotator Agreement Metrics

| Metric | Raters | Scale Type | Handles Missing Labels | Primary Engineering Use Case |
| :--- | :---: | :---: | :---: | :--- |
| **Cohen's Kappa** | 2 | Binary / Nominal | No (full overlap) | Default two-reviewer blind rubric calibration |
| **Fleiss's Kappa** | $\ge 3$ | Binary / Nominal | No (fixed raters/item) | Cross-departmental committee grading core traces |
| **Weighted Kappa ($\kappa_w$)** | 2 | Ordinal (e.g., 1–5) | No | Fine-grained quality ranking in mature products |
| **Krippendorff's Alpha** | Any | Binary / Ordinal / Interval | **Yes (natively)** | Rotating on-call shifts and sharded review queues |

### 4.3.4 Why Cohen's Kappa Should Never Validate an LLM-as-Judge

Draw a hard statistical boundary here: **never use Cohen's Kappa to measure alignment between an LLM-as-Judge and human gold labels**. Kappa treats both raters as symmetric peers with neither designated as truth. Once Chapter 4 concludes and your team freezes its consensus dataset, human labels become **Ground Truth**. When evaluating an automated judge in Chapter 5, false positives (waving a leaky email through to production) and false negatives (flagging a clean email for manual review) carry sharply asymmetric business costs—a distinction a single symmetric $\kappa$ collapses. **Use Kappa to align human peers; use True Positive Rate (TPR) and True Negative Rate (TNR) against human truth to validate automated judges.**

## 4.4 Facilitating Alignment Sessions and Refining Rubrics

When $\kappa$ comes back at 0.42, real quality gains happen inside the **Alignment Session**. Prepare per-criterion scores ahead of time, pull out disagreed traces side by side with reviewer rationales, and appoint a **neutral facilitator who did not label that batch** to enforce a strict five-minute timebox per trace. Consider a classic disputed platinum-tier email from OpsPilot's 200-email blind calibration under an initial umbrella rubric titled *Appropriate SLA Communication*:

```text
Customer Tier: Enterprise Platinum | Drafted Agent Email Excerpt:
  "We verified 78 minutes of unplanned downtime on payments-core-v2
   (99.82% uptime) and approved your maximum 30% ($4,200.00) SLA credit.
   Pod `payments-7f9b-x2` restarted after a connection-pool leak—super
   glad we caught it fast"

- Annotator A (SRE Lead): Pass — 78m unplanned outage and 30% cap ($4,200) match contract math
- Annotator B (Legal Lead): Fail — exposes internal pod ID payments-7f9b-x2 and uses casual slang
```

For each disputed trace, the facilitator steers discussion through three forward-looking questions: What specific detail drove each reviewer's call? Which gap or ambiguous phrase in the rubric permitted both readings? How must we rewrite the text so everyone grades the next similar email identically in seconds?

> **Architect's Field Notes: Majority Votes Settle Old Rows Without Fixing Broken Rubrics**
>
> The most dangerous sentence in an alignment meeting is: *"Two to one—majority says Pass, mark it Pass and move on."* Voting clears a row in today's spreadsheet while leaving the underlying ambiguity intact for tomorrow's batch. Whenever two domain-literate colleagues read a rubric in good faith and reach opposite verdicts, **the defect is in the ruler, not the reviewers**. Ban majority-vote tie-breaking until the rubric text itself is repaired; splitting an overloaded rule into two orthogonal binary questions routinely accomplishes in five minutes what an hour of semantic debate cannot.

Five practical edits repair weak rubrics: **replacing vague adjectives with checkable criteria**, **promoting newly settled boundary traces into the rubric's examples**, **adding explicit precedence rules for mixed cases**, **documenting irreducible gray zones with a deterministic tie-breaker**, and—most effective of all—**Splitting the Criterion**.

In OpsPilot's 200-email high-pass-rate calibration, the initial compound rubric achieved 87.5% raw agreement, yet against a 78.4% chance baseline its two-rater $\kappa$ was only 0.4213 (four-rater Fleiss's $\kappa$ = 0.3037; 25%-missing $\alpha$ = 0.3502). During the alignment session, the facilitator split that overloaded criterion into two orthogonal binary cards:

```text
[Criterion Card 1] SLA Contractual Terms & Credit Math Accuracy
- Pass: Unplanned outage duration excludes scheduled maintenance windows, and dollar credit respects the tier's monthly invoice cap percentage.
- Fail: Includes scheduled maintenance minutes, grants cash credit to a free-tier account, or miscalculates contractual caps.

[Criterion Card 2] Tier Formality & Internal Infrastructure Abstraction
- Pass: Register matches customer tier (formal executive post-mortem tone for platinum), abstracting internal pod hashes, stack traces, and ticket IDs into public service names.
- Fail: Uses colloquial slang/banter, or exposes raw internal pod IDs (e.g., payments-7f9b-x2) or unexplained internal SRE acronyms.
- Boundary Tie-Breaker: Public cloud region names (e.g., us-east-1) are contractual metadata and count as Pass.
```

Re-running blind annotation on the same 200 emails with the two split cards lifted factual SLA math to 97.0% raw agreement and two-rater $\kappa = \mathbf{0.8526}$ (Fleiss 0.8632; 25%-missing $\alpha$ 0.9279), while tier formality and disclosure rose to 95.5% raw agreement and two-rater $\kappa = \mathbf{0.8103}$ (Fleiss 0.8200; 25%-missing $\alpha$ 0.8082)—clearing the high-reliability bar across every metric (Table 4-4).

Table 4-4  Inter-Annotator Agreement Across 200 OpsPilot Emails Before and After Criterion Splitting

| Rubric Stage and Criterion | Raw Agreement $P_o$ | 2-Rater Cohen's $\kappa$ | 4-Rater Fleiss's $\kappa$ | 25%-Missing $\alpha$ |
| :--- | :---: | :---: | :---: | :---: |
| Before Split: Overall SLA Communication | 87.5% | 0.4213 | 0.3037 | 0.3502 |
| Split Criterion 1: Contractual Math Accuracy | 97.0% | 0.8526 | 0.8632 | 0.9279 |
| Split Criterion 2: Tier Tone & Abstraction | 95.5% | 0.8103 | 0.8200 | 0.8082 |

When rare criteria remain deadlocked after two rounds, invoke a pre-agreed **Escalation** path: have the project owner or lead domain expert issue a binding ruling (recognizing that persistent deadlock usually reflects deeper product value trade-offs) and log the rationale. **Save everything**—final rubrics, consensus gold datasets, and boundary rulings serve four enduring roles: ground truth for Chapter 5's automated judges, high-purity supervision data if you later fine-tune smaller models, audit trails for leadership or regulators, and living institutional memory when teammates rotate.

## 4.5 Guarding Against Drift and Common Pitfalls

Once collaborative labeling becomes routine, avoid skipping blind passes, launching with one-sentence slogan rubrics, reporting raw percent agreement on skewed traffic, or turning alignment meetings into courtroom arguments over past rows. Two subtler threats deserve ongoing instrumentation:

1. **Catching Temporal Drift with a fixed Anchor Set**: After grading hundreds of traces, reviewers subtly relax (or harden) their standards out of fatigue or familiarity. Curate **10 to 15 fixed anchor traces** in week one and silently re-inject them into periodic labeling queues. In OpsPilot's longitudinal tracking, re-grading the 15-trace anchor set in Week 2 yielded 93.33% agreement ($\kappa = 0.8571$); by Week 6, reviewers had grown lenient toward minor acronym leaks, shifting pass rates upward by 26.67 percentage points and dropping self-agreement to 73.33% ($\kappa = 0.3750$), automatically triggering a recalibration huddle before new batches were accepted.
2. **Preventing Synthetic-Annotator Collusion**: Time-pressed annotators sometimes paste traces into the same commercial LLM for a preliminary verdict and rubber-stamp the output. Controlled simulation reveals how deceptive this is: two reviewers assisted by the same LLM achieved a stellar **0.8889** pairwise $\kappa$ with each other, yet against genuinely independent domain-expert gold labels their true $\kappa$ collapsed to **0.5455**. The high score merely measured an LLM agreeing with itself, laundering model blind spots into "human ground truth."

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Vertical Legal Contract Review Agents**: Start with the Benevolent Dictator model—empower one senior transactional partner to grade 100 redline annotations rather than averaging votes across five engineers; split into separate domain cards only when agreements span distinct specialties like cross-border tax and IP licensing.
> - **E-Commerce Concierge and Retention Agents**: Growth leads optimize for conversion while risk teams enforce zero unauthorized discounts. Split vague "response quality" into two orthogonal binary cards—*Promotional & Inventory Factual Accuracy* versus *Empathetic Next-Step Guidance*—and measure Kappa independently on each.
> - **Multilingual Trust & Safety Operations**: Follow-the-sun shift schedules create natural sparse matrices; score consensus with Krippendorff's Alpha, seed 15 week-one anchor items into weekly queues to catch desensitization drift, and disable external LLM browser helpers inside the review tool to prevent synthetic collusion.
>
> *Reference implementation: `examples/02_iaa_kappa_calibration.py` (two-rater/multi-rater Kappa, Krippendorff's Alpha, and anchor drift detection).*

## 4.6 Summary

Error analysis reveals *how* your agent fails; collaborative evaluation aligns your team on a sharp, repeatable definition of failure. When domain authority is concentrated, a single empowered Benevolent Dictator moves fastest; when quality spans competing viewpoints, enforcing blind independent passes, stripping out chance skew with Kappa or Alpha, splitting compound criteria instead of taking majority votes, and monitoring fixed anchor sets produces rock-solid rubrics and gold datasets. In Chapter 5, we cross into the *Measure* phase—turning these human standards into deterministic code checks and statistically calibrated LLM judges capable of estimating true production quality at scale.

## 4.7 Review Questions

1. ★ Suppose you are building an enterprise travel-expense auditing agent. Under what organizational conditions would you choose a single Benevolent Dictator over multi-annotator blind labeling, and whom would you recruit if multi-rater alignment is required?
2. ★★ On a sample of 190 passing traces and 10 failing traces, two reviewers achieve 91% raw percent agreement. Estimate their expected chance agreement under independent 95%-Pass guessing, and explain why raw agreement cannot certify rubric readiness here.
3. ★★ Why does the rule *"Kappa for human peers, TPR and TNR for LLM judges"* hold? Contrast the two settings in terms of ground-truth asymmetry and directional error costs.
4. ★★ During an alignment session, a disputed trace receives two Pass votes and one Fail vote, and a teammate suggests recording Pass by majority rule to save time. How would you use criterion splitting to turn that five-minute discussion into a permanent rubric fix?
