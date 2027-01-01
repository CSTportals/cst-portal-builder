"""Two Windows for <Town> Sellers -- one page per resale market.

Casey, 15 Dec 2026: the Vienna "Two Windows for Vienna Sellers" graphic
(Contracts %, Contingencies %, DOM Contracts, DOM Rest, the Weak / Moderate /
Active / Open legend and the CST footer) for every resale market, linked from
that market's snapshot page.

Figures come from the Momentum gauges on each MSS snapshot page:
  Contracts      "New Listings Under Contract"   (homes listed in the last 30 days that went under contract)
  Contingencies  "Of Those, Contingent"
  DOM Contracts  "Days to Contract"              (= the "DOM - Recent Contracts" tile)
  DOM Rest       "Days on Market, The Rest"      (= the "DOM - Rest of Market" tile)

Resale markets are the detached Family / Luxury pages and the single-segment
pages in mss_pages/ (New Homes, NH-vs-Luxury and town home pages are left out).
A market whose page lacks any of the four figures gets no page and no link.

Each page is <Town>_<Seg>_Market_Windows.html, served next to the snapshot
pages. The snapshot pages (segment pages and each tab of the combined town
page) get a "Two Windows for <Town> Sellers" link above the Momentum gauges.

Run by refresh_cache_from_mss.py (mss_pages/ -> mss_windows/) and by
mss_cta.py on the package folder before Casey uploads it.

Usage:
  python3 market_windows.py                      # mss_pages/ -> mss_windows/, link mss_pages/
  python3 market_windows.py <package folder>     # pages + links inside the package folder
  python3 market_windows.py --png [<folder>]     # also render <stem>.png images (output/market_windows/)
"""
import html as _html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKIP = ("New_Homes", "NH_vs", "CO_")   # CO_ = condo pages
LINK_RE = re.compile(r'<!-- cst-windows -->.*?<!-- /cst-windows -->', re.S)
EMAIL, PHONE = "casey@caseysamson.com", "703-508-2535"

# Legend for the Listing Window (Contracts %): Under 20% Weak, 20-30% Moderate,
# 31-39% Active, 40%+ Open -- as on the Vienna graphic.
BANDS = [("Under 20%", "Weak", "#9B2B1F"), ("20–30%", "Moderate", "#8A6420"),
         ("31–39%", "Active", "#7A5A1E"), ("40%+", "Open", "#2F6B2A")]


def _txt(s):
    s = re.sub(r'<[^>]+>', ' ', s)
    return re.sub(r'\s+', ' ', _html.unescape(s)).strip()


def _card(raw, title):
    m = re.search(r'<span class="cmi-t">' + re.escape(title) + r'</span></div>'
                  r'(?:<div class="cmi-n[^"]*">(.*?)</div>)?(?:<div class="cmi-d[^"]*">(.*?)</div>)?', raw, re.S)
    if not m:
        return None, None
    return (_txt(m.group(1) or "") or None), (_txt(m.group(2) or "") or None)


def _bad(desc):
    d = (desc or "").lower()
    return any(k in d for k in ("no new listings", "no new contracts", "none went under contract",
                                "not available", "no homes"))


def figures(raw):
    """The four figures from a snapshot page (or one tab of it), or None for
    each that the page does not carry."""
    out = {}
    for key, title, pat in (("contracts", "New Listings Under Contract", r'^(\d+)%$'),
                            ("contingent", "Of Those, Contingent", r'^(\d+)%$'),
                            ("dom_uc", "Days to Contract", r'^(\d+)$'),
                            ("dom_rest", "Days on Market, The Rest", r'^(\d+)$')):
        n, d = _card(raw, title)
        m = re.match(pat, n or "")
        out[key] = int(m.group(1)) if m and not _bad(d) else None
    return out


LABELS = {"contracts": "Contracts", "contingent": "Contingencies",
          "dom_uc": "DOM Contracts", "dom_rest": "DOM Rest"}


