"""Dedicated Native EPUB 3.0 Builder for AI Agent Evaluation Engineering (zh-CN & en).

Generates dist/{zh,en}/AI_Agent_Evaluation_Architect_Handbook_{zh,en}.epub
(ElegantBook Cyan #008B8B):
- First ZIP entry `mimetype` stored uncompressed (ZIP_STORED)
- META-INF/container.xml, EPUB/content.opf, EPUB/nav.xhtml, EPUB/toc.ncx
- EPUB/styles/stylesheet.css with literal hex fallbacks before every var()
- EPUB/media/cover.png + EPUB/media/fig-*.svg
- Strict XML-well-formed XHTML5 + MathML chapters verified via ElementTree
"""

from __future__ import annotations

from datetime import datetime, timezone
import html
import html.entities
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
from typing import Any
import uuid
import xml.etree.ElementTree as ET
import zipfile


EPUB_STYLESHEET = """/* ==========================================================================
   AI Agent Evaluation Engineering — EPUB 3.0 Stylesheet (ElegantBook Cyan)
   Includes literal hex fallbacks before every var() for Kindle/EPUB2 readers.
   ========================================================================== */

:root {
  color-scheme: light dark;
  --accent: #008b8b;
  --accent-light: #e0f2f2;
  --code-bg: #f6f8fa;
  --inline-code-bg: #f3f4f6;
  --code-text: #1f2328;
  --border: #d0d7de;
  --muted: #57606a;
}

@media (prefers-color-scheme: dark) {
  :root {
    --accent: #2dd4bf;
    --accent-light: #162b2b;
    --code-bg: #161b22;
    --inline-code-bg: #21262d;
    --code-text: #e6edf3;
    --border: #30363d;
    --muted: #8b949e;
  }
}

body {
  font-family: system-ui, -apple-system, "PingFang SC", "Noto Sans CJK SC", "Source Han Sans SC", sans-serif;
  line-height: 1.76;
  orphans: 2;
  widows: 2;
  text-align: left;
}

html[lang="en"] body {
  font-family: "Iowan Old Style", "Palatino Linotype", "Liberation Serif", Georgia, serif;
  line-height: 1.66;
}

html[lang="en"] h1,
html[lang="en"] h2,
html[lang="en"] h3,
html[lang="en"] h4,
html[lang="en"] th,
html[lang="en"] figcaption,
html[lang="en"] blockquote.callout-roadmap {
  font-family: system-ui, -apple-system, "Inter", sans-serif;
}

p {
  margin: 0 0 0.8em 0;
}

h1, h2, h3, h4 {
  line-height: 1.34;
  break-after: avoid;
  font-weight: 600;
}

h1 {
  font-size: 1.82em;
  margin: 1.6em 0 1.15em 0;
  padding-bottom: 0.4em;
  border-bottom: 2px solid #008b8b;
  border-bottom: 2px solid var(--accent);
  color: #008b8b;
  color: var(--accent);
  text-align: center;
  letter-spacing: 0.02em;
}

h1:first-of-type {
  margin-top: 0.6em;
}

h2 {
  font-size: 1.38em;
  margin: 1.9em 0 0.78em 0;
  padding-bottom: 0.25em;
  border-bottom: 1px solid #d0d7de;
  border-bottom: 1px solid var(--border);
}

h3 {
  font-size: 1.16em;
  margin: 1.5em 0 0.58em 0;
  color: #008b8b;
  color: var(--accent);
  padding-left: 0.45em;
}

h4 {
  font-size: 1.04em;
  margin: 1.25em 0 0.48em 0;
  color: #57606a;
  color: var(--muted);
}

.section-header-number {
  font-size: 0.72em;
  font-weight: 400;
  color: #57606a;
  color: var(--muted);
  margin-right: 0.4em;
  letter-spacing: 0.05em;
}

h1 .section-header-number {
  font-size: 0.52em;
  display: block;
  margin-bottom: 0.38em;
  letter-spacing: 0.2em;
}

.part-banner {
  margin: 0.5em 0 1.4em 0;
  padding: 0.7em 1em;
  text-align: center;
  border-top: 1px solid #d0d7de;
  border-bottom: 1px solid #d0d7de;
  color: #57606a;
  color: var(--muted);
  font-size: 0.9em;
  letter-spacing: 0.08em;
}

a {
  color: #008b8b;
  color: var(--accent);
  text-decoration: none;
}

img, svg {
  display: block;
  height: auto;
  margin: 1.1em auto;
  max-width: 100%;
}

figure {
  margin: 1.45em 0;
  break-inside: avoid;
  text-align: center;
}

figcaption {
  color: #57606a;
  color: var(--muted);
  font-size: 0.88em;
  text-align: center;
  margin-top: 0.5em;
}

code {
  font-family: "JetBrains Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace;
  font-size: 0.88em;
}

p code, li code, td code, th code, blockquote code, figcaption code {
  background: #f3f4f6;
  background: var(--inline-code-bg);
  color: #1f2328;
  color: var(--code-text);
  padding: 0.1em 0.32em;
  border-radius: 0.25em;
  border: none;
  word-break: break-word;
}

pre {
  background: #f6f8fa;
  background: var(--code-bg);
  color: #1f2328;
  color: var(--code-text);
  padding: 0.88em 1em;
  margin: 1em 0;
  border-radius: 0.38em;
  border: 1px solid #d0d7de;
  border: 1px solid var(--border);
  font-size: 0.84em;
  line-height: 1.52;
  white-space: pre-wrap;
  word-wrap: break-word;
  overflow-wrap: anywhere;
}

pre code {
  background: transparent;
  padding: 0;
  border-radius: 0;
  font-size: 1em;
  white-space: pre-wrap;
}

@media screen {
  pre, .highlight {
    overflow: visible !important;
    white-space: pre-wrap !important;
  }
}

.highlight .k, .highlight .kd, .highlight .kn, .highlight .kp, .highlight .kr { color: #0550ae; font-weight: 600; }
.highlight .nb, .highlight .bp { color: #006b6b; }
.highlight .nf, .highlight .fm { color: #6639ba; }
.highlight .nc, .highlight .nn { color: #0550ae; font-weight: 600; }
.highlight .s, .highlight .s1, .highlight .s2, .highlight .sb, .highlight .sc, .highlight .sd { color: #0a3069; }
.highlight .mi, .highlight .mf, .highlight .mh, .highlight .mo { color: #953800; }
.highlight .c, .highlight .c1, .highlight .cm, .highlight .ch, .highlight .cs { color: #6e7781; font-style: italic; }

p.table-caption {
  font-size: 0.9em;
  font-weight: 600;
  text-align: center;
  margin: 1.2em 0 0.4em 0;
  break-after: avoid;
}

table {
  border-collapse: collapse;
  width: 100%;
  font-size: 0.88em;
  margin: 0.4em 0 1.2em 0;
}

th, td {
  border: 1px solid #d0d7de;
  border: 1px solid var(--border);
  padding: 0.42em 0.68em;
  vertical-align: top;
  text-align: left;
}

th {
  background: #e0f2f2;
  background: var(--accent-light);
  font-weight: 600;
}

tbody tr:nth-child(even) {
  background: rgba(0, 0, 0, 0.02);
}

blockquote {
  margin: 1.2em 0;
  padding: 0.82em 1.15em;
  border-left: 0.3em solid #008b8b;
  border-left: 0.3em solid var(--accent);
  background: #edf7f7;
  background: var(--accent-light);
  border-radius: 0 0.38em 0.38em 0;
  font-style: normal;
}

blockquote.callout-roadmap {
  background: #f4fafa;
  background: var(--accent-light);
  border: 1px solid #c5e0e0;
  border: 1px solid var(--border);
  border-top: 3px solid #008b8b;
  border-top: 3px solid var(--accent);
  border-radius: 0.4em;
  padding: 0.88em 1.18em;
  font-size: 0.94em;
}

blockquote.callout-insight {
  background: #f2f5f9;
  border: 1px solid #dbe3ee;
  border: 1px solid var(--border);
  border-left: 0.3em solid #16325c;
  border-radius: 0 0.38em 0.38em 0;
}

@media (prefers-color-scheme: dark) {
  blockquote.callout-insight {
    background: #151d28;
    border-left-color: #60a5fa;
  }
}

blockquote.callout-practice {
  background: #e7f4f4;
  background: var(--accent-light);
  border: 1px solid #c2dfdf;
  border: 1px solid var(--border);
  border-left: 0.3em solid #008b8b;
  border-left: 0.3em solid var(--accent);
  border-radius: 0 0.38em 0.38em 0;
}

blockquote p {
  margin: 0.38em 0;
}

blockquote ul, blockquote ol {
  margin: 0.32em 0 0.42em 0;
  padding-left: 1.4em;
}

blockquote li {
  margin: 0.18em 0;
}

blockquote p:first-child { margin-top: 0; }
blockquote p:last-child, blockquote ul:last-child, blockquote ol:last-child { margin-bottom: 0; }

blockquote p.callout-ref {
  margin-top: 0.55em;
  padding-top: 0.42em;
  border-top: 1px dashed #99cfcf;
  font-size: 0.88em;
  color: #57606a;
  color: var(--muted);
  font-style: normal;
}

ul, ol {
  margin: 0.5em 0 0.85em 0;
  padding-left: 1.5em;
}

li {
  margin: 0.25em 0;
}

hr {
  border: none;
  border-top: 1px solid #d0d7de;
  border-top: 1px solid var(--border);
  margin: 1.8em 0;
}

math {
  font-family: "TeX Gyre Termes Math", "TeX Gyre Schola Math", "TeX Gyre Pagella Math", "STIX Two Math", "Cambria Math", "Latin Modern Math", "Noto Sans CJK SC", math;
  line-height: 1.2;
}

math[display="inline"] {
  padding: 0 0.08em;
}

.math-nowrap {
  white-space: nowrap;
}

.math-display {
  margin: 1.1em 0 1.2em 0;
  padding: 0.78em 1.1em;
  background: #f8fbfb;
  border: 1px solid #d7e7e7;
  border: 1px solid var(--border);
  border-left: 0.3em solid #008b8b;
  border-left: 0.3em solid var(--accent);
  border-radius: 0 0.38em 0.38em 0;
  text-align: center;
  overflow-x: auto;
}

@media (prefers-color-scheme: dark) {
  .math-display {
    background: #142123;
  }
}

nav#toc ol {
  list-style: none;
  padding-left: 1.1em;
  margin: 0.3em 0;
}

nav#toc > ol {
  padding-left: 0;
}

nav#toc li.chapter-group {
  margin: 1.2em 0;
}

nav#toc li.chapter-group > a {
  font-weight: 600;
  color: #008b8b;
  color: var(--accent);
}

body#cover {
  margin: 0;
  padding: 0;
  height: 100%;
  background: transparent;
}

#cover-image {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  text-align: center;
}

#cover-image svg {
  margin: 0;
  padding: 0;
  width: 100%;
  height: 100%;
  display: block;
}
"""

