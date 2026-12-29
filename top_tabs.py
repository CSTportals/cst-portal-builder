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


def windows_facts(p):
    """The Two Windows page's numbers: Virginia and the home's own market."""
    import json
    import exec_summary as es
    import market_freeze
    import roadmap_story as rs
    import state_market
    fig, info = rs.market_figures(p)
    va = state_market.figures(info) if fig and info else None
    if not va or not va.get("missed"):
        return None
    stats = (json.loads(market_freeze.src("market_cache.json").read_text()).get(p["market"]["slug"]) or {}).get("stats") or {}
    uc = re.match(r"(\d+)%", str(stats.get("under_contract") or ""))
    row = lambda f, last30, w, n: {
        "win": [(f["contracts"], "%", "Last 30", last30), (f["dom_uc"], "", "Avg. DOM", ""), (f["oa_uc"], "%", "% of Assess", "")],
        "miss": [(100 - round(100 * w / n) if n else None, "%", "Success Rate", f"{n - w} out of {n}" if n else ""),
                 (f["dom_rest"], "", "Avg. DOM", ""), (f["oa_rest"], "%", "% of Assess", "")]}
    w, n = rs.missed_count(p) or (0, 0)
    kind = "" if info["kind"] == "Home" else info["kind"] + " "
    return {"info": info, "uc": int(uc.group(1)) if uc else None,
            "names": (f"Virginia {info['seg']} {kind}Market", f"{info['town']} {info['seg']} {kind}Market"),
            "va": row(va, f"{va['won']} out of {va['new']}" if va["new"] else "", va["withdrew"], va["missed"]),
            "home": row(fig, es._market_counts(p)[0] or "", w, n)}


def windows_say(h):
    """The Market Snapshot's own sentence (its tw2-say script): a part that is
    not true in this market, or a gain over 30%, is left out."""
    (_, fd, fa), (sr, sd, sa) = ([x[0] for x in h[k]] for k in ("win", "miss"))
    pp = []
    if fd and sd and round(sd / fd, 1) > 1:
        pp.append(f"selling {round(sd / fd, 1):g} times faster")
    if fa and sa and 0 < round(100 * (fa / sa - 1)) <= 30:
        pp.append(f"making {round(100 * (fa / sa - 1))}% more")
    if sr is not None and sr < 100 and int(h["miss"][0][3].split()[-1]) >= 5:
        pp.append(f"eliminating the risk of withdrawal that {100 - sr}% of sellers face")
    t = ((", ".join(pp[:-1]) + " and " if len(pp) > 1 else "") + pp[-1] + " makes a strong case for selling in the first 30 days."
         if pp else "It is critical to sell in the first 30 days.")
    return t[0].upper() + t[1:] + (" Fortunately, our Pricing Strategy and home preparation protocols make selling in the "
                                   "first month, over list price with no inspection our Standard.")


