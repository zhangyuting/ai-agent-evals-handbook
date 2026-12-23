## Summary

- What chapter, lab, or build component does this pull request improve?

## Verification Checklist

- [ ] Ran `python3 examples/run_all_labs.py` and verified metrics match `results/lab_outputs.json`
- [ ] Ran `pytest -v` and confirmed all tests pass (including public repo hygiene checks)
- [ ] If Markdown or SVGs were edited, rebuilt publications via `python3 scripts/build_publication.py --lang all --require-all`
- [ ] Ran `python3 scripts/stage_github_pages.py --out _pages` with zero broken links
- [ ] Kept prose idiomatic (English in `docs/en/`, Simplified Chinese in `docs/zh/`) with zero PII or local paths
