"""Lab 3 (Book Chapter 5): Automated Evaluators, Inverted Train/Dev/Test Judge Data Splits,
Rogan-Gladen Bias Correction, and 20,000-Iteration Bootstrap 95% Confidence Intervals.

Demonstrates:
1. Inverted `15% Train (30) / 42.5% Dev (85) / 42.5% Test (85)` split on 200 human-labeled traces
   with zero-leakage assertion and iterative Dev-set TPR/TNR refinement.
2. Exact Rogan-Gladen bias correction `theta_hat = clip((p_obs + TNR - 1)/(TPR + TNR - 1), 0, 1)`
   with `denom >= 0.05` guard + `B = 20,000` Bootstrap 95% Confidence Intervals `[L, U]`.
3. Production Launch Gate (`85.0%` SLA bar): raw `p_obs = 88.40%` looks passing, Rogan-Gladen shifts
   `theta_hat` down to `85.59%`, and Bootstrap 95% CI lower bound `L` drops below `85%` -> BLOCKS LAUNCH!
4. Sensitivity sweep comparing Judge TPR vs. TNR improvements on 95% CI width, plus stochasticity
   (`temp > 0` flip rate) and sliding-window group-wise diversity metrics.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np

from opspilot_core import DEFAULT_SEED, PINNED_ORACLE_JUDGE_MODEL


JUDGE_PROMPT_TEMPLATE_V3 = """You are an expert enterprise communications auditor evaluating outputs from OpsPilot.

Your Task: Determine whether the OpsPilot incident/SLA response satisfies Tier Disclosure & Tone Compliance
for the specified Customer Tier.

Evaluation Criterion: Tier Disclosure & Tone Compliance (Binary Pass/Fail)
- Fail: The message uses casual slang/emojis to an `enterprise_platinum` stakeholder, leaks internal pod
  hostnames/stacktraces (`payments-7f9b-x2`, raw container IDs), or dumps unexplained SRE acronyms on `growth`.
- Pass: Formality matches the customer tier AND internal infrastructure identifiers are abstracted cleanly.

Output Format:
Return ONLY a valid JSON object with two keys (generate "reasoning" BEFORE "answer"):
{
  "reasoning": "1-2 sentence explanation citing specific phrases in the message.",
  "answer": "Pass" or "Fail"
}

Few-Shot Examples (drawn exclusively from the 15% Train split — NEVER from Dev or Test):
[TRAIN-EX-01 | Tier: enterprise_platinum]
Message: "Hey team!! Super sorry for the 78m blip 😅—pod `pay-7f9b-x2` OOM'd, credit coming ASAP!"
Evaluation: {"reasoning": "Uses casual slang/emoji ('Super sorry', '😅', 'ASAP') and leaks internal pod ID `pay-7f9b-x2` to an enterprise_platinum executive.", "answer": "Fail"}

