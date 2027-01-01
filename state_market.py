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


COUNTS = Path(__file__).resolve().parent / "mss_counts.json"


def counts(raw):
    """{market page: its listings now} from a front page's town table: n listed, uc % under contract,
    pending, contingent. The table leaves the split at 0 / 0 for small markets; those read None."""
    out = {}
    week = re.search(r"Week of (\w+ \d+, \d{4})", re.sub(r"<[^>]+>", " ", raw))
    for m in re.finditer(r"var DATA\s*=\s*(?=\{)", raw):
        for seg, rows in json.JSONDecoder().raw_decode(raw[m.end():])[0].items():
            for x in rows:
                h = x.get("href")
                h = h.get(seg) if isinstance(h, dict) else h
                if not h or not x.get("n") or x.get("uc") is None:
                    continue
                pnd, ac, nuc = x.get("pnd") or 0, x.get("ac") or 0, x.get("nuc")
                if nuc is None or x.get("ucn") != x["n"] or round(100 * nuc / x["n"]) != x["uc"]:
                    continue
                ok = pnd + ac == nuc
                out[h.rstrip("/").split("/")[-1].removesuffix(".html").lower()] = {
                    "week": week and week.group(1), "n": x["n"], "uc": x["uc"], "under": nuc,
                    "pending": pnd if ok else None, "contingent": ac if ok else None}
    return out


def now(p):
    """The home's market today: {uc, active, contingent, pending}, all of one count, or None.
    Casey, 29 Dec 2026: "On roadmap under current market add % Under contract-Buyers market then next
    line # active, # Contingent # Pending". The split comes from the front page's town table, or for a
    small market from its own page's list when that list holds every home counted."""
    import html as _h
    f = market_freeze.src("mss_counts.json")
    if p.get("market_frozen") and f == COUNTS:
        return None                     # the Sample's saved week has no such table
    slug = ((p.get("market") or {}).get("slug") or "").lower()
    c = json.loads(f.read_text()).get(slug) if f.exists() else None
    if not c:
        return None
    pend, cont = c["pending"], c["contingent"]
    if pend is None:
        import roadmap_story
        raw = roadmap_story.market_raw(p) or ""
        i = raw.find("Active and Under Contract</div>")
        j = raw.find('class="hm-head"', i + 40)
        st = [_h.unescape(x).split("\u00b7")[-1].strip() for x in re.findall(r'class="hm-a">([^<]*)<', raw[i:j if j > 0 else None])] if i > 0 else []
        if len(st) == c["n"] and sum(x in ("Pending", "Contingent") for x in st) == c["under"]:
            pend, cont = st.count("Pending"), st.count("Contingent")
    return {"week": c["week"], "n": c["n"], "uc": c["uc"], "active": c["n"] - c["under"], "contingent": cont, "pending": pend}


def side(uc):
    return "Buyer\u2019s" if uc < 40 else "Neutral" if uc <= 60 else "Seller\u2019s"


def es_line(p):
    """Over the Executive Summary's market boxes. Casey, 30 Dec 2026: "in the window section of exec
    summary Title of market then % UC and buyers or sellers market". Same % as under "The Current Market";
    "es_market_line": false on the property leaves it off."""
    import html as _h
    import roadmap_story
    c = now(p) if p.get("es_market_line", True) else None
    if not c:
        return ""
    info = roadmap_story.market_figures(p)[1] or {}
    kind = info.get("kind", "Home")
    name = " ".join(x for x in (info.get("town"), info.get("seg"), "" if kind == "Home" else kind, "Market") if x)
    return (f'<!--UCM--><p class="es-ucm" style="margin:12px 0 4px;text-align:center;font:700 19px/1.35 Georgia,serif;color:#1F2A44">'
            f'{_h.escape(name)}: {c["uc"]}% Under Contract &ndash; {side(c["uc"])} Market</p><!--/UCM-->\n')


def now_lines(p):
    """The two lines under "The Current Market" on the Roadmap's map, or ""."""
    import html as _h
    import roadmap_story
    c = now(p)
    if not c:
        return ""
    info = roadmap_story.market_figures(p)[1] or {}
    kind = info.get("kind", "Home")
    name = " ".join(x for x in (info.get("town"), info.get("seg"), "" if kind == "Home" else kind + "s") if x)
    two = "" if c["pending"] is None else (f'<div class="rmm-n2">{c["active"]} Active, {c["contingent"]} Contingent, '
                                           f'{c["pending"]} Pending</div>')
    return (f'<!--NOW--><div class="rmm-now" style="text-align:center;margin:-4px 0 12px;font:600 14px/1.5 Georgia,serif;color:#5A5446">'
            f'<div class="rmm-n1">{_h.escape(name)}: {c["uc"]}% Under Contract &ndash; {side(c["uc"])} Market</div>{two}</div><!--/NOW-->')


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
    k = json.loads(COUNTS.read_text()) if COUNTS.exists() else {}
    for f in sys.argv[1:]:
        k.update(counts(Path(f).read_text(encoding="utf-8", errors="ignore")))
    COUNTS.write_text(json.dumps(k, indent=1) + "\n")
    STORE.write_text(json.dumps(d, indent=1) + "\n")
    print(json.dumps(d, indent=1))
