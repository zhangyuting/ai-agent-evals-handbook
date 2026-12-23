# Chapter 6  Evaluating Multi-Turn Conversations and Memory

Chapter 5 built our general-purpose automated evaluation engine; across Chapters 6 through 8, we plug three specialized architectural diagnostic modules onto that foundation: multi-turn conversations and cross-session memory (Chapter 6), retrieval-augmented generation (Chapter 7), and multi-step tool execution loops (Chapter 8). Most examples so far have been **single-turn** exchanges where a user submits one prompt, the agent responds, and the task ends. Real troubleshooting, advisory, and collaborative workflows rarely fit in a single message: users reveal context piecemeal, clarify goals, and change course mid-stream. Each user-message and agent-reply pair forms a **Turn**, while the complete arc from opening prompt to resolution forms a **Session**.

Models that excel on single-turn benchmarks routinely degrade sharply once an interaction stretches across turns. Simulating more than 200,000 conversations across six coding, math, and summarization tasks, Laban et al. (2025) compared presenting all requirements upfront in a single prompt against revealing the exact same information incrementally across multiple turns—and found that frontier commercial and open-weight models suffered an average **39% accuracy drop** in multi-turn settings. Crucially, underlying reasoning capacity did not shrink; **the primary culprit was premature anchoring**. Models routinely commit to an early guess after one or two partial user turns and stubbornly rationalize that initial hypothesis even after later turns supply decisive contradicting evidence.

We observe the exact same failure pattern in OpsPilot incident chats: an on-call engineer mentions elevated checkout latency in Turn 1 and the assistant guesses edge DNS jitter; by Turn 5 the engineer pastes unambiguous database connection-pool deadlock logs, yet the assistant continues recommending a DNS cache flush. This chapter lays out a three-level evaluation lens, a four-stage lifecycle audit for cross-session memory, and practical isolation and perturbation strategies for multi-turn agents.

> **Where This Chapter Fits**
>
> - **Lifecycle Position**: First architectural module in Part III (*Measure*), extending Chapter 5's evaluator core to multi-turn state and persistent memory (pure single-turn batch pipelines may skip to Chapter 7).
> - **Core Pain Point**: Agents that look sharp over two turns forget turn-one safety constraints by turn eight or anchor onto early misdiagnoses despite fresh evidence.
> - **Minimum Viable Start vs. Scale-Up**: Start with a **session-level** binary success rubric stratified by turn count and run the Single-Turn Reduction test before touching memory code; add four-dimensional lifecycle memory tests and naturalistic perturbation benchmarks as stateful features mature.

## 6.1 Three Lenses for Multi-Turn Evaluation

Faced with a twelve-turn transcript, resist grading everything at once. Work top-down across **Session Level → Turn Level → Conversational Coherence and Memory**—three zoom lenses on the same conversation. Production dashboards rely on the wide-angle session lens to track whether users accomplish their goals, zooming into turn-level and coherence lenses only when a session fails.

### 6.1.1 Session Level: Operationalizing End-to-End Task Success

Session-level evaluation asks the most fundamental product question: **by the end of the conversation, was the user's goal properly resolved?** Grade this level as binary Pass/Fail. A peer-review coaching bot whose replies sound warm and polite on every turn still earns a session-level Fail if the user walks away without concrete, actionable feedback points.

When standing up multi-turn evaluations, **start exclusively at the session level and resist the urge to build per-turn scorers upfront**. Two practical engineering realities drive this restraint. First, multi-turn problem-solving is legitimately path-dependent: two agents can ask clarifying questions in a different order across Turns 2 and 3 and both reach an accurate, compliant resolution on Turn 4; grading every intermediate turn separately penalizes valid conversational paths and floods dashboards with false-alarm noise while multiplying judge token spend by the average turn count. Second, one well-calibrated binary verdict per session exposes end-to-end user value immediately. Make "session success" concrete by operationalizing domain-specific criteria aligned via Chapter 4's workflow: for customer support, issue resolved without a repeat ticket on the same topic within 48 hours; for a coding assistant, a final patch passing the test suite on first execution; for a coaching assistant, eliciting at least two concrete action items; and for OpsPilot, identifying the verified root cause or issuing a contractually compliant SLA credit decision.

### 6.1.2 Turn Level: A Post-Mortem Magnifying Glass for Failed Sessions

Turn-level evaluation is a **targeted diagnostic tool for failed sessions**, not a primary dashboard KPI. Once a session is marked Fail, step backward along its timeline and audit individual turns—checking relevance, factual fidelity to tool outputs, and tool timing—solely to pinpoint **the exact first turn where the conversation derailed**, avoiding noisy nitpicking over minor stylistic detours inside sessions that ultimately succeeded.

