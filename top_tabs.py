"""Six folder tabs on a Roadmap (Casey, 29 Dec 2026, 200 Tapawingo): "Folders
should be: Roadmap, exec. Summary, Buyer Portal, Track record for homes in that
range, Press release, Two windows page with Market stats filled in. I don't want
it look crowded so the text should be small or broken into two lines. Do not
have contact agent tab". On with "top_tabs": true on the property; every other
Roadmap keeps its three tabs and Contact.

The first two are the Roadmap's own views; the others open under the bar in the
Press Release's frame (exec_summary.PRESS_VIEW), so the tabs stay. The Track
Record and Two Windows pages are written into the site by build()."""
import html as _html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACK, WINDOWS = "Track_Record_In_Range.html", "Two_Windows.html"
RANGE = 300_000   # Casey, 29 Dec 2026; as on the Roadmap's highlighted sales

CSS = """<style data-six>
.es-bar.es-rmbar.es-six{padding:8px 14px 0}
.es-six .es-tabs{width:100%;gap:5px;align-items:stretch}
.es-rmbar.es-six .es-tabs>button,.es-rmbar.es-six .es-tabs>a.es-press,.es-rmbar.es-six .es-tabs>button[aria-pressed="true"],.es-rmbar.es-six .es-tabs>a.es-press.on{flex:1 1 auto;width:auto;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center;font-size:13px;line-height:1.2;letter-spacing:0;padding:9px 8px 8px;white-space:nowrap}
.es-six .es-tabs i{font-style:normal}
@media (max-width:700px){.es-bar.es-rmbar.es-six{padding:7px 5px 0}.es-six .es-tabs{gap:3px}
.es-rmbar.es-six .es-tabs>button,.es-rmbar.es-six .es-tabs>a.es-press,.es-rmbar.es-six .es-tabs>button[aria-pressed="true"],.es-rmbar.es-six .es-tabs>a.es-press.on{font-size:11px;padding:6px 2px 5px;border-radius:7px 7px 0 0}
.es-six .es-tabs i{display:block}}
@media (max-width:359px){.es-rmbar.es-six .es-tabs>button,.es-rmbar.es-six .es-tabs>a.es-press,.es-rmbar.es-six .es-tabs>button[aria-pressed="true"],.es-rmbar.es-six .es-tabs>a.es-press.on{font-size:9.5px;padding-left:1px;padding-right:1px}}
</style>"""

# The Buyer Portal keeps to the Roadmap's 912 px when it opens under the tabs.
FRAMED = ("<style data-framed>@media screen{html.in-rm{background:#f5f3ee}html.in-rm body{max-width:912px;margin:0 auto!important}}</style>"
          "<script data-framed>if(window.self!==window.top)document.documentElement.classList.add('in-rm');</script>")


def on(p):
    return bool(p.get("top_tabs"))


def _two(a, b):
    return f"<span><i>{a}</i> <i>{b}</i></span>"


def tabs(p):
    """[(label html, address, #name)] of the four framed pages."""
    import exec_summary as es
    b = p.get("buyer_portal") or {}
    return [(_two("Buyer", "Portal"), p.get("buyer_host_url") or b.get("url"), "#buyer-portal"),
            (_two("Track", "Record"), TRACK, "#track-record"),
            (_two("Press", "Release"), es.PRESS_URL, "#press-release"),
            (_two("Two", "Windows"), WINDOWS, "#two-windows")]


def bar_html(p):
    import exec_summary as es
    links = "".join(f'<a class="es-press" href="{_html.escape(u)}" data-hash="{h}">{t}</a>' for t, u, h in tabs(p))
    return (es.BAR_CSS + es.PRESS_CSS + CSS + '<div class="es-bar es-rmbar es-six"><div class="es-tabs" role="group" aria-label="Roadmap view">'
            '<button type="button" data-es="0" aria-pressed="true">Roadmap</button>'
            f'<button type="button" data-es="1" aria-pressed="false">{_two("Exec.", "Summary")}</button>{links}</div></div>'
            + es.PRESS_VIEW.replace("f.title=cur.textContent", "f.title=cur.textContent.trim()"))


