# Contributing to AI Agent Evaluation Engineering

Thank you for your interest in contributing to **AI Agent Evaluation Engineering: From Error Analysis and Statistical Calibration to Production Improvement** (and its Chinese edition **《AI Agent 评估工程：从误差分析、统计校准到生产级演进》**).

This repository pairs a bilingual 12-chapter engineering monograph with a 100% deterministic, offline-runnable Python evaluation lab suite built around **OpsPilot** (an Enterprise Cloud Incident & FinOps Refund Agent).

---

## Repository Layout

- `docs/en/` — American English monograph chapters (`preface.md`, `ch01-*.md`..`ch12-*.md`) and English SVG figures (`docs/en/assets/`).
- `docs/zh/` — Simplified Chinese monograph chapters (`preface.md`, `ch01-*.md`..`ch12-*.md`) and Chinese SVG figures (`docs/zh/assets/`).
- `examples/` — Self-contained Python 3.12 evaluation labs (`opspilot_core.py`, `01_tuple_trace_coding.py`..`06_prod_guardrails_cascade.py`, and `run_all_labs.py`).
- `tests/` — Mathematical, schema, security, and determinism verification suite (`test_evals_suite.py`).
- `results/` — Canonical empirical outputs (`lab_outputs.json` and `summary_metrics.md`).
- `scripts/` — Bilingual HTML, Print PDF, EPUB 3.0, and vector SVG publication builders.
- `site/` & `dist/` — Compiled online readers (`site/index.html`, `site/en/index.html`, `site/zh/index.html`) and print/ebook editions (`dist/en/`, `dist/zh/`).

---

## Local Setup & Verification

All 6 OpsPilot labs run deterministically offline (`seed=42`) in under 2 seconds with zero paid API keys required:

```bash
python3 -m pip install -e ".[dev]"
python3 examples/run_all_labs.py
pytest -v
```

If you wish to test live LLM completions against your own model provider via LiteLLM:

```bash
python3 -m pip install -e ".[live]"
OPSPILOT_USE_LITELLM=1 OPSPILOT_MODEL="gpt-4o-2024-08-06" python3 examples/run_all_labs.py
```

---

## Contribution Guidelines

1. **Empirical Single Source of Truth**: Every metric, prevalence count, Cohen's $\kappa$, Krippendorff's $\alpha$, Rogan-Gladen point estimate, Bootstrap 95% confidence interval, 2D transition failure count, RAG grid-search score, guardrail false-positive rate, and model-cascade threshold quoted in `docs/en/`, `docs/zh/`, `README.md`, or `README.zh-CN.md` must match `results/lab_outputs.json` and `results/summary_metrics.md` exactly.
2. **Deterministic Offline Execution**: Any new or modified evaluation lab in `examples/` must fix its RNG seed (`DEFAULT_SEED = 42`), execute offline without network calls by default, and keep total `run_all_labs.py` runtime below 5 seconds.
3. **Idiomatic Bilingual Prose**:
   - **English (`docs/en/`)**: Write clear, idiomatic technical prose aligned with canonical terminology from Shreya Shankar & Hamel Husain's *Evals for AI Engineers* (e.g., *Three Gulfs*, *Open/Axial Coding*, *Rogan-Gladen bias correction*, *Transition Failure Heatmap*, *Context Swapping*, *Model Cascades*).
   - **Simplified Chinese (`docs/zh/`)**: Write natural, idiomatic Chinese engineering prose rather than literal translationese; pair core concepts with their canonical English terms on first introduction.
4. **Zero Secrets & Zero PII**: Never commit real API keys, customer data, personal emails, or machine-specific local filesystem paths. Use synthetic identifiers (such as `CUST-1001` or `INV-2026-10411`) in all trace fixtures and unit tests.
5. **Rebuilding Publications**: After updating Markdown chapters or SVG figures, rebuild and verify both language editions via `python3 scripts/build_publication.py --lang all`.

---

## License

By contributing to this repository, you agree that your contributions will be licensed under the [MIT License](LICENSE).
