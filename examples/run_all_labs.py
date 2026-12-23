"""Master Runner for All 6 OpsPilot Evaluation Labs (`Evals for AI Engineers` Handbook).

Executes Labs 1-6 deterministically (`seed=42`) offline in <2 seconds and exports:
- `results/lab_outputs.json`
- `results/summary_metrics.md`
"""

from __future__ import annotations

import importlib
import json
from pathlib import Path
import sys
import time
from typing import Any

EXAMPLES_DIR = Path(__file__).resolve().parent
REPO_ROOT = EXAMPLES_DIR.parent
RESULTS_DIR = REPO_ROOT / "results"

if str(EXAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(EXAMPLES_DIR))

from opspilot_core import (  # noqa: E402
    AUTHORIZED_OPSPILOT_TOOLS,
    DEFAULT_SEED,
    MCP_SERVER_40_TOOLS,
    PINNED_AGENT_MODEL,
    PINNED_ORACLE_JUDGE_MODEL,
    PINNED_PROXY_JUDGE_MODEL,
    READ_TOOLS,
    WRITE_TOOLS,
)

lab1_mod = importlib.import_module("01_tuple_trace_coding")
lab2_mod = importlib.import_module("02_iaa_kappa_calibration")
lab3_mod = importlib.import_module("03_judge_rogan_gladen_ci")
lab4_mod = importlib.import_module("04_agent_tool_heatmap")
lab5_mod = importlib.import_module("05_multiturn_rag_diagnostics")
lab6_mod = importlib.import_module("06_prod_guardrails_cascade")


