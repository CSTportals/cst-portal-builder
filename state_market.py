"""Virginia's own figures, shown beside the home's market on the Executive
Summary. Casey, 28 Dec 2026 (26110 Jawaher): "Remove Micro markets until I iron
them out. Go back to VA compared to Aldie Family."

Source: the MSS front pages (index, th_index, co_index on
cstmarketupdate.netlify.app), whose "Select Your Market" panel sets a market's
numbers next to the state's. Kept in mss_state.json; refresh it with each
weekly MSS package:

    python3 state_market.py <index.html> [<th_index.html> <co_index.html>]

Each row: contracts (Last 30 %), won / new (its count), dom_uc, dom_rest, oa_uc
and oa_rest (% of assessment), and sr (Success Rate) from the front page's
Virginia story: printed there, or 100 minus its "N% of Listings Withdrawing
Unsold". withdrew / missed: homes that missed the window and withdrew, for
the Two Windows page (top_tabs.py). A figure the page does not carry stays None.
"""
import html
import json
import market_freeze
import re
import sys
from pathlib import Path

STORE = Path(__file__).resolve().parent / "mss_state.json"


def parse(raw):
    m = re.search(r'var D=(?=\{"all")', raw)
    rows = json.JSONDecoder().raw_decode(raw[m.end():])[0]["all"]
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", "", raw))))
    week = re.search(r"Week of (\w+ \d+, \d{4})", text)
    out = {}
    for key, r in rows.items():
        st, ty, seg = key.split("|")
        if st != "VA":
            continue
        sr = None
        s = re.search(rf"VIRGINIA {seg.upper()} HOME MARKET(.{{0,500}})", text) if ty == "R" else None
        if s:
            a = re.search(r"Success Rate (\d+)%", s.group(1))
            b = re.search(r"With (\d+)% of Listings Withdrawing Unsold", s.group(1))
            sr = int(a.group(1)) if a else 100 - int(b.group(1)) if b else None
        out[f"{ty}|{seg}"] = {"week": week and week.group(1), "contracts": r[0], "won": r[1], "new": r[2], "dom_uc": r[6],
                              "dom_rest": r[7], "oa_uc": r[10], "oa_rest": r[11], "sr": sr,
                              "withdrew": r[8], "missed": r[9]}
    return out


def figures(info):
    """Virginia's row for the home's property type and segment, or None."""
    ty = {"Home": "R", "Town Home": "TH", "Condo": "CO"}.get(info.get("kind", "Home"))
    if not ty or not info.get("seg") or not STORE.exists():
        return None
    return json.loads(market_freeze.src("mss_state.json").read_text()).get(f"{ty}|{info['seg']}")


if __name__ == "__main__":
    d = json.loads(STORE.read_text()) if STORE.exists() else {}
    for f in sys.argv[1:]:
        new = parse(Path(f).read_text(encoding="utf-8", errors="ignore"))
        want = "TH" if "th_index" in f.lower() else "CO" if "co_index" in f.lower() else "R"
        d.update({k: v for k, v in new.items() if k.startswith(want + "|")})
    STORE.write_text(json.dumps(d, indent=1) + "\n")
    print(json.dumps(d, indent=1))
