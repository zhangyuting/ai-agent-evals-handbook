#!/usr/bin/env python3
"""Generate standalone, single-concept vector SVGs for both Chinese and English editions.

Outputs:
- docs/zh/assets/fig-*.svg (18 figures with natural, idiomatic Chinese labels)
- docs/en/assets/fig-*.svg (18 figures with crisp, idiomatic English labels, 0 CJK chars)

Design & Verification Invariants:
- viewBox="0 0 820 H" (240 <= H <= 520)
- Neutral greyscale (#FFFFFF, #F3F4F6, #DEDEDE, #333333 1.4px rx=6) + ElegantBook Cyan (#E0F2F2, #008B8B)
- Body-scale typography (>= 13.5px minimum), no outer card border, no embedded caption
- Pulls exact OpsPilot metrics directly from results/lab_outputs.json
- Headless Chromium Playwright getBBox() audit verifying 0 overflows, 0 overlaps, 0 line-text collisions
"""

from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from typing import Iterable

ROOT_DIR = Path(__file__).resolve().parent.parent
ZH_ASSETS_DIR = ROOT_DIR / "docs" / "zh" / "assets"
EN_ASSETS_DIR = ROOT_DIR / "docs" / "en" / "assets"
LAB_JSON_PATH = ROOT_DIR / "results" / "lab_outputs.json"

FONT_FAMILY_ZH = '"Noto Sans CJK SC", "PingFang SC", "Source Han Sans SC", sans-serif'
FONT_FAMILY_EN = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif'

C_WHITE = "#FFFFFF"
C_SOFT_GREY = "#F3F4F6"
C_HEADER_GREY = "#DEDEDE"
C_CYAN_LIGHT = "#E0F2F2"
C_CYAN = "#008B8B"
C_STROKE = "#333333"
C_MUTED_STROKE = "#8C959F"
C_DIVIDER = "#D0D7DE"
C_GRID = "#E5E7EB"
C_TEXT = "#24292F"
C_MUTED = "#57606A"
C_RED = "#B42318"
C_RED_BG = "#FEE4E2"

CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3000-\u303f\uff00-\uffef]")
BANNED_ZH_TERMS = (
    "量规",
    "实战暗桩",
    "舒朗公式",
    "口算小账",
    "防坍塌造题",
    "游标卡尺",
    "伪多轮病",
    "定尺",
    "双尺",
    "改字",
    "改流",
    "改权重",
    "慢循环",
)


class SvgCanvas:
    """Declarative SVG builder with parent-box tracking for headless Chromium getBBox() audits."""

    def __init__(self, height: int, title: str, desc: str, lang: str = "zh", width: int = 820) -> None:
        if not (240 <= height <= 520):
            raise ValueError(f"Height {height} outside [240, 520] range")
        self.width = width
        self.height = height
        self.title = title
        self.desc = desc
        self.lang = lang
        self.font_family = FONT_FAMILY_ZH if lang == "zh" else FONT_FAMILY_EN
        self.elements: list[str] = []
        self._id_counter = 0

    def next_id(self, prefix: str = "box") -> str:
        self._id_counter += 1
        return f"{prefix}_{self._id_counter}"

    def add(self, raw_xml: str) -> None:
        self.elements.append(raw_xml)

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str = C_WHITE,
        stroke: str = C_STROKE,
        stroke_width: float = 1.4,
        rx: float = 6,
        dash: str | None = None,
        box_id: str | None = None,
    ) -> str:
        bid = box_id or self.next_id("box")
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<rect id="{bid}" data-role="box" x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"{dash_attr} />'
        )
        return bid

    def text(
        self,
        x: float,
        y: float,
        content: str,
        size: float = 15.0,
        weight: str | int = "400",
        fill: str = C_TEXT,
        anchor: str = "middle",
        parent_id: str | None = None,
        rotate: float | None = None,
    ) -> None:
        if size < 13.5:
            raise ValueError(f"Font size {size}px violates >= 13.5px minimum: {content!r}")
        parent_attr = f' data-parent="{parent_id}"' if parent_id else ""
        transform_attr = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
        self.add(
            f'<text x="{x}" y="{y}" font-family=\'{self.font_family}\' font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"'
            f"{parent_attr}{transform_attr}>{escape(content)}</text>"
        )

    def titled_card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: Iterable[tuple[str, float, str, str | int] | str],
        header_fill: str = C_HEADER_GREY,
        body_fill: str = C_WHITE,
        stroke: str = C_STROKE,
        header_h: float = 38.0,
        title_size: float | None = None,
        title_color: str = C_TEXT,
        line_gap: float = 24.0,
        rx: float = 6.0,
    ) -> str:
        t_size = title_size if title_size is not None else (17.0 if self.lang == "zh" else 16.0)
        bid = self.box(x, y, w, h, fill=body_fill, stroke=stroke, rx=rx)
        hdr_id = self.next_id("hdr")
        d = (
            f"M {x} {y + header_h} "
            f"L {x} {y + rx} Q {x} {y} {x + rx} {y} "
            f"L {x + w - rx} {y} Q {x + w} {y} {x + w} {y + rx} "
            f"L {x + w} {y + header_h} Z"
        )
        self.add(
            f'<path id="{hdr_id}" data-role="box" d="{d}" '
            f'fill="{header_fill}" stroke="{stroke}" stroke-width="1.4" />'
        )
        self.text(
            x + w / 2,
            y + header_h / 2 + t_size * 0.35,
            title,
            size=t_size,
            weight="600",
            fill=title_color,
            anchor="middle",
            parent_id=bid,
        )
        norm_lines: list[tuple[str, float, str, str | int]] = []
        default_body = 15.0 if self.lang == "zh" else 14.2
        for item in lines:
            if isinstance(item, str):
                norm_lines.append((item, default_body, C_TEXT, "400"))
            else:
                norm_lines.append(item)

        if norm_lines:
            body_top = y + header_h
            body_h = h - header_h
            total_span = (len(norm_lines) - 1) * line_gap
            start_y = body_top + (body_h - total_span) / 2 + 5.0
            for idx, (txt, sz, col, wt) in enumerate(norm_lines):
                self.text(
                    x + w / 2,
                    start_y + idx * line_gap,
                    txt,
                    size=sz,
                    weight=wt,
                    fill=col,
                    anchor="middle",
                    parent_id=bid,
                )
        return bid

    def simple_card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        lines: Iterable[tuple[str, float, str, str | int] | str],
        fill: str = C_WHITE,
        stroke: str = C_STROKE,
        stroke_width: float = 1.4,
        rx: float = 6.0,
        dash: str | None = None,
        line_gap: float = 23.0,
        align: str = "middle",
        pad_x: float = 14.0,
    ) -> str:
        bid = self.box(x, y, w, h, fill=fill, stroke=stroke, stroke_width=stroke_width, rx=rx, dash=dash)
        norm_lines: list[tuple[str, float, str, str | int]] = []
        default_body = 15.0 if self.lang == "zh" else 14.2
        for item in lines:
            if isinstance(item, str):
                norm_lines.append((item, default_body, C_TEXT, "400"))
            else:
                norm_lines.append(item)
        if norm_lines:
            total_span = (len(norm_lines) - 1) * line_gap
            start_y = y + (h - total_span) / 2 + 5.5
            tx = x + w / 2 if align == "middle" else (x + pad_x if align == "start" else x + w - pad_x)
            for idx, (txt, sz, col, wt) in enumerate(norm_lines):
                self.text(
                    tx,
                    start_y + idx * line_gap,
                    txt,
                    size=sz,
                    weight=wt,
                    fill=col,
                    anchor=align,
                    parent_id=bid,
                )
        return bid

    def divider(self, x1: float, y1: float, x2: float, y2: float, stroke: str = C_DIVIDER, width: float = 1.0) -> None:
        self.add(
            f'<line data-role="divider" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="{stroke}" stroke-width="{width}" />'
        )

    def arrow(
        self,
        points: list[tuple[float, float]],
        stroke: str = C_STROKE,
        width: float = 1.5,
        dash: str | None = None,
        marker_end: bool = True,
        marker_start: bool = False,
        cyan: bool = False,
    ) -> None:
        pts_str = " ".join(f"{px},{py}" for px, py in points)
        m_name = "arrow-cyan" if cyan else "arrow"
        end_attr = f' marker-end="url(#{m_name})"' if marker_end else ""
        start_attr = f' marker-start="url(#{m_name})"' if marker_start else ""
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<polyline data-role="connector" points="{pts_str}" fill="none" '
            f'stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round" '
            f'stroke-linecap="round"{dash_attr}{start_attr}{end_attr} />'
        )

    def render(self) -> str:
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" role="img">',
            f"  <title>{escape(self.title)}</title>",
            f"  <desc>{escape(self.desc)}</desc>",
            "  <defs>",
            '    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            f'      <path d="M 0 1 L 10 5 L 0 9 z" fill="{C_STROKE}" />',
            "    </marker>",
            '    <marker id="arrow-cyan" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            f'      <path d="M 0 1 L 10 5 L 0 9 z" fill="{C_CYAN}" />',
            "    </marker>",
            "  </defs>",
            f'  <rect width="{self.width}" height="{self.height}" fill="{C_WHITE}" />',
        ]
        for el in self.elements:
            lines.append(f"  {el}")
        lines.append("</svg>\n")
        return "\n".join(lines)


