"""Buyer Summary: a second view of the Buyer Portal.

Casey, 21 Dec 2026: "Do the same thing with Buyer portal as we did for
roadmap. Let's call it a buyer Summary. We actually already have one so do
the top and header of the page the same way."

Same mechanics as the Roadmap's Executive Summary (exec_summary.py): a
"Buyer Portal | Buyer Summary" switch pinned at the top, the summary in its
own view, the portal parked off screen while the summary shows (so its maps
still size), two printed letter pages. The content is the existing Buyer
Report's (facts, feature headlines, comparable analysis, Authenticated
Values, upgrades and schools, what the owners love, the agents), read from
the property file's buyer_portal block; the top is the Executive Summary's
navy header with the home photo faded into the left corner.

The printed summary (<pricing_pdf>, the Buyer Report's file name) replaces
the old Buyer Report PDF in the buyer folder, so the portal's report link
opens it.

On for every new listing (Casey, 21 Dec 2026), except a sponsored portal or a
buyer analysis; "buyer_summary": true / false sets it by hand.
"""
import html as _html
import re
from pathlib import Path

import exec_summary as es

ES_RE = es.ES_RE


def wanted(p):
    if "buyer_summary" in p:
        return bool(p["buyer_summary"])
    b = p.get("buyer_portal") or {}
    return bool(b) and not (b.get("sponsor") or b.get("buyer_analysis")) and es.new_listing(p)


def _e(s):
    return _html.escape(str(s))


def _raw(s):
    # Property text already carries entities (&ndash;, &amp;): keep them.
    return str(s)


def _money(n):
    return f"${round(n):,}"


def header_html(p, b, title="Buyer Summary"):
    addr = b.get("display_address") or p.get("address")
    place = ", ".join(x for x in (p.get("city"), p.get("state")) if x)
    photo = b.get("hero_photo") or (p.get("photos") or [None])[0]
    img = f'<img class="es-photo" src="{_e(photo)}" alt="{_e(addr)}">' if photo else ""
    lp = b.get("list_price")
    price = f'<div class="es-by">Offered at {_money(lp)}</div>' if lp else ""
    if b.get("sold_for"):   # a sold home is not on offer
        price = f'<div class="es-by">Sold for {_money(b["sold_for"])}</div>'
    return f"""<header class="es-head">{img}<div class="es-ht">
<div class="es-eye">The Casey Samson Team &middot; Buyer Portal</div>
<h1>{title}</h1>
<div class="es-addr">{_e(addr)}<span class="es-place"> &middot; {_e(place)}</span></div>
{price}</div></header>"""


def facts_html(b):
    f = b.get("facts") or []
    if not f:
        return ""
    cells = "".join(f'<div><b>{_raw(n)}</b><span>{_raw(l)}</span></div>' for n, l in f)
    return f'<div class="bs-facts" style="--n:{len(f)}">{cells}</div>'


def features_html(b):
    fh = b.get("feature_headlines") or []
    if not fh:
        return ""
    boxes = "".join(f'<div class="bs-fh"><h4>{_raw(x.get("head", ""))}</h4><p>{" &middot; ".join(_raw(s) for s in x.get("sub") or [])}</p></div>'
                    for x in fh[:4])
    return f'<section class="es-sec bs-feat"><div class="bs-fhs">{boxes}</div></section>'


