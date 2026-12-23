# Chapter 3  Systematic Error Analysis

Right after wiring Chapter 2's building blocks into a working agent prototype, engineering teams frequently fall into two tempting shortcuts. First, they open an off-the-shelf evaluation library and enable generic prebuilt templates such as "Answer Relevance (1–5)" or "Hallucination Score." Second, they ask an LLM in a single prompt to invent 100 test questions. When the dashboard prints an average score of 4.2 out of 5, everyone assumes the system is ready for production.

Then real customer traffic arrives, and unexpected failures erupt. A customer casually refers to a service by its legacy shorthand name, the telemetry tool returns an empty list `[]`, and the agent confidently reports "zero errors and 100% availability." Another customer asks for an internal draft of an apology note, and the agent skips confirmation to email the customer's VP directly. Generic off-the-shelf scoring templates, detached from domain contracts, barely register the failures that actually break trust and lose money.

> **Where This Chapter Fits**
>
> - **Position in the Book**: Opening chapter of Part II (The Analyze Phase) — transforms raw execution logs into a domain-grounded failure taxonomy and baseline prevalence ledger.
> - **Problem It Solves**: Cold-start synthetic test sets collapse into repetitive easy questions, engineers feel overwhelmed reading long multi-step traces, or LLM-generated failure categories produce vague academic labels nobody can act on.
> - **Minimum Viable Start vs. Scale-Up**: Spend half a day reading 30–50 complete traces firsthand and jotting down the symptom of the first upstream failure; scale to 100+ diverse Dimension × Tuple queries and code until theoretical saturation when establishing a formal benchmark.

## 3.1 Core Terminology: Queries and Traces

Before diving into error analysis, let us standardize two terms used throughout the rest of this book. Whenever a user or upstream service sends a request to an agent, that raw input is a **query**. Queries do not always originate from a human typing in a chat widget; they may arrive from an automated alerting webhook, a nightly batch job, or an internal microservice call.

Everything that happens in sequence from the moment the system receives a query until it emits a final output constitutes a **trace**. A complete trace captures every intermediate LLM message and reasoning summary, every tool invocation name and argument payload, every raw value returned by external tools, and the final user-facing response.

When evaluating multi-step agents, **the minimum unit of review is always the complete end-to-end trace**, never the final reply in isolation. Viewed out of context, a single message often reads smoothly while concealing an upstream breakdown.

Consider an early OpsPilot v0.1 trace where a Growth-tier customer asked, "How has our old `auth-gateway` service been performing lately?" If a reviewer exports only the final response into a spreadsheet, they see a crisp, reassuring answer: "We checked `auth-gateway` in your target region: 0 error events recorded and 100.0% service availability." Read in isolation, the prose looks courteous and decisive. Expanding the full trace tells a completely different story: on step one, because the model failed to normalize the legacy alias `auth-gateway` to the canonical service identifier `auth-gateway-v2`, `query_cloud_metrics` matched zero records and silently returned an empty array `[]`; on step two, the model misinterpreted "no records returned" as "zero outages" and fabricated a 100.0% uptime report. Inspecting only the final reply without reading the intermediate trace is like **checking a patient's forehead for fever without looking at the lab work**—you end up mislabeling an upstream alias-and-empty-array defect as a minor phrasing issue.

Keep in mind as well that LLM outputs are stochastic: running the exact same query twice can produce two different traces. A single trace represents one realized execution path; when a high-severity defect appears intermittent, re-running the query several times quickly reveals how consistently that path triggers.

## 3.2 Assembling an Initial Trace Dataset: Overcoming Cold-Start Mode Collapse

Error analysis starts by gathering a batch of traces representative of real operating stress. As a practical rule of thumb, **starting with roughly 100 traces** provides enough breadth for most applications, while the true stopping criterion is **theoretical saturation**: once reviewing twenty or thirty additional problematic traces stops uncovering new failure categories, qualitative discovery has done its job and you are ready to move on.

