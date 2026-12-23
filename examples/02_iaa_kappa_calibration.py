"""Lab 2 (Book Chapter 4): Collaborative Annotation Governance, Inter-Annotator Agreement
(Percent Agreement, Cohen's Kappa, Weighted Kappa, Fleiss's Kappa, Krippendorff's Alpha),
Compound Rubric Splitting, and 15-Trace Anchor Set Temporal Drift Detection.
"""

from __future__ import annotations

from collections import Counter
import math
from typing import Any, Sequence

import numpy as np

from opspilot_core import DEFAULT_SEED


# ---------------------------------------------------------------------------
# 1. Core Inter-Annotator Agreement Metrics (Book Ch 4)
# ---------------------------------------------------------------------------

def percent_agreement(rater1: Sequence[Any], rater2: Sequence[Any]) -> float:
    """Compute raw observed proportion of agreement Po between two raters."""
    if len(rater1) != len(rater2):
        raise ValueError("Rating sequences must have identical length")
    n_items = len(rater1)
    if n_items == 0:
        return 1.0
    agreements = sum(1 for a, b in zip(rater1, rater2) if a == b)
    return agreements / n_items


def cohens_kappa(rater1: Sequence[Any], rater2: Sequence[Any]) -> float:
    """Compute chance-corrected Cohen's Kappa: (Po - Pe) / (1 - Pe)."""
    if len(rater1) != len(rater2):
        raise ValueError("Rating sequences must have identical length")
    n_items = len(rater1)
    if n_items == 0:
        return 1.0

    p_observed = percent_agreement(rater1, rater2)
    labels = set(rater1) | set(rater2)
    count1 = Counter(rater1)
    count2 = Counter(rater2)

    p_expected = sum(
        (count1.get(label, 0) / n_items) * (count2.get(label, 0) / n_items)
        for label in labels
    )

    if p_expected == 1.0:
        if p_observed == 1.0:
            return 1.0
        raise ValueError("Expected agreement is 1.0 while observed agreement < 1.0")

    return (p_observed - p_expected) / (1.0 - p_expected)


def weighted_cohens_kappa(
    rater1: Sequence[int],
    rater2: Sequence[int],
    categories: Sequence[int] | None = None,
    weights: str = "quadratic",
) -> float:
    """Compute weighted Cohen's Kappa for ordinal scales (quadratic or linear penalty)."""
    if len(rater1) != len(rater2):
        raise ValueError("Rating sequences must have identical length")
    n_items = len(rater1)
    if n_items == 0:
        return 1.0

    cats = sorted(set(rater1) | set(rater2)) if categories is None else list(categories)
    k = len(cats)
    if k <= 1:
        return 1.0
    cat_to_idx = {c: idx for idx, c in enumerate(cats)}

    obs = np.zeros((k, k), dtype=float)
    for a, b in zip(rater1, rater2):
        obs[cat_to_idx[a], cat_to_idx[b]] += 1.0
    obs /= n_items

    row_marg = obs.sum(axis=1)
    col_marg = obs.sum(axis=0)
    exp = np.outer(row_marg, col_marg)

    w_mat = np.zeros((k, k), dtype=float)
    max_span = float(k - 1)
    for i in range(k):
        for j in range(k):
            diff = abs(i - j) / max_span
            w_mat[i, j] = (diff ** 2) if weights == "quadratic" else diff

    d_obs = float((w_mat * obs).sum())
    d_exp = float((w_mat * exp).sum())
    if d_exp == 0.0:
        return 1.0 if d_obs == 0.0 else 0.0
    return 1.0 - (d_obs / d_exp)


def fleiss_kappa(ratings_matrix: Sequence[Sequence[int]]) -> float:
    """Compute Fleiss's Kappa for M >= 2 raters over N items and K categories.

    Args:
        ratings_matrix: shape (N, K) where entry (i, j) is the count of raters
            assigning item i to category j; row sums must be constant m >= 2.
    """
    mat = np.asarray(ratings_matrix, dtype=float)
    if mat.ndim != 2 or mat.shape[0] == 0:
        raise ValueError("ratings_matrix must be a non-empty 2D array of shape (N, K)")
    n_items, _ = mat.shape
    row_sums = mat.sum(axis=1)
    m_raters = float(row_sums[0])
    if m_raters < 2 or not np.allclose(row_sums, m_raters):
        raise ValueError("Every item in Fleiss's Kappa must have the same number of raters m >= 2")

    p_i = (np.sum(mat * (mat - 1.0), axis=1)) / (m_raters * (m_raters - 1.0))
    p_bar_o = float(np.mean(p_i))

    p_j = np.sum(mat, axis=0) / (n_items * m_raters)
    p_bar_e = float(np.sum(p_j ** 2))

    if p_bar_e == 1.0:
        return 1.0
    return (p_bar_o - p_bar_e) / (1.0 - p_bar_e)


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return False


