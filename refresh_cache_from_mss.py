"""Refresh market_cache.json from saved MSS pages (mss_pages/). Rebuilt
19 Nov 2026: the live MSS site is not reachable from the build machine, so
each weekly MSS package's pages are copied into mss_pages/ and read here."""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).parent

def txt(s):
    s = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    import html
    return re.sub(r'\s+', ' ', html.unescape(s))

def grab(t, pat):
    m = re.search(pat, t)
    return m.group(1) if m else None

def parse_lms(raw):
    """The 7 Dec 2026 MSS package ("MSS_Dec2-37"): a CST Market Intelligence
    band -- h2.lms-head, p.lms-news, two capsules (CURRENT MARKET flag and
    MOMENTUM), p.lms-read -- and gauge cards "Success Rate 69% 159 sales",
    "Total (Town) Homes Under Contract 38%", "Avg. Days on Market 39",
    "% Listed in Last 30 Days 42%"."""
    import html as _h
    if 'class="mssed"' in raw:
        return parse_mssed(raw)
    def one(cls):
        m = re.search(r'<(?:h2|p|div)[^>]*class="[^"]*\b' + cls + r'\b[^"]*"[^>]*>(.*?)</(?:h2|p|div)>', raw, re.S)
        return txt(m.group(1)).strip() if m else None
    head, sub, read = one("lms-head"), one("lms-news"), one("lms-read")
    caps = [(c, txt(b).strip()) for c, b in re.findall(
        r'<div class="lms-cap (\w+)">(.*?)</div>', raw, re.S)]
    cap = caps[0][1] if caps else None
    t = txt(raw)
    st = {
        "under_contract": grab(t, r'Total (?:Town )?Homes Under Contract (\d+%)'),
        "uc_30": grab(t, r'% Listed in Last 30 Days (\d+%)') or grab(t, r'(\d+%) of the homes listed in the last 30 days went under contract'),
        "avg_dom": grab(t, r'Avg\. Days on Market (\d+)'),
        "success_rate": grab(t, r'Success Rate (\d+%) \d+ sales'),
        "uc_14": grab(t, r'and (\d+%) of the listin\w* here went under contract in the last 14 days'),
    }
    low = (sub or "").lower().replace("’", "'")
    ctl = ("Buyer's" if "buyer's market" in low else "Seller's" if "seller's market" in low
           else "Neutral" if ("neutral" in low or "balanced" in low) else None)
    if not ctl and caps:
        ctl = {"red": "Buyer's", "green": "Seller's", "yellow": "Neutral"}.get(caps[0][0])
    st["control"] = ctl
    st["_sub"] = sub
    st["_momentum"] = caps[1][1] if len(caps) > 1 else None
    asof = grab(t, r'Week of ([A-Z][a-z]+ \d+, \d{4})')
    return {k: v for k, v in st.items() if v}, head, cap, read, asof


def uc_from_text(t):
    """% of all listings under contract on the Dec 9 2026 pages: the tile
    "% Under Contract 57%", the sub-headline "57% of Inventory Under
    Contract", or the read "43% of the 14 homes standing today have no
    contract" (100 - 43)."""
    v = (grab(t, r'% Under Contract (\d+%)')
         or grab(t, r'(\d+%) of (?:Inventory|All Listings|Listings) Under Contract'))
    if v:
        return v
    nc = grab(t, r'(\d+)% of the \d+ (?:new |town )?homes standing today have no contract')
    return f"{100 - int(nc)}%" if nc else None


