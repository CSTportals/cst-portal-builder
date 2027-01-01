#!/usr/bin/env python3
"""Publish a built Roadmap and Buyer Portal to their live Netlify sites.

Casey, 16 Dec 2026: "When we create roadmap and buyer portal can you create
the sites on netlify."

Each output folder already names its site in DEPLOY.txt ("Deploy this folder
to: https://<name>.netlify.app"), derived by the builder from the address:
<number><street> for the Roadmap, buy<street> for the Buyer Portal, or the
property file's override. This script reads that line -- it never invents a
name -- updates that site if it already exists in the team (it is looked up
by its netlify.app name, so no duplicate is made), creates it only when the
name is free, and deploys the folder.

    python3 netlify_deploy.py properties/6522_spring.json            # both sites
    python3 netlify_deploy.py properties/6522_spring.json --roadmap  # Roadmap only
    python3 netlify_deploy.py properties/6522_spring.json --buyer    # Buyer Portal only
    python3 netlify_deploy.py properties/6522_spring.json --dry-run  # say what would happen
    python3 netlify_deploy.py properties/X.json --new-site  # create even if a look-alike exists
    python3 netlify_deploy.py properties/X.json --go-public # publish the reviewed previews
    python3 netlify_deploy.py properties/X.json --live      # skip review: straight to production

Casey, 17 Dec 2026: "I thought I am just reviewing these pages, when I
approve I have a go public button and then you publish." A plain run makes
DRAFT deploys only: preview URLs (https://<id>--<site>.netlify.app) that
leave the live site alone. Their ids are kept in output/<prefix>_previews.json.
After Casey approves, --go-public publishes exactly those deploys.

Gate: check_portal.py runs first and a LOCK failure never ships; other
FAIL lines are printed for the delivery note. Netlify keeps every earlier
deploy, so a bad publish can be rolled back from the site's Deploys page.

Auth: api.netlify.com must be on the environment's allowed hosts. The token
is either a Network secret on api.netlify.com (header Authorization, value
"Bearer <token>"; the proxy adds it, so this script sends none) or the
NETLIFY_AUTH_TOKEN environment variable.
"""
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
API = "https://api.netlify.com/api/v1"
# Never published: the folder label is for us, not the public site.
SKIP = {"DEPLOY.txt", ".DS_Store"}


class NetlifyError(RuntimeError):
    pass


def _req(method, path, body=None, ctype="application/json"):
    data = None
    if body is not None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
    r = urllib.request.Request(API + path, data=data, method=method)
    if data is not None:
        r.add_header("Content-Type", ctype)
    tok = os.environ.get("NETLIFY_AUTH_TOKEN")
    if tok:
        r.add_header("Authorization", f"Bearer {tok}")
    try:
        with urllib.request.urlopen(r, timeout=300) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            msg = json.loads(raw)
        except Exception:
            msg = raw.decode(errors="replace")[:300]
        return e.code, msg


def check_auth():
    code, body = _req("GET", "/user")
    if code == 401:
        raise NetlifyError(
            "Netlify refused the request (401): no token. Add a Netlify personal "
            "access token as a Network secret on api.netlify.com (header "
            "Authorization, value 'Bearer <token>') or as NETLIFY_AUTH_TOKEN, "
            "then start a new session.")
    if code != 200:
        raise NetlifyError(f"Netlify /user returned {code}: {body}")
    return body


def target_site(folder):
    """The site name DEPLOY.txt names for this folder."""
    dt = folder / "DEPLOY.txt"
    if not dt.exists():
        raise NetlifyError(f"{folder.name}: no DEPLOY.txt, so no target site. Rebuild it.")
    m = re.search(r"Deploy this folder to:\s*https?://([a-z0-9-]+)\.netlify\.app", dt.read_text())
    if not m:
        raise NetlifyError(f"{folder.name}: DEPLOY.txt names no *.netlify.app site.")
    return m.group(1)


