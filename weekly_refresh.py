"""Thursday refresh of the market figures on live Roadmaps. Casey, 29 Dec 2026:
"All listing should refresh on Thursday when MSS is delivered."

    python3 weekly_refresh.py              do it: exit 0 done, 3 this week's MSS is not in yet
    python3 weekly_refresh.py --dry [site] same work on copies in output/, nothing published or saved
                                           (--as=folder: with another week's figures, laid out as in market_weeks/)
    python3 weekly_refresh.py --only site [site ...]

The homes are in weekly_refresh.json ("homes": site -> property file; "off":
site -> why it is left off). Add or drop a home there.

It waits for the figures, not the clock: the Snapshot's front pages must show a
later week than the one saved here, and a home whose own market page still shows
the old week is held. Then, on each home's live files, only the numbers and the
words that carry them change in the two market blocks: the Two Windows story
(Roadmap) and the Market Stats windows (Executive Summary), and the two lines
under "The Current Market" where a Roadmap has them. The block the
builder makes from the figures the page has now is compared with the page;
where the two are the same, the new week's block takes its place, and where the
page has its own wording only the pieces that moved are swapped. Anything else
is a home to look at, not to publish. The Executive Summary PDF is printed
again, check_portal must report no LOCK line that the live page did not have,
and one home's trouble never stops the others. The gauges lower on the Roadmap
refresh by themselves (live_mss.py).

The Sample is never touched (market_freeze.py). Each home keeps its own way of
counting withdrawals: homes that missed the window, or the whole market.
"""
import contextlib
import copy
import datetime
import difflib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import agent_links
import client_email
import exec_summary as es
import live_edit
import market_freeze
import roadmap_story as rs
import state_market

HERE = Path(__file__).resolve().parent
LIST = HERE / "weekly_refresh.json"
WEEKS = HERE / "market_weeks"
HOST = "https://cstmarketupdate.netlify.app"
NEVER = {"samplesellerportal"}
RST = re.compile(r'<section class="rst".*?</section>', re.S)
WIN = re.compile(r'<section class="es-sec es-win">.*?</section>', re.S)
NOW = re.compile(r"<!--NOW-->.*?<!--/NOW-->", re.S)      # % and counts under "The Current Market" (state_market.now_lines)
WEEK = re.compile(r"Week of (\w+ \d+, \d{4})", re.I)
missed_count = rs.missed_count


# ------------------------------------------------------------------ figures
def get(name):
    r = urllib.request.Request(f"{HOST}/{name}", headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(r, timeout=60) as x:
        return x.read().decode("utf-8")


def week(raw):
    m = WEEK.search(re.sub(r"<[^>]+>", " ", raw or ""))
    return datetime.datetime.strptime(m.group(1), "%B %d, %Y").date() if m else None


def page_file(slug):
    return f"mss_pages_townhome/{slug[3:]}.html" if slug.startswith("TH_") else f"mss_pages/{slug}.html"


def saved_week():
    """The week of the figures saved here (mss_state.json, all rows)."""
    d = json.loads((HERE / "mss_state.json").read_text())
    return max(datetime.datetime.strptime(v["week"], "%B %d, %Y").date() for v in d.values() if v.get("week"))


def keep(day, slugs):
    """A copy of the figures now saved, for telling a page's old numbers."""
    out = WEEKS / str(day)
    for n in ["market_cache.json", "mss_state.json", "mss_counts.json"] + [page_file(s) for s in slugs]:
        if (HERE / n).exists() and not (out / n).exists():
            (out / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE / n, out / n)
    c = json.loads((HERE / "market_cache.json").read_text())
    (out / "market_cache.json").write_text(json.dumps({k: v for k, v in c.items() if k in slugs}, indent=1))
    for old in sorted(x for x in WEEKS.iterdir() if x.is_dir())[:-5]:
        shutil.rmtree(old)


def load(slugs):
    """Bring the new week in. Returns (week, {slug: why it is held}), or (None, note)."""
    fronts = {n: get(n) for n in ("index", "th_index", "co_index")}
    new, have = {n: week(r) for n, r in fronts.items()}, saved_week()
    if not all(new.values()) or min(new.values()) <= have:
        done = [d for d in new.values() if d and d > have]
        return None, f"front pages show {', '.join(f'{n} {d}' for n, d in new.items())}; saved week {have}" + (
            " (only some are in)" if done else "")
    pages, held = {}, {}
    for s in sorted(slugs):
        try:
            raw = get(s.lower())
        except Exception as e:                       # noqa: BLE001
            held[s] = f"its market page could not be read ({e})"
            continue
        if week(raw) != max(new.values()):
            held[s] = f"its market page still shows the week of {week(raw)}"
        else:
            pages[s] = raw
    keep(have, slugs)
    for s, raw in pages.items():
        (HERE / page_file(s)).write_text(raw, encoding="utf-8")
    tmp = Path("/tmp/mss_fronts")
    tmp.mkdir(exist_ok=True)
    for n, raw in fronts.items():
        (tmp / f"{n}.html").write_text(raw, encoding="utf-8")
    subprocess.run([sys.executable, "refresh_cache_from_mss.py"], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, "state_market.py", *(str(tmp / f"{n}.html") for n in fronts)], cwd=HERE, check=True)
    return max(new.values()), held


