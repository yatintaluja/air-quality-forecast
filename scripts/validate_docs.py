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
SITE = ["web/index.html", "web/how-it-works.html", "web/what-we-tested.html"]
DOC_TABLES = ["README.md", "MODEL_CARD.md", "docs/RESULTS.md", "docs/CASE_STUDY_transport.md",
              "docs/PAPER.md", "docs/MODEL_DIGEST.md", "docs/VALIDATION.md"]
MARKERS = ("external", "recorded", "documented in", "standard", "cited", "not our own measurement")
OPTIONAL = {"data/waqi-config.js", "data/validation_log.csv", "data/aq_fc_today.json"}
SKIP_NUMBERS = {str(i) for i in range(0, 13)}
PERSONAL_ALLOW = {"LICENSE", "CITATION.cff", "docs/PAPER.md", "README.md", "pyproject.toml"}
# Generated artefacts: written by the pipeline, not by hand. Grid cell ids and model
# values can land on a run of digits that the phone pattern below reads as a number,
# so they are skipped here and the rule stays strict for hand-written content.
GENERATED_ALLOW = {"data/grid_latest.json"}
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
    # VALIDATION.md quotes open gaps on purpose; counting it would make its own examples pass.
    corpus = tree_corpus(set(SITE) | {"docs/VALIDATION.md"})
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
        if (rel.startswith(".git") or rel in PERSONAL_ALLOW or rel in GENERATED_ALLOW
                or "package-lock" in rel or "node_modules" in rel):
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
    """Every city the site presents as modelled has a usable row behind it.

    The site does not read cards; it reads data/per_city_model.csv and shows each row's error. So the
    check is on that file: a row that claims a model must carry a city and a numeric error, and every
    city in the published feed must be one of those rows.
    """
    path = ROOT / "data/per_city_model.csv"
    if not path.exists():
        result("models: every modelled city has a usable row", False, "data/per_city_model.csv is missing")
        return
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    not_modelled = ("", "-", "INSUFFICIENT DATA")
    modelled = [r for r in rows if (r.get("model") or "").strip().upper() not in not_modelled]
    bad = []
    for r in modelled:
        city = (r.get("city") or "").strip()
        err = (r.get("season_MAE") or "").strip()
        if not city:
            bad.append("a row with a model but no city")
            continue
        try:
            if float(err) <= 0:
                bad.append(f"{city} has season_MAE {err!r}")
        except ValueError:
            bad.append(f"{city} has no usable season_MAE ({err!r})")
    names = {norm(r.get("city") or "") for r in modelled}
    feed = ROOT / "data/forecast_today.csv"
    unlisted = []
    if feed.exists():
        for r in csv.DictReader(feed.open(encoding="utf-8")):
            c = norm(r.get("city") or "")
            if c and c not in names:
                unlisted.append(r.get("city"))
    notes.append(f"models: {len(modelled)} rows in per_city_model.csv carry a model")
    result("models: every modelled city has a usable row", not bad and not unlisted,
           "; ".join(bad[:4]) + (" " if bad and unlisted else "")
           + (f"feed cities with no modelled row: {', '.join(unlisted[:6])}" if unlisted else ""))


FEED_COLUMNS = ["city", "date", "forecast", "model", "same_as_yesterday"]


def check_feed():
    path = ROOT / "data/forecast_today.csv"
    if not path.exists():
        result("feed: data/forecast_today.csv is present, dated and shaped", False,
               "the file is missing; the site's staleness guard shows a visible failure without it")
        return
    rows = list(csv.reader(path.open(encoding="utf-8")))
    if not rows:
        result("feed: data/forecast_today.csv is present, dated and shaped", False, "the file is empty")
        return
    header, body = rows[0], [r for r in rows[1:] if any(c.strip() for c in r)]
    problems = []
    if header != FEED_COLUMNS:
        problems.append(f"header is {','.join(header)}, expected {','.join(FEED_COLUMNS)}")
    if not body:
        problems.append("no rows")
    for r in body:
        if len(r) < 3:
            problems.append(f"short row {r}")
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r[1].strip()):
            problems.append(f"{r[0]!r} has date {r[1]!r}")
        try:
            float(r[2])
        except ValueError:
            problems.append(f"{r[0]!r} has forecast {r[2]!r}")
    dates = sorted({r[1].strip() for r in body if len(r) > 1})
    notes.append(f"feed: {len(body)} rows dated {dates[0]} to {dates[-1]}" if dates else "feed: no dates")
    result("feed: data/forecast_today.csv is present, dated and shaped", not problems,
           "; ".join(problems[:5]))


def check_fires():
    """The cached VIIRS snapshot the map reads: present, parseable, and dated."""
    path = ROOT / "data/fires-viirs375.json"
    if not path.exists():
        result("fires: data/fires-viirs375.json is present, parseable and dated", False,
               "the snapshot is missing; the map falls back to the copy shipped with the deploy")
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        result("fires: data/fires-viirs375.json is present, parseable and dated", False, f"unparseable: {exc}")
        return
    problems = []
    if not isinstance(data, dict):
        problems.append("not a JSON object")
    else:
        gen = str(data.get("generated") or "")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z", gen):
            problems.append(f"generated is {gen!r}")
        else:
            year = int(gen[:4])
            if not 2019 <= year <= 2100:
                problems.append(f"generated year is {year}")
        fires = data.get("fires")
        if not isinstance(fires, list) or not fires:
            problems.append("no fires array")
        elif data.get("count") is not None and data.get("count") != len(fires):
            problems.append(f"count {data.get('count')} does not match {len(fires)} rows")
        if not data.get("sources"):
            problems.append("no sources")
    notes.append(f"fires: {data.get('count', '?')} detections generated {data.get('generated', '?')}"
                 if isinstance(data, dict) else "fires: unreadable")
    result("fires: data/fires-viirs375.json is present, parseable and dated", not problems,
           "; ".join(problems[:5]))


def main():
    print("Validating what the tree claims.\n")
    check_numbers()
    check_direction()
    check_placeholders()
    check_links()
    check_personal()
    check_models()
    check_feed()
    check_fires()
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