XML_SAFE_ENTITIES = {"amp", "lt", "gt", "quot", "apos"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


def _replace_html_entities_for_xml(xml_str: str) -> str:
    """Convert HTML5 named entities (like &nbsp;, &mdash;, &times;) into literal UTF-8 chars for strict XML."""
    def _repl(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in XML_SAFE_ENTITIES:
            return match.group(0)
        codepoint = html.entities.name2codepoint.get(name)
        if codepoint is not None:
            return chr(codepoint)
        # Try html.unescape with semicolon
        unesc = html.unescape(f"&{name};")
        if unesc != f"&{name};":
            return unesc
        return match.group(0)

    return re.sub(r"&([A-Za-z][A-Za-z0-9]+);", _repl, xml_str)


def html_fragment_to_xhtml_body(fragment_html: str) -> tuple[str, bool]:
    """Convert an HTML fragment into strict XML-well-formed XHTML body content and report if MathML is present."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(f"<div id='__root__'>{fragment_html}</div>", "html.parser")
    root = soup.find("div", id="__root__")
    assert root is not None

    # Rewrite asset image paths `assets/fig-*.svg` -> `../media/fig-*.svg`
    for img in root.find_all("img"):
        src = img.get("src", "")
        if "assets/" in src:
            fname = src.split("assets/")[-1]
            img["src"] = f"../media/{fname}"
        if not img.get("alt"):
            img["alt"] = "diagram"

    has_math = False
    for m_tag in root.find_all("math"):
        has_math = True
        if not m_tag.get("xmlns"):
            m_tag["xmlns"] = "http://www.w3.org/1998/Math/MathML"

    # Remove any accidental web-only simulator blocks
    for sim in root.find_all(class_="web-only-simulator"):
        sim.decompose()

    # Serialize via BeautifulSoup XML-compatible formatter
    inner = root.decode_contents(formatter="minimal")

    # Self-close HTML void tags cleanly if not already self-closed
    for vtag in VOID_TAGS:
        inner = re.sub(
            rf"<({vtag})(\b[^>]*?)(?<!/)>",
            r"<\1\2 />",
            inner,
            flags=re.I,
        )
        inner = re.sub(rf"</{vtag}>", "", inner, flags=re.I)

    # Convert non-XML named entities to UTF-8 characters
    inner = _replace_html_entities_for_xml(inner)
    return inner, has_math


def _png_dimensions(png_bytes: bytes) -> tuple[int, int]:
    """Read pixel (width, height) from a PNG IHDR chunk, falling back to A4 proportions."""
    if len(png_bytes) >= 24 and png_bytes[:8] == b"\x89PNG\r\n\x1a\n" and png_bytes[12:16] == b"IHDR":
        w, h = struct.unpack(">II", png_bytes[16:24])
        if w > 0 and h > 0:
            return int(w), int(h)
    return 1588, 2246


def wrap_xhtml_document(
    title: str,
    body_inner: str,
    body_type: str = "bodymatter",
    css_href: str = "../styles/stylesheet.css",
    xml_lang: str = "zh-CN",
    body_id: str | None = None,
) -> bytes:
    """Wrap XHTML body content in a full EPUB 3 XHTML5 document and validate XML well-formedness."""
    body_attrs = [f'epub:type="{html.escape(body_type)}"']
    if body_id:
        body_attrs.insert(0, f'id="{html.escape(body_id)}"')
    doc = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{html.escape(xml_lang)}" xml:lang="{html.escape(xml_lang)}" dir="ltr">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="{html.escape(css_href)}" />
</head>
<body {' '.join(body_attrs)}>
{body_inner}
</body>
</html>
"""
    raw_bytes = doc.encode("utf-8")
    ET.fromstring(raw_bytes)
    return raw_bytes


def validate_epub_archive(epub_path: Path, run_epubcheck: bool = True) -> dict[str, Any]:
    """Strictly validate EPUB 3.0 ZIP structure, container rootfile, UUID, XML, and W3C EPUBCheck."""
    with zipfile.ZipFile(epub_path, "r") as zf:
        infos = zf.infolist()
        if not infos:
            raise RuntimeError(f"EPUB archive is empty: {epub_path}")

        first = infos[0]
        if first.filename != "mimetype":
            raise RuntimeError(f"EPUB first ZIP entry must be 'mimetype', got '{first.filename}'")
        if first.compress_type != zipfile.ZIP_STORED:
            raise RuntimeError("EPUB 'mimetype' entry must be stored uncompressed (ZIP_STORED)")
        if first.extra:
            raise RuntimeError("EPUB 'mimetype' entry must not contain ZIP extra field data")
        if zf.read("mimetype") != b"application/epub+zip":
            raise RuntimeError("EPUB 'mimetype' content must be exact ASCII 'application/epub+zip'")

        names = set(zf.namelist())
        if "META-INF/container.xml" not in names:
            raise RuntimeError("Missing META-INF/container.xml")
        container_root = ET.fromstring(zf.read("META-INF/container.xml"))
        ns_c = {"c": "urn:oasis:names:tc:opendocument:xmlns:container"}
        rootfiles = container_root.findall(".//c:rootfile", ns_c)
        opf_path = None
        for rf in rootfiles:
            if rf.attrib.get("media-type") == "application/oebps-package+xml":
                opf_path = rf.attrib.get("full-path")
                break
        if not opf_path or opf_path not in names:
            raise RuntimeError(
                "META-INF/container.xml must declare a rootfile with media-type='application/oebps-package+xml' "
                f"pointing to an existing OPF file (found: {opf_path})"
            )

        opf_root = ET.fromstring(zf.read(opf_path))
        ns_opf = {
            "opf": "http://www.idpf.org/2007/opf",
            "dc": "http://purl.org/dc/elements/1.1/",
        }
        uid_el = opf_root.find(".//dc:identifier", ns_opf)
        if uid_el is None or not uid_el.text:
            raise RuntimeError("Missing dc:identifier in OPF metadata")
        uid_val = uid_el.text.strip()
        if uid_val.startswith("urn:uuid:"):
            uuid.UUID(uid_val[len("urn:uuid:"):])

        opf_dir = str(Path(opf_path).parent)
        manifest_ids: set[str] = set()
        for item in opf_root.findall(".//opf:manifest/opf:item", ns_opf):
            item_id = item.attrib["id"]
            href = item.attrib["href"]
            manifest_ids.add(item_id)
            rel_zip_path = f"{opf_dir}/{href}" if opf_dir and opf_dir != "." else href
            if rel_zip_path not in names:
                raise RuntimeError(f"Manifest item '{item_id}' missing from archive: {rel_zip_path}")

        for itemref in opf_root.findall(".//opf:spine/opf:itemref", ns_opf):
            idref = itemref.attrib["idref"]
            if idref not in manifest_ids:
                raise RuntimeError(f"Spine itemref '{idref}' not declared in manifest")

        for name in names:
            if name.endswith((".xhtml", ".xml", ".opf", ".ncx", ".svg")):
                ET.fromstring(zf.read(name))

    epubcheck_status = "skipped"
    if run_epubcheck:
        jar_env = os.environ.get("EPUBCHECK_JAR", "").strip()
        cmd: list[str] | None = None
        if jar_env and Path(jar_env).is_file():
            cmd = ["java", "-jar", jar_env, str(epub_path)]
        elif shutil.which("epubcheck"):
            cmd = ["epubcheck", str(epub_path)]

        if cmd is not None:
            proc = subprocess.run(cmd, capture_output=True, text=True)
            combined = (proc.stdout + "\n" + proc.stderr).strip()
            has_warnings = bool(re.search(r"\b(FATAL|ERROR|WARNING)\(", combined))
            if proc.returncode != 0 or has_warnings:
                raise RuntimeError(f"EPUBCheck failed for {epub_path}:\n{combined}")
            epubcheck_status = "passed (0 fatals / 0 errors / 0 warnings)"

    return {"valid": True, "opf_path": opf_path, "epubcheck": epubcheck_status}


def build_epub3(
    epub_path: Path,
    chapters: list[dict[str, Any]],
    assets_dir: Path,
    cover_png_bytes: bytes,
    lang: str = "zh",
) -> dict[str, Any]:
    """Assemble and validate bilingual EPUB 3.0 output."""
    epub_path.parent.mkdir(parents=True, exist_ok=True)
    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    zip_ts = (now_dt.year, now_dt.month, now_dt.day, now_dt.hour, now_dt.minute, now_dt.second)
    is_en = lang == "en"
    xml_lang = "en" if is_en else "zh-CN"

    # Valid RFC 4122 deterministic UUIDv5 per language edition (required by W3C EPUBCheck OPF-085)
    uid_seed = (
        "https://github.com/zhangyuting/ai-agent-evals-handbook#en-v1.0"
        if is_en
        else "https://github.com/zhangyuting/ai-agent-evals-handbook#zh-CN-v1.0"
    )
    book_uid = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, uid_seed)}"

    full_doc_title = (
        "AI Agent Evaluation Engineering: From Error Analysis and Statistical Calibration to Production Improvement"
        if is_en
        else "AI Agent 评估工程：从误差分析、统计校准到生产级持续改进"
    )
    creator_name = "Yuting"
    book_desc = (
        "A comprehensive engineering monograph on AI agent evaluation by Yuting (v1.0, December 2026), inspired by Evals for AI Engineers by Shreya Shankar and Hamel Husain and paired with reproducible OpsPilot experiments."
        if is_en
        else "系统阐述 AI Agent 评估工程的四部分十二章完整方法论，作者 Yuting（v1.0，2026 年 12 月），配套 OpsPilot 确定性可运行实验套件。"
    )
    lbl_cover = "Cover" if is_en else "封面"
    lbl_tp = "Title Page" if is_en else "扉页"
    lbl_toc = "Contents" if is_en else "目录"
    lbl_body = "Start of Content" if is_en else "正文"

    xhtml_files: list[dict[str, Any]] = []

    # 1. Cover XHTML (pixel-exact viewBox matching cover.png IHDR dimensions for full-bleed Apple Books display)
    cover_w, cover_h = _png_dimensions(cover_png_bytes)
    cover_body = f"""
<div id="cover-image">
  <svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1" width="100%" height="100%" viewBox="0 0 {cover_w} {cover_h}" preserveAspectRatio="xMidYMid meet">
    <image width="{cover_w}" height="{cover_h}" xlink:href="../media/cover.png" />
  </svg>
</div>
""".strip()
    cover_bytes = wrap_xhtml_document(
        lbl_cover,
        cover_body,
        body_type="cover",
        xml_lang=xml_lang,
        body_id="cover",
    )
    xhtml_files.append({"id": "cover_xhtml", "href": "text/cover.xhtml", "bytes": cover_bytes, "props": ["svg"]})

    # 2. Title Page XHTML
    if is_en:
        tp_body = """
<section epub:type="titlepage" style="text-align:center;margin-top:3.2em;">
  <p style="color:#008b8b;font-size:0.8em;letter-spacing:0.14em;text-transform:uppercase;margin-bottom:0.8em;">ENGINEERING MONOGRAPH · v1.0</p>
  <h1 style="border-bottom:none;color:#0f172a;font-size:1.9em;margin-bottom:0.35em;">AI Agent Evaluation Engineering</h1>
  <p style="color:#57606a;font-size:1.04em;margin-bottom:2em;">From Error Analysis and Statistical Calibration to Production Improvement</p>
  <hr style="width:36%;margin:1.6em auto;border-top:2px solid #008b8b;" />
  <p style="color:#0f172a;font-size:1.05em;font-weight:700;margin-bottom:0.4em;">Yuting</p>
  <p style="color:#0f3d4c;font-size:0.9em;margin-bottom:1.4em;">Version 1.0 · December 2026</p>
  <p style="color:#57606a;font-size:0.88em;">Inspired by <em>Evals for AI Engineers</em> (Shreya Shankar &amp; Hamel Husain) · OpsPilot Evaluation Labs</p>
</section>
""".strip()
    else:
        tp_body = """
<section epub:type="titlepage" style="text-align:center;margin-top:3.2em;">
  <p style="color:#008b8b;font-size:0.8em;letter-spacing:0.14em;margin-bottom:0.8em;">工程专著 · AI AGENT 评估体系 · v1.0</p>
  <h1 style="border-bottom:none;color:#0f172a;font-size:2em;margin-bottom:0.3em;">AI Agent 评估工程</h1>
  <p style="color:#57606a;font-size:1.06em;margin-bottom:2em;">从误差分析、统计校准到生产级持续改进</p>
  <hr style="width:36%;margin:1.6em auto;border-top:2px solid #008b8b;" />
  <p style="color:#0f172a;font-size:1.08em;font-weight:700;margin-bottom:0.4em;">Yuting</p>
  <p style="color:#0f3d4c;font-size:0.9em;margin-bottom:1.4em;">v1.0 · 2026 年 12 月</p>
  <p style="color:#57606a;font-size:0.88em;">理论体系致敬 Shreya Shankar &amp; Hamel Husain《<em>Evals for AI Engineers</em>》 · 配套 OpsPilot 离线评估实验</p>
</section>
""".strip()
    tp_bytes = wrap_xhtml_document(lbl_tp, tp_body, body_type="frontmatter", xml_lang=xml_lang)
    xhtml_files.append({"id": "title_page_xhtml", "href": "text/title_page.xhtml", "bytes": tp_bytes, "props": []})

    # 3. Preface + Chapters 1..12 XHTML
    toc_chapters_meta: list[dict[str, Any]] = []
    for ch in chapters:
        slug = ch["slug"]
        fname = f"{slug}.xhtml"
        part_banner = ""
        if ch.get("part_new"):
            part_banner = (
                f'<div class="part-banner">'
                f'<strong>{html.escape(ch["part_kicker"])} · {html.escape(ch["part_title"])}</strong>'
                f"</div>\n"
            )
        body_inner, has_math = html_fragment_to_xhtml_body(part_banner + ch["book_html"])
        props = ["mathml"] if has_math else []
        ch_bytes = wrap_xhtml_document(
            ch["full_title"],
            f"<section id=\"{html.escape(ch['anchor_id'])}\">\n{body_inner}\n</section>",
            xml_lang=xml_lang,
        )
        xhtml_files.append(
            {
                "id": f"{slug}_xhtml",
                "href": f"text/{fname}",
                "bytes": ch_bytes,
                "props": props,
            }
        )
        toc_chapters_meta.append(
            {
                "slug": slug,
                "href": f"text/{fname}",
                "anchor_id": ch["anchor_id"],
                "full_title": ch["full_title"],
                "part_new": ch.get("part_new", False),
                "part_title": ch.get("part_title", ""),
                "sections": ch["sections"],
            }
        )

    # 4. Build EPUB/nav.xhtml (EPUB 3 Navigation Document)
    nav_lis: list[str] = [
        f'<li><a href="text/title_page.xhtml">{html.escape(lbl_tp)}</a></li>',
    ]
    for cm in toc_chapters_meta:
        sec_lis = []
        for sec in cm["sections"]:
            sec_label = f"{sec['num']} {sec['title']}" if sec.get("num") else sec["title"]
            sec_lis.append(
                f'<li><a href="{html.escape(cm["href"])}#{html.escape(sec["id"])}">{html.escape(sec_label)}</a></li>'
            )
        sub_ol = f"<ol>{''.join(sec_lis)}</ol>" if sec_lis else ""
        prefix_part = f"[{cm['part_title']}] " if cm["part_new"] and cm["part_title"] else ""
        nav_lis.append(
            f'<li class="chapter-group">'
            f'<a href="{html.escape(cm["href"])}#{html.escape(cm["anchor_id"])}">{html.escape(prefix_part + cm["full_title"])}</a>'
            f"{sub_ol}</li>"
        )

    nav_body = f"""
<nav epub:type="toc" role="doc-toc" id="toc">
  <h1 id="toc-title">{html.escape(lbl_toc)}</h1>
  <ol class="toc">
    {''.join(nav_lis)}
  </ol>
</nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden">
  <ol>
    <li><a href="text/cover.xhtml" epub:type="cover">{html.escape(lbl_cover)}</a></li>
    <li><a href="text/title_page.xhtml" epub:type="titlepage">{html.escape(lbl_tp)}</a></li>
    <li><a href="nav.xhtml#toc" epub:type="toc">{html.escape(lbl_toc)}</a></li>
    <li><a href="text/preface.xhtml" epub:type="bodymatter">{html.escape(lbl_body)}</a></li>
  </ol>
</nav>
""".strip()
    nav_doc_title = f"{lbl_toc} — {full_doc_title.split(':')[0].split('：')[0]}"
    nav_bytes = wrap_xhtml_document(
        nav_doc_title,
        nav_body,
        body_type="frontmatter",
        css_href="styles/stylesheet.css",
        xml_lang=xml_lang,
    )

    # 5. Build EPUB/toc.ncx (EPUB 2 backward compatibility)
    play_order = 1
    ncx_points: list[str] = []
    ncx_points.append(
        f'<navPoint id="navPoint-{play_order}" playOrder="{play_order}">'
        f"<navLabel><text>{html.escape(lbl_tp)}</text></navLabel>"
        f'<content src="text/title_page.xhtml" />'
        f"</navPoint>"
    )
    play_order += 1
    for cm in toc_chapters_meta:
        ch_po = play_order
        play_order += 1
        child_pts = []
        for sec in cm["sections"]:
            sec_po = play_order
            play_order += 1
            sec_label = f"{sec['num']} {sec['title']}" if sec.get("num") else sec["title"]
            child_pts.append(
                f'<navPoint id="navPoint-{sec_po}" playOrder="{sec_po}">'
                f"<navLabel><text>{html.escape(sec_label)}</text></navLabel>"
                f'<content src="{html.escape(cm["href"])}#{html.escape(sec["id"])}" />'
                f"</navPoint>"
            )
        ncx_points.append(
            f'<navPoint id="navPoint-{ch_po}" playOrder="{ch_po}">'
            f"<navLabel><text>{html.escape(cm['full_title'])}</text></navLabel>"
            f'<content src="{html.escape(cm["href"])}#{html.escape(cm["anchor_id"])}" />'
            f"{''.join(child_pts)}"
            f"</navPoint>"
        )

    ncx_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{html.escape(book_uid)}" />
    <meta name="dtb:depth" content="2" />
    <meta name="dtb:totalPageCount" content="0" />
    <meta name="dtb:maxPageNumber" content="0" />
  </head>
  <docTitle><text>{html.escape(full_doc_title)}</text></docTitle>
  <navMap>
    {''.join(ncx_points)}
  </navMap>
