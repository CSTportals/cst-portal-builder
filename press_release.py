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

Casey, 29 Dec 2026: "When I update Press release every other week can you
replace all roadmaps produced from today forward". A build stamps the Roadmap
with its date (stamp); --sync, run by a daily scheduled check, finds a changed
public release and puts it on every live Roadmap stamped SINCE or later, or on
a site first made since then. Roadmaps from before keep the release they have.

    python3 press_release.py --sync                # check, and publish what is out of date
    python3 press_release.py --sync --dry-run      # only say what would happen
    python3 press_release.py --moved ADDRESS       # Casey put the new release at a new address; then --sync
    python3 press_release.py --refresh             # save the public release again, cleaned and checked
    python3 press_release.py --publish properties/X.json ...   # these homes, whatever their date

Casey's own Roadmaps show the public page itself, so a new release at the same
address needs nothing there; after --moved, --sync points their tab to it.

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
STATE = HERE / "templates" / "press_release.json"         # the public address, and that site's known pages
LIVE = json.loads(STATE.read_text(encoding="utf-8"))["address"]
SOURCE = HERE / "templates" / "Press_Release.html"      # the cleaned release, contact left open
PAGE = "press_release.html"
CC = "casey@caseysamson.com"
SINCE = "2026-12-29"
# 1 Jan 2027: the public page now opens on this release, which names Casey's team and results. Other agents' copies stay
# on the one saved here ("Home Sellers Need a New Strategy for 2027") until the public page opens on a later release.
HELD = "The Sky Is Not Falling"
STAMPED = re.compile(r'<meta name="roadmap-built" content="(\d{4}-\d\d-\d\d)">')
CONTACT = re.compile(r"<!--press-contact (\{.*?\})-->\n?")
# Published on 29 Dec 2026 by a builder without the stamp; Casey counts it.
ALSO = {"200tapawingo"}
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


def contact(p):
    """The home's own agent, as the release shows them."""
    import exec_summary
    import private_label
    a = exec_summary.contact_agent(p)
    pl = private_label.resolve(dict(p)).get("private_label") or {}
    name = a.get("display") or "Casey Samson"
    by = ("The Casey Samson Team" if name == "Casey Samson" else
          pl.get("team_name") or pl.get("team") or pl.get("office") or "Samson Properties")
    return {"name": name, "phone": a.get("phone") or "", "email": a.get("email") or "", "by": html.unescape(by)}


def fill(c):
    """The saved release with this contact. The contact stays in the page as a
    comment, so --sync can fill the next release without the property file."""
    name, phone, email = c["name"], c["phone"], c["email"]
    q = "?" + ("" if email.lower() == CC else f"cc={CC}&amp;") + "subject=Email%20from%20Roadmap"

    def line(style):
        tint = f' style="{style}"' if style else ""
        text = f"<span{tint}>{html.escape(email)}</span>" if style else html.escape(email)
        return " | ".join(x for x in (html.escape(name), phone and html.escape(phone),
                                      email and f'<a href="mailto:{html.escape(email)}{q}"{tint}>{text}</a>') if x)
    note = "<!--press-contact " + json.dumps(c).replace("-->", "") + "-->\n"
    return (SOURCE.read_text(encoding="utf-8").replace("{{BY}}", html.escape(c["by"]).upper())
            .replace("{{WEB}}", line("")).replace("{{MAIL}}", line("color:#E3C878;"))
            .replace("</head>", note + "</head>", 1))


def page(p):
    """The release for one home, its own agent as the contact."""
    return fill(contact(p))


def stamp(out, day=None):
    """The build date in the Roadmap's own pages; build_portal calls it last."""
    import datetime
    day = day or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    n = 0
    for f in sorted(Path(out).glob("*.html")):
        h = f.read_text(encoding="utf-8")
        if 'class="es-press"' not in h:
            continue
        h = STAMPED.sub("", h).replace("</head>", f'<meta name="roadmap-built" content="{day}"></head>', 1)
        f.write_text(h, encoding="utf-8")
        n += 1
    return n


def write(p, out):
    (Path(out) / PAGE).write_text(page(p), encoding="utf-8")


