"""Private label: portals presented under another agent's name, powered by
CST Pricing (Casey, 9 Nov 2026: "we are going to be private labeling for
agents. Instead of Casey Samson Team it will be another agent powered by CST
Pricing").

Casey's answers, 9 Nov 2026:
  - track record stays CST's, labeled as CST ("CST Pricing Results");
  - a "Powered by CST Pricing" tag sits under the agent's name wherever the
    team name stood as a brand (headers, footers, title bars);
  - Gold Standard(TM) names and the seal stay; the copyright stays with
    The Casey Samson Team LLC (it is CST's work and its protection).

Property file:
    "private_label": {"name": "Jane Agent", "team": "Jane Agent Group",
                      "phone": "703-555-0100", "email": "jane@example.com",
                      "website": "janeagent.com", "office": "Samson Properties"}
Only "name" is required; "team" (if given) is the brand line, otherwise the
name is. Contact fields replace Casey's wherever they appear.

apply_dir(folder, pl) rewrites every page in an output folder; the builders
call it before the PDFs are printed and again at the end.
"""
import re
from pathlib import Path

TAG = "Powered by CST Pricing"
CST = "CST Pricing"
SKIP = ("00_Realtor_Email",)            # the realtor email is CST talking to agents
CST_PAGES = ("Track_Record", "CST_Resales", "Portfolio", "MSS_Map")   # CST's record / CST's stats

_CSS = ('<style id="pl-css">.pl-tag{display:block;font-size:.58em;letter-spacing:.16em;'
        'text-transform:uppercase;opacity:.82;margin-top:.35em;font-weight:600}</style>')

_KEEP = [r"The Casey Samson Team LLC", r"CST-FP [^>]*?\(c\) The Casey Samson Team LLC"]


AGENTS = Path(__file__).resolve().parent / "pl_agents.json"


def resolve(p):
    """Casey, 20 Nov 2026: PL agents are saved once as tags in pl_agents.json.
    "private_label": "ferris_eways" (or {"tag": ..., overrides}) expands to the
    full block in place; a full dict with no tag passes through unchanged."""
    import json
    pl = p.get("private_label")
    if not pl:
        return p
    tag = pl if isinstance(pl, str) else pl.get("tag")
    if tag:
        reg = json.loads(AGENTS.read_text(encoding="utf-8"))
        if tag not in reg:
            raise SystemExit(f"private_label tag '{tag}' not in pl_agents.json "
                             f"(known: {', '.join(k for k in reg if not k.startswith('_'))})")
        full = dict(reg[tag])
        if isinstance(pl, dict):
            full.update({k: v for k, v in pl.items() if k != "tag"})
        full["tag"] = tag
        p["private_label"] = full
    return p


def _brand(pl):
    return pl.get("team") or pl["name"]