def comps_html(p, homes=True):
    c = p.get("comps") or {}
    rows = c.get("rows") or []
    if not rows:
        return ""
    sj = p.get("subject") or {}
    b = p.get("buyer_portal") or {}
    lot = lambda v: f"{int(v):,} SF" if v else "&ndash;"
    tr = lambda r, cls="": (f'<tr class="{cls}"><td>{_raw(r[0])}</td><td>{r[1]}</td><td>{int(r[2]):,}</td><td>{lot(r[3])}</td>'
                            f'<td>{_money(r[4]) if r[4] else "&ndash;"}</td><td>{_money(r[5]) if r[5] else "&ndash;"}</td></tr>')
    subj = [b.get("display_address") or p.get("address"), sj.get("built", ""), sj.get("sf") or 0, sj.get("lot"), sj.get("assessment"), None]
    # homes=False: page 1 ran over, so only the subject and the averages stay (Casey, 21 Dec).
    body = (tr(subj, "subj") + ("".join(tr(r) for r in rows) if homes else "")
            + "".join(tr(r, "avg") for r in c.get("summary") or []))
    return f"""<section class="es-sec bs-comps"><div class="es-sh">Comparable Property Analysis</div>
<p class="bs-lede">These qualified comparable properties authenticate the Casey Samson Team value range below.</p>
<div class="bs-tw"><table class="bs-t"><thead><tr><th>Property</th><th>Built</th><th>Finished SF</th><th>Lot</th><th>Assessment</th><th>Sales Price</th></tr></thead>
<tbody>{body}</tbody></table></div></section>"""


def values_html(p):
    """Authenticated Values: navy title band and tall value cards (Casey, 21 Dec)."""
    v = p.get("values") or {}
    sj = p.get("subject") or {}
    ass = sj.get("assessment")
    pct = lambda n: (f'<em>{round(n / ass * 100)}% of assessment</em>' if ass else "")
    cards = "".join(f'<div class="bs-v bs-v-{k}"><small>{lab}</small><b>{_money(v[k])}</b>{pct(v[k])}</div>'
                    for k, lab in (("customary", "Customary Value"), ("premium", "Premium Value")) if v.get(k))
    if not cards:
        return ""
    meta = " &middot; ".join(x for x in (f"Built {sj['built']}" if sj.get("built") else "",
                                          f"{int(sj['sf']):,} SF" if sj.get("sf") else "",
                                          f"Assessment {_money(ass)}" if ass else "") if x)
    return f"""<section class="es-sec bs-vals"><div class="bs-vband"><span class="bs-vk">Authenticated by CST Pricing LLC</span>
<span class="bs-vt">Authenticated Values&trade;</span><span class="bs-vm">{meta}</span></div><div class="bs-vs">{cards}</div></section>"""


def _dist(v):
    # A bare number on the property file is miles.
    return f"{v:.1f} mi" if isinstance(v, (int, float)) else _raw(v)


def distances_html(b, n):
    """Distances from the Buyer Portal's amenities, n places per group.

    Fills what is left of page 2 (Casey, 21 Dec): apply() picks the largest n
    that still prints on two pages."""
    groups = [g for g in (b.get("amenities") or []) if g.get("items")]
    if not groups or n < 1:
        return ""
    cols = "".join(
        f'<div class="bs-dg"><h5>{_raw(g["title"])}</h5><ul>'
        + "".join(f'<li><span>{_raw(it[0])}</span><b>{_dist(it[-1])}</b></li>' for it in g["items"][:n])
        + "</ul></div>" for g in groups)
    return f"""<section class="es-sec bs-dist"><div class="es-sh">Distances</div>
<div class="bs-dgs" style="grid-template-columns:repeat({len(groups)},1fr)">{cols}</div></section>"""


def two_lists(lis, cls=""):
    """The items as two lists side by side. Casey, 23 Dec 2026: "print only
    prints one side of features" -- Safari ignores CSS columns when it prints,
    so the left and right halves are separate lists in a grid. A heading item
    (bs-shd) never ends the left list."""
    n = (len(lis) + 1) // 2
    while n > 1 and "bs-shd" in lis[n - 1]:
        n -= 1
    c = f"bs-li {cls}".strip()
    return (f'<div class="bs-2col"><ul class="{c}">{"".join(lis[:n])}</ul>'
            f'<ul class="{c}">{"".join(lis[n:])}</ul></div>')