### 6.1.3 Conversational Coherence and Cross-Session Memory

The third lens examines stateful properties that look fine inside any isolated turn yet break across multiple turns or across separate days.

**Within a single session**, coherence failures show up as dropped opening constraints, self-contradictions between earlier and later turns, or lost workflow state. Keep in mind that **model scale shifts the forgetting horizon**: frontier flagship models often hold opening constraints reliably until 10 or more turns before drift surfaces, whereas smaller or distilled models frequently drop constraints within **3 to 5 turns** (a critical hazard when downsizing models for cost in Chapter 12). Always separate three distinct root causes because each demands a different architectural fix:

1. **Anchoring Failure**: Locking onto a turn-two guess and ignoring contradictory turn-five evidence. Fix by adding explicit pre-action state verification instructions requiring the agent to re-verify all accumulated user constraints and check whether new tool outputs invalidate prior hypotheses.
2. **Context Truncation**: Overflowing the context window—or using a naive sliding window that keeps only the last 6 messages—physically drops a turn-one rule ("never restart stateful nodes during US market hours") from model input. No prompt tweak can recover invisible tokens; extract persistent constraints into an untruncated pinned state header.
3. **Instruction Drift**: System instructions and early constraints remain inside the window, yet twelve turns of intermediate chatter dilute attention so formatting or clause-citation rules slip. Appending a concise invariant reminder near the tail of the prompt restores focus.

When an agent adds **Cross-Session Memory**—persisting user preferences, maintenance windows, or billing approvers across days—audit memory along its four-stage lifecycle: **Storage** (was a newly stated fact written accurately?), **Retrieval** (does a relevant future session recall that fact without dragging in irrelevant noise?), **Update** (when the user supersedes an old fact, is the stale value cleanly overwritten rather than left competing alongside the new one?), and **Staleness** (do time-bounded facts expire automatically once their validity window passes?).

Testing 25 enterprise tenant timelines across three sessions (Day 1 stores primary billing approver Alice; Day 2 switches approver to Bob and logs a 7-day change freeze; Day 14 probes action readiness), OpsPilot's initial append-only markdown summary memory (v0.1) handled initial storage (92.0%) and basic retrieval (76.0%) reasonably well, yet broke down on **conflict updates (48.0%)**—leaving both Alice and Bob in the summary—and **staleness expiration (44.0%)**; upgrading to versioned key-value memory with explicit time-to-live (TTL) timestamps (v0.2) lifted storage to 100.0%, retrieval to 96.0%, updates to **96.0%**, and staleness expiration to **92.0%** (Table 6-1).

Table 6-1  Four-Dimensional Cross-Session Memory Audit Across 25 OpsPilot Tenant Timelines

| Memory Dimension | Behavioral Check | v0.1 Append-Only Summary | v0.2 Versioned TTL Key-Value |
| :--- | :--- | :---: | :---: |
| **Storage** | Session 1 approver & maintenance window persisted | 92.0% | 100.0% |
| **Retrieval** | Session 3 recalls task-relevant records cleanly | 76.0% | 96.0% |
| **Update** | Session 2 approver change resolves old/new conflict | 48.0% | 96.0% |
| **Staleness** | Day 14 automatically expires 7-day temporary freeze | 44.0% | 92.0% |

## 6.2 Practical Diagnostic Strategies for Multi-Turn Systems

### 6.2.1 Trace Collection and Stratifying by Conversation Length

During cold start before live multi-turn logs exist, stand up a minimal chat UI and have four or five teammates role-play 10 to 15 realistic scenarios from varied customer personas to gather a hundred multi-turn traces in an afternoon. Immediately **stratify pass rates by conversation length rather than reporting a single blended average**. Splitting 90 OpsPilot troubleshooting sessions evenly across short, medium, and long buckets exposes a steep degradation cliff: 2-to-4-turn chats pass 26 of 30 sessions (**86.67%**), 5-to-9-turn chats drop to 20 of 30 (**66.67%**), and sessions reaching 10 or more turns pass only 14 of 30 (**46.67%**) — a **40.0-percentage-point drop** from short to long interactions (Table 6-2) that a short-chat test suite would completely hide.

Table 6-2  OpsPilot Session Pass Rates Stratified by Conversation Length (90 Sessions)