</ncx>
""".encode("utf-8")
    ET.fromstring(ncx_xml)

    # 6. Collect all SVG figures in assets_dir
    svg_files = sorted(assets_dir.glob("*.svg")) if assets_dir.exists() else []
    media_manifest_items = [
        '<item id="cover_img" href="media/cover.png" media-type="image/png" properties="cover-image" />'
    ]
    for idx_s, svg_file in enumerate(svg_files, start=1):
        svg_bytes = svg_file.read_bytes()
        ET.fromstring(svg_bytes)
        media_manifest_items.append(
            f'<item id="fig_svg_{idx_s:02d}" href="media/{html.escape(svg_file.name)}" media-type="image/svg+xml" />'
        )

    text_manifest_items = []
    spine_items = [
        '<itemref idref="cover_xhtml" />',
        '<itemref idref="title_page_xhtml" linear="yes" />',
        '<itemref idref="nav" />',
    ]
    for xf in xhtml_files:
        prop_attr = f' properties="{" ".join(xf["props"])}"' if xf["props"] else ""
        text_manifest_items.append(
            f'<item id="{xf["id"]}" href="{xf["href"]}" media-type="application/xhtml+xml"{prop_attr} />'
        )
        if xf["id"] not in ("cover_xhtml", "title_page_xhtml"):
            spine_items.append(f'<itemref idref="{xf["id"]}" />')

    opf_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<package version="3.0" xmlns="http://www.idpf.org/2007/opf" xml:lang="{html.escape(xml_lang)}" unique-identifier="book-id" prefix="ibooks: http://vocabulary.itunes.apple.com/rdf/ibooks/vocabulary-extensions-1.0/">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="book-id">{html.escape(book_uid)}</dc:identifier>
    <dc:title id="book-title">{html.escape(full_doc_title)}</dc:title>
    <dc:date>{now_iso}</dc:date>
    <dc:language>{html.escape(xml_lang)}</dc:language>
    <dc:creator id="book-creator">{html.escape(creator_name)}</dc:creator>
    <meta refines="#book-creator" property="role" scheme="marc:relators">aut</meta>
    <dc:description>{html.escape(book_desc)}</dc:description>
    <dc:rights>MIT License — Copyright (c) 2026 Yuting</dc:rights>
    <meta name="cover" content="cover_img" />
    <meta property="dcterms:modified">{now_iso}</meta>
    <meta property="schema:accessMode">textual</meta>
    <meta property="schema:accessModeSufficient">textual</meta>
    <meta property="schema:accessibilityFeature">alternativeText</meta>
    <meta property="schema:accessibilityFeature">MathML</meta>
    <meta property="schema:accessibilityFeature">readingOrder</meta>
    <meta property="schema:accessibilityFeature">structuralNavigation</meta>
    <meta property="schema:accessibilityFeature">tableOfContents</meta>
    <meta property="schema:accessibilityHazard">none</meta>
  </metadata>
  <manifest>
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml" />
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav" />
    <item id="stylesheet" href="styles/stylesheet.css" media-type="text/css" />
    {''.join(text_manifest_items)}
    {''.join(media_manifest_items)}
  </manifest>
  <spine toc="ncx">
    {''.join(spine_items)}
  </spine>
</package>
""".encode("utf-8")
    ET.fromstring(opf_xml)

    # CRITICAL: rootfile media-type MUST be `application/oebps-package+xml` (EPUB OCF spec / Apple Books)
    container_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml" />
  </rootfiles>
