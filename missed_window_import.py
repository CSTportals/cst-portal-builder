"""Load the missed-window withdrawal rate from the weekly MSS raw
statistics workbook (CST_MSS_Raw_Statistics_<date>.xlsx) into
data/missed_window.json.

Casey, 20 Dec 2026: every Roadmap's window stats end with
"<Town> homes that miss the 30 day selling window take N times longer to
sell for N% less and have a N% chance of withdrawing."
  withdraw = Withdrawn/Expired/Cancelled / DOM Rest (homes)   <- this file
  times    = DOM Rest / DOM Contracts   (roadmap_story, from the tiles)
  less     = % of assessment, DOM Contracts minus DOM Rest   (roadmap_story)
Rows are keyed by the MSS page slug taken from each row's Market Snapshot URL
(county pages too; County Comparison and Navigator rows are skipped).

Usage: python3 missed_window_import.py CST_MSS_Raw_Statistics_Dec16.xlsx
"""
import json
import sys
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "missed_window.json"


def slugs():
    m = {f.stem.lower(): f.stem for f in (HERE / "mss_pages").glob("*.html")}
    m.update({"th_" + f.stem.lower(): "TH_" + f.stem for f in (HERE / "mss_pages_townhome").glob("*.html")})
    return m


def main(xlsx):
    ws = openpyxl.load_workbook(xlsx, data_only=True, read_only=True)["Raw Statistics"]
    rows = ws.iter_rows(values_only=True)
    h = next(rows)
    known = slugs()
    out = {}
    week = None
    for r in rows:
        d = dict(zip(h, r))
        week = week or d.get("Data Date (MLS export / Last Updated)")
        if d.get("Geography Level") not in ("Local market", "County (county page)"):
            continue
        key = str(d.get("Market Snapshot URL") or "").rstrip("/").rsplit("/", 1)[-1].lower()
        slug = known.get(key)
        wd, rest = d.get("Withdrawn / Expired / Cancelled (count)"), d.get("DOM Rest (homes)")
        if not slug or not isinstance(wd, (int, float)) or not isinstance(rest, (int, float)) or rest <= 0:
            continue
        out[slug] = {"withdraw": round(100 * wd / rest), "withdrawn": wd, "missed": rest}
    doc = {"_about": __doc__.strip().splitlines()[0] + f" Data date: {week}. Source: {Path(xlsx).name}.",
           "_week": str(week), **dict(sorted(out.items()))}
    OUT.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"{len(out)} markets -> {OUT.relative_to(HERE)} ({week})")


if __name__ == "__main__":
    main(sys.argv[1])