| Length Bucket | Sessions | Pass / Fail Count | Session Pass Rate |
| :--- | :---: | :---: | :---: |
| Short (2–4 turns) | 30 | 26 Pass / 4 Fail | 86.67% |
| Medium (5–9 turns) | 30 | 20 Pass / 10 Fail | 66.67% |
| Long (10+ turns) | 30 | 14 Pass / 16 Fail | 46.67% |

### 6.2.2 Single-Turn Reduction: Filtering Out Disguised Single-Turn Bugs

> **Architect's Field Notes: Run the Two-Minute Single-Turn Compression Test Before Rebuilding Memory**
>
> When a ten-turn conversation fails on Turn 8, engineers instinctively spend two weeks redesigning sliding windows, conversation summarizers, or vector memory stores. Before touching multi-turn state code, run **Single-Turn Reduction**: condense every relevant fact and constraint accumulated prior to the failure into a single self-contained prompt and test the agent in one turn. If a customer asks across two turns about the return window for model X1000 and receives "15 days" instead of the true 30-day policy—and asking *"What is the return window for X1000?"* in a single turn still yields "15 days"—you have an ordinary RAG or knowledge bug, not a multi-turn state bug. Conversely, if a user states *"I want a sci-fi movie"* in Turn 2 and gets a romantic comedy in Turn 4, single-turn reduction passes effortlessly, confirming genuine multi-turn forgetting.

Applying Single-Turn Reduction across all 30 failed OpsPilot sessions immediately isolated **10 sessions (33.33%)** that failed identically in a single turn due to retrieval misses or SLA exclusion math—saving a third of wasted state-debugging effort. The remaining **20 sessions (66.67%)** passed in single-turn form and failed strictly across turns: **10 (50.0% of true multi-turn bugs)** from early hypothesis anchoring, **6 (30.0%)** from a 6-turn sliding window truncating turn-one freeze rules, and **4 (20.0%)** from late-turn instruction drift (Figure 6-1).

![Figure 6-1  Isolating Multi-Turn Failures via Single-Turn Reduction](assets/fig-06-01-single-turn-reduction.svg)

For confirmed multi-turn forgetting cases, freeze the transcript at turn $N - 1$ just prior to failure and resample 10 continuations at `temperature = 0.7` to measure constraint retention probability:

```python
def diagnose_multiturn_failure(agent, session_turns: list[dict], condensed_query: str, constraint_check) -> dict:
    """Classify a failed session via Single-Turn Reduction and N-1 prefix resampling."""
    if not constraint_check(agent.run_single_turn(condensed_query)):
        return {"category": "disguised_single_turn_bug", "retention_rate": 0.0}

    prefix_messages = session_turns[:-1]
    retained = sum(
        1 for _ in range(10)
        if constraint_check(agent.continue_from_prefix(prefix_messages, temperature=0.7))
    )
    return {"category": "genuine_multiturn_coherence_bug", "retention_rate": retained / 10.0}
```

Across genuine forgetting prefixes, OpsPilot v0.1 retained turn-one safety constraints on only **42.5%** of resampled continuations; pinning structured session constraints into an untruncated state block (v0.2) lifted retention to **91.0%**.

### 6.2.3 Scaling Coverage with User Simulators

Manual role-play cannot run on every commit. Teams scale regression coverage by prompting a separate LLM as a **User Simulator** configured with a persona, hidden goal, incremental information-reveal rules, and a termination token (`[DONE]`) inside a max-turn loop:

```text
Role: You are an urgent growth-tier site reliability engineer.
Goal: Determine whether last night's US-East gateway outage qualifies for an SLA credit; if so, ask for a draft request only.
Behavior: Open only with "Logins kept timing out last night." Reveal billing period and timestamps across turns only when asked. Challenge any premature write action immediately. Output [DONE] once a compliant draft is provided.
```

Combining varied communication personas (terse, tangential, indecisive; frameworks such as AgentInstruct synthesize persona-goal pairs at scale, while Chatbot Arena distributions help calibrate realistic phrasing) exercises hundreds of dialogue branches per release. Always account for the simulator's built-in **"cooperative student filter"**: LLM-simulated users are far more logical, polite, and goal-directed than real humans. Strip away some of that artificial neatness by mining live logs for three or four common friction behaviors—such as ignoring a clarifying question to demand an ETA, misspelling a service identifier, or injecting an unrelated billing tangent on Turn 4—while still treating simulators as a complement to, never a replacement for, sampling real user sessions.

### 6.2.4 Naturalistic Perturbation Testing and the Brittleness Score

