"""Gimmicks vs. Successful Strategies -- a two-page PDF for each listing.

Casey, 9 Dec 2026: "Create a new PDF for each Listing that has the gimmicks
vs Successful Strategies, at the bottom this track record [the Track Record
band that sits behind the Pricing Strategy PDF], on back our sales with $ over
list. Either the homes over $1.5 or under $1.5 depending on the home."

Page 1: Casey's Gimmicks vs. Successful Strategies sheet, with The Casey Samson
Team Track Record band at the foot. Page 2: the CST sales over or under $1.5M
(templates/Luxury_Experience.html or Portfolio_Under_1_5M.html, the $1.5M
split decided by build_portal.show_luxury), with the dollars over list.

Usage: python3 gimmicks_pdf.py properties/X.json [more.json ...]
Writes output/<prefix>/<prefix>_Gimmicks_vs_Strategies.html and .pdf.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE / "templates"

ROWS = [
    ("Escalation Clauses", "The buyer&rsquo;s best friend.",
     "Highest and Best Offers", "The seller&rsquo;s best friend."),
    ("Pricing High", "Leaving wiggle room for negotiations.",
     "Strategic Pricing", "Launch at the first major buyer threshold below Customary Value and create upward bidding."),
    ("Selling As-Is", "Potentially leaving money on the table.",
     "Maximizing Value", "Make high-return improvements with contractors who can be paid at settlement."),
    ("Staging", "Relying on furniture and accessories.",
     "Home Preparation", "Declutter, paint, update hardware and lighting to create a transitional look."),
    ("Guaranteed Sales", "Focusing on a guaranteed transaction.",
     "First-Week Success", "Position the home to sell in the first week at top dollar."),
    ("More Eyeballs", "Claiming one price gets more eyeballs than another.",
     "Buyer Threshold Pricing", "Price at the threshold that attracts the largest pool of qualified buyers and creates competition."),
    ("Focusing on List Price", "Making the asking price the priority.",
     "Focusing on Strategy", "Implement a strategy designed to produce the highest sale price."),
    ("Private Marketing", "Limiting exposure to one company&rsquo;s buyers.",
     "Maximum Exposure", "Expose the home to the largest possible market."),
    ("Buying Listings", "Promising inflated prices to secure the listing.",
     "Proven Pricing Strategies", "Implement a strategy backed by a successful track record."),
    ("AI Pricing", "Relying on computer-generated valuations that cannot fully evaluate the home.",
     "Professional Realtor Pricing", "Authenticate value and develop a pricing strategy that works."),
]

# The Track Record band as Casey sent it (9 Dec 2026 screenshot).
TEAM = [("$296.9M", "CST 1 Year Production"), ("97%", "Success Rate"), ("6", "Avg Days on Market"),
        ("102.4%", "Of Original List Price"), ("80%", "Sold in the First 10 Days"), ("74%", "Sold Above List Price")]
AREA_LABEL = "Area&rsquo;s Top Team<br>Over $1M<br>Last 90 Days"
# Casey, 9 Dec 2026: the area's top team row recounted from MLS Bright (VA
# properties over $1M, that team's 36 listings): 6 of 36 sold or under contract
# within 10 days; 12 closed, 5 under contract, 11 cancelled/withdrawn/expired.
AREA = [("61%", "Success Rate"), ("51", "Avg Days on Market"), ("95.3%", "Of Original List Price"),
        ("17%", "Sold in the First 10 Days"), ("17%", "Sold Above List Price")]
AREA_SOURCE = "Source: MLS Bright, VA properties over $1M"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700&family=Lora:ital,wght@0,400;0,600;1,400&display=swap');
@page{size:Letter;margin:0}
*{box-sizing:border-box}
body{margin:0;font-family:Lora,Georgia,serif;color:#222;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.page{width:8.5in;height:11in;position:relative;overflow:hidden;page-break-after:always}
.page:last-child{page-break-after:auto}
.top{background:#1f1f1f;color:#fff;text-align:center;padding:20px 40px 18px;border-bottom:4px solid #A5813B}
.top .k{font:600 10px Lora,Georgia,serif;letter-spacing:.32em;color:#D9BF7C;margin:0 0 6px}
.top h1{font:700 30px 'Playfair Display',Georgia,serif;margin:0 0 6px}
.top .s{font:italic 13px Lora,Georgia,serif;margin:0;color:#eee}
table.gs{width:7.4in;margin:18px auto 0;border-collapse:collapse;font-size:11.2px;line-height:1.35}
table.gs th{font:700 10.5px Arial,Helvetica,sans-serif;letter-spacing:.03em;text-align:left;padding:8px 12px;color:#fff}
table.gs th.g{background:#1f1f1f} table.gs th.s{background:#A5813B}
table.gs td{vertical-align:top;padding:7px 12px;border-bottom:1px solid #e3ddd0;width:50%}
table.gs td.g{background:#f3f3f2} table.gs td.s{background:#f8f3e8}
table.gs b{display:block;font-weight:700;color:#111}
.trk{width:7.6in;margin:18px auto 0;text-align:center}
.trk h2{font:700 13px 'Playfair Display',Georgia,serif;letter-spacing:.28em;color:#8A6A2E;margin:0 0 9px;text-transform:uppercase}
.trk hr{border:0;border-top:1px solid #C9A24A;margin:0 0 10px}
.trk .row{display:grid;grid-template-columns:repeat(6,1fr);gap:2px;align-items:start}
.trk .c .n{display:block;font:700 27px/1 'Playfair Display',Georgia,serif;color:#8A6A2E}
.trk .row.a .c .n{color:#1a1714}
.trk .c .l{display:block;font:500 8.6px/1.25 Lora,Georgia,serif;letter-spacing:.12em;text-transform:uppercase;color:#555;margin-top:4px}
.trk .row.a{margin-top:10px}
.trk .lab{font:700 9.5px/1.35 Lora,Georgia,serif;letter-spacing:.1em;text-transform:uppercase;color:#8A6A2E;text-align:left;padding-left:8px}
.trk .src{font-size:9.5px;color:#666;margin-top:8px}
.tag{text-align:center;margin-top:12px}
.tag p{margin:0}.tag .b{font:700 15px 'Playfair Display',Georgia,serif;color:#111}.tag .i{font:italic 11px Lora,Georgia,serif;color:#444;margin-top:3px}
.p2 .top h1{font-size:26px}
table.sl{width:7.5in;margin:14px auto 0;border-collapse:collapse;font-size:10.2px}
table.sl th{font:700 9px Arial,Helvetica,sans-serif;letter-spacing:.05em;text-transform:uppercase;color:#8A6A2E;
  text-align:right;padding:5px 7px;border-bottom:2px solid #A5813B}
table.sl th:first-child,table.sl th:nth-child(2){text-align:left}
table.sl td{padding:3.4px 7px;border-bottom:1px solid #ece6d8;text-align:right;white-space:nowrap}
table.sl td:first-child,table.sl td:nth-child(2){text-align:left}
table.sl tr:nth-child(even) td{background:#faf7f0}
table.sl td.o{font-weight:700;color:#7a5c22}
table.sl td.z{color:#999}
.sum{display:flex;justify-content:center;gap:42px;margin:12px auto 0;text-align:center}
.sum .n{display:block;font:700 22px 'Playfair Display',Georgia,serif;color:#8A6A2E}
.sum .l{display:block;font-size:8.6px;letter-spacing:.12em;text-transform:uppercase;color:#555}
.foot{position:absolute;bottom:.32in;left:0;right:0;text-align:center;font-size:9.5px;color:#666}
"""


