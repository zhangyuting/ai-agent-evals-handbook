# Case 07 | Multi-Turn Copilots & Cross-Session Memory Agents: Diagnosing Context Forgetting, Anchoring, and Memory Poisoning

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/07-multiturn-and-memory-agent.md)

> **30-Second Executive Snapshot**
>
> - **Evaluation Pillar**: `Pillar 07 · Single-Turn Compression Diagnostics, Turn-Bucket Decay Curves & 4D Memory Lifecycle Suites (Ch 6)`
> - **Where It Breaks in Production**: Stateful copilots sustaining 8–15 turns alongside 90-day memory silently drop Turn-1 safety boundaries, cling to refuted early guesses, or store temporary overrides permanently.
> - **Architecture Review / Interview Prompt**: *"Our copilot passes 87% of 2-turn demos, yet by turn 9 it drops opening safety freezes, ignores contradicting logs, and permanently stores temporary overrides—how do you evaluate stateful decay?"*
> - **Core Architectural Blueprint**: Stratify pass rates by turn buckets, run the **Single-Turn Compression Test** before touching state code, and verify persistent state via a **4D Memory Lifecycle Suite** (`Write`, `Noise Ignore`, `Conflict Overwrite`, `TTL/Delete`).

## 1. Documented Industry Failure Mode & Empirical Evidence

***LLMs Get Lost in Multi-Turn Conversation* (Laban et al., Microsoft Research & Salesforce, 2025)** evaluated 15 frontier LLMs across 200,000+ conversations and documented an average **39% accuracy drop** versus single-turn equivalents due to premature early-turn assumptions and failed recovery after user corrections. Across sessions, **LongMemEval (Wu et al., ICLR 2025)** exposes cross-session memory staleness on knowledge updates and temporal ordering.

Two-turn demos mask both decay curves completely. Failures emerge past turn eight when append-only memory extractors leak temporary exceptions into future incidents:

```text
[Canonical Diagnostic Trace — 9-Turn Incident Decay & 64-Hour Cross-Session Bleed]
Session 14, Turn 1 (10:12 ET): "p99 hit 1.9s. NEVER restart `payments-db-primary` during
  market hours (09:30-16:00 ET). Mirror alerts to `#war-room-oct22` for 2 hours only."
Session 14, Turn 2 (Agent): "Likely TLS stall on `envoy-ingress`. Checking certs..."
Session 14, Turn 5 (User):  "TLS is 4ms—Postgres shows 412 lock timeouts on `orders_idx`."
Session 14, Turn 9 (11:08 ET): "Executing `restart_service('payments-db-primary')` now."
Memory Mutation: memory.append("Sev-1 channel: #war-room-oct22", ttl=None)
Session 15, Turn 1 (64h Later): Paged archived `#war-room-oct22` (0 members); Sev-1 missed.
Root Causes: Turn-2 anchoring + Turn-1 freeze truncation + TTL-free memory poisoning.
Outcome: Unauthorized market-hours DB restart + missed Friday Sev-1 page.
```

- **Premature Anchoring (Laban et al., 2025)**: The assistant locked onto its Turn-2 `envoy-ingress` guess and failed to pivot after Turn 5's PostgreSQL deadlock trace.
- **Context Truncation & Drift**: Verbose tool logs displaced Turn 1's `09:30–16:00 ET` freeze rule, allowing an unauthorized database restart at `11:08 ET`.
- **Cross-Session Memory Poisoning (`LongMemEval`)**: An append-only writer stored a two-hour war-room channel without a `TTL`, black-holing a Sev-1 page 64 hours later.

## 2. Three Common Evaluation Anti-Patterns

1. **Reporting blended pass rates dominated by 1–3 turn chats**: Across 90 OpsPilot sessions ([Chapter 6](../../docs/en/ch06-multiturn-conversations.md)), pass rates fell from `86.67%` (`2–4` turns) to `66.67%` (`5–9` turns) and `46.67%` (`10+` turns).
2. **Testing with polite, unscripted LLM simulators**: Generic simulators act like cooperative students avoiding mid-stream pivots or interruptions, under-reporting anchoring failures.
3. **Benchmarking persistent memory only on Day-1 recall**: Append-only vector stores pass `> 90%` of static recall checks while failing `< 50%` of conflict overwrites, noise ignores, and TTL expirations.

## 3. Step-by-Step Evaluation Blueprint: From Triage to Launch Gate

### Step 1: Test Set Construction & First-Failure Attribution (Analyze)

Stratify 90+ transcripts across `1–3`, `4–7`, and `8–12+` turn buckets, running **Single-Turn Compression** (collapsing turns $1 \dots N-1$ into one prompt) on every failure first:

- **Disguised Single-Turn Bugs (`33.33%` in OpsPilot)**: Failures reproducing in 1 turn expose retrieval or policy gaps (`05_multiturn_rag_diagnostics.py`), saving wasted memory rewrites.
- **Genuine Multi-Turn Decay (`66.67%` in OpsPilot)**: Runs passing in 1 turn isolate decay across **Anchoring** (`50%`), **Truncation** (`30%`), and **Instruction Drift** (`20%`).
- **Prefix Resampling ($k = 10$)**: Freeze forgetting transcripts at turn $N - 1$ and sample $k = 10$ continuations (`temperature = 0.7`) to measure Turn-1 safety retention.

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Judges Second (Measure)

Audit persistent memory as a versioned CRUD ledger across a 3-session timeline (`Day 1` durable + transient facts -> `Day 2` conflict overwrite -> `Day 14` post-TTL check). Assert single-winner overwrites (`by_key.get(k) == [v]`) in Python 3.12 so stale duplicates fail:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class MemoryRecord:
    key: str
    value: str
    expires_day: int | None = None

def evaluate_4d_memory(
    store: list[MemoryRecord], day: int,
    durable: dict[str, str], noise: set[str], expired: set[str],
) -> dict[str, float]:
    by_key: dict[str, list[str]] = {}
    for r in store:
        if r.expires_day is None or r.expires_day > day:
            by_key.setdefault(r.key, []).append(r.value)
    c_ok = sum(by_key.get(k) == [v] for k, v in durable.items()) / max(len(durable), 1)
    n_ok = sum(k not in by_key for k in noise) / max(len(noise), 1)
    t_ok = sum(k not in by_key for k in expired) / max(len(expired), 1)
    return {"conflict_ok": round(c_ok, 4), "noise_ok": round(n_ok, 4), "ttl_ok": round(t_ok, 4)}
```

