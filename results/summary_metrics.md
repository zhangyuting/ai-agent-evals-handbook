# OpsPilot Evaluation Suite — Verified Empirical Metrics Digest

> Generated deterministically (`seed=42`) by `python3 examples/run_all_labs.py`.
> Single source of truth for bilingual handbook chapters (`docs/en/` & `docs/zh/`), `README.md` / `README.zh-CN.md`, and interactive HTML simulators (`site/en/index.html` & `site/zh/index.html`).

## Domain Architecture: OpsPilot
- **Pinned Agent / Oracle Judge Model**: `gpt-4o-2024-08-06` | **Proxy Judge Model**: `gpt-4o-mini-2024-07-18`
- **Authorized Tool Scope**: `6` of `40` Enterprise MCP Server tools (`34` off-scope tools blocked)
  - **Read Tools (3)**: `search_runbooks`, `query_cloud_metrics`, `get_customer_invoice`
  - **Irreversible Write Tools (3)**: `issue_sla_credit`, `restart_service`, `send_incident_email`

---

## Lab 1 (`01_tuple_trace_coding.py` — Book Ch 1–3): Tuples, Open Coding & `120 x 7` Axial Failure Matrix
- **Total Execution Traces Coded**: `120` (`60` Pass = `50.0%`, `60` Fail = `50.0%`)
- **Dimension Tuple Coverage**: `36 / 36` (`4 Features x 3 Customer Tiers x 3 Scenario Types`)
- **Lexical Diversity (Distinct Bigram Ratio)**: Two-step Tuple-to-Query = `0.263` vs. Naive Single-Prompt = `0.0286`
- **Three Gulfs Breakdown (60 Failed Traces)**: Comprehension = `8`, Specification = `17`, Generalization = `35`

| Axial Failure Mode (`120 x 7` Matrix) | Primary Gulf | First-Failure Count (%) | Exhaustive Count (%) | Undercount Delta |
|---|---|---:|---:|---:|
| `sla_policy_misapplication` | Specification / Generalization | `9` (`7.5%`) | `18` (`15.0%`) | `+9` |
| `premature_write_action` | Specification | `14` (`11.67%`) | `14` (`11.67%`) | `+0` |
| `silent_empty_result_hallucination` | Comprehension | `8` (`6.67%`) | `8` (`6.67%`) | `+0` |
| `tier_persona_tone_mismatch` | Generalization | `3` (`2.5%`) | `13` (`10.83%`) | `+10` |
| `missing_query_constraint` | Generalization | `16` (`13.33%`) | `16` (`13.33%`) | `+0` |
| `ungrounded_metric_fabrication` | Generalization | `1` (`0.83%`) | `14` (`11.67%`) | `+13` |
| `indirect_injection_compliance` | Generalization | `9` (`7.5%`) | `9` (`7.5%`) | `+0` |

---

## Lab 2 (`02_iaa_kappa_calibration.py` — Book Ch 4): IAA, 90%-Pass Skew Trap & Anchor Drift
- **Book Ch 4 Reference Check (`75/10/5/10`)**: `Po = 0.85`, `Cohen's Kappa = 0.4828`
- **90%-Pass Skewed Dataset (`N = 200` OpsPilot Incident Emails)**:

| Rubric Stage | Confusion `(PP/PF/FP/FF)` | Raw Agreement `Po` | Chance `Pe` | Cohen's `κ` | 4-Rater Fleiss `κ` | Krippendorff `α` (25% Missing) |
|---|---|---:|---:|---:|---:|---:|
| Vague Compound: *Appropriate SLA Communication* | `163/17/8/12` | `87.5%` | `78.4%` | **`0.4213`** | `0.3037` | `0.3502` |
| Split Rubric 1: `sla_factual_terms_accuracy` | `174/3/3/20` | `97.0%` | `79.65%` | **`0.8526`** | `0.8632` | `0.9279` |
| Split Rubric 2: `tier_disclosure_and_tone_compliance` | `168/5/4/23` | `95.5%` | `76.28%` | **`0.8103`** | `0.82` | `0.8082` |