# ------------------------------------------------------------------- blocks
def toks(h):
    return [t for t in re.split(r"(<[^>]+>)", h) if t.strip()]


def norm(t):
    if t[0] == "<":
        t = re.sub(r"\s*/?>$", ">", re.sub(r"[\"']", "", t))
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def made(p, live, folder, missed, sections=None):
    """The builder's two blocks for a property, from one week's figures, in the
    layout the live page has. missed: withdrawals counted on homes that missed
    the window (else on the whole market)."""
    q = copy.deepcopy(p)
    q["window_sections"] = 'class="rst-two"' in live if sections is None else sections
    q["window_words"] = 'data-ww="' in live       # Casey's 31 Dec 2026 wording, or the one before it
    q["window_gold"] = "ww-gold" in re.sub(r"<style.*?</style>", "", live, flags=re.S)   # and its two gold boxes, or the plain lines
    q["es_market_line"] = "<!--UCM-->" in live   # only where the live page has the line
    market_freeze.FOLDER = folder
    rs.missed_count = missed_count if missed else lambda p: None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            a, b = es.pl_block(q, rs.block_html(q) or ""), es.pl_block(q, es.windows_html(q))
    finally:
        market_freeze.FOLDER = None
        rs.missed_count = missed_count
    if agent_links.wanted(q):
        own = agent_links._own(q)
        a, b = agent_links.clean(a, own), agent_links.clean(b, own)
    return a, b


def swap(live, old, new):
    """The live block with the new week's figures, or None when it cannot be
    told which pieces to change."""
    L, O, N = toks(live), toks(old), toks(new)
    l, o, n = [norm(t) for t in L], [norm(t) for t in O], [norm(t) for t in N]
    if l == o:
        return new
    if len(o) != len(n) or any(a != b for a, b in zip(o, n) if a[:1] == "<" or b[:1] == "<"):
        return None
    at = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, o, l, autojunk=False).get_opcodes():
        if tag == "equal":
            at.update(zip(range(i1, i2), range(j1, j2)))
    moved = [k for k in range(len(o)) if o[k] != n[k]]
    if any(k not in at for k in moved):
        return None
    for k in moved:
        L[at[k]] = N[k]
    return "".join(L)


def now_swap(p, h, folder=None):
    """The two lines under "The Current Market", from the week in folder (else the one saved here)."""
    if not NOW.search(h):
        return h
    market_freeze.FOLDER = folder
    try:
        new = state_market.now_lines(p) or "<!--NOW--><!--/NOW-->"
    finally:
        market_freeze.FOLDER = None
    return NOW.sub(lambda m: new, h)


def refresh(p, h, old_dir, new_dir=None):
    """(page with the new week's figures, note). Page None: leave the home alone."""
    h = now_swap(p, h, new_dir)
    if not RST.search(h) and not WIN.search(h):
        return h, "no market block"
    note = ""
    for rx, i in ((RST, 0), (WIN, 1)):
        m = rx.search(h)
        if not m:
            continue
        got = None
        for missed in (True, False):
            o = rx.search(made(p, h, old_dir, missed)[i])
            n = rx.search(made(p, h, new_dir, missed)[i])
            if not o or not n:
                continue
            exact = [norm(t) for t in toks(m[0])] == [norm(t) for t in toks(o[0])]
            r = swap(m[0], o[0], n[0])
            if r is not None and (exact or got is None):
                got = r
                if exact:
                    break
        if got is None:
            return None, ("the Roadmap's" if i == 0 else "the Executive Summary's") + " market block is not as built"
        h = h[:m.start()] + got + h[m.end():]
    return h, note


