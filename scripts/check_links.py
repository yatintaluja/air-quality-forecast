#!/usr/bin/env python3
"""Check that relative links in the docs and local file references in web/ resolve.

Runs in CI with no dependencies. External http(s) links are not fetched: a
network check would make CI flaky for reasons that have nothing to do with a
pull request. Anchors are ignored.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC_GLOBS = ["README.md", "RUNBOOK.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
             "MODEL_CARD.md", "CHANGELOG.md", "docs/*.md", "archive/**/*.md"]
WEB_FILES = ["web/index.html", "web/how-it-works.html"]
# Files the site loads at runtime that may legitimately be absent from a clone.
OPTIONAL = {"data/waqi-config.js"}

MD_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HTML_REF = re.compile(r"""(?:src|href)\s*=\s*["']([^"'#][^"']*)["']""")
SKIP_PREFIX = ("http://", "https://", "mailto:", "data:", "//", "#", "javascript:")
# A reference the page builds while it runs, such as ${esc(href)} inside a template literal, is not
# a path and cannot be resolved by reading the file. Skip it: the page is what has to work, and a
# checker that reports these would force the page to be written for the checker.
DYNAMIC_REF = re.compile(r"\$\{|[`+<>\\]")


def check(path, pattern, problems):
    text = (ROOT / path).read_text(encoding="utf-8")
    for raw in pattern.findall(text):
        target = raw.split("#")[0].strip()
        if not target or target.startswith(SKIP_PREFIX):
            continue
        if target in OPTIONAL:
            continue
        if DYNAMIC_REF.search(target):
            continue
        resolved = (ROOT / path).parent / target if not target.startswith("/") else ROOT / target.lstrip("/")
        if not resolved.exists():
            problems.append(f"{path}: missing target {target}")


def main():
    problems = []
    docs = []
    for glob in DOC_GLOBS:
        docs.extend(sorted(ROOT.glob(glob)))
    for doc in docs:
        check(str(doc.relative_to(ROOT)), MD_LINK, problems)
    for page in WEB_FILES:
        if (ROOT / page).exists():
            check(page, HTML_REF, problems)
    if problems:
        print("\n".join(problems))
        print(f"\n{len(problems)} broken reference(s)")
        return 1
    print(f"checked {len(docs)} documents and {len(WEB_FILES)} pages: all local references resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
