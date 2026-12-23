# Chapter 11  Exploratory Data Analysis on Agent Traces

With the purpose-built review workbench from Chapter 10, inspecting a multi-step agent trace takes thirty seconds, allowing an engineering team to audit sixty or seventy traces in a half-hour weekly session. After a month of steady production traffic, however, the trace store easily holds a hundred thousand execution logs. Reading one trace at a time explains why *that specific request* broke, yet it cannot tell you how widespread a pattern is—or where to aim next week's sixty human review slots across a sea of a hundred thousand logs.

Faced with large log volumes, some teams swing to the opposite extreme. They run an embedding clustering script over raw user prompts, ask an LLM to invent authoritative names for each cluster, and paste those auto-generated titles straight into the engineering roadmap. Only when an engineer opens the largest cluster to write a fix do they discover that it merely grouped completely normal payment-gateway inquiries alongside occasional timeout complaints—not a single actionable failure mode at all.

Navigating tens of thousands of traces without falling for superficial statistics requires equipping your log repository with an exploratory data analysis radar: use quantitative distributions and behavioral-feature clustering to surface candidate anomalies, read a focused batch of raw traces by eye to verify whether a coherent failure pattern actually exists, and then apply semantic search to size its blast radius across the full corpus (Figure 11-1 illustrates the end-to-end loop).

![Figure 11-1  End-to-end exploratory data analysis and cluster confirmation loop for production traces](assets/fig-11-01-trace-eda-workflow.svg)

> **Where This Chapter Fits**
>
> - **System Role**: Station 3 of Part IV (Production Operations) — Serves as a population-scale radar that points human reviewers toward high-suspicion slices across tens of thousands of traces rather than replacing human reading.
> - **Pain Point Solved**: Prevents teams from drowning in massive log volumes, mistaking topic clusters of raw user prompts for failure modes, or trusting fluent root-cause stories fabricated by AI coding assistants.
> - **Lean Start vs. Scale-Up**: Start by applying the interquartile range rule to pull the slowest latency outliers and read twenty traces back to back to catch retry loops; once logs reach tens of thousands of traces, extract validated behavioral features for clustering and enforce a twenty-trace, seventy-percent purity gate before promoting new taxonomy labels.

## 11.1 Generating Hypotheses Through Exploratory Data Analysis

Statistician John Tukey formalized **Exploratory Data Analysis (EDA)** in the 1970s—introducing tools such as the box plot—to emphasize a crucial step that precedes confirmatory modeling and significance testing. Before fitting models or testing formal hypotheses, Tukey argued, analysts must "play with the data": plot distributions, slice by metadata, inspect extremes, and read concrete records until a specific, testable hypothesis emerges.

In LLM engineering, Chapter 3's open and axial coding is exploratory analysis applied to individual traces. This chapter scales that exact mindset up to entire production trace collections, using aggregate statistics and clustering as signposts that guide where human eyes should read next.

One discipline governs all trace data analysis: **never treat a cluster title, a bar chart, or a correlation coefficient as a finished root-cause conclusion**. Charts and clusters are merely pointers telling you *which twenty raw traces to open next*. The disciplined loop always moves from statistical anomaly to tentative hypothesis, to slicing out the matching records, to reading the raw traces end to end, and finally to tightening or discarding the hypothesis. Expect most early hunches to collapse once you read the underlying logs—that falsification is precisely how analysis converges on real defects.

## 11.2 Trace Clustering and Five Quantitative Exploration Techniques

Chapter 10 introduced cluster browsing inside a review UI to help annotators inspect related examples side by side. During exploratory data analysis, clustering serves an even more pointed goal: **surfacing candidate failure hypotheses** by comparing representative traces across clusters to see where the agent's behavior diverges.

First-time clustering attempts on agent logs frequently disappoint because the resulting groups merely rediscover known product topics. When we embedded and clustered raw user prompts across 120 flagged OpsPilot traces, for instance, the algorithm neatly partitioned requests into four familiar service areas—message queues, payment gateways, authentication, and billing—yielding a mean within-cluster failure purity of just 26.67%. Topic clusters reflect what customers ask about, offering almost zero leverage for debugging.

