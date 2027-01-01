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
import market_freeze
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


FOLD_ASSETS = ('<style>.mf-fold>summary{list-style:none;cursor:pointer;text-align:center;'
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


def _fold(h, h2_pattern, summary, heading=None, open_=False):
    """Keep the section's heading; put the rest of its wrap behind a link."""
    m = re.search(h2_pattern, h, re.S)
    if not m:
        return h
    sec_end = h.find("</section>", m.end())
    wrap_end = h.rfind("</div>", m.end(), sec_end)
    if sec_end < 0 or wrap_end < 0:
        return h
    inner = h[m.end():wrap_end]
    head = heading or m.group(0)
    return (h[:m.start()] + head + f'<details class="mf-fold"{" open" if open_ else ""}><summary>{summary}</summary>'
            + inner + "</details>\n" + h[wrap_end:])


def _fold_div(h, start_tag, summary, open_=False):
    """Put one <div> element (balanced) behind a link."""
    i = h.find(start_tag)
    if i < 0:
        return h
    depth = 0
    for m in re.finditer(r"<div\b|</div>", h[i:]):
        depth += -1 if m.group(0) == "</div>" else 1
        if depth == 0:
            j = i + m.end()
            return (h[:i] + f'<details class="mf-fold"{" open" if open_ else ""}><summary>{summary}</summary>'
                    + h[i:j] + "</details>" + h[j:])
    return h


def _rv(text):
    # same look as build_portal.rv_act
    return ('<p class="rv-act" style="text-align:center;font:italic 600 18px Georgia,serif;'
            'color:#1F2A44;max-width:760px;margin:-6px auto 22px;padding:10px 16px;'
            'border-top:2px solid #C9A24A;border-bottom:2px solid #C9A24A;">'
            f'{text}</p>')


def recovery(h, p=None):
    """Casey, 5 Dec 2026: "take the recovery roadmap and make it different
    from the regular road map ... Name it recovery road map." Each filter
    opens with the review step it stands for. Applied to the Full Roadmap
    too, so both pages read the same."""
    if "<!--RECOVERY-->" in h:
        return h
    h = h.replace("Recovery Roadmap to Success", "Recovery Roadmap")
    h = h.replace("Gold Standard Seller Roadmap", "Gold Standard Recovery Roadmap")
    h = h.replace("Save your Seller Roadmap", "Save your Recovery Roadmap")
    h = h.replace("CST Seller Roadmap", "CST Recovery Roadmap")
    h = h.replace("&middot; Seller Roadmap &middot;", "&middot; Recovery Roadmap &middot;")
    # Casey, 5 Dec 2026: "Need a reality check ... this should be where
    # Success is a Strategy currently is. Move that under our track record."
    h = h.replace('>Success is a Strategy, not a Price</p>',
                  '><span style="display:block;font-size:.62em;letter-spacing:.24em;'
                  'text-transform:uppercase;font-style:normal;color:#E9C77B;margin-bottom:6px;">'
                  'Reality Check</span>Homes on the market over 30 days<br>have a 4 times greater '
                  'chance of being withdrawn</p>', 1)
    h = h.replace('<p class="facts-note">Verified MLS Bright performance</p>',
                  '<p class="facts-note">Verified MLS Bright performance</p>'
                  '<p class="rv-tag" style="text-align:center;font:italic 700 28px \'Playfair Display\',Georgia,serif;'
                  'color:#1F2A44;margin:18px auto 6px;">Success is a Strategy, not a Price</p>', 1)
    i = h.find('<div class="eng">')
    if i >= 0:
        h = h[:i] + _rv("Analyze current data with the CST Pricing Engine.") + h[i:]
    m = re.search(r'<h2 class="section-title" id="s-market-filter">.*?</h2>(\s*<div class="glink-row".*?</div>)?', h, re.S)
    if m:
        h = h[:m.end()] + _rv("Review current market condition and momentum to determine when the home returns to the market.") + h[m.end():]
    m = re.search(r'<h2 class="section-title">Lot Filter</h2>(\s*<div class="glink-row".*?</div>)?', h, re.S)
    if m:
        h = h[:m.end()] + _rv("Review any lot deficiencies.") + h[m.end():]
    if p is not None:
        h = _recovery_trim(h, p)
    return h.replace("</body>", "<!--RECOVERY--></body>", 1)


def _sec_start(h, i):
    return h.rfind("<section", 0, i)


def _recovery_trim(h, p):  # the plan lineup, recovery and new listing alike
    """Casey, 8 Dec 2026: "Way too much stuff in here ... remove everything
    from analyzing data to start of condition filter. Leave Condition in.
    When you get to CST Pricing Strategy it's CST Recovery Plan: Drop price to
    $950 and go temp off within 24 hours. The three boxes like dated customary
    and premium. If offers come in stay at $950, if there are a few interested
    parties drop to 899, if no one calls $850." """
    rec = p.get("recovery") or {}
    # 1. The Price Authenticated section (engine, values, time on market,
    #    rule of thumb) up to the Condition Filter.
    a = h.find('id="s-price-authenticated"')
    c = h.find(">Condition Filter</h2>")
    if a > 0 and c > a:
        a, c = _sec_start(h, a), _sec_start(h, c)
        if 0 < a < c:
            # Casey, 11 Dec 2026: "Before CST Launch Strategy there has to be
            # Dated, Customary and Premium Values" -- a new listing keeps the
            # values grid and carries it into the Launch Plan.
            # Casey, 17 Dec 2026: "make the Recovery road maps mirror the new
            # road maps with authenticated values below the appraisal comps".
            if True:
                g = h.find('<div class="values-grid', a, c)
                if g > 0:
                    depth, e = 0, -1
                    for mm in re.finditer(r"<div\b|</div>", h[g:c]):
                        depth += -1 if mm.group(0) == "</div>" else 1
                        if depth == 0:
                            e = g + mm.end(); break
                    lab = h.rfind('<p class="values-label"', a, g)
                    if e > 0:
                        p["_values_html"] = (h[lab:h.find("</p>", lab) + 4] if lab > 0 else "") + h[g:e]
                        # Casey, 19 Dec 2026 (Sample): "Put a SOLD $2.305M under
                        # these boxes" -- property "sold_under_values".
                        # Casey, 19 Dec 2026: "Listed for $2.15M, Sold $2.305M No
                        # Contingencies" -- a number, or {"sold", "listed", "note"}.
                        _su = p.get("sold_under_values")
                        if _su:
                            _d = _su if isinstance(_su, dict) else {"sold": _su}
                            _mm = lambda x: (f"${x / 1e6:.3f}".rstrip("0").rstrip(".") + "M") if isinstance(x, (int, float)) else str(x)
                            _sm = "font:500 15px/1.4 Arial,Helvetica,sans-serif;letter-spacing:.02em;color:#2F6B3A;"
                            # Casey, 31 Dec 2026: the box goes under the three Pricing Strategy
                            # boxes, above "The best way to get" (_plan_section puts it there).
                            p["_sold_html"] = (
                                '<div class="sold-under" style="text-align:center;margin:26px auto 6px;">'
                                '<div style="display:inline-block;border:2px solid #2F6B3A;color:#2F6B3A;'
                                'border-radius:8px;padding:10px 28px;background:#f3f8f2;">'
                                + (f'<div style="{_sm}">Listed for {_mm(_d["listed"])}</div>' if _d.get("listed") else "")
                                + "<div style=\"font:600 24px/1.25 'Playfair Display',Georgia,serif;letter-spacing:.06em;\">"
                                f'SOLD {_mm(_d["sold"])}</div>'
                                + (f'<div style="{_sm}">{_d["note"]}</div>' if _d.get("note") else "")
                                + '</div></div>')
                        # Casey, 12 Dec 2026: the Seller Net pull-down rides under the values.
                        n0 = h.find('<details class="net-proceeds', a, c)
                        if n0 > 0:
                            n1 = h.find("</details>", n0) + len("</details>")
                            p["_values_html"] += h[n0:n1]
            h = h[:a] + h[c:]
    # 2. CST Pricing Strategy onward -> the plan (Recovery or Launch).
    h = _plan_section(h, p)
    # 3. Casey, 8 Dec 2026: "we have to bring recover strategy higher up ...
    #    bring in gauges under list of homes and map, then 'A Recovery
    #    Strategy looks something like this...' then bring in the picture."
    #    The Market Filter (map and homes, gauges under them) and the Recovery
    #    Plan move up to follow the comps; Condition and Lot follow them.
    def _span(h, i):
        depth = 0
        for mm in re.finditer(r"<div\b|</div>", h[i:]):
            depth += -1 if mm.group(0) == "</div>" else 1
            if depth == 0:
                return i + mm.end()
        return -1
    # Casey, 8 Dec 2026 (10:03): "After List of homes gauges for Success
    #    rate % UC and DOM then CST Recovery plan goes over current market
    #    conditions, then market filter, condition filter, lot filter."
    def _cards(block):
        out, i = [], 0
        while True:
            i = block.find('<div class="cmi-card', i)
            if i < 0:
                return out
            e = _span(block, i)
            out.append(block[i:e]); i = e
    sr = ""
    si = h.find('<div class="sold-g">')
    if si > 0:
        for c in _cards(h[si:_span(h, si)]):
            if "Success Rate" in c:
                sr = c
    mi = h.find('id="s-market-filter"')
    if mi > 0:
        ms = _sec_start(h, mi); me = h.find("</section>", ms) + len("</section>")
        sec = h[ms:me]
        gi = sec.find('<div class="cmi-wrap')
        uc = dm = ""
        if gi > 0:
            ge = _span(sec, gi)
            for c in _cards(sec[gi:ge]):
                if "Homes Under Contract" in c:
                    uc = c
                elif "Days on Market" in c:
                    dm = c
            if p.get("listing_status") == "recovery":
                sec = sec[:gi] + sec[ge:]
            # Casey, 11 Dec 2026: on a new listing the Market Filter keeps its
            # own gauges (actives, contracts, gauges).
            # Casey, 12 Dec 2026: the comps still carry all three gauges --
            # Success Rate, % of Homes Under Contract, Average Days on Market
            # -- side by side, not Success Rate alone.
        h = h[:ms] + h[me:]
        pi = h.find('<section class="rv-plan')
        plan_s = ""
        if pi > 0:
            pe = h.find("</section>", pi) + len("</section>")
            plan_s = h[pi:pe]; h = h[:pi] + h[pe:]
        # Casey, 18 Dec 2026: "the first set of gauges should be % under
        # contract with header Buyer's, Neutral or Seller's market in first
        # box, DOM of all market, success rate last".
        uc, dm, sr = _comps_gauges(p, uc, dm, sr)
        order = [x for x in (uc, dm, sr) if x]
        gauges = "".join(order)
        if gauges:
            gauges = ('<style>.cmi-mkt{font:700 13px Georgia,serif;letter-spacing:.06em;text-transform:uppercase;'
                      'height:20px;margin:-2px 0 4px;}.cmi-mkt.red{color:#B3261E}.cmi-mkt.yel{color:#9A7A0C}'
                      '.cmi-mkt.grn{color:#16823E}</style>'
                      '<div class="cmi-wrap cmi-three" style="margin-top:28px;"><div class="cmi-group">'
                      f'<div class="cmi-row n{len(order)}">{gauges}</div></div></div>')
        ai = h.find(">Appraisal-Quality Comparable Analysis</h2>")
        ci = h.find(">Condition Filter</h2>")
        if ai > 0 and ci > ai:
            ae = h.find("</section>", ai)
            # gauges at the foot of the comps section, after the homes and map
            close = h.rfind("</div>", ai, ae)
            h = h[:close] + gauges + h[close:]
            # Casey, 18 Dec 2026: "move maps and stats under authenticated
            # values and Pricing strategy" -- the Comparable Sales map, its
            # list, the Full Market Snapshot link and the three gauges leave
            # the comps (the table stays) and follow the plan. Sample first;
            # Casey approved it for every home (18 Dec); "comps_after_plan": false opts out.
            moved = ""
            if p.get("comps_after_plan", True):
                ae = h.find("</section>", ai)
                m0 = h.find("<!--RMMs-->", ai, ae)
                m1 = h.find("<!--/RMMs-->", ai, ae)
                if 0 < m0 < m1:
                    m1 += len("<!--/RMMs-->")
                    g0 = h.find(gauges, m1, ae) if gauges else -1
                    moved = h[m0:m1] + (gauges if g0 >= 0 else "")
                    if g0 >= 0:
                        h = h[:g0] + h[g0 + len(gauges):]
                    h = h[:m0] + h[m1:]
                    moved = ('<section class="rm-comps-after" style="padding:8px 0 40px;"><div class="wrap">'
                             + moved + "</div></section>\n")
            ci = h.find(">Condition Filter</h2>")
            cs = _sec_start(h, ci)
            h = h[:cs] + plan_s + "\n" + moved + sec + "\n" + h[cs:]
    if p.get("needle_after_values"):
        h = _needle_up(h, p)
    return h


NEEDLE_SUB = "Preparing the home can return 7 to 10 times the investment."


def _needle_up(h, p):
    """Casey, 18 Dec 2026: "Take moving the needle called 'Moving The
    Needle', subheadline 'Preparing the home can return 7 to 10 times the
    investment', and put it between authenticated value and Pricing
    strategy." The Condition Filter section (the needle up / down frame)
    becomes Moving The Needle and moves inside the plan, after the values.
    Sample only for now ("needle_after_values": true)."""
    i = h.find('id="s-condition-filter"')
    t = h.find('<h2 class="section-title" id="s-cst-pricing-strategy">')
    if i < 0 or t < 0:
        return h
    s = _sec_start(h, i)
    e = h.find("</section>", i) + len("</section>")
    sec = h[s:e]
    w0 = sec.find('<div class="wrap">') + len('<div class="wrap">')
    w1 = sec.rfind("</div>")
    body = sec[w0:w1]
    body = body.replace('id="s-condition-filter">Condition Filter</h2>',
                        'id="s-moving-the-needle">Moving The Needle</h2>', 1)
    body = re.sub(r'<p class="needle-lede">.*?</p>',
                  f'<p class="needle-lede">{NEEDLE_SUB}</p>', body, count=1, flags=re.S)
    h = h[:s] + h[e:]
    t = h.find('<h2 class="section-title" id="s-cst-pricing-strategy">')
    return h[:t] + body + '<div style="height:44px"></div>' + h[t:]


def _comps_gauges(p, uc, dm, sr):
    """The three gauges under the comps (Casey, 18 Dec 2026):
    1. % of Homes Under Contract, headed Buyer's / Neutral / Seller's Market
       (the gauge's own bands: under 40% Buyer's, 40-60% Neutral, over 60%
       Seller's);
    2. Average Days on Market for the whole market (the MSS figure for the
       home's market), falling back to the local Active & Pending card;
    3. Success Rate.
    The other two cards get an empty header row so the bars stay level."""
    def head(card, text="&nbsp;", cls=""):
        i = card.find('<div class="cmi-head"')
        return card if i < 0 else card[:i] + f'<div class="cmi-mkt {cls}">{text}</div>' + card[i:]
    if uc:
        m = re.search(r'<div class="cmi-n">\s*([\d.]+)%', uc)
        if m:
            v = float(m.group(1))
            text, cls = (("Buyer&rsquo;s Market", "red") if v < 40 else
                         ("Neutral Market", "yel") if v <= 60 else ("Seller&rsquo;s Market", "grn"))
            uc = head(uc, text, cls)
    mk = p.get("market") or {}
    try:
        import json
        cache = json.loads((market_freeze.src("market_cache.json")).read_text())
        avg = ((cache.get(mk.get("slug") or "") or {}).get("stats") or {}).get("avg_dom")
        avg = int(float(str(avg).strip())) if avg not in (None, "") else None
    except (ValueError, OSError):
        avg, cache = None, {}
    if avg is not None:
        import build_portal as _bp
        card = _bp.cmi_card("dom", avg, shared=True)
        card = card.replace("Average Days on Market (Active &amp; Pending)", "Average Days on Market (All Homes)")
        name = mk.get("name") or "this market"
        card = re.sub(r'<div class="cmi-d">.*?</div>', '<div class="cmi-d">All homes in this market</div>', card, count=1)
        if "cmi-head" in card:
            dm = card
    if dm:
        dm = head(dm)
    if not sr:
        # A market page with no 90-day block (New Homes; first 410 John
        # Marshall, 22 Dec 2026): Success Rate from the MSS cache.
        rate = str(((cache.get(mk.get("slug") or "") or {}).get("stats") or {}).get("success_rate") or "").strip()
        if re.fullmatch(r"\d+%", rate):
            import build_portal as _bp
            sr = _bp.cmi_card("success_rate", rate, shared=True)
    if sr:
        sr = head(sr)
    return uc, dm, sr


# Casey, 17 Dec 2026: the three recovery outcomes, word for word in spirit --
# shared by the Roadmap, the Pricing Strategy Summary and the Recovery Email.
RECOVERY_BOX_LINES = {
    "offers": ["The lower price may bring in offers before the home goes back on the market.",
               "Highest and best offers with no contingencies are preferred.",
               "Offers should be above list price to be considered.",
               "Listen to your Realtor&rsquo;s advice."],
    "few": ["A few people call, but no offers.",
            "Bring the home back on the market after 7&ndash;10 days at the reduced price."],
    "none": ["The reduction is not enough to generate contracts.",
             "Relaunch $50,000 under the reduced price."],
}


def _plan_section(h, p):
    """Replace CST Pricing Strategy (through The Test on a recovery, through
    Predictive Analysis on a new listing) with the plan: a Step One box,
    three boxes and the "best way to get" lines."""
    rec = p.get("recovery") or {}
    v = p.get("values") or {}
    m = lambda x: f"${int(x):,}"
    from roadmap_story import short_money as k
    def card(label, lines, x, star):
        # Same border width on every box so the prices line up (Casey, 10 Dec 2026).
        return ('<div class="value-card" style="border:2px solid ' + ("#C9A24A" if star else "#E3DCCB") + ';">'
                f'<h3>{label}</h3><div class="value-num">{m(x)}</div>'
                "<ul>" + "".join(f"<li>{l}</li>" for l in lines) + "</ul></div>")
    def card_b(label, lines, x, star):
        # Price at the foot of the box; the grid stretches the boxes to one
        # height, so the three prices line up (Casey, 17 Dec 2026).
        return ('<div class="value-card" style="display:flex;flex-direction:column;border:2px solid '
                + ("#C9A24A" if star else "#E3DCCB") + ';">'
                f'<h3>{label}</h3>'
                "<ul>" + "".join(f"<li>{l}</li>" for l in lines) + "</ul>"
                + (f'<div class="value-num" style="margin-top:auto;padding-top:14px;">{m(x)}</div>' if x else "")
                + "</div>")
    def box(big, small):
        return ('<div style="max-width:860px;margin:10px auto 30px;padding:26px 28px;text-align:center;'
                'background:#1F2A44;border:2px solid #C9A24A;border-radius:10px;">'
                '<div style="font:700 13px Georgia,serif;letter-spacing:.2em;text-transform:uppercase;color:#E9C77B;margin-bottom:8px;">Step One</div>'
                f'<div style="font:700 32px/1.25 \'Playfair Display\',Georgia,serif;color:#fff;">{big}</div>'
                f'<div style="font:italic 19px/1.45 Georgia,serif;color:#F2EDE2;margin-top:10px;">{small}</div></div>')
    s = h.find('id="s-cst-pricing-strategy"')
    if s < 0:
        return h
    if p.get("listing_status") == "recovery":
        top, soft, hard = rec.get("temp_off_price"), rec.get("soft_override"), rec.get("hard_override")
        e = h.find("What Buyers And Their Agents NEED to See")
        if not (top and soft and hard) or e < s:
            return h
        e = _sec_start(h, e)
        title, kind = "CST Recovery Plan", "Recovery"
        intro = ("After a thoughtful review of current market conditions, the condition of the home, buyer comments "
                 "and the lot premium/discount, a Recovery Strategy is developed like this:")
        # Casey, 8 Dec 2026 -- Step One, the three outcomes and their bullets.
        step = box(f"Drop the price to {m(top)}<br>and go Temp Off within 24 hours.",
                   "It dangles the home in front of a new buyer pool and immediately takes it away.")
        # Casey, 17 Dec 2026 (1926 Hull): new wording for the three outcomes,
        # and the prices sit at the bottom of each box, aligned across them.
        # Casey, 17 Dec 2026: "First box no value".
        cards = (card_b("Offers Come In", RECOVERY_BOX_LINES["offers"], None, True)
                 + card_b("A Few Interested Parties", RECOVERY_BOX_LINES["few"], soft, False)
                 + card_b("No One Calls", RECOVERY_BOX_LINES["none"], hard, False))
        hi, lo = top, hard
        # Casey, 17 Dec 2026 (1926 Hull): "the best way to get $1.6 is ask
        # $1.5" -- a property can set the best-way pair by hand.
        _bw = (p.get("recovery") or {}).get("best_way") or {}
        if _bw.get("get") and _bw.get("ask"):
            hi, lo = int(_bw["get"]), int(_bw["ask"])
    else:
        # Casey, 8 Dec 2026: "Change portal lineup like Recovery" -- every new
        # listing gets the same lineup, with the worksheet's new-listing line
        # as the Launch Plan.
        lf = p.get("_launch") or {}
        pv, cs, fb, dp = (lf.get("preview") or v.get("preview_override"),
                          lf.get("coming_soon") or v.get("coming_soon_override"),
                          lf.get("fallback") or v.get("fallback_override"),
                          lf.get("deep") or v.get("deep_override"))
        if not (pv and cs and fb and dp):
            return h
        pa = h.find(">Predictive Analysis</h2>")
        if pa < 0:
            pa = h.find(">The Launch</h2>")
        if pa < s:
            return h
        e = h.find("</section>", pa) + len("</section>")
        title, kind = "CST Pricing Strategy", "Launch"  # Casey, 11 Dec 2026: "CST Pricing Strategy, not launch plan"
        intro = ("After a thoughtful review of current market conditions, the condition of the home "
                 "and the lot premium/discount, a Pricing Strategy is developed like this:")
        step = box(f"Preview the home at {m(pv)}.",
                   "Agents and their buyers see it first, before it reaches the open market.")
        # Casey, 10 Dec 2026: "Coming Soon, then Less than 5 showings Go Live
        # at ..., No showings Go Live at ...".
        # The price is readjusted during Coming Soon, before the home goes
        # Active -- never a fall back after it is live (Casey, 10 Dec 2026).
        cards = (card("Coming Soon", [f"Go Coming Soon at {m(cs)}.", "Build the buyer pool before the home goes Active."], cs, True)
                 + card("Less Than 5 Showings", ["Fewer than 5 showings during Coming Soon.", f"Go live at {m(fb)}."], fb, False)
                 + card("No Showings", ["No showings during Coming Soon.", f"Go live at {m(dp)}.",
                                        "This should bring in the maximum buyer pool and the highest price."], dp, False))
        # Casey, 21 Dec 2026 (13639 Orchard): "250 is floor" -- the Fall Back is
        # the floor, so the No Showings box goes and nothing sits below it.
        if v.get("price_floor") and dp <= fb == int(v["price_floor"]):
            cards = (card("Coming Soon", [f"Go Coming Soon at {m(cs)}.", "Build the buyer pool before the home goes Active."], cs, True)
                     + card("Less Than 5 Showings", ["Fewer than 5 showings, or none, during Coming Soon.", f"Go live at {m(fb)}.",
                                                     "This is the floor. There is no further reduction."], fb, False))
        # Casey, 11 Dec 2026: "the best way to get (Preview) is ask (Fall Back)".
        hi, lo = pv, fb
    s = _sec_start(h, s)
    plan = (
        f'<section class="rv-plan" style="padding:56px 0 40px;"><div class="wrap">'
        + (('<h2 class="section-title" id="s-authenticated-values">Authenticated Values</h2>'
            + p.get("_values_html", "") + '<div style="height:44px"></div>')
           if p.get("_values_html") else "")
        + f'<h2 class="section-title" id="s-cst-pricing-strategy">{title}</h2>'
        f'<p class="section-sub" style="font-size:19px;">{intro}</p>'
        + step + '<p class="section-sub">Then the buyers decide the next step.</p>'
        + ('<div class="values-grid three">' if cards.count('class="value-card') != 2 else
           '<div class="values-grid three two" style="grid-template-columns:repeat(auto-fit,minmax(240px,1fr));max-width:680px;margin-left:auto;margin-right:auto;">')
        + cards + '</div>' + p.get("_sold_html", "") +
        '<div class="want-ask" style="max-width:820px;margin:28px auto 6px;text-align:center;'
        'font:italic 700 24px/1.45 \'Playfair Display\',Georgia,serif;color:#1F2A44;">'
        # Casey, 8 Dec 2026: "The best way to get $950, or more, is ask $850.
        # The best way to get 850 is ask 950."
        # "best_way_lines" on the property: Casey's own two lines (24938 Dahlia
        # Manor, 26 Dec 2026), used wherever this or "If you want" appears.
        + ("<br>".join(p["best_way_lines"]) if p.get("best_way_lines") else
           f'The best way to get {k(hi)}, or more, is to ask {k(lo)}.<br>The best way to get {k(lo)} is to ask {k(hi)}.'
           if hi != lo else "") + '</div>'
        # Casey, 12 Dec 2026: "Add a link under [the best-way line] that takes
        # them to price range of our track record at bottom of the page."
        + ((f'<p class="tr-jump" style="text-align:center;margin:10px auto 0;">'
            f'<a href="#track-record-range" onclick="var t=document.getElementById(\'track-record-range\');'
            f'if(t){{t.scrollIntoView({{behavior:\'smooth\'}});return false;}}" '
            f'style="font:italic 18px/1.4 Georgia,serif;color:#8A6A2E;text-decoration:underline;'
            f'text-underline-offset:3px;">{'See how our sales closest to ' + k(cs) + ' actually sold' if 'data-near="1"' in h else 'See how our homes listed near ' + k(cs) + ' actually sold'} &rarr;</a></p>')
           if kind == "Launch" and 'id="track-record-range"' in h else "")
        + '</div></section>\n')
    return h[:s] + plan + h[e:]


def slim(h, full_name, p=None):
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
    # 3. folded sections: the heading stays, the rest opens from a link.
    #    Casey, 2 Dec 2026: Current Market Conditions; then "engine picture
    #    appears only on dropdown, Lot filter is drop down called The Lot,
    #    Marketing and Negotiating Strategy are both drop downs".
    eng_t = ("Look under the hood at the Pricing Engine" if (p or {}).get("engine_fold_full")
             else "Show the CST Pricing Engine")
    rec = (p or {}).get("listing_status") == "recovery"
    # Casey, 5 Dec 2026: on a Recovery Roadmap the engine, the lot and the
    # market are all shown open.
    h = _fold_div(h, '<div class="eng">', eng_t, open_=rec)
    # Casey, 3 Dec 2026: "Market filter should default to open with
    # headlines gauges, maps and listings."
    h = _fold(h, r'<h2 class="section-title" id="s-market-filter">.*?</h2>', "Current Market Conditions", open_=True)
    # Casey, 2 Dec 2026: the heading stays "Lot Filter" (not "The Lot").
    # Casey, 18 Dec 2026 (Sample): "you can show the lot window open" ("lot_open": true).
    h = _fold(h, r'<h2 class="section-title">Lot Filter</h2>', "Show the Lot Filter",
              open_=rec or bool((p or {}).get("lot_open")))
    h = _fold(h, r'<h2 class="section-title">Marketing</h2>', "Show the Marketing Strategy")
    h = _fold(h, r'<h2 class="section-title">Negotiation</h2>', "Show the Negotiating Strategy")
    if "mf-fold" in h:
        h = h.replace("</body>", FOLD_ASSETS + "</body>", 1)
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
    import os as _os
    if _os.environ.get("SLIM_DUMP"):
        Path(_os.environ["SLIM_DUMP"]).write_text(h, encoding="utf-8")
    full = out / f"{pre}_Full_Roadmap.html"
    if p.get("listing_status") == "recovery":
        h = recovery(h, p)
    elif p.get("listing_status") not in ("sold", "pending") and "<!--LINEUP-->" not in h:
        # Casey, 8 Dec 2026: "Change portal lineup like Recovery" (all new listings).
        h = _recovery_trim(h, p).replace("</body>", "<!--LINEUP--></body>", 1)
    # Casey, 7 Dec 2026: the sites pull the week's market stats and headlines
    # from the live MSS themselves (live_mss.py) -- no weekly rebuilds.
    import live_mss
    if "live_mss:" not in h:
        h = h.replace("</body>", live_mss.script(p) + "</body>", 1)
    live_mss.write_redirects(out)
    if "<!--SLIM-->" not in h:
        full.write_text(h, encoding="utf-8")
    s = slim(h, full.name, p)
    rm.write_text(s, encoding="utf-8")
    idx = out / "index.html"
    if idx.exists() and 'class="rm-hero"' in idx.read_text(encoding="utf-8", errors="ignore"):
        idx.write_text(s, encoding="utf-8")
    return full.name
