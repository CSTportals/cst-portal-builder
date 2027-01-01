"""The "Email client" page of a Roadmap. Casey, 30 Dec 2026: "The email client should look just like the email
sellers get from Samsonstats", with a handoff from the SamsonStats conversation (its page is
templates/Client_Email.html, kept word for word; the Two Windows wording is Casey's approved form, do not reword).

The button (top_tabs.email_client; only in a browser opened once with ?agent) opens client_email.html on the
Roadmap's own site: the client's name, then "Copy and Paste Roadmap Email" copies the finished email with the
top of the Executive Summary and of the press release as pictures, each fading out over its link (Casey, same day:
"a picture of the executive summary fading out with text under it and Press release fading out with link"). The
weekly email on the same page keeps the market chart. Figures are the Roadmap's own, same week, and
weekly_refresh.py rewrites the page and the picture on Thursdays.

Casey, same day: "I do roadmaps for me and PL When I send agent the web address they should have ability to email
but when they send to client the client should not see email" -- the agent gets the address ending in ?agent, and
the email always carries the plain one. Another agent's email is in that agent's name and links to the press
release copy on their own Roadmap (agent_links.py).

"realtor_email": true (200 Tapawingo; Casey, same day: its Roadmap is "shown on Samsonstats page Private to realtors.
Can we have a email link on that one too", then "For that one, put "agent name" "agent signature"): a second page and
Executive Summary picture that say Agent Name and Agent Signature, with no seller names. Its button shows only where
the Roadmap stands inside that site (top_tabs.REALTOR_HOSTS). A market without the two windows (new homes) keeps the
plain email draft."""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRESS = "https://cstmarketupdate.netlify.app/press-release"   # always the newest one; another agent's Roadmap uses its own copy
PAGE, PICTURE, EXEC = "client_email.html", "press_release_picture.jpg", "executive_summary_picture.jpg"
REALTOR_PAGE, REALTOR_EXEC = "client_email_realtor.html", "executive_summary_picture_realtor.jpg"
FADE = """(fade)=>{const d=document,m=d.querySelector('main'),h=m.querySelector('h2');
 d.querySelectorAll('.act,#done').forEach(e=>e.remove());d.body.style.background='#fff';d.querySelector('.top').style.paddingTop='6px';
 const end=h?h.getBoundingClientRect().top:700,H=Math.round(Math.min(end,1000)+fade);
 const add=c=>{const e=d.createElement('div');e.style.cssText='position:absolute;left:0;top:0;width:100%;box-sizing:border-box;height:'+H+'px;'+c;d.body.appendChild(e)};
 add('border:1px solid #b9b3a4;border-bottom:0');
 add('background:linear-gradient(to bottom,rgba(255,255,255,0) '+(H-fade-20)+'px,rgba(255,255,255,.75) '+(H-fade*.45)+'px,#fff '+(H-6)+'px)');return H}"""


def sheet_now(p):
    """Current market conditions, from the pricing worksheet's rows. Casey, 30 Dec 2026 (2078 Hunters Crest): "Under the
    two windows stats we need correct conditions % UC buyers or sellers market. # Active, Contingent, pending, Avg DOM",
    then "This comes from PM I send over to build roadmap" -- not the whole market's Snapshot counts. In every Roadmap Email
    since 30 Dec 2026, 10:36 AM ("my latest roadmap email had * explaining pricing is temporary and have direct market
    conditions"). One or two homes are no market: their percent is left off. Casey's own DOM in "competition_summary" wins,
    as in the Competition Alert on the picture above it."""
    import roadmap_story as rs
    import state_market
    act, con, pnd, dom = 0, 0, 0, []
    for c in p.get("competition") or []:
        st = str(c.get("status") or "").strip().lower()
        kind = rs.ON_MARKET.get(st) or ("uc" if st == "contingent" else None)
        if kind not in ("active", "uc"):
            continue
        act, con, pnd = act + (kind == "active"), con + (kind == "uc" and st not in ("pending", "pnd")), pnd + (st in ("pending", "pnd"))
        if c.get("dom") is not None:
            dom.append(float(c["dom"]))
    n = act + con + pnd
    if not n:
        return []
    uc = int(100 * (con + pnd) / n + .5)
    own = p.get("competition_summary")
    avg = own["dom"] if isinstance(own, dict) and own.get("dom") else int(sum(dom) / len(dom) + .5) if dom else None
    return ([f"{uc}% Under Contract \u2013 {state_market.side(uc)} Market"] if n > 2 else []) + [f"{act} Active, {con} Contingent, {pnd} Pending"] + (
        [f"{avg} days {'Avg. ' if n > 1 else ''}DOM"] if avg is not None else [])


