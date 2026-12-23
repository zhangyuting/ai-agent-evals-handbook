#!/usr/bin/env python3
"""Bilingual Three-Target Monograph Publishing Pipeline (zh-CN & en).

Compiles docs/{zh,en}/{preface.md, ch01-*.md .. ch12-*.md} and docs/{zh,en}/assets/fig-*.svg
into decoupled, publication-grade deliverables for each language (--lang zh|en|all):
- dist/{lang}/AI_Agent_Evaluation_Architect_Handbook_{lang}.pdf  (Two-pass A4 Print Book PDF)
- dist/{lang}/AI_Agent_Evaluation_Architect_Handbook_{lang}.epub (Standards-compliant EPUB 3.0)
- site/{lang}/index.html                                         (Self-contained Online Reader + 3 Interactive Labs)
- site/index.html                                                (Self-contained Bilingual Edition Hub)
"""

from __future__ import annotations

import argparse
import base64
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any

from bs4 import BeautifulSoup
import latex2mathml.converter as l2m
import markdown
from playwright.sync_api import sync_playwright
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import (
    BashLexer,
    JsonLexer,
    PythonLexer,
    SqlLexer,
    TextLexer,
    YamlLexer,
    get_lexer_by_name,
)

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DOCS_ROOT = REPO_ROOT / "docs"
RESULTS_JSON = REPO_ROOT / "results" / "lab_outputs.json"
SITE_ROOT = REPO_ROOT / "site"
DIST_ROOT = REPO_ROOT / "dist"

sys.path.insert(0, str(SCRIPT_DIR))
from epub_builder import build_epub3  # noqa: E402
from interactive_labs import (  # noqa: E402
    extract_widget_seeds,
    get_interactive_labs_js,
    render_widget1_html,
    render_widget2_html,
    render_widget3_html,
)

LANG_CONFIG: dict[str, dict[str, Any]] = {
    "zh": {
        "html_lang": "zh-CN",
        "title": "AI Agent 评估工程",
        "subtitle": "从误差分析、统计校准到生产级持续改进",
        "edition": "v1.0",
        "cover_kicker_left": "ENGINEERING MONOGRAPH",
        "cover_kicker_right": "04 PARTS · 12 CHAPTERS",
        "cover_eyebrow": "AI AGENT",
        "cover_display_title": "评估工程",
        "cover_author_label": "作者 · AUTHOR",
        "cover_author_name": "Yuting",
        "cover_version_label": "版本与日期",
        "cover_version_date": "v1.0 · 2026 年 12 月",
        "cover_attribution": "理论体系致敬 Shreya Shankar &amp; Hamel Husain《<em>Evals for AI Engineers</em>》 · 配套 OpsPilot 离线评估实验套件",
        "tp_line1_fmt": "作者：Yuting · 版本：v1.0（2026 年 12 月） · 全书共四部分十二章（约 {count:,} 汉字）",
        "tp_line2": "理论体系致敬 Shreya Shankar &amp; Hamel Husain《<em>Evals for AI Engineers</em>》",
        "tp_line3": "工程实战配套 OpsPilot 离线可复现 Python 3.12 评估实验套件（seed=42）",
        "toc_heading": "目  录",
        "copy_btn": "复制",
        "copy_aria": "复制代码",
        "fig_fallback": "配图",
        "tbl_region_fmt": "{title} 数据表 {idx}",
        "toc_nav_aria": "全书章节目录",
        "toc_ch_start": "本章开头",
        "meta_desc": "系统阐述 AI Agent 评估工程的四部分十二章完整方法论，作者 Yuting，配套 OpsPilot 确定性实验套件与在线交互实验台。",
        "mobile_open_aria": "打开目录",
        "mobile_open_lbl": "☰ 目录",
        "mobile_drawer_aria": "章节目录抽屉",
        "mobile_drawer_title": "全书目录",
        "mobile_close_aria": "关闭目录",
        "mobile_close_lbl": "✕ 关闭",
        "hide_toc": "收起目录",
        "hub_link_lbl": "双语首页",
        "cases_link_href": "../cases/zh/index.html",
        "cases_link_lbl": "实战案例库",
        "switch_lang_href": "../en/index.html",
        "switch_lang_lbl": "English",
        "dl_pdf_top": "下载 PDF",
        "dl_epub_top": "下载 EPUB",
        "theme_aria": "切换深浅色主题",
        "theme_init_lbl": "深色模式",
        "sidebar_aria": "侧边章节目录",
        "hero_kicker": "AI AGENT EVALUATION ENGINEERING · v1.0",
        "hero_btn_pdf": "阅读印刷级 PDF 版",
        "hero_btn_epub": "下载 EPUB 3.0 电子书",
        "hero_btn_lab": "跳转在线交互实验台",
        "hero_btn_cases": "10 大实战案例速查",
        "hero_meta_fmt": "作者：Yuting · 2026 年 12 月 · v1.0 · 四部分十二章（约 {count:,} 汉字） · 理论致敬《<em>Evals for AI Engineers</em>》",
        "footer_line1": "《AI Agent 评估工程：从误差分析、统计校准到生产级持续改进》 · Yuting · v1.0（2026 年 12 月）",
        "footer_line2": "理论致敬：Shreya Shankar &amp; Hamel Husain《<em>Evals for AI Engineers</em>》 · 配套实验基于 OpsPilot 确定性评测套件（seed=42）。",
        "parts": {
            1: {
                "kicker": "PART I",
                "title": "第一部分  评估基础",
                "lead": "本部分包括第 1 章与第 2 章。我们从真实线上故障出发，厘清外围应用工程与 Agent 决策核心的边界，建立贯穿全书的“理解—规范—泛化”三大鸿沟诊断框架，并拆解构成现代 LLM Agent 的五个基础组件与两类基本评估方式。",
            },
            2: {
                "kicker": "PART II",
                "title": "第二部分  分析阶段",
                "lead": "本部分包括第 3 章与第 4 章，聚焦评估闭环的第一步——分析（Analyze）。我们将学习如何跨越冷启动合成高多样性测试请求，通过开放式编码与主轴编码从原始运行轨迹中归纳故障分类体系，并在多人协作中借助一致性检验与准则拆分建立可靠的黄金标准。",
            },
            3: {
                "kicker": "PART III",
                "title": "第三部分  度量阶段",
                "lead": "本部分包括第 5 章至第 8 章，聚焦评估闭环的第二步——度量（Measure）。从确定性代码断言、二元大模型评委与 Rogan-Gladen 统计偏差校正起步，依次深入多轮对话与长期记忆、检索增强生成（RAG）分块调优，以及多步工具调用的四阶段解耦评估与状态转移失败热力图。",
            },
            4: {
                "kicker": "PART IV",
                "title": "第四部分  生产与持续改进",
                "lead": "本部分包括第 9 章至第 12 章，聚焦评估闭环的第三步——改进（Improve）与长期生产运行。我们将串联离线 CI 黄金集、毫秒级同步护栏与异步抽样监控，设计高效的人工轨迹审阅界面，运用探索性数据分析定位海量日志中的隐蔽故障，并系统推进精度提升与模型级联降本。",
            },
        },
    },
    "en": {
        "html_lang": "en",
        "title": "AI Agent Evaluation Engineering",
        "subtitle": "From Error Analysis and Statistical Calibration to Production Improvement",
        "edition": "v1.0",
        "cover_kicker_left": "ENGINEERING MONOGRAPH",
        "cover_kicker_right": "04 PARTS · 12 CHAPTERS",
        "cover_eyebrow": "AI AGENT",
        "cover_display_title": "Evaluation<br>Engineering",
        "cover_author_label": "AUTHOR",
        "cover_author_name": "Yuting",
        "cover_version_label": "VERSION & DATE",
        "cover_version_date": "v1.0 · December 2026",
        "cover_attribution": "Inspired by <em>Evals for AI Engineers</em> (Shreya Shankar &amp; Hamel Husain) · Paired with OpsPilot Evaluation Labs",
        "tp_line1_fmt": "By Yuting · Version 1.0 (December 2026) · Four Parts, Twelve Chapters (~{count:,} Words)",
        "tp_line2": "Inspired by <em>Evals for AI Engineers</em> by Shreya Shankar &amp; Hamel Husain",
        "tp_line3": "Paired with the Deterministic OpsPilot Python 3.12 Evaluation Suite (seed=42)",
        "toc_heading": "Contents",
        "copy_btn": "Copy",
        "copy_aria": "Copy code",
        "fig_fallback": "Diagram",
        "tbl_region_fmt": "{title} Table {idx}",
        "toc_nav_aria": "Book Table of Contents",
        "toc_ch_start": "Chapter Start",
        "meta_desc": "A four-part, twelve-chapter engineering monograph on AI agent evaluation by Yuting, paired with reproducible OpsPilot labs and interactive simulators.",
        "mobile_open_aria": "Open table of contents",
        "mobile_open_lbl": "☰ Contents",
        "mobile_drawer_aria": "Table of contents drawer",
        "mobile_drawer_title": "Contents",
        "mobile_close_aria": "Close table of contents",
        "mobile_close_lbl": "✕ Close",
        "hide_toc": "Hide Contents",
        "hub_link_lbl": "Editions",
        "cases_link_href": "../cases/en/index.html",
        "cases_link_lbl": "Case Playbooks",
        "switch_lang_href": "../zh/index.html",
        "switch_lang_lbl": "简体中文",
        "dl_pdf_top": "PDF",
        "dl_epub_top": "EPUB",
        "theme_aria": "Toggle color theme",
        "theme_init_lbl": "Dark Mode",
        "sidebar_aria": "Chapter Navigation",
        "hero_kicker": "AI AGENT EVALUATION ENGINEERING · v1.0",
        "hero_btn_pdf": "Download Print PDF",
        "hero_btn_epub": "Download EPUB 3.0",
        "hero_btn_lab": "Jump to Interactive Simulators",
        "hero_btn_cases": "10 Field Case Playbooks",
        "hero_meta_fmt": "By Yuting · December 2026 · v1.0 · Four Parts, Twelve Chapters (~{count:,} Words) · Inspired by <em>Evals for AI Engineers</em>",
        "footer_line1": "<em>AI Agent Evaluation Engineering: From Error Analysis and Statistical Calibration to Production Improvement</em> · Yuting · v1.0 (December 2026)",
        "footer_line2": "Conceptual lineage: Shreya Shankar &amp; Hamel Husain, <em>Evals for AI Engineers</em> · Empirical benchmarks powered by the deterministic OpsPilot suite (seed=42).",
        "parts": {
            1: {
                "kicker": "PART I",
                "title": "Part I — Foundations of Evaluation",
                "lead": "Chapters 1 and 2 establish the architectural foundations of application-centric evaluation. Starting from real production failures, we draw the boundary between deterministic application code and the LLM agent core, introduce the Three Gulfs diagnostic compass (Comprehension, Specification, and Generalization), and dissect the five building blocks and two fundamental evaluation modes of modern LLM agents.",
            },
            2: {
                "kicker": "PART II",
                "title": "Part II — The Analyze Phase",
                "lead": "Chapters 3 and 4 focus on Analyze, the first stage of the evaluation lifecycle. We address cold-start dataset synthesis via structured dimension tuples, build domain-specific failure taxonomies from raw execution traces through open and axial coding, and establish trustworthy human gold standards through blind multi-annotator agreement and criterion decomposition.",
            },
            3: {
                "kicker": "PART III",
                "title": "Part III — The Measure Phase",
                "lead": "Chapters 5 through 8 focus on Measure, turning human judgment into scalable automated evaluators. Beginning with deterministic assertions, binary LLM judges, inverted data splits, and Rogan-Gladen prevalence-invariant confidence intervals, we extend the evaluator core to multi-turn conversations and memory, decoupled RAG retrieval and grounding, and four-stage tool-use diagnostics with 2D state-transition failure heatmaps.",
            },
            4: {
                "kicker": "PART IV",
                "title": "Part IV — Production and Continuous Improvement",
                "lead": "Chapters 9 through 12 close the Improve loop in live production. We integrate offline CI golden regression suites, sub-millisecond synchronous guardrails, and asynchronous sampling monitors; design high-throughput 30-second human trace review interfaces; apply exploratory data analysis and behavioral clustering across massive trace logs; and execute a disciplined ladder of accuracy improvements and calibrated model cascades.",
            },
        },
    },
}

