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
import re
from pathlib import Path

import market_windows as mw

HERE = Path(__file__).resolve().parent

# CST track record. Approved figures (Seller email / story snapshot, Dec
# 2026): 6 average days on market, 74% sold over list, 90% with no
# inspection -> 10% contingent (Casey, 15 Dec 2026: "% contingent 10%").
CST_DOM = 6
# Casey, 17 Dec 2026: "our avg % of assessment is 113%".
CST_OA = 113
CST_OVER_LIST = 74
CST_CONTINGENT = 10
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


def market_figures(p):
    """(figures, info) for the home's own market, or (None, None)."""
    slug = ((p.get("market") or {}).get("slug") or "").strip()
    if not slug:
        return None, None
    th = slug.upper().startswith("TH_")
    f = (HERE / "mss_pages_townhome" / f"{slug[3:]}.html") if th else (HERE / "mss_pages" / f"{slug}.html")
    if not f.exists():
        return None, None
    raw = f.read_text(encoding="utf-8", errors="ignore")
    info = mw.market_info(f.stem, raw)
    info["th"] = th
    if th:
        # The town home page names its market "Alexandria Family Town Homes";
        # keep the town alone and say "Town Home" in the labels instead.
        info["town"] = re.sub(r"\s+(Family|Luxury)?\s*Town(\s+Homes?)?$", "", info["town"]).strip() or info["town"]
    fig = mw.figures(raw)
    # Casey, 17 Dec 2026 (1926 Hull, from the newer MSS tiles): DOM Contracts
    # and DOM Rest carry the group's % of assessment in parentheses, and
    # "N% of homes that miss the window withdraw unsold" closes the row.
    for k in ("oa_uc", "oa_rest", "miss_withdraw"):
        fig.setdefault(k, None)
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
    avg = lambda xs: round(100 * sum(xs) / len(xs)) if xs else None
    return avg(uc), avg(rest)


def _e(s):
    return _html.escape(str(s))


def _stat(label, val, unit, sub, oa=None):
    if val is None:
        num = '<strong class="na">Unavailable</strong>'
    else:
        _oa = f' <span class="rst-oa">({_e(oa)}%)</span>' if oa is not None else ""
        num = f"<strong>{_e(val)}{unit}{_oa}</strong>"
    return f'<div class="rst-stat"><small>{_e(label)}</small>{num}<em>{_e(sub)}</em></div>'


def _wstat(label, val, unit, sub, oa=None):
    """One figure in the white-window CST row: big gold number, serif label."""
    _oa = f' <span class="rst-oa">({_e(oa)}%)</span>' if oa is not None else ""
    return (f'<div><strong>{_e(val)}{unit}{_oa}</strong><span class="l">{_e(label)}</span>'
            f'<em>{_e(sub)}</em></div>')


