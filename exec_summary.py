"""Roadmap Executive Summary: a second view of the Seller Roadmap.

Casey, 21 Dec 2026: "We are going to add an executive Summary to Road map.
On the roadmap it will have 2 selection at the top: Detailed Roadmap and
Executive Summary. Start with Abbreviated Header Roadmap Executive Summary
on address for Seller. [Picture] of the home upper right. 4 sections:
The window with Market i.e. Vienna Family Market and Address Micro Market
that comes from PM. Section 2 is Authenticated Values; under those Values
it says Professional Realtor determines position based on Condition,
Upgrades and Lot. Next Section is Moving the Needle between Dated Value and
Premium Value. Next Section is Pricing Strategy right off the Detailed
Road Map. This must be printable on two pages."

The Two Windows section follows Casey's Vienna Family Market card (same
day): "Contracts in First 30 Days" and "Consequences of Missing the
Window", each with the home's MSS market (left, navy) beside the home's
micro market (right, gold), and the missed-window line under them.

The micro market is the MLS pull behind the home's pricing model (the
property's "market_pull", the same file the Local Market Snapshot and the %
of assessment fallback read), the subject itself left out:
  Last 30        = of the homes listed in the 30 days before the pull's latest
                   date, the share under contract (Casey, 21 Dec: the micro
                   market must be smaller than the local market, so it is
                   counted the way the MSS counts its Last 30); their
                   average DOM and price (sale, else list) / assessment.
  Success Rate   = homes that reached a contract, out of those that did or
                   withdrew / expired / cancelled (actives still undecided);
                   Avg. DOM and % of assessment of every home that missed
                   the window (no contract within 30 days).

Authenticated Values and the Pricing Strategy are lifted from the finished
Detailed Roadmap, so the two views never disagree. The summary is built
after slim_roadmap (last step of build_portal) and re-runs cleanly.

On for every new listing (Casey, 21 Dec 2026: "all new roadmaps should have
executive summary like sample and Buyer Summary"). Recoveries are off unless
"exec_summary": true (or a dict: {"prepared_for": "John and Mary"}); there
section 4 is the CST Recovery Plan (Step One and the three outcomes) in place
of the Pricing Strategy (Casey, 22 Dec 2026, the sample Recovery Roadmap).
"exec_summary": false turns it off. A home with no MLS pull reads its micro
market from the worksheet's own rows (_sheet_micro).
"""
import csv
import market_freeze
import html as _html
import json
import re
from pathlib import Path

import roadmap_story as rs
import state_market

HERE = Path(__file__).resolve().parent
ES_RE = re.compile(r"<!--ES-->.*?<!--/ES-->\s*", re.S)


def wanted(p):
    if "exec_summary" in p:
        return bool(p["exec_summary"])
    return new_listing(p)


def new_listing(p):
    return not (p.get("recovery") or p.get("listing_status") in ("recovery", "sold", "pending"))


def pl_block(p, block):
    """Private-label branding on a summary block: the summaries are added after
    private_label has gone over the pages."""
    if not p.get("private_label"):
        return block
    import private_label as pl
    q = pl.resolve(dict(p))
    # CST's own private-label line keeps CST's name.
    block = block.replace("The Casey Samson Team creates Private Label", "The Casey&#32;Samson Team creates Private Label")
    return pl.apply(block, q["private_label"])[0]


def _e(s):
    return _html.escape(str(s))


def _num(v):
    return float(re.sub(r"[^0-9.]", "", str(v or "")) or 0)


def _money(n):
    return f"${round(n):,}"


# ------------------------------------------------------------ micro market
CONTRACT = {"CLS", "A/C", "PND"}
FAILED = {"WTH", "EXP", "CNL"}


def _pull_rows(p):
    named = p.get("market_pull") or (p.get("local_snapshot") or {}).get("pull")
    cands = [HERE / named] if named else [HERE / "market_pulls" / f"{p.get('prefix')}{x}" for x in (".txt", ".csv")]
    pth = next((c for c in cands if c.exists()), None)
    if not pth:
        return []
    with open(pth, encoding="utf-8", errors="ignore") as fh:
        return list(csv.DictReader(fh, delimiter="\t" if pth.suffix in (".txt", ".tsv") else ","))


# Close Date is left out: a pending home carries its scheduled (future) closing.
DATE_COLS = ("Listing Entry Date", "Agreement of Sale/Signed Lease Date", "Off Market Date")


def _date(v):
    import datetime as _dt
    for fmt in ("%m/%d/%Y", "%m/%d/%y"):
        try:
            return _dt.datetime.strptime(str(v or "").strip(), fmt).date()
        except ValueError:
            pass
    return None


def _key(addr):
    w = re.sub(r"[^a-z0-9 ]", "", str(addr or "").lower()).split()
    return " ".join(w[:2])


SHEET_ST = {"active": "ACT", "active under contract": "A/C", "contingent": "A/C", "pending": "PND",
            "withdrawn": "WTH", "expired": "EXP", "cancelled": "CNL", "temp off": "T/O"}
# MLS codes too: "model_unsold" rows carry EXP / CNL (1108 Themis, 25 Dec 2026).
SHEET_ST.update({v.lower(): v for v in list(SHEET_ST.values()) + ["CLS"]})


def _sheet_micro(p):
    """Micro market from the pricing worksheet's rows, for a home with no MLS
    pull: the closed comps and the worksheet's competition. The worksheet has
    no listing dates, so the first figure is the share of its homes that went
    under contract within 30 days. Competition marked "from": "mss" came from
    the market page, not the worksheet, and is left out."""
    c = p.get("comps") or {}
    hs = []
    for r in c.get("rows") or []:
        dom = (c.get("dom") or {}).get(r[0])
        if dom is not None:
            hs.append(("CLS", dom, r[5] / r[4] if r[4] and r[5] else None))
    for x in (p.get("competition") or []) + (p.get("model_unsold") or []):
        st = SHEET_ST.get(str(x.get("status") or "").lower())
        if st and x.get("from") != "mss" and x.get("dom") is not None:
            a, lp = x.get("assessment"), x.get("list")
            hs.append((st, x["dom"], lp / a if a and lp else None))
    if len(hs) < 2:
        return None
    win = [h for h in hs if h[0] in CONTRACT and h[1] <= 30]
    miss = [h for h in hs if h not in win]
    won = [h for h in hs if h[0] in CONTRACT]
    decided = won + [h for h in hs if h[0] in FAILED]
    avg = lambda xs: round(sum(xs) / len(xs)) if xs else None
    oas = lambda g: [100 * h[2] for h in g if h[2] and 0.5 <= h[2] <= 2]
    out = {"sheet": True, "n": len(hs), "new_n": len(hs), "win_n": len(win), "win_pct": round(100 * len(win) / len(hs)),
           "win_dom": avg([h[1] for h in win]), "win_oa": avg(oas(win)), "win_oa_n": len(oas(win)),
           "sr": round(100 * len(won) / len(decided)) if decided else None, "sr_n": len(won), "sr_of": len(decided),
           "miss_n": len(miss), "miss_dom": avg([h[1] for h in miss]), "miss_oa": avg(oas(miss)), "miss_oa_n": len(oas(miss))}
    es = p.get("exec_summary") if isinstance(p.get("exec_summary"), dict) else {}
    out.update(es.get("micro_override") or {})
    return out


def micro_figures(p):
    """Micro market figures from the home's MLS pull (else its worksheet), or None."""
    rows = _pull_rows(p)
    if not rows:
        return _sheet_micro(p)
    subj = _key(p.get("hero_address") or p.get("address"))
    homes = {}
    for r in rows:
        st = str(r.get("Status") or "").strip().upper()
        k = _key(r.get("Address"))
        if not k or k == subj:
            continue
        # A home listed twice (cancelled, then relisted and sold) counts
        # once, by its contract when it reached one.
        if k in homes and homes[k]["st"] in CONTRACT:
            continue
        dom = r.get("DOM")
        try:
            dom = int(float(dom))
        except (TypeError, ValueError):
            continue
        a = _num(r.get("Tax Assessed Value"))
        v = (_num(r.get("Close Price")) if st == "CLS" else 0) or _num(r.get("List Price"))
        homes[k] = {"st": st, "dom": dom, "oa": (v / a if a and v and 0.5 <= v / a <= 2 else None),
                    "listed": _date(r.get("Listing Entry Date"))}
    hs = list(homes.values())
    if not hs:
        return None
    # Casey, 21 Dec 2026: "The micro market should be smaller than the
    # Local Market" -- the micro Last 30 counts what the market's does: the
    # homes listed in the last 30 days (of the pull) and how many of those
    # are under contract, not every home in the pull.
    ref = max((d for r in rows for d in (_date(r.get(c)) for c in DATE_COLS) if d), default=None)
    new = [h for h in hs if ref and h["listed"] and 0 <= (ref - h["listed"]).days <= 30]
    win = [h for h in new if h["st"] in CONTRACT]
    miss = [h for h in hs if not (h["st"] in CONTRACT and h["dom"] <= 30)]
    won = [h for h in hs if h["st"] in CONTRACT]
    decided = won + [h for h in hs if h["st"] in FAILED]
    avg = lambda xs: round(sum(xs) / len(xs)) if xs else None
    oa = lambda g: avg([100 * h["oa"] for h in g if h["oa"]])
    out = {
        "n": len(hs), "new_n": len(new),
        "win_pct": round(100 * len(win) / len(new)) if new else None, "win_n": len(win),
        "win_dom": avg([h["dom"] for h in win]), "win_oa": oa(win),
        "sr": round(100 * len(won) / len(decided)) if decided else None,
        "sr_n": len(won), "sr_of": len(decided),
        "miss_dom": avg([h["dom"] for h in miss]), "miss_oa": oa(miss),
        "miss_n": len(miss),
        "win_oa_n": len([h for h in win if h["oa"]]), "miss_oa_n": len([h for h in miss if h["oa"]]),
    }
    # Casey, 21 Dec 2026: "for the purpose of the Sample use 4 DOM on 30 day
    # contracts and 96 on missed window" -- hard-wired figures, set in the
    # property file as "exec_summary": {"micro_override": {"win_dom": 4, "miss_dom": 96}}.
    es = p.get("exec_summary") if isinstance(p.get("exec_summary"), dict) else {}
    out.update(es.get("micro_override") or {})
    return out


def _market_counts(p):
    """("2 of 6", "28 out of 44") behind the market's Last 30 and Success Rate."""
    last30 = sr = None
    raw = rs.market_raw(p)
    if raw:
        d = (rs.mw._card(raw, "New Listings Under Contract")[1] or "")
        m = re.match(r"\s*(\d+)\s+of\s+(\d+)", d)
        if m:
            last30 = f"{m.group(1)} out of {m.group(2)}"
        elif rs.none_listed(p):
            last30 = "none listed"
    try:
        c = json.loads((market_freeze.src("market_cache.json")).read_text())
        read = (((c.get(((p.get("market") or {}).get("slug") or "")) or {}).get("conditions") or {}).get("read") or "")
        m = re.search(r"(\d+)\s+of the last\s+(\d+)", read)
        if m:
            sr = f"{int(m.group(2)) - int(m.group(1))} out of {m.group(2)}"
    except Exception:
        pass
    return last30, sr


