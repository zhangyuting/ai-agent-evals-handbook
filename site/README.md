# Interactive Online Reader & Simulators · 在线交互阅读器指南

This directory contains three self-contained HTML editions compiled from the bilingual manuscripts and empirical lab outputs:

- `site/index.html` — **Bilingual Edition Hub** (language chooser, PDF/EPUB links, and direct shortcuts to all 3 live simulators)
- `site/en/index.html` — **English Online Monograph** (4 Parts, 12 Chapters, dark/light mode, 18 inline SVGs, 3 live simulators)
- `site/zh/index.html` — **中文在线专著版**（四部分十二章、亮暗主题切换、18 幅矢量图与 3 组实时交互实验台）

> **Why does clicking `site/index.html` on GitHub show HTML source code?**  
> GitHub's repository browser displays `.html` blobs as plain code by design. Use one of the two live viewing options below instead.

## Option 1 — Live Website on GitHub Pages (Recommended)

This repository includes an automated GitHub Pages pipeline ([`.github/workflows/pages.yml`](../.github/workflows/pages.yml) + [`scripts/stage_github_pages.py`](../scripts/stage_github_pages.py)) that deploys `site/` **and** bundles all four PDF/EPUB editions into `dist/` so every download button on the live site works with zero 404 errors.

1. In your GitHub repository, open **Settings → Pages**.
2. Under **Build and deployment → Source**, select **GitHub Actions**.
3. Push to `main` (or trigger the **Deploy Bilingual Interactive Monograph to GitHub Pages** workflow manually).
4. Share your live interactive book URLs:
   - Bilingual Hub: `https://zhangyuting.github.io/ai-agent-evals-handbook/`
   - English Edition: `https://zhangyuting.github.io/ai-agent-evals-handbook/en/`
   - Chinese Edition: `https://zhangyuting.github.io/ai-agent-evals-handbook/zh/`

## Option 2 — Run Locally in One Command (100% Offline)

```bash
# From the repository root:
make serve
# or:
python3 -m http.server 8000
```

Then open in your browser:

- Bilingual Hub: `http://localhost:8000/site/`
- English Interactive Reader: `http://localhost:8000/site/en/`
- Chinese Interactive Reader: `http://localhost:8000/site/zh/`

You can also open `site/index.html`, `site/en/index.html`, or `site/zh/index.html` directly from your file manager (`file://`)—every stylesheet, SVG diagram, and simulator script is inlined with zero external CDN dependencies.

## Direct Anchors to the 3 Live Browser Simulators

Append these anchors to `en/index.html` or `zh/index.html` (both on GitHub Pages and locally):

| Simulator | Chapter | URL Anchor | What You Can Experiment With |
| :--- | :--- | :--- | :--- |
| **Rogan-Gladen 95% CI Launch Gate** | Ch 5 / 第 5 章 | `#lab-widget-1` | Sweep judge TPR/TNR and production sample size to inspect bias-corrected pass rates and launch-blocking lower bounds |
| **2D State-Transition Failure Heatmap** | Ch 8 / 第 8 章 | `#lab-widget-2` | Toggle OpsPilot v0.1 (76 failures) vs. v0.2 (21 failures) and click any cell to inspect trace diagnostics |
| **Model Cascade Threshold Calibrator** | Ch 12 / 第 12 章 | `#lab-widget-3` | Adjust confidence thresholds across proxy vs. frontier models to trade daily cost savings against oracle agreement |
