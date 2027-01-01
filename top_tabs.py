"""Folder tabs on a Roadmap (Casey, 29 Dec 2026, 200 Tapawingo; Executive Summary
moved to a switch under Roadmap 30 Dec): Roadmap, Buyer Portal, Track Record (homes in that range), Press Release
and Contact; "I don't want it look crowded so the text should be small or broken
into two lines". A Two Windows tab was on it that morning and came off ("they
have that"). On with "top_tabs": true on the property; every other Roadmap keeps
its three tabs and Contact.

The first is the Roadmap itself, in two views; the next three open under the bar in
the Press Release's frame (exec_summary.PRESS_VIEW), so the tabs stay. Contact
goes to the agent's contact info at the foot, as on 26110 Jawaher. The Track
Record page is written into the site by build()."""
import datetime
import html as _html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACK = "Track_Record_In_Range.html"

CSS = """<style data-six>
.es-bar.es-rmbar.es-six{padding:8px 14px 0}
.es-six .es-tabs{width:100%;gap:5px;align-items:stretch}
.es-rmbar.es-six .es-tabs>a.es-contact,.es-rmbar.es-six .es-tabs>button,.es-rmbar.es-six .es-tabs>a.es-press,.es-rmbar.es-six .es-tabs>button[aria-pressed="true"],.es-rmbar.es-six .es-tabs>a.es-press.on{flex:1 1 auto;width:auto;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center;font-size:13px;line-height:1.2;letter-spacing:0;padding:9px 8px 8px;white-space:nowrap}
.es-six .es-tabs i{font-style:normal}
@media (max-width:700px){.es-bar.es-rmbar.es-six{padding:7px 5px 0}.es-six .es-tabs{gap:3px}
.es-rmbar.es-six .es-tabs>a.es-contact,.es-rmbar.es-six .es-tabs>button,.es-rmbar.es-six .es-tabs>a.es-press,.es-rmbar.es-six .es-tabs>button[aria-pressed="true"],.es-rmbar.es-six .es-tabs>a.es-press.on{font-size:11px;padding:6px 2px 5px;border-radius:7px 7px 0 0}
.es-six .es-tabs i{display:block}}
@media (max-width:359px){.es-rmbar.es-six .es-tabs>a.es-contact,.es-rmbar.es-six .es-tabs>button,.es-rmbar.es-six .es-tabs>a.es-press,.es-rmbar.es-six .es-tabs>button[aria-pressed="true"],.es-rmbar.es-six .es-tabs>a.es-press.on{font-size:9.5px;padding-left:1px;padding-right:1px}}
</style>"""

# The Buyer Portal keeps to the Roadmap's 912 px when it opens under the tabs.
FRAMED = ("<style data-framed>@media screen{html.in-rm{background:#f5f3ee}html.in-rm body{max-width:912px;margin:0 auto!important}"
          "html.in-rm #es-view .es-in{padding-top:0}html.in-rm #es-view .es-head{margin:0 -24px}}</style>"
          "<script data-framed>if(window.self!==window.top)document.documentElement.classList.add('in-rm');</script>")


# Casey, 29 Dec 2026: "so everything looks uniform": one header on every tab, the
# Executive Summary's navy one with the home's photo, at one size and full width.
UNI = """@media screen{.es-head,[data-sh] .es-head{min-height:156px!important;padding:20px 28px 20px 0!important;box-sizing:border-box;max-width:none!important}
.es-head h1{font-size:28px!important}.es-head .es-photo{width:46%!important}}
@media screen and (max-width:700px){.es-head,[data-sh] .es-head{min-height:240px!important;padding:122px 18px 16px!important;align-items:flex-start!important}.es-head h1{font-size:25px!important}.es-head .es-photo{width:100%!important;height:150px!important}}"""

# Casey, 29 Dec 2026: "Buyer Portal Header should be in same blue": the menu block
# and the under construction strip take the top bar's blue.
BLUE = "@media screen{.site-bar,.site-head,.site-head+div[style],.band{background:#142736!important}}"


def head_html(p, eye, title, gold, rest, by):
    """That header for the pages built here (Track Record, Two Windows)."""
    photo = p.get("hero_photo") or ((p.get("photos") or [None])[0])
    img = f'<img class="es-photo" src="{_html.escape(photo)}" alt="">' if photo else ""
    return (f'<header class="es-head">{img}<div class="es-ht"><div class="es-eye">{eye}</div><h1>{title}</h1>'
            f'<div class="es-addr">{gold}<span class="es-place"> &middot; {rest}</span></div><div class="es-by">{by}</div></div></header>')