def range_sales(p):
    """(rows, Coming Soon price, period): every CST sale listed within $300K of
    the home's Coming Soon price (gimmicks_pdf.range_sales)."""
    import gimmicks_pdf
    cs = int((p.get("values") or {}).get("coming_soon_override") or 0)
    period, _, rows = gimmicks_pdf.range_sales(p, cs)
    return rows, cs, period


def track_page(p):
    rows, cs, period = range_sales(p)
    if not cs or not rows:
        return ""
    m = lambda v: ("+$" if v > 0 else "&minus;$" if v < 0 else "$") + f"{abs(v):,}"
    over = [r for r in rows if r["over"] > 0]
    dom = [int(re.sub(r"[^\d]", "", str(r["dom"])) or 0) for r in rows]
    short = lambda v: f"${v / 1e6:.2f}".rstrip("0").rstrip(".") + "M" if v >= 995_000 else f"${round(v / 1000)}K"
    tiles = [(len(rows), "CST homes sold in this range"), (f"{len(over)} of {len(rows)}", "sold over list")]
    if over:
        tiles.append((f"+${round(sum(r['over'] for r in over) / len(over)):,}", "average over list, those homes"))
    tiles.append((round(sum(dom) / len(dom)), "average days on market"))
    body = "".join(f'<tr><td>{r["addr"]}, {r["city"]}</td><td>{r["orig"]}</td><td>{r["sale"]}</td>'
                   f'<td class="{"up" if r["over"] > 0 else "no"}">{m(r["over"])}</td><td>{r["dom"]}</td></tr>' for r in rows)
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CST Track Record, {short(cs - RANGE)} to {short(cs + RANGE)}</title>
<style>@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,500&display=swap');
*{{box-sizing:border-box}}body{{margin:0 auto;max-width:912px;background:#fff;color:#142736;font-family:Georgia,'Times New Roman',serif}}html{{background:#f5f3ee}}
header{{background:#142736;color:#fff;text-align:center;padding:26px 18px 24px;border-bottom:3px solid #B59A50}}
header small{{display:block;font-size:11px;font-weight:700;letter-spacing:.2em;text-transform:uppercase;color:#E9C77B}}
h1{{font:700 30px/1.2 'Playfair Display',Georgia,serif;margin:8px 0 6px}}header p{{margin:0;font:italic 16px/1.45 Georgia,serif;color:#F2EDE2}}
main{{padding:22px 24px 34px}}.t{{display:grid;grid-template-columns:repeat({len(tiles)},1fr);gap:10px;background:#eae3d1;padding:16px 10px;text-align:center}}
.t b{{display:block;font:700 26px/1.2 'Playfair Display',Georgia,serif;color:#8A6A2E}}.t span{{font-size:13px;line-height:1.3;display:block}}
table{{width:100%;border-collapse:collapse;margin-top:18px;font-size:15px}}td,th{{padding:8px 10px;border-bottom:1px solid #e6dfcf;text-align:right}}
td:first-child,th:first-child{{text-align:left}}th{{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#8A6A2E;border-bottom:2px solid #A5813B}}
.up{{color:#7a5c22;font-weight:700}}.no{{color:#767676}}.src{{font-size:13px;color:#666;margin:12px 0 0}}
@media(max-width:600px){{h1{{font-size:24px}}main{{padding:16px 10px 26px}}.t{{grid-template-columns:1fr 1fr}}table{{font-size:12px}}td,th{{padding:7px 3px}}th{{font-size:10px;letter-spacing:0}}}}
</style></head><body><header><small>The Casey Samson Team</small><h1>CST Track Record in Your Price Range</h1>
<p>Every CST sale listed from {short(cs - RANGE)} to {short(cs + RANGE)}, within $300K of the ${cs:,} Coming Soon price</p></header>
<main><div class="t">{"".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in tiles)}</div>
<table><thead><tr><th>Home</th><th>List Price</th><th>Sale Price</th><th>Over List</th><th>DOM</th></tr></thead><tbody>{body}</tbody></table>
<p class="src">{period.rstrip(".")}. Sorted by list price. Source: MLS Bright.</p></main></body></html>"""


def windows_page(p):
    """The market's own Two Windows page (mss_windows/, rebuilt from the saved
    MSS page), at 912 px, stacked on a phone, without the link back to the MSS."""
    slug = (p.get("market") or {}).get("slug") or ""
    src = HERE / "mss_windows" / f"{slug.replace('_Market_Snapshot', '')}_Market_Windows.html"
    if not src.exists():
        return ""
    h = src.read_text(encoding="utf-8")
    fonts = HERE / "mss_fliers" / "flier-fonts.css"
    h = h.replace('<link rel="stylesheet" href="flier-fonts.css">',
                  f"<style>{fonts.read_text(encoding='utf-8')}</style>" if fonts.exists() else "")
    h = re.sub(r'<p class="w-back">.*?</p>', "", h, flags=re.S)
    return h.replace("</head>", """<style>html{background:#f5f3ee}body{background:none;padding:0}
.wcard{--u:min(calc(912px/1240),calc(100vw/1240));box-shadow:none}
@media(max-width:700px){.wcard{--u:calc(100vw/660);width:100%}
.w-hero{height:auto;padding:calc(26*var(--u)) calc(30*var(--u))}.w-dom{--s:24}.w-date{position:static;--s:22;margin-top:4px}
.w-title{--s:62!important}.w-subt{--s:34}.w-house{opacity:.3;width:calc(330*var(--u));height:calc(212*var(--u))}
.w-cols{grid-template-columns:1fr;padding:calc(30*var(--u))}.w-col+.w-col{border-left:0;padding-left:0;border-top:1px solid #CDBF9F;margin-top:calc(26*var(--u));padding-top:calc(26*var(--u))}
.w-h{--s:48}.w-p,.w-q{--s:27;white-space:normal}.w-stats{grid-template-columns:1fr 1fr;margin:0 calc(20*var(--u));row-gap:calc(20*var(--u))}
.w-stat:nth-child(3):before{display:none}.w-num{--s:84}.w-lab{--s:28}
.w-legend{flex-wrap:wrap;gap:6px}.w-legend i{display:none}.w-legend span{--s:24}
.w-team{--s:36;gap:calc(16*var(--u))}.w-team:before,.w-team:after{width:calc(50*var(--u))}.w-contact{--s:26}.w-contact b{margin:0 calc(14*var(--u))}}
</style></head>""")


def build(p, out):
    """Write the Track Record and Two Windows pages into the Roadmap's folder."""
    done = []
    for name, page in ((TRACK, track_page(p)), (WINDOWS, windows_page(p))):
        if page:
            (Path(out) / name).write_text(page, encoding="utf-8")
            done.append(name)
        else:
            print(f"  !! {name} not written: no sales in the range, or no Two Windows page for this market")
    return done


def check(r, p, h, out):
    """check_portal: the lock for a Roadmap with the six tabs."""
    bar = re.search(r'<div class="es-bar es-rmbar es-six">(.*?)</div></div>', h, re.S)
    names = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<(?:button|a)\b[^>]*>(.*?)</(?:button|a)>", bar.group(1), re.S)] if bar else []
    want = ["Roadmap", "Exec. Summary", "Buyer Portal", "Track Record", "Press Release", "Two Windows"]
    r.check(names == want, f"LOCK: the top tabs are not {', '.join(want)}: {names}")
    r.check('class="es-contact"' not in h, "LOCK: a Contact tab on a Roadmap that has none")
    r.check('id="pr-view"' in h, "LOCK: no frame for the tabs to open in")
    r.check(all(u for _, u, _ in tabs(p)), "LOCK: a tab has no page to open")
    rows, cs, _ = range_sales(p)
    t = (Path(out) / TRACK).read_text() if (Path(out) / TRACK).exists() else ""
    r.check(t and t.count("<tr><td>") == len(rows), "LOCK: the Track Record page does not hold the range's sales")
    import roadmap_story as rs
    fig, _info = rs.market_figures(p)
    w = (Path(out) / WINDOWS).read_text() if (Path(out) / WINDOWS).exists() else ""
    nums = re.findall(r'class="w-num u">(\d+)', w)
    r.check(fig and nums == [str(fig[k]) for k in ("contracts", "contingent", "dom_uc", "dom_rest")],
            f"LOCK: the Two Windows page does not match the Roadmap's market figures: {nums}")