CHAPTER_SPECS: list[dict[str, Any]] = [
    {"slug": "preface", "pattern": "preface.md", "part": 0, "part_new": False, "widget": None},
    {"slug": "ch01", "pattern": "ch01-*.md", "part": 1, "part_new": True, "widget": None},
    {"slug": "ch02", "pattern": "ch02-*.md", "part": 1, "part_new": False, "widget": None},
    {"slug": "ch03", "pattern": "ch03-*.md", "part": 2, "part_new": True, "widget": None},
    {"slug": "ch04", "pattern": "ch04-*.md", "part": 2, "part_new": False, "widget": None},
    {"slug": "ch05", "pattern": "ch05-*.md", "part": 3, "part_new": True, "widget": 1},
    {"slug": "ch06", "pattern": "ch06-*.md", "part": 3, "part_new": False, "widget": None},
    {"slug": "ch07", "pattern": "ch07-*.md", "part": 3, "part_new": False, "widget": None},
    {"slug": "ch08", "pattern": "ch08-*.md", "part": 3, "part_new": False, "widget": 2},
    {"slug": "ch09", "pattern": "ch09-*.md", "part": 4, "part_new": True, "widget": None},
    {"slug": "ch10", "pattern": "ch10-*.md", "part": 4, "part_new": False, "widget": None},
    {"slug": "ch11", "pattern": "ch11-*.md", "part": 4, "part_new": False, "widget": None},
    {"slug": "ch12", "pattern": "ch12-*.md", "part": 4, "part_new": False, "widget": 3},
]

LEXER_MAP = {
    "python": PythonLexer,
    "py": PythonLexer,
    "json": JsonLexer,
    "bash": BashLexer,
    "sh": BashLexer,
    "shell": BashLexer,
    "yaml": YamlLexer,
    "yml": YamlLexer,
    "sql": SqlLexer,
    "text": TextLexer,
    "txt": TextLexer,
    "plaintext": TextLexer,
}

ALERT_LABELS: dict[str, dict[str, str]] = {
    "zh": {"NOTE": "说明", "TIP": "提示", "IMPORTANT": "要点", "WARNING": "注意", "CAUTION": "警示"},
    "en": {"NOTE": "Note", "TIP": "Tip", "IMPORTANT": "Important", "WARNING": "Warning", "CAUTION": "Caution"},
}

ROADMAP_PREFIXES = (
    "本章坐标",
    "本章定位",
    "本章导览",
    "全景坐标",
    "阅读路标",
    "核心收获",
    "Where This Chapter Fits",
    "Chapter Coordinates",
    "Chapter Roadmap",
    "Chapter Orientation",
    "At a Glance",
)

INSIGHT_PREFIXES = (
    "架构师手记",
    "架构师洞察",
    "架构师心法",
    "架构师视角",
    "架构师笔记",
    "记忆锚点",
    "一句话记住",
    "实战心法",
    "经验之谈",
    "Architect's Field Notes",
    "Architect’s Field Notes",
    "Architect's Note",
    "Architect’s Note",
    "Architect's Insight",
    "Architect’s Insight",
    "Field Notes",
)

PRACTICE_PREFIXES = (
    "举一反三",
    "实战演练",
    "动手演练",
    "实验演练",
    "Cross-Domain Patterns",
    "Cross-Domain Transfer",
    "Across Domains",
    "Applying This Pattern",
)

REF_FOOTER_PREFIXES = (
    "配套参考实现",
    "配套实现",
    "参考实现",
    "Reference implementation",
    "Companion implementation",
    "Companion script",
    "Companion code",
)


def get_cover_artwork_svg(lang: str = "zh") -> str:
    """High-contrast architectural cover centerpiece: Error Matrix -> Calibrated 95% CI Launch Gate."""
    aria = (
        "High-contrast error transition matrix and calibrated 95 percent confidence interval launch gate"
        if lang == "en"
        else "高对比度状态转移误差矩阵与统计校准置信下界门禁几何主图"
    )
    lbl_gate = "95% CI GATE"
    lbl_stage = "ANALYZE   →   MEASURE   →   IMPROVE"
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 284" role="img" aria-label="{aria}">
  <defs>
    <linearGradient id="cov-panel" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d2f40" stop-opacity="0.78"/>
      <stop offset="100%" stop-color="#071a24" stop-opacity="0.94"/>
    </linearGradient>
    <linearGradient id="cov-teal" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0d9488"/>
      <stop offset="100%" stop-color="#2dd4bf"/>
    </linearGradient>
    <linearGradient id="cov-amber" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#d97706"/>
      <stop offset="100%" stop-color="#fbbf24"/>
    </linearGradient>
    <filter id="cov-glow" x="-30%" y="-40%" width="160%" height="180%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <!-- Subtle dark translucent architectural frame -->
  <rect x="0" y="0" width="600" height="284" rx="12" fill="url(#cov-panel)" stroke="#21536b" stroke-width="1.6"/>
  <line x1="24" y1="242" x2="576" y2="242" stroke="#1e4b60" stroke-width="1.2"/>

  <!-- LEFT PANEL: Bold 4x4 State-Transition / Error Matrix (Big Solid Architectural Tiles) -->
  <!-- Row 0 -->
  <rect x="24"  y="26" width="42" height="42" rx="6" fill="#103245" stroke="#1f526a" stroke-width="1.3"/>
  <rect x="76"  y="26" width="42" height="42" rx="6" fill="#0d6e73" stroke="#14b8a6" stroke-width="1.3"/>
  <rect x="128" y="26" width="42" height="42" rx="6" fill="#103245" stroke="#1f526a" stroke-width="1.3"/>
  <rect x="180" y="26" width="42" height="42" rx="6" fill="#0c4c57" stroke="#197882" stroke-width="1.3"/>

  <!-- Row 1 (Bright Teal calibration anchor at col 2) -->
  <rect x="24"  y="78" width="42" height="42" rx="6" fill="#0c4c57" stroke="#197882" stroke-width="1.3"/>
  <rect x="76"  y="78" width="42" height="42" rx="6" fill="#103245" stroke="#1f526a" stroke-width="1.3"/>
  <rect x="128" y="78" width="42" height="42" rx="6" fill="#14b8a6" stroke="#5eead4" stroke-width="1.8"/>
  <rect x="180" y="78" width="42" height="42" rx="6" fill="#0d6e73" stroke="#14b8a6" stroke-width="1.3"/>

  <!-- Row 2 (Hero Signal Amber Hotspot at col 3) -->
  <rect x="24"  y="130" width="42" height="42" rx="6" fill="#103245" stroke="#1f526a" stroke-width="1.3"/>
  <rect x="76"  y="130" width="42" height="42" rx="6" fill="#2dd4bf" stroke="#99f6e4" stroke-width="1.8"/>
  <rect x="128" y="130" width="42" height="42" rx="6" fill="#0c4c57" stroke="#197882" stroke-width="1.3"/>
  <rect x="180" y="130" width="42" height="42" rx="6" fill="url(#cov-amber)" stroke="#fde68a" stroke-width="2.2" filter="url(#cov-glow)"/>

  <!-- Row 3 -->
  <rect x="24"  y="182" width="42" height="42" rx="6" fill="#0d6e73" stroke="#14b8a6" stroke-width="1.3"/>
  <rect x="76"  y="182" width="42" height="42" rx="6" fill="#103245" stroke="#1f526a" stroke-width="1.3"/>
  <rect x="128" y="182" width="42" height="42" rx="6" fill="#0f766e" stroke="#2dd4bf" stroke-width="1.5"/>
  <rect x="180" y="182" width="42" height="42" rx="6" fill="#103245" stroke="#1f526a" stroke-width="1.3"/>

  <!-- Crisp geometric indicator pips inside primary tiles -->
  <circle cx="149" cy="99"  r="6.2" fill="#061923"/>
  <circle cx="97"  cy="151" r="6.2" fill="#061923"/>
  <circle cx="201" cy="151" r="7.4" fill="#061923"/>
  <circle cx="201" cy="151" r="3.0" fill="#fde68a"/>

  <!-- CENTER BRIDGE: Signal Transfer Axis -->
  <line x1="244" y1="26" x2="244" y2="224" stroke="#1e4b60" stroke-width="1.4" stroke-dasharray="4,5"/>
  <rect x="228" y="149" width="34" height="4" rx="2" fill="#f59e0b"/>
  <polygon points="271,151 258,143.5 258,158.5" fill="#f59e0b"/>

  <!-- RIGHT PANEL: Bold Calibrated 95% CI Convergence Bars & Vertical Launch Gate -->
  <!-- Architectural vertical measurement grid -->
  <line x1="312" y1="26" x2="312" y2="218" stroke="#163c4f" stroke-width="1.2"/>
  <line x1="370" y1="26" x2="370" y2="218" stroke="#163c4f" stroke-width="1.2"/>
  <line x1="486" y1="26" x2="486" y2="218" stroke="#163c4f" stroke-width="1.2"/>
  <line x1="544" y1="26" x2="544" y2="218" stroke="#163c4f" stroke-width="1.2"/>

  <!-- Prominent Vertical SLA Launch Gate Line -->
  <line x1="428" y1="22" x2="428" y2="212" stroke="#ffffff" stroke-width="2.5" stroke-dasharray="6,5" opacity="0.9"/>
  <polygon points="428,13 435,21 428,29 421,21" fill="#f59e0b"/>
  <rect x="382" y="212" width="92" height="21" rx="4" fill="#ffffff"/>
  <text x="428" y="226" text-anchor="middle" font-family="JetBrains Mono, ui-monospace, Menlo, monospace" font-size="10" font-weight="800" letter-spacing="0.8" fill="#071822">{lbl_gate}</text>

  <!-- Bar 1 (v0.1 Blocked: Vibrant Signal Amber crossing left of gate — rendered as rect so gradient never drops!) -->
  <rect x="290" y="49" width="160" height="9" rx="4.5" fill="url(#cov-amber)"/>
  <rect x="288" y="40" width="3.2" height="27" rx="1.6" fill="#fbbf24"/>
  <rect x="448" y="40" width="3.2" height="27" rx="1.6" fill="#fbbf24"/>
  <circle cx="372" cy="53.5" r="9.5" fill="#071822" stroke="#fbbf24" stroke-width="3.8"/>

  <!-- Bar 2 (v0.2 Calibrating: Luminous Teal clearing gate) -->
  <rect x="442" y="96" width="102" height="9" rx="4.5" fill="#0d9488"/>
  <rect x="440" y="87" width="3.2" height="27" rx="1.6" fill="#2dd4bf"/>
  <rect x="542" y="87" width="3.2" height="27" rx="1.6" fill="#2dd4bf"/>
  <circle cx="493" cy="100.5" r="9.5" fill="#14b8a6" stroke="#ccfbf1" stroke-width="2.6"/>

  <!-- Bar 3 (v0.3 Hardened: High-Luminance Mint-Cyan) -->
  <rect x="468" y="143" width="90" height="9" rx="4.5" fill="url(#cov-teal)"/>
  <rect x="466" y="134" width="3.2" height="27" rx="1.6" fill="#5eead4"/>
  <rect x="556" y="134" width="3.2" height="27" rx="1.6" fill="#5eead4"/>
  <circle cx="513" cy="147.5" r="9.5" fill="#2dd4bf" stroke="#ffffff" stroke-width="2.6"/>

  <!-- Bar 4 (v1.0 Production Cascade: Pure White Tight CI Beacon) -->
  <rect x="498" y="189" width="76" height="9.5" rx="4.75" fill="#ffffff" filter="url(#cov-glow)"/>
  <rect x="496" y="180" width="3.4" height="27.5" rx="1.7" fill="#ffffff"/>
  <rect x="572" y="180" width="3.4" height="27.5" rx="1.7" fill="#ffffff"/>
  <circle cx="536" cy="193.75" r="10.2" fill="#2dd4bf" stroke="#ffffff" stroke-width="3.4"/>

  <!-- Bottom Crisp Discipline Strip -->
  <text x="24" y="268" font-family="JetBrains Mono, ui-monospace, Menlo, monospace" font-size="11.5" font-weight="800" letter-spacing="2" fill="#5eead4">{lbl_stage}</text>
  <text x="576" y="268" text-anchor="end" font-family="JetBrains Mono, ui-monospace, Menlo, monospace" font-size="11" font-weight="700" letter-spacing="0.8" fill="#94a3b8">κ · ROGAN-GLADEN · CASCADE</text>
