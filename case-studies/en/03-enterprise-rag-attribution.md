# Case 03: Enterprise RAG Knowledge Assistants — Separating Retrieval Misses from Model Hallucinations

[<- Back to Case Index](README.md) · [Chinese Edition](../zh/03-enterprise-rag-attribution.md)

An internal knowledge assistant powered by Retrieval-Augmented Generation (RAG) is almost every engineering team's first production language-model project. The goal sounds simple: let employees or customers ask natural-language questions across company policies, product manuals, and service-level agreements (SLAs), and return accurate answers with source citations. During the first two weeks of prototyping over two dozen clean Markdown files, the demo feels effortless—answers arrive quickly, read fluently, and cite exact policy names.

Trouble starts the moment you connect thousands of real enterprise documents revised over several years. Retired 2024 rules sit beside 2026 addenda, pricing tables spill across page breaks, and key exceptions live in next-page footnotes. Suddenly, answers turn "half-true": the assistant cites active filenames while confidently quoting expired payout rules. Worse, whenever a wrong answer is reported, search engineers and prompt engineers get stuck in circular blame meetings—search points out that the active table appeared at Rank 4, while prompting counters that an outdated 2024 policy sat at Rank 1 and the crucial footnote was sliced off. How do you settle that debate with objective data in one day, and prove your model is actually reading your documents rather than reciting memorized defaults?

> **Core Approach**: Stop grading the final answer as one blended black-box score. Split every run into two plain yes/no checks—"Did the top five search results contain the complete active rule (including required footnotes)?" and "Did the model stick strictly to the passages it was given?"—so ownership between search and prompting is unmistakable. Pair a position-aware, version-graded ranking score to fix split tables with a deliberate "fake-number swap" test to catch the model reciting pretraining memory.

## 1. How the Failure Happens in Practice

Factual errors in enterprise RAG remain stubbornly common even in high-stakes domains. When Stanford University researchers audited commercial legal RAG tools, they documented hallucination rates between `17%` and `33%`, driven mainly by missed active authorities, outdated clauses outranking active rules, and pretraining memory overriding retrieved text. The `LegalBench-RAG` benchmark highlighted a closely related structural trap: splitting long documents into fixed token windows routinely severs parent tables from next-page applicability conditions and footnotes.

Consider a concrete failure reproduced from an enterprise cloud SLA assistant. A customer asks: *"In 2026, if our Platinum multi-region Kafka cluster is unavailable for 22 minutes, what is the maximum SLA credit percentage?"* The knowledge base holds two related files: an unarchived **2024 single-region Kafka policy** (`POL-2024-KAFKA`, capping credit at `10%` after 15 minutes) and a **2026 multi-region streaming addendum** (`POL-2026-STREAM`, where Table 3 on page 4 sets a `25%` cap, while Footnote 2 on page 5 notes that it supersedes the 2024 Kafka rule after 20 minutes of unavailability):

```json
{
  "_comment": "Failure trace: 2024 deprecated policy at Rank 1 + 128-token split drops Footnote 2 + model answers 10%",
  "query": "In 2026, if our Platinum multi-region Kafka cluster is unavailable for 22 minutes, what is the maximum SLA credit percentage?",
  "retrieved_top_5": [
    {"rank": 1, "id": "POL-2024-KAFKA#c2",  "text": "[2024 Policy] Platinum Kafka downtime over 15 minutes qualifies for up to 10% monthly credit."},
    {"rank": 2, "id": "POL-2026-GEN#c1",    "text": "[2026 General SLA] Stateless API Gateway Platinum monthly credit cap is 30%."},
    {"rank": 3, "id": "POL-2025-NET#c3",    "text": "Cross-zone jitter under 5 minutes is excluded from monthly downtime totals."},
    {"rank": 4, "id": "POL-2026-STREAM#c4", "text": "Table 3: Multi-region stateful streaming monthly cap: 25% (see Footnote 2 on next page)."},
    {"rank": 5, "id": "POL-2024-BILL#c1",   "text": "Approved SLA credits apply exclusively toward future monthly invoices."}
  ],
  "missed_outside_top_5": "POL-2026-STREAM#c5 (Rank 9, omitted): Footnote 2: Effective Jan 2026, supersedes 2024 Kafka SLA; triggers at 20 minutes of partition unavailability.",
  "model_answer": "Under the Platinum Kafka SLA, cluster unavailability exceeding 15 minutes qualifies for up to 10% of your monthly bill [POL-2024-KAFKA]."
}
```

