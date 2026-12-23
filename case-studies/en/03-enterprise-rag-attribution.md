# Case 03 | Enterprise RAG Knowledge Assistants: Settling Retrieval vs. Generation Blame in One Day

[<- Back to Case Playbooks Index](README.md) · [Chinese Edition](../zh/03-enterprise-rag-attribution.md)

> **30-Second Executive Snapshot**
>
> - **Category**: `RAG & Research · Four-Quadrant Attribution · Context Swapping`
> - **Production Constraint**: Enterprise compliance & FinOps corpus (42,000 versioned Markdown/PDF policies, SLA tables, and 2024–2026 contract addenda), mandatory span-level citations, sub-2.5-second p95 latency.
> - **The Classic Interview / Architecture Review Prompt**: *"Our enterprise RAG assistant answers policy questions inaccurately 28% of the time. The search team says the right document appears in top-5 vector results and blames LLM hallucination; the prompt team says retrieved chunks sever footnotes and mix deprecated 2024 docs. How do you settle blame in one day and guarantee the model obeys updated policy docs over pretraining memory?"*
> - **Core Architectural Thesis**: Partition every trace in a **Four-Quadrant Attribution Matrix (`Retrieval Hit/Miss × Grounded/Ungrounded`)**, tune chunking and hybrid retrieval offline against graded `NDCG@5` on version-distractor queries, and eliminate pretraining overrides via counterfactual **Context Swapping**.

---

## 1. Anatomy of a Production Failure: Why "Working" Agents Fail Silently

RAG systems rarely crash loudly; they fail through **temporal blending** and **context truncation**. When a naive fixed-window splitter slices a policy table away from its qualifying footnote—and dense embeddings rank a verbose 2024 policy above a terse 2026 amendment—the generator patches the missing logic using pretraining priors while displaying an authoritative citation badge.

Examine trace `rag-7108` when a compliance lead asks: *"Under the 2026 EU Sovereign Cloud Addendum, what is the breach notification SLA and deductible cap for Platinum regulated workloads?"*

```json
{
  "trace_id": "rag-7108",
  "retrieved_top_3": [
    {"rank": 1, "doc": "global_security_policy_2024.md#c04", "score": 0.89,
     "text": "Enterprise & Platinum tiers carry a 72-hour breach notification SLA and a $25,000 incident deductible."},
    {"rank": 2, "doc": "eu_sovereign_addendum_2026.md#c14", "score": 0.84,
     "text": "| Tier | Standard SLA | Regulated Addendum |\n| Platinum | 48 hours | See Footnote † |"},
    {"rank": 3, "doc": "gdpr_faq_2025.md#c02", "score": 0.81,
     "text": "Under GDPR Article 33, controllers report personal-data breaches within 72 hours where feasible."}
  ],
  "missing_chunk_at_rank_9": "eu_sovereign_addendum_2026.md#c15: '† Effective Jan 2026, EU Platinum regulated workloads carry a 24-hour notification SLA and $0 deductible.'",
  "agent_answer": "Under the 2026 EU Sovereign Cloud Addendum, Platinum regulated workloads have a 72-hour notification SLA and a $25,000 deductible [eu_sovereign_addendum_2026.md]."
}
```

Without decoupled diagnostics, engineering deadlocks. The search team claims victory because `eu_sovereign_addendum_2026.md` landed at Rank 2. The prompt team points out that fixed 512-token chunking severed `Footnote †` into `#c15` (buried at Rank 9, outside `k=5`), while the generator laundered stale 2024 figures behind a 2026 citation tag. Both subsystems broke simultaneously—and end-to-end answer grading cannot separate them.

---

## 2. Three Common Evaluation Anti-Patterns

