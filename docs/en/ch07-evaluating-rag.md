# Chapter 7  Evaluating Retrieval-Augmented Generation (RAG)

In Chapter 6, the single-turn compression test revealed a telling pattern: roughly one-third of multi-turn failures still fail even when the entire conversation is distilled into a single self-contained prompt. Tracing those failures to their source usually exposes a breakdown in how the agent retrieves external business documents—or how faithfully it reads the documents once retrieved.

During a quarterly incident review, an on-call engineer asked OpsPilot a straightforward policy question: "If a Platinum customer's multi-region Kafka cluster experiences 22 minutes of consumer partition unavailability in 2026, what is the maximum SLA credit percentage?" OpsPilot answered smoothly: "The maximum SLA credit is 10% of the monthly bill." Checking the policy binder showed that 10% was an obsolete 2024 cap from the single-region era; the 2026 multi-region streaming addendum had raised that cap to 25% of the streaming line item. Where did the failure actually occur? Did the retriever fail to surface the 2026 addendum altogether, did it pull both documents while the generator confused the effective years, or did the model ignore the context and guess 10% from public-cloud priors stored in its pretraining weights?

Whenever an agent relies on an external knowledge base, scoring only the final answer leaves engineering teams flying blind. Retrieval-augmented generation (RAG) chains two fundamentally different operations together—finding relevant evidence and synthesizing a response. Effective evaluation inspects the handoff between them: at the retrieval boundary, we verify whether the right chunks were surfaced and ranked near the top; at the generation boundary, we verify whether the response stays strictly grounded in those chunks and directly answers the user's question (Figure 7-1).

![Figure 7-1  Decoupled evaluation checkpoints across the RAG retrieval and generation stages](assets/fig-07-01-rag-decoupled-eval.svg)

> **Where This Chapter Fits**
>
> - **Position in the book**: Part III, architectural diagnostic module 2 — decomposing knowledge-backed QA into separate retrieval ranking metrics and generation faithfulness checks.
> - **Problem it solves**: End-to-end accuracy cannot tell you whether to re-chunk your index or rewrite your generation prompt, and lucky guesses from pretraining memory silently mask broken retrieval.
> - **Minimum viable start vs. scale-up**: Start with 25 source-labeled queries, track Recall@5 for first-stage retrieval, and run a context-swapping test to catch ungrounded answers; add distractor-hardened synthetic queries and graded NDCG@k as you tune chunking and rerankers.

## 7.1 Decoupling Retrieval from Generation

A baseline RAG pipeline retrieves a set of text chunks matching a user's query, injects them into the prompt, and asks a large language model to produce an answer. Unlike traditional web search—where a human skims ten blue links—the immediate consumer of RAG retrieval is an LLM. Because the model can process multiple passages in a single forward pass, early-stage retrieval prioritizes high recall: letting a few tangential passages slip through is far less damaging than leaving the decisive policy clause out of the context window.

High recall does not mean dumping an entire document repository into the prompt. Even when frontier models advertise context windows of 128k tokens or more, stuffing irrelevant passages inflates per-request token costs, increases time-to-first-token latency, and dilutes the model's attention over critical qualifiers. RAG remains indispensable in production because it provides verifiable source attribution, bounds inference latency and cost to a predictable budget, and keeps the model focused on a compact set of high-signal passages.

To balance broad coverage against tight signal-to-noise ratio, mature production systems almost universally adopt a two-stage retrieval architecture:

- **Stage 1 (Candidate Retrieval)**: Scans the full corpus with fast, lightweight indexes to pull a broad candidate pool. Combining dense vector search over approximate nearest-neighbor indexes (such as FAISS or HNSW) with lexical BM25 inverted indexes via Reciprocal Rank Fusion (RRF, Cormack et al., 2009) has become the pragmatic production default. Hybrid retrieval captures both exact error codes or clause identifiers and paraphrased natural-language questions, optimizing primarily for recall.
- **Stage 2 (Precision Reranking)**: Applies a more expressive but computationally heavier reranker—such as a dedicated cross-encoder (BGE Reranker, Cohere Rerank) that jointly encodes the query-document pair, or an LLM-based listwise reranker—over only the top few dozen candidates from Stage 1, pushing the highest-value evidence to the very top. Late-interaction architectures such as ColBERT (Khattab & Zaharia, 2020) sit between bi-encoder speed and cross-encoder precision by deferring token-level interaction until scoring time.