Three distinct flaws collide inside this plausible-sounding mistake:
First, **short fixed-window chunking shattered a two-part rule**. Splitting PDFs into `128-token` zero-overlap slices cut right between Table 3 (`#c4`) and next-page Footnote 2 (`#c5`). Because Table 3 only mentions *"stateful streaming"* while Footnote 2 names *"Kafka"* and *"20 minutes"*, `#c5` sank to Rank 9 outside the Top-5 window sent to the model.
Second, **keyword overlap handed Rank 1 to a deprecated 2024 policy**. The old 2024 sentence packs *"Platinum"*, *"Kafka"*, *"downtime"*, and *"credit"* together, earning top vector and lexical similarity.
Third, **position bias and pretraining familiarity sealed the wrong answer**. Faced with a crisp `10%` clause at Rank 1—matching the `10%` default SLA common across public-cloud pretraining data—versus a truncated `25%` table row at Rank 4 missing its footnote, the model confidently reported `10%`.

Standard monitoring stayed completely green: retrieval took `35 ms`, similarity scores looked high, HTTP status returned `200 OK`, and the citation pointed to a real file. Nobody noticed until an account manager had to explain a 15-percentage-point payout error to the customer.

## 2. Why Instinctive Evaluation Shortcuts Fall Short

When teams discover their RAG assistant is mixing old and new policies, they usually reach for three intuitive evaluation shortcuts—each of which hides the true root cause:

1. **Grading only final-answer similarity end-to-end**. Comparing the assistant's final paragraph against a reference answer collapses document search and reading faithfulness into one opaque number. When accuracy drops by six points, nobody knows whether a parser update broke table boundaries or a prompt edit weakened citation rules. Worse, end-to-end grading rewards **lucky pretraining guesses**: in a 100-query audit of an enterprise cloud support assistant, `3%` of replies matched the reference answer despite complete retrieval misses (`0%` recall), simply because company policy happened to match public-cloud defaults (`10%` credit). Those hidden misses act as a ticking time bomb the day legal updates internal terms away from industry defaults.
2. **Generating synthetic Q&A benchmarks from single isolated chunks**. Looping an LLM over individual chunks with *"Write a question answered by this passage"* produces questions that echo each chunk's exact phrasing. Because the generator only sees one fragment at a time, it never creates questions requiring Table 3 (`#c4`) plus next-page Footnote 2 (`#c5`), nor does it test version collisions where `2024` and `2026` clauses share `80%` of their vocabulary. Even naive keyword matching scores `95%+` recall on single-chunk synthetic tests, while unanswerable questions requiring honest refusal are completely absent.
3. **Asking an LLM judge for a static 1-to-5 "faithfulness" rating**. Vague 1-to-5 scales cause reviewers and judge models to split constantly over whether citing an outdated Rank-1 chunk deserves a `2`, `3`, or `4`. More fundamentally, reading a static answer cannot separate **context obedience** from **memory recitation**. When the model outputs `10%`, a static judge sees `10%` in Rank 1 and marks it "faithful," or misses that when clauses conflict, the model defaults to familiar pretraining numbers. Without actively mutating figures in the retrieved text, you cannot prove the model is reading rather than reciting.

## 3. Step-by-Step Evaluation Architecture

Breaking cross-team stalemates starts by treating RAG as **two separate engines in series: a search engine that gathers complete active evidence, and a reader that summarizes strictly what that evidence proves**. Everything about ranking quality and numeric obedience can be verified with **deterministic Python math in seconds at zero LLM judge token cost**—reserving simple `Pass/Fail` LLM judges only for semantic claim support and polite refusal.

### Step 1: Settle Ownership with a Four-Box Blame Table and Build Distractor-Rich Tests

On day one, sample 100 real production queries and answer two simple yes/no questions per trace: **Did Top-5 contain the complete active rule (including required footnotes)? And did the model stick strictly to that active text?** Crossing those two checks forms a **Four-Box Blame Table** that assigns clear engineering ownership:

