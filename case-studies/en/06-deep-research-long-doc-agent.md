# Case 06: Evaluating Long-Document Research Agents When Manual Verification Takes Forty Minutes

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/06-deep-research-long-doc-agent.md)

Legal mergers-and-acquisitions (M&A) teams, clinical reviewers, and financial analysts increasingly rely on deep-research agents to read fifteen to thirty lengthy PDFs (`60,000+` tokens) and draft a structured, 3,000-word synthesis memo in under two minutes. In early demos, these systems look remarkably trustworthy: headings follow standard memo templates, every factual sentence ends with a neat bracketed tag like `[Citation 7: MSA_2025.pdf#§11.2]`, and spot-checking the first two footnotes confirms the cited numbers match.

Once domain specialists audit full production dossiers line by line, however, two silent failures quickly erode trust. First, a citation points to the right section, yet while condensing a sixty-word legal clause into a crisp summary bullet, the model drops the semicolon exception (`"; except for IP infringement or intentional fraud"`), flipping a conditional cap into unconditional immunity. Second, a termination trigger buried inside the eighth addendum—right in the middle of the 62,400-token context—gets missed completely, prompting the agent to write confidently: *"No change-of-control termination risk was found across all 15 agreements."* How do you automatically catch dropped qualifiers and mid-document omissions across fifteen source files?

> **Core Approach**: Never feed 60,000 source tokens and a 3,000-word report to a "long-context LLM judge" for a single holistic grade, because the judge shares the exact same middle-of-document blind spot as the generator. Instead, divide and verify locally: split the report into single-fact sentences, run a sub-5-millisecond Python check first to verify section IDs, literal numbers, and dropped exception words (`"except"`, `"unless"`), and pass **only one sentence plus its cited 200-to-300-word source paragraph** to a binary `Supported / Unsupported` judge. Pair local verification with depth-rotated checklists (`5% / 50% / 95%` depth), whole-corpus reverse search on "no-risk-found" claims, and a side-by-side highlighted PDF review UI.

## 1. How the Failure Happens in Practice

When models advertise 128,000-token or 200,000-token context windows, teams naturally assume concatenating fifteen parsed PDFs into one prompt guarantees uniform comprehension from start to finish. In practice, transformer attention across long prompts does not scan evenly. Two documented model behaviors repeatedly combine to create costly synthesis errors.

The first mechanism is the **middle-of-context attention drop**. Stanford's *Lost in the Middle* study showed that long-context recall follows a steep U-shaped curve: models recall facts placed near the beginning (`0%–15%` depth) or end (`85%–100%` depth) reliably, while accuracy on identical clauses placed near the middle (`45%–55%` depth) drops by **over 20 percentage points**. Worse, when a model misses token 34,200, it never says *"I skimmed pages 85 to 92."* It mistakes overlooked text for absent risk and states affirmatively that no such clause exists.

The second mechanism is **qualifier stripping during citation compression**. Citing the right section ID does not mean the passage logically supports the sentence. Princeton's long-form citation benchmark (**ALCE**) tested whether cited passages strictly support attached claims across mainstream models and found that **20% to 50% of citations fail verification**. Models locate topically relevant paragraphs accurately, but while compressing multi-clause legal or clinical text into concise bullets, they trim away qualifying thresholds or statutory carve-outs—inverting the source meaning.

Consider an M&A due-diligence test where fifteen contracts and addenda (`62,400` tokens) were merged and handed to a research agent summarizing liability limits and termination triggers. Comparing two clean sentences from the memo against the underlying PDFs exposes both failures immediately:

```text
[Input Packet] 15 merged M&A agreements and addenda (62,400 tokens total)

[Generated Research Memo Claims]
Claim A: "Seller's aggregate indemnification liability is strictly capped at $2,000,000 with no carve-out exceptions [Citation 7: MSA_2025.pdf#§11.2]."
Claim B: "Across all 15 agreements and supplementary addenda, no clause grants unilateral termination rights upon a buyer change of control."

[Ground-Truth Source Verification]
1. MSA_2025.pdf#§11.2 (located near 12% context depth):
   "Seller's aggregate liability under this Agreement shall not exceed $2,000,000; except that this limitation shall not apply to claims arising from IP infringement or intentional fraud."
   -> Silent Defect: Filename, section ID, and $2,000,000 figure are genuine, but dropping the semicolon exception turned conditional protection into unconditional immunity.

2. Addendum_08.pdf#§6.4 (located at token 34,200 — 54.8% middle-of-context depth):
   "Change-of-Control Termination: Upon >50% equity transfer of Buyer without prior consent, Licensor may terminate core patent licenses upon 30 days written notice."
   -> Silent Defect: Buried in the 55% middle-context blind spot, the clause was missed and turned into a confident "no risk found" false negative.
```

Neither error looks suspicious on the surface. Claim A cites an authentic file, section number, and `\$2,000,000` figure; dropping nine words after the semicolon quietly hides tens of millions in uncapped IP exposure. Claim B sounds thorough while missing a deal-breaking patent termination clause. In legal, financial, and clinical reviews, confident false reassurance is far deadlier than obvious gibberish.

## 2. Why Instinctive Evaluation Shortcuts Fall Short

Teams building automated evaluation for 3,000-word reports almost always try three instinctive shortcuts first—and all three miss Claim A and Claim B:

1. **Feeding all 62,400 source tokens plus the 3,000-word report into a "long-context LLM judge" for a 1–5 score.** Having one giant prompt grade another giant prompt fails because both models run on the same attention architecture and **share the exact same middle-of-document blind spot**. When the generator misses `Addendum_08.pdf#§6.4` at token 34,200 and declares zero termination risk, a full-context judge scanning all 62,400 tokens misses token 34,200 too. Holistic 1–5 judges also suffer from strong formatting bias, rewarding tidy headers and dense `[Citation k]` tags with `4.7 / 5.0` even when semicolon exceptions are inverted. Two models sharing a blind spot simply validate each other's omissions.
2. **Writing regex scripts that check only whether cited filenames and section IDs exist.** Checking that `MSA_2025.pdf` is in the packet and `§11.2` is a real heading catches invented filenames, which represent less than 5% of modern frontier-model errors. The costly 95% look like Claim A: the file, section ID, and dollar figure all exist, yet the summary contradicts the exception inside that paragraph. Without checking semantic support between sentence and cited text, link checkers rubber-stamp distorted summaries.
3. **Asking human lawyers or specialists to audit 3,000-word reports across 15 raw PDFs in a spreadsheet.** Manually hunting across fifteen separate PDF windows imposes brutal cognitive friction. Verifying thirty-five cited claims—and reading all fifteen files cover to cover to double-check a *"no termination risk found"* statement—takes **over 40 minutes per report**. After three or four dossiers, fatigue sets in and specialists start skimming middle addenda themselves. When two fatigued experts independently grade the same unassisted batch, chance-adjusted agreement drops below `0.35` on a `0`-to-`1` scale—meaning reviewer noise exceeds the actual quality gap between model versions.

## 3. Step-by-Step Evaluation Architecture

A reliable long-document harness replaces forty-minute manual hunts and blind full-context judges with a **"Divide-and-Verify"** architecture. Never evaluate a 3,000-word memo against 60,000 tokens in one pass.

Decouple evaluation into two focused questions: first, **did must-catch clauses survive PDF extraction and get recalled across start, middle, and end positions?** Second, **when we slice the memo into single-fact sentences, does each cited 250-word paragraph support its sentence without dropping exceptions?** Shrinking judge inputs from 62,400 tokens to 300 words eliminates long-context decay completely.

### Step 1: Testing Middle-Context Blind Spots, Isolating PDF Parser Loss, and Tagging Negative Claims

First, run a **first-error check on raw PDF text extraction** so you never blame the model for a broken parser. Multi-page schedules, two-column tables, and footnotes often drop negation words (`"not"`, `"except"`) or detach table rows from `"Excluded Claims"` headers during PDF conversion. Confirm programmatically that every benchmark target clause appears intact in parsed plain text before tuning prompts.