def parse_mssed(raw):
    """The 9 Dec 2026 MSS package ("MSS_Dec9"): the band leads with
    p.mssed-mk (market name), h2.lms-head, p.mssed-cm, h3.mssed-sub and tiles
    (Success Rate, DOM recent contracts, DOM rest of market), then the flag
    capsule and p.lms-read. The gauge groups are Momentum ("New Listings
    Under Contract", "Of Those, Contingent", "Days to Contract", "Days on
    Market, The Rest"), Current Market ("Success Rate 72% 13 of 18 listings
    that ended", "Sold Above List Price", "Avg. Days on Market") and Year to
    Date. There is no Total Homes Under Contract gauge any more."""
    def one(tag, cls):
        m = re.search(r'<' + tag + r'[^>]*class="[^"]*\b' + cls + r'\b[^"]*"[^>]*>(.*?)</' + tag + '>', raw, re.S)
        return txt(m.group(1)).strip() if m else None
    mk, head = one("p", "mssed-mk"), one("h2", "lms-head")
    sub, read = one("h3", "mssed-sub"), one("p", "lms-read")
    if mk and head and not head.lower().startswith(mk.lower()):
        head = f"{mk}: {head}"
    caps = [(c, txt(b).strip()) for c, b in re.findall(
        r'<div class="lms-cap (\w+)">(.*?)</div>', raw, re.S)]
    cap = caps[0][1] if caps else None
    mm = re.search(r'class="cmi-gt">Momentum<.*?class="gauge-head"><span>(.*?)</span>', raw, re.S)
    mom = txt(mm.group(1)).strip() if mm else None
    t = txt(raw)
    st = {
        "under_contract": uc_from_text(t),
        # "0% no new listings in the last 30 days" is not a 0% result: there was nothing to sell.
        "uc_30": None if re.search(r'New Listings Under Contract 0% no new listings', t) else grab(t, r'New Listings Under Contract (\d+%)') or grab(t, r'Under Contract \(Last 30 Days\) (\d+%)'),
        "avg_dom": grab(t, r'Avg\. Days on Market (\d+)'),
        "success_rate": grab(t, r'Success Rate (\d+%) (?:\d+ sales|\d+ of \d+ listings)') or grab(t, r'Success Rate (\d+%)'),
    }
    low = " ".join(x for x in (sub, read) if x).lower().replace("’", "'")
    ctl = ("Buyer's" if "buyer's market" in low else "Seller's" if "seller's market" in low
           else "Neutral" if ("neutral" in low or "balanced" in low) else None)
    if not ctl and caps:
        ctl = {"red": "Buyer's", "green": "Seller's", "yellow": "Neutral"}.get(caps[0][0])
    st["control"] = ctl
    st["_sub"] = sub
    st["_momentum"] = mom
    st["_mssed"] = True
    asof = grab(t, r'Week of ([A-Z][a-z]+ \d+, \d{4})') or grab(t, r'Last Updated: ([A-Z][a-z]+ \d+, \d{4})')
    return {k: v for k, v in st.items() if v}, head, cap, read, asof


def parse(path):
    _raw = path.read_text(encoding="utf-8", errors="ignore")
    if 'class="lms-head"' in _raw:
        return parse_lms(_raw)
    t = txt(_raw)
    head = grab(t, r'Current Market Conditions (\w+ Control the [^.]*? Market|[^.]*? Market is Neutral)')
    # The Dec 2026 MSS writes a new kind of headline ("Reston Family Homes:
    # 70% of Listings Sell", "Realtors Are Failing to Find Buyers for 44% of
    # Herndon Family Homes") followed by a "Realtors failed to find buyers"
    # paragraph. Read that headline and paragraph when the old one is absent.
    sub = None
    if not head:
        head = grab(t, r'Current Market Conditions (.+?) (?=Realtors failed to find buyers)')
        sub = grab(t, r'(Realtors failed to find buyers.+?) (?=(?:STRONG |WEAK )?(?:BUYER|SELLER)[’\']S MARKET|NEUTRAL MARKET|BALANCED MARKET)')
    cap = grab(t, r"((?:STRONG |WEAK )?(?:BUYER|SELLER)[’']S MARKET[^0-9]*?FLAG|NEUTRAL MARKET[^0-9]*?FLAG|BALANCED MARKET)")
    read = grab(t, r'FLAG (\d+% of the homes listed in the last 30 days went under contract[^.]*\.)')
    st = {
        "under_contract": grab(t, r'Total Homes Under Contract (\d+%)'),
        "uc_30": grab(t, r'Under Contract \(Last 30 Days\) (\d+%)'),
        "avg_dom": grab(t, r'Days on Market, Active & Under Contract (\d+)'),
        "success_rate": grab(t, r'Sold or Withdrawn in the Last 90 Days.*?Success Rate (\d+%)'),
        "uc_14": grab(t, r'and (\d+%) of the listin\w* here went under contract in the last 14 days'),
    }
    if not st.get("uc_30"):
        st["uc_30"] = grab(t, r'(\d+%) of the homes listed in the last 30 days went under contract')
    ctl = None
    if head:
        ctl = "Buyer's" if head.startswith("Buyers") else "Seller's" if head.startswith("Sellers") else "Neutral"
    # The new headlines do not name who is in control; the capsule does.
    if cap and not (head or "").startswith(("Buyers", "Sellers")):
        cu = cap.upper()
        ctl = "Seller's" if "SELLER" in cu else "Buyer's" if "BUYER" in cu else "Neutral"
    st["control"] = ctl
    st["_sub"] = sub
    asof = grab(t, r'AS OF ([A-Z]+ \d+, \d{4})') or grab(t, r'Week of ([A-Z][a-z]+ \d+, \d{4})')
    return {k: v for k, v in st.items() if v}, head, cap, read, asof