def data(p):
    """The market's and Virginia's figures as the page wants them, or None."""
    import exec_summary as es
    import roadmap_story as rs
    import state_market
    if rs.is_new_homes(p):
        return None
    fig, info = rs.market_figures(p)
    if not info or not info.get("date") or fig.get("dom_uc") is None:
        return None
    pair = lambda t: [int(x) for x in re.findall(r"\d+", t or "")] or [0, 0]
    won, new = pair(es._market_counts(p)[0])
    inside, of = rs.ninety_counts(p) or (None, None)
    gone, missed = rs.missed_count(p) or (None, None)
    now, kind, seg = state_market.now(p), info.get("kind", "Home"), info.get("seg") or ""
    name = lambda who: " ".join(x for x in (who, seg, "" if kind == "Home" else kind, "Market") if x)
    m = {"place": info["town"], "title": name(info["town"]), "segment": seg, "state": "VA",
         "inventory": now and {"total": now["n"], "underContractPct": now["uc"]},
         "last30": {"listed": new, "underContract": won},
         "last90": {"listed": of, "underContract": inside},
         "inWindow": {"dom": fig.get("dom_uc"), "assessPct": fig.get("oa_uc")},
         "missed": {"dom": fig.get("dom_rest"), "assessPct": fig.get("oa_rest"), "withdrew": gone, "total": missed}}
    v = state_market.figures(info)
    s = v and {"title": name("Virginia"), "last30": {"listed": v["new"], "underContract": v["won"]},
               "inWindow": {"dom": v["dom_uc"], "assessPct": v["oa_uc"]},
               "missed": {"dom": v["dom_rest"], "assessPct": v["oa_rest"], "withdrew": v.get("withdrew"), "total": v.get("missed")}}
    # A county page (Prince William; first 9211 Zachary, 30 Dec 2026) prints the last-30 share and the Success Rate
    # without the counts behind them: say the share, never "No homes were listed".
    if not new and fig.get("contracts") is not None and not rs.none_listed(p):
        m["last30"]["pct"] = fig["contracts"]
    if missed is None and rs._success_rate(p) is not None:
        m["missed"]["successPct"] = rs._success_rate(p)
    m["now"] = sheet_now(p)
    return {"week": f"Week of {info['date']}", "market": m, "state": s or None}


def page(p, realtor=False):
    """The page's HTML, or "" where the home keeps the plain draft. realtor: the one with Agent Name and Agent Signature."""
    import build_portal
    import exec_summary as es
    d = data(p)
    if not d:
        return ""
    d["own"] = None if realtor else {k: v for k, v in (p.get("client_email") or {}).items() if k != "note"} or None     # {subject, client, top: [paragraphs], link, next, close, sign}, or None
    import agent_links
    import private_label
    host = (build_portal.seller_host(p) or "").rstrip("/")
    pl = private_label.resolve(dict(p)).get("private_label") if agent_links.wanted(p) else None
    d["company"] = (pl.get("team_name") or pl.get("office") or "") if pl else "The Casey Samson Team"
    if realtor:
        d["company"], d["by"] = "Agent Signature", "Agent Name"
    d["press"] = f"{host}/press_release.html" if pl else PRESS
    h = (HERE / "templates" / "Client_Email.html").read_text(encoding="utf-8")
    for k, v in (("ADDRESS", p["address"]), ("AGENT", "Agent Name" if realtor else es.contact_agent(p).get("display") or "Casey Samson"),
                 ("CLIENT", "" if realtor else (d["own"] or {}).get("client") or p.get("seller_names") or ""), ("ROADMAP", host + "/")):
        h = h.replace("{{" + k + "}}", html.escape(v))
    return h.replace("{{PICTURE}}", PICTURE).replace("{{EXEC}}", REALTOR_EXEC if realtor else EXEC).replace("{{DATA}}", json.dumps(d).replace("<", "\\u003c"))


