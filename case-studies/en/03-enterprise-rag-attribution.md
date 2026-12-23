# Case 03: Evaluating Enterprise RAG Assistants When Search and Generation Blame Each Other

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/03-enterprise-rag-attribution.md)

Enterprise Retrieval-Augmented Generation (RAG) assistants answer legal, compliance, and security policy questions with inline citations across tens of thousands of versioned documents. In early demos over a dozen clean files, retrieval looks effortless and stakeholders trust the cited answers. Across years of revised policies, regional addenda, and Markdown tables, however, assistants blend outdated terms into current citations while search and prompt teams debate who broke accuracy. This case separates retrieval misses from generation hallucinations in one day.

> **Core Approach**: Evaluate retrieval ranking separately from generation by classifying failures across a four-quadrant retrieval-versus-grounding matrix and tuning chunking against graded ranking metrics. Verify strict adherence to retrieved passages using counterfactual value swaps before running calibrated Pass/Fail citation and abstention judges.

## 1. How the Failure Happens in Practice

Enterprise RAG breaks silently when chunk fragmentation interacts with memorized pretraining defaults. **Stanford RegLab's legal RAG study** (Magesh et al., *JELS* 2024/2025) documented **17%–33% hallucination rates** in commercial legal RAG tools from missed authority documents, outdated or wrong-jurisdiction chunks, and pretraining memory overriding context. **LegalBench-RAG** (Pipitone & Alami, 2024) similarly showed fixed-window token splitting severing cross-clause exceptions and footnotes from parent tables.

When severed footnotes and older policy versions coexist, end-to-end scores drop while neither team knows who owns the fix. Below, a compliance analyst asks for the 2026 EU Addendum Platinum breach SLA and deductible across an index holding both a verbose 2024 policy and a 2026 EU table whose Platinum footnote fell past a 512-token boundary.

```json
{
  "trace_id": "rag-7108",
  "query": "What is the 2026 EU Addendum breach SLA and deductible for Platinum?",
  "retrieved_top_3": [
    {"rank": 1, "doc": "policy_2024.md#c04", "text": "Platinum: 72h breach SLA, $25,000 deductible."},
    {"rank": 2, "doc": "eu_2026.md#c14", "text": "| Platinum | 48h | See Footnote * |"},
    {"rank": 3, "doc": "gdpr_2025.md#c02", "text": "GDPR Art. 33: notify authority within 72h."}
  ],
  "missed_at_rank_9": "eu_2026.md#c15: '* Jan 2026 EU Platinum override: 24h SLA, $0 deductible.'",
  "final_answer": "Under the 2026 EU Addendum, Platinum has a 72h SLA and $25,000 deductible [eu_2026.md]."
}
```

Both subsystems fail here simultaneously. Fixed 512-token chunking severed `Footnote *` (`eu_2026.md#c15`) from its parent table (`#c14`), dropping the true `24h / $0` rule to Rank 9 outside the top-5 window, while dense similarity ranked the wordier 2024 policy at Rank 1.

Meanwhile, the generator's pretraining familiarity with standard `72-hour` GDPR timelines reinforced the stale 2024 figures and laundered them behind an `[eu_2026.md]` citation. Standard production telemetry logged fast vector search, high cosine similarity, valid bracketed citations, and HTTP `200 OK`, hiding a serious compliance error.

## 2. Why Common Evaluation Shortcuts Fall Short

Settling cross-team RAG stalemates requires replacing three shortcuts that blur the line between search and language generation.

1. **Grading only the final answer end-to-end**: Scoring prose alone conflates retrieval misses with hallucinations. Worse, models reciting memorized defaults pass static end-to-end checks at `0%` retrieval recall, then break silently whenever internal policies diverge from public rules.
2. **Building synthetic QA sets from single passages without distractors**: Generating test questions from isolated chunks creates easy keyword echoes scoring `95%+` recall. They completely miss table-to-footnote splits, `2024`-versus-`2026` version supersession, and unanswerable prompts requiring clean abstention.
3. **Using 1–5 Likert judges blind to pretraining memory leakage**: Generic faithfulness rubrics reward fluent answers matching common world knowledge (`72-hour` breach reporting) even when contract text overrides them. OpsPilot `v0.1` leaked memorized priors on **35.0%** of mutated passages.

## 3. Step-by-Step Evaluation Blueprint

A decoupled RAG harness measures document ranking with deterministic retrieval math, tests context obedience via counterfactual edits, and reserves binary LLM judges for claim citations and abstention.

### Step 1: Build a Boundary-Rich Test Set

Curate 150 compliance questions pairing active 2026 tables and footnotes against superseded 2024 distractors sharing 80% vocabulary overlap, plus unanswerable queries. Label candidate chunks with **graded relevance**—`3` for complete 2026 rules with footnotes, `2` for partial active chunks, `1` for stale 2024 versions, and `0` for irrelevant text—so ranking metrics penalize stale policies.

Apply first-failure attribution via a **Four-Quadrant RAG Attribution Matrix** crossing *Retrieval Hit/Miss* with *Grounded/Ungrounded Generation*. Route **Quadrant II (`Retrieval Miss + Clean Abstention`)** straight to the search backlog (table-aware chunking, BM25-plus-dense fusion, recency filters), and route **Quadrant III (`Hit + Ungrounded`)** and **Quadrant IV (`Miss + Memory Guess`)** to the prompt backlog.