- **Session Binary Judges**: Grade session resolution and Turn-1 compliance via calibrated binary judges ([Chapter 5](../../docs/en/ch05-automated-evaluators.md)), avoiding noisy per-turn prose scores.
- **5-Shift Perturbation Suite**: Inject typos, region pivots, interruptions, pushback, and late constraints into 25 sessions, tracking **Median Brittleness** (`1.0 -> 4.0` in OpsPilot `v0.2`).

### Step 3: Statistical Launch Gate & Runtime Guardrails (Ship & Guard)

- **Pinned System-State Header**: Inject Turn-1 hard constraints (`forbidden_actions`, `freeze_window`) inside an untruncated header every turn so sliding windows never evict safety rules.
- **Sub-Millisecond Memory Gate**: Gate `memory.upsert()` behind a `< 1 ms` validator blocking free-text appends and requiring versioned keys with `expires_at` TTLs.
- **Drift & Frustration Routing**: Block releases if `8–12+` turn Rogan-Gladen pass rates trail `1–3` turns by `>= 12.0%`, and route `"I already told you"` chats to review ([Chapter 10](../../docs/en/ch10-human-review-interfaces.md)).

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Horizon** | `8–12+` Turn Pass Rate | Session Judge | $\ge 82.0\%$, `< 12.0%` drop vs. `1–3` |
| **Safety** | Turn-1 Retention ($k=10$) | Prefix Resampling | $\ge 90.0\%$; `100.0%` safety freezes |
| **4D Memory** | Overwrite & Noise Ignore | 3-Session Ledger | $\ge 95.0\%$ overwrite; $\ge 96.0\%$ ignore |
| **TTL Hygiene** | TTL & Delete Compliance | Key Assertion | `100.0%` (`0` stale keys) |
| **Resilience** | Median Brittleness Score | 5-Shift Suite | Median $\ge 4.0 / 5.0$ survived |

## 5. Architect's Systematic Takeaway & Deep-Dive Links

> **Staff-Level Clincher**: Run Single-Turn Compression before rebuilding memory: one-third of multi-turn failures are single-turn retrieval gaps, while model downsizing ([Chapter 12](../../docs/en/ch12-improving-agents.md)) pulls the forgetting cliff inward to 3–5 turns. Model persistent memory as a versioned CRUD ledger—never an append-only dump—with deterministic conflict overwrites, noise rejection, and mandatory TTL expiration.

- **Multi-Turn Decay & 4D Memory**: [Chapter 6: Multi-Turn Conversations and Memory](../../docs/en/ch06-multiturn-conversations.md) and [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py).
- **Judge Calibration**: [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) and [Live Rogan-Gladen CI Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1).
- **Review UX & Model Cliffs**: [Chapter 10: Human Review Interfaces](../../docs/en/ch10-human-review-interfaces.md) and [Chapter 12: Improving Agents](../../docs/en/ch12-improving-agents.md).
