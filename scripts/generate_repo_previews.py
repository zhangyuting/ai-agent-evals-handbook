#!/usr/bin/env python3
"""Generate publication-grade GitHub showcase visuals for the repository README and Social Preview.

Produces two crisp, self-contained PNG assets directly from the compiled PDFs and live Web Reader:
- assets/social-preview.png    (1280x640 GitHub Social Preview & Open Graph card)
- assets/preview-editions.png  (1440x520 3-panel showcase: Bilingual PDF Covers, Live Web Simulator,
                                and OpenType MathML & Callout Typography)
"""

from __future__ import annotations

import base64
from pathlib import Path
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
ASSETS_DIR = REPO_ROOT / "assets"
DIST_EN_PDF = REPO_ROOT / "dist" / "en" / "AI_Agent_Evaluation_Architect_Handbook_en.pdf"
DIST_ZH_PDF = REPO_ROOT / "dist" / "zh" / "AI_Agent_Evaluation_Architect_Handbook_zh.pdf"
SITE_EN_HTML = REPO_ROOT / "site" / "en" / "index.html"


def _b64_png(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def _render_pdf_page(pdf_path: Path, page_num: int, out_prefix: Path, dpi: int = 160) -> Path:
    subprocess.run(
        [
            "pdftoppm",
            "-png",
            "-r",
            str(dpi),
            "-f",
            str(page_num),
            "-l",
            str(page_num),
            str(pdf_path),
            str(out_prefix),
        ],
        check=True,
    )
    matches = sorted(out_prefix.parent.glob(f"{out_prefix.name}-*.png"))
    if not matches:
        raise FileNotFoundError(f"Failed to render page {page_num} of {pdf_path}")
    return matches[0]


def _find_formula_page(pdf_path: Path, marker: str, fallback: int) -> int:
    txt = subprocess.check_output(["pdftotext", str(pdf_path), "-"], text=True)
    for idx, page in enumerate(txt.split("\x0c"), start=1):
        if "Rogan-Gladen" in page and marker in page:
            return idx
    return fallback


def generate_previews() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    en_math_page = _find_formula_page(DIST_EN_PDF, "5-2", fallback=60)
    zh_math_page = _find_formula_page(DIST_ZH_PDF, "5-2", fallback=54)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        en_cover = _render_pdf_page(DIST_EN_PDF, 1, tmp_dir / "en_cover", dpi=170)
        zh_cover = _render_pdf_page(DIST_ZH_PDF, 1, tmp_dir / "zh_cover", dpi=170)
        en_math = _render_pdf_page(DIST_EN_PDF, en_math_page, tmp_dir / "en_math", dpi=170)
        zh_math = _render_pdf_page(DIST_ZH_PDF, zh_math_page, tmp_dir / "zh_math", dpi=170)
        sim_shot = tmp_dir / "simulator.png"

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )

            # 1. Capture live interactive simulator (#lab-widget-2: 2D State-Transition Failure Heatmap)
            sim_page = browser.new_page(viewport={"width": 1060, "height": 900}, device_scale_factor=2)
            sim_page.emulate_media(color_scheme="light", reduced_motion="reduce")
            sim_page.goto(SITE_EN_HTML.as_uri(), wait_until="load")
            sim_page.evaluate(
                """() => {
                    const w = document.querySelector('#lab-widget-2');
                    const host = document.createElement('div');
                    host.style.cssText = 'padding:16px;background:#ffffff;max-width:960px;margin:0 auto;';
                    host.appendChild(w);
                    document.body.innerHTML = '';
                    document.body.style.background = '#ffffff';
                    document.body.appendChild(host);
                }"""
            )
            sim_page.locator("#lab-widget-2").screenshot(path=str(sim_shot), animations="disabled")
            sim_page.close()

            en_cover_uri = _b64_png(en_cover)
            zh_cover_uri = _b64_png(zh_cover)
            en_math_uri = _b64_png(en_math)
            zh_math_uri = _b64_png(zh_math)
            sim_uri = _b64_png(sim_shot)

            # 2. Render GitHub Social Preview (1280x640)
            social_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1280px; height: 640px; overflow: hidden;
    background: linear-gradient(135deg, #f8fafc 0%, #eef6f7 55%, #e3f1f2 100%);
    font-family: system-ui, -apple-system, "Inter", "Noto Sans CJK SC", sans-serif;
    color: #16325c;
    position: relative;
  }}
  .top-band {{
    position: absolute; top: 0; left: 0; right: 0; height: 10px;
    background: linear-gradient(90deg, #0d9488 0%, #14b8a6 72%, #f59e0b 72%, #fbbf24 100%);
  }}
  .wrap {{
    display: grid; grid-template-columns: 1.25fr 0.95fr;
    align-items: center; gap: 36px;
    height: 100%; padding: 54px 64px;
  }}
  .kicker {{
    display: inline-flex; align-items: center; gap: 10px;
    font-size: 14px; font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase;
    color: #007777; background: rgba(0, 139, 139, 0.1);
    border: 1px solid rgba(0, 139, 139, 0.25);
    padding: 7px 14px; border-radius: 999px; margin-bottom: 22px;
  }}
  h1 {{
    font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif;
    font-size: 52px; line-height: 1.12; font-weight: 700; color: #0f2544;
    margin-bottom: 14px; letter-spacing: -0.015em;
  }}
  .zh-title {{
    font-family: "Noto Serif CJK SC", "Source Han Serif SC", serif;
    font-size: 26px; font-weight: 700; color: #007777; margin-bottom: 18px;
  }}
  .sub {{
    font-size: 20px; line-height: 1.5; color: #334155; margin-bottom: 28px;
    max-width: 620px;
  }}
  .pills {{
    display: grid; grid-template-columns: repeat(2, max-content); gap: 10px 12px;
  }}
  .pill {{
    font-size: 14px; font-weight: 600; color: #16325c;
    background: #ffffff; border: 1px solid #cbd5e1;
    padding: 8px 14px; border-radius: 8px;
    box-shadow: 0 2px 6px rgba(15, 37, 68, 0.06);
  }}
  .pill strong {{ color: #008b8b; }}
  .visual {{
    position: relative; height: 480px; display: flex; align-items: center; justify-content: center;
  }}
  .book {{
    position: absolute; width: 256px; border-radius: 6px;
    border: 1px solid rgba(22, 50, 92, 0.16);
    box-shadow: 0 22px 44px rgba(15, 37, 68, 0.2), 0 4px 12px rgba(15, 37, 68, 0.08);
    background: #fff; overflow: hidden;
  }}
  .book img {{ display: block; width: 100%; height: auto; }}
  .book-zh {{
    transform: translate(86px, 26px) rotate(4.5deg);
    z-index: 1;
  }}
  .book-en {{
    transform: translate(-54px, -14px) rotate(-3deg);
    z-index: 2;
  }}
  .footer-bar {{
    position: absolute; bottom: 22px; left: 64px; right: 64px;
    display: flex; justify-content: space-between; align-items: center;
    font-size: 13px; color: #64748b; border-top: 1px solid rgba(22, 50, 92, 0.1);
    padding-top: 12px;
  }}
</style>
</head>
<body>
  <div class="top-band"></div>
  <div class="wrap">
    <div>
      <div class="kicker">Open-Source Bilingual Monograph · English &amp; 简体中文</div>
      <h1>AI Agent Evaluation Engineering</h1>
      <div class="zh-title">AI Agent 评估工程：从误差分析、统计校准到生产级持续改进</div>
      <p class="sub">
        A four-part, twelve-chapter practitioner monograph &amp; deterministic Python lab suite for building trustworthy AI agents.
      </p>
      <div class="pills">
        <div class="pill"><strong>Print PDF</strong> · EN 138p &amp; 中文 122p</div>
        <div class="pill"><strong>EPUB 3.0</strong> · Native MathML &amp; SVGs</div>
        <div class="pill"><strong>Interactive Web</strong> · 3 Live Simulators</div>
        <div class="pill"><strong>6 Python Labs</strong> · &lt; 2s Zero-API Offline</div>
      </div>
    </div>
    <div class="visual">
      <div class="book book-zh"><img src="{zh_cover_uri}" alt="Chinese PDF Cover"></div>
      <div class="book book-en"><img src="{en_cover_uri}" alt="English PDF Cover"></div>
    </div>
  </div>
  <div class="footer-bar">
    <span>By <strong>Yuting</strong> · Inspired by <em>Evals for AI Engineers</em> (Shreya Shankar &amp; Hamel Husain) · OpsPilot Suite</span>
    <span>v1.0 · December 2026 · MIT License</span>
  </div>
</body>
</html>"""
            page = browser.new_page(viewport={"width": 1280, "height": 640}, device_scale_factor=1)
            page.set_content(social_html, wait_until="load")
            page.screenshot(path=str(ASSETS_DIR / "social-preview.png"))
            page.close()

            # 3. Render 3-Panel Editions Showcase Banner (1440x520)
            showcase_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1440px; height: 520px; overflow: hidden;
    background: #f8fafc;
    font-family: system-ui, -apple-system, "Inter", "Noto Sans CJK SC", sans-serif;
    color: #1f2328;
    padding: 24px 28px;
  }}
  .grid {{
    display: grid; grid-template-columns: 1fr 1.38fr 1fr; gap: 22px; height: 100%;
  }}
  .card {{
    background: #ffffff;
    border: 1px solid #d0d7de;
    border-top: 3.5px solid #008b8b;
    border-radius: 10px;
    display: flex; flex-direction: column; justify-content: space-between;
    overflow: hidden;
    box-shadow: 0 6px 20px rgba(15, 37, 68, 0.06);
  }}
  .stage {{
    flex: 1; position: relative;
    background: linear-gradient(180deg, #f3f7f9 0%, #eaf2f4 100%);
    display: flex; align-items: center; justify-content: center;
    padding: 16px; overflow: hidden;
  }}
  .cap {{
    padding: 13px 16px 14px;
    border-top: 1px solid #e2e8f0;
    background: #ffffff;
  }}
  .cap-tag {{
    font-size: 11px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase;
    color: #008b8b; margin-bottom: 3px;
  }}
  .cap-title {{
    font-size: 15px; font-weight: 700; color: #16325c; margin-bottom: 2px;
  }}
  .cap-sub {{
    font-size: 12.5px; color: #57606a;
  }}
  .fan-wrap {{
    position: relative; width: 100%; height: 320px;
    display: flex; align-items: center; justify-content: center;
  }}
  .page-thumb {{
    position: absolute; width: 200px; border-radius: 4px;
    border: 1px solid rgba(22, 50, 92, 0.18);
    box-shadow: 0 12px 26px rgba(15, 37, 68, 0.18);
    background: #ffffff; overflow: hidden;
  }}
  .page-thumb img {{ display: block; width: 100%; height: auto; }}
  .p-left {{ transform: translate(-58px, -4px) rotate(-3deg); z-index: 2; }}
  .p-right {{ transform: translate(62px, 12px) rotate(3.5deg); z-index: 1; }}
  .browser-frame {{
    width: 100%; height: 330px;
    background: #ffffff; border-radius: 8px;
    border: 1px solid #cbd5e1;
    box-shadow: 0 12px 28px rgba(15, 37, 68, 0.14);
    overflow: hidden; display: flex; flex-direction: column;
  }}
  .browser-dots {{
    height: 30px; background: #f1f5f9; border-bottom: 1px solid #e2e8f0;
    display: flex; align-items: center; gap: 6px; padding: 0 12px; flex-shrink: 0;
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }}
  .d1 {{ background: #f87171; }} .d2 {{ background: #fbbf24; }} .d3 {{ background: #34d399; }}
  .url-bar {{
    margin-left: 8px; font-size: 11px; color: #475569; background: #ffffff;
    border: 1px solid #cbd5e1; border-radius: 4px; padding: 2px 10px;
    font-family: ui-monospace, Menlo, monospace; white-space: nowrap;
  }}
  .browser-body {{
    flex: 1; overflow: hidden; background: #ffffff; padding: 6px;
    display: flex; align-items: flex-start; justify-content: center;
  }}
  .browser-body img {{
    width: 100%; height: auto; display: block; border-radius: 4px;
  }}
</style>
</head>
<body>
  <div class="grid">
    <div class="card">
      <div class="stage">
        <div class="fan-wrap">
          <div class="page-thumb p-left"><img src="{en_cover_uri}" alt="English Cover"></div>
          <div class="page-thumb p-right"><img src="{zh_cover_uri}" alt="Chinese Cover"></div>
        </div>
      </div>
      <div class="cap">
        <div class="cap-tag">Print-Ready PDF &amp; EPUB 3.0</div>
        <div class="cap-title">Bilingual A4 Editions (EN &amp; 中文)</div>
        <div class="cap-sub">Two-pass exact TOC · 36 vector diagrams · Apple Books &amp; Kindle</div>
      </div>
    </div>

    <div class="card">
      <div class="stage">
        <div class="browser-frame">
          <div class="browser-dots">
            <span class="dot d1"></span><span class="dot d2"></span><span class="dot d3"></span>
            <span class="url-bar">Interactive Monograph · Live Simulators (Ch 5 / Ch 8 / Ch 12)</span>
          </div>
          <div class="browser-body">
            <img src="{sim_uri}" alt="Live 2D State-Transition Failure Heatmap Simulator">
          </div>
        </div>
      </div>
      <div class="cap">
        <div class="cap-tag">Zero-Backend Web Workbench (GitHub Pages)</div>
        <div class="cap-title">Interactive Online Monograph &amp; 3 Simulators</div>
        <div class="cap-sub">Rogan-Gladen CI Gate · 2D Tool Transition Heatmap · Model Cascade Calibrator</div>
      </div>
    </div>

    <div class="card">
      <div class="stage">
        <div class="fan-wrap">
          <div class="page-thumb p-left"><img src="{en_math_uri}" alt="English Formula Page"></div>
          <div class="page-thumb p-right"><img src="{zh_math_uri}" alt="Chinese Formula Page"></div>
        </div>
      </div>
      <div class="cap">
        <div class="cap-tag">OpenType MathML &amp; Cross-Domain Patterns</div>
        <div class="cap-title">12 Derived Formulas &amp; 36 Industry Blueprints</div>
        <div class="cap-sub">Four-step derivations · Architect's Field Notes · 6 offline Python labs</div>
      </div>
    </div>
  </div>
</body>
</html>"""
            page2 = browser.new_page(viewport={"width": 1440, "height": 520}, device_scale_factor=1)
            page2.set_content(showcase_html, wait_until="load")
            page2.screenshot(path=str(ASSETS_DIR / "preview-editions.png"))
            page2.close()
            browser.close()

    print(
        f"Generated {ASSETS_DIR / 'social-preview.png'} "
        f"({(ASSETS_DIR / 'social-preview.png').stat().st_size:,} B) and "
        f"{ASSETS_DIR / 'preview-editions.png'} "
        f"({(ASSETS_DIR / 'preview-editions.png').stat().st_size:,} B)"
    )


if __name__ == "__main__":
    generate_previews()