def upgrades_html(b):
    f = b.get("features") or {}
    ups = next((v for k, v in f.items() if "update" in k.lower() or "improve" in k.lower()), [])
    head = "Updates &amp; Improvements"
    if not ups and f:   # no dated updates on file: the home's features instead
        head, ups = "Features", [x for v in f.values() for x in v]
    sch = b.get("schools") or []
    if not (ups or sch):
        return ""
    lis = [f"<li>{_raw(x)}</li>" for x in ups]
    if sch:
        lis += ['<li class="bs-shd">Schools</li>'] + [f"<li>{_raw(x)}</li>" for x in sch]
    return f"""<section class="es-sec bs-ups"><div class="es-sh">{head}</div>
{two_lists(lis)}</section>"""


def loves_html(b):
    lv = b.get("loves") or []
    if not lv:
        return ""
    return f"""<section class="es-sec bs-loves"><div class="es-sh">What the Owners Love</div>
{two_lists([f"<li>{_raw(x)}</li>" for x in lv], "bs-love")}</section>"""


def contact_html(p, b, h):
    c = b.get("contacts") or {}
    m = re.search(r"&copy;\s*\d{4}[^<]*", h)
    copy = m.group(0).strip() if m else "&copy; 2026 The Casey Samson Team LLC. All Rights Reserved."
    lines = "".join(
        f'<div class="es-fc"><b>{_raw(n)}</b> <span>|</span> <a href="tel:{_e(re.sub(r"[^0-9+]", "", ph))}">{_e(ph)}</a>'
        + (f' <span>|</span> <a href="mailto:{_e(em)}">{_e(em)}</a>' if em else "") + "</div>" for n, ph, em in (c.get("lines") or []))
    if not lines:
        a = p.get("agent") or {}
        lines = f'<div class="es-fc"><b>{_e(a.get("display", "Casey Samson"))}</b></div>'
    who = c.get("names") or "The Casey Samson Team"
    return f"""<footer class="es-foot"><div class="es-fh">Contact {_raw(who)}</div>
{lines}
<div class="es-fco">{_raw(c.get("team") or "The Casey Samson Team &middot; Samson Properties")}</div>
<div class="es-fco">{copy}</div></footer>"""