def apply(html, pl, fname=""):
    if any(fname.startswith(s) for s in SKIP):
        return html, 0
    before = html
    brand = _brand(pl)
    # protect the copyright and fingerprint
    kept = {}
    def _hold(m):
        k = f"\x00{len(kept)}\x00"
        kept[k] = m.group(0)
        return k
    for pat in _KEEP:
        html = re.sub(pat, _hold, html)

    if any(fname.startswith(s) for s in CST_PAGES):
        # CST's own record and market stats: label them CST, not the agent
        html = re.sub(r"(?:[Tt]he )?Casey Samson Team", CST, html)
    else:
        # CST-labeled items on the agent's pages
        for a, b in [
            # the track-record band title stays CST's (Casey, 15 Nov 2026)
            ("The Casey Samson Team &mdash; The Gold Standard of Listing Strategies",
             f"{CST} &mdash; The Gold Standard of Listing Strategies"),
            ("The Casey Samson Team Track Record", f"{CST} Track Record"),
            # the MSS flier's track-record box (Casey, 1 Dec 2026): CST's numbers
            ("Casey Samson Team Advantage!", f"{CST} Advantage!"),
            ("The Casey Samson Team &mdash; $1.5 million", f"{CST} Results &mdash; $1.5 million"),
            ("The Casey Samson Team &mdash; Track Record", f"{CST} &mdash; Track Record"),
            ("Casey Samson Team &mdash; Track Record", f"{CST} &mdash; Track Record"),
            ("Authenticated by the Casey Samson Team", f"Authenticated by {CST}"),
            ("authenticate the Casey Samson Team value range", f"authenticate the {CST} value range"),
            ("summary of the Casey Samson Team Pricing Strategy", f"summary of the {CST} Strategy"),
            ("The Casey Samson Team (CST) is a seven-agent", f"{CST} is backed by the Casey&#32;Samson Team (CST), a seven-agent"),
            # (&#32; keeps the running-text swap below from turning CST's
            # own name into the agent's -- Themis read "backed by Ferris
            # Eways (CST), a seven-agent team". Caught 23 Nov 2026.)
        ]:
            html = html.replace(a, b)
        # title bar
        html = re.sub(r"(?:[Tt]he )?Casey Samson Team(</title>)", f"{brand} &middot; {TAG}\\1", html)
        # attributes (alt, meta description): plain text only
        html = re.sub(r'((?:alt|content|aria-label|title)="[^"]*?)(?:[Tt]he )?Casey Samson Team',
                      lambda m: m.group(1) + brand, html)
        # "Produced by ..."
        html = html.replace("Produced by The Casey Samson Team", f"Produced by {brand} &middot; {TAG}")
        # the team name standing alone as a brand line -> agent + tag
        html = re.sub(r">\s*(?:[Tt]he )?Casey Samson Team\s*<",
                      f'>{brand}<span class="pl-tag">{TAG}</span><', html)
        # everything else in running text
        html = re.sub(r"(?:[Tt]he )?Casey Samson Team", brand, html)
        # CSS for the tag
        if 'class="pl-tag"' in html and 'id="pl-css"' not in html:
            html = html.replace("</head>", _CSS + "</head>", 1)
        # Casey, 19 Nov 2026: "Make PL name bigger in seller portal."
        if ('class="label">Seller Portal' in html and 'class="brandline"' in html
                and 'id="pl-big"' not in html):
            html = html.replace("</head>", '<style id="pl-big">.hero .brandline{font-size:26px;'
                                'letter-spacing:.12em;line-height:1.25;margin-bottom:6px}'
                                '.hero .brandline .pl-tag{font-size:12px;letter-spacing:.2em;'
                                'margin-top:.45em}</style></head>', 1)

    # contacts, only when the agent is someone else
    if pl["name"] != "Casey Samson":
        html = html.replace("Contact Casey ", f'Contact {pl["name"].split()[0]} ')
        html = re.sub(r"Casey Samson(?! Team)", pl["name"], html)
    for old, key in (("703-508-2535", "phone"), ("703.508.2535", "phone"),
                     ("Casey@caseysamson.com", "email"), ("casey@caseysamson.com", "email")):
        if pl.get(key):
            html = html.replace(old, pl[key])
    if pl.get("website") and pl["website"] != "caseysamson.com":
        html = re.sub(r"(?<![/\w.])caseysamson\.com(?![/\w])", pl["website"], html)

    for k, v in kept.items():
        html = html.replace(k, v)
    return html, int(html != before)


def leftovers(html):
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", html, flags=re.S)
    return [m for m in re.findall(r"[^>]{0,30}Casey Samson Team[^<]{0,20}", body)
            if "LLC" not in m]


def apply_dir(folder, pl):
    n, left = 0, {}
    for f in Path(folder).glob("*.html"):
        t = f.read_text(encoding="utf-8")
        t2, k = apply(t, pl, f.name)
        if k:
            f.write_text(t2, encoding="utf-8")
            n += 1
        if not any(f.name.startswith(s) for s in SKIP + CST_PAGES):
            lo = leftovers(t2)
            if lo:
                left[f.name] = lo
    return n, left


def copy_assets(out, pl):
    """The agent's logo (pl["logo"], a file path) into the folder, if given."""
    import shutil
    src = pl.get("logo")
    if src and Path(src).exists():
        shutil.copy(src, Path(out) / Path(src).name)
        return Path(src).name
    return None