def _story(fig, town, seg, f30, th=False):
    # Casey, 15 Dec 2026: "cut way back ... Half that" -- three short lines.
    lst = f"{town} {seg.lower()} listings" if seg else f"{town} listings"
    if th:
        lst = lst.replace(" listings", " town home listings")
    c, k, du, dr = fig["contracts"], fig["contingent"], fig["dom_uc"], fig["dom_rest"]
    s = []
    if c is not None:
        s.append(f"{c}% of new {lst} are under contract"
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
.rst .rst-src{text-align:center;font-size:11px;color:#6a6253;margin:14px 0 0}
.rst .rst-win{background:#eae3d1;padding:22px 24px;margin:18px 0 0}
.rst .rst-win .rst-box{background:#fff;border:3px solid var(--navy);padding:22px 18px 20px;text-align:center}
.rst .rst-win h3{font:700 28px/1.2 Georgia,serif;color:var(--navy);margin:0 0 14px;letter-spacing:0;text-transform:none}
.rst .rst-win .rst-wst{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.rst .rst-win .rst-wst strong{display:block;font:bold 52px/1.1 Georgia,serif;color:var(--gold2)}
.rst .rst-win .rst-wst span.l{display:block;font:17px/1.3 Georgia,serif;color:var(--navy);margin-top:4px}
.rst .rst-win .rst-wst em{display:block;font-style:normal;font-size:12px;color:#6a6253;line-height:1.3;margin-top:2px}
@media(max-width:600px){.rst h2.rst-h{font-size:25px}.rst .rst-cols{grid-template-columns:1fr;gap:12px}
  .rst .rst-stats{grid-template-columns:repeat(2,minmax(0,1fr))}.rst .rst-stat strong{font-size:27px}
  .rst .rst-story h3{font-size:20px}.rst .rst-legend{font-size:10.5px}
  .rst .rst-win{padding:14px 12px}.rst .rst-win .rst-box{padding:16px 10px}.rst .rst-win h3{font-size:21px}
  .rst .rst-win .rst-wst{grid-template-columns:repeat(2,minmax(0,1fr));row-gap:16px}.rst .rst-win .rst-wst strong{font-size:38px}}
"""

LEGEND = ["Under 20% — Weak", "20–30% — Moderate", "31–39% — Active", "40%+ — Open"]
HEADS = ["Few New Listings Are Finding Buyers", "Buyers Are Out, but Highly Selective",
         "Buyers Are Out, but Remain Selective", "The Listing Window Is Open"]


def block_html(p):
    fig, info = market_figures(p)
    if not info:
        return ""
    town, seg = info["town"], info["seg"]
    th = bool(info.get("th"))
    mname = (f"{town} {seg} Market" if seg else f"{town} Market") if not th else \
        (f"{town} {seg} Town Home Market" if seg else f"{town} Town Home Market")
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
    _miss = (f'<p class="rst-miss">{_e(fig["miss_withdraw"])}% of homes that miss the window withdraw unsold.</p>'
             if fig.get("miss_withdraw") is not None else "")
    cst = (_stat("First 30 Days", f30, "%", "under contract in 30 days")
           + _stat("Contingent", CST_CONTINGENT, "%", "of our contracts")
           + _stat("Days on Market", CST_DOM, "", "average (% of assessment)", CST_OA)
           + _stat("Sold Over List", CST_OVER_LIST, "%", "of our sales"))
    label = p.get("cst_row_label") or "CST Roadmap Track Record"
    if p.get("cst_row_window"):
        # Casey, 19 Dec 2026: the CST row as a white window (dark border,
        # serif title, big gold numbers) on a beige panel, like the
        # front-page Two Windows boxes. Sample only for now.
        w = (_wstat("First 30 Days", f30, "%", "under contract in 30 days")
             + _wstat("Contingent", CST_CONTINGENT, "%", "of our contracts")
             + _wstat("Days on Market", CST_DOM, "", "average (% of assessment)", CST_OA)
             + _wstat("Sold Over List", CST_OVER_LIST, "%", "of our sales"))
        cst_row = (f'<div class="rst-win"><div class="rst-box"><h3>{_e(label)}</h3>'
                   f'<div class="rst-wst">{w}</div></div></div>')
    else:
        cst_row = (f'<div class="rst-row cst"><div class="rst-lab">{_e(label)}</div>'
                   f'<div class="rst-stats">{cst}</div></div>')
    head = HEADS[b] if b is not None else "The Listing Window"
    date = f", week of {info['date']}" if info.get("date") else ""
    rec = f"CST: MLS Bright{f', {hit} of {tot} sales under contract within 30 days' if tot else ''}."
    return f"""<!--RST--><style>{CSS}</style>
<section class="rst" id="two-windows"><div class="rst-in">
<h2 class="rst-h">Two Windows for {_e(town)} Sellers</h2>
<p class="rst-seg">{_e((seg + ' ' if seg else '') + ('Town Homes' if th else 'Homes') if (seg or th) else 'Resale Homes')} &middot; {'Town Home Resale' if th else 'Single-Family Resale'}</p>
<div class="rst-cols"><div><div class="rst-eye">Before you list</div><h3>The Listing Window</h3><b>Are buyers out?</b>
<p>Look at the percentage of homes listed in the last 30 days that are already under contract, and the percentage of those contracts that are contingent.</p></div>
<div><div class="rst-eye">After you launch</div><h3>The Selling Window</h3><b>How much does the selling window matter?</b>
<p>Compare the average days on market for homes capturing the selling window with those that do not.</p></div></div>
<div class="rst-story"><h3>{_e(head)}</h3><p>{_e(_story(fig, town, seg, f30, th))}</p></div>
<div class="rst-row"><div class="rst-lab">{_e(mname)}</div><div class="rst-stats">{market}</div></div>
<div class="rst-legend">Listing window: {legend}</div>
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