def head_css():
    """The header's own rules out of exec_summary.CSS, for a page without it."""
    import exec_summary as es
    a = es.CSS.index(".es-head{position"); b = es.CSS.index(".es-sec{margin-top")
    m = es.CSS.index(" .es-head{padding:110px"); n = es.CSS.index(" .es-pair{", m)
    return es.CSS[a:b] + "@media (max-width:700px){" + es.CSS[m:n] + "}" + UNI


NEW_FROM = datetime.date(2026, 12, 30)


def on(p):
    """"top_tabs" on the property decides; without it, every new listing whose report_date is 30 Dec 2026 or later
    has the folders, another agent's included. Casey that day, of 9211 Zachary Ct (Ferris Eways), built like 26110
    Jawaher: "this is an old roadmap no folders for buyer portal or email"."""
    if "top_tabs" in p:
        return bool(p["top_tabs"])
    import exec_summary as es
    try:
        d = datetime.datetime.strptime(str(p.get("report_date") or ""), "%A, %B %d, %Y").date()
    except ValueError:
        return False
    return d >= NEW_FROM and es.new_listing(p) and not p.get("sample") and bool((p.get("buyer_portal") or {}).get("url"))


def no_band(p):
    """These homes have no "Our Standard" band."""
    return bool(p.get("no_standard_band", on(p)))


def _two(a, b):
    return f"<span><i>{a}</i> <i>{b}</i></span>"


def tabs(p):
    """[(label html, address, #name)] of the three framed pages."""
    import press_choice
    import exec_summary as es
    b = p.get("buyer_portal") or {}
    return [(_two("Buyer", "Portal"), p.get("buyer_host_url") or b.get("url"), "#buyer-portal"),
            (_two("Track", "Record"), TRACK, "#track-record"),
            (_two("Press", "Release"), press_choice.PAGE if press_choice.on(p) else es.PRESS_URL, "#press-release")]


def bar_html(p):
    import exec_summary as es
    links = "".join(f'<a class="es-press" href="{_html.escape(u)}" data-hash="{h}">{t}</a>' for t, u, h in tabs(p))
    return ((es.UNDER if p.get("under_folders") else "") + es.BAR_CSS + es.PRESS_CSS + CSS + f'<style>{UNI}</style>' + '<div class="es-bar es-rmbar es-six"><div class="es-tabs" role="group" aria-label="Roadmap view">'
            f'<button type="button" data-es="0" aria-pressed="true">Roadmap</button>{links}<a class="es-contact" href="#pl-letterhead">{_two("Contact", _html.escape((es.contact_agent(p).get("display") or "Casey Samson").split()[0]))}</a></div></div>'
            + SUB + es.PRESS_VIEW.replace("f.title=cur.textContent", "f.title=cur.textContent.trim()") + email_client(p))


# Casey, 30 Dec 2026: "On the folder bar remove executive summary and make that a subcategory like you do for
# buyer portal": the Buyer Portal's switch, under the Roadmap folder. exec_summary.JS runs its two buttons; the
# script here keeps the Roadmap folder gold in both views and the switch off the other folders.
SWITCH = """.es-subbar .es-tabs button{box-sizing:border-box;width:184px;padding:9px 6px;text-align:center;white-space:nowrap}
@media (max-width:480px){.es-subbar .es-tabs button{width:152px;padding:8px 4px;font-size:14px}}"""   # both switches, one size
SUB = """<style data-sub>@media screen{.es-bar.es-subbar{top:var(--subtop,44px);z-index:4990;box-sizing:border-box}
body.es-pr .es-subbar,body.es-ct .es-subbar,html.es-under .es-subbar{display:none!important}}
""" + SWITCH + """</style>
<div class="es-bar es-subbar"><div class="es-tabs" role="group" aria-label="Roadmap view"><button type="button" data-es="0" aria-pressed="true">Detailed Roadmap</button><button type="button" data-es="1" aria-pressed="false">Executive Summary</button></div></div>
<script data-sub>(function(){var b=document.body,bar=document.querySelector('.es-rmbar'),r=bar.querySelector('button');
function s(){var c=b.classList;r.setAttribute('aria-pressed',String(!c.contains('es-pr')&&!c.contains('es-ct')));}
function t(){document.documentElement.style.setProperty('--subtop',bar.offsetHeight+'px');}
new MutationObserver(s).observe(b,{attributes:true,attributeFilter:['class']});
document.addEventListener('DOMContentLoaded',s);window.addEventListener('resize',t);window.addEventListener('load',t);t();})();</script>"""


