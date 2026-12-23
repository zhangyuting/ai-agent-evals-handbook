#!/usr/bin/env python3
"""Wire live GitHub Pages, clone, and citation URLs once you choose your GitHub owner and repo name.

Usage:
    python3 scripts/configure_github_urls.py --owner <github-user> --repo <repo-name>
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent


def _replace_marker(text: str, marker: str, replacement: str) -> str:
    pattern = re.compile(rf"<!-- {marker} -->.*?<!-- /{marker} -->", re.DOTALL)
    return pattern.sub(f"<!-- {marker} -->{replacement}<!-- /{marker} -->", text)


def configure(owner: str, repo: str) -> None:
    pages_base = f"https://{owner}.github.io/{repo}"
    repo_url = f"https://github.com/{owner}/{repo}"
    clone_url = f"{repo_url}.git"

    # 1. Update README.md
    en_readme = REPO_ROOT / "README.md"
    en_text = en_readme.read_text(encoding="utf-8")
    en_text = _replace_marker(en_text, "PAGES_EN_LINK", f"[**Read Live Online (EN)**]({pages_base}/en/)")
    en_text = _replace_marker(en_text, "PAGES_ZH_LINK", f"[**在线交互阅读（中文）**]({pages_base}/zh/)")
    en_text = _replace_marker(en_text, "REPO_CLONE_URL", clone_url)
    en_text = en_text.replace("https://<your-username>.github.io/<your-repo>/", f"{pages_base}/")
    en_readme.write_text(en_text, encoding="utf-8")

    # 2. Update README.zh-CN.md
    zh_readme = REPO_ROOT / "README.zh-CN.md"
    zh_text = zh_readme.read_text(encoding="utf-8")
    zh_text = _replace_marker(zh_text, "PAGES_ZH_LINK", f"[**在线交互阅读（中文版）**]({pages_base}/zh/)")
    zh_text = _replace_marker(zh_text, "PAGES_EN_LINK", f"[**Read Live Online (EN)**]({pages_base}/en/)")
    zh_text = _replace_marker(zh_text, "REPO_CLONE_URL", clone_url)
    zh_text = zh_text.replace("https://<你的用户名>.github.io/<仓库名>/", f"{pages_base}/")
    zh_readme.write_text(zh_text, encoding="utf-8")

    # 3. Update site/README.md
    site_readme = REPO_ROOT / "site" / "README.md"
    if site_readme.is_file():
        s_text = site_readme.read_text(encoding="utf-8")
        s_text = s_text.replace("https://<your-username>.github.io/<your-repo>/", f"{pages_base}/")
        site_readme.write_text(s_text, encoding="utf-8")

    # 4. Update llms.txt live repo & Pages URLs
    llms_path = REPO_ROOT / "llms.txt"
    if llms_path.is_file():
        l_text = llms_path.read_text(encoding="utf-8")
        l_text = _replace_marker(l_text, "REPO_WEB_URL", repo_url)
        l_text = _replace_marker(l_text, "PAGES_BASE_URL", f"{pages_base}/")
        llms_path.write_text(l_text, encoding="utf-8")

    # 5. Add repository-code & url to CITATION.cff if not already set
    cff_path = REPO_ROOT / "CITATION.cff"
    if cff_path.is_file():
        cff_text = cff_path.read_text(encoding="utf-8")
        if "repository-code:" in cff_text:
            cff_text = re.sub(r'^repository-code:.*$', f'repository-code: "{repo_url}"', cff_text, flags=re.M)
        else:
            cff_text = cff_text.replace("license: MIT\n", f'license: MIT\nrepository-code: "{repo_url}"\n')
        if "\nurl:" in cff_text:
            cff_text = re.sub(r'^url:.*$', f'url: "{pages_base}/"', cff_text, flags=re.M)
        else:
            cff_text = cff_text.replace(f'repository-code: "{repo_url}"\n', f'repository-code: "{repo_url}"\nurl: "{pages_base}/"\n')
        cff_path.write_text(cff_text, encoding="utf-8")

    print(f"Configured GitHub URLs -> repo: {repo_url} | live Pages: {pages_base}/")


def main() -> int:
    parser = argparse.ArgumentParser(description="Wire live GitHub Pages and clone URLs into repository docs.")
    parser.add_argument("--owner", required=True, help="GitHub username or organization")
    parser.add_argument("--repo", required=True, help="GitHub repository name")
    args = parser.parse_args()
    configure(args.owner.strip(), args.repo.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