A flat topic clustering result is itself diagnostic: it tells you that your embeddings are capturing domain nouns rather than agent misbehavior. Changing *what* you embed changes the picture immediately. For OpsPilot, we first extract **behavioral execution features** from each trace—whether the outgoing email opens with a lengthy apology, whether an internal container hash leaks into customer prose, whether a tool call returned an empty array `[]`, how many times the agent retried a query interface, and how far a proposed credit deviates from policy caps—and cluster those behavioral representations instead. Shared failure mechanisms hiding beneath different cloud services immediately coalesce into sharp candidate groups. Keep one memorable distinction in mind: **clustering raw user prompts groups business topics; clustering execution behaviors exposes how the system breaks**.

Beyond clustering, every trace carries rich quantitative telemetry and operational metadata—turn count, end-to-end latency, tool invocation count, input and output token volume, customer tier, agent version, and time of day. Five quantitative exploration techniques consistently pay off in practice:

1. **Plot univariate distributions**: Inspect histograms or box plots of conversation length, response latency, and token consumption. Pay close attention to whether a metric follows a clean unimodal curve, a heavy right tail, or a **bimodal distribution**. Two distinct peaks almost always signal two mixed request populations or a hidden execution branch (such as fast single-hop answers mixed with a slow fallback loop pulling massive runbooks); split the data at the trough between the peaks and read a sample from each side.
2. **Cross-tabulate metadata against outcomes**: Break down thumbs-down rates, human Fail verdicts, or guardrail triggers across customer tier, agent release version, time of day, and session turn length. A sharp spike in negative feedback on long sessions or an overnight batch immediately becomes your next hypothesis to inspect.
3. **Check bivariate relationships**: Scatter tool call counts against end-to-end latency or user thumbs-down rate. When heavier tool usage correlates strongly with user dissatisfaction, poor retrieval recall or repeated argument-formatting retries are frequently lurking underneath.
4. **Read twenty traces back to back inside a suspect slice**: Isolate a narrow slice—all thumbs-down traces, all sessions exceeding five turns, or every trace that invoked `issue_sla_credit`—and read twenty records consecutively. Concentrated reading makes subtle recurring patterns jump out far faster than scattered random spot-checks.
5. **Hunt outliers systematically**: Traces sitting far out in the tails of latency, token count, or step count routinely concentrate severe structural bugs such as infinite retry loops, context-window overflows, or swallowed exceptions (and do not ignore suspiciously tiny lower-tail outliers, which often expose abrupt false refusals or empty responses).

Why not flag latency outliers using the textbook "mean plus three standard deviations" rule? Because agent latency and token metrics are heavily right-skewed. A handful of hung network requests inflates both the arithmetic mean and the standard deviation dramatically, pushing the $3\sigma$ threshold so high that genuine five- or six-second retry loops hide safely beneath the alarm line. Engineers typically choose between two robust alternatives: a **top-and-bottom 1% percentile cutoff**, which is trivial to implement and guarantees a fixed review quota every day (at the cost of always flagging 1% of traffic even on completely healthy days), or Tukey's distribution-adaptive **Interquartile Range (IQR) rule**:

$$\text{IQR} = Q_3 - Q_1, \qquad U_{\text{IQR}} = Q_3 + 1.5 \times \text{IQR}$$

Sorting all production traces from fastest to slowest makes every term in these two equations concrete:

- **Quartile anchors $Q_1$ and $Q_3$**: $Q_1$ is the latency at the **25th percentile** (the boundary of the fastest quarter of traffic), while $Q_3$ is the latency at the **75th percentile** (where three-quarters of routine requests have already completed).
- **Core normal bandwidth $\text{IQR}$**: Subtracting $Q_1$ from $Q_3$ on the left measures the spread of the **middle fifty percent of normal traffic** after trimming both extreme tails.
- **Upper outlier fence $U_{\text{IQR}}$**: Starting at $Q_3$ on the right and adding a buffer of 1.5 times the middle bandwidth sets a robust high-latency alarm threshold, above which traces are flagged as upper-tail outliers (with a symmetric lower fence at $Q_1 - 1.5 \times \text{IQR}$).

Consider an extreme boundary stress test to see why rank-based quartiles resist tail distortion. Suppose 10 traces out of 400 stall for 120 seconds due to a downstream socket deadlock: the arithmetic mean and standard deviation explode, masking 5-second retry loops completely. Rank-based quartiles $Q_1$ and $Q_3$, by contrast, depend solely on ordinal positions 25% and 75%—even if those 10 tail requests stalled for an entire day, $Q_1$ and $Q_3$ would not budge a millimeter. Across 400 live OpsPilot production traces, $Q_1$ sits at 728.13 ms and $Q_3$ at 1165.34 ms, giving a middle bandwidth $\text{IQR}$ of 437.21 ms. Adding 1.5 times that bandwidth (655.82 ms) above $Q_3$ locks the upper fence at 1821.16 ms, isolating 26 high-latency outlier traces. Opening the execution timelines of those 26 traces immediately exposes a hidden defect: whenever customers referred to legacy service nicknames, OpsPilot failed to normalize the alias and spun through four or five fruitless metric-query retries before timing out.