</svg>
""".strip()


def get_hub_brand_mark_svg() -> str:
    """High-contrast Midnight Petrol architectural brand mark matching the redesigned cover."""
    return """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" role="img" aria-label="Evaluation Engineering architectural mark">
  <rect x="4" y="4" width="88" height="88" rx="16" fill="#071822" stroke="#1e4b60" stroke-width="2"/>
  <rect x="4" y="4" width="60" height="7" rx="3" fill="#14b8a6"/>
  <rect x="64" y="4" width="28" height="7" rx="3" fill="#f59e0b"/>
  <!-- 3x2 bold geometric calibration matrix -->
  <rect x="18" y="22" width="16" height="16" rx="3" fill="#0d6e73"/>
  <rect x="40" y="22" width="16" height="16" rx="3" fill="#2dd4bf"/>
  <rect x="62" y="22" width="16" height="16" rx="3" fill="#103245" stroke="#1e4d63" stroke-width="1.5"/>
  <rect x="18" y="44" width="16" height="16" rx="3" fill="#103245" stroke="#1e4d63" stroke-width="1.5"/>
  <rect x="40" y="44" width="16" height="16" rx="3" fill="#14b8a6"/>
  <rect x="62" y="44" width="16" height="16" rx="3" fill="#f59e0b"/>
  <!-- Bold white calibrated CI bar & vertical gate -->
  <line x1="54" y1="67" x2="54" y2="85" stroke="#ffffff" stroke-width="2" stroke-dasharray="3,2" opacity="0.85"/>
  <line x1="18" y1="76" x2="78" y2="76" stroke="#2dd4bf" stroke-width="5" stroke-linecap="round"/>
  <circle cx="64" cy="76" r="5.5" fill="#ffffff" stroke="#071822" stroke-width="2"/>
