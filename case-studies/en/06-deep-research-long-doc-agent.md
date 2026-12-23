# Case 06 | Deep Research & Legal/Clinical Long-Document Agents: Verifying 3,000-Word Syntheses When Human Review Takes 30 Minutes

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/06-deep-research-long-doc-agent.md)

> **30-Second Executive Snapshot**
>
> - **Category**: `RAG & Research · Deep Research · Atomic Claim & Span Entailment`
> - **Production Constraint**: Synthesizing 15–40 source files (60,000+ input tokens) into a 3,000-word M&A legal due-diligence or clinical safety dossier under a 90-second p95 SLA, where one inverted indemnification carve-out or dropped mid-context covenant exposes millions in deal liability or clinical harm.
> - **The Classic Interview / Architecture Review Prompt**: *"Our Deep Research agent ingests 60,000 tokens across 15 legal or clinical PDFs and generates a 3,000-word cited memo. Senior partners and physicians need 30 minutes to verify one report, so manual grading cannot scale—and our holistic LLM judge gives almost every fluent synthesis a 4.8 out of 5. How do you verify factual grounding and completeness reliably?"*
> - **Core Architectural Thesis**: Decompose long-form reports into atomic factual claims anchored to verbatim character spans, verify span containment deterministically in code before running a context-isolated binary NLI judge that sees *only* the cited passage, and measure completeness via seeded key-clause recall stratified across `0% / 50% / 95%` document depths.

---

## 1. Anatomy of a Production Failure: Why "Working" Agents Fail Silently

Long-context research agents rarely fail with obvious gibberish. When an M&A due-diligence or clinical pharmacovigilance agent digests 15 data-room PDFs (`62,400` tokens) into an executive memorandum, the prose reads like an associate drafted it. Headings align cleanly, inline citations (`[Source 7]`, `[Source 11]`) populate every paragraph, and every referenced document ID exists in the workspace. Yet line-by-line partner review against the data room exposes two catastrophic silent failures inside one paragraph:

```text
[Workspace Bundle]: 15 Data-Room PDFs | Total Input Context: 62,400 tokens
[Generated Synthesis — Section 4.2: Indemnification & Debt Acceleration]
  "Seller's aggregate indemnification liability—including IP infringement and tax
   representations—is strictly capped at $15,000,000 [Source 7]. Existing senior credit
   facilities remain assumable at closing with no unilateral lender acceleration triggers."

[Ground Truth — Source 7: Master Acquisition Agreement §9.4(b) (Offset 8,110 / 13.0% depth)]
  "Seller's liability under §9.2 shall not exceed $15,000,000 ('General Cap'); PROVIDED,
   HOWEVER, that the General Cap shall NOT apply to IP Infringement (§4.14) or Tax Fraud,
   which are capped at Purchase Price ($180,000,000)."

[Ground Truth — Source 11: Senior Credit Facility §6.12 (Offset 34,190 / 54.8% depth)]
  "Change-of-Control Default: Upon >50% equity transfer without Prior Written Lender Waiver
   delivered 45 days before Closing, Agent may declare $42,000,000 principal due immediately."
```

Two distinct mechanisms produced a \$207,000,000 blind spot with zero runtime errors:

1. **Citation Polarity Inversion (Citation Hijacking)**: `[Source 7]` points to the right section, so retrieval recall is `100%`. Legal and clinical texts hinge on delayed exception clauses (`PROVIDED, HOWEVER`, `except in patients with CrCl < 30 mL/min`). Under heavy cross-document compression, the generator inverted the carve-out polarity while keeping the valid `[Source 7]` tag attached.
2. **Lost-in-the-Middle Covenant Omission**: `[Source 11]` sat inside the prompt at `54.8%` token depth (`34,190 / 62,400`). Following the U-shaped multi-document attention curve documented in [Chapter 7](../../docs/en/ch07-evaluating-rag.md), mid-context attention decay caused the model to mistake *unattended tokens* for *absence of risk*, asserting that no acceleration triggers existed.