def windows_page(p):
    """Casey, 29 Dec 2026, with two screenshots of SamsonSnapshot.com: "On Market
    update it should have this type header and this format. You already know the
    market based on roadmap": the navy photo header, Two Windows for Home
    Sellers, then the home's market card beside Virginia. The header is worded
    for the seller, not the agent."""
    f = windows_facts(p)
    if not f:
        return ""
    e, info = _html.escape, f["info"]
    photo = p.get("hero_photo") or ((p.get("photos") or [None])[0])
    side = "" if f["uc"] is None else "Buyers Market" if f["uc"] < 40 else "Neutral Market" if f["uc"] <= 60 else "Sellers Market"
    box = lambda name, k, gold: (f'<div class="box{" gold" if gold else ""}"><h4>{e(name)}</h4><div class="row">' + "".join(
        f'<div><b>{"&ndash;" if v is None else f"{v}{u}"}</b><span>{l}</span><i>{n or "&nbsp;"}</i></div>'
        for v, u, l, n in f["home" if gold else "va"][k]) + "</div></div>")
    pair = lambda k: f'<div class="pair">{box(f["names"][0], k, False)}{box(f["names"][1], k, True)}</div>'
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Two Windows for Home Sellers, {e(f["names"][1])}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,600;0,700;1,400;1,500&display=swap">
<style>*{{box-sizing:border-box;margin:0}}html{{background:#f5f3ee;-webkit-text-size-adjust:100%}}
body{{max-width:912px;margin:0 auto;color:#142736;font-family:'Playfair Display',Georgia,'Times New Roman',serif;text-align:center}}
.hd{{position:relative;background:#1a2636;color:#fff;border-bottom:4px solid #B59A50;min-height:188px;display:flex;flex-direction:column;justify-content:center;align-items:flex-end;text-align:right;padding:26px 36px;overflow:hidden}}
.hd img{{position:absolute;left:0;top:0;width:52%;height:100%;object-fit:cover;opacity:.75;-webkit-mask-image:linear-gradient(90deg,#000 45%,transparent);mask-image:linear-gradient(90deg,#000 45%,transparent)}}
.hd>*:not(img){{position:relative}}.hd small{{font-size:12px;font-weight:700;letter-spacing:.24em;text-transform:uppercase;color:#C6A95C}}
.hd h1{{font-size:32px;line-height:1.2;margin:8px 0 6px}}.hd p{{font-style:italic;font-size:15px;line-height:1.5}}.hd p b{{font-style:normal;font-size:18px;color:#C6A95C}}.hd p+p{{margin-top:6px;font-size:14px}}
main{{padding:40px 10px 34px}}h2{{font-size:31px;line-height:1.2}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:56px;padding:24px 50px 36px}}.two small,.wk{{font-size:12.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#8C713E}}
.two h3{{font-size:21px;margin:5px 0 8px}}.two b{{font-size:15.5px}}.two p{{font-size:15.5px;line-height:1.45;margin-top:8px}}
.card{{background:#fff;border:2px solid #142736;padding:28px 26px 26px}}.card h2{{font-size:26px;margin:8px 0 6px}}.uc{{font-size:17px;font-weight:700;color:#8C713E}}.upd{{font-style:italic;font-size:14.5px;color:#4c5660;margin-top:5px}}
.card h3{{font-size:20px;margin:30px 0 14px}}.pair{{display:grid;grid-template-columns:1fr 1fr;gap:16px;padding-bottom:22px;border-bottom:1px solid #B59A50}}
.box{{border:2px solid #142736;padding:18px 10px 14px}}.box.gold{{border-color:#8C713E}}h4{{font-size:16.5px;margin-bottom:14px}}
.row{{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}}.row b{{display:block;font-size:33px;line-height:1.2;color:#8C713E}}.row span{{display:block;font-size:14px;font-weight:700;margin-top:4px}}.row i{{display:block;font-size:13px;color:#4c5660;margin-top:3px}}
.say{{font-size:16.5px;line-height:1.5;padding:0 8px}}.n{{font-size:13px;color:#5c6570;margin-top:12px}}.n+.n{{margin-top:6px}}
@media(max-width:640px){{.hd{{min-height:0;padding:22px 16px;align-items:center;text-align:center}}.hd img{{width:100%;opacity:.28;-webkit-mask-image:none;mask-image:none}}.hd small{{font-size:10px;letter-spacing:.14em}}.hd h1{{font-size:25px}}.hd p{{font-size:13.5px}}.hd p+p{{font-size:12.5px}}
main{{padding:26px 8px}}h2{{font-size:25px}}.two{{grid-template-columns:1fr;gap:22px;padding:18px 12px 26px}}.card{{padding:22px 10px}}.card h2{{font-size:23px}}.pair{{grid-template-columns:1fr;gap:12px}}.row b{{font-size:29px}}.row span{{font-size:13px}}.say{{font-size:15.5px;padding:0 4px}}}}
@media print{{*{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}</style></head><body>
<header class="hd">{f'<img src="{e(photo)}" alt="">' if photo else ""}<small>The Casey Samson Team &middot; Seller Resource</small>
<h1>Your {e(info["town"])} Market Snapshot</h1><p><b>CSTSnapshot.com</b> &middot; Powered by CST Market Update</p>
<p>Week of {e(info["date"])} &middot; Source: Bright MLS Sponsored by Cardinal Title</p></header>
<main><h2>Two Windows for Home Sellers</h2><div class="two">
<div><small>Before you list</small><h3>The Listing Window</h3><b>Are buyers out?</b><p>The % of homes listed in the last 30 day period that go under contract tell us whether buyers are in the market or not.</p></div>
<div><small>After you launch</small><h3>The Selling Window</h3><b>Selling in the window matters!!</b><p>Homes selling in the window sell quickly. Those that miss, face extended market time and an uncertain future.</p></div></div>
<section class="card"><div class="wk">Market Update &middot; Week of {e(info["date"])}</div><h2>{e(f["names"][1])}</h2>
{f'<div class="uc">{f["uc"]}% Under Contract &middot; {side}</div>' if side else ""}
<div class="upd">Updated every Thursday</div>
<h3>Contracts in First 30 Days</h3>{pair("win")}<h3>Listings That Miss the Window</h3>{pair("miss")}
<h3>Don&rsquo;t Miss The Window</h3><p class="say">{windows_say(f["home"])}</p>
<p class="n">30 days DOM is calculated from homes sold in first 30 days over last 90 day period.</p><p class="n">Source: Bright MLS Sponsored by Cardinal Title</p></section></main></body></html>"""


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
    f = windows_facts(p)
    w = (Path(out) / WINDOWS).read_text() if (Path(out) / WINDOWS).exists() else ""
    nums = re.findall(r"<div><b>(.*?)</b>", w)
    want = [("&ndash;" if x[0] is None else f"{x[0]}{x[1]}") for k in ("win", "miss") for who in ("va", "home") for x in f[who][k]] if f else None
    r.check(nums == want, f"LOCK: the Two Windows page does not match the market figures: {nums}")
