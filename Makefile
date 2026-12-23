.PHONY: help labs test serve pages build cases previews configure

PYTHON ?= python3
PORT ?= 8000

help:
	@echo "AI Agent Evaluation Engineering — Common Commands"
	@echo "  make labs       Run all 6 deterministic offline OpsPilot labs (< 2s)"
	@echo "  make test       Run the full pytest verification and repo hygiene suite"
	@echo "  make serve      Launch local bilingual interactive reader at http://localhost:$(PORT)/site/"
	@echo "  make cases      Compile the 10 bilingual Field Case Playbooks into site/cases/"
	@echo "  make pages      Stage and link-verify the GitHub Pages bundle in _pages/"
	@echo "  make build      Rebuild all 36 SVGs, EN/ZH PDFs, EPUB 3.0s, Web Readers, Case Playbooks, and previews"
	@echo "  make previews   Regenerate assets/social-preview.png and assets/preview-editions.png"
	@echo "  make configure OWNER=<user> REPO=<name>  Wire live GitHub Pages & clone URLs"

labs:
	$(PYTHON) examples/run_all_labs.py

test:
	pytest -v

serve:
	@echo "Serving bilingual monograph at http://localhost:$(PORT)/site/ (Ctrl+C to stop)"
	$(PYTHON) -m http.server $(PORT)

cases:
	$(PYTHON) scripts/build_case_studies.py

pages:
	$(PYTHON) scripts/stage_github_pages.py --out _pages

previews:
	$(PYTHON) scripts/generate_repo_previews.py

build:
	$(PYTHON) scripts/generate_book_svgs.py --verify
	$(PYTHON) scripts/build_case_studies.py
	$(PYTHON) scripts/build_publication.py --lang all --require-all
	$(PYTHON) scripts/generate_repo_previews.py

configure:
	@test -n "$(OWNER)" && test -n "$(REPO)" || (echo "Usage: make configure OWNER=<github-user> REPO=<repo-name>" && exit 1)
	$(PYTHON) scripts/configure_github_urls.py --owner "$(OWNER)" --repo "$(REPO)"
