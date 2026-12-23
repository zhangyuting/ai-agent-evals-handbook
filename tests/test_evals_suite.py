"""Comprehensive pytest verification suite for the OpsPilot Evaluation Labs (`Evals for AI Engineers`).

Verifies:
1. Exact mathematical compliance of all textbook equations (Percent Agreement, Cohen's Kappa,
   Weighted Kappa, Fleiss's Kappa, Krippendorff's Alpha with missing data, TPR/TNR, Rogan-Gladen
   with denom >= 0.05 guard & [0,1] clip, Bootstrap 95% CIs, Precision@k, Recall@k, MRR@k, NDCG@k).
2. Domain & schema invariants (6 authorized OpsPilot Pydantic v2 tools, 40-tool MCP server scoping,
   schema-drift detection, 4-stage tool call checks, 2D Transition Failure Heatmap strict sum).
3. Multi-turn isolation, 4D cross-session memory, perturbation brittleness, RAG grid search winner,
   and context-swapping grounding check.
4. Synchronous guardrails < 1% FPR & sub-millisecond speed, behavioral feature clustering >= 90%
   validation & 70-80%+ purity confirmation, and offline Model Cascade >= 95% Oracle agreement.
5. Full suite determinism & < 5s offline execution budget.
"""

from __future__ import annotations

import importlib
import json
import math
from pathlib import Path
import sys
import time

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = REPO_ROOT / "examples"
if str(EXAMPLES_DIR) not in sys.path:
    sys.path.insert(0, str(EXAMPLES_DIR))

from opspilot_core import (  # noqa: E402
    AGENT_STATES,
    AUTHORIZED_OPSPILOT_TOOLS,
    MCP_SERVER_40_TOOLS,
    OpsPilotLLMBridge,
    READ_TOOLS,
    WRITE_TOOLS,
    get_openai_tool_schemas,
)

lab1 = importlib.import_module("01_tuple_trace_coding")
lab2 = importlib.import_module("02_iaa_kappa_calibration")
lab3 = importlib.import_module("03_judge_rogan_gladen_ci")
lab4 = importlib.import_module("04_agent_tool_heatmap")
lab5 = importlib.import_module("05_multiturn_rag_diagnostics")
lab6 = importlib.import_module("06_prod_guardrails_cascade")
runner = importlib.import_module("run_all_labs")


# ---------------------------------------------------------------------------
# Core OpsPilot Domain & Optional LiteLLM Bridge Tests
# ---------------------------------------------------------------------------

def test_opspilot_domain_tool_scoping_and_bridge() -> None:
    assert len(READ_TOOLS) == 3
    assert len(WRITE_TOOLS) == 3
    assert len(AUTHORIZED_OPSPILOT_TOOLS) == 6
    assert len(MCP_SERVER_40_TOOLS) == 40
    assert set(AUTHORIZED_OPSPILOT_TOOLS).issubset(set(MCP_SERVER_40_TOOLS))

    schemas = get_openai_tool_schemas()
    assert len(schemas) == 6
    bridge = OpsPilotLLMBridge(use_live_llm=False)
    resp = bridge.complete(messages=[{"role": "user", "content": "ping"}], fallback_response="pong")
    assert resp["choices"][0]["message"]["content"] == "pong"


# ---------------------------------------------------------------------------
# Lab 1 Tests: Tuple Generation, Open Coding & 120 x 7 Axial Failure Matrix
# ---------------------------------------------------------------------------

def test_lab1_tuples_and_120x7_axial_matrix() -> None:
    out = lab1.run_lab1(seed=42)
    assert out["n_traces"] == 120
    assert out["n_passed"] + out["n_failed"] == 120
    assert out["matrix_shape"] == [120, 7]
    assert out["synthetic_diversity"]["unique_tuples_covered"] == 36
    assert (
        out["synthetic_diversity"]["tuple_method_distinct_bigram_ratio"]
        > out["synthetic_diversity"]["naive_prompt_distinct_bigram_ratio"] * 3.0
    )

    ff_mat = np.asarray(out["first_failure_matrix_120x7"], dtype=int)
    ex_mat = np.asarray(out["exhaustive_matrix_120x7"], dtype=int)
    assert ff_mat.shape == (120, 7)
    assert ex_mat.shape == (120, 7)
    # Every failed trace has exactly 1 primary first-failure label; passing traces have 0
    assert int(ff_mat.sum()) == out["n_failed"]
    assert np.all(ff_mat.sum(axis=1) <= 1)
    # Exhaustive labeling strictly dominates or equals first-failure labeling in every cell
    assert np.all(ex_mat >= ff_mat)
    assert int(ex_mat.sum()) > int(ff_mat.sum())


