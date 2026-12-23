# Case 06 | Deep Research & Legal/Clinical Long-Document Agents: Verifying 3,000-Word Syntheses When Human Review Takes 30 Minutes

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/06-deep-research-long-doc-agent.md)

> **30-Second Executive Snapshot**
>
> - **Evaluation Pillar**: `Pillar 06 · Atomic-Claim NLI Citation Verification, Multi-Depth Recall & 30-Second Dual-Pane Review UI (Ch 7, Ch 10)`
> - **Where It Breaks in Production**: Synthesizing 15–40 files (`60,000+` tokens) into a 3,000-word legal or clinical dossier under a 90-second SLA silently drops mid-context clauses or inverts carve-outs behind valid citations.
> - **Architecture Review / Interview Prompt**: *"Our agent digests 60,000 tokens across 15 PDFs into a 3,000-word cited memo. Experts need 30 minutes per review while holistic LLM judges score fluent drafts 4.8/5—how do you verify grounding and completeness?"*
> - **Core Architectural Blueprint**: Decompose reports into atomic claims anchored to verbatim spans, verify substring containment in Python before context-isolated binary NLI judges, and measure completeness via seeded clause recall across `0% / 50% / 95%` depths.

## 1. Documented Industry Failure Mode & Empirical Evidence

***Lost in the Middle* (Liu et al., TACL 2024)** proved long-context recall follows a steep U-curve where accuracy on middle-positioned clauses drops by **20+ percentage points** versus prompt edges. Independently, **Princeton's `ALCE` Citation Benchmark (Gao et al., EMNLP 2023)** showed **20%–50%** of LLM citations in long-form synthesis fail strict NLI entailment—citing valid passages that do not support the claim.

Enterprise research agents rarely fail with garbled prose or fake filenames. Instead, compression inverts exception clauses while mid-context decay mistakes unattended tokens for zero risk:

```text
[Canonical Diagnostic Trace — 15-PDF Due-Diligence Synthesis | 62,400 Input Tokens]
Claim A: "Seller's liability—including IP and tax fraud—is capped at $15,000,000 [Source 7]."
Source 7 (§9.4b, 13.0% depth): "Liability shall not exceed $15,000,000 ('General Cap'); PROVIDED,
  HOWEVER, that General Cap shall NOT apply to IP Infringement or Tax Fraud ($180,000,000 cap)."
Claim B: "Existing credit facilities carry no unilateral lender acceleration triggers."
Source 11 (§6.12, 54.8% depth): "Change-of-Control Default: Upon >50% equity transfer without
  prior waiver, Agent may declare $42,000,000 principal due immediately."
Audit Verdict: 100% valid doc IDs, fluent prose, $207,000,000 silent liability blind spot.
Root Defect: Source 7 exception polarity inverted; Source 11 dropped in 54.8% mid-context trough.
Holistic 1-5 Judge Score: 4.8 / 5.0 (shared mid-context blind spot + formatting halo).
```

- **Citation Polarity Inversion (`ALCE`)**: `[Source 7]` points to the right clause, yet compression inverted the `PROVIDED, HOWEVER` exception from \$180M into a \$15M cap.
- **Mid-Context Omission (*Lost in the Middle*)**: `[Source 11]` sat at `54.8%` depth ([Chapter 7](../../docs/en/ch07-evaluating-rag.md)), causing the model to mistake unattended tokens for zero acceleration risk.
- **Shared-Blind-Spot Judge Collapse**: Monolithic judges reading all 60,000 tokens inherit the same middle-context blind spot while rewarding polished Markdown.

## 2. Three Common Evaluation Anti-Patterns

1. **Scoring full 3,000-word reports plus 60,000 source tokens with a holistic 1–5 judge**: Monolithic judges suffer verbosity bias and share the generator's mid-context trough, scoring inverted carve-outs `4.7/5`.
2. **Equating valid Document IDs or HTTP 200 checks with citation faithfulness**: Confirming `[Source 7]` exists catches fake filenames, yet misses real sources attached to inverted exceptions.
3. **Assigning raw 15-PDF bundles to crowd raters or spreadsheet reviews**: Non-experts miss statutory exclusions, while \$600/hour experts burn 30 minutes per trace and collapse agreement ($\kappa < 0.35$, [Chapter 10](../../docs/en/ch10-human-review-interfaces.md)).

## 3. Step-by-Step Evaluation Blueprint: From Triage to Launch Gate

### Step 1: Test Set Construction & First-Failure Attribution (Analyze)

