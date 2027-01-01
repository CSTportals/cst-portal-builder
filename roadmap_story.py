"""Two Windows story at the top of the new-listing Seller Roadmap.

Casey, 15 Dec 2026: "lets see how we can tell more of a story on the
roadmap. Lets start with Two windows story with stats locked in for the
market the home is in. Under that match CST Track Record of % in first 30
days, % contingent 10%, Days on market but for last one put % sold over
list. Then go subject, schools comps etc."

The block sits right under the hero and the Our Standard band, in place of
the old six-figure track record card, and ahead of the Subject strip:

  Two Windows for <Town> Sellers  (Listing Window / Selling Window copy)
  <Town> <Seg> Market   Contracts | Contingencies | DOM Contracts | DOM Rest
  CST Track Record      Under Contract in 30 Days | Contingent | DOM | Sold Over List
  the story in words, the Weak / Moderate / Active / Open legend, sources

Market figures come from the home's own MSS page (p["market"]["slug"] in
mss_pages/) through market_windows.figures -- the same reader as the Two
Windows pages. A figure the page lacks shows "Unavailable"; nothing is
estimated. Town home markets (TH_) read the same figures from the town home
MSS page (mss_pages_townhome/; 5990 Norham, 17 Dec 2026) and are labelled
as town home resale.

Design language from the story-first snapshot: navy #142736, gold #B59A50,
cream #F6F4EE, Georgia headlines, the story first and the numbers second.

Preview on the Sample only until Casey approves: on for prefix "Sample" or
a property with "story_windows": true; "story_windows": false turns it off.
"""
import html as _html
import market_freeze
import re
from pathlib import Path

import market_windows as mw

HERE = Path(__file__).resolve().parent

# CST track record. Approved figures (Seller email / story snapshot, Dec
# 2026): 6 average days on market, 74% sold over list, 90% with no
# inspection -> 10% contingent (Casey, 15 Dec 2026: "% contingent 10%").
CST_DOM = 6
# No % of assessment on the CST track record (Casey, 29 Dec 2026: "remove (113 % of assessment on
# CST track record"); the market boxes keep theirs.
CST_OVER_LIST = 74
CST_CONTINGENT = 10
# Casey, 19 Dec 2026: "In track record Add $296M under it 2026 Volume".
# Casey, 1 Jan 2027: "Change 296 in track record to $284 which is our official production".
CST_VOLUME = "$284M"


def official_volume(h):
    """The team's volume in a page copied from the Market Snapshot, which may still carry the old figure."""
    return re.sub(r"\$296(?:\.9)?M\b", CST_VOLUME, h)


CST_VOLUME_LABEL = "2026 Volume"
SALES = ("templates/Portfolio_Under_1_5M.html", "templates/Luxury_Experience.html")


def cst_first30():
    """Share of the CST sales record (under and over $1.5M, MLS Bright) that
    went under contract within 30 days on market: (pct, hits, total)."""
    doms = []
    for f in SALES:
        path = HERE / f
        if not path.exists():
            continue
        for row in re.findall(r"<tr.*?</tr>", path.read_text(encoding="utf-8"), re.S):
            cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td.*?</td>", row, re.S)]
            if len(cells) >= 3 and cells[2].isdigit():
                doms.append(int(cells[2]))
    if not doms:
        return None, 0, 0
    hit = sum(1 for d in doms if d <= 30)
    return round(100 * hit / len(doms)), hit, len(doms)


def wanted(p):
    # An explicit flag wins. Casey, 17 Dec 2026: a recovery can carry the
    # story too ("add the newest features", 143 Ramoth Church); recoveries
    # stay off unless their property file says "story_windows": true.
    if "story_windows" in p:
        return bool(p["story_windows"])
    if p.get("listing_status") == "recovery" or p.get("recovery"):
        return False
    return p.get("prefix") == "Sample"


def market_raw(p):
    """The home's MSS page HTML, or None."""
    slug = ((p.get("market") or {}).get("slug") or "").strip()
    if not slug:
        return None
    th = slug.upper().startswith("TH_")
    f = market_freeze.src(f"mss_pages_townhome/{slug[3:]}.html") if th else market_freeze.src(f"mss_pages/{slug}.html")
    return f.read_text(encoding="utf-8", errors="ignore") if f.exists() else None


def market_figures(p):
    """(figures, info) for the home's own market, or (None, None)."""
    slug = ((p.get("market") or {}).get("slug") or "").strip()
    if not slug:
        return None, None
    th = slug.upper().startswith("TH_")
    f = market_freeze.src(f"mss_pages_townhome/{slug[3:]}.html") if th else market_freeze.src(f"mss_pages/{slug}.html")
    if not f.exists():
        return None, None
    raw = f.read_text(encoding="utf-8", errors="ignore")
    info = mw.market_info(f.stem, raw)
    info["th"] = th
    # Condo markets (CO_; first 13639 Orchard, 21 Dec 2026): the page names
    # its market "Centreville Family Condos", so keep the town alone.
    info["co"] = slug.upper().startswith("CO_")
    if info["co"]:
        info["town"] = re.sub(r"\s+(Family|Luxury)?\s*Condos?$", "", info["town"]).strip() or info["town"]
    info["kind"] = "Condo" if info["co"] else "Town Home" if th else "Home"
    if info.get("base", "").endswith("_New_Homes"):
        # New construction (first 410 John Marshall, 22 Dec 2026): the page
        # names its market "Vienna New Homes", so keep the town alone.
        info["town"] = re.sub(r"\s+New(\s+Homes?)?$", "", info["town"]).strip() or info["town"]
        info["kind"] = "New Home"
    if th:
        # The town home page names its market "Alexandria Family Town Homes";
        # keep the town alone and say "Town Home" in the labels instead.
        info["town"] = re.sub(r"\s+(Family|Luxury)?\s*Town(\s+Homes?)?$", "", info["town"]).strip() or info["town"]
    fig = mw.figures(raw)
    if fig["contracts"] is None:
        # The county pages (Prince William) title this card differently.
        m = re.match(r"(\d+)%$", mw._card(raw, "Under Contract (Last 30 Days)")[0] or "")
        fig["contracts"] = int(m.group(1)) if m else None
    # Casey, 17 Dec 2026 (1926 Hull, from the newer MSS tiles): DOM Contracts
    # and DOM Rest carry the group's % of assessment in parentheses, and
    # "N% of homes that miss the window withdraw unsold" closes the row.
    for k in ("oa_uc", "oa_rest", "miss_withdraw"):
        fig.setdefault(k, None)
    # The Dec 2026 MSS pages print them: "DOM Contracts in Window 9 (108%)"
    # and "DOM Missed Window 72 (101%)" (1108 Themis, 25 Dec 2026).
    for k, lab in (("oa_uc", "DOM Contracts in Window"), ("oa_rest", "DOM Missed Window")):
        m = re.search(re.escape(lab) + r'</small><strong>[^<]*<span class="asr">\((\d+)%\)', raw)
        if m and fig[k] is None:
            fig[k] = int(m.group(1))
    # Casey, 17 Dec 2026: figures Casey gives for a home (143 Ramoth Church:
    # Contracts 18%, Contingencies 85%) fill in or replace the page's own.
    for k, v in ((p.get("story_figures") or {}).items()):
        if k in fig and v is not None:
            fig[k] = v
    # Casey, 17 Dec 2026 (5990 Norham): "All future roadmaps need those
    # numbers". When neither the MSS page nor the property gives them, the
    # % of assessment comes from the home's own worksheet market snapshot.
    oa_uc, oa_rest = worksheet_oa(p)
    if fig.get("oa_uc") is None and oa_uc is not None:
        fig["oa_uc"] = oa_uc
    if fig.get("oa_rest") is None and oa_rest is not None:
        fig["oa_rest"] = oa_rest
    return fig, info