def load_lab_outputs() -> dict:
    with open(LAB_JSON_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def tr(lang: str, zh: str, en: str) -> str:
    return zh if lang == "zh" else en


# ---------------------------------------------------------------------------
# 1. fig-00-01-book-roadmap.svg
# ---------------------------------------------------------------------------
def build_fig_00_01(lang: str) -> str:
    svg = SvgCanvas(
        520,
        tr(lang, "全书四部分与十二章结构导览", "Four-Part, Twelve-Chapter Book Roadmap"),
        tr(
            lang,
            "第一部分建立评估基础，第二至四部分依次展开分析、度量与生产持续改进闭环。",
            "Part I builds foundations; Parts II-IV progress through Analyze, Measure, and Production Improvement.",
        ),
        lang=lang,
    )

    def part_panel(
        x: float,
        y: float,
        w: float,
        h: float,
        part_title: str,
        chapters: list[tuple[str, str]],
        header_fill: str,
    ) -> str:
        bid = svg.box(x, y, w, h, fill=C_WHITE, stroke=C_STROKE)
        header_h = 34.0
        d = (
            f"M {x} {y + header_h} L {x} {y + 6} Q {x} {y} {x + 6} {y} "
            f"L {x + w - 6} {y} Q {x + w} {y} {x + w} {y + 6} L {x + w} {y + header_h} Z"
        )
        svg.add(f'<path data-role="box" d="{d}" fill="{header_fill}" stroke="{C_STROKE}" stroke-width="1.4" />')
        svg.text(x + w / 2, y + 23.0, part_title, size=16.5 if lang == "en" else 17.0, weight="600", parent_id=bid)

        row_h = (h - header_h) / len(chapters)
        ch_sz = 15.0 if lang == "zh" else 14.5
        q_sz = 13.8 if lang == "zh" else 13.5
        for idx, (ch_title, ch_q) in enumerate(chapters):
            ry = y + header_h + idx * row_h
            if idx > 0:
                svg.divider(x + 14, ry, x + w - 14, ry)
            svg.text(x + w / 2, ry + row_h / 2 - 6.0, ch_title, size=ch_sz, weight="600", parent_id=bid)
            svg.text(x + w / 2, ry + row_h / 2 + 16.5, ch_q, size=q_sz, fill=C_MUTED, parent_id=bid)
        return bid

    part_panel(
        18,
        8,
        372,
        172,
        tr(lang, "第一部分：评估基础", "Part I: Foundations"),
        [
            (
                tr(lang, "第 1 章  认识 AI Agent 与评估", "Ch 1. Introduction to AI Agents & Evals"),
                tr(lang, "三大鸿沟与评估闭环从何处切入？", "Where do the Three Gulfs and eval loop begin?"),
            ),
            (
                tr(lang, "第 2 章  LLM 组件与评估方式", "Ch 2. LLM Components & Eval Setups"),
                tr(lang, "五个基础组件怎样搭，单条与成对怎样评？", "How do the 5 core blocks & eval modes work?"),
            ),
        ],
        C_HEADER_GREY,
    )
    svg.arrow([(204, 180), (204, 208)])

    part_panel(
        18,
        210,
        372,
        172,
        tr(lang, "第二部分：分析阶段（Analyze）", "Part II: The Analyze Phase"),
        [
            (
                tr(lang, "第 3 章  系统化误差分析", "Ch 3. Systematic Error Analysis"),
                tr(lang, "冷启动怎样合成查询，轨迹到底错在哪？", "How to synthesize queries & open-code traces?"),
            ),
            (
                tr(lang, "第 4 章  团队协同评估与标注一致性", "Ch 4. Collaborative Evaluation & IAA"),
                tr(lang, "多人盲标分歧怎样用 Kappa 与拆分对齐？", "How to measure Kappa & split compound criteria?"),
            ),
        ],
        C_CYAN_LIGHT,
    )

    svg.arrow([(390, 296), (410, 296), (410, 130), (428, 130)])

    part_panel(
        430,
        8,
        372,
        244,
        tr(lang, "第三部分：度量阶段（Measure）", "Part III: The Measure Phase"),
        [
            (
                tr(lang, "第 5 章  自动化评估器与统计校准", "Ch 5. Automated Evaluators & Calibration"),
                tr(lang, "有误差的评委怎样算出真实通过率区间？", "How to debias judges with Rogan-Gladen CIs?"),
            ),
            (
                tr(lang, "第 6 章  评估多轮对话与跨会话记忆", "Ch 6. Multi-Turn Conversations & Memory"),
                tr(lang, "单轮还原怎样剥离长对话退化根因？", "How does single-turn reduction isolate drift?"),
            ),
            (
                tr(lang, "第 7 章  评估检索增强生成（RAG）", "Ch 7. Evaluating RAG Pipelines"),
                tr(lang, "检索召回与生成忠实度怎样分开评估？", "How to decouple retrieval recall & faithfulness?"),
            ),
            (
                tr(lang, "第 8 章  评估工具调用与复杂 Agent", "Ch 8. Tool Use & Complex Agents"),
                tr(lang, "四阶段工具调用与多步转移热点在哪？", "Where are the 4-stage & transition hotspots?"),
            ),
        ],
        C_CYAN_LIGHT,
    )
    svg.arrow([(616, 252), (616, 266)])

    part_panel(
        430,
        268,
        372,
        244,
        tr(lang, "第四部分：生产与持续改进（Improve）", "Part IV: Production & Improvement"),
        [
            (
                tr(lang, "第 9 章  持续集成、同步护栏与在线监控", "Ch 9. CI/CD, Guardrails & Monitoring"),
                tr(lang, "毫秒级护栏与异步抽样怎样防线上退化？", "How do sub-ms guardrails & sampling stop drift?"),
            ),
            (
                tr(lang, "第 10 章  人工审阅界面设计", "Ch 10. Human Review Interfaces"),
                tr(lang, "怎样把单条轨迹审阅耗时压缩到三十秒？", "How to cut single-trace review to 30 seconds?"),
            ),
            (
                tr(lang, "第 11 章  轨迹探索性数据分析", "Ch 11. Exploratory Data Analysis for Traces"),
                tr(lang, "几万条轨迹怎样聚类并确认故障假设？", "How to cluster traces & confirm hypotheses?"),
            ),
            (
                tr(lang, "第 12 章  系统化改进：精度与成本优化", "Ch 12. Improving Accuracy & Cost"),
                tr(lang, "提示词、流程拆解与模型级联按何次序出手？", "How to order prompt, workflow & cascade fixes?"),
            ),
        ],
        C_CYAN_LIGHT,
    )

    svg.simple_card(
        18,
        414,
        372,
        98,
        [
            (tr(lang, "持续评估闭环回流", "Continuous Evaluation Flywheel"), 15.8, C_CYAN, "600"),
            (
                tr(lang, "生产监控与轨迹聚类发现的新故障模式", "New failure modes surfaced in production"),
                14.0,
                C_TEXT,
                "400",
            ),
            (
                tr(lang, "回到分析阶段（第 3 章）扩充黄金基准集", "flow back to Ch 3 Error Analysis & Golden Set"),
                13.8,
                C_MUTED,
                "400",
            ),
        ],
        fill=C_SOFT_GREY,
        stroke=C_CYAN,
        dash="6,4",
        line_gap=24.0,
    )
    svg.arrow([(430, 463), (392, 463)], stroke=C_CYAN, cyan=True)
    svg.arrow([(204, 414), (204, 384)], stroke=C_CYAN, cyan=True)

    return svg.render()


# ---------------------------------------------------------------------------
# 2. fig-01-01-three-gulfs.svg
# ---------------------------------------------------------------------------
def build_fig_01_01(lang: str) -> str:
    svg = SvgCanvas(
        420,
        tr(lang, "LLM 应用开发的三大鸿沟", "The Three Gulfs of LLM Application Development"),
        tr(
            lang,
            "围绕开发者、真实数据与 LLM Agent 管线三个顶点，区分理解鸿沟、规范鸿沟与泛化鸿沟。",
            "Around Developer, Data, and LLM Agent Pipeline, diagnose Comprehension, Specification, and Generalization gulfs.",
        ),
        lang=lang,
    )

    svg.titled_card(
        266,
        18,
        288,
        84,
        tr(lang, "开发者（Developer）", "Developer"),
        [(tr(lang, "编写提示词 · 定义工具与评分准则", "Prompts · Tools · Eval criteria"), 14.5, C_TEXT, "400")],
        header_fill=C_HEADER_GREY,
    )
    svg.titled_card(
        20,
        316,
        240,
        86,
        tr(lang, "真实数据与轨迹（Data）", "Real Data & Traces"),
        [(tr(lang, "用户长尾输入 · 运行日志", "Long-tail inputs · Execution logs"), 14.2, C_TEXT, "400")],
        header_fill=C_HEADER_GREY,
    )
    svg.titled_card(
        560,
        316,
        240,
        86,
        tr(lang, "LLM Agent 管线", "LLM Agent Pipeline"),
        [(tr(lang, "提示词 · 检索 · 工具循环", "Prompts · Retrieval · Tool loop"), 14.2, C_TEXT, "400")],
        header_fill=C_HEADER_GREY,
    )

    svg.simple_card(
        28,
        158,
        268,
        86,
        [
            (tr(lang, "理解鸿沟（Comprehension）", "Gulf of Comprehension"), 16.0, C_CYAN, "600"),
            (tr(lang, "没读够真实输入与失败轨迹", "Too few real traces inspected;"), 14.2, C_TEXT, "400"),
            (tr(lang, "不清楚系统究竟错在哪里", "blind to input & failure distribution"), 13.8, C_MUTED, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=22.0,
    )
    svg.simple_card(
        524,
        158,
        268,
        86,
        [
            (tr(lang, "规范鸿沟（Specification）", "Gulf of Specification"), 16.0, C_CYAN, "600"),
            (tr(lang, "指令或工具契约留有歧义", "Prompt or tool contract is ambiguous;"), 14.2, C_TEXT, "400"),
            (tr(lang, "模型被迫猜测未写明的业务规则", "model forced to guess unwritten rules"), 13.8, C_MUTED, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=22.0,
    )
    svg.simple_card(
        278,
        316,
        264,
        86,
        [
            (tr(lang, "泛化鸿沟（Generalization）", "Gulf of Generalization"), 16.0, C_CYAN, "600"),
            (tr(lang, "业务规则已交代清楚", "Rules are clearly specified, yet"), 14.2, C_TEXT, "400"),
            (tr(lang, "面对复杂长尾输入仍执行失稳", "model falters on complex edge cases"), 13.8, C_MUTED, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=22.0,
    )

    svg.arrow([(266, 60), (140, 60), (140, 156)], marker_start=True, marker_end=True)
    svg.arrow([(140, 244), (140, 314)], marker_start=True, marker_end=True)

    svg.arrow([(554, 60), (680, 60), (680, 156)], marker_start=True, marker_end=True)
    svg.arrow([(680, 244), (680, 314)], marker_start=True, marker_end=True)

    svg.arrow([(260, 359), (276, 359)], marker_start=True, marker_end=True)
    svg.arrow([(542, 359), (558, 359)], marker_start=True, marker_end=True)

    svg.simple_card(
        310,
        180,
        200,
        52,
        [(tr(lang, "先分清鸿沟，再选修复手段", "Diagnose the gulf first"), 14.5, C_MUTED, "600")],
        fill=C_SOFT_GREY,
        stroke=C_MUTED_STROKE,
        dash="4,4",
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 3. fig-01-02-ami-lifecycle.svg
# ---------------------------------------------------------------------------
def build_fig_01_02(lang: str) -> str:
    svg = SvgCanvas(
        262,
        tr(lang, "Analyze-Measure-Improve 评估与改进闭环", "The Analyze-Measure-Improve Evaluation Lifecycle"),
        tr(
            lang,
            "从误差分析起步，建立可信度量，再针对瓶颈实施改进并持续回流生产新样本。",
            "Start with Error Analysis, build calibrated Evaluators, deploy targeted Improvements, and loop back.",
        ),
        lang=lang,
    )

    svg.titled_card(
        24,
        22,
        232,
        148,
        tr(lang, "1. 分析（Analyze）", "1. Analyze"),
        [
            (tr(lang, "抽样或合成初始轨迹", "Sample or synthesize traces"), 14.5, C_TEXT, "400"),
            (tr(lang, "开放式编码定位真实故障", "Open coding for root failures"), 14.5, C_TEXT, "400"),
            (tr(lang, "（对应第 3–4 章）", "(Chapters 3-4)"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
    )
    svg.arrow([(256, 96), (292, 96)])

    svg.titled_card(
        294,
        22,
        232,
        148,
        tr(lang, "2. 度量（Measure）", "2. Measure"),
        [
            (tr(lang, "代码检查与二元评委校验", "Code checks & binary judges"), 14.5, C_TEXT, "400"),
            (tr(lang, "统计纠偏估计真实成功率", "Calibrated success-rate CIs"), 14.5, C_TEXT, "400"),
            (tr(lang, "（对应第 5–8 章）", "(Chapters 5-8)"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
    )
    svg.arrow([(526, 96), (562, 96)])

    svg.titled_card(
        564,
        22,
        232,
        148,
        tr(lang, "3. 改进（Improve）", "3. Improve"),
        [
            (tr(lang, "优化提示词、检索与级联", "Prompts, RAG & cascades"), 14.5, C_TEXT, "400"),
            (tr(lang, "CI 回归、护栏与在线监控", "CI gates, guardrails & CD"), 14.5, C_TEXT, "400"),
            (tr(lang, "（对应第 9–12 章）", "(Chapters 9-12)"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
    )

    svg.arrow([(680, 170), (680, 232), (140, 232), (140, 172)], stroke=C_CYAN, cyan=True)
    svg.text(
        410,
        218,
        tr(
            lang,
            "线上分布漂移与新暴露的长尾故障，触发下一轮误差分析",
            "Production drift and new edge-case failures trigger the next Analyze cycle",
        ),
        size=14.5,
        fill=C_TEXT,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 4. fig-02-01-agent-components.svg
# ---------------------------------------------------------------------------
def build_fig_02_01(lang: str) -> str:
    svg = SvgCanvas(
        368,
        tr(lang, "从单次模型调用到多步 Agent 循环的组件演进", "Core Components of a Multi-Step LLM Agent Loop"),
        tr(
            lang,
            "宿主循环将系统指令、对话历史与检索文档组装为上下文送入模型，执行工具并将结果追加回历史。",
            "The host harness assembles instructions, history, and retrieved chunks, invokes tools, and feeds observations back.",
        ),
        lang=lang,
    )

    outer = svg.box(20, 18, 536, 278, fill=C_SOFT_GREY, stroke=C_STROKE, rx=8)
    svg.text(
        38,
        48,
        tr(lang, "Agent 运行循环（受最大步数上限保护）", "Agent Execution Loop (bounded by max-step limit)"),
        size=16.5 if lang == "en" else 17.0,
        weight="600",
        anchor="start",
        parent_id=outer,
    )

    ctx_id = svg.titled_card(
        38,
        66,
        232,
        210,
        tr(lang, "输入上下文组装", "Context Assembly"),
        [],
        header_fill=C_HEADER_GREY,
    )
    items = [
        tr(lang, "1. 系统指令与工具定义", "1. System prompt & tools"),
        tr(lang, "2. 多轮对话消息历史", "2. Conversation history"),
        tr(lang, "3. 检索文档片段（RAG）", "3. Retrieved chunks (RAG)"),
    ]
    for idx, label in enumerate(items):
        iy = 118 + idx * 54
        if idx > 0:
            svg.divider(52, iy - 18, 256, iy - 18)
        svg.text(154, iy + 14, label, size=14.5 if lang == "en" else 15.0, parent_id=ctx_id)

    svg.arrow([(270, 145), (308, 145)])

    svg.titled_card(
        310,
        86,
        228,
        118,
        tr(lang, "大语言模型（LLM）", "Large Language Model"),
        [
            (tr(lang, "综合上下文推理决策", "Reasons over full context"), 14.5, C_TEXT, "400"),
            (tr(lang, "直接回复 或 请求调用工具", "Replies or emits tool call"), 14.5, C_TEXT, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
    )

    svg.arrow([(424, 204), (424, 236)])
    svg.simple_card(
        324,
        238,
        200,
        42,
        [(tr(lang, "满足终止条件：输出回复", "Stop condition: Final reply"), 14.2, C_TEXT, "600")],
        fill=C_WHITE,
        stroke=C_STROKE,
    )

    svg.arrow([(538, 145), (614, 145)])
    svg.text(586, 132, tr(lang, "调用", "Call"), size=14.0, fill=C_MUTED)

    svg.titled_card(
        616,
        86,
        184,
        118,
        tr(lang, "宿主工具与环境", "Host Tools & Env"),
        [
            (tr(lang, "校验参数并执行函数", "Validates & runs tool"), 14.2, C_TEXT, "400"),
            (tr(lang, "查询只读 / 执行写操作", "Read query / Write act"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
    )

    svg.arrow([(708, 204), (708, 338), (154, 338), (154, 278)], stroke=C_CYAN, cyan=True)
    svg.text(
        431,
        325,
        tr(
            lang,
            "工具返回结果追加到消息历史，进入下一轮推理",
            "Structured tool observations appended to message history for next step",
        ),
        size=14.5,
        fill=C_TEXT,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 5. fig-02-02-eval-setups.svg
# ---------------------------------------------------------------------------
def build_fig_02_02(lang: str) -> str:
    svg = SvgCanvas(
        344,
        tr(lang, "绝对评估与比较评估的两种基本结构", "Pointwise Absolute vs. Pairwise Comparative Evaluation"),
        tr(
            lang,
            "左侧绝对评估对单条轨迹做独立 Pass/Fail 判定，右侧比较评估在成对输出间判相对优劣。",
            "Left: pointwise evaluation scores a single trace Pass/Fail; Right: pairwise comparison picks a relative winner.",
        ),
        lang=lang,
    )

    svg.titled_card(
        20,
        18,
        378,
        308,
        tr(lang, "绝对评估（逐条独立判定）", "Absolute Evaluation (Pointwise)"),
        [],
        header_fill=C_CYAN_LIGHT,
        body_fill=C_SOFT_GREY,
        header_h=40,
    )
    svg.simple_card(
        44,
        74,
        330,
        52,
        [(tr(lang, "单条测试查询 + 完整运行轨迹", "Single test query + full execution trace"), 14.8, C_TEXT, "600")],
        fill=C_WHITE,
    )
    svg.arrow([(209, 126), (209, 152)])
    svg.simple_card(
        44,
        154,
        330,
        64,
        [
            (tr(lang, "确定性代码检查 / 二元评委", "Deterministic check / Binary LLM judge"), 14.8, C_TEXT, "600"),
            (tr(lang, "对照评分标准或参考答案独立判分", "Scored independently against clear criteria"), 13.8, C_MUTED, "400"),
        ],
        fill=C_WHITE,
    )
    svg.arrow([(209, 218), (209, 244)])
    svg.simple_card(
        44,
        246,
        330,
        56,
        [
            (tr(lang, "输出：Pass 或 Fail", "Output: Pass or Fail"), 15.2, C_CYAN, "600"),
            (tr(lang, "直接支撑 CI 回归门禁与线上通过率监控", "Drives CI release gates & live pass-rate tracking"), 13.6, C_TEXT, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=21.0,
    )

    svg.titled_card(
        422,
        18,
        378,
        308,
        tr(lang, "比较评估（成对偏好选优）", "Comparative Evaluation (Pairwise)"),
        [],
        header_fill=C_HEADER_GREY,
        body_fill=C_SOFT_GREY,
        header_h=40,
    )
    svg.simple_card(446, 74, 154, 52, [(tr(lang, "候选系统 A 轨迹", "System A Trace"), 14.5, C_TEXT, "600")], fill=C_WHITE)
    svg.simple_card(622, 74, 154, 52, [(tr(lang, "候选系统 B 轨迹", "System B Trace"), 14.5, C_TEXT, "600")], fill=C_WHITE)
    svg.arrow([(523, 126), (523, 152)])
    svg.arrow([(699, 126), (699, 152)])

    svg.simple_card(
        446,
        154,
        330,
        64,
        [
            (tr(lang, "成对偏好裁判（需交换左右防偏差）", "Pairwise judge (swap order for bias)"), 14.8, C_TEXT, "600"),
            (tr(lang, "比较两条输出在开放表达上的相对好坏", "Compares relative quality on open-ended tasks"), 13.8, C_MUTED, "400"),
        ],
        fill=C_WHITE,
    )
    svg.arrow([(611, 218), (611, 244)])
    svg.simple_card(
        446,
        246,
        330,
        56,
        [
            (tr(lang, "输出：A 胜 / B 胜 / 平局", "Output: A Wins / B Wins / Tie"), 15.2, C_TEXT, "600"),
            (tr(lang, "适合模型选型排名，无法证明双方都已达标", "Good for ranking; does not prove readiness"), 13.6, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        line_gap=21.0,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 6. fig-03-01-tuple-generation.svg
# ---------------------------------------------------------------------------
def build_fig_03_01(lab: dict, lang: str) -> str:
    div = lab["lab1_tuple_trace_coding"]["synthetic_diversity"]
    n_tuples = div["total_possible_tuples"]
    n_traces = lab["lab1_tuple_trace_coding"]["n_traces"]
    naive_pct = div["naive_prompt_distinct_bigram_ratio"] * 100
    tuple_pct = div["tuple_method_distinct_bigram_ratio"] * 100

    svg = SvgCanvas(
        332,
        tr(lang, "维度—元组—自然查询二阶段冷启动流程", "Two-Stage Dimension-Tuple Synthetic Query Generation"),
        tr(
            lang,
            "先定义正交业务维度并组合为结构化元组，再逐条转化为自然提问，避免冷启动数据同质化。",
            "Define orthogonal dimensions, sample structured tuples, and ground each into a realistic user query.",
        ),
        lang=lang,
    )

    svg.titled_card(
        18,
        20,
        246,
        198,
        tr(lang, "1. 定义正交业务维度", "1. Orthogonal Dimensions"),
        [
            (tr(lang, "功能（4 类）：赔付 · 排障 · 指标…", "Feature (4): Credit · Triage · Metric…"), 13.8, C_TEXT, "400"),
            (tr(lang, "层级（3 类）：免费 · 成长 · 白金", "Tier (3): Free · Growth · Platinum"), 13.8, C_TEXT, "400"),
            (tr(lang, "形态（3 类）：明确 · 模糊 · 对抗", "Scenario (3): Clear · Vague · Adv."), 13.8, C_TEXT, "400"),
            (
                tr(lang, f"组合空间：4 × 3 × 3 = {n_tuples} 种元组", f"Full grid: 4 × 3 × 3 = {n_tuples} tuples"),
                14.0,
                C_CYAN,
                "600",
            ),
        ],
        header_fill=C_HEADER_GREY,
        line_gap=28.0,
    )
    svg.arrow([(264, 119), (290, 119)])

    svg.titled_card(
        292,
        20,
        232,
        198,
        tr(lang, "2. 采样结构化元组", "2. Sampled Tuple"),
        [],
        header_fill=C_CYAN_LIGHT,
    )
    svg.simple_card(
        310,
        74,
        196,
        126,
        [
            (tr(lang, "元组样本 #14", "Tuple Sample #14"), 14.8, C_CYAN, "600"),
            (tr(lang, "特性：指标异常排查", "Feature: Metric lookup"), 14.0, C_TEXT, "400"),
            (tr(lang, "层级：成长层客户", "Tier: Growth customer"), 14.0, C_TEXT, "400"),
            (tr(lang, "形态：输入含糊（旧简称）", "Scenario: Legacy alias"), 14.0, C_TEXT, "400"),
        ],
        fill=C_SOFT_GREY,
        stroke=C_MUTED_STROKE,
        line_gap=24.0,
    )
    svg.arrow([(524, 119), (552, 119)])

    svg.titled_card(
        554,
        20,
        248,
        198,
        tr(lang, "3. 转化为自然提问", "3. Natural User Query"),
        [
            (tr(lang, "“帮我查下 auth-gateway", '"Can you check if auth-gateway'), 14.2, C_TEXT, "400"),
            (tr(lang, "最近是不是又抖了，客户在", "is acting up again? The client"), 14.2, C_TEXT, "400"),
            (tr(lang, "群里一直催要排查结果。”", 'keeps asking for an update."'), 14.2, C_TEXT, "400"),
            (
                tr(lang, f"扩展生成 {n_traces} 条贴近真实分布的查询", f"Expanded into {n_traces} realistic queries"),
                13.6,
                C_MUTED,
                "400",
            ),
        ],
        header_fill=C_CYAN_LIGHT,
        line_gap=26.0,
    )

    strip = svg.box(20, 244, 780, 68, fill=C_SOFT_GREY, stroke=C_STROKE, rx=6)
    svg.text(
        215,
        273,
        tr(lang, "单步直出法（严重同质化）", "Naive Single-Step Prompting (Homogeneous)"),
        size=14.8,
        weight="600",
        fill=C_MUTED,
        parent_id=strip,
    )
    svg.text(
        215,
        297,
        tr(lang, f"去重二元词组比：{naive_pct:.2f}%（0.0286）", f"Distinct Bigram Ratio: {naive_pct:.2f}% (0.0286)"),
        size=14.2,
        fill=C_MUTED,
        parent_id=strip,
    )
    svg.divider(410, 256, 410, 300, stroke=C_MUTED_STROKE, width=1.2)
    svg.text(
        605,
        273,
        tr(lang, "二阶段元组法（OpsPilot 实测）", "Two-Stage Tuple Method (OpsPilot)"),
        size=14.8,
        weight="600",
        fill=C_CYAN,
        parent_id=strip,
    )
    svg.text(
        605,
        297,
        tr(
            lang,
            f"去重二元词组比：{tuple_pct:.2f}%（0.2630，提升 9.2 倍）",
            f"Distinct Bigram Ratio: {tuple_pct:.2f}% (0.2630, 9.2x higher)",
        ),
        size=14.2,
        weight="600",
        fill=C_TEXT,
        parent_id=strip,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 7. fig-03-02-saturation-curve.svg
# ---------------------------------------------------------------------------
def build_fig_03_02(lab: dict, lang: str) -> str:
    curve = lab["lab1_tuple_trace_coding"]["saturation_curve"]
    svg = SvgCanvas(
        376,
        tr(lang, "120 条轨迹审阅中的故障模式理论饱和曲线", "Theoretical Saturation Curve Across 120 Reviewed Traces"),
        tr(
            lang,
            "审阅至第 80 条轨迹时累计发现全部 7 类核心故障，第 81 至 120 条新增故障类别为零。",
            "All 7 core failure modes surface by trace 80, with zero new categories discovered across traces 81-120.",
        ),
        lang=lang,
    )

    x0, x1 = 104.0, 764.0
    y0 = 300.0

    def sx(n: float) -> float:
        return x0 + n * 5.5

    def sy(k: float) -> float:
        return y0 - k * 35.0

    sat_x = sx(80)
    svg.add(
        f'<rect x="{sat_x}" y="38" width="{x1 - sat_x}" height="{y0 - 38}" '
        f'fill="{C_CYAN_LIGHT}" opacity="0.55" />'
    )

    for k in range(8):
        yk = sy(k)
        svg.divider(x0, yk, x1, yk, stroke=C_GRID if k > 0 else C_STROKE, width=1.0 if k > 0 else 1.5)
        svg.text(x0 - 14, yk + 5, str(k), size=14.5, fill=C_TEXT, anchor="end")

    svg.divider(x0, 38, x0, y0, stroke=C_STROKE, width=1.5)
    svg.text(
        38,
        174,
        tr(lang, "累计发现故障类别数", "Cumulative Failure Modes"),
        size=15.0,
        weight="600",
        rotate=-90,
    )

    for n in range(0, 121, 20):
        xn = sx(n)
        svg.divider(xn, y0, xn, y0 + 6, stroke=C_STROKE, width=1.4)
        svg.text(xn, y0 + 26, str(n), size=14.5, fill=C_TEXT)
    svg.text(
        (x0 + x1) / 2,
        356,
        tr(lang, "累计人工审阅轨迹数（N）", "Cumulative Traces Reviewed (N)"),
        size=15.0,
        weight="600",
    )

    svg.divider(sat_x, 38, sat_x, y0, stroke=C_CYAN, width=1.6)

    pts = [(sx(0), sy(0))] + [(sx(pt["traces_reviewed"]), sy(pt["distinct_failure_modes_discovered"])) for pt in curve]
    pts_attr = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    svg.add(f'<polyline points="{pts_attr}" fill="none" stroke="{C_CYAN}" stroke-width="2.6" stroke-linejoin="round" />')

    for pt in curve:
        n = pt["traces_reviewed"]
        k = pt["distinct_failure_modes_discovered"]
        px, py = sx(n), sy(k)
        if n == 80:
            svg.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="{C_CYAN}" stroke="{C_WHITE}" stroke-width="1.8" />')
        else:
            svg.add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="{C_WHITE}" stroke="{C_CYAN}" stroke-width="2.0" />')

    svg.simple_card(
        552,
        120,
        202,
        98,
        [
            (tr(lang, "N = 80 达到理论饱和", "Saturation at N = 80"), 15.0, C_CYAN, "600"),
            (tr(lang, "7 类核心故障全部浮现", "All 7 core modes surfaced"), 14.0, C_TEXT, "400"),
            (tr(lang, "第 81–120 条新增类别为 0", "0 new modes in 81-120"), 13.8, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        stroke=C_CYAN,
        line_gap=23.0,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 8. fig-04-01-collaborative-iaa-flow.svg
# ---------------------------------------------------------------------------
def build_fig_04_01(lab: dict, lang: str) -> str:
    exp = lab["lab2_iaa_kappa_calibration"]["skewed_90pct_rubric_experiment"]
    k_before = exp["vague_compound_rubric"]["cohens_kappa"]
    k_sla = exp["split_orthogonal_rubrics"]["sla_factual_terms_accuracy"]["cohens_kappa"]
    k_tone = exp["split_orthogonal_rubrics"]["tier_disclosure_and_tone_compliance"]["cohens_kappa"]

    svg = SvgCanvas(
        336,
        tr(lang, "团队独立盲标、Kappa 检验与准则拆分对齐流程", "Collaborative Blind Labeling, Kappa Check, and Criterion Splitting"),
        tr(
            lang,
            "多位标注员独立盲标后用 Cohen's Kappa 检验一致性；未达标时在对齐会议中拆分复合评分准则并重测。",
            "Annotators blind-label independently and check Cohen's Kappa; low agreement triggers criterion splitting.",
        ),
        lang=lang,
    )

    svg.titled_card(
        20,
        22,
        166,
        126,
        tr(lang, "1. 起草评分标准", "1. Draft Criteria"),
        [
            (tr(lang, "定义二元通过边界", "Binary Pass/Fail rules"), 14.0, C_TEXT, "400"),
            (tr(lang, "准备 200 条共享集", "200 shared traces"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
    )
    svg.arrow([(186, 85), (214, 85)])

    svg.titled_card(
        216,
        22,
        166,
        126,
        tr(lang, "2. 独立盲标", "2. Blind Labeling"),
        [
            (tr(lang, "领域专家隔离打标", "Experts label alone"), 14.0, C_TEXT, "400"),
            (tr(lang, "独立判断不提前串通", "Zero prior discussion"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
    )
    svg.arrow([(382, 85), (410, 85)])

    svg.titled_card(
        412,
        22,
        166,
        126,
        tr(lang, "3. 检验 κ 系数", "3. Check Cohen's κ"),
        [
            (tr(lang, "扣除随机碰巧一致", "Chance-adjusted IAA"), 14.0, C_TEXT, "400"),
            (tr(lang, "验收门槛 κ ≥ 0.80", "Target bar: κ ≥ 0.80"), 14.0, C_CYAN, "600"),
        ],
        header_fill=C_CYAN_LIGHT,
    )

    svg.arrow([(578, 85), (632, 85)], stroke=C_CYAN, cyan=True)
    svg.text(605, 72, tr(lang, "达标", "Pass"), size=14.0, weight="600", fill=C_CYAN)

    svg.titled_card(
        634,
        22,
        166,
        126,
        tr(lang, "4. 沉淀金标集", "4. Freeze Gold Set"),
        [
            (tr(lang, "冻结高一致标注结果", "Lock high-IAA labels"), 14.0, C_TEXT, "400"),
            (tr(lang, "交接第 5 章校准评委", "Feed Ch 5 judge splits"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
    )

    svg.arrow([(495, 148), (495, 204)])
    svg.text(
        508,
        181,
        tr(lang, f"未达标（复合准则 κ = {k_before:.4f}）", f"Below bar (compound κ = {k_before:.4f})"),
        size=14.0,
        fill=C_RED,
        anchor="start",
    )

    svg.simple_card(
        216,
        206,
        584,
        106,
        [
            (
                tr(
                    lang,
                    "对齐会议：复盘分歧样本并拆分复合评分准则（不做简单少数服从多数）",
                    "Alignment Session: Audit Disagreements & Split Compound Criteria",
                ),
                14.5 if lang == "en" else 15.0,
                C_TEXT,
                "600",
            ),
            (
                tr(
                    lang,
                    f"OpsPilot 实证：拆为“SLA 事实与金额”（κ = {k_sla:.4f}）与“披露与语气”（κ = {k_tone:.4f}）",
                    f'OpsPilot: Split into "SLA Terms" (κ = {k_sla:.4f}) & "Disclosure & Tone" (κ = {k_tone:.4f})',
                ),
                13.8 if lang == "en" else 14.3,
                C_CYAN,
                "600",
            ),
            (
                tr(
                    lang,
                    "更新边界说明后，抽取新批次样本重新进入独立盲标",
                    "Refine boundary rules (no majority vote) and blind-label a fresh batch",
                ),
                13.8,
                C_MUTED,
                "400",
            ),
        ],
        fill=C_SOFT_GREY,
        stroke=C_STROKE,
        line_gap=24.0,
    )

    svg.arrow([(216, 259), (103, 259), (103, 150)])

    return svg.render()


# ---------------------------------------------------------------------------
# 9. fig-05-01-inverted-splits.svg
# ---------------------------------------------------------------------------
def build_fig_05_01(lab: dict, lang: str) -> str:
    sp = lab["lab3_judge_rogan_gladen_ci"]["inverted_data_splits"]
    svg = SvgCanvas(
        322,
        tr(lang, "评委工程的反转数据切分与防泄露边界", "Inverted Data Splits and Zero-Leakage Firewall for Judge Engineering"),
        tr(
            lang,
            "200 条人工金标按 15% 训练集挑示例、42.5% 开发集调提示词、42.5% 冻结测试集仅测一次 TPR 与 TNR。",
            "200 gold traces split into 15% Train (few-shot pool), 42.5% Dev (prompt tuning), and 42.5% Frozen Test.",
        ),
        lang=lang,
    )

    svg.simple_card(
        26,
        18,
        768,
        42,
        [
            (
                tr(
                    lang,
                    f"人工高一致金标数据集（共 N = {sp['n_total']} 条 · 与传统监督学习相反的切分比例）",
                    f"High-Agreement Human Gold Dataset (N = {sp['n_total']} Traces · Inverted Split Ratios)",
                ),
                15.5,
                C_TEXT,
                "600",
            )
        ],
        fill=C_SOFT_GREY,
    )

    svg.simple_card(
        26,
        78,
        164,
        66,
        [
            (tr(lang, f"训练集 {sp['train_pct']:.0f}%", f"Train {sp['train_pct']:.0f}%"), 15.5, C_TEXT, "600"),
            (tr(lang, f"{sp['train_count']} 条样本", f"{sp['train_count']} traces"), 14.2, C_MUTED, "400"),
        ],
        fill=C_HEADER_GREY,
        line_gap=22.0,
    )
    svg.simple_card(
        206,
        78,
        266,
        66,
        [
            (
                tr(lang, f"开发集 {sp['dev_pct']:.1f}%（{sp['dev_count']} 条）", f"Dev Split {sp['dev_pct']:.1f}% ({sp['dev_count']} traces)"),
                15.5,
                C_TEXT,
                "600",
            ),
            (f"{sp['dev_pass']} Pass · {sp['dev_fail']} Fail", 14.2, C_MUTED, "400"),
        ],
        fill=C_CYAN_LIGHT,
        line_gap=22.0,
    )

    svg.add(
        f'<line x1="488" y1="70" x2="488" y2="302" stroke="{C_RED}" '
        f'stroke-width="2.0" stroke-dasharray="6,4" />'
    )

    svg.simple_card(
        504,
        78,
        290,
        66,
        [
            (
                tr(
                    lang,
                    f"冻结测试集 {sp['test_pct']:.1f}%（{sp['test_count']} 条）",
                    f"Frozen Test {sp['test_pct']:.1f}% ({sp['test_count']} traces)",
                ),
                15.5,
                C_CYAN,
                "600",
            ),
            (f"{sp['test_pass']} Pass · {sp['test_fail']} Fail", 14.2, C_TEXT, "400"),
        ],
        fill=C_WHITE,
        stroke=C_CYAN,
        stroke_width=1.8,
        line_gap=22.0,
    )

    svg.arrow([(108, 144), (108, 184)])
    svg.arrow([(339, 144), (339, 184)])
    svg.arrow([(649, 144), (649, 184)], stroke=C_CYAN, cyan=True)

    svg.simple_card(
        26,
        186,
        164,
        112,
        [
            (tr(lang, "挑选提示词示例", "Few-Shot Pool"), 15.0, C_TEXT, "600"),
            (
                tr(lang, f"仅从此处抽 {sp['few_shot_examples_used']} 条", f"Draw {sp['few_shot_examples_used']} examples"),
                13.8,
                C_TEXT,
                "400",
            ),
            (tr(lang, "写入评委提示词", "for judge prompt"), 13.8, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        line_gap=23.0,
    )
    svg.simple_card(
        206,
        186,
        266,
        112,
        [
            (tr(lang, "迭代打磨评委提示词", "Iterative Prompt Tuning"), 15.0, C_TEXT, "600"),
            (tr(lang, "诊断误判并收紧评分边界", "Inspect FP/FN error cases"), 13.8, C_TEXT, "400"),
            (tr(lang, "严禁将样本贴入提示词", "Never copy into judge prompt"), 13.8, C_RED, "600"),
        ],
        fill=C_WHITE,
        line_gap=23.0,
    )
    svg.simple_card(
        504,
        186,
        290,
        112,
        [
            (tr(lang, "零泄露盲测（仅测一次）", "Zero-Leakage Eval (Run Once)"), 15.0, C_CYAN, "600"),
            (tr(lang, "测出无偏 TPR 与 TNR", "Estimate unbiased TPR & TNR"), 13.8, C_TEXT, "400"),
            (tr(lang, "输入 Rogan-Gladen 纠偏公式", "for Rogan-Gladen calibration"), 13.8, C_MUTED, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=23.0,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 10. fig-05-02-rogan-gladen-ci.svg
# ---------------------------------------------------------------------------
def build_fig_05_02(lab: dict, lang: str) -> str:
    l3 = lab["lab3_judge_rogan_gladen_ci"]
    b = l3["production_launch_gate_blocked"]
    a = l3["production_launch_gate_approved"]
    sla_pct = l3["launch_gate_sla_bar"] * 100

    svg = SvgCanvas(
        340,
        tr(lang, "Rogan-Gladen 纠偏与 95% 置信区间发版门禁对比", "Rogan-Gladen Correction and 95% Bootstrap CI Release Gate"),
        tr(
            lang,
            "宽容评委 v3.0 校正后 95% 置信下界为 79.05% 低于 85.0% 红线被拦截；校准评委 v3.1 + OpsPilot v0.2 下界达 89.82% 获准上线。",
            "Lenient Judge v3.0 has 95% CI lower bound 79.05% (< 85.0% bar, blocked); Calibrated v3.1 + v0.2 reaches 89.82% (approved).",
        ),
        lang=lang,
    )

    x_left = 264.0

    def px(pct: float) -> float:
        return x_left + (pct - 75.0) * 20.0

    x_sla = px(sla_pct)

    svg.simple_card(
        x_sla - 102,
        16,
        204,
        34,
        [(tr(lang, f"SLA 上线最低红线 {sla_pct:.1f}%", f"Minimum SLA Bar: {sla_pct:.1f}%"), 14.2, C_RED, "600")],
        fill=C_RED_BG,
        stroke=C_RED,
        rx=4,
    )

    for tick in range(75, 101, 5):
        xt = px(tick)
        if tick != 85:
            svg.divider(xt, 58, xt, 278, stroke=C_GRID, width=1.0)
        svg.divider(xt, 278, xt, 284, stroke=C_STROKE, width=1.4)
        svg.text(xt, 303, f"{tick}%", size=14.0)

    svg.divider(x_left, 278, px(100), 278, stroke=C_STROKE, width=1.5)
    svg.text(
        (x_left + px(100)) / 2,
        328,
        tr(lang, "线上真实成功率 θ 估计与 95% Bootstrap 置信区间", "Estimated True Pass Rate θ & 95% Bootstrap Confidence Interval"),
        size=14.8,
        weight="600",
    )

    svg.add(
        f'<line x1="{x_sla}" y1="50" x2="{x_sla}" y2="278" '
        f'stroke="{C_RED}" stroke-width="1.8" stroke-dasharray="6,4" />'
    )

    # Row 1: Blocked
    y1 = 120.0
    svg.simple_card(
        20,
        82,
        226,
        76,
        [
            (tr(lang, "宽容评委 v3.0", "Lenient Judge v3.0"), 15.5, C_TEXT, "600"),
            (tr(lang, f"TNR = {b['test_tnr']:.4f} · 拦截发版", f"TNR = {b['test_tnr']:.4f} · Blocked"), 14.0, C_RED, "600"),
        ],
        fill=C_SOFT_GREY,
        line_gap=23.0,
    )
    b_lo, b_hi = px(b["ci_95_lower_pct"]), px(b["ci_95_upper_pct"])
    b_th, b_raw = px(b["rogan_gladen_theta_hat_pct"]), px(b["raw_p_obs_pct"])
    svg.add(f'<line x1="{b_lo:.1f}" y1="{y1}" x2="{b_hi:.1f}" y2="{y1}" stroke="{C_STROKE}" stroke-width="2.6" />')
    svg.add(f'<line x1="{b_lo:.1f}" y1="{y1 - 9}" x2="{b_lo:.1f}" y2="{y1 + 9}" stroke="{C_RED}" stroke-width="2.6" />')
    svg.add(f'<line x1="{b_hi:.1f}" y1="{y1 - 9}" x2="{b_hi:.1f}" y2="{y1 + 9}" stroke="{C_STROKE}" stroke-width="2.6" />')
    svg.add(f'<circle cx="{b_raw:.1f}" cy="{y1}" r="5.0" fill="{C_WHITE}" stroke="{C_MUTED}" stroke-width="2.0" />')
    svg.add(f'<circle cx="{b_th:.1f}" cy="{y1}" r="6.0" fill="{C_STROKE}" />')

    svg.text(
        b_lo,
        y1 - 16,
        tr(lang, f"下界 {b['ci_95_lower_pct']:.2f}%", f"Lower {b['ci_95_lower_pct']:.2f}%"),
        size=13.8,
        weight="600",
        fill=C_RED,
    )
    svg.text(
        b_hi,
        y1 - 16,
        tr(lang, f"上界 {b['ci_95_upper_pct']:.2f}%", f"Upper {b['ci_95_upper_pct']:.2f}%"),
        size=13.8,
        fill=C_TEXT,
    )
    svg.text(
        b_th + 6,
        y1 + 27,
        tr(
            lang,
            f"校正后 {b['rogan_gladen_theta_hat_pct']:.2f}%（空心圆为观测值 {b['raw_p_obs_pct']:.1f}%）",
            f"Corrected {b['rogan_gladen_theta_hat_pct']:.2f}% (open dot: raw {b['raw_p_obs_pct']:.1f}%)",
        ),
        size=13.6,
        fill=C_MUTED,
        anchor="start",
    )

    # Row 2: Approved
    y2 = 224.0
    svg.simple_card(
        20,
        186,
        226,
        76,
        [
            (tr(lang, "校准评委 v3.1 + v0.2", "Calibrated v3.1 + v0.2"), 15.5, C_CYAN, "600"),
            (tr(lang, f"TNR = {a['test_tnr']:.4f} · 准予发版", f"TNR = {a['test_tnr']:.4f} · Approved"), 14.0, C_CYAN, "600"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=23.0,
    )
    a_lo, a_hi = px(a["ci_95_lower_pct"]), px(a["ci_95_upper_pct"])
    a_th, a_raw = px(a["rogan_gladen_theta_hat_pct"]), px(a["raw_p_obs_pct"])
    svg.add(f'<line x1="{a_lo:.1f}" y1="{y2}" x2="{a_hi:.1f}" y2="{y2}" stroke="{C_CYAN}" stroke-width="3.0" />')
    svg.add(f'<line x1="{a_lo:.1f}" y1="{y2 - 9}" x2="{a_lo:.1f}" y2="{y2 + 9}" stroke="{C_CYAN}" stroke-width="2.8" />')
    svg.add(f'<line x1="{a_hi:.1f}" y1="{y2 - 9}" x2="{a_hi:.1f}" y2="{y2 + 9}" stroke="{C_CYAN}" stroke-width="2.8" />')
    svg.add(f'<circle cx="{a_raw:.1f}" cy="{y2}" r="5.0" fill="{C_WHITE}" stroke="{C_MUTED}" stroke-width="2.0" />')
    svg.add(f'<circle cx="{a_th:.1f}" cy="{y2}" r="6.0" fill="{C_CYAN}" />')

    svg.text(
        a_lo,
        y2 - 16,
        tr(lang, f"下界 {a['ci_95_lower_pct']:.2f}%", f"Lower {a['ci_95_lower_pct']:.2f}%"),
        size=13.8,
        weight="600",
        fill=C_CYAN,
    )
    svg.text(
        a_hi,
        y2 - 16,
        tr(lang, f"上界 {a['ci_95_upper_pct']:.2f}%", f"Upper {a['ci_95_upper_pct']:.2f}%"),
        size=13.8,
        fill=C_TEXT,
    )
    svg.text(
        (a_lo + a_hi) / 2,
        y2 + 27,
        tr(
            lang,
            f"校正后 {a['rogan_gladen_theta_hat_pct']:.2f}%（观测值 {a['raw_p_obs_pct']:.1f}%）",
            f"Corrected {a['rogan_gladen_theta_hat_pct']:.2f}% (raw {a['raw_p_obs_pct']:.1f}%)",
        ),
        size=13.6,
        fill=C_MUTED,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 11. fig-06-01-single-turn-reduction.svg
# ---------------------------------------------------------------------------
def build_fig_06_01(lab: dict, lang: str) -> str:
    mt = lab["lab5_multiturn_rag_diagnostics"]["multiturn"]
    iso = mt["single_turn_isolation"]
    n_fail = iso["failed_multiturn_sessions_tested"]
    n_repro = iso["reproduced_in_single_turn_count"]
    pct_repro = iso["reproduced_in_single_turn_pct"]
    n_gen = iso["genuine_multiturn_only_count"]
    pct_gen = iso["genuine_multiturn_only_pct"]

    svg = SvgCanvas(
        336,
        tr(lang, "多轮失败会话的单轮还原隔离测试", "Single-Turn Reduction Test for Failed Multi-Turn Sessions"),
        tr(
            lang,
            "将多轮失败会话在出错前积累的全部有效条件浓缩为单轮请求重测，区分单轮能力问题与真正的多轮连贯性退化。",
            "Condense all prior constraints from a failed multi-turn session into one prompt to separate single-turn bugs from true multi-turn decay.",
        ),
        lang=lang,
    )

    svg.titled_card(
        20,
        56,
        220,
        224,
        tr(lang, f"多轮失败会话（{n_fail} 例）", f"Failed Multi-Turn ({n_fail})"),
        [
            (tr(lang, "第 1–7 轮：逐步补充条件", "Turns 1-7: Context added"), 14.2, C_TEXT, "400"),
            (tr(lang, "（禁重启窗口 · 目标区域）", "(Freeze window · Region)"), 13.6, C_MUTED, "400"),
            (tr(lang, "第 8 轮：遗忘早期约束出错", "Turn 8: Early rule broken"), 14.2, C_RED, "600"),
            (tr(lang, "10+ 轮通过率跌至 46.67%", "10+ turn pass rate: 46.67%"), 13.6, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
        line_gap=32.0,
    )
    svg.arrow([(240, 168), (276, 168)])

    svg.titled_card(
        278,
        92,
        218,
        152,
        tr(lang, "单轮还原浓缩重测", "Single-Turn Reduction"),
        [
            (tr(lang, "提取出错前全部有效事实", "Collect all valid prior facts"), 14.2, C_TEXT, "400"),
            (tr(lang, "合并为一条完整单轮请求", "Merge into 1-turn request"), 14.2, C_TEXT, "400"),
            (tr(lang, "单独测试同一版本 Agent", "Re-run same Agent build"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
        line_gap=26.0,
    )

    svg.arrow([(496, 134), (524, 134), (524, 86), (550, 86)])
    svg.arrow([(496, 202), (524, 202), (524, 250), (550, 250)], stroke=C_CYAN, cyan=True)

    svg.titled_card(
        552,
        22,
        248,
        128,
        tr(lang, f"单轮重测仍失败（{pct_repro:.1f}%）", f"Fails in 1-Turn ({pct_repro:.1f}%)"),
        [
            (tr(lang, f"{n_repro} / {n_fail} 例复现相同错误", f"{n_repro} / {n_fail} reproduce failure"), 14.8, C_TEXT, "600"),
            (tr(lang, "根因：单轮能力或规则遗漏", "Root: 1-turn spec/skill gap"), 14.0, C_TEXT, "400"),
            (tr(lang, "优先修订提示词与工具校验", "Fix prompt & tool schemas"), 13.6, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
        line_gap=23.0,
    )

    svg.titled_card(
        552,
        178,
        248,
        136,
        tr(lang, f"单轮通过·多轮错（{pct_gen:.1f}%）", f"Passes 1-Turn ({pct_gen:.1f}%)"),
        [
            (tr(lang, f"{n_gen} / {n_fail} 例确认为多轮退化", f"{n_gen} / {n_fail} true multi-turn decay"), 14.8, C_CYAN, "600"),
            (tr(lang, "错误锚定 50% · 窗口截断 30%", "Anchoring 50% · Trunc. 30%"), 13.8, C_TEXT, "400"),
            (tr(lang, "指令漂移 20% → 状态摘要加固", "Drift 20% → Pin state recap"), 13.6, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
        line_gap=24.0,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 12. fig-07-01-rag-decoupled-eval.svg
# ---------------------------------------------------------------------------
def build_fig_07_01(lang: str) -> str:
    svg = SvgCanvas(
        356,
        tr(lang, "RAG 检索阶段与生成阶段的解耦评估体系", "Decoupled Retrieval and Generation Evaluation in RAG"),
        tr(
            lang,
            "将用户提问到检索文档块与检索文档块到最终生成回答分开评估，精准区分检索漏召与生成幻觉。",
            "Evaluate retrieval chunk quality and grounded answer generation separately to isolate misses from hallucinations.",
        ),
        lang=lang,
    )

    svg.simple_card(
        24,
        24,
        196,
        84,
        [
            (tr(lang, "用户提问（Query）", "User Query"), 16.0, C_TEXT, "600"),
            (tr(lang, "例：2026 多区域赔付上限", "e.g., 2026 multi-region cap"), 13.8, C_MUTED, "400"),
        ],
        fill=C_WHITE,
    )
    svg.arrow([(220, 66), (262, 66)])

    svg.simple_card(
        264,
        24,
        246,
        84,
        [
            (tr(lang, "检索与重排（Retriever）", "Retriever & Reranker"), 16.0, C_TEXT, "600"),
            (tr(lang, "召回 Top-k 候选块（256 token）", "Top-k chunks (256 tokens)"), 13.8, C_MUTED, "400"),
        ],
        fill=C_SOFT_GREY,
    )
    svg.arrow([(510, 66), (550, 66)])

    svg.simple_card(
        552,
        24,
        244,
        84,
        [
            (tr(lang, "生成模型（Generator）", "Generator LLM"), 16.0, C_TEXT, "600"),
            (tr(lang, "依据检索上下文合成回答", "Synthesizes grounded reply"), 13.8, C_MUTED, "400"),
        ],
        fill=C_SOFT_GREY,
    )

    svg.arrow([(387, 108), (387, 134), (212, 134), (212, 158)], stroke=C_CYAN, dash="5,4", cyan=True)
    svg.arrow([(674, 108), (674, 134), (612, 134), (612, 158)], stroke=C_CYAN, dash="5,4", cyan=True)

    svg.titled_card(
        20,
        160,
        384,
        174,
        tr(lang, "阶段一：评估检索质量（召回片段是否找对）", "Stage 1: Retrieval Quality (Chunks vs. Query)"),
        [
            (tr(lang, "Recall@k / Precision@k：集合召回覆盖度", "Recall@k / Precision@k: Set coverage"), 14.2, C_TEXT, "400"),
            (tr(lang, "MRR：首条命中文档排在第几位", "MRR: Rank of first relevant chunk"), 14.2, C_TEXT, "400"),
            (tr(lang, "NDCG@k：兼顾分级相关性与排序位置折损", "NDCG@k: Graded relevance & rank decay"), 14.2, C_TEXT, "400"),
            (
                tr(lang, "最优分块实测：Recall@5 = 0.9583，NDCG@5 = 0.7651", "Best grid: Recall@5 = 0.9583, NDCG@5 = 0.7651"),
                13.6,
                C_CYAN,
                "600",
            ),
        ],
        header_fill=C_CYAN_LIGHT,
        title_size=15.5 if lang == "en" else 16.5,
        line_gap=27.0,
    )

    svg.titled_card(
        420,
        160,
        380,
        174,
        tr(lang, "阶段二：评估生成质量（三元组与替换测试）", "Stage 2: Generation Quality (Triad & Swap)"),
        [
            (tr(lang, "上下文相关性：召回片段是否包含有效依据", "Context Relevance: Evidence present in chunks"), 14.2, C_TEXT, "400"),
            (tr(lang, "回答忠实度：是否严格依据片段、无凭空编造", "Faithfulness: Strictly grounded, no fabrication"), 14.2, C_TEXT, "400"),
            (tr(lang, "回答切题度：是否正面解答用户的核心问题", "Answer Relevance: Directly answers query"), 14.2, C_TEXT, "400"),
            (
                tr(lang, "上下文替换测试：检验套用旧记忆（35.0% → 0.0%）", "Context-Swap Test: Prior reliance 35.0% → 0.0%"),
                13.6,
                C_CYAN,
                "600",
            ),
        ],
        header_fill=C_CYAN_LIGHT,
        title_size=15.5 if lang == "en" else 16.5,
        line_gap=27.0,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 13. fig-08-01-four-stage-tool-eval.svg
# ---------------------------------------------------------------------------
def build_fig_08_01(lang: str) -> str:
    svg = SvgCanvas(
        312,
        tr(lang, "工具调用的四阶段解耦评估流水线", "Four-Stage Decoupled Tool-Calling Evaluation Pipeline"),
        tr(
            lang,
            "沿着工具选择、参数生成、工具执行与结果解读四个阶段分别设置独立检查点。",
            "Set independent verification checkpoints across Tool Selection, Argument Generation, Execution, and Output Handling.",
        ),
        lang=lang,
    )

    stages = [
        (
            tr(lang, "① 工具选择", "1. Tool Selection"),
            [tr(lang, "理解意图与自主边界", "Match intent & agency"), tr(lang, "挑选合适授权工具", "Pick authorized tool")],
            [tr(lang, "漏调或误调高危写工具", "Omitted/premature write"), tr(lang, "MCP 40→6 白名单裁剪", "MCP 40→6 allowlist")],
        ),
        (
            tr(lang, "② 参数生成", "2. Arg Generation"),
            [tr(lang, "构造结构化 JSON", "Build structured JSON"), tr(lang, "填充标识符与筛选条件", "Fill IDs & query filters")],
            [tr(lang, "Pydantic 类型与格式校验", "Pydantic schema check"), tr(lang, "遗漏条件与接口字段变更", "Dropped filters & drift")],
        ),
        (
            tr(lang, "③ 工具执行", "3. Tool Execution"),
            [tr(lang, "请求宿主或远端服务", "Call host or remote API"), tr(lang, "返回状态码与数据载荷", "Return status & payload")],
            [tr(lang, "接口超时与运行时异常", "Timeouts & 5xx errors"), tr(lang, "空返回列表 [] 显式识别", "Silent empty [] handling")],
        ),
        (
            tr(lang, "④ 结果解读", "4. Output Handling"),
            [tr(lang, "提取关键指标与警告", "Read metrics & alerts"), tr(lang, "决定下一步或回复用户", "Plan next step or reply")],
            [tr(lang, "忽略 CRITICAL 运维警告", "Ignored CRITICAL alerts"), tr(lang, "赔付上限算术与舍入核验", "SLA cap math & rounding")],
        ),
    ]

    w = 178.0
    gap = 24.0
    x_start = 18.0

    for idx, (title, top_lines, chk_lines) in enumerate(stages):
        x = x_start + idx * (w + gap)
        svg.titled_card(
            x,
            22,
            w,
            106,
            title,
            [(ln, 14.0 if lang == "en" else 14.5, C_TEXT, "400") for ln in top_lines],
            header_fill=C_CYAN_LIGHT,
            title_size=15.8 if lang == "en" else 17.0,
            line_gap=23.0,
        )
        if idx < 3:
            svg.arrow([(x + w, 75), (x + w + gap - 2, 75)])

        svg.arrow([(x + w / 2, 128), (x + w / 2, 162)], stroke=C_MUTED_STROKE, dash="4,3")
        svg.simple_card(
            x,
            164,
            w,
            124,
            [
                (tr(lang, "核心检查点", "Key Checkpoints"), 14.8, C_CYAN, "600"),
                (chk_lines[0], 13.6, C_TEXT, "400"),
                (chk_lines[1], 13.6, C_TEXT, "400"),
            ],
            fill=C_SOFT_GREY,
            line_gap=26.0,
        )

    return svg.render()


# ---------------------------------------------------------------------------
# 14. fig-08-02-transition-heatmap.svg
# ---------------------------------------------------------------------------
def build_fig_08_02(lab: dict, lang: str) -> str:
    th = lab["lab4_agent_tool_heatmap"]["transition_heatmap"]
    v1 = th["v0_1_pre_fix"]
    v2 = th["v0_2_post_fix"]
    hs = th["hotspot_remediation_summary"]

    svg = SvgCanvas(
        452,
        tr(
            lang,
            "OpsPilot 修复前（v0.1）与修复后（v0.2）二维状态转移失败热力图",
            "OpsPilot Pre-Fix (v0.1) vs. Post-Fix (v0.2) 2D State-Transition Failure Heatmap",
        ),
        tr(
            lang,
            "按上一状态与首次出错所在状态统计 200 条多步轨迹，修复后两大主要热点分别下降 87.5% 与 88.9%。",
            "Across 200 multi-step traces grouped by (From State x First Failure In State), top hotspots drop 87.5% and 88.9%.",
        ),
        lang=lang,
    )

    if lang == "zh":
        row_labels = ["解析请求", "工具选择", "参数生成", "工具执行", "结果解读", "策略核验"]
        col_labels = [("解析", "请求"), ("工具", "选择"), ("参数", "生成"), ("工具", "执行"), ("结果", "解读"), ("策略", "核验")]
    else:
        row_labels = ["ParseReq", "SelectTool", "GenArgs", "ExecTool", "HandleOut", "VerifyPol"]
        col_labels = [("Parse", "Req"), ("Select", "Tool"), ("Gen", "Args"), ("Exec", "Tool"), ("Handle", "Out"), ("Verify", "Pol")]

    def cell_style(val: int) -> tuple[str, str, str]:
        if val == 0:
            return (C_WHITE, C_MUTED_STROKE, "400")
        if val <= 4:
            return (C_CYAN_LIGHT, C_TEXT, "600")
        if val <= 12:
            return ("#8FD1D1", C_TEXT, "600")
        if val <= 19:
            return (C_CYAN, C_WHITE, "600")
        return ("#006868", C_WHITE, "600")

    def draw_matrix(x_origin: float, banner_title: str, banner_fill: str, banner_color: str, matrix: list[list[int]]) -> None:
        cell_w, cell_h = 48.0, 40.0
        grid_x = x_origin + 80.0
        grid_y = 130.0
        grid_w = 6 * cell_w

        svg.simple_card(
            grid_x,
            14,
            grid_w,
            38,
            [(banner_title, 14.5 if lang == "en" else 15.0, banner_color, "600")],
            fill=banner_fill,
            stroke=C_CYAN if banner_color == C_CYAN else C_STROKE,
            rx=5,
        )
        svg.text(
            grid_x + grid_w / 2,
            71,
            tr(lang, "首次出错所在状态 →", "First Failure In State →"),
            size=13.8,
            fill=C_MUTED,
        )
        svg.text(
            grid_x - 8,
            114,
            tr(lang, "上一状态 ↓", "From ↓"),
            size=13.5,
            fill=C_MUTED,
            anchor="end",
        )

        for c, (l1, l2) in enumerate(col_labels):
            cx = grid_x + c * cell_w + cell_w / 2
            svg.text(cx, 94, l1, size=13.5, weight="600")
            svg.text(cx, 116, l2, size=13.5, weight="600")

        for r, r_name in enumerate(row_labels):
            ry = grid_y + r * cell_h
            svg.text(grid_x - 8, ry + 25, r_name, size=13.6 if lang == "en" else 14.0, weight="600", anchor="end")
            for c in range(6):
                val = matrix[r][c]
                fill_c, txt_c, wt = cell_style(val)
                cx = grid_x + c * cell_w
                cid = svg.box(cx, ry, cell_w, cell_h, fill=fill_c, stroke=C_STROKE, stroke_width=1.1, rx=0)
                svg.text(cx + cell_w / 2, ry + 26, str(val), size=15.5, weight=wt, fill=txt_c, parent_id=cid)

    draw_matrix(
        14.0,
        tr(
            lang,
            f"修复前 v0.1（失败 {v1['n_failed']} · 通过率 {v1['pass_rate_pct']:.1f}%）",
            f"Pre-Fix v0.1 ({v1['n_failed']} Fails · {v1['pass_rate_pct']:.1f}% Pass)",
        ),
        C_HEADER_GREY,
        C_TEXT,
        v1["matrix_6x6"],
    )
    draw_matrix(
        420.0,
        tr(
            lang,
            f"修复后 v0.2（失败 {v2['n_failed']} · 通过率 {v2['pass_rate_pct']:.1f}%）",
            f"Post-Fix v0.2 ({v2['n_failed']} Fails · {v2['pass_rate_pct']:.1f}% Pass)",
        ),
        C_CYAN_LIGHT,
        C_CYAN,
        v2["matrix_6x6"],
    )

    h1 = hs["GenArgs->ExecTool"]
    h2 = hs["HandleOut->GenArgs"]
    svg.simple_card(
        20,
        388,
        780,
        46,
        [
            (
                tr(
                    lang,
                    f"主要故障热点收敛：参数生成 → 工具执行（{h1['before']} → {h1['after']}，-{h1['reduction_pct']:.1f}%） · "
                    f"结果解读 → 参数生成（{h2['before']} → {h2['after']}，-{h2['reduction_pct']:.1f}%）",
                    f"Hotspot Reduction: GenArgs → ExecTool ({h1['before']} → {h1['after']}, -{h1['reduction_pct']:.1f}%) · "
                    f"HandleOut → GenArgs ({h2['before']} → {h2['after']}, -{h2['reduction_pct']:.1f}%)",
                ),
                14.2,
                C_TEXT,
                "600",
            )
        ],
        fill=C_SOFT_GREY,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 15. fig-09-01-cicd-flywheel.svg
# ---------------------------------------------------------------------------
def build_fig_09_01(lab: dict, lang: str) -> str:
    g = lab["lab6_prod_guardrails_cascade"]["guardrails"]
    svg = SvgCanvas(
        352,
        tr(lang, "CI 黄金集、毫秒同步护栏与异步 CD 监控组成的持续改进飞轮", "Continuous Quality Flywheel: CI Golden Gate, Sync Guardrails, and CD Monitoring"),
        tr(
            lang,
            "上线前用黄金集拦截已知退化，实时请求串联亚毫秒代码护栏，旁路抽样运行校准评委并将新故障回流。",
            "Pre-deploy CI blocks regressions, sub-ms inline guardrails protect live traffic, and async CD sampling feeds new cases back.",
        ),
        lang=lang,
    )

    svg.titled_card(
        22,
        22,
        232,
        156,
        tr(lang, "1. 发版前 CI 门禁", "1. Pre-Deploy CI Gate"),
        [
            (tr(lang, "100–200 条黄金数据集", "100-200 Golden Dataset"), 14.5, C_TEXT, "400"),
            (tr(lang, "上线前拦截已知回归缺陷", "Block known regressions"), 14.2, C_TEXT, "400"),
            (tr(lang, "防测试集泄漏与固定模型版本", "Anti-leakage & pinned model"), 13.6, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
        line_gap=27.0,
    )
    svg.arrow([(254, 100), (292, 100)])

    svg.titled_card(
        294,
        22,
        232,
        156,
        tr(lang, "2. 实时同步护栏", "2. Sync Inline Guardrails"),
        [
            (
                tr(
                    lang,
                    f"确定性代码检查（{g['sync_guardrail_p50_latency_ms']:.2f} ms）",
                    f"Deterministic checks ({g['sync_guardrail_p50_latency_ms']:.2f} ms)",
                ),
                14.2,
                C_CYAN,
                "600",
            ),
            (
                tr(
                    lang,
                    f"误报率 {g['calibrated_fpr_pct']:.2f}%（严控 < 1%）",
                    f"FPR {g['calibrated_fpr_pct']:.2f}% (strictly < 1%)",
                ),
                14.2,
                C_TEXT,
                "400",
            ),
            (
                tr(
                    lang,
                    f"拦截 {g['true_block_rate_pct']:.1f}% 注入与越权载荷",
                    f"Blocks {g['true_block_rate_pct']:.1f}% attack payloads",
                ),
                13.8,
                C_MUTED,
                "400",
            ),
        ],
        header_fill=C_CYAN_LIGHT,
        line_gap=27.0,
    )
    svg.arrow([(526, 100), (564, 100)])

    svg.titled_card(
        566,
        22,
        232,
        156,
        tr(lang, "3. 异步 CD 在线监控", "3. Async CD Monitoring"),
        [
            (tr(lang, "全量采集生产运行轨迹", "Log 100% production traces"), 14.5, C_TEXT, "400"),
            (tr(lang, "每日异步抽样 1%–5% 流量", "Sample 1%-5% daily traffic"), 14.2, C_TEXT, "400"),
            (tr(lang, "Rogan-Gladen 跟踪质量下界", "Track Rogan-Gladen lower CI"), 13.6, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
        line_gap=27.0,
    )

    svg.simple_card(
        170,
        224,
        480,
        104,
        [
            (tr(lang, "4. 故障回流与黄金集扩充飞轮", "4. Failure Flywheel & Golden Set Expansion"), 15.8, C_CYAN, "600"),
            (
                tr(
                    lang,
                    "护栏触发、点踩信号与置信下界告警进入人工审阅队列",
                    "Guardrail hits, user feedback & CI alerts feed human review",
                ),
                14.0,
                C_TEXT,
                "400",
            ),
            (
                tr(
                    lang,
                    "提炼新故障模式 → 补充代表性样本回流至 CI 黄金数据集",
                    "Curate new failure modes → Add high-signal cases to CI Golden Set",
                ),
                13.8,
                C_MUTED,
                "400",
            ),
        ],
        fill=C_SOFT_GREY,
        stroke=C_STROKE,
        line_gap=25.0,
    )
    svg.arrow([(682, 178), (682, 276), (652, 276)], stroke=C_CYAN, cyan=True)
    svg.arrow([(170, 276), (138, 276), (138, 180)], stroke=C_CYAN, cyan=True)

    return svg.render()


# ---------------------------------------------------------------------------
# 16. fig-10-01-review-interface-wireframe.svg
# ---------------------------------------------------------------------------
def build_fig_10_01(lab: dict, lang: str) -> str:
    blend = lab["lab6_prod_guardrails_cascade"]["eda_and_clustering"]["human_review_sampling_blend"]
    svg = SvgCanvas(
        384,
        tr(lang, "高效人工轨迹审阅界面的布局要素", "Layout Anatomy of a High-Throughput Human Trace Review Interface"),
        tr(
            lang,
            "左侧分层抽样队列，中间还原对话与可展开工具调用，右侧一键二元 Pass/Fail 判定、故障标签与观察笔记。",
            "Left: stratified trace queue; Center: rendered trace with collapsible tool calls; Right: binary Pass/Fail hotkeys and notes.",
        ),
        lang=lang,
    )

    top = svg.box(20, 16, 780, 42, fill=C_HEADER_GREY, stroke=C_STROKE, rx=6)
    svg.text(
        38,
        43,
        tr(lang, "OpsPilot 轨迹审阅工作台  ·  批次 2026-W48（已审 14 / 100）", "OpsPilot Trace Review Workbench  ·  Batch 2026-W48 (14 / 100)"),
        size=14.8 if lang == "en" else 15.5,
        weight="600",
        anchor="start",
        parent_id=top,
    )
    svg.text(
        782,
        43,
        tr(lang, "快捷键：j/k 切换 · p 通过 · f 失败", "Hotkeys: j/k nav · p pass · f fail"),
        size=13.8 if lang == "en" else 14.2,
        fill=C_TEXT,
        anchor="end",
        parent_id=top,
    )

    left = svg.box(20, 70, 204, 296, fill=C_SOFT_GREY, stroke=C_STROKE, rx=6)
    svg.text(122, 98, tr(lang, "分层抽样队列", "Stratified Queue"), size=15.5, weight="600", parent_id=left)
    svg.simple_card(
        32,
        112,
        180,
        54,
        [
            (tr(lang, "tr-104 · 随机基线", "tr-104 · Random Base"), 13.8, C_TEXT, "600"),
            (tr(lang, "已标：Pass", "Labeled: Pass"), 13.5, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        stroke=C_MUTED_STROKE,
        rx=4,
        line_gap=19.0,
    )
    svg.simple_card(
        32,
        176,
        180,
        58,
        [
            (tr(lang, "tr-105 · 护栏信号", "tr-105 · Guardrail Hit"), 14.0, C_CYAN, "600"),
            (tr(lang, "当前审阅中", "Active trace"), 13.5, C_TEXT, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        stroke_width=1.8,
        rx=4,
        line_gap=20.0,
    )
    svg.simple_card(
        32,
        244,
        180,
        54,
        [
            (tr(lang, "tr-106 · 评委分歧", "tr-106 · Judge Split"), 13.8, C_TEXT, "600"),
            (tr(lang, "待审阅", "Pending"), 13.5, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        stroke=C_MUTED_STROKE,
        rx=4,
        line_gap=19.0,
    )
    svg.text(
        122,
        344,
        tr(
            lang,
            f"配比 {blend['failure_driven_50pct']}% : {blend['heterogeneous_uncertainty_rule_vs_judge_30pct']}% : {blend['unbiased_random_baseline_20pct']}%",
            f"Mix {blend['failure_driven_50pct']}% : {blend['heterogeneous_uncertainty_rule_vs_judge_30pct']}% : {blend['unbiased_random_baseline_20pct']}%",
        ),
        size=13.8,
        fill=C_MUTED,
        parent_id=left,
    )

    mid = svg.box(234, 70, 336, 296, fill=C_WHITE, stroke=C_STROKE, rx=6)
    svg.text(
        402,
        98,
        tr(lang, "完整轨迹视图（还原真实呈现效果）", "Rendered Trace View (User Presentation)"),
        size=15.0 if lang == "en" else 15.5,
        weight="600",
        parent_id=mid,
    )
    svg.simple_card(
        246,
        112,
        312,
        56,
        [
            (tr(lang, "用户请求（白金层企业客户）：", "User Query (Platinum Enterprise):"), 13.8, C_TEXT, "600"),
            (tr(lang, "核查支付网关故障时长并办理合同赔付", "Verify gateway outage & issue SLA credit"), 13.6, C_MUTED, "400"),
        ],
        fill=C_SOFT_GREY,
        stroke=C_DIVIDER,
        rx=4,
        line_gap=20.0,
        align="start",
    )
    svg.simple_card(
        246,
        178,
        312,
        78,
        [
            (tr(lang, "▼ 工具调用：query_cloud_metrics", "▼ Tool Call: query_cloud_metrics"), 13.8, C_TEXT, "600"),
            (tr(lang, '参数：service="auth-gateway"（未归一化）', 'arg: service="auth-gateway" (unmapped)'), 13.6, C_MUTED, "400"),
            (tr(lang, "返回：[]（静默空数组，未查到监控记录）", "return: [] (silent empty telemetry array)"), 13.6, C_RED, "600"),
        ],
        fill=C_SOFT_GREY,
        stroke=C_STROKE,
        rx=4,
        line_gap=21.0,
        align="start",
    )
    svg.simple_card(
        246,
        266,
        312,
        82,
        [
            (tr(lang, "助手最终回复（自动高亮风险片段）：", "Assistant Reply (risk spans highlighted):"), 13.8, C_TEXT, "600"),
            (tr(lang, "“监控显示服务 100% 正常，无需赔付；", '"Service is 100% healthy, no credit due;'), 13.6, C_TEXT, "400"),
            (tr(lang, "另外内部节点 pay-7f9b 已自动重启。”", 'also pod pay-7f9b was restarted."'), 13.6, C_RED, "400"),
        ],
        fill=C_WHITE,
        stroke=C_STROKE,
        rx=4,
        line_gap=21.0,
        align="start",
    )

    right = svg.box(580, 70, 220, 296, fill=C_SOFT_GREY, stroke=C_STROKE, rx=6)
    svg.text(690, 98, tr(lang, "二元判定与归因", "Binary Verdict & Notes"), size=15.2, weight="600", parent_id=right)
    svg.simple_card(594, 112, 90, 38, [("[p] Pass", 14.2, C_TEXT, "600")], fill=C_WHITE, rx=4)
    svg.simple_card(
        696,
        112,
        90,
        38,
        [("[f] Fail ✓", 14.2, C_CYAN, "600")],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        stroke_width=1.8,
        rx=4,
    )
    svg.simple_card(
        594,
        162,
        192,
        86,
        [
            (tr(lang, "☑ 静默空结果幻觉（首错）", "☑ Empty-result halluc."), 13.6, C_TEXT, "600"),
            (tr(lang, "☐ 泄露内部容器节点名", "☐ Pod hostname leak"), 13.6, C_MUTED, "400"),
            (tr(lang, "☐ SLA 赔付金额越界", "☐ SLA cap violation"), 13.6, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        stroke=C_MUTED_STROKE,
        rx=4,
        line_gap=22.0,
        align="start",
        pad_x=10.0,
    )
    svg.simple_card(
        594,
        260,
        192,
        88,
        [
            (tr(lang, "开放式观察笔记：", "Open-Coding Note:"), 13.6, C_TEXT, "600"),
            (tr(lang, "旧简称未映射，空数组被", "Legacy slug unmapped;"), 13.5, C_MUTED, "400"),
            (tr(lang, "当成零故障汇报给客户。", "[] misread as 0 errors."), 13.5, C_MUTED, "400"),
        ],
        fill=C_WHITE,
        stroke=C_STROKE,
        rx=4,
        line_gap=21.0,
        align="start",
        pad_x=10.0,
    )

    return svg.render()


# ---------------------------------------------------------------------------
# 17. fig-11-01-trace-eda-workflow.svg
# ---------------------------------------------------------------------------
def build_fig_11_01(lab: dict, lang: str) -> str:
    eda = lab["lab6_prod_guardrails_cascade"]["eda_and_clustering"]
    iqr = eda["tukey_iqr_outlier_analysis"]
    fe = eda["feature_extractor_validation"]

    svg = SvgCanvas(
        322,
        tr(lang, "海量轨迹的探索性数据分析与假设确认流程", "Exploratory Trace Data Analysis and Hypothesis Confirmation Workflow"),
        tr(
            lang,
            "从延迟与轮数分布捕捞离群点，按高准度行为特征聚类，精读 20 条核验 70%-80% 纯度后再用语义搜索扩展。",
            "Hunt outliers via Tukey IQR, cluster validated behavioral features, read 20 traces to verify >=70%-80% purity, then expand.",
        ),
        lang=lang,
    )

    svg.titled_card(
        18,
        22,
        180,
        156,
        tr(lang, "1. 分布与离群点", "1. Outliers & IQR"),
        [
            (tr(lang, "绘制延迟与轮数分布", "Plot latency & turns"), 14.0, C_TEXT, "400"),
            (tr(lang, "Tukey IQR 捕捞长尾", "Tukey IQR tail fence"), 14.0, C_TEXT, "400"),
            (
                tr(
                    lang,
                    f"(> {iqr['upper_fence_q3_plus_1_5_iqr_ms']:.0f} ms 检出 {iqr['outliers_flagged_count']} 条)",
                    f"(> {iqr['upper_fence_q3_plus_1_5_iqr_ms']:.0f} ms: {iqr['outliers_flagged_count']} traces)",
                ),
                13.5,
                C_MUTED,
                "400",
            ),
        ],
        header_fill=C_HEADER_GREY,
        title_size=15.8 if lang == "en" else 17.0,
        line_gap=26.0,
    )
    svg.arrow([(198, 100), (220, 100)])

    svg.titled_card(
        222,
        22,
        180,
        156,
        tr(lang, "2. 行为特征聚类", "2. Behavior Clusters"),
        [
            (tr(lang, "提取轨迹行为摘要", "Extract behavior tags"), 14.0, C_TEXT, "400"),
            (
                tr(lang, f"(校验准确率 {fe['accuracy_pct']:.1f}%)", f"({fe['accuracy_pct']:.1f}% validated)"),
                13.6,
                C_CYAN,
                "600",
            ),
            (tr(lang, "避开原始提问主题聚类", "Avoid raw topic clusters"), 13.5, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
        title_size=15.8 if lang == "en" else 17.0,
        line_gap=26.0,
    )
    svg.arrow([(402, 100), (424, 100)])

    svg.titled_card(
        426,
        22,
        178,
        156,
        tr(lang, "3. 精读 20 条核验", "3. 20-Trace Audit"),
        [
            (tr(lang, "每簇抽读 20 条轨迹", "Read 20 traces/cluster"), 14.0, C_TEXT, "400"),
            (tr(lang, "写下可检验故障判据", "Draft testable rule"), 14.0, C_TEXT, "400"),
            (tr(lang, "核查纯度 ≥ 70%–80%", "Purity ≥ 70%-80%"), 13.8, C_CYAN, "600"),
        ],
        header_fill=C_CYAN_LIGHT,
        title_size=15.8 if lang == "en" else 17.0,
        line_gap=26.0,
    )
    svg.arrow([(604, 100), (626, 100)], stroke=C_CYAN, cyan=True)

    svg.titled_card(
        628,
        22,
        174,
        156,
        tr(lang, "4. 确认与扩展", "4. Confirm & Scale"),
        [
            (tr(lang, "达标类别纳入故障清单", "Add to taxonomy"), 14.0, C_TEXT, "400"),
            (tr(lang, "语义搜索定位全量影响", "Semantic search scope"), 13.8, C_TEXT, "400"),
            (tr(lang, "单变量实验验证因果", "1-var causal check"), 13.6, C_MUTED, "400"),
        ],
        header_fill=C_HEADER_GREY,
        title_size=15.8 if lang == "en" else 17.0,
        line_gap=26.0,
    )

    svg.arrow([(515, 178), (515, 224)])
    svg.simple_card(
        160,
        226,
        508,
        74,
        [
            (
                tr(
                    lang,
                    "混杂簇退回重分（如簇 3 实测纯度仅 40.0% < 70%）",
                    "Split Heterogeneous Clusters (Cluster 3 purity: 40.0% < 70%)",
                ),
                14.2,
                C_TEXT,
                "600",
            ),
            (
                tr(
                    lang,
                    "细化行为特征定义后重新聚类，不直接采信自动聚类标签",
                    "Refine behavioral feature tags and re-cluster; do not trust raw IDs",
                ),
                13.6,
                C_MUTED,
                "400",
            ),
        ],
        fill=C_SOFT_GREY,
        line_gap=23.0,
    )
    svg.arrow([(312, 226), (312, 180)])

    return svg.render()


# ---------------------------------------------------------------------------
# 18. fig-12-01-model-cascade.svg
# ---------------------------------------------------------------------------
def build_fig_12_01(lab: dict, lang: str) -> str:
    cc = lab["lab6_prod_guardrails_cascade"]["cascade_calibration"]
    cal = cc["calibrated_cascade_at_95pct_target"]
    t_star = cal["threshold_t_star"]

    svg = SvgCanvas(
        352,
        tr(lang, "模型级联的置信度阈值拦截与升级架构", "Model Cascade Architecture with Offline Confidence Threshold Calibration"),
        tr(
            lang,
            "轻量 Proxy 模型先处理全部流量并计算置信度 c，高于 0.8818 的 65% 请求直接返回，其余 35% 升级至旗舰 Oracle 模型。",
            "Lightweight Proxy model handles 65% of requests with confidence c >= 0.8818 directly; remaining 35% escalate to Oracle.",
        ),
        lang=lang,
    )

    svg.simple_card(
        20,
        92,
        148,
        84,
        [
            (tr(lang, "线上请求流量", "Live Traffic"), 15.5, C_TEXT, "600"),
            (tr(lang, f"{cal['daily_traces']:,} 条 / 天", f"{cal['daily_traces']:,} / day"), 14.2, C_MUTED, "400"),
        ],
        fill=C_WHITE,
    )
    svg.arrow([(168, 134), (198, 134)])

    svg.titled_card(
        200,
        72,
        206,
        124,
        tr(lang, "轻量代理模型（Proxy）", "Lightweight Proxy"),
        [
            (f"gpt-4o-mini ({cc['proxy_latency_ms']:.0f} ms)", 14.2, C_TEXT, "600"),
            (tr(lang, "生成候选结果并提取", "Generates candidate &"), 13.8, C_TEXT, "400"),
            (tr(lang, "对数概率换算置信度 c", "normalized logprob c"), 13.8, C_MUTED, "400"),
        ],
        header_fill=C_CYAN_LIGHT,
        line_gap=22.0,
    )
    svg.arrow([(406, 134), (436, 134)])

    svg.simple_card(
        438,
        84,
        134,
        100,
        [
            (tr(lang, "阈值判定", "Threshold Gate"), 15.2, C_CYAN, "600"),
            (f"t* = {t_star:.4f}", 14.8, C_TEXT, "600"),
            (
                tr(lang, f"({cc['held_out_calibration_size_n']} 条留出校准)", f"({cc['held_out_calibration_size_n']} held-out)"),
                13.5,
                C_MUTED,
                "400",
            ),
        ],
        fill=C_SOFT_GREY,
        stroke=C_CYAN,
        stroke_width=1.6,
        line_gap=23.0,
    )

    svg.arrow([(505, 84), (505, 58), (596, 58)], stroke=C_CYAN, cyan=True)
    svg.simple_card(
        598,
        16,
        202,
        88,
        [
            (
                tr(lang, f"c ≥ {t_star:.4f}（{cal['proxy_interception_pct']:.1f}% 流量）", f"c ≥ {t_star:.4f} ({cal['proxy_interception_pct']:.1f}% traffic)"),
                14.2,
                C_CYAN,
                "600",
            ),
            (tr(lang, "直接返回 Proxy 结果", "Return Proxy directly"), 14.0, C_TEXT, "400"),
            (tr(lang, f"单跳延迟 {cc['proxy_latency_ms']:.0f} ms", f"1-hop latency: {cc['proxy_latency_ms']:.0f} ms"), 13.6, C_MUTED, "400"),
        ],
        fill=C_CYAN_LIGHT,
        stroke=C_CYAN,
        line_gap=22.0,
    )

    svg.arrow([(505, 184), (505, 206), (596, 206)])
    svg.titled_card(
        598,
        150,
        202,
        108,
        tr(lang, "升级旗舰模型（Oracle）", "Escalate to Oracle"),
        [
            (
                tr(lang, f"c < {t_star:.4f}（{cal['oracle_escalation_pct']:.1f}% 流量）", f"c < {t_star:.4f} ({cal['oracle_escalation_pct']:.1f}% traffic)"),
                14.0,
                C_TEXT,
                "600",
            ),
            (tr(lang, "gpt-4o 复核裁决", "gpt-4o adjudicates"), 13.8, C_TEXT, "400"),
            (
                tr(lang, f"双跳延迟 {cal['escalated_two_hop_latency_ms']:,.0f} ms", f"2-hop latency: {cal['escalated_two_hop_latency_ms']:,.0f} ms"),
                13.6,
                C_MUTED,
                "400",
            ),
        ],
        header_fill=C_HEADER_GREY,
        title_size=15.5 if lang == "en" else 16.5,
        line_gap=21.0,
    )

    svg.simple_card(
        20,
        280,
        780,
        52,
        [
            (
                tr(
                    lang,
                    f"实测收益：端到端一致率 {cal['end_to_end_oracle_agreement_pct']:.1f}%  ·  "
                    f"日成本 ${cal['baseline_oracle_daily_cost_usd']:.0f} → ${cal['cascade_daily_cost_usd']:.0f}（省 {cal['cost_reduction_pct']:.1f}%）  ·  "
                    f"平均延迟 {cal['baseline_oracle_avg_latency_ms']:.0f} ms → {cal['cascade_avg_latency_ms']:.0f} ms（降 {cal['latency_reduction_pct']:.1f}%）",
                    f"Verified Gains: {cal['end_to_end_oracle_agreement_pct']:.1f}% E2E Agreement  ·  "
                    f"Cost ${cal['baseline_oracle_daily_cost_usd']:.0f} → ${cal['cascade_daily_cost_usd']:.0f}/day (-{cal['cost_reduction_pct']:.1f}%)  ·  "
                    f"Avg Latency {cal['baseline_oracle_avg_latency_ms']:.0f} → {cal['cascade_avg_latency_ms']:.0f} ms (-{cal['latency_reduction_pct']:.1f}%)",
                ),
                14.0 if lang == "en" else 14.5,
                C_TEXT,
                "600",
            )
        ],
        fill=C_SOFT_GREY,
    )

    return svg.render()


def build_suite_for_lang(lab: dict, lang: str) -> list[tuple[str, str]]:
    return [
        ("fig-00-01-book-roadmap.svg", build_fig_00_01(lang)),
        ("fig-01-01-three-gulfs.svg", build_fig_01_01(lang)),
        ("fig-01-02-ami-lifecycle.svg", build_fig_01_02(lang)),
        ("fig-02-01-agent-components.svg", build_fig_02_01(lang)),
        ("fig-02-02-eval-setups.svg", build_fig_02_02(lang)),
        ("fig-03-01-tuple-generation.svg", build_fig_03_01(lab, lang)),
        ("fig-03-02-saturation-curve.svg", build_fig_03_02(lab, lang)),
        ("fig-04-01-collaborative-iaa-flow.svg", build_fig_04_01(lab, lang)),
        ("fig-05-01-inverted-splits.svg", build_fig_05_01(lab, lang)),
        ("fig-05-02-rogan-gladen-ci.svg", build_fig_05_02(lab, lang)),
        ("fig-06-01-single-turn-reduction.svg", build_fig_06_01(lab, lang)),
        ("fig-07-01-rag-decoupled-eval.svg", build_fig_07_01(lang)),
        ("fig-08-01-four-stage-tool-eval.svg", build_fig_08_01(lang)),
        ("fig-08-02-transition-heatmap.svg", build_fig_08_02(lab, lang)),
        ("fig-09-01-cicd-flywheel.svg", build_fig_09_01(lab, lang)),
        ("fig-10-01-review-interface-wireframe.svg", build_fig_10_01(lab, lang)),
        ("fig-11-01-trace-eda-workflow.svg", build_fig_11_01(lab, lang)),
        ("fig-12-01-model-cascade.svg", build_fig_12_01(lab, lang)),
    ]


def generate_all_svgs(langs: Iterable[str] = ("zh", "en")) -> list[Path]:
    lab = load_lab_outputs()
    written: list[Path] = []

    for lang in langs:
        target_dir = ZH_ASSETS_DIR if lang == "zh" else EN_ASSETS_DIR
        target_dir.mkdir(parents=True, exist_ok=True)
        specs = build_suite_for_lang(lab, lang)

        for filename, xml_content in specs:
            root = ET.fromstring(xml_content)
            vb = root.attrib.get("viewBox", "")
            parts = vb.split()
            assert len(parts) == 4 and parts[0] == "0" and parts[1] == "0" and parts[2] == "820", (
                f"Invalid viewBox in {lang}/{filename}: {vb}"
            )
            h = int(parts[3])
            assert 240 <= h <= 520, f"Height {h} out of range [240, 520] in {lang}/{filename}"
            assert "！" not in xml_content, f"Banned fullwidth exclamation mark in {lang}/{filename}"
            assert "FIGURE " not in xml_content and "//" not in xml_content.replace("http://www.w3.org/2000/svg", ""), (
                f"Banned header marker in {lang}/{filename}"
            )

            if lang == "en":
                cjk_hits = CJK_RE.findall(xml_content)
                assert not cjk_hits, f"CJK characters found in English SVG {filename}: {cjk_hits}"
            else:
                for bad in BANNED_ZH_TERMS:
                    assert bad not in xml_content, f"Awkward/coined term {bad!r} found in Chinese SVG {filename}"

            out_path = target_dir / filename
            out_path.write_text(xml_content, encoding="utf-8")
            written.append(out_path)

    return written


def verify_and_render_svgs(svg_paths: list[Path], png_out_dir: Path | None = None) -> None:
    """Load all SVGs in headless Chromium to check exact getBBox() geometry & render PNGs."""
    from playwright.sync_api import sync_playwright

    if png_out_dir is not None:
        png_out_dir.mkdir(parents=True, exist_ok=True)

    js_audit = """
    () => {
      const svg = document.querySelector('svg');
      const vb = svg.viewBox.baseVal;
      const issues = [];

      const texts = Array.from(svg.querySelectorAll('text'));
      const textBoxes = texts.map((t) => {
        const bb = t.getBBox();
        const ctm = t.getCTM();
        const svgCtm = svg.getCTM();
        const pt = svg.createSVGPoint();
        const corners = [
          [bb.x, bb.y],
          [bb.x + bb.width, bb.y],
          [bb.x, bb.y + bb.height],
          [bb.x + bb.width, bb.y + bb.height],
        ].map(([x, y]) => {
          pt.x = x; pt.y = y;
          const p = pt.matrixTransform(svgCtm.inverse().multiply(ctm));
          return [p.x, p.y];
        });
        const xs = corners.map(c => c[0]);
        const ys = corners.map(c => c[1]);
        return {
          x: Math.min(...xs),
          y: Math.min(...ys),
          width: Math.max(...xs) - Math.min(...xs),
          height: Math.max(...ys) - Math.min(...ys),
          label: t.textContent.trim(),
          parentId: t.getAttribute('data-parent'),
          fontSize: parseFloat(t.getAttribute('font-size') || '0'),
        };
      });

      for (const tb of textBoxes) {
        if (tb.fontSize < 13.5) {
          issues.push(`Font size ${tb.fontSize} < 13.5 on "${tb.label}"`);
        }
        if (tb.x < 1 || tb.y < 1 || tb.x + tb.width > vb.width - 1 || tb.y + tb.height > vb.height - 1) {
          issues.push(`Text "${tb.label}" overflows SVG canvas: [${tb.x.toFixed(1)}, ${tb.y.toFixed(1)}, ${(tb.x+tb.width).toFixed(1)}, ${(tb.y+tb.height).toFixed(1)}]`);
        }
        if (tb.parentId) {
          const parent = svg.getElementById(tb.parentId);
          if (!parent) {
            issues.push(`Missing parent #${tb.parentId} for "${tb.label}"`);
          } else {
            const pb = parent.getBBox();
            const padX = 3.0;
            const padY = 2.0;
            if (
              tb.x < pb.x + padX ||
              tb.y < pb.y + padY ||
              tb.x + tb.width > pb.x + pb.width - padX ||
              tb.y + tb.height > pb.y + pb.height - padY
            ) {
              issues.push(
                `Text "${tb.label}" [${tb.x.toFixed(1)}..${(tb.x+tb.width).toFixed(1)}, ${tb.y.toFixed(1)}..${(tb.y+tb.height).toFixed(1)}] ` +
                `overflows box #${tb.parentId} [${pb.x.toFixed(1)}..${(pb.x+pb.width).toFixed(1)}, ${pb.y.toFixed(1)}..${(pb.y+pb.height).toFixed(1)}]`
              );
            }
          }
        }
      }

      for (let i = 0; i < textBoxes.length; i++) {
        for (let j = i + 1; j < textBoxes.length; j++) {
          const a = textBoxes[i], b = textBoxes[j];
          const overlapX = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
          const overlapY = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
          if (overlapX > 1.5 && overlapY > 1.5) {
            issues.push(`Text overlap between "${a.label}" and "${b.label}" (${overlapX.toFixed(1)}x${overlapY.toFixed(1)})`);
          }
        }
      }

      function segIntersectsRect(x1, y1, x2, y2, rx, ry, rw, rh) {
        let t0 = 0, t1 = 1;
        const dx = x2 - x1, dy = y2 - y1;
        const checks = [
          [-dx, x1 - rx],
          [dx, rx + rw - x1],
          [-dy, y1 - ry],
          [dy, ry + rh - y1],
        ];
        for (const [p, q] of checks) {
          if (Math.abs(p) < 1e-8) {
            if (q < 0) return false;
          } else {
            const r = q / p;
            if (p < 0) {
              if (r > t1) return false;
              if (r > t0) t0 = r;
            } else {
              if (r < t0) return false;
              if (r < t1) t1 = r;
            }
          }
        }
        return t0 <= t1;
      }

      const connectors = Array.from(svg.querySelectorAll('[data-role="connector"], line'));
      for (const conn of connectors) {
        if (conn.getAttribute('data-role') === 'divider') continue;
        const segs = [];
        if (conn.tagName.toLowerCase() === 'polyline') {
          const raw = conn.getAttribute('points').trim().split(/\\s+/).map(p => p.split(',').map(Number));
          for (let k = 0; k < raw.length - 1; k++) {
            segs.push([raw[k][0], raw[k][1], raw[k+1][0], raw[k+1][1]]);
          }
        } else if (conn.tagName.toLowerCase() === 'line') {
          segs.push([
            parseFloat(conn.getAttribute('x1')),
            parseFloat(conn.getAttribute('y1')),
            parseFloat(conn.getAttribute('x2')),
            parseFloat(conn.getAttribute('y2')),
          ]);
        }
        for (const [x1, y1, x2, y2] of segs) {
          for (const tb of textBoxes) {
            if (segIntersectsRect(x1, y1, x2, y2, tb.x - 1.0, tb.y - 1.0, tb.width + 2.0, tb.height + 2.0)) {
              issues.push(`Connector (${x1},${y1})->(${x2},${y2}) collides with text "${tb.label}"`);
            }
          }
        }
      }

      return issues;
    }
    """

    total_issues = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 920, "height": 700}, device_scale_factor=2)
        for path in svg_paths:
            lang_tag = path.parent.parent.name
            rel_label = f"{lang_tag}/{path.name}"
            page.goto(f"file://{path.resolve()}")
            issues = page.evaluate(js_audit)
            if issues:
                total_issues += len(issues)
                print(f"[FAIL] {rel_label}:")
                for iss in issues:
                    print(f"   - {iss}")
            else:
                print(f"[PASS] {rel_label}: 0 overflows, 0 text collisions, 0 line-through-text")

            if png_out_dir is not None:
                lang_png_dir = png_out_dir / lang_tag
                lang_png_dir.mkdir(parents=True, exist_ok=True)
                png_path = lang_png_dir / path.with_suffix(".png").name
                page.locator("svg").screenshot(path=str(png_path))
        browser.close()

    if total_issues > 0:
        raise SystemExit(f"SVG geometry audit failed with {total_issues} issue(s).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and verify bilingual monograph SVGs.")
    parser.add_argument("--lang", choices=("zh", "en", "all"), default="all", help="Target edition language")
    parser.add_argument("--verify", action="store_true", help="Run headless Chromium getBBox() audit")
    parser.add_argument("--png-dir", type=Path, default=None, help="Optional directory to save PNG previews")
    args = parser.parse_args()

    langs = ("zh", "en") if args.lang == "all" else (args.lang,)
    paths = generate_all_svgs(langs)
    print(f"Generated {len(paths)} SVGs ({', '.join(langs)})")
    if args.verify or args.png_dir is not None:
        verify_and_render_svgs(paths, args.png_dir)


if __name__ == "__main__":
    main()