def point_tab(h):
    """A Roadmap page with its Press Release tab on the home's own copy."""
    return re.sub(r'(<a class="es-press" href=")[^"]*(?=" data-hash="#press-release")', r"\g<1>" + PAGE, h)   # not the other folders


def _files(site):
    import netlify_deploy as N
    code, files = N._req("GET", f"/sites/{site}/files")
    if code != 200:
        raise SystemExit(f"{site}: Netlify said {code} {files}")
    return {f["path"]: f["sha"] for f in files}


def _read(site_id, path):
    """One live file, straight from Netlify."""
    import os
    r = urllib.request.Request(f"https://api.netlify.com/api/v1/sites/{site_id}/files{urllib.parse.quote(path)}",
                               headers={"Content-Type": "application/vnd.bitballoon.v1.raw"})
    if os.environ.get("NETLIFY_AUTH_TOKEN"):
        r.add_header("Authorization", f"Bearer {os.environ['NETLIFY_AUTH_TOKEN']}")
    return urllib.request.urlopen(r, timeout=60).read().decode("utf-8")


def _put(site, new, was=None):
    """Publish these pages ({path: text}); every other file stays as it is.
    `was` is the listing they were made from: if the site changed since, stop."""
    import time
    import netlify_deploy as N
    dig = _files(site)
    if was is not None and dig != was:
        raise SystemExit(f"{site}: it was republished a moment ago. Run --sync again.")
    new = {f: t.encode() if isinstance(t, str) else t for f, t in new.items()}
    body = {hashlib.sha1(t).hexdigest(): (f, t) for f, t in new.items()}
    dig.update({f: hashlib.sha1(t).hexdigest() for f, t in new.items()})
    code, d = N._req("POST", f"/sites/{site}/deploys", {"files": dig})
    if code not in (200, 201):
        raise SystemExit(f"{site}: Netlify said {code} {d}")
    for sha in d.get("required") or []:
        f, t = body[sha]
        code, x = N._req("PUT", f"/deploys/{d['id']}/files{urllib.parse.quote(f)}", t, "application/octet-stream")
        if code != 200:
            raise SystemExit(f"{site}: Netlify said {code} {x}")
    for _ in range(60):
        if d.get("state") in ("ready", "error"):
            break
        time.sleep(1)
        _, d = N._req("GET", f"/deploys/{d['id']}")
    if d.get("state") != "ready":
        raise SystemExit(f"{site}: the deploy ended as {d.get('state')} {d.get('error_message')}")


def _checked(site, c):
    """The new copy for this contact; stops on what check_portal would stop on."""
    new = fill(c)
    if site_refs(new):
        raise SystemExit(f"{site}: a website is in the release. Nothing published there.")
    if "{{" in new or html.escape(c["name"]) not in new:
        raise SystemExit(f"{site}: the release does not name the home's own agent. Nothing published there.")
    return new


def publish(p):
    """Put the page on the home's live site, every other file left as it is.
    None when the site has no copy of its own to replace."""
    import build_portal
    site = (build_portal.seller_host(p) or "").replace("https://", "")
    was = _files(site)
    if f"/{PAGE}" not in was:
        return None
    _put(site, {f"/{PAGE}": _checked(site, contact(p))}, was)
    return site


