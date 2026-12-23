#!/usr/bin/env python3
"""Stage and verify a self-contained, SEO/GEO/AEO-optimized GitHub Pages bundle.

Produces `_pages/` containing:
- `index.html`, `en/index.html`, `zh/index.html` (with download paths rewritten to `dist/`,
  plus absolute `<link rel="canonical">`, `hreflang`, and `og:image` when `--base-url` is given)
- `dist/{en,zh}/*.{pdf,epub}` (all four binary editions served with zero 404s)
- `assets/social-preview.png` (1280x640 Open Graph & social card)
- `llms.txt` (machine-readable GEO/AEO index for AI search engines and coding agents)
- `robots.txt` (explicitly welcoming traditional & AI search crawlers + Sitemap directive)
- `sitemap.xml` (multilingual hreflang XML sitemap for Google, Bing, and AI indexers)
- `.nojekyll` (ensures static assets serve unmodified)
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
SITE_DIR = REPO_ROOT / "site"
DIST_DIR = REPO_ROOT / "dist"
ASSETS_DIR = REPO_ROOT / "assets"
LLMS_TXT = REPO_ROOT / "llms.txt"

HREF_RE = re.compile(r"""(?:href|src)=["']([^"'#?]+)(?:[?#][^"']*)?["']""")


def _inject_absolute_seo_tags(
    html_text: str,
    page_rel: str,
    base_url: str,
    alt_prefix: str = "",
) -> str:
    """Upgrade relative canonical, hreflang, and og:image tags to absolute URLs for search & social crawlers."""
    base = base_url.rstrip("/")
    page_url = f"{base}/" if page_rel == "" else f"{base}/{page_rel.strip('/')}/"
    og_img_url = f"{base}/assets/social-preview.png"
    pfx = f"{base}/{alt_prefix.strip('/')}" if alt_prefix else base

    canonical_tag = f'  <link rel="canonical" href="{page_url}">\n  <meta property="og:url" content="{page_url}">\n'
    html_text = html_text.replace(
        '  <meta name="robots"',
        f"{canonical_tag}  <meta name=\"robots\"",
        1,
    )
    html_text = re.sub(
        r'<meta property="og:image" content="[^"]+">',
        f'<meta property="og:image" content="{og_img_url}">',
        html_text,
    )
    html_text = re.sub(
        r'<link rel="alternate" hreflang="en" href="[^"]+">',
        f'<link rel="alternate" hreflang="en" href="{pfx}/en/">',
        html_text,
    )
    html_text = re.sub(
        r'<link rel="alternate" hreflang="zh-Hans" href="[^"]+">',
        f'<link rel="alternate" hreflang="zh-Hans" href="{pfx}/zh/">',
        html_text,
    )
    html_text = re.sub(
        r'<link rel="alternate" hreflang="x-default" href="[^"]+">',
        f'<link rel="alternate" hreflang="x-default" href="{pfx}/">',
        html_text,
    )
    return html_text


def _build_robots_txt(base_url: str | None) -> str:
    lines = [
        "# Traditional Search & AI Answer/Generative Engine Crawlers Welcome",
        "User-agent: *",
        "Allow: /",
        "",
        "User-agent: Googlebot",
        "Allow: /",
        "",
        "User-agent: Bingbot",
        "Allow: /",
        "",
        "User-agent: OAI-SearchBot",
        "Allow: /",
        "",
        "User-agent: GPTBot",
        "Allow: /",
        "",
        "User-agent: ChatGPT-User",
        "Allow: /",
        "",
        "User-agent: ClaudeBot",
        "Allow: /",
        "",
        "User-agent: PerplexityBot",
        "Allow: /",
        "",
        "User-agent: Google-Extended",
        "Allow: /",
    ]
    if base_url:
        lines.extend(["", f"Sitemap: {base_url.rstrip('/')}/sitemap.xml"])
    return "\n".join(lines) + "\n"