def all_sites():
    out, page = [], 1
    while True:
        code, d = _req("GET", f"/sites?filter=all&per_page=100&page={page}")
        if code != 200 or not d:
            return out
        out += [x["name"] for x in d]
        if len(d) < 100:
            return out
        page += 1


def lookalikes(name, p):
    """Existing sites that may already be this home's portal under another name.

    Casey's team has published many homes by hand (4608freedman, buy1316alps,
    15071fallenoak ...). Creating the convention name next to one of those
    would leave two live copies, so a new site is only made when nothing in
    the team shares this home's street number or street name on the same side
    (buy* for the Buyer Portal, the rest for the Roadmap).
    """
    buyer = name.startswith("buy")
    words = re.sub(r"[^A-Za-z0-9 ]", " ", p.get("address", "")).lower().split()
    num = words[0] if words and words[0][:1].isdigit() else None
    street = next((w for w in words[1:] if len(w) >= 4 and not w.isdigit()), None)
    hits = []
    for s in all_sites():
        if s == name or s.startswith("buy") != buyer:
            continue
        if (street and street[:5] in s) or (num and not buyer and s.startswith(num)):
            hits.append(s)
    return hits


def ensure_site(name, dry=False, p=None, allow_new=False):
    """Return (site, created). Creates the site under exactly this name."""
    code, site = _req("GET", f"/sites/{name}.netlify.app")
    if code == 200:
        # A site that builds from a Git repo (cstmarketupdate) is never
        # overwritten by a folder upload: its next Git build would undo it.
        repo = (site.get("build_settings") or {}).get("repo_url")
        if repo:
            raise NetlifyError(f"{name}.netlify.app deploys from {repo}; not "
                               "uploading a folder over it. Check DEPLOY.txt.")
        return site, False
    if dry and code == 401:
        return {"name": name, "id": None}, None
    if code != 404:
        raise NetlifyError(f"Looking up {name}.netlify.app returned {code}: {site}")
    near = lookalikes(name, p or {}) if not allow_new else []
    if near:
        raise NetlifyError(
            f"{name}.netlify.app does not exist, but the team has "
            f"{', '.join(n + '.netlify.app' for n in near)}. If one of those is this "
            'home, set "portal_url" (Roadmap) or buyer_portal "deploy_to" on the '
            "property file to it and rebuild. If none is, rerun with --new-site.")
    if dry:
        return {"name": name, "id": None}, True
    code, site = _req("POST", "/sites", {"name": name})
    if code in (200, 201):
        return site, True
    # 422 = the subdomain belongs to someone else's account.
    raise NetlifyError(
        f"Could not create {name}.netlify.app ({code}: {site}). If the name is "
        'taken, set "deploy_to" (buyer) or "portal_url" (seller) on the property '
        "file to a free name, rebuild, and deploy again.")


def zip_folder(folder):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(folder.rglob("*")):
            if f.is_file() and f.name not in SKIP:
                z.write(f, f.relative_to(folder).as_posix())
    return buf.getvalue()


def deploy(folder, dry=False, p=None, allow_new=False, draft=True):
    name = target_site(folder)
    site, created = ensure_site(name, dry, p, allow_new)
    url = f"https://{name}.netlify.app"
    if dry:
        what = {True: "would create the site", False: "existing site, would update",
                None: "no token yet, could not look the site up"}[created]
        return f"{folder.name} -> {url} ({what})"
    if not (folder / "index.html").exists():
        raise NetlifyError(f"{folder.name}: no index.html; not deploying.")
    payload = zip_folder(folder)
    q = "?draft=true" if draft else ""
    code, d = _req("POST", f'/sites/{site["id"]}/deploys{q}', payload, "application/zip")
    if code not in (200, 201):
        raise NetlifyError(f"Deploy of {folder.name} to {url} failed ({code}: {d}).")
    for _ in range(90):
        if d.get("state") in ("ready", "error"):
            break
        time.sleep(2)
        _, d = _req("GET", f'/deploys/{d["id"]}')
    if d.get("state") != "ready":
        raise NetlifyError(f"Deploy of {folder.name} to {url} ended as "
                           f"{d.get('state')}: {d.get('error_message')}")
    if draft:
        prev = d.get("deploy_ssl_url") or f"https://{d['id']}--{name}.netlify.app"
        return (f"{folder.name} -> PREVIEW {prev}  (live {url} unchanged, "
                f"{len(payload) / 1e6:.1f} MB, deploy {d['id']})", (site["id"], d["id"], prev, url))
    if site.get("sso_login_context") == "all":   # Netlify's default on a new site; 200 Tapawingo, 29 Dec 2026
        print(f"  !! {url} asks for a Netlify login, so nobody else can see it: "
              "set the site's sso_login_context to non_production")
    return (f"{folder.name} -> {url}  ({'new site' if created else 'updated'}, "
            f"{len(payload) / 1e6:.1f} MB, deploy {d['id']})", None)