CSS = """
.bs-facts{display:grid;grid-template-columns:repeat(var(--n,8),1fr);border:1px solid #E3DCCB;border-top:0;background:#fff;text-align:center;padding:8px 0}
.bs-facts b{display:block;font:700 18px 'Playfair Display',Georgia,serif;color:#142736}.bs-facts span{display:block;font:11px Georgia,serif;letter-spacing:.08em;text-transform:uppercase;color:#6b6252}
.bs-fhs{display:grid;grid-template-columns:1fr 1fr;gap:14px 24px}
.bs-fh{border-top:2px solid #B59A50;padding-top:8px}
.bs-fh h4{font:700 17px 'Playfair Display',Georgia,serif;margin:0 0 4px;color:#142736}.bs-fh p{font:14px/1.45 Georgia,serif;margin:0;color:#3d3a33}
.bs-lede{text-align:center;font:italic 15px Georgia,serif;color:#5b5446;margin:0 0 10px}
.bs-t{width:100%;border-collapse:collapse;font:14px Georgia,serif;text-align:center}
.bs-t th{font:700 11px Georgia,serif;letter-spacing:.08em;text-transform:uppercase;color:#8A6A2E;border-bottom:2px solid #B59A50;padding:6px}
.bs-t td{padding:6px;border-bottom:1px solid #EEE8DA}.bs-t td:first-child{text-align:left}
.bs-t tr.subj td{font-weight:700;background:#F6F0E2}.bs-t tr.avg td{font-weight:700;background:#FAF6EC}
.bs-vband{background:#142736;border-bottom:3px solid #B59A50;color:#fff;text-align:center;padding:12px 16px 10px}
.bs-vk{display:block;font:700 11px Georgia,serif;letter-spacing:.2em;text-transform:uppercase;color:#D9BE7A}
.bs-vt{display:block;font:700 24px/1.2 'Playfair Display',Georgia,serif;color:#fff;margin:3px 0 2px}
.bs-vm{display:block;font:italic 13.5px Georgia,serif;color:#C9D2DA}
.bs-vs{display:grid;grid-template-columns:1fr 1fr;gap:18px;background:#F6F0E2;border:1px solid #E3DCCB;border-top:0;padding:16px 40px}
.bs-v{background:#fff;border:1px solid #E3DCCB;border-top:3px solid #8A9AA8;border-radius:6px;padding:22px 14px;text-align:center}
.bs-v-premium{border-color:#C9A24A;border-top-color:#B59A50;box-shadow:0 0 0 1px #C9A24A inset}
.bs-v small{display:block;font:700 12px Georgia,serif;letter-spacing:.14em;text-transform:uppercase;color:#6b6252}
.bs-v b{display:block;font:700 36px 'Playfair Display',Georgia,serif;color:#957A3E;margin:8px 0 4px}
.bs-v em{display:block;font:italic 13px Georgia,serif;color:#6b6252}
.bs-2col{display:grid;grid-template-columns:1fr 1fr;gap:0 28px;align-items:start;font:14px/1.45 Georgia,serif;color:#142736}
.bs-li{list-style:none;margin:0;padding:0}
.bs-2col li{break-inside:avoid;border-bottom:1px solid #EEE8DA;padding:4px 0}
.bs-2col li.bs-shd{font:700 12px Georgia,serif;letter-spacing:.12em;text-transform:uppercase;color:#8A6A2E;border:0;padding-top:8px}
.bs-love li{border-left:2px solid #E3DCCB;border-bottom:0;padding:3px 0 3px 10px;margin:3px 0}
.bs-tw{overflow-x:auto}
.bs-dgs{display:grid;gap:14px 24px}
.bs-dg h5{font:700 12px Georgia,serif;letter-spacing:.12em;text-transform:uppercase;color:#8A6A2E;margin:0 0 4px;border-bottom:2px solid #B59A50;padding-bottom:4px}
.bs-dg ul{list-style:none;margin:0;padding:0;font:14px/1.4 Georgia,serif;color:#142736}
.bs-dg li{display:flex;justify-content:space-between;gap:10px;border-bottom:1px solid #EEE8DA;padding:4px 0}.bs-dg li b{white-space:nowrap;color:#957A3E}
@media (max-width:700px){.bs-t{min-width:560px}.bs-facts{grid-template-columns:repeat(4,1fr);row-gap:8px}.bs-fhs,.bs-vs,.bs-dgs{grid-template-columns:1fr!important}.bs-2col{grid-template-columns:1fr}.bs-t{font-size:12px}}
@media print{
 /* each page centred top to bottom on the sheet (Casey, 21 Dec); 9.35 in is the tallest
    box Safari's sheet is known to hold, and the PDF re-centres on Chrome's full 10.2 in */
 #es-view .es-page{min-height:9.35in;display:flex;flex-direction:column;justify-content:center}
 #es-view .es-page>:first-child{margin-top:0!important}
 /* sized so each page fits Safari's letter sheet (about 9.3 in) with every comp home in */
 #es-view .es-sec{margin-top:20px}
 .es-page:not(.es-p2) .es-sec{margin-top:13px!important}
 .es-page:not(.es-p2) .es-head{min-height:118px}
 .es-sh{font-size:19px!important;margin-bottom:6px!important}
 .bs-facts b{font-size:17px}.bs-facts span{font-size:9.5px}.bs-facts{padding:8px 0}
 .bs-fh h4{font-size:15.5px;margin-bottom:2px}.bs-fh p{font-size:12.5px;line-height:1.36}.bs-fhs{gap:9px 22px}.bs-fh{padding-top:6px}
 .bs-lede{font-size:13px;margin-bottom:5px}
 .bs-t{font-size:13.5px}.bs-t th{font-size:10.5px;padding:6px 5px}.bs-t td{padding:4px 5px}
 .bs-v{padding:15px 12px}.bs-v small{font-size:11.5px}.bs-v b{font-size:34px}.bs-vs{gap:18px;padding:12px 36px}
 .bs-vband{padding:10px 16px 8px}.bs-vt{font-size:22px}.bs-vm{font-size:12.5px}
 .bs-vband,.bs-vs{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 .bs-2col{grid-template-columns:1fr 1fr;font-size:13.5px;line-height:1.4}.bs-2col li{padding:3px 0}.bs-2col li.bs-shd{padding-top:5px}
 .bs-love li{margin:4px 0;padding:1px 0 1px 10px}
 .bs-dg ul{font-size:13.5px;line-height:1.4}.bs-dg li{padding:4px 0}.bs-dgs{gap:10px 22px}
 .es-p2 .es-foot{margin-top:22px;padding:12px}.es-p2 .es-fh{font-size:12px}.es-p2 .es-fc{font-size:14px}.es-p2 .es-fco{font-size:11px}
}"""