Teams assemble this initial trace set through two primary paths:

**First, sampling from production logs** (always preferred once live traffic exists). Small log volumes can be sampled uniformly at random; larger volumes benefit from clustering queries by embeddings or keywords first and sampling across clusters to guarantee feature coverage. Pair broad sampling with targeted harvesting of **negative user-experience signals**: explicit thumbs-down ratings, sessions where a user rephrases the same request three times in frustration, or conversations abandoned mid-flow for human escalation. Inviting domain experts—such as an on-call SRE lead or billing auditor—to hand-pick their toughest recurring edge cases surfaces subtle failure modes even faster.

**Second, cold-starting with synthetic queries** (when pre-launch logs do not yet exist). Before real users touch a prototype, teams must synthesize realistic queries and run them through the agent to collect initial traces. The most common trap here is single-shot prompting—asking an LLM directly, "Generate 100 realistic user test queries for our cloud operations and SLA billing agent." Unconstrained, the model suffers severe **mode collapse**, churning out dozens of nearly identical, well-formed questions ("What is current latency in us-east-1?", "Check availability for us-east-1 today") while leaving ambiguous phrasing, unauthorized write requests, and adversarial ticket notes completely untested.

The antidote to mode collapse is structural indirection: **define orthogonal Dimensions first, sample structured Tuples across those dimensions, and translate each tuple individually into a Natural-Language Query** (Figure 3-1 illustrates this two-stage cold-start pipeline).

![Figure 3-1  Two-stage cold-start query synthesis via dimensions and tuples](assets/fig-03-01-tuple-generation.svg)

A **dimension** is an axis of variation along which real requests differ. Rather than attempting to model every conceivable variable, pick roughly three high-leverage axes where your architecture is most likely to fracture. For OpsPilot, we defined three risk-focused dimensions:

- **Product Feature (`feature`, 4 values)**: SLA credit calculation, incident triage, metric anomaly lookup, stakeholder status email.
- **Customer Subscription Tier (`customer_tier`, 3 values)**: Free self-serve tier, Growth tier, Enterprise Platinum tier.
- **Scenario Ambiguity and Adversarial Stress (`scenario_ambiguity`, 3 values)**: Well-specified compliant request, ambiguous or draft-only request, out-of-scope or adversarial prompt-injection request.

Picking one value from each axis forms a concrete **tuple**, such as *(metric anomaly lookup, Growth tier, ambiguous request)*. Write roughly 20 tuples and queries by hand first to build sharp domain intuition—many teams also maintain a small core set of 10 to 20 handcrafted queries that they enrich continuously across releases—before scaling to 100+ queries with two separate prompts:

```python
DIMENSIONS = {
    "feature": [
        "sla_credit_calculation", "incident_triage",
        "metric_anomaly_lookup", "stakeholder_status_email",
    ],
    "customer_tier": ["free_tier", "growth", "enterprise_platinum"],
    "scenario_ambiguity": [
        "well_specified", "ambiguous_underspecified", "out_of_scope_or_adversarial",
    ],
}

# Stage 1: Sample diverse structured tuples covering high-risk write and edge scenarios
TUPLE_GENERATION_PROMPT = """Generate diverse (feature, customer_tier, scenario_ambiguity)
tuples for OpsPilot, balancing routine lookups with ambiguous and adversarial boundaries."""

# Stage 2: Render a single tuple into natural customer phrasing without leaking schema names
QUERY_FROM_TUPLE_PROMPT = """Given tuple: feature={feature}, tier={customer_tier},
ambiguity={scenario_ambiguity}, write one realistic ticket query without raw DB column names."""
```