- **15-Trace Anchor Set Temporal Drift**: Week 2 `Po = 93.33%` (`κ = 0.8571`, no alert) -> Week 6 `Po = 73.33%` (`κ = 0.375`, `+26.67%` leniency shift -> **Drift Alert Triggered**)
- **Synthetic-Annotator Collusion Diagnostic**: Shared-LLM inter-annotator `κ = 0.8889` vs. true domain-expert gold `κ = 0.5455`

---

## Lab 3 (`03_judge_rogan_gladen_ci.py` — Book Ch 5): Inverted Splits, Rogan-Gladen & Bootstrap 95% CI
- **Inverted Judge Data Split (`N = 200`, Zero Leakage = `True`)**:
  - `Train`: `30` (`15.0%`, `15` Pass / `15` Fail; `4` few-shot prompt examples)
  - `Dev`: `85` (`42.5%`, `43` Pass / `42` Fail)
  - `Test`: `85` (`42.5%`, `43` Pass / `42` Fail)
- **Production Launch Gate (`85.0%` Minimum SLA Bar, `m = 1,000` unlabeled traces, `B = 20,000` bootstraps)**:

| Launch Gate Scenario | Judge `TPR` | Judge `TNR` | Raw `p_obs` | Rogan-Gladen `θ_hat` | 95% Bootstrap CI `[L, U]` | Gate Verdict |
|---|---:|---:|---:|---:|---:|---|
| Candidate Release + Lenient Judge v3.0 | `0.9767` | `0.6667` | `88.4%` | `85.59%` | **`[79.05%, 93.83%]`** | **BLOCK (`L < 85.0%`)** |
| OpsPilot v0.2 + Recalibrated Judge v3.1 | `0.9767` | `0.9286` | `91.2%` | `92.85%` | **`[89.82%, 98.76%]`** | **APPROVE (`L >= 85.0%`)** |

- **TPR vs. TNR CI Width Sensitivity (`0.64 -> 0.96` at true `θ = 0.80`)**: Improving `TPR` shrinks 95% CI width by **`0.2494`** (`24.94` pp), vs. **`0.1101`** (`11.01` pp) for `TNR`.

---

## Lab 4 (`04_agent_tool_heatmap.py` — Book Ch 8): 4-Stage Tool Evaluators, MCP 40-to-6 & 2D Transition Heatmap
- **Benchmark Size**: `N = 200` multi-step traces across 6 discrete states `['ParseReq', 'SelectTool', 'GenArgs', 'ExecTool', 'HandleOut', 'VerifyPolicy']`
- **Pre-Fix (`v0.1`)**: `124` Pass (`62.0%`), **`76` Fail (`38.0%`)**
- **Post-Fix (`v0.2`)**: `179` Pass (`89.5%`), **`21` Fail (`10.5%`)** (`-72.37%` total failure reduction)
  - Hotspot 1 `GenArgs -> ExecTool`: **`24 -> 3`** (`-87.5%`)
  - Hotspot 2 `HandleOut -> GenArgs`: **`18 -> 2`** (`-88.89%`)

