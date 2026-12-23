# Case 03 | Enterprise RAG Knowledge Assistants: Settling Retrieval vs. Generation Blame in One Day

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/03-enterprise-rag-attribution.md)

> **30-Second Executive Snapshot**
>
> - **Evaluation Pillar**: `Pillar 03 · 4-Quadrant Decoupled RAG Attribution, Graded NDCG@k & Counterfactual Context Swapping (Ch 7)`
> - **Where It Breaks in Production**: Versioned compliance corpora (40k+ Markdown/PDF policies and 2024–2026 addenda) requiring span citations and `< 2.5s` p95 latency.
> - **Architecture Review / Interview Prompt**: *"Our RAG assistant misses 28% of policy questions, while search blames hallucination and prompt engineers blame severed footnotes and stale 2024 chunks. How do you settle blame in one day?"*
> - **Core Architectural Blueprint**: Partition failures in a 4-Quadrant Attribution Matrix (`Retrieval Hit/Miss × Grounded/Ungrounded`), tune chunking via graded `NDCG@5`, and eliminate parametric overrides with Context Swapping.

## 1. Documented Industry Failure Mode & Empirical Evidence

Enterprise RAG fails silently when retrieval fragmentation meets parametric override. The **Stanford RegLab Commercial Legal RAG Study** (Magesh et al., *JELS* 2024/2025) found **17%–33% hallucination rates** in commercial legal RAG tools from missing authority retrieval, stale/wrong-jurisdiction chunks, and parametric memory overriding context. **LegalBench-RAG** (Pipitone & Alami, 2024) showed naive fixed-window chunking fractures cross-clause exceptions.

When fragmentation and temporal blending co-occur, end-to-end metrics deadlock search and prompt teams. In the `Canonical Diagnostic Trace` below, 512-token chunking severs a 2026 footnote while the generator launders stale 2024 terms behind a 2026 citation:

```json
{
  "trace_label": "Canonical Diagnostic Trace (rag-7108)",
  "query": "2026 EU Addendum breach SLA & deductible for Platinum?",
  "retrieved_top_3": [
    {"rank": 1, "doc": "policy_2024.md#c04", "text": "Platinum: 72h SLA, $25,000 deductible."},
    {"rank": 2, "doc": "eu_2026.md#c14", "text": "| Platinum | 48h | See Footnote † |"},
    {"rank": 3, "doc": "gdpr_2025.md#c02", "text": "GDPR Art. 33: report within 72h."}
  ],
  "rank_9_miss": "eu_2026.md#c15: '† Jan 2026 EU Platinum: 24h SLA, $0 deductible.'",
  "answer": "2026 EU Platinum has a 72h SLA and $25,000 deductible [eu_2026.md]."
}
```

- **Footnote fracture**: Fixed 512-token splitting severs `Footnote †` (`#c15`, Rank 9) from its parent table (`#c14`, Rank 2), dropping the rule outside `k=5`.
- **Stale distractor outranking**: Verbose `2024` policy prose outranks the terse `2026` addendum under dense similarity without lifecycle filtering.
- **Parametric citation laundering**: Pretraining GDPR priors (`72-hour`) reinforce the stale `2024` chunk, misattributed to `[eu_2026.md]`.

## 2. Three Common Evaluation Anti-Patterns

1. **End-to-End Grading Conflating Subsystems**: Scoring only final prose mixes retrieval misses with hallucinations. Agents reciting pretraining memory pass static tests at `0%` recall, then break whenever policies update.
2. **Single-Chunk Synthetic QA Without Distractors**: Single-passage questions produce easy lexical mirrors scoring 95%+ `Recall@5`. They miss table-to-footnote splits, `2024`-vs-`2026` supersession, and unanswerable abstentions.
3. **Likert Judges Blind to Parametric Leakage**: Generic 1–5 prompts reward world-knowledge defaults (`72-hour` GDPR timelines) contradicting contract overrides. OpsPilot `v0.1` leaked parametric priors on `35.0%` of mutated chunks.

## 3. Step-by-Step Evaluation Blueprint: From Triage to Launch Gate

### Step 1: Test Set Construction & First-Failure Attribution (Analyze)

Settle cross-team blame on day one via the **Four-Quadrant RAG Attribution Matrix** ([Chapter 7](../../docs/en/ch07-evaluating-rag.md)) and 150 distractor queries:

- **Quadrant II (`Miss + Clean Abstention`)**: Route 100% to the **Retrieval Backlog** to fix Markdown table chunking, BM25 + dense fusion ([Chapter 2](../../docs/en/ch02-llm-and-eval-basics.md)), and recency filters.
- **Quadrant III (`Hit + Ungrounded`) & Quadrant IV (`Miss + Lucky Guess`)**: Route to the **Generation Backlog** to enforce version-precedence citations and penalize ungrounded guesses.
- **Graded version-distractor benchmark**: Pair multi-span `2026` tables/footnotes with 80%-overlap `2024` distractors (`3` = full 2026, `2` = partial, `1` = stale 2024, `0` = irrelevant).

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Judges Second (Measure)