CONTRACT_ST = {"active under contract", "a/c", "contingent", "pending", "pnd", "contract/show"}
REST_ST = {"active", "act", "withdrawn", "wth", "expired", "exp", "cancelled", "cnl", "temp off", "t/o"}


def worksheet_oa(p):
    """(recent contracts, rest of market) % of assessment from the worksheet
    rows on the property file, each the average of the homes' own ratios:
      contracts = the closed comps (sale / assessment) and the A/C and
                  Pending homes (list / assessment);
      rest      = Active, Withdrawn, Expired, Cancelled and Temp Off homes
                  (list / assessment).
    Coming Soon homes are left out, and so is a ratio under 50% or over 200%
    (a lot-only or missing assessment, e.g. new construction). None for a
    group with no homes."""
    uc, rest = [], []
    for r in (p.get("comps") or {}).get("rows") or []:
        try:
            if r[4] and r[5] and 0.5 <= r[5] / r[4] <= 2:
                uc.append(r[5] / r[4])
        except (IndexError, TypeError):
            pass
    for c in p.get("competition") or []:
        st = str(c.get("status") or "").strip().lower()
        a, lp = c.get("assessment"), c.get("list")
        if not (a and lp) or not 0.5 <= lp / a <= 2:
            continue
        if st in CONTRACT_ST:
            uc.append(lp / a)
        elif st in REST_ST:
            rest.append(lp / a)
    # Casey, 19 Dec 2026 (Sample): "you forgot % of assessment for those who
    # missed window". When the worksheet rows carry no assessments, use the
    # MLS market pull the worksheet came from (Tax Assessed Value column).
    if not (uc and rest):
        puc, prest = _pull_ratios(p)
        uc, rest = uc or puc, rest or prest
    avg = lambda xs: round(100 * sum(xs) / len(xs)) if xs else None
    return avg(uc), avg(rest)


PULL_UC = {"CLS", "A/C", "PND"}
PULL_REST = {"ACT", "WTH", "EXP", "CNL", "T/O", "TEMP OFF"}


def _pull_ratios(p):
    """(contracts, rest) list-or-sale / assessment ratios from the property's
    MLS pull file: "market_pull", local_snapshot.pull, or market_pulls/<prefix>.txt."""
    import csv
    named = p.get("market_pull") or (p.get("local_snapshot") or {}).get("pull")
    cands = [HERE / named] if named else [HERE / "market_pulls" / f"{p.get('prefix')}{x}" for x in (".txt", ".csv")]
    pth = next((c for c in cands if c.exists()), None)
    if not pth:
        return [], []
    num = lambda v: float(re.sub(r"[^0-9.]", "", str(v or "")) or 0)
    uc, rest = [], []
    with open(pth, encoding="utf-8", errors="ignore") as fh:
        rows = csv.DictReader(fh, delimiter="\t" if pth.suffix in (".txt", ".tsv") else ",")
        for r in rows:
            st = str(r.get("Status") or "").strip().upper()
            a = num(r.get("Tax Assessed Value"))
            v = num(r.get("Close Price")) if st == "CLS" else 0
            v = v or num(r.get("List Price"))
            if not (a and v) or not 0.5 <= v / a <= 2:
                continue
            if st in PULL_UC:
                uc.append(v / a)
            elif st in PULL_REST:
                rest.append(v / a)
    return uc, rest


def missed_count(p):
    """(withdrew, missed): the market's homes that missed the 30 day window and
    withdrew unsold, from its MSS page ("(33 of 53)"). None when the page does
    not carry it, and on the frozen Sample, which keeps its own figures."""
    if p.get("market_frozen"):
        return None
    m = re.search(r"withdraw unsold \((\d+) of (\d+)\)", market_raw(p) or "")
    return (int(m.group(1)), int(m.group(2))) if m and int(m.group(2)) else None


def missed_window(p, info=None, fig=None):
    """(times, less, withdraw) for the missed-window line, or None.
    Casey, 20 Dec 2026: "This should be at the bottom of every window stats
    on roadmaps: Chantilly homes that miss the 30 day selling window take 6
    times longer to sell for 2% less and have a 44% chance of withdrawing"
    (the figures were an example; each market gets its own):
      times    = DOM Rest / DOM Contracts, as on the tiles (rounded, 2+)
      less     = % of assessment, DOM Contracts minus DOM Rest (must be > 0)
      withdraw = 100% minus the market's Success Rate (Casey, 20 Dec 2026:
                 "The % chance of withdrawing is 100%- Success rate").
                 Since 29 Dec 2026 (Casey: "all numbers are based on town and
                 market") that is the Success Rate of the homes that missed
                 the window (missed_count), as on the Two Windows page; the
                 whole market's only when the page lacks the count.
    A property's story_figures miss_times / miss_less / miss_chance win
    (miss_withdraw belongs to the older "withdraw unsold" line).
    Any figure missing (or no gap in the right direction): no line."""
    if fig is None or info is None:
        fig, info = market_figures(p)
    fig, info = fig or {}, info or {}
    sr = _success_rate(p)
    n = missed_count(p)
    d = {"withdraw": round(100 * n[0] / n[1]) if n else 100 - sr if sr is not None else None}
    du, dr, ou, orr = fig.get("dom_uc"), fig.get("dom_rest"), fig.get("oa_uc"), fig.get("oa_rest")
    d["times"] = round(dr / du) if du and dr else None
    d["less"] = ou - orr if ou is not None and orr is not None else None
    sf = p.get("story_figures") or {}
    for k, key in (("times", "miss_times"), ("less", "miss_less"), ("withdraw", "miss_chance")):
        if sf.get(key) is not None:
            d[k] = sf[key]
    t, l, w = d["times"], d["less"], d["withdraw"]
    if l is None and info.get("kind") == "New Home" and t is not None and w is not None and t >= 2 and 0 < w <= 100:
        return t, None, w   # New Homes pages carry no % of assessment
    if t is None or l is None or w is None or t < 2 or l <= 0 or not 0 < w <= 100:
        return None
    return t, l, w


def less_text(l):
    """" for N% less", or nothing when the market has no % of assessment."""
    return "" if l is None else f" for {_e(l)}% less"


def window_fact(pct, who):
    """Casey, 21 Dec 2026: "On all 2 window commentary, start with the % of
    30 day contracts with fact then comment" -- the share of the last 30
    days' listings under contract opens the line, then the comment."""
    if pct is None:
        return ""
    return f"{_e(pct)}% of {_e(who)} listed in the last 30 days are under contract. "


def none_listed(p):
    """The market's page says nothing was listed in the last 30 days."""
    raw = market_raw(p)
    return bool(raw) and "no new listings" in (mw._card(raw, "New Listings Under Contract")[1] or "").lower()


def last30_fact(p, fig, who):
    """window_fact for the home's market; a market with no new listings says
    so, so the 90 day share still has its lead-in (Vienna Luxury, 23 Dec 2026)."""
    pct = (fig or {}).get("contracts")
    if pct is None and none_listed(p):
        return f"No {_e(who)} were listed in the last 30 days. "
    return window_fact(pct, who)


def facts_only(p, info, fig, cls):
    """The 30 and 90 day facts on their own, for a market whose figures don't
    support the missed-window comment (its % of assessment gap runs the other
    way, or a figure is missing)."""
    kind = info.get("kind", "Home").lower() + "s"
    seg = (info.get("seg") or "").lower()
    if info.get("kind") == "New Home":
        return ""
    fact, more = last30_fact(p, fig, f"{info['town']} {seg + ' ' if seg else ''}{kind}"), ninety_fact(p, kind)
    return f'<p class="{cls}">{(fact + more).strip()}</p>' if fact and more else ""


def short_money(x):
    """$1,599,999 as $1.6M, $1,775,000 as $1.775M, $999,999 as $1M, $899,000 as $899K."""
    x = int(x)
    if x < 999500:
        return f"${round(x / 1000):,}K"
    return f"${x / 1e6:.4g}M" if x % 5000 == 0 else f"${x / 1e6:.3g}M"