More autonomous architectures employ **Agentic RAG**, where the model decides *when* to invoke search, formulates its own query strings, inspects whether the returned passages are sufficient, and iteratively rewrites the query if gaps remain (whose tool-invocation decisions can be audited using the methods in Chapter 8). Whether the outer control flow is a fixed two-stage pipeline or an agentic loop, diagnostic clarity begins by separating retrieval outcomes from generation outcomes.

Cross-tabulating "Did retrieval surface the target policy chunk?" against "Is the generated answer accurate and faithful to the retrieved text?" across 100 production OpsPilot RAG traces exposes four distinct diagnostic quadrants. Alongside the 74% of traces in the healthy grounded state where retrieval hit the right clause and generation answered faithfully, the 23% end-to-end error rate splits into two completely different engineering backlogs: 14% failed because upstream retrieval never surfaced the target clause—meaning any time spent tweaking generation prompts would be wasted—while 9% surfaced the right clause, yet the generator dropped an exception condition or got distracted by an adjacent passage.

Even more insidious is the remaining 3% quadrant of "lucky ungrounded guesses": retrieval missed the target document entirely, yet the generator happened to guess the right percentage from general public-cloud conventions memorized during pretraining. If an evaluation pipeline records only end-to-end answer correctness, that 3% grounding defect gets counted as a success—lying dormant until an internal policy update turns every memorized guess into a confident production hallucination (summarized in Table 7-1).

Table 7-1  Four-Quadrant RAG Attribution Diagnosis (100 OpsPilot Traces)

| Retrieval Outcome | Generation Outcome | Trace Share | Root-Cause Ownership and Next Action |
| :--- | :--- | :---: | :--- |
| Target clause retrieved | Accurate and faithful to context | 74% | Healthy grounded state; monitor latency and rank stability |
| Target clause retrieved | Omits qualifier or distorts meaning | 9% | Generation prompt issue, or key passage buried below distractors |
| Target clause missed | Answer happens to be right via priors | 3% | Silent false positive; breaks immediately when internal rules change |
| Target clause missed | Incorrect answer or forced abstention | 14% | Upstream chunking, hybrid retrieval, or query-rewriting bottleneck |

## 7.2 Generating Synthetic QA Pairs from Your Corpus

Evaluating retrieval in isolation requires a benchmark of `(query, gold_chunks)` pairs. Having domain experts manually comb through the knowledge base to write questions and tag exact source chunks yields high-precision data, but manual curation rarely scales fast enough during cold start. A practical way to bootstrap coverage is **reverse synthetic QA generation**: split documents using your index's chunking scheme, feed individual chunks to an LLM, ask it to extract a self-contained factual statement, and then ask it to write a natural question that can be answered definitively by that fact alone:

```text
You are helping build a retrieval evaluation dataset. Read the document chunk below, extract one specific, self-contained factual rule, and write a natural user question that can be answered unambiguously using only that fact. Return valid JSON:
{
  "fact": "Specific self-contained fact extracted from the chunk",
  "question": "Corresponding natural user question"
}

Document chunk:
"{text_chunk}"
```

### A Three-Step Recipe for Distractor-Hardened Queries

Naive single-chunk generation produces hundreds of questions in minutes, but it suffers from an obvious weakness: when an LLM writes a question while staring at a single paragraph, it instinctively mirrors that paragraph's exact phrasing and vocabulary. Even a rudimentary TF-IDF matcher scores deceptively well on lexically mirrored questions, only to falter in production when real users use colloquial terms or when dozens of documents share the same product keywords. To approximate production difficulty, we synthesize **discriminative queries with lexical distractors** in three steps:

1. **Select a target chunk A**: Pick a passage containing a clear, decisive rule. In OpsPilot's policy corpus, target chunk A comes from the *2026 Multi-Region Streaming Addendum*, which specifies that 20 or more minutes of consumer partition unavailability qualifies for a credit of up to 25% of the streaming line item.
2. **Retrieve near-miss distractor chunks B and C**: Use vector or keyword search to find other chunks with heavy lexical overlap that do *not* contain the target answer. Distractor chunk B shares high-frequency terms such as "Platinum customer," "Kafka," "maximum credit cap," and "15-minute breach," yet documents the retired 2024 single-region 10% cap alongside the 30% cap for stateless APIs.
3. **Synthesize a cross-framed question**: Prompt the LLM to write a question that **can only be answered correctly by chunk A, while borrowing background terminology or framing from chunk B**—yielding the opening Kafka question about a 22-minute multi-region consumer outage in 2026. Only a retrieval pipeline that resolves the semantic combination of effective year, deployment topology, and failure mode will rank chunk A ahead of distractor B.

### Realism Filtering and Two Structural Blind Spots of Synthetic Benchmarks

Synthetic pipelines inevitably produce a fraction of contrived questions that no real user would ever type. A lightweight quality gate is to have a domain expert rate 20 to 30 synthetic questions on a 1-to-5 realism scale, embed a few 5-rated natural questions and 1-to-2-rated awkward questions as few-shot examples in a filtering prompt, and let an LLM discard low-scoring candidates. Using a 1-to-5 scale here does not contradict Chapter 4's rule of preferring binary Pass/Fail judgments for system outputs: we are not measuring production error prevalence, merely ranking candidate test inputs so we can drop the bottom tail.

Even after distractor hardening and realism filtering, reverse-synthesized RAG benchmarks retain two structural blind spots that engineers must account for:

- **The source chunk is not guaranteed to be the unique gold source**: Corporate handbooks frequently repeat the same SLA threshold in both an executive summary and a service-specific appendix. If the retriever surfaces a valid alternative chunk that fully answers the question, a rigid benchmark keyed solely to the original seed chunk ID will penalize a correct retrieval as a miss.
- **Single-chunk prompts systematically under-represent multi-hop reasoning**: Generating questions one chunk at a time naturally biases the dataset toward single-passage fact extraction, leaving multi-hop synthesis queries (which require combining evidence across two or three separate sections) untested. Once the system sees live traffic, always sample 20 to 30 organic user queries from production logs and add them to the benchmark.

## 7.3 Four Core Metrics for Retrieval Quality

Suppose a user asks a policy question whose complete answer spans $R = 2$ relevant chunks in the corpus. Your retriever returns its top $k = 5$ chunks, hitting relevant chunks at ranks 2 and 4 while placing irrelevant chunks at ranks 1, 3, and 5. Walking through this tiny five-item result list makes all four standard retrieval metrics concrete.

### Precision@k and Recall@k

When inspecting the top $k$ retrieved chunks, we face a natural tension between keeping the context window clean of noise and ensuring no critical piece of evidence is left behind. Counting the binary relevant hits $H_k$ among the top $k$ results gives **Precision@k** and **Recall@k**:

$$\text{Precision@}k = \frac{H_k}{k}, \qquad \text{Recall@}k = \frac{H_k}{R}$$

Both fractions share the exact same numerator, differing only in the denominator's reference baseline:
- $H_k$ is the **number of relevant chunks actually present within the top $k$ retrieved results**.
- On the left, dividing by the cutoff window $k$ asks: **What fraction of the $k$ passages injected into the prompt is genuine signal rather than noise?**
- On the right, dividing by the total number of relevant chunks $R$ existing anywhere in the corpus for this query asks: **What fraction of all $R$ required pieces of evidence did the top $k$ window successfully recover?**

Consider an extreme boundary case: suppose only $R = 1$ decisive policy clause exists in the entire corpus, and the retriever places it at rank 5. At $k = 5$, we have $H_5 = 1$, so Recall@5 equals 1 divided by 1, or 1.00 (the crucial clause made it into the window), whereas Precision@5 equals 1 divided by 5, or 0.20 (four noise passages rode along). In our five-item running example ($R = 2$ relevant chunks in total, both recovered at ranks 2 and 4 so $H_5 = 2$), Precision@5 is 0.40 and Recall@5 is 1.00. In Stage 1 candidate retrieval, missing the decisive clause leaves downstream reranking and generation with zero chance of recovery, so **Recall@k** is the primary metric (typically choosing $k = 1$ or $2$ for narrow fact lookups and $k = 5$ to $10$ for multi-clause synthesis).

### Mean Reciprocal Rank (MRR@k) and the "Lost in the Middle" Effect