</svg>
""".strip()


FAVICON_DATA_URI = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='12' fill='%23071822'/%3E"
    "%3Crect x='0' y='0' width='44' height='6' fill='%2314b8a6'/%3E"
    "%3Crect x='44' y='0' width='20' height='6' fill='%23f59e0b'/%3E"
    "%3Crect x='11' y='15' width='13' height='13' rx='2.5' fill='%2314b8a6'/%3E"
    "%3Crect x='27' y='15' width='13' height='13' rx='2.5' fill='%232dd4bf'/%3E"
    "%3Crect x='43' y='15' width='10' height='13' rx='2.5' fill='%2312374a'/%3E"
    "%3Crect x='11' y='31' width='29' height='10' rx='2.5' fill='%2312374a'/%3E"
    "%3Crect x='43' y='31' width='10' height='10' rx='2.5' fill='%23f59e0b'/%3E"
    "%3Cline x1='11' y1='51' x2='53' y2='51' stroke='%23ffffff' stroke-width='4.5' stroke-linecap='round'/%3E"
    "%3Ccircle cx='40' cy='51' r='5' fill='%232dd4bf' stroke='%23ffffff' stroke-width='2'/%3E"
    "%3C/svg%3E"
)


def highlight_code(code: str, lang: str) -> str:
    """Syntax-highlight code body with Pygments (nowrap=True inner tokens)."""
    clean_lang = (lang or "").strip().lower()
    lexer_cls = LEXER_MAP.get(clean_lang)
    if lexer_cls is not None:
        lexer = lexer_cls(stripnl=False)
    elif clean_lang:
        try:
            lexer = get_lexer_by_name(clean_lang, stripnl=False)
        except Exception:
            lexer = TextLexer(stripnl=False)
    else:
        lexer = TextLexer(stripnl=False)
    formatter = HtmlFormatter(nowrap=True)
    return highlight(code.rstrip("\n"), lexer, formatter)


def convert_latex_safe(expr: str, display: str = "inline") -> str:
    """Compile LaTeX math expression to native MathML Core with XML namespace and crisp punctuation spacing."""
    cleaned = expr.strip()
    if not cleaned:
        return ""
    try:
        mml = l2m.convert(cleaned, display=display)
        if 'xmlns="http://www.w3.org/1998/Math/MathML"' not in mml:
            mml = mml.replace("<math", '<math xmlns="http://www.w3.org/1998/Math/MathML"', 1)
        mml = re.sub(r"</mfrac>(\s*<mo[^>]*>[,.;]</mo>)", r'</mfrac><mspace width="0.18em"/>\1', mml)
        return mml
    except Exception:
        tag = "div" if display == "block" else "span"
        return f'<{tag} class="math-fallback"><code>{html.escape(cleaned)}</code></{tag}>'


def svg_to_data_uri(svg_path: Path) -> str:
    """Encode an SVG file into a self-contained data:image/svg+xml;base64 URI."""
    raw = svg_path.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def resolve_chapter_files(docs_dir: Path) -> list[tuple[dict[str, Any], Path]]:
    """Resolve the ordered list of chapter Markdown files present in docs_dir."""
    resolved: list[tuple[dict[str, Any], Path]] = []
    if not docs_dir.exists():
        return resolved
    for spec in CHAPTER_SPECS:
        matches = sorted(docs_dir.glob(spec["pattern"]))
        if matches:
            resolved.append((spec, matches[0]))
    return resolved


def split_heading_number(text: str) -> tuple[str | None, str]:
    """Split '第 3 章  系统化误差分析', 'Chapter 3  Systematic Error Analysis', or '3.2 ...' into (prefix, title)."""
    t = text.strip()
    m_ch_zh = re.match(r"^(第\s*\d+\s*章)\s*[：:\s]\s*(.+)$", t)
    if m_ch_zh:
        return m_ch_zh.group(1), m_ch_zh.group(2).strip()
    m_ch_en = re.match(r"^(Chapter\s+\d+)\s*[:：.—–\-\s]\s*(.+)$", t, flags=re.I)
    if m_ch_en:
        return m_ch_en.group(1), m_ch_en.group(2).strip()
    m_sec = re.match(r"^(\d+\.\d+(?:\.\d+)?)\s+(.+)$", t)
    if m_sec:
        return m_sec.group(1), m_sec.group(2).strip()
    return None, t


def compile_single_chapter(
    md_text: str,
    spec: dict[str, Any],
    seeds: dict[str, Any],
    assets_dir: Path,
    lang: str = "zh",
) -> dict[str, Any]:
    """Compile one Markdown chapter into clean book_html (EPUB), print_html (PDF), and web_html (Reader)."""
    cfg = LANG_CONFIG[lang]
    parts_meta = cfg["parts"]
    slug = spec["slug"]

    code_store_book: dict[str, str] = {}
    inline_code_store: dict[str, str] = {}
    disp_math_store: dict[str, str] = {}
    inline_math_store: dict[str, str] = {}

    def _replace_fence(match: re.Match[str]) -> str:
        indent = match.group(1) or ""
        code_lang = (match.group(2) or "").strip()
        body = match.group(3)
        if indent:
            body = "".join(
                line[len(indent):] if line.startswith(indent) else line
                for line in body.splitlines(keepends=True)
            )
        line_count = len(body.rstrip("\n").splitlines())
        pre_cls = "highlight pre-breakable" if line_count > 16 else "highlight"
        highlighted = highlight_code(body, code_lang)
        key = f"@@CODEBLOCK_{len(code_store_book):04d}@@"
        code_store_book[key] = f'<pre class="{pre_cls}"><code>{highlighted}</code></pre>'
        return f"\n\n{key}\n\n"

    text = re.sub(
        r"^([ \t]*)```([a-zA-Z0-9_+-]*)[ \t]*\n(.*?)^[ \t]*```[ \t]*$",
        _replace_fence,
        md_text,
        flags=re.M | re.S,
    )

    def _replace_inline_code(match: re.Match[str]) -> str:
        raw_inner = re.sub(r"\\\$(\d)", r"$\1", match.group(2))
        key = f"@@INLINECODE_{len(inline_code_store):04d}@@"
        inline_code_store[key] = f"<code>{html.escape(raw_inner)}</code>"
        return key

    text = re.sub(r"(`+)([^`\n]+?)\1", _replace_inline_code, text)
    text = text.replace(r"\$", "@@ESCAPED_DOLLAR@@")

    def _replace_disp_math(match: re.Match[str]) -> str:
        mml = convert_latex_safe(match.group(1), display="block")
        key = f"@@DISPMATH_{len(disp_math_store):04d}@@"
        disp_math_store[key] = f'<div class="math-display">{mml}</div>'
        return f"\n\n{key}\n\n"

    text = re.sub(r"\$\$(.*?)\$\$", _replace_disp_math, text, flags=re.S)

    def _replace_inline_math(match: re.Match[str]) -> str:
        mml = convert_latex_safe(match.group(1), display="inline")
        key = f"@@INLINEMATH_{len(inline_math_store):04d}@@"
        inline_math_store[key] = mml
        return key

    text = re.sub(r"(?<!\$)\$(?!\s)([^\$\n]+?)(?<!\s)\$(?!\$)", _replace_inline_math, text)
    text = text.replace("@@ESCAPED_DOLLAR@@", "$")

    norm_lines: list[str] = []
    raw_lines = text.splitlines()
    for idx_l, line in enumerate(raw_lines):
        if idx_l > 0:
            prev = raw_lines[idx_l - 1]
            if re.match(r"^(\s*[-*+] |\s*\d+\. )", line):
                if (
                    prev.strip()
                    and not re.match(r"^(\s*[-*+] |\s*\d+\. |\s*>|\s*#|\s*\|)", prev)
                    and not prev.startswith("    ")
                ):
                    norm_lines.append("")
            elif re.match(r"^>\s*([-*+] |\d+\. )", line):
                if re.match(r"^>\s*\S", prev) and not re.match(r"^>\s*([-*+] |\d+\. )", prev):
                    norm_lines.append(">")
        norm_lines.append(line)
    text = "\n".join(norm_lines)

    # Keep consecutive Markdown blockquotes separated by blank line(s) as distinct <blockquote> elements
    text = re.sub(r"(?m)^(>.*)\n(?:[ \t]*\n)+(?=>)", r"\1\n\n@@BQSPLIT@@\n\n", text)

    base_html = markdown.markdown(text, extensions=["tables", "sane_lists"])
    base_html = base_html.replace("<p>@@BQSPLIT@@</p>", "").replace("@@BQSPLIT@@", "")

    for k, v in disp_math_store.items():
        base_html = base_html.replace(f"<p>{k}</p>", v).replace(k, v)
    for k, v in inline_math_store.items():
        base_html = base_html.replace(k, v)
    for k, v in inline_code_store.items():
        base_html = base_html.replace(k, v)

    # Keep a single inline <math> glued to immediately adjacent punctuation (never crossing </math>)
    base_html = re.sub(
        r'(<math\b[^>]*display="inline"[^>]*>(?:(?!</math>).)*</math>)([，。；：、？！）》\)\],.;:!?])',
        r'<span class="math-nowrap">\1\2</span>',
        base_html,
    )
    base_html = re.sub(r"(%\s*)([\)\）])", "\\1\u2060\\2", base_html)

    book_raw = base_html
    for k, v in code_store_book.items():
        book_raw = book_raw.replace(f"<p>{k}</p>", v).replace(k, v)

    soup = BeautifulSoup(book_raw, "html.parser")
    alert_map = ALERT_LABELS.get(lang, ALERT_LABELS["zh"])
    colon = ": " if lang == "en" else "："

    # 9a. Classify pedagogical blockquotes (zh & en) and style quiet reference footers
    for bq in soup.find_all("blockquote"):
        first_p = bq.find("p")
        if first_p:
            p_inner = first_p.decode_contents().strip()
            m_al = re.match(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]\s*(?:<br/?>|\n)?\s*", p_inner)
            if m_al:
                lbl = alert_map.get(m_al.group(1), "Note")
                rest = p_inner[m_al.end():].strip()
                new_p = BeautifulSoup(f"<p><strong>{lbl}{colon}</strong>{rest}</p>", "html.parser")
                first_p.replace_with(new_p)
                first_p = bq.find("p")

        lead_strong = first_p.find("strong") if first_p else bq.find("strong")
        lead_txt = lead_strong.get_text(" ", strip=True) if lead_strong else ""
        bq_classes = list(bq.get("class") or [])
        if lead_txt.startswith(ROADMAP_PREFIXES):
            bq_classes.append("callout-roadmap")
        elif lead_txt.startswith(INSIGHT_PREFIXES):
            bq_classes.append("callout-insight")
        elif lead_txt.startswith(PRACTICE_PREFIXES):
            bq_classes.append("callout-practice")

        if len(bq.get_text(strip=True)) > 260:
            bq_classes.append("callout-breakable")
        if bq_classes:
            bq["class"] = bq_classes

        # Unwrap CJK `<em>` inside blockquotes & tag reference implementation footer `<p class="callout-ref">`
        for em_el in list(bq.find_all("em")):
            em_txt = em_el.get_text(strip=True)
            if re.search(r"[\u4e00-\u9fff]", em_txt) or em_txt.startswith(REF_FOOTER_PREFIXES):
                em_el.unwrap()

        all_ps = bq.find_all("p")
        if all_ps:
            last_p = all_ps[-1]
            if last_p.get_text(strip=True).startswith(REF_FOOTER_PREFIXES):
                last_p["class"] = list(last_p.get("class") or []) + ["callout-ref"]

    # 9b. Convert standalone Markdown images into `<figure><img .../><figcaption>...</figcaption></figure>`
    for img in list(soup.find_all("img")):
        alt_txt = (img.get("alt") or "").strip()
        parent = img.parent
        fig = soup.new_tag("figure")
        new_img = soup.new_tag("img", src=img.get("src", ""), alt=alt_txt or cfg["fig_fallback"])
        fig.append(new_img)
        if alt_txt:
            cap = soup.new_tag("figcaption")
            cap.string = alt_txt
            fig.append(cap)
        if parent and parent.name == "p" and len(parent.get_text(strip=True)) == 0:
            parent.replace_with(fig)
        else:
            img.replace_with(fig)

    # 9c. Tag table caption paragraphs (`表3-1 ...` or `Table 3-1 ...`) ONLY when directly preceding `<table>`
    for p_tag in soup.find_all("p"):
        ptxt = p_tag.get_text(" ", strip=True)
        nxt = p_tag.find_next_sibling()
        if (
            nxt is not None
            and nxt.name == "table"
            and re.match(r"^(?:表\s*\d+[-–—.]\d+|Table\s+\d+[-–—.]\d+)\b", ptxt, flags=re.I)
            and not ptxt.endswith(("。", "：", ":", "；", ";", "."))
            and "。" not in ptxt
        ):
            p_tag["class"] = list(p_tag.get("class") or []) + ["table-caption"]

    # 9d. Format Headings & collect TOC entries
    anchor_id = f"{slug}-top"
    full_title = slug.upper()
    ch_num_prefix: str | None = None
    ch_clean_title = full_title

    h1_tag = soup.find("h1")
    if h1_tag:
        raw_h1 = h1_tag.get_text(" ", strip=True)
        full_title = raw_h1
        ch_num_prefix, ch_clean_title = split_heading_number(raw_h1)
        h1_tag["class"] = ["chapter-heading"]
        h1_tag["id"] = f"{slug}-heading"
        h1_tag.clear()
        if ch_num_prefix:
            num_span = soup.new_tag("span", attrs={"class": "section-header-number"})
            num_span.string = ch_num_prefix
            h1_tag.append(num_span)
            h1_tag.append(ch_clean_title)
        else:
            h1_tag.string = ch_clean_title

    sections: list[dict[str, Any]] = []
    sec_idx = 0
    sub_idx = 0
    for h_tag in soup.find_all(["h2", "h3"]):
        raw_htxt = h_tag.get_text(" ", strip=True)
        num_part, title_part = split_heading_number(raw_htxt)
        if h_tag.name == "h2":
            sec_idx += 1
            sub_idx = 0
            sec_id = f"{slug}-sec-{sec_idx:02d}"
            h_tag["id"] = sec_id
            h_tag.clear()
            if num_part:
                sp = soup.new_tag("span", attrs={"class": "section-header-number"})
                sp.string = num_part
                h_tag.append(sp)
                h_tag.append(title_part)
            else:
                h_tag.string = title_part
            sections.append(
                {
                    "id": sec_id,
                    "num": num_part or "",
                    "title": title_part,
                    "raw_title": raw_htxt,
                }
            )
        elif h_tag.name == "h3":
            sub_idx += 1
            sub_id = f"{slug}-sec-{sec_idx:02d}-sub-{sub_idx:02d}"
            h_tag["id"] = sub_id
            if num_part:
                h_tag.clear()
                sp = soup.new_tag("span", attrs={"class": "section-header-number"})
                sp.string = num_part
                h_tag.append(sp)
                h_tag.append(title_part)

    # 9e. Keep short identifiers & compact table labels unbroken
    for tbl in soup.find_all("table"):
        for c_el in tbl.find_all("code"):
            c_txt = c_el.get_text(strip=True)
            if len(c_txt) <= 26 and not re.search(r"\s", c_txt):
                c_el["class"] = list(c_el.get("class") or []) + ["code-nowrap"]
        for cell in tbl.find_all(["th", "td"]):
            cell_txt = cell.get_text(strip=True)
            if lang == "zh" and 0 < len(cell_txt) <= 6 and not re.search(r"\s", cell_txt):
                cell["class"] = list(cell.get("class") or []) + ["td-nowrap"]
            elif lang == "en" and 0 < len(cell_txt) <= 14 and not re.search(r"\s", cell_txt):
                cell["class"] = list(cell.get("class") or []) + ["td-nowrap"]

    book_html_epub = str(soup)

    # Resolve SVG images to inline base64 data URIs for Print PDF & Web Reader
    soup_embedded = BeautifulSoup(book_html_epub, "html.parser")
    for img in soup_embedded.find_all("img"):
        src = img.get("src", "")
        if "assets/" in src:
            fname = src.split("assets/")[-1]
            candidate = assets_dir / fname
            if candidate.exists():
                img["src"] = svg_to_data_uri(candidate)

    print_html = str(soup_embedded)

    # Build Web Reader DOM
    web_soup = BeautifulSoup(print_html, "html.parser")
    for h_el in web_soup.find_all(["h1", "h2", "h3"]):
        h_el["tabindex"] = "-1"

    for pre_el in list(web_soup.find_all("pre", class_="highlight")):
        wrap = web_soup.new_tag("div", attrs={"class": "code-block-wrapper"})
        btn = web_soup.new_tag(
            "button",
            attrs={"type": "button", "class": "copy-btn", "aria-label": cfg["copy_aria"]},
        )
        btn.string = cfg["copy_btn"]
        pre_el.replace_with(wrap)
        wrap.append(btn)
        wrap.append(pre_el)

    for tbl_idx, tbl in enumerate(list(web_soup.find_all("table")), start=1):
        tw = web_soup.new_tag(
            "div",
            attrs={
                "class": "table-wrapper",
                "tabindex": "0",
                "role": "region",
                "aria-label": cfg["tbl_region_fmt"].format(title=full_title, idx=tbl_idx),
            },
        )
        tbl.replace_with(tw)
        tw.append(tbl)

    # Mount web-only simulator in Ch 5, Ch 8, and Ch 12 right before closing Summary/Questions
    w_id = spec.get("widget")
    if w_id in (1, 2, 3):
        widget_html = (
            render_widget1_html(seeds, lang=lang)
            if w_id == 1
            else (
                render_widget2_html(seeds, lang=lang)
                if w_id == 2
                else render_widget3_html(seeds, lang=lang)
            )
        )
        w_frag = BeautifulSoup(widget_html, "html.parser")
        target_h2 = None
        for h2 in web_soup.find_all("h2"):
            ht_low = h2.get_text(" ", strip=True).lower()
            if any(
                kw in ht_low
                for kw in ("小结", "思考题", "summary", "takeaways", "discussion", "review questions", "exercises")
            ):
                target_h2 = h2
                break
        if target_h2 is not None:
            target_h2.insert_before(w_frag)
        else:
            web_soup.append(w_frag)

    plain_txt = soup.get_text(" ", strip=True)
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", plain_txt))
    en_words = len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", plain_txt))

    part_id = spec["part"]
    part_info = parts_meta.get(part_id, {})

    return {
        "slug": slug,
        "anchor_id": anchor_id,
        "full_title": full_title,
        "num_prefix": ch_num_prefix or "",
        "clean_title": ch_clean_title,
        "part": part_id,
        "part_new": spec["part_new"],
        "part_kicker": part_info.get("kicker", ""),
        "part_title": part_info.get("title", ""),
        "part_lead": part_info.get("lead", ""),
        "sections": sections,
        "cjk_chars": cjk_chars,
        "en_words": en_words,
        "book_html": book_html_epub,
        "print_html": print_html,
        "web_html": str(web_soup),
    }


def build_print_book_html(
    print_css: str,
    chapters: list[dict[str, Any]],
    lang: str = "zh",
    page_map: dict[str, int] | None = None,
    inject_probes: bool = False,
) -> str:
    """Assemble standalone print_book.html for Chromium Paged Media PDF rendering."""
    cfg = LANG_CONFIG[lang]
    parts_meta = cfg["parts"]
    book_title_esc = cfg["title"].replace('"', '\\"')

    dynamic_page_rules = [
        f'@page {{\n  @top-left {{ content: "{book_title_esc}"; }}\n}}'
    ]
    for ch in chapters:
        slug = ch["slug"]
        hdr_title = ch["full_title"].replace('"', '\\"')
        dynamic_page_rules.append(
            f'@page page_{slug} {{\n'
            f'  @top-right {{\n'
            f'    content: "{hdr_title}";\n'
            f'    font-family: "Inter", "Noto Sans CJK SC", sans-serif;\n'
            f'    font-size: 8.5pt;\n'
            f'    color: #57606a;\n'
            f'    border-bottom: 0.5pt solid #d0d7de;\n'
            f'    padding-bottom: 2mm;\n'
            f'    margin-bottom: 4mm;\n'
            f'    vertical-align: bottom;\n'
            f'  }}\n'
            f'}}\n'
            f'.chapter-page-{slug} {{ page: page_{slug}; }}'
        )

    def _probe(token_id: str) -> str:
        if not inject_probes:
            return ""
        return (
            f'<span style="position:absolute;left:0;font-size:1.5pt;line-height:1;font-weight:400;'
            f'white-space:nowrap;color:#fffffe;letter-spacing:0;font-family:monospace;">@@PG_{token_id}@@</span>'
        )

    def _pg(token_id: str) -> str:
        if page_map and token_id in page_map:
            return str(page_map[token_id])
        return "00"

    toc_rows: list[str] = []
    for ch in chapters:
        if ch["part_new"] and ch["part"] in parts_meta:
            part_hdr = (
                html.escape(ch["part_title"])
                if lang == "en"
                else f'{html.escape(ch["part_kicker"])} · {html.escape(ch["part_title"])}'
            )
            toc_rows.append(f'<div class="toc-part-row">{part_hdr}</div>')
        ch_num_html = (
            f'<span class="toc-entry-num">{html.escape(ch["num_prefix"])}</span>'
            if ch["num_prefix"]
            else ""
        )
        toc_rows.append(
            f'<a class="toc-entry toc-entry-chapter" href="#{html.escape(ch["anchor_id"])}">'
            f'<span class="toc-entry-title">{ch_num_html}{html.escape(ch["clean_title"])}</span>'
            f'<span class="toc-leader"></span>'
            f'<span class="toc-page-num">{_pg(ch["anchor_id"])}</span>'
            f"</a>"
        )
        for sec in ch["sections"]:
            sec_num_html = (
                f'<span class="toc-entry-num">{html.escape(sec["num"])}</span>'
                if sec["num"]
                else ""
            )
            toc_rows.append(
                f'<a class="toc-entry toc-entry-section" href="#{html.escape(sec["id"])}">'
                f'<span class="toc-entry-title">{sec_num_html}{html.escape(sec["title"])}</span>'
                f'<span class="toc-leader"></span>'
                f'<span class="toc-page-num">{_pg(sec["id"])}</span>'
                f"</a>"
            )

    body_blocks: list[str] = []
    for ch in chapters:
        if ch["part_new"] and ch["part"] in parts_meta:
            p_token = f"part_{ch['part']}"
            body_blocks.append(
                f'<section class="part-divider-page" id="part-{ch["part"]}">'
                f'<div class="part-kicker" style="position:relative;">{html.escape(ch["part_kicker"])}{_probe(p_token)}</div>'
                f'<h1 class="part-heading">{html.escape(ch["part_title"])}</h1>'
                f'<div class="part-divider-rule"></div>'
                f'<p class="part-lead">{html.escape(ch["part_lead"])}</p>'
                f"</section>"
            )

        ch_html = ch["print_html"]
        if inject_probes:
            ch_html = re.sub(
                r"(<h1\b[^>]*>)",
                lambda m: m.group(1) + _probe(ch["anchor_id"]),
                ch_html,
                count=1,
            )
            for sec in ch["sections"]:
                sid_esc = re.escape(sec["id"])
                ch_html = re.sub(
                    rf'(<h2\b[^>]*\bid="{sid_esc}"[^>]*>)',
                    lambda m, tok=sec["id"]: m.group(1) + _probe(tok),
                    ch_html,
                    count=1,
                )

        body_blocks.append(
            f'<article class="book-chapter chapter-page-{ch["slug"]}" id="{html.escape(ch["anchor_id"])}">\n'
            f"{ch_html}\n"
            f"</article>"
        )

    artwork_svg = get_cover_artwork_svg(lang=lang)
    total_count = sum(c["en_words"] if lang == "en" else c["cjk_chars"] for c in chapters)
    cover_aria = "Cover" if lang == "en" else "封面"
    tp_aria = "Title Page" if lang == "en" else "扉页"
    toc_aria = "Table of Contents" if lang == "en" else "目录"

    return f"""<!DOCTYPE html>
