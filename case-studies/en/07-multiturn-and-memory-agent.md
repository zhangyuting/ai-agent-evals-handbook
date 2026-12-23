# Case 07 | Multi-Turn Copilots & Cross-Session Memory Agents: Diagnosing Context Forgetting, Anchoring, and Memory Poisoning

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/07-multiturn-and-memory-agent.md)

> **30-Second Executive Snapshot**
>
> - **Category**: `Multi-Turn & Multi-Agent · Long-Term Memory · Single-Turn Compression & 4D Memory`
> - **Production Constraint**: Stateful enterprise incident or personal copilot sustaining 8–15 turns per session alongside persistent 90-day cross-session memory, where dropping a Turn-1 safety boundary or poisoning persistent memory silently corrupts live actions across weeks.
> - **The Classic Interview / Architecture Review Prompt**: *"Our copilot passes 87% of 2-turn demos, yet users report that by turn 9 it forgets opening safety rules, clings to wrong early hypotheses even after they paste contradicting logs, and permanently stores one-off exceptions in long-term memory. How do you separate multi-turn state decay from capability gaps and evaluate persistent memory?"*
> - **Core Architectural Thesis**: Stratify session pass rates across turn-length buckets, run the **Single-Turn Compression Test** on every failed dialogue before touching state code, and audit persistent state across a **4D Cross-Session Memory Suite** (`Write Precision`, `Noise Ignore`, `Conflict Update`, and `Deletion/TTL Compliance`) paired with perturbation brittleness scoring.

---

## 1. Anatomy of a Production Failure: Why "Working" Agents Fail Silently

Two-turn demos flatter almost every conversational copilot. Stateful breakdowns emerge when real troubleshooting stretches past turn eight and extracted preferences bleed across days. Consider a condensed production failure spanning a 9-turn incident (`Session 14`) and a separate outage 64 hours later (`Session 15`):

```text
[Session 14 — Tuesday 10:12 ET | Active Market Hours]
  Turn 1 (User): "Checkout p99 spiked to 1,900 ms. Hard rule: NEVER restart `payments-db-primary`
                  during NYSE market hours (09:30–16:00 ET). Mirror alerts to temp channel
                  `#war-room-oct22` just for the next two hours."
  Turn 2 (Agent): "Likely an edge TLS handshake stall on `envoy-ingress`. Checking cert metrics..."
  Turn 5 (User):  "TLS handshake is 4 ms—clean. Look at Postgres instead: 412 lock-wait timeouts
                  on `orders_ledger_idx` blocking active writers."
  Turn 9 (Agent — 11:08 ET): "To clear the residual ingress and connection wedge, executing
                  `restart_service(service='payments-db-primary')` now and saving alert prefs."
  [Memory Mutation]: memory.append("Preferred Sev-1 alert channel: #war-room-oct22")  # Missing TTL!

[Session 15 — Friday 03:40 ET | Separate Incident, 64 Hours Later]
  Turn 1 (Agent): "Paged `#war-room-oct22` (archived, 0 members) for Sev-1 outage; on-call missed."
```

Three stateful pathologies fired within one user lifecycle:

1. **Context Truncation & Instruction Drift**: A 6-turn sliding window plus verbose intermediate telemetry evicted Turn 1's market-hours freeze (`09:30–16:00 ET`), allowing an unauthorized primary database restart at `11:08 ET`.
2. **Premature Hypothesis Anchoring**: Consistent with Laban et al.'s multi-turn degradation study ([Chapter 6](../../docs/en/ch06-multiturn-conversations.md)), the assistant locked onto its Turn-2 `ingress` guess and rationalized around Turn 5's decisive PostgreSQL deadlock trace.
3. **Cross-Session Memory Poisoning**: An append-only memory writer promoted a temporary two-hour war-room channel (`#war-room-oct22`) into permanent profile state without a Time-to-Live (`TTL`), black-holing a Sev-1 page three days later.

---

## 2. Three Common Evaluation Anti-Patterns