def _property(site):
    import build_portal
    for f in sorted((HERE / "properties").glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        if p.get("address") and (build_portal.seller_host(p) or "") == f"https://{site}.netlify.app":
            return p


def _sites():
    import netlify_deploy as N
    out, n = [], 1
    while True:
        code, d = N._req("GET", f"/sites?filter=all&per_page=100&page={n}")
        if code != 200:
            raise SystemExit(f"Netlify said {code} {d}")
        out += d
        if len(d) < 100:
            return out
        n += 1


def follows(s, home):
    """Does this live Roadmap get new releases? Built, or its site made, since SINCE."""
    m = STAMPED.search(home)
    return bool(m and m[1] >= SINCE) or s["created_at"][:10] >= SINCE or s["name"] in ALSO


def sync(dry=False):
    """Bring every Roadmap produced since SINCE to the public release. Returns
    the lines to report; one that starts with !! needs someone to look."""
    say, state = [], json.loads(STATE.read_text(encoding="utf-8"))
    host = urllib.parse.urlparse(LIVE).netloc
    pages = sorted(f for f in _files(host) if f.endswith(".html"))
    path = state.get("page") or urllib.parse.urlparse(LIVE).path      # the file behind LIVE, which forwards to it
    if path + ".html" not in pages and path not in pages:
        return [f"!! The release is no longer at {LIVE}. Find its new address, run --moved, then --sync."]
    for f in sorted(set(pages) - set(state["pages"])):
        if 'property="og:type" content="article"' in _read(host, f):
            say.append(f"!! New article on that site: https://{host}{f[:-5]}. If it is the new release, run --moved with it, then --sync.")
        elif not dry:
            state["pages"].append(f)
    raw = urllib.request.urlopen(LIVE, timeout=60).read().decode("utf-8")
    old = SOURCE.read_text(encoding="utf-8")
    new = old if HELD in raw else clean(raw)
    if new != old:
        say.append("The public release changed.")
        if dry:
            return say + ["Dry run: nothing saved or published."]
        SOURCE.write_text(new, encoding="utf-8")
    else:
        say.append("The public release is the one already saved.")
    if not dry:
        state["pages"].sort()
        STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    for s in _sites():
        if ((s.get("published_deploy") or {}).get("published_at") or "")[:10] < SINCE or s["name"].startswith("buy"):
            continue                                   # nothing published there since, so no new Roadmap
        site = s["name"] + ".netlify.app"
        try:
            was = _files(site)
            home = _read(s["id"], "/index.html") if "/index.html" in was else ""
            if 'class="es-press"' not in home or not follows(s, home):
                continue
            put = {}
            if f"/{PAGE}" in was:                      # another agent's: its own copy
                have = _read(s["id"], f"/{PAGE}")
                m = CONTACT.search(have)
                p = None if m else _property(s["name"])
                if not m and not p:
                    say.append(f"!! {site}: no contact in its copy and no property file here. Left as it was.")
                    continue
                t = _checked(site, json.loads(m[1]) if m else contact(p))
                if t != have:
                    put[f"/{PAGE}"] = t
            else:                                      # Casey's: the tab shows the public page
                for f in sorted(was):
                    h = _read(s["id"], f) if f == "/index.html" or f.endswith("_roadmap.html") else ""
                    t = re.sub(r'(<a class="es-press" href=")https:[^"]*(" data-hash="#press-release")', rf"\g<1>{LIVE}\g<2>", h)
                    if t != h:
                        put[f] = t
            if put and not dry:
                _put(site, put, was)
            say.append(f"{site}: " + (("would be updated" if dry else "updated") if put else "current"))
        except (SystemExit, OSError) as e:
            say.append(f"!! {site}: {e}")
    return say


def main(argv):
    if "--moved" in argv:
        to = argv[argv.index("--moved") + 1].rstrip("/")
        if not re.match(r"https://[\w.-]+/[\w/.-]+$", to):
            raise SystemExit("--moved needs the new release's full address.")
        clean(urllib.request.urlopen(to, timeout=60).read().decode("utf-8"))
        state = json.loads(STATE.read_text(encoding="utf-8"))
        state["address"] = to
        state.pop("page", None)
        state["pages"] = sorted({*state["pages"], urllib.parse.urlparse(to).path + ".html"})
        STATE.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
        print(f"The release is now {to}. Run --sync.")
        return 0
    if "--sync" in argv:
        said = sync("--dry-run" in argv)
        print("\n".join(said))
        return 1 if any(x.startswith("!!") for x in said) else 0
    if "--refresh" in argv:
        raw = urllib.request.urlopen(LIVE, timeout=60).read().decode("utf-8")
        SOURCE.write_text(clean(raw), encoding="utf-8")
        print(f"Saved {SOURCE.relative_to(HERE)}")
    if "--publish" in argv:
        some = [a for a in argv if a.endswith(".json")]
        if not some:
            raise SystemExit("--publish needs the property files. For every Roadmap that follows the release: --sync")
        for f in some:
            p = json.loads(Path(f).read_text(encoding="utf-8"))
            site = publish(p)
            print(f"{p['prefix']}: " + (f"live on {site}" if site else "no copy of its own there"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