def missed_line(p, info, fig, micro):
    """Casey, 21 Dec 2026: the "homes that miss the 30 day selling window"
    line uses the Micro Market stats "unless there is less than 2, then use
    Market" -- each figure falls back to the market when its micro group has
    fewer than 2 homes. Same arithmetic as roadmap_story.missed_window:
    times = DOM missed / DOM in window, less = % of assessment gap,
    chance = 100% minus Success Rate."""
    base = rs.missed_window(p, info, fig) or (None, None, None)
    m = micro or {}
    ok = lambda *ns: all((x or 0) >= 2 for x in ns)
    used = False
    t, l, w = base
    if ok(m.get("win_n"), m.get("miss_n")) and m.get("win_dom") and m.get("miss_dom"):
        t, used = round(m["miss_dom"] / m["win_dom"]), True
    if ok(m.get("win_oa_n"), m.get("miss_oa_n")) and m.get("win_oa") is not None and m.get("miss_oa") is not None:
        l, used = m["win_oa"] - m["miss_oa"], True
    if ok(m.get("sr_of")) and m.get("sr") is not None:
        w, used = 100 - m["sr"], True
    if t is None or w is None or t < 2 or not 0 < w <= 100 or (
            l <= 0 if l is not None else info.get("kind") != "New Home"):
        return rs.facts_only(p, info, fig, "es-mw")
    kind = info.get("kind", "Home").lower() + "s"
    who = (f"{p.get('hero_address') or p.get('address')} micro market {kind}" if used
           else f"{info['town']} {kind}")
    who = who[0].upper() + who[1:]
    # The fact first (Casey, 21 Dec): the micro market's Last 30 when the
    # line speaks for the micro market and it has 2+ new listings, else the market's.
    if used and not m.get("sheet") and m.get("win_pct") is not None and (m.get("new_n") or 0) >= 2:
        fact, who = rs.window_fact(m["win_pct"], who), "Those"
    else:
        seg = (info.get("seg") or "").lower()
        fact = rs.last30_fact(p, fig, f"{info['town']} {seg + ' ' if seg else ''}{kind}")
        fact = fact and fact + rs.ninety_fact(p, kind)
    return (f'<p class="es-mw">{fact}{_e(who)} that miss the 30 day selling window take {_e(t)} times longer '
            f'to sell{rs.less_text(l)} and have {rs.an(w)} {_e(w)}% chance of withdrawing.</p>')


# ------------------------------------------------------------ the sections
def _fig(val, unit, label, count=None):
    v = "&ndash;" if val is None else f"{_e(val)}{unit}"
    c = f"<em>{_e(count)}</em>" if count else "<em>&nbsp;</em>"
    return f'<div class="es-f"><strong>{v}</strong><span>{_e(label)}</span>{c}</div>'


def _box(title, figs, gold=False):
    _two = f' style="grid-template-columns:repeat({len(figs)},1fr)"' if len(figs) != 3 else ""
    return (f'<div class="es-box{" gold" if gold else ""}"><h4>{_e(title)}</h4>'
            f'<div class="es-figs"{_two}>{"".join(figs)}</div></div>')


def boxes_html(p):
    """The market line and the two pairs of boxes on their own, for the Detailed Roadmap."""
    return re.search(r'(?:<!--UCM-->|<h3 class="es-rt">).*</div>(?=\n<!--WW-->)', windows_html(p, True), re.S)[0]


def windows_html(p, mark=False):
    fig, info = rs.market_figures(p)
    if not info:
        return ""
    nh = rs.new_home_market(p)
    if nh:
        # Casey, 22 Dec 2026: new homes show % under contract (active and
        # pending), DOM, Success Rate and PPSF, not the two windows.
        cnt = lambda a, b: f"{a} out of {b}" if a is not None and b else None
        figs = [_fig(nh["uc"], "%", "Under Contract", cnt(nh["uc_n"], nh["total"])),
                _fig(nh["dom"], "", "Avg. DOM"),
                _fig(nh["sr"], "%", "Success Rate", cnt(nh["sr_n"], nh["sr_of"]))]
        if nh["ppsf"]:
            figs.append(_fig(f"${nh['ppsf']:,}", "", "Avg. List PPSF", f"{nh['ppsf_n']} active and pending"))
        date = f'<em class="es-wk">week of {_e(info["date"])}</em>' if info.get("date") else ""
        return f"""<section class="es-sec es-win"><div class="es-sh"><span>1</span>Market Stats from CSTSnapshot.com{date}</div>
<div class="es-pair one" style="grid-template-columns:1fr;max-width:none">{_box(f"{info['town']} New Home Market", figs)}</div>
<p class="es-mw">{_e(rs.new_home_line(p, info, nh))}</p>
</section>"""
    kind = info.get("kind", "Home")
    seg = info.get("seg")
    mname = f"{info['town']} {seg + ' ' if seg else ''}{kind + ' ' if kind != 'Home' else ''}Market"
    addr = p.get("hero_address") or p.get("address")
    # Casey, 28 Dec 2026: "Remove Micro markets until I iron them out. Go back
    # to VA compared to Aldie Family." Virginia sits beside the home's market;
    # micro markets show only on a property with "exec_summary": {"micro": true}.
    es = p.get("exec_summary") if isinstance(p.get("exec_summary"), dict) else {}
    micro = micro_figures(p) if es.get("micro") is True else None
    l30, src = _market_counts(p)
    sr = rs._success_rate(p)
    n = rs.missed_count(p)   # Success Rate of the homes that missed the window (Casey, 29 Dec 2026)
    if n:
        sr, src = 100 - round(100 * n[0] / n[1]), f"{n[1] - n[0]} out of {n[1]}"
    # Casey, 30 Dec 2026: "No listings and 8DOM doesn't make sense. so add last 90 under Dom and % of
    # assessment start with Hunters crest" -- those two are homes sold inside 30 days, over the last 90.
    d90 = "Last 90 days" if p.get("window_last90") else None
    mk1 = _box(mname, [_fig(fig.get("contracts"), "%", "Last 30", l30), _fig(fig.get("dom_uc"), "", "Avg. DOM", d90),
                       *([_fig(fig.get("oa_uc"), "%", "% of Assess", d90)] if fig.get("oa_uc") is not None or kind != "New Home" else [])])
    mk2 = _box(mname, [_fig(sr, "%", "Success Rate", src), _fig(fig.get("dom_rest"), "", "Avg. DOM"),
                       *([_fig(fig.get("oa_rest"), "%", "% of Assess")] if fig.get("oa_rest") is not None or kind != "New Home" else [])])
    mi1 = mi2 = ""
    mname2 = f"{addr} Micro Market"
    if micro:
        mi1 = _box(mname2, [_fig(micro["win_pct"], "%", "First 30" if micro.get("sheet") else "Last 30", f"{micro['win_n']} out of {micro['new_n']}" if micro["new_n"] else None),
                            _fig(micro["win_dom"], "", "Avg. DOM"), _fig(micro["win_oa"], "%", "% of Assess")], gold=True)
        mi2 = _box(mname2, [_fig(micro["sr"], "%", "Success Rate",
                                 f"{micro['sr_n']} out of {micro['sr_of']}" if micro["sr_of"] else None),
                            _fig(micro["miss_dom"], "", "Avg. DOM"), _fig(micro["miss_oa"], "%", "% of Assess")], gold=True)
    va = None if micro else state_market.figures(info)
    if va and (p.get("story_figures") or {}).get("state_oa"):   # the Sample: Casey's typical figures, 31 Dec 2026
        va = {**va, **dict(zip(("oa_uc", "oa_rest"), p["story_figures"]["state_oa"]))}
    if va:   # state first, then the home's market, as on the MSS front page
        vname = f"Virginia {seg} {kind + ' ' if kind != 'Home' else ''}Market"
        mi1 = mk1.replace('class="es-box"', 'class="es-box gold"', 1)
        mi2 = mk2.replace('class="es-box"', 'class="es-box gold"', 1)
        mk1 = _box(vname, [_fig(va["contracts"], "%", "Last 30", f"{va['won']} out of {va['new']}" if va["new"] else None),
                           _fig(va["dom_uc"], "", "Avg. DOM", d90), _fig(va["oa_uc"], "%", "% of Assess", d90)])
        vsr, vn = va["sr"], None
        if n and va.get("missed"):
            vsr = 100 - round(100 * va["withdrew"] / va["missed"])
            vn = f"{va['missed'] - va['withdrew']} out of {va['missed']}"
        mk2 = _box(vname, [_fig(vsr, "%", "Success Rate", vn), _fig(va["dom_rest"], "", "Avg. DOM"),
                           _fig(va["oa_rest"], "%", "% of Assess")])
    line = missed_line(p, info, fig, micro)
    if rs.words_on(p):   # Casey, 31 Dec 2026
        line = rs.window_words(p, fig)
    if line:   # Casey, 27 Dec 2026: the Competition Summary sits under this line
        line += rs.competition_summary(p, "es-mw")
    date = f'<em class="es-wk">week of {_e(info["date"])}</em>' if info.get("date") else ""
    # Casey, 21 Dec 2026: the source note "can be pulled" (it is on the Detailed Roadmap).
    one = "" if micro or va else " one"
    return f"""<section class="es-sec es-win"><div class="es-sh"><span>1</span>Market Stats from CSTSnapshot.com{date}</div>
{state_market.es_line(p)}<h3 class="es-rt">Contracts in First 30 Days</h3>
<div class="es-pair{one}">{mk1}{mi1}</div>
<h3 class="es-rt">Consequences of Missing the Window</h3>
<div class="es-pair{one}">{mk2}{mi2}</div>
{"<!--WW-->" if mark else ""}{line}
</section>"""


def _slice(h, start_pat, end_pat):
    m = re.search(start_pat, h, re.S)
    if not m:
        return ""
    e = re.compile(end_pat, re.S).search(h, m.end())
    return h[m.start():e.start()] if e else ""


def _unid(s):
    # The lifted copies must not repeat the Detailed Roadmap's ids.
    return re.sub(r'\sid="([^"]+)"', r' data-es-id="\1"', s)


VALS_END = r'</div>\s*<div class="sold-under"|</div>\s*<details|</div>\s*<div style="height:44px">'


def evaluator_note(p):
    """Casey, 28 Dec 2026 (26110 Jawaher): under Authenticated Values, "in bold
    intalics "Evaluator Notes"" and the home's own text. Only on a property
    with "evaluator_notes"; for the seller, so never on the Buyer Portal."""
    t = p.get("evaluator_notes")
    return pm_alert(p) + ("" if not t else f'<p class="ev-note" style="margin:18px auto 0;text-align:center;font-size:16px;line-height:1.5">'
            f'<b><i>Evaluator Notes:</i></b> {_e(t)}</p>')


