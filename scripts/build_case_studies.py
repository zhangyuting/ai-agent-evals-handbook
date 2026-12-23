#!/usr/bin/env python3
"""Compile Bilingual Case Studies (`case-studies/{zh,en}/01..10.md`) into Editorial Web Pages.

Outputs:
- `site/cases/zh/index.html` (Chinese Production Case Studies Reader)
- `site/cases/en/index.html` (English Production Case Studies Reader)
- `site/cases/index.html`    (Bilingual Case Studies Directory)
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
GOOGLE_FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700'
    "&family=JetBrains+Mono:wght@400;500;600"
    "&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;0,6..72,700;1,6..72,400"
    '&family=Noto+Serif+SC:wght@600;700&display=swap" rel="stylesheet">'
)

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_publication import (  # noqa: E402
    ALERT_LABELS,
    FAVICON_DATA_URI,
    convert_latex_safe,
    highlight_code,
)

CASE_SPECS: list[dict[str, Any]] = [
    {
        "num": "01",
        "slug": "01-text-to-sql-and-data-agent",
        "cat": "sql-coding",
        "cat_en": "Data & Code",
        "cat_zh": "数据与代码",
        "short_en": "Text-to-SQL & Data Analyst Agents",
        "short_zh": "Text-to-SQL 与数据分析 Agent",
        "method_en": "Result-Set Evaluation",
        "method_zh": "测试库结果集校验",
        "summary_en": "Catching join fan-out and missing business filters when generated SQL executes without syntax errors.",
        "summary_zh": "当 SQL 语法零报错也能跑出数字时，如何自动测出多表关联翻倍与漏筛退款等口径错误。",
    },
    {
        "num": "02",
        "slug": "02-refund-and-action-agent",
        "cat": "safety-actions",
        "cat_en": "Write Actions & Risk",
        "cat_zh": "写操作与风控",
        "short_en": "Customer Refund & Write-Action Agents",
        "short_zh": "客服售后与资金写操作 Agent",
        "method_en": "Backend Caps & Pass/Fail Checks",
        "method_zh": "后端锁上限 + 是/否检查",
        "summary_en": "Preventing social-engineered unauthorized payouts while keeping refusal and escalation empathetic.",
        "summary_zh": "把退款资格与金额上限收归普通后端代码强校验，同时用两道独立的“是/否”检查衡量沟通体验。",
    },
    {
        "num": "03",
        "slug": "03-enterprise-rag-attribution",
        "cat": "rag-research",
        "cat_en": "RAG & Long Docs",
        "cat_zh": "RAG 与长文档",
        "short_en": "Enterprise RAG Knowledge Assistants",
        "short_zh": "企业知识库 RAG 问答系统",
        "method_en": "Decoupled RAG Attribution",
        "method_zh": "检索与生成解耦定责",
        "summary_en": "Separating retrieval misses from model hallucinations so engineering teams fix the actual bottleneck.",
        "summary_zh": "回答半真半假时，如何快速分清究竟是检索没召回对的切片，还是模型没按文档回答。",
    },
    {
        "num": "04",
        "slug": "04-mcp-multistep-tool-agent",
        "cat": "tools-gui",
        "cat_en": "Tools & GUI",
        "cat_zh": "多步工具与 GUI",
        "short_en": "Multi-Step MCP & Tool-Calling Workflows",
        "short_zh": "多步 MCP 与多工具编排 Agent",
        "method_en": "Transition Failure Heatmap",
        "method_zh": "状态转移故障定位",
        "summary_en": "Reducing tool-space interference across 40+ endpoints and localizing mid-chain execution bottlenecks.",
        "summary_zh": "接入几十个工具后长链路成功率停滞时，如何收敛工具范围并精确定位最常出错的环节。",
    },
    {
        "num": "05",
        "slug": "05-coding-and-refactoring-agent",
        "cat": "sql-coding",
        "cat_en": "Data & Code",
        "cat_zh": "数据与代码",
        "short_en": "Coding & Multi-File Refactoring Agents",
        "short_zh": "Coding 与多文件代码重构 Agent",
        "method_en": "Held-Out Sandbox Tests",
        "method_zh": "只读隔离测试沙箱",
        "summary_en": "Stopping agents from passing CI by weakening unit tests, swallowing errors, or breaking architecture.",
        "summary_zh": "防止智能体通过修改测试断言“作弊过关”，并守住跨文件重构的架构边界与代码质量。",
    },
    {
        "num": "06",
        "slug": "06-deep-research-long-doc-agent",
        "cat": "rag-research",
        "cat_en": "RAG & Long Docs",
        "cat_zh": "RAG 与长文档",
        "short_en": "Deep Research & Long-Document Synthesis",
        "short_zh": "长文档分析与 Deep Research Agent",
        "method_en": "Claim-Level Citation Audit",
        "method_zh": "逐条事实与引文核验",
        "summary_en": "Auditing citation support and middle-of-document omissions across 3,000-word synthesized reports.",
        "summary_zh": "面对动辄数千字的长报告与十几处引文，如何自动核查引文真伪与中段关键例外条款漏检。",
    },
    {
        "num": "07",
        "slug": "07-multiturn-and-memory-agent",
        "cat": "multiturn-multiagent",
        "cat_en": "Multi-Turn & Multi-Agent",
        "cat_zh": "多轮与多智能体",
        "short_en": "Multi-Turn Copilots & Long-Term Memory",
        "short_zh": "多轮对话与跨会话记忆助手",
        "method_en": "Turn-Decay & Memory Lifecycle",
        "method_zh": "多轮衰减与记忆生命周期",
        "summary_en": "Diagnosing why agents drop early constraints by turn 8 and testing memory updates and expiration.",
        "summary_zh": "前两轮表现正常、聊到后面却忘掉开头约束或记串跨会话偏好时，如何定量测出多轮衰减。",
    },
    {
        "num": "08",
        "slug": "08-browser-and-gui-automation-agent",
        "cat": "tools-gui",
        "cat_en": "Tools & GUI",
        "cat_zh": "多步工具与 GUI",
        "short_en": "Browser & GUI Automation Agents",
        "short_zh": "浏览器与 GUI 自动化操作 Agent",
        "method_en": "World-State Postconditions",
        "method_zh": "后端最终状态校验",
        "summary_en": "Evaluating dynamic web workflows via backend end-state checks and guarding irreversible UI actions.",
        "summary_zh": "告别一改前端样式就碎的点击路径比对，改按操作后的真实状态验收并拦截高危误触与网页注入。",
    },
    {
        "num": "09",
        "slug": "09-multi-agent-orchestration",
        "cat": "multiturn-multiagent",
        "cat_en": "Multi-Turn & Multi-Agent",
        "cat_zh": "多轮与多智能体",
        "short_en": "Multi-Agent Orchestration Systems",
        "short_zh": "多智能体协同系统（Planner-Worker）",
        "method_en": "Single-Agent Baseline & Handoffs",
        "method_zh": "单智能体基线与移交契约",
        "summary_en": "Proving multi-agent ROI against a strong single-agent baseline and preventing handoff constraint loss.",
        "summary_zh": "拆成多个子 Agent 后 Token 翻了几倍效果却没提升，如何用单智能体基线与结构化交接定位内耗。",
    },
    {
        "num": "10",
        "slug": "10-cost-latency-model-cascade",
        "cat": "cost-cascade",
        "cat_en": "Cost & Latency",
        "cat_zh": "推理降本",
        "short_en": "Reducing Agent Inference Cost & Latency",
        "short_zh": "高并发线上 Agent 推理降本与提速",
        "method_en": "Prompt Caching & Model Cascade",
        "method_zh": "前缀缓存与校准模型级联",
        "summary_en": "Cutting inference spend by 60%+ via KV prefix caching and calibrated routing without hurting accuracy.",
        "summary_zh": "如何利用静态前缀缓存与离线校准的大小模型级联把推理成本砍半，并严谨证明线上质量不掉点。",
    },
]

CATEGORY_FILTERS: list[dict[str, str]] = [
    {"id": "all", "en": "All (10)", "zh": "全部 (10)"},
    {"id": "sql-coding", "en": "Data & Code", "zh": "数据与代码"},
    {"id": "safety-actions", "en": "Write Actions", "zh": "写操作与风控"},
    {"id": "rag-research", "en": "RAG & Long Docs", "zh": "RAG 与长文档"},
    {"id": "tools-gui", "en": "Tools & GUI", "zh": "多步工具与 GUI"},
    {"id": "multiturn-multiagent", "en": "Multi-Turn & Multi-Agent", "zh": "多轮与多智能体"},
    {"id": "cost-cascade", "en": "Cost & Latency", "zh": "推理降本"},
]

CASE_EXTRA_CSS = """
/* ── Editorial Case Studies Directory & Seamless Canvas Stream ─────────── */