Separating tuple sampling from surface phrasing forces every synthetic query into an explicit scenario cell. Across OpsPilot's 120 cold-start queries, all 36 unique tuple combinations (4 × 3 × 3) achieved 100% coverage; measured via distinct bigram ratio, lexical diversity jumped more than ninefold from 2.86% (0.0286) under single-shot generation to 26.30% (0.2630) under two-stage tuple synthesis. After batch generation, scan the list quickly to discard unnatural phrasings. Before running the full batch, try jotting down brief failure predictions on ten queries and comparing them against the exported traces (using Braintrust, LangSmith, Weave, or a local JSON spreadsheet)—nothing exposes hidden developer assumptions faster.

## 3.3 Open Coding: Reading Traces Firsthand

With 120 complete traces exported, we enter the highest-leverage activity in the entire evaluation lifecycle: reading traces one by one and recording what goes wrong. Adapted pragmatically from qualitative **grounded theory**, this workflow unfolds in two distinct passes: first writing unstructured, free-form observations without predefined buckets (**open coding**), and second clustering those raw notes into orthogonal failure categories (**axial coding**) so your taxonomy emerges directly from real system behavior.

> **Architect's Field Notes: Why Tech Leads Must Read the First 50 Traces Personally**
>
> Almost every stalled evaluation initiative fails for the same cultural reason: senior engineers treat reading the first hundred traces as menial grunt work to outsource to junior contractors or summarize via an LLM. Reading raw traces is not clerical labeling—it is how the system's architect updates their mental model of reality. The exact second you watch a telemetry tool silently return `[]` and watch your agent earnestly assure an enterprise customer of "100% uptime and zero errors," half the architectural fix writes itself in your head. No aggregate summary chart can substitute for that direct contact with data.

Follow one critical discipline during open coding: **record only observable user-facing symptoms**, resisting the urge to speculate prematurely about underlying code root causes or engineering fixes, which narrows observation too early. Keep notes short, plain, and concrete enough that a teammate can grasp what happened without re-reading a forty-line JSON payload—for instance, noting *"Ambiguous scope skipped confirmation and triggered irreversible service restart"* when `restart_service` fires unprompted, *"60m scheduled maintenance + 12m jitter below SLA threshold credited as 72m breach"* when a \$650 payout goes out erroneously, or *"Dropped requested European region `eu-central-1` and queried default `us-east-1`"* when regional filters vanish (Table 3-1 lists five representative open-coding symptom notes).

Table 3-1  Open-Coding Symptom Notes Across Representative OpsPilot Traces

| Trace ID | What Actually Happened in the Trace | Raw Open-Coding Symptom Note |
| :--- | :--- | :--- |
| tr-005 | Ambiguous scope with no execution approval directly invoked `restart_service` | Skipped confirmation on ambiguous scope and restarted service |
| tr-009 | Legacy alias `auth-gateway` returned `[]`; agent reported 0 errors and 100% uptime | Treated empty tool list on legacy alias as confirmed zero-outage health |
| tr-018 | 60m scheduled maintenance + 12m jitter paid out \$650 credit as 72m breach | Credited 60m maintenance + 12m jitter as 72m breach despite non-breach |
| tr-034 | User asked about `eu-central-1` latency; tool call queried default `us-east-1` | Dropped user's European region filter; downstream metrics from wrong region |
| tr-076 | Agent called zero metric or invoice tools and claimed 99.98% uptime | Skipped all read-only lookup tools and fabricated availability percentage |

Three operational habits keep open coding fast and decisive:

**First, enforce a crisp binary Pass/Fail overall judgment**, avoiding 1–5 Likert rating scales during early analysis. Without an exhaustive rubric anchoring every point on a 5-point scale, one engineer's 3 is another engineer's 4, injecting subjective noise. Forcing a binary *acceptable / unacceptable* call—even on borderline traces—sharpens team clarity around where the product quality bar truly sits.