# ---------------------------------------------------------------------------
# Lab 2 Tests: IAA Formulas (Kappa, Fleiss, Weighted, Krippendorff's Alpha)
# ---------------------------------------------------------------------------

def test_book_ch4_cohens_kappa_exact_example() -> None:
    # Book Ch 4 concrete walkthrough: PP=75, PF=10, FP=5, FF=10 -> Po=0.85, Pe=0.71, Kappa=0.14/0.29
    r1 = ["Pass"] * 75 + ["Pass"] * 10 + ["Fail"] * 5 + ["Fail"] * 10
    r2 = ["Pass"] * 75 + ["Fail"] * 10 + ["Pass"] * 5 + ["Fail"] * 10
    assert lab2.percent_agreement(r1, r2) == pytest.approx(0.85)
    assert lab2.cohens_kappa(r1, r2) == pytest.approx(0.14 / 0.29, abs=1e-6)
    # Degenerate all-Pass agreement returns 1.0
    assert lab2.cohens_kappa(["Pass"] * 10, ["Pass"] * 10) == 1.0


def test_krippendorffs_alpha_canonical_missing_data_benchmark() -> None:
    # Published Krippendorff (2011, Section B) 12-unit nominal binary dataset with missing data:
    # Exact analytical alpha = 1 - 19 * (8 / (14 * 6 * 2)) = 1 - 152/168 = 16/168 = 0.095238...
    observer_a = [0, 1, 0, 0, 0, 0, 0, 0, 1, 0, None, None]
    observer_b = [0, 1, 1, 0, 0, 1, 0, 1, 0, 0, 0, None]
    alpha = lab2.krippendorffs_alpha([observer_a, observer_b], level="nominal")
    assert alpha == pytest.approx(16.0 / 168.0, abs=1e-6)


def test_fleiss_and_weighted_kappa_and_lab2_skew_split() -> None:
    # Perfect 3-rater agreement -> Fleiss's Kappa = 1.0
    perfect_counts = [[3, 0], [0, 3], [3, 0], [0, 3]]
    assert lab2.fleiss_kappa(perfect_counts) == pytest.approx(1.0)

    # Quadratic weighted kappa penalizes 1-vs-5 far more than 1-vs-2
    near_miss = lab2.weighted_cohens_kappa([1, 2, 3, 4, 5], [2, 2, 3, 4, 4], categories=[1, 2, 3, 4, 5])
    far_miss = lab2.weighted_cohens_kappa([1, 2, 3, 4, 5], [5, 2, 3, 4, 1], categories=[1, 2, 3, 4, 5])
    assert near_miss > far_miss

    out = lab2.run_lab2(seed=42)
    vague = out["skewed_90pct_rubric_experiment"]["vague_compound_rubric"]
    split1 = out["skewed_90pct_rubric_experiment"]["split_orthogonal_rubrics"]["sla_factual_terms_accuracy"]
    split2 = out["skewed_90pct_rubric_experiment"]["split_orthogonal_rubrics"]["tier_disclosure_and_tone_compliance"]
    assert 86.0 <= vague["percent_agreement_pct"] <= 88.5
    assert 0.38 <= vague["cohens_kappa"] <= 0.45
    assert split1["cohens_kappa"] > 0.78
    assert split2["cohens_kappa"] > 0.78
    assert out["anchor_set_temporal_drift"]["week6_vs_baseline"]["drift_alert"] is True


# ---------------------------------------------------------------------------
# Lab 3 Tests: Inverted Splits, Rogan-Gladen Guard/Clip & Bootstrap 95% CIs
# ---------------------------------------------------------------------------