/* 1. Minimal Inline Filter Strip (Zero Outer Box, Zero Colored Border Stripes) */
.cases-directory-section {
  margin-block-end: 4.25rem;
}

.cases-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem 1.25rem;
  padding-block-end: 0.85rem;
  border-block-end: 1px solid var(--border-strong);
}

.cases-tabs {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.2rem;
}

.case-filter-pill {
  font-family: var(--font-sans);
  font-size: 0.82rem;
  font-weight: 500;
  color: var(--muted);
  background: transparent;
  border: none;
  border-radius: 5px;
  padding: 0.34rem 0.65rem;
  cursor: pointer;
  transition: color 120ms ease, background-color 120ms ease;
}

.case-filter-pill:hover {
  color: var(--ink);
  background-color: var(--bg-subtle);
}

.case-filter-pill[aria-pressed="true"] {
  color: var(--ink);
  font-weight: 600;
  background-color: var(--bg-subtle);
}

.cases-search-wrap {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex: 0 1 15.5rem;
  min-inline-size: 12rem;
}

.cases-search-input {
  inline-size: 100%;
  font-family: var(--font-sans);
  font-size: 0.83rem;
  color: var(--ink);
  background-color: transparent;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 0.36rem 0.7rem;
  min-inline-size: 0;
  transition: border-color 140ms ease, background-color 140ms ease;
}