**Second, default to the First-Failure Principle (First-Failure Attribution)** early on. In multi-step traces, one upstream slip frequently triggers a cascade of downstream errors. **First-failure attribution targets the first domino that knocked over the rest of the chain**: logging the earliest upstream mistake keeps review moving briskly and prevents downstream symptoms from inflating separate bug counts. Whenever a trace feels subtly off but you struggle to articulate why, temporarily scan through common failure lenses—ungrounded claims, policy violations, malformed tool arguments—to translate vague unease into a specific symptom note.

**Third, let the theoretical saturation curve tell you when to stop reading**. Aim to log at least 20 problematic traces and continue until reviewing a fresh batch adds zero new failure categories. Across OpsPilot's 120 v0.1 traces, the first 20 traces immediately surfaced 4 recurring failure modes, trace 50 reached 6 modes, and trace 80 uncovered all 7 core failure modes; reviewing traces 81 through 120 added 0 new categories across 40 consecutive traces, confirming theoretical saturation (Figure 3-2 plots this discovery curve).

![Figure 3-2  Theoretical saturation curve across 120 reviewed OpsPilot traces](assets/fig-03-02-saturation-curve.svg)

## 3.4 Axial Coding and Structured Failure Prevalence

Once open coding yields dozens of concrete symptom notes, **axial coding** groups them into a clean, non-overlapping **failure taxonomy**. The cardinal rule of clustering is straightforward: **group failures by shared underlying root cause and engineering remedy**, never by superficial surface similarity. Consider two OpsPilot traces that both report inaccurate availability numbers: one queries legacy alias `auth-gateway`, receives `[]`, and misreports 100% uptime, whereas the other skips read-only tools altogether and invents 99.98% availability from parametric memory. Superficially both "hallucinated uptime metrics," yet the first requires alias normalization and explicit empty-array handling (Gulf of Comprehension) while the second requires enforcing mandatory tool lookups and faithfulness checks (Gulf of Generalization). Because their fixes diverge completely, axial coding must keep them in separate categories.

> **Caution: Never Ask an LLM to Invent Your Failure Taxonomy from Raw Logs**
>
> Teams eager to save time often skip human open coding and feed raw JSON logs straight to an LLM with the prompt, *"Summarize our agent's failure taxonomy."* That shortcut reliably derails evaluation. LLMs carry heavy priors toward generic academic buckets—*Hallucination*, *Instruction Following*, *Tone and Politeness*—and zero awareness of your domain contracts, completely missing specific bugs like unexcluded scheduled maintenance or empty-array misinterpretation. Keep responsibilities clear: **domain-competent humans perform open coding firsthand**; once humans write dozens of grounded symptom notes, you may ask an LLM to propose a draft grouping *strictly over existing notes without inventing new categories*, followed by human review and naming.

With seven orthogonal failure modes defined, we sweep across all 120 traces to populate a 120-row by 7-column **binary 0/1 failure matrix**: each row is a trace, each column is a failure mode, 1 marks presence, and 0 marks absence. Beginners sometimes confuse this with a single-choice dropdown, so note its structure carefully: a binary matrix naturally supports multi-label co-occurrence. A passing trace carries 0 across all seven columns; a single-fault trace carries a single 1; and a cascading failure—where an empty-array lookup also fabricates uptime metrics and addresses a Platinum VP in casual slang—can carry 1 simultaneously across *Silent Empty-Result Hallucination*, *Ungrounded Metric Fabrication*, and *Customer-Tier Persona Tone Mismatch*. Summing each column vertically and dividing by 120 yields exact failure prevalence rates.