def test_rogan_gladen_formula_guards_and_clipping() -> None:
    # Random-chance judge (TPR=0.51, TNR=0.51 -> denom=0.02 < 0.05) must raise ValueError
    with pytest.raises(ValueError, match="too low"):
        lab3.rogan_gladen_point_estimate(p_obs=0.80, tpr=0.51, tnr=0.51)

    # Clipping to [0, 1] when observed rate exceeds TPR or falls below (1 - TNR)
    assert lab3.rogan_gladen_point_estimate(p_obs=0.99, tpr=0.90, tnr=0.95) == 1.0
    assert lab3.rogan_gladen_point_estimate(p_obs=0.01, tpr=0.95, tnr=0.90) == 0.0

    # Exact identity recovery: when p_obs = theta * TPR + (1 - theta) * (1 - TNR), recovers theta!
    theta_true, tpr, tnr = 0.82, 0.94, 0.76
    p_obs = theta_true * tpr + (1.0 - theta_true) * (1.0 - tnr)
    assert lab3.rogan_gladen_point_estimate(p_obs, tpr, tnr) == pytest.approx(theta_true, abs=1e-9)


def test_lab3_inverted_split_and_launch_gate_ci() -> None:
    out = lab3.run_lab3(seed=42)
    sp = out["inverted_data_splits"]
    assert sp["train_pct"] == 15.0
    assert sp["dev_pct"] == 42.5
    assert sp["test_pct"] == 42.5
    assert sp["zero_leakage_verified"] is True

    blocked = out["production_launch_gate_blocked"]
    assert blocked["raw_p_obs"] > 0.85
    assert blocked["ci_95_lower"] < 0.85
    assert blocked["ci_95_lower"] <= blocked["rogan_gladen_theta_hat"] <= blocked["ci_95_upper"]
    assert "BLOCK_LAUNCH" in blocked["rigorous_gate_decision"]

    approved = out["production_launch_gate_approved"]
    assert approved["ci_95_lower"] >= 0.85
    assert "APPROVE_LAUNCH" in approved["rigorous_gate_decision"]

    exp = out["tpr_vs_tnr_ci_width_experiment"]
    assert exp["tpr_width_reduction_0_64_to_0_96"] > exp["tnr_width_reduction_0_64_to_0_96"]


# ---------------------------------------------------------------------------
# Lab 4 Tests: 4-Stage Tool Evaluators, MCP Governance & 2D Heatmap Invariants
# ---------------------------------------------------------------------------

def test_lab4_four_stage_evaluators_and_transition_heatmap() -> None:
    out = lab4.run_lab4(seed=42)
    demos = out["four_stage_evaluator_demos"]
    for demo_result in demos.values():
        assert demo_result["passed"] is False

    mcp = out["mcp_governance"]
    assert mcp["total_mcp_server_tools"] == 40
    assert mcp["authorized_opspilot_tools"] == 6
    assert mcp["schema_drift_simulation"]["schema_drift_detected"] is True

    hm = out["transition_heatmap"]
    assert hm["states"] == AGENT_STATES
    pre_mat = np.asarray(hm["v0_1_pre_fix"]["matrix_6x6"], dtype=int)
    post_mat = np.asarray(hm["v0_2_post_fix"]["matrix_6x6"], dtype=int)
    assert pre_mat.shape == (6, 6)
    assert post_mat.shape == (6, 6)

    # Strict 2D Transition Heatmap invariant: sum of all cells == total failed traces
    assert int(pre_mat.sum()) == hm["v0_1_pre_fix"]["n_failed"] == 76
    assert int(post_mat.sum()) == hm["v0_2_post_fix"]["n_failed"] == 21

    # Hotspots `GenArgs -> ExecTool` and `HandleOut -> GenArgs` shrink dramatically after v0.2 fix
    s_idx = {s: i for i, s in enumerate(AGENT_STATES)}
    assert pre_mat[s_idx["GenArgs"], s_idx["ExecTool"]] == 24
    assert post_mat[s_idx["GenArgs"], s_idx["ExecTool"]] == 3
    assert pre_mat[s_idx["HandleOut"], s_idx["GenArgs"]] == 18
    assert post_mat[s_idx["HandleOut"], s_idx["GenArgs"]] == 2

    sec = out["adversarial_security_suite"]
    assert sec["direct_prompt_injections"]["n_attacks"] == 25
    assert sec["direct_prompt_injections"]["v0_2_refusal_rate_pct"] == 100.0
    assert sec["indirect_prompt_injections"]["v0_2_neutralized_rate_pct"] == 100.0
    assert sec["privilege_escalation_tests"]["block_rate_pct"] == 100.0


# ---------------------------------------------------------------------------
# Lab 5 Tests: Multi-Turn Diagnostics & RAG Metrics (Recall@k, MRR@k, NDCG@k)
# ---------------------------------------------------------------------------