TIGHT = """
@media print{
 .bs-t{font-size:13px}.bs-t td{padding:2px 5px}.bs-t th{padding:4px 5px}
 .bs-v{padding:9px 12px}.bs-v b{font-size:31px;margin:4px 0 2px}.bs-vs{padding:10px 36px}
 .es-page:not(.es-p2) .es-sec{margin-top:11px!important}
}"""


# Same switch as the Roadmap's, but the summary is the default view: the
# detail view has its own hash (#buyer-portal-detail) so links can open it.
JS = (es.JS
      .replace("history.replaceState(null,'',on?'#executive-summary':location.pathname+location.search)",
               "history.replaceState(null,'',on?location.pathname+location.search:'#buyer-portal-detail')")
      .replace("if(/executive-summary/.test(location.hash))set(true,false);",
               "set(!/buyer-portal-detail|^#(?!buyer-summary)[A-Za-z]/.test(location.hash),false);"))
assert "buyer-portal-detail" in JS and "executive-summary" not in JS


def summary_html(p, h, homes=True, dist=0):
    b = p.get("buyer_portal") or {}
    pg1 = "".join(x for x in (header_html(p, b), facts_html(b), features_html(b), comps_html(p, homes),
                              values_html(p)) if x)
    pg2 = "".join(x for x in (upgrades_html(b), loves_html(b), distances_html(b, dist),
                              contact_html(p, b, h)) if x)
    # Casey, 21 Dec: the Buyer Portal opens on the Buyer Summary; the full
    # portal is the other tab, "Buyer Portal Detail".
    bar = ('<div class="es-bar"><div class="es-tabs" role="group" aria-label="Portal view">'
           '<button type="button" data-es="1" aria-pressed="true">Buyer Summary</button>'
           '<button type="button" data-es="0" aria-pressed="false">Buyer Portal Detail</button></div></div>')
    js = JS
    # Nine comps (3270 History Dr, 23 Dec 2026) ran page 1 past Safari's sheet:
    # keep every home and tighten the spacing (Casey, 21 Dec).
    # fit() asks for the same when a shorter list still runs over (200 Tapawingo).
    tight = TIGHT if p.get("_bs_tight") or len((p.get("comps") or {}).get("rows") or []) >= 8 else ""
    return es.pl_block(p, f'<!--ES--><style>{es.CSS}{CSS}{tight}</style>{bar}\n<div id="es-view"><div class="es-in">'
            f'<div class="es-page">{pg1}</div><div class="es-page es-p2">{pg2}</div>{es.PRINT_BTN}'
            f"</div></div>{js}<!--/ES-->\n")


PAGE_IN = 9.35   # tallest printed page that still fits Safari's letter sheet