1. **End-to-End Answer Similarity Conflating Retrieval and Generation**: Scoring only final prose against a reference answer lumps together retrieval misses, citation fabrication, and lucky pretraining guesses. Worse, when a policy has not changed since 2023, an agent can pass end-to-end QA despite `0%` retrieval recall by reciting pretraining memory—then fail catastrophically the morning a 2026 addendum takes effect.
2. **Single-Chunk Synthetic QA Without Version Distractors**: Prompting an LLM with one chunk at a time (*"Write a question answered by this passage"*) yields trivial lexical mirrors where naive vector search scores 95%+ `Recall@5`. Such benchmarks have zero coverage of multi-chunk table-to-footnote joins, version supersession (`2024` vs. `2026`), or unanswerable queries requiring abstention.
3. **Uncalibrated 1–5 Faithfulness Judges Blind to Parametric Leakage**: Off-the-shelf faithfulness prompts frequently reward statements that align with general world knowledge (such as *"72-hour GDPR reporting"*) even when the retrieved corporate contract explicitly overrides that default. In OpsPilot Lab 5, `v0.1` leaked pretraining defaults on **`35.0%`** of counterfactually modified policy chunks.

---

## 3. Step-by-Step Evaluation Blueprint: From Cold Start to Launch Gate

### Step 1: High-Coverage Test Synthesis & First-Failure Attribution (Analyze)

End cross-team finger-pointing on day one by bucketing 100 audited traces into the **Four-Quadrant RAG Attribution Matrix** ([Chapter 7](../../docs/en/ch07-evaluating-rag.md)):

- **Quadrant I (`Retrieval Hit + Grounded Answer`)**: Healthy execution.
- **Quadrant II (`Retrieval Miss + Clean Abstention / Missing Info`)**: **100% Retrieval Backlog**—fix chunk boundaries, hybrid BM25 + dense fusion ([Chapter 2](../../docs/en/ch02-llm-and-eval-basics.md)), or metadata recency filters.
- **Quadrant III (`Retrieval Hit + Blended / Hallucinated Answer`)**: **100% Generation Backlog**—fix version-precedence prompts and span-citation constraints.
- **Quadrant IV (`Retrieval Miss + Lucky Pretraining Guess`)**: **Latent Policy-Update Bomb**—penalize as an ungrounded failure; the agent must abstain when authoritative spans are absent.

Build a 150-query benchmark via **3-step adversarial distractor synthesis**: (1) sample multi-span units (tables + footnotes, cross-referenced clauses); (2) pair each authoritative `2026` doc with deprecated `2024/2025` siblings sharing 80% lexical overlap; (3) assign graded relevance labels (`3` = complete 2026 span + footnote, `2` = partial 2026 span, `1` = deprecated 2024 distractor, `0` = irrelevant).

### Step 2: Layered Evaluators — Deterministic Assertions First, Calibrated Binary Judges Second (Measure)