def letterhead(pl):
    """Casey, 15 Nov 2026: the agent's letterhead ("From the desk of ...") is
    the signature line at the bottom of the seller portal and the Roadmap."""
    lines = [pl.get("team_name") or "", pl.get("title") or "REALTOR&reg;",
             pl.get("office") or "Samson Properties", pl.get("address") or ""]
    contact = " &middot; ".join(x for x in (
        f'Cell: {pl["phone"]}' if pl.get("phone") else "",
        f'Office: {pl["office_phone"]}' if pl.get("office_phone") else "") if x)
    web = " &middot; ".join(x for x in (
        f'<a href="mailto:{pl["email"]}">{pl["email"]}</a>' if pl.get("email") else "",
        f'<a href="https://{pl["website"]}">{pl["website"]}</a>' if pl.get("website") else "",
        pl.get("extra") or "") if x)
    acc = "".join(f"<div>{x}</div>" for x in pl.get("accolades") or [])
    acc = (f'<div style="margin-top:10px;font-size:13px;color:#4A4234;">{acc}</div>' if acc else "")
    tail = "".join(x for x in (
        f'<div style="margin-top:8px;font-style:italic;">{pl["closing"]}</div>' if pl.get("closing") else "",
        f'<div><a href="{pl["review_url"]}">Please leave a kind review</a></div>' if pl.get("review_url") else ""))
    logo = (f'<img src="{Path(pl["logo"]).name}" alt="{_brand(pl)}" style="max-height:60px;margin-bottom:8px;"><br>'
            if pl.get("logo") else "")
    return ('<div id="pl-letterhead" style="max-width:760px;margin:30px auto 24px;padding:18px 22px;'
            'border-top:2px solid #D3B978;text-align:center;font:14px/1.6 Lora,Georgia,serif;color:#221C14;">'
            f'{logo}<div style="font-style:italic;color:#71695A;">From the desk of</div>'
            f'<div style="font:600 20px \'Playfair Display\',Georgia,serif;">{pl["name"]}</div>'
            + "".join(f"<div>{x}</div>" for x in lines if x)
            + (f"<div>{contact}</div>" if contact else "")
            + (f"<div>{web}</div>" if web else "")
            + acc + tail
            + f'<div style="margin-top:8px;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:#8A6A2E;">{TAG}</div>'
            '</div>')


# Casey, 26 Dec 2026: "for PL other than John and Ferris remove Virginia's #1
# section. Just highlight PL agent. Ferris and [Johnny G] are in picture so its
# ok for theirs." The team section (photo, Home To, 2025 numbers) comes off
# every private-label Roadmap, and the agent's own letterhead takes its place.
# Agents who are in the team picture carry "in_team_photo": true in
# pl_agents.json and keep the section. check_portal LOCKs this.
_TEAM_SECTION = re.compile(
    r'<section[^>]*>\s*<div class="wrap team-section">(?:(?!</section>).)*</section>', re.S)
# Ends at the tag line: an agent's accolades nest a </div></div> of their own,
# which used to leave the second half of the letterhead behind on a rerun.
_LETTERHEAD = re.compile(r'<div id="pl-letterhead".*?' + TAG + r'</div></div>', re.S)
TEAM_CLAIMS = (
    ("the Virginia's #1 team section", re.compile(r"Virginia(?:'|\u2019|&rsquo;|&#8217;|&#39;)s\s+#1")),
    ("the CST team photo", re.compile(r"CST_Team\.jpg", re.I)),
    ("the CST team rankings", re.compile(r"4 of the Top 7 Listing Agents")),
)


def keeps_team_section(pl):
    """CST homes, and the agents who are in the team picture."""
    return not pl or bool(isinstance(pl, dict) and pl.get("in_team_photo"))


def agent_section(pl, photo=None):
    """The agent alone, where the team section stood."""
    img = (f'<img src="{photo}" alt="{pl["name"]}" style="display:block;width:170px;max-width:46%;'
           'margin:0 auto 14px;border-radius:10px;border:1px solid #E4DCC8;">' if photo else "")
    css = ('<style>#pl-agent{padding:38px 0 32px;break-inside:avoid}'
           '#pl-agent #pl-letterhead{border-top:0!important;margin:0 auto!important;padding:0 12px!important}'
           '#pl-agent #pl-letterhead a{color:#7A5C22}</style>')
    return ('<section id="pl-agent">' + css + '<div class="wrap">' + img + letterhead(pl)
            + "</div></section>")


def highlight_agent(html, pl, photo=None):
    """Swap the team section for the agent's; the letterhead moves up into it
    rather than showing twice. Pages without the section are left alone."""
    if keeps_team_section(pl) or not _TEAM_SECTION.search(html):
        return html
    html = _LETTERHEAD.sub("", html)
    return _TEAM_SECTION.sub(lambda m: agent_section(pl, photo), html, count=1)