Next, curate 50 to 80 multi-document packets with domain specialists, each paired with a checklist of **must-catch clauses** (liability carve-outs, change-of-control triggers, superseding side-letter amendments, or clinical contraindications). Generate three controlled orderings of every packet rotating the critical document across the **start (`~5%` depth), dead center (`~50%` depth), and end (`~95%` depth)** of the prompt. If `50%`-depth recall trails the `5%` and `95%` edges by more than **10 percentage points**, single-prompt stuffing is structurally unsafe—signaling an immediate switch to chunked per-document extraction plus cross-document reranking. Tag all sweeping negative claims (*"no risk clauses exist"*) separately under a zero-miss bar.

### Step 2: Deterministic Anchor & Caveat Checks First, 300-Word Span Judges & Negative-Claim Search Second

Require every factual sentence to carry an explicit document-and-section anchor (`[Citation 7: MSA_2025.pdf#§11.2]`) mapped to your parsed paragraph dictionary. Before making any LLM judge calls, run the sub-5-millisecond Python check below to enforce three deterministic rules: **dangling section detection**, **numerical grounding** (every dollar figure, percentage, or day count in the sentence must appear in the cited paragraph), and **dropped-caveat warning** (if the cited paragraph contains exception words like `"except"`, `"excluding"`, `"unless"`, or `"provided, however"`, did all exception markers vanish from the claim?):

```python
import re
from dataclasses import dataclass

CLAIM_PATTERN = re.compile(
    r"(?:^|(?<=[.;])\s+)([^\n]+?)\s*\[Citation\s*\d+:\s*([A-Za-z0-9_.-]+)#([^\]]+)\]", re.M
)
NUMBER_PATTERN = re.compile(r"\$\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:%|days?|months?|million|billion)")
CAVEAT_RE = re.compile(r"\b(?:except|excluding|unless|provided,\s*however|subject\s+to|save\s+for)\b", re.I)

@dataclass
class CitationAuditResult:
    dangling_refs: list[str]
    ungrounded_numbers: list[tuple[str, str]]
    dropped_caveats: list[str]

def verify_citation_anchors(
    report_text: str,
    source_spans: dict[str, str],
) -> CitationAuditResult:
    """Sub-5ms deterministic audit: catch bad section IDs, ungrounded numbers, and dropped exceptions."""
    dangling: list[str] = []
    bad_numbers: list[tuple[str, str]] = []
    caveat_warnings: list[str] = []

    for claim_sentence, doc_id, section_id in CLAIM_PATTERN.findall(report_text):
        anchor_key = f"{doc_id}#{section_id}"
        if anchor_key not in source_spans:
            dangling.append(anchor_key)
            continue

        raw_passage = source_spans[anchor_key]
        norm_passage = re.sub(r"[\s,]+", " ", raw_passage.lower())
        for num_literal in NUMBER_PATTERN.findall(claim_sentence):
            clean_num = re.sub(r"[\s,]+", " ", num_literal.lower()).strip()
            if clean_num not in norm_passage:
                bad_numbers.append((anchor_key, num_literal))

        if CAVEAT_RE.search(raw_passage) and not CAVEAT_RE.search(claim_sentence):
            caveat_warnings.append(anchor_key)

    return CitationAuditResult(dangling, bad_numbers, caveat_warnings)
```

On Claim A from Section 1, `verify_citation_anchors` immediately flags `MSA_2025.pdf#§11.2` in `dropped_caveats` because `"except"` appears in the source paragraph while the claim stripped every qualifier out.

Next, run two lightweight semantic checks immune to long-context blind spots:

1. **Context-isolated 300-word binary span judge (`Supported` vs. `Unsupported`)**: Slice the report into single-fact sentences and pass **only one sentence (~25 words) plus its cited 200-to-300-word paragraph**—never all 62,400 tokens—to a binary judge asking: *"Based strictly on the cited paragraph below, is every part of the claim logically supported without omitting conditions or exceptions?"* On 300 words, even a small model immediately catches `"no carve-out exceptions"` contradicting `"; except that this limitation shall not apply to IP infringement"`. Test this binary judge beforehand on ~200 dual-expert-labeled pairs to measure its exact **false-positive and false-negative rates**, and subtract that measured judge error when reporting batch citation precision (`>= 96.0%`).
2. **Whole-corpus hybrid search double-check for negative claims**: Whenever a sentence claims absence of risk (*"no change-of-control termination clause found"*), extract core risk terms (`"change of control"`, `"terminate"`) and query a chunked index across all 15 PDFs using **keyword search (BM25) plus vector search**, passing the top five chunks to a binary risk detector. Even if synthesis missed token 34,200, chunked reverse search catches `Addendum_08.pdf#§6.4`.

