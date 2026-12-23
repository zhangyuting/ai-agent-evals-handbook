#!/usr/bin/env python3
"""Compile Bilingual Field Case Playbooks (`case-studies/{zh,en}/01..10.md`) into Interactive Web Pages.

Outputs:
- `site/cases/zh/index.html` (Chinese Interactive Case Playbooks & Architect Scenarios Workbench)
- `site/cases/en/index.html` (English Interactive Case Playbooks & Architect Scenarios Workbench)
- `site/cases/index.html`    (Bilingual Case Playbooks Edition Launcher & 10-Scenario Directory)
"""

from __future__ import annotations

import html
import json
from pathlib import Path
import re
import sys
from typing import Any

from bs4 import BeautifulSoup
import markdown
from playwright.sync_api import sync_playwright

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
CASES_ROOT = REPO_ROOT / "case-studies"
SITE_CASES_ROOT = REPO_ROOT / "site" / "cases"
GITHUB_BLOB_BASE = "https://github.com/zhangyuting/ai-agent-evals-handbook/blob/main"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_publication import (  # noqa: E402
    ALERT_LABELS,
    FAVICON_DATA_URI,
    convert_latex_safe,
    get_hub_brand_mark_svg,
    highlight_code,
)

CASE_SPECS: list[dict[str, Any]] = [
    {
        "num": "01",
        "slug": "01-text-to-sql-and-data-agent",
        "cat": "sql-coding",
        "cat_en": "SQL & Coding",
        "cat_zh": "代码与数据",
        "short_en": "Text-to-SQL & Data Analyst Agents",
        "short_zh": "Text-to-SQL 与数据分析 Agent",
    },
    {
        "num": "02",
        "slug": "02-refund-and-action-agent",
        "cat": "safety-actions",
        "cat_en": "Write Actions & Safety",
        "cat_zh": "写操作与风控",
        "short_en": "Customer Refund & State-Mutating Agents",
        "short_zh": "客服售后与资金写操作 Agent",
    },
    {
        "num": "03",
        "slug": "03-enterprise-rag-attribution",
        "cat": "rag-research",
        "cat_en": "RAG & Deep Research",
        "cat_zh": "RAG 与长文档",
        "short_en": "Enterprise RAG Blame Attribution",
        "short_zh": "企业知识库 RAG 四象限定责",
    },
    {
        "num": "04",
        "slug": "04-mcp-multistep-tool-agent",
        "cat": "tools-gui",
        "cat_en": "MCP Tools & GUI",
        "cat_zh": "多步工具与 GUI",
        "short_en": "Multi-Step MCP & 40+ Tool Workflows",
        "short_zh": "多步 MCP 与 40+ 工具编排 Agent",
    },
    {
        "num": "05",
        "slug": "05-coding-and-refactoring-agent",
        "cat": "sql-coding",
        "cat_en": "SQL & Coding",
        "cat_zh": "代码与数据",
        "short_en": "Coding & Multi-File Refactoring Agents",
        "short_zh": "Coding 与多文件代码重构 Agent",
    },
    {
        "num": "06",
        "slug": "06-deep-research-long-doc-agent",
        "cat": "rag-research",
        "cat_en": "RAG & Deep Research",
        "cat_zh": "RAG 与长文档",
        "short_en": "Deep Research & Legal/Clinical Long Docs",
        "short_zh": "Deep Research 与法律/医疗长文档",
    },
    {
        "num": "07",
        "slug": "07-multiturn-and-memory-agent",
        "cat": "multiturn-multiagent",
        "cat_en": "Multi-Turn & Multi-Agent",
        "cat_zh": "多轮与多智能体",
        "short_en": "Multi-Turn Copilots & Long-Term Memory",
        "short_zh": "多轮对话与跨会话长期记忆",
    },
    {
        "num": "08",
        "slug": "08-browser-and-gui-automation-agent",
        "cat": "tools-gui",
        "cat_en": "MCP Tools & GUI",
        "cat_zh": "多步工具与 GUI",
        "short_en": "Browser & GUI Computer-Use Agents",
        "short_zh": "浏览器与 GUI 自动化操作 Agent",
    },
    {
        "num": "09",
        "slug": "09-multi-agent-orchestration",
        "cat": "multiturn-multiagent",
        "cat_en": "Multi-Turn & Multi-Agent",
        "cat_zh": "多轮与多智能体",
        "short_en": "Multi-Agent Orchestrators (Planner–Worker)",
        "short_zh": "多智能体协同（Planner-Worker-Verifier）",
    },
    {
        "num": "10",
        "slug": "10-cost-latency-model-cascade",
        "cat": "cost-cascade",
        "cat_en": "Cost & Cascades",
        "cat_zh": "降本与级联",
        "short_en": "Slashing Agent Inference Spend by 60%+",
        "short_zh": "高并发 Agent 推理降本 60%+ 实战",
    },
]

CATEGORY_FILTERS: list[dict[str, str]] = [
    {"id": "all", "en": "All Playbooks (10)", "zh": "全部场景 (10)"},
    {"id": "sql-coding", "en": "SQL & Coding (2)", "zh": "代码与数据 (2)"},
    {"id": "safety-actions", "en": "Write Actions & Safety (1)", "zh": "写操作与风控 (1)"},
    {"id": "rag-research", "en": "RAG & Deep Research (2)", "zh": "RAG 与长文档 (2)"},
    {"id": "tools-gui", "en": "MCP Tools & GUI (2)", "zh": "多步工具与 GUI (2)"},
    {"id": "multiturn-multiagent", "en": "Multi-Turn & Multi-Agent (2)", "zh": "多轮与多智能体 (2)"},
    {"id": "cost-cascade", "en": "Cost & Cascades (1)", "zh": "降本与级联 (1)"},
]