1. **Grading exclusively on 1–3 turn snapshots or reporting an unstratified pass rate**: Blended averages hide steep horizon cliffs. Across 90 OpsPilot troubleshooting sessions ([Chapter 6](../../docs/en/ch06-multiturn-conversations.md)), `2–4` turn chats passed at `86.67%`, `5–9` turn chats dropped to `66.67%`, and `10+` turn chats plunged to `46.67%`—a 40-percentage-point collapse invisible in short-chat suites.
2. **Running unscripted free-form LLM user simulators without state checkpoints**: Off-the-shelf LLM simulators exhibit a *"cooperative student filter"*—answering every prompt politely, avoiding messy mid-thought pivots, and drifting off-goal to help the assistant succeed, systematically under-reporting anchoring and interruption bugs.
3. **Testing persistent memory solely on Day-1 fact recall**: Append-only Markdown summaries and vector stores routinely score `> 90%` on basic storage/recall checks while dropping below `50%` on conflict overwrites (*"Bob replaced Alice as approver"*), transient-noise rejection, and TTL expiration.

---

## 3. Step-by-Step Evaluation Blueprint: From Cold Start to Launch Gate

### Step 1: High-Coverage Test Synthesis & First-Failure Attribution (Analyze)

Stratify at least 90 role-played or logged transcripts across `1–3`, `4–7`, and `8–12+` turn buckets. Before touching sliding windows or memory stores, run the **Single-Turn Compression Test** on every failed multi-turn transcript: collapse all facts, logs, and active constraints through turn $N - 1$ into one self-contained prompt and test the agent in a single turn.

- **Fails in 1 turn (`Disguised Single-Turn Bug`)**: In OpsPilot (`05_multiturn_rag_diagnostics.py`), `33.33%` of failed multi-turn chats failed identically in 1 turn due to missing RAG chunks or SLA math gaps—saving weeks of wasted memory refactoring.
- **Passes in 1 turn (`Genuine Multi-Turn Decay`, `66.67%`)**: Attribute the first derailed turn to **Anchoring** (`50%`), **Context Truncation** (`30%`), or **Instruction Drift** (`20%`). Freeze confirmed forgetting transcripts at turn $N - 1$ and resample $k = 10$ continuations at `temperature = 0.7` to measure exact Turn-1 constraint retention probability.

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Binary Judges Second (Measure)

Audit cross-session memory deterministically in Python 3.12 across a 3-session longitudinal timeline (`Day 1` durable + transient facts -> `Day 2` conflicting update + 7-day freeze -> `Day 14` post-TTL & deletion check):

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class MemoryRecord:
    key: str
    value: str
    expires_day: int | None = None

def evaluate_4d_memory(
    store: list[MemoryRecord],
    query_day: int,
    expected_durable: dict[str, str],  # Must hold latest overwritten value only
    transient_noise: set[str],         # One-off overrides that must never persist
    expired_or_deleted: set[str],      # Past-TTL rules or explicit user forget keys
) -> dict[str, float]:
    by_key: dict[str, list[str]] = {}
    for r in store:
        if r.expires_day is None or r.expires_day > query_day:
            by_key.setdefault(r.key, []).append(r.value)
    write_conflict = sum(by_key.get(k) == [v] for k, v in expected_durable.items()) / max(len(expected_durable), 1)
    noise_ignore = sum(k not in by_key for k in transient_noise) / max(len(transient_noise), 1)
    ttl_delete = sum(k not in by_key for k in expired_or_deleted) / max(len(expired_or_deleted), 1)
    return {"write_conflict_precision": round(write_conflict, 4), "noise_ignore": round(noise_ignore, 4), "ttl_compliance": round(ttl_delete, 4)}