def _build_sitemap_xml(base_url: str, has_cases: bool = True) -> str:
    base = base_url.rstrip("/")
    today = date.today().isoformat()
    book_alt = (
        f'    <xhtml:link rel="alternate" hreflang="en" href="{base}/en/"/>\n'
        f'    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{base}/zh/"/>\n'
        f'    <xhtml:link rel="alternate" hreflang="x-default" href="{base}/"/>'
    )
    cases_alt = (
        f'    <xhtml:link rel="alternate" hreflang="en" href="{base}/cases/en/"/>\n'
        f'    <xhtml:link rel="alternate" hreflang="zh-Hans" href="{base}/cases/zh/"/>\n'
        f'    <xhtml:link rel="alternate" hreflang="x-default" href="{base}/cases/"/>'
    )
    urls: list[tuple[str, str, str]] = [
        (f"{base}/", "1.0", book_alt),
        (f"{base}/en/", "0.95", book_alt),
        (f"{base}/zh/", "0.95", book_alt),
    ]
    if has_cases:
        urls.extend(
            [
                (f"{base}/cases/", "0.95", cases_alt),
                (f"{base}/cases/en/", "0.95", cases_alt),
                (f"{base}/cases/zh/", "0.95", cases_alt),
            ]
        )
    urls.extend(
        [
            (f"{base}/llms.txt", "0.85", ""),
            (f"{base}/dist/en/AI_Agent_Evaluation_Architect_Handbook_en.pdf", "0.80", ""),
            (f"{base}/dist/zh/AI_Agent_Evaluation_Architect_Handbook_zh.pdf", "0.80", ""),
        ]
    )
    entries = []
    for loc, prio, alt_str in urls:
        alt_block = f"\n{alt_str}" if alt_str else ""
        entries.append(
            f"  <url>\n"
            f"    <loc>{loc}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>monthly</changefreq>\n"
            f"    <priority>{prio}</priority>{alt_block}\n"
            f"  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )


def stage_pages(out_dir: Path, base_url: str | None = None, verify: bool = True) -> dict[str, int]:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "en").mkdir(parents=True, exist_ok=True)
    (out_dir / "zh").mkdir(parents=True, exist_ok=True)

    # 1. Copy compiled PDF & EPUB binaries into _pages/dist/{en,zh}/
    for lang in ("en", "zh"):
        src_lang_dist = DIST_DIR / lang
        dst_lang_dist = out_dir / "dist" / lang
        dst_lang_dist.mkdir(parents=True, exist_ok=True)
        for ext in ("pdf", "epub"):
            fname = f"AI_Agent_Evaluation_Architect_Handbook_{lang}.{ext}"
            src_file = src_lang_dist / fname
            if not src_file.is_file():
                raise FileNotFoundError(f"Missing publication binary: {src_file}")
            shutil.copy2(src_file, dst_lang_dist / fname)

    # 2. Copy social preview image
    social_img = ASSETS_DIR / "social-preview.png"
    if social_img.is_file():
        (out_dir / "assets").mkdir(parents=True, exist_ok=True)
        shutil.copy2(social_img, out_dir / "assets" / "social-preview.png")

    # 3. Copy & rewrite HTML entrypoints so download paths work at web root
    staged_html_files: list[Path] = []

    hub_html = (SITE_DIR / "index.html").read_text(encoding="utf-8")
    hub_html = hub_html.replace('href="../dist/', 'href="dist/')
    if base_url:
        hub_html = _inject_absolute_seo_tags(hub_html, "", base_url)
    dst_hub = out_dir / "index.html"
    dst_hub.write_text(hub_html, encoding="utf-8")
    staged_html_files.append(dst_hub)

    for lang in ("en", "zh"):
        reader_html = (SITE_DIR / lang / "index.html").read_text(encoding="utf-8")
        reader_html = reader_html.replace('href="../../dist/', 'href="../dist/')
        if base_url:
            reader_html = _inject_absolute_seo_tags(reader_html, lang, base_url)
        dst_reader = out_dir / lang / "index.html"
        dst_reader.write_text(reader_html, encoding="utf-8")
        staged_html_files.append(dst_reader)

    # 3b. Stage interactive Field Case Playbooks (`site/cases/`) if compiled
    has_cases = (SITE_DIR / "cases" / "index.html").is_file()
    if has_cases:
        (out_dir / "cases").mkdir(parents=True, exist_ok=True)
        cases_hub = (SITE_DIR / "cases" / "index.html").read_text(encoding="utf-8")
        cases_hub = cases_hub.replace('href="../../dist/', 'href="../dist/')
        if base_url:
            cases_hub = _inject_absolute_seo_tags(cases_hub, "cases", base_url, alt_prefix="cases")
        dst_chub = out_dir / "cases" / "index.html"
        dst_chub.write_text(cases_hub, encoding="utf-8")
        staged_html_files.append(dst_chub)

        for lang in ("en", "zh"):
            src_clang = SITE_DIR / "cases" / lang / "index.html"
            if src_clang.is_file():
                (out_dir / "cases" / lang).mkdir(parents=True, exist_ok=True)
                clang_html = src_clang.read_text(encoding="utf-8")
                clang_html = clang_html.replace('href="../../../dist/', 'href="../../dist/')
                if base_url:
                    clang_html = _inject_absolute_seo_tags(
                        clang_html,
                        f"cases/{lang}",
                        base_url,
                        alt_prefix="cases",
                    )
                dst_clang = out_dir / "cases" / lang / "index.html"
                dst_clang.write_text(clang_html, encoding="utf-8")
                staged_html_files.append(dst_clang)

    # 4. Copy llms.txt (rewriting relative links to live Pages URLs if base_url provided)
    if LLMS_TXT.is_file():
        llms_content = LLMS_TXT.read_text(encoding="utf-8")
        if base_url:
            base = base_url.rstrip("/")
            llms_content = llms_content.replace("(site/en/index.html)", f"({base}/en/)")
            llms_content = llms_content.replace("(site/zh/index.html)", f"({base}/zh/)")
            llms_content = llms_content.replace("(site/cases/en/index.html)", f"({base}/cases/en/)")
            llms_content = llms_content.replace("(site/cases/zh/index.html)", f"({base}/cases/zh/)")
            llms_content = llms_content.replace("(site/cases/index.html)", f"({base}/cases/)")
            llms_content = llms_content.replace("(dist/", f"({base}/dist/")
        (out_dir / "llms.txt").write_text(llms_content, encoding="utf-8")

    # 5. Generate robots.txt, sitemap.xml, and .nojekyll
    effective_base = (base_url or "https://example.github.io/ai-agent-evals-handbook").rstrip("/")
    (out_dir / "robots.txt").write_text(_build_robots_txt(base_url), encoding="utf-8")
    sitemap_xml = _build_sitemap_xml(effective_base, has_cases=has_cases)
    (out_dir / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")

    checked_links = 0
    if verify:
        ET.fromstring(sitemap_xml.encode("utf-8"))
        for html_file in staged_html_files:
            text = html_file.read_text(encoding="utf-8")
            if "../dist/" in text and html_file.parent == out_dir:
                raise AssertionError(f"Unrewritten '../dist/' link remained in {html_file}")
            if "../../../dist/" in text:
                raise AssertionError(f"Unrewritten '../../../dist/' link remained in {html_file}")

            for m in HREF_RE.finditer(text):
                target = m.group(1).strip()
                if not target or target.startswith(("http://", "https://", "mailto:", "data:", "javascript:")):
                    continue
                resolved = (html_file.parent / target).resolve()
                try:
                    resolved.relative_to(out_dir.resolve())
                except ValueError as exc:
                    raise AssertionError(
                        f"Link '{target}' in {html_file.relative_to(out_dir)} escapes Pages root"
                    ) from exc
                if not resolved.exists():
                    raise AssertionError(
                        f"Broken link '{target}' in {html_file.relative_to(out_dir)} -> {resolved}"
                    )
                checked_links += 1

    file_count = sum(1 for p in out_dir.rglob("*") if p.is_file())
    total_bytes = sum(p.stat().st_size for p in out_dir.rglob("*") if p.is_file())
    return {"files": file_count, "bytes": total_bytes, "verified_links": checked_links}


def main() -> int:
    parser = argparse.ArgumentParser(description="Stage a GitHub Pages deployment bundle.")
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "_pages",
        help="Output staging directory (default: _pages)",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Optional live GitHub Pages base URL (e.g. https://user.github.io/repo) for canonical/sitemap/robots.",
    )
    parser.add_argument(
        "--no-verify",
        action="store_true",
        help="Skip internal link verification",
    )
    args = parser.parse_args()

    stats = stage_pages(args.out, base_url=args.base_url, verify=not args.no_verify)
    print(
        f"Staged GitHub Pages bundle at {args.out}: "
        f"{stats['files']} files, {stats['bytes'] / (1024 * 1024):.2f} MB, "
        f"{stats['verified_links']} verified internal links."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