def an(n):
    """"an 8%", "an 11%", "a 36%"."""
    return "an" if str(n).startswith("8") or str(n) in ("11", "18") else "a"


def ninety_pct(p):
    """Share of the last 90 days' listings that went under contract inside 30
    days, from the market's own MSS cards: "6 homes, inside 30 days" out of
    those plus "20 homes that missed the window" (Aldie Family: 6 of 26 =
    23%). A property's story_figures "uc30_90" wins. None when the page does
    not carry exactly one of each count."""
    v = (p.get("story_figures") or {}).get("uc30_90")
    if v is not None:
        return v
    n = ninety_counts(p)
    return round(100 * n[0] / n[1]) if n else None


def ninety_counts(p):
    """The two counts behind ninety_pct: (went under contract inside 30 days, all of them), or None."""
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", market_raw(p) or ""))
    kind = r"(?:new homes?|town ?homes?|homes?|condos?)"
    hit = re.findall(rf"(\d+) {kind}, inside 30 days", t)
    miss = re.findall(rf"(\d+) {kind} that missed the window", t)
    if len(hit) != 1 or len(miss) != 1 or not int(hit[0]) + int(miss[0]):
        return None
    return int(hit[0]), int(hit[0]) + int(miss[0])


def ninety_fact(p, who="homes"):
    """Casey, 28 Dec 2026 (26110 Jawaher): "New rule after % UC in last 30
    days, add % of listings going UC in less than 30 over last 90 days."
    Same day, on the source: use the Market Snapshot count (ninety_pct)."""
    v = ninety_pct(p)
    return "" if v is None else f"Over the last 90 days, {_e(v)}% of the {_e(who)} went under contract in less than 30 days. "


def missed_line(p, info, fig=None):
    if fig is None:
        fig, _ = market_figures(p)
    m = missed_window(p, info, fig)
    if not m:
        return facts_only(p, info, fig, "rst-mw")
    t, l, w = m
    kind = info.get("kind", "Home").lower() + "s"
    seg = (info.get("seg") or "").lower()
    fact = last30_fact(p, fig, f"{info['town']} {seg + ' ' if seg else ''}{kind}")
    fact = fact and fact + ninety_fact(p, kind)
    return (f'<p class="rst-mw">{fact}{_e(info["town"])} {kind} that miss the 30 day selling window take '
            f'{_e(t)} times longer to sell{less_text(l)} and have {an(w)} {_e(w)}% chance of withdrawing.</p>')


def words_on(p):
    """Casey's 31 Dec 2026 wording and boxes: every new build; "window_words": false keeps the older ones. The frozen
    Sample keeps its own until Casey asks."""
    return bool(p.get("window_words", not p.get("market_frozen")))


def window_verdict(pct, won, new):
    """(verdict, rest) of the Listing Window sentence. Casey, 31 Dec 2026, "Listing window rules": under 3 listings, Open
    with a lack of inventory; 20-30% very cautious; 31-40% selective; 41-50% buyers are out; none under contract,
    Closed; then "If it's 0-19% The Window is Closed unless sellers really need to sell"; "0-3 Closed 0%" (none under
    contract is Closed however few the listings); "Over 50 buyers are out. Over 60% buyers are aggressive, over
    70%-Feeding frenzy"."""
    opened, last = "The Listing Window is Open", "in the last 30 days"
    closed, unless = "The Listing Window is Closed", " unless sellers really need to sell, with "
    if new == 0:
        return closed, f"{unless}no homes listed {last}."
    if won == 0:
        return closed, f"{unless}{'only ' * (new < 4)}{new} listing{'s' * (new > 1)} {last} and 0 going under contract."
    if new is not None and new < 3:
        return opened, f" with a lack of inventory, with only {new} home{'s' * (new > 1)} listed {last}."
    if pct is None:
        return "", ""
    n = f"{won} out of {new} listings" if new else f"{pct}% of listings"
    if pct < 20:
        return closed, f"{unless}only {n} going under contract {last}."
    if 20 <= pct <= 30:
        return opened, f", but buyers are very cautious with only {n} going under contract {last}."
    if 31 <= pct <= 40:
        return opened, f", but buyers are selective with {n} going under contract {last}."
    if pct <= 60:
        return opened, f" and buyers are out with {n} going under contract {last}."
    if pct <= 70:
        return opened, f" and buyers are aggressive with {n} going under contract {last}."
    return opened, f" and there is a feeding frenzy with {n} going under contract {last}."


def gold_verdict(pct, won, new):
    """(gold heading, line under it) of the Listing Window box: window_verdict's rules, split as in Casey's picture of
    31 Dec 2026, 8:15 AM ("Yes, this is the look!")."""
    opened, last = "The Listing Window is Open", "going under contract in the last 30 days"
    closed = "The Listing Window is Closed unless sellers really need to sell"
    if new == 0:
        return closed, "No homes were listed in the last 30 days"
    if won == 0:
        return closed, f"{'Only ' * (new < 4)}{new} listing{'s' * (new > 1)} in the last 30 days and 0 going under contract"
    if new is not None and new < 3:
        return opened, f"There is a lack of inventory with only {new} home{'s' * (new > 1)} listed in the last 30 days"
    if pct is None:
        return "", ""
    n = f"{won} out of {new} listings" if new else f"{pct}% of listings"
    if pct < 20:
        return closed, f"Only {n} {last}"
    if pct <= 30:
        return opened, f"Buyers are very cautious with only {n} {last}"
    if pct <= 40:
        return opened, f"Buyers are selective with {n} {last}"
    if pct <= 60:
        return opened, f"Buyers are out with {n} {last}"
    if pct <= 70:
        return opened, f"Buyers are aggressive with {n} {last}"
    return opened, f"There is a feeding frenzy with {n} {last}"


def gold_on(p):
    """The two gold boxes: every new build. "window_gold": false keeps the plain lines, which is what Casey left on the
    homes from before that week (31 Dec 2026: "Just do Sample and this weeks roadmaps. Include tapawingo")."""
    return bool(p.get("window_gold", True))


def window_words(p, fig=None, cls="es-mw"):
    """The text under the two pairs of boxes (in two gold boxes, gold_on), the same on the Executive Summary and the Detailed Roadmap."""
    if fig is None:
        fig, _ = market_figures(p)
    fig = fig or {}
    given = "contracts" in (p.get("story_figures") or {})
    m = None if given else re.match(r"\s*(\d+)\s+of\s+(\d+)", mw._card(market_raw(p) or "", "New Listings Under Contract")[1] or "")
    won, new = (int(m[1]), int(m[2])) if m else (0, 0) if not given and none_listed(p) else (None, None)
    gold = gold_on(p)
    a, b = (gold_verdict if gold else window_verdict)(fig.get("contracts"), won, new)
    share, n = ninety_pct(p), missed_count(p)
    gone = (p.get("story_figures") or {}).get("miss_chance")
    gone = round(100 * n[0] / n[1]) if gone is None and n else gone
    if gone is None and not n and not p.get("market_frozen"):   # a county page gives the share in words, with no count
        w = re.search(r"(\d+)% of the listings that missed the window withdrew", market_raw(p) or "")
        gone = int(w[1]) if w else None
    days = lambda d: f"{d} day" + ("" if d == 1 else "s")
    who = lambda k: "Listings that" if share is None else f"{k}% of the listings"
    rows = []
    if fig.get("dom_uc") is not None:
        rows.append(f"{who(share)} contracted in the window in an average of {days(fig['dom_uc'])}"
                    + (f" and sold at {fig['oa_uc']}% of assessment" if fig.get("oa_uc") is not None else ""))
    if fig.get("dom_rest") is not None:
        rows.append(f"{who(100 - (share or 0))} missed the window and sat for {days(fig['dom_rest'])}"
                    + (f", sold at an average of {fig['oa_rest']}% of assessment" if fig.get("oa_rest") is not None else ""))
    if gone is not None:
        rows.append(f"{gone}% of the listings that missed the window withdrew unsold")
    if gold:   # Casey's picture: "sat for an average of", "sold at", capital A and U
        rows = [x.replace("sat for ", "sat for an average of ").replace("sold at an average of ", "sold at ")
                 .replace("assessment", "Assessment").replace("unsold", "Unsold") for x in rows]
        box = lambda k, head, lines: (f'<div class="{cls} ww-gold" data-ww="{k}"><b>{_e(head)}</b>'
                                      + "".join(f"<i>{_e(x)}</i>" for x in lines) + "</div>")
        return ((box(1, a, [b]) if a else "")
                + (box(2, "The 30 day Selling Window performance over last 90 days", [x + "." for x in rows]) if rows else ""))
    out = f'<p class="{cls}" data-ww="1"><b>{_e(a)}</b>{_e(b)}</p>' if a or b else ""
    if rows:
        out += (f'<p class="{cls}" data-ww="2"><b>The 30 day Selling Window performance over the last 90 days</b><br>'
                + "<br>".join(_e(x) + "." for x in rows) + "</p>")
    return out