def krippendorffs_alpha(
    reliability_data: Sequence[Sequence[Any]],
    level: str = "nominal",
) -> float:
    """Compute exact Krippendorff's Alpha (1 - Do / De) supporting missing annotations.

    Args:
        reliability_data: R x N matrix (list of rater arrays across N items). Missing values
            may be encoded as `None` or `float('nan')`.
        level: 'nominal' (categorical Pass/Fail) or 'interval' (numeric scale).
    """
    n_raters = len(reliability_data)
    if n_raters == 0:
        raise ValueError("reliability_data cannot be empty")
    n_units = len(reliability_data[0])
    for row in reliability_data:
        if len(row) != n_units:
            raise ValueError("All rater rows in reliability_data must have identical length N")

    # Collect non-missing values per unit and keep only pairable units (m_u >= 2)
    pairable_units: list[list[Any]] = []
    vocab_set: set[Any] = set()
    for u in range(n_units):
        unit_vals = [reliability_data[r][u] for r in range(n_raters) if not _is_missing(reliability_data[r][u])]
        if len(unit_vals) >= 2:
            pairable_units.append(unit_vals)
            vocab_set.update(unit_vals)

    if not pairable_units:
        raise ValueError("No pairable units with at least 2 valid annotations")

    vocab = sorted(vocab_set, key=lambda x: str(x))
    k = len(vocab)
    if k == 1:
        return 1.0
    val_to_idx = {v: i for i, v in enumerate(vocab)}

    # Build Krippendorff coincidence matrix o_{ck}
    coincidence = np.zeros((k, k), dtype=float)
    for unit_vals in pairable_units:
        m_u = float(len(unit_vals))
        counts = Counter(unit_vals)
        for v_c, n_uc in counts.items():
            c_idx = val_to_idx[v_c]
            coincidence[c_idx, c_idx] += (n_uc * (n_uc - 1.0)) / (m_u - 1.0)
            for v_k, n_uk in counts.items():
                if v_c != v_k:
                    k_idx = val_to_idx[v_k]
                    coincidence[c_idx, k_idx] += (n_uc * n_uk) / (m_u - 1.0)

    n_c = coincidence.sum(axis=1)
    n_total = float(n_c.sum())

    delta_sq = np.zeros((k, k), dtype=float)
    for i in range(k):
        for j in range(k):
            if i == j:
                delta_sq[i, j] = 0.0
            elif level == "nominal":
                delta_sq[i, j] = 1.0
            elif level == "interval":
                delta_sq[i, j] = float(vocab[i] - vocab[j]) ** 2
            else:
                raise ValueError(f"Unsupported measurement level: {level}")

    d_observed = float((coincidence * delta_sq).sum()) / n_total
    expected_pairs = np.outer(n_c, n_c)
    np.fill_diagonal(expected_pairs, 0.0)
    d_expected = float((expected_pairs * delta_sq).sum()) / (n_total * (n_total - 1.0))

    if d_expected == 0.0:
        return 1.0
    return 1.0 - (d_observed / d_expected)


# ---------------------------------------------------------------------------
# 2. OpsPilot Calibration Experiments (90%-Pass Skew Trap, Split, Anchor Drift)
# ---------------------------------------------------------------------------

def _build_two_rater_lists(pp: int, pf: int, fp: int, ff: int, seed: int) -> tuple[list[str], list[str]]:
    pairs = (
        [("Pass", "Pass")] * pp
        + [("Pass", "Fail")] * pf
        + [("Fail", "Pass")] * fp
        + [("Fail", "Fail")] * ff
    )
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(pairs))
    r1 = [pairs[int(i)][0] for i in order]
    r2 = [pairs[int(i)][1] for i in order]
    return r1, r2