CASE_EXTRA_CSS = """
/* ── Case Playbooks Interactive Explorer Extensions ─────────────────────── */
.book-hero-title,
.book-hero-subtitle {
  text-wrap: balance;
}

.cases-filter-bar {
  background-color: var(--bg-elevated);
  border: 1px solid var(--border);
  border-block-start: 3px solid var(--accent);
  border-radius: 8px;
  padding: 1.1rem 1.25rem;
  margin-block-end: 1.6rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.cases-search-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.cases-search-input {
  flex: 1 1 16rem;
  font-family: var(--font-sans);
  font-size: 0.9rem;
  color: var(--ink);
  background-color: var(--bg-page);
  border: 1px solid var(--border-strong);
  border-radius: 6px;
  padding: 0.48rem 0.8rem;
  min-inline-size: 0;
}

.cases-search-input:focus {
  outline: 2px solid var(--accent);
  outline-offset: 1px;
}

.cases-match-status {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--muted);
  white-space: nowrap;
}

.cases-pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.case-filter-pill {
  font-family: var(--font-sans);
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--ink-secondary);
  background-color: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 0.3rem 0.78rem;
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
}

.case-filter-pill:hover {
  border-color: var(--accent);
  color: var(--accent);
}

.case-filter-pill[aria-pressed="true"] {
  background-color: var(--accent);
  border-color: var(--accent);
  color: #ffffff;
}

@media (prefers-color-scheme: dark) {
  .case-filter-pill[aria-pressed="true"] {
    color: #071822;
  }
}

.cases-matrix-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(18.5rem, 1fr));
  gap: 0.95rem;
  margin-block-end: 2.6rem;
}

.case-summary-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.65rem;
  background-color: var(--bg-elevated);
  border: 1px solid var(--border);
  border-inline-start: 3.5px solid var(--accent);
  border-radius: 7px;
  padding: 0.95rem 1.05rem;
  text-decoration: none;
  color: var(--ink);
  transition: border-color 0.15s ease, transform 0.12s ease;
}

.case-summary-card:hover {
  border-color: var(--accent);
  transform: translateY(-1px);
  text-decoration: none;
}

.case-summary-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.case-num-tag {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--accent);
}

.case-cat-badge {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 600;
  color: var(--muted);
  background-color: var(--bg-subtle);
  border: 1px solid var(--border);
  padding: 0.1rem 0.48rem;
  border-radius: 4px;
}

.case-summary-title {
  font-size: 0.98rem;
  font-weight: 700;
  line-height: 1.38;
  color: var(--ink);
  margin: 0;
}

.case-summary-prompt {
  font-size: 0.83rem;
  line-height: 1.52;
  color: var(--muted);
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.case-summary-thesis {
  font-size: 0.8rem;
  line-height: 1.48;
  color: var(--ink-secondary);
  border-block-start: 1px dashed var(--border);
  padding-block-start: 0.48rem;
  margin: 0;
}

.case-article-header-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-block-end: 0.5rem;
}

.case-empty-state {
  display: none;
  text-align: center;
  padding: 2rem 1rem;
  background-color: var(--bg-subtle);
  border: 1px dashed var(--border-strong);
  border-radius: 8px;
  color: var(--muted);
  margin-block-end: 2rem;
}

.case-hidden {
  display: none !important;
}
"""


def _rewrite_case_href(href: str, lang: str) -> str:
    """Rewrite Markdown links inside case-studies/{lang}/*.md for site/cases/{lang}/index.html."""
    h = href.strip()
    if not h:
        return h

    # Live simulator absolute GitHub Pages URLs -> local/Pages relative reader anchors
    m_sim = re.match(
        r"^https://zhangyuting\.github\.io/ai-agent-evals-handbook/(en|zh)/?(#[A-Za-z0-9_-]+)?$",
        h,
    )
    if m_sim:
        t_lang = m_sim.group(1)
        frag = m_sim.group(2) or ""
        return f"../../{t_lang}/index.html{frag}"

    # Monograph chapters `../../docs/{lang}/ch05-automated-evaluators.md` -> `../../{lang}/index.html#ch05-top`
    m_ch = re.match(r"^(?:\.\./)+docs/(en|zh)/([A-Za-z0-9_-]+)\.md(?:#.*)?$", h)
    if m_ch:
        t_lang, fname = m_ch.group(1), m_ch.group(2)
        if fname == "preface":
            return f"../../{t_lang}/index.html#preface-top"
        m_num = re.match(r"^(ch\d{2})\b", fname)
        if m_num:
            return f"../../{t_lang}/index.html#{m_num.group(1)}-top"
        return f"../../{t_lang}/index.html"

    # Python lab scripts `../../examples/04_agent_tool_heatmap.py` -> GitHub blob link
    m_ex = re.match(r"^(?:\.\./)+examples/([A-Za-z0-9_.-]+)$", h)
    if m_ex:
        return f"{GITHUB_BLOB_BASE}/examples/{m_ex.group(1)}"

    # Sibling case study `04-mcp-multistep-tool-agent.md` -> `#case-04`
    m_sib = re.match(r"^(?:\./)?(\d{2})-[A-Za-z0-9_-]+\.md$", h)
    if m_sib:
        return f"#case-{m_sib.group(1)}"

    # Counterpart language case `../en/01-text-to-sql-and-data-agent.md` -> `../en/index.html#case-01`
    m_other = re.match(r"^\.\./(en|zh)/(\d{2})-[A-Za-z0-9_-]+\.md$", h)
    if m_other:
        return f"../{m_other.group(1)}/index.html#case-{m_other.group(2)}"

    if h == "README.md":
        return "#top-masthead"
    if h in ("../en/README.md", "../zh/README.md"):
        other = "en" if "en" in h else "zh"
        return f"../{other}/index.html"

    return h