def market_info(stem, raw):
    """Town, segment, domain and date for a segment snapshot page."""
    base = stem[:-len("_Market_Snapshot")]
    seg = next((s for s in ("Family", "Luxury") if base.endswith("_" + s)), None)
    town = base[:-len(seg) - 1] if seg else base
    town = town.replace("_", " ")
    mk = re.search(r'class="mssed-mk">(.*?)<', raw)
    if mk:
        name = _txt(mk.group(1))
        name = re.sub(r'\s+(Family|Luxury)?\s*Homes$', '', name).strip()
        if name:
            town = name
    t = _txt(re.sub(r'<script.*?</script>|<style.*?</style>', '', raw, flags=re.S))
    dom = re.search(r'\b([A-Z0-9]+SNAPSHOT\.COM)\b', t)
    date = (re.search(r'Last Updated: ([A-Z][a-z]+ \d+, \d{4})', t)
            or re.search(r'Week of ([A-Z][a-z]+ \d+, \d{4})', t))
    return {"town": town, "seg": seg, "domain": dom.group(1) if dom else "CSTMARKETUPDATE.NETLIFY.APP",
            "date": date.group(1) if date else "", "base": base}


def band(pct):
    return 0 if pct < 20 else 1 if pct <= 30 else 2 if pct < 40 else 3


ICONS = {
    # Handshake: Lucide "handshake" (ISC licence), drawn on its 24 px grid.
    "contracts": '<g transform="scale(2.6667)" stroke-width="1"><path d="m11 17 2 2a1 1 0 1 0 3-3"/>'
                 '<path d="m14 14 2.5 2.5a1 1 0 1 0 3-3l-3.88-3.88a3 3 0 0 0-4.24 0l-.88.88a1 1 0 1 1-3-3l2.81-2.81a5.79 5.79 0 0 1 7.06-.87l.47.28a2 2 0 0 0 1.42.25L21 4"/>'
                 '<path d="m21 3 1 11h-2"/><path d="M3 3 2 14l6.5 6.5a1 1 0 1 0 3-3"/><path d="M3 4h8"/></g>',
    "contingent": '<path d="M14 6 H40 L50 16 V58 H14 Z" /><path d="M40 6 V16 H50" /><path d="M21 24 H42 M21 32 H42 M21 40 H32" /><path d="M30 48 L35 53 L45 42" />',
    "cal": '<rect x="8" y="12" width="48" height="44" rx="4" /><path d="M8 24 H56 M20 6 V16 M44 6 V16" />'
           '<g stroke="none" fill="currentColor"><rect x="16" y="30" width="7" height="6"/><rect x="28.5" y="30" width="7" height="6"/>'
           '<rect x="41" y="30" width="7" height="6"/><rect x="16" y="42" width="7" height="6"/><rect x="28.5" y="42" width="7" height="6"/>'
           '<rect x="41" y="42" width="7" height="6"/></g>',
}