def team_claims(text):
    """What is left of the team section in a page, email or PDF's text."""
    return [what for what, rx in TEAM_CLAIMS if rx.search(text)]


def add_letterhead(folder, pl, photo=None):
    n = 0
    if photo and not (Path(folder) / photo).exists():
        photo = None
    if not keeps_team_section(pl):
        for f in Path(folder).glob("*.html"):
            t = f.read_text(encoding="utf-8")
            t2 = highlight_agent(t, pl, photo)
            if t2 != t:
                f.write_text(t2, encoding="utf-8")
        (Path(folder) / "CST_Team.jpg").unlink(missing_ok=True)
    for f in Path(folder).glob("*.html"):
        if not (f.name == "index.html" or f.name.endswith("_Roadmap.html")):
            continue
        t = f.read_text(encoding="utf-8")
        if 'id="pl-agent"' in t:        # already in the agent's own section
            n += 1
            continue
        t = _LETTERHEAD.sub("", t)
        i = t.rfind("</body>")
        if i > 0:
            f.write_text(t[:i] + letterhead(pl) + "\n" + t[i:], encoding="utf-8")
            n += 1
    return n


# Casey, 1 Dec 2026: "put private label everywhere". The Market Snapshot links
# went to the CST-branded MSS site. On a private-label home the property's
# market page is copied into the seller site (from the weekly MSS cache), the
# agent's branding goes on it with everything else, and every link to the MSS
# site points at that copy instead.
_MSS_LINK = re.compile(r"https://cstmarketupdate\.netlify\.app/(?![^\"'\s<)]*\.js)[^\"'\s<)]*")


def mss_copy(folder, p):
    """Copy the market's cached MSS page into the folder; returns its file name."""
    import shutil
    slug = (p.get("market") or {}).get("slug")
    if not slug:
        return None
    here = Path(__file__).resolve().parent
    name = slug[3:] if slug.startswith("TH_") else slug
    for src in (here / "mss_pages" / f"{slug}.html", here / "mss_pages_townhome" / f"{name}.html",
                here / "mss_pages" / f"{name}.html"):
        if src.exists():
            dst = Path(folder) / f"{slug}.html"
            shutil.copy(src, dst)
            h = roadmap_cta(dst.read_text(encoding="utf-8"), p)
            # The Two Windows link (market_windows.py) points at a page on the
            # MSS site, not in this seller site, so the copy leaves it out.
            h = re.sub(r'<!-- cst-windows -->.*?<!-- /cst-windows -->', '', h, flags=re.S)
            # Casey, 17 Dec 2026 (1926 Hull, "terrible"): the Dec 9 package
            # moved the page's CSS, Leaflet and map script into /shared/ on the
            # MSS site. A seller site has no /shared/, so the copy came out
            # unstyled. Point those root-relative files at the MSS site.
            h = re.sub(r'((?:href|src)=")/(shared/[^"]+")', r'\1https://cstmarketupdate.netlify.app/\2', h)
            dst.write_text(h, encoding="utf-8")
            return dst.name
    return None


SAMPLE_ROADMAP = "https://samplesellerportal.netlify.app"