ON_MARKET = {"active": "active", "act": "active", "active under contract": "uc", "a/c": "uc", "pending": "uc",
             "pnd": "uc", "contract/show": "uc", "c/s": "soon", "coming soon": "soon"}
OFF_MARKET = {"withdrawn", "wth", "expired", "exp", "cancelled", "canceled", "cnl", "temp off", "t/o"}

# Casey, 27 Dec 2026: "One problem 1 red flag, 2, 2 flags, all three, 3 red
# flags". Drawn, not emoji, so it is red on every device.
RED_FLAG = ('<svg data-red-flag="1" viewBox="0 0 20 22" width="19" height="21" aria-hidden="true" '
            'style="display:inline-block;vertical-align:-3px;margin-right:7px">'
            '<rect x="2" y="1" width="2.4" height="20" rx="1" fill="#5A1010"/>'
            '<path d="M4.4 2h14l-4 5 4 5h-14z" fill="#C00000"/></svg>')
LONG_DOM = 30   # days: past the 30 day selling window


def competition_summary(p, cls="rst-mw"):
    """Casey, 27 Dec 2026 (200 Tapawingo): "We need a competition summary
    under [the missed-window line]: 4 homes on the market, 3 active Avg DOM
    87 days, 8 homes withdrawn." Counted from the worksheet's competition
    rows: on the market = active + under contract, Avg DOM over those homes,
    withdrawn = Withdrawn / Expired / Cancelled / Temp Off rows. Off when the
    rows are the MSS page's own listings, not the worksheet's.
    "competition_summary" on the property: false, or figures that win
    ({"on_market", "active", "dom", "withdrawn"}).
    Later the same day: "Lets call it a Competition Alert! in Red notifying
    the agent we have a problem with long DOM, over 3 to 1 active vs Pending,
    or multiple homes withdrawn ... alert in red but the text in black". Only
    the problems the home has are named; with none it stays the plain summary."""
    given = p.get("competition_summary")
    # Casey, 28 Dec 2026: "hold on competition alerts until I come up with
    # rules" -- off unless the property carries its own figures (200 Tapawingo).
    if not given:
        return ""
    subj = str(p.get("address") or "").strip().lower()
    rows = [c for c in p.get("competition") or [] if c.get("from") != "mss"
            and str(c.get("address") or "").strip().lower() != subj]
    st = lambda c: str(c.get("status") or "").strip().lower()
    on = [c for c in rows if ON_MARKET.get(st(c)) in ("active", "uc")]
    doms = [c["dom"] for c in on if isinstance(c.get("dom"), (int, float))]
    d = {"on_market": len(on), "active": sum(1 for c in on if ON_MARKET[st(c)] == "active"),
         "dom": round(sum(doms) / len(doms)) if doms else None,
         "withdrawn": sum(1 for c in rows if st(c) in OFF_MARKET)}
    d.update(given if isinstance(given, dict) else {})
    if not d["on_market"] and not d["withdrawn"]:
        return ""
    homes = lambda n: f"{n} home" + ("" if n == 1 else "s")
    uc = d["on_market"] - d["active"]
    alert = []
    if d["on_market"] and d["dom"] is not None and d["dom"] > LONG_DOM:
        alert.append(f"Long DOM, averaging {d['dom']} days")
    if d["active"] >= 3 and d["active"] >= 3 * uc:   # 3 to 1 counts (200 Tapawingo)
        # Casey, same day: "1 is contingent not pending" -- each home by its own status.
        pend = sum(1 for c in on if st(c) in ("pending", "pnd"))
        cont = sum(1 for c in on if ON_MARKET[st(c)] == "uc") - pend
        vs = (" and ".join(f"{n} {w}" for n, w in ((cont, "contingent"), (pend, "pending")) if n)
              if uc and cont + pend == uc else f"{uc or 'none'} under contract")
        alert.append(f"{d['active']} active vs. {vs}")
    if d["withdrawn"] >= 2:
        alert.append(f"{homes(d['withdrawn'])} withdrawn")
    if alert:
        return (f'<p class="{cls}" data-comp-sum="1" style="color:#000"><strong style="display:block;color:#C00000;'
                f'font-size:1.25em">{RED_FLAG * len(alert)}Competition Alert!</strong>'
                + " | ".join(f'<span style="white-space:nowrap">{_e(x)}</span>' for x in alert).replace("</span> | ", " |</span> ")
                + "</p>")
    bits = [f"{homes(d['on_market'])} on the market", f"{d['active']} active"] if d["on_market"] else []
    if d["on_market"] and d["dom"] is not None:
        bits.append(f"Avg DOM {d['dom']} days")
    if d["withdrawn"]:
        bits.append(f"{homes(d['withdrawn'])} withdrawn")
    return f'<p class="{cls}" data-comp-sum="1">Competition Summary: {_e(", ".join(bits))}.</p>'


def _e(s):
    return _html.escape(str(s))


def _stat(label, val, unit, sub, oa=None):
    if val is None:
        num = '<strong class="na">Unavailable</strong>'
    else:
        _oa = f' <span class="rst-oa">({_e(oa)}%)</span>' if oa is not None else ""
        num = f"<strong>{_e(val)}{unit}{_oa}</strong>"
    return f'<div class="rst-stat"><small>{_e(label)}</small>{num}<em>{_e(sub)}</em></div>'


def _wnum(val, unit, label, oa=None, count=None):
    """One number in a white window: gold figure over its label, and the
    count behind it, e.g. "(2 of 6)", under that when given."""
    _oa = f' <span class="rst-oa">({_e(oa)}%)</span>' if oa is not None else ""
    _c = f'<small>({_e(count)})</small>' if count else ""
    return f'<div><strong>{_e(val)}{unit}{_oa}</strong><span>{_e(label)}</span>{_c}</div>'


def _success_rate(p):
    """The market's Success Rate from the MSS cache (e.g. "64%"), or None."""
    try:
        import json
        c = json.loads((market_freeze.src("market_cache.json")).read_text())
        v = ((c.get(((p.get("market") or {}).get("slug") or "")) or {}).get("stats") or {}).get("success_rate")
        m = re.match(r"\s*(\d+)", str(v or ""))
        return int(m.group(1)) if m else None
    except Exception:
        return None


def _story(fig, town, seg, f30, kind="Home"):
    # Casey, 15 Dec 2026: "cut way back ... Half that" -- three short lines.
    lst = f"{town} {seg.lower()} listings" if seg else f"{town} listings"
    if kind != "Home":
        lst = lst.replace(" listings", f" {kind.lower()} listings")
    c, k, du, dr = fig["contracts"], fig["contingent"], fig["dom_uc"], fig["dom_rest"]
    s = []
    if c is not None:
        s.append(f"{c}% of {'recent' if kind == 'New Home' else 'new'} {lst} are under contract"
                 + (f", {k}% of those contingent." if k is not None else "."))
    if du is not None and dr is not None:
        s.append(f"Homes that catch the window sell in {du} days; the rest sit {dr}.")
    s.append(f"Ours: {f30}% under contract in 30 days, {CST_OVER_LIST}% over list." if f30
             else f"Ours: {CST_OVER_LIST}% sell over list.")
    return " ".join(s)