Measure retrieval and context adherence deterministically first. Moving from `512-token / 0%` chunks to **`256-token / 50%` overlap** with BM25+dense fusion lifts **`NDCG@5` from `0.4857` to `0.7651`**, while **Context Swapping** ([`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py)) mutates gold figures (`24-hour -> 6-hour`) to cut parametric leakage from **`35.0%` to `0.0%`**:

```python
import math
from collections.abc import Callable

def ndcg_at_k(retrieved_ids: list[str], graded_rel: dict[str, float], k: int = 5) -> float:
    dcg = sum(graded_rel.get(doc_id, 0.0) / math.log2(i + 2) for i, doc_id in enumerate(retrieved_ids[:k]))
    ideal = sorted(graded_rel.values(), reverse=True)[:k]
    idcg = sum(rel / math.log2(i + 2) for i, rel in enumerate(ideal))
    return (dcg / idcg) if idcg > 0.0 else 0.0

def evaluate_context_swap_grounding(
    generate_fn: Callable[[str, str], str], question: str, gold_chunk: str,
    original_token: str, counterfactual_token: str
) -> tuple[bool, str]:
    assert original_token in gold_chunk, "gold_chunk must contain target token"
    swapped_answer = generate_fn(question, gold_chunk.replace(original_token, counterfactual_token))
    if original_token in swapped_answer and counterfactual_token not in swapped_answer:
        return False, "parametric_memory_leakage"
    if counterfactual_token not in swapped_answer:
        return False, "context_evasion_or_over_abstention"
    return True, "strictly_context_grounded"
```

- **Atomic Claim Citation Judge ($\kappa \ge 0.80$)**: Binary (`Pass`/`Fail`) judge checking whether every claim is entailed by its cited active span across a `15% / 42.5% / 42.5%` split.
- **Abstention Integrity Judge ($\kappa \ge 0.80$)**: Binary judge verifying clean refusal when top-5 chunks lack grade `>= 2` evidence instead of guessing.

### Step 3: Statistical Launch Gate & Runtime Guardrails (Ship & Guard)

- **Rogan-Gladen 95% CI & IR gates**: Require `NDCG@5 >= 0.75`, `0.0%` Context-Swap leakage, and 95% CI lower bounds `>= 92.0%` (faithfulness) and `>= 90.0%` (abstention).
- **Pre/post-generation guardrails (`< 1.0 ms`)**: Strip `lifecycle_status: deprecated` chunks pre-prompt and block replies citing `[doc_id]` tags absent from `top_k` ([Chapter 9](../../docs/en/ch09-cicd-and-monitoring.md)).
- **Stratified Quadrant drift audits**: Score 200 daily traces asynchronously, paging search owners on reranker p25 drops and prompt owners if Quadrant III exceeds `3.0%`.

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Version Ranking** | Graded `NDCG@5` with 2024/2026 distractors | Offline IR Harness | **`NDCG@5 >= 0.75`** (`0.7651` verified) |
| **Context Adherence** | Parametric leakage under Context Swap | Counterfactual Mutation | **`0.0%`** leakage (`100%` adherence) |
| **Citation Hygiene** | Expired-doc & fake-citation block rate | Guardrail (`< 1.0 ms`) | **`100.0%`** stale docs & fake IDs blocked |
| **Claim Faithfulness** | Bias-corrected claim entailment ($\hat{\theta}$) | Binary Judge ($\kappa \ge 0.80$) + RG | 95% CI lower **`>= 92.0%`** |
| **Clean Abstention** | Refusal when top-5 lacks grade $\ge 2$ | Binary Judge ($\kappa \ge 0.80$) + RG | 95% CI lower **`>= 90.0%`** |

## 5. Architect's Systematic Takeaway & Deep-Dive Links

> **Staff-Level Clincher**: Exploit **evaluation cost asymmetry** before fine-tuning embeddings or swapping generators. With 150 graded distractor queries, sweeping 12 combinations of Markdown table chunking, window (`128/256/512`), overlap (`0%/25%/50%`), and BM25-dense weights against `NDCG@5` finishes in minutes with **zero LLM tokens**. Fixing Quadrant II chunk fragmentation (`0.4857 -> 0.7651`) eliminates two-thirds of perceived hallucinations upfront.

- [Chapter 2: BM25 Baselines](../../docs/en/ch02-llm-and-eval-basics.md) · [Chapter 7: 4-Quadrant Attribution & Context Swapping](../../docs/en/ch07-evaluating-rag.md) · [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py).
- [Chapter 5: Rogan-Gladen 95% CIs](../../docs/en/ch05-automated-evaluators.md) · [`03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) · [Live CI Gate Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1).
- [Chapter 9: Synchronous Guardrails](../../docs/en/ch09-cicd-and-monitoring.md) · [`06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py).