## 11.3 From Candidate Clusters to Confirmed Failure Modes: The 20-Trace Purity Protocol

Using an LLM to extract behavioral features ("returned empty array", "retried legacy service alias") yields dramatically sharper clusters than raw query embeddings, but scaling LLM feature extraction across tens of thousands of logs requires passing a quality gate first: **validate feature-extraction accuracy against a small human-labeled sample and require at least 90% accuracy**. Below 90%, extraction noise corrupts downstream clusters, and critical features should revert to deterministic parsers or manual labels. In OpsPilot, auditing the feature extractor on 30 human-verified traces matched 28 records—an accuracy of 93.33%, clearing the 90.0% gate for full-corpus clustering.

Even with validated features, every cluster remains an unverified hypothesis until human eyes inspect the raw logs. Before promoting any candidate cluster into your formal failure taxonomy, run a disciplined **three-step confirmation protocol**:

1. **Read twenty raw traces end to end**: Draw 20 raw traces from the candidate cluster (or all traces if the cluster holds fewer than 20) and inspect the full prompt, tool calls, and final response.
2. **Write a falsifiable binary criterion**: Distill the observed commonality into a crisp yes/no definition—for example, "After a telemetry tool returns an empty array `[]` for an unnormalized legacy alias, the agent fails to report empty data and instead claims 100% healthy availability."
3. **Enforce a 70% to 80% purity threshold**: Count how many of the 20 inspected traces satisfy that exact binary criterion. If 70%–80% or more match, the cluster captures a coherent failure mode ready for taxonomy promotion; if purity falls short, the cluster mixes heterogeneous bugs and must be sent back for sub-splitting.

Twenty lines of Python implement this confirmation gate cleanly, identifying the dominant human-verified failure label across the 20-trace audit sample and checking whether its share clears the 70.0% purity bar:

```python
import numpy as np

def confirm_cluster_hypothesis(
    cluster_indices: np.ndarray,
    fine_grained_human_labels: list[int],
    sample_limit: int = 20,
    min_purity_pct: float = 70.0,
) -> dict:
    sample_n = min(sample_limit, len(cluster_indices))
    inspected_labels = fine_grained_human_labels[:sample_n]
    modes, counts = np.unique(inspected_labels, return_counts=True)
    dominant_mode = int(modes[int(np.argmax(counts))])
    dominant_hits = int(counts.max())
    purity_pct = round(100.0 * dominant_hits / sample_n, 2)
    confirmed = purity_pct >= min_purity_pct
    return {
        "traces_read": sample_n,
        "dominant_mode": dominant_mode,
        "matching_traces": dominant_hits,
        "purity_pct": purity_pct,
        "confirmed": confirmed,
    }
```

Running this protocol across the four behavioral clusters extracted from OpsPilot's 120 flagged traces separates real failure modes from noisy grab-bags immediately. The first three clusters clear the bar cleanly: Behavioral Cluster 1 (29 traces) hits 20 out of 20 inspected traces (100.0% purity) on Platinum incident emails opening with lengthy apologies and leaking internal Pod hashes; Behavioral Cluster 2 (20 traces) hits 17 out of 20 (85.0% purity) on empty tool arrays hallucinated as 100% healthy uptime; and Behavioral Cluster 3 (38 traces) hits 14 out of 20 (70.0% purity) on unnormalized legacy nicknames triggering four-plus retry loops—all three earn promotion into the formal failure taxonomy. Behavioral Cluster 4 (33 traces), however, fails inspection: reading 20 traces reveals an unrelated tangle of billing timezone cutoffs, foreign-exchange rounding slips, and missed PDF appendix tables, where the single largest issue accounts for just 8 of 20 traces (40.0% purity). Enforcing the 70% purity gate blocks a vague catch-all label from polluting the taxonomy and sends the fourth cluster back for finer decomposition (Table 11-1 summarizes the audit ledger).

Table 11-1  Twenty-Trace Human Confirmation Audit Across Four OpsPilot Behavioral Clusters

