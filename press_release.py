#!/usr/bin/env python3
"""The Roadmap's own copy of Casey's press release, with no website in it.

Casey, 28 Dec 2026: "press releases from Roadmaps can not reference any sites
including CST sites because they link to other agents Roadmaps are propriety
to agents", then "Roadmaps from Casey Samson can have all links but no one
else". So on another agent's Roadmap the Press Release tab opens
press_release.html on that Roadmap's own site: the public release with every link and every written web
address taken out, and the home's own agent as the contact. Text and figures
are otherwise word for word. The public release belongs to Casey's Snapshot
conversation; nothing here changes it.

The copy does not follow the public release by itself. When that changes:

    python3 press_release.py --refresh             # save the public release again, cleaned and checked
    python3 press_release.py --publish             # put it on every other agent's live Roadmap
    python3 press_release.py --publish properties/X.json ...   # only these

A build writes the page by itself (agent_links.apply), and check_portal's
LOCK fails if a website gets in. Casey's own Roadmaps open the public release.
"""
import hashlib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIVE = "https://cstmarketupdate.netlify.app/northern-virginia-spring-market"
SOURCE = HERE / "templates" / "Press_Release.html"      # the cleaned release, contact left open
PAGE = "press_release.html"
CC = "casey@caseysamson.com"
# Only the page's lettering is loaded from outside; no reader sees or follows it.
FONTS = re.compile(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">')
MAILBOX = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SITE = re.compile(r"https?:|//[\w-]+\.|\bwww\.|\b[\w-]+\.(?:com|net|org|app|io|co|us|info|biz|realtor|homes|gov|edu)\b"
                  r"|cst\s*(?:snapshot|market\s*update)", re.I)


def site_refs(page):
    """Every website named or linked anywhere in the page, code included."""
    h = MAILBOX.sub("", urllib.parse.unquote(html.unescape(FONTS.sub("", page))))
    out = [h[max(0, m.start() - 25):m.end() + 25].replace("\n", " ") for m in SITE.finditer(h)]
    out += [t for t in re.findall(r"<(?:a|area|form|iframe|img|script|link)\b[^>]*\b(?:href|src|action)=[^>]*>", h)
            if not re.search(r'(?:href|src|action)="mailto:', t)]
    return out


def clean(h):
    """The public release without its websites; {{BY}}, {{WEB}} and {{MAIL}}
    stand where the contact goes. Stops if any website is left."""
    h = re.sub(r"<!--(CSTRM|CSTTABS)-->.*?<!--/\1-->\n?", "", h, flags=re.S)       # that site's own tabs
    h = re.sub(r"<script>if\(.*?</script>\n?", "", h, count=1, flags=re.S)           # its jump to another page
    h = re.sub(r'<meta property="og:(?:image|url)"[^>]*>\n?', "", h)
    h = re.sub(r"/\*.*?\*/\n?", "", h, flags=re.S)
    h = re.sub(r"(<b[^>]*>|<p [^>]*>)THE CASEY SAMSON TEAM(</b>|</p>)", r"\1{{BY}}\2", h)
    n = 0

    def contact(m):
        nonlocal n
        n += 1
        return "{{WEB}}" if n == 1 else "{{MAIL}}"
    h = re.sub(r"Casey Samson \| [\d-]+ \| <a href=\"mailto:casey@caseysamson\.com.*?</a>", contact, h, flags=re.S)
    h = re.sub(r"<p[^>]*><a[^>]*>CSTSnapshot\.com</a></p>\n?", "", h)                 # the closing address
    h = re.sub(r"By <a[^>]*>(?:<span[^>]*>)?CSTSnapshot\.com(?:</span>)?</a> · ", "", h)
    h = h.replace("CSTSnapshot.com focuses on Two Windows", "Focus on Two Windows")
    h = re.sub(r'<a [^>]*href="https?:[^>]*>(.*?)</a>', r"\1", h, flags=re.S)
    if n != 2 or h.count("{{BY}}") != 2:
        raise SystemExit("The public release's contact lines changed. Update press_release.clean before using it.")
    left = site_refs(h)
    if left:
        raise SystemExit("A website is still in the release. Update press_release.clean:\n  " + "\n  ".join(left))
    return h


def page(p):
    """The release for one home, its own agent as the contact."""
    import exec_summary
    import private_label
    a = exec_summary.contact_agent(p)
    pl = private_label.resolve(dict(p)).get("private_label") or {}
    name, phone, email = a.get("display") or "Casey Samson", a.get("phone"), a.get("email")
    own = name == "Casey Samson"
    by = "The Casey Samson Team" if own else pl.get("team_name") or pl.get("team") or pl.get("office") or "Samson Properties"
    q = "?" + ("" if (email or "").lower() == CC else f"cc={CC}&amp;") + "subject=Email%20from%20Roadmap"

    def line(style):
        tint = f' style="{style}"' if style else ""
        text = f"<span{tint}>{html.escape(email or '')}</span>" if style else html.escape(email or "")
        return " | ".join(x for x in (html.escape(name), phone and html.escape(phone),
                                      email and f'<a href="mailto:{html.escape(email)}{q}"{tint}>{text}</a>') if x)
    return (SOURCE.read_text(encoding="utf-8").replace("{{BY}}", html.escape(html.unescape(by)).upper())
            .replace("{{WEB}}", line("")).replace("{{MAIL}}", line("color:#E3C878;")))


def write(p, out):
    (Path(out) / PAGE).write_text(page(p), encoding="utf-8")


def point_tab(h):
    """A Roadmap page with its Press Release tab on the home's own copy."""
    return re.sub(r'(<a class="es-press" href=")[^"]*', r"\g<1>" + PAGE, h)


def publish(p):
    """Put the page on the home's live site, every other file left as it is.
    None when the site has no copy of its own to replace."""
    import build_portal
    import netlify_deploy as N
    site = (build_portal.seller_host(p) or "").replace("https://", "")
    code, files = N._req("GET", f"/sites/{site}/files")
    dig = {f["path"]: f["sha"] for f in files} if code == 200 else {}
    if f"/{PAGE}" not in dig:
        return None
    new = page(p)
    if site_refs(new):
        raise SystemExit(f"{site}: a website is in the release. Nothing published there.")
    dig[f"/{PAGE}"] = hashlib.sha1(new.encode()).hexdigest()
    code, d = N._req("POST", f"/sites/{site}/deploys", {"files": dig})
    if code not in (200, 201):
        raise SystemExit(f"{site}: Netlify said {code} {d}")
    if d.get("required"):
        code, x = N._req("PUT", f"/deploys/{d['id']}/files/{PAGE}", new.encode(), "application/octet-stream")
        if code != 200:
            raise SystemExit(f"{site}: Netlify said {code} {x}")
    return site


def main(argv):
    if "--refresh" in argv:
        raw = urllib.request.urlopen(LIVE, timeout=60).read().decode("utf-8")
        SOURCE.write_text(clean(raw), encoding="utf-8")
        print(f"Saved {SOURCE.relative_to(HERE)}")
    if "--publish" in argv:
        import agent_links
        some = [a for a in argv if a.endswith(".json")]
        for f in some or sorted((HERE / "properties").glob("*.json")):
            p = json.loads(Path(f).read_text(encoding="utf-8"))
            if p.get("prefix") and p.get("address") and agent_links.wanted(p):
                site = publish(p)
                if site or some:
                    print(f"{p['prefix']}: " + (f"live on {site}.netlify.app" if site else "no copy of its own there"))


if __name__ == "__main__":
    main(sys.argv[1:])
