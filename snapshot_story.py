"""Story-first Market Snapshot ("Stats tell, but stories sell").

Casey, 15 Dec 2026: Market_Snapshot_Master.html is the new visual and
editorial standard for the Market Snapshot pages. This module rewrites an
MSS snapshot page (Family or Luxury resale segment page) into that layout:

  header     domain, as-of date, "How's the Market in <Town>?", segment | type,
             the property-type / segment pickers (unchanged), hero photo
  1 Two Windows        four figures, legend, data-driven headline and story,
                       "Print Two Windows Card" (prints only this section)
  2 Current Market     overall % under contract, success rate, over list, avg DOM,
                       buyers/neutral/sellers bar, first-10-days-and-over-list count
  3 Homes Behind the Headlines   links to the page's own two Leaflet maps
  4 Bigger Picture     year-to-date inventory, sales and success rate
  5 CST Seller Roadmap brand message and track record
  then the page's existing maps, gauges (folded behind a button), My Snapshot
  form, CST comparison table, contact footer and flier links, untouched.

Calculations are NOT changed: every figure is read from the MSS page itself
(the same gauges market_windows.py reads for the Two Windows pages). A figure
the page does not carry shows "Unavailable" and its sentence is left out.

Classification rules (from Casey's instructions):
  Listing window, by Contracts % unrounded (a of b new listings):
    under 20 Weak | 20 to 30 Moderate | above 30 to below 40 Active | 40+ Open
  Market control, by overall % under contract (the page publishes a whole
  percent; that is what is used): below 40 Buyers | 40-60 Neutral | above 60 Sellers

Usage:
  python3 snapshot_story.py Vienna_Luxury                # mss_pages/ -> output/story_snapshots/
  python3 snapshot_story.py Vienna_Luxury --pdf          # also print the Two Windows card to PDF
"""
import html as _html
import re
import shutil
import sys
from pathlib import Path

import market_windows as mw

HERE = Path(__file__).resolve().parent
HERO = HERE / "templates" / "snapshot_home.jpg"
OUT = HERE / "output" / "story_snapshots"
ROADMAP_URL = "https://samplesellerportal.netlify.app"
# Approved CST track record (Casey's master page, 15 Dec 2026).
TRACK = [("Success Rate", "97%"), ("Over List Price", "74%"), ("Average DOM", "6"), ("No Inspection", "90%")]
NA = "Unavailable"
esc = _html.escape


# ---------------------------------------------------------------- figures
def _num(s, pat=r'^([+\-−]?\d+(?:\.\d+)?)%?'):
    m = re.match(pat, (s or "").replace("−", "-"))
    return float(m.group(1)) if m else None