</container>
"""
    ET.fromstring(container_xml)

    ibooks_display_options_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
<display_options>
  <platform name="*">
    <option name="specified-fonts">true</option>
  </platform>
</display_options>
"""
    ET.fromstring(ibooks_display_options_xml)

    def _make_info(arcname: str, compressed: bool = True) -> zipfile.ZipInfo:
        zi = zipfile.ZipInfo(arcname, date_time=zip_ts)
        zi.compress_type = zipfile.ZIP_DEFLATED if compressed else zipfile.ZIP_STORED
        zi.create_system = 3
        zi.external_attr = 0o644 << 16
        return zi

    # 7. Write EPUB 3.0 ZIP archive with uncompressed `mimetype` as exact first entry (zero extra field)
    with zipfile.ZipFile(epub_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(_make_info("mimetype", compressed=False), b"application/epub+zip")
        zf.writestr(_make_info("META-INF/container.xml"), container_xml)
        zf.writestr(_make_info("META-INF/com.apple.ibooks.display-options.xml"), ibooks_display_options_xml)
        zf.writestr(_make_info("EPUB/content.opf"), opf_xml)
        zf.writestr(_make_info("EPUB/nav.xhtml"), nav_bytes)
        zf.writestr(_make_info("EPUB/toc.ncx"), ncx_xml)
        zf.writestr(_make_info("EPUB/styles/stylesheet.css"), EPUB_STYLESHEET.encode("utf-8"))
        zf.writestr(_make_info("EPUB/media/cover.png"), cover_png_bytes)

        for svg_file in svg_files:
            zf.writestr(_make_info(f"EPUB/media/{svg_file.name}"), svg_file.read_bytes())

        for xf in xhtml_files:
            zf.writestr(_make_info(f"EPUB/{xf['href']}"), xf["bytes"])

    val = validate_epub_archive(epub_path, run_epubcheck=True)

    return {
        "xhtml_count": len(xhtml_files) + 1,  # + nav.xhtml
        "svg_count": len(svg_files),
        "size_kb": round(epub_path.stat().st_size / 1024.0, 1),
        "epubcheck": val["epubcheck"],
    }