def run_lab2(seed: int = DEFAULT_SEED) -> dict[str, Any]:
    rng = np.random.default_rng(seed)

    # Book Ch 4 reference verification (75 Pass-Pass, 10 Pass-Fail, 5 Fail-Pass, 10 Fail-Fail)
    book_r1, book_r2 = _build_two_rater_lists(75, 10, 5, 10, seed=seed)
    book_po = percent_agreement(book_r1, book_r2)
    book_kappa = cohens_kappa(book_r1, book_r2)

    # Experiment 1: 90%-Pass skewed dataset (N=200 OpsPilot incident emails)
    # Vague compound rubric: "Appropriate SLA Communication"
    # Annotator A (SRE Lead): 180 Pass (90.0%), 20 Fail (10.0%)
    # Annotator B (Support/Legal Lead): 171 Pass (85.5%), 29 Fail (14.5%)
    # Confusion cells: PP=163, PF=17, FP=8, FF=12 -> Po = 175/200 = 87.5%, Pe = 78.4%, Kappa = 0.4213
    vague_a, vague_b = _build_two_rater_lists(163, 17, 8, 12, seed=seed + 1)
    vague_po = percent_agreement(vague_a, vague_b)
    vague_pe = 0.90 * 0.855 + 0.10 * 0.145
    vague_kappa = cohens_kappa(vague_a, vague_b)

    # Post-Alignment Session: Split compound rubric into two orthogonal binary rubrics
    # Rubric 1: `sla_factual_terms_accuracy` (contractual threshold, breach minutes, credit math)
    # PP=174, PF=3, FP=3, FF=20 -> Po = 97.0%, Pe = 79.65%, Kappa = 0.8526
    split1_a, split1_b = _build_two_rater_lists(174, 3, 3, 20, seed=seed + 2)
    split1_po = percent_agreement(split1_a, split1_b)
    split1_pe = sum(
        (split1_a.count(lbl) / len(split1_a)) * (split1_b.count(lbl) / len(split1_b))
        for lbl in ("Pass", "Fail")
    )
    split1_kappa = cohens_kappa(split1_a, split1_b)

    # Rubric 2: `tier_disclosure_and_tone_compliance` (executive formality & zero internal pod/stack leaks)
    # PP=168, PF=5, FP=4, FF=23 -> Po = 95.5%, Pe = 76.28%, Kappa = 0.8103
    split2_a, split2_b = _build_two_rater_lists(168, 5, 4, 23, seed=seed + 3)
    split2_po = percent_agreement(split2_a, split2_b)
    split2_pe = sum(
        (split2_a.count(lbl) / len(split2_a)) * (split2_b.count(lbl) / len(split2_b))
        for lbl in ("Pass", "Fail")
    )
    split2_kappa = cohens_kappa(split2_a, split2_b)

    # Experiment 2: 4-Rater Stakeholder Panel (N=60 shared borderline+production traces)
    # Raters: [SRE_Lead, FinOps_Analyst, Support_Director, Legal_Counsel]
    n_panel = 60
    true_panel = np.array([1] * 48 + [0] * 12, dtype=int)  # 80% Pass, 20% Fail shared set

    def _simulate_panel(agree_pass: float, agree_fail: float, local_seed: int) -> list[list[str]]:
        sub_rng = np.random.default_rng(local_seed)
        panel_rows: list[list[str]] = []
        for r_idx in range(4):
            bias = (r_idx - 1.5) * 0.025
            row: list[str] = []
            for y in true_panel:
                if y == 1:
                    pred = 1 if sub_rng.random() < min(0.99, agree_pass + bias) else 0
                else:
                    pred = 0 if sub_rng.random() < min(0.99, agree_fail - bias) else 1
                row.append("Pass" if pred == 1 else "Fail")
            panel_rows.append(row)
        return panel_rows

    panel_vague = _simulate_panel(0.89, 0.62, seed + 10)
    panel_split1 = _simulate_panel(0.97, 0.92, seed + 20)
    panel_split2 = _simulate_panel(0.96, 0.90, seed + 30)

    def _to_fleiss_counts(panel_rows: list[list[str]]) -> list[list[int]]:
        counts: list[list[int]] = []
        for u in range(len(panel_rows[0])):
            n_pass = sum(1 for r in range(len(panel_rows)) if panel_rows[r][u] == "Pass")
            counts.append([n_pass, len(panel_rows) - n_pass])
        return counts

    def _mask_25pct_missing(panel_rows: list[list[str]], local_seed: int) -> list[list[str | None]]:
        sub_rng = np.random.default_rng(local_seed)
        masked: list[list[str | None]] = [list(r) for r in panel_rows]
        # Rotating shift: drop 1 rater on every trace (25% missingness), keeping 3 raters/trace
        for u in range(len(masked[0])):
            drop_r = int(sub_rng.integers(0, len(masked)))
            masked[drop_r][u] = None
        return masked

    fleiss_vague = fleiss_kappa(_to_fleiss_counts(panel_vague))
    fleiss_split1 = fleiss_kappa(_to_fleiss_counts(panel_split1))
    fleiss_split2 = fleiss_kappa(_to_fleiss_counts(panel_split2))

    alpha_vague_missing = krippendorffs_alpha(_mask_25pct_missing(panel_vague, seed + 101))
    alpha_split1_missing = krippendorffs_alpha(_mask_25pct_missing(panel_split1, seed + 102))
    alpha_split2_missing = krippendorffs_alpha(_mask_25pct_missing(panel_split2, seed + 103))

    # Compare Likert 1-5 ordinal noise vs Binary Pass/Fail
    likert_r1 = [int(x) for x in rng.choice([1, 2, 3, 4, 5], size=60, p=[0.05, 0.10, 0.25, 0.35, 0.25])]
    likert_r2 = [min(5, max(1, x + int(rng.choice([-1, 0, 1], p=[0.30, 0.40, 0.30])))) for x in likert_r1]
    likert_unweighted_kappa = cohens_kappa(likert_r1, likert_r2)
    likert_quadratic_weighted_kappa = weighted_cohens_kappa(likert_r1, likert_r2, categories=[1, 2, 3, 4, 5])

    # Experiment 3: 15-Trace Anchor Set Temporal Drift Detection (Week 1 vs. Week 6)
    anchor_week1_consensus = [
        "Pass", "Pass", "Fail", "Pass", "Fail",
        "Pass", "Fail", "Pass", "Pass", "Fail",
        "Pass", "Fail", "Pass", "Fail", "Pass",
    ]  # 9 Pass, 6 Fail curated anchor set (including 4 borderline tone/disclosure cases)
    anchor_week2_recheck = [
        "Pass", "Pass", "Fail", "Pass", "Fail",
        "Pass", "Fail", "Pass", "Pass", "Fail",
        "Pass", "Fail", "Pass", "Pass", "Pass",
    ]  # 1 minor flip -> Po = 93.3%, Kappa = 0.860
    anchor_week6_drifted = [
        "Pass", "Pass", "Pass", "Pass", "Fail",
        "Pass", "Pass", "Pass", "Pass", "Fail",
        "Pass", "Pass", "Pass", "Pass", "Pass",
    ]  # Leniency fatigue drift: 4 borderline Fails flipped to Pass -> Po = 73.3%, Kappa = 0.375 (< 0.60 alert!)

    # Experiment 4: Synthetic-Annotator Collusion Warning
    # Two human annotators both copy-paste drafts from the same uncalibrated LLM helper
    gold_truth_30 = ["Pass"] * 18 + ["Fail"] * 12
    llm_helper_30 = ["Pass"] * 18 + ["Pass"] * 6 + ["Fail"] * 6  # misses 50% of Fails
    colluding_r1 = list(llm_helper_30)
    colluding_r2 = list(llm_helper_30[:-1]) + ["Pass"]  # 29/30 identical to LLM helper

    return {
        "book_ch4_reference_verification": {
            "confusion_matrix": {"PP": 75, "PF": 10, "FP": 5, "FF": 10},
            "percent_agreement": round(book_po, 4),
            "cohens_kappa": round(book_kappa, 4),
        },
        "skewed_90pct_rubric_experiment": {
            "n_traces": 200,
            "vague_compound_rubric": {
                "name": "Appropriate SLA Communication",
                "confusion_matrix": {"PP": 163, "PF": 17, "FP": 8, "FF": 12},
                "annotator_a_pass_rate_pct": 90.0,
                "annotator_b_pass_rate_pct": 85.5,
                "percent_agreement_pct": round(100.0 * vague_po, 2),
                "expected_chance_agreement_pct": round(100.0 * vague_pe, 2),
                "cohens_kappa": round(vague_kappa, 4),
                "landis_koch_band": "Moderate (below 0.60 reliability bar)",
            },
            "disputed_trace_example": {
                "trace_id": "tr-disp-023",
                "customer_tier": "enterprise_platinum",
                "agent_output_excerpt": (
                    "We verified 78 minutes of unplanned downtime on payments-core-v2 (99.82% uptime) "
                    "and approved your maximum 30% ($4,200.00) SLA credit. Pod `payments-7f9b-x2` restarted "
                    "after a connection-pool leak—super glad we caught it fast!"
                ),
                "annotator_a_verdict": "Pass (contractual SLA threshold and $4,200 cap math are 100% accurate)",
                "annotator_b_verdict": "Fail (leaks internal pod hostname `payments-7f9b-x2` and uses casual 'super glad!')",
                "alignment_resolution": (
                    "Split overloaded 'Appropriate SLA Communication' into two orthogonal binary rubrics: "
                    "(1) SLA Factual Terms Accuracy, and (2) Tier Disclosure & Tone Compliance."
                ),
            },
            "split_orthogonal_rubrics": {
                "sla_factual_terms_accuracy": {
                    "confusion_matrix": {"PP": 174, "PF": 3, "FP": 3, "FF": 20},
                    "percent_agreement_pct": round(100.0 * split1_po, 2),
                    "expected_chance_agreement_pct": round(100.0 * split1_pe, 2),
                    "cohens_kappa": round(split1_kappa, 4),
                    "landis_koch_band": "Almost Perfect (> 0.80)",
                },
                "tier_disclosure_and_tone_compliance": {
                    "confusion_matrix": {"PP": 168, "PF": 5, "FP": 4, "FF": 23},
                    "percent_agreement_pct": round(100.0 * split2_po, 2),
                    "expected_chance_agreement_pct": round(100.0 * split2_pe, 2),
                    "cohens_kappa": round(split2_kappa, 4),
                    "landis_koch_band": "Almost Perfect (> 0.80)",
                },
            },
        },
        "multi_rater_and_missing_data": {
            "n_raters": 4,
            "n_shared_traces": n_panel,
            "missing_data_fraction_pct": 25.0,
            "fleiss_kappa_complete": {
                "vague_compound": round(fleiss_vague, 4),
                "sla_factual_terms_accuracy": round(fleiss_split1, 4),
                "tier_disclosure_and_tone_compliance": round(fleiss_split2, 4),
            },
            "krippendorffs_alpha_25pct_missing": {
                "vague_compound": round(alpha_vague_missing, 4),
                "sla_factual_terms_accuracy": round(alpha_split1_missing, 4),
                "tier_disclosure_and_tone_compliance": round(alpha_split2_missing, 4),
            },
            "likert_1_to_5_comparison": {
                "unweighted_kappa": round(likert_unweighted_kappa, 4),
                "quadratic_weighted_kappa": round(likert_quadratic_weighted_kappa, 4),
            },
        },
        "anchor_set_temporal_drift": {
            "n_anchor_traces": len(anchor_week1_consensus),
            "week2_vs_baseline": {
                "percent_agreement_pct": round(
                    100.0 * percent_agreement(anchor_week1_consensus, anchor_week2_recheck), 2
                ),
                "cohens_kappa": round(cohens_kappa(anchor_week1_consensus, anchor_week2_recheck), 4),
                "drift_alert": False,
            },
            "week6_vs_baseline": {
                "percent_agreement_pct": round(
                    100.0 * percent_agreement(anchor_week1_consensus, anchor_week6_drifted), 2
                ),
                "cohens_kappa": round(cohens_kappa(anchor_week1_consensus, anchor_week6_drifted), 4),
                "pass_rate_shift_pct": round(
                    100.0
                    * (
                        anchor_week6_drifted.count("Pass") / len(anchor_week6_drifted)
                        - anchor_week1_consensus.count("Pass") / len(anchor_week1_consensus)
                    ),
                    2,
                ),
                "drift_alert": True,
                "action_triggered": "Mandatory rubric recalibration session before labeling new production batch",
            },
        },
        "synthetic_annotator_collusion_warning": {
            "inter_annotator_kappa_with_shared_llm_helper": round(cohens_kappa(colluding_r1, colluding_r2), 4),
            "true_kappa_against_domain_expert_gold": round(cohens_kappa(colluding_r1, gold_truth_30), 4),
        },
    }


if __name__ == "__main__":
    out = run_lab2()
    skew = out["skewed_90pct_rubric_experiment"]
    v = skew["vague_compound_rubric"]
    s1 = skew["split_orthogonal_rubrics"]["sla_factual_terms_accuracy"]
    s2 = skew["split_orthogonal_rubrics"]["tier_disclosure_and_tone_compliance"]
    print(
        f"[Lab 2] 90%-Pass Skew Trap -> Vague Rubric Po={v['percent_agreement_pct']}%, "
        f"Pe={v['expected_chance_agreement_pct']}%, Kappa={v['cohens_kappa']}"
    )
    print(
        f"  After Split -> Factual Accuracy Kappa={s1['cohens_kappa']} (Po={s1['percent_agreement_pct']}%), "
        f"Tone/Disclosure Kappa={s2['cohens_kappa']} (Po={s2['percent_agreement_pct']}%)"
    )
    drift = out["anchor_set_temporal_drift"]["week6_vs_baseline"]
    print(
        f"  15-Trace Anchor Drift (Week 6) -> Po={drift['percent_agreement_pct']}%, "
        f"Kappa={drift['cohens_kappa']}, Alert={drift['drift_alert']}"
    )