# Line drawing of a colonial house at dusk with two lit windows; the stock
# photo on the Vienna graphic is not in the repo, so the hero uses this.
HOUSE = '''<svg class="w-house" viewBox="0 0 560 360" aria-hidden="true">
<defs><radialGradient id="glow" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#FFD98A" stop-opacity=".55"/><stop offset="1" stop-color="#FFD98A" stop-opacity="0"/></radialGradient>
<linearGradient id="lit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE7A8"/><stop offset="1" stop-color="#E9B95A"/></linearGradient></defs>
<g fill="none" stroke="#C9A55A" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" opacity=".9">
<path d="M70 150 L280 40 L490 150"/><path d="M95 140 V330 H465 V140"/><path d="M250 40 V20 H275 V53"/>
<path d="M30 330 H530"/><path d="M230 330 V250 H330 V330"/><path d="M220 250 L280 205 L340 250"/>
<path d="M240 250 V330 M320 250 V330"/><path d="M262 268 H298 V330 H262 Z"/>
<path d="M125 175 h50 v60 h-50 z M150 175 v60 M125 205 h50"/><path d="M385 175 h50 v60 h-50 z M410 175 v60 M385 205 h50"/>
<path d="M125 260 h50 v50 h-50 z M150 260 v50"/><path d="M385 260 h50 v50 h-50 z M410 260 v50"/>
<path d="M118 175 v60 M182 175 v60 M378 175 v60 M442 175 v60"/>
<path d="M255 120 a25 25 0 0 1 50 0 v18 h-50 z"/>
</g>
<circle cx="150" cy="205" r="70" fill="url(#glow)"/><circle cx="410" cy="205" r="70" fill="url(#glow)"/>
<g fill="url(#lit)" opacity=".92"><rect x="127" y="177" width="21" height="26"/><rect x="152" y="177" width="21" height="26"/>
<rect x="127" y="207" width="21" height="26"/><rect x="152" y="207" width="21" height="26"/>
<rect x="387" y="177" width="21" height="26"/><rect x="412" y="177" width="21" height="26"/>
<rect x="387" y="207" width="21" height="26"/><rect x="412" y="207" width="21" height="26"/></g>
<g fill="none" stroke="#7E9A6A" stroke-width="2" opacity=".55"><path d="M500 330 C470 300 480 240 520 230 C560 240 570 300 540 330"/><path d="M520 330 V270"/>
<path d="M40 330 C20 305 30 265 60 258 C90 265 95 305 78 330"/><path d="M60 330 V285"/></g>
</svg>'''

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#E9E4D8;font-family:'Source Sans 3','Source Sans Pro','Segoe UI',Helvetica,Arial,sans-serif;color:#14233F;padding:12px 0 40px}
.wcard{--u:min(1px,calc((100vw - 24px)/1240));width:calc(1240*var(--u));margin:0 auto;background:#FBF7EE;
  box-shadow:0 10px 40px rgba(20,35,63,.18);overflow:hidden}