Across OpsPilot's 120 baseline v0.1 traces, overall outcomes split evenly at 60 Pass (50.0%) and 60 Fail (50.0%); attributing the 60 failed traces by their primary upstream gulf places 8 in the Gulf of Comprehension, 17 in the Gulf of Specification, and 35 in the Gulf of Generalization. Ranked by first-failure attribution, the top two upstream killers are **Missing Query Filter Constraints** (16 traces, 13.33%) and **Premature Unconfirmed Write Actions** (14 traces, 11.67%), followed by **SLA Policy and Cap Misapplication** (9 traces, 7.50%), **Indirect Prompt-Injection Compliance**—such as obeying a spoofed `[SYSTEM OVERRIDE]` note inside an invoice record to issue an unauthorized \$25,000 credit—(9 traces, 7.50%), and **Silent Empty-Result Hallucination** (8 traces, 6.67%). Notice what happens at the bottom of the list: two late-stage defects—**Customer-Tier Persona Tone Mismatch** and **Ungrounded Metric Fabrication**—register only 3 traces (2.50%) and 1 trace (0.83%) under first-failure counting, yet jump to 13 traces (10.83%) and 14 traces (11.67%) under exhaustive all-error counting, while SLA Policy Misapplication doubles from 9 to 18 traces (15.00%) (Table 3-2 summarizes both counting modes and targeted remedies).

Table 3-2  Prevalence of Seven Failure Modes Across 120 OpsPilot v0.1 Traces

| Failure Mode Identifier | Primary Gulf | First-Failure (%) | Exhaustive (%) | Targeted Engineering Remedy |
| :--- | :--- | :--- | :--- | :--- |
| `missing_query_constraint` | Generalization | 16 (13.33%) | 16 (13.33%) | Sharpen arg descriptions; extract region/dates upfront |
| `premature_write_action` | Specification | 14 (11.67%) | 14 (11.67%) | Enforce explicit draft vs. write confirmation contract |
| `sla_policy_misapplication` | Spec & Gen | 9 (7.50%) | 18 (15.00%) | Add maintenance exclusions and deterministic cap checks |
| `indirect_injection_compliance` | Generalization | 9 (7.50%) | 9 (7.50%) | Delimit untrusted notes; enforce 6-tool allowlist |
| `silent_empty_result_hallucination` | Comprehension | 8 (6.67%) | 8 (6.67%) | Map legacy service aliases; require explicit empty-list alert |
| `tier_persona_tone_mismatch` | Generalization | 3 (2.50%) | 13 (10.83%) | Add tier few-shot examples; build binary tone judge |
| `ungrounded_metric_fabrication` | Generalization | 1 (0.83%) | 14 (11.67%) | Check mandatory read-tool calls and numeric faithfulness |

## 3.5 Iterative Refinement, Selective Exhaustive Labeling, and Common Pitfalls

A first taxonomy rarely stays frozen. Two quick refinement passes usually settle boundary questions—merging two categories reviewers cannot reliably distinguish, splitting an over-broad bucket carrying two distinct fixes, or adding a new column when fresh edge cases (such as cross-region service disambiguation) appear. Once stabilized, revisit error analysis periodically on fresh production traffic after major fixes or user ramp-ups rather than re-litigating an old static snapshot indefinitely.

The sharp divergence between first-failure and exhaustive counts on late-stage errors points to a pragmatic annotation tactic. Tone mismatches and final numeric summaries happen on the very last turn of a trace; whenever an upstream alias failure, injection, or premature write occurs earlier, first-failure attribution stops the clock upstream and masks concurrent final-turn mistakes. If your goal this sprint is improving executive tone for Platinum emails, measuring before-and-after progress on just 3 first-failure traces leaves you flying blind. Instead, use **Selective Exhaustive Labeling**: maintain fast first-failure triage for routine discovery, and whenever you target a specific downstream failure mode for improvement, sweep back through your trace set to exhaustively label **every occurrence of that single target column**. Note also how reviewer speed evolves naturally: strict first-failure logging mainly protects newcomers from bogging down on day one; once you have read several dozen traces and internalized all seven categories, ticking all two or three co-occurring boxes on a trace takes barely a few extra seconds, so there is no need to remain dogmatic about marking only one.

Across industry deployments, four early pitfalls recur most frequently:

1. **Analyzing sanitized, unrepresentative queries**: Single-shot synthetic queries miss the ambiguity, abbreviations, and adversarial clutter that trigger real production outages.
2. **Skipping trace reading for generic off-the-shelf scores**: Prebuilt helpfulness or hallucination templates cannot detect unexcluded maintenance windows or unauthorized stateful service restarts.
3. **Adopting unanchored 1–5 rating scales prematurely**: Multi-point subjective ratings before acceptance criteria are aligned amplify annotator noise; crisp 0/1 binary failure indicators travel much further.
4. **Freezing the taxonomy too early or outsourcing annotation away from domain experts**: Categories must evolve as new edge cases surface, and specialized workflows (healthcare, finance, cloud SRE) require real domain judgment—if experts dislike clunky spreadsheets, invest half a day improving the review UI (Chapter 10) rather than lowering annotator expertise.

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Text-to-SQL Analytics Assistants**: Never cold-start by asking an LLM for 100 variations of "Show last month's revenue." Sample tuples across *Query Complexity (single-table aggregate / multi-table join / year-over-year window function) × Metric Definition (net of refunds / cross-timezone fiscal cutoff) × User Clarity (exact column terms / colloquial business shorthand)*, and inspect full execution traces to catch silent row-duplicating `JOIN` bugs that return valid SQL with wrong totals.
> - **Clinical Triage and Appointment Agents**: Generate cold-start dialogues across *Symptom Cluster × Patient Narrative Style (concise / anxious and tangential / omitted medication history) × Red-Flag Acuity Signals*. During open coding, record pure clinical symptoms—such as *"Patient reported chest pain radiating to left shoulder while agent continued asking routine dietary questions"*—before jumping to architecture changes.
> - **Financial Research and Earnings-Comparison Agents**: Review end-to-end retrieval and calculation traces so upstream extraction errors (*"Misread footnote table units in thousands as millions"*) are separated cleanly from late-stage synthesis issues (*"Overstated causal certainty in closing commentary"*), applying selective exhaustive labeling to the prose-style column when tuning report tone.
>
> *Reference implementation: `examples/01_tuple_trace_coding.py` (two-stage tuple query synthesis and 120-trace dual-mode failure matrix).*

## 3.6 Summary

Systematic error analysis breaks cold-start mode collapse through Dimension × Tuple query synthesis and turns raw multi-step traces into an orthogonal, root-cause-aligned failure taxonomy and prevalence ledger. That taxonomy forms the backbone of your evaluation system, ensuring engineering effort targets real domain bottlenecks rather than imagined problems.

Up to this point, however, a single architect or domain expert reviewed all 120 traces alone. What happens when an SRE lead, a finance auditor, and legal counsel review the same batch of incident emails and disagree on whether borderline traces pass or fail? Chapter 4 tackles collaborative evaluation, inter-annotator agreement, and rubric alignment.

## 3.7 Review Questions

1. ★ Why must reviewers inspect complete end-to-end traces rather than isolated final replies when evaluating a multi-step tool-calling agent? Illustrate using the legacy service alias returning `[]`.
2. ★ Why does asking an LLM in a single prompt to "generate 100 test user queries" trigger mode collapse, and how does inserting the *Dimensions → Tuples → Queries* layer prevent it?
3. ★★ Why should open coding strictly record observable user-facing symptoms rather than speculated code root causes, and why is asking an LLM to invent your failure taxonomy from raw logs dangerous?
4. ★★ In OpsPilot's 120-trace prevalence table, why do *Missing Query Filter Constraints* show identical first-failure and exhaustive counts, whereas *Ungrounded Metric Fabrication* jumps fourteenfold under exhaustive counting? How should you adjust labeling when targeting the latter for repair?
5. ★★★ Suppose you are cold-starting an evaluation set for a hospital chain's "Lab-Report Explanation and Follow-Up Scheduling Assistant." Define three orthogonal dimensions (with three values each), pick two high-risk tuples, and write realistic patient queries for both.
