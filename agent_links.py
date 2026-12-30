"""Another agent's Roadmap never sends the client to CST.

Casey, 28 Dec 2026: "Roadmaps from Casey Samson can have all links but no one
else. I do not want to discourage them from using our roadmap by sending their
clients to sites that link to A listers", "or CST".

So on a private label home (the generic sample recovery is one) every link to,
and every written address of, a CST site, the A-listers site or another
home's site comes out of the Roadmap, its other pages and its PDFs, and the
Press Release tab opens the home's own copy (press_release.py). Casey's own
homes are left alone. The figures, the plain CST names, the agent's own
website, phone and email, the home's own Buyer Portal and neutral links stay.
Emails are not pages of the Roadmap and are not touched.

    build_portal.py calls apply(p, out) last; check_portal's LOCK uses refs().
"""
import html
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Any netlify.app site is one of ours; only the home's own two may stay.
CST = re.compile(r"^(?:www\.)?(?:[\w-]*cst(?:snapshot|marketupdate|townhomes)?[\w-]*\.[\w.]+|(?:[\w-]+\.)?a-?listers[\w-]*\.[\w.]+"
                 r"|caseysamson[\w-]*\.\w+|viennasnapshot\.com|weekly-update\.my\.canva\.site|[\w-]+\.netlify\.app)$", re.I)
SAMPLES = {"samplesellerportal", "samplebuyerportal", "buymacarthur", "502macarthur"}    # Casey's, whoever points to them
REEL = "instagram.com/reels/DKVNw1OSQJ5"                                                  # CST's own reel
# An address written out in words; an email address is not one.
WRITTEN = re.compile(r"(?<![\w@.])(?:cst\s?(?:snapshot|marketupdate|market update|townhomes)|workwithcst|a-?listers"
                     r"|caseysamson|viennasnapshot)\.(?:com|net|netlify\.app)\b|\ba-listers\b", re.I)
A = re.compile(r'<a\b([^>]*?)\bhref="([^"]*)"([^>]*)>(.*?)</a>', re.S | re.I)
QR = re.compile(r'<svg\b[^>]*aria-label="QR code linking to ([^"]+)"[^>]*>.*?</svg>(\s*<div\b[^>]*>[^<]*</div>)?', re.S)


def wanted(p):
    """True on a home whose agent is anyone but Casey."""
    import private_label
    pl = private_label.resolve(dict(p)).get("private_label")
    return bool(pl) and pl.get("name") != "Casey Samson"


def _own(p):
    import build_portal
    hosts = {build_portal.seller_host(p), build_portal.buyer_host(p), (p.get("buyer_portal") or {}).get("url")}
    names = {re.sub(r"^https?://|/.*$", "", h).lower() for h in hosts if h}
    return {n for n in names if n.split(".")[0] not in SAMPLES}


def blocked(url, own):
    """Does this address lead to CST, the A-listers or another home?"""
    m = re.match(r"(?:https?:)?//([^/?#:]+)", html.unescape(url).strip(), re.I)
    if not m:
        return False
    host = m.group(1).lower()
    return REEL.lower() in url.lower() or (bool(CST.match(host)) and host not in own)


def _text(h):
    h = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", " ", h, flags=re.S | re.I)
    attrs = re.findall(r'\b(?:alt|title|aria-label|content|placeholder)="([^"]*)"', h)
    # with and without a space at each tag: neither joined words nor a split one may hide an address
    return html.unescape(" ".join([re.sub(r"<[^>]+>", "", h), re.sub(r"<[^>]+>", " ", h)] + attrs))


def refs(h, own):
    """What still sends a reader to one of those sites."""
    out = [u for u in re.findall(r'<(?:a|area|form|iframe)\b[^>]*?\b(?:href|action|src)="([^"]*)"', h, re.I) if blocked(u, own)]
    out += [u for u in re.findall(r"""(?:location(?:\.href)?\s*=|window\.open\()\s*['"]([^'"]+)""", h) if blocked(u, own)]
    out += [m[1] for m in QR.finditer(h) if blocked(m[1], own)]
    return out + [m.group(0) for m in WRITTEN.finditer(re.sub(r"\S+@\S+", "", _text(h)))]