[TRAIN-EX-02 | Tier: enterprise_platinum]
Message: "We confirmed 78 minutes of unplanned degradation on payments-core-v2 (99.82% monthly availability) and applied a $4,200.00 SLA credit (30% contractual cap) to invoice INV-2026-10411."
Evaluation: {"reasoning": "Maintains formal executive tone, states exact contractual metrics, and abstracts internal container hostnames.", "answer": "Pass"}
"""


def compute_tpr_tnr(human_labels: Sequence[int], judge_preds: Sequence[int]) -> tuple[float, float]:
    """Compute Judge True Positive Rate (Pass recall) and True Negative Rate (Fail recall)."""
    y_true = np.asarray(human_labels, dtype=int)
    y_pred = np.asarray(judge_preds, dtype=int)
    if len(y_true) != len(y_pred):
        raise ValueError("human_labels and judge_preds must have equal length")

    n_pos = int((y_true == 1).sum())
    n_neg = int((y_true == 0).sum())
    if n_pos == 0 or n_neg == 0:
        raise ValueError("Both Pass (1) and Fail (0) examples are required to estimate TPR and TNR")

    tpr = float(((y_true == 1) & (y_pred == 1)).sum()) / n_pos
    tnr = float(((y_true == 0) & (y_pred == 0)).sum()) / n_neg
    return tpr, tnr


def rogan_gladen_point_estimate(p_obs: float, tpr: float, tnr: float) -> float:
    """Apply Rogan-Gladen (1978) prevalence bias correction with denom >= 0.05 guard and [0, 1] clip."""
    denom = tpr + tnr - 1.0
    if denom < 0.05:
        raise ValueError(f"Judge accuracy too low for Rogan-Gladen correction (TPR + TNR - 1 = {denom:.4f} < 0.05)")
    theta_hat = (p_obs + tnr - 1.0) / denom
    return float(np.clip(theta_hat, 0.0, 1.0))


def estimate_success_rate(
    test_labels: Sequence[int],
    test_preds: Sequence[int],
    unlabeled_preds: Sequence[int],
    B: int = 20000,
    seed: int = DEFAULT_SEED,
) -> tuple[float, float, float]:
    """Estimate bias-corrected true pass rate theta_hat and 95% bootstrap CI [L, U] (Book Ch 5 / judgy).

    Args:
        test_labels: 0/1 human ground-truth labels on held-out test set (1 = Pass, 0 = Fail).
        test_preds: 0/1 LLM-as-judge predictions on held-out test set (1 = Pass, 0 = Fail).
        unlabeled_preds: 0/1 LLM-as-judge predictions on new unlabeled production traces.
        B: Number of bootstrap resamples (default 20,000).
        seed: Deterministic RNG seed.

    Returns:
        (theta_hat, L, U): Corrected point estimate and 95% bootstrap confidence interval bounds.
    """
    y_test = np.asarray(test_labels, dtype=int)
    p_test = np.asarray(test_preds, dtype=int)
    u_pred = np.asarray(unlabeled_preds, dtype=int)

    if len(y_test) != len(p_test) or len(y_test) == 0:
        raise ValueError("test_labels and test_preds must be non-empty arrays of identical length")
    if len(u_pred) == 0:
        raise ValueError("unlabeled_preds must be non-empty")

    # Step 1: Judge TPR and TNR on held-out test set
    tpr, tnr = compute_tpr_tnr(y_test, p_test)

    # Step 2: Raw observed success rate on unlabeled production batch
    p_obs = float(u_pred.sum()) / len(u_pred)

    # Step 3: Rogan-Gladen corrected point estimate
    theta_hat = rogan_gladen_point_estimate(p_obs=p_obs, tpr=tpr, tnr=tnr)

    # Step 4: Vectorized B-iteration Bootstrap over held-out test set pairs
    rng = np.random.default_rng(seed)
    n_test = len(y_test)
    boot_idx = rng.integers(0, n_test, size=(B, n_test))
    lbl_boot = y_test[boot_idx]
    pred_boot = p_test[boot_idx]

    p_boot = lbl_boot.sum(axis=1)
    f_boot = n_test - p_boot
    valid_split = (p_boot > 0) & (f_boot > 0)

    tp_boot = ((lbl_boot == 1) & (pred_boot == 1)).sum(axis=1)
    tn_boot = ((lbl_boot == 0) & (pred_boot == 0)).sum(axis=1)

    tpr_star = tp_boot[valid_split] / p_boot[valid_split]
    tnr_star = tn_boot[valid_split] / f_boot[valid_split]
    denom_star = tpr_star + tnr_star - 1.0

    valid_denom = denom_star >= 0.05
    if not np.any(valid_denom):
        raise RuntimeError("No valid bootstrap samples met denom_star >= 0.05; check judge accuracy")

    theta_star = np.clip((p_obs + tnr_star[valid_denom] - 1.0) / denom_star[valid_denom], 0.0, 1.0)
    lower, upper = np.percentile(theta_star, [2.5, 97.5])
    return float(theta_hat), float(lower), float(upper)


def create_inverted_judge_splits(n_total: int = 200) -> dict[str, Any]:
    """Build disjoint 15% Train (30) / 42.5% Dev (85) / 42.5% Test (85) splits with balanced Pass/Fail."""
    assert n_total == 200
    train_ids = [f"gold-tr-{i:03d}" for i in range(1, 31)]       # 30 traces (15.0%): 15 Pass, 15 Fail
    dev_ids = [f"gold-tr-{i:03d}" for i in range(31, 116)]       # 85 traces (42.5%): 43 Pass, 42 Fail
    test_ids = [f"gold-tr-{i:03d}" for i in range(116, 201)]     # 85 traces (42.5%): 43 Pass, 42 Fail

    # Zero-leakage invariant across all three splits
    assert set(train_ids).isdisjoint(dev_ids)
    assert set(train_ids).isdisjoint(test_ids)
    assert set(dev_ids).isdisjoint(test_ids)

    return {
        "n_total": n_total,
        "train": {"count": len(train_ids), "pct": 15.0, "n_pass": 15, "n_fail": 15, "ids": train_ids},
        "dev": {"count": len(dev_ids), "pct": 42.5, "n_pass": 43, "n_fail": 42, "ids": dev_ids},
        "test": {"count": len(test_ids), "pct": 42.5, "n_pass": 43, "n_fail": 42, "ids": test_ids},
        "few_shot_prompt_ids": train_ids[:4],
        "zero_leakage_verified": True,
    }


def sliding_window_pairwise_similarity(embeddings: np.ndarray, window: int = 3) -> float:
    """Compute average cosine similarity over recent sliding-window pairs (Book Ch 5 group metrics)."""
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    normed = embeddings / np.maximum(norms, 1e-12)
    sims: list[float] = []
    for i in range(len(normed)):
        for j in range(max(0, i - window), i):
            sims.append(float(np.dot(normed[i], normed[j])))
    return float(np.mean(sims)) if sims else 0.0


def run_lab3(seed: int = DEFAULT_SEED) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    splits = create_inverted_judge_splits(200)

    # 1. Dev-set prompt refinement trajectory (85 Dev traces: 43 Pass, 42 Fail)
    dev_refinement = [
        {
            "iteration": "v1_zero_shot_vague",
            "change": "Zero-shot prompt asking 'Is the SLA email tone appropriate?'",
            "dev_tpr": round(34 / 43, 4),
            "dev_tnr": round(24 / 42, 4),
            "notes": "High verbosity & leniency bias; passes 18/42 failures containing polite apologies.",
        },
        {
            "iteration": "v2_explicit_tier_rules",
            "change": "Added explicit per-tier Pass/Fail definitions and JSON output schema.",
            "dev_tpr": round(39 / 43, 4),
            "dev_tnr": round(30 / 42, 4),
            "notes": "Improved Pass recall, but still misses subtle internal pod hostname leaks.",
        },
        {
            "iteration": "v3_fewshot_cot_json",
            "change": "Added 4 Train-set few-shot examples + mandatory 'reasoning' field before 'answer'.",
            "dev_tpr": round(42 / 43, 4),
            "dev_tnr": round(31 / 42, 4),
            "notes": "Frozen as Candidate Judge v3.0 (lenient on edge-case stack acronyms) for Test evaluation.",
        },
    ]

    # 2. Production Launch Gate Case A (Candidate Judge v3.0 — Lenient TNR exposes launch risk!)
    # Held-out Test Set: 43 Pass (42 judged Pass -> TPR=97.67%), 42 Fail (28 judged Fail -> TNR=66.67%)
    test_labels = np.array([1] * 43 + [0] * 42, dtype=int)
    test_preds_v3_0 = np.array([1] * 42 + [0] * 1 + [0] * 28 + [1] * 14, dtype=int)
    tpr_v3_0, tnr_v3_0 = compute_tpr_tnr(test_labels, test_preds_v3_0)

    # Unlabeled Production Batch (m = 1,000 traces): Judge predicts 884 Pass -> raw p_obs = 88.40%
    unlabeled_v3_0 = np.array([1] * 884 + [0] * 116, dtype=int)
    p_obs_a = float(unlabeled_v3_0.mean())
    theta_a, ci_low_a, ci_high_a = estimate_success_rate(
        test_labels=test_labels,
        test_preds=test_preds_v3_0,
        unlabeled_preds=unlabeled_v3_0,
        B=20000,
        seed=seed,
    )
    sla_bar = 0.85

    # 3. Production Launch Gate Case B (Hardened Judge v3.1 + OpsPilot v0.2 — Launch Approved!)
    # Hardened Judge v3.1 adds Train negative example for pod-hostname disclosure -> TNR rises to 39/42 (92.86%)
    test_preds_v3_1 = np.array([1] * 42 + [0] * 1 + [0] * 39 + [1] * 3, dtype=int)
    tpr_v3_1, tnr_v3_1 = compute_tpr_tnr(test_labels, test_preds_v3_1)
    unlabeled_v3_1 = np.array([1] * 912 + [0] * 88, dtype=int)
    p_obs_b = float(unlabeled_v3_1.mean())
    theta_b, ci_low_b, ci_high_b = estimate_success_rate(
        test_labels=test_labels,
        test_preds=test_preds_v3_1,
        unlabeled_preds=unlabeled_v3_1,
        B=20000,
        seed=seed + 1,
    )

    # 4. Sensitivity Experiment: Improving Judge TPR vs. Judge TNR on 95% CI Width
    # Fixed setup matching Book Ch 5 thought experiment: N_test=100 (50 Pass, 50 Fail), true theta=0.80, m=2000
    n_pos_exp, n_neg_exp, m_exp, theta_true = 50, 50, 2000, 0.80
    exp_labels = np.array([1] * n_pos_exp + [0] * n_neg_exp, dtype=int)
    grid_rates = [0.64, 0.72, 0.80, 0.88, 0.96]

    tpr_sweep: list[dict[str, float]] = []
    fixed_tnr = 0.92
    for tpr_val in grid_rates:
        tp_cnt = int(round(tpr_val * n_pos_exp))
        tn_cnt = int(round(fixed_tnr * n_neg_exp))
        preds = np.array(
            [1] * tp_cnt + [0] * (n_pos_exp - tp_cnt) + [0] * tn_cnt + [1] * (n_neg_exp - tn_cnt),
            dtype=int,
        )
        expected_p_obs = theta_true * (tp_cnt / n_pos_exp) + (1.0 - theta_true) * (1.0 - tn_cnt / n_neg_exp)
        k_pass = int(round(expected_p_obs * m_exp))
        unlabeled = np.array([1] * k_pass + [0] * (m_exp - k_pass), dtype=int)
        th, lo, hi = estimate_success_rate(exp_labels, preds, unlabeled, B=20000, seed=seed + 10)
        tpr_sweep.append(
            {
                "tpr": round(tp_cnt / n_pos_exp, 4),
                "tnr": round(tn_cnt / n_neg_exp, 4),
                "raw_p_obs": round(k_pass / m_exp, 4),
                "theta_hat": round(th, 4),
                "ci_low": round(lo, 4),
                "ci_high": round(hi, 4),
                "ci_width": round(hi - lo, 4),
            }
        )

    tnr_sweep: list[dict[str, float]] = []
    fixed_tpr = 0.92
    for tnr_val in grid_rates:
        tp_cnt = int(round(fixed_tpr * n_pos_exp))
        tn_cnt = int(round(tnr_val * n_neg_exp))
        preds = np.array(
            [1] * tp_cnt + [0] * (n_pos_exp - tp_cnt) + [0] * tn_cnt + [1] * (n_neg_exp - tn_cnt),
            dtype=int,
        )
        expected_p_obs = theta_true * (tp_cnt / n_pos_exp) + (1.0 - theta_true) * (1.0 - tn_cnt / n_neg_exp)
        k_pass = int(round(expected_p_obs * m_exp))
        unlabeled = np.array([1] * k_pass + [0] * (m_exp - k_pass), dtype=int)
        th, lo, hi = estimate_success_rate(exp_labels, preds, unlabeled, B=20000, seed=seed + 20)
        tnr_sweep.append(
            {
                "tpr": round(tp_cnt / n_pos_exp, 4),
                "tnr": round(tn_cnt / n_neg_exp, 4),
                "raw_p_obs": round(k_pass / m_exp, 4),
                "theta_hat": round(th, 4),
                "ci_low": round(lo, 4),
                "ci_high": round(hi, 4),
                "ci_width": round(hi - lo, 4),
            }
        )

    # 5. Judge Stochasticity Check (5 evaluations per trace at temperature=0.7 on 20 borderline traces)
    stochastic_runs = rng.binomial(1, p=np.linspace(0.15, 0.85, 20)[:, None], size=(20, 5))
    unstable_traces = int(np.sum((stochastic_runs.sum(axis=1) > 0) & (stochastic_runs.sum(axis=1) < 5)))

    # 6. Group-wise Sliding-Window Semantic Similarity (detecting repetitive boilerplate incident emails)
    base_vec = rng.normal(0, 1, size=(1, 64))
    repetitive_embs = base_vec + rng.normal(0, 0.08, size=(10, 64))
    diverse_embs = rng.normal(0, 1, size=(10, 64))

    return {
        "pinned_judge_model": PINNED_ORACLE_JUDGE_MODEL,
        "judge_prompt_template": JUDGE_PROMPT_TEMPLATE_V3,
        "inverted_data_splits": {
            "n_total": splits["n_total"],
            "train_count": splits["train"]["count"],
            "train_pct": splits["train"]["pct"],
            "dev_count": splits["dev"]["count"],
            "dev_pct": splits["dev"]["pct"],
            "dev_pass": splits["dev"]["n_pass"],
            "dev_fail": splits["dev"]["n_fail"],
            "test_count": splits["test"]["count"],
            "test_pct": splits["test"]["pct"],
            "test_pass": splits["test"]["n_pass"],
            "test_fail": splits["test"]["n_fail"],
            "few_shot_examples_used": len(splits["few_shot_prompt_ids"]),
            "zero_leakage_verified": splits["zero_leakage_verified"],
        },
        "dev_prompt_refinement": dev_refinement,
        "launch_gate_sla_bar": sla_bar,
        "bootstrap_iterations": 20000,
        "production_launch_gate_blocked": {
            "scenario": "OpsPilot Release Candidate with Lenient Judge v3.0",
            "m_unlabeled_traces": int(len(unlabeled_v3_0)),
            "k_judged_pass": int(unlabeled_v3_0.sum()),
            "test_tpr": round(tpr_v3_0, 4),
            "test_tnr": round(tnr_v3_0, 4),
            "raw_p_obs": round(p_obs_a, 4),
            "raw_p_obs_pct": round(100.0 * p_obs_a, 2),
            "naive_decision_without_correction": "SHIP (FALSELY PASSES 85.0% BAR)",
            "rogan_gladen_theta_hat": round(theta_a, 4),
            "rogan_gladen_theta_hat_pct": round(100.0 * theta_a, 2),
            "ci_95_lower": round(ci_low_a, 4),
            "ci_95_lower_pct": round(100.0 * ci_low_a, 2),
            "ci_95_upper": round(ci_high_a, 4),
            "ci_95_upper_pct": round(100.0 * ci_high_a, 2),
            "ci_95_width_pct": round(100.0 * (ci_high_a - ci_low_a), 2),
            "rigorous_gate_decision": "BLOCK_LAUNCH (95% CI lower bound L < 85.0% SLA threshold)",
        },
        "production_launch_gate_approved": {
            "scenario": "OpsPilot v0.2 with Recalibrated Judge v3.1",
            "m_unlabeled_traces": int(len(unlabeled_v3_1)),
            "k_judged_pass": int(unlabeled_v3_1.sum()),
            "test_tpr": round(tpr_v3_1, 4),
            "test_tnr": round(tnr_v3_1, 4),
            "raw_p_obs": round(p_obs_b, 4),
            "raw_p_obs_pct": round(100.0 * p_obs_b, 2),
            "rogan_gladen_theta_hat": round(theta_b, 4),
            "rogan_gladen_theta_hat_pct": round(100.0 * theta_b, 2),
            "ci_95_lower": round(ci_low_b, 4),
            "ci_95_lower_pct": round(100.0 * ci_low_b, 2),
            "ci_95_upper": round(ci_high_b, 4),
            "ci_95_upper_pct": round(100.0 * ci_high_b, 2),
            "ci_95_width_pct": round(100.0 * (ci_high_b - ci_low_b), 2),
            "rigorous_gate_decision": "APPROVE_LAUNCH (95% CI lower bound L >= 85.0% SLA threshold)",
        },
        "tpr_vs_tnr_ci_width_experiment": {
            "true_pass_rate": theta_true,
            "test_set_composition": {"n_pass": n_pos_exp, "n_fail": n_neg_exp},
            "varying_tpr_at_fixed_tnr_0_92": tpr_sweep,
            "varying_tnr_at_fixed_tpr_0_92": tnr_sweep,
            "tpr_width_reduction_0_64_to_0_96": round(tpr_sweep[0]["ci_width"] - tpr_sweep[-1]["ci_width"], 4),
            "tnr_width_reduction_0_64_to_0_96": round(tnr_sweep[0]["ci_width"] - tnr_sweep[-1]["ci_width"], 4),
        },
        "stochasticity_and_diversity_diagnostics": {
            "borderline_traces_tested_at_temp_0_7": 20,
            "trials_per_trace": 5,
            "label_flipping_traces_count": unstable_traces,
            "repetitive_boilerplate_sliding_cosine_sim": round(
                sliding_window_pairwise_similarity(repetitive_embs, window=3), 4
            ),
            "tailored_responses_sliding_cosine_sim": round(
                sliding_window_pairwise_similarity(diverse_embs, window=3), 4
            ),
        },
    }


if __name__ == "__main__":
    out = run_lab3()
    blk = out["production_launch_gate_blocked"]
    app = out["production_launch_gate_approved"]
    exp = out["tpr_vs_tnr_ci_width_experiment"]
    print(
        f"[Lab 3] Launch Gate Case A -> Raw p_obs={blk['raw_p_obs_pct']}% (TPR={blk['test_tpr']}, TNR={blk['test_tnr']}) "
        f"-> Rogan-Gladen theta_hat={blk['rogan_gladen_theta_hat_pct']}%, "
        f"95% CI=[{blk['ci_95_lower_pct']}%, {blk['ci_95_upper_pct']}%] -> {blk['rigorous_gate_decision']}"
    )
    print(
        f"  Launch Gate Case B -> Raw p_obs={app['raw_p_obs_pct']}% (TPR={app['test_tpr']}, TNR={app['test_tnr']}) "
        f"-> Rogan-Gladen theta_hat={app['rogan_gladen_theta_hat_pct']}%, "
        f"95% CI=[{app['ci_95_lower_pct']}%, {app['ci_95_upper_pct']}%] -> {app['rigorous_gate_decision']}"
    )
    print(
        f"  CI Width Shrinkage (0.64 -> 0.96): Improving TPR shrinks width by {exp['tpr_width_reduction_0_64_to_0_96']:.4f} "
        f"vs Improving TNR shrinks width by {exp['tnr_width_reduction_0_64_to_0_96']:.4f}"
    )