def go_public(prefix):
    """Publish the draft deploys Casey reviewed (output/<prefix>_previews.json)."""
    f = OUT / f"{prefix}_previews.json"
    if not f.exists():
        print(f"FAIL  no previews on file ({f.name}); run without --go-public first.")
        return 1
    ok = True
    for folder, (sid, did, prev, url) in json.loads(f.read_text()).items():
        code, d = _req("POST", f"/sites/{sid}/deploys/{did}/restore")
        if code in (200, 201):
            print(f"LIVE  {folder} -> {url}  (published preview {did})")
        else:
            ok = False
            print(f"FAIL  {folder}: publish of {did} failed ({code}: {d})")
    return 0 if ok else 1


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = {a for a in argv if a.startswith("--")}
    if not args:
        print(__doc__)
        return 2
    prop = Path(args[0])
    p = json.loads(prop.read_text())
    prefix = p.get("prefix") or re.sub(r"[^A-Za-z0-9]+", "_", p["address"]).strip("_")
    dry = "--dry-run" in flags
    if "--go-public" in flags:
        check_auth()
        return go_public(prefix)
    draft = "--live" not in flags
    want_r = "--buyer" not in flags or "--roadmap" in flags
    want_b = "--roadmap" not in flags or "--buyer" in flags

    folders = []
    if want_r:
        folders.append(OUT / prefix)
    if want_b and p.get("buyer_portal"):
        folders.append(OUT / f"{prefix}_Buyer")
    for f in folders:
        if not f.is_dir():
            print(f"FAIL  {f.name}: not built. Run the builder first.")
            return 1

    if "--skip-check" not in flags:
        # Project rule: never ship a LOCK failure. Other FAILs (e.g. no lot
        # outline yet, which needs the county GIS in a browser) are reported
        # with the delivery, as they are for the zips, and do not hold it.
        r = subprocess.run([sys.executable, str(HERE / "check_portal.py"), prop.stem],
                           cwd=HERE, capture_output=True, text=True)
        print(r.stdout.rstrip())
        if "LOCK:" in r.stdout or "Traceback" in r.stderr or r.returncode not in (0, 1):
            print("NOT DEPLOYED: check_portal.py has a LOCK failure. Fix the build first.")
            return 1

    if not dry:
        u = check_auth()
        print(f"Netlify account: {u.get('full_name') or u.get('slug') or 'ok'}")
    ok, previews = True, {}
    for f in folders:
        try:
            if dry:
                print("PLAN  " + deploy(f, dry, p, "--new-site" in flags))
                continue
            r, prev = deploy(f, dry, p, "--new-site" in flags, draft)
            print(("DRAFT " if draft else "LIVE  ") + r)
            if prev:
                previews[f.name] = prev
        except NetlifyError as e:
            ok = False
            print(f"FAIL  {e}")
    if previews:
        (OUT / f"{prefix}_previews.json").write_text(json.dumps(previews, indent=1))
        print("Review the previews; publish them with --go-public once Casey approves.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