TRACK_PCT = 20   # percent of the Coming Soon price, each way


def track_span(cs):
    """How far from the Coming Soon price a sale's list price may be. Casey, 30 Dec 2026: "when pulling sales for
    track record go 20% higher then coming soon price and 20% higher", read as 20% below to 20% above. Replaces the
    29 Dec rule (all homes within $300K)."""
    return round(int(cs or 0) * TRACK_PCT / 100)


def range_words(cs):
    s = track_span(cs)
    return f"from ${cs - s:,} to ${cs + s:,}, within {TRACK_PCT}% of the ${cs:,} Coming Soon price"


def range_sales(p, cs):
    """(period, every CST sale, the ones in the home's range, track_span).
    Casey, 29 Dec 2026: "You have the entire track record" --
    both records, under and over $1.5M, by list price, highest first."""
    seen, rows, periods = set(), [], []
    for lux in (True, False):
        _, per, part = _sales(p, lux)
        periods.append(("$1.5M and above, " if lux else "under $1.5M, ")
                       + re.split(r"&mdash;|—", per)[-1].strip().rstrip("."))
        for r in part:
            r["lp"] = int(re.sub(r"[^\d]", "", r["orig"]) or 0)
            k = (r["addr"].lower(), r["sale"])
            if k not in seen:
                seen.add(k)
                rows.append(r)
    rows.sort(key=lambda r: -r["lp"])
    period = "CST sales: " + "; ".join(reversed(periods))
    return period, rows, [r for r in rows if abs(r["lp"] - int(cs or 0)) <= track_span(cs)]


def _sales(p, lux=None):
    import build_portal as bp
    lux = bp.show_luxury(p) if lux is None else lux
    src = TPL / ("Luxury_Experience.html" if lux else "Portfolio_Under_1_5M.html")
    raw = src.read_text(encoding="utf-8")
    sub = re.search(r'<p class="subtitle">(.*?)</p>', raw, re.S)
    body = re.search(r"<tbody>(.*?)</tbody>", raw, re.S).group(1)
    rows = []
    for r in re.findall(r"<tr>(.*?)</tr>", body, re.S):
        c = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) < 6:
            continue
        over = int(re.sub(r"[^\d-]", "", c[5].replace("$-", "-")) or 0)
        rows.append(dict(addr=c[0], city=c[1], dom=c[2], orig=c[3], sale=c[4], over=over))
    rows.sort(key=lambda x: -x["over"])
    title = "CST Homes Sold Over $1.5M" if lux else "CST Homes Sold Under $1.5M"
    period = re.sub(r"<[^>]+>", "", sub.group(1)) if sub else ""
    return title, period.replace("&mdash;", "&mdash;"), rows