def compile_single_case(md_text: str, spec: dict[str, Any], lang: str) -> dict[str, Any]:
    """Compile one Case Playbook Markdown file into rich HTML + extracted metadata for cards & JSON-LD."""
    case_id = f"case-{spec['num']}"
    copy_lbl = "Copy" if lang == "en" else "复制"
    copy_aria = "Copy code" if lang == "en" else "复制代码"
    other_lang = "zh" if lang == "en" else "en"
    other_lbl = "中文版此案例" if lang == "en" else "Read in English"
    if lang == "en":
        other_lbl = "Read Case in Chinese"

    code_store: dict[str, str] = {}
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
        highlighted = highlight_code(body, code_lang)
        key = f"@@CODEBLOCK_{len(code_store):04d}@@"
        code_store[key] = f'<pre class="highlight"><code>{highlighted}</code></pre>'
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
    text = re.sub(r"(?m)^(>.*)\n(?:[ \t]*\n)+(?=>)", r"\1\n\n@@BQSPLIT@@\n\n", text)

    base_html = markdown.markdown(text, extensions=["tables", "sane_lists"])
    base_html = base_html.replace("<p>@@BQSPLIT@@</p>", "").replace("@@BQSPLIT@@", "")

    for k, v in disp_math_store.items():
        base_html = base_html.replace(f"<p>{k}</p>", v).replace(k, v)
    for k, v in inline_math_store.items():
        base_html = base_html.replace(k, v)
    for k, v in inline_code_store.items():
        base_html = base_html.replace(k, v)
    for k, v in code_store.items():
        base_html = base_html.replace(f"<p>{k}</p>", v).replace(k, v)

    soup = BeautifulSoup(base_html, "html.parser")
    alert_map = ALERT_LABELS.get(lang, ALERT_LABELS["zh"])
    colon = ": " if lang == "en" else "："

    # Remove top back-to-README navigation line in web edition (replaced by cleaner card header bar)
    for p_el in list(soup.find_all("p"))[:3]:
        ptxt = p_el.get_text(" ", strip=True)
        if ("README.md" in str(p_el)) and (
            "返回" in ptxt or "Back to Case" in ptxt or "English Version" in ptxt or "Chinese Edition" in ptxt
        ):
            p_el.decompose()
            break

    # Style blockquotes & extract executive snapshot fields
    interview_prompt = ""
    core_thesis = ""
    clincher_text = ""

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

        bq_text = bq.get_text(" ", strip=True)
        if any(k in bq_text for k in ("30 秒场景速览", "30-Second Executive Snapshot")):
            bq["class"] = list(bq.get("class") or []) + ["callout-roadmap"]
            for li in bq.find_all("li"):
                li_txt = re.sub(r"\s+([),.;:!?，。；：！？）])", r"\1", li.get_text(" ", strip=True))
                li_txt = re.sub(r"([（(])\s+", r"\1", li_txt)
                if any(
                    k in li_txt
                    for k in ("高频追问", "面试", "Interview", "Architecture Review Prompt")
                ):
                    parts = re.split(r"[：:]\s*", li_txt, maxsplit=1)
                    interview_prompt = parts[1].strip(" “”\"'") if len(parts) > 1 else li_txt
                elif any(
                    k in li_txt
                    for k in ("破局路线", "一句话", "Core Architectural Thesis", "Core Strategy")
                ):
                    parts = re.split(r"[：:]\s*", li_txt, maxsplit=1)
                    core_thesis = parts[1].strip() if len(parts) > 1 else li_txt
        elif any(k in bq_text for k in ("点睛回答", "Staff-Level Clincher", "架构师面试")):
            bq["class"] = list(bq.get("class") or []) + ["callout-insight"]
            parts = re.split(r"[：:]\s*", bq_text, maxsplit=1)
            clincher_text = parts[1].strip() if len(parts) > 1 else bq_text

    # Rewrite links
    for a_el in soup.find_all("a"):
        href = a_el.get("href", "")
        if href:
            new_href = _rewrite_case_href(href, lang=lang)
            a_el["href"] = new_href
            if new_href.startswith("https://github.com/"):
                a_el["target"] = "_blank"
                a_el["rel"] = "noopener"

    # Format H1 + H2/H3 IDs
    full_title = spec["short_en"] if lang == "en" else spec["short_zh"]
    clean_title = full_title
    h1_tag = soup.find("h1")
    if h1_tag:
        full_title = h1_tag.get_text(" ", strip=True)
        m_split = re.match(r"^(?:案例\s*\d+\s*[｜|]|Case\s*\d+\s*[|｜:])\s*(.+)$", full_title, flags=re.I)
        clean_title = m_split.group(1).strip() if m_split else full_title
        h1_tag["class"] = ["chapter-heading"]
        h1_tag["id"] = f"{case_id}-heading"
        h1_tag["tabindex"] = "-1"
        h1_tag.clear()
        sp = soup.new_tag("span", attrs={"class": "section-header-number"})
        sp.string = f"CASE {spec['num']}" if lang == "en" else f"实战案例 {spec['num']}"
        h1_tag.append(sp)
        h1_tag.append(clean_title)

    sections: list[dict[str, str]] = []
    sec_idx = 0
    for h2 in soup.find_all("h2"):
        sec_idx += 1
        sec_id = f"{case_id}-sec-{sec_idx:02d}"
        h2["id"] = sec_id
        h2["tabindex"] = "-1"
        sections.append({"id": sec_id, "title": h2.get_text(" ", strip=True)})

    for pre_el in list(soup.find_all("pre", class_="highlight")):
        wrap = soup.new_tag("div", attrs={"class": "code-block-wrapper"})
        btn = soup.new_tag(
            "button",
            attrs={"type": "button", "class": "copy-btn", "aria-label": copy_aria},
        )
        btn.string = copy_lbl
        pre_el.replace_with(wrap)
        wrap.append(btn)
        wrap.append(pre_el)

    for tbl_idx, tbl in enumerate(list(soup.find_all("table")), start=1):
        tw = soup.new_tag(
            "div",
            attrs={
                "class": "table-wrapper",
                "tabindex": "0",
                "role": "region",
                "aria-label": f"{clean_title} Table {tbl_idx}",
            },
        )
        tbl.replace_with(tw)
        tw.append(tbl)

    cat_label = spec["cat_en"] if lang == "en" else spec["cat_zh"]
    header_bar = (
        f'<div class="case-article-header-bar">'
        f'<span class="case-cat-badge">{html.escape(cat_label)}</span>'
        f'<a class="btn-chrome" href="../{other_lang}/index.html#{case_id}">{html.escape(other_lbl)}</a>'
        f"</div>"
    )

    plain_txt = soup.get_text(" ", strip=True)
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", plain_txt))
    en_words = len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", plain_txt))

    return {
        "num": spec["num"],
        "slug": spec["slug"],
        "case_id": case_id,
        "cat": spec["cat"],
        "cat_label": cat_label,
        "short_title": spec["short_en"] if lang == "en" else spec["short_zh"],
        "clean_title": clean_title,
        "full_title": full_title,
        "interview_prompt": interview_prompt or clean_title,
        "core_thesis": core_thesis or clincher_text[:180],
        "clincher_text": clincher_text or core_thesis,
        "sections": sections,
        "web_html": header_bar + "\n" + str(soup),
        "cjk_chars": cjk_chars,
        "en_words": en_words,
    }