<html lang="{cfg['html_lang']}">
<head>
  <meta charset="utf-8">
  <title>{html.escape(cfg['title'])} — {html.escape(cfg['subtitle'])}</title>
  <style>
{print_css}

{chr(10).join(dynamic_page_rules)}
  </style>
</head>
<body>
  <section class="book-cover" aria-label="{cover_aria}">
    <div class="cover-top-bar" aria-hidden="true">
      <div class="cover-top-bar-teal"></div>
      <div class="cover-top-bar-amber"></div>
    </div>
    <div class="cover-hero-field">
      <div>
        <div class="cover-top-kicker">
          <span>{html.escape(cfg['cover_kicker_left'])}</span>
          <span class="cover-kicker-tag">{html.escape(cfg['cover_kicker_right'])}</span>
        </div>
        <div class="cover-title-group">
          <div class="cover-eyebrow">{html.escape(cfg['cover_eyebrow'])}</div>
          <h1 class="cover-main-title">{cfg['cover_display_title']}</h1>
          <div class="cover-title-rule" aria-hidden="true"></div>
          <p class="cover-subtitle">{html.escape(cfg['subtitle'])}</p>
        </div>
      </div>
      <div class="cover-artwork">
        {artwork_svg}
      </div>
    </div>
    <div class="cover-footer-band">
      <div class="cover-meta-row">
        <div class="cover-meta-col">
          <span class="cover-meta-label">{html.escape(cfg['cover_author_label'])}</span>
          <p class="cover-author-name">{html.escape(cfg['cover_author_name'])}</p>
        </div>
        <div class="cover-meta-col cover-meta-col-right">
          <span class="cover-meta-label">{html.escape(cfg['cover_version_label'])}</span>
          <p class="cover-version-date">{html.escape(cfg['cover_version_date'])}</p>
        </div>
      </div>
      <p class="cover-attribution">{cfg['cover_attribution']}</p>
    </div>
  </section>

  <section class="book-titlepage" aria-label="{tp_aria}">
    <h1 class="tp-title">{html.escape(cfg['title'])}</h1>
    <p class="tp-subtitle">{html.escape(cfg['subtitle'])}</p>
    <div class="tp-rule"></div>
    <div class="tp-meta">
      <p>{cfg['tp_line1_fmt'].format(count=total_count)}</p>
      <p>{cfg['tp_line2']}</p>
      <p>{html.escape(cfg['tp_line3'])}</p>
    </div>
  </section>

  <nav class="book-toc" aria-label="{toc_aria}">
    <h1 class="toc-page-heading">{html.escape(cfg['toc_heading'])}</h1>
    {''.join(toc_rows)}
  </nav>

  {''.join(body_blocks)}