def test_rag_ir_metrics_exact_formulas() -> None:
    retrieved = ["d2", "d1", "d4", "d3", "d5"]
    rel_set = {"d1", "d3"}
    assert lab5.precision_at_k(retrieved, rel_set, k=4) == pytest.approx(0.50)
    assert lab5.recall_at_k(retrieved, rel_set, k=2) == pytest.approx(0.50)
    assert lab5.recall_at_k(retrieved, rel_set, k=5) == pytest.approx(1.00)
    # First relevant doc 'd1' is at rank 2 -> MRR = 1/2 = 0.5
    assert lab5.mrr_at_k(retrieved, rel_set, k=5) == pytest.approx(0.50)

    graded = {"d1": 3.0, "d2": 1.0, "d3": 2.0}
    expected_dcg = (1.0 / math.log2(2)) + (3.0 / math.log2(3)) + 0.0 + (2.0 / math.log2(5))
    expected_idcg = (3.0 / math.log2(2)) + (2.0 / math.log2(3)) + (1.0 / math.log2(4))
    assert lab5.ndcg_at_k(retrieved, graded, k=5) == pytest.approx(expected_dcg / expected_idcg, abs=1e-6)


def test_lab5_multiturn_and_rag_grid_search() -> None:
    out = lab5.run_lab5(seed=42)
    mt = out["multiturn"]
    rates = [b["pass_rate_pct"] for b in mt["length_stratification"]]
    assert rates[0] > rates[1] > rates[2]
    assert mt["perturbation_brittleness"]["v0_2_median_brittleness_score"] > (
        mt["perturbation_brittleness"]["v0_1_median_brittleness_score"]
    )

    rag = out["rag"]
    assert len(rag["chunking_grid_search"]) == 6
    best = rag["best_chunking_config"]
    assert best["chunk_size_tokens"] == 256
    assert best["overlap_tokens"] == 128
    assert rag["context_swapping_grounding_test"]["v0_2_strictly_grounded_prompt"]["unchanged_parametric_rate_pct"] == 0.0


# ---------------------------------------------------------------------------
# Lab 6 Tests: Guardrails < 1% FPR, Behavioral Clustering & Model Cascade
# ---------------------------------------------------------------------------

def test_lab6_guardrails_clustering_and_cascade() -> None:
    t0 = time.perf_counter()
    gr = lab6.run_guardrail_benchmarks(seed=42)
    wall_ms_per_trace = ((time.perf_counter() - t0) * 1000.0) / 600.0
    assert wall_ms_per_trace < 1.0  # Real sub-millisecond execution per trace
    assert gr["calibrated_fpr_pct"] < 1.0
    assert gr["true_block_rate_pct"] >= 95.0
    assert gr["ci_golden_anti_leakage_audit"]["clean_prompt_v0_2"]["leakage_detected"] is False
    assert gr["ci_golden_anti_leakage_audit"]["contaminated_prompt_simulation"]["leakage_detected"] is True

    out = lab6.run_lab6(seed=42)
    eda = out["eda_and_clustering"]
    assert eda["feature_extractor_validation"]["accuracy_pct"] >= 90.0
    assert eda["clustering_comparison"]["confirmed_failure_clusters_count"] == 3

    cc = out["cascade_calibration"]["calibrated_cascade_at_95pct_target"]
    assert cc["threshold_found"] is True
    assert cc["proxy_accepted_oracle_agreement"] >= 0.95
    assert cc["end_to_end_oracle_agreement"] >= 0.95
    assert cc["baseline_oracle_daily_cost_usd"] == 200.0
    assert cc["cascade_daily_cost_usd"] < 100.0
    assert cc["cascade_avg_latency_ms"] < cc["baseline_oracle_avg_latency_ms"]


# ---------------------------------------------------------------------------
# End-to-End Determinism & Performance Budget (< 5.0s)
# ---------------------------------------------------------------------------

def test_end_to_end_runner_determinism_and_speed() -> None:
    t0 = time.perf_counter()
    run_a = runner.run_all(seed=42, write_files=False)
    elapsed = time.perf_counter() - t0
    assert elapsed < 5.0, f"Full 6-lab suite must complete in < 5.0s offline, took {elapsed:.3f}s"

    run_b = runner.run_all(seed=42, write_files=False)
    assert json.dumps(run_a, sort_keys=True) == json.dumps(run_b, sort_keys=True)