REALTOR_HOSTS = r"^https:\/\/(www\.)?(cstmarketupdate\.netlify\.app|(samsonstats|samsonsnapshot|cstsnapshot)\.com)(\/|$)"


def email_client(p):
    """Casey, 30 Dec 2026: "I need some thing that allows me to have an email client button that when the client
    sees it it disappears". Opening the Roadmap once with ?agent on its address turns the button on in that
    browser only (?agent=off turns it off); the address bar goes back to the plain address, and the email it
    starts carries the plain address, so the client's copy never has the button. Same day: it opens the
    copy-and-paste email page (client_email.py), or a plain draft on a home without one."""
    import json
    import client_email
    import exec_summary as es
    a = es.contact_agent(p)
    who = p.get("seller_names")
    # inside the realtors' section of SamsonStats: always on, and it opens the page with Agent Name and Agent Signature
    realtor = bool(p.get("realtor_email") and client_email.data(p))
    inside = ("var R=false;try{R=window.self!==window.top&&/" + REALTOR_HOSTS + "/.test((location.ancestorOrigins||[])[0]||document.referrer);}catch(e){}"
              if realtor else "")
    stop = "if(!R&&(!on||window.self!==window.top))return;" if realtor else "if(!on||window.self!==window.top)return;"
    lines = [f"Hello {who}," if who else "Hello,", "", f"Here is your Seller Roadmap for {p['address']}:", "{URL}", "",
             *[x for x in (a.get("display"), a.get("phone")) if x]]
    d = json.dumps({"s": f"Your Seller Roadmap: {p['address']}", "b": "\n".join(lines),
                    "p": client_email.PAGE if client_email.data(p) else "",
                    **({"r": client_email.REALTOR_PAGE} if realtor else {})}).replace("<", "\\u003c")
    return ("<script data-agent>(function(){var K='cst-agent',q=new URLSearchParams(location.search),on=false;"
            "if(q.has('agent')){on=q.get('agent')!=='off';try{on?localStorage.setItem(K,'1'):localStorage.removeItem(K);}catch(e){}"
            "q.delete('agent');var z=q.toString();try{history.replaceState(null,'',location.pathname+(z?'?'+z:'')+location.hash);}catch(e){}}"
            "else{try{on=localStorage.getItem(K)==='1';}catch(e){}}" + inside + stop +
            f"var D={d},a=document.createElement('a');a.id='es-agent';a.textContent='Email client';"
            + ("if(R)D.p=D.r;" if realtor else "") + "if(D.p){a.href=D.p;a.target='_blank';}else a.href='mai'+'lto:?subject='+encodeURIComponent(D.s)+'&body='+encodeURIComponent(D.b.replace('{URL}',location.origin+'/').replace(/\\n/g,'\\r\\n'));"
            "a.title='Only you see this button';"
            "a.style.cssText='position:fixed;right:16px;bottom:16px;z-index:6000;padding:13px 22px;border-radius:999px;background:#B59A50;color:#142736;border:2px solid #142736;font:700 16px/1.2 Georgia,serif;text-decoration:none;box-shadow:0 3px 12px rgba(0,0,0,.35)';"
            "var c=document.createElement('style');c.textContent='@media print{#es-agent{display:none!important}}';document.head.appendChild(c);"
            # not a direct child of body: the views park body's children off screen
            "document.querySelector('.es-rmbar').appendChild(a);})();</script>")


def range_sales(p):
    """(rows, Coming Soon price, period): every CST sale listed within 20% of
    the home's Coming Soon price (gimmicks_pdf.range_sales)."""
    import gimmicks_pdf
    cs = int((p.get("values") or {}).get("coming_soon_override") or p.get("track_price") or 0)
    period, _, rows = gimmicks_pdf.range_sales(p, cs)
    return rows, cs, period