</body>
</html>
"""


def _extract_probe_map(pdf_file: Path) -> tuple[int, dict[str, int]]:
    """Extract total page count and @@PG_<id>@@ -> physical page map from a Pass-1 PDF."""
    raw_pdf_txt = subprocess.check_output(["pdftotext", str(pdf_file), "-"], text=True)
    pdf_pages = raw_pdf_txt.split("\x0c")
    if pdf_pages and pdf_pages[-1] == "":
        pdf_pages = pdf_pages[:-1]
    page_map: dict[str, int] = {}
    for p_num, p_text in enumerate(pdf_pages, start=1):
        compact = re.sub(r"\s+", "", p_text)
        for tok in re.findall(r"@@PG_([A-Za-z0-9_-]+)@@", compact):
            if tok not in page_map:
                page_map[tok] = p_num
    return len(pdf_pages), page_map


def render_two_pass_pdf_and_cover_png(
    print_css: str,
    chapters: list[dict[str, Any]],
    pdf_path: Path,
    lang: str = "zh",
) -> tuple[dict[str, Any], bytes]:
    """Render Pass-1 PDF to extract exact TOC page numbers via pdftotext, then render Pass-2 final PDF + EPUB cover PNG."""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    expected_toc_ids = [ch["anchor_id"] for ch in chapters] + [
        sec["id"] for ch in chapters for sec in ch["sections"]
    ]

    with tempfile.TemporaryDirectory(prefix=f"evals_book_{lang}_") as tmp_dir:
        tmp_root = Path(tmp_dir)
        pass1_html_path = tmp_root / "print_pass1.html"
        pass1_pdf_path = tmp_root / "pass1.pdf"
        pass2_html_path = tmp_root / "print_pass2.html"

        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                args=["--no-sandbox", "--disable-dev-shm-usage", "--font-render-hinting=none"],
            )

            def _render_html_to_pdf(html_file: Path, out_pdf: Path) -> None:
                pg = browser.new_page(viewport={"width": 1200, "height": 1697}, device_scale_factor=2)
                pg.goto(html_file.as_uri(), wait_until="load")
                pg.evaluate("() => document.fonts.ready")
                pg.wait_for_timeout(120)
                pg.pdf(
                    path=str(out_pdf),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                    display_header_footer=False,
                )
                pg.close()

            # Pass 1: extract initial page_map
            pass1_html = build_print_book_html(print_css, chapters, lang=lang, page_map=None, inject_probes=True)
            pass1_html_path.write_text(pass1_html, encoding="utf-8")

            # Capture high-DPI cover PNG on a dedicated screen page so it never perturbs print pagination
            cov_pg = browser.new_page(viewport={"width": 1200, "height": 1697}, device_scale_factor=2)
            cov_pg.goto(pass1_html_path.as_uri(), wait_until="load")
            cov_pg.evaluate("() => document.fonts.ready")
            cov_pg.wait_for_timeout(100)
            cover_png_bytes = cov_pg.locator(".book-cover").screenshot(type="png")
            cov_pg.close()

            _render_html_to_pdf(pass1_html_path, pass1_pdf_path)
            pass1_page_count, page_map = _extract_probe_map(pass1_pdf_path)

            # Pass 2: render clean final PDF without probes
            pass2_html = build_print_book_html(print_css, chapters, lang=lang, page_map=page_map, inject_probes=False)
            pass2_html_path.write_text(pass2_html, encoding="utf-8")
            _render_html_to_pdf(pass2_html_path, pdf_path)

            # Check if 3-digit TOC page numbers shifted TOC length; if so, run one stabilized re-probe pass
            final_txt_chk = subprocess.check_output(["pdftotext", str(pdf_path), "-"], text=True)
            chk_pages = final_txt_chk.split("\x0c")
            if chk_pages and chk_pages[-1] == "":
                chk_pages = chk_pages[:-1]
            if len(chk_pages) != pass1_page_count:
                stab_html_path = tmp_root / "print_stab.html"
                stab_pdf_path = tmp_root / "stab.pdf"
                stab_html = build_print_book_html(print_css, chapters, lang=lang, page_map=page_map, inject_probes=True)
                stab_html_path.write_text(stab_html, encoding="utf-8")
                _render_html_to_pdf(stab_html_path, stab_pdf_path)
                pass1_page_count, page_map = _extract_probe_map(stab_pdf_path)
                pass2_html = build_print_book_html(print_css, chapters, lang=lang, page_map=page_map, inject_probes=False)
                pass2_html_path.write_text(pass2_html, encoding="utf-8")
                _render_html_to_pdf(pass2_html_path, pdf_path)

            browser.close()

    final_txt = subprocess.check_output(["pdftotext", str(pdf_path), "-"], text=True)
    final_pages = final_txt.split("\x0c")
    if final_pages and final_pages[-1] == "":
        final_pages = final_pages[:-1]
    if "@@PG_" in final_txt:
        raise RuntimeError("Found leftover @@PG_ probe token in final PDF!")
    missing_toc = [tid for tid in expected_toc_ids if tid not in page_map]
    if missing_toc:
        raise RuntimeError(f"[{lang}] Unmapped TOC anchors: {missing_toc}")

    return (
        {
            "pass1_pages": pass1_page_count,
            "final_pages": len(final_pages),
            "toc_mapped_anchors": len(page_map),
            "size_mb": round(pdf_path.stat().st_size / (1024.0 * 1024.0), 2),
        },
        cover_png_bytes,
    )


def build_web_toc_html(chapters: list[dict[str, Any]], lang: str = "zh", open_all: bool = False) -> str:
    """Build 4-Part / 12-Chapter collapsible TOC for site/{lang}/index.html."""
    cfg = LANG_CONFIG[lang]
    parts_meta = cfg["parts"]
    blocks: list[str] = [f'<nav class="toc-nav" aria-label="{html.escape(cfg["toc_nav_aria"])}">']
    current_part = -1
    for ch in chapters:
        if ch["part"] != current_part:
            if current_part != -1:
                blocks.append("</div>")
            current_part = ch["part"]
            blocks.append('<div class="toc-part-group">')
            if current_part in parts_meta:
                blocks.append(f'<div class="toc-part-label">{html.escape(parts_meta[current_part]["title"])}</div>')

        open_attr = " open" if (open_all or ch["part"] <= 1) else ""
        prefix_html = (
            f'<span class="toc-ch-prefix">{html.escape(ch["num_prefix"])}</span>'
            if ch["num_prefix"]
            else ""
        )
        sec_items = [
            f'<li><a href="#{html.escape(ch["anchor_id"])}">{html.escape(cfg["toc_ch_start"])}</a></li>'
        ]
        for sec in ch["sections"]:
            s_lbl = f"{sec['num']} {sec['title']}" if sec["num"] else sec["title"]
            sec_items.append(f'<li><a href="#{html.escape(sec["id"])}">{html.escape(s_lbl)}</a></li>')

        blocks.append(
            f'<details class="toc-chapter-details"{open_attr}>'
            f"<summary><span>{prefix_html}{html.escape(ch['clean_title'])}</span></summary>"
            f'<ul class="toc-sec-list">{"".join(sec_items)}</ul>'
            f"</details>"
        )

    if current_part != -1:
        blocks.append("</div>")
    blocks.append("</nav>")
    return "".join(blocks)


def assemble_web_reader_html(
    web_css: str,
    chapters: list[dict[str, Any]],
    seeds: dict[str, Any],
    lang: str = "zh",
    pdf_href: str = "../../dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf",
    epub_href: str = "../../dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.epub",
) -> str:
    """Assemble clean, self-contained online reader site/{lang}/index.html."""
    cfg = LANG_CONFIG[lang]
    parts_meta = cfg["parts"]
    total_count = sum(c["en_words"] if lang == "en" else c["cjk_chars"] for c in chapters)
    desktop_toc = build_web_toc_html(chapters, lang=lang, open_all=False)
    mobile_toc = build_web_toc_html(chapters, lang=lang, open_all=False)
    js_bundle = get_interactive_labs_js(seeds, lang=lang)
    sep = ": " if lang == "en" else "："

    body_sections: list[str] = []
    for ch in chapters:
        if ch["part_new"] and ch["part"] in parts_meta:
            body_sections.append(
                f'<section class="web-part-divider" id="web-part-{ch["part"]}">'
                f'<div class="web-part-kicker">{html.escape(ch["part_kicker"])}</div>'
                f'<h2 class="web-part-title">{html.escape(ch["part_title"])}</h2>'
                f'<p class="web-part-lead">{html.escape(ch["part_lead"])}</p>'
                f"</section>"
            )
        body_sections.append(
            f'<article class="chapter-section" id="{html.escape(ch["anchor_id"])}" tabindex="-1">\n'
            f'{ch["web_html"]}\n'
            f"</article>"
        )

    og_locale = "en_US" if lang == "en" else "zh_CN"
    keywords = (
        "AI Agent Evaluation, LLM Evals, LLM-as-a-Judge, Rogan-Gladen bias correction, Error Analysis, Cohen Kappa, Krippendorff Alpha, RAG Evaluation, NDCG, MCP Tool Use, Guardrails, Model Cascades"
        if lang == "en"
        else "AI Agent 评估工程, 大模型评估, LLM Evals, LLM-as-a-Judge, Rogan-Gladen 偏差校正, 误差分析, Cohen Kappa, RAG 评估, 工具调用评估, 护栏, 模型级联"
    )
    reader_jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Book",
            "name": f"{cfg['title']}{sep}{cfg['subtitle']}",
            "author": {"@type": "Person", "name": "Yuting"},
            "inLanguage": cfg["html_lang"],
            "bookEdition": "v1.0",
            "datePublished": "2026-12-22",
            "license": "https://opensource.org/licenses/MIT",
            "isAccessibleForFree": True,
            "description": cfg["meta_desc"],
            "keywords": keywords,
        },
        ensure_ascii=False,
    )

    is_en = lang == "en"
    nav_book_lbl = "Monograph" if is_en else "专著正文"
    nav_cases_lbl = "Case Studies" if is_en else "实战案例"
    nav_lang_lbl = "中文" if is_en else "EN"
    brand_short = cfg["title"]

    return f"""<!DOCTYPE html>
<html lang="{cfg['html_lang']}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {{
      var _s = localStorage.getItem("color-scheme");
      if (_s === "dark" || _s === "light") {{
        document.querySelector('meta[name="color-scheme"]').content = _s;
        document.documentElement.dataset.theme = _s;
      }}
    }} catch (_) {{}}
  </script>
  <title>{html.escape(cfg['title'])}{sep}{html.escape(cfg['subtitle'])}</title>
  <meta name="description" content="{html.escape(cfg['meta_desc'])}">
  <meta name="keywords" content="{html.escape(keywords)}">
  <meta name="author" content="Yuting">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
  <link rel="alternate" hreflang="en" href="../en/index.html">
  <link rel="alternate" hreflang="zh-Hans" href="../zh/index.html">
  <link rel="alternate" hreflang="x-default" href="../index.html">
  <meta property="og:type" content="book">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{html.escape(cfg['title'])}{sep}{html.escape(cfg['subtitle'])}">
  <meta property="og:description" content="{html.escape(cfg['meta_desc'])}">
  <meta property="og:image" content="../assets/social-preview.png">
  <meta property="og:image:width" content="1280">
  <meta property="og:image:height" content="640">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Noto+Serif+SC:wght@600;700&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="{FAVICON_DATA_URI}">
  <script type="application/ld+json">{reader_jsonld}</script>
  <style>
{web_css}
  </style>
</head>
<body>
  <div id="reading-progress" aria-hidden="true"></div>

  <header class="topbar">
    <div class="topbar-left">
      <button type="button" class="icon-btn" id="mobile-toc-open" aria-label="{html.escape(cfg['mobile_open_aria'])}" aria-expanded="false" aria-controls="mobile-toc-drawer">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
      </button>
      <button type="button" class="icon-btn" id="desktop-toc-toggle" aria-expanded="true" aria-label="{html.escape(cfg['hide_toc'])}" title="{html.escape(cfg['hide_toc'])}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/></svg>
      </button>
      <a class="topbar-brand" href="../index.html">
        <span class="topbar-title">{html.escape(brand_short)}</span>
      </a>
    </div>
    <nav class="topbar-actions" aria-label="Primary">
      <a class="topbar-nav-link" href="#top-masthead" aria-current="page">{html.escape(nav_book_lbl)}</a>
      <a class="topbar-nav-link" href="{cfg['cases_link_href']}">{html.escape(nav_cases_lbl)}</a>
      <span class="topbar-sep" aria-hidden="true"></span>
      <a class="topbar-nav-link topbar-hide-mobile" href="{pdf_href}" target="_blank" rel="noopener">PDF</a>
      <a class="topbar-nav-link topbar-hide-mobile" href="{epub_href}" download>EPUB</a>
      <a class="topbar-nav-link" href="{cfg['switch_lang_href']}">{html.escape(nav_lang_lbl)}</a>
      <button type="button" class="icon-btn" id="theme-toggle-btn" aria-label="{html.escape(cfg['theme_aria'])}" title="{html.escape(cfg['theme_aria'])}">
        <svg class="theme-icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="theme-icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
      </button>
    </nav>
  </header>

  <dialog class="Drawer" id="mobile-toc-drawer" aria-label="{html.escape(cfg['mobile_drawer_aria'])}">
    <div class="Drawer-sheet">
      <div class="Drawer-top">
        <strong>{html.escape(cfg['mobile_drawer_title'])}</strong>
        <button type="button" class="icon-btn" id="mobile-toc-close" aria-label="{html.escape(cfg['mobile_close_aria'])}" autofocus>✕</button>
      </div>
      {mobile_toc}
    </div>
  </dialog>

  <div class="book-layout">
    <aside class="toc-sidebar" aria-label="{html.escape(cfg['sidebar_aria'])}">
      {desktop_toc}
    </aside>

    <main class="monograph-main" id="top-masthead">
      <div class="monograph-container">
        <header class="book-hero">
          <div class="book-hero-kicker">{html.escape(cfg['hero_kicker'])}</div>
          <h1 class="book-hero-title">{html.escape(cfg['title'])}</h1>
          <p class="book-hero-subtitle">{html.escape(cfg['subtitle'])}</p>
          <div class="book-hero-actions">
            <a class="btn-chrome btn-chrome-primary" href="{pdf_href}" target="_blank" rel="noopener">{html.escape(cfg['hero_btn_pdf'])}</a>
            <a class="btn-chrome" href="{epub_href}" download>{html.escape(cfg['hero_btn_epub'])}</a>
            <a class="btn-chrome" href="{cfg['cases_link_href']}">{html.escape(cfg['hero_btn_cases'])}</a>
            <a class="btn-chrome" href="#lab-widget-1">{html.escape(cfg['hero_btn_lab'])}</a>
          </div>
          <div class="book-hero-meta">
            {cfg['hero_meta_fmt'].format(count=total_count)}
          </div>
        </header>

        {''.join(body_sections)}

        <footer class="book-footer">
          <div>
            <strong>{cfg['footer_line1']}</strong><br>
            {cfg['footer_line2']}
          </div>
          <div>PDF · EPUB 3.0 · Interactive Web</div>
        </footer>
      </div>
    </main>
  </div>

  <script>
{js_bundle}
  </script>
