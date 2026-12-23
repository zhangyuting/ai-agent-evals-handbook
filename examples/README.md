# OpsPilot Deterministic Evaluation Labs · 配套确定性评估实验套件

All six evaluation labs run **100% offline (`seed=42`) in under 2 seconds** with zero API keys required, generating the exact empirical metrics cited across all twelve chapters in [`results/lab_outputs.json`](../results/lab_outputs.json) and [`results/summary_metrics.md`](../results/summary_metrics.md).

## Run All Labs & Unit Tests

```bash
pip install -e ".[dev]"
python3 examples/run_all_labs.py
pytest -v
```

## Lab Index

| Script | Corresponding Chapters | Core Algorithms & Verified Empirical Findings |
| :--- | :--- | :--- |
| [`opspilot_core.py`](opspilot_core.py) | Ch 2, Ch 8 | Pydantic v2 schemas for 6 authorized OpsPilot tools (3 read-only + 3 state-mutating) scoped out of a 40-tool MCP catalog, plus optional `OpsPilotLLMBridge` |
| [`01_tuple_trace_coding.py`](01_tuple_trace_coding.py) | Ch 3 | Dimension × Tuple synthetic query generator (distinct bigram ratio `2.86% → 26.30%`), open coding, saturation at trace 80, and `120 × 7` First-Failure vs. Exhaustive matrices |
| [`02_iaa_kappa_calibration.py`](02_iaa_kappa_calibration.py) | Ch 4 | Percent Agreement, Cohen's $\kappa$, Fleiss's $\kappa$, Quadratic Weighted $\kappa$, Krippendorff's $\alpha$ (missing labels), compound rubric split (`0.4213 → 0.8526`), and 6-week anchor-set drift detection |
| [`03_judge_rogan_gladen_ci.py`](03_judge_rogan_gladen_ci.py) | Ch 5 | Zero-leakage 15/42.5/42.5 inverted splits, prevalence-invariant TPR/TNR, Rogan-Gladen correction with denominator guard, and 20,000-resample Bootstrap 95% CI launch gates |
| [`04_agent_tool_heatmap.py`](04_agent_tool_heatmap.py) | Ch 8 | 4-stage tool-call evaluator, MCP remote schema-drift check, `6 × 6` 2D State-Transition Failure Heatmap (`76 → 21` failures, `-72.4%`), and 55-case adversarial injection suite |
| [`05_multiturn_rag_diagnostics.py`](05_multiturn_rag_diagnostics.py) | Ch 6, Ch 7 | Multi-turn length stratification, single-turn compression test, 4D memory & brittleness scoring, 6-config RAG chunking grid search (`NDCG@5 = 0.7651`), and context-swapping grounding check |
| [`06_prod_guardrails_cascade.py`](06_prod_guardrails_cascade.py) | Ch 9, Ch 11, Ch 12 | Sub-millisecond synchronous guardrails (`0.38 ms`, `0.40%` FPR), Tukey $1.5 \times \text{IQR}$ latency fences, behavioral feature clustering, KV prefix cache analysis (`-78.55%`), and `logprobs` model cascade calibration (`-61.0%` cost at `96.8%` oracle agreement) |
| [`run_all_labs.py`](run_all_labs.py) | All | Deterministic orchestrator regenerating `results/lab_outputs.json` and `results/summary_metrics.md` |

## Optional Live LLM Mode

To test live completions via LiteLLM against your own provider:

```bash
pip install -e ".[live]"
OPSPILOT_USE_LITELLM=1 OPSPILOT_MODEL="gpt-4o-2024-08-06" python3 examples/run_all_labs.py
```