def _build_cases_toc_html(cases: list[dict[str, Any]], lang: str) -> str:
    aria = "Case Playbooks Navigation" if lang == "en" else "实战案例目录导航"
    lbl_top = "10-Scenario Quick Matrix" if lang == "en" else "十大高频场景速查表"
    lbl_cases = "Field Case Playbooks (10)" if lang == "en" else "十大高频实战作战卡"
    lbl_sims = "Interactive Statistical Simulators" if lang == "en" else "配套在线交互模拟器（专著）"

    blocks = [
        f'<nav class="toc-nav" aria-label="{aria}">',
        '<div class="toc-part-group">',
        f'<div class="toc-part-label">{lbl_cases}</div>',
        f'<ul class="toc-sec-list" style="margin-bottom:0.6rem;"><li><a href="#cases-matrix">{lbl_top}</a></li></ul>',
    ]
    for idx, c in enumerate(cases):
        open_attr = " open" if idx < 2 else ""
        sec_lis = [f'<li><a href="#{c["case_id"]}">{"Overview" if lang == "en" else "30 秒速览"}</a></li>']
        for s in c["sections"]:
            sec_lis.append(f'<li><a href="#{html.escape(s["id"])}">{html.escape(s["title"])}</a></li>')
        blocks.append(
            f'<details class="toc-chapter-details" data-toc-cat="{c["cat"]}" data-toc-case="{c["case_id"]}"{open_attr}>'
            f'<summary><span><span class="toc-ch-prefix">#{c["num"]}</span>{html.escape(c["short_title"])}</span></summary>'
            f'<ul class="toc-sec-list">{"".join(sec_lis)}</ul>'
            f"</details>"
        )
    blocks.append("</div>")

    # Direct bridge to the 3 live simulators in the Monograph reader
    if lang == "en":
        sim_links = [
            ('<li><a href="../../en/index.html#lab-widget-1">Ch 5 · Rogan-Gladen 95% CI Gate</a></li>'),
            ('<li><a href="../../en/index.html#lab-widget-2">Ch 8 · 2D Tool Transition Heatmap</a></li>'),
            ('<li><a href="../../en/index.html#lab-widget-3">Ch 12 · Model Cascade Calibrator</a></li>'),
        ]
    else:
        sim_links = [
            ('<li><a href="../../zh/index.html#lab-widget-1">第 5 章 · Rogan-Gladen 门禁模拟器</a></li>'),
            ('<li><a href="../../zh/index.html#lab-widget-2">第 8 章 · 二维工具转移失败热力图</a></li>'),
            ('<li><a href="../../zh/index.html#lab-widget-3">第 12 章 · 模型级联阈值校准器</a></li>'),
        ]
    blocks.append(
        f'<div class="toc-part-group"><div class="toc-part-label">{lbl_sims}</div>'
        f'<ul class="toc-sec-list">{"".join(sim_links)}</ul></div>'
    )
    blocks.append("</nav>")
    return "".join(blocks)


def _get_cases_interactive_js(lang: str) -> str:
    is_en = lang == "en"
    copied_lbl = "Copied" if is_en else "已复制"
    copy_lbl = "Copy" if is_en else "复制"
    dark_lbl = "Dark Mode" if is_en else "深色模式"
    light_lbl = "Light Paper" if is_en else "浅色纸张"
    hide_toc = "Hide Index" if is_en else "收起目录"
    show_toc = "Show Index" if is_en else "展开目录"
    showing_all = "Showing all 10 scenarios" if is_en else "当前显示全部 10 个实战场景"
    showing_fmt = "Matched {n} / 10 scenarios" if is_en else "已筛选出 {n} / 10 个实战场景"

    return f"""
(function () {{
  "use strict";
  const metaScheme = document.querySelector('meta[name="color-scheme"]');
  const themeBtn = document.getElementById("theme-toggle-btn");
  const themeLbl = document.getElementById("theme-toggle-label");
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  function effectiveTheme() {{
    const cur = metaScheme ? metaScheme.content : "light dark";
    if (cur === "dark" || cur === "light") return cur;
    return systemDark.matches ? "dark" : "light";
  }}
  function syncThemeLabel() {{
    if (!themeLbl) return;
    themeLbl.textContent = effectiveTheme() === "dark" ? {json.dumps(light_lbl)} : {json.dumps(dark_lbl)};
  }}
  if (themeBtn && metaScheme) {{
    themeBtn.addEventListener("click", function () {{
      const next = effectiveTheme() === "dark" ? "light" : "dark";
      metaScheme.content = next;
      try {{ localStorage.setItem("color-scheme", next); }} catch (_) {{}}
      syncThemeLabel();
    }});
    systemDark.addEventListener("change", syncThemeLabel);
    syncThemeLabel();
  }}

  // Desktop TOC collapse
  const tocToggle = document.getElementById("desktop-toc-toggle");
  if (tocToggle) {{
    tocToggle.addEventListener("click", function () {{
      const collapsed = document.body.classList.toggle("toc-collapsed");
      tocToggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
      tocToggle.textContent = collapsed ? {json.dumps(show_toc)} : {json.dumps(hide_toc)};
    }});
  }}

  // Mobile drawer
  const drawer = document.getElementById("mobile-toc-drawer");
  const openBtn = document.getElementById("mobile-toc-open");
  const closeBtn = document.getElementById("mobile-toc-close");
  if (drawer && openBtn) {{
    openBtn.addEventListener("click", function () {{
      if (typeof drawer.showModal === "function") drawer.showModal();
      openBtn.setAttribute("aria-expanded", "true");
    }});
    if (closeBtn) closeBtn.addEventListener("click", function () {{ drawer.close(); }});
    drawer.addEventListener("close", function () {{ openBtn.setAttribute("aria-expanded", "false"); }});
    drawer.addEventListener("click", function (e) {{
      if (e.target === drawer || e.target.closest("a")) drawer.close();
    }});
  }}

  // Copy code buttons
  document.querySelectorAll(".copy-btn").forEach(function (btn) {{
    btn.addEventListener("click", function () {{
      const code = btn.parentElement.querySelector("code");
      if (!code) return;
      navigator.clipboard.writeText(code.innerText).then(function () {{
        btn.textContent = {json.dumps(copied_lbl)};
        setTimeout(function () {{ btn.textContent = {json.dumps(copy_lbl)}; }}, 1400);
      }}).catch(function () {{}});
    }});
  }});

  // Category filter pills + keyword search
  let activeCat = "all";
  const searchInput = document.getElementById("cases-search-input");
  const statusEl = document.getElementById("cases-match-status");
  const emptyEl = document.getElementById("cases-empty-state");
  const pills = Array.from(document.querySelectorAll(".case-filter-pill"));
  const cards = Array.from(document.querySelectorAll(".case-summary-card"));
  const articles = Array.from(document.querySelectorAll("article.case-playbook-article"));
  const tocItems = Array.from(document.querySelectorAll("[data-toc-case]"));

  function applyFilters() {{
    const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
    let visibleCount = 0;
    const visibleIds = new Set();

    articles.forEach(function (art) {{
      const cat = art.getAttribute("data-cat") || "";
      const catOk = (activeCat === "all" || cat === activeCat);
      const txtOk = (!q || art.textContent.toLowerCase().indexOf(q) !== -1);
      const show = catOk && txtOk;
      art.classList.toggle("case-hidden", !show);
      if (show) {{
        visibleCount += 1;
        visibleIds.add(art.id);
      }}
    }});

    cards.forEach(function (card) {{
      const targetId = (card.getAttribute("href") || "").replace("#", "");
      card.classList.toggle("case-hidden", !visibleIds.has(targetId));
    }});

    tocItems.forEach(function (item) {{
      const targetId = item.getAttribute("data-toc-case") || "";
      item.classList.toggle("case-hidden", !visibleIds.has(targetId));
    }});

    if (emptyEl) emptyEl.style.display = visibleCount === 0 ? "block" : "none";
    if (statusEl) {{
      statusEl.textContent = (activeCat === "all" && !q)
        ? {json.dumps(showing_all)}
        : {json.dumps(showing_fmt)}.replace("{{n}}", String(visibleCount));
    }}
  }}

  pills.forEach(function (pill) {{
    pill.addEventListener("click", function () {{
      activeCat = pill.getAttribute("data-filter-cat") || "all";
      pills.forEach(function (p) {{
        p.setAttribute("aria-pressed", p === pill ? "true" : "false");
      }});
      applyFilters();
    }});
  }});

  if (searchInput) {{
    searchInput.addEventListener("input", applyFilters);
  }}
}})();
"""


