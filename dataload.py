"""Load the validation dataset, assembling it from parts if you keep it that way.

The dataset itself is not in this repository: the Indian station readings are not
redistributable (see docs/DATA.md for the sources, their licences and the rebuild
steps). Put your own build at data/dataset.csv, or keep it as
data/dataset.csv.part1 ... partN and this helper joins the parts on first read.
"""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data"
FULL = DATA / "dataset.csv"
PARTS = sorted(DATA.glob("dataset.csv.part*"))


def assemble():
    if FULL.exists() or not PARTS:
        return FULL
    with open(FULL, "w", encoding="utf-8", newline="") as out:
        for part in PARTS:
            out.write(part.read_text(encoding="utf-8"))
    return FULL


def load_rows():
    """Rows of the validation dataset as dicts (region, site_id, date, persistence, cams, actual)."""
    import csv
    path = assemble()
    if not path.exists():
        raise SystemExit(
            "no dataset at data/dataset.csv: the station readings are not redistributed, "
            "see docs/DATA.md for the sources, their licences and the rebuild steps")
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
