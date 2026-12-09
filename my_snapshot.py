"""My Snapshot -- a market-knowledge page for a home, cut from its Roadmap.

Casey, 8 Dec 2026: "We are going to create a new product called My Snapshot.
Same as roadmap with the following: THE CASEY SAMSON TEAM replaced by My
Snapshot; Seller Roadmap to Success replaced with the address and city;
Success is a Strategy, not a Price replaced by Market Knowledge is Power.
Our Standard gone, track record gone. The property stats stay, as well as
the appraisal comps, map and list, followed by Momentum: headlines,
subheadlines, map, list, gauges."

Usage:  python3 my_snapshot.py properties/X.json
Needs the Roadmap built first (build_portal.py). Writes
output/<prefix>_My_Snapshot/ (index.html plus the files it uses and the
live-market _redirects), ready to upload as its own site.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import live_mss

TAG = "Market Knowledge is Power"


def _sections(h):
    """(start, end, html) for every top-level <section> after the hero."""
    out = []
    for m in re.finditer(r"<section\b", h):
        s = m.start()
        depth, i = 0, s
        for t in re.finditer(r"<(/?)section\b", h[s:]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                i = s + t.end()
                i = h.index(">", i) + 1
                break
        if out and s < out[-1][1]:
            continue  # nested
        out.append((s, i, h[s:i]))
    return out


def _div_end(h, a):
    """Index just past the </div> that closes the <div at h[a]."""
    depth = 0
    for t in re.finditer(r"<(/?)div\b", h[a:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return h.index(">", a + t.start()) + 1
    return len(h)


def _cut(h, a, b):
    """Remove h[a:b]."""
    return h[:a] + h[b:]


def transform(h, p):
    addr, city = p["address"], f'{p["city"]}, {p.get("state", "Virginia")}'
    # The save bar speaks for the Seller Roadmap.
    h = re.sub(r"<!--cst-save-->.*?<!--/cst-save-->", "", h, flags=re.S)
    # Hero: My Snapshot, the address and city, Market Knowledge is Power.
    h = re.sub(r'<p class="lbl rts">.*?</p>',
               '<p class="lbl rts"><span class="rts-1">My Snapshot</span></p>', h, count=1, flags=re.S)
    h = re.sub(r'(<p class="tag"[^>]*>).*?(</p>)', lambda m: m.group(1) + TAG + m.group(2), h, count=1, flags=re.S)
    h = re.sub(r"<title>.*?</title>", f"<title>My Snapshot &middot; {addr}, {city}</title>", h, count=1, flags=re.S)
    # Our Standard band and the track record go.
    a = h.find('<div class="rm-band rm-steps rm-std">')
    if a > 0:
        depth = 0
        for t in re.finditer(r"<(/?)div\b", h[a:]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                e = a + h.index(">", a + t.start()) - a + 1
                break
        if h.startswith("<style>", e):
            e = h.index("</style>", e) + len("</style>")
        h = _cut(h, a, e)
    # Keep the property stats, the comps and the market; drop every other section.
    keep_at = ("rm-subj", "Appraisal-Quality Comparable Analysis", 'id="s-market-filter"')
    secs = _sections(h)
    body = h.index("<body")
    for s, e, x in reversed(secs):
        if s < body:
            continue
        head = x[:400]
        keep = ('class="rm-subj"' in head or "Appraisal-Quality Comparable Analysis</h2>" in x[:3000]
                and 'class="trk"' not in head or 'id="s-market-filter"' in x)
        if not keep:
            h = _cut(h, s, e)
    # The tail: Move Up link, Full Roadmap link and motto go; the footer stays.
    a = h.find("<!--SLIM-->")
    f = h.find("<footer")
    if 0 < a < f:
        h = _cut(h, a, f)
    # Momentum: headlines, subheadlines, map, list, then the gauges.
    m = h.find('id="s-market-filter"')
    if m > 0:
        # Casey, 9 Dec 2026: "Market momentum for your immediate Market" / "updated weekly".
        h = h.replace('id="s-market-filter">Market Filter</h2>',
                      'id="s-market-filter">Market Momentum for Your Immediate Market</h2>', 1)
        h = re.sub(r'(<p class="section-sub"[^>]*>)Current Market Conditions(</p>)', r'\1Updated weekly\2', h, count=1)
        sec_e = h.find("</section>", m)
        g = h.find('<div class="cmi-wrap', m)
        if not (0 < g < sec_e):
            # New-listing and recovery Roadmaps carry the gauges at the foot
            # of the comps section: bring them back to the market.
            g = h.rfind('<div class="cmi-wrap', 0, m)
        if g > 0:
            ge = _div_end(h, g)
            gauges = h[g:ge]
            h = _cut(h, g, ge)
            m = h.find('id="s-market-filter"')
            sec_e = h.find("</section>", m)
            # Casey, 9 Dec 2026: "we need Gauges in Current Market section" --
            # under the Current Market map and list, above the Full Market
            # Snapshot link.
            end = h.find('<p class="rmm-mss"', m, sec_e)
            if end < 0:
                end = h.rfind("</details>", m, sec_e)
                end = end if end > 0 else h.rfind("</div>", m, sec_e)
            h = h[:end] + gauges + h[end:]
    # Guide links point into the Roadmap guide; not part of this product.
    h = re.sub(r'<div class="glink-row"[^>]*>.*?</div>', "", h, flags=re.S)
    h = re.sub(r"<details class=\"mf-fold\" open><summary>Current Market Conditions</summary>",
               '<details class="mf-fold" open><summary style="display:none"></summary>', h)
    # Casey, 9 Dec 2026: a Double Red market reads "with only 17% of All"
    # (the builder now writes it; this catches Roadmaps built before).
    h = re.sub(r"Double Red Flag, with (?!only )", "Double Red Flag, with only ", h)
    # Casey, 9 Dec 2026: "...before improvements, condition and lot analysis".
    h = h.replace("before improvements.", "before improvements, condition and lot analysis.", 1)
    return h.replace("</body>", "<!--MY-SNAPSHOT--></body>", 1)


def build(prop_path):
    p = json.loads(Path(prop_path).read_text())
    pre = p["prefix"]
    src_dir = Path("output") / pre
    src = src_dir / f"{pre}_Roadmap.html"
    if not src.exists():
        sys.exit(f"Build the Roadmap first: python3 build_portal.py {prop_path}")
    h = transform(src.read_text(), p)
    out = Path("output") / f"{pre}_My_Snapshot"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "index.html").write_text(h)
    # Copy every local file the page references.
    for ref in set(re.findall(r'(?:src|href)="([^"#:?]+\.(?:jpg|jpeg|png|webp|svg|js|css|gif))"', h)):
        f = src_dir / ref
        if f.exists():
            (out / ref).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, out / ref)
    live_mss.write_redirects(out)
    print("  My Snapshot   ", out.resolve())
    return out


if __name__ == "__main__":
    build(sys.argv[1])