def assemble_cases_lang_html(web_css: str, cases: list[dict[str, Any]], lang: str) -> str:
    """Assemble `site/cases/{lang}/index.html`."""
    is_en = lang == "en"
    html_lang = "en" if is_en else "zh-CN"
    og_locale = "en_US" if is_en else "zh_CN"

    page_title = (
        "AI Agent Evaluation Case Playbooks: 10 Production Blueprints & Architect Interview Scenarios"
        if is_en
        else "AI Agent 评估工程实战案例库：十大高频生产场景与架构师系统设计方案"
    )
    meta_desc = (
        "10 end-to-end production evaluation blueprints and Staff AI Agent Architect interview case studies by Yuting: Text-to-SQL, Refund Write-Actions, RAG Attribution, 40-Tool MCP Agents, Coding, Deep Research, Multi-Turn Memory, Browser GUI, Multi-Agent, and 60% Cost Cascades."
        if is_en
        else "面向一线开发者与 AI Agent 架构师的 10 大高频评估实战作战卡（Yuting）：涵盖 Text-to-SQL、客服退款写操作、企业 RAG 定责、多步 MCP 工具、代码重构、长文档 Deep Research、多轮记忆、浏览器 GUI、多智能体协同与模型级联降本。"
    )
    keywords = (
        "AI Agent Evaluation Case Studies, LLM Eval Interview Questions, Text-to-SQL Evaluation, RAG Attribution, MCP Tool Calling Eval, Coding Agent Eval, Multi-Agent Evaluation, Model Cascade Cost Optimization"
        if is_en
        else "AI Agent 评估案例, 大模型评估面试题, Text-to-SQL 评估, RAG 幻觉定责, MCP 工具调用评估, Coding Agent 评估, 多智能体评估, 模型级联降本"
    )

    # Rich JSON-LD: FAQPage (all 10 scenarios!) + ItemList
    faq_entities = []
    item_list_elements = []
    for idx, c in enumerate(cases, start=1):
        q_name = c["interview_prompt"]
        if not q_name.endswith(("?", "？")):
            q_name = f"{c['clean_title']}: {q_name}"
        ans_txt = f"{c['core_thesis']} {c['clincher_text']}".strip()
        faq_entities.append(
            {
                "@type": "Question",
                "name": q_name,
                "acceptedAnswer": {"@type": "Answer", "text": ans_txt},
            }
        )
        item_list_elements.append(
            {
                "@type": "ListItem",
                "position": idx,
                "name": c["full_title"],
                "url": f"#{c['case_id']}",
            }
        )

    cases_jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "CollectionPage",
                    "name": page_title,
                    "author": {"@type": "Person", "name": "Yuting"},
                    "inLanguage": html_lang,
                    "datePublished": "2026-12-23",
                    "license": "https://opensource.org/licenses/MIT",
                    "description": meta_desc,
                    "mainEntity": {
                        "@type": "ItemList",
                        "numberOfItems": len(cases),
                        "itemListElement": item_list_elements,
                    },
                },
                {
                    "@type": "FAQPage",
                    "mainEntity": faq_entities,
                },
            ],
        },
        ensure_ascii=False,
    )

    toc_html = _build_cases_toc_html(cases, lang=lang)
    js_code = _get_cases_interactive_js(lang=lang)

    # Filter pills HTML
    pill_btns = []
    for idx_f, f_spec in enumerate(CATEGORY_FILTERS):
        pressed = "true" if idx_f == 0 else "false"
        lbl = f_spec["en"] if is_en else f_spec["zh"]
        pill_btns.append(
            f'<button type="button" class="case-filter-pill" data-filter-cat="{f_spec["id"]}" aria-pressed="{pressed}">'
            f"{html.escape(lbl)}</button>"
        )

    # 10 Quick-Jump Cards HTML
    summary_cards = []
    article_blocks = []
    for c in cases:
        summary_cards.append(
            f'<a class="case-summary-card" href="#{c["case_id"]}" data-card-cat="{c["cat"]}">'
            f'<div>'
            f'<div class="case-summary-top">'
            f'<span class="case-num-tag">CASE {c["num"]}</span>'
            f'<span class="case-cat-badge">{html.escape(c["cat_label"])}</span>'
            f"</div>"
            f'<h3 class="case-summary-title">{html.escape(c["short_title"])}</h3>'
            f'<p class="case-summary-prompt">“{html.escape(c["interview_prompt"])}”</p>'
            f"</div>"
            f'<p class="case-summary-thesis"><strong>{"Blueprint:" if is_en else "破局："}</strong> {html.escape(c["core_thesis"])}</p>'
            f"</a>"
        )
        article_blocks.append(
            f'<article class="chapter-section case-playbook-article" id="{c["case_id"]}" data-cat="{c["cat"]}" tabindex="-1">\n'
            f'{c["web_html"]}\n'
            f"</article>"
        )

    pdf_href = f"../../../dist/{lang}/AI_Agent_Evaluation_Architect_Handbook_{lang}.pdf"
    book_href = f"../../{lang}/index.html"
    hub_href = "../../index.html"
    switch_href = "../zh/index.html" if is_en else "../en/index.html"
    switch_lbl = "简体中文" if is_en else "English"

    mobile_open_lbl = "☰ Playbooks" if is_en else "☰ 案例目录"
    topbar_title = (
        "Field Case Playbooks · 10 Production Eval Blueprints"
        if is_en
        else "AI Agent 评估实战案例库 · 十大高频场景作战卡"
    )
    hub_lbl = "Editions" if is_en else "双语总门户"
    book_lbl = "12-Ch Monograph" if is_en else "阅读 12 章完整专著"
    hide_toc_lbl = "Hide Index" if is_en else "收起目录"
    pdf_lbl = "Book PDF" if is_en else "专著 PDF"
    theme_init_lbl = "Dark Mode" if is_en else "深色模式"

    hero_kicker = (
        "FAST TRACK · 3-MINUTE PRODUCTION BLUEPRINTS & ARCHITECT INTERVIEW PLAYBOOK"
        if is_en
        else "实战快车道 · 3 分钟生产级评估方案与架构师系统设计必答题"
    )
    hero_h1 = (
        "10 AI Agent Evaluation Case Playbooks"
        if is_en
        else "十大高频 AI Agent 评估实战案例库"
    )
    hero_sub = (
        "Concrete failure traces, fatal anti-patterns, runnable Python assertions, and copy-paste launch gates across the 10 highest-pain production agent architectures."
        if is_en
        else "不绕弯子、不讲空话：从真实线上静默翻车轨迹出发，逐一拆解 10 类主流 Agent 的评估死穴、Python 确定性断言、统计门禁看板与架构师面试点睛回答。"
    )
    hero_meta = (
        f"By <strong>Yuting</strong> · v1.0 (December 2026) · Companion to the 12-Chapter Monograph (<em>AI Agent Evaluation Engineering</em>)"
        if is_en
        else f"作者：<strong>Yuting</strong> · v1.0（2026 年 12 月） · 《AI Agent 评估工程》十二章专著配套实战作战卡"
    )
    search_ph = (
        "Filter by keyword (e.g., Text-to-SQL, Rogan-Gladen, MCP, RAG, refund, cascade, interview)..."
        if is_en
        else "输入关键词实时筛选（如：SQL、退款、RAG、MCP 热力图、多智能体、降本、面试）..."
    )
    status_init = "Showing all 10 scenarios" if is_en else "当前显示全部 10 个实战场景"
    empty_msg = (
        "No case playbooks matched your current filter. Click 'All Playbooks (10)' or clear the search box."
        if is_en
        else "未找到匹配当前筛选条件的实战案例，请点击“全部场景 (10)”或清空搜索词。"
    )

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {{
      document.querySelector('meta[name="color-scheme"]').content =
        localStorage.getItem("color-scheme") ?? "light dark";
    }} catch (_) {{}}
  </script>
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(meta_desc)}">
  <meta name="keywords" content="{html.escape(keywords)}">
  <meta name="author" content="Yuting">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
  <link rel="alternate" hreflang="en" href="../en/index.html">
  <link rel="alternate" hreflang="zh-Hans" href="../zh/index.html">
  <link rel="alternate" hreflang="x-default" href="../index.html">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="{og_locale}">
  <meta property="og:title" content="{html.escape(page_title)}">
  <meta property="og:description" content="{html.escape(meta_desc)}">
  <meta property="og:image" content="../../assets/social-preview.png">
  <meta property="og:image:width" content="1280">
  <meta property="og:image:height" content="640">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" type="image/svg+xml" href="{FAVICON_DATA_URI}">
  <script type="application/ld+json">{cases_jsonld}</script>
  <style>
{web_css}
{CASE_EXTRA_CSS}
  </style>