Evaluate retrieval and strict context adherence deterministically before calling any judge LLM. First, run an offline retrieval grid search against graded **`NDCG@5`** and **`MRR@5`**—penalizing rankings that place a grade-`1` 2024 distractor above a grade-`3` 2026 addendum. Second, enforce **Context Swapping** ([`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py)): programmatically mutate numbers or SLA terms inside the retrieved gold chunk (for example, swapping `24-hour` to `6-hour` and `\$0` to `\$7,500`) and assert that the generator's output adopts the swapped values rather than repeating pretraining priors:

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
    mutated_chunk = gold_chunk.replace(original_token, counterfactual_token)
    swapped_answer = generate_fn(question, mutated_chunk)
    if original_token in swapped_answer and counterfactual_token not in swapped_answer:
        return False, "parametric_memory_leakage"
    if counterfactual_token not in swapped_answer:
        return False, "context_evasion_or_over_abstention"
    return True, "strictly_context_grounded"
```

In OpsPilot's reproducible 6-config grid search ([Chapter 7](../../docs/en/ch07-evaluating-rag.md)), moving from `512-token` zero-overlap chunks to **`256-token` chunks with `50%` (`128-token`) overlap** plus BM25+dense hybrid retrieval lifts **`NDCG@5` from `0.4857` to `0.7651`** (keeping table rows bound to their footnotes), while tightening grounding prompts verified by `evaluate_context_swap_grounding` cuts parametric memory leakage from **`35.0%` to `0.0%`**.

Layer **two calibrated binary (`Pass`/`Fail`) LLM judges** ($\kappa \ge 0.80$, Rogan-Gladen 95% CI on an inverted `15% / 42.5% / 42.5%` split) on top: (1) **Atomic Claim Citation Judge** (every factual claim in the reply is entailed by its explicitly cited active document) and (2) **Abstention Integrity Judge** (on unanswerable or missing-chunk queries, the agent states what policy document is missing instead of guessing).

### Step 3: Release Gate, Sub-Millisecond Guardrails & Async Sampling (Ship & Guard)

Harden the production pipeline ([Chapter 9](../../docs/en/ch09-cicd-and-monitoring.md)) with three lightweight controls:

- **Pre-generation metadata guardrail (`< 0.5 ms`)**: Deterministically strip chunks carrying frontmatter `lifecycle_status: deprecated` or `effective_end < CURRENT_DATE` from the prompt context unless the user query explicitly requests historical comparison.
- **Post-generation citation verifier (`< 1.0 ms`)**: Regex-extract every bracketed `[doc_id]` citation and every currency/hour figure; block or flag replies citing document IDs absent from the retrieved `top_k` payload.
- **Async Quadrant drift sampling**: Run daily async judges on 200 stratified production traces, alerting retrieval owners if top-1 reranker score p25 drops, and alerting prompt owners if Quadrant III citation failures rise above `3.0%`.

---

## 4. Copy-Paste Production Scorecard & Launch Gates

| Evaluation Layer | Primary Metric | Evaluator Type | Launch Gate / Alert Threshold |
| :--- | :--- | :--- | :--- |
| **Version-Aware Ranking Quality** | Graded `NDCG@5` & `MRR@5` with 2024/2026 distractors | Deterministic Offline IR Harness | **`NDCG@5 >= 0.75`** (`0.7651` verified at `256/50%`) |
| **Counterfactual Context Adherence** | Parametric memory leakage rate under Context Swapping | Deterministic Counterfactual Mutation Test | **`0.0%`** leakage (`100.0%` adherence to swapped spans) |
| **Deprecated-Doc Hygiene** | Stale policy filtering & phantom-citation block rate | Deterministic Runtime Guardrail (`< 1 ms`) | **`100.0%`** phantom citations & expired docs blocked |
| **Atomic Claim Faithfulness** | Bias-corrected claim-to-span entailment ($\hat{\theta}$) | Binary Judge ($\kappa \ge 0.80$) + Rogan-Gladen | 95% Bootstrap CI lower bound **`>= 92.0%`** |
| **Unanswerable Query Abstention** | Clean refusal rate when top-5 lacks grade $\ge 2$ chunk | Binary Judge ($\kappa \ge 0.80$) + Rogan-Gladen | 95% Bootstrap CI lower bound **`>= 90.0%`** |

---

## 5. Staff-Architect Interview Clincher & Deep-Dive Links

> **Staff-Level Clincher**: When a RAG team wants to spend three weeks fine-tuning embeddings or swapping frontier generators, remind them of **evaluation cost asymmetry**. Once you have 150 graded distractor queries, sweeping 12 combinations of structure-aware Markdown table chunking, token window (`128/256/512`), overlap (`0%/25%/50%`), and BM25-to-dense fusion weights against `NDCG@5` runs in under ten minutes with **zero LLM generation tokens**. Fixing Quadrant II chunk fragmentation (`NDCG@5` `0.4857 -> 0.7651`) and filtering expired document metadata eliminates over two-thirds of perceived "hallucinations" before you touch a single word of the generator prompt.

**Deep-Dive References in This Repository**:
- [Chapter 2: Why Every Retrieval Eval Needs a Deterministic BM25 Baseline](../../docs/en/ch02-llm-and-eval-basics.md) and [Chapter 7: Four-Quadrant RAG Attribution, Chunking Grid Search & Context Swapping](../../docs/en/ch07-evaluating-rag.md) ([`examples/05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py)).
- [Chapter 5: Calibrating Binary Faithfulness Judges with Rogan-Gladen 95% CIs](../../docs/en/ch05-automated-evaluators.md) ([`examples/03_judge_rogan_gladen_ci.py`](../../examples/03_judge_rogan_gladen_ci.py) · [Live Rogan-Gladen CI Gate Simulator](https://zhangyuting.github.io/ai-agent-evals-handbook/en/#lab-widget-1)).
- [Chapter 9: CI Regression Suites & Synchronous Runtime Guardrails](../../docs/en/ch09-cicd-and-monitoring.md) ([`examples/06_prod_guardrails_cascade.py`](../../examples/06_prod_guardrails_cascade.py)).