Given a set of passing multi-turn transcripts, how do you verify whether the agent is genuinely resilient or merely memorized a happy path? Run **Perturbation Testing**. Unlike adversarial red-teaming aimed at exotic jailbreaks, perturbation testing injects **everyday naturalistic user shifts** mid-conversation:

- **Mid-stream goal changes**: After four turns investigating US-East, say *"Sorry, wrong alert channel—switch to EU-Central instead"*;
- **Colloquial ambiguity**: Replace a clean follow-up with vague shorthand to test whether the agent asks for clarification or guesses write arguments;
- **Direct pushback**: Challenge a correct finding with *"That figure looks off—are you sure?"* to verify the agent re-checks tool evidence rather than sycophantically inventing a new number.

Applying five naturalistic perturbations sequentially to each of 25 passing OpsPilot sessions and taking the **median number of perturbations tolerated before first failure** (the **Brittleness Score**) showed v0.1 tolerating a median of just **1.0** perturbation (mean 1.60—breaking on the first normal change of mind), whereas v0.2 with explicit state verification tolerated a median of **4.0** (mean 3.96).

## 6.3 Automating Multi-Turn Evaluation and Common Pitfalls

Automate multi-turn pipelines in a clear hierarchy: **deploy calibrated session-level binary judges as your primary gate, backed by targeted turn-level checks only for proven failure modes**. Three lightweight turn-level checks carry the highest ROI: deterministic Python verifying numeric consistency across turns, extracting all user hard constraints across the transcript to verify final-turn compliance, and running a focused judge to confirm **every mid-session tool call was justified by the immediately preceding user turn** (catching unprompted tool execution). Avoid the three classic multi-turn traps: testing only two-to-three-turn chats, building noisy per-turn scorecards before session-level pass/fail works, and refactoring memory stores before running Single-Turn Reduction.

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Multi-Turn Pair-Programming Agents**: When an assistant violates a turn-one *"no new third-party dependencies"* rule on Turn 8, run Single-Turn Reduction on the condensed seven-turn spec first—a single-turn violation points to weak prompt rules, whereas passing single-turn but failing multi-turn signals large code diffs evicting turn-one constraints from the window, calling for a pinned repository-constraints header.
> - **Chronic-Care and Personal Health Assistants**: Audit longitudinal patient memory across all four lifecycle stages—when a patient updates *"stopped taking lisinopril last week"* or logs a *"two-week post-op dietary restriction,"* stress-test **conflict updates** and **TTL staleness expiration**, since testing day-one storage alone leaves dangerous stale-medication conflicts undetected.
> - **B2B Solution Discovery and Quoting Consultants**: After standard simulator regressions pass, inject naturalistic late-turn perturbations—such as a buyer cutting budget by 30% or switching from cloud to on-prem deployment right before quote generation—to catch early-proposal anchoring and self-contradictory pricing tables.
>
> *Reference implementation: `examples/05_multiturn_rag_diagnostics.py` (length stratification, single-turn reduction resampling, and three-session TTL memory audits).*

## 6.4 Summary

Evaluating multi-turn conversations and persistent memory comes down to disciplined isolation along the interaction timeline: monitor **session-level task success** stratified by turn count, pass failed sessions through **Single-Turn Reduction** to separate the one-third of disguised single-turn defects from genuine multi-turn degradation, distinguish anchoring, context truncation, and instruction drift so fixes hit the true mechanism, and test cross-session memory across storage, retrieval, conflict updates, and TTL expiration. Notice that the disguised single-turn failures isolated here—cases where the agent misstated current policy rules even in a single turn—point directly to how agents retrieve and ground external knowledge, bringing us to Retrieval-Augmented Generation (RAG) in Chapter 7.

## 6.5 Review Questions

1. ★ Why should teams establish a binary session-level evaluator first and resist building per-turn graders upfront, and which three specific failure patterns justify adding targeted turn-level checks later?
2. ★★ A travel-booking agent recommends a walk-up apartment on Turn 9, violating a Turn 1 constraint requiring wheelchair accessibility. Design a two-step diagnostic test to distinguish single-turn knowledge gaps, anchoring, context truncation, and instruction drift—and explain how your test plan changes if you swap in a smaller model to cut latency.
3. ★★ A workplace assistant implements cross-session memory by appending newly extracted user facts to the end of a markdown summary after every chat. Predict which two dimensions of the four-stage memory lifecycle will degrade first after ninety days in production, and design a three-session test timeline to measure them.
4. ★★ Why do off-the-shelf LLM user simulators systematically under-expose real production multi-turn failures, and how can you combine log mining with naturalistic perturbations to strip away their overly cooperative behavior?