def main():
    # Casey, 2 Dec 2026: crowded map pins are spread apart (mss_declutter.py).
    import mss_declutter as _md
    _md.main([str(HERE / 'mss_pages'), str(HERE / 'mss_pages_townhome')])
    cache_f = HERE / "market_cache.json"
    cache = json.loads(cache_f.read_text())
    n = 0
    no_uc = []
    # Casey, 24 Nov 2026: the town home MSS (csttownhomes.netlify.app) uses
    # the same page names as the detached MSS, so its pages live in
    # mss_pages_townhome/ and are cached under "TH_" + page name.
    pages = [(f, f.stem) for f in sorted((HERE / "mss_pages").glob("*_Market_Snapshot.html"))]
    pages += [(f, "TH_" + f.stem) for f in sorted((HERE / "mss_pages_townhome").glob("*_Market_Snapshot.html"))]
    for f, slug in pages:
        st, head, cap, read, asof = parse(f)
        sub = st.pop("_sub", None)
        mom = st.pop("_momentum", None)
        mssed = st.pop("_mssed", False)
        if not (st.get("under_contract") or (mssed and st.get("success_rate"))):
            continue
        if not st.get("under_contract"):
            no_uc.append(slug)
        e = cache.setdefault(slug, {})
        old = e.get("stats") or {}
        if mssed and not st.get("uc_30"):
            old.pop("uc_30", None)   # never carry last week's share over a week with no new listings
        if slug == "Prince_William_County_Market_Snapshot" and not st.get("under_contract"):
            # Its page has said "% Under Contract: Not available" since 9 Dec 2026; the 22% shown until
            # 30 Dec was the 2 Dec page's. Show no share rather than an old one.
            old.pop("under_contract", None)
        old.update(st)
        e["stats"] = old
        if head:
            e["headline"] = head
            c = e.setdefault("conditions", {})
            c["headline"] = head
            if cap: c["capsule"] = cap
            if read: c["read"] = read
            if asof: c["meta"] = re.sub(r"AS OF .*", f"AS OF {asof}", c.get("meta", "")) or f"AS OF {asof}"
            c["stats"] = [[st.get("success_rate", ""), "Success rate"],
                          [st.get("under_contract", ""), "Under contract"],
                          [st.get("avg_dom", ""), "Days on market, active and pending"],
                          [st.get("uc_30", ""), "Under contract on homes listed 30 days"]] + (
                          [[st["uc_14"], "Of all listings, under contract in 14 days"]] if st.get("uc_14") else [])
            if c.get("capsule"):
                c["flags"] = 2 if "DOUBLE" in c["capsule"] else 1
                cu = c["capsule"].upper()
                col = "green" if "GREEN" in cu else "red" if "RED" in cu else "yellow" if "YELLOW" in cu else None
                if col:
                    c["flag_color"] = col
                    c["flag_hex"] = {"green": "#1B9E4B", "red": "#B3261E", "yellow": "#F2C117"}[col]
            if mom:
                c["momentum"] = mom
            if sub:
                c["sub"] = sub
                c.pop("headline_figure", None)
        e["refreshed_from"] = f"{f.parent.name} ({asof or 'Nov 11, 2026'})"
        n += 1
    cache_f.write_text(json.dumps(cache, indent=1))
    print(f"refreshed {n} markets")
    # Casey, 15 Dec 2026: "Two Windows for <Town> Sellers" page per resale
    # market (mss_windows/), linked from its snapshot page.
    import market_windows
    market_windows.main([])
    if no_uc:
        print(f"{len(no_uc)} page(s) carry no % under contract (kept last value): " + ", ".join(no_uc))

if __name__ == "__main__":
    main()