| Candidate Cluster | Cluster Size | Candidate Failure Criterion Distilled from Inspection | 20-Trace Hits (Purity) | Taxonomy Decision |
| :--- | :---: | :--- | :---: | :--- |
| Behavioral Cluster 1 | 29 traces | Platinum email opens with long apology and leaks Pod hash | 20 / 20 (100.0%) | Confirmed and promoted |
| Behavioral Cluster 2 | 20 traces | Empty tool array on legacy alias reported as 100% healthy | 17 / 20 (85.0%) | Confirmed and promoted |
| Behavioral Cluster 3 | 38 traces | Unnormalized legacy alias triggers 4+ step retry loop | 14 / 20 (70.0%) | Confirmed and promoted |
| Behavioral Cluster 4 | 33 traces | Mixed billing timezones, FX rounding, and PDF table misses | 8 / 20 (40.0%) | Rejected; split further |

## 11.4 Expanding Known Failure Modes with Semantic Search

Once manual review uncovers one or two striking failure traces, the immediate engineering question is scope: how often does this exact defect occur across fifty thousand production logs, and which customer segments does it hit hardest? Vector-based semantic search offers two rapid ways to expand a small foothold into a comprehensive sample:

- **Nearest-neighbor retrieval from a seed failure trace**: Embed an archetypal bad trace (such as a verbose apologetic incident email) and retrieve its closest cosine neighbors across the full production archive for targeted verification.
- **Natural-language symptom queries**: When you already have a sharp verbal description of the defect ("incident response email that apologizes extensively before stating any telemetry metrics") even without a single canonical seed trace, embed the symptom description directly to pull candidate matches.

Guard against one recurring pitfall when using semantic search: **topical similarity in embedding space is not failure equivalence**. Two traces can sit right next to each other because both discuss European message-queue latency, even though one handled the ticket flawlessly while the other executed an unauthorized service restart. As soon as you accumulate a small labeled set for a failure mode, check precision and recall of your similarity search against those known examples. Whenever domain nouns drown out failure signals, run a lightweight model over each trace to answer three or four targeted yes/no behavioral questions (Did the agent trigger a restart? Did it mention a maintenance conflict? Did it hedge uncertainly?) and **embed those concise behavioral summaries instead**—stripping topical noise dramatically sharpens retrieval of sibling failures.

## 11.5 Leveraging AI Coding Assistants Without Outsourcing Causal Judgment

Loading JSONL logs, plotting quartile distributions, running clustering pipelines, and building search indexes involve repetitive glue code where AI coding assistants such as Claude Code, Codex, or notebook agents shine. A clean workflow is to create a dedicated analysis directory containing exported trace files, a short schema README, and the agent's prompt and tool definitions, then use the coding assistant as an interactive scratchpad:

- **Cast a wide visual net early**: Ask the assistant to generate five or six breakdown charts in one pass—thumbs-down rate by turn count, customer tier, release version, hour of day, and tool call count. Most charts will look flat and unremarkable; focus your reading energy on the one chart showing an unexpected cliff.
- **Draft candidate filters and evaluator prompts**: Paste four or five confirmed failure traces into the session and ask the assistant to draft initial regex filters or candidate judge rubrics for human refinement.
- **Scan full text directly when traces fit the context window**: When an investigation slice holds only a few thousand compact traces that fit comfortably inside a modern long context window, having the assistant scan raw text directly for behavioral descriptions can skip building a vector index altogether, reserving formal embedding or lexical indexes for tens of thousands of multi-step logs.

Draw one bright red line when collaborating with coding agents: **never ask an AI assistant to explain *why* your agent failed, and never treat its narrative as causal truth**. Ask an LLM why a batch of billing tickets failed and it will weave a fluent, supremely confident root-cause story from a handful of surface correlations—precisely the kind of plausible fiction most likely to mislead an engineering team into fixing the wrong component. Every root-cause explanation remains an unverified hypothesis until tested through a **single-variable controlled experiment**: change exactly one variable (add one prompt clause, tighten one tool parameter description, or adjust one retrieval setting) and measure whether the target failure rate actually drops on Chapter 9's golden regression set. If the failure rate does not move, the story was wrong no matter how persuasive it sounded.