RM_BLOCK = (
    '<style>.cstf-rm{position:relative;overflow:hidden;text-align:center;margin:16px 0 4px;padding:22px 26px 26px;'
    'border:1px solid rgba(165,129,59,.55);border-radius:4px;background:#FCF8F0}'
    '.cstf-rm-top{display:flex;align-items:center;justify-content:center;gap:14px;margin:0 auto 10px;max-width:760px}'
    '.cstf-rm-top i{flex:1 1 auto;height:1px;background:rgba(165,129,59,.65);max-width:300px}'
    'svg.cstf-rm-roof{flex:none;width:58px;height:24px;display:block}'
    ".cstf-rm-k{font-family:'Playfair Display',Georgia,serif;font-size:clamp(16px,2vw,22px);font-weight:700;color:#1A1713;margin:0 0 6px}"
    ".cstf-rm-lede{font-family:'Lora',Georgia,serif;font-size:clamp(14px,1.5vw,16.5px);line-height:1.6;max-width:680px;margin:0 auto 6px;color:#5C5244}"
    ".cstf-rm a.cstf-one{display:inline-block;margin:16px 6px 0;padding:14px 42px;border-radius:9px;text-decoration:none;"
    "font-family:'Playfair Display',Georgia,serif;font-weight:700;color:#FFFDF7;font-size:clamp(16px,2.1vw,22px);"
    'background:linear-gradient(180deg,#C9A24A 0%,#A5813B 52%,#8A6A2E 100%);box-shadow:0 3px 10px rgba(124,94,38,.34)}'
    '</style>'
    '<div class="cstf-rm"><div class="cstf-rm-top"><i></i><svg class="cstf-rm-roof" viewBox="0 0 64 26" aria-hidden="true">'
    '<path d="M4 24 L32 3 L60 24" fill="none" stroke="#A5813B" stroke-width="2.2" stroke-linejoin="round"/>'
    '<rect x="27.4" y="15.4" width="3.6" height="3.6" fill="#A5813B"/><rect x="33" y="15.4" width="3.6" height="3.6" fill="#A5813B"/>'
    '<rect x="27.4" y="20.4" width="3.6" height="3.6" fill="#A5813B"/><rect x="33" y="20.4" width="3.6" height="3.6" fill="#A5813B"/>'
    '</svg><i></i></div><p class="cstf-rm-k">Markets Change. Winning Strategies Don&rsquo;t.</p>'
    '<p class="cstf-rm-lede">Our Seller Roadmaps have helped hundreds of sellers successfully navigate changing markets '
    'and maximize the return on their homes.</p>'
    '<a class="cstf-one" href="https://samplesellerportal.netlify.app" target="_blank" rel="noopener">'
    'Explore the Gold Standard Seller Roadmap <span aria-hidden="true">&rarr;</span></a></div>')


def roadmap_cta(html, p):
    """Casey, 9 Dec 2026: the Seller Roadmap block at the foot of the market
    page reads "If you are thinking of selling, our Seller Roadmaps have
    helped hundreds of sellers...", links to see the Sample, and adds
    "Request a Roadmap for My Home" -- every request goes to Pricing@caseysamson.com,
    private label included (Casey, 9 Dec)."""
    import urllib.parse
    # Casey, 9 Dec 2026: "All request for Roadmap go to Pricing@caseysamson.com".
    to = "Pricing@caseysamson.com"
    # Casey, 17 Dec 2026 (143 Ramoth Church): the Dec 9 MSS pages dropped the
    # Seller Roadmap block, so the seller site's market page had no link to a
    # Seller Roadmap. Put the block back where the package used to carry it.
    if "cstf-rm" not in html and '<!--CSTF--><div class="cstf">' in html:
        html = html.replace('<!--CSTF--><div class="cstf">', '<!--CSTF--><div class="cstf">' + RM_BLOCK, 1)
    subj = urllib.parse.quote("Request a Roadmap for My Home")
    body = urllib.parse.quote("Please prepare a Seller Roadmap for my home.\n\nAddress:\nName:\nPhone:\n")
    html = html.replace(
        "<p class=\"cstf-rm-lede\">Our Seller Roadmaps have helped",
        "<p class=\"cstf-rm-lede\">If you are thinking of selling, our Seller Roadmaps have helped", 1)
    html = re.sub(r'(<a class="cstf-one" href=")[^"]*(" target="_blank" rel="noopener">)Explore the Gold Standard Seller Roadmap',
                  r'\g<1>' + SAMPLE_ROADMAP + r'\g<2>See a Sample Seller Roadmap', html, count=1)
    if "cstf-req" not in html:
        btn = (f'<a class="cstf-one cstf-req" href="mailto:{to}?subject={subj}&amp;body={body}">'
               'Request a Roadmap for My Home <span aria-hidden="true">&rarr;</span></a>'
               '<style>.cstf-req{background:#FFFDF7!important;color:#8A6A2E!important;'
               'border:2px solid #A5813B;box-shadow:none!important;margin-left:0}'
               '@media(max-width:700px){.cstf-req{margin-left:0}}</style>')
        html = re.sub(r'(<a class="cstf-one" href="[^"]*"[^>]*>See a Sample Seller Roadmap.*?</a>)',
                      lambda m: m.group(1) + btn, html, count=1, flags=re.S)
    return html