# -------------------------------------------------------------------- homes
def pull(site, p):
    """The live site in output/<prefix>, under the names the pages use."""
    from concurrent.futures import ThreadPoolExecutor
    i = live_edit.info(site)
    out = HERE / "output" / p["prefix"]
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    with ThreadPoolExecutor(3) as t:
        data = dict(zip(i["files"], t.map(lambda f: live_edit.read(i, f), i["files"])))
    text = " ".join(b.decode("utf-8", "ignore") for f, b in data.items() if f.endswith(".html"))
    names = {}
    for r in re.findall(r"[\w%./-]+\.(?:html|pdf|jpe?g|png|webp|gif|svg|css|js|woff2?|ico|webmanifest|xml|ics|vcf)\b", text):
        r = r.split("/")[-1] if r.startswith("http") else r.removeprefix("./")
        names.setdefault(r.lower(), r)
    where = {}
    for f, b in data.items():
        n = names.get(f[1:].lower(), f[1:])
        pre = p["prefix"].lower() + "_"
        if n == f[1:] and n.startswith(pre):
            n = p["prefix"] + "_" + "_".join(w[:1].upper() + w[1:] for w in n[len(pre):].split("_"))
        (out / n).parent.mkdir(parents=True, exist_ok=True)
        (out / n).write_bytes(b)
        where[f] = out / n
    return i, out, where


def locks(prefix):
    r = subprocess.run([sys.executable, "check_portal.py", prefix], cwd=HERE, capture_output=True, text=True)
    return {x.strip() for x in r.stdout.splitlines() if "LOCK" in x or "check itself failed" in x}


def pages(pdf):
    import pypdf
    return len(pypdf.PdfReader(str(pdf)).pages)


def home(site, prop, edit, dry, exec_pdf=True):
    """Pull, edit(p, html) -> (html, note), print, check, publish. Returns the deploy id, or raises."""
    if site in NEVER:
        raise RuntimeError("the Sample keeps its figures")
    p = json.loads((HERE / "properties" / prop).read_text())
    if p.get("market_frozen"):
        raise RuntimeError("its market figures are frozen")
    i, out, where = pull(site, p)
    before, changed = locks(p["prefix"]), {}
    for f, x in where.items():
        if f in ("/" + client_email.PAGE, "/" + client_email.REALTOR_PAGE):
            continue
        if not (f == "/index.html" or re.search(r"_(full_)?roadmap\.html$", f)):
            continue
        h = x.read_text(encoding="utf-8")
        n, note = edit(p, h)
        if n is None and "_full_" in f:   # the long page behind "View the Full Roadmap" never holds a home back
            print(f"  note {x.name} left as it is: {note}")
            continue
        if n is None:
            raise RuntimeError(f"{x.name}: {note}")
        if n != h:
            x.write_text(n, encoding="utf-8")
            changed[f] = n.encode()
    if not changed:
        return "no change"
    for f, b in (("/" + client_email.PAGE, lambda: client_email.page(p).encode()), ("/" + client_email.PICTURE, lambda: client_email.picture(p=p)),
                 ("/" + client_email.EXEC, lambda: client_email.exec_picture(p, out)),
                 ("/" + client_email.REALTOR_PAGE, lambda: client_email.page(p, True).encode()),
                 ("/" + client_email.REALTOR_EXEC, lambda: client_email.exec_picture(p, out, True))):
        if f in where:              # the client email's figures and its two pictures
            changed[f] = b()
            where[f].write_bytes(changed[f])
    if exec_pdf:
        for f in [f for f in where if f.endswith("_executive_summary.pdf")]:
            had = pages(where[f])
            with contextlib.redirect_stdout(io.StringIO()):
                ok = es.render_pdf(p, out)
            pdf = out / f"{p['prefix']}_Executive_Summary.pdf"
            if not ok:
                raise RuntimeError("the Executive Summary PDF could not be printed (is the browser there?)")
            if pages(pdf) != had:
                raise RuntimeError(f"Executive Summary PDF came out at {pages(pdf)} pages, was {had}")
            agent_links.wanted(p) and agent_links.clean_pdf(pdf, agent_links._own(p))
            for g in where:
                if g == f or g.endswith("_pricing_strategy_summary.pdf"):
                    changed[g] = pdf.read_bytes()
    more = locks(p["prefix"]) - before
    if more:
        raise RuntimeError("; ".join(sorted(more)))
    if dry:
        return "dry run"
    d = live_edit.publish(i, changed)["id"]
    z = Path("/mnt/project-files/weekly-refresh/")
    if z.parent.exists():
        import netlify_deploy
        z.mkdir(exist_ok=True)
        (z / f"{p['prefix']}.zip").write_bytes(netlify_deploy.zip_folder(out))
    return d