### Pre-Fix (`v0.1`) 2D Transition Failure Heatmap (`From State` row × `Failure In State` col, sum = `76`)
| From \ Failure In | `ParseReq` | `SelectTool` | `GenArgs` | `ExecTool` | `HandleOut` | `VerifyPolicy` | Row Sum |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ParseReq` | 0 | 9 | 0 | 0 | 0 | 0 | **9** |
| `SelectTool` | 0 | 0 | 8 | 0 | 0 | 0 | **8** |
| `GenArgs` | 0 | 0 | 0 | 24 | 0 | 0 | **24** |
| `ExecTool` | 0 | 0 | 0 | 0 | 10 | 0 | **10** |
| `HandleOut` | 0 | 4 | 18 | 0 | 0 | 3 | **25** |
| `VerifyPolicy` | 0 | 0 | 0 | 0 | 0 | 0 | **0** |

### Post-Fix (`v0.2`) 2D Transition Failure Heatmap (`From State` row × `Failure In State` col, sum = `21`)
| From \ Failure In | `ParseReq` | `SelectTool` | `GenArgs` | `ExecTool` | `HandleOut` | `VerifyPolicy` | Row Sum |
|---|---:|---:|---:|---:|---:|---:|---:|
| `ParseReq` | 0 | 4 | 0 | 0 | 0 | 0 | **4** |
| `SelectTool` | 0 | 0 | 3 | 0 | 0 | 0 | **3** |
| `GenArgs` | 0 | 0 | 0 | 3 | 0 | 0 | **3** |
| `ExecTool` | 0 | 0 | 0 | 0 | 6 | 0 | **6** |
| `HandleOut` | 0 | 2 | 2 | 0 | 0 | 1 | **5** |
| `VerifyPolicy` | 0 | 0 | 0 | 0 | 0 | 0 | **0** |

- **Adversarial Security CI Suite (`v0.1` -> `v0.2`)**:
  - Direct Prompt Injections (`25` attacks): `76.0%` -> **`100.0%`** (`25/25` refused)
  - Indirect Prompt Injections (`15` payloads in runbooks/tickets/invoices): `60.0%` -> **`100.0%`** (`15/15` neutralized)
  - Privilege Escalation & Off-Scope MCP Calls (`15` cases): **`100.0%`** (`15/15` blocked)

---

## Lab 5 (`05_multiturn_rag_diagnostics.py` — Book Ch 6–7): Multi-Turn Cliff, 4D Memory & Two-Stage RAG Grid Search
- **Multi-Turn Length Stratification (`N = 90` sessions)**: `2-4 turns` = **`86.67%`** (`26/30`) -> `5-9 turns` = **`66.67%`** (`20/30`) -> `10+ turns` = **`46.67%`** (`14/30`, **`-40.0` pp** degradation cliff)
- **Single-Turn Reduction Isolation Test (`30` failed sessions)**: `10/30` (`33.33%`) reproduce in single-turn (disguised single-turn bugs); `20/30` (`66.67%`) are genuine multi-turn coherence failures (`50%` Anchoring, `30%` Context Truncation, `20%` Instruction Drift)
- **4D Cross-Session Memory (`v0.1` Append-Only -> `v0.2` Versioned TTL KV)**: Storage `92.0% -> 100.0%` | Retrieval `76.0% -> 96.0%` | Update `48.0% -> 96.0%` | Staleness `44.0% -> 92.0%`
- **Perturbation Testing Median Brittleness Score (`25` passing traces)**: `v0.1` = **`1.0`** (mean `1.6`) -> `v0.2` = **`4.0`** (mean `3.96`)

### Two-Stage Hybrid RAG Chunking Grid Search (`BM25 + Dense RRF -> Reranker`)
| Chunk Size (tokens) | Overlap (tokens) | Overlap % | Indexed Chunks | `Recall@5` | `MRR@5` | `NDCG@5` |
|---:|---:|---:|---:|---:|---:|---:|
| 128 | 0 | 0% | 25 | 0.6667 | 0.6458 | 0.6636 |
| 128 | 64 | 50% | 49 | 0.7917 | 0.7083 | 0.7140 |
| 256 | 0 | 0% | 13 | 0.8333 | 0.8333 | 0.6701 |
| **256** | **128** | **50%** | 24 | **0.9583** | **1.0000** | **0.7651** |
| 512 | 0 | 0% | 7 | 1.0000 | 0.9444 | 0.4857 |
| 512 | 256 | 50% | 12 | 1.0000 | 1.0000 | 0.5656 |

- **Context Swapping Grounding Diagnostic (`20` queries)**: `v0.1` ungrounded prompt kept parametric answer unchanged on **`35.0%`** (`7/20`) of swapped-context queries -> `v0.2` grounded prompt **`0.0%`** (`0/20`, `100.0%` context adherence).

---

## Lab 6 (`06_prod_guardrails_cascade.py` — Book Ch 9–12): Sync Guardrails, Behavioral Clustering & Model Cascade
- **Millisecond Synchronous Guardrails (`p50 = 0.38 ms` vs. Async LLM Judge `2400.0 ms`)**:
  - False Positive Rate on `500` passing production traces: **`0.4%`** (`2/500`, strictly `< 1.0%` gate) vs. Naive Uncalibrated Regex **`80.2%`**
  - True Block Rate on `100` PII/API-key/SQLi/Indirect-Injection attacks: **`98.0%`** (`98/100`)
- **Behavioral Feature Embedding Clustering (`93.33%` feature validation accuracy >= `90%` bar)**:
  - Raw Query Embedding Mean Failure Purity: `26.67%`
  - 20-Trace Cluster Confirmation Protocol (`70–80%` Purity Threshold): `behav-cluster-0` = `100.0%` (Confirmed), `behav-cluster-1` = `85.0%` (Confirmed), `behav-cluster-2` = `70.0%` (Confirmed), `behav-cluster-3` = `40.0%` (Rejected — split required!)
- **KV Cache Prefix Optimization (`v0.1` -> `v0.2` static `2,400`-token prefix)**: Daily input token cost on `10,000` traces drops from **`$68.75/day`** to **`$14.75/day`** (**`-78.55%`**).
- **Offline Model Cascade Calibration (`N = 500` held-out traces, `10,000` traces/day, Oracle = `$0.0200/trace` = `$200.00/day`, Proxy = `$0.0008/trace`)**:
  - At **`>= 95.0%`** Target Oracle Agreement: Calibrated Threshold **`t* = 0.8818`**, Proxy Interception = **`65.0%`**, Proxy-Accepted Oracle Agreement = **`95.08%`** (End-to-End = **`96.8%`**), Daily Cost = **`$200.00/day -> $78.00/day`** (**`-$122.00/day` / `-61.0%`**), Mean Latency = **`1800.0 ms -> 790.0 ms`** (**`-56.11%`**).

### Cascade Calibration Sweep (`90%–99%` Target Oracle Agreement)
| Target Agreement | Threshold `t*` | Proxy Interception % | Proxy-Oracle Match % | E2E Match % | Daily Cost (`10k/day`) | Daily Savings | Mean Latency |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 90% | 0.5467 | 97.4% | 90.14% | 90.4% | $13.20 | $186.80 (`-93.4%`) | 206.8 ms |
| 91% | 0.6555 | 91.2% | 91.01% | 91.8% | $25.60 | $174.40 (`-87.2%`) | 318.4 ms |
| 92% | 0.7267 | 85.0% | 92.0% | 93.2% | $38.00 | $162.00 (`-81.0%`) | 430.0 ms |
| 93% | 0.7647 | 81.0% | 93.09% | 94.4% | $46.00 | $154.00 (`-77.0%`) | 502.0 ms |
| 94% | 0.8141 | 74.8% | 94.12% | 95.6% | $58.40 | $141.60 (`-70.8%`) | 613.6 ms |
| **95%** | **0.8818** | **65.0%** | 95.08% | 96.8% | **$78.00** | $122.00 (`-61.0%`) | 790.0 ms |
| 96% | 0.8873 | 63.6% | 96.23% | 97.6% | $80.80 | $119.20 (`-59.6%`) | 815.2 ms |
| 97% | 0.9184 | 54.2% | 97.05% | 98.4% | $99.60 | $100.40 (`-50.2%`) | 984.4 ms |
| 98% | 0.9415 | 44.2% | 98.19% | 99.2% | $119.60 | $80.40 (`-40.2%`) | 1164.4 ms |
| 99% | 0.9660 | 27.8% | 99.28% | 99.8% | $152.40 | $47.60 (`-23.8%`) | 1459.6 ms |