When a single authoritative passage suffices to answer a question, merely landing somewhere inside the top 10 is rarely good enough—whether that passage sits at rank 1 or rank 8 noticeably affects downstream generation accuracy. **Hit Rate@k** simply measures the fraction of queries where at least one relevant chunk appears in the top $k$. To capture *how high* that first relevant chunk is placed, we compute **Mean Reciprocal Rank (MRR@k)**:

$$\text{MRR@}k = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_q}$$

Decoding each symbol shows how sharply the metric rewards top placement: $|Q|$ is the total number of queries in the evaluation set, and $\text{rank}_q$ is the **1-based rank position of the first relevant chunk** returned for query $q$ (if no relevant chunk appears within the top $k$ results, the reciprocal term $1 / \text{rank}_q$ is set to 0). Placing the relevant chunk at rank 1 earns a full 1.00; slipping just one spot to rank 2 cuts the score in half to 0.50 (as in our running example where the first hit lands at rank 2); sliding to rank 5 leaves only 0.20.

Why obsess over exact rank order if all top $k$ chunks enter the LLM's context window anyway? In a classic 20-document question-answering study, Liu et al. (2024) systematically moved the single gold passage from position 1 through position 20 among nineteen distractors and uncovered a pronounced U-shaped accuracy curve: models extracted answers reliably when the gold passage sat at the very beginning (position 1) or very end (position 20), but accuracy dropped by more than 30 percentage points when the exact same passage was buried near the middle (around position 10)—the well-known **Lost in the Middle** phenomenon. Optimizing MRR@k pushes rerankers to pin primary evidence at rank 1, out of the mid-context attention trough. Because MRR stops looking once it finds the *first* relevant chunk, however, multi-hop queries that require assembling multiple passages must rely on Recall@k and NDCG@k instead.

### Normalized Discounted Cumulative Gain (NDCG@k)

Binary metrics treat every relevant passage as equally valuable, yet real enterprise corpora have clear gradations of usefulness: for a multi-region Kafka outage, the active 2026 operational runbook is indispensable primary evidence (graded 3), an architectural background note on the same service offers partial context (graded 1), and docs for unrelated services are pure noise (graded 0). If a retriever places the 1-point background note at rank 1 while burying the 3-point primary runbook at rank 4, binary Recall@5 looks fine even though the generator is primed to anchor on secondary context. **Normalized Discounted Cumulative Gain (NDCG@k)** evaluates graded relevance with logarithmic position discounting, normalizing the observed Discounted Cumulative Gain (DCG@k) against the ideal ordering (IDCG@k):

$$\text{DCG@}k = \sum_{i=1}^{k} \frac{\text{rel}_i}{\log_2(i + 1)}, \qquad \text{NDCG@}k = \frac{\text{DCG@}k}{\text{IDCG@}k}$$

Breaking down the two equations clarifies how content value and rank position interact:
- In the left equation, $\text{rel}_i$ is the **graded relevance score** (such as 3, 1, or 0) of the chunk placed at rank $i$, while the denominator $\log_2(i + 1)$ applies a **progressive position discount**—rank 1 divides by $\log_2 2 = 1$ (retaining 100% of its value), rank 2 divides by $\log_2 3 \approx 1.585$ (retaining roughly 63%), rank 3 divides by $\log_2 4 = 2$ (cutting value in half), and rank 9 retains roughly 30%.
- In the right equation, $\text{IDCG@}k$ (Ideal DCG) is the **maximum possible DCG@k achieved by sorting all relevant chunks for this query across the entire corpus from highest grade to lowest**. Because different queries have different numbers of 3-point passages available, raw DCG totals cannot be averaged fairly across queries; dividing by each query's ideal ceiling maps $\text{NDCG@}k$ cleanly onto $[0, 1]$, where 1.00 always means an optimal ranking.

A three-position hand calculation cements the intuition. Suppose a query has one 3-point primary clause and one 1-point background note in the corpus, and the retriever's top 3 results return grades `[1, 3, 0]` (putting secondary context first and primary evidence second). Observed DCG@3 equals 1 divided by 1 (1.00) plus 3 divided by 1.585 (roughly 1.89) plus 0, totaling 2.89. The ideal corpus ordering `[3, 1, 0]` yields IDCG@3 equal to 3.00 plus 1 divided by 1.585 (roughly 0.63), totaling 3.63. Dividing 2.89 by 3.63 gives NDCG@3 of roughly 0.80—swapping just the top two slots cost 20% of the ranking score, quantifying the exact headroom a Stage 2 reranker can recover.