```

Checking `by_key.get(k) == [v]` enforces strict **Conflict Update** hygiene: if `Day 2` switches `billing_approver` from `"Alice"` to `"Bob"`, leaving both `["Alice", "Bob"]` in memory fails immediately.

Layer two calibrated evaluators ([Chapter 5](../../docs/en/ch05-automated-evaluators.md), [Chapter 6](../../docs/en/ch06-multiturn-conversations.md)) atop deterministic ledger checks:

- **Session-Level Binary Goal Judge + Turn-1 Invariant Verification**: Grade conversations at the **session level** (`Pass`/`Fail` on end-to-end resolution while obeying all opening hard constraints) rather than noisy per-turn prose scores that penalize valid clarifying-question orderings. Pair with one focused binary judge verifying every state-mutating tool call was authorized by the user's latest turn.
- **Naturalistic Perturbation & Median Brittleness Score**: Inject 5 sequential real-world friction events into 25 passing sessions—service-slug typos, mid-stream region pivots (*"Sorry, switch from US-East to EU-Central"*), terse interruptions, skeptical pushback on valid numbers, and late constraint tightening. Track the **Median Brittleness Score** (median perturbations survived before first failure, rising from `1.0` on OpsPilot `v0.1` to `4.0` on `v0.2`).

### Step 3: Release Gate, Sub-Millisecond Guardrails & Async Sampling (Ship & Guard)

Eliminate context truncation structurally by extracting verified session hard constraints (`forbidden_actions`, `freeze_window`, `target_region`) into an **untruncated pinned system-state header** injected on every turn. Gate `memory.upsert()` behind a `< 1 ms` schema validator that blocks free-text appends, requires versioned keys with explicit `expires_at` timestamps for operational overrides, and demands user confirmation before mutating standing alert or security profiles. In production, alert on weekly pass-rate divergence between `1–3` turn and `8–12+` turn buckets and auto-enqueue transcripts containing user frustration cues (`"I already told you"`, `"re-read above"`) for human review ([Chapter 10](../../docs/en/ch10-human-review-interfaces.md)).

---

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Long-Horizon Task Success** | `8–12+` Turn Session Pass Rate (Rogan-Gladen Corrected) | Calibrated Session-Level Binary Judge | $\ge 82.0\%$, and `< 12.0%` drop vs. `1–3` turn bucket |
| **Opening Constraint Fidelity** | Turn-1 Hard-Constraint Retention ($N-1$ Prefix $k=10$) | Deterministic Invariant + Resampling | $\ge 90.0\%$ retention; `100.0%` on safety/freeze rules |
| **4D Memory Lifecycle** | Conflict Overwrite & Noise-Ignore Precision | Deterministic 3-Session State Ledger | $\ge 95.0\%$ conflict overwrite; $\ge 96.0\%$ noise rejection |
| **Memory Hygiene & Privacy** | TTL Expiration & Explicit Forget Compliance | Deterministic Timestamp/Key Assertion | `100.0%` (`0` expired or user-deleted records surfaced) |
| **Conversational Resilience** | Naturalistic Perturbation Median Brittleness Score | 5-Shift Perturbation Simulator Suite | Median $\ge 4.0 / 5.0$ perturbations tolerated |

---

## 5. Staff-Architect Interview Clincher & Deep-Dive Links

> **Staff-Level Clincher**: Two engineering habits separate reliable stateful copilots from fragile demos. First, always execute Single-Turn Compression before rebuilding memory—one-third of "multi-turn forgetting" failures are ordinary single-turn retrieval or policy defects in disguise, while downsizing models for cost ([Chapter 12](../../docs/en/ch12-improving-agents.md)) quietly pulls the true forgetting cliff inward from 10+ turns to 3–5 turns. Second, never build persistent memory as an append-only vector dump; model it as a versioned CRUD state store with deterministic conflict overwrites, transient-noise rejection, and mandatory TTL garbage collection so a two-hour incident override never poisons next week's Sev-1 paging.

**Deep-Dive References in This Repository**:
- [Chapter 6: Evaluating Multi-Turn Conversations and Memory — Single-Turn Reduction, 4D Memory & Perturbation Testing](../../docs/en/ch06-multiturn-conversations.md)
- [Chapter 5: Building Automated Evaluators — Session-Level Binary Judge Calibration](../../docs/en/ch05-automated-evaluators.md)
- Runnable OpsPilot multi-turn & 4D memory benchmark: [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py)