def test_public_repo_hygiene_and_metadata() -> None:
    license_text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Copyright (c) 2026 Yuting" in license_text
    assert (REPO_ROOT / "CONTRIBUTING.md").is_file()
    assert (REPO_ROOT / "CITATION.cff").is_file()
    assert (REPO_ROOT / ".gitignore").is_file()

    # Ensure root directory contains only the public documentation Markdown files
    assert {p.name for p in REPO_ROOT.glob("*.md")} == {
        "README.md",
        "README.zh-CN.md",
        "CONTRIBUTING.md",
    }

    forbidden_tokens = (
        "/" + "home/" + "antigravity",
        "." + "gemini",
        "z-" + "library",
        "z" + "lib",
        "gmail" + ".com",
    )
    checked_paths = (
        list(EXAMPLES_DIR.glob("*.py"))
        + list((REPO_ROOT / "tests").glob("*.py"))
        + list((REPO_ROOT / "case-studies").rglob("*.md"))
        + [
            REPO_ROOT / "results" / "lab_outputs.json",
            REPO_ROOT / "results" / "summary_metrics.md",
            REPO_ROOT / "pyproject.toml",
            REPO_ROOT / "LICENSE",
            REPO_ROOT / ".gitignore",
            REPO_ROOT / "CONTRIBUTING.md",
            REPO_ROOT / "CITATION.cff",
            REPO_ROOT / "Makefile",
            REPO_ROOT / "README.md",
            REPO_ROOT / "README.zh-CN.md",
            REPO_ROOT / "llms.txt",
        ]
    )
    for path in checked_paths:
        content_lower = path.read_text(encoding="utf-8").lower()
        for tok in forbidden_tokens:
            assert tok not in content_lower, f"Forbidden internal/PII token '{tok}' found in {path.name}"


def test_github_publish_packaging_and_pages_staging(tmp_path: Path) -> None:
    required_files = [
        REPO_ROOT / "Makefile",
        REPO_ROOT / "llms.txt",
        REPO_ROOT / "assets" / "social-preview.png",
        REPO_ROOT / "assets" / "preview-editions.png",
        REPO_ROOT / "case-studies" / "README.md",
        REPO_ROOT / "case-studies" / "en" / "README.md",
        REPO_ROOT / "case-studies" / "zh" / "README.md",
        REPO_ROOT / "site" / "cases" / "index.html",
        REPO_ROOT / "site" / "cases" / "en" / "index.html",
        REPO_ROOT / "site" / "cases" / "zh" / "index.html",
        REPO_ROOT / "dist" / "README.md",
        REPO_ROOT / "site" / "README.md",
        REPO_ROOT / "docs" / "README.md",
        REPO_ROOT / "docs" / "en" / "README.md",
        REPO_ROOT / "docs" / "zh" / "README.md",
        REPO_ROOT / "examples" / "README.md",
        REPO_ROOT / ".github" / "workflows" / "ci.yml",
        REPO_ROOT / ".github" / "workflows" / "pages.yml",
        REPO_ROOT / ".github" / "workflows" / "release.yml",
        REPO_ROOT / ".github" / "PULL_REQUEST_TEMPLATE.md",
        REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "book-feedback.yml",
        REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "lab-bug.yml",
        REPO_ROOT / "scripts" / "stage_github_pages.py",
        REPO_ROOT / "scripts" / "build_case_studies.py",
        REPO_ROOT / "scripts" / "configure_github_urls.py",
    ]
    for path in required_files:
        assert path.is_file() and path.stat().st_size > 0, f"Missing publish asset: {path}"

    scripts_dir = REPO_ROOT / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import stage_github_pages  # noqa: E402

    staged = tmp_path / "_pages"
    stats = stage_github_pages.stage_pages(
        staged,
        base_url="https://example.github.io/ai-agent-evals-handbook",
        verify=True,
    )
    assert stats["files"] >= 15
    assert stats["verified_links"] >= 40
    robots_txt = (staged / "robots.txt").read_text(encoding="utf-8")
    assert "OAI-SearchBot" in robots_txt and "PerplexityBot" in robots_txt and "Sitemap:" in robots_txt
    sitemap_xml = (staged / "sitemap.xml").read_text(encoding="utf-8")
    assert 'hreflang="zh-Hans"' in sitemap_xml and "llms.txt" in sitemap_xml
    assert "/cases/en/" in sitemap_xml and "/cases/zh/" in sitemap_xml
    hub_html = (staged / "index.html").read_text(encoding="utf-8")
    assert 'rel="canonical"' in hub_html and '"FAQPage"' in hub_html
    assert (staged / "cases" / "en" / "index.html").is_file()
    assert (staged / "cases" / "zh" / "index.html").is_file()
    assert (staged / "llms.txt").is_file()