def track_page(p):
    rows, cs, period = range_sales(p)
    if not cs or not rows:
        return ""
    import gimmicks_pdf
    span = gimmicks_pdf.track_span(cs)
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
    import exec_summary as es   # another agent's page carries that agent's name in its header
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CST Track Record, {short(cs - span)} to {short(cs + span)}</title>
<style>@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;1,500&display=swap');
*{{box-sizing:border-box}}body{{margin:0 auto;max-width:912px;background:#fff;color:#142736;font-family:Georgia,'Times New Roman',serif}}html{{background:#f5f3ee}}
{head_css()}
main{{padding:22px 24px 34px}}.t{{display:grid;grid-template-columns:repeat({len(tiles)},1fr);gap:10px;background:#eae3d1;padding:16px 10px;text-align:center}}
.t b{{display:block;font:700 26px/1.2 'Playfair Display',Georgia,serif;color:#8A6A2E}}.t span{{font-size:13px;line-height:1.3;display:block}}
table{{width:100%;border-collapse:collapse;margin-top:18px;font-size:15px}}td,th{{padding:8px 10px;border-bottom:1px solid #e6dfcf;text-align:right}}
td:first-child,th:first-child{{text-align:left}}th{{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#8A6A2E;border-bottom:2px solid #A5813B}}
.up{{color:#7a5c22;font-weight:700}}.no{{color:#767676}}.src{{font-size:13px;color:#666;margin:12px 0 0}}
@media(max-width:600px){{main{{padding:16px 10px 26px}}.t{{grid-template-columns:1fr 1fr}}table{{font-size:12px}}td,th{{padding:7px 3px}}th{{font-size:10px;letter-spacing:0}}}}
</style></head><body>{es.pl_block(p, head_html(p, "The Casey Samson Team &middot; Track Record", "CST Track Record", f"{short(cs - span)} to {short(cs + span)}", "by list price", f"Every CST sale listed within {gimmicks_pdf.TRACK_PCT}% of the ${cs:,} Coming Soon price"))}
<main><div class="t">{"".join(f"<div><b>{a}</b><span>{b}</span></div>" for a, b in tiles)}</div>
<table><thead><tr><th>Home</th><th>List Price</th><th>Sale Price</th><th>Over List</th><th>DOM</th></tr></thead><tbody>{body}</tbody></table>
<p class="src">{period.rstrip(".")}. Sorted by list price. Source: MLS Bright.</p></main></body></html>"""


def build(p, out):
    """Write the Track Record page, and the press releases where there are two, into the Roadmap's folder."""
    import press_choice
    if press_choice.on(p):
        press_choice.write(out)
    page = track_page(p)
    if not page:
        print(f"  !! {TRACK} not written: no sales in the range")
        return []
    (Path(out) / TRACK).write_text(page, encoding="utf-8")
    return [TRACK]


def check(r, p, h, out):
    """check_portal: the lock for a Roadmap with the six tabs."""
    bar = re.search(r'<div class="es-bar es-rmbar es-six">(.*?)</div></div>', h, re.S)
    names = [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<(?:button|a)\b[^>]*>(.*?)</(?:button|a)>", bar.group(1), re.S)] if bar else []
    import exec_summary as es
    want = ["Roadmap", "Buyer Portal", "Track Record", "Press Release",
            f"Contact {(es.contact_agent(p).get('display') or 'Casey Samson').split()[0]}"]
    r.check(names == want, f"LOCK: the top tabs are not {', '.join(want)}: {names}")
    r.check('class="es-bar es-subbar"' in h and h.count('data-es="1"') == 1, "LOCK: no Detailed Roadmap | Executive Summary switch under the Roadmap tab")
    r.check('id="pr-view"' in h, "LOCK: no frame for the tabs to open in")
    r.check(all(u for _, u, _ in tabs(p)), "LOCK: a tab has no page to open")
    got = re.findall(r'<a class="es-press" href="([^"]*)"', bar.group(1)) if bar else []
    r.check(len(got) == 3 and [_html.unescape(u) for u in got[:2]] == [u for _, u, _ in tabs(p)[:2]],
            f"LOCK: the Buyer Portal or Track Record folder opens the wrong page: {got}")
    import press_choice
    press_choice.check(r, p, h, out)
    rows, cs, _ = range_sales(p)
    t = (Path(out) / TRACK).read_text() if (Path(out) / TRACK).exists() else ""
    r.check(t and t.count("<tr><td>") == len(rows), "LOCK: the Track Record page does not hold the range's sales")