CSS = """
.rst{--navy:#142736;--gold:#B59A50;--gold2:#94743c;--cream:#F6F4EE;background:var(--cream);color:var(--navy);
  padding:34px 0 30px;border-top:none!important;border-bottom:4px solid var(--gold)}
.rst .rst-in{max-width:960px;margin:0 auto;padding:0 20px;font:16px/1.55 Arial,Helvetica,sans-serif}
.rst .rst-eye{font-size:12px;font-weight:bold;letter-spacing:.14em;color:var(--gold2);text-transform:uppercase;text-align:center}
.rst h2.rst-h{font:700 32px/1.15 Georgia,serif;color:var(--navy);text-align:center;margin:8px 0 4px;letter-spacing:0;text-transform:none}
.rst .rst-seg{text-align:center;font:italic 16px Georgia,serif;color:var(--gold2);margin:0 0 18px}
.rst .rst-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px;margin:0 0 18px}
.rst .rst-cols h3{font:700 22px Georgia,serif;margin:4px 0 2px;color:var(--navy)}
.rst .rst-cols b{display:block;margin-bottom:4px}
.rst .rst-cols p{margin:0;color:#3a4352}
.rst .rst-cols .rst-eye{text-align:left;font-size:11px}
.rst .rst-row{margin:22px 0 0}.rst .rst-row.cst{margin-top:18px}
.rst .rst-lab{font:700 12px Georgia,serif;letter-spacing:.16em;text-transform:uppercase;color:var(--gold2);margin:0 0 6px 2px}
.rst .rst-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;background:#eae3d1;padding:12px;text-align:center}
.rst .rst-row.cst .rst-stats{background:var(--navy)}
.rst .rst-row.cst .rst-stat small,.rst .rst-row.cst .rst-stat em{color:#E9E2CF}
.rst .rst-row.cst .rst-stat strong{color:#e0c582}
.rst .rst-stat small{display:block;font-size:12px;font-weight:bold;line-height:1.3;text-transform:uppercase;letter-spacing:.04em}
.rst .rst-stat strong{display:block;font:bold 34px/1.15 Georgia,serif;color:var(--gold2)}
.rst .rst-stat strong.na{font:bold 15px/2.6 Arial,sans-serif;color:#777}
.rst .rst-stat em{display:block;font-style:normal;font-size:11.5px;color:#6a6253;line-height:1.3}
.rst .rst-legend{text-align:center;font-size:12px;margin:8px 0 0;color:#3a4352}
.rst .rst-legend b{color:var(--navy);text-decoration:underline}
.rst .rst-story{margin:20px auto 0;max-width:820px;text-align:center}
.rst .rst-story h3{font:700 24px/1.2 Georgia,serif;margin:0 0 8px;color:var(--navy)}
.rst .rst-story p{margin:0;font-size:16.5px}
.rst .rst-oa{font-size:.62em}
.rst .rst-miss{text-align:center;font:700 19px/1.3 Georgia,serif;color:var(--navy);margin:12px 0 0}
.rst .rst-mw{text-align:center;font:600 17px/1.4 Georgia,serif;color:var(--navy);margin:16px auto 0;max-width:820px}
.rst .rst-pan .rst-mw{margin-top:18px}
.rst .rst-src{text-align:center;font-size:11px;color:#6a6253;margin:14px 0 0}
.rst .rst-in.wide{max-width:1180px}
.rst .rst-pan{background:#efeadf;padding:34px 40px 28px;margin:30px 0 0;text-align:center}
.rst .rst-pan h3.rst-pt{font:600 26px/1.25 'Playfair Display',Georgia,serif;color:var(--navy);margin:0;letter-spacing:0;text-transform:none}
.rst .rst-pan .rst-ps{font:italic 500 16px 'Playfair Display',Georgia,serif;color:#6a6253;margin:6px 0 0}
.rst .rst-wins{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:40px;margin:30px 0 0}
.rst .rst-wb{background:#fff;border:1px solid #cfc5ae;padding:30px 24px 28px}
.rst .rst-wb h4{font:500 22px/1.25 'Playfair Display',Georgia,serif;color:#2a3644;margin:0 0 20px;letter-spacing:0;text-transform:none}
.rst .rst-wn{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:16px}
.rst .rst-wn strong{display:block;font:500 38px/1.1 'Playfair Display',Georgia,serif;color:#a48a57}
.rst .rst-wn span{display:block;font:15px/1.3 Arial,Helvetica,sans-serif;color:#6a6253;margin-top:6px}
.rst .rst-wn .rst-oa{font-size:.6em}
.rst .rst-wn small{display:block;font:13px/1.3 Arial,Helvetica,sans-serif;color:#8a8170;margin-top:2px}
.rst .rst-pl{font:14px/1.5 Arial,Helvetica,sans-serif;color:#6a6253;margin:20px 0 0}
.rst .rst-pl b{color:#2a3644;font-weight:600}
.rst .rst-wn.five{display:flex}.rst .rst-wn.five>div{flex:1 1 0}
.rst .rst-pan.cst{margin-top:28px}.rst .rst-pan.cst .rst-wb h4{font-size:22px}
@media(max-width:600px){.rst .rst-mw{font-size:15px}.rst h2.rst-h{font-size:25px}.rst .rst-cols{grid-template-columns:1fr;gap:12px}
  .rst .rst-stats{grid-template-columns:repeat(2,minmax(0,1fr))}.rst .rst-stat strong{font-size:27px}
  .rst .rst-story h3{font-size:20px}.rst .rst-legend{font-size:10.5px}
  .rst .rst-pan{padding:24px 14px 20px}.rst .rst-pan h3.rst-pt{font-size:21px}.rst .rst-pan .rst-ps{font-size:15px}
  .rst .rst-wins{grid-template-columns:1fr;gap:20px;margin-top:20px}.rst .rst-wb{padding:24px 10px 22px}
  .rst .rst-wb h4,.rst .rst-pan.cst .rst-wb h4{font-size:19px;margin-bottom:14px}.rst .rst-wn strong{font-size:29px}.rst .rst-wn span{font-size:13px;margin-top:4px}
  .rst .rst-wn.five{display:flex;flex-wrap:wrap;justify-content:center;column-gap:0;row-gap:20px}.rst .rst-wn.five>div{flex:0 0 33.3%}.rst .rst-wn.five span{font-size:12.5px;white-space:nowrap}.rst .rst-pl{font-size:12px}}
"""

LEGEND = ["Under 20% — Weak", "20–30% — Moderate", "31–39% — Active", "40%+ — Open"]
HEADS = ["Few New Listings Are Finding Buyers", "Buyers Are Out, but Highly Selective",
         "Buyers Are Out, but Remain Selective", "The Listing Window Is Open"]


def is_new_homes(p):
    """A home whose market is a New Homes page (<Town>_New_Homes_Market_Snapshot)."""
    slug = str((p.get("market") or {}).get("slug") or "")
    return bool(re.search(r"_New_Homes(_Market_Snapshot)?$", slug))