---

## 2. Three Common Evaluation Anti-Patterns

1. **Feeding the full 3,000-word report plus 60,000 source tokens into a holistic 1–5 LLM judge**: Monolithic document judges suffer severe verbosity and authority bias—polished Markdown tables and dense `[Source N]` brackets routinely score `4.7/5` despite inverted carve-outs. Worse, a holistic judge reading the same 60,000-token context shares the **exact same mid-context attention trough** as the generator, missing `[Source 11]` in lockstep.
2. **Equating HTTP 200 checks or valid Document IDs with citation faithfulness**: Confirming `[Source 7]` exists in the workspace catches fabricated filenames, yet misses the dominant production defect: real source IDs attached to extrapolated, inverted, or cherry-picked claims.
3. **Routing unassisted 3,000-word memos to generalist crowd raters or CSV spreadsheets**: Non-expert raters miss technical statutory or clinical exclusions, while asking \$600/hour attorneys or physicians to cross-check 15 raw PDFs from a spreadsheet burns 30 minutes per trace and collapses inter-annotator agreement ($\kappa < 0.35$) via fatigue ([Chapter 10](../../docs/en/ch10-human-review-interfaces.md)).

---

## 3. Step-by-Step Evaluation Blueprint: From Cold Start to Launch Gate

### Step 1: High-Coverage Test Synthesis & First-Failure Attribution (Analyze)

Build a 40-bundle golden benchmark seeded with **Must-Find Key Clauses**—deal-breakers, clinical contraindications, and superseding 2026 side-letter amendments overriding 2023 base agreements—systematically permuted across three prompt-depth strata: opening (`0–15%`), middle trough (`45–55%`), and trailing edge (`85–100%`).

Apply first-failure attribution across four decoupled stages: (1) **Document Parsing** (did PDF table/footnote extraction drop a qualifier?), (2) **Depth-Stratified Extraction** (was a `50%`-depth clause omitted from intermediate notes?), (3) **Claim-to-Span Entailment** (did synthesis invert an exception?), and (4) **Temporal Amendment Resolution** (did an obsolete cap override an active addendum?).

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Binary Judges Second (Measure)

Replace essay grading with an **Atomic Claim & Span Entailment Pipeline**. Require structured citation anchors `(doc_id, quote_anchor)` on every factual assertion and verify substring integrity deterministically in Python 3.12 before calling any LLM judge:

```python
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class ClaimCitation:
    claim_id: str
    claim_text: str
    doc_id: str
    quote_anchor: str  # Verbatim >=8-word span from cited source

def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()

def verify_citation_spans(claims: list[ClaimCitation], docs: dict[str, str]) -> dict:
    verified, errors = [], []
    for c in claims:
        raw = docs.get(c.doc_id)
        if raw is None:
            errors.append((c.claim_id, "unknown_doc_id"))
        elif len(c.quote_anchor.split()) < 8:
            errors.append((c.claim_id, "anchor_below_8_word_floor"))
        elif _norm(c.quote_anchor) not in _norm(raw):
            errors.append((c.claim_id, "non_verbatim_quote_anchor"))
        else:
            verified.append(c)
    return {"span_integrity": round(len(verified) / max(len(claims), 1), 4), "errors": errors}
```

Once deterministic code verifies every 8+-word `quote_anchor` physically exists inside its claimed source, run two calibrated binary judges ([Chapter 5](../../docs/en/ch05-automated-evaluators.md)):

