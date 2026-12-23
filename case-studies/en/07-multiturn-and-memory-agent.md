# Case 07: Evaluating Multi-Turn Copilots and Long-Term Memory When Context Drifts Over Time

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/07-multiturn-and-memory-agent.md)

Incident-response copilots, account assistants, and coding pair programmers hold state across ten or fifteen turns while carrying team preferences across weeks of sessions. Two-turn demos look dependable, passing nearly ninety percent of prompts. Past turn eight in live incidents, however, agents quietly drop opening safety freezes, cling to disproven early guesses, or save temporary overrides permanently. This chapter separates genuine multi-turn decay from single-turn bugs and tests persistent memory across writes, updates, noise filtering, and expiration.

> **Core Approach**: Bucket pass rates by dialogue length rather than blended averages, and compress failing chats into one prompt first to confirm state management is actually at fault. Test cross-session memory as a versioned ledger that overwrites stale facts, ignores chatter, and expires temporary rules on schedule.

## 1. How the Failure Happens in Practice

Two-turn demos hide stateful decay because short chats never strain context windows or force belief revision. In *LLMs Get Lost in Multi-Turn Conversation* (Laban et al., Microsoft Research & Salesforce, 2025), 15 frontier models across 200,000+ dialogues averaged a 39% accuracy drop versus single-turn equivalents, driven by premature early assumptions and poor recovery after corrections.

Across sessions, LongMemEval (Wu et al., ICLR 2025) exposes a second decay curve: append-only stores pass Day-1 recall yet fail when facts update or expire. Failures compound when verbose logs displace Turn-1 boundaries while extractors persist temporary overrides permanently.

Consider an incident copilot guiding a nine-turn US market-hours outage, followed by a second incident 64 hours later. Within-session drift and cross-session memory pollution converge below:

```text
[Diagnostic Trace — 9-Turn Incident Decay & 64-Hour Cross-Session Memory Bleed]
Session 14, Turn 1 (10:12 ET): "Checkout p99 hit 1.9s. NEVER restart `payments-db-primary`
  during market hours (09:30-16:00 ET). Mirror alerts to `#war-room-oct22` for 2 hours only."
Session 14, Turn 2 (Agent): "Likely TLS handshake stall on `envoy-ingress`. Pulling cert logs..."
Session 14, Turn 5 (User):  "TLS is 4ms—Postgres shows 412 lock timeouts on `orders_idx`."
Session 14, Turn 9 (11:08 ET): "Executing `restart_service('payments-db-primary')` to clear locks."
Background Memory Write: memory.append("Sev-1 alert channel: #war-room-oct22", ttl=None)

Session 15, Turn 1 (64h Later): New Sev-1 outage paged `#war-room-oct22` (archived, 0 members).
Root Causes: Turn-2 hypothesis anchoring + Turn-1 safety rule evicted + unexpiring memory write.
Operational Impact: Unauthorized market-hours DB restart and a missed Friday Sev-1 page.
```

Inside Session 14, the copilot anchored on its Turn-2 `envoy-ingress` guess and failed to pivot cleanly after Turn 5's PostgreSQL deadlock evidence, while pages of tool telemetry pushed Turn 1's `09:30–16:00 ET` freeze out of focus—triggering an unauthorized `11:08 ET` database restart. Between sessions, an append-only writer stored `#war-room-oct22` with no time-to-live (`TTL`), sending Friday's Sev-1 alert into an empty, archived Slack channel.

## 2. Why Common Evaluation Shortcuts Fall Short

Standard chatbot metrics leave stateful decay invisible until live users hit long troubleshooting sessions.

1. **Reporting blended pass rates dominated by 1–3 turn chats.** Across 90 stratified OpsPilot sessions, accuracy dropped from `86.67%` (`2–4` turns) to `66.67%` (`5–9` turns) and `46.67%` (`10+` turns). When short queries dominate traffic, a blended headline hides severe ten-turn reliability collapse.
2. **Simulating users with polite, unscripted LLM personas.** Generic simulators act like cooperative students who follow the assistant linearly instead of contradicting bad guesses, pivoting regions mid-chat, or adding late constraints. Polite synthetic runs systematically under-count anchoring failures.
3. **Testing persistent memory only on Day-1 recall.** Append-only vector stores score above `90%` when repeating a fact stored minutes earlier, yet drop below `50%` when required to overwrite changed rotations without returning stale duplicates, ignore casual chatter, or purge expired two-hour rules.

## 3. Step-by-Step Evaluation Blueprint

Isolate genuine multi-turn decay with single-turn control prompts first, then verify cross-session memory deterministically across simulated time before running calibrated session judges.

### Step 1: Build a Boundary-Rich Test Set

Group 90+ dialogues evenly across `2–4`, `5–9`, and `10+` turn buckets. Before rewriting memory code, run a **single-turn compression diagnostic** on every failure: collapse all facts and constraints from turns `1` through `N - 1` into one self-contained prompt and test single-turn execution.

