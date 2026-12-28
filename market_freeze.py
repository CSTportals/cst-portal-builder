"""A property whose market figures never move. Casey, 28 Dec 2026: "don't
change original stats from Sample. That shows what it was at the time."

"market_frozen": "frozen_market/sample" on the property names a folder that
holds its week's market_cache.json entry, mss_pages/ page and mss_state.json.
Those are read in place of the weekly files, and the page-open refresh
(live_mss.py) is left off. Weekly loads and refresh_cache_from_mss.py never
write there. Files the folder does not hold come from the weekly set.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = None


def activate(p):
    """Called by the builders as soon as the property file is read."""
    global FOLDER
    FOLDER = HERE / p["market_frozen"] if p.get("market_frozen") else None
    if FOLDER and not (FOLDER / "market_cache.json").exists():
        raise SystemExit(f"market_frozen: no saved figures in {FOLDER}")


def src(name):
    """The frozen copy of a market file when this property has one."""
    f = FOLDER / name if FOLDER else None
    return f if f and f.exists() else HERE / name