def _ratio(desc):
    m = re.match(r'(\d+) of (\d+)', desc or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def data(raw):
    """Every figure the story uses, read from the snapshot page. None = not on the page."""
    d = {}
    fig = mw.figures(raw)
    d.update(fig)
    n, desc = mw._card(raw, "New Listings Under Contract")
    d["contracts_n"] = _ratio(desc) if fig["contracts"] is not None else None
    n, desc = mw._card(raw, "Of Those, Contingent")
    d["contingent_n"] = _ratio(desc) if fig["contingent"] is not None else None
    a = d["contracts_n"]
    d["contracts_exact"] = (100.0 * a[0] / a[1]) if a and a[1] else (float(fig["contracts"]) if fig["contracts"] is not None else None)

    t = mw._txt(re.sub(r'<script.*?</script>|<style.*?</style>', '', raw, flags=re.S))
    # Same reading the market cache uses (tile, sub-headline, or 100 - "no contract" share).
    from refresh_cache_from_mss import uc_from_text
    uc = uc_from_text(t)
    d["uc"] = int(uc.rstrip("%")) if uc else None

    n, desc = mw._card(raw, "Success Rate")
    d["success"] = _num(n)
    d["success_n"] = _ratio(desc)
    n, desc = mw._card(raw, "Sold Above List Price")
    d["over_list"] = _num(n)
    m = re.search(r'of (\d+) closed', desc or "")
    d["closed"] = int(m.group(1)) if m else None
    n, desc = mw._card(raw, "Avg. Days on Market")
    d["avg_dom"] = _num(n)

    m = re.search(r'Of the (\d+) homes that came off the market,\s*(?:only )?(\d+) met the CST Standard', t)
    d["std"] = (int(m.group(2)), int(m.group(1))) if m else None

    for key, title in (("ytd_inv", "Year to Date Inventory"), ("ytd_sales", "Year to Date Sales"),
                       ("ytd_success", "Year to Date Success Rate")):
        n, desc = mw._card(raw, title)
        d[key] = _num(n)

    pr = re.search(r'Produced by ([^<]+)<', raw)
    d["team"] = (pr.group(1).split(",")[0].strip() if pr else "The Casey Samson Team")
    cl = re.search(r'class="contact-line">(.*?)</div>', raw, re.S)
    parts = [mw._txt(p) for p in re.split(r'<span class="sep">\|</span>', cl.group(1))] if cl else []
    d["agent"] = parts[0] if parts else "Casey Samson"
    d["phone"] = next((p for p in parts if re.search(r'\d{3}-\d{3}-\d{4}', p)), mw.PHONE)
    d["email"] = next((p for p in parts if "@" in p), mw.EMAIL).lower()
    return d


# ---------------------------------------------------------------- words
def _f(v, unit="%"):
    if v is None:
        return NA
    s = f"{abs(v):g}" if unit != "±%" else f"{abs(v):g}"
    if unit == "±%":
        return ("+" if v > 0 else "−" if v < 0 else "") + s + "%"
    return s + unit


def _share_words(p):
    """'One-third' for 33.3%, otherwise '33%'. p is unrounded."""
    for frac, w in ((1 / 4, "One-quarter"), (1 / 3, "One-third"), (1 / 2, "Half"), (2 / 3, "Two-thirds"), (3 / 4, "Three-quarters")):
        if abs(p - 100 * frac) < 0.5:
            return w
    return f"{round(p)}%"


def window_band(p):
    """Listing-window class from the unrounded Contracts %."""
    return None if p is None else 0 if p < 20 else 1 if p <= 30 else 2 if p < 40 else 3


WINDOW_HEAD = ["Few New Listings Are Finding Buyers", "Buyers Are Out, but Highly Selective",
               "Buyers Are Out, but Remain Selective", "The Listing Window Is Open"]


def windows_story(d, town, seg):
    p, b = d["contracts_exact"], window_band(d["contracts_exact"])
    if b is None:
        return "The Listing Window", ""
    s = []
    lst = f"{town} {seg.lower()} listings" if seg else f"{town} listings"
    a = d["contracts_n"]
    cnt = f" ({a[0]} of {a[1]})" if a else ""
    share = _share_words(p)
    verb = "are" if share not in ("Half",) else "are"
    s.append(f"{share} of recent {lst}{cnt} {verb} already under contract.")
    if d["dom_uc"] is not None and d["dom_rest"] is not None:
        s.append(f"Homes capturing the selling window go under contract in {d['dom_uc']} days on average, "
                 f"compared with {d['dom_rest']} days for the rest of the market.")
    c = d["contingent_n"]
    if d["contingent"] is not None:
        small = " a small sample, so read it with care" if c and c[1] < 5 else ""
        cc = f" ({c[0]} of {c[1]}{',' if small else ''}{small})" if c else ""
        s.append(f"{d['contingent']}% of those contracts are in contingent status{cc}.")
    if b == 3:
        s.append("An open listing window is not the same as a seller’s market; the current market below shows how listings are ending.")
    return WINDOW_HEAD[b], " ".join(s)


def control(uc):
    return None if uc is None else "buyers" if uc < 40 else "sellers" if uc > 60 else "neutral"


def market_story(d, seg):
    ctl = control(d["uc"])
    sn = d["success_n"]
    unsold = (1 - sn[0] / sn[1]) if sn and sn[1] else (1 - d["success"] / 100 if d["success"] is not None else None)
    lead = {"buyers": "Buyers Control the Market", "sellers": "Sellers Control the Market",
            "neutral": "The Market Is Balanced", None: "The Current Market"}[ctl]
    tail, bad = "", None
    if unsold is not None:
        if unsold >= 0.5:
            tail, bad = "Half or More of Listings Are Withdrawing Unsold", True
        elif unsold > 1 / 3:
            tail, bad = "More Than One in Three Listings Are Withdrawing Unsold", True
        elif unsold >= 0.25:
            tail, bad = "One in Four Listings Is Withdrawing Unsold", True
        elif unsold >= 0.2:
            tail, bad = "One in Five Listings Is Withdrawing Unsold", True
        elif unsold > 0:
            tail, bad = "Most Listings Are Selling", False
        else:
            tail, bad = "Every Listing That Ended Sold", False
    if tail:
        good_side = ctl == "sellers"
        joiner = " and " if (ctl in ("buyers", "neutral", None) and bad) or (good_side and not bad) else ", but "
        head = lead + ("," if joiner == " and " else "") + joiner + tail
    else:
        head = lead
    segw = f"{seg.lower()} " if seg else ""
    s = []
    if d["uc"] is not None:
        who = {"buyers": "buyers have the advantage", "sellers": "sellers have the advantage",
               "neutral": "neither buyers nor sellers have a clear advantage"}[ctl]
        s.append(f"With {'only ' if ctl == 'buyers' else ''}{d['uc']}% of current {segw}inventory under contract, {who}.")
    if unsold is not None and sn:
        s.append(f"Over the last 90 days, {sn[1]} {segw}listings came off the market and {sn[0]} of them sold, "
                 f"a {round(d['success'])}% success rate; {round(unsold * 100)}% came off unsold.")
    if d["over_list"] is not None:
        s.append(f"{'Only ' if d['over_list'] < 50 else ''}{round(d['over_list'])}% of the "
                 f"{d['closed'] or ''} closed sales went for more than list price".replace("  ", " ") + ".")
    if d["avg_dom"] is not None:
        s.append(f"Listings over the last 90 days averaged {round(d['avg_dom'])} days on market.")
    return head, " ".join(s)


def std_story(d, seg):
    if not d["std"]:
        return None, None
    k, n = d["std"]
    only = "Only " if k <= n / 3 else ""
    segw = f"{seg.lower()} " if seg else ""
    head = f"{only}{k} of {n} Listings Sold in the First 10 Days and Over List Price"
    body = (f"Of the {n} {segw}listings that came off the market in the last 90 days, {k} sold within "
            f"their first 10 days on market and for more than list price, two of the marks the "
            f"CST Seller Roadmap™ aims for.")
    return head, body


def ytd_story(d, town, seg):
    inv, sales = d["ytd_inv"], d["ytd_sales"]
    segw = seg or ""
    if inv is None or sales is None:
        head = f"{segw} Sales This Year".strip()
    else:
        sv = "Rising" if sales > 0 else "Falling" if sales < 0 else "Holding Steady"
        iv = "Lower" if inv < 0 else "Higher" if inv > 0 else "Steady"
        if (sales > 0 and inv < 0):
            head = f"{segw} Sales Are Rising Despite Lower Inventory"
        elif sales < 0 and inv > 0:
            head = f"{segw} Sales Are Falling Despite Higher Inventory"
        else:
            head = f"{segw} Sales Are {sv} with {iv} Inventory"
        head = head.strip()
    s = []
    lst = f"{town} {seg.lower()}" if seg else town
    if inv is not None and sales is not None:
        sw = f"up {abs(sales):g}%" if sales > 0 else f"down {abs(sales):g}%" if sales < 0 else "flat"
        iw = (f"a {abs(inv):g}% reduction in inventory" if inv < 0 else
              f"a {abs(inv):g}% increase in inventory" if inv > 0 else "unchanged inventory")
        link = "despite" if (sales > 0) != (inv > 0) and sales != 0 and inv != 0 else "with"
        s.append(f"{lst} sales are {sw} this year compared with last year, {link} {iw}.")
    if d["ytd_success"] is not None:
        s.append(f"{round(d['ytd_success'])}% of the homes listed this year have sold.")
        if d["success"] is not None:
            r, y = round(d["success"]), round(d["ytd_success"])
            tail = (", which reinforces the importance of a winning pricing strategy" if r < y else "")
            s.append(f"Over the last 90 days the success rate is {r}%, compared with {y}% for the year to date{tail}.")
    return head, " ".join(s)


# ---------------------------------------------------------------- html
CSS = """
.sst{--navy:#142736;--gold:#B59A50;--gold2:#94743c;--cream:#F6F4EE;max-width:960px;margin:0 auto;background:var(--cream);
  color:var(--navy);font:16px/1.55 Arial,Helvetica,sans-serif;text-align:left}
.sst *{box-sizing:border-box}
.sst h1,.sst h2,.sst h3{font-family:Georgia,serif;line-height:1.15;margin:12px 0;color:inherit;text-transform:none;letter-spacing:0}
.sst h1{font-size:38px;text-align:center}.sst h2{text-align:center;font-size:28px}.sst h3{font-size:22px}
.sst .sst-eye{font-size:12px;font-weight:bold;letter-spacing:1px;color:var(--gold2);text-transform:uppercase}
.sst .sst-hd,.sst .sst-ft{background:var(--navy);color:#fff;padding:24px;text-align:center}
.sst .sst-hd{border-bottom:4px solid var(--gold)}
.sst .sst-hd .g,.sst .sst-ft .g{color:#e0c582}
.sst .sst-top{display:flex;justify-content:space-between;font-size:13px;gap:12px}
.sst .sst-tag{margin-top:4px}
.sst .mss-picks{margin:12px auto 0;justify-content:center}
.sst .sst-hero{width:100%;height:210px;object-fit:cover;object-position:center 55%;display:block}
.sst section{padding:24px;border-bottom:1px solid var(--gold)}
.sst p{margin:10px 0}
.sst .sst-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
.sst .sst-stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));background:#eae3d1;padding:12px;gap:8px;text-align:center;margin:16px 0}
.sst .sst-stats.three{grid-template-columns:repeat(3,minmax(0,1fr))}
.sst .sst-stat small{display:block;font-size:12px;line-height:1.3}
.sst .sst-stat strong{display:block;font:bold 26px/1.2 Georgia,serif;color:var(--gold2)}
.sst .sst-stat strong.na{font:bold 15px/1.9 Arial,sans-serif;color:#777}
.sst .sst-stat em{display:block;font-style:normal;font-size:11px;color:#6a6253}
.sst .risk strong{color:#a34232}
.sst .sst-legend{text-align:center;font-size:11px}
.sst .sst-legend b{color:var(--navy);text-decoration:underline}
.sst .center{text-align:center}
.sst .sst-map{border:1px solid var(--gold);padding:18px;background:#fff}
.sst .sst-map a,.sst button{color:var(--navy);font-weight:bold}
.sst button{background:#eae3d1;border:1px solid var(--gold);padding:10px 18px;cursor:pointer;font-size:14px}
.sst .sst-ft .sst-stats{background:transparent}.sst .sst-ft .sst-stat strong{color:#e0c582}
.sst .sst-ft a{color:#fff}.sst .sst-ft hr{border:0;border-top:1px solid rgba(224,197,130,.5);margin:18px 0}
.sst .print-only{display:none}
.sst .sst-bar{height:12px;background:linear-gradient(to right,#b85a4b 0 40%,#c4a35e 40% 60%,#59866b 60%);position:relative;margin-top:6px}
.sst .sst-bar i{position:absolute;top:-5px;height:22px;width:3px;margin-left:-1.5px;background:var(--navy)}
.sst .sst-barlabels{display:flex;justify-content:space-between;font-size:11px}
.sst .sst-note{font-size:11px;color:#555}
.sst-gauges-off .cmi-wrap,.sst-gauges-off .cmi-group,.sst-gauges-off .gauge-std,.sst-gauges-off .cmi-legend,.sst-gauges-off .gauge-concl{display:none!important}
.sst-detail-head{max-width:960px;margin:28px auto 0;text-align:center;font-family:Georgia,serif;color:#142736}
.sst-detail-head h2{font-size:26px;margin:0 0 6px}
.sst-detail-head button{background:#eae3d1;border:1px solid #B59A50;padding:8px 16px;cursor:pointer;font-weight:bold;color:#142736}
@media(max-width:560px){.sst section{padding:16px}.sst .sst-cols{grid-template-columns:1fr;gap:12px}
  .sst .sst-stats{grid-template-columns:repeat(2,minmax(0,1fr))}.sst .sst-stats.three{grid-template-columns:repeat(3,minmax(0,1fr))}
  .sst .sst-stat strong{font-size:22px}.sst h1{font-size:28px}.sst h2{font-size:23px}.sst .sst-top{font-size:11px}}
@media print{@page{size:letter landscape;margin:.35in}
  html,body{background:#fff!important;margin:0!important;padding:0!important}
  *{print-color-adjust:exact;-webkit-print-color-adjust:exact}
  body>*:not(.sst){display:none!important}
  .sst{max-width:none;background:#fff}
  .sst>:not(#windows){display:none!important}
  #windows{padding:0;border:0;break-inside:avoid}
  #windows .print-only{display:block!important}
  #windows .screen-only{display:none!important}
  #windows .sst-hd{padding:12px 18px}
  #windows .sst-hero{height:130px}
  #windows .sst-cols{margin-top:14px}
  #windows h2{font-size:23px;margin:8px 0}#windows h3{font-size:19px;margin:6px 0}
  #windows .sst-cols{gap:24px;padding:0 18px}#windows p{font-size:13px;margin:6px 0}
  #windows .sst-stats{margin:8px 18px}#windows .sst-story{padding:0 18px}
  #windows .sst-ft{padding:10px}}
"""


def _stat(label, val, sub="", unit="%"):
    v = _f(val, unit) if not isinstance(val, str) else val
    cls = ' class="na"' if v == NA else ""
    return (f'<div class="sst-stat"><small>{esc(label)}</small><strong{cls}>{esc(v)}</strong>'
            + (f'<em>{esc(sub)}</em>' if sub else "") + '</div>')


def story_html(d, info, picks_html):
    town, seg = info["town"], info["seg"]
    seg_line = f"{seg + ' Homes' if seg else 'All Homes'} | Single-Family Resale"
    top = f'<div class="sst-top"><b class="g">{esc(info["domain"])}</b><span>{esc(info["date"])}</span></div>'
    contact = f'{esc(d["email"])} | {esc(d["phone"])}'
    team = esc(d["team"].upper())

    # 1 Two Windows
    w_head, w_story = windows_story(d, town, seg)
    b = window_band(d["contracts_exact"])
    legend = " &nbsp; | &nbsp; ".join(
        (f"<b>{t}</b>" if i == b else t) for i, t in enumerate(
            ["Under 20% — Weak", "20–30% — Moderate", "31–39% — Active", "40%+ — Open"]))
    a, c = d["contracts_n"], d["contingent_n"]
    windows = f'''<section id="windows">
<header class="sst-hd print-only">{top}<h2>Two Windows for {esc(town)} Sellers</h2><b class="g">{esc(seg_line)}</b></header>
<img class="sst-hero print-only" src="snapshot_home.jpg" alt="">
<h2 class="screen-only">Two Windows for Home Sellers</h2>
<div class="sst-cols"><div><div class="sst-eye">Before you list</div><h3>The Listing Window</h3><b>Are buyers out?</b>
<p>Look at the percentage of homes listed in the last 30 days that are already under contract, and the percentage of those contracts that are contingent.</p></div>
<div><div class="sst-eye">After you launch</div><h3>The Selling Window</h3><b>How much does the selling window matter?</b>
<p>Compare the average days on market for homes capturing the selling window with those that do not.</p></div></div>
<div class="sst-stats">{_stat("Contracts", d["contracts"], f"{a[0]} of {a[1]} new listings" if a else "")}{_stat("Contingencies", d["contingent"], f"{c[0]} of {c[1]} contracts" if c else "")}{_stat("DOM Contracts", d["dom_uc"], "", "")}{_stat("DOM Rest", d["dom_rest"], "", "")}</div>
<div class="sst-legend">{legend}</div>
<div class="sst-story"><h2>{esc(w_head)}</h2><p>{esc(w_story)}</p></div>
<div class="center screen-only"><button type="button" onclick="window.print()">Print Two Windows Card</button></div>
<footer class="sst-ft print-only"><b class="g">{team}</b><div>{contact}</div></footer>
</section>'''

    # 2 Current Market
    m_head, m_story = market_story(d, seg)
    s_head, s_body = std_story(d, seg)
    sn = d["success_n"]
    marker = f'<i style="left:{max(0, min(100, d["uc"]))}%"></i>' if d["uc"] is not None else ""
    bar = (f'<div class="sst-bar" role="img" aria-label="{d["uc"]}% under contract">{marker}</div>'
           '<div class="sst-barlabels"><span>BUYERS</span><span>NEUTRAL</span><span>SELLERS</span></div>') if d["uc"] is not None else ""
    risk = " risk" if control(d["uc"]) == "buyers" else ""
    std = f'<h2>{esc(s_head)}</h2><p>{esc(s_body)}</p>' if s_head else ""
    market = f'''<section id="current-market"><div class="sst-eye center">The current market</div>
<h2>{esc(m_head)}</h2><p>{esc(m_story)}</p>
<div class="sst-stats{risk}">{_stat("Under Contract", d["uc"], "of current inventory")}{_stat("Success Rate", d["success"], f"{sn[0]} of {sn[1]} ended listings sold" if sn else "")}{_stat("Over List Price", d["over_list"], f"of {d['closed']} closed sales" if d["closed"] else "")}{_stat("Average DOM", d["avg_dom"], "all listings, last 90 days", "")}</div>
{bar}{std}</section>'''

    # 3 Homes Behind the Headlines
    maps = '''<section id="homes"><h2>The Homes Behind the Headlines</h2><p class="center">Explore the properties driving today’s market conditions.</p>
<div class="sst-cols"><div class="sst-map"><h3>Sold &amp; Withdrawn Map</h3><p>See which homes sold quickly, sold over list price or came off the market unsold in the last 90 days.</p><a href="#sold-map">Explore Recent Results →</a></div>
<div class="sst-map"><h3>Active Market Map</h3><p>See which homes are going under contract and which are still waiting for buyers.</p><a href="#active-map">Explore Your Competition →</a></div></div></section>'''

    # 4 Bigger Picture
    y_head, y_story = ytd_story(d, town, seg)
    bigger = f'''<section id="bigger-picture"><div class="sst-eye center">The bigger picture · Year to date</div>
<h2>{esc(y_head)}</h2><p>{esc(y_story)}</p>
<div class="sst-stats three">{_stat("YTD Inventory", d["ytd_inv"], "vs last year", "±%")}{_stat("YTD Sales", d["ytd_sales"], "vs last year", "±%")}{_stat("YTD Success Rate", d["ytd_success"], "of this year’s listings sold")}</div></section>'''

    # 5 CST Seller Roadmap
    track = "".join(_stat(k, v) for k, v in TRACK)
    roadmap = f'''<footer class="sst-ft" id="roadmap"><b class="g">THE CST SELLER ROADMAP™</b><h2>Markets Change. Winning Strategies Don’t.</h2>
<p>The Market Snapshot identifies the opportunity. The Seller Roadmap™ provides the strategy to capitalize on it.</p>
<div class="sst-stats">{track}</div><a href="{ROADMAP_URL}" target="_blank" rel="noopener">Explore the Seller Roadmap™</a>
<h3>It’s Not About Price. It’s About Strategy.</h3><hr><b class="g">{team}</b><div>{contact}</div></footer>'''

    header = f'''<header class="sst-hd">{top}<h1>How’s the Market in {esc(town)}?</h1><b class="g">{esc(seg_line)}</b>
<div class="sst-tag">The Opportunity. The Risk. The Strategy.</div>{picks_html}</header>
<img class="sst-hero" src="snapshot_home.jpg" alt="{esc(town)} home exterior">'''
    return (f'<!-- sst-story --><style>{CSS}</style><div class="sst">{header}{windows}{market}{maps}{bigger}{roadmap}</div>'
            f'<div class="sst-detail-head"><h2>The Detail</h2><p>Every home behind the figures above, on the map.</p>'
            f'<button type="button" onclick="document.body.classList.toggle(\'sst-gauges-off\');'
            f'this.textContent=document.body.classList.contains(\'sst-gauges-off\')?\'Show the gauges\':\'Hide the gauges\'">'
            f'Show the gauges</button></div><!-- /sst-story -->')


def transform(raw, stem):
    """The story-first version of one snapshot page."""
    info = mw.market_info(stem, raw)
    d = data(raw)
    i, j = raw.find("<!-- cmi-band -->"), raw.find("<!-- mss-city-gauges -->")
    if i < 0 or j < i:
        raise ValueError(f"{stem}: no cmi-band header to replace")
    picks = re.search(r'<div class="mss-picks">.*?</select></div>', raw[i:j], re.S)
    new = raw[:i] + story_html(d, info, picks.group(0) if picks else "") + raw[j:]
    new = mw.LINK_RE.sub("", new)                     # Two Windows now lives on the page
    new = new.replace("<body>", '<body class="sst-gauges-off">', 1)
    # Anchors for the two map links.
    new = new.replace('<!-- mss-uc-map -->\n<section class="wrap hm-wrap">',
                      '<!-- mss-uc-map -->\n<section class="wrap hm-wrap" id="active-map">', 1)
    new = new.replace('<!-- mss-sold-map -->\n<section class="wrap hm-wrap">',
                      '<!-- mss-sold-map -->\n<section class="wrap hm-wrap" id="sold-map">', 1)
    return new, d, info


def main(argv):
    pdf = "--pdf" in argv
    names = [a for a in argv if not a.startswith("--")] or ["Vienna_Luxury"]
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(HERO, OUT / HERO.name)
    for n in names:
        stem = n if n.endswith("_Market_Snapshot") else n + "_Market_Snapshot"
        raw = (HERE / "mss_pages" / f"{stem}.html").read_text(encoding="utf-8")
        new, d, info = transform(raw, stem)
        for need in ('id="active-map"', 'id="sold-map"', 'name="my-snapshot"', 'mss-uc-map-map', 'mss-sold-map-map', 'class="mss-picks"'):
            assert need in new, f"{stem}: lost {need}"
        dest = OUT / f"{stem}.html"
        dest.write_text(new, encoding="utf-8")
        missing = [k for k, v in d.items() if v is None]
        print(f"{dest}  missing: {', '.join(missing) or 'none'}")
        if pdf:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                b = p.chromium.launch()
                pg = b.new_page()
                pg.goto(dest.as_uri())
                pg.pdf(path=str(OUT / f"{stem}_Two_Windows_Card.pdf"), prefer_css_page_size=True, print_background=True)
                b.close()


if __name__ == "__main__":
    main(sys.argv[1:])