def browser():
    """Python's Playwright can ask for a newer browser folder than the machine has: point it at the one here."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        want = Path(p.chromium.executable_path)
    if want.exists():
        return
    num, src, dst = re.search(r"chromium-(\d+)", str(want)), Path("/opt/pw-browsers"), Path("/tmp/pwb")
    dst.mkdir(exist_ok=True)
    for x in src.iterdir():
        for n in {x.name, re.sub(r"-\d+$", f"-{num.group(1)}", x.name) if num and x.name.startswith("chromium") else x.name}:
            if not (dst / n).is_symlink():
                (dst / n).symlink_to(x)
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(dst)


def main(a):
    browser()
    dry, only = "--dry" in a, [x for x in a if not x.startswith("--")]
    cfg = json.loads(LIST.read_text())
    homes = {s: f for s, f in cfg["homes"].items() if s not in NEVER and (not only or s in only)}
    slug = {s: json.loads((HERE / "properties" / f).read_text())["market"]["slug"] for s, f in cfg["homes"].items()}
    held, as_dir = {}, None
    if dry:
        have = saved_week()
        keep(have, set(slug.values()))
        new, as_dir = have, next((HERE / x[5:] for x in a if x.startswith("--as=")), None)
        print(f"DRY RUN, page's week against {as_dir or have}")
    else:
        new, held = load(set(slug.values()))
        if new is None:
            # a second try the same week: homes that failed or were held before
            left = cfg.get("again") or {}
            if str(saved_week()) > (cfg.get("last") or {}).get("week", ""):   # loaded here by hand, homes not done yet
                left = homes
            if not left:
                print("NOT IN YET:", held)
                return 3
            new, homes = saved_week(), {s: f for s, f in homes.items() if s in left}
            print("Second try for", ", ".join(homes))
            held = {}
            for s in {slug[x] for x in homes}:
                raw = get(s.lower())
                if week(raw) == new:
                    (HERE / page_file(s)).write_text(raw, encoding="utf-8")
                else:
                    held[s] = "its market page still shows the old week"
            subprocess.run([sys.executable, "refresh_cache_from_mss.py"], cwd=HERE, check=True, stdout=subprocess.DEVNULL)
    done, bad = {}, {}
    client_email.picture(fresh=True)
    for s, f in homes.items():
        if slug[s] in held:
            bad[s] = held[slug[s]]
        else:
            def edit(p, h):
                if not RST.search(h) and not WIN.search(h):
                    return now_swap(p, h, as_dir), "no market block"
                m = re.search(r"week of (\w+ \d+, \d{4})", "".join(x[0] for x in (WIN.search(h), RST.search(h)) if x))
                was = datetime.datetime.strptime(m.group(1), "%B %d, %Y").date() if m else None
                if was == new and not dry:
                    return h, "already this week"
                if not was or not (WEEKS / str(was)).exists():
                    return None, f"no saved figures for the week it shows ({was})"
                return refresh(p, h, WEEKS / str(was), as_dir)
            try:
                done[s] = home(s, f, edit, dry)
            except Exception as e:                   # noqa: BLE001
                bad[s] = str(e)
        print(("ok  " if s in done else "LEFT"), s, done.get(s) or bad[s], flush=True)
    if not dry:
        cfg["again"] = bad
        cfg["last"] = {"week": str(new), "ran": datetime.datetime.now().isoformat(timespec="minutes"), "done": done}
        LIST.write_text(json.dumps(cfg, indent=1) + "\n")
    print(f"{len(done)} of {len(homes)} homes; week of {new}")
    return 1 if bad else 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv):   # asking for help must never publish
        print(__doc__)
        sys.exit(0)
    sys.exit(main(sys.argv[1:]))