def picture(fresh=False, p=None):
    """The top of the press release, fading out. The public one is saved in templates/ and made again when it is
    not there or fresh; another agent's comes from their own copy."""
    import agent_links
    f, url = HERE / "templates" / PICTURE, PRESS
    if p and agent_links.wanted(p):
        import press_release
        import tempfile
        t = Path(tempfile.mkdtemp())
        (t / "release.html").write_text(press_release.page(p), encoding="utf-8")
        f, url = t / PICTURE, (t / "release.html").as_uri()
    elif f.exists() and not fresh:
        return f.read_bytes()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as w:
        b = w.chromium.launch()
        g = b.new_page(viewport={"width": 560, "height": 1400}, device_scale_factor=2.4)
        g.goto(url, wait_until="networkidle")
        g.evaluate("document.fonts.ready")
        t = g.evaluate(FADE, 210)
        g.screenshot(path=str(f), type="jpeg", quality=82, clip={"x": 0, "y": 0, "width": 560, "height": t})
        b.close()
    return f.read_bytes()


def exec_picture(p, out, realtor=False):
    """The Executive Summary down to its first section, fading out as the prices begin, from the built Roadmap."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as w:
        b = w.chromium.launch()
        g = b.new_page(viewport={"width": 820, "height": 1600}, device_scale_factor=1.7)
        g.goto((Path(out) / f"{p['prefix']}_Roadmap.html").resolve().as_uri() + "#executive-summary", wait_until="load")
        g.evaluate("document.fonts.ready")
        g.wait_for_timeout(800)
        if realtor:
            g.evaluate("""()=>{const q=s=>document.querySelector('#es-view '+s);q('.es-eye').textContent='Gold Standard';q('.es-by').textContent='Prepared by Agent Name'}""")
        box = g.evaluate("""()=>{const d=document,p=d.querySelector('#es-view .es-page'),v=p.querySelector('.es-vals'),
          r=p.getBoundingClientRect(),t=r.top+scrollY,H=Math.round(v.getBoundingClientRect().top-r.top+150),
          e=d.createElement('div');d.querySelectorAll('.es-bar,#es-agent').forEach(x=>x.style.visibility='hidden');
          p.style.position='relative';e.style.cssText='position:absolute;left:0;right:0;top:0;height:'+H+'px;z-index:9999;box-sizing:border-box;border:1px solid #b9b3a4;border-bottom:0;background:linear-gradient(to bottom,rgba(255,255,255,0) '+(H-210)+'px,rgba(255,255,255,.8) '+(H-85)+'px,#fff '+(H-6)+'px)';
          p.appendChild(e);return {x:r.left+scrollX,y:t,width:r.width,height:H}}""")
        shot = g.screenshot(type="jpeg", quality=84, clip=box, full_page=True)
        b.close()
    (Path(out) / (REALTOR_EXEC if realtor else EXEC)).write_bytes(shot)
    return shot


def build(p, out):
    h = page(p)
    if not h:
        return []
    (Path(out) / PAGE).write_text(h, encoding="utf-8")
    (Path(out) / PICTURE).write_bytes(picture(p=p))
    exec_picture(p, out)
    if not p.get("realtor_email"):
        return [PAGE, PICTURE, EXEC]
    (Path(out) / REALTOR_PAGE).write_text(page(p, True), encoding="utf-8")
    exec_picture(p, out, True)
    return [PAGE, PICTURE, EXEC, REALTOR_PAGE, REALTOR_EXEC]


def check(r, p, h, out):
    """check_portal: the button is there for the agent only, and its page is this home's."""
    r.check("<script data-agent>" in h and h.count(">Email client<") == 0, "LOCK: the Email client button is missing, or shows to the client")
    if data(p):
        import agent_links
        m = Path(out) / PAGE
        t = m.read_text(encoding="utf-8") if m.exists() else ""
        r.check(t == page(p) and all((Path(out) / f).exists() for f in (PICTURE, EXEC)),
                "LOCK: the client email page or one of its pictures is missing or not this home's current figures")
        r.check(h.count(PAGE) == 1, "LOCK: the client email page is linked where a client could see it")
        if p.get("realtor_email"):
            m = Path(out) / REALTOR_PAGE
            t2 = m.read_text(encoding="utf-8") if m.exists() else ""
            r.check(t2 == page(p, True) and (Path(out) / REALTOR_EXEC).exists() and h.count(REALTOR_PAGE) == 1 and not agent_links.wanted(p)
                    and not re.search(r"casey ?samson", t2, re.I) and not (p.get("seller_names") and p["seller_names"] in t2),
                    "LOCK: the realtors' email page is missing, out of date, or names Casey or the sellers")
        if agent_links.wanted(p):
            r.check(not re.search(r"cst(?:snapshot|marketupdate)|casey ?samson|a-?listers", t, re.I),
                    "LOCK: another agent's client email names Casey or a CST site")