def new_home_market(p):
    """The four figures of a New Homes market, or None.

    Casey, 22 Dec 2026 (410 John Marshall): "This is new home and different
    than normal markets. Market should be % UC (active/pending) DOM Success
    rate PPSF if available". So every new-home Roadmap shows these in place
    of the Two Windows boxes; resale Roadmaps keep the windows.
      uc    = share of all new homes on the market now that are under contract
      dom   = average days on market, every listing
      sr    = Success Rate of the listings that ended
      ppsf  = average list price / square foot of the active and pending homes
              the MSS page lists one by one (price and size); left out under 5.
    """
    import json
    raw = market_raw(p) if is_new_homes(p) else None
    if not raw:
        return None
    slug = p["market"]["slug"]
    c = json.loads((market_freeze.src("market_cache.json")).read_text()).get(slug) or {}
    st, read = c.get("stats") or {}, (c.get("conditions") or {}).get("read") or ""
    num = lambda v: int(float(re.sub(r"[^0-9.]", "", str(v)))) if re.search(r"\d", str(v or "")) else None
    out = {"uc": num(st.get("under_contract")), "dom": num(st.get("avg_dom")), "sr": num(st.get("success_rate")),
           "uc_n": None, "total": None, "sr_n": None, "sr_of": None, "ppsf": None, "ppsf_n": 0}
    m = re.search(r"of the (\d+) (?:new )?homes standing today", read)
    if m and out["uc"] is not None:
        out["total"] = int(m.group(1))
        # The page gives the share and the total; the count is printed only
        # when a single whole number of homes rounds to that share.
        ns = [n for n in range(out["total"] + 1) if round(100 * n / out["total"]) == out["uc"]]
        out["uc_n"] = ns[0] if len(ns) == 1 else None
    m = re.search(r"(\d+)\s+of the last\s+(\d+)", read)
    if m:
        out["sr_n"], out["sr_of"] = int(m.group(2)) - int(m.group(1)), int(m.group(2))
    seen = {}
    for addr, a, b in re.findall(r'hm-addr">(.*?)</div><div class="hm-a">(.*?)</div><div class="hm-b">(.*?)</div>', raw):
        a, b = _html.unescape(a), _html.unescape(b)
        price, size = re.match(r"\$([\d,]+)", a), re.search(r"([\d,]+) sq ft", b)
        if price and size and re.search(r"Active|Pending|Contingent", a):
            seen[addr] = int(price.group(1).replace(",", "")) / int(size.group(1).replace(",", ""))
    if len(seen) >= 5:
        out["ppsf"], out["ppsf_n"] = round(sum(seen.values()) / len(seen)), len(seen)
    return out


def new_home_line(p, info, n):
    """The new-home commentary: the under-contract fact first, then the rest."""
    s = []
    if n["uc"] is not None:
        cnt = f" ({n['uc_n']} out of {n['total']})" if n["uc_n"] is not None else ""
        s.append(f"{n['uc']}% of {info['town']} new homes on the market are under contract{cnt}.")
    if n["dom"] is not None and n["sr"] is not None:
        s.append(f"They average {n['dom']} days on market, and {100 - n['sr']}% of new home listings withdraw unsold.")
    return " ".join(s)


def new_home_block(p, info, n):
    town = info["town"]
    of = lambda a, b, t: f"{a} out of {b} {t}" if a is not None and b else t
    market = (_stat("Under Contract", n["uc"], "%", of(n["uc_n"], n["total"], "active and pending"))
              + _stat("Days on Market", n["dom"], "", "average, all new homes")
              + _stat("Success Rate", n["sr"], "%", of(n["sr_n"], n["sr_of"], "listings sold")))
    if n["ppsf"]:
        market += _stat("Price per Sq. Ft.", f"${n['ppsf']:,}", "",
                        f"average list price, {n['ppsf_n']} active and pending homes")
    f30, hit, tot = cst_first30()
    cst = (_stat("First 30 Days", f30, "%", "under contract in 30 days")
           + _stat("Contingent", CST_CONTINGENT, "%", "of our contracts")
           + _stat("Days on Market", CST_DOM, "", "average", None)
           + _stat("Sold Over List", CST_OVER_LIST, "%", "of our sales"))
    date = f", week of {info['date']}" if info.get("date") else ""
    cols = "" if n["ppsf"] else ' style="grid-template-columns:repeat(3,minmax(0,1fr))"'
    rec = f"CST: MLS Bright{f', {hit} of {tot} sales under contract within 30 days' if tot else ''}."
    return f"""<!--RST--><style>{CSS}</style>
<section class="rst" id="two-windows"><div class="rst-in">
<h2 class="rst-h">The {_e(town)} New Home Market</h2>
<p class="rst-seg">New Homes &middot; New Construction</p>
<div class="rst-story"><p>{_e(new_home_line(p, info, n))}</p></div>
<div class="rst-row"><div class="rst-lab">{_e(town)} New Home Market</div><div class="rst-stats"{cols}>{market}</div></div>
<div class="rst-row cst"><div class="rst-lab">{_e(p.get("cst_row_label") or "CST Roadmap Track Record")}</div><div class="rst-stats">{cst}</div></div>
<p class="rst-src">Market: CST Market Snapshot (MLS Bright){_e(date)}. {_e(rec)}</p>
</div></section>
<!--/RST-->
"""


def window_sections(p, info, fig):
    """The listing window in two sections. Casey, 28 Dec 2026: "Just Change in
    Listing window now 2 sections": the last 30 days (headline, subheadline,
    % under contract, DOM of contracts, scale) and the last 90 days (headline,
    subheadline, % sold in 30 days, DOM and % of assessment of those homes and
    of the rest). Every new build has it since 29 Dec 2026 ("window_sections":
    false on the property keeps the older layout).

    The MSS page has no separate last-30-days DOM: its Days to Contract is
    counted over the last 90 days, so it sits in the second section. Pages
    from before that change (the Sample's December 9 page) count the homes on
    the market that day instead; they carry no 90 day share, and the second
    section says On the Market.

    Casey, 31 Dec 2026: "change roadmap windows to the same as exec summary with these terms under it" -- the
    Executive Summary's boxes and window_words take the place of both sections (words_on); the CST box stays."""
    if words_on(p):
        import exec_summary
        return (f'<div class="rst-two">{exec_summary.boxes_html(p)}{window_words(p, fig, "rst-mw")}{competition_summary(p)}'
                f'<div class="rst-sec">{_box_row("CST Track Record in 2026", _record(p))}</div></div>')
    raw = market_raw(p) or ""
    town, kind = info["town"], info.get("kind", "Home").lower() + "s"
    seg = (info.get("seg") or "").lower()
    who = f"{town} {seg + ' ' if seg else ''}{kind}"
    count = lambda title: (mw._card(raw, title)[1] or "").split(",")[0].strip()
    b = mw.band(fig["contracts"]) if fig["contracts"] is not None else None
    legend = " &nbsp;|&nbsp; ".join(f"<b>{t}</b>" if i == b else t for i, t in enumerate(LEGEND))
    import json
    share = ninety_pct(p)
    given = (p.get("story_figures") or {}).get("missed_90")   # [missed, of]: Casey's own count (the Sample)
    miss = missed_window(p, info, fig)
    line = ""
    if miss:
        t, l, w = miss
        line = (f"{_e(town)} {kind} that miss the 30 day selling window take {_e(t)} times longer to sell"
                f"{less_text(l)} and have {an(w)} {_e(w)}% chance of withdrawing.")
    oa = lambda k: "days (% of assessment)" if fig.get(k) is not None else "days"
    of90 = re.search(r"(\d+) [a-z ]+, inside 30 days", mw._card(raw, "Days to Contract")[1] or "")
    rest90 = re.match(r"(\d+) ", mw._card(raw, "Days on Market, The Rest")[1] or "")
    # Casey, same day: "Add % of homes UC, the second number is % Listed in
    # last 30 days": the whole market first, as on the % Under Contract gauge.
    cache = json.loads(market_freeze.src("market_cache.json").read_text()).get(p["market"]["slug"]) or {}
    alluc = re.match(r"(\d+)%", str((cache.get("stats") or {}).get("under_contract") or ""))
    # Casey, 28 Dec 2026: "Average DOM instead of contingent", then "use DOM of
    # contracts": the page's Days to Contract, counted over the last 90 days.
    # Casey, same day: "Under % UC should be Buyer's Market neutral or
    # seller's", with the % Under Contract gauge's cutoffs (40 and 60).
    allpct = int(alluc.group(1)) if alluc else None
    side = "" if allpct is None else "Buyer\u2019s" if allpct < 40 else "Neutral" if allpct <= 60 else "Seller\u2019s"
    one = [("All Homes Under Contract", allpct, "%", f"{side} Market", None),
           ("Listed in Last 30 Days", fig["contracts"], "%",
            f"under contract ({count('New Listings Under Contract')})" if count("New Listings Under Contract") else "under contract", None),
           ("DOM of Contracts", fig["dom_uc"], "", "days to contract" + (", last 90 days" if share is not None and not given else ""), None)]
    # Casey, 29 Dec 2026: "Row two should start with % of listings missing the
    # window so you have a scope of the problem and balance of 3 #s each".
    # A page without the 90 day count (the Sample's) keeps two numbers.
    m90 = f"{int(rest90.group(1))} of {int(of90.group(1)) + int(rest90.group(1))} {kind}" if of90 and rest90 else f"of {kind}"
    if given:
        m90 = f"{given[0]} of {given[1]} {kind}"
    two = [("Missed the Window", None if share is None else 100 - share, "%", m90, None),
           ("DOM, Sold in 30 Days" if share is not None else "DOM, Contracts in 30 Days", fig["dom_uc"], "", oa("oa_uc"), fig.get("oa_uc")),
           ("DOM Missed the Window", fig["dom_rest"], "", oa("oa_rest"), fig.get("oa_rest"))]
    one = [x for x in one if x[1] is not None or x[0] == "Listed in Last 30 Days"]
    two = [x for x in two if x[1] is not None]
    heads = (HEADS[b] if b is not None else "The Listing Window",
             "Missing the Window Costs Time and Money" if miss else "The Selling Window")
    # Casey, same day: "(1 of 1) to put perspective", beside the percentage.
    n30 = re.match(r"\d+ of \d+", count("New Listings Under Contract"))
    fact30 = last30_fact(p, fig, who).strip()
    if n30:
        fact30 = fact30.replace("% of ", f"% ({n30.group()}) of ", 1)
    subs = (fact30, (ninety_fact(p, kind) + line).strip())
    # Casey, same day: "I like Last 30 days, last 90 days CST Track record in
    # 2026 same color box. Make mini headers flush left like you did for CST".
    labels = ("Last 30 Days", "Last 90 Days" if share is not None else "On the Market")
    out = []
    for i, stats in enumerate((one, two)):
        out.append(f'<div class="rst-sec"><h3>{_e(heads[i])}</h3><p class="rst-sub">{subs[i]}</p>'
                   + _box_row(labels[i], stats)
                   + (f'<div class="rst-legend">Listing window: {legend}</div>' if i == 0 else competition_summary(p)) + "</div>")
    out.append(f'<div class="rst-sec">{_box_row("CST Track Record in 2026", _record(p))}</div>')
    return f'<div class="rst-two">{"".join(out)}</div>'


