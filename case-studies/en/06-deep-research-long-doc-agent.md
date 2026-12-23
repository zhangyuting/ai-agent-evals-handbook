# Case 06: Evaluating Long-Document Research Agents When Human Review Takes Thirty Minutes

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/06-deep-research-long-doc-agent.md)

Legal, clinical, and financial teams use deep-research agents to digest 15 to 40 PDFs (`60,000+` tokens) into a cited 3,000-word memo in ninety seconds. Early demos look authoritative because the prose is clear, every claim carries bracketed citations, and opening facts check out. In production, however, agents quietly drop critical mid-packet exceptions or invert a cited carve-out. Because manual review takes thirty minutes per dossier, this chapter decomposes long syntheses into fast claim-level grounding and recall checks.

> **Core Approach**: Split every report into atomic claims paired with verbatim source quotes, verify quote existence in Python, and pass only the local source window to a focused yes-or-no LLM judge. Measure completeness separately using test bundles where mandatory exceptions rotate across the start, middle, and end of the prompt.

## 1. How the Failure Happens in Practice

Long-document synthesis rarely fails with garbled prose or fake filenames; instead, two model behaviors quietly erode accuracy. First, *Lost in the Middle* (Liu et al., TACL 2024) showed that long-context recall follows a steep U-curve: models recall facts near the beginning or end of a prompt reliably, while accuracy on middle-positioned clauses drops by over twenty percentage points.

Second, citing the right section does not guarantee logical support. Princeton's ALCE benchmark (Gao et al., EMNLP 2023) evaluated syntheses using natural language inference (NLI)—testing whether a cited passage logically entails the attached statement—and found that 20% to 50% of LLM citations fail because summarization strips qualifiers or flips exceptions.

Consider a due-diligence agent summarizing 15 acquisition agreements (`62,400` tokens) into an executive risk memo. Every cited document ID is real and the Markdown reads cleanly, yet contract auditing exposes two severe defects:

```text
[Diagnostic Trace — 15-PDF Due-Diligence Synthesis | 62,400 Input Tokens]
Claim A: "Seller's total liability, including IP and tax fraud, is capped at $15,000,000 [Source 7]."
Source 7 (Section 9.4b, 13.0% depth): "Liability shall not exceed $15,000,000 ('General Cap');
  PROVIDED, HOWEVER, that General Cap shall NOT apply to IP Infringement or Tax Fraud ($180,000,000 cap)."

Claim B: "Existing credit facilities contain no unilateral lender acceleration triggers."
Source 11 (Section 6.12, 54.8% depth): "Change-of-Control Default: Upon >50% equity transfer without
  prior lender waiver, Agent may declare $42,000,000 principal due immediately."

Audit Outcome: 100% valid document IDs, fluent prose, $207,000,000 unflagged liability exposure.
Holistic 1-5 LLM Judge Score: 4.8 / 5.0 (rewarded structure and missed the 54.8% depth clause).
```

In Claim A, `[Source 7]` points to the right paragraph, yet compressing a multi-clause sentence inverted the `PROVIDED, HOWEVER` exception—turning a \$180,000,000 carve-out into a \$15,000,000 cap. In Claim B, `[Source 11]` sat at `54.8%` depth inside the middle-context blind spot, so the agent mistook an overlooked clause for zero acceleration risk. Worse, a monolithic judge reading all 62,400 tokens shares that same middle-context blind spot and scores the report `4.8 / 5.0`.

## 2. Why Common Evaluation Shortcuts Fall Short

Broad document-level checks miss synthesis errors because they replicate the generator's own attention limits.

1. **Scoring full 3,000-word reports and 60,000 source tokens with one 1–5 LLM rubric.** Monolithic judges reward polished headers (verbosity bias) while suffering the same mid-context attention drop as the generator. When both models miss a clause at `55%` depth, inverted carve-outs still earn `4.7` out of `5`.
2. **Equating valid document IDs or live links with faithful citations.** Confirming `[Source 7]` exists catches invented filenames, which is basic hygiene rather than factual verification. High-cost legal and clinical failures almost always attach real citations to inverted exceptions.
3. **Sending raw 15-PDF packets to crowd raters or spreadsheet queues.** General raters miss statutory or renal-dosing qualifiers, while specialists billing \$600 per hour burn thirty minutes hunting through PDFs per trace. Fatigue sets in quickly, collapsing inter-annotator agreement—measured by chance-adjusted Cohen's kappa ($\kappa$)—below `0.35`.

## 3. Step-by-Step Evaluation Blueprint

A trustworthy long-document harness pairs fast deterministic quote verification with narrow, context-isolated binary judges and depth-permuted recall tests.

### Step 1: Build a Boundary-Rich Test Set