- **Context-Isolated Per-Claim Binary NLI Judge (`Citation Precision`)**: Split the memo into atomic propositions $c_1, \dots, c_m$. Pass **only** `(claim_text, +/- 300-token window around quote_anchor)`—never the full report or uncited files—to a binary Natural Language Inference judge (`Supported` vs. `Unsupported_or_Extrapolated`). Isolating local context strips away essay halo bias and catches `[Source 7]`'s \$15M vs. \$180M carve-out inversion immediately. Calibrate against 100 SME-labeled claim pairs ($\kappa \ge 0.75$, `TPR >= 0.92`, `TNR >= 0.90`) and compute Rogan-Gladen bias-corrected confidence intervals.
- **Depth-Stratified Must-Find Clause Recall**: Run a binary checklist judge across seeded golden bundles verifying whether mandatory clauses placed at `0%`, `50%`, and `95%` depth were surfaced with accurate polarity, flagging *Lost-in-the-Middle* regressions whenever `50%`-depth recall trails edge recall by `> 5.0%`.

### Step 3: Release Gate, Sub-Millisecond Guardrails & Async Sampling (Ship & Guard)

Execute `verify_citation_spans` synchronously prior to delivery (`< 5 ms` across 80 claims): any uncited quantitative/legal claim or broken `quote_anchor` triggers targeted single-paragraph repair or an explicit `[Unverified Claim — Check Source]` badge.

In production, evaluate a `10%` dossier sample asynchronously via 50%-discounted Batch APIs ([Chapter 12](../../docs/en/ch12-improving-agents.md)). Route **only** NLI-disputed or borderline claims (`Uncertainty Sampling`) into a **30-second dual-pane span-highlighted review UI** ([Chapter 10](../../docs/en/ch10-human-review-interfaces.md)): clicking a flagged claim on the left auto-scrolls the source PDF on the right to the highlighted yellow `quote_anchor`, letting senior partners or clinicians grade `Pass`/`Fail` via hotkeys in under 30 seconds.

---

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Span Anchor Integrity** | Verbatim Quote-Anchor Resolution Rate | Deterministic Python (`< 5 ms`) | `100.0%` post-repair (`0` dangling anchors shipped) |
| **Factual Grounding** | Per-Claim Citation Precision (Rogan-Gladen Corrected) | Context-Isolated Binary NLI Judge | Lower 95% CI bound $\ge 96.0\%$ (`TPR/TNR` calibrated) |
| **Long-Context Completeness** | Mid-Context (`45–55%` Depth) Must-Find Clause Recall | Seeded Binary Checklist Judge | $\ge 92.0\%$, and `< 5.0%` gap vs. `0%`/`95%` edges |
| **Temporal & Amendment Logic** | Superseding Addendum Conflict Resolution Accuracy | Adversarial Multi-Doc Golden Suite | $\ge 95.0\%$ (`0` expired-cap overrides on critical clauses) |
| **SME Review Throughput** | Median Expert Verification Time per Flagged Claim | Dual-Pane Span-Highlighted UI Telemetry | $\le 30\text{ s}$ per claim; SME alignment $\kappa \ge 0.75$ |

---

## 5. Staff-Architect Interview Clincher & Deep-Dive Links

> **Staff-Level Clincher**: Never evaluate a 3,000-word synthesis at the document level. Document-level judges inherit the generator's mid-context attention blind spots and reward authoritative prose over factual truth. Instead, refactor long-document verification from one opaque 60,000-token comprehension check into $M$ context-isolated 400-token micro-entailment tests paired with seeded U-curve depth probes. Deterministic quote-anchor matching eliminates fabricated citations at millisecond speed, isolated per-claim binary NLI catches subtle legal or clinical carve-out inversions, and dual-pane span highlighting compresses SME review from 30 exhausting minutes per memo down to 30 seconds per disputed claim.

**Deep-Dive References in This Repository**:
- [Chapter 7: Evaluating Retrieval-Augmented Generation (RAG) — Decoupled Grounding & Lost-in-the-Middle Diagnostics](../../docs/en/ch07-evaluating-rag.md)
- [Chapter 5: Building Automated Evaluators — Binary Decomposition & Rogan-Gladen Bias Correction](../../docs/en/ch05-automated-evaluators.md) and [Live Rogan-Gladen CI Gate Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1)
- [Chapter 10: Designing High-Throughput Human Review Interfaces](../../docs/en/ch10-human-review-interfaces.md) and runnable labs [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) · [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py)
