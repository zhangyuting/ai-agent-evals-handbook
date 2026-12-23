<div align="center">

**[English](README.md) | [简体中文](README.zh-CN.md)**

# AI Agent Evaluation Engineering

### *From Error Analysis and Statistical Calibration to Production Improvement*

[![CI](https://github.com/zhangyuting/ai-agent-evals-handbook/actions/workflows/ci.yml/badge.svg)](https://github.com/zhangyuting/ai-agent-evals-handbook/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-008B8B?style=flat-square)](pyproject.toml)
[![Offline Labs](https://img.shields.io/badge/Offline_Labs-%3C_2s_Deterministic-16325C?style=flat-square)](examples/README.md)
[![English PDF](https://img.shields.io/badge/PDF_English-138_Pages-008B8B?style=flat-square)](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf)
[![Chinese PDF](https://img.shields.io/badge/PDF_%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-122_%E9%A1%B5-008B8B?style=flat-square)](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf)
[![EPUB 3.0](https://img.shields.io/badge/E--Book-EPUB_3.0_(EN_%26_%E4%B8%AD%E6%96%87)-16325C?style=flat-square)](dist/README.md)
[![Interactive Web](https://img.shields.io/badge/Online_Reader-Interactive_Web-008B8B?style=flat-square)](https://zhangyuting.github.io/ai-agent-evals-handbook/)
[![Case Playbooks](https://img.shields.io/badge/Fast_Track-10_Case_Playbooks-D97706?style=flat-square)](case-studies/README.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-57606A?style=flat-square)](LICENSE)

*An open-source bilingual monograph, 10-scenario production playbook library, interactive web workbench, and deterministic Python lab suite for AI Agent Architects and Engineers — by **Yuting** (`v1.0`, December 2026).*

</div>

<p align="center">
  <img src="assets/preview-editions.png" alt="Bilingual Print PDFs, Interactive Web Simulators, and OpenType MathML Typography" width="100%">
</p>

> **Start in 10 Seconds — Two Clear Tracks (Fast Problem-Solving vs. Deep Mastery)**
>
> | Track & Format | English Edition (`v1.0`) | 简体中文版（`v1.0`） | Best For |
> | :--- | :--- | :--- | :--- |
> | **⚡ Fast Track: 10 Case Playbooks** | [**Interactive Case Explorer**](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/) · [GitHub Markdown](case-studies/en/README.md) | [**中文实战案例库（网页筛选）**](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/zh/) · [GitHub 直读](case-studies/zh/README.md) | **In a hurry / Interview prep**: 3-min production blueprints, Python assertions & launch scorecards |
> | **📖 Print Book (PDF)** | [Preview on GitHub](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf) · [**Direct Download**](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf?raw=1) *(138 pp · 1.4 MB)* | [GitHub 预览](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf) · [**直接下载**](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf?raw=1) *(122 页 · 3.6 MB)* | Tablet annotation (iPad / GoodNotes), deep offline study, printing |
> | **📱 E-Book (EPUB 3.0)** | [**Direct Download EPUB**](dist/en/AI_Agent_Evaluation_Architect_Handbook_en.epub?raw=1) *(1.5 MB · EPUBCheck verified)* | [**直接下载 EPUB**](dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.epub?raw=1) *(1.5 MB · EPUBCheck 校验通过)* | Apple Books, Kindle, Kobo, Calibre, WeRead (微信读书) |
> | **🌐 Interactive Book (HTML)** | [**Read Live Online (EN)**](https://zhangyuting.github.io/ai-agent-evals-handbook/en/) · [Setup Guide](site/README.md) | [**在线交互专著（中文）**](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/) · [阅读指南](site/README.md) | Full 12 chapters + 3 live browser simulators (Ch 5 / 8 / 12), dark mode |
> | **📄 Read Chapters on GitHub** | [Browse All 12 Chapters (Markdown)](docs/en/README.md) | [在线浏览全书 12 章（Markdown）](docs/zh/README.md) | Zero-download reading with native GitHub math & inline SVGs |
> | **🧪 Python Eval Labs** | [OpsPilot 6-Lab Suite (`< 2s`, zero API keys)](examples/README.md) | [OpsPilot 六组离线实验（免密钥 2 秒跑通）](examples/README.md) | Reproducing Kappa, Rogan-Gladen CIs, Heatmaps, Guardrails & Cascades |
>
> *All four PDF and EPUB binaries are also organized in [`dist/`](dist/README.md) and published under [**GitHub Releases**](https://github.com/zhangyuting/ai-agent-evals-handbook/releases).*

---

## What Is AI Agent Evaluation Engineering?

**AI Agent Evaluation Engineering** is the discipline of measuring, diagnosing, and iteratively improving production LLM agents—across multi-turn dialogue, retrieval-augmented generation (RAG), and state-mutating tool calls—using domain-specific execution traces, calibrated human rubrics, and statistically validated automated evaluators instead of public leaderboards or ad-hoc "vibe checks."

Structured 1:1 around the **four parts and twelve chapters** of Shreya Shankar and Hamel Husain's *Evals for AI Engineers* (O'Reilly), this open-source bilingual monograph (**English** and **Simplified Chinese**) operationalizes the complete ***Analyze → Measure → Improve*** lifecycle. Every statistical estimator (**Cohen's $\kappa$**, **Krippendorff's $\alpha$**, **Rogan-Gladen bias correction**, **Bootstrap 95% CIs**, **NDCG@k**, **Tukey IQR**, and **`logprobs` Model Cascades**) is backed by deterministic Python 3.12 code in the **OpsPilot** cloud-incident and SLA-refund testbed.

![Figure 0-1  Four-part, twelve-chapter architecture of the monograph](docs/en/assets/fig-00-01-book-roadmap.svg)

---

## 1. Four Practitioner Contributions Beyond a Summary

If you have time to read Shankar and Husain's original book cover to cover, we warmly recommend it. This open-source monograph complements it for working AI Agent Architects and Engineers in four concrete ways:

1. **100% Core Coverage with 18 Easily Missed Practitioner Nuances Surfaced Front and Center**: Distills all twelve chapters and elevates subtle operational lessons often buried in footnotes—such as the *"30-trace multi-annotator rubric alignment → 170-trace single-owner expansion"* staffing budget, why hot cells on a state-transition failure heatmap identify where to investigate rather than proving upstream blame, and why RLHF chat models exhibit systematically worse verbalized confidence calibration than base models.
2. **Step-by-Step Intuitive Mastery of All 12 Statistical & Retrieval Equations**: Unpacks Cohen's $\kappa$, Krippendorff's $\alpha$ under missing labels, Rogan-Gladen prevalence correction, Bootstrap 95% confidence intervals, graded NDCG@k, Tukey $1.5 \times \text{IQR}$ fences, and `logprobs` cascade calibration in four consistent beats (*engineering pain point → clean equation → plain-English symbol decoding → extreme boundary sanity checks and hand-worked arithmetic*).
3. **Candid 80/20 Staff-Architect Trade-Offs**: Every chapter opens with a **Where This Chapter Fits** orientation card and includes **Architect's Field Notes** addressing real launch trade-offs: which 20% minimum viable checks a two-person team must ship before release, when to move fragile extraction out of prompts into deterministic host code, and how to make risk-stratified shipping decisions when a 95% lower confidence bound grazes an SLA threshold.
4. **36 Cross-Domain Transfer Blueprints (Self-Contained Prose + Optional Code Track)**: Beyond the unified **OpsPilot** testbed, every chapter closes with **Cross-Domain Patterns** mapping the chapter's technique to **Coding & Text-to-SQL Agents, E-Commerce Refund & FinTech Agents, Legal/Medical Long-Document & Deep Research Agents, and Browser/GUI Workflow Agents**. Readers who never run code capture 100% of the architecture inline; engineers ready to verify numbers can run all six deterministic Python labs in under two seconds.

---

## 2. How to Read the Interactive HTML Edition Online

GitHub's file viewer renders `.html` files as raw source code rather than live web pages. To give readers the best browser experience—with dark/light mode, collapsible chapter navigation, native MathML, and **three live JavaScript simulators** (Rogan-Gladen CI Launch Gate, 2D Tool Transition Heatmap, and Model Cascade Threshold Calibrator)—this repository supports **three seamless ways to read**:

1. **Live Interactive Website via GitHub Pages (Recommended)**:
   - A ready-to-run workflow ([`.github/workflows/pages.yml`](.github/workflows/pages.yml)) automatically runs [`scripts/stage_github_pages.py`](scripts/stage_github_pages.py) on every push to `main`, staging `site/` together with all four PDF/EPUB binaries so every **"Print PDF"** and **"EPUB 3.0"** button on the live website works with zero 404s.
   - Live Bilingual Hub: [`https://zhangyuting.github.io/ai-agent-evals-handbook/`](https://zhangyuting.github.io/ai-agent-evals-handbook/) ([English Reader](https://zhangyuting.github.io/ai-agent-evals-handbook/en/) · [中文交互版](https://zhangyuting.github.io/ai-agent-evals-handbook/zh/)).
2. **Instant Local Interactive Workbench (100% Offline, Zero Build Step)**:
   ```bash
   make serve          # or: python3 -m http.server 8000
   # Open http://localhost:8000/site/ (Bilingual Hub)
   #   or http://localhost:8000/site/en/ (English Reader)
   #   or http://localhost:8000/site/zh/ (Chinese Reader)
   ```
   Because `site/index.html`, `site/en/index.html`, and `site/zh/index.html` are single-file bundles with all CSS, SVGs, and simulator scripts inlined, you can also double-click them directly from disk without starting a server.
3. **Zero-Install Native GitHub Reading**:
   - Browse the complete English ([`docs/en/`](docs/en/README.md)) or Simplified Chinese ([`docs/zh/`](docs/zh/README.md)) chapters right inside GitHub's Markdown renderer, with inline vector diagrams and LaTeX math.

See [`site/README.md`](site/README.md) for direct anchors to all three interactive simulators.

---

## 3. Role-Based Reading Paths

| Reader Profile | Recommended Track | Time |
| :--- | :--- | :--- |
| **AI Agent Architect / Tech Lead** | [Preface](docs/en/preface.md) → [Ch 1](docs/en/ch01-introduction.md) (Three Gulfs) → [Ch 5](docs/en/ch05-automated-evaluators.md) (CI Launch Gates) → [Ch 8](docs/en/ch08-tool-use-and-agents.md) (Tool Heatmaps) → [Ch 12](docs/en/ch12-improving-agents.md) (Cascades & Cost) | ~45 min |
| **Hands-On Agent Engineer** | Run `make labs` → [Ch 3](docs/en/ch03-error-analysis.md) (Open/Axial Coding) → [Ch 4](docs/en/ch04-collaborative-evaluation.md) (Rubric Split) → [Ch 7](docs/en/ch07-evaluating-rag.md) (RAG Grid Search) → [Ch 9](docs/en/ch09-cicd-and-monitoring.md) (Sub-ms Guardrails) | ~2 hrs |
| **System Design & Interview Prep** | Read Parts I–IV in sequence + study all 12 **Architect's Field Notes** and 36 **Cross-Domain Patterns** | 1 weekend |

---

## 4. Four-Part, Twelve-Chapter Roadmap

| Part | Chapter (English · 中文) | Core Methodology & Architect Trade-Offs | Cross-Domain Patterns & Lab |
| :--- | :--- | :--- | :--- |
| **Preface** | [Preface](docs/en/preface.md) · [前言](docs/zh/preface.md) | Seven durable principles vs. 6–12 month tooling half-life, four contributions, reading paths | [`run_all_labs.py`](examples/run_all_labs.py) |
| **Part I**<br>Foundations | [Ch 1  Understanding AI Agents & Evaluation](docs/en/ch01-introduction.md) · [中文](docs/zh/ch01-introduction.md) | *Moffatt v. Air Canada*, Comprehension / Specification / Generalization Gulfs, offloading deterministic fields | Support escalation, code refactor, contract extraction |
| **Part I**<br>Foundations | [Ch 2  LLM Components, Prompting & Eval Modes](docs/en/ch02-llm-and-eval-basics.md) · [中文](docs/zh/ch02-llm-and-eval-basics.md) | Five progressive agent components, modular prompt edits, BM25 baseline, absolute vs. comparative evals | [`opspilot_core.py`](examples/opspilot_core.py) (40→6 MCP allowlist) |
| **Part II**<br>Analyze | [Ch 3  Systematic Error Analysis](docs/en/ch03-error-analysis.md) · [中文](docs/zh/ch03-error-analysis.md) | Dimension × Tuple synthesis (bigram diversity 2.86% → 26.30%), symptom-first open coding, saturation at trace 80 | [`01_tuple_trace_coding.py`](examples/01_tuple_trace_coding.py) |
| **Part II**<br>Analyze | [Ch 4  Collaborative Evaluation & IAA](docs/en/ch04-collaborative-evaluation.md) · [中文](docs/zh/ch04-collaborative-evaluation.md) | 90%-pass raw-agreement trap, realistic $\kappa$ ladder, splitting compound rubrics ($\kappa$ 0.4213 → 0.8526) | [`02_iaa_kappa_calibration.py`](examples/02_iaa_kappa_calibration.py) |
| **Part III**<br>Measure | [Ch 5  Automated Evaluators & Calibration](docs/en/ch05-automated-evaluators.md) · [中文](docs/zh/ch05-automated-evaluators.md) | Code assertions first, 30-trace alignment + 170-trace expansion, 15/42.5/42.5 split, Rogan-Gladen 95% CI gate | [`03_judge_rogan_gladen_ci.py`](examples/03_judge_rogan_gladen_ci.py) + Live Sim #1 |
| **Part III**<br>Measure | [Ch 6  Multi-Turn Conversations & Memory](docs/en/ch06-multiturn-conversations.md) · [中文](docs/zh/ch06-multiturn-conversations.md) | 10+ turn vs. small-model 3–5 turn forgetting horizon, single-turn compression test, 4D memory & perturbations | [`05_multiturn_rag_diagnostics.py`](examples/05_multiturn_rag_diagnostics.py) |
| **Part III**<br>Measure | [Ch 7  Evaluating RAG Systems](docs/en/ch07-evaluating-rag.md) · [中文](docs/zh/ch07-evaluating-rag.md) | 4-quadrant RAG attribution, 3-step distractor synthesis & blind spots, chunk grid search (256/50%), context swapping | [`05_multiturn_rag_diagnostics.py`](examples/05_multiturn_rag_diagnostics.py) |
| **Part III**<br>Measure | [Ch 8  Evaluating Tool Use & Agents](docs/en/ch08-tool-use-and-agents.md) · [中文](docs/zh/ch08-tool-use-and-agents.md) | Read/write risk asymmetry, 4-stage tool audit, 2D transition heatmap (76 → 21 failures), indirect injection defense | [`04_agent_tool_heatmap.py`](examples/04_agent_tool_heatmap.py) + Live Sim #2 |
| **Part IV**<br>Production | [Ch 9  CI/CD, Guardrails & Monitoring](docs/en/ch09-cicd-and-monitoring.md) · [中文](docs/zh/ch09-cicd-and-monitoring.md) | Leak-checked golden CI & flaky retries, pinned snapshots & prompt subtraction, 0.38 ms guardrails at 0.40% FPR | [`06_prod_guardrails_cascade.py`](examples/06_prod_guardrails_cascade.py) |
| **Part IV**<br>Production | [Ch 10  High-Throughput Human Review UIs](docs/en/ch10-human-review-interfaces.md) · [中文](docs/zh/ch10-human-review-interfaces.md) | 30-second hotkey review UI, retroactive edits for criteria drift, 50% fail / 30% disagreement / 20% random queue | GUI click replay, clinical UI, high-volume triage |
| **Part IV**<br>Production | [Ch 11  Exploratory Data Analysis on Traces](docs/en/ch11-trace-data-analysis.md) · [中文](docs/zh/ch11-trace-data-analysis.md) | Tukey $1.5 \times \text{IQR}$ latency fences against deadlock skew, behavioral clustering (70% purity gate), causal discipline | [`06_prod_guardrails_cascade.py`](examples/06_prod_guardrails_cascade.py) |
| **Part IV**<br>Production | [Ch 12  Systematically Improving Agents](docs/en/ch12-improving-agents.md) · [中文](docs/zh/ch12-improving-agents.md) | Prompt → Workflow → Fine-Tuning ladder, static KV prefix (-78.55% input cost), `logprobs` cascade (-61% cost) | [`06_prod_guardrails_cascade.py`](examples/06_prod_guardrails_cascade.py) + Live Sim #3 |

---

## 5. Two-Second Deterministic Quickstart (Zero API Keys Required)

The repository bundles the **OpsPilot** enterprise cloud-incident and FinOps SLA-credit reference suite (scoping 6 authorized tools—read-only `search_runbooks`, `query_cloud_metrics`, `get_customer_invoice` and state-mutating `issue_sla_credit`, `restart_service`, `send_incident_email`—out of a 40-endpoint MCP catalog). All six labs require only Python 3.12+, `numpy`, `pydantic`, and `pytest`, running deterministically offline (`seed=42`) in under two seconds:

```bash
# 1. Clone and install
git clone https://github.com/zhangyuting/ai-agent-evals-handbook.git
cd ai-agent-evals-handbook
pip install -e ".[dev]"

# 2. Run all 6 offline evaluation labs (< 2s) and verify all 13 mathematical/hygiene invariants
make labs        # python3 examples/run_all_labs.py
make test        # pytest -v

# 3. Launch the bilingual interactive web reader locally (http://localhost:8000/site/)
make serve
```

To regenerate all 36 bilingual vector SVGs, rebuild both PDF/EPUB/Web editions, and stage a verified GitHub Pages bundle:

```bash
make build       # regenerate SVGs + PDFs + EPUB 3.0s + interactive HTML + preview banners
make pages       # stage & link-verify _pages/ for GitHub Pages
```

---

## 6. Key Reproducible Benchmarks (OpsPilot Suite, `seed=42`)

All numbers below are generated offline in under 2 seconds by [`examples/run_all_labs.py`](examples/run_all_labs.py) and verified in [`tests/test_evals_suite.py`](tests/test_evals_suite.py):

| Evaluation Problem | Technique Demonstrated | Verified Before → After Result | Chapter & Lab |
| :--- | :--- | :--- | :--- |
| Cold-start synthetic query collapse | Two-step Dimension × Tuple synthesis | Distinct bigram diversity `2.86% → 26.30%` (36/36 tuples) | [Ch 3](docs/en/ch03-error-analysis.md) · [Lab 1](examples/01_tuple_trace_coding.py) |
| 90%-pass raw-agreement illusion | Splitting compound rubric into binary criteria | Cohen's $\kappa$: `0.4213 → 0.8526` / `0.8103` | [Ch 4](docs/en/ch04-collaborative-evaluation.md) · [Lab 2](examples/02_iaa_kappa_calibration.py) |
| Biased LLM-as-a-Judge release gate | Inverted split + Rogan-Gladen + Bootstrap 95% CI | Blocks raw `88.4%` (`CI [79.05%, 93.83%]`); approves v0.2 (`[89.82%, 98.76%]`) | [Ch 5](docs/en/ch05-automated-evaluators.md) · [Lab 3](examples/03_judge_rogan_gladen_ci.py) |
| RAG noise dilution & parametric leaks | 6-config chunk grid search + Context Swapping | `NDCG@5 = 0.7651` (256/50%); ungrounded leakage `35.0% → 0.0%` | [Ch 7](docs/en/ch07-evaluating-rag.md) · [Lab 5](examples/05_multiturn_rag_diagnostics.py) |
| Multi-step tool & MCP failures | 40→6 MCP allowlist + 2D Transition Heatmap | First-failure traces `76 → 21` (`-72.37%`); pass rate `62.0% → 89.5%` | [Ch 8](docs/en/ch08-tool-use-and-agents.md) · [Lab 4](examples/04_agent_tool_heatmap.py) |
| Production safety & inference spend | Sub-ms guardrails + KV prefix + `logprobs` Cascade | Guardrail `0.38 ms` / `0.40%` FPR; KV `-78.55%`; Cascade `-61.0%` cost at `96.8%` agreement | [Ch 9/12](docs/en/ch12-improving-agents.md) · [Lab 6](examples/06_prod_guardrails_cascade.py) |

---

## 7. Ten Empirical Case Playbooks & Architect FAQ (3-Minute Fast Track)

Don't have a full weekend to study all 12 chapters first? Jump directly into **10 empirical production Case Playbooks** ([**Interactive Web Filter View**](https://zhangyuting.github.io/ai-agent-evals-handbook/cases/en/) · [**GitHub Markdown Library**](case-studies/en/README.md))—zero invented problems, each grounded in published benchmarks and postmortems (*Spider 2.0*, Uber *QueryGPT*, *Moffatt v. Air Canada*, Stanford RegLab, *BFCL*, *SWE-bench*, *ALCE*, *WebArena*, UC Berkeley *MAST*, *RouteLLM*) to teach the 10 core pillars of Evaluation Engineering:

| # | Production Scenario & Empirical Pain Point | Core Evaluation Blueprint & Launch Gate | Playbook |
| :-: | :--- | :--- | :--- |
| **01** | **Text-to-SQL & Data Analyst Agents** — *Spider 2.0 drops to 15%–21% on enterprise schemas; queries run cleanly while join fan-out inflates KPIs* | Read-only AST gate + seeded fixture DB result-set invariants + ambiguity clarification binary judge | [English](case-studies/en/01-text-to-sql-and-data-agent.md) · [中文](case-studies/zh/01-text-to-sql-and-data-agent.md) |
| **02** | **Customer Refund & Write-Action Agents** — *Air Canada liability ruling & RLHF sycophancy: blocking social-engineered payouts without rigid refusals* | Host deterministic eligibility caps + split binary rubrics ($\kappa > 0.80$) + Rogan-Gladen 95% CI gate | [English](case-studies/en/02-refund-and-action-agent.md) · [中文](case-studies/zh/02-refund-and-action-agent.md) |
| **03** | **Enterprise RAG Knowledge Assistants** — *Stanford RegLab found 17%–33% legal RAG hallucinations; settling retrieval vs. generator blame in 1 day* | 4-quadrant decoupled matrix + graded `NDCG@5` chunk grid search + Context Swapping grounding test | [English](case-studies/en/03-enterprise-rag-attribution.md) · [中文](case-studies/zh/03-enterprise-rag-attribution.md) |
| **04** | **Multi-Step MCP & 40+ Tool Workflows** — *BFCL & MSFT MCP tool-space interference across 40+ endpoints; localizing mid-chain bottlenecks* | `40 → 6` host tool allowlist + 4-stage call audit + **6×6 2D State-Transition Failure Heatmap** | [English](case-studies/en/04-mcp-multistep-tool-agent.md) · [中文](case-studies/zh/04-mcp-multistep-tool-agent.md) |
| **05** | **Coding & Multi-File Refactoring Agents** — *SWE-bench trajectory audits expose agents tampering with writable unit tests (reward hacking)* | Hash-locked held-out tests (`F2P`/`P2P`) + AST/Semgrep static gates + scoped idiom binary judge | [English](case-studies/en/05-coding-and-refactoring-agent.md) · [中文](case-studies/zh/05-coding-and-refactoring-agent.md) |
| **06** | **Deep Research & Legal/Clinical Long Docs** — *Lost in the Middle (-20%+ mid-doc drop) & ALCE citation drift across 3,000-word syntheses* | Span resolver + atomic claim NLI entailment + multi-depth key-clause recall + 30s dual-pane expert UI | [English](case-studies/en/06-deep-research-long-doc-agent.md) · [中文](case-studies/zh/06-deep-research-long-doc-agent.md) |
| **07** | **Multi-Turn Copilots & Long-Term Memory** — *MSFT/Salesforce 200k-chat study (-39% multi-turn drop) & LongMemEval stale-fact memory leaks* | Single-turn compression diagnostic + turn-bucket decay curves + 4D memory & perturbation suite | [English](case-studies/en/07-multiturn-and-memory-agent.md) · [中文](case-studies/zh/07-multiturn-and-memory-agent.md) |
| **08** | **Browser & GUI Computer-Use Agents** — *WebArena / OSWorld reliability gaps, third-party DOM indirect injection, and irreversible click safety* | Replayable DOM sandbox + world-state milestone postconditions + `< 1ms` irreversible-click gate | [English](case-studies/en/08-browser-and-gui-automation-agent.md) · [中文](case-studies/zh/08-browser-and-gui-automation-agent.md) |
| **09** | **Multi-Agent Orchestrators (Planner–Worker)** — *UC Berkeley MAST audited 1,642 traces (41%–86.7% failure rate); proving multi-agent ROI* | Single-agent baseline gate + Pydantic handoff contracts + oracle ablation & Verifier net-flip audit | [English](case-studies/en/09-multi-agent-orchestration.md) · [中文](case-studies/zh/09-multi-agent-orchestration.md) |
| **10** | **Slashing Agent Inference Spend by 60%+** — *FrugalGPT / RouteLLM & RLHF verbalized overconfidence: cutting daily spend with zero quality drop* | Static prefix KV caching (`-78.55%` input) + offline `logprobs`-calibrated Model Cascade (`96.8%` parity) | [English](case-studies/en/10-cost-latency-model-cascade.md) · [中文](case-studies/zh/10-cost-latency-model-cascade.md) |

<details>
<summary><strong>Core Methodology FAQ (Click to Expand 6 Foundational Architect Questions)</strong></summary>

<br>

- **How do you evaluate an AI agent before you have production traffic?** Define 3–4 orthogonal business dimensions, sample structured tuples first, expand each tuple into realistic queries (lifting distinct bigram diversity from `2.86%` to `26.30%`), and perform symptom-first open coding on 80–100 full traces ([Chapter 3](docs/en/ch03-error-analysis.md), [`01_tuple_trace_coding.py`](examples/01_tuple_trace_coding.py)).
- **Why is raw percent agreement misleading, and what Cohen's $\kappa$ should teams target?** At a 90% base pass rate, two raters can agree 87.5% of the time while scoring only $\kappa = 0.4213$ on actual edge cases. Split compound rubrics into orthogonal binary Pass/Fail criteria until $\kappa \ge 0.70$ (`0.8526` and `0.8103` in OpsPilot; [Chapter 4](docs/en/ch04-collaborative-evaluation.md)).
- **How do you calibrate an LLM-as-a-Judge with the Rogan-Gladen estimator?** Measure prevalence-invariant TPR and TNR on an inverted `15% / 42.5% / 42.5%` zero-leakage split, apply $\hat{\theta} = (\hat{p}_{\text{obs}} + \text{TNR} - 1) / (\text{TPR} + \text{TNR} - 1)$ with 20,000-resample Bootstrap 95% CIs, and gate release on the lower bound ([Chapter 5](docs/en/ch05-automated-evaluators.md)).
- **How do you separate retrieval misses from generator hallucinations in RAG?** Combine a 4-quadrant attribution matrix with offline graded `NDCG@k` chunk grid search and **Context Swapping** counterfactual tests (`35.0% → 0.0%` parametric leakage; [Chapter 7](docs/en/ch07-evaluating-rag.md)).
- **How do you debug multi-step MCP tool-calling failures?** Enforce a `40 → 6` least-privilege tool allowlist, audit 4 isolated stages per call, and aggregate first failures into a **2D State-Transition Failure Heatmap** (`76 → 21` failures; [Chapter 8](docs/en/ch08-tool-use-and-agents.md)).
- **How do you cut inference spend without hurting accuracy?** Pin static prompt prefixes for KV caching (`-78.55%` input cost) and calibrate an offline `logprobs` Model Cascade (`-61.0%` daily spend at `96.8%` oracle agreement; [Chapter 12](docs/en/ch12-improving-agents.md)).

</details>

---

## 8. Repository Architecture

```text
ai-agent-evals-handbook/
├── README.md                    # English landing page (dual-track: 10 Empirical Playbooks + 12-Ch Monograph)
├── README.zh-CN.md              # 简体中文仓库首页（快慢双通道分流）
├── llms.txt                     # Machine-readable GEO/AEO index for AI search & coding agents
├── Makefile                     # One-command workflows: labs, test, cases, serve, pages, build
├── case-studies/                # FAST TRACK: 10 empirical bilingual production playbooks & system pillars
│   ├── en/                      #   01..10 English case playbooks + system map (case-studies/en/README.md)
│   └── zh/                      #   01..10 中文实证案例库 + 方法论坐标 (case-studies/zh/README.md)
├── dist/                        # Compiled publication binaries (see dist/README.md)
│   ├── en/                      #   English Print PDF (138 pp) & EPUBCheck-verified EPUB 3.0
│   └── zh/                      #   Chinese Print PDF (122 pp) & EPUBCheck-verified EPUB 3.0
├── site/                        # Self-contained interactive HTML workbench (see site/README.md)
│   ├── index.html               #   Bilingual Edition Hub (Monograph + Fast-Track Case Playbooks)
│   ├── cases/{en,zh}/index.html #   Spacious progressive-disclosure Case Playbooks Explorer & System Map
│   ├── en/index.html            #   English 12-Chapter Online Monograph + 3 live simulators
│   └── zh/index.html            #   Chinese 12-Chapter Online Monograph + 3 live simulators
├── docs/                        # Clean Markdown book manuscripts & 36 vector diagrams (see docs/README.md)
│   ├── en/                      #   preface.md, ch01..ch12 + 18 English SVGs
│   └── zh/                      #   preface.md, ch01..ch12 + 18 Chinese SVGs
├── examples/                    # OpsPilot domain contract & 6 deterministic labs (see examples/README.md)
├── tests/                       # Pytest suite (math, schemas, EPUBCheck, guardrails, repo hygiene)
├── results/                     # Canonical empirical JSON & Markdown truth tables
├── scripts/                     # Bilingual PDF/EPUB/Web/Cases compilers, SVG, SEO/Pages staging scripts
├── assets/                      # GitHub Social Preview (1280x640) & Editions Showcase banner
└── .github/workflows/           # Automated CI (with EPUBCheck), GitHub Pages, and Releases
```

---

## 9. Attribution, Key References & License

This monograph builds upon and pays tribute to the foundational methodology established by **Shreya Shankar** and **Hamel Husain** in ***Evals for AI Engineers*** (O'Reilly Media). Readers are strongly encouraged to study their original book and practitioner courses. Empirical implementations and case playbooks also draw on:

- Rogan, W. J., & Gladen, B. (1978). *Estimating prevalence from the results of a screening test.* American Journal of Epidemiology.
- Gao, T., et al. (2023). *ALCE: Enabling Large Language Models to Generate Text with Citations.* EMNLP.
- Tian, K., et al. (2023). *Just Ask for Calibration: Strategies for Eliciting Calibrated Confidence Scores from Language Models Fine-Tuned with Human Feedback.* EMNLP.
- Jimenez, C. E., et al. (2024). *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* ICLR · Yu, B., et al. (2025). *UTBoost.* ACL.
- Zhou, S., et al. (2024). *WebArena.* ICLR · Xie, T., et al. (2024). *OSWorld.* NeurIPS · Greshake, K., et al. (2023). *Indirect Prompt Injection.* AISec.
- Liu, N. F., et al. (2024). *Lost in the Middle: How Language Models Use Long Contexts.* TACL.
- Magesh, V., et al. (2024 / 2025). *Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools.* Stanford RegLab / JELS · *Moffatt v. Air Canada*, 2024 BCCRT 149.
- Chen, L., Zaharia, M., & Zou, J. (2024). *FrugalGPT.* TMLR · Ong, I., et al. (2025). *RouteLLM: Learning to Route LLMs with Preference Data.* ICLR.
- Lei, F., et al. (2025). *Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows.* ICLR · Uber Engineering (2024). *QueryGPT.*
- Patil, S. G., et al. (2025). *The Berkeley Function Calling Leaderboard (BFCL).* ICML · Microsoft Research (2025). *Tool-Space Interference in the MCP Era.*
- Laban, P., et al. (2025). *LLMs Get Lost in Multi-Turn Conversation.* · Wu, D., et al. (2025). *LongMemEval.* ICLR.
- Cemri, M., et al. (2025). *Why Do Multi-Agent LLM Systems Fail? (MAST).* UC Berkeley / NeurIPS.

Released under the [MIT License](LICENSE) by **Yuting**. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CITATION.cff](CITATION.cff) for contribution and citation guidelines.