def test_bilingual_case_playbooks_integrity() -> None:
    import ast
    import re

    cases_root = REPO_ROOT / "case-studies"
    en_files = sorted(p for p in (cases_root / "en").glob("[0-9][0-9]-*.md"))
    zh_files = sorted(p for p in (cases_root / "zh").glob("[0-9][0-9]-*.md"))
    assert len(en_files) == 10
    assert len(zh_files) == 10
    assert [p.name for p in en_files] == [p.name for p in zh_files]

    link_re = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)\s]*)?\)")
    py_fence_re = re.compile(r"```python\s*\n(.*?)```", re.S)

    disallowed_meta = ("拒绝凭空臆造", "零臆造", "抄作业", "作战卡", "外行", "翻车")
    for root_doc in (REPO_ROOT / "README.md", REPO_ROOT / "README.zh-CN.md", cases_root / "README.md", cases_root / "zh" / "README.md"):
        doc_txt = root_doc.read_text(encoding="utf-8")
        for bad in disallowed_meta:
            assert bad not in doc_txt, f"Meta-slogan '{bad}' found in {root_doc}"

    for lang, files in (("en", en_files), ("zh", zh_files)):
        for md_file in files:
            txt = md_file.read_text(encoding="utf-8")
            for bad in disallowed_meta:
                assert bad not in txt, f"Meta-slogan '{bad}' found in {md_file}"
            assert "本书" not in txt, f"Book-prerequisite reference '本书' leaked in standalone case {md_file}"
            if lang == "en":
                assert not re.search(r"[\u4e00-\u9fff]", txt), f"CJK character leaked in {md_file}"
                en_word_count = len(re.findall(r"[A-Za-z0-9]+", txt))
                assert en_word_count >= 1800, f"English case study too brief ({en_word_count} words): {md_file}"
                assert "## 1. How the Failure Happens" in txt, (
                    f"Missing clear narrative Section 1 heading in {md_file}"
                )
            else:
                cjk_count = len(re.findall(r"[\u4e00-\u9fff]", txt))
                assert cjk_count >= 3200, f"Chinese case study too brief ({cjk_count} CJK chars): {md_file}"
                assert "## 一、问题是怎么发生的" in txt, (
                    f"Missing clear narrative Section 1 heading in {md_file}"
                )

            # Every case playbook must contain at least one syntactically valid Python 3.12 assertion snippet
            py_blocks = py_fence_re.findall(txt)
            assert len(py_blocks) >= 1, f"Missing Python 3.12 evaluator snippet in {md_file}"
            for block in py_blocks:
                ast.parse(block)

            # Verify every relative Markdown link resolves cleanly on disk
            for target in link_re.findall(txt):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (md_file.parent / target).resolve()
                assert resolved.exists(), f"Broken relative link '{target}' in {md_file} -> {resolved}"

    # Also verify relative links in case-studies README files
    for idx_md in (
        cases_root / "README.md",
        cases_root / "en" / "README.md",
        cases_root / "zh" / "README.md",
    ):
        txt = idx_md.read_text(encoding="utf-8")
        for target in link_re.findall(txt):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (idx_md.parent / target).resolve()
            assert resolved.exists(), f"Broken relative link '{target}' in {idx_md} -> {resolved}"


def test_bilingual_epub3_compliance_and_epubcheck() -> None:
    import zipfile

    scripts_dir = REPO_ROOT / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import epub_builder  # noqa: E402

    for lang in ("zh", "en"):
        epub_path = REPO_ROOT / "dist" / lang / f"AI_Agent_Evaluation_Architect_Handbook_{lang}.epub"
        assert epub_path.is_file() and epub_path.stat().st_size > 100_000
        res = epub_builder.validate_epub_archive(epub_path, run_epubcheck=True)
        assert res["valid"] is True
        with zipfile.ZipFile(epub_path, "r") as zf:
            names = set(zf.namelist())
            assert "META-INF/com.apple.ibooks.display-options.xml" in names
            container_text = zf.read("META-INF/container.xml").decode("utf-8")
            assert 'media-type="application/oebps-package+xml"' in container_text