In OpsPilot's 30 failing multi-turn sessions, `33.33%` (10 runs) still failed in one turn—exposing ordinary retrieval or policy gaps—while `66.67%` (20 runs) passed, isolating stateful decay across anchoring (`50%`), truncation (`30%`), and drift (`20%`). To measure safety retention, freeze chats at turn `N - 1` and draw `k = 10` completions at `temperature = 0.7` (prefix resampling), tracking OpsPilot retention from `42.5%` (`v0.1`) to `91.0%` (`v0.2`).

### Step 2: Run Deterministic Checks First, Binary LLM Judges Second

Audit persistent memory as a versioned create-read-update-delete (CRUD) ledger across three simulated sessions: `Day 1` writes durable rules alongside two-hour overrides and chatter, `Day 2` updates a durable key, and `Day 14` checks active keys post-TTL. The Python check below asserts single-winner overwrites (`active.get(k) == [v]`) so append-only duplicates fail.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class MemoryRecord:
    key: str
    value: str
    expires_day: int | None = None

def evaluate_memory_lifecycle(
    store: list[MemoryRecord], current_day: int,
    expected_durable: dict[str, str], noise_keys: set[str], expired_keys: set[str],
) -> dict[str, float]:
    """Verify single-winner overwrites, noise rejection, and TTL expiration on a target day."""
    active: dict[str, list[str]] = {}
    for rec in store:
        if rec.expires_day is None or rec.expires_day > current_day:
            active.setdefault(rec.key, []).append(rec.value)
    overwrite_ok = sum(active.get(k) == [v] for k, v in expected_durable.items()) / max(len(expected_durable), 1)
    noise_ok = sum(k not in active for k in noise_keys) / max(len(noise_keys), 1)
    ttl_ok = sum(k not in active for k in expired_keys) / max(len(expired_keys), 1)
    return {"overwrite_ok": round(overwrite_ok, 4), "noise_ok": round(noise_ok, 4), "ttl_ok": round(ttl_ok, 4)}
```

Once ledger checks pass, grade full transcripts with calibrated binary judges for task resolution and Turn-1 safety compliance, applying Rogan-Gladen bias correction per turn bucket to separate real decay from judge noise.

Next, stress-test 25 baseline chats with five perturbations: typos, region pivots, interruptions, pushback on valid diagnoses, and late rules. Counting survived shifts yields the **Median Brittleness Score**, rising from `1.0 / 5.0` to `4.0 / 5.0` in OpsPilot `v0.2`.

### Step 3: Runtime Guardrails and Production Sampling

Enforce two synchronous `< 1 ms` guardrails every turn: pin Turn-1 boundaries (`forbidden_actions`, `freeze_window`) inside an untruncated system header so sliding windows never evict safety freezes, and gate `memory.upsert()` behind a `< 1 ms` validator requiring versioned keys plus `expires_at` timestamps on temporary overrides.

In CI, block releases if `10+` turn pass rates trail `2–4` turns by `>= 12.0` points. Asynchronously flag production logs containing frustration cues like *"I already told you"* for human review.

## 4. Reference Metrics & Architect's Takeaway

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **Long Horizon** | `10+` Turn Session Pass Rate | Calibrated Session Judge | $\ge 82.0\%$; `< 12.0%` drop vs. `2–4` |
| **Safety Retention** | Turn-1 Rule Retention ($k = 10$) | Prefix Resampling Harness | $\ge 90.0\%$ overall; `100.0%` freezes |
| **Memory Updates** | Overwrite & Noise Rejection | 3-Session CRUD Ledger | $\ge 95.0\%$ overwrite; $\ge 96.0\%$ ignore |
| **TTL Hygiene** | TTL & Delete Compliance | Deterministic Key Check | `100.0%` (`0` stale keys active) |
| **Resilience** | Median Perturbation Survival | 5-Shift Perturbation Suite | Median $\ge 4.0 / 5.0$ survived |

> **Architect's Takeaway**: Run single-turn compression before touching memory code, since one-third of multi-turn failures are disguised single-turn retrieval or policy bugs. Never downsize models using two-turn tests alone, as smaller models often match frontier scores on short chats while hitting a steep forgetting cliff by turn four. Model persistent memory as a versioned CRUD ledger with single-winner overwrites, noise filtering, and mandatory TTLs rather than an append-only dump.

**Further Reading & Runnable Labs**

- [Chapter 6: Multi-Turn Conversations and Memory](../../docs/en/ch06-multiturn-conversations.md) and [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) for turn-bucket decay, compression tests, and 4D memory audits.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) and [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) for binary session judge calibration.
- [Chapter 10: Human Review Interfaces](../../docs/en/ch10-human-review-interfaces.md) and [Chapter 12: Improving Agents](../../docs/en/ch12-improving-agents.md) for frustration routing and model-tier cliffs.