Once that three-step arithmetic is clear, the entire metric family holds no mystery. Engineers wiring retrieval benchmarks into CI can drop in the following zero-dependency Python implementation:

```python
import math
from typing import Sequence

def recall_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int = 5) -> float:
    if not relevant_ids:
        return 1.0
    hits = sum(1 for doc_id in list(retrieved_ids)[:k] if doc_id in relevant_ids)
    return hits / float(len(relevant_ids))

def mrr_at_k(retrieved_ids: Sequence[str], relevant_ids: set[str], k: int = 5) -> float:
    for rank, doc_id in enumerate(list(retrieved_ids)[:k], start=1):
        if doc_id in relevant_ids:
            return 1.0 / float(rank)
    return 0.0

def dcg_at_k(relevances: Sequence[float], k: int = 5) -> float:
    return sum(float(rel) / math.log2(i + 1.0) for i, rel in enumerate(list(relevances)[:k], start=1))

def ndcg_at_k(retrieved_ids: Sequence[str], graded_rel: dict[str, float], k: int = 5) -> float:
    actual = [float(graded_rel.get(doc_id, 0.0)) for doc_id in list(retrieved_ids)[:k]]
    ideal = sorted((float(v) for v in graded_rel.values() if v > 0), reverse=True)
    idcg = dcg_at_k(ideal, k=k)
    return 0.0 if idcg == 0.0 else dcg_at_k(actual, k=k) / idcg
```

One implementation detail deserves special care: when computing `ideal` for IDCG@k, always sort the gold relevance grades from the **full corpus ground truth** (`graded_rel.values()`), never merely re-sorting the subset of chunks that Stage 1 happened to retrieve. Computing IDCG over only the retrieved candidate subset lets a retriever that missed every 3-point document—but neatly ordered three marginal 1-point notes—claim a deceptive 1.00 score. Pairing **Recall@k for Stage 1 coverage** alongside **full-corpus NDCG@k for Stage 2 ordering** eliminates that blind spot.

## 7.4 Evaluating and Tuning Chunking Strategies

Without changing a single weight in your embedding model, adjusting how source documents are chunked routinely swings retrieval metrics by ten to twenty percentage points. Slice chunks too narrowly, and a conditional rule—"30% credit after 15 minutes of downtime, except during scheduled maintenance announced 72 hours in advance"—gets severed across two chunks, causing the generator to issue unauthorized payouts from the first half alone. Slice chunks too wide, and a concise policy clause gets bundled with three adjacent historical postmortems, diluting its dense embedding representation while doubling downstream token consumption.

The standard starting point is fixed-token chunking with a sliding overlap window. On OpsPilot's roughly 8,500-token operational and FinOps policy corpus—where self-contained SLA clauses average 185 tokens and sit interleaved with historical load-test postmortem appendices sharing identical microservice names—we ran a six-configuration grid search across chunk sizes of 128, 256, and 512 tokens paired with 0% and 50% overlap under a "BM25 + Dense RRF → Bigram-Density Reranker" pipeline:

- **Over-fragmented chunks (128 tokens)**: With zero overlap, 185-token clauses are routinely split mid-rule, dropping Recall@5 to 0.6667 (missing a third of gold rules entirely). Adding a 50% (64-token) overlap lifts Recall@5 to 0.7917 and NDCG@5 to 0.7140, yet a 128-token window remains too narrow to hold multi-condition clauses intact.
- **Balanced chunks with half-window overlap (256 tokens + 128-token overlap, 50%)**: At zero overlap, boundary splits still forfeit roughly one-sixth of recall (Recall@5 = 0.8333, NDCG@5 = 0.6701). Adding 50% overlap keeps entire rules intact without absorbing neighboring appendices, achieving the sweet spot across all metrics: Recall@5 reaches 0.9583, MRR@5 hits 1.0000 (pinning primary evidence at rank 1 on every hit), and NDCG@5 peaks at 0.7651.
- **The giant-chunk noise-dilution trap (512 tokens)**: Doubling chunk size to 512 tokens pushes binary Recall@5 to 1.0000 simply by swallowing entire sections whole, but every chunk absorbs three or four adjacent postmortem appendices. That injected noise degrades passage purity and drags graded NDCG@5 sharply down to 0.4857 (at 0% overlap) and 0.5656 (at 50% overlap), while doubling prompt token costs (full six-way comparison in Table 7-2).