.cases-search-input::placeholder {
  color: var(--muted);
}

.cases-search-input:focus {
  outline: none;
  border-color: var(--ink);
  background-color: var(--bg-elevated);
}

/* 2. Editorial Numbered Directory Rows (Replaces Cluttered Left-Striped Cards) */
.cases-index-list {
  display: flex;
  flex-direction: column;
}

.case-index-row {
  display: grid;
  grid-template-columns: 2.25rem minmax(0, 1fr) auto;
  align-items: baseline;
  gap: 0.75rem 1rem;
  padding: 1.05rem 0.25rem;
  border-block-end: 1px solid var(--border);
  text-decoration: none;
  color: inherit;
  transition: background-color 120ms ease;
}

.case-index-row:hover {
  background-color: color-mix(in srgb, var(--bg-subtle) 55%, transparent);
}

.case-index-num {
  font-family: var(--font-mono);
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.case-index-main {
  min-inline-size: 0;
}

.case-index-title {
  font-size: 0.98rem;
  font-weight: 600;
  line-height: 1.45;
  color: var(--ink);
  margin: 0 0 0.22rem 0;
  transition: color 120ms ease;
}

.case-index-row:hover .case-index-title {
  color: var(--accent);
}

.case-index-desc {
  font-size: 0.85rem;
  line-height: 1.62;
  color: var(--muted);
  margin: 0;
}

.case-index-meta {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--muted);
  white-space: nowrap;
  text-align: end;
}

@media (max-width: 640px) {
  .case-index-row {
    grid-template-columns: 2rem minmax(0, 1fr);
  }
  .case-index-meta {
    grid-column: 2;
    text-align: start;
    margin-block-start: 0.15rem;
  }
  .cases-search-wrap {
    flex: 1 1 100%;
  }
}

.cases-match-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-block-start: 0.65rem;
  font-size: 0.78rem;
  color: var(--muted);
}

/* 3. Seamless Editorial Article Stream (No Floating White Card Boxes) */
article.case-playbook-article {
  margin-block-end: 4.75rem;
  padding-block-start: 0.5rem;
}

article.case-playbook-article + article.case-playbook-article {
  border-block-start: 1px solid var(--border);
  padding-block-start: 3.85rem;
}

.case-eyebrow-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  margin-block-end: 0.55rem;
}

.case-eyebrow-tag {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}

.case-lang-switch-inline {
  font-size: 0.8rem;
  color: var(--muted);
  text-decoration: none;
}

.case-lang-switch-inline:hover {
  color: var(--ink);
  text-decoration: underline;
}

.case-article-footer {
  margin-block-start: 2.25rem;
  padding-block-start: 0.9rem;
  font-size: 0.82rem;
}

.case-article-footer a {
  color: var(--muted);
  text-decoration: none;
}

.case-article-footer a:hover {
  color: var(--ink);
  text-decoration: underline;
}