def _record(p):
    f30 = cst_first30()[0]   # no Contingent here (Casey, 28 Dec 2026)
    rec = [("First 30 Days", f30, "%", "under contract in 30 days", None),
           ("Days on Market", CST_DOM, "", "average", None),
           ("Sold Over List", CST_OVER_LIST, "%", "of our sales", None)]
    if p.get("story_white_windows"):   # the Sample leads with its volume
        rec.insert(0, (CST_VOLUME_LABEL, CST_VOLUME, "", "sold", None))
    return rec


def _box_row(label, stats):
    """A flush-left mini header over one beige box of figures."""
    return (f'<div class="rst-lab">{_e(label)}</div><div class="rst-stats n{len(stats)}">'
            + "".join(_stat(n, v, u, d, a) for n, v, u, d, a in stats) + "</div>")


SECTIONS_CSS = """
.rst .es-rt{text-align:center;font:700 22px 'Playfair Display',Georgia,serif;margin:20px 0 10px;color:var(--navy);letter-spacing:0;text-transform:none}
.rst .es-pair{display:grid;grid-template-columns:1fr 1fr;gap:18px}.rst .es-pair.one{grid-template-columns:1fr;max-width:470px;margin:0 auto}
.rst .es-box{background:#fff;border:3px solid #142736;padding:14px 10px 10px;text-align:center;break-inside:avoid}.rst .es-box.gold{border-color:#957A3E}
.rst .es-box h4{font:700 18px 'Playfair Display',Georgia,serif;margin:0 0 8px;color:#142736;letter-spacing:0;text-transform:none}
.rst .es-figs{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.rst .es-f strong{display:block;font:700 36px/1.1 'Playfair Display',Georgia,serif;color:#957A3E}
.rst .es-f span{display:block;font:700 13px/1.3 Georgia,serif;color:#142736;margin-top:3px}.rst .es-f em{display:block;font:italic 12px/1.3 Georgia,serif;color:#5b5b5b;min-height:15px}
.rst .rst-mw[data-ww]{font-weight:400}.rst .rst-mw[data-ww] b{font-weight:700}
.rst .rst-mw.ww-gold[data-ww]{background:#fff;border:3px solid #7A5F2C;box-sizing:border-box;max-width:none;margin:20px 0 0;padding:16px 14px 18px;text-align:center;break-inside:avoid;font:700 16.5px/1.5 'Playfair Display',Georgia,serif;color:#142736}
.rst .ww-gold[data-ww] b{display:block;font-size:24px;line-height:1.25;color:#7A5F2C;margin:0 0 6px}.rst .ww-gold[data-ww] i{display:block;font-style:normal;margin-top:4px}
@media(max-width:700px){.rst .rst-mw.ww-gold[data-ww]{font-size:15px}.rst .ww-gold[data-ww] b{font-size:20px}}
@media(max-width:700px){.rst .es-pair{grid-template-columns:1fr}.rst .es-f strong{font-size:28px}}
.rst .rst-two .rst-sec{margin:30px 0 0;text-align:center}
.rst .rst-two .rst-sec h3{font:700 24px/1.2 Georgia,serif;margin:0 0 8px;color:var(--navy)}
.rst .rst-two .rst-sub{margin:0 auto 14px;max-width:760px;font-size:16.5px}
.rst .rst-two .rst-lab{text-align:left}
.rst .rst-two .rst-stats{grid-template-columns:repeat(4,minmax(0,1fr))}.rst .rst-two .rst-stats.n2{grid-template-columns:repeat(2,minmax(0,1fr))}
.rst .rst-two .rst-stats.n3{grid-template-columns:repeat(3,minmax(0,1fr))}.rst .rst-two .rst-stats.n5{grid-template-columns:repeat(5,minmax(0,1fr))}
@media(max-width:600px){.rst .rst-two .rst-sec h3{font-size:20px}.rst .rst-two .rst-sub{font-size:15px}
  .rst .rst-two .rst-stats{gap:8px 4px;padding:10px 4px}.rst .rst-two .rst-stat small{font-size:10.5px;letter-spacing:0}
  .rst .rst-two .rst-stats.n4,.rst .rst-two .rst-stats.n5{grid-template-columns:repeat(2,minmax(0,1fr))}.rst .rst-two .rst-stats.n5>:first-child{grid-column:1/-1}}
"""


