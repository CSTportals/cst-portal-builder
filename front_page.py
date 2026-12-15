#!/usr/bin/env python3
"""Market Snapshot front page, Casey's approved layout (15 Dec 2026).

The front page (index.html, MD_index.html, TH_index.html ... in the weekly
MSS package) is written by the MSS build. This rewrites one of those pages
in place, in the order Casey approved:

  1 Navy/gold masthead and panoramic photo
  2 Find Your Town. Discover Your Market. - the page's own filters and the
    live Leaflet map, untouched (all four map modes, legends, popups, links)
  3 Two Windows for Home Sellers (+ print-only 7 x 5 card)
  4 Regional headlines        5 Current market
  6 Local headlines           7 Market comparisons / back to the map
  8 My Snapshot (the page's own form, untouched)
  9 CST Seller Roadmap footer

Nothing is recalculated. Every figure comes from the page itself: the
navigator's "All markets" row (MROW, the same row the map's Market Summary
table totals) for Two Windows, and the build's own newsletter block
(MSSNLS) for the regional, state, county and town stories. A figure the
page does not carry is left out, never filled in. Each segment
(Family/Luxury) gets its own copy, swapped by the page's segment pills.

  python3 front_page.py <package_dir> [page ...] [--out DIR]

Pages default to every *index.html in the package that carries the
newsletter. --out writes the rewritten pages (and fp_hero.jpg) to DIR
instead of over the package.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HERO = HERE / "assets" / "front_page" / "fp_hero.jpg"
ROADMAP_URL = "https://samplesellerportal.netlify.app"
# Verified against the contact line on the Dec 9 snapshot pages.
TEAM, AGENT, PHONE, EMAIL = ("The Casey Samson Team", "Casey Samson",
                             "703-508-2535", "Casey@caseysamson.com")
# Approved CST track record (Casey, 15 Dec 2026: 90% no inspection).
TRACK = [("Success Rate", "97%"), ("Sell First Week", "80%"),
         ("Over List Price", "74%"), ("No Inspection", "90%")]
STATES = {"VA": "Virginia", "MD": "Maryland", "WV": "West Virginia"}
MARK = "<!--FRONTPAGE-->"
# County stories use a CST home in one of the county's towns.
COUNTY_TOWNS = {"Fairfax County": ["Oakton", "Vienna", "Fairfax", "McLean", "Annandale", "Springfield"],
                "Loudoun County": ["Sterling", "Aldie", "Ashburn", "Leesburg"],
                "Western Loudoun": ["Purcellville", "Round Hill", "Waterford"],
                "Prince William County": ["Haymarket", "Gainesville", "Manassas"],
                "Arlington County": ["Arlington"], "Fauquier County": ["Warrenton"]}


def photo_index():
    """{town: [photo path, ...]} from the builder's own listings: each
    property's front photo, twilight first, widest first. Only CST homes."""
    from PIL import Image
    idx = {}
    for d in sorted((HERE / "assets").iterdir()):
        pj = HERE / "properties" / (d.name.lower() + ".json")
        if d.name == "Sample" or not pj.exists():
            continue
        m = re.search(r'"(?:city|town)"\s*:\s*"([^"]+)"', pj.read_text(encoding="utf-8"))
        fr = [p for p in d.glob("*front*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
        if not m or not fr:
            continue
        for p in fr:
            w, h = Image.open(p).size
            if w >= 900:
                idx.setdefault(m.group(1), []).append(("twilight" not in p.name, -w, p.name, p))
    return {t: [b[3] for b in sorted(v)] for t, v in idx.items()}

esc = html.escape


def txt(s):
    """Inner HTML to plain text (entities decoded)."""
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def js_var(s, name):
    i = s.find(f"var {name} = ")
    if i < 0:
        return None
    v, _ = json.JSONDecoder().raw_decode(s[i + len(f"var {name} = "):])
    return v


def num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s or "")
    return float(m.group()) if m else None


def pct(v):
    return None if v is None else f"{round(v)}%"


# ---------------------------------------------------------------- bands
def window_band(p):
    """Listing window on the unrounded Contracts % (same rule as the
    snapshot pages): under 20 weak, 20-30 moderate, 31-39 active, 40+ open."""
    return None if p is None else 0 if p < 20 else 1 if p <= 30 else 2 if p < 40 else 3


BAND_WORD = ["Weak", "Moderate", "Active", "Open"]
BAND_LABEL = ["Weak Momentum", "Buyers Selective", "Buyers Active", "Listing Window Open"]
LEGEND = ["Under 20% — Weak", "20–30% — Moderate", "31–39% — Active", "40%+ — Open"]


def control(uc):
    """Overall % under contract: under 40 buyer's, 40-60 neutral, above 60 seller's."""
    return None if uc is None else "Buyer’s" if uc < 40 else "Seller’s" if uc > 60 else "Neutral"


# ---------------------------------------------------------- newsletter
def parse_article(a):
    """One <article> of the build's newsletter as an ordered item list."""
    m = re.match(r"<article><h2>(.*?)</h2>(.*)</article>$", a, re.S)
    title, body = txt(m.group(1)), m.group(2)
    items = []
    tok = re.compile(
        r'<h3>(?P<h3>.*?)</h3>'
        r'|<div class="tiles[^"]*">(?P<tiles>(?:<div class="tile">.*?</div>)*)</div>'
        r'|<table>(?P<table>.*?)</table>'
        r'|<p class="(?P<pc>[^"]*)">(?P<p>.*?)</p>'
        r'|<p>(?P<pp>.*?)</p>'
        r'|<b>(?P<bar>[^<]*)</b><div>(?P<d1>[^<]*)<div class="bar"[^>]*></div></div>'
        r'<div>(?P<d2>[^<]*)<div class="bar rest"[^>]*></div></div>', re.S)
    for t in tok.finditer(body):
        if t.group("h3") is not None:
            items.append(("h3", t.group("h3")))
        elif t.group("tiles") is not None:
            tiles = [(txt(a), txt(b)) for a, b in re.findall(
                r'<div class="tile"><small>(.*?)</small><strong>(.*?)</strong></div>', t.group("tiles"), re.S)]
            items.append(("tiles", tiles))
        elif t.group("table") is not None:
            rows = [[txt(c) for c in re.findall(r"<t[hd]>(.*?)</t[hd]>", r, re.S)]
                    for r in re.findall(r"<tr>(.*?)</tr>", t.group("table"), re.S)]
            items.append(("table", rows))
        elif t.group("p") is not None:
            p, cls = t.group("p"), t.group("pc")
            link = re.search(r'<a href="([^"]+)">(.*?)</a>', p, re.S)
            if link:
                items.append(("link", (link.group(1), txt(link.group(2)))))
            elif "note" in cls:
                items.append(("note", p))
            elif p.startswith("<i>"):
                items.append(("italic", txt(p)))
            else:
                items.append(("p", p))
        elif t.group("pp") is not None:
            items.append(("p", t.group("pp")))
        else:
            items.append(("bar", (txt(t.group("bar")), num(t.group("d1")), num(t.group("d2")))))
    return title, items


def parse_newsletter(sec):
    """A segment's newsletter section -> regional, stories (grouped),
    selling-window bars, source note, track record tiles."""
    out = {"regional": None, "stories": [], "bars": [], "note": "", "track": [],
           "tagline": "", "heading": ""}
    h = re.search(r"<h1>Headlines for the (.*?)</h1>", sec)
    out["heading"] = txt(h.group(1)) if h else ""
    group = ""
    body = sec[sec.find("</div><h1>") if "</div><h1>" in sec else 0:]
    for m in re.finditer(r"<article>.*?</article>|<h2>(.*?)</h2>", body, re.S):
        if m.group(1) is not None:
            group = txt(m.group(1))
            continue
        title, items = parse_article(m.group(0))
        up = title.upper()
        if title.startswith("Regional"):
            out["regional"] = (title, items)
        elif up == "THE SELLING WINDOW":
            out["bars"] = [v for k, v in items if k == "bar"]
            h3s = [v for k, v in items if k == "h3"]
            out["tagline"] = h3s[-1] if h3s else ""
        elif up.startswith("WHAT THIS MEANS"):
            out["note"] = next((v for k, v in items if k == "note"), "")
        elif up == "THE CASEY SAMSON TEAM":
            out["track"] = next((v for k, v in items if k == "tiles"), [])
        else:
            out["stories"].append((group, title, items))
    return out


# ------------------------------------------------------------- render
def stat(label, val, sub=""):
    return (f'<div class="fp-stat"><small>{esc(label)}</small><strong>{esc(val)}</strong>'
            + (f'<em>{esc(sub)}</em>' if sub else "") + "</div>")


def legend_html(band):
    return '<p class="fp-legend">' + " · ".join(
        f"<b>{t}</b>" if i == band else t for i, t in enumerate(LEGEND)) + "</p>"


def two_windows(seg, info, mrow):
    r = mrow.get(seg) or {}

    def g(k):
        e = r.get(k) or [None, None, None]
        return e

    p30, pc, df, ds = g("p30"), g("pcont"), g("domfast"), g("domslow")
    exact = p30[0] / p30[1] * 100 if p30[0] is not None and p30[1] else p30[2]
    stats = []
    # The page's own sample rule: fewer than 5 recent listings is too few
    # to read a listing window, so Contracts/Contingencies are left out.
    if p30[1] is not None and p30[1] < 5:
        p30, pc = [None, None, None], [None, None, None]
    if p30[2] is not None:
        stats.append(stat("Contracts", pct(p30[2]),
                          f"{p30[0]} of {p30[1]} new listings" if p30[1] else "new listings under contract"))
    if pc[2] is not None:
        stats.append(stat("Contingencies", pct(pc[2]),
                          f"{pc[0]} of {pc[1]} contracts" if pc[1] else "of recent contracts"))
    if df[2] is not None:
        stats.append(stat("DOM Contracts", f"{round(df[2])}", "days · recent contracts"))
    if ds[2] is not None:
        stats.append(stat("DOM Rest", f"{round(ds[2])}", "days · rest of market"))
    if not stats:
        return ""
    band = window_band(exact)
    market = info["market"]
    n = r.get("n")
    scope = (f"{info['state']} navigator · all {n} markets on the map" if n
             else f"{info['state']} navigator")
    cols = ('<div class="fp-two">'
            '<div><span class="fp-eye">Before you list</span><h3>The Listing Window</h3>'
            '<b>Are buyers out?</b><p>When 40% or more of homes listed in the last 30 days go under '
            'contract, the listing window is open.</p></div>'
            '<div><span class="fp-eye">After you launch</span><h3>The Selling Window</h3>'
            '<b>How much does the selling window matter?</b><p>Homes capturing the selling window '
            'sell quickly. Those that miss it face extended market time and an uncertain future.</p></div>'
            '</div>')
    defs = ('<p class="fp-def">Contracts: homes listed in the last 30 days now under contract. '
            'Contingencies: share of those contracts that are contingent. DOM Contracts: '
            'average days on market of recent contracts (the selling window, first 30 days). '
            'DOM Rest: days on market of homes still listed without a contract.</p>')
    leg = legend_html(band) if band is not None else ""
    grid = f'<div class="fp-stats n{len(stats)}">{"".join(stats)}</div>'
    card = (f'<div class="fp-card" aria-hidden="true">'
            f'<div class="fp-card-top"><b>CSTSNAPSHOT.COM</b><span>{esc(info["week"])}</span></div>'
            f'<h2>Two Windows for {esc(info["state"])} Sellers</h2>'
            f'<p class="fp-card-mkt">{esc(market)}</p>{cols}{grid}{leg}'
            f'<div class="fp-card-ft"><b>{esc(TEAM.upper())}</b>'
            f'<span>{esc(AGENT)} | {esc(PHONE)} | {esc(EMAIL)}</span></div></div>')
    return (f'<section class="fp-sec fp-windows">'
            f'<h2>Two Windows for Home Sellers</h2>{cols}'
            f'<div class="fp-panel"><div class="fp-picks" aria-label="Choose a market"></div>'
            f'<p class="fp-mkt">{esc(market)}</p>'
            f'<p class="fp-scope">{esc(scope)}</p>{grid}{leg}{defs}</div>'
            f'<h3 class="fp-tag">The Opportunity Is Real. The Window Is Limited.</h3>'
            f'<div class="fp-c"><button type="button" class="fp-print">Print Two Windows Card</button></div>'
            f'{card}</section>')


def tiles_of(items, i):
    t = [v for k, v in items if k == "tiles"]
    return t[i] if len(t) > i else []


def regional(nl, info):
    if not nl["regional"]:
        return "", ""
    _, items = nl["regional"]
    h3s = [v for k, v in items if k == "h3"]
    rec, cont, uc = tiles_of(items, 0), tiles_of(items, 1), tiles_of(items, 2)
    italic = next((v for k, v in items if k == "italic"), "")
    table = next((v for k, v in items if k == "table"), [])
    link = next((v for k, v in items if k == "link"), None)

    def st(label):
        return label.split(" — ")[0].strip()

    stats = []
    for lab, val in rec:
        b = window_band(num(val))
        stats.append(f'<div class="fp-stat"><small>{esc(st(lab))}</small><strong>{esc(val)}</strong>'
                     + (f"<em>{BAND_LABEL[b]}</em>" if b is not None else "") + "</div>")
    story = ""
    if cont:
        parts = ", ".join(f"{st(l)} {v}" for l, v in cont)
        story = (f'<p class="fp-p">Contingent share of recent contracts: {esc(parts)}. '
                 f'{esc(italic)} A contingent contract points to possible leverage; it is not proof of '
                 f'specific contract terms.</p>')
    # DOM bars from the regional table: Market | Success | DOM Recent | DOM Rest
    bars = ""
    if len(table) > 1 and "DOM Recent" in table[0]:
        i1, i2 = table[0].index("DOM Recent"), table[0].index("DOM Rest")
        mx = max((num(r[i2]) or 0) for r in table[1:]) or 1
        rows = "".join(
            f'<div class="fp-bar"><b>{esc(r[0])}</b>'
            f'<div><i class="g" style="width:{(num(r[i1]) or 0) / mx * 85:.0f}%"></i><span>{esc(r[i1])} days</span></div>'
            f'<div><i class="r" style="width:{(num(r[i2]) or 0) / mx * 85:.0f}%"></i><span>{esc(r[i2])} days</span></div></div>'
            for r in table[1:])
        bars = (f'<div class="fp-panel"><h3>The Selling Window — The Reward vs. The Risk</h3>{rows}'
                f'<p class="fp-cap">Gold: recent contracts capturing the window · Gray: rest of market</p></div>')
    sec4 = (f'<section class="fp-sec fp-regional"><p class="fp-eye fp-c">This Week’s Regional Headlines</p>'
            f'<p class="fp-scope">Regional comparison · Virginia, Maryland and West Virginia</p>'
            f'<h2>{h3s[0] if h3s else ""}</h2>'
            + (f'<div class="fp-stats n{len(stats)}">{"".join(stats)}</div>'
               '<p class="fp-cap">Percentage of homes listed in the last 30 days now under contract.</p>' if stats else "")
            + story + bars + "</section>")
    # 5 current market
    if len(table) > 1 and "Success Rate" in table[0]:
        si = table[0].index("Success Rate")
        ucd = {st(l): v for l, v in uc}
        body = ""
        for r in table[1:]:
            s = num(r[si])
            u = ucd.get(r[0])
            ctl = control(num(u)) if u else None
            body += (f"<tr><td>{esc(r[0])}</td><td>{esc(u or '—')}"
                     + (f'<small>{ctl} market</small>' if ctl else "")
                     + f"</td><td>{esc(r[si])}</td><td>{pct(100 - s) if s is not None else '—'}</td></tr>")
        sec5 = (f'<section class="fp-sec fp-current"><p class="fp-eye fp-c">The Current Market</p>'
                f'<p class="fp-scope">Regional comparison</p>'
                f'<h2>{h3s[1] if len(h3s) > 1 else "The Current Market"}</h2>'
                '<p class="fp-p">Recent contracts measure momentum; the share of all inventory under '
                'contract measures who controls the market: under 40% favors buyers, 40–60% is neutral, '
                'above 60% favors sellers. Success rate counts ended listings that sold; the rest were '
                'withdrawn, expired or cancelled unsold.</p>'
                '<table class="fp-table"><tr><th>Market</th><th>Under Contract</th><th>Success Rate</th>'
                f'<th>Withdrawing Unsold</th></tr>{body}</table>'
                + (f'<p class="fp-c"><a href="{esc(link[0])}">{esc(link[1].rstrip(" »"))} →</a></p>' if link else "")
                + "</section>")
    else:
        sec5 = ""
    return sec4, sec5


def current_from_mrow(seg, info, mrow):
    """Pages without a regional comparison (town homes, condos, new homes):
    the current market from the navigator's own all-markets row."""
    r = mrow.get(seg) or {}
    uc = (r.get("uc") or [None] * 3)[2]
    sr = (r.get("success") or [None] * 3)[2]
    if uc is None and sr is None:
        return ""
    stats = []
    if uc is not None:
        stats.append(stat("Under Contract", pct(uc), f"{control(uc)} market"))
    if sr is not None:
        stats.append(stat("Success Rate", pct(sr), "ended listings that sold"))
        stats.append(stat("Withdrawing Unsold", pct(100 - sr), "withdrawn, expired, cancelled"))
    head = (f"{info['state']} Is in a {control(uc)} Market" if control(uc) and control(uc) != "Neutral"
            else f"{info['state']} Is in a Neutral Market" if uc is not None else "The Current Market")
    return (f'<section class="fp-sec fp-current"><p class="fp-eye fp-c">The Current Market</p>'
            f'<p class="fp-scope">{esc(info["state"])} navigator · {esc(info["market"])}</p>'
            f'<h2>{esc(head)}</h2><div class="fp-stats n{len(stats)}">{"".join(stats)}</div></section>')


def story_html(group, title, items, info, photos, counties):
    h3s = [v for k, v in items if k == "h3"]
    italic = next((v for k, v in items if k == "italic"), "")
    tiles = tiles_of(items, 0)
    link = next((v for k, v in items if k == "link"), None)
    href, label = (link if link else (None, None))
    name = re.sub(r"\s+(Family|Luxury)?\s*(Home|Townhome|Condo|New Home)?\s*Market$", "", title).strip()
    # Correct individual links. The newsletter points every county story
    # at the county comparison and the state story back at this page.
    if href and re.search(r"/(index)?$", href) and name in (info["state"], ""):
        href, label = "#fp-find", f"Explore {info['state']} Towns on the Map ↑"
    elif href and href.endswith("/county_comparison") and "County" in name:
        cname = name.replace(" County", "").strip()
        page = counties.get(cname)
        if page:
            href = info["base"] + page.replace(".html", "").lower()
            label = f"Read {name} Market Snapshot"
    elif label:
        label = label.replace("View ", "Read ").rstrip(" »")
    img = ""
    towns = COUNTY_TOWNS.get(name, [name])
    for town in towns:
        pick = next((p for p in photos["idx"].get(town, []) if p not in photos["used"]), None)
        if pick:
            photos["used"].add(pick)
            rel = "fp_photos/" + pick.stem.lower() + ".jpg"
            photos["copy"][rel] = pick
            img = (f'<figure class="fp-fig"><img class="fp-photo" src="{rel}" '
                   f'alt="A Casey Samson Team home in {esc(town)}" loading="lazy">'
                   f'<figcaption>A Casey Samson Team home in {esc(town)}</figcaption></figure>')
            break
    mini = "".join(f'<span><small>{esc(l)}</small><b>{esc(v)}</b></span>' for l, v in tiles)
    paras = ""
    if len(h3s) > 1:
        paras += f'<p class="fp-p"><b>{h3s[1]}.</b> {esc(italic)}</p>'
    elif italic:
        paras += f'<p class="fp-p">{esc(italic)}</p>'
    return (f'<article class="fp-story{" has-photo" if img else ""}">{img}<div class="fp-story-t">'
            f'<span class="fp-eye">{esc(title.upper())}</span>'
            f'<h3>{h3s[0] if h3s else esc(title)}</h3>{paras}'
            + (f'<div class="fp-mini">{mini}</div>' if mini else "")
            + (f'<p class="fp-c"><a href="{esc(href)}">{esc(label)} →</a></p>' if href else "")
            + "</div></article>")


def local(nl, info, photos, counties):
    if not nl["stories"]:
        return ""
    out, last = [], None
    for group, title, items in nl["stories"]:
        if group != last and group:
            out.append(f'<h3 class="fp-group">{esc(group)}</h3>')
        last = group
        out.append(story_html(group, title, items, info, photos, counties))
    bars = ""
    if nl["bars"]:
        mx = max((b[2] or 0) for b in nl["bars"]) or 1
        rows = "".join(
            f'<div class="fp-bar"><b>{esc(n)}</b>'
            f'<div><i class="g" style="width:{(a or 0) / mx * 85:.0f}%"></i><span>{a:.0f} days</span></div>'
            f'<div><i class="r" style="width:{(b or 0) / mx * 85:.0f}%"></i><span>{b:.0f} days</span></div></div>'
            for n, a, b in nl["bars"] if a is not None and b is not None)
        tag = esc(txt(nl["tagline"])) if nl["tagline"] else ""
        bars = (f'<div class="fp-panel"><h3>The Selling Window — The Reward vs. The Risk</h3>{rows}'
                f'<p class="fp-cap">Gold: DOM recent contracts · Gray: DOM rest of market</p>'
                + (f'<p class="fp-c fp-strong">{tag}</p>' if tag else "") + "</div>")
    note = f'<p class="fp-note">{nl["note"]}</p>' if nl["note"] else ""
    return (f'<section class="fp-sec fp-local"><h2>Around {esc(info["state"])}</h2>'
            f'<p class="fp-c fp-sub">Local headlines from this week’s Market Snapshots</p>'
            + "".join(out) + bars + note + "</section>")


def explore(info, compare_links):
    cards = "".join(f'<a class="fp-cmp" href="{esc(h)}">{esc(t)} →</a>' for h, t in compare_links)
    return (f'<section class="fp-sec fp-explore"><h2>Explore the Markets Behind the Headlines</h2>'
            f'<div class="fp-two"><div class="fp-c"><h3>Market Navigator</h3>'
            f'<a href="#fp-find">Back to the Map ↑</a></div>'
            f'<div class="fp-c"><h3>Market Comparisons</h3>{cards}</div></div></section>')


def footer(track, legal):
    tr = {}
    for l, v in track:
        ll = l.lower()
        key = ("Success Rate" if "success" in ll else "Sell First Week" if "first week" in ll
               else "Over List Price" if "over list" in ll else "No Inspection" if "inspection" in ll else None)
        if key:
            tr[key] = v
    stats = "".join(f'<div><small>{esc(k)}</small><strong>{esc(tr.get(k, v))}</strong></div>' for k, v in TRACK)
    return (f'<footer class="fp-foot"><b class="fp-gold">THE CST SELLER ROADMAP™</b>'
            f'<h2>Markets Change. Winning Strategies Don’t.</h2>'
            f'<p>The Market Snapshot identifies the opportunity. The Seller Roadmap™ provides the winning '
            f'strategy to capitalize on it.</p><div class="fp-track">{stats}</div>'
            f'<p><a href="{ROADMAP_URL}">Explore the Seller Roadmap™ →</a></p>'
            f'<h3>It’s Not About Price. It’s About Strategy.</h3><hr>'
            f'<b class="fp-gold">{esc(TEAM.upper())}</b>'
            f'<p class="fp-contact">{esc(AGENT)} | {esc(PHONE)} | '
            f'<a href="mailto:{EMAIL}">{esc(EMAIL)}</a></p><p class="fp-legal">{legal}</p></footer>')


CSS = r"""
<style id="fp-css">
body{background:#F6F4EE !important;color:#142736}
.fp-mast{background:#142736;color:#fff;text-align:center;padding:22px 28px 22px;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.fp-mast .fp-meta{display:flex;justify-content:space-between;gap:12px;max-width:1240px;margin:0 auto;font-size:15px}
.fp-mast .fp-meta .fp-domain{color:#B59A50;font-weight:500;letter-spacing:.02em;text-decoration:none}
.fp-mast h1{font-size:clamp(28px,4.2vw,44px);font-weight:600;margin:6px 0 4px;letter-spacing:.01em}
.fp-mast h1 a{color:#fff;text-decoration:none}
.fp-mast .fp-news{color:#B59A50;font-size:clamp(19px,2.6vw,30px);font-weight:600;margin:0 0 10px}
.fp-mast .fp-states{font-size:clamp(15px,1.8vw,20px);margin:0}
.fp-mast .fp-today{display:block;font-size:12px;opacity:.75;margin-top:6px}
.fp-hero{display:block;width:100%;height:auto;border-bottom:5px solid #B59A50}
.fp-find{text-align:center;padding:22px 20px 4px;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.fp-find h2{font-size:clamp(24px,3.2vw,36px);margin:0 0 6px;color:#142736}
.fp-find p{margin:0;color:#3d4b57}
.umap-brand{display:none !important}
.headlines-box{display:none !important}
.cst-newsletter.fp{max-width:1050px;margin:0 auto;padding:0;background:transparent;color:#142736;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}
.cst-newsletter.fp h2,.cst-newsletter.fp h3,.fp-foot h2,.fp-foot h3{font-family:Georgia,"Times New Roman",serif;text-align:center;line-height:1.22;color:#142736}
.cst-newsletter.fp h2{font-size:clamp(23px,3vw,30px);margin:6px auto 14px;max-width:860px}
.cst-newsletter.fp h3{font-size:clamp(19px,2.3vw,23px);margin:8px 0}
.fp-sec{padding:30px 30px;border-bottom:1px solid #B59A50}
.fp-c{text-align:center}
.fp-eye{display:block;font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:#94743c;font-weight:700}
.fp-scope{text-align:center;font-size:12.5px;color:#5b6772;font-style:italic;margin:2px 0 6px}
.fp-sub{color:#3d4b57;margin-top:-6px}
.fp-two{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin:8px 0 4px}
.fp-two h3{margin:4px 0 6px !important}
.fp-two p{text-align:left}
.fp-windows .fp-two>div{text-align:center}
.fp-panel{background:#EAE3D1;padding:18px 20px;margin:18px 0}
.fp-mkt{text-align:center;font-weight:700;font-size:18px;margin:0}
.fp-picks{display:flex;justify-content:center;flex-wrap:wrap;gap:10px 16px;margin:0 0 14px}
.fp-pick{display:flex;flex-direction:column;align-items:center;gap:3px}
.fp-pick span{font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#94743c}
.fp-pick select{font:600 16px/1.2 inherit;color:#142736;background:#fff;border:1px solid #B59A50;border-radius:999px;padding:9px 34px 9px 16px;min-height:44px;-webkit-appearance:none;appearance:none;
 background-image:url("data:image/svg+xml;charset=utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 6'%3E%3Cpath d='M0 0l5 6 5-6z' fill='%23142736'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right 13px center;background-size:10px 6px;cursor:pointer}
.fp-pick select:focus-visible{outline:2px solid #142736;outline-offset:2px}
.fp-stats{display:grid;gap:14px;margin:14px 0 6px}
.fp-stats.n4{grid-template-columns:repeat(4,1fr)}.fp-stats.n3{grid-template-columns:repeat(3,1fr)}
.fp-stats.n2{grid-template-columns:repeat(2,1fr)}.fp-stats.n1{grid-template-columns:1fr}
.fp-stat{text-align:center}
.fp-stat small{display:block;font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#142736}
.fp-stat strong{display:block;font:700 34px/1.15 Georgia,serif;color:#94743c}
.fp-stat em{display:block;font-size:12.5px;color:#4d5a66;font-style:normal}
.fp-legend{text-align:center;font-size:13px;color:#3d4b57;margin:8px 0 4px}
.fp-legend b{color:#142736}
.fp-def,.fp-cap{text-align:center;font-size:12.5px;color:#5b6772;margin:6px auto;max-width:760px}
.fp-tag{margin-top:16px !important}
.fp-print{padding:11px 20px;background:#142736;color:#fff;border:0;cursor:pointer;font:600 15px/1 inherit;border-radius:3px}
.fp-print:hover{background:#B59A50}
.fp-card{display:none}
.fp-p{text-align:left;max-width:820px;margin:10px auto}
.fp-bar{margin:10px 0}
.fp-bar b{display:block;font-size:14px}
.fp-bar div{display:flex;align-items:center;gap:8px;font-size:13px;white-space:nowrap}
.fp-bar i{display:inline-block;height:12px;border-radius:3px;min-width:3px}
.fp-bar i.g{background:#B59A50}.fp-bar i.r{background:#8a8f94}
.fp-table{width:100%;border-collapse:collapse;margin:10px 0}
.fp-table th,.fp-table td{padding:10px;text-align:center;border-bottom:1px solid #cfc7b2}
.fp-table td small{display:block;font-size:11.5px;color:#5b6772}
.fp-group{font-family:Georgia,serif;text-align:center;color:#94743c !important;font-size:19px !important;margin:26px 0 4px !important;text-transform:none}
.fp-story{padding:18px 0;border-bottom:1px solid #d8d1bf;text-align:center}
.fp-story h3{margin:6px auto !important;max-width:820px}
.fp-story .fp-p{font-size:15.5px}
.fp-story.has-photo{display:grid;grid-template-columns:minmax(0,42%) 1fr;gap:22px;align-items:start;text-align:center}
.fp-fig{margin:0}.fp-photo{display:block;width:100%;height:auto;border-radius:2px}
.fp-fig figcaption{font-size:11.5px;color:#5b6772;font-style:italic;margin-top:4px;text-align:left}
@media(max-width:640px){.fp-story.has-photo{grid-template-columns:1fr;gap:10px}}
.fp-mini{display:flex;justify-content:center;flex-wrap:wrap;gap:6px 18px;margin:8px 0}
.fp-mini span{text-align:center}
.fp-mini small{display:block;font-size:11.5px;color:#5b6772;text-transform:uppercase;letter-spacing:.04em}
.fp-mini b{font:700 20px Georgia,serif;color:#94743c}
.fp-note{font-size:12px;color:#5b6772;margin-top:16px}
.fp-strong{font-weight:700}
.fp-cmp{display:block;margin:4px 0}
.cst-newsletter.fp a,.fp-foot a{color:#94743c;font-weight:700}
.cstf .cstf-card{display:none !important}
.fp-foot{background:#142736;color:#fff;text-align:center;padding:34px 28px;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;margin-top:30px}
.fp-foot h2,.fp-foot h3{color:#fff !important}
.fp-foot h2{font-size:clamp(23px,3vw,30px);margin:10px 0}.fp-foot h3{font-size:20px;margin:14px 0 6px}
.fp-foot a{color:#d2b574 !important}
.fp-gold{color:#B59A50;letter-spacing:.06em}
.fp-track{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;max-width:820px;margin:16px auto}
.fp-track small{display:block;font-size:13px}
.fp-track strong{display:block;font:700 34px Georgia,serif;color:#B59A50}
.fp-foot hr{border:0;border-top:1px solid rgba(181,154,80,.5);max-width:620px;margin:20px auto}
.fp-contact{margin:6px 0}.fp-legal{font-size:12.5px;opacity:.8}
@media(max-width:640px){
 .fp-sec{padding:22px 16px}.fp-two{grid-template-columns:1fr;gap:12px}
 .fp-stats.n4,.fp-stats.n3,.fp-track{grid-template-columns:repeat(2,1fr)}
 .fp-stat strong,.fp-track strong{font-size:28px}
 .fp-mast .fp-meta{font-size:12px}.fp-table th,.fp-table td{padding:6px 4px;font-size:13px}
}
#fp-print{display:none}
@media print{
 @page{size:7in 5in;margin:0}
 html,body{background:#fff !important;margin:0 !important}
 body>*:not(#fp-print){display:none !important}
 #fp-print{display:block !important}
 *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 #fp-print .fp-card{display:flex;flex-direction:column;justify-content:space-between;width:7in;height:5in;box-sizing:border-box;
   padding:.26in .34in .2in;color:#142736;background:#F6F4EE;border-top:.13in solid #142736;
   font:11px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;overflow:hidden}
 #fp-print .fp-card-top{display:flex;justify-content:space-between;font-size:10px}
 #fp-print .fp-card-top b{color:#94743c}
 #fp-print h2{font:700 21px/1.15 Georgia,serif;text-align:center;margin:2px 0 0}
 #fp-print h3{font:700 14px/1.2 Georgia,serif;margin:2px 0;text-align:center}
 #fp-print .fp-card-mkt{text-align:center;font-weight:700;margin:0;color:#94743c}
 #fp-print .fp-two{display:grid;grid-template-columns:1fr 1fr;gap:.2in;margin:0}
 #fp-print .fp-two>div{text-align:center}#fp-print .fp-two p{margin:2px 0;font-size:10px;text-align:center}
 #fp-print .fp-eye{font-size:8.5px;letter-spacing:.1em;text-transform:uppercase;color:#94743c;font-weight:700}
 #fp-print .fp-stats{display:grid;gap:.1in;margin:0;background:#EAE3D1;padding:.08in}
 #fp-print .fp-stats.n4{grid-template-columns:repeat(4,1fr)}#fp-print .fp-stats.n3{grid-template-columns:repeat(3,1fr)}
 #fp-print .fp-stats.n2{grid-template-columns:repeat(2,1fr)}
 #fp-print .fp-stat{text-align:center}#fp-print .fp-stat small{display:block;font-size:8.5px;font-weight:700;text-transform:uppercase}
 #fp-print .fp-stat strong{display:block;font:700 22px/1.1 Georgia,serif;color:#94743c}
 #fp-print .fp-stat em{display:block;font-size:8px;font-style:normal}
 #fp-print .fp-legend{text-align:center;font-size:9px;margin:0}
 #fp-print .fp-card-ft{display:flex;justify-content:space-between;border-top:1px solid #B59A50;padding-top:4px;font-size:9.5px}
 #fp-print .fp-card-ft b{color:#142736}
}
</style>"""

JS = r"""
<script id="fp-js">
(function(){
  // Dynamic date in the masthead.
  var t = document.querySelector('.fp-today');
  if (t) t.textContent = new Date().toLocaleDateString('en-US',
    {weekday:'long', year:'numeric', month:'long', day:'numeric'});
  // Print Two Windows card: only the card for the segment showing, 7 x 5.
  function fill(){
    var host = document.getElementById('fp-print');
    if (!host) { host = document.createElement('div'); host.id = 'fp-print';
                 document.body.appendChild(host); }
    var sec = document.querySelector('.cst-newsletter.fp:not([hidden]) .fp-card')
           || document.querySelector('.cst-newsletter.fp .fp-card');
    host.innerHTML = sec ? sec.outerHTML : '';
  }
  window.addEventListener('beforeprint', fill);
  document.addEventListener('click', function(e){
    var b = e.target.closest && e.target.closest('.fp-print');
    if (!b) return;
    fill(); window.print();
  });
  // Casey, 15 Dec 2026: the market options sit right over the Two Windows
  // table, so it is obvious the table changes with them. These selects
  // mirror the navigator's own (State, Property Type, Market Segment) and
  // drive them, so the map, the stories and this table all follow.
  function mirror(){
    var src = document.querySelectorAll('.mss-picks select');
    document.querySelectorAll('.fp-picks').forEach(function(host){
      host.innerHTML = '';
      if (!src.length) { host.hidden = true; return; }
      src.forEach(function(s){
        var lab = document.createElement('label'); lab.className = 'fp-pick';
        var cap = document.createElement('span');
        cap.textContent = s.getAttribute('aria-label') || '';
        var c = s.cloneNode(true); c.value = s.value;
        c.addEventListener('change', function(){
          s.value = c.value; s.dispatchEvent(new Event('change'));
          setTimeout(mirror, 60);
        });
        lab.appendChild(cap); lab.appendChild(c); host.appendChild(lab);
      });
    });
  }
  function later(){ setTimeout(mirror, 0); }
  if (document.readyState !== 'loading') later();
  else document.addEventListener('DOMContentLoaded', later);
  document.addEventListener('click', function(e){
    if (e.target.closest && e.target.closest('.umap-tabs button, .umap-mx-swap'))
      setTimeout(mirror, 60);
  });
  // Back to the map lands on the filters, not under the sticky top.
  document.addEventListener('click', function(e){
    var a = e.target.closest && e.target.closest('a[href="#fp-find"]');
    if (!a) return;
    var el = document.getElementById('fp-find');
    if (el) { e.preventDefault(); el.scrollIntoView({behavior:'smooth', block:'start'}); }
  });
})();
</script>"""


def page_info(s):
    st = re.search(r'class="mss-kind-switch mss-state">.*?aria-current="page" title="([^"]+)"', s, re.S)
    state = st.group(1) if st else "Virginia"
    kinds = re.search(r'<div class="mss-kind-switch">(.*?)</div>', s, re.S)
    kind = re.search(r'aria-current="page">([^<]+)<', kinds.group(1)) if kinds else None
    kind = kind.group(1).strip() if kind else "Resales"
    week = re.search(r'class="weekof">([^<]*)<', s)
    week = txt(week.group(1)) if week else ""
    home = re.search(r'class="mh-home" href="([^"]+)"', s)
    base = home.group(1) if home else "https://cstmarketupdate.netlify.app/"
    base = base if base.endswith("/") else base.rsplit("/", 1)[0] + "/"
    segs = {b: txt(t) for b, t in re.findall(r'<button data-seg="(\w+)"[^>]*>([^<]*)</button>', s)}
    return {"state": state, "kind": kind, "week": week, "base": base, "segs": segs}


def rewrite(s, hero_src="fp_hero.jpg"):
    if MARK in s:
        raise SystemExit("already rewritten")
    info0 = page_info(s)
    mrow = js_var(s, "MROW") or {}
    counties = {c["name"]: c["page"] for c in
                [dict(zip(("name", "page"), x)) for x in
                 re.findall(r'\{ name: "([^"]+)", page: "([^"]+)" \}', s)]}
    compare = re.findall(r'<a class="uc-card" href="([^"]+)">.*?<h3>(.*?)</h3>', s, re.S)
    matrix = re.search(r'class="mss-matrix" href="([^"]+)"', s)
    if matrix:
        compare.append((matrix.group(1), "Every Market"))
    photos = {"idx": PHOTOS if PHOTOS is not None else {}, "used": set(), "copy": COPY}

    # 1 masthead
    legal = re.search(r"<footer>(.*?)</footer>", s, re.S)
    mast = (f'{MARK}<header class="fp-mast"><div class="fp-meta"><a class="fp-domain" href="https://cstsnapshot.com">CSTSNAPSHOT.COM</a>'
            f'<span>{esc(info0["week"])}</span></div>'
            f'<h1><a class="mh-home" href="https://cstsnapshot.com">CSTSnapshot</a></h1>'
            f'<p class="fp-news">Your Local Real Estate News Source</p>'
            f'<p class="fp-states">Virginia · Maryland · West Virginia</p>'
            f'<span class="fp-today"></span></header>'
            f'<img class="fp-hero" src="{hero_src}" alt="A Casey Samson Team listing at twilight" width="1976" height="642">'
            f'<section class="fp-find" id="fp-find"><h2>Find Your Town. Discover Your Market.</h2>'
            f'<p>Select your market criteria and click on your town for the latest local real estate news.</p>'
            f'</section>')
    s, n = re.subn(r'<header class="masthead">.*?</header>', lambda m: mast, s, count=1, flags=re.S)
    assert n == 1, "masthead not found"

    # 3-7 per segment, in place of the build's newsletter
    i, j = s.find("<!--MSSNLS-->"), s.find("<!--/MSSNLS-->")
    assert i >= 0 and j > i, "newsletter block not found"
    block = s[i:j]
    secs = re.findall(r'(<section class="cst-newsletter" data-nl="(\w+)"[^>]*>)(.*?)</section>(?=<section class="cst-newsletter"|</div>)',
                      block, re.S)
    assert secs, "no newsletter sections"
    tail = block[block.rfind("</section></div>") + len("</section></div>"):]  # the show()/place() script
    track = []
    out = []
    for _, seg, body in secs:
        nl = parse_newsletter(body)
        photos["used"] = set()
        track = track or nl["track"]
        segname = info0["segs"].get(seg, seg + " Homes")
        market = f"{info0['state']} {segname}" + (f" · {info0['kind']}" if info0["kind"] else "")
        info = dict(info0, market=market)
        s4, s5 = regional(nl, info)
        if not s5:
            s5 = current_from_mrow(seg, info, mrow)
        out.append(f'<section class="cst-newsletter fp" data-nl="{seg}" aria-label="{esc(market)} headlines">'
                   + two_windows(seg, info, mrow) + s4 + s5 + local(nl, info, photos, counties)
                   + explore(info, compare) + "</section>")
    s = s[:i] + '<!--MSSNLS--><div id="cst-nl">' + "".join(out) + "</div>" + tail + s[j:]

    # 9 footer
    s, n = re.subn(r"<footer>.*?</footer>", lambda m: footer(track, legal.group(1) if legal else ""), s,
                   count=1, flags=re.S)
    assert n == 1, "footer not found"

    # The map's 30-day headline said "Too few ... listed here ... to read
    # the market" for whole segments with dozens of listings. The page's
    # own sample rule leaves out markets with fewer than 5 recent listings,
    # so the line stands only when the all-markets row is under that.
    heads = js_var(s, "HEADS")
    reg = js_var(s, "REGION_BY_WEEK")
    if heads and reg:
        now = reg[-1]
        for seg, h in heads.items():
            p30 = (now.get(seg) or {}).get("p30")
            den = ((mrow.get(seg) or {}).get("p30") or [None, None])[1]
            if str(h.get("p30", "")).startswith("Too few") and p30 and den and den >= 5:
                h["p30"] = f"{p30}% of {seg.lower()} homes listed in the last 30 days are under contract"
        k = s.find("var HEADS = ") + len("var HEADS = ")
        _, end = json.JSONDecoder().raw_decode(s[k:])
        s = s[:k] + json.dumps(heads, ensure_ascii=False) + s[k + end:]

    # Casey, 15 Dec 2026: "Title CSTSnapshot. link cstsnapshot.com"
    s = re.sub(r"<title>.*?</title>", f"<title>CSTSnapshot — {esc(info0['state'])} Market Snapshot™</title>", s, count=1, flags=re.S)
    s = s.replace("</head>", CSS + "\n</head>", 1)
    s = s.replace("</body>", JS + "\n</body>", 1)
    return s


PHOTOS = None
COPY = {}


def main(argv):
    global PHOTOS
    args = [a for a in argv if not a.startswith("--")]
    out = None
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
        args.remove(str(out)) if str(out) in args else None
    if not args:
        raise SystemExit(__doc__)
    pkg = Path(args[0])
    pages = args[1:] or sorted(p.name for p in pkg.glob("*index.html")
                               if "<!--MSSNLS-->" in p.read_text(encoding="utf-8"))
    dest = out or pkg
    PHOTOS = photo_index()
    dest.mkdir(parents=True, exist_ok=True)
    for name in pages:
        s = (pkg / name).read_text(encoding="utf-8")
        (dest / name).write_text(rewrite(s), encoding="utf-8")
        print("front page:", dest / name)
    shutil.copy(HERO, dest / "fp_hero.jpg")
    from PIL import Image
    for rel, src in COPY.items():
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert("RGB")
        if im.width > 1000:
            im = im.resize((1000, round(im.height * 1000 / im.width)), Image.LANCZOS)
        im.save(dest / rel, quality=84)


if __name__ == "__main__":
    main(sys.argv[1:])