def html(p):
    gs = "".join(f'<tr><td class="g"><b>{a}</b>{b}</td><td class="s"><b>{c}</b>{d}</td></tr>' for a, b, c, d in ROWS)
    team = "".join(f'<div class="c"><span class="n">{n}</span><span class="l">{l}</span></div>' for n, l in TEAM)
    area = (f'<div class="lab">{AREA_LABEL}</div>'
            + "".join(f'<div class="c"><span class="n">{n}</span><span class="l">{l}</span></div>' for n, l in AREA))
    title, period, rows = _sales(p)
    def money(v):
        return ("+$" if v > 0 else "&minus;$" if v < 0 else "$") + f"{abs(v):,}"
    sl = "".join(
        f'<tr><td>{r["addr"]}</td><td>{r["city"]}</td><td>{r["dom"]}</td><td>{r["orig"]}</td><td>{r["sale"]}</td>'
        f'<td class="{"o" if r["over"] > 0 else "z"}">{money(r["over"])}</td></tr>' for r in rows)
    over = [r for r in rows if r["over"] > 0]
    tot = sum(r["over"] for r in over)
    pct = round(len(over) / len(rows) * 100) if rows else 0
    avg = round(tot / len(over)) if over else 0
    addr = f'{p["address"]}, {p["city"]}'
    # Private label: the agent's name heads the sheet, powered by CST Pricing;
    # the track record and sales stay labeled CST (Casey, Nov 2026).
    import private_label as _pl
    _pl.resolve(p)
    plb = p.get("private_label") or {}
    brand = ((plb.get("team") or plb.get("name")) + " &middot; Powered by CST Pricing") if plb else "THE CASEY SAMSON TEAM"
    # A long record (41 sales under $1.5M) runs into the footer at full spacing.
    tight = ("table.sl{font-size:9.6px}table.sl td{padding:2.5px 7px}.sum{margin-top:8px}"
             if len(rows) > 36 else "")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Gimmicks vs. Successful Strategies &middot; {addr}</title>
<style>{CSS}{tight}</style></head><body>
<div class="page">
 <div class="top"><p class="k">{brand}</p><h1>Gimmicks vs. Successful Strategies</h1>
 <p class="s">Gimmicks secure listings. Winning strategies maximize the seller&rsquo;s return.</p></div>
 <table class="gs"><tr><th class="g">GIMMICKS &amp; BAD STRATEGIES</th><th class="s">SUCCESSFUL STRATEGIES</th></tr>{gs}</table>
 <div class="trk"><h2>The Casey Samson Team Track Record</h2><hr>
  <div class="row">{team}</div><div class="row a">{area}</div><div class="src">{AREA_SOURCE}</div></div>
 <div class="tag"><p class="b">Gimmicks Win Listings. Strategies Win for Sellers.</p>
 <p class="i">Markets Change. Winning Strategies Don&rsquo;t.</p></div>
</div>
<div class="page p2">
 <div class="top"><p class="k">THE CASEY SAMSON TEAM</p><h1>{title}</h1><p class="s">{period}</p></div>
 <div class="sum"><div><span class="n">{pct}%</span><span class="l">Sold over list price</span></div>
  <div><span class="n">+${tot:,}</span><span class="l">Over list, all sales</span></div>
  <div><span class="n">+${avg:,}</span><span class="l">Average over list</span></div></div>
 <table class="sl"><tr><th>Address</th><th>City</th><th>DOM</th><th>Original List</th><th>Sale Price</th><th>Over List</th></tr>{sl}</table>
 <div class="foot">The Casey Samson Team &middot; Samson Properties &middot; Source: MLS Bright</div>
</div></body></html>"""


def build(paths):
    return build_props([json.loads(Path(x).read_text()) for x in paths])


def build_props(props):
    import copy
    from playwright.sync_api import sync_playwright
    outs = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        for p in props:
            p = copy.deepcopy(p)
            pre = p["prefix"]
            d = HERE / "output" / pre
            d.mkdir(parents=True, exist_ok=True)
            f = d / f"{pre}_Gimmicks_vs_Strategies.html"
            f.write_text(html(p), encoding="utf-8")
            pg.goto(f.as_uri())
            pg.wait_for_timeout(1500)
            pdf = f.with_suffix(".pdf")
            pg.pdf(path=str(pdf), format="Letter", print_background=True,
                   margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            outs.append(pdf)
            print("  Gimmicks vs Strategies", pdf)
        b.close()
    return outs


if __name__ == "__main__":
    build(sys.argv[1:])