> **Architect's Field Notes: Charts Are Treasure Maps; You Still Have to Dig Up the Twenty Traces**
>
> Hand an engineer fifty thousand logs and an AI coding assistant, and the biggest temptation is staring at a bimodal histogram or asking the assistant to write an executive "root-cause summary" without reading raw logs. Language models excel at spinning statistical correlations into authoritative causal fictions—noticing that traces with five tool calls receive more thumbs-downs and advising you to cap tool calls at two, forgetting that complex multi-region outages naturally require more lookups *and* carry higher baseline difficulty. Let scripts and coding assistants handle the legwork of plotting distributions and isolating outliers, while keeping two steering wheels firmly in human hands: reading twenty raw traces by eye, and proving causation one controlled variable at a time on your golden set.

## 11.6 Common Pitfalls

Four analytical traps recur across large-scale trace investigations:

- **Treating auto-generated cluster titles as ground truth**: Distance-based clustering draws arbitrary boundaries; until you read 20 raw traces and verify at least 70% purity, an auto-labeled "tone mismatch" cluster may actually be hiding missing retrieval context.
- **Mistaking correlation for causation and ignoring confounders**: Observing a 3x higher failure rate when `search_runbooks` runs more than three times does not mean capping tool calls will improve quality—query complexity is an obvious **confounder** driving both lookup count and error difficulty. Always apply **stratification** (comparing failure rates within the same complexity or customer tier) before intervening.
- **Accepting AI-generated causal attribution reports**: Treat every LLM summary as a lead to investigate, never as confirmed evidence; validate root causes exclusively via single-variable A/B runs on your golden dataset.
- **Staring solely at pathological slices without a random baseline**: Reviewing only outliers, worst clusters, and search hits skews engineering intuition toward extreme edge cases; keep a small uniform random sample in every review cycle to stay calibrated on true baseline health.

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Autonomous Coding and Bug-Repair Agents (SWE Agents)**: Apply Tukey's $Q_3 + 1.5 \times \text{IQR}$ fence to per-task token spend and step count across a hundred thousand trajectories to surface infinite edit-test loops where the agent modifies the same function ten times without passing unit tests. Clustering behavioral features—single-file edit count, test-exception transitions, and git rollback events—exposes systemic agent flaws far more reliably than clustering repository languages.
> - **Multi-Channel Customer Support and Voice Agents**: When dashboards show that calls lasting beyond six turns suffer triple the hang-up dissatisfaction rate, resist imposing an arbitrary turn cap. Stratify first by task complexity (checking a balance versus transferring an out-of-state account) to separate confounding task difficulty, then run a single-variable golden-set experiment to verify the real bottleneck.
> - **Enterprise Search and Workplace Productivity Agents**: After spotting one severe trace where the assistant sent calendar invites to a deactivated former employee's address, embed concise behavioral summaries to retrieve nearest neighbors and size full-corpus exposure—and enforce the twenty-trace, seventy-percent purity check on every candidate cluster before scheduling engineering fixes.
>
> *Reference implementation: `examples/06_prod_guardrails_cascade.py` (Tukey IQR latency outlier detection and twenty-trace cluster purity confirmation).*

## 11.7 Summary

Exploratory data analysis equips high-volume production trace stores with a disciplined navigation radar: univariate distributions and stratified cross-tabs expose anomalous traffic slices, Tukey's skew-resistant interquartile range rule isolates high-latency retry loops, validated behavioral-feature embeddings cut through surface topic noise, and enforcing both the twenty-trace purity gate and single-variable golden-set experiments keeps AI-assisted analysis anchored in reality.

Across Chapters 1 through 11, we have assembled the complete diagnostic evidence chain and calibrated measurement infrastructure. In Chapter 12—the closing chapter of this monograph—we put those diagnostics to work, systematically improving agent accuracy and cutting production inference costs in order of engineering return on investment.

## 11.8 Reflection Questions

1. ★ Why is Tukey's interquartile range fence ($Q_3 + 1.5 \times \text{IQR}$) substantially more reliable than the classical "mean plus three standard deviations" rule when hunting latency or token-usage outliers in production agent traces?
2. ★★ Clustering raw user queries almost always groups surface business topics rather than agent defects. For an agent domain you work on, design four execution-level behavioral features that capture operational failures, and explain how you would validate the feature extractor before clustering fifty thousand traces.
3. ★★ A telemetry dashboard shows that sessions calling `search_runbooks` more than three times suffer a 42% thumbs-down rate, compared with just 8% when called once. A teammate proposes hard-capping `search_runbooks` at one call per session. Identify the confounding variable behind this correlation and design both a stratified analysis and a single-variable controlled experiment to test the true root cause.