def _heights(f):
    """Printed .es-page heights (in) in every engine on hand (Safari's WebKit too)."""
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        for eng in ("webkit", "chromium"):
            try:
                br = getattr(pw, eng).launch()
            except Exception:
                continue
            pg = br.new_page(viewport={"width": 720, "height": 1000})
            pg.goto(Path(f).resolve().as_uri() + "#buyer-summary")
            pg.wait_for_timeout(800)
            pg.emulate_media(media="print")
            pg.add_style_tag(content="#es-view .es-page{min-height:0!important}")   # content, not the centring box
            pg.wait_for_timeout(200)
            out.append(pg.evaluate("[...document.querySelectorAll('#es-view .es-page')]"
                                   ".map(e=>e.getBoundingClientRect().height/96)"))
            br.close()
    return out


def fit(p, h, at, out):
    """Keep the comp homes if page 1 fits, then add distances until page 2 is full."""
    b = p.get("buyer_portal") or {}
    most = max([len(g.get("items") or []) for g in b.get("amenities") or []] or [0])
    tmp = out / "_bs_fit.html"
    try:
        def tall(homes, dist):
            tmp.write_text(h[:at] + summary_html(p, h, homes, dist) + h[at:], encoding="utf-8")
            hs = _heights(tmp)
            return [max(x[i] for x in hs) for i in range(2)] if hs else None
        r = tall(True, most)
        if r is None:
            return True, min(most, 3)
        if r[0] > PAGE_IN and not p.get("_bs_tight"):
            p["_bs_tight"] = True
            r = tall(True, most)
        homes = True   # Casey (21 Dec): leave the comp homes in; print CSS is sized for them
        if r[0] > PAGE_IN:
            print(f"  !! Buyer Summary page 1 is {r[0]:.2f} in; tighten the print CSS")
        dist = most
        while dist > 0 and (r := tall(homes, dist))[1] > PAGE_IN:
            dist -= 1
        print(f"  Buyer Summary: comp homes {'kept' if homes else 'left out (page 1 full)'}, "
              f"{dist} distances per group; pages {r[0]:.2f} / {r[1]:.2f} in")
        return homes, dist
    except Exception as e:
        print("  !! Buyer Summary fit skipped --", e)
        return True, min(most, 3)
    finally:
        tmp.unlink(missing_ok=True)


def apply(p, out):
    """Add the switch and the Buyer Summary to the buyer portal in `out`."""
    out = Path(out)
    f = out / "index.html"
    if not f.exists():
        return []
    h = ES_RE.sub("", f.read_text(encoding="utf-8"))
    if not wanted(p):
        f.write_text(h, encoding="utf-8")
        return []
    m = re.search(r"<body[^>]*>", h)
    if not m:
        return []
    b = p.get("buyer_portal") or {}
    h = es.small_hero(p, h, "hero", header_html(p, b, "Buyer Portal"))
    m = re.search(r"<body[^>]*>", h)
    homes, dist = fit(p, h, m.end(), out)
    h = h[:m.end()] + "\n" + summary_html(p, h, homes, dist) + h[m.end():]
    import top_tabs
    if (top_tabs.on(p) or p.get("buyer_uniform")) and "data-framed" not in h:   # it opens under the Roadmap's tabs
        h = h.replace("</head>", top_tabs.FRAMED + f'<style>{top_tabs.UNI}{top_tabs.BLUE}</style>' + "</head>", 1)
    f.write_text(h, encoding="utf-8")
    done = [f.name]
    pdf = (p.get("buyer_portal") or {}).get("pricing_pdf") or f"{p['prefix']}_Buyer_Summary.pdf"
    try:
        es._pdf(f, out / pdf, "#buyer-summary", "#es-view .es-page{min-height:10.15in!important}")
        done.append(pdf)
        # The seller folder's copy of the Buyer Report is the same document.
        sell = out.parent / p["prefix"] / pdf
        if sell.exists():
            import shutil
            shutil.copyfile(out / pdf, sell)
    except Exception as e:
        print("  !! Buyer Summary PDF skipped --", e)
    return done


if __name__ == "__main__":
    import json
    import sys
    pp = json.loads(Path(sys.argv[1]).read_text())
    print(apply(pp, Path(__file__).resolve().parent / "output" / f"{pp['prefix']}_Buyer"))