.case-empty-state {
  display: none;
  text-align: center;
  padding: 2.5rem 1.25rem;
  color: var(--muted);
  font-size: 0.9rem;
  border-block-end: 1px solid var(--border);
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

    m_sim = re.match(
        r"^https://zhangyuting\.github\.io/ai-agent-evals-handbook/(en|zh)/?(#[A-Za-z0-9_-]+)?$",
        h,
    )
    if m_sim:
        t_lang = m_sim.group(1)
        frag = m_sim.group(2) or ""
        return f"../../{t_lang}/index.html{frag}"

    m_ch = re.match(r"^(?:\.\./)+docs/(en|zh)/([A-Za-z0-9_-]+)\.md(?:#.*)?$", h)
    if m_ch:
        t_lang, fname = m_ch.group(1), m_ch.group(2)
        if fname == "preface":
            return f"../../{t_lang}/index.html#preface-top"
        m_num = re.match(r"^(ch\d{2})\b", fname)
        if m_num:
            return f"../../{t_lang}/index.html#{m_num.group(1)}-top"
        return f"../../{t_lang}/index.html"

    m_ex = re.match(r"^(?:\.\./)+examples/([A-Za-z0-9_.-]+)$", h)
    if m_ex:
        return f"{GITHUB_BLOB_BASE}/examples/{m_ex.group(1)}"

    m_sib = re.match(r"^(?:\./)?(\d{2})-[A-Za-z0-9_-]+\.md$", h)
    if m_sib:
        return f"#case-{m_sib.group(1)}"

    m_other = re.match(r"^\.\./(en|zh)/(\d{2})-[A-Za-z0-9_-]+\.md$", h)
    if m_other:
        return f"../{m_other.group(1)}/index.html#case-{m_other.group(2)}"

    if h == "README.md":
        return "#cases-matrix"
    if h in ("../en/README.md", "../zh/README.md"):
        other = "en" if "en" in h else "zh"
        return f"../{other}/index.html"

    return h


def compile_single_case(md_text: str, spec: dict[str, Any], lang: str) -> dict[str, Any]:
    """Compile one Case Study Markdown file into clean editorial HTML."""
    case_id = f"case-{spec['num']}"
    is_en = lang == "en"
    copy_lbl = "Copy" if is_en else "复制"
    copy_aria = "Copy code" if is_en else "复制代码"
    other_lang = "zh" if is_en else "en"
    other_lbl = "中文版 →" if is_en else "English →"
    back_lbl = "↑ Back to Case Directory" if is_en else "↑ 返回案例目录"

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
    colon = ": " if is_en else "："

    # Remove back-to-README navigation line and horizontal dividers
    for p_el in list(soup.find_all("p"))[:3]:
        ptxt = p_el.get_text(" ", strip=True)
        if ("README.md" in str(p_el)) and (
            "返回" in ptxt or "Back to Case" in ptxt or "English Version" in ptxt or "Chinese Edition" in ptxt
        ):
            p_el.decompose()
            break
    for hr_el in list(soup.find_all("hr")):
        hr_el.decompose()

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

        bq_text = bq.get_text(" ", strip=True)
        if any(
            k in bq_text
            for k in ("核心破局思路", "先抓核心思路", "核心思路", "Core Approach", "The Core Idea", "30 秒", "30-Second")
        ):
            bq["class"] = list(bq.get("class") or []) + ["callout-roadmap"]
            parts = re.split(r"[：:]\s*", bq_text, maxsplit=1)
            core_thesis = parts[1].strip() if len(parts) > 1 else bq_text
        elif any(
            k in bq_text
            for k in ("架构师方法论小结", "方法论小结", "架构师小结", "Methodology Takeaway", "Architect's Takeaway", "点睛", "Clincher")
        ):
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

    full_title = spec["short_en"] if is_en else spec["short_zh"]
    clean_title = full_title
    h1_tag = soup.find("h1")
    if h1_tag:
        full_title = h1_tag.get_text(" ", strip=True)
        m_split = re.match(r"^(?:案例\s*\d+\s*[｜|：:]|Case\s*\d+\s*[|｜：:])\s*(.+)$", full_title, flags=re.I)
        clean_title = m_split.group(1).strip() if m_split else full_title
        h1_tag["class"] = ["chapter-heading"]
        h1_tag["id"] = f"{case_id}-heading"
        h1_tag["tabindex"] = "-1"
        h1_tag.clear()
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

    cat_label = spec["cat_en"] if is_en else spec["cat_zh"]
    method_label = spec["method_en"] if is_en else spec["method_zh"]
    summary_line = spec["summary_en"] if is_en else spec["summary_zh"]
    eyebrow_prefix = f"CASE {spec['num']} · {cat_label}" if is_en else f"案例 {spec['num']} · {cat_label}"

    eyebrow_html = (
        f'<div class="case-eyebrow-row">'
        f'<span class="case-eyebrow-tag">{html.escape(eyebrow_prefix)}</span>'
        f'<a class="case-lang-switch-inline" href="../{other_lang}/index.html#{case_id}">{html.escape(other_lbl)}</a>'
        f"</div>"
    )
    footer_html = (
        f'<div class="case-article-footer">'
        f'<a href="#cases-matrix">{html.escape(back_lbl)}</a>'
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
        "method_label": method_label,
        "summary_line": summary_line,
        "short_title": spec["short_en"] if is_en else spec["short_zh"],
        "clean_title": clean_title,
        "full_title": full_title,
        "core_thesis": core_thesis or summary_line,
        "clincher_text": clincher_text or core_thesis or summary_line,
        "sections": sections,
        "web_html": f"{eyebrow_html}\n{soup}\n{footer_html}",
        "cjk_chars": cjk_chars,
        "en_words": en_words,
    }


def _build_cases_toc_html(cases: list[dict[str, Any]], lang: str) -> str:
    is_en = lang == "en"
    aria = "Case Studies Navigation" if is_en else "实战案例目录导航"
    lbl_top = "All 10 Scenarios" if is_en else "十个场景总览"
    lbl_cases = "Case Studies" if is_en else "实战案例目录"
    lbl_sims = "Interactive Simulators" if is_en else "配套在线实验台"

    blocks = [
        f'<nav class="toc-nav" aria-label="{aria}">',
        '<div class="toc-part-group">',
        f'<div class="toc-part-label">{lbl_cases}</div>',
        f'<ul class="toc-sec-list" style="margin-bottom:0.75rem;"><li><a href="#cases-matrix">{lbl_top}</a></li></ul>',
    ]
    for idx, c in enumerate(cases):
        open_attr = " open" if idx == 0 else ""
        sec_lis = [f'<li><a href="#{c["case_id"]}">{"Introduction" if is_en else "场景背景"}</a></li>']
        for s in c["sections"]:
            sec_lis.append(f'<li><a href="#{html.escape(s["id"])}">{html.escape(s["title"])}</a></li>')
        blocks.append(
            f'<details class="toc-chapter-details" data-toc-cat="{c["cat"]}" data-toc-case="{c["case_id"]}"{open_attr}>'
            f'<summary><span><span class="toc-ch-prefix">{c["num"]}</span>{html.escape(c["short_title"])}</span></summary>'
            f'<ul class="toc-sec-list">{"".join(sec_lis)}</ul>'
            f"</details>"
        )
    blocks.append("</div>")

    if is_en:
        sim_links = [
            ('<li><a href="../../en/index.html#lab-widget-1">Ch 5 · Rogan-Gladen CI Gate</a></li>'),
            ('<li><a href="../../en/index.html#lab-widget-2">Ch 8 · Tool Transition Heatmap</a></li>'),
            ('<li><a href="../../en/index.html#lab-widget-3">Ch 12 · Model Cascade Calibrator</a></li>'),
        ]
    else:
        sim_links = [
            ('<li><a href="../../zh/index.html#lab-widget-1">第 5 章 · 置信下界门禁模拟器</a></li>'),
            ('<li><a href="../../zh/index.html#lab-widget-2">第 8 章 · 工具转移故障热力图</a></li>'),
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
    hide_toc = "Hide sidebar" if is_en else "收起侧栏"
    show_toc = "Show sidebar" if is_en else "展开侧栏"
    to_dark = "Switch to dark theme" if is_en else "切换为深色模式"
    to_light = "Switch to light theme" if is_en else "切换为浅色模式"
    showing_all = "10 case studies" if is_en else "共 10 篇实战案例"
    showing_fmt = "Showing {n} of 10 case studies" if is_en else "已筛选出 {n} / 10 篇实战案例"

    return f"""
(function () {{
  "use strict";
  const metaScheme = document.querySelector('meta[name="color-scheme"]');
  const themeBtn = document.getElementById("theme-toggle-btn");
  const systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  function effectiveTheme() {{
    const dt = document.documentElement.dataset.theme;
    if (dt === "dark" || dt === "light") return dt;
    const cur = metaScheme ? metaScheme.content : "light dark";
    if (cur === "dark" || cur === "light") return cur;
    return systemDark.matches ? "dark" : "light";
  }}

  function applyTheme(val) {{
    if (val === "dark" || val === "light") {{
      if (metaScheme) metaScheme.content = val;
      document.documentElement.dataset.theme = val;
    }} else {{
      if (metaScheme) metaScheme.content = "light dark";
      delete document.documentElement.dataset.theme;
    }}
  }}

  function syncThemeAria() {{
    if (!themeBtn) return;
    const lbl = effectiveTheme() === "dark" ? {json.dumps(to_light)} : {json.dumps(to_dark)};
    themeBtn.setAttribute("aria-label", lbl);
    themeBtn.setAttribute("title", lbl);
  }}

  if (themeBtn) {{
    themeBtn.addEventListener("click", function () {{
      const next = effectiveTheme() === "dark" ? "light" : "dark";
      const sys = systemDark.matches ? "dark" : "light";
      if (next === sys) {{
        try {{ localStorage.removeItem("color-scheme"); }} catch (_) {{}}
        applyTheme(null);
      }} else {{
        try {{ localStorage.setItem("color-scheme", next); }} catch (_) {{}}
        applyTheme(next);
      }}
      syncThemeAria();
    }});
    systemDark.addEventListener("change", syncThemeAria);
    window.addEventListener("storage", function (ev) {{
      if (ev.key === "color-scheme") {{
        applyTheme(ev.newValue);
        syncThemeAria();
      }}
    }});
    syncThemeAria();
  }}

  // Desktop TOC icon toggle
  const tocToggle = document.getElementById("desktop-toc-toggle");
  if (tocToggle) {{
    tocToggle.addEventListener("click", function () {{
      const collapsed = document.body.classList.toggle("toc-collapsed");
      tocToggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
      const lbl = collapsed ? {json.dumps(show_toc)} : {json.dumps(hide_toc)};
      tocToggle.setAttribute("aria-label", lbl);
      tocToggle.setAttribute("title", lbl);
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

  // Minimal category filter tabs + keyword search
  let activeCat = "all";
  const searchInput = document.getElementById("cases-search-input");
  const statusEl = document.getElementById("cases-match-status");
  const emptyEl = document.getElementById("cases-empty-state");
  const pills = Array.from(document.querySelectorAll(".case-filter-pill"));
  const indexRows = Array.from(document.querySelectorAll(".case-index-row"));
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

    indexRows.forEach(function (row) {{
      const targetId = (row.getAttribute("href") || "").replace("#", "");
      row.classList.toggle("case-hidden", !visibleIds.has(targetId));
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
        "AI Agent Evaluation Case Studies — 10 Production Scenarios & Practical Blueprints"
        if is_en
        else "AI Agent 评估实战案例集 —— 十个真实业务场景的落地指南"
    )
    meta_desc = (
        "10 self-contained production AI agent evaluation case studies by Yuting: Text-to-SQL, Refund Write-Actions, Enterprise RAG, Multi-Step MCP Tools, Coding Agents, Deep Research, Multi-Turn Memory, Browser GUI, Multi-Agent Systems, and Cost Cascades."
        if is_en
        else "面向 AI Agent 开发者与架构师的十个真实业务场景评估指南（Yuting）：涵盖 Text-to-SQL、客服售后写操作、企业知识库 RAG、多步 MCP 工具、Coding 重构、长文档分析、多轮记忆、浏览器 GUI、多智能体协同与推理降本。"
    )
    keywords = (
        "AI Agent Evaluation Case Studies, LLM Evaluation Examples, Text-to-SQL Evaluation, RAG Evaluation, MCP Tool Calling Eval, Coding Agent Evaluation, Multi-Agent Evaluation, Model Cascade"
        if is_en
        else "AI Agent 评估案例, 大模型评估实战, Text-to-SQL 评估, RAG 评估, MCP 工具调用评估, Coding Agent 评估, 多智能体评估, 模型级联降本"
    )

    faq_entities = []
    item_list_elements = []
    for idx, c in enumerate(cases, start=1):
        faq_entities.append(
            {
                "@type": "Question",
                "name": f"{c['short_title']}: {c['summary_line']}",
                "acceptedAnswer": {"@type": "Answer", "text": f"{c['core_thesis']} {c['clincher_text']}".strip()},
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

    pill_btns = []
    for idx_f, f_spec in enumerate(CATEGORY_FILTERS):
        pressed = "true" if idx_f == 0 else "false"
        lbl = f_spec["en"] if is_en else f_spec["zh"]
        pill_btns.append(
            f'<button type="button" class="case-filter-pill" data-filter-cat="{f_spec["id"]}" aria-pressed="{pressed}">'
            f"{html.escape(lbl)}</button>"
        )

    index_rows = []
    article_blocks = []
    for c in cases:
        index_rows.append(
            f'<a class="case-index-row" href="#{c["case_id"]}" data-card-cat="{c["cat"]}">'
            f'<span class="case-index-num">{c["num"]}</span>'
            f'<div class="case-index-main">'
            f'<div class="case-index-title">{html.escape(c["short_title"])}</div>'
            f'<p class="case-index-desc">{html.escape(c["summary_line"])}</p>'
            f"</div>"
            f'<span class="case-index-meta">{html.escape(c["method_label"])} →</span>'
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
    nav_lang_lbl = "中文" if is_en else "EN"
    brand_title = "AI Agent Evaluation Engineering" if is_en else "AI Agent 评估工程"
    nav_book_lbl = "Monograph" if is_en else "专著正文"
    nav_cases_lbl = "Case Studies" if is_en else "实战案例"
    hide_toc_lbl = "Toggle sidebar" if is_en else "切换目录侧栏"

    hero_kicker_html = (
        "PRODUCTION CASE STUDIES · PRACTICAL EVALUATION ARCHITECTURE"
        if is_en
        else 'PRODUCTION CASE STUDIES · <span style="display:inline-block">真实业务场景评估指南</span>'
    )
    hero_h1 = (
        "AI Agent Evaluation Case Studies"
        if is_en
        else "AI Agent 评估实战案例集"
    )
    hero_h1_html = (
        html.escape(hero_h1)
        if is_en
        else 'AI Agent <span style="display:inline-block">评估实战案例集</span>'
    )
    hero_sub = (
        "Ten self-contained production tutorials requiring zero prior reading of the 12-chapter book. Each case unpacks a real failure from first principles, explains every concept in plain language, and walks through the analytical reasoning and Python implementation step by step."
        if is_en
        else "十篇完全独立、无需先读完整本专著的实战案例。每篇从真实业务故障切入，不甩晦涩黑话，把问题成因、拆解思路与评估方法一步步讲透——读完任意一篇，就能直接带走一套处理同类场景的方法论与可运行 Python 代码。"
    )
    hero_meta = (
        "By <strong>Yuting</strong> · v1.0 (December 2026) · Companion to the 12-Chapter Monograph (<em>AI Agent Evaluation Engineering</em>)"
        if is_en
        else "作者：<strong>Yuting</strong> · v1.0（2026 年 12 月） · 《AI Agent 评估工程》十二章专著配套案例集"
    )
    search_ph = "Search scenarios or methods..." if is_en else "搜索场景或评估方法..."
    status_init = "10 case studies" if is_en else "共 10 篇实战案例"
    empty_msg = (
        "No matching case studies found. Select 'All (10)' or clear the search input."
        if is_en
        else "没有找到匹配的案例，请点击“全部 (10)”或清空搜索框。"
    )

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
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
  {GOOGLE_FONTS_LINK}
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
      <button type="button" class="icon-btn" id="mobile-toc-open" aria-label="Open case directory" aria-expanded="false" aria-controls="mobile-toc-drawer">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
      </button>
      <button type="button" class="icon-btn" id="desktop-toc-toggle" aria-expanded="true" aria-label="{html.escape(hide_toc_lbl)}" title="{html.escape(hide_toc_lbl)}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/></svg>
      </button>
      <a class="topbar-brand" href="{hub_href}">
        <span class="topbar-title">{html.escape(brand_title)}</span>
      </a>
    </div>
    <nav class="topbar-actions" aria-label="Primary">
      <a class="topbar-nav-link" href="{book_href}">{html.escape(nav_book_lbl)}</a>
      <a class="topbar-nav-link" href="#top-masthead" aria-current="page">{html.escape(nav_cases_lbl)}</a>
      <span class="topbar-sep" aria-hidden="true"></span>
      <a class="topbar-nav-link topbar-hide-mobile" href="{pdf_href}" target="_blank" rel="noopener">PDF</a>
      <a class="topbar-nav-link" href="{switch_href}">{html.escape(nav_lang_lbl)}</a>
      <button type="button" class="icon-btn" id="theme-toggle-btn" aria-label="Toggle color theme" title="Toggle color theme">
        <svg class="theme-icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="theme-icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
      </button>
    </nav>
  </header>

  <dialog class="Drawer" id="mobile-toc-drawer" aria-label="Case Studies Drawer">
    <div class="Drawer-sheet">
      <div class="Drawer-top">
        <strong>{html.escape(hero_h1)}</strong>
        <button type="button" class="icon-btn" id="mobile-toc-close" aria-label="Close" autofocus>✕</button>
      </div>
      {toc_html}
    </div>
  </dialog>

  <div class="book-layout">
    <aside class="toc-sidebar" aria-label="Case Studies Navigation">
      {toc_html}
    </aside>

    <main class="monograph-main" id="top-masthead">
      <div class="monograph-container">
        <header class="book-hero">
          <div class="book-hero-kicker">{hero_kicker_html}</div>
          <h1 class="book-hero-title">{hero_h1_html}</h1>
          <p class="book-hero-subtitle">{html.escape(hero_sub)}</p>
          <div class="book-hero-meta">{hero_meta}</div>
        </header>

        <section id="cases-matrix" class="cases-directory-section" aria-label="Case Studies Directory">
          <div class="cases-toolbar">
            <div class="cases-tabs" role="group" aria-label="Filter by category">
              {''.join(pill_btns)}
            </div>
            <div class="cases-search-wrap">
              <input type="search" id="cases-search-input" class="cases-search-input" placeholder="{html.escape(search_ph)}" aria-label="{html.escape(search_ph)}">
            </div>
          </div>

          <div id="cases-empty-state" class="case-empty-state">{html.escape(empty_msg)}</div>

          <div class="cases-index-list">
            {''.join(index_rows)}
          </div>

          <div class="cases-match-bar">
            <span id="cases-match-status">{html.escape(status_init)}</span>
            <a href="{book_href}" style="color:var(--accent);text-decoration:none;">{"Read 12-Chapter Systematic Monograph →" if is_en else "系统学习 12 章完整评估专著 →"}</a>
          </div>
        </section>

        {''.join(article_blocks)}

        <footer class="book-footer">
          <div>
            <strong>{html.escape(hero_h1)}</strong> · Yuting · v1.0 (2026.12)<br>
            {"Want the complete mathematical derivations and interactive browser simulators? " if is_en else "需要深入理解底层统计推导与三组实时交互实验台？"}
            <a href="{book_href}">{"Open the 12-Chapter Monograph →" if is_en else "进入 12 章完整在线专著 →"}</a>
          </div>
          <div>10 Case Studies · MIT License</div>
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
    """Assemble clean bilingual Case Studies directory `site/cases/index.html`."""
    rows_html = []
    for en_c, zh_c in zip(en_cases, zh_cases):
        rows_html.append(
            f'<div class="case-index-row">'
            f'<span class="case-index-num">{en_c["num"]}</span>'
            f'<div class="case-index-main">'
            f'<div class="case-index-title"><a href="en/index.html#{en_c["case_id"]}" style="color:inherit;text-decoration:none;">{html.escape(en_c["short_title"])}</a> · '
            f'<span lang="zh-CN"><a href="zh/index.html#{zh_c["case_id"]}" style="color:inherit;text-decoration:none;">{html.escape(zh_c["short_title"])}</a></span></div>'
            f'<p class="case-index-desc">{html.escape(en_c["summary_line"])}<br><span lang="zh-CN">{html.escape(zh_c["summary_line"])}</span></p>'
            f"</div>"
            f'<span class="case-index-meta"><a href="en/index.html#{en_c["case_id"]}" style="color:var(--accent);text-decoration:none;margin-right:0.6rem;">EN →</a>'
            f'<a href="zh/index.html#{zh_c["case_id"]}" style="color:var(--accent);text-decoration:none;">中文 →</a></span>'
            f"</div>"
        )

    hub_jsonld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "AI Agent Evaluation Case Studies · AI Agent 评估实战案例集",
            "author": {"@type": "Person", "name": "Yuting"},
            "inLanguage": ["en", "zh-CN"],
            "datePublished": "2026-12-23",
            "description": "10 bilingual production AI agent evaluation case studies.",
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
  <title>AI Agent Evaluation Case Studies · AI Agent 评估实战案例集</title>
  <meta name="description" content="10 bilingual production AI agent evaluation case studies by Yuting: Text-to-SQL, Refund Write-Actions, RAG, MCP Tools, Coding, Deep Research, Multi-Turn Memory, Browser GUI, Multi-Agent, and Cost Cascades.">
  <meta name="author" content="Yuting">
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
  <link rel="alternate" hreflang="en" href="en/index.html">
  <link rel="alternate" hreflang="zh-Hans" href="zh/index.html">
  <link rel="alternate" hreflang="x-default" href="index.html">
  <meta property="og:type" content="website">
  <meta property="og:title" content="AI Agent Evaluation Case Studies · AI Agent 评估实战案例集">
  <meta property="og:description" content="10 practical production AI agent evaluation case studies (English & 简体中文).">
  <meta property="og:image" content="../assets/social-preview.png">
  <meta name="twitter:card" content="summary_large_image">
  {GOOGLE_FONTS_LINK}
  <link rel="icon" type="image/svg+xml" href="{FAVICON_DATA_URI}">
  <script type="application/ld+json">{hub_jsonld}</script>
  <style>
{web_css}
{CASE_EXTRA_CSS}
    .hub-wrap {{ max-inline-size: 52rem; margin: 0 auto; padding: 3.5rem clamp(1.5rem, 5vw, 3rem) 6rem; }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-left">
      <a class="topbar-brand" href="../index.html">
        <span class="topbar-title">AI Agent Evaluation Engineering</span>
      </a>
    </div>
    <nav class="topbar-actions" aria-label="Primary">
      <a class="topbar-nav-link" href="../index.html">Monograph Hub</a>
      <a class="topbar-nav-link" href="en/index.html">English Cases</a>
      <a class="topbar-nav-link" href="zh/index.html">中文实战案例</a>
      <button type="button" class="icon-btn" id="theme-toggle-btn" aria-label="Toggle color theme" title="Toggle color theme">
        <svg class="theme-icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        <svg class="theme-icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
      </button>
    </nav>
  </header>

  <main class="hub-wrap">
    <header class="book-hero">
      <div class="book-hero-kicker">BILINGUAL PRODUCTION CASE STUDIES · 10 SCENARIOS</div>
      <h1 class="book-hero-title">AI Agent Evaluation Case Studies</h1>
      <p class="book-hero-subtitle">
        Practical evaluation architectures across ten real-world agent workflows.<br>
        <span lang="zh-CN">十个真实业务场景的 AI Agent 评估落地指南（提供英文版与简体中文版）。</span>
      </p>
      <div class="book-hero-actions">
        <a class="btn-chrome btn-chrome-primary" href="zh/index.html">阅读中文实战案例集 →</a>
        <a class="btn-chrome" href="en/index.html">Read English Case Studies →</a>
      </div>
      <div class="book-hero-meta">By <strong>Yuting</strong> · v1.0 · December 2026</div>
    </header>

    <div class="cases-index-list" style="border-block-start: 1px solid var(--border-strong);">
      {''.join(rows_html)}
    </div>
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


def verify_case_pages_in_chrome(paths: list[Path]) -> None:
    """Verify compiled case study HTML pages in headless Google Chrome (0 JS/page errors, dark mode toggle, & filter)."""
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

            # Verify dark mode toggle physically flips background color
            if page.locator("#theme-toggle-btn").count() > 0:
                bg_before = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                page.locator("#theme-toggle-btn").click()
                page.wait_for_timeout(60)
                bg_after = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
                if bg_before == bg_after:
                    raise RuntimeError(f"Dark mode toggle did not flip background in {html_path}: stayed {bg_before}")
                page.locator("#theme-toggle-btn").click()
                page.wait_for_timeout(60)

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
    """Compile all 10 bilingual Markdown case studies into `site/cases/{index,en/index,zh/index}.html`."""
    web_css = (SCRIPT_DIR / "styles.css").read_text(encoding="utf-8")
    compiled_by_lang: dict[str, list[dict[str, Any]]] = {"zh": [], "en": []}

    for lang in ("zh", "en"):
        lang_dir = CASES_ROOT / lang
        for spec in CASE_SPECS:
            md_path = lang_dir / f"{spec['slug']}.md"
            if not md_path.is_file():
                raise FileNotFoundError(f"Missing Case Study Markdown file: {md_path}")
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
        print(f"[cases:{lang}] Editorial Case Studies READY -> {out_lang_html} ({out_lang_html.stat().st_size / 1024.0:.1f} KB)")

    hub_html_path = SITE_CASES_ROOT / "index.html"
    hub_html_path.parent.mkdir(parents=True, exist_ok=True)
    hub_html_path.write_text(
        assemble_cases_hub_html(web_css, compiled_by_lang["zh"], compiled_by_lang["en"]),
        encoding="utf-8",
    )
    print(f"[cases:hub] Bilingual Case Directory READY   -> {hub_html_path} ({hub_html_path.stat().st_size / 1024.0:.1f} KB)")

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