Table 7-2  OpsPilot Chunking Grid Search Across 24 Evaluation Queries

| Chunk Size (tokens) | Overlap (tokens / %) | Recall@5 | MRR@5 | NDCG@5 |
| :---: | :---: | :---: | :---: | :---: |
| 128 | 0 (0%) | 0.6667 | 0.6458 | 0.6636 |
| 128 | 64 (50%) | 0.7917 | 0.7083 | 0.7140 |
| 256 | 0 (0%) | 0.8333 | 0.8333 | 0.6701 |
| **256** | **128 (50%)** | **0.9583** | **1.0000** | **0.7651** |
| 512 | 0 (0%) | 1.0000 | 0.9444 | 0.4857 |
| 512 | 256 (50%) | 1.0000 | 1.0000 | 0.5656 |

Beyond fixed-window sweeps, two structural refinements consistently pay off and should be benchmarked on the exact same metrics: **structure-aware chunking** along Markdown headings or section delimiters so each chunk encapsulates one coherent rule, and **contextual augmentation**—prepending the parent document title and section hierarchy (for example, `[Doc: 2026 Master SLA | Section 1: Platinum Multi-Region Credit Caps]`) directly onto bare fragments like "Table 2: Credit Multipliers" prior to embedding so orphaned tables never lose their scope.

> **Architect's Field Notes: Before Shopping for a Bigger Embedding Model, Check Where Your Chunker Cuts the Text**
>
> When an internal RAG assistant misquotes company policy, teams instinctively reach for embedding leaderboards to swap vector models. In practice, the highest-leverage fix usually sits in plain sight inside your chunker and section headers: if an exception clause gets sliced off after a comma, no frontier embedding model can rescue the missing half left outside the context window; conversely, prepending a clear document-and-section breadcrumb onto an orphaned fee table makes even a lightweight BM25-plus-vector baseline hit the bullseye.

## 7.5 Evaluating Generation Quality and Context Swapping

Once retrieval reliably surfaces the right passages, evaluation shifts to how the LLM consumes them. Even with gold chunks sitting at rank 1, generation can fail along two orthogonal axes, each warranting its own binary LLM judge or deterministic check:

1. **Faithfulness (Groundedness)**: Does every factual claim in the answer rest strictly on the retrieved passages, rather than leaking parametric priors from pretraining? Common faithfulness failures include fabricating numbers absent from the text (hallucination), dropping explicit exception clauses (omission), and generalizing a narrow rule beyond its stated scope (distortion).
2. **Answer Relevance**: Does the response actually address what the user asked? An answer can be 100% faithful word-for-word to a retrieved passage yet completely unhelpful—for example, accurately reciting incident *response-time* SLAs from a retrieved table when the user asked for *billing credit* caps.

To test whether a generator genuinely obeys retrieved evidence rather than coasting on pretraining memory, Shankar and Husain highlight a sharp diagnostic experiment called **context swapping**: take a batch of queries the system normally answers correctly, deliberately replace the retrieved gold passages with counterfactual numbers or unrelated topics, and re-run the exact same queries. If the model's answers barely budge after all supporting evidence has been swapped out, it was never reading your context in the first place—it was reciting memorized priors.

Running context swapping across 20 OpsPilot SLA queries—replacing "30% maximum credit cap after 15 minutes of downtime" with counterfactual passages stating a "12% cap and DNS routing notes"—exposed a stark gap: under the loosely phrased v0.1 prompt, 7 out of 20 responses (35.0%) stayed completely unchanged, stubbornly reciting generic public-cloud "10% credit" priors (a true context-adherence rate of just 65.0%). Fixing that vulnerability required zero changes to the retriever; tightening the v0.2 generation prompt to state *"Answer strictly from the provided passages; if the passages lack sufficient evidence or conflict, output `INSUFFICIENT_CONTEXT` and never extrapolate from outside knowledge"* drove the ungrounded prior-recitation rate down to 0.0% (100.0% context adherence).