def block_html(p):
    fig, info = market_figures(p)
    if not info:
        return ""
    nh = new_home_market(p)
    if nh:
        return new_home_block(p, info, nh)
    town, seg = info["town"], info["seg"]
    kind = info.get("kind", "Home")
    att = kind != "Home"   # town home or condo
    mname = f"{town} {seg + ' ' if seg else ''}{kind + ' ' if att else ''}Market"
    f30, hit, tot = cst_first30()
    b = mw.band(fig["contracts"]) if fig["contracts"] is not None else None
    legend = " &nbsp;|&nbsp; ".join(f"<b>{t}</b>" if i == b else t for i, t in enumerate(LEGEND))
    market = (_stat("Contracts", fig["contracts"], "%", "of new listings under contract")
              + _stat("Contingencies", fig["contingent"], "%", "of those contracts")
              + _stat("DOM Contracts", fig["dom_uc"], "",
                      "days \u00b7 recent contracts (% of assessment)" if fig.get("oa_uc") is not None else "days to contract",
                      fig.get("oa_uc"))
              + _stat("DOM Rest", fig["dom_rest"], "",
                      "days \u00b7 rest of market (% of assessment)" if fig.get("oa_rest") is not None else "days, the rest of the market",
                      fig.get("oa_rest")))
    _mw = missed_line(p, info, fig)
    _miss = _mw or (f'<p class="rst-miss">{_e(fig["miss_withdraw"])}% of homes that miss the window withdraw unsold.</p>'
                    if fig.get("miss_withdraw") is not None else "")
    _cs = competition_summary(p)
    _mw, _miss = _mw + _cs, _miss + _cs
    cst = (_stat("First 30 Days", f30, "%", "under contract in 30 days")
           + _stat("Contingent", CST_CONTINGENT, "%", "of our contracts")
           + _stat("Days on Market", CST_DOM, "", "average", None)
           + _stat("Sold Over List", CST_OVER_LIST, "%", "of our sales"))
    label = p.get("cst_row_label") or "CST Roadmap Track Record"
    cst_row = (f'<div class="rst-row cst"><div class="rst-lab">{_e(label)}</div>'
               f'<div class="rst-stats">{cst}</div></div>')
    white = bool(p.get("story_white_windows"))
    market_panel = ""
    if white:
        # Casey, 19 Dec 2026 (toned down the same day: "screaming at the
        # viewer"): the market row looks like the
        # front-page Two Windows (beige panel, "<Town> <Seg> Homes · Resales",
        # two white windows with big gold numbers, the % Sold in first 30
        # legend), and the CST track record in the same format under it.
        def nums(*xs):
            return "".join(_wnum(*x) for x in xs if x[0] is not None)
        sr = _success_rate(p)
        # Casey, 19 Dec 2026: "show numbers (1 of 5) under last 30 days" --
        # the new listings under contract out of the new listings, from the
        # snapshot's own card ("2 of 6 new listings").
        _raw = market_raw(p)
        _d = (mw._card(_raw, "New Listings Under Contract")[1] or "") if _raw else ""
        _m = re.match(r"\s*(\d+)\s+of\s+(\d+)", _d)
        c30 = (f"{_m.group(1)} of {_m.group(2)}" if _m and fig["contracts"] is not None
               and "contracts" not in (p.get("story_figures") or {}) else None)
        win1 = nums((fig["contracts"], "%", "Last 30", None, c30), (fig["dom_uc"], "", "Avg. DOM"),
                    (fig.get("oa_uc"), "%", "% of Assess"))
        win2 = nums((sr, "%", "Success Rate"), (fig["dom_rest"], "", "Avg. DOM"),
                    (fig.get("oa_rest"), "%", "% of Assess"))
        pleg = " &middot; ".join(f"<b>{t}</b>" if i == b else t for i, t in enumerate(LEGEND))
        ptitle = f"{town} {seg + ' ' if seg else ''}{kind}s \u00b7 Resales"
        psub = town + (f" \u00b7 week of {info['date']}" if info.get("date") else "")
        market_panel = (f'<div class="rst-pan"><h3 class="rst-pt">{_e(ptitle)}</h3>'
                        f'<p class="rst-ps">{_e(psub)}</p>'
                        f'<div class="rst-wins"><div class="rst-wb"><h4>Contracts in First 30 Days</h4>'
                        f'<div class="rst-wn">{win1}</div></div>'
                        f'<div class="rst-wb"><h4>Listings Missing Window</h4><div class="rst-wn">{win2}</div></div></div>'
                        f'<p class="rst-pl">% Sold in first 30: {pleg}</p>{_mw}</div>')
        cnums = nums((CST_VOLUME, "", CST_VOLUME_LABEL), (f30, "%", "First 30 Days"), (CST_DOM, "", "Avg. DOM"),
                     (CST_CONTINGENT, "%", "Contingent"), (CST_OVER_LIST, "%", "Sold Over List"))
        cst_row = (f'<div class="rst-pan cst"><div class="rst-wb"><h4>{_e(label)}</h4>'
                   f'<div class="rst-wn five">{cnums}</div></div></div>')
        _miss = ""
    head = HEADS[b] if b is not None else "The Listing Window"
    # Each section carries its own headline, so the one above the market row goes.
    story = f'<div class="rst-story"><h3>{_e(head)}</h3><p>{_e(_story(fig, town, seg, f30, kind))}</p></div>'
    css = CSS
    listing_ask = ("Look at the percentage of homes listed in the last 30 days that are already under contract, "
                   "and the percentage of those contracts that are contingent.")
    if p.get("window_sections", True):
        market_panel, css = window_sections(p, info, fig), CSS + SECTIONS_CSS
        _miss = story = cst_row = ""
        white = False
        listing_ask = ("Look at the percentage of homes listed in the last 30 days that are already under contract, "
                       "and how fast they sell.")
    date = f", week of {info['date']}" if info.get("date") else ""
    rec = f"CST: MLS Bright{f', {hit} of {tot} sales under contract within 30 days' if tot else ''}."
    if (p.get("story_figures") or {}).get("missed_90"):   # the Sample (Casey, 29 Dec 2026)
        rec += (" Missed the Window share and Virginia % of Assessment are examples." if p["story_figures"].get("state_oa")
                else " Missed the Window share is an example.")
    return f"""<!--RST--><style>{css}</style>
<section class="rst" id="two-windows"><div class="rst-in{' wide' if white else ''}">
<h2 class="rst-h">Two Windows for {_e(town)} Sellers</h2>
<p class="rst-seg">{_e((seg + ' ' if seg else '') + kind + 's' if (seg or att) else 'Resale Homes')} &middot; {'New Construction' if kind == 'New Home' else kind + ' Resale' if att else 'Single-Family Resale'}</p>
<div class="rst-cols"><div><div class="rst-eye">Before you list</div><h3>The Listing Window</h3><b>Are buyers out?</b>
<p>{listing_ask}</p></div>
<div><div class="rst-eye">After you launch</div><h3>The Selling Window</h3><b>How much does the selling window matter?</b>
<p>Compare the average days on market for homes capturing the selling window with those that do not.</p></div></div>
{story}
{market_panel or f'<div class="rst-row"><div class="rst-lab">{_e(mname)}</div><div class="rst-stats">{market}</div></div>' + chr(10) + f'<div class="rst-legend">Listing window: {legend}</div>'}
{_miss}{cst_row}
<p class="rst-src">Market: CST Market Snapshot (MLS Bright){_e(date)}. {_e(rec)}</p>
</div></section>
<!--/RST-->
"""


TRK_RE = re.compile(r'<style>\.trk\{.*?</style>\s*<section class="trk">.*?</section>\s*', re.S)
RST_RE = re.compile(r"<!--RST-->.*?<!--/RST-->\s*", re.S)


def to_roadmap(p, rm):
    """Put the Two Windows story on the Roadmap file `rm` (in place of the
    track record card, ahead of the Subject strip). Safe to re-run."""
    rm = Path(rm)
    if not (wanted(p) and rm.exists()):
        return False
    block = block_html(p)
    if not block:
        print("  Two Windows story: no market figures for", (p.get("market") or {}).get("slug"))
        return False
    h = rm.read_text(encoding="utf-8")
    h = RST_RE.sub("", h)
    h = TRK_RE.sub("", h, count=1)
    k = h.find('<section class="rm-subj"')
    if k < 0:
        k = h.find("Appraisal-Quality Comparable Analysis")
        k = h.rfind("<section", 0, k) if k > 0 else -1
    if k < 0:
        return False
    rm.write_text(h[:k] + block + h[k:], encoding="utf-8")
    return True