</head>
<body>
  <div id="reading-progress" aria-hidden="true"></div>

  <header class="topbar">
    <div class="topbar-left">
      <button type="button" class="btn-chrome" id="mobile-toc-open" aria-label="Open case index" aria-expanded="false" aria-controls="mobile-toc-drawer">
        {html.escape(mobile_open_lbl)}
      </button>
      <a class="topbar-brand" href="#top-masthead">
        <span class="topbar-badge">10 CASES</span>
        <span class="topbar-title">{html.escape(topbar_title)}</span>
      </a>
    </div>
    <div class="topbar-actions">
      <a class="btn-chrome" href="{hub_href}">{html.escape(hub_lbl)}</a>
      <a class="btn-chrome btn-chrome-primary" href="{book_href}">{html.escape(book_lbl)}</a>
      <a class="btn-chrome" href="{switch_href}">{html.escape(switch_lbl)}</a>
      <button type="button" class="btn-chrome" id="desktop-toc-toggle" aria-expanded="true">{html.escape(hide_toc_lbl)}</button>
      <a class="btn-chrome" href="{pdf_href}" target="_blank" rel="noopener">{html.escape(pdf_lbl)}</a>
      <button type="button" class="btn-chrome" id="theme-toggle-btn" aria-label="Toggle color theme">
        <span id="theme-toggle-label">{html.escape(theme_init_lbl)}</span>
      </button>
    </div>
  </header>

  <dialog class="Drawer" id="mobile-toc-drawer" aria-label="Case Playbooks Drawer">
    <div class="Drawer-sheet">
      <div class="Drawer-top">
        <strong>{html.escape(topbar_title)}</strong>
        <button type="button" class="btn-chrome" id="mobile-toc-close" aria-label="Close" autofocus>✕</button>
      </div>
      {toc_html}
    </div>
  </dialog>

  <div class="book-layout">
    <aside class="toc-sidebar" aria-label="Case Playbooks Navigation">
      {toc_html}
    </aside>

    <main class="monograph-main" id="top-masthead">
      <div class="monograph-container">
        <header class="book-hero">
          <div class="book-hero-kicker">{html.escape(hero_kicker)}</div>
          <h1 class="book-hero-title">{html.escape(hero_h1)}</h1>
          <p class="book-hero-subtitle">{html.escape(hero_sub)}</p>
          <div class="book-hero-actions">
            <a class="btn-chrome btn-chrome-primary" href="#cases-matrix">{"Browse 10 Scenarios" if is_en else "速览 10 大高频场景"}</a>
            <a class="btn-chrome" href="{book_href}">{html.escape(book_lbl)}</a>
            <a class="btn-chrome" href="{switch_href}">{html.escape(switch_lbl)}</a>
          </div>
          <div class="book-hero-meta">{hero_meta}</div>
        </header>

        <section id="cases-matrix" aria-label="Scenario Filter and Quick Matrix">
          <div class="cases-filter-bar">
            <div class="cases-search-row">
              <input type="search" id="cases-search-input" class="cases-search-input" placeholder="{html.escape(search_ph)}" aria-label="{html.escape(search_ph)}">
              <span id="cases-match-status" class="cases-match-status">{html.escape(status_init)}</span>
            </div>
            <div class="cases-pill-row" role="group" aria-label="Filter by scenario category">
              {''.join(pill_btns)}
            </div>
          </div>

          <div id="cases-empty-state" class="case-empty-state">{html.escape(empty_msg)}</div>

          <div class="cases-matrix-grid">
            {''.join(summary_cards)}
          </div>
        </section>

        {''.join(article_blocks)}

        <footer class="book-footer">
          <div>
            <strong>{html.escape(page_title)}</strong> · Yuting · v1.0 (2026.12)<br>
            {"Need full mathematical derivations and browser simulators? " if is_en else "想要系统掌握全书 12 组统计推导与三组实时交互模拟器？"}
            <a href="{book_href}">{"Open the 12-Chapter Interactive Monograph →" if is_en else "点此进入 12 章完整在线专著 →"}</a>
          </div>
          <div>10 Case Playbooks · MIT License</div>
        </footer>
      </div>
    </main>
  </div>

  <script>
{js_code}
  </script>