The entire RAG diagnostic discipline boils down to one three-part rule of thumb: **Stage 1 fights for recall** (keep decisive evidence inside the pool), **Stage 2 fights for rank** (keep primary evidence out of the middle trough), and **generation fights for grounding** (if swapping the docs does not change the answer, your prompt has no evidentiary teeth).

## 7.6 Common Pitfalls

- **Tracking only end-to-end QA accuracy**: Blending retrieval and generation into a single score hides whether regressions belong to the index or the prompt, while counting ungrounded lucky guesses as wins.
- **Over-trusting naive single-chunk synthetic benchmarks**: Overlooking lexical mirroring, non-unique gold passages across summary and appendix sections, and missing multi-hop coverage creates an illusion of 99% offline recall that collapses on live user phrasing.
- **Optimizing single-hit metrics on multi-hop tasks, or treating chunk size as an untouchable default**: Optimizing MRR on synthesis questions starves the second and third required passages; spending weeks comparing vector databases without sweeping chunk size and overlap leaves easy gains on the table.
- **Scoring fluency or reference similarity without checking evidentiary grounding**: A polished answer that contradicts or outruns the retrieved document defeats the entire purpose of RAG; pair faithfulness judges with periodic context-swapping audits.

> **Cross-Domain Patterns: Applying This Beyond OpsPilot**
>
> - **Enterprise Legal and Procurement Policy Agents**: Legal codes routinely pair broad general provisions with narrow addendum exceptions; tiny chunks sever the exception, while oversized chunks drag in repealed annexes. Prepend `[Statute | Effective Year | Section Path]` headers onto every chunk and use the three-step distractor recipe to test near-identical clauses across different effective years via NDCG@5.
> - **Financial Research and Multi-Hop Due-Diligence Agents**: Answering *"Compare the drivers of gross-margin inflection across two competitors over the past three fiscal years"* requires assembling evidence from multiple filings; single-hit MRR is misleading here, so anchor Stage 1 on Recall@10 and manually curate cross-document multi-hop queries that single-chunk synthesis misses.
> - **Dynamic E-Commerce Pricing and Promotion Support RAG**: Product prices and seasonal promo rules shift constantly, clashing with stale priors memorized in LLM weights. Run a pre-release context-swapping check that replaces promo discounts with unusual counterfactual numbers; any prompt that still recites last season's discount needs an explicit abstention contract.
>
> *Reference implementation: `examples/05_multiturn_rag_diagnostics.py` (two-stage RRF hybrid retrieval, chunking grid search, and counterfactual context-swapping suite).*

## 7.7 Summary

Evaluating a RAG system comes down to drawing a clean diagnostic boundary between finding documents and using them: protect Stage 1 coverage with Recall@k, sharpen Stage 2 ordering with MRR@k and full-corpus NDCG@k so decisive clauses escape the mid-context attention trough, treat chunk width, overlap, and section headers as tunable engineering parameters, and enforce evidentiary grounding through faithfulness judges and context swapping. Up to this point, however, external retrieval has remained a read-only lookup step. What changes when an agent can choose among dozens of live operational APIs, construct structured payloads, and execute irreversible state mutations such as restarting services or issuing customer refunds? Chapter 8 moves inside the multi-step control loop to evaluate tool use and complex agents.

## 7.8 Exercises

1. ★ Why does Stage 1 candidate retrieval prioritize Recall@k while Stage 2 reranking prioritizes NDCG@k? What distorted conclusion can arise if an engineer computes the ideal denominator IDCG@k using only the retrieved candidate subset rather than all relevant chunks in the corpus?
2. ★★ Suppose you are building a 50-query retrieval benchmark for an internal engineering standards wiki. Design one concrete example using the three-step distractor recipe (specifying target chunk A, lexically overlapping distractor chunk B, and the resulting discriminative question), and explain two structural blind spots that remain even after distractor hardening.
3. ★★ A customer-support RAG bot scores 90% accuracy on offline spot checks, yet a context-swapping test reveals that nearly 40% of its answers remain identical after the retrieved passages are replaced with counterfactual policies. What failure mode does this expose, and where in the pipeline should you fix it?