def flier_copy(folder, p):
    """Casey, 1 Dec 2026 (the haymarket_luxury_flier link): the market's
    one-page flier, from mss_fliers/ (copied out of the weekly MSS package),
    goes into the seller site too, branded with everything else."""
    import shutil
    slug = (p.get("market") or {}).get("slug") or ""
    name = slug.replace("_Market_Snapshot", "_Flier")
    here = Path(__file__).resolve().parent / "mss_fliers"
    src = here / f"{name}.html"
    if not slug or not src.exists():
        return None
    html = src.read_text(encoding="utf-8")
    # QR codes: the market update, seller roadmap and buyer roadmap codes
    # point at this home's own sites instead of CST's.
    root = (p.get("portal_url") or "").rstrip("/")
    buyer = ((p.get("buyer_portal") or {}).get("url") or "").rstrip("/")
    # Casey, 17 Dec 2026: the market update lives on cstmarketupdate, not on
    # the home's site, unless the property keeps a local copy ("mss_local").
    _mu = (f"{root}/{slug}.html" if root else None) if p.get("mss_local") else \
        f"https://cstmarketupdate.netlify.app/{slug.lower()}"
    targets = {"market update": _mu,
               "seller roadmap": f"{root}/" if root else None,
               "buyer roadmap": f"{buyer}/" if buyer else None}
    try:
        import segno
        def _qr(m):
            label = m.group(2)
            url = next((u for k, u in targets.items() if k in label.lower() and u), None)
            if not url:
                return m.group(0)
            w = re.search(r'width="(\d+)"', m.group(1)).group(1)
            q = segno.make(url, error="m")
            n = q.symbol_size(border=0)[0]
            rects = "".join(f'<rect x="{x}" y="{y}" width="1" height="1"/>'
                            for y, row in enumerate(q.matrix) for x, v in enumerate(row) if v)
            return (f'<svg viewBox="0 0 {n} {n}" width="{w}" height="{w}" role="img" '
                    f'aria-label="QR code linking to {url}" shape-rendering="crispEdges">'
                    f'<rect width="{n}" height="{n}" fill="#fff"/><g fill="#1F2A44">{rects}</g></svg>')
        html = re.sub(r'(<svg[^>]*aria-label="QR code linking to ([^"]*)"[^>]*>).*?</svg>', _qr, html, flags=re.S)
    except ImportError:
        pass
    (Path(folder) / src.name).write_text(html, encoding="utf-8")
    if (here / "flier-fonts.css").exists():
        shutil.copy(here / "flier-fonts.css", Path(folder) / "flier-fonts.css")
    return src.name


def flier_pdf(folder, flier):
    """Print the branded flier to a one-page PDF next to it."""
    from playwright.sync_api import sync_playwright
    src = Path(folder) / flier
    dst = src.with_suffix(".pdf")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        pg.goto(src.resolve().as_uri(), wait_until="load")
        pg.wait_for_timeout(1500)
        pg.pdf(path=str(dst), format="Letter", print_background=True)
        b.close()
    return dst.name


def mss_relink(folder, local, root=None, files=None, flier=None):
    """Point every MSS-site link at the local copy (absolute in emails);
    flier links go to the local flier when there is one."""
    n = 0
    def _target(base):
        def f(m):
            to = flier if (flier and m.group(0).lower().rstrip("/").split("?")[0].removesuffix(".html").endswith("_flier")) else local
            if not to:      # no local market page: MSS links stay on the MSS site
                return m.group(0)
            return f"{base}{to}"
        return f
    for f in (files or Path(folder).glob("*.html")):
        f = Path(f)
        t = f.read_text(encoding="utf-8")
        absolute = root and ("Email" in f.name or f.name.startswith("00_"))
        t2 = _MSS_LINK.sub(_target(f"{root.rstrip('/')}/" if absolute else ""), t)
        if t2 != t:
            f.write_text(t2, encoding="utf-8")
            n += 1
    if root:
        import email, email.policy
        for f in Path(folder).glob("*.eml"):
            msg = email.message_from_bytes(f.read_bytes(), policy=email.policy.default)
            changed = False
            for part in msg.walk():
                if part.get_content_type() == "text/html":
                    h = part.get_content()
                    h2 = _MSS_LINK.sub(_target(f"{root.rstrip('/')}/"), h)
                    if h2 != h:
                        part.set_content(h2, subtype="html", cte="quoted-printable")
                        changed = True
            if changed:
                f.write_bytes(msg.as_bytes())
                n += 1
    return n