</body>
</html>
"""


def assemble_cases_hub_html(web_css: str, zh_cases: list[dict[str, Any]], en_cases: list[dict[str, Any]]) -> str:
    """Assemble bilingual Case Playbooks launcher `site/cases/index.html`."""
    emblem = get_hub_brand_mark_svg()
    rows_html = []
    for en_c, zh_c in zip(en_cases, zh_cases):
        rows_html.append(
            f"<tr>"
            f'<td style="font-family:var(--font-mono);font-weight:700;color:var(--accent);white-space:nowrap;">#{en_c["num"]}</td>'
            f'<td><strong><a href="en/index.html#{en_c["case_id"]}">{html.escape(en_c["short_title"])}</a></strong><br>'
            f'<span lang="zh-CN"><a href="zh/index.html#{zh_c["case_id"]}">{html.escape(zh_c["short_title"])}</a></span></td>'
            f'<td style="font-size:0.84rem;color:var(--ink-secondary);">{html.escape(en_c["core_thesis"])}</td>'
            f'<td style="white-space:nowrap;"><a class="btn-chrome" href="en/index.html#{en_c["case_id"]}">EN</a> '
            f'<a class="btn-chrome" href="zh/index.html#{zh_c["case_id"]}">中文</a></td>'
            f"</tr>"
        )

    hub_jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "AI Agent Evaluation Field Case Playbooks · AI Agent 评估实战案例库",
            "author": {"@type": "Person", "name": "Yuting"},
            "inLanguage": ["en", "zh-CN"],
            "datePublished": "2026-12-23",
            "description": "10 bilingual production evaluation blueprints and Staff AI Agent Architect interview case playbooks.",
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
      document.querySelector('meta[name="color-scheme"]').content =
        localStorage.getItem("color-scheme") ?? "light dark";
    }} catch (_) {{}}
  </script>
  <title>Field Case Playbooks · AI Agent 评估实战案例库 (10 Production Scenarios)</title>
  <meta name="description" content="10 bilingual production evaluation blueprints and Staff AI Agent Architect interview playbooks by Yuting: Text-to-SQL, Refund Write-Actions, RAG Attribution, 40-Tool MCP Agents, Coding, Deep Research, Multi-Turn Memory, Browser GUI, Multi-Agent, and Cost Cascades.">
  <meta name="author" content="Yuting">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
  <link rel="alternate" hreflang="en" href="en/index.html">
  <link rel="alternate" hreflang="zh-Hans" href="zh/index.html">
  <link rel="alternate" hreflang="x-default" href="index.html">
  <meta property="og:type" content="website">
  <meta property="og:title" content="Field Case Playbooks · AI Agent 评估实战案例库">
  <meta property="og:description" content="3-minute production AI agent evaluation blueprints & Staff Architect interview playbooks (English & 简体中文).">
  <meta property="og:image" content="../assets/social-preview.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" type="image/svg+xml" href="{FAVICON_DATA_URI}">
  <script type="application/ld+json">{hub_jsonld}</script>
  <style>
{web_css}
    .hub-wrap {{ max-inline-size: 64rem; margin: 0 auto; padding: calc(var(--topbar-h) + 2.2rem) 1.5rem 4rem; }}
    .hub-hero {{ text-align: center; margin-block-end: 2.1rem; }}
    .hub-emblem {{ inline-size: 4.6rem; block-size: 4.6rem; margin: 0 auto 1rem; }}
    .hub-emblem svg {{ inline-size: 100%; block-size: 100%; display: block; }}
    .hub-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(18.5rem, 1fr)); gap: 1.4rem; margin-block-end: 2rem; }}
    .hub-card {{ background-color: var(--bg-elevated); border: 1px solid var(--border); border-block-start: 3.5px solid var(--accent); border-radius: 8px; padding: 1.45rem 1.5rem; display: flex; flex-direction: column; justify-content: space-between; gap: 1rem; }}
    .hub-actions {{ display: flex; flex-wrap: wrap; gap: 0.55rem; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <a class="topbar-brand" href="../index.html">
        <span class="topbar-badge">10 CASES</span>
        <span class="topbar-title">Field Case Playbooks · AI Agent 评估实战案例库</span>
      </a>
    </div>
    <div class="topbar-actions">
      <a class="btn-chrome" href="../index.html">← Monograph Hub · 返回总门户</a>
      <a class="btn-chrome btn-chrome-primary" href="en/index.html">English Playbooks</a>
      <a class="btn-chrome btn-chrome-primary" href="zh/index.html">中文实战案例库</a>
      <button type="button" class="btn-chrome" id="hub-theme-btn" aria-label="Toggle color theme">
        <span id="hub-theme-lbl">Dark Mode · 深色</span>
      </button>
    </div>
  </header>

  <main class="hub-wrap">
    <header class="hub-hero">
      <div class="hub-emblem">{emblem}</div>
      <div class="book-hero-kicker">FAST TRACK · 10 PRODUCTION SCENARIOS &amp; ARCHITECT INTERVIEW PLAYBOOKS</div>
      <h1 class="book-hero-title">AI Agent Evaluation Case Playbooks</h1>
      <p class="book-hero-subtitle">
        3-Minute End-to-End Production Evaluation Blueprints &amp; Copy-Paste Scorecards<br>
        <span lang="zh-CN">AI Agent 评估工程十大高频实战案例库：3 分钟抄作业与架构师面试必答题</span>
      </p>
      <div class="book-hero-meta">By <strong>Yuting</strong> · v1.0 · December 2026 / 2026 年 12 月</div>
    </header>

    <section class="hub-grid" aria-label="Case Playbook Editions">
      <article class="hub-card" lang="en">
        <div>
          <div style="font-family:var(--font-mono);font-size:0.75rem;font-weight:700;color:var(--accent);letter-spacing:0.1em;margin-bottom:0.35rem;">ENGLISH PLAYBOOKS · 10 SCENARIOS</div>
          <h2 style="font-family:var(--font-serif);font-size:1.38rem;margin:0 0 0.45rem 0;">Interactive Case Explorer (English)</h2>
          <p style="font-size:0.9rem;color:var(--ink-secondary);line-height:1.6;margin:0;">
            Filter by architecture (SQL/Coding, Refund Write-Actions, RAG Attribution, 40-Tool MCP, Deep Research, Multi-Turn Memory, Browser GUI, Multi-Agent, Cost Cascades), copy Python 3.12 assertions, and grab production launch gates.
          </p>
        </div>
        <div class="hub-actions">
          <a class="btn-chrome btn-chrome-primary" href="en/index.html">Open English Case Playbooks →</a>
          <a class="btn-chrome" href="../en/index.html">12-Ch Monograph (EN)</a>
        </div>
      </article>

      <article class="hub-card" lang="zh-CN">
        <div>
          <div style="font-family:var(--font-mono);font-size:0.75rem;font-weight:700;color:var(--accent);letter-spacing:0.1em;margin-bottom:0.35rem;">简体中文实战案例库 · 10 大高频场景</div>
          <h2 style="font-family:var(--font-serif);font-size:1.38rem;margin:0 0 0.45rem 0;">中文交互式案例库与面试作战卡</h2>
          <p style="font-size:0.9rem;color:var(--ink-secondary);line-height:1.6;margin:0;">
            支持按标签与关键词秒筛 10 类主流 Agent 评估痛点：看清静默翻车轨迹、避开三个外行评估死穴、直接复用 Python 确定性断言与上线红线指标看板。
          </p>
        </div>
        <div class="hub-actions">
          <a class="btn-chrome btn-chrome-primary" href="zh/index.html">进入中文实战案例库 →</a>
          <a class="btn-chrome" href="../zh/index.html">12 章完整专著（中文）</a>
        </div>
      </article>
    </section>

    <div class="table-wrapper" tabindex="0" role="region" aria-label="10 Scenarios Directory">
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Scenario · 实战场景</th>
            <th>Core Evaluation Architecture</th>
            <th>Open</th>
          </tr>
        </thead>
        <tbody>
          {''.join(rows_html)}
        </tbody>
      </table>
    </div>
  </main>

  <script>
  (function () {{
    const meta = document.querySelector('meta[name="color-scheme"]');
    const btn = document.getElementById("hub-theme-btn");
    const lbl = document.getElementById("hub-theme-lbl");
    const mql = window.matchMedia("(prefers-color-scheme: dark)");
    function cur() {{
      const c = meta ? meta.content : "light dark";
      return (c === "dark" || c === "light") ? c : (mql.matches ? "dark" : "light");
    }}
    function sync() {{
      if (lbl) lbl.textContent = cur() === "dark" ? "Light Paper · 浅色" : "Dark Mode · 深色";
    }}
    if (btn && meta) {{
      btn.addEventListener("click", function () {{
        const next = cur() === "dark" ? "light" : "dark";
        meta.content = next;
        try {{ localStorage.setItem("color-scheme", next); }} catch (_) {{}}
        sync();
      }});
      mql.addEventListener("change", sync);
      sync();
    }}
  }})();
  </script>
</body>
</html>
"""