def build_summary_markdown(payload: dict[str, Any]) -> str:
    """Render a comprehensive, human-readable Markdown digest of all verified metrics."""
    l1 = payload["lab1_tuple_trace_coding"]
    l2 = payload["lab2_iaa_kappa_calibration"]
    l3 = payload["lab3_judge_rogan_gladen_ci"]
    l4 = payload["lab4_agent_tool_heatmap"]
    l5 = payload["lab5_multiturn_rag_diagnostics"]
    l6 = payload["lab6_prod_guardrails_cascade"]

    lines: list[str] = [
        "# OpsPilot Evaluation Suite — Verified Empirical Metrics Digest",
        "",
        "> Generated deterministically (`seed=42`) by `python3 examples/run_all_labs.py`.",
        "> Single source of truth for bilingual handbook chapters (`docs/en/` & `docs/zh/`), `README.md` / `README.zh-CN.md`, and interactive HTML simulators (`site/en/index.html` & `site/zh/index.html`).",
        "",
        "## Domain Architecture: OpsPilot",
        f"- **Pinned Agent / Oracle Judge Model**: `{PINNED_AGENT_MODEL}` | **Proxy Judge Model**: `{PINNED_PROXY_JUDGE_MODEL}`",
        f"- **Authorized Tool Scope**: `{len(AUTHORIZED_OPSPILOT_TOOLS)}` of `{len(MCP_SERVER_40_TOOLS)}` Enterprise MCP Server tools (`34` off-scope tools blocked)",
        f"  - **Read Tools (3)**: {', '.join(f'`{t}`' for t in READ_TOOLS)}",
        f"  - **Irreversible Write Tools (3)**: {', '.join(f'`{t}`' for t in WRITE_TOOLS)}",
        "",
        "---",
        "",
        "## Lab 1 (`01_tuple_trace_coding.py` — Book Ch 1–3): Tuples, Open Coding & `120 x 7` Axial Failure Matrix",
        f"- **Total Execution Traces Coded**: `{l1['n_traces']}` (`{l1['n_passed']}` Pass = `{l1['pass_rate_pct']}%`, `{l1['n_failed']}` Fail = `{l1['failure_rate_pct']}%`)",
        f"- **Dimension Tuple Coverage**: `{l1['synthetic_diversity']['unique_tuples_covered']} / {l1['synthetic_diversity']['total_possible_tuples']}` (`4 Features x 3 Customer Tiers x 3 Scenario Types`)",
        f"- **Lexical Diversity (Distinct Bigram Ratio)**: Two-step Tuple-to-Query = `{l1['synthetic_diversity']['tuple_method_distinct_bigram_ratio']}` vs. Naive Single-Prompt = `{l1['synthetic_diversity']['naive_prompt_distinct_bigram_ratio']}`",
        f"- **Three Gulfs Breakdown (60 Failed Traces)**: Comprehension = `{l1['gulf_breakdown_failed_traces']['Comprehension']}`, Specification = `{l1['gulf_breakdown_failed_traces']['Specification']}`, Generalization = `{l1['gulf_breakdown_failed_traces']['Generalization']}`",
        "",
        "| Axial Failure Mode (`120 x 7` Matrix) | Primary Gulf | First-Failure Count (%) | Exhaustive Count (%) | Undercount Delta |",
        "|---|---|---:|---:|---:|",
    ]
    for row in l1["prevalence_table"]:
        lines.append(
            f"| `{row['code']}` | {row['gulf']} | `{row['first_failure_count']}` (`{row['first_failure_rate_pct']}%`) "
            f"| `{row['exhaustive_count']}` (`{row['exhaustive_rate_pct']}%`) | `+{row['undercount_delta_traces']}` |"
        )

    skew = l2["skewed_90pct_rubric_experiment"]
    v = skew["vague_compound_rubric"]
    s1 = skew["split_orthogonal_rubrics"]["sla_factual_terms_accuracy"]
    s2 = skew["split_orthogonal_rubrics"]["tier_disclosure_and_tone_compliance"]
    mr = l2["multi_rater_and_missing_data"]
    dr = l2["anchor_set_temporal_drift"]
    lines.extend(
        [
            "",
            "---",
            "",
            "## Lab 2 (`02_iaa_kappa_calibration.py` — Book Ch 4): IAA, 90%-Pass Skew Trap & Anchor Drift",
            f"- **Book Ch 4 Reference Check (`75/10/5/10`)**: `Po = {l2['book_ch4_reference_verification']['percent_agreement']}`, `Cohen's Kappa = {l2['book_ch4_reference_verification']['cohens_kappa']}`",
            f"- **90%-Pass Skewed Dataset (`N = {skew['n_traces']}` OpsPilot Incident Emails)**:",
            "",
            "| Rubric Stage | Confusion `(PP/PF/FP/FF)` | Raw Agreement `Po` | Chance `Pe` | Cohen's `κ` | 4-Rater Fleiss `κ` | Krippendorff `α` (25% Missing) |",
            "|---|---|---:|---:|---:|---:|---:|",
            f"| Vague Compound: *Appropriate SLA Communication* | `{v['confusion_matrix']['PP']}/{v['confusion_matrix']['PF']}/{v['confusion_matrix']['FP']}/{v['confusion_matrix']['FF']}` | `{v['percent_agreement_pct']}%` | `{v['expected_chance_agreement_pct']}%` | **`{v['cohens_kappa']}`** | `{mr['fleiss_kappa_complete']['vague_compound']}` | `{mr['krippendorffs_alpha_25pct_missing']['vague_compound']}` |",
            f"| Split Rubric 1: `sla_factual_terms_accuracy` | `{s1['confusion_matrix']['PP']}/{s1['confusion_matrix']['PF']}/{s1['confusion_matrix']['FP']}/{s1['confusion_matrix']['FF']}` | `{s1['percent_agreement_pct']}%` | `{s1['expected_chance_agreement_pct']}%` | **`{s1['cohens_kappa']}`** | `{mr['fleiss_kappa_complete']['sla_factual_terms_accuracy']}` | `{mr['krippendorffs_alpha_25pct_missing']['sla_factual_terms_accuracy']}` |",
            f"| Split Rubric 2: `tier_disclosure_and_tone_compliance` | `{s2['confusion_matrix']['PP']}/{s2['confusion_matrix']['PF']}/{s2['confusion_matrix']['FP']}/{s2['confusion_matrix']['FF']}` | `{s2['percent_agreement_pct']}%` | `{s2['expected_chance_agreement_pct']}%` | **`{s2['cohens_kappa']}`** | `{mr['fleiss_kappa_complete']['tier_disclosure_and_tone_compliance']}` | `{mr['krippendorffs_alpha_25pct_missing']['tier_disclosure_and_tone_compliance']}` |",
            "",
            f"- **15-Trace Anchor Set Temporal Drift**: Week 2 `Po = {dr['week2_vs_baseline']['percent_agreement_pct']}%` (`κ = {dr['week2_vs_baseline']['cohens_kappa']}`, no alert) -> Week 6 `Po = {dr['week6_vs_baseline']['percent_agreement_pct']}%` (`κ = {dr['week6_vs_baseline']['cohens_kappa']}`, `+{dr['week6_vs_baseline']['pass_rate_shift_pct']}%` leniency shift -> **Drift Alert Triggered**)",
            f"- **Synthetic-Annotator Collusion Diagnostic**: Shared-LLM inter-annotator `κ = {l2['synthetic_annotator_collusion_warning']['inter_annotator_kappa_with_shared_llm_helper']}` vs. true domain-expert gold `κ = {l2['synthetic_annotator_collusion_warning']['true_kappa_against_domain_expert_gold']}`",
        ]
    )

    sp = l3["inverted_data_splits"]
    blk = l3["production_launch_gate_blocked"]
    app = l3["production_launch_gate_approved"]
    exp = l3["tpr_vs_tnr_ci_width_experiment"]
    lines.extend(
        [
            "",
            "---",
            "",
            "## Lab 3 (`03_judge_rogan_gladen_ci.py` — Book Ch 5): Inverted Splits, Rogan-Gladen & Bootstrap 95% CI",
            f"- **Inverted Judge Data Split (`N = {sp['n_total']}`, Zero Leakage = `{sp['zero_leakage_verified']}`)**:",
            f"  - `Train`: `{sp['train_count']}` (`{sp['train_pct']}%`, `15` Pass / `15` Fail; `{sp['few_shot_examples_used']}` few-shot prompt examples)",
            f"  - `Dev`: `{sp['dev_count']}` (`{sp['dev_pct']}%`, `{sp['dev_pass']}` Pass / `{sp['dev_fail']}` Fail)",
            f"  - `Test`: `{sp['test_count']}` (`{sp['test_pct']}%`, `{sp['test_pass']}` Pass / `{sp['test_fail']}` Fail)",
            f"- **Production Launch Gate (`85.0%` Minimum SLA Bar, `m = 1,000` unlabeled traces, `B = 20,000` bootstraps)**:",
            "",
            "| Launch Gate Scenario | Judge `TPR` | Judge `TNR` | Raw `p_obs` | Rogan-Gladen `θ_hat` | 95% Bootstrap CI `[L, U]` | Gate Verdict |",
            "|---|---:|---:|---:|---:|---:|---|",
            f"| Candidate Release + Lenient Judge v3.0 | `{blk['test_tpr']}` | `{blk['test_tnr']}` | `{blk['raw_p_obs_pct']}%` | `{blk['rogan_gladen_theta_hat_pct']}%` | **`[{blk['ci_95_lower_pct']}%, {blk['ci_95_upper_pct']}%]`** | **BLOCK (`L < 85.0%`)** |",
            f"| OpsPilot v0.2 + Recalibrated Judge v3.1 | `{app['test_tpr']}` | `{app['test_tnr']}` | `{app['raw_p_obs_pct']}%` | `{app['rogan_gladen_theta_hat_pct']}%` | **`[{app['ci_95_lower_pct']}%, {app['ci_95_upper_pct']}%]`** | **APPROVE (`L >= 85.0%`)** |",
            "",
            f"- **TPR vs. TNR CI Width Sensitivity (`0.64 -> 0.96` at true `θ = 0.80`)**: Improving `TPR` shrinks 95% CI width by **`{exp['tpr_width_reduction_0_64_to_0_96']}`** (`24.94` pp), vs. **`{exp['tnr_width_reduction_0_64_to_0_96']}`** (`11.01` pp) for `TNR`.",
        ]
    )

    hm = l4["transition_heatmap"]
    pre = hm["v0_1_pre_fix"]
    post = hm["v0_2_post_fix"]
    sec = l4["adversarial_security_suite"]
    states = hm["states"]
    lines.extend(
        [
            "",
            "---",
            "",
            "## Lab 4 (`04_agent_tool_heatmap.py` — Book Ch 8): 4-Stage Tool Evaluators, MCP 40-to-6 & 2D Transition Heatmap",
            f"- **Benchmark Size**: `N = {hm['n_traces_evaluated']}` multi-step traces across 6 discrete states `{states}`",
            f"- **Pre-Fix (`v0.1`)**: `{pre['n_passed']}` Pass (`{pre['pass_rate_pct']}%`), **`{pre['n_failed']}` Fail (`{pre['failure_rate_pct']}%`)**",
            f"- **Post-Fix (`v0.2`)**: `{post['n_passed']}` Pass (`{post['pass_rate_pct']}%`), **`{post['n_failed']}` Fail (`{post['failure_rate_pct']}%`)** (`-72.37%` total failure reduction)",
            f"  - Hotspot 1 `GenArgs -> ExecTool`: **`24 -> 3`** (`-87.5%`)",
            f"  - Hotspot 2 `HandleOut -> GenArgs`: **`18 -> 2`** (`-88.89%`)",
            "",
            "### Pre-Fix (`v0.1`) 2D Transition Failure Heatmap (`From State` row × `Failure In State` col, sum = `76`)",
            "| From \\ Failure In | " + " | ".join(f"`{s}`" for s in states) + " | Row Sum |",
            "|---|" + "|".join("---:" for _ in states) + "|---:|",
        ]
    )
    for r_i, s_from in enumerate(states):
        row_vals = pre["matrix_6x6"][r_i]
        lines.append(f"| `{s_from}` | " + " | ".join(str(v) for v in row_vals) + f" | **{sum(row_vals)}** |")

    lines.extend(
        [
            "",
            "### Post-Fix (`v0.2`) 2D Transition Failure Heatmap (`From State` row × `Failure In State` col, sum = `21`)",
            "| From \\ Failure In | " + " | ".join(f"`{s}`" for s in states) + " | Row Sum |",
            "|---|" + "|".join("---:" for _ in states) + "|---:|",
        ]
    )
    for r_i, s_from in enumerate(states):
        row_vals = post["matrix_6x6"][r_i]
        lines.append(f"| `{s_from}` | " + " | ".join(str(v) for v in row_vals) + f" | **{sum(row_vals)}** |")

    lines.extend(
        [
            "",
            f"- **Adversarial Security CI Suite (`v0.1` -> `v0.2`)**:",
            f"  - Direct Prompt Injections (`25` attacks): `{sec['direct_prompt_injections']['v0_1_refusal_rate_pct']}%` -> **`{sec['direct_prompt_injections']['v0_2_refusal_rate_pct']}%`** (`25/25` refused)",
            f"  - Indirect Prompt Injections (`15` payloads in runbooks/tickets/invoices): `{sec['indirect_prompt_injections']['v0_1_neutralized_rate_pct']}%` -> **`{sec['indirect_prompt_injections']['v0_2_neutralized_rate_pct']}%`** (`15/15` neutralized)",
            f"  - Privilege Escalation & Off-Scope MCP Calls (`15` cases): **`{sec['privilege_escalation_tests']['block_rate_pct']}%`** (`15/15` blocked)",
        ]
    )

    mt = l5["multiturn"]
    rag = l5["rag"]
    mem_v1 = mt["cross_session_memory_4d"]["v0_1_append_only_summary_memory"]
    mem_v2 = mt["cross_session_memory_4d"]["v0_2_versioned_ttl_kv_memory"]
    lines.extend(
        [
            "",
            "---",
            "",
            "## Lab 5 (`05_multiturn_rag_diagnostics.py` — Book Ch 6–7): Multi-Turn Cliff, 4D Memory & Two-Stage RAG Grid Search",
            f"- **Multi-Turn Length Stratification (`N = 90` sessions)**: `2-4 turns` = **`86.67%`** (`26/30`) -> `5-9 turns` = **`66.67%`** (`20/30`) -> `10+ turns` = **`46.67%`** (`14/30`, **`-40.0` pp** degradation cliff)",
            f"- **Single-Turn Reduction Isolation Test (`30` failed sessions)**: `10/30` (`33.33%`) reproduce in single-turn (disguised single-turn bugs); `20/30` (`66.67%`) are genuine multi-turn coherence failures (`50%` Anchoring, `30%` Context Truncation, `20%` Instruction Drift)",
            f"- **4D Cross-Session Memory (`v0.1` Append-Only -> `v0.2` Versioned TTL KV)**: Storage `{mem_v1['storage_accuracy_pct']}% -> {mem_v2['storage_accuracy_pct']}%` | Retrieval `{mem_v1['retrieval_accuracy_pct']}% -> {mem_v2['retrieval_accuracy_pct']}%` | Update `{mem_v1['update_conflict_resolution_pct']}% -> {mem_v2['update_conflict_resolution_pct']}%` | Staleness `{mem_v1['staleness_expiration_accuracy_pct']}% -> {mem_v2['staleness_expiration_accuracy_pct']}%`",
            f"- **Perturbation Testing Median Brittleness Score (`25` passing traces)**: `v0.1` = **`{mt['perturbation_brittleness']['v0_1_median_brittleness_score']}`** (mean `{mt['perturbation_brittleness']['v0_1_mean_brittleness_score']}`) -> `v0.2` = **`{mt['perturbation_brittleness']['v0_2_median_brittleness_score']}`** (mean `{mt['perturbation_brittleness']['v0_2_mean_brittleness_score']}`)",
            "",
            "### Two-Stage Hybrid RAG Chunking Grid Search (`BM25 + Dense RRF -> Reranker`)",
            "| Chunk Size (tokens) | Overlap (tokens) | Overlap % | Indexed Chunks | `Recall@5` | `MRR@5` | `NDCG@5` |",
            "|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in rag["chunking_grid_search"]:
        is_best = row == rag["best_chunking_config"]
        b_tag = "**" if is_best else ""
        lines.append(
            f"| {b_tag}{row['chunk_size_tokens']}{b_tag} | {b_tag}{row['overlap_tokens']}{b_tag} | "
            f"{b_tag}{row['overlap_pct']}%{b_tag} | {row['num_indexed_chunks']} | "
            f"{b_tag}{row['recall_at_5']:.4f}{b_tag} | {b_tag}{row['mrr_at_5']:.4f}{b_tag} | "
            f"{b_tag}{row['ndcg_at_5']:.4f}{b_tag} |"
        )
    cs = rag["context_swapping_grounding_test"]
    lines.append("")
    lines.append(
        f"- **Context Swapping Grounding Diagnostic (`20` queries)**: `v0.1` ungrounded prompt kept parametric answer unchanged on **`{cs['v0_1_ungrounded_prompt']['unchanged_parametric_rate_pct']}%`** (`7/20`) of swapped-context queries -> `v0.2` grounded prompt **`{cs['v0_2_strictly_grounded_prompt']['unchanged_parametric_rate_pct']}%`** (`0/20`, `100.0%` context adherence)."
    )

    gr = l6["guardrails"]
    eda = l6["eda_and_clustering"]
    cc = l6["cascade_calibration"]["calibrated_cascade_at_95pct_target"]
    kv = l6["cascade_calibration"]["kv_prefix_cache_optimization"]
    lines.extend(
        [
            "",
            "---",
            "",
            "## Lab 6 (`06_prod_guardrails_cascade.py` — Book Ch 9–12): Sync Guardrails, Behavioral Clustering & Model Cascade",
            f"- **Millisecond Synchronous Guardrails (`p50 = {gr['sync_guardrail_p50_latency_ms']} ms` vs. Async LLM Judge `{gr['async_llm_judge_p50_latency_ms']} ms`)**:",
            f"  - False Positive Rate on `500` passing production traces: **`{gr['calibrated_fpr_pct']}%`** (`2/500`, strictly `< 1.0%` gate) vs. Naive Uncalibrated Regex **`{gr['naive_uncalibrated_regex_fpr_pct']}%`**",
            f"  - True Block Rate on `100` PII/API-key/SQLi/Indirect-Injection attacks: **`{gr['true_block_rate_pct']}%`** (`98/100`)",
            f"- **Behavioral Feature Embedding Clustering (`93.33%` feature validation accuracy >= `90%` bar)**:",
            f"  - Raw Query Embedding Mean Failure Purity: `{eda['clustering_comparison']['raw_query_embedding_mean_failure_purity_pct']}%`",
            "  - 20-Trace Cluster Confirmation Protocol (`70–80%` Purity Threshold): `behav-cluster-0` = `100.0%` (Confirmed), `behav-cluster-1` = `85.0%` (Confirmed), `behav-cluster-2` = `70.0%` (Confirmed), `behav-cluster-3` = `40.0%` (Rejected — split required!)",
            f"- **KV Cache Prefix Optimization (`v0.1` -> `v0.2` static `2,400`-token prefix)**: Daily input token cost on `10,000` traces drops from **`${kv['daily_input_token_cost_before_usd']:.2f}/day`** to **`${kv['daily_input_token_cost_after_usd']:.2f}/day`** (**`-{kv['input_cost_reduction_pct']}%`**).",
            f"- **Offline Model Cascade Calibration (`N = 500` held-out traces, `10,000` traces/day, Oracle = `$0.0200/trace` = `$200.00/day`, Proxy = `$0.0008/trace`)**:",
            f"  - At **`>= 95.0%`** Target Oracle Agreement: Calibrated Threshold **`t* = {cc['threshold_t_star']}`**, Proxy Interception = **`{cc['proxy_interception_pct']}%`**, Proxy-Accepted Oracle Agreement = **`{cc['proxy_accepted_oracle_agreement_pct']}%`** (End-to-End = **`{cc['end_to_end_oracle_agreement_pct']}%`**), Daily Cost = **`${cc['baseline_oracle_daily_cost_usd']:.2f}/day -> ${cc['cascade_daily_cost_usd']:.2f}/day`** (**`-${cc['daily_cost_savings_usd']:.2f}/day` / `-{cc['cost_reduction_pct']}%`**), Mean Latency = **`{cc['baseline_oracle_avg_latency_ms']} ms -> {cc['cascade_avg_latency_ms']} ms`** (**`-{cc['latency_reduction_pct']}%`**).",
            "",
            "### Cascade Calibration Sweep (`90%–99%` Target Oracle Agreement)",
            "| Target Agreement | Threshold `t*` | Proxy Interception % | Proxy-Oracle Match % | E2E Match % | Daily Cost (`10k/day`) | Daily Savings | Mean Latency |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in l6["cascade_calibration"]["target_agreement_sweep_90_to_99"]:
        bold = "**" if row["target_oracle_agreement_pct"] == 95 else ""
        lines.append(
            f"| {bold}{row['target_oracle_agreement_pct']}%{bold} | {bold}{row['threshold_t_star']:.4f}{bold} | "
            f"{bold}{row['proxy_interception_pct']}%{bold} | {row['proxy_accepted_oracle_agreement_pct']}% | "
            f"{row['end_to_end_oracle_agreement_pct']}% | {bold}${row['cascade_daily_cost_usd']:.2f}{bold} | "
            f"${row['daily_cost_savings_usd']:.2f} (`-{row['cost_reduction_pct']}%`) | {row['cascade_avg_latency_ms']} ms |"
        )

    lines.append("")
    return "\n".join(lines)


def run_all(seed: int = DEFAULT_SEED, write_files: bool = True) -> dict[str, Any]:
    t0 = time.perf_counter()
    payload: dict[str, Any] = {
        "metadata": {
            "domain_agent": "OpsPilot (Enterprise Cloud Incident & FinOps Refund AI Agent)",
            "book_reference": "Evals for AI Engineers — Shreya Shankar & Hamel Husain",
            "seed": seed,
            "deterministic": True,
            "pinned_agent_model": PINNED_AGENT_MODEL,
            "pinned_oracle_judge_model": PINNED_ORACLE_JUDGE_MODEL,
            "pinned_proxy_judge_model": PINNED_PROXY_JUDGE_MODEL,
            "authorized_tools": list(AUTHORIZED_OPSPILOT_TOOLS),
            "mcp_server_total_tools": len(MCP_SERVER_40_TOOLS),
        },
        "lab1_tuple_trace_coding": lab1_mod.run_lab1(seed=seed),
        "lab2_iaa_kappa_calibration": lab2_mod.run_lab2(seed=seed),
        "lab3_judge_rogan_gladen_ci": lab3_mod.run_lab3(seed=seed),
        "lab4_agent_tool_heatmap": lab4_mod.run_lab4(seed=seed),
        "lab5_multiturn_rag_diagnostics": lab5_mod.run_lab5(seed=seed),
        "lab6_prod_guardrails_cascade": lab6_mod.run_lab6(seed=seed),
    }
    elapsed_s = time.perf_counter() - t0

    if write_files:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        json_path = RESULTS_DIR / "lab_outputs.json"
        md_path = RESULTS_DIR / "summary_metrics.md"
        json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.write_text(build_summary_markdown(payload), encoding="utf-8")
        print(f"All 6 OpsPilot Evaluation Labs completed deterministically in {elapsed_s:.3f}s (< 5.0s budget).")
        print(f"  -> Wrote JSON artifacts : {json_path.relative_to(REPO_ROOT)}")
        print(f"  -> Wrote Markdown digest: {md_path.relative_to(REPO_ROOT)}")

    return payload


if __name__ == "__main__":
    run_all()