### Step 3: Sub-5ms Synchronous Guardrails and a 30-Second Dual-Pane Expert Review Workbench

In production, pair millisecond output checks with an ergonomic expert review UI:

First, run `verify_citation_anchors` as a **synchronous guardrail (`< 5 ms` per report)** before displaying the memo. Dangling section IDs or ungrounded numbers trigger single-paragraph regeneration locked to that paragraph's text. Sentences flagged for `dropped_caveats` or contradicted by negative-claim reverse search either re-summarize preserving exceptions or render with an amber **`[Verify Source Exception]`** badge so users are never misled silently.

Second, replace PDF folders and spreadsheets with a **dual-pane linked review workbench**: render the memo on the left (sorting flagged caveat and negative-claim sentences to the top) and the original PDF viewer on the right. Clicking `[Citation 7: MSA_2025.pdf#§11.2]` opens `MSA_2025.pdf` instantly, auto-scrolls to `§11.2`, and highlights the exact cited paragraph in yellow. Eliminating manual file hunting cuts specialist review from **40 minutes per dossier to 30–45 seconds per flagged claim** while lifting inter-expert agreement above `0.75`.

## 4. Reference Checklist & Methodology Takeaway

Track citation honesty, depth coverage, negative-claim safety, and review speed together with the five-layer checklist below. Separating parser, retrieval, and local-entailment metrics ensures every regression points straight to its root cause:

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **Deterministic Anchors** | Dangling section rate, bad numbers & dropped-caveat alerts | Sub-5ms Python regex & span dictionary check | `0.0%` dangling IDs; `0` ungrounded numbers |
| **Local Claim Fidelity** | Per-sentence logical support (including exceptions) | Binary judge reading **only** 1 sentence + 300-word span | Error-adjusted true precision **`>= 96.0%`** |
| **Cross-Depth Recall** | Must-catch clause recall at `5% / 50% / 95%` depths | Depth-rotated seeded checklist benchmark | Overall **`>= 95.0%`**; middle-vs-edge gap **`<= 5.0%`** |
| **Negative-Claim Safety** | False-reassurance miss rate on *"no risk found"* claims | Whole-corpus BM25 + vector reverse search | **`0.0%`** unflagged misses on high-risk clauses |
| **Human Review Ergonomics** | Median expert verification time & reviewer agreement | Dual-pane auto-scrolling highlighted PDF UI | **`<= 45 s`** per flagged claim; agreement **`>= 0.75`** |

> **Methodology Takeaway**: Never grade a long-context synthesis with an equally long-context holistic judge—two models sharing the exact same middle-of-document blind spot will happily rubber-stamp each other's omissions. Slicing a 3,000-word report into atomic sentences, checking anchors, numbers, and exception words deterministically in milliseconds, restricting semantic LLM checks to 300-word cited spans, and reverse-searching *"no risk found"* claims turns long prose into testable engineering units that specialists can verify in thirty seconds inside a dual-pane PDF viewer.

**Further Reading & Runnable Labs**:
- [Chapter 7: Evaluating RAG & Long-Context Pipelines](../../docs/en/ch07-evaluating-rag.md) and [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) — middle-of-context recall diagnostics, chunked extraction with reranking, and claim-level grounding checks.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) and [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) — context-isolated binary judges and adjusting batch precision for measured judge error.
- [Chapter 10: Human Review Interfaces](../../docs/en/ch10-human-review-interfaces.md) and [`02_iaa_kappa_calibration.py`](../../examples/02_iaa_kappa_calibration.py) — dual-pane highlighted PDF review interfaces and inter-reviewer agreement tracking.