def pm_alert(p):
    """The pricing worksheet's Alerts line, under Authenticated Values. Casey, 30 Dec 2026 (9211 Zachary): "alert I
    had in roadmap about pipestem and road noise needs to appear under or over Authenticated value". "pm_alert" on
    the property states the facts, no dollar effect; for the seller, so never on the Buyer Portal. Nothing to do
    with the Competition Alert, which is on hold."""
    t = p.get("pm_alert")
    return (f'<p class="ev-note" data-pm-alert="1" style="margin:18px auto 0;max-width:640px;padding:10px 16px;border:2px solid #9E1B1B;'
            f'text-align:center;font-size:16px;line-height:1.5;color:#142736"><b style="color:#9E1B1B">Alert:</b> {_e(t)}</p>') if t else ""


def add_evaluator_note(p, h):
    """The note under the value cards on the Detailed Roadmap."""
    h = re.sub(r'<p class="ev-note".*?</p>', "", h, flags=re.S)
    m = re.search(r'<div class="values-grid"[^>]*>', h)
    e = m and evaluator_note(p) and re.compile(VALS_END, re.S).search(h, m.end())
    k = e and e.start() + len("</div>")
    if m and evaluator_note(p):            # the end of the value cards, whatever follows them (the PDF's page too)
        depth = 0
        for t in re.finditer(r"<(/?)div\b", h[m.start():]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                e, k = t, h.index(">", m.start() + t.start()) + 1
                break
    return h[:k] + evaluator_note(p) + h[k:] if e else h


def values_html(p, h):
    grid = _slice(h, r'<div class="values-grid" id="s-css-values-grid">', VALS_END)
    if not grid:
        return ""
    return f"""<section class="es-sec es-vals"><div class="es-sh"><span>2</span>Pricing Authentication by CST Pricing LLC</div>
{_unid(grid)}</div>
{evaluator_note(p)}<p class="es-pos">Professional Realtor determines position based on Condition, Upgrades and Lot.</p>
</section>"""


# Items kept per list: Presentation, Buyer Confidence, What Buyers Discount For.
# Casey, 21 Dec 2026 (later): full up lists, and the down list "cut at
# level" -- it stops where the up columns end (no "See More" line).
NEEDLE_KEEP = (99, 99, 6)


def _short_lists(frame):
    n = iter(NEEDLE_KEEP)

    def cut(m):
        keep = next(n, None)
        lis = re.findall(r"<li>.*?</li>", m.group(2), re.S)
        if keep is None or len(lis) <= keep:
            return m.group(0)
        return m.group(1) + "\n".join(lis[:keep]) + m.group(3)
    return re.sub(r"(<ul[^>]*>)(.*?)(</ul>)", cut, frame, flags=re.S)


def pricing_third(p):
    """Casey, 1 Jan 2027: "In exec summary move pricing strategy (4 now 3) under authenticated value that makes moving the
    needle #4". The Sample first; the other homes wait for Casey's word."""
    return bool(p.get("pricing_third", False))


def needle_html(p, h):
    v = p.get("values") or {}
    lo, mid, hi = v.get("dated"), v.get("customary"), v.get("premium")
    # Casey, 21 Dec 2026: "stop list at the point I cut and add see more on
    # detail" -- the first items of each needle list, then the link to the
    # whole lists on the Detailed Roadmap.
    # Casey, 21 Dec 2026 (later): "bring back full move the needle
    # selections" -- the whole lists, no "See More" line (_short_lists kept
    # for when space is short again).
    frame = _short_lists(_slice(h, r'<div class="needle-frame">', r'<p class="needle-note">'))
    if not (lo and hi and hi > lo):
        return ""
    pos = 50 if not mid else max(4, min(96, round(100 * (mid - lo) / (hi - lo))))
    bar = f"""<div class="es-needle">
<div class="es-nend l"><small>Dated Value</small><b>{_money(lo)}</b></div>
<div class="es-ntrack"><div class="es-nbar"></div><div class="es-nmark" style="left:{pos}%"><i></i><small>Customary {_money(mid)}</small></div>
<div class="es-ngap">{_money(hi - lo)} between Dated and Premium</div></div>
<div class="es-nend r"><small>Premium Value</small><b>{_money(hi)}</b></div></div>"""
    return f"""<section class="es-sec es-ndl"><div class="es-sh"><span>{4 if pricing_third(p) else 3}</span>Moving the Needle</div>
<p class="es-lede">Preparing the home can return 7 to 10 times the investment.</p>
{bar}
{_unid(frame)}
</section>"""


def _recovery_line(p, s):
    """The recovery's best-way pair (its own worksheet pair, already on the
    plan), in the summary's wording (Casey, 21 Dec 2026)."""
    m = re.search(r"The best way to get (\$[\d.,]+[MK]), or more, is to ask (\$[\d.,]+[MK])", s)
    if not m:
        return s
    a, b = m.groups()
    return re.sub(r'(<div class="want-ask"[^>]*>).*?(</div>)',
                  lambda x: (f"{x.group(1)}If you want {a}, ask for {b}.<br>"
                             f"If you want {b}, ask {a}.{x.group(2)}"), s, count=1, flags=re.S)


def pricing_html(p, h):
    s = _slice(h, r'<h2 class="section-title" id="s-cst-pricing-strategy">', r"</div></section>")
    if not s:
        return ""
    s = re.sub(r'<h2 class="section-title"[^>]*>.*?</h2>', "", s, count=1, flags=re.S)
    # Casey, 21 Dec 2026: the summary's best-way line is "the best way to
    # get <Preview> is ask <Coming Soon>" (Sample: $2.3M / $2.15M).
    # Casey, 21 Dec 2026: no "See how our homes listed near ... actually
    # sold" link here (it went over two pages).
    s = re.sub(r'<p class="tr-jump".*?</p>', "", s, count=1, flags=re.S)
    # The SOLD box over the best-way lines stays on the Detailed Roadmap; the summary has its own line.
    s = re.sub(r'<div class="sold-under".*?</div></div></div>', "", s, count=1, flags=re.S)
    # Casey, 21 Dec 2026: "Pull out Step 1" -- the STEP ONE eyebrow over
    # the Preview box.
    # A recovery keeps it: Step One is the plan's first move (Drop the price).
    rec = p.get("listing_status") == "recovery"
    if rec:
        s = _recovery_line(p, s)
        # The eyebrow rides inside the headline so the box's sizes still hold.
        s = re.sub(r'<div style="[^"]*">Step One</div>\s*(<div style="[^"]*">)',
                   r'\1<small class="es-one">Step One</small>', s, count=1)
        s = s.replace("<br>and go Temp Off", " <br>and go Temp Off", 1)
    else:
        s = re.sub(r'<div style="[^"]*">Step One</div>', "", s, count=1)
    pv = re.search(r"Preview the home at \$([\d,]+)", s)
    cs = re.search(r"Go Coming Soon at \$([\d,]+)", s)
    if pv and cs:
        k = rs.short_money
        a, b = int(pv.group(1).replace(",", "")), int(cs.group(1).replace(",", ""))
        fb = re.search(r"Go live at \$([\d,]+)", s)
        if a == b and fb:   # Preview = Coming Soon: the ask is the Fall Back
            b = int(fb.group(1).replace(",", ""))
        # Casey, 21 Dec 2026: "finish the saying If you want $2.3, ask for
        # $2.15. If you want $2.15 ask $2.3."
        # "if_you_want_lines": Casey's own pair for this saying only (200
        # Tapawingo, 27 Dec 2026: "if you want $1.3, ask 1.25").
        lines = (p.get("if_you_want_lines") or p.get("best_way_lines")
                 or [f"If you want {k(a)}, ask for {k(b)}.", f"If you want {k(b)}, ask {k(a)}."])
        s = re.sub(r'(<div class="want-ask"[^>]*>).*?(</div>)',
                   lambda m: m.group(1) + "<br>".join(lines) + m.group(2), s, count=1, flags=re.S)
        # The proof above it (Casey, 31 Dec 2026: "move Sold for 2.3 under
        # pricing strategy and over if you want statements") is the property's own words (Sample: "This home
        # was listed at $2.15M and sold for $2.3M in the first weekend ..."),
        # "exec_summary": {"best_way_example": "..."}; none when unset.
        es = p.get("exec_summary") if isinstance(p.get("exec_summary"), dict) else {}
        ex = es.get("best_way_example")
        # Casey, 26 Dec 2026 (6032 Erinblair): "Remove saying if you want" --
        # "hide_if_you_want": true on the property drops the lines here and in
        # the Roadmap guide.
        if p.get("hide_if_you_want"):
            s = re.sub(r'<div class="want-ask"[^>]*>.*?</div>', "", s, count=1, flags=re.S)
        if ex:
            s = re.sub(r'(<div class="want-ask"[^>]*>.*?</div>)',
                       lambda m: f'<p class="es-ex">{_e(ex)}</p>' + m.group(1), s, count=1, flags=re.S)
    # Casey, 21 Dec 2026: "Pull this too" -- the "After a thoughtful review
    # ..." intro stays on the Detailed Roadmap only.
    s = re.sub(r'<p class="section-sub"[^>]*>\s*After a thoughtful review.*?</p>', "", s, count=1, flags=re.S)
    return f"""<section class="es-sec es-ps{' es-rec' if rec else ''}"><div class="es-sh"><span>{3 if pricing_third(p) else 4}</span>{"CST Recovery Plan" if rec else "CST Roadmap Pricing Strategy"}</div>
{_unid(s)}
</section>"""


# ------------------------------------------------------------ track record
# Casey, 21 Dec 2026: "On the bottom have CST Roadmap Track record and create
# page with summary that you show everywhere, the first page Homes under
# $1.5, second page Homes over $1.5 ... this takes the place of document
# Seller Pricing Summary". The band is the Roadmap's track record row; the
# two pages are the team's sales records (templates/Portfolio_Under_1_5M.html
# and Luxury_Experience.html), one printed page each.
TR_PAGES = (("Portfolio_Under_1_5M.html", "Homes Sold Under $1.5M"),
            ("Luxury_Experience.html", "Homes Sold Over $1.5M"))


def _strip(x):
    return re.sub(r"<[^>]+>", "", x).replace("&mdash;", "\u2014").replace("&amp;", "&").strip()


def _tr_page(fn, title):
    src = HERE / "templates" / fn
    if not src.exists():
        return ""
    raw = src.read_text(encoding="utf-8")
    sub = re.search(r'<p class="subtitle">(.*?)</p>', raw, re.S)
    stats = re.findall(r'<span class="n">([^<]+)</span>\s*<span class="l">([^<]+)</span>', raw)
    body = re.search(r"<tbody>(.*?)</tbody>", raw, re.S)
    rows = ""
    n = 0
    for r in re.findall(r"<tr>(.*?)</tr>", body.group(1) if body else "", re.S):
        c = [_strip(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) < 6:
            continue
        n += 1
        up = c[5].startswith("+") and re.sub(r"[^\d]", "", c[5]) not in ("", "0")
        rows += (f'<tr><td>{_e(c[0])}</td><td>{_e(c[1])}</td><td class="r">{_e(c[2])}</td>'
                 f'<td class="r">{_e(c[3])}</td><td class="r">{_e(c[4])}</td>'
                 f'<td class="r{" up" if up else ""}">{_e(c[5])}</td></tr>')
    if not rows:
        return ""
    tiles = "".join(f'<div><b>{_e(_strip(a))}</b><span>{_e(_strip(b))}</span></div>'
                    for a, b in stats[:6])
    return f"""<section class="es-trp"><h3>CST Roadmap Track Record &middot; {_e(title)}</h3>
<p class="es-trs">{_e(_strip(sub.group(1))) if sub else ""}</p>
<div class="es-trt">{tiles}</div>
<button type="button" class="es-trb" onclick="this.parentNode.classList.toggle('open');this.textContent=this.parentNode.classList.contains('open')?'Hide the {n} sales':'Show the {n} sales'">Show the {n} sales</button>
<table><thead><tr><th>Address</th><th>City</th><th class="r">DOM</th><th class="r">Original List</th><th class="r">Sale Price</th><th class="r">Over Asking</th></tr></thead>
<tbody>{rows}</tbody></table>
<p class="es-credit">Source: MLS Bright</p></section>"""


def track_html(p):
    import top_tabs
    if top_tabs.on(p):   # Casey, 30 Dec 2026: both links off, "we now have tabs for that"
        return ""
    label = p.get("cst_row_label") or "CST Roadmap Track Record"
    # Casey, 21 Dec 2026: "End with no Track record summary, just link to
    # Track record of CST Roadmaps".
    link = f'{p["prefix"]}_Track_Record.pdf'
    # Casey, 21 Dec 2026: "Add 'What Buyers see' link at bottom of roadmap
    # executive summary going to buy sample" -- the home's Buyer Portal.
    buy = p.get("buyer_host_url") or (p.get("buyer_portal") or {}).get("url")
    buy = (f'\n<p class="es-more"><a href="{_e(buy)}" target="_blank" rel="noopener">What Buyers See &rarr;</a></p>'
           if buy else "")
    return f"""<section class="es-sec es-trk">
<p class="es-more"><a href="{_e(link)}" target="_blank" rel="noopener">{_e(label)} &rarr;</a></p>{buy}</section>"""


def contact_agent(p):
    """The home's own agent: the property's "agent" block, with anything it
    leaves out taken from the private-label agent, or from Casey on a CST home
    (28 Dec 2026: older property files have no "agent" block at all)."""
    a = {k: v for k, v in (p.get("agent") or {}).items() if v}
    import private_label
    pl = private_label.resolve(dict(p)).get("private_label")
    base = ({"display": pl.get("name"), "phone": pl.get("phone"), "email": pl.get("email")} if pl else
            {"display": "Casey Samson", "phone": "703-508-2535", "email": "Casey@caseysamson.com"})
    if pl and a.get("display") == "Casey Samson":   # the builder's stand-in agent
        a = {}
    if a.get("display") and a["display"] != base["display"]:
        return a
    return {**{k: v for k, v in base.items() if v}, **a}


def contact_html(p, h):
    """Casey, 21 Dec 2026: "close with Contact Casey and copyright info" --
    the agent's contact line and the Roadmap footer's copyright."""
    a = contact_agent(p)
    name, phone, email = a.get("display") or "Casey Samson", a.get("phone"), a.get("email")
    m = re.search(r'<div class="copy">(.*?)</div>', h, re.S)
    copy = m.group(1).strip() if m else "&copy; The Casey Samson Team LLC. All Rights Reserved."
    bits = [f"<b>{_e(name)}</b>"]
    if phone:
        bits.append(f'<a href="tel:{_e(re.sub(r"[^0-9+]", "", phone))}">{_e(phone)}</a>')
    if email:
        bits.append(f'<a href="mailto:{_e(email)}">{_e(email)}</a>')
    first = name.split()[0]
    return f"""<footer class="es-foot"><div class="es-fh">Contact {_e(first)}</div>
<div class="es-fc">{" <span>|</span> ".join(bits)}</div>
<div class="es-fpl">The Casey Samson Team creates Private Label Roadmaps for sellers and Samson agents &middot; <a href="https://workwithcst.netlify.app" target="_blank" rel="noopener">workwithCST.com</a></div>
<div class="es-fco">The Casey Samson Team &middot; Samson Properties</div>
<div class="es-fco">{copy}</div></footer>"""


FONTS = ("@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,500;0,700;1,500;1,700"
         "&display=swap');")


def track_record_doc(p, out):
    """<prefix>_Track_Record.html and .pdf: the CST Roadmap Track Record, two
    letter pages -- homes sold under $1.5M, then over $1.5M -- every sale
    listed (Casey, 21 Dec 2026). "track_record_over": true opens on the over $1.5M page alone (Casey, 1 Jan 2027: "the
    sample links to track record under $1.5 should be over $1.5")."""
    pages = "".join(_tr_page(fn, t) for fn, t in TR_PAGES[1 if p.get("track_record_over") else 0:]).replace('<section class="es-trp">', '<section class="es-trp open">')
    pages = re.sub(r'<button type="button" class="es-trb".*?</button>\n', "", pages, flags=re.S)
    if not pages:
        return None
    css = FONTS + CSS[CSS.index(".es-trp{"):CSS.index("@media (max-width:700px)")]
    doc = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CST Roadmap Track Record &mdash; The Casey Samson Team</title>
<style>{css}
body{{margin:0;background:#fff;color:#142736;font-family:Georgia,'Times New Roman',serif}}
.doc{{max-width:960px;margin:0 auto;padding:28px 24px 40px}}
.es-trp+.es-trp{{margin-top:48px}}
.tr-top{{background:#142736;color:#E9C77B;text-align:center;font:700 12px Georgia,serif;letter-spacing:.24em;text-transform:uppercase;padding:12px}}
@media (max-width:700px){{.es-trt{{grid-template-columns:repeat(3,1fr);row-gap:10px}}.es-trp table{{font-size:11.5px}}}}
@media print{{@page{{size:letter;margin:.4in}}.doc{{padding:0;max-width:none}}.es-trp+.es-trp{{break-before:page;margin-top:0}}
.tr-top{{display:none}}.es-trp h3{{font-size:16px}}.es-trs{{font-size:11px;margin:2px 0 6px}}.es-trt{{padding:5px 0}}
.es-trt b{{font-size:15px}}.es-trt span{{font-size:9.5px}}.es-trp table{{font-size:10px;margin-top:6px}}.es-trp th{{font-size:9px;padding:3px 5px}}
.es-trp td{{padding:1.5px 5px}}*{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}
</style></head><body><div class="tr-top">The Casey Samson Team &middot; CST Roadmap Track Record</div>
<div class="doc">{pages}</div></body></html>"""
    html = Path(out) / f"{p['prefix']}_Track_Record.html"
    html.write_text(doc, encoding="utf-8")
    _pdf(html, Path(out) / f"{p['prefix']}_Track_Record.pdf")
    return html.name


def header_html(p, title=None):
    es = p.get("exec_summary") if isinstance(p.get("exec_summary"), dict) else {}
    names = es.get("prepared_for") or p.get("seller_names")
    agent = contact_agent(p).get("display") or "Casey Samson"
    by = f"Prepared for {_e(names)} by {_e(agent)}, Samson Properties" if names else f"Prepared by {_e(agent)}, Samson Properties"
    addr = p.get("hero_address") or p.get("address")
    place = ", ".join(x for x in (p.get("city"), p.get("state")) if x)
    photo = p.get("hero_photo") or ((p.get("photos") or [None])[0])
    img = f'<img class="es-photo" src="{_e(photo)}" alt="{_e(addr)}">' if photo else ""
    # Casey, 21 Dec 2026: "navy header with the home faded in the left
    # corner" -- compact, so the summary holds to two printed pages.
    return f"""<header class="es-head">{img}<div class="es-ht">
<div class="es-eye">The Casey Samson Team &middot; Gold Standard</div>
<h1>{title or ("Recovery" if p.get("listing_status") == "recovery" else "Roadmap") + " Executive Summary"}</h1>
<div class="es-addr">{_e(addr)}<span class="es-place"> &middot; {_e(place)}</span></div>
<div class="es-by">{by}</div></div></header>"""


SH_CSS = """
[data-sh]{all:unset;display:block;background:#142736;border-bottom:3px solid #B59A50}
[data-sh] .es-head{max-width:960px;margin:0 auto;border-bottom:0;min-height:150px;padding:22px 24px 22px 0;box-sizing:border-box}
[data-sh] .es-head *{text-shadow:none}
[data-sh] img.es-photo{position:absolute;left:0;top:0;width:46%;height:100%;max-width:none;object-fit:cover;opacity:.9;filter:none}
[data-sh] .es-eye,[data-sh] h1,[data-sh] .es-addr,[data-sh] .es-by{text-align:right;max-width:none;padding:0}
[data-sh] h1{font-size:28px;letter-spacing:0;text-transform:none}
@media (max-width:700px){[data-sh] .es-head{padding:128px 18px 18px;min-height:0}[data-sh] img.es-photo{width:100%;height:150px}
 [data-sh] .es-eye,[data-sh] h1,[data-sh] .es-addr,[data-sh] .es-by{text-align:left}[data-sh] h1{font-size:25px}}"""


SMALL_PHOTO = 500    # px wide: too few pixels for the full-width header
BLURRY = 1.5         # detail score under 1300 px wide; Themis 0.9, the other homes 2.2 or more


def bad_photo(p):
    """Casey, 25 Dec 2026: "With bad pictures go with Exec summary header."
    "summary_header": true / false on the property decides; otherwise a photo
    under SMALL_PHOTO px wide, or a blurry one: halving and restoring it
    changes almost nothing, so it holds no fine detail (an enlarged thumbnail)."""
    if "summary_header" in p:
        return bool(p["summary_header"])
    name = p.get("hero_photo")
    f = HERE / (p.get("asset_dir") or "") / name if name else None
    if not f or not f.exists():
        return False
    try:
        from PIL import Image, ImageChops, ImageStat
        with Image.open(f) as im:
            g = im.convert("L")
        if g.width < SMALL_PHOTO:
            return True
        if g.width >= 1300:   # large files score low when sharp (21054 View Glass)
            return False
        half = g.resize((g.width // 2, g.height // 2), Image.BICUBIC).resize(g.size, Image.BICUBIC)
        return ImageStat.Stat(ImageChops.difference(g, half)).mean[0] < BLURRY
    except Exception:
        return False


def small_hero(p, h, cls, head):
    """A home with a bad photo (bad_photo): the page's large photo header becomes the
    Executive Summary's navy header, photo small in the corner (Casey, 25 Dec
    2026, 1108 Themis: the photo is "small and blurry so go with executive
    summary header"). `cls` is the hero's class on that page. Re-runs cleanly."""
    if 'data-sh="1"' in h or not bad_photo(p):
        return h
    a = h.find(f'<div class="{cls}">')
    if a < 0:
        return h
    depth = 0
    for m in re.finditer(r"<div\b|</div>", h[a:]):
        depth += 1 if m.group(0) != "</div>" else -1
        if depth == 0:
            break
    else:
        return h
    new = pl_block(p, f'<div class="{cls}" data-sh="1">{head}</div>')
    return (h[:a] + f"<style>{CSS}{SH_CSS}</style>" + new + h[a + m.end():])


CSS = """
/* Casey, 21 Dec 2026: the view switch stays pinned at the top while the
   Roadmap scrolls (above the Leaflet maps, which use z-index up to 1000). */
.es-printrow{text-align:center;margin:22px 0 8px}
.es-print{font:700 14px Georgia,serif;letter-spacing:.08em;text-transform:uppercase;color:#fff;background:#142736;border:2px solid #B59A50;border-radius:6px;padding:10px 30px;cursor:pointer}
.es-print:hover{background:#B59A50;color:#142736}
.es-bar{position:sticky;top:0;z-index:5000;background:#142736;padding:8px 12px;text-align:center;font-family:Georgia,serif;box-shadow:0 2px 8px rgba(0,0,0,.25)}
.es-tabs{display:inline-flex;border:1px solid #B59A50;border-radius:999px;overflow:hidden}
.es-tabs button{all:unset;cursor:pointer;padding:9px 22px;font:600 15px Georgia,serif;letter-spacing:.03em;color:#E9DDBE}
.es-tabs button[aria-pressed="true"]{background:#B59A50;color:#142736}
#es-view{display:none;background:#fff;color:#142736;font-family:Georgia,'Times New Roman',serif}
/* Casey, 21 Dec 2026: the Detailed Roadmap's maps were blank after
   switching from the summary -- Leaflet sized them while they were
   display:none. The detail is parked off screen instead (laid out, so the
   maps size and fit correctly), and dropped only in print. */
body.es-on>*:not(.es-bar):not(#es-view):not(script):not(style):not(link){position:absolute!important;left:-200vw!important;top:0!important;width:100vw!important;height:0!important;overflow:hidden!important;visibility:hidden!important;pointer-events:none!important}
body.es-on #es-view{display:block}
#es-view .es-in{max-width:960px;margin:0 auto;padding:28px 24px 40px}
.es-head{position:relative;overflow:hidden;background:#142736;color:#fff;border-bottom:3px solid #B59A50;min-height:132px;display:flex;align-items:center;justify-content:flex-end;padding:18px 28px 18px 0}
.es-photo{position:absolute;left:0;top:0;height:100%;width:46%;object-fit:cover;opacity:.9;
 -webkit-mask-image:linear-gradient(90deg,#000 30%,rgba(0,0,0,.45) 62%,transparent 100%);mask-image:linear-gradient(90deg,#000 30%,rgba(0,0,0,.45) 62%,transparent 100%)}
.es-ht{position:relative;width:60%;text-align:right}
.es-eye{font:700 10.5px Georgia,serif;letter-spacing:.24em;text-transform:uppercase;color:#E9C77B}
.es-head h1{font:700 28px/1.15 'Playfair Display',Georgia,serif;margin:4px 0 6px;color:#fff}
.es-addr{font:700 19px/1.25 'Playfair Display',Georgia,serif;color:#E9C77B}.es-place{font:italic 400 15px Georgia,serif;color:#E6E0D2}
.es-by{font:italic 14px 'Playfair Display',Georgia,serif;margin-top:5px;color:#F2EDE2}
.es-sec{margin-top:24px}
#es-view section.es-sec{padding:0!important;border:0!important;max-width:none;text-align:left;background:none}
.es-sh{display:flex;align-items:center;gap:10px;font:700 21px 'Playfair Display',Georgia,serif;color:#142736;border-bottom:1px solid #E3DCCB;padding-bottom:6px;margin-bottom:12px}
.es-sh span{display:inline-flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:50%;background:#142736;color:#E9C77B;font:700 14px Georgia,serif}
.es-rt{text-align:center;font:700 20px 'Playfair Display',Georgia,serif;margin:14px 0 10px;color:#142736}
.es-pair{display:grid;grid-template-columns:1fr 1fr;gap:18px}.es-pair.one{grid-template-columns:1fr;max-width:470px;margin:0 auto}
.es-box{border:3px solid #142736;padding:14px 10px 10px;text-align:center}.es-box.gold{border-color:#957A3E}
.es-box h4{font:700 18px 'Playfair Display',Georgia,serif;margin:0 0 8px;color:#142736}
.es-figs{display:grid;grid-template-columns:repeat(3,1fr)}
.es-f strong{display:block;font:700 34px/1.1 'Playfair Display',Georgia,serif;color:#957A3E}
.es-f span{display:block;font:700 13.5px Georgia,serif;margin-top:3px;color:#142736}
.es-f em{display:block;font:italic 12px Georgia,serif;color:#5b5446;margin-top:2px;min-height:15px}
.es-mw{text-align:center;font:17px/1.45 Georgia,serif;margin:14px auto 4px;max-width:780px;color:#142736}
.es-page .ww-gold[data-ww]{background:#fff;border:3px solid #7A5F2C;box-sizing:border-box;max-width:none;margin:20px 0 0;padding:16px 14px 18px;text-align:center;break-inside:avoid;font:700 16.5px/1.5 'Playfair Display',Georgia,serif;color:#142736}
.es-page .ww-gold[data-ww] b{display:block;font-size:24px;line-height:1.25;color:#7A5F2C;margin:0 0 6px}.es-page .ww-gold[data-ww] i{display:block;font-style:normal;margin-top:4px}
@media(max-width:700px){.es-page .ww-gold[data-ww]{font-size:15px}.es-page .ww-gold[data-ww] b{font-size:20px}}
/* Casey, 21 Dec 2026: section headings carry the credits ("Market Stats
   from CSTSnapshot.com", "Pricing Authentication by CST Pricing LLC"), the
   market week flush right on section 1's line. */
.es-wk{margin-left:auto;font:italic 400 14px Georgia,serif;color:#5b5446}
.es-credit{text-align:center;font:italic 12px Georgia,serif;color:#6b6252;margin:6px 0 0;letter-spacing:.02em}
.es-src{text-align:center;font:11.5px/1.45 Georgia,serif;color:#6b6252;margin:6px auto 0;max-width:820px}
.es-vals .values-grid{margin-top:4px}
.es-pos{text-align:center;font:italic 700 17px 'Playfair Display',Georgia,serif;color:#8A6A2E;margin:12px 0 0}
.es-lede{text-align:center;font:600 16px Georgia,serif;margin:0 0 12px}
.es-needle{display:flex;align-items:center;gap:14px;margin:4px 0 16px}
.es-nend{flex:none;width:130px}.es-nend.r{text-align:right}
.es-nend small{display:block;font:700 11px Georgia,serif;letter-spacing:.14em;text-transform:uppercase;color:#6b6252}
.es-nend b{font:700 20px 'Playfair Display',Georgia,serif;color:#957A3E}
.es-ntrack{position:relative;flex:1;height:58px}
.es-nbar{position:absolute;left:0;right:0;top:14px;height:12px;border-radius:6px;background:linear-gradient(90deg,#B3261E,#E0B33B 50%,#2F6B3A)}
.es-nmark{position:absolute;top:4px;transform:translateX(-50%);text-align:center;white-space:nowrap}
.es-nmark i{display:block;margin:0 auto;width:4px;height:32px;background:#142736;border-radius:2px}
.es-nmark small{font:italic 12px Georgia,serif;color:#142736}
.es-ngap{position:absolute;left:0;right:0;bottom:-20px;text-align:center;font:italic 13px Georgia,serif;color:#5b5446}
.es-ndl .needle-frame{margin-top:26px}
.es-more{text-align:center;margin:16px 0 0}.es-more a{font:italic 16px Georgia,serif;color:#8A6A2E;text-decoration:underline;text-underline-offset:3px}
.es-ps .section-sub{margin-top:0}
/* Casey, 21 Dec 2026: the Preview box, not as tall. */
#es-view .es-ps>div[style*="max-width:860px"]{margin:6px auto 14px!important;padding:12px 20px!important}
#es-view .es-ps>div[style*="max-width:860px"]>div:nth-child(1){font-size:26px!important}
#es-view .es-ps>div[style*="max-width:860px"]>div:nth-child(2){font-size:16px!important;margin-top:4px!important}
.es-ex{text-align:center;font:italic 17px/1.45 Georgia,serif;color:#142736;max-width:760px;margin:18px auto 0}
.es-trk{margin-top:18px}
.es-foot{margin-top:26px;background:#142736;color:#F2EDE2;text-align:center;padding:16px 12px;border-top:3px solid #B59A50}
.es-fh{font:700 12px Georgia,serif;letter-spacing:.24em;text-transform:uppercase;color:#E9C77B;margin-bottom:6px}
.es-fc{font:16px Georgia,serif}.es-fc a{color:#F2EDE2;text-decoration:none}.es-fc span{color:#B59A50;margin:0 6px}
.es-fco{font:12px Georgia,serif;color:#C9C2B0;margin-top:4px}
/* Casey, 21 Dec 2026: the Private Label line with workwithCST.com. */
.es-fpl{font:italic 14px Georgia,serif;color:#F2EDE2;margin-top:6px}.es-fpl a{color:#E9C77B;font-style:normal;font-weight:700}.es-trband{border-color:#957A3E}.es-figs.six{grid-template-columns:repeat(6,1fr)}
.es-trband .es-f strong{font-size:28px}
.es-trp{margin-top:26px;text-align:center}
#es-view section.es-trp{padding:0!important;border:0!important;max-width:none}
.es-trp h3{font:700 19px 'Playfair Display',Georgia,serif;margin:0;color:#142736}
.es-trs{font:italic 13.5px Georgia,serif;color:#5b5446;margin:3px 0 10px}
.es-trt{display:grid;grid-template-columns:repeat(6,1fr);gap:6px;border-top:1px solid #E3DCCB;border-bottom:1px solid #E3DCCB;padding:8px 0}
.es-trt b{display:block;font:700 18px 'Playfair Display',Georgia,serif;color:#957A3E}.es-trt span{display:block;font:11.5px/1.3 Georgia,serif;color:#142736}
.es-trb{all:unset;cursor:pointer;margin:10px auto 0;font:italic 15px Georgia,serif;color:#8A6A2E;text-decoration:underline;text-underline-offset:3px}
.es-trp table{display:none;width:100%;border-collapse:collapse;margin-top:10px;font:13px Georgia,serif;text-align:left}
.es-trp.open table{display:table}
.es-trp th{font:700 11px Georgia,serif;letter-spacing:.08em;text-transform:uppercase;color:#8A6A2E;border-bottom:2px solid #B59A50;padding:5px 6px}
.es-trp td{padding:3px 6px;border-bottom:1px solid #EEE8DA}.es-trp .r{text-align:right}.es-trp td.up{color:#2F6B3A;font-weight:700}
@media (max-width:700px){
 .es-figs.six,.es-trt{grid-template-columns:repeat(3,1fr);row-gap:10px}.es-trp table{font-size:11.5px}
 .es-head{padding:110px 18px 16px;min-height:0;justify-content:flex-start}.es-ht{width:auto;text-align:left}
 .es-photo{width:100%;height:150px;-webkit-mask-image:linear-gradient(180deg,#000 45%,transparent);mask-image:linear-gradient(180deg,#000 45%,transparent)}
 .es-pair{grid-template-columns:1fr}.es-f strong{font-size:28px}
 .es-needle{flex-wrap:wrap}.es-ntrack{order:3;flex-basis:100%}.es-nend{width:auto}
}
.es-one{display:block;font:700 13px Georgia,serif;letter-spacing:.2em;text-transform:uppercase;color:#E9C77B;margin-bottom:4px}
@media print{
 /* Casey, 21 Dec 2026: two printed pages in every browser. No CSS zoom
    (Safari and older Firefox print it at full size): print sizes are set
    explicitly instead. */
 .es-bar,.es-printrow{display:none!important}
 body:not(.es-on) #es-view{display:none!important}
 body.es-on>*:not(.es-bar):not(#es-view){display:none!important}
 body.es-on{background:#fff!important}
 @page{size:letter;margin:.4in}
 #es-view *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
 #es-view .es-in{padding:0;max-width:none}
 #es-view .es-sec{margin-top:10px}
 .es-head{min-height:84px;padding:8px 18px 8px 0}.es-head h1{font-size:24.4px;margin:2px 0 3px}
 .es-eye{font-size:10.4px}.es-addr{font-size:17.1px}.es-place{font-size:13.4px}.es-by{font-size:13.4px;margin-top:2px}
 .es-sh{font-size:18.3px;padding-bottom:3px;margin-bottom:6px}.es-sh span{width:20px;height:20px;font-size:13.4px}.es-wk{font-size:13.4px}
 .es-rt{font-size:17.1px;margin:6px 0 5px}
 .es-pair{gap:12px}.es-box{padding:7px 6px 5px;border-width:2px}.es-box h4{font-size:15.9px;margin-bottom:3px}
 .es-f strong{font-size:26.8px}.es-f span{font-size:12.2px;margin-top:1px}.es-f em{font-size:11px;min-height:11px}
 .es-mw{font-size:14.6px;margin:8px auto 0}
 #es-view .values-grid{grid-template-columns:repeat(3,1fr)!important;gap:12px;max-width:none}
 #es-view .values-grid.two{grid-template-columns:repeat(2,1fr)!important;max-width:560px!important;margin-left:auto!important;margin-right:auto!important}
 #es-view .value-card{padding:8px 10px!important}
 #es-view .value-card h3{font-size:12.2px!important;margin:0 0 2px}
 #es-view .value-stars{font-size:12.2px}
 #es-view .value-num{font-size:23.2px!important;margin-bottom:4px!important}
 #es-view .value-card ul{font-size:11.6px!important}#es-view .value-card li{margin-bottom:2px}
 .es-pos{font-size:14.6px;margin-top:6px}
 /* Safari prints a shorter sheet than Chrome (its own margins and header
    lines), so no fixed page height: each page's content is sized to about
    9 inches and page 2 starts on its own sheet. */
 .es-p2{break-before:page}
 /* page 1 carries less, so it prints larger to fill its sheet */
 .es-page:not(.es-p2) .es-head{min-height:130px}
 .es-page:not(.es-p2) .es-head h1{font-size:30px}.es-page:not(.es-p2) .es-addr{font-size:20px}
 .es-page:not(.es-p2) .es-by,.es-page:not(.es-p2) .es-place{font-size:15px}
 .es-page:not(.es-p2) .es-sh{font-size:21px}
 .es-page:not(.es-p2) .es-rt{font-size:19px;margin:10px 0 8px}
 .es-page:not(.es-p2) .es-box{padding:12px 8px 9px}.es-page:not(.es-p2) .es-box h4{font-size:18px;margin-bottom:6px}
 .es-page:not(.es-p2) .es-f strong{font-size:34px}.es-page:not(.es-p2) .es-f span{font-size:13.5px}.es-page:not(.es-p2) .es-f em{font-size:12px}
 .es-page:not(.es-p2) .es-mw{font-size:16px}
 .es-page:not(.es-p2) .es-mw[data-ww]{font-size:13.6px;line-height:1.32;margin-top:5px}.es-page:has([data-ww]) .es-rt{margin:3px 0 3px!important}.es-page:has([data-ww]) .es-box{padding:4px 8px 3px!important}.es-page:has([data-ww]) .es-f strong{font-size:30px!important}
 .es-page:not(.es-p2) .ww-gold[data-ww]{font-size:12.6px;line-height:1.3;margin-top:6px;padding:4px 8px 5px;border-width:2px}.es-page:not(.es-p2) .ww-gold[data-ww] b{font-size:16px;margin:0 0 1px}.es-page:not(.es-p2) .ww-gold[data-ww] i{margin-top:0}.es-page:has(.ww-gold) .es-head{min-height:100px!important;padding-top:8px!important;padding-bottom:8px!important}.es-page:has(.ww-gold) .es-sh{font-size:19px!important;margin-top:8px!important}.es-page:has(.ww-gold) .es-box h4{margin-bottom:1px!important;font-size:16.5px!important}.es-page:has(.ww-gold) .value-card{padding:7px 12px!important}.es-page:has(.ww-gold) .value-card ul{font-size:11.6px!important}.es-page:has(.ww-gold) .es-pos{margin-top:4px!important}.es-page:not(.es-p2):has(.ww-gold~.es-mw:not([data-ww])){zoom:.95}
 /* the market line (30 Dec 2026) takes its room from the boxes, so page 1 keeps its height */
 .es-ucm{font-size:17px!important;margin:4px 0 0!important}
 .es-page:not(.es-p2) .es-ucm~.es-rt{margin:6px 0 5px}
 .es-page:not(.es-p2) .es-ucm~.es-pair .es-box{padding:7px 8px 5px}.es-page:not(.es-p2) .es-ucm~.es-pair .es-box h4{margin-bottom:3px}
 .es-page:not(.es-p2) .value-card{padding:12px 14px!important}
 .es-page:not(.es-p2) .value-card h3{font-size:13px!important}.es-page:not(.es-p2) .value-num{font-size:27px!important}
 .es-page:not(.es-p2) .value-card ul{font-size:12.5px!important}.es-page:not(.es-p2) .es-pos{font-size:16px}
 .es-p2 .es-ps .value-card{padding:6px 10px!important}
 .es-p2 .es-ps .value-card li{margin-bottom:1px}
 .es-p2 .es-ps .want-ask{margin:8px auto 2px!important}
 .es-p2 .es-foot{margin-top:8px}
 .es-fpl{font-size:11px;margin-top:3px}
 .es-p2 .es-needle{margin:0 0 6px}.es-p2 .es-lede{margin-bottom:2px}
 .es-p2 .es-ps .section-sub{margin:2px 0!important}
 .es-p2 .es-ps>div[style*="max-width:860px"]{margin:2px auto 4px!important;padding:6px 14px!important}
 .es-p2 #es-view .needle-frame,.es-p2 .needle-frame{margin-top:12px!important}
 .es-nend{width:125px!important}.es-ntrack{height:54px!important}.es-ngap{bottom:-10px!important}
 .es-lede{font-size:14.6px;margin-bottom:6px}
 .es-needle{margin:2px 0 10px}.es-nend{width:100px}.es-nend small{font-size:10.4px}.es-nend b{font-size:18.3px}
 .es-ntrack{height:46px}.es-nbar{top:10px;height:9px}.es-nmark i{height:26px}.es-nmark small{font-size:11.6px}.es-ngap{font-size:12.2px;bottom:-14px}
 #es-view .needle-frame{display:grid!important;grid-template-columns:3fr 2fr!important;gap:10px;margin-top:18px}
 #es-view .needle-cols{grid-template-columns:1fr 1fr!important}
 #es-view .needle-col{padding:6px 10px}
 #es-view .needle-dir{font-size:11px;margin:0 0 3px}
 #es-view .needle-col h4,#es-view .needle-rail h4{font-size:11px;margin:0 0 4px}
 #es-view .needle-col li,#es-view .needle-rail li{font-size:12.2px;margin:2px 0}
 #es-view .rail-in{padding:6px 10px}
 .es-more{margin-top:8px}.es-more a{font-size:14px}
 .es-ps .section-sub{font-size:13.4px!important;margin:4px 0!important}
 .es-ps>div[style*="max-width:860px"]{margin:2px auto 6px!important;padding:7px 14px!important}
 #es-view .es-ps>div[style*="max-width:860px"]>div:nth-child(1){font-size:23.2px!important}
 #es-view .es-ps>div[style*="max-width:860px"]>div:nth-child(2){font-size:14px!important;margin-top:2px!important}
 .es-ps .values-grid{margin-top:4px!important}
 .es-ps .want-ask{font-size:19.5px!important;margin:12px auto 2px!important}
 .es-ex{font-size:14px;margin-top:4px}
 .es-trk{margin-top:6px!important}
 /* A recovery's plan carries more words, so it prints tighter to stay on page 2. */
 .es-one{font-size:10px;margin-bottom:1px}
 #es-view .es-rec .value-card ul{font-size:11px!important;line-height:1.3!important;margin-top:2px!important;margin-bottom:2px!important}
 #es-view .es-rec .value-card .value-num{padding-top:4px!important;margin-bottom:0!important}
 .es-rec .want-ask{margin:6px auto 0!important;font-size:18px!important}
 #es-view .es-rec~.es-trk{display:flex;justify-content:center;gap:32px}
 #es-view .es-rec .section-sub{margin:2px auto!important}
 .es-rec .es-one+br,.es-rec .es-one~br{display:none}
 .es-foot{margin-top:12px;padding:8px}.es-fh{font-size:11px;margin-bottom:2px}.es-fc{font-size:14.6px}.es-fco{font-size:11px;margin-top:2px}
}
"""

# To the top by scrollBy, never scrollTo(0,0): in Safari, on a page zoomed in
# with the trackpad, scrollTo also pans to the left edge, so the content jumped
# right (Casey, 28 Dec 2026: "when I select exec summary it shifts the content
# to the right"). The first figure keeps Safari from rounding the pan down.
JS = """<script>(function(){
var b=document.body,v=document.getElementById('es-view');if(!v)return;
function set(on,scroll){b.classList.toggle('es-on',on);
document.querySelectorAll('.es-tabs button').forEach(function(x){x.setAttribute('aria-pressed',String((x.dataset.es==='1')===on));});
try{history.replaceState(null,'',on?'#executive-summary':location.pathname+location.search);}catch(e){}
if(scroll){var z=window.visualViewport;window.scrollBy(z&&z.scale>1?Math.ceil(z.pageLeft)-z.pageLeft:0,-1e7);}
if(!on)setTimeout(function(){window.dispatchEvent(new Event('resize'));},50);}
document.querySelectorAll('.es-tabs button').forEach(function(x){x.addEventListener('click',function(){set(x.dataset.es==='1',true);});});
// A link inside the summary that points into the Detailed Roadmap opens it first.
v.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href^="#"]');if(a&&a.getAttribute('href').length>1)set(false,false);},true);
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-es-open]');if(a){e.preventDefault();set(true,true);}});
if(/executive-summary/.test(location.hash))set(true,false);
})();</script>"""


# Casey, 27 Dec 2026: the view switch flush left as folder tabs, Contact <agent>
# flush right, opening an email. The Buyer Portal's switch keeps its own look.
# .es-bar.es-rmbar: pages with the navy header repeat CSS after this, and its
# .es-bar padding would lift the tabs off the gold line.
BAR_CSS = """<style>
.es-bar.es-rmbar{display:flex;justify-content:space-between;align-items:flex-end;gap:8px;padding:8px 14px 0;border-bottom:4px solid #B59A50}
.es-rmbar .es-tabs{border:0;border-radius:0;overflow:visible;gap:4px;align-items:flex-end}
.es-rmbar .es-tabs button{white-space:nowrap;padding:8px 20px 7px;border:1px solid #B59A50;border-bottom:0;border-radius:10px 10px 0 0;background:#22384A}
.es-rmbar .es-tabs button[aria-pressed="true"]{padding:11px 20px 9px;background:#B59A50}
.es-rmbar .es-tabs button:focus-visible{outline:2px solid #fff;outline-offset:-4px}
.es-rmbar .es-contact{box-sizing:border-box;white-space:nowrap;padding:8px 20px 7px;border:1px solid #B59A50;border-bottom:0;border-radius:10px 10px 0 0;background:#22384A;color:#E9DDBE;font:600 15px/1.2 Georgia,serif;letter-spacing:.03em;text-align:center;text-decoration:none}
.es-rmbar .es-contact:focus-visible{outline:2px solid #fff;outline-offset:-4px}
@media (max-width:600px){
 .es-bar.es-rmbar{padding:8px 6px 0;gap:4px}.es-rmbar .es-tabs{gap:2px}
 .es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"]{font-size:12px;letter-spacing:0;padding-left:7px;padding-right:7px}
 .es-rmbar .es-contact{font-size:12px;letter-spacing:0;padding-left:7px;padding-right:7px}
}
@media (max-width:400px){.es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"],.es-rmbar .es-contact{font-size:11px;padding-left:5px;padding-right:5px}}
</style>"""


# Casey, 28 Dec 2026: "Add a tab to the top for the Press Release", then "can
# you open press release so tabs for roadmap remain": the live release shows in
# a frame under the bar, its tab gold like the other two. The tab stays a real
# link (no JavaScript, or a ctrl-click, opens the page itself). Self-contained,
# so it can be added to a live Roadmap in place. Every selection of the tab,
# and a return with the browser's Back button, loads the release afresh: a link
# clicked inside it had left the frame on another page. es-on comes off first:
# its rules park everything but the summary, the release too, off screen. The
# frame's name is new each time, or Safari restores its last page on Back. On phones the tab labels take
# two lines, so three tabs and the Contact button fit.
# Casey, 28 Dec 2026: "Lets pick one size-The executive size and make all pages
# that size": 912 px, the Executive Summary's header, for the bar and every
# view, centred, full width on a narrower window, on screen only. The release
# is on Casey's other site and is set to 912 there. The window's
# scroll bar always has its place and the bar on that tab is centred clear
# of the framed page's scroll bar (--sb), so the bar never moves between tabs.
# A page zoomed in with the trackpad keeps the window's scroll bar on that tab
# too, so size() measures what really went away.
# On another agent's Roadmap the tab opens the home's own copy instead, with no
# website in it (Casey, 28 Dec 2026; agent_links.py and press_release.py).
# The address is kept in templates/press_release.json (press_release.py --moved).
PRESS_URL = json.loads((Path(__file__).resolve().parent / "templates" / "press_release.json").read_text(encoding="utf-8"))["address"]
# Casey, 28 Dec 2026: "remove cstsnapshot from Roadmap. They have it on the exec
# summary it's just more noise" -- three tabs, no CSTSnapshot tab.
PRESS_CSS = """<style data-press>
.es-rmbar .es-tabs a.es-press{box-sizing:border-box;display:block;white-space:nowrap;padding:8px 20px 7px;border:1px solid #B59A50;border-bottom:0;border-radius:10px 10px 0 0;background:#22384A;color:#E9DDBE;font:600 15px/1.2 Georgia,serif;letter-spacing:.03em;text-align:center;text-decoration:none}
.es-rmbar .es-tabs a.es-press.on{padding:11px 20px 9px;background:#B59A50;color:#142736}
.es-rmbar .es-tabs a.es-press:focus-visible{outline:2px solid #fff;outline-offset:-4px}
@media (max-width:760px){.es-rmbar .es-tabs a.es-press,.es-rmbar .es-tabs a.es-press.on{font-size:12px;letter-spacing:0;padding-left:7px;padding-right:7px}
 .es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"]{font-size:12px;letter-spacing:0;padding-left:7px;padding-right:7px}}
@media (max-width:480px){.es-rmbar .es-contact,.es-rmbar .es-tabs a.es-press,.es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"]{white-space:normal;width:min-content;line-height:1.2;text-align:center}}
@media (max-width:400px){.es-rmbar .es-tabs a.es-press,.es-rmbar .es-tabs a.es-press.on,.es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"]{font-size:11px;padding-left:5px;padding-right:5px}}
@media (min-width:761px){.es-rmbar .es-tabs a.es-press,.es-rmbar .es-tabs a.es-press.on,.es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"]{font-size:14px;letter-spacing:0;padding-left:13px;padding-right:13px}
 .es-rmbar .es-contact{font-size:14px;letter-spacing:0;padding-left:13px;padding-right:13px}}
@media (min-width:601px) and (max-width:860px){.es-rmbar .es-tabs a.es-press,.es-rmbar .es-tabs a.es-press.on,.es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"]{font-size:13px;letter-spacing:0;padding-left:8px;padding-right:8px}
 .es-rmbar .es-contact{font-size:13px;letter-spacing:0;padding-left:8px;padding-right:8px}}
@media (min-width:601px) and (max-width:700px){.es-rmbar .es-tabs a.es-press,.es-rmbar .es-tabs a.es-press.on,.es-rmbar .es-tabs button,.es-rmbar .es-tabs button[aria-pressed="true"],.es-rmbar .es-contact{font-size:12px;padding-left:7px;padding-right:7px}}
#pr-view{display:none}
@media screen{
html{overflow-y:scroll;background:#f5f3ee}
html.pr-h{overflow:hidden}
body{max-width:912px;margin:0 auto!important}
body.es-on>*:not(.es-bar):not(#es-view):not(script):not(style):not(link){width:min(100vw,912px)!important}
body #es-view .es-in{max-width:none;padding:0 0 1px}
body #es-view .es-in .es-sec{margin-left:24px;margin-right:24px}
body #es-view .es-foot{margin-bottom:0}
body.es-pr{max-width:none;padding:0!important}
body.es-pr>*:not(.es-bar):not(#pr-view):not(script):not(style):not(link){position:absolute!important;left:-200vw!important;top:0!important;width:min(100vw,912px)!important;height:0!important;overflow:hidden!important;visibility:hidden!important;pointer-events:none!important}
body.es-pr>#pr-view{display:block;height:calc(100vh - var(--prb,56px));height:calc(100dvh - var(--prb,56px))}
#pr-view iframe{display:block;width:100%;height:100%;border:0}
.es-bar.es-rmbar{box-sizing:border-box}
@media (max-width:480px){.cmi-row.n3{grid-template-columns:minmax(0,1fr);max-width:320px}#pl-letterhead img{max-width:100%}
h3[style="display:none"]+table{min-width:0;font-size:11px!important}h3[style="display:none"]+table :is(td,th){padding:5px 2px!important;letter-spacing:0!important}}
@media (max-width:374px){.ol-t.ol-t{font-size:10.5px!important}.ol-t.ol-t td,.ol-t.ol-t th{padding:7px 1px!important;letter-spacing:0!important}.ol-t.ol-t th{font-size:8.5px!important}h3[style="display:none"]+table{font-size:9.5px!important}h3[style="display:none"]+table :is(td,th){padding:5px 1px!important}}
body.es-pr .es-bar.es-rmbar{--w:min(912px,calc(100% - var(--sb,0px)));width:var(--w);margin-left:calc((100% - var(--sb,0px) - var(--w))/2)}
}
</style>"""
# Casey, 29 Dec 2026: "when you hit Contact agent the folder does not light up. Roadmap does", then "contact agent
# still does not work" (the Sample): it scrolled to the foot of the Roadmap, where the contact line is small print
# under other sections. Contact is now a page of its own, like the other tabs, with the agent's name, phone and
# email from the Executive Summary's contact band.
CONTACT_PAGE = r"""<style data-ct>.es-rmbar .es-contact.on{padding-top:11px;padding-bottom:9px;background:#B59A50!important;color:#142736!important}#ct-view{display:none}
@media screen{body.es-ct>*:not(.es-bar):not(#ct-view):not(script):not(style):not(link){position:absolute!important;left:-200vw!important;top:0!important;width:min(100vw,912px)!important;height:0!important;overflow:hidden!important;visibility:hidden!important;pointer-events:none!important}
body.es-ct>#ct-view{display:block;box-sizing:border-box;min-height:calc(100vh - 60px);padding:56px 20px;background:#FAF7F0;color:#142736;text-align:center;font-family:Georgia,serif}}
#ct-view h2{margin:0;font:700 34px/1.2 "Playfair Display",Georgia,serif;color:#142736}#ct-view .ct-n{margin:18px 0 4px;font-size:22px;font-weight:700}#ct-view .ct-o{font-size:15px;color:#5F6A73}
#ct-view .ct-b{display:block;box-sizing:border-box;width:100%;max-width:420px;margin:16px auto 0;padding:15px 12px;border-radius:8px;background:#142736;color:#fff;font:700 19px/1.3 Georgia,serif;text-decoration:none;overflow-wrap:anywhere}#ct-view .ct-n+.ct-o+.ct-b{margin-top:28px}
#ct-view .ct-c{margin-top:36px;font-size:13px;color:#5F6A73}@media (max-width:420px){#ct-view h2{font-size:28px}#ct-view .ct-b{font-size:17px}}</style><script data-ct>(function(){
var d=document,b=d.body,bar=d.querySelector('.es-rmbar'),c=bar&&bar.querySelector('.es-contact'),v=null;if(!c)return;
var bs=bar.querySelectorAll('.es-tabs button');
function el(t,k,x){var e=d.createElement(t);if(k)e.className=k;if(x)e.textContent=x;v.appendChild(e);return e;}
function make(){var f=d.querySelector('#es-view .es-foot');if(!f)return false;v=d.createElement('div');v.id='ct-view';
var n=f.querySelector('.es-fc b'),o=f.querySelectorAll('.es-fco');el('h2','',f.querySelector('.es-fh').textContent);if(n)el('div','ct-n',n.textContent);el('div','ct-o',o[0]?o[0].textContent.replace(n?n.textContent+' \u00b7 ':'',''):'');
f.querySelectorAll('.es-fc a').forEach(function(a){var x=el('a','ct-b',(/^tel:/.test(a.href)?'Call ':'Email ')+a.textContent);x.href=a.href;});
if(o[1])el('div','ct-c',o[1].textContent);b.appendChild(v);return true;}
function leave(){if(!b.classList.contains('es-ct'))return;b.classList.remove('es-ct');c.classList.remove('on');c.removeAttribute('aria-current');}
function open(){if(!v&&!make())return;bs[0].click();b.classList.add('es-ct');bs.forEach(function(x){x.setAttribute('aria-pressed','false');});
c.classList.add('on');c.setAttribute('aria-current','page');window.scrollBy(0,-1e7);try{history.replaceState(null,'','#contact');}catch(e){}}
c.addEventListener('click',function(e){if(e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();open();});
bar.addEventListener('click',function(e){if(e.target.closest&&e.target.closest('.es-tabs>*')&&!e.target.closest('.es-contact'))leave();},true);
window.addEventListener('hashchange',function(){if(location.hash==='#contact')open();else if(b.classList.contains('es-ct')&&!b.classList.contains('es-pr'))bs[0].click(),leave();else leave();});
if(location.hash==='#contact')d.addEventListener('DOMContentLoaded',open);
})();</script>"""

SCROLL_CONTACT = re.compile(r"var c=bar\.querySelector\('\.es-contact'\);\nfunction foot\(\)\{.*?\},350\);\}\);\n", re.S)
OLD_LIT = re.compile(r"<style data-ct>.*?</style><script data-ct>.*?</script>", re.S)


def contact_page(h):
    """The Contact page on a Roadmap whose Contact tab still scrolls to the foot."""
    if 'class="es-contact"' not in h or "<script data-press>" not in h:
        return h
    h = SCROLL_CONTACT.sub("", OLD_LIT.sub("", h), count=1)
    i = h.index("</script>", h.index("<script data-press>")) + 9
    return h[:i] + CONTACT_PAGE + h[i:]


PRESS_TAB = (f'<a class="es-press" href="{PRESS_URL}" data-hash="#press-release">Press Release</a>')
PRESS_VIEW = r"""<div id="pr-view"></div><script data-press>(function(){
var b=document.body,v=document.getElementById('pr-view'),bar=document.querySelector('.es-rmbar');if(!v||!bar)return;
var H=document.documentElement,ts=bar.querySelectorAll('.es-press'),bs=bar.querySelectorAll('.es-tabs button'),cur=null;
var m=document.createElement('div');m.style.cssText='position:absolute;left:-200vw;top:0;width:99px;height:99px;overflow-y:scroll';b.appendChild(m);var sb=m.offsetWidth-m.clientWidth;m.remove();
function size(){v.style.setProperty('--prb',bar.offsetHeight+'px');H.classList.remove('pr-h');var w=H.clientWidth;H.classList.add('pr-h');w=Math.max(0,H.clientWidth-w);bar.style.setProperty('--sb',w+'px');v.style.paddingLeft=(sb-w)+'px';}
function load(){v.textContent='';var f=document.createElement('iframe');f.title=cur.textContent;f.name='pr'+Date.now();f.allow='clipboard-write';f.src=cur.href;v.appendChild(f);}
function mark(){ts.forEach(function(x){x.classList.toggle('on',x===cur);if(x===cur)x.setAttribute('aria-current','page');else x.removeAttribute('aria-current');});}
function open(t){var z=window.visualViewport;cur=t;load();
b.classList.remove('es-on');b.classList.add('es-pr');H.classList.add('pr-h');mark();
bs.forEach(function(x){x.setAttribute('aria-pressed','false');});window.scrollBy(z&&z.scale>1?Math.ceil(z.pageLeft)-z.pageLeft:0,-1e7);size();
try{history.replaceState(null,'',t.dataset.hash);}catch(e){}}
function close(){v.textContent='';b.classList.remove('es-pr');H.classList.remove('pr-h');cur=null;mark();}
function hash(){ts.forEach(function(t){if(location.hash===t.dataset.hash)open(t);});}
ts.forEach(function(t){t.addEventListener('click',function(e){if(e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();open(t);});});
bs.forEach(function(x){x.addEventListener('click',close);});
window.addEventListener('resize',function(){if(cur)size();});
window.addEventListener('pageshow',function(e){if(e.persisted&&cur)load();});
window.addEventListener('hashchange',hash);hash();
})();</script>""" + CONTACT_PAGE


def add_press_tab(h):
    """The Press Release tab after Executive Summary in a Roadmap's top bar,
    and the frame it opens; a page without the folder tabs, or that has the
    tab, comes back unchanged."""
    m = re.search(r'<div class="es-bar es-rmbar">.*?>Executive Summary</button>', h, re.S)
    e = m and re.compile(r'<a class="es-contact".*?</a></div>', re.S).search(h, m.end())
    if not e or 'class="es-press"' in h:
        return h
    return (h[:m.start()] + PRESS_CSS + h[m.start():m.end()] + PRESS_TAB + h[m.end():e.end()]
            + PRESS_VIEW + h[e.end():])


# Casey, 28 Dec 2026: "I think it should have Detailed Roadmap and executive summary and stay on top folder thread.
# Press release is already in it": SamsonSnapshot shows the Sample Roadmap in a frame under its own folders
# (cstmarketupdate.netlify.app/samson_roadmap.html, which adds ?folders=above). There this bar is hidden, and the
# folders above are told which view is open so the right one is gold. Opened any other way the bar shows as ever.
# Only for a property with "under_folders": true.
UNDER = """<style data-under>@media screen{html.es-under .es-bar.es-rmbar{display:none!important}}</style><script data-under>(function(){
if(window.self===window.top||!/[?&]folders=above(&|$)/.test(location.search))return;
var b=document.body;document.documentElement.classList.add('es-under');
new MutationObserver(function(){window.parent.postMessage({cstRoadmap:b.classList.contains('es-on')?'summary':'detailed'},'*');}).observe(b,{attributes:true,attributeFilter:['class']});
})();</script>"""


def bar_html(p):
    import top_tabs
    if top_tabs.on(p):   # six tabs, no Contact (Casey, 29 Dec 2026, 200 Tapawingo)
        return top_tabs.bar_html(p)
    a = contact_agent(p)
    first = (a.get("display") or "Casey Samson").split()[0]
    # Casey, 28 Dec 2026: "Make Contact ferris a tab too": a folder tab, flush
    # right. It opens a page of its own since 29 Dec 2026 (CONTACT_PAGE).
    return (UNDER if p.get("under_folders") else "") + add_press_tab(BAR_CSS + '<div class="es-bar es-rmbar"><div class="es-tabs" role="group" aria-label="Roadmap view">'
            '<button type="button" data-es="0" aria-pressed="true">Detailed Roadmap</button>'
            '<button type="button" data-es="1" aria-pressed="false">Executive Summary</button></div>'
            f'<a class="es-contact" href="#pl-letterhead">Contact {_e(first)}</a></div>') + top_tabs.email_client(p)


def summary_html(p, h):
    # Casey, 21 Dec 2026: "balance the two pages that print so they are
    # symmetrical" -- each printed page is a column that fills the sheet.
    pg1 = "".join(x for x in (header_html(p), windows_html(p), values_html(p, h)) if x)
    mid = (needle_html(p, h), pricing_html(p, h))
    pg2 = "".join(x for x in (*(mid[::-1] if pricing_third(p) else mid), track_html(p), contact_html(p, h)) if x)
    parts = [f'<div class="es-page">{pg1}</div>', f'<div class="es-page es-p2">{pg2}</div>', PRINT_BTN]
    return (f'<!--ES--><style>{CSS}</style>{bar_html(p)}\n<div id="es-view"><div class="es-in">'
            + "\n".join(x for x in parts if x) + f"</div></div>{JS}<!--/ES-->\n")


def apply(p, out):
    """Add the toggle and the Executive Summary to the Roadmap in `out`.
    Returns the list of files changed."""
    out = Path(out)
    files = [out / f"{p['prefix']}_Roadmap.html", out / "index.html"]
    done = []
    for f in files:
        if not f.exists():
            continue
        h = ES_RE.sub("", f.read_text(encoding="utf-8"))
        if not wanted(p):
            f.write_text(h, encoding="utf-8")
            continue
        if 'class="rm-hero"' not in h:
            continue
        block = pl_block(p, summary_html(p, h))
        h = add_evaluator_note(p, h)
        m = re.search(r"<body[^>]*>", h)
        if not m:
            continue
        h = h[:m.end()] + "\n" + block + h[m.end():]
        h = small_hero(p, h, "rm-hero", header_html(p, "Seller Roadmap"))
        if __import__("top_tabs").no_band(p):
            import bookmark
            h = bookmark.under_header(h)
        import agent_links
        if agent_links.wanted(p):              # before the PDF is printed from it
            h = agent_links.clean(h, agent_links._own(p))
        f.write_text(h, encoding="utf-8")
        done.append(f.name)
    full = out / f"{p['prefix']}_Full_Roadmap.html"
    if done and full.exists():
        h = full.read_text(encoding="utf-8")
        full.write_text(small_hero(p, add_evaluator_note(p, h), "rm-hero", header_html(p, "Seller Roadmap")), encoding="utf-8")
    if done:
        import top_tabs
        import client_email
        done += client_email.build(p, out)
        if top_tabs.on(p):
            done += top_tabs.build(p, out)
        tr = track_record_doc(p, out)
        if tr:
            done.append(tr.replace(".html", ".pdf"))
        pdf = render_pdf(p, out)
        if pdf:
            done.append(pdf)
    return done


PRINT_BTN = ('<div class="es-printrow"><button type="button" class="es-print" onclick="window.print()">'
             '&#128424;&#xFE0E; Print</button></div>')


def _pdf(src, dst, hash_="", css=""):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        pg.goto(Path(src).resolve().as_uri() + hash_, wait_until="load")
        pg.wait_for_timeout(1200)
        pg.emulate_media(media="print")
        if css:
            pg.add_style_tag(content=css)
        pg.pdf(path=str(dst), format="Letter", print_background=True, prefer_css_page_size=True)
        b.close()


def render_pdf(p, out):
    """Print the Executive Summary (2 letter pages; the track record is its
    own 2-page document) to <prefix>_Executive_Summary.pdf. Casey, 21 Dec
    2026: "this takes the place of document Seller Pricing Summary", so the
    same PDF is written over <prefix>_Pricing_Strategy_Summary.pdf and every
    link and email that sends the Pricing Summary now sends this."""
    import shutil
    rm = Path(out) / f"{p['prefix']}_Roadmap.html"
    dst = Path(out) / f"{p['prefix']}_Executive_Summary.pdf"
    try:
        _pdf(rm, dst, "#executive-summary")
    except Exception as e:
        print("  !! Executive Summary PDF skipped --", e)
        return None
    shutil.copyfile(dst, Path(out) / f"{p['prefix']}_Pricing_Strategy_Summary.pdf")
    return dst.name


if __name__ == "__main__":
    import sys
    pp = json.loads(Path(sys.argv[1]).read_text())
    print(apply(pp, HERE / "output" / pp["prefix"]))
