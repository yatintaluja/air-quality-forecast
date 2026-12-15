#!/usr/bin/env python3
"""Check that what the pages and docs claim is traceable, marked and complete.

One script, named checks, a pass or fail line each, exit 1 if any check fails. Standard library only,
like the rest of the project, so it runs in CI with no install step.

The checks are deliberately blunt: they look for evidence in the tree, not for intent. A number that
cannot be found in a file and is not marked external or recorded is a failure, because a reader cannot
tell where it came from either.
"""
import csv
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ["web/index.html", "web/how-it-works.html"]
DOC_TABLES = ["README.md", "MODEL_CARD.md", "docs/RESULTS.md", "docs/CASE_STUDY_transport.md",
              "docs/PAPER.md", "docs/MODEL_DIGEST.md", "docs/VALIDATION.md"]
MARKERS = ("external", "recorded", "documented in", "standard", "cited", "not our own measurement")
OPTIONAL = {"data/waqi-config.js", "data/validation_log.csv", "data/aq_fc_today.json"}
SKIP_NUMBERS = {str(i) for i in range(0, 13)}
PERSONAL_ALLOW = {"LICENSE", "CITATION.cff", "docs/PAPER.md", "README.md", "pyproject.toml"}
failures, notes = [], []


def result(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
    if not ok:
        failures.append(f"{name}: {detail}")


def text_of(path):
    return (ROOT / path).read_text(encoding="utf-8")


def visible_text(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def tree_corpus(exclude):
    out = {}
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix not in {".md", ".py", ".json", ".csv", ".yml", ".toml", ".html", ".cff", ".txt"}:
            continue
        rel = str(p.relative_to(ROOT))
        if rel in exclude or rel.startswith(".git") or "node_modules" in rel:
            continue
        try:
            out[rel] = p.read_text(encoding="utf-8")
        except Exception:
            continue
    return out


def check_numbers():
    corpus = tree_corpus(set(SITE))
    for page in SITE:
        text = visible_text(text_of(page))
        missing = []
        for m in re.finditer(r"(?<![\w.])(\d+(?:[.,]\d+)?)(?![\w])", text):
            num = m.group(1)
            if num in SKIP_NUMBERS or re.fullmatch(r"20\d\d", num):
                continue
            pat = r"(?<![\w.])" + re.escape(num) + r"(?![\w])"
            if any(re.search(pat, c) for c in corpus.values()):
                continue
            window = text[max(0, m.start() - 700):m.end() + 300].lower()
            if any(k in window for k in MARKERS):
                continue
            missing.append((num, text[max(0, m.start() - 50):m.end() + 50]))
        result(f"numbers: {page}", not missing,
               "" if not missing else f"{len(missing)} unmarked and unfound: " + " | ".join(f"{n} ...{c}..." for n, c in missing[:5]))


def check_direction():
    problems = []
    for doc in DOC_TABLES:
        p = ROOT / doc
        if not p.exists():
            continue
        lines = p.read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            if not line.startswith("|") or not re.search(r"\b(MAE|RMSE|skill|Skill|bias|Bias)\b", line):
                continue
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not set(nxt.replace("|", "").replace("-", "").replace(" ", "")) <= {""}:
                continue
            before = "\n".join(lines[max(0, i - 12):i]).lower()
            after = "\n".join(lines[i:i + 9]).lower()
            if ("lower is better" in before or "higher is better" in before or "direction" in before
                    or "lower is better" in after or "higher is better" in after):
                continue
            problems.append(f"{doc}:{i + 1}")
    for page in SITE:
        text = text_of(page)
        markup = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.S | re.I)
        for m in re.finditer(r"<table[^>]*>.*?</table>", markup, flags=re.S | re.I):
            if not re.search(r"MAE|RMSE|skill|Mean error|bias", m.group(0), re.I):
                continue
            before = markup[max(0, m.start() - 1200):m.start()].lower()
            if "lower is better" in before or "higher is better" in before:
                continue
            problems.append(f"{page}: table at char {m.start()}")
    result("direction: every scoring table says which way is better", not problems, "; ".join(problems[:6]))


def check_placeholders():
    bad = []
    for page in SITE:
        text = text_of(page)
        for word in ("lorem", "todo", "fixme", "tbd", "coming soon", "placeholder text"):
            for m in re.finditer(word, text, re.I):
                bad.append(f"{page}:{text[:m.start()].count(chr(10)) + 1} {word!r}")
        for m in re.finditer(r"<(\w+)([^>]*\bhidden\b[^>]*)>(.*?)</\1>", text, flags=re.S | re.I):
            body = visible_text(m.group(3)).strip()
            if len(body) > 40:
                bad.append(f"{page}:{text[:m.start()].count(chr(10)) + 1} hidden element, {len(body)} chars: {body[:60]!r}")
        for m in re.finditer(r"<(\w+)[^>]*style=\"[^\"]*display\s*:\s*none[^\"]*\"[^>]*>(.*?)</\1>", text, flags=re.S | re.I):
            body = visible_text(m.group(2)).strip()
            if len(body) > 40:
                bad.append(f"{page}:{text[:m.start()].count(chr(10)) + 1} display:none element, {len(body)} chars: {body[:60]!r}")
    result("placeholders: no lorem, TODO or hidden prose", not bad, "; ".join(bad[:6]))


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.refs = set(), []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if "id" in d:
            self.ids.add(d["id"])
        for key in ("href", "src"):
            if key in d:
                self.refs.append(d[key])


def check_links():
    problems = []
    for page in SITE:
        p = Anchors()
        p.feed(text_of(page))
        for ref in p.refs:
            if ref.startswith(("http://", "https://", "mailto:", "data:", "//", "javascript:")):
                continue
            target, _, frag = ref.partition("#")
            if target:
                rel = target.lstrip("./")
                if rel in OPTIONAL:
                    continue
                path = (ROOT / "web" / target).resolve()
                if not path.exists():
                    problems.append(f"{page}: missing file {target}")
                    continue
                if frag and path.suffix == ".html":
                    q = Anchors()
                    q.feed(path.read_text(encoding="utf-8"))
                    if frag not in q.ids:
                        problems.append(f"{page}: missing anchor #{frag} in {target}")
            elif frag and frag not in p.ids:
                problems.append(f"{page}: missing anchor #{frag}")
    result("links: internal files and anchors resolve", not problems, "; ".join(problems[:6]))


def check_personal():
    problems = []
    email = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
    phone = re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)")
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix not in {".md", ".html", ".py", ".json", ".csv", ".yml", ".txt"}:
            continue
        rel = str(p.relative_to(ROOT))
        if rel.startswith(".git") or rel in PERSONAL_ALLOW or "package-lock" in rel or "node_modules" in rel:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for m in email.finditer(text):
            addr = m.group(0)
            if (addr.endswith("@users.noreply.github.com") or "example.com" in addr
                    or addr.startswith("git@") or re.fullmatch(r"[\w.-]+@\d[\w.]*", addr)):
                continue
            problems.append(f"{rel}: email {m.group(0)}")
        for m in phone.finditer(text):
            problems.append(f"{rel}: phone-like {m.group(0)}")
    result("personal: no email or phone outside the citation files", not problems, "; ".join(problems[:6]))


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def check_models():
    rows = list(csv.DictReader((ROOT / "data/per_city_model.csv").open(encoding="utf-8")))
    modelled = [r for r in rows if (r.get("model") or "").strip() not in ("", "-")]
    cards = {}
    for p in sorted((ROOT / "data/models").glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if "city" in data:
            cards[norm(data["city"])] = p.name
    missing = [r["city"] for r in modelled if norm(r["city"]) not in cards]
    mismatched = [f"{c} has city {n} with no row in per_city_model.csv" for n, c in cards.items()
                  if not any(norm(r["city"]) == n for r in rows)]
    notes.append(f"models: {len(modelled)} cities carry a model, {len(cards)} card(s) in data/models")
    result("models: every modelled city has a matching card", not missing and not mismatched,
           (f"{len(missing)} modelled cities have no card: {', '.join(missing[:8])}. " if missing else "")
           + "; ".join(mismatched[:4]))


def main():
    print("Validating what the tree claims.\n")
    check_numbers()
    check_direction()
    check_placeholders()
    check_links()
    check_personal()
    check_models()
    print()
    for n in notes:
        print("note  " + n)
    if failures:
        print(f"\n{len(failures)} check(s) failed")
        return 1
    print("\nall checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