Assemble 40 multi-document bundles seeded with high-stakes conditional rules: legal liability carve-outs, clinical contraindications (`CrCl < 30 mL/min`), and superseding side-letter addenda. First, audit your PDF parser independently so table borders and footnotes never strip negative tokens like `NOT` before prompting begins.

Next, build three permuted versions of each bundle rotating those target clauses across `0–15%`, `45–55%`, and `85–100%` context depths, while pairing 2023 base contracts with overriding 2026 amendments. Comparing recall across depths separates true mid-context forgetting from date-precedence or reasoning bugs.

### Step 2: Run Deterministic Checks First, Binary LLM Judges Second

Require the agent to attach a `doc_id` and an exact `quote_anchor` of at least eight consecutive words to every factual claim. Before paying for any LLM judge, run a deterministic Python check in under five milliseconds to confirm each cited document exists and contains the verbatim quote after whitespace normalization.

```python
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class ClaimCitation:
    claim_id: str
    doc_id: str
    quote_anchor: str

def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()

def verify_citation_spans(claims: list[ClaimCitation], docs: dict[str, str]) -> dict:
    """Verify every cited document exists and contains an 8+ word verbatim quote."""
    verified, errors = 0, []
    for claim in claims:
        source_text = docs.get(claim.doc_id)
        if source_text is None:
            errors.append((claim.claim_id, "unknown_doc_id"))
        elif len(claim.quote_anchor.split()) < 8 or _normalize(claim.quote_anchor) not in _normalize(source_text):
            errors.append((claim.claim_id, "unmatched_quote_anchor"))
        else:
            verified += 1
    return {"span_integrity": round(verified / max(len(claims), 1), 4), "errors": errors}
```

For claims passing Python verification, slice only a `+/- 300`-token window around `quote_anchor` and pass it with the single claim to a binary NLI judge (`Supported` vs. `Unsupported`). Reading 600 tokens instead of 60,000 eliminates mid-context decay and reaches strong expert agreement ($\kappa \ge 0.75$) on 100 labeled claims.

Convert raw judge pass rates into bias-corrected accuracy bounds using Rogan-Gladen adjustment—which accounts for the judge's measured false-positive and false-negative rates—requiring the 95% confidence lower bound to hit `96.0%`. In parallel, block CI builds whenever mid-depth (`45–55%`) seeded recall trails prompt edges by more than `5.0` percentage points.

### Step 3: Runtime Guardrails and Production Sampling

Run `verify_citation_spans` synchronously (`< 5 ms` per report, `< 1 ms` per paragraph) before delivery. Broken `quote_anchor` spans trigger an immediate single-paragraph repair constrained to retrieved passages, or attach a visible `[Unverified Claim]` badge rather than shipping ungrounded citations silently.

Asynchronously sample `10%` of live syntheses overnight via 50%-off Batch APIs for isolated per-claim NLI scoring. Route flagged claims into a dual-pane review UI that pairs the claim on the left with the auto-scrolled, highlighted PDF span on the right—cutting expert review from thirty minutes to thirty seconds.

## 4. Reference Metrics & Architect's Takeaway

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **Span Integrity** | Quote Anchor Resolution Rate | Deterministic Python (`< 5 ms`) | `100.0%` post-repair (`0` broken) |
| **Factual Grounding** | Per-Claim Citation Precision | Context-Isolated Binary Judge | Rogan-Gladen 95% CI $\ge 96.0\%$ |
| **Mid-Depth Recall** | `45–55%` Seeded Clause Recall | Permuted Checklist Suite | $\ge 92.0\%$; `< 5.0%` edge gap |
| **Amendments** | Addendum Override Accuracy | Contract Conflict Suite | $\ge 95.0\%$ (`0` stale caps) |
| **Review Speed** | Median Expert Time / Claim | Dual-Pane Highlighted PDF UI | $\le 30\text{ s}$; $\kappa \ge 0.75$ |

> **Architect's Takeaway**: Never grade a 3,000-word synthesis at the full-document level, where human specialists burn thirty minutes per file and LLM judges share the generator's middle-context blind spot. Refactoring one opaque 60,000-token review into millisecond quote-span checks, isolated 600-token binary entailment calls, and depth-permuted recall probes turns long prose into testable engineering units. Paired with dual-pane source highlighting, experts verify critical claims in thirty seconds instead of half an hour.

**Further Reading & Runnable Labs**

- [Chapter 7: Evaluating RAG](../../docs/en/ch07-evaluating-rag.md) and [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) for grounding and context-position diagnostics.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) and [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) for binary NLI calibration and Rogan-Gladen confidence intervals.
- [Chapter 10: Human Review Interfaces](../../docs/en/ch10-human-review-interfaces.md) for dual-pane highlighted PDF review design.