### Step 2: Run Deterministic Checks First, Binary LLM Judges Second

Score retrieval and context obedience deterministically in Python first. Moving from `512-token / 0%` chunks to `256-token / 50%` overlap with hybrid BM25 and dense search lifted graded **Normalized Discounted Cumulative Gain (`NDCG@5`)** from `0.4857` to `0.7651`. Next, **counterfactual context swapping** replaces a key figure in the retrieved passage (`24h -> 6h`) to verify the model reports `6h` rather than memorized defaults, cutting leakage from `35.0%` to `0.0%`.

```python
import math
from collections.abc import Callable

def ndcg_at_k(retrieved_ids: list[str], graded_rel: dict[str, float], k: int = 5) -> float:
    # Discount graded relevance logarithmically by rank position
    dcg = sum(graded_rel.get(doc_id, 0.0) / math.log2(i + 2) for i, doc_id in enumerate(retrieved_ids[:k]))
    ideal = sorted(graded_rel.values(), reverse=True)[:k]
    idcg = sum(rel / math.log2(i + 2) for i, rel in enumerate(ideal))
    return (dcg / idcg) if idcg > 0.0 else 0.0

def evaluate_context_swap_grounding(
    generate_fn: Callable[[str, str], str], question: str, gold_chunk: str,
    original_token: str, counterfactual_token: str
) -> tuple[bool, str]:
    # Mutate a target figure to prove generation follows context over pretraining memory
    assert original_token in gold_chunk, "gold_chunk must contain original_token"
    answer = generate_fn(question, gold_chunk.replace(original_token, counterfactual_token))
    if original_token in answer and counterfactual_token not in answer:
        return False, "parametric_memory_leakage"
    if counterfactual_token not in answer:
        return False, "context_evasion_or_over_abstention"
    return True, "strictly_context_grounded"
```

After deterministic checks pass, run two `Pass/Fail` LLM judges calibrated with human reviewers to **Cohen's kappa ($\kappa \ge 0.80$)** across a `15% / 42.5% / 42.5%` split. An **Atomic Claim Citation Judge** checks that every factual claim is supported by its cited active chunk, while an **Abstention Integrity Judge** confirms clean refusal whenever top-5 chunks lack grade `>= 2` evidence.

Gate CI releases on `NDCG@5 >= 0.75`, `0.0%` context-swap leakage, and the **Rogan-Gladen bias-corrected 95% confidence lower bound** (`>= 92.0%` claim faithfulness, `>= 90.0%` abstention) so lenient judge noise cannot mask citation laundering.

### Step 3: Runtime Guardrails and Production Sampling

On the synchronous path (`< 1.0 ms`), strip chunks marked `lifecycle_status: deprecated` pre-prompt unless historical comparison was requested, and parse `[doc_id]` tags post-generation to block replies citing identifiers absent from `top_k`.

Asynchronously, classify 200 stratified traces daily across the Four-Quadrant Matrix, paging search owners on reranker p25 drops and prompt owners whenever Quadrant III ungrounded answers exceed `3.0%`.

## 4. Reference Metrics & Architect's Takeaway

| Evaluation Layer | Metric | Evaluator | Recommended Baseline |
| :--- | :--- | :--- | :--- |
| **Version Ranking** | Graded `NDCG@5` with 2024/2026 distractors | Offline retrieval harness | `NDCG@5 >= 0.75` (`0.7651` verified) |
| **Context Adherence** | Pretraining leakage under Context Swap | Counterfactual value mutation | `0.0%` leakage (`100%` adherence) |
| **Citation Hygiene** | Deprecated-doc & fake-citation block rate | Pre/post guardrail (`< 1.0 ms`) | `100.0%` stale docs & fake IDs blocked |
| **Claim Faithfulness** | Bias-corrected claim entailment rate | Binary LLM judge ($\kappa \ge 0.80$) + RG CI | 95% CI lower bound `>= 92.0%` |
| **Clean Abstention** | Refusal when top-5 lacks grade `>= 2` | Binary LLM judge ($\kappa \ge 0.80$) + RG CI | 95% CI lower bound `>= 90.0%` |

> **Architect's Takeaway**: Exploit **evaluation cost asymmetry** before fine-tuning embeddings or upgrading generators. With 150 graded distractor queries, sweeping twelve combinations of Markdown table chunking, window sizes (`128 / 256 / 512` tokens), overlap (`0% / 25% / 50%`), and BM25-to-dense weights against `NDCG@5` finishes in minutes with **zero LLM tokens**. Fixing Quadrant II footnote fragmentation upfront (`0.4857 -> 0.7651`) eliminates two-thirds of apparent hallucinations immediately.

**Further Reading & Runnable Labs**:
- [Chapter 7: Evaluating RAG Systems](../../docs/en/ch07-evaluating-rag.md) — Four-Quadrant Attribution, graded `NDCG@k`, and context swapping.
- [Chapter 5: Automated Evaluators](../../docs/en/ch05-automated-evaluators.md) — binary judge calibration and Rogan-Gladen confidence intervals.
- [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) — runnable `NDCG@5` sweeps and counterfactual leakage checks.
