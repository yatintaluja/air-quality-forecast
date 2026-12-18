#!/usr/bin/env python3
"""Generate the invented dashboard pages the container tests run on.

These are not aqi.in data. aqi.in's terms do not allow redistributing an extract of their pages, so
what ships here is a page with the same shape and invented numbers: the same hidden table, the same
half-hourly rows, the same "Last Updated" line. `fetch_inputs.py` cannot tell them from a saved page,
which is the point: the container path, the parse and the model are exercised for real, on data that
is ours to publish.

Run it after changing the shape the parser expects:  python3 docker/fixtures/make.py
"""
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent / "dashboards"
CITIES = {
    "karnal": 140, "ludhiana": 165, "amritsar": 120, "jalandhar": 155, "patiala": 150,
    "panipat": 135, "delhi": 190, "gurgaon": 185, "noida": 175,
    "greater-noida": 180, "ghaziabad": 200, "faridabad": 188,
}
STAMP = "2026-01-01 09:30"          # a fixed date, so the fixture never pretends to be today


def rows(base):
    """48 half-hourly values on a smooth daily curve, from 07:00 round to 07:00."""
    out = []
    for i in range(48):
        hour = (i * 0.5 + 7.0) % 24
        value = round(base + 22 * math.sin((hour - 6) / 24 * 2 * math.pi) + (i % 3))
        clock = int(hour) % 12 or 12
        label = f"{clock}:{'30' if i % 2 else '00'}{'am' if hour < 12 else 'pm'}"
        out.append((label, value))
    return out


def page(city, base):
    body = "".join(f"<tr><td>{label}</td><td>{value}</td></tr>" for label, value in rows(base))
    return (
        "<!doctype html><html><head><title>{city} Air Quality Index (AQI) : fixture</title></head>"
        "<body><main><p>Last Updated: <strong>{stamp}</strong> (Local Time)</p>"
        '<div class="chart-view"><table aria-hidden="true">'
        "<thead><tr><th>Time</th><th>{city}</th></tr></thead><tbody>{body}</tbody>"
        "</table></div></main></body></html>"
    ).format(city=city.capitalize(), stamp=STAMP, body=body)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for city, base in CITIES.items():
        (OUT / f"{city}.html").write_text(page(city, base), encoding="utf-8")
    print(f"wrote {len(CITIES)} fixture pages to {OUT}")


if __name__ == "__main__":
    main()