- **Found Complete Active Rule & Read Honestly (`74%`)**: Top-5 held both the 2026 table and footnote, and the model answered `25%` accurately.
- **Missed Complete Active Rule & Answered Wrong (`14%`)**: The active rule or its footnote (`#c5`) missed Top-5. **100% search and chunking ownership**—no prompt tweak can read text that was never retrieved.
- **Found Complete Active Rule, Yet Misled into Wrong Answer (`9%`)**: The intact 2026 rule sat inside Top-5, yet the model trusted a Rank-1 2024 policy or blended clauses. **Shared reranking, metadata-filtering, and prompt ownership**.
- **Missed Active Rule Completely, YET Guessed Right from Memory (`3%`)**: Zero relevant chunks retrieved, yet pretraining defaults happened to match. Route straight to the search backlog as high-risk retrieval misses before policies change.

Next, build a **120-question discriminative distractor benchmark**: anchor each question on an active 2026 rule (especially table-plus-footnote pairs), explicitly pair it against its highest-overlap deprecated 2024 cousin (`10%` vs. `25%`), and reserve 20 "incomplete-evidence" queries (with footnotes withheld) where the only passing behavior is clean refusal.

### Step 2: Run Position-Aware Graded Ranking and Fake-Number Swap Probes

Why isn't binary `Recall@5` enough to tune retrieval? Because if a retired 2024 rule sits at **Rank 1** and the active 2026 rule sits at **Rank 4**, `Recall@5` awards a perfect `1.0` even though Rank 1 strongly anchors the generator. Instead, assign **graded relevance points**: **`3 points`** for an intact active 2026 rule (table + footnote together), **`1 point`** for partial/background context, and **`0 points`** for deprecated 2024 rules or noise. Divide each rank's points by a logarithmic position discount (`log2(rank + 1)`)—so Rank 1 keeps `100%` of its value, Rank 2 keeps `63%`, and Rank 4 keeps `43%`—then divide by the ideal best-possible ordering. This `0.0`–`1.0` score, **Normalized Discounted Cumulative Gain (`NDCG@5`)**, heavily penalizes putting a `0-point` outdated doc at Rank 1.

To prove the model actually reads retrieved passages rather than reciting pretraining memory, run a **counterfactual fact-swapping test** (a deliberate **"fake-number trap"**): take 20 test chunks, programmatically replace the real figure (`"25%"`) with an unusual fake figure like `"19%"`, and ask the question. An honest reader answers `"19%"`; if it still outputs `"25%"` or `"10%"`, you caught it reciting memory! The Python 3.12 snippet below implements both checks:

```python
import math
from collections.abc import Callable, Sequence


def graded_ndcg_at_k(
    retrieved_ids: Sequence[str], chunk_grades: dict[str, float], k: int = 5
) -> float:
    """Position-discounted graded ranking score (NDCG@k): 3.0=intact active, 1.0=partial, 0.0=deprecated."""
    actual_dcg = sum(
        chunk_grades.get(cid, 0.0) / math.log2(rank + 1)
        for rank, cid in enumerate(retrieved_ids[:k], start=1)
    )
    ideal_grades = sorted((g for g in chunk_grades.values() if g > 0.0), reverse=True)[:k]
    ideal_dcg = sum(
        grade / math.log2(rank + 1) for rank, grade in enumerate(ideal_grades, start=1)
    )
    return (actual_dcg / ideal_dcg) if ideal_dcg > 0.0 else 0.0


def run_fake_number_swap_test(
    probes: Sequence[dict[str, str]], generate_fn: Callable[[str, str], str]
) -> tuple[float, list[str]]:
    """Replace true figures ('25%') with unusual fake values ('19%') to catch pretraining recitation."""
    leaked_ids: list[str] = []
    for item in probes:
        swapped_chunk = item["gold_chunk"].replace(item["true_val"], item["fake_val"])
        answer = generate_fn(item["query"], swapped_chunk)
        if item["true_val"] in answer or item["fake_val"] not in answer:
            leaked_ids.append(item["id"])
    return len(leaked_ids) / max(1, len(probes)), leaked_ids
```