</body>
</html>
"""


def assemble_bilingual_hub_html(web_css: str) -> str:
    """Assemble calm, editorial Bilingual Edition Hub at site/index.html (zero colored stripe clichés)."""
    hub_jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Book",
                    "name": "AI Agent Evaluation Engineering: From Error Analysis and Statistical Calibration to Production Improvement",
                    "alternateName": "AI Agent 评估工程：从误差分析、统计校准到生产级持续改进",
                    "author": {"@type": "Person", "name": "Yuting"},
                    "inLanguage": ["en", "zh-CN"],
                    "bookEdition": "v1.0",
                    "datePublished": "2026-12-22",
                    "license": "https://opensource.org/licenses/MIT",
                    "isAccessibleForFree": True,
                    "keywords": "AI Agent Evaluation, LLM Evals, LLM-as-a-Judge, Rogan-Gladen, Error Analysis, RAG Evaluation, MCP Tool Use, Guardrails, Model Cascades",
                },
                {
                    "@type": "SoftwareSourceCode",
                    "name": "OpsPilot Deterministic AI Agent Evaluation Lab Suite",
                    "programmingLanguage": "Python 3.12",
                    "author": {"@type": "Person", "name": "Yuting"},
                    "license": "https://opensource.org/licenses/MIT",
                    "version": "1.0.0",
                },
                {
                    "@type": "FAQPage",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": "How do you evaluate an AI agent before you have production traffic?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "Use two-step Dimension-by-Tuple query synthesis instead of naive prompting to prevent mode collapse (lifting distinct bigram diversity from 2.86% to 26.30%), run full execution traces, perform symptom-first open coding, and consolidate recurring failures into a binary axial matrix until theoretical saturation (around 80-100 traces).",
                            },
                        },
                        {
                            "@type": "Question",
                            "name": "How do you statistically calibrate an LLM-as-a-Judge before gating a release?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "Use an inverted zero-leakage data split (15% train, 42.5% dev, 42.5% test) to measure prevalence-invariant TPR and TNR on held-out human labels, then apply Rogan-Gladen prevalence correction with a 20,000-resample Bootstrap 95% confidence interval and gate release on the lower confidence bound rather than the raw observed pass rate.",
                            },
                        },
                        {
                            "@type": "Question",
                            "name": "How do you diagnose multi-step tool-calling failures in complex AI agents?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "Enforce least-privilege MCP tool allowlists (e.g., scoping 40 endpoints down to 6 authorized tools), audit each call across four stages (selection, arguments, execution, output handling), and aggregate first-failure traces into a 2D State-Transition Failure Heatmap to localize structural bottlenecks.",
                            },
                        },
                        {
                            "@type": "Question",
                            "name": "How do you reduce AI agent inference cost without sacrificing production accuracy?",
                            "acceptedAnswer": {
                                "@type": "Answer",
                                "text": "Follow a three-tier ladder (prompt specification, workflow/context purification, fine-tuning), pin static system prefixes to exploit KV prompt caching (-78.55% input cost), and deploy offline logprobs-calibrated Model Cascades that route high-confidence traffic to smaller models while escalating uncertain cases (-61.0% cost at 96.8% oracle agreement).",
                            },
                        },
                    ],
                },
            ],
        },
        ensure_ascii=False,
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {{
      var _s = localStorage.getItem("color-scheme");
      if (_s === "dark" || _s === "light") {{
        document.querySelector('meta[name="color-scheme"]').content = _s;
        document.documentElement.dataset.theme = _s;
      }}
    }} catch (_) {{}}
  </script>
  <title>AI Agent Evaluation Engineering · AI Agent 评估工程 — Yuting (v1.0)</title>
  <meta name="description" content="Bilingual open-source engineering monograph and 10 production case studies on AI Agent evaluation by Yuting (v1.0, December 2026) — Print PDF, EPUB 3.0, 3 live simulators, and 6 deterministic Python labs.">
  <meta name="keywords" content="AI Agent Evaluation, LLM Evals, LLM-as-a-Judge, Rogan-Gladen, Error Analysis, RAG Evaluation, MCP Tool Use, Guardrails, Model Cascades, AI Agent 评估工程, 大模型评估">
  <meta name="author" content="Yuting">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
  <link rel="alternate" hreflang="en" href="en/index.html">
  <link rel="alternate" hreflang="zh-Hans" href="zh/index.html">
  <link rel="alternate" hreflang="x-default" href="index.html">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="en_US">
  <meta property="og:locale:alternate" content="zh_CN">
  <meta property="og:title" content="AI Agent Evaluation Engineering · AI Agent 评估工程">
  <meta property="og:description" content="Open-source bilingual monograph and 10 production case studies by Yuting (v1.0, December 2026) with Print PDF, EPUB 3.0, 3 live simulators, and 6 Python evaluation labs.">
  <meta property="og:image" content="assets/social-preview.png">
  <meta property="og:image:width" content="1280">
  <meta property="og:image:height" content="640">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400&family=Noto+Serif+SC:wght@600;700&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="{FAVICON_DATA_URI}">
  <script type="application/ld+json">{hub_jsonld}</script>
  <style>
{web_css}
    .hub-wrap {{
      max-inline-size: 56rem;
      margin: 0 auto;
      padding: 3.5rem clamp(1.5rem, 5vw, 3rem) 6rem;
    }}
    .hub-header {{
      padding-block-end: 2.6rem;
      margin-block-end: 2.8rem;
      border-block-end: 1px solid var(--border);
    }}
    .hub-eyebrow {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 600;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--muted);
      margin-block-end: 0.9rem;
    }}
    .hub-title {{
      font-family: var(--font-serif);
      font-size: clamp(2.15rem, 4vw, 2.95rem);
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.18;
      color: var(--ink);
      margin: 0 0 0.75rem 0;
    }}
    .hub-subtitle {{
      font-size: 1.1rem;
      line-height: 1.72;
      color: var(--ink-secondary);
      max-inline-size: 44rem;
      margin: 0 0 1.25rem 0;
    }}
    .hub-byline {{
      font-size: 0.84rem;
      color: var(--muted);
    }}
    .hub-editions {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(min(100%, 22rem), 1fr));
      gap: 2.5rem;
      padding-block-end: 3rem;
      margin-block-end: 3rem;
      border-block-end: 1px solid var(--border);
    }}
    .hub-edition-col {{
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 1.5rem;
    }}
    .hub-edition-label {{
      font-family: var(--font-mono);
      font-size: 0.73rem;
      font-weight: 600;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--muted);
      margin-block-end: 0.55rem;
    }}
    .hub-edition-name {{
      font-family: var(--font-serif);
      font-size: 1.55rem;
      font-weight: 700;
      color: var(--ink);
      margin: 0 0 0.45rem 0;
      line-height: 1.3;
    }}
    .hub-edition-desc {{
      font-size: 0.92rem;
      line-height: 1.76;
      color: var(--ink-secondary);
      margin: 0 0 0.85rem 0;
    }}
    .hub-edition-formats {{
      font-size: 0.81rem;
      color: var(--muted);
    }}
    .hub-edition-formats a {{
      color: var(--ink);
      text-decoration: underline;
      text-underline-offset: 0.22em;
      margin-inline-end: 0.85rem;
    }}
    .hub-edition-formats a:hover {{
      color: var(--accent);
    }}
    .hub-actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.65rem;
    }}
    .hub-dir-section {{
      margin-block-end: 3rem;
    }}
    .hub-dir-heading {{
      font-family: var(--font-mono);
      font-size: 0.74rem;
      font-weight: 600;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--muted);
      margin: 0 0 1rem 0;
    }}
    .hub-list-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      justify-content: space-between;
      gap: 0.75rem 1.5rem;
      padding: 0.95rem 0;
      border-block-start: 1px solid var(--border);
    }}
    .hub-list-row:last-child {{
      border-block-end: 1px solid var(--border);
    }}
    .hub-list-main {{
      flex: 1 1 24rem;
      font-size: 0.9rem;
      line-height: 1.66;
      color: var(--ink-secondary);
    }}
    .hub-list-main strong {{
      color: var(--ink);
      font-weight: 600;
      margin-inline-end: 0.45rem;
    }}
    .hub-list-links {{
      display: flex;
      gap: 0.85rem;
      font-size: 0.83rem;
      font-weight: 500;
      white-space: nowrap;
    }}
    .hub-list-links a {{
      color: var(--accent);
      text-decoration: none;
    }}
    .hub-list-links a:hover {{
      text-decoration: underline;
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <a class="topbar-brand" href="#hub-top">
        <span class="topbar-title">AI Agent Evaluation Engineering</span>
      </a>
    </div>
    <nav class="topbar-actions" aria-label="Primary">
      <a class="topbar-nav-link" href="en/index.html">English</a>
      <a class="topbar-nav-link" href="zh/index.html">简体中文</a>
      <span class="topbar-sep" aria-hidden="true"></span>
      <a class="topbar-nav-link" href="cases/index.html">Case Studies · 实战案例</a>
      <button type="button" class="icon-btn" id="theme-toggle-btn" aria-label="Toggle color theme" title="Toggle color theme">
        <svg class="theme-icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="theme-icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
      </button>
    </nav>
  </header>

  <main class="hub-wrap" id="hub-top">
    <header class="hub-header">
      <div class="hub-eyebrow">OPEN-SOURCE ENGINEERING MONOGRAPH &amp; PRODUCTION CASE STUDIES · v1.0</div>
      <h1 class="hub-title">AI Agent Evaluation Engineering</h1>
      <p class="hub-subtitle">
        From Error Analysis and Statistical Calibration to Production Improvement<br>
        <span lang="zh-CN">AI Agent 评估工程：从误差分析、统计校准到生产级持续改进</span>
      </p>
      <div class="hub-byline">
        By <strong>Yuting</strong> · December 2026 · Inspired by <em>Evals for AI Engineers</em> (Shreya Shankar &amp; Hamel Husain)
      </div>
    </header>

    <section class="hub-editions" aria-label="Language Editions">
      <article class="hub-edition-col" lang="en">
        <div>
          <div class="hub-edition-label">ENGLISH EDITION</div>
          <h2 class="hub-edition-name">Monograph &amp; Case Studies</h2>
          <p class="hub-edition-desc">
            Twelve chapters covering the complete Analyze → Measure → Improve lifecycle—paired with 10 self-contained production case studies, three interactive statistical simulators, and six offline Python 3.12 labs.
          </p>
          <div class="hub-edition-formats">
            Offline editions:
            <a href="../dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf" target="_blank" rel="noopener">Print PDF (138 pp)</a>
            <a href="../dist/en/AI_Agent_Evaluation_Architect_Handbook_en.epub" download>EPUB 3.0</a>
          </div>
        </div>
        <div class="hub-actions">
          <a class="btn-chrome btn-chrome-primary" href="en/index.html">Read 12-Chapter Book →</a>
          <a class="btn-chrome" href="cases/en/index.html">10 Case Studies</a>
        </div>
      </article>

      <article class="hub-edition-col" lang="zh-CN">
        <div>
          <div class="hub-edition-label">简体中文版</div>
          <h2 class="hub-edition-name">系统专著与实战案例集</h2>
          <p class="hub-edition-desc">
            面向一线 AI Agent 开发者与架构师的四部分十二章完整方法论，配套十个真实业务场景的落地评估指南、三组浏览器实时交互实验台与两秒离线复现的 Python 评估代码库。
          </p>
          <div class="hub-edition-formats">
            离线电子书下载：
            <a href="../dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf" target="_blank" rel="noopener">印刷级 PDF（122 页）</a>
            <a href="../dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.epub" download>EPUB 3.0 电子书</a>
          </div>
        </div>
        <div class="hub-actions">
          <a class="btn-chrome btn-chrome-primary" href="zh/index.html">阅读 12 章完整专著 →</a>
          <a class="btn-chrome" href="cases/zh/index.html">浏览 10 个实战案例</a>
        </div>
      </article>
    </section>

    <section class="hub-dir-section" aria-label="Interactive Browser Simulators">
      <h2 class="hub-dir-heading">Interactive Simulators · 在线交互实验台</h2>
      <div class="hub-list-row">
        <div class="hub-list-main">
          <strong>Ch 5 · Rogan-Gladen 95% CI Launch Gate</strong>
          Adjust judge sensitivity (TPR), specificity (TNR), and sample size to inspect bias-corrected confidence lower bounds. · 调节评委灵敏度与样本量，直观理解纠偏后的 95% 置信下界门禁。
        </div>
        <div class="hub-list-links">
          <a href="en/index.html#lab-widget-1">English →</a>
          <a href="zh/index.html#lab-widget-1">中文版 →</a>
        </div>
      </div>
      <div class="hub-list-row">
        <div class="hub-list-main">
          <strong>Ch 8 · 2D State-Transition Failure Heatmap</strong>
          Compare multi-step tool failures across 6×6 agent state transitions (76 failures reduced to 21). · 交互式排查多步工具调用的 6×6 状态转移故障热点。
        </div>
        <div class="hub-list-links">
          <a href="en/index.html#lab-widget-2">English →</a>
          <a href="zh/index.html#lab-widget-2">中文版 →</a>
        </div>
      </div>
      <div class="hub-list-row">
        <div class="hub-list-main">
          <strong>Ch 12 · Model Cascade Threshold Calibrator</strong>
          Sweep routing confidence cutoffs to balance daily inference spend against frontier-model agreement. · 滑动级联置信度阈值，实时权衡每日推理成本降幅与端到端精度。
        </div>
        <div class="hub-list-links">
          <a href="en/index.html#lab-widget-3">English →</a>
          <a href="zh/index.html#lab-widget-3">中文版 →</a>
        </div>
      </div>
    </section>

    <footer class="book-footer">
      <div>
        <strong>AI Agent Evaluation Engineering · AI Agent 评估工程</strong> · Yuting · v1.0 (December 2026)
      </div>
      <div>MIT License · Print PDF · EPUB 3.0 · Python 3.12 Labs</div>
    </footer>
  </main>

  <script>
  (function () {{
    "use strict";
    const meta = document.querySelector('meta[name="color-scheme"]');
    const btn = document.getElementById("theme-toggle-btn");
    const mql = window.matchMedia("(prefers-color-scheme: dark)");
    function cur() {{
      const dt = document.documentElement.dataset.theme;
      if (dt === "dark" || dt === "light") return dt;
      const c = meta ? meta.content : "light dark";
      return (c === "dark" || c === "light") ? c : (mql.matches ? "dark" : "light");
    }}
    function apply(val) {{
      if (val === "dark" || val === "light") {{
        if (meta) meta.content = val;
        document.documentElement.dataset.theme = val;
      }} else {{
        if (meta) meta.content = "light dark";
        delete document.documentElement.dataset.theme;
      }}
    }}
    if (btn) {{
      btn.addEventListener("click", function () {{
        const next = cur() === "dark" ? "light" : "dark";
        const sys = mql.matches ? "dark" : "light";
        if (next === sys) {{
          try {{ localStorage.removeItem("color-scheme"); }} catch (_) {{}}
          apply(null);
        }} else {{
          try {{ localStorage.setItem("color-scheme", next); }} catch (_) {{}}
          apply(next);
        }}
      }});
    }}
  }})();
  </script>
</body>
</html>
"""


