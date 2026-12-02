"""Casey, 2 Dec 2026: "Save the road map as a full Roadmap ... we are going to
keep the guide, but [take] this out of the Roadmap display":
  - the gauges over the Comparable Sales (the map and the list stay);
  - the "Price Authenticated by CST Pricing Team" heading, its guide link and
    the Built / SF / Assessment / Customary line;
  - Current Market Conditions (the Market Filter section) is folded behind a
    link that opens it -- there if wanted, not in the way.
The whole page is kept as <prefix>_Full_Roadmap.html, linked from the slim one.
Runs last, after the guides are built from the full page."""
import re
from pathlib import Path


def _drop_div(h, start):
    """Remove the <div ...> element that starts at index start (balanced)."""
    i, depth = start, 0
    for m in re.finditer(r"<div\b|</div>", h[start:]):
        if m.group(0) == "</div>":
            depth -= 1
            if depth == 0:
                return h[:start] + h[start + m.end():]
        else:
            depth += 1
    return h


def slim(h, full_name):
    if "<!--SLIM-->" in h:
        return h
    # 1. the gauges over the comparable sales
    i = h.find('<div class="sold-g">')
    if i >= 0:
        h = _drop_div(h, i)
    # 2. the Price Authenticated heading, its guide link and the stats line
    h = re.sub(r'<h2 class="section-title" id="s-price-authenticated">.*?</h2>\s*'
               r'(?:<div class="glink-row"[^>]*>.*?</div>\s*)?'
               r'(?:<p class="section-sub">[^<]*</p>\s*)?',
               '<span id="s-price-authenticated"></span>\n', h, count=1, flags=re.S)
    # 3. Current Market Conditions folded behind a link
    m = re.search(r'(<h2 class="section-title" id="s-market-filter">.*?</h2>)', h, re.S)
    if m:
        sec_end = h.find("</section>", m.end())
        body_start = m.end()
        # keep the heading; fold the rest of the section's wrap
        wrap_end = h.rfind("</div>", body_start, sec_end)
        inner = h[body_start:wrap_end]
        fold = ('<details class="mf-fold"><summary>Show Current Market Conditions</summary>'
                + inner + '</details>\n'
                '<style>.mf-fold>summary{list-style:none;cursor:pointer;text-align:center;'
                'font:700 16px Georgia,serif;color:#1F2A44;margin:6px auto 4px;width:max-content;'
                'border-bottom:2px solid #B8902F;padding-bottom:2px}'
                '.mf-fold>summary::-webkit-details-marker{display:none}'
                '.mf-fold>summary::after{content:" \\25BE"}'
                '.mf-fold[open]>summary::after{content:" \\25B4"}'
                '.mf-fold[open]>summary{margin-bottom:18px}'
                '@media print{.mf-fold>summary{display:none}}</style>\n'
                '<script>document.querySelectorAll(".mf-fold").forEach(function(d){'
                'd.addEventListener("toggle",function(){setTimeout(function(){'
                'window.dispatchEvent(new Event("resize"));},60);});});'
                'window.addEventListener("beforeprint",function(){document.querySelectorAll(".mf-fold")'
                '.forEach(function(d){d.open=true;});});</script>\n')
        h = h[:body_start] + fold + h[wrap_end:]
    # 4. a link to the full Roadmap, over the closing motto
    link = ('<!--SLIM--><div style="text-align:center;margin:22px 0 6px;">'
            f'<a href="{full_name}" style="font:700 15px Georgia,serif;color:#1F2A44;'
            'text-decoration:none;border-bottom:2px solid #B8902F;padding-bottom:2px;">'
            'View the Full Roadmap &rarr;</a></div>\n')
    j = h.find('<div class="motto"')
    h = (h[:j] + link + h[j:]) if j >= 0 else h.replace("</body>", link + "</body>", 1)
    return h


def apply(p, out):
    out = Path(out)
    if p.get("full_roadmap_only"):
        return None
    pre = p["prefix"]
    rm = out / f"{pre}_Roadmap.html"
    if not rm.exists():
        return None
    h = rm.read_text(encoding="utf-8")
    full = out / f"{pre}_Full_Roadmap.html"
    if "<!--SLIM-->" not in h:
        full.write_text(h, encoding="utf-8")
    s = slim(h, full.name)
    rm.write_text(s, encoding="utf-8")
    idx = out / "index.html"
    if idx.exists() and 'class="rm-hero"' in idx.read_text(encoding="utf-8", errors="ignore"):
        idx.write_text(s, encoding="utf-8")
    return full.name