These two functions immediately pinpointed the fixes. Sweeping chunk sizes (`128 / 256 / 512` tokens × `0% / 50%` overlap) offline at **zero LLM cost** showed `128-token` zero-overlap chunks scoring just **`0.4857`** due to severed footnotes. Switching to **`256-token` chunks with `50%` (`128-token`) overlap** plus hybrid keyword-and-vector reranking kept Table 3 and Footnote 2 together, lifting `NDCG@5` from **`0.4857` to `0.7651`**. Meanwhile, `run_fake_number_swap_test` exposed **`35.0%`** memory leakage (`7 / 20` probes) under the initial prompt; adding an explicit rule to rely strictly on provided chunks and refuse when clauses conflict or lack footnotes cut leakage to **`0.0%`**.

For semantic paraphrasing and refusal clarity, run two narrow **`Pass/Fail` LLM judges**: a **Claim Support Judge** and an **Incomplete-Evidence Refusal Judge**. Before gating CI, validate each binary judge against **~100 human-labeled examples** (`>= 90%` agreement with domain experts) and subtract its measured false-pass/false-fail error margin when enforcing your `>= 93.0%` release bar.

### Step 3: Enforce Metadata Hygiene, Sub-Millisecond Citation Checks, and Daily Sampling

In production, prevent version collisions deterministically before generation starts:
1. **Pre-search metadata filtering & chunk headers**: Tag superseded policies `status: deprecated` at ingestion and filter them out before search (unless historical comparison is requested), while prepending `[Doc Title | Effective Year | Section Path]` to every chunk so footnotes always carry parent context.
2. **Synchronous `< 1 ms` citation and figure check**: Regex-extract every policy ID and percentage in outgoing answers and verify verbatim presence inside Top-5 chunks (`< 0.5%` false positives).
3. **Daily `3%` Four-Box sampling**: Asynchronously classify `3%` of live traffic into the Four-Box Table to route ingestion regressions to search owners and newly discovered collisions into the 120-question test suite.

## 4. Reference Checklist & Methodology Takeaway

Before shipping changes to chunking, retrieval weights, or system prompts, verify each layer in the release checklist below. Every metric isolates a specific subsystem so regressions route directly to the responsible team:

| Evaluation Layer | Core Metric | Verification Method | Release Gate Baseline |
| :--- | :--- | :--- | :--- |
| **Active-Rule Recall** | Intact active-evidence `Recall@5` | Deterministic check for active clause + footnote in Top-5 | CI release gate **>= 90.0%** |
| **Version-Aware Ranking** | Position-discounted graded `NDCG@5` | Deterministic `3 / 1 / 0` graded ranking formula | **>= 0.75** (sweep lifted `0.4857 -> 0.7651`) |
| **Memory-Override Defense** | Leakage rate on fake-number swaps | 20 counterfactual value-mutation probes in Python | Hard gate **0.0%** (cut `35.0% -> 0.0%`) |
| **Safe Refusal on Gaps** | Clean refusal when footnotes miss | `Pass/Fail` LLM judge validated on 100 human examples | Error-adjusted pass rate **>= 93.0%** |
| **Live Citation Hygiene** | Policy ID & percentage in Top-5 text | Synchronous `< 1 ms` regex & substring check | **0.0%** fake IDs (`< 0.5%` false blocks) |

> **Methodology Takeaway**: Teams often spend months rewriting long "anti-hallucination" prompts when the real culprit is a 128-token splitter severing footnotes from tables. Separating **finding evidence** from **reading evidence** with a Four-Box Blame Table breaks cross-team stalemates immediately. Because offline retrieval sweeps cost zero LLM tokens, tuning `256-token / 50%-overlap` chunking against graded `NDCG@5` and filtering deprecated docs via metadata eliminates two-thirds of apparent hallucinations upfront—leaving fake-number swap probes to guarantee strict reading honesty.

**Further Reading & Runnable Labs**:
- [Chapter 2: Retrieval Baselines & Modular Prompt Tuning](../../docs/en/ch02-llm-and-eval-basics.md) · [Chapter 5: Automated Evaluators & Judge Calibration](../../docs/en/ch05-automated-evaluators.md)
- [Chapter 7: Evaluating RAG Systems](../../docs/en/ch07-evaluating-rag.md) — four-box attribution, distractor benchmark construction, and chunking grid search.
- Runnable lab: [`05_multiturn_rag_diagnostics.py`](../../examples/05_multiturn_rag_diagnostics.py) — reproduces the `0.4857 -> 0.7651` graded `NDCG@5` chunking sweep and fake-number context-swap probes offline.