def verify_case_pages_in_chrome(paths: list[Path]) -> None:
    """Verify compiled case playbook HTML pages in headless Google Chrome (0 JS/page errors, working filter)."""
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        for html_path in paths:
            console_errors: list[str] = []
            page_errors: list[str] = []
            page = browser.new_page(viewport={"width": 1440, "height": 960})
            page.on("console", lambda msg, ce=console_errors: ce.append(msg.text) if msg.type == "error" else None)
            page.on("pageerror", lambda err, pe=page_errors: pe.append(str(err)))
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.wait_for_timeout(120)

            if page.locator('[data-filter-cat="rag-research"]').count() > 0:
                page.locator('[data-filter-cat="rag-research"]').click()
                visible = page.locator("article.case-playbook-article:not(.case-hidden)").count()
                if visible != 2:
                    raise RuntimeError(f"Expected 2 visible RAG cases in {html_path}, got {visible}")
                page.locator('[data-filter-cat="all"]').click()
                all_vis = page.locator("article.case-playbook-article:not(.case-hidden)").count()
                if all_vis != 10:
                    raise RuntimeError(f"Expected 10 visible cases after reset in {html_path}, got {all_vis}")

            page.close()
            if console_errors or page_errors:
                raise RuntimeError(f"JS errors in {html_path}: console={console_errors}, page={page_errors}")
        browser.close()


def build_all_case_studies(verify_browser: bool = True) -> dict[str, Any]:
    """Compile all 10 bilingual Markdown case playbooks into `site/cases/{index,en/index,zh/index}.html`."""
    web_css = (SCRIPT_DIR / "styles.css").read_text(encoding="utf-8")
    compiled_by_lang: dict[str, list[dict[str, Any]]] = {"zh": [], "en": []}

    for lang in ("zh", "en"):
        lang_dir = CASES_ROOT / lang
        for spec in CASE_SPECS:
            md_path = lang_dir / f"{spec['slug']}.md"
            if not md_path.is_file():
                raise FileNotFoundError(f"Missing Case Playbook Markdown file: {md_path}")
            case_data = compile_single_case(md_path.read_text(encoding="utf-8"), spec, lang=lang)
            if lang == "en" and case_data["cjk_chars"] > 0:
                raise RuntimeError(
                    f"[cases:en] Found {case_data['cjk_chars']} CJK characters leaked inside {md_path.name}!"
                )
            compiled_by_lang[lang].append(case_data)
            metric = f"{case_data['en_words']:4,d} words" if lang == "en" else f"{case_data['cjk_chars']:4,d} CJK chars"
            print(f"[cases:{lang}] Compiled {md_path.name:40s} -> {metric}, {len(case_data['sections'])} sections")

        out_lang_html = SITE_CASES_ROOT / lang / "index.html"
        out_lang_html.parent.mkdir(parents=True, exist_ok=True)
        out_lang_html.write_text(
            assemble_cases_lang_html(web_css, compiled_by_lang[lang], lang=lang),
            encoding="utf-8",
        )
        print(f"[cases:{lang}] Interactive Case Explorer READY -> {out_lang_html} ({out_lang_html.stat().st_size / 1024.0:.1f} KB)")

    hub_html_path = SITE_CASES_ROOT / "index.html"
    hub_html_path.parent.mkdir(parents=True, exist_ok=True)
    hub_html_path.write_text(
        assemble_cases_hub_html(web_css, compiled_by_lang["zh"], compiled_by_lang["en"]),
        encoding="utf-8",
    )
    print(f"[cases:hub] Bilingual Case Hub READY        -> {hub_html_path} ({hub_html_path.stat().st_size / 1024.0:.1f} KB)")

    if verify_browser:
        verify_case_pages_in_chrome(
            [
                SITE_CASES_ROOT / "index.html",
                SITE_CASES_ROOT / "en" / "index.html",
                SITE_CASES_ROOT / "zh" / "index.html",
            ]
        )

    return {
        "zh_count": len(compiled_by_lang["zh"]),
        "en_count": len(compiled_by_lang["en"]),
        "zh_total_cjk": sum(c["cjk_chars"] for c in compiled_by_lang["zh"]),
        "en_total_words": sum(c["en_words"] for c in compiled_by_lang["en"]),
    }


if __name__ == "__main__":
    build_all_case_studies(verify_browser=True)