def verify_web_reader_in_chrome(site_path: Path) -> dict[str, Any]:
    """Verify site/{lang}/index.html in headless Google Chrome (0 console/page errors + working dark-mode toggle)."""
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(site_path.resolve().as_uri(), wait_until="load")
        page.wait_for_timeout(180)

        # Verify dark mode toggle physically flips computed body background color
        if page.locator("#theme-toggle-btn").count() > 0:
            bg_before = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            page.locator("#theme-toggle-btn").click()
            page.wait_for_timeout(60)
            bg_after = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            if bg_before == bg_after:
                raise RuntimeError(
                    f"Dark mode toggle failed to change background in {site_path}: stayed {bg_before}"
                )
            page.locator("#theme-toggle-btn").click()
            page.wait_for_timeout(60)

        if page.locator('[data-w1-preset="approved"]').count() > 0:
            page.locator('[data-w1-preset="approved"]').click()
            page.locator("#w1-tpr").fill("0.94")
            page.locator("#w1-tpr").dispatch_event("input")
            page.locator('[data-w1-preset="blocked"]').click()

        if page.locator('[data-w2-mode="v0_2"]').count() > 0:
            page.locator('[data-w2-mode="v0_2"]').click()
            hm_btn = page.locator('[data-hm-key="HandleOut->GenArgs"]')
            if hm_btn.count() > 0:
                hm_btn.first.click()
            page.locator('[data-w2-mode="v0_1"]').click()

        if page.locator('[data-w3-preset="strict"]').count() > 0:
            page.locator('[data-w3-preset="strict"]').click()
            page.locator("#w3-target-r").fill("0.955")
            page.locator("#w3-target-r").dispatch_event("input")
            page.locator('[data-w3-preset="standard"]').click()

        stats = page.evaluate(
            """() => ({
                chapters: document.querySelectorAll('article.chapter-section').length,
                figures: document.querySelectorAll('figure').length,
                brokenImages: Array.from(document.querySelectorAll('img')).filter(i => !i.complete || i.naturalWidth === 0).length,
                mathNodes: document.querySelectorAll('math').length,
                tables: document.querySelectorAll('.table-wrapper table').length,
                codeBlocks: document.querySelectorAll('.code-block-wrapper').length,
                simulators: document.querySelectorAll('.web-only-simulator').length
            })"""
        )
        browser.close()

    if console_errors or page_errors:
        raise RuntimeError(f"Web Reader JS errors in {site_path}! console={console_errors}, pageerror={page_errors}")
    if stats.get("brokenImages", 0) > 0:
        raise RuntimeError(f"Web Reader {site_path} has broken images: {stats}")
    return stats


def build_language_edition(
    lang: str,
    seeds: dict[str, Any],
    print_css: str,
    web_css: str,
    require_all: bool,
    web_only: bool = False,
    out_pdf: Path | None = None,
    out_epub: Path | None = None,
    out_html: Path | None = None,
) -> None:
    """Compile PDF, EPUB 3.0, and Online Reader for a single language edition ('zh' or 'en')."""
    docs_dir = DOCS_ROOT / lang
    assets_dir = docs_dir / "assets"
    pdf_path = out_pdf or (DIST_ROOT / lang / f"AI_Agent_Evaluation_Architect_Handbook_{lang}.pdf")
    epub_path = out_epub or (DIST_ROOT / lang / f"AI_Agent_Evaluation_Architect_Handbook_{lang}.epub")
    html_path = out_html or (SITE_ROOT / lang / "index.html")

    resolved_files = resolve_chapter_files(docs_dir)
    if require_all and len(resolved_files) != 13:
        found_names = [p.name for _, p in resolved_files]
        raise RuntimeError(
            f"[{lang}] Expected 13 source files (preface + ch01..ch12) in {docs_dir}, "
            f"found {len(resolved_files)}: {found_names}"
        )
    if not resolved_files:
        raise RuntimeError(f"[{lang}] No chapter files found in {docs_dir}.")

    if require_all:
        svg_count = len(list(assets_dir.glob("*.svg"))) if assets_dir.exists() else 0
        if svg_count < 18:
            raise RuntimeError(f"[{lang}] Expected 18 SVG diagrams in {assets_dir}, found {svg_count}.")

    chapters: list[dict[str, Any]] = []
    for spec, md_path in resolved_files:
        ch_data = compile_single_chapter(
            md_path.read_text(encoding="utf-8"),
            spec,
            seeds,
            assets_dir=assets_dir,
            lang=lang,
        )
        chapters.append(ch_data)
        metric_str = (
            f"{ch_data['en_words']:5,d} words"
            if lang == "en"
            else f"{ch_data['cjk_chars']:5,d} CJK chars"
        )
        print(f"[build:{lang}] Compiled {md_path.name:36s} -> {metric_str}, {len(ch_data['sections']):2d} sections")

    if lang == "en" and require_all:
        total_cjk_in_en = sum(c["cjk_chars"] for c in chapters)
        if total_cjk_in_en > 0:
            raise RuntimeError(f"[en] Found {total_cjk_in_en} CJK characters leaked inside English edition!")

    if not web_only:
        pdf_stats, cover_png_bytes = render_two_pass_pdf_and_cover_png(print_css, chapters, pdf_path, lang=lang)
        print(f"[build:{lang}] Target A (Print PDF) READY -> {pdf_path} ({pdf_stats})")

        epub_stats = build_epub3(epub_path, chapters, assets_dir, cover_png_bytes, lang=lang)
        print(f"[build:{lang}] Target B (EPUB 3.0)  READY -> {epub_path} ({epub_stats})")

    html_path.parent.mkdir(parents=True, exist_ok=True)
    rel_pdf = f"../../dist/{lang}/AI_Agent_Evaluation_Architect_Handbook_{lang}.pdf"
    rel_epub = f"../../dist/{lang}/AI_Agent_Evaluation_Architect_Handbook_{lang}.epub"
    web_html = assemble_web_reader_html(
        web_css,
        chapters,
        seeds,
        lang=lang,
        pdf_href=rel_pdf,
        epub_href=rel_epub,
    )
    html_path.write_text(web_html, encoding="utf-8")
    web_stats = verify_web_reader_in_chrome(html_path)
    print(
        f"[build:{lang}] Target C (Web HTML)  READY -> {html_path} "
        f"({html_path.stat().st_size / 1024.0:.1f} KB, {web_stats})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build bilingual PDF, EPUB 3.0, and Online Readers (zh & en).")
    parser.add_argument("--lang", choices=["zh", "en", "all"], default="all", help="Language edition(s) to build.")
    parser.add_argument("--require-all", action="store_true", help="Require all 13 Markdown chapters & 18 SVGs.")
    parser.add_argument("--web-only", action="store_true", help="Rebuild only the web readers and Bilingual Hub.")
    parser.add_argument("--out-pdf", type=Path, default=None, help="Optional custom PDF path (single-lang mode).")
    parser.add_argument("--out-epub", type=Path, default=None, help="Optional custom EPUB path (single-lang mode).")
    parser.add_argument("--out-html", type=Path, default=None, help="Optional custom HTML path (single-lang mode).")
    args = parser.parse_args()

    if not RESULTS_JSON.exists():
        raise FileNotFoundError(f"Missing empirical data file: {RESULTS_JSON}")
    lab_outputs = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    seeds = extract_widget_seeds(lab_outputs)

    print_css = (SCRIPT_DIR / "print_book.css").read_text(encoding="utf-8")
    web_css = (SCRIPT_DIR / "styles.css").read_text(encoding="utf-8")

    langs = ["zh", "en"] if args.lang == "all" else [args.lang]
    for lg in langs:
        build_language_edition(
            lg,
            seeds,
            print_css,
            web_css,
            require_all=args.require_all,
            web_only=args.web_only,
            out_pdf=args.out_pdf if len(langs) == 1 else None,
            out_epub=args.out_epub if len(langs) == 1 else None,
            out_html=args.out_html if len(langs) == 1 else None,
        )

    # Always generate/update the Bilingual Edition Hub at site/index.html
    hub_path = SITE_ROOT / "index.html"
    hub_path.parent.mkdir(parents=True, exist_ok=True)
    hub_path.write_text(assemble_bilingual_hub_html(web_css), encoding="utf-8")
    verify_web_reader_in_chrome(hub_path)
    print(f"[build:hub] Bilingual Edition Hub READY -> {hub_path} ({hub_path.stat().st_size / 1024.0:.1f} KB)")


if __name__ == "__main__":
    main()