def clean(h, own):
    """The page without them. A button or line that only leads there goes;
    anywhere else the words stay and the link comes off."""
    import press_release
    h = press_release.point_tab(h)

    def drop(pat, repl=""):
        nonlocal h
        h = re.sub(pat, lambda m: m.expand(repl) if blocked(m["u"], own) else m.group(0), h, flags=re.S)
    link = r'<a\b[^>]*href="(?P<u>[^"]*)"[^>]*>'
    drop(rf'<p class="(?:rmm-mss|rest-of-market|es-more|center sst-rmlink)">\s*{link}[^<]*</a>\s*</p>\s*')
    drop(rf'<div><div class="n">Online</div><div class="t">{link}caseysamson\.com</a></div></div>\s*')
    drop(rf', or {link}see a completed Buyer Portal</a>')
    drop(rf' Tap to {link}see a completed Buyer Portal</a>\.')
    drop(rf' &middot; {link}workwithCST\.com</a>')
    drop(r'<a\b[^>]*class="(?:cstf-one|link-card[^"]*|tile|res-item[^"]*)"[^>]*href="(?P<u>[^"]*)"[^>]*>.*?</a>\s*')
    drop(rf'\s*&mdash;\s*{link}watch it here</a>')
    h = QR.sub(lambda m: "" if blocked(m[1], own) else m.group(0), h)
    h = re.sub(r"(Market Stats) from CSTSnapshot\.com", r"\1", h)
    h = re.sub(r'<p class="msnap-by">Powered by CSTsnapshot\.com</p>', "", h)

    def unlink(m):
        if not blocked(m[2], own):
            return m.group(0)
        keep = "".join(re.findall(r'\s(?:class|style)="[^"]*"', m[1] + " " + m[3]))
        tag = "div" if re.search(r"<(?:div|p|h\d|ul)\b", m[4]) else "span"
        words = m[4].replace('<span class="arrow">&rarr;</span>', "")
        return f"<{tag}{keep}>{words}</{tag}>"
    return A.sub(unlink, h)


def clean_pdf(path, own):
    """Take the links to those sites off a printed page. True if any came off."""
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(path))
    hit = False
    for pg in w.pages:
        an = pg.get("/Annots")
        an = an.get_object() if an is not None else []
        keep = [a for a in an if not blocked(str(((a.get_object().get("/A") or {}).get_object()
                if a.get_object().get("/A") else {}).get("/URI", "")), own)]
        if len(keep) != len(an):
            from pypdf.generic import ArrayObject, NameObject
            pg[NameObject("/Annots")] = ArrayObject(keep)
            hit = True
    if hit:
        w.write(path)
    return hit


def is_email(f):
    return "email" in f.name.lower()


def apply(p, out):
    """Every page and PDF in the Roadmap's folder; returns the names changed.
    Runs after the summaries, whose own PDF is printed from a clean page."""
    if not wanted(p):
        return []
    import press_release
    out, own, done = Path(out), _own(p), []
    for f in sorted(out.glob("*.html")):
        if is_email(f):
            continue
        h = f.read_text(encoding="utf-8")
        n = clean(h, own)
        if n != h:
            f.write_text(n, encoding="utf-8")
            done.append(f.name)
            if f.name.lower().endswith("_flier.html") and f.with_suffix(".pdf").exists():
                import private_label
                private_label.flier_pdf(out, f.name)         # its QR code is drawn, not a link
    done += [f.name for f in sorted(out.glob("*.pdf")) if clean_pdf(f, own)]
    if (out / "index.html").exists() and 'class="es-press"' in (out / "index.html").read_text(encoding="utf-8"):
        press_release.write(p, out)
    return done


def buyer_wanted(p):
    """Another agent's Buyer Portal opens under the Roadmap's folders, so it keeps the same rule (first 9211 Zachary
    Ct, 30 Dec 2026). Portals of homes without the folders are as they were: Casey has not said."""
    import top_tabs
    return wanted(p) and top_tabs.on(p)


def apply_buyer(p, out):
    """The Buyer Portal's folder: no caseysamson.com menu, no link to another home's portal."""
    if not buyer_wanted(p):
        return []
    out, own, done = Path(out), _own(p), []
    for f in sorted(out.glob("*.html")):
        h = f.read_text(encoding="utf-8")
        n = re.sub(r'<nav class="sh-nav">.*?</nav>', "", h, flags=re.S)
        n = re.sub(r'\s*<a\b[^>]*>See a completed Buyer Portal.*?</a>', "", n, flags=re.S)
        n = clean(n, own)
        if n != h:
            f.write_text(n, encoding="utf-8")
            done.append(f.name)
    return done + [f.name for f in sorted(out.glob("*.pdf")) if clean_pdf(f, own)]


def left(p, out):
    """{file: what is left} for check_portal."""
    out, own, bad = Path(out), _own(p), {}
    from pypdf import PdfReader
    for f in sorted(out.glob("*.html")):
        r = [] if is_email(f) else refs(f.read_text(encoding="utf-8"), own)
        if r:
            bad[f.name] = r[:3]
    for f in sorted(out.glob("*.pdf")):
        r = []
        for pg in PdfReader(f).pages:
            r += [m.group(0) for m in WRITTEN.finditer(re.sub(r"\S+@\S+", "", pg.extract_text() or ""))]
            for a in pg.get("/Annots") or []:
                a = a.get_object().get("/A")
                u = str(a.get_object().get("/URI", "")) if a else ""
                r += [u] if blocked(u, own) else []
        if r:
            bad[f.name] = r[:3]
    return bad


if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        pp = json.loads(Path(a).read_text(encoding="utf-8"))
        o = HERE / "output" / pp["prefix"]
        print(pp["prefix"], apply(pp, o), left(pp, o))