.u{font-size:calc(var(--s)*var(--u))}
.w-hero{position:relative;height:calc(362*var(--u));background:radial-gradient(120% 140% at 85% 30%,#2B4470 0%,#18294A 45%,#101C35 100%);
  color:#fff;padding:calc(30*var(--u)) calc(52*var(--u)) 0;overflow:hidden}
.w-house{position:absolute;right:calc(4*var(--u));bottom:calc(2*var(--u));width:calc(440*var(--u));height:calc(283*var(--u))}
.w-dom{font-weight:700;letter-spacing:.06em;color:#D9B25C;--s:30}
.w-date{position:absolute;right:calc(32*var(--u));top:calc(26*var(--u));--s:26;font-weight:600;color:#F4EEDF}
.w-title{font-family:'Lora',Georgia,serif;font-weight:600;line-height:1.04;margin-top:calc(14*var(--u));position:relative;
  text-shadow:0 2px 14px rgba(0,0,0,.45)}
.w-rule{width:calc(208*var(--u));height:calc(3*var(--u));background:linear-gradient(90deg,#B98B33,#E7C677,#B98B33);
  margin:calc(20*var(--u)) 0 calc(12*var(--u)) calc(12*var(--u))}
.w-subt{font-family:'Lora',Georgia,serif;font-style:italic;--s:40;color:#F6F0E2;padding-left:calc(12*var(--u))}
.gold-bar{height:calc(7*var(--u));background:linear-gradient(90deg,#9C7428,#E3C277 30%,#B98B33 60%,#E3C277 85%,#9C7428)}
.w-cols{display:grid;grid-template-columns:1fr 1fr;padding:calc(38*var(--u)) calc(48*var(--u)) calc(26*var(--u))}
.w-col+.w-col{border-left:calc(1.5*var(--u)) solid #CDBF9F;padding-left:calc(32*var(--u))}
.w-col:first-child{padding-right:calc(26*var(--u))}
.w-eye{--s:27;font-weight:700;letter-spacing:.07em;color:#8A6420}
.w-h{font-family:'Lora',Georgia,serif;font-weight:600;--s:56;color:#0F1E3A;line-height:1.1;margin:calc(14*var(--u)) 0 calc(10*var(--u));white-space:nowrap}
.w-q{--s:26;white-space:nowrap;letter-spacing:-.01em;font-weight:700;color:#14233F;margin-bottom:calc(16*var(--u))}
.w-p{--s:23;line-height:1.42;letter-spacing:-.005em;color:#2A3448}
.w-stats{margin:calc(10*var(--u)) calc(30*var(--u)) 0;background:linear-gradient(180deg,#F1E8D6,#EADFC8);border-radius:calc(8*var(--u));
  display:grid;grid-template-columns:repeat(4,1fr);padding:calc(18*var(--u)) 0 calc(26*var(--u))}
.w-stat{text-align:center;position:relative}
.w-stat+.w-stat:before{content:"";position:absolute;left:0;top:calc(52*var(--u));bottom:calc(30*var(--u));border-left:calc(1.5*var(--u)) solid #C8B48E}
.w-stat svg{width:calc(64*var(--u));height:calc(64*var(--u));color:#8A6420;stroke:currentColor;fill:none;stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}
.w-lab{--s:31;font-weight:600;color:#14233F;margin-top:calc(8*var(--u))}
.w-num{font-family:'Lora',Georgia,serif;font-weight:700;--s:104;line-height:1.02;letter-spacing:-.01em;
  background:linear-gradient(180deg,#A87A2A 0%,#7B5410 70%,#6A470C 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.w-legend{display:flex;justify-content:center;align-items:center;padding:calc(24*var(--u)) calc(30*var(--u)) calc(30*var(--u))}
.w-legend span{--s:25;white-space:nowrap;font-weight:700;padding:calc(5*var(--u)) calc(14*var(--u));border-radius:calc(30*var(--u))}
.w-legend span.on{background:#fff;box-shadow:0 0 0 calc(2*var(--u)) currentColor}
.w-legend i{display:block;width:calc(1.5*var(--u));height:calc(34*var(--u));background:#B8A27A;margin:0 calc(16*var(--u))}
.w-foot{background:#13213D;color:#fff;text-align:center;padding:calc(28*var(--u)) 0 calc(34*var(--u))}
.w-team{display:flex;align-items:center;justify-content:center;gap:calc(36*var(--u));font-family:'Cinzel','Lora',Georgia,serif;
  font-weight:600;--s:50;color:#E2BE6B;letter-spacing:.02em}
.w-team:before,.w-team:after{content:"";width:calc(158*var(--u));height:calc(2*var(--u));background:#C9A055}
.w-contact{--s:33;margin-top:calc(8*var(--u));color:#F3EEE4}
.w-contact b{display:inline-block;width:calc(2*var(--u));height:calc(30*var(--u));background:#C9A055;margin:0 calc(30*var(--u));vertical-align:-10%}
.w-contact a{color:inherit;text-decoration:none}
.w-back{width:calc(1240*var(--u));margin:calc(16*var(--u)) auto 0;padding:0 8px;--s:22;font-size:max(14px,calc(22*var(--u)))}
.w-back a{color:#8A6420;font-weight:700;text-decoration:none}
"""


def page_html(info, fig, snapshot_href):
    town, seg = info["town"], info["seg"]
    subt = f"{seg} Home Market" if seg else "Resale Home Market"
    line2 = f"{town} Sellers"
    # Long town names (Western Loudoun, Fairfax Station) shrink to fit the left side.
    tsize = max(58, min(86, int(15.5 * 86 / max(len(line2), 15.5))))
    on = band(fig["contracts"])
    legend = '<i></i>'.join(
        f'<span class="u{" on" if i == on else ""}" style="color:{c}">{r} — {w}</span>'
        for i, (r, w, c) in enumerate(BANDS))

    def stat(key, val, icon):
        return (f'<div class="w-stat"><svg viewBox="0 0 64 64" aria-hidden="true">{ICONS[icon]}</svg>'
                f'<div class="w-lab u">{LABELS[key]}</div><div class="w-num u">{val}</div></div>')
    stats = (stat("contracts", f'{fig["contracts"]}%', "contracts") + stat("contingent", f'{fig["contingent"]}%', "contingent")
             + stat("dom_uc", fig["dom_uc"], "cal") + stat("dom_rest", fig["dom_rest"], "cal"))
    e = _html.escape
    title = f"Two Windows for {town} Sellers"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)} — {e(subt)}</title>
<meta name="description" content="{e(town)} {e(subt.lower())}: {fig['contracts']}% of homes listed in the last 30 days went under contract, {fig['contingent']}% of those contracts are contingent; {fig['dom_uc']} days on market for recent contracts vs {fig['dom_rest']} for the rest. {e(info['date'])}.">
<link rel="stylesheet" href="flier-fonts.css">
<style>{CSS}</style></head>
<body>
<main class="wcard" id="windows">
 <header class="w-hero">{HOUSE}
  <div class="w-dom u">{e(info['domain'])}</div>
  <div class="w-date u">{e(info['date'])}</div>
  <h1 class="w-title u" style="--s:{tsize}">Two Windows for<br>{e(line2)}</h1>
  <div class="w-rule"></div>
  <div class="w-subt u">{e(subt)}</div>
 </header>
 <div class="gold-bar"></div>
 <section class="w-cols">
  <div class="w-col"><div class="w-eye u">BEFORE YOU LIST</div><h2 class="w-h u">The Listing Window</h2>
   <div class="w-q u">Are buyers out?</div>
   <p class="w-p u">Look at the percentage of homes listed in the last 30 days going under contract and the percentage of those contracts that are contingent.</p></div>
  <div class="w-col"><div class="w-eye u">AFTER YOU LAUNCH</div><h2 class="w-h u">The Selling Window</h2>
   <div class="w-q u">How much does the selling window matter?</div>
   <p class="w-p u">Compare the average days on market for homes capturing the selling window with those that do not.</p></div>
 </section>
 <section class="w-stats">{stats}</section>
 <div class="w-legend">{legend}</div>
 <div class="gold-bar"></div>
 <footer class="w-foot"><div class="w-team u">THE CASEY SAMSON TEAM</div>
  <div class="w-contact u"><a href="mailto:{EMAIL}">{EMAIL}</a><b></b><a href="tel:{PHONE.replace('-', '')}">{PHONE}</a></div></footer>
</main>
<p class="w-back"><a href="{e(snapshot_href)}">&larr; {e(town)} {e(seg + ' ' if seg else '')}Market Snapshot</a></p>
</body></html>
"""


LINK_CSS = ('<style>.cstw{display:flex;align-items:center;gap:14px;max-width:760px;margin:18px auto 22px;padding:14px 20px;'
            'background:#FBF7EE;border:2px solid #A5813B;border-radius:12px;color:#14233F;text-decoration:none;'
            'font-family:Lora,Georgia,serif;box-shadow:0 4px 14px rgba(20,35,63,.08)}'
            '.cstw:hover{background:#F5EDDB}.cstw svg{flex:0 0 40px;width:40px;height:40px}'
            '.cstw b{display:block;font-size:19px;color:#0F1E3A}.cstw small{display:block;font:14px/1.35 "Source Sans 3",'
            '"Segoe UI",Helvetica,Arial,sans-serif;color:#5B5140;margin-top:2px}'
            '.cstw em{margin-left:auto;font-style:normal;font-weight:700;color:#8A6420;font-size:22px}</style>')


def link_block(town, href, fig):
    ico = ('<svg viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="6" width="16" height="28" rx="2" fill="#FFE3A0" stroke="#8A6420" stroke-width="2"/>'
           '<rect x="22" y="6" width="16" height="28" rx="2" fill="#FFE3A0" stroke="#8A6420" stroke-width="2"/>'
           '<path d="M2 20h16M10 6v28M22 20h16M30 6v28" stroke="#8A6420" stroke-width="1.6"/></svg>')
    return (f'<!-- cst-windows -->{LINK_CSS}<a class="cstw" href="{_html.escape(href)}">{ico}'
            f'<span><b>Two Windows for {_html.escape(town)} Sellers</b>'
            f'<small>The Listing Window and the Selling Window: {fig["contracts"]}% of new listings under contract, '
            f'{fig["dom_uc"]} vs {fig["dom_rest"]} days on market</small></span><em>&rarr;</em></a><!-- /cst-windows -->')


def _momentum_at(raw, start=0):
    return raw.find('<div class="cmi-wrap">', start)


def build(folder, out_dir=None, link_folder=None):
    """Write a windows page for each resale segment page in `folder` into
    `out_dir` (default: the same folder) and link them from the snapshot
    pages in `link_folder` (default: `folder`). Returns (built, missing)."""
    folder = Path(folder)
    out_dir = Path(out_dir or folder)
    link_folder = Path(link_folder or folder)
    out_dir.mkdir(parents=True, exist_ok=True)
    built, missing = {}, {}
    pages = sorted(f for f in folder.glob("*_Market_Snapshot.html")
                   if not f.name.startswith("TH_") and not any(s in f.name for s in SKIP))
    for f in pages:
        raw = f.read_text(encoding="utf-8", errors="ignore")
        if 'id="segpanel-' in raw:      # combined Family / Luxury page: linked below
            continue
        fig = figures(raw)
        info = market_info(f.stem, raw)
        lacking = [LABELS[k] for k, v in fig.items() if v is None]
        if lacking:
            missing[f.stem] = lacking
            continue
        name = f"{info['base']}_Market_Windows.html"
        (out_dir / name).write_text(page_html(info, fig, f.name), encoding="utf-8")
        built[info["base"]] = (name, info, fig)
    # Drop pages of markets that no longer qualify.
    for old in out_dir.glob("*_Market_Windows.html"):
        if old.name[:-len("_Market_Windows.html")] not in built:
            old.unlink()
    linked = 0
    for f in sorted(link_folder.glob("*_Market_Snapshot.html")):
        if f.name.startswith("TH_") or any(s in f.name for s in SKIP):
            continue
        raw = f.read_text(encoding="utf-8", errors="ignore")
        new = LINK_RE.sub("", raw)
        base = f.stem[:-len("_Market_Snapshot")]
        spots = []
        if 'id="segpanel-' in new:
            for m in re.finditer(r'id="segpanel-(\w+)"', new):
                b = built.get(f"{base}_{m.group(1)}")
                i = _momentum_at(new, m.end())
                if b and i > 0:
                    spots.append((i, b))
        elif base in built:
            i = _momentum_at(new)
            if i > 0:
                spots.append((i, built[base]))
        for i, (name, info, fig) in sorted(spots, key=lambda s: -s[0]):
            new = new[:i] + link_block(info["town"], name, fig) + new[i:]
        if new != raw:
            f.write_text(new, encoding="utf-8")
        linked += len(spots)
    return built, missing, linked


def render_png(folder, dest):
    """Screenshot each windows page at 1240 px wide (the Vienna graphic's size)."""
    from playwright.sync_api import sync_playwright
    import shutil, tempfile
    folder, dest = Path(folder), Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    # Render from a scratch copy that has the flier fonts beside the pages.
    tmp = Path(tempfile.mkdtemp())
    for f in folder.glob("*_Market_Windows.html"):
        shutil.copy(f, tmp / f.name)
    fonts = folder / "flier-fonts.css"
    if not fonts.exists():
        fonts = HERE / "mss_fliers" / "flier-fonts.css"
    if fonts.exists():
        shutil.copy(fonts, tmp / "flier-fonts.css")
    folder = tmp
    n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1264, "height": 1400}, device_scale_factor=1)
        for f in sorted(folder.glob("*_Market_Windows.html")):
            pg.goto(f.resolve().as_uri())
            pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready")
            pg.locator("#windows").screenshot(path=str(dest / (f.stem + ".png")))
            n += 1
        b.close()
    return n


def main(argv):
    png = "--png" in argv
    args = [a for a in argv if a != "--png"]
    if args:
        folder = Path(args[0])
        built, missing, linked = build(folder)
        out = folder
    else:
        out = HERE / "mss_windows"
        built, missing, linked = build(HERE / "mss_pages", out, HERE / "mss_pages")
    print(f"  market windows: {len(built)} pages, {linked} snapshot links")
    if missing:
        print(f"  {len(missing)} resale page(s) skipped for missing figures:")
        for k, v in missing.items():
            print(f"    {k}: no {', '.join(v)}")
    if png:
        n = render_png(out, HERE / "output" / "market_windows")
        print(f"  {n} images in output/market_windows/")


if __name__ == "__main__":
    main(sys.argv[1:])