Build a 40-bundle golden set seeded with mandatory legal carve-outs, clinical contraindications, and superseding side-letter amendments permuted across `0–15%`, `45–55%`, and `85–100%` depths:

- **Document Parsing Fidelity**: Verify PDF table and footnote extraction never strips negative qualifiers (`NOT`, `CrCl < 30 mL/min`) prior to prompting.
- **Depth-Stratified Recall**: Measure whether seeded clauses at `50%` depth drop from intermediate notes more often than identical clauses at `0%` or `95%`.
- **Temporal Amendment Resolution**: Pair 2023 base contracts with superseding 2026 addenda to verify synthesis enforces active overrides over expired caps.

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Judges Second (Measure)

Replace essay grading with an **Atomic Claim & Span Entailment Pipeline**. Require `(doc_id, quote_anchor)` on every factual claim and verify verbatim 8+-word substring containment in Python 3.12 (`< 5 ms`) before calling any LLM judge:

```python
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class ClaimCitation:
    claim_id: str
    doc_id: str
    quote_anchor: str

def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()

def verify_citation_spans(claims: list[ClaimCitation], docs: dict[str, str]) -> dict:
    ok, errors = 0, []
    for c in claims:
        raw = docs.get(c.doc_id)
        if raw is None:
            errors.append((c.claim_id, "unknown_doc_id"))
        elif len(c.quote_anchor.split()) < 8 or _norm(c.quote_anchor) not in _norm(raw):
            errors.append((c.claim_id, "invalid_anchor"))
        else:
            ok += 1
    return {"span_integrity": round(ok / max(len(claims), 1), 4), "errors": errors}
```

- **Context-Isolated Per-Claim Binary NLI Judge**: Pass *only* `(claim_text, +/- 300-token window around quote_anchor)` to a binary NLI judge (`Supported` vs. `Unsupported`) calibrated on 100 SME labels ($\kappa \ge 0.75$, [Chapter 5](../../docs/en/ch05-automated-evaluators.md)).
- **Depth-Stratified Clause Judge**: Run a binary checklist judge across seeded bundles at `0%`, `50%`, and `95%` depth, blocking CI whenever mid-depth recall trails edges by `> 5.0%`.

### Step 3: Statistical Launch Gate & Runtime Guardrails (Ship & Guard)

- **Synchronous Span Gate (`< 5 ms`)**: Run `verify_citation_spans` pre-delivery; broken `quote_anchor` spans trigger paragraph repair or an `[Unverified Claim]` badge.
- **Rogan-Gladen CI Release Gate**: Block releases unless Rogan-Gladen 95% CI citation precision hits $\ge 96.0\%$ and `45–55%` recall hits $\ge 92.0\%$.
- **30-Second Dual-Pane UI**: Sample `10%` of live reports via Batch APIs ([Chapter 12](../../docs/en/ch12-improving-agents.md)) into a dual-pane highlighted PDF UI ([Chapter 10](../../docs/en/ch10-human-review-interfaces.md)).

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Span Integrity** | Anchor Resolution Rate | Python (`< 5 ms`) | `100.0%` post-repair (`0` broken) |
| **Grounding** | Per-Claim Citation Precision | Binary NLI Judge | 95% CI lower bound $\ge 96.0\%$ |
| **Mid-Depth Recall** | `45–55%` Clause Recall | Seeded Checklist | $\ge 92.0\%$, `< 5.0%` edge gap |
| **Amendments** | Addendum Conflict Accuracy | Conflict Suite | $\ge 95.0\%$ (`0` stale overrides) |
| **SME Velocity** | Median Review Time / Claim | Dual-Pane PDF UI | $\le 30\text{ s}$; $\kappa \ge 0.75$ |

## 5. Architect's Systematic Takeaway & Deep-Dive Links

> **Staff-Level Clincher**: Never grade a 3,000-word synthesis at the document level, where judges share mid-context blind spots and reward fluent authority. Refactor one opaque 60,000-token review into $M$ isolated 400-token NLI checks plus U-curve depth probes. Millisecond span checks, isolated NLI, and dual-pane highlighting cut expert verification from 30 minutes to 30 seconds.

- **RAG & U-Curve Probes**: [Chapter 7: Evaluating RAG](../../docs/en/ch07-evaluating-rag.md) and [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py).
- **Binary NLI & CI Gates**: [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md), [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py), and [Live Rogan-Gladen CI Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1).
- **Expert Review UX**: [Chapter 10: High-Throughput Human Review Interfaces](../../docs/en/ch10-human-review-interfaces.md).
