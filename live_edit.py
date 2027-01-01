"""Change a few files on a live Netlify site without the rest being sent again:
the new deploy names every file by its hash, and Netlify asks only for the ones
it has not seen. Refuses when the site was published again since it was read."""
import hashlib
import time
import urllib.parse
import urllib.request

import netlify_deploy as n


def info(site):
    for t in range(6):
        c, s = n._req("GET", f"/sites/{site}.netlify.app")
        if c == 200:
            d = s["published_deploy"]["id"]
            c, f = n._req("GET", f"/deploys/{d}/files?per_page=1000")
            if c == 200:
                return {"site": site, "id": s["id"], "deploy": d, "sso": s.get("sso_login_context"),
                        "files": {x["path"]: x["sha"] for x in f}}
        time.sleep(4 + 4 * t)
    raise RuntimeError(f"{site}: Netlify answered {c}")


def read(i, path):
    import os
    for t in range(10):
        r = urllib.request.Request(f"{n.API}/sites/{i['id']}/files{urllib.parse.quote(path)}",
                                   headers={"Content-Type": "application/vnd.bitballoon.v1.raw"})
        if os.environ.get("NETLIFY_AUTH_TOKEN"):
            r.add_header("Authorization", "Bearer " + os.environ["NETLIFY_AUTH_TOKEN"])
        try:
            b = urllib.request.urlopen(r, timeout=90).read()
            if hashlib.sha1(b).hexdigest() == i["files"][path]:
                return b
        except Exception:
            pass
        time.sleep(3 + 3 * t)
    raise RuntimeError(f"{i['site']}{path}: could not be read back as published")


def publish(i, changed, draft=False):
    """changed: {path as listed: bytes}. Returns the deploy record."""
    now = info(i["site"])
    if now["deploy"] != i["deploy"]:
        raise RuntimeError(f"{i['site']}: published again since it was read; nothing changed")
    files = dict(i["files"])
    by = {}
    for p, b in changed.items():
        files[p] = hashlib.sha1(b).hexdigest()
        by[files[p]] = (p, b)
    c, d = n._req("POST", f"/sites/{i['id']}/deploys" + ("?draft=true" if draft else ""), {"files": files, "draft": draft})
    if c not in (200, 201):
        raise RuntimeError(f"{i['site']}: {c} {d}")
    for sha in d.get("required") or []:
        if sha not in by:
            raise RuntimeError(f"{i['site']}: Netlify asks for a file that was not changed ({sha}); not published")
        p, b = by[sha]
        c, r = n._req("PUT", f"/deploys/{d['id']}/files{urllib.parse.quote(p)}", b, "application/octet-stream")
        if c not in (200, 201):
            raise RuntimeError(f"{i['site']}{p}: {c} {r}")
    for _ in range(90):
        c, d = n._req("GET", f"/deploys/{d['id']}")
        if c == 200 and d["state"] in ("ready", "error"):
            break
        time.sleep(2)
    if d.get("state") != "ready":
        raise RuntimeError(f"{i['site']}: deploy is {d.get('state')} {d.get('error_message')}")
    return d
