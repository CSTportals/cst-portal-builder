#!/usr/bin/env python3.12
"""Standing-rules check for every portal this system builds.

Casey, 17 Oct 2026: "We have had some inconsistencies with picture in
headers, missing amenities and maps, ordering issues. Any way we could lock
it down so these issues happen less often?"

Every rule that has had to be fixed by hand is an assertion here. Run it
after a build and it either prints a clean line for the property or names
exactly what is missing, so a portal cannot quietly ship without its hero
photo, its amenities, its map, its links, or in the wrong section order.

    python3.12 check_portal.py                 # every property
    python3.12 check_portal.py 344_hites       # one, by prefix or file

Exit code is 1 when anything FAILS, so it can gate a batch build.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"


def _load(path):
    """A property file as the builders see it — overrides folded in.

    Any tool that reads a property file has to apply the overrides, or it
    checks a different property than the one that gets built. This was not
    hypothetical: 6029 Erinblair moved its buyer address into an `overrides`
    block and the collision check immediately reported a conflict that the
    build itself had already resolved.

    Silent here: the build log is where overrides are announced, and a check
    that reprints them buries the findings.
    """
    import overrides as ov
    p = json.loads(Path(path).read_text(encoding="utf-8"))
    __import__("market_freeze").activate(p)   # the Sample is checked against its own week
    import private_label as _plr; _plr.resolve(p)
    ov.apply(p, note=lambda _m: None)
    return p


def _address_clash(p):
    """Another property that deploys its buyer portal to the same address.

    One name per street makes the buyer namespace thin, and the protocol doc
    has warned since 10 Oct 2026 that two properties on the same street
    "would collide silently and one would serve the other's portal."
    6029 and 6032 Erinblair Loop were the first real pair and nothing
    checked for it, so the check exists now instead of the warning.

    Compares the address each portal is actually published to, so a pair
    that collides by convention passes once one of them carries an override.
    Returns (that property's street address, the shared URL) or None.
    """
    import build_portal as bp

    def addr_of(q):
        qb = q.get("buyer_portal") or {}
        return ((qb.get("deploy_to") or qb.get("url") or "").rstrip("/")
                or (f"https://{bp.buyer_slug(q)}.netlify.app"
                    if bp.buyer_slug(q) else None))

    mine, me = addr_of(p), (p.get("address") or "").strip().lower()
    if not mine:
        return None
    for f in sorted((HERE / "properties").glob("*.json")):
        if f.name.startswith("_"):
            continue
        try:
            q = _load(f)
        except Exception:                                   # noqa: BLE001
            continue
        if (q.get("address") or "").strip().lower() == me:
            continue
        if addr_of(q) == mine:
            return (q.get("address") or f.stem, mine)
    return None

# The Roadmap order Casey locked down on 16 Oct 2026. Comparables first,
# Authenticated Values next, no Reality Check, then the needle, the
# competition, the strategy, and the Test at the end.
ROADMAP_ORDER = [
    "Appraisal-Quality Comparable Analysis",
    "Price Authenticated by CST Pricing Team",
    "Condition Filter",
    "Market Filter",
    "CST Pricing Strategy",
    "The Test",
    "Preview",
    "Coming Soon",
]
# Casey, 19 Oct 2026: "Recovery roadmap should still have customary and
# premium pages over before Recovery strategy." Same valuation group, in the
# same order, with the two recovery sections where Predictive Analysis would
# be -- and Current Competition held back to sit under them, because the
# Buyer Portal card belongs straight after the competition.
# Casey, 22 Nov 2026: recovery Roadmaps now follow the standard order --
# Current Competition before the CST Pricing Strategy.
RECOVERY_ROADMAP_ORDER = [
    "Appraisal-Quality Comparable Analysis",
    "Price Authenticated by CST Pricing Team",
    "Condition Filter",
    "Market Filter",
    "CST Pricing Strategy",
    "Reconciling Value and Price",
    "The Test",          # Casey, 24 Nov 2026: was "Recovery Strategy"
]
# Casey, 8 Dec 2026: "Change portal lineup like Recovery" -- new listings run
# comps (with gauges), the CST Launch Plan, Market, Condition, Lot.
LAUNCH_PLAN_ORDER = [
    "Appraisal-Quality Comparable Analysis",
    "CST Launch Plan",
    "Market Filter",
    "Condition Filter",
    "Lot Filter",
]
# Casey, 11 Dec 2026 -- THE LOCKED NEW-LISTING ROADMAP. Every section must be
# there, in this order: Appraisal-Quality comps (comp map, properties,
# gauges), Authenticated Values, CST Pricing Strategy, Market Filter (actives
# and contracts, gauges), Condition Filter, Marketing Plan link, Negotiating
# Strategy link, Buyer Portal, track record with the price range highlighted.
NEW_LISTING_LOCK = [
    "Appraisal-Quality Comparable Analysis",
    "Authenticated Values",
    "CST Pricing Strategy",
    "Market Filter",
    "Condition Filter",
    "Marketing",
    "Negotiation",
    "List Price Rarely Means Sales Price",
]
# Casey, 17 Dec 2026: recoveries mirror the new listings -- Authenticated
# Values right under the comps.
RECOVERY_PLAN_ORDER = [
    "Appraisal-Quality Comparable Analysis",
    "Authenticated Values",
    "CST Recovery Plan",
    "Market Filter",
    "Condition Filter",
    "Lot Filter",
]
# The one-page sheet keeps Reality Check at the bottom, after the prices.
SUMMARY_ORDER = [
    "Authenticated Values Based on Appraisal-Quality Comparables",
    "Current Market Conditions",
    "Preview",
    "Coming Soon",
    "The Launch",
    "Reality Check",
]


class Report:
    def __init__(self, name):
        self.name, self.fail, self.warn = name, [], []

    def bad(self, msg):
        self.fail.append(msg)

    def soft(self, msg):
        self.warn.append(msg)

    def check(self, cond, msg, hard=True):
        if not cond:
            (self.bad if hard else self.soft)(msg)
        return bool(cond)


def pages(pdf):
    try:
        out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True,
                             text=True).stdout
        m = re.search(r"^Pages:\s+(\d+)", out, re.M)
        return int(m.group(1)) if m else None
    except OSError:
        return None


def headings(html, classes):
    pat = r'class="(?:%s)"[^>]*>([^<]+)<' % "|".join(classes)
    return [h.strip() for h in re.findall(pat, html)]


def first_threshold_under(customary):
    inc = 25_000 if customary < 500_000 else 50_000
    return (int(customary) // inc) * inc - 1


def check_property(path):
    p = _load(path)
    pre = p.get("prefix") or Path(path).stem
    r = Report(pre)
    b = p.get("buyer_portal") or {}
    assets = HERE / (p.get("asset_dir") or "")
    sell = OUT / pre
    buy = OUT / f"{pre}_Buyer"

    # ---- the header photo, in BOTH places it is read from ---------------
    hero = p.get("hero_photo")
    if r.check(hero, "no hero_photo at the property root — the seller "
                     "portal, Roadmap, Pricing Summary and Buyer Report "
                     "cover all read it from there, not from buyer_portal"):
        r.check((assets / hero).exists(),
                f"hero_photo {hero} is not in {p.get('asset_dir')}")
    # The buyer page falls back to the property's own hero, so only a
    # property with neither is actually headerless.
    bhero = b.get("hero_photo") or hero
    if b:
        if r.check(bhero, "no hero photo anywhere — the buyer page header "
                          "will be a blank gradient"):
            bdir = HERE / (b.get("asset_dir") or p.get("asset_dir") or "")
            r.check((bdir / bhero).exists() or (assets / bhero).exists(),
                    f"the buyer portal's hero {bhero} is not in "
                    f"{bdir.name} or {assets.name}")

    # ---- the buyer portal's standing sections ---------------------------
    if b:
        ams = b.get("amenities") or []
        titles = [g.get("title") for g in ams]
        r.check(ams, "no Amenities and Transportation on the buyer portal")
        for want in ("Dining", "Shopping", "Getting Around"):
            r.check(any(want in (t or "") for t in titles),
                    f"Amenities is missing its {want} group", hard=False)
        for g in ams:
            n = len(g.get("items") or [])
            r.check(n >= 3, f'Amenities group "{g.get("title")}" has only '
                            f"{n} entries — the standard is 6", hard=False)

        lm = b.get("locator_map") or {}
        if r.check(lm, "no locator_map — The Neighborhood map will not "
                       "render on the buyer portal"):
            r.check(lm.get("center", {}).get("lat"),
                    "locator_map has no center coordinate")
            pins = lm.get("pins") or []
            r.check(len(pins) >= 6,
                    f"locator_map has only {len(pins)} pins", hard=False)
            for q in pins:
                if not (q.get("lat") and q.get("lng")):
                    r.bad(f'map pin "{q.get("name")}" has no coordinate')
            # A pin with no "min" is fine on the property file: the builder
            # computes the time from the coordinates and logs that it did.
            # What matters is that the built key carries times, checked below.

        r.check(b.get("schools"), "no schools on the buyer portal", hard=False)
        # Casey, 2 Dec 2026: "Moving forward, buyer portals still need
        # amenities maps and The Lot info."
        # Casey, 4 Dec 2026 -- BUYER_PORTAL_TEMPLATE.md
        r.check(len(b.get("feature_headlines") or []) == 4,
                "buyer portal should have four headlines (see BUYER_PORTAL_TEMPLATE.md)", hard=False)
        r.check(isinstance(b.get("features"), dict) and len(b["features"]) == 2,
                "Features & Updates should be two groups: Top Features | Updates & Improvements", hard=False)
        r.check(b.get("amenities") and b.get("locator_map"),
                "buyer portal has no amenities list and neighborhood map")
        r.check("condo" in str(p.get("property_type", "")).lower()
                or bool((b.get("lot") or {}).get("omit"))
                or len(((b.get("lot") or {}).get("polygon")) or []) >= 3,
                "buyer portal has no lot (add buyer_portal.lot with the parcel polygon)")
        r.check(b.get("snapshot"), "no Market Snapshot block on the buyer "
                                   "portal", hard=False)
        r.check(b.get("facts"), "no facts strip on the buyer portal")

        # Casey, 20 Oct 2026: "Totally renovated is the most important
        # headline of any listing. Make it the lead headline when you see
        # it." So a portal that says renovated ANYWHERE but does not lead
        # with it is burying the strongest thing it has to say.
        _fh = b.get("feature_headlines") or []
        if _fh:
            _txt = json.dumps([b.get("features"), b.get("highlights"),
                               b.get("headline"), _fh[1:]]).lower()
            if "renovat" in _txt and "renovat" not in _fh[0]["head"].lower():
                r.soft("this home reads as renovated but the lead headline is "
                       f'"{_fh[0]["head"]}" — Totally Renovated goes first')

        # ---- the two portals linking to each other ----------------------
        r.check(p.get("portal_url"),
                "no portal_url — the buyer portal and the Local Market "
                "Snapshot have nothing to link back to")
        r.check(b.get("live") is True,
                'buyer_portal "live" is not true, so the seller portal shows '
                "the example link instead of this home's buyer portal",
                hard=False)

        # ---- the buyer address can only belong to one house ---------------
        # One name per street makes the namespace thin, and the protocol doc
        # has warned since 10 Oct that two properties on the same street
        # "would collide silently and one would serve the other's portal."
        # 6029 and 6032 Erinblair Loop are the first real pair, and nothing
        # checked for it — so the check exists now rather than the warning.
        # The test is the address each portal ACTUALLY deploys to, not the
        # slug: a pair that collides by convention is fine once one of them
        # carries an override, which is how 6029 Erinblair was settled.
        _clash = _address_clash(p)
        if _clash:
            r.check(False,
                    f"buyer address {_clash[1]} is also {_clash[0]}'s — one "
                    "of these portals would serve the other. Set "
                    '"deploy_to" and "url" on one of them.')

    # ---- the pricing rule -----------------------------------------------
    v = p.get("values") or {}
    if v.get("customary") and not v.get("coming_soon_override"):
        want = first_threshold_under(v["customary"])
        f = sell / f"{pre}_Pricing_Strategy_Summary.html"
        if f.exists():
            h = f.read_text(encoding="utf-8")
            m = re.search(r"Coming Soon Price.*?ps-v\">\$([\d,]+)<", h, re.S)
            if m:
                got = int(m.group(1).replace(",", ""))
                # A buyer's market may take the safe haven, which is lower.
                r.check(got <= want,
                        f"Coming Soon is ${got:,}, above the first threshold "
                        f"under Customary Value (${want:,}) — the 16 Oct "
                        "institutional rule allows no exceptions")

    # ---- the built documents --------------------------------------------
    rm = sell / f"{pre}_Roadmap.html"
    if rm.exists():
        h = rm.read_text(encoding="utf-8")
        # Casey, 31 Oct 2026: "Make these maps a part of every seller roadmap."
        _mm = p.get("market_map") or {}
        r.check(bool(_mm.get("solds")) and 'id="rmmSold"' in h,
                "Roadmap has no Comparable Sales map -- add market_map.solds "
                "(Google Places coordinates + each home's own Customary Value)",
                hard=not (p.get("buyer_portal") or {}).get("sponsor"))
        # Casey, 2 Nov 2026: "All seller portals need maps for comps and
        # competition."
        r.check(bool(_mm.get("listings")) and 'id="rmmList"' in h,
                "Roadmap has no competition map -- add market_map.listings "
                "(actives, A/C and pending, each with its own Customary Value)",
                hard=not (p.get("buyer_portal") or {}).get("sponsor"))
        # Casey, 13 Nov 2026: comps colored red / yellow / green, which needs
        # each sold's DOM and list price; listings only Active, A/C, Pending.
        _sp = (p.get("buyer_portal") or {}).get("sponsor")
        _nocol = [a.get("address") for a in _mm.get("solds") or []
                  if (a.get("dom") is None and not a.get("closed_in")) or not a.get("list")]
        r.check(not _nocol, "Comparable Sales map: no DOM / list price for "
                + ", ".join(map(str, _nocol)) + " -- those pins cannot be colored",
                hard=not _sp)
        _bad = [f'{a.get("address")} ({a.get("status")})' for a in _mm.get("listings") or []
                if a.get("status") not in ("Active", "Active Under Contract", "Pending", "Coming Soon", "Temp Off")]
        r.check(not _bad, "Current Market map: status must be Active, Coming Soon, Temp Off, Active Under "
                "Contract (A/C) or Pending -- " + ", ".join(_bad), hard=not _sp)
        # Casey, 13 Nov 2026: every new listing ships the Sample Buyer Portal
        # tile (until the home has a real gallery) and a small buyer portal.
        try:
            from build_portal import buyer_portal_ready, is_example_home
            _ix = sell / "portal.html" if (sell / "portal.html").exists() else sell / "index.html"
            import agent_links as _al            # Casey's sample stays off another agent's site
            if (p.get("buyer_portal") and not _sp and not _al.wanted(p) and not is_example_home(p)
                    and not buyer_portal_ready(p) and _ix.exists()):
                r.check("buymacarthur" in _ix.read_text(encoding="utf-8"),
                        "Seller portal has no Sample Buyer Portal tile")
            if p.get("buyer_portal") and not _sp and not is_example_home(p):
                r.check((sell.parent / f"{pre}_Buyer_Small" / "index.html").exists(),
                        "no small buyer portal -- run build_buyer_portal.py (it "
                        "writes <prefix>_Buyer_Small beside the full one)")
        except ImportError:
            pass
        secs = headings(h, ["section-title", "rc-head", "test-head"])
        r.check("Reality Check" not in secs,
                "the Roadmap still carries a Reality Check — it came off on "
                "16 Oct")
        rec = p.get("listing_status") == "recovery"
        # Casey, 8 Dec 2026: a recovery with a Temp Off price runs comps,
        # Market Filter, CST Recovery Plan, then Condition and Lot.
        order = ((RECOVERY_PLAN_ORDER if (p.get("recovery") or {}).get("temp_off_price") else RECOVERY_ROADMAP_ORDER)
                 if rec else (NEW_LISTING_LOCK if "Authenticated Values" in secs
                              else LAUNCH_PLAN_ORDER if "CST Launch Plan" in secs else ROADMAP_ORDER))
        if p.get("needle_after_values") and "Moving The Needle" in secs:
            # Casey, 18 Dec 2026: Moving The Needle (was the Condition
            # Filter) sits between Authenticated Values and the plan.
            order = [x for x in order if x != "Condition Filter"]
            _k = next((j for j, x in enumerate(order) if x in ("CST Pricing Strategy", "CST Recovery Plan")), len(order))
            order = order[:_k] + ["Moving The Needle"] + order[_k:]
        want = [s for s in order if s in secs]
        got = [s for s in secs if s in order]
        r.check(got == want,
                f"{'recovery ' if rec else ''}Roadmap sections are out of "
                "order: " + " / ".join(x.replace("&trade;", "") for x in got))
        lock_agent_links(r, p, h)
        lock_pm_alert(r, p, h)
        if 'class="es-press"' in h:
            import press_release as _pr
            r.check(_pr.STAMPED.search(h), "LOCK: no build date, so new press releases would miss this Roadmap (press_release.stamp)")
        if not rec and p.get("listing_status") not in ("sold", "pending"):
            lock_new_listing(r, p, h, secs)
        elif rec:
            lock_exec_summary(r, p, h)
            lock_buyer_summary(r, p)
        if rec:
            # Casey, 8 Dec 2026: a recovery with a "Lower price and go temp
            # off" price carries the CST Recovery Plan in place of the
            # pricing strategy, Reconciling and The Test.
            musts = (("Authenticated Values", "CST Recovery Plan") if (p.get("recovery") or {}).get("temp_off_price")
                     else ("Reconciling Value and Price", "The Test"))
            for must in musts:
                r.check(must in secs,
                        f"recovery Roadmap has no {must} section")
        if "Appraisal-Quality Comparable Analysis" not in secs:
            r.soft("no comparable analysis on the Roadmap — no comps on "
                   "the property file")
    else:
        r.soft("no Roadmap built yet")

    # Casey, 17 Oct 2026: every market update carries four gauges — % under
    # contract and average days on market, then the 30 day and 14 day reads.
    for doc, cls in ((f"{pre}_Roadmap.html", "cmi-t"),
                     (f"{pre}_Pricing_Strategy_Summary.html", "ps-tile-t"),
                     (f"{pre}_Local_Market_Snapshot.html", "cmi-t")):
        f = sell / doc
        if f.exists() and "cmi-wrap" in f.read_text(encoding="utf-8"):
            n = f.read_text(encoding="utf-8").count(f'class="{cls}"')
            # Four since 17 Oct; five once the market carries the success
            # rate the October 12 MSS added. Fewer than four is the fault.
            r.check(n in (4, 5),
                    f"{doc} market update shows {n} gauges, not four or five",
                    hard=False)

    ps = sell / f"{pre}_Pricing_Strategy_Summary.html"
    if ps.exists():
        secs = headings(ps.read_text(encoding="utf-8"),
                        ["ps-head", "ps-head ps-center"])
        if p.get("listing_status") != "recovery":
            want = [s for s in SUMMARY_ORDER if s in secs]
            got = [s for s in secs if s in SUMMARY_ORDER]
            r.check(got == want,
                    "Pricing Summary sections are out of order: "
                    + " / ".join(got))
            r.check(secs and secs[-1] == "Reality Check",
                    "Reality Check is not the last section on the Pricing "
                    "Summary", hard=False)

    # Casey, 18 Oct 2026: "For Pricing strategy back page use this track
    # record on all summaries." One record, every sheet — so a Summary whose
    # back page carries some other track record is a build that missed.
    if ps.exists():
        h = ps.read_text(encoding="utf-8")
        if "tr-band-t" in h:
            # The band is titled "Track Record Comparison" from 18 Oct, so
            # the title no longer says WHICH record is in the table. Count
            # the rows against the record page instead: that is the fact the
            # check exists to protect, and it survives a rename.
            src = HERE / "templates" / "CST_Resales.html"
            want = None
            if src.exists():
                # Body rows only: the <thead> carries a <tr> of its own.
                body = re.search(r"<tbody>(.*?)</tbody>",
                                 src.read_text(encoding="utf-8"), re.S)
                want = len(re.findall(r"<tr>", body.group(1))) if body else None
            got = len(re.findall(r'<tr><td class="tr-a"', h))
            r.check(want is None or got == want,
                    f"the Pricing Summary back page has {got} sales, the CST "
                    f"resale record has {want} — rebuild this property")

    for doc, limit in ((f"{pre}_Buyer_Report.pdf", 2),
                       # Casey, 21 Dec 2026: the 2-page Executive Summary takes
                       # the place of the Pricing Summary; the track record
                       # is its own 2-page document.
                       (f"{pre}_Pricing_Strategy_Summary.pdf", 2),
                       (f"{pre}_Track_Record.pdf", 2)):
        f = sell / doc
        if f.exists():
            n = pages(f)
            r.check(n is None or n <= limit,
                    f"{doc} is {n} pages — the limit is {limit}")

    # ---- the buyer portal's copy of the printable report ----------------
    if b.get("pricing_pdf"):
        a, c = sell / b["pricing_pdf"], buy / b["pricing_pdf"]
        if a.exists() and c.exists() and b.get("sponsor"):
            # A sponsored portal carries its own sponsor-branded render of
            # the report; it must just be newer than the seller's.
            r.check(c.stat().st_mtime >= a.stat().st_mtime,
                    "the sponsored Buyer Report in the buyer portal is older "
                    "than the seller's -- rebuild the buyer portal")
            r.check(pages(c) is None or pages(c) <= 2,
                    f"sponsored Buyer Report is {pages(c)} pages -- the limit is 2")
        elif a.exists() and c.exists():
            # roadmap_email.py appends its link change to the PDF, so the two
            # copies share every byte up to the end of the shorter one.
            _x, _y = a.read_bytes(), c.read_bytes()
            r.check(_x.startswith(_y) or _y.startswith(_x),
                    "the Buyer Report inside the buyer portal is NOT the one "
                    "in the seller folder — rebuild the seller portal first, "
                    "then the buyer portal")
        elif a.exists() and not c.exists():
            r.soft("buyer portal has not been built since the report was")

    # ---- the buyer page actually carries its sections --------------------
    bi = buy / "index.html"
    if bi.exists():
        h = bi.read_text(encoding="utf-8")
        if 'id="locmap"' in h:
            r.check(re.search(r'class="locmap-key"', h)
                    and re.search(r"\d+\s*min", h),
                    "the neighborhood map key carries no times")
        for needle, what in (("am-block", "Amenities and Transportation"),
                             ('id="locmap"', "The Neighborhood map"),
                             ("class=\"comps snap\"", "Market Snapshot")):
            r.check(needle in h, f"buyer portal has no {what} section",
                    hard=False)
        r.check("hero" not in h or bhero is None or bhero in h
                or "data:image" in h,
                "buyer portal header has no photo", hard=False)
    elif b:
        r.soft("buyer portal has not been built yet")
    lock_agent_only(r, p)
    lock_roadmap_email(r, p)
    return r


def lock_roadmap_email(r, p):
    """Casey, 26 Dec 2026: email links on the Roadmap site CC
    casey@caseysamson.com with the subject "Email from Roadmap"."""
    import roadmap_email
    d = HERE / "output" / p["prefix"]
    if d.exists():
        for name, uri in roadmap_email.wrong_links(d):
            r.check(False, f"LOCK: {name} email link is not CC Casey / 'Email from Roadmap': {uri}")


def lock_agent_only(r, p):
    """Casey, 26 Dec 2026: a private-label home highlights its agent alone. The
    Virginia's #1 team section, team photo and rankings stay off every page,
    email and PDF, unless the agent is in the team picture ("in_team_photo" in
    pl_agents.json: Ferris Eways, John Grzejka)."""
    import email, email.policy, shutil, subprocess
    import private_label as pl
    if pl.keeps_team_section(p.get("private_label")):
        return
    for d in (HERE / "output" / p["prefix"], HERE / "output" / f'{p["prefix"]}_Buyer'):
        if not d.exists():
            continue
        r.check(not (d / "CST_Team.jpg").exists(),
                f"LOCK: {d.name} carries the CST team photo on a private-label home")
        for f in sorted(d.iterdir()):
            if f.suffix == ".html":
                t = f.read_text(encoding="utf-8", errors="replace")
            elif f.suffix == ".eml":
                m = email.message_from_bytes(f.read_bytes(), policy=email.policy.default)
                t = "\n".join(x.get_content() for x in m.walk() if x.get_content_maintype() == "text")
            elif f.suffix == ".pdf" and shutil.which("pdftotext"):
                t = subprocess.run(["pdftotext", str(f), "-"], capture_output=True).stdout.decode("utf-8", "replace")
            else:
                continue
            for what in pl.team_claims(t):
                r.check(False, f"LOCK: {f.name} shows {what} on a private-label home")
    rm = HERE / "output" / p["prefix"] / f'{p["prefix"]}_Roadmap.html'
    if rm.exists():
        r.check('id="pl-letterhead"' in rm.read_text(encoding="utf-8"),
                "LOCK: Roadmap does not highlight the private-label agent")


def lock_new_listing(r, p, h, secs):
    """Casey, 11 Dec 2026: the new-listing Roadmap is locked. Fail the build
    if any main section is missing, or a value or price differs from the
    worksheet."""
    import re as _re
    for must in NEW_LISTING_LOCK:
        if must == "Condition Filter" and p.get("needle_after_values"):
            must = "Moving The Needle"
        r.check(must in secs, f"LOCK: Roadmap has no {must} section")
    def sec_html(title):
        i = h.find(f">{title}</h2>")
        if i < 0:
            return ""
        j = min([x for x in (h.find('<h2 class="section-title"', i + 10), len(h)) if x > 0])
        return h[i:j]
    money = lambda v: f"${int(v):,}"
    # Comps: comp map, properties, gauges
    c = sec_html("Appraisal-Quality Comparable Analysis")
    # Casey, 18 Dec 2026: with "comps_after_plan" the map, list and gauges sit
    # under Authenticated Values and the CST Pricing Strategy instead.
    if p.get("comps_after_plan", True):
        _i = h.find('class="rm-comps-after"')
        c = h[_i:h.find("</section>", _i)] if _i > 0 else ""
        r.check(_i > h.find(">CST Pricing Strategy</h2>") > 0
                and (h.find('id="s-market-filter"') < 0 or _i < h.find('id="s-market-filter"')),
                "LOCK: comps map and gauges must sit between the CST Pricing Strategy and the Market Filter")
    r.check('class="rmm"' in c, "LOCK: comps have no Comparable Sales map")
    r.check("cmi-card" in c, "LOCK: comps have no gauges")
    # Casey, 12 Dec 2026: three gauges under the comps, side by side.
    # 30 Dec 2026: a market whose own page gives no share ("% Under Contract: Not available", Prince William
    # County) has two gauges; an old share is never shown in its place.
    _st = ((json.loads(__import__("market_freeze").src("market_cache.json").read_text()).get((p.get("market") or {}).get("slug") or "") or {}).get("stats") or {})
    for g in ("Success Rate", "% of Homes Under Contract", "Average Days on Market"):
        if g.startswith("%") and _st and not _st.get("under_contract"):
            continue
        r.check(g in c, f"LOCK: comps gauges are missing {g}")
    # Authenticated Values = the worksheet
    v = p.get("values") or {}
    a = sec_html("Authenticated Values")
    for k, lab in (("dated", "Dated"), ("customary", "Customary"), ("premium", "Premium")):
        if v.get(k):
            r.check(money(v[k]) in a, f"LOCK: Authenticated Values does not show {lab} {money(v[k])} from the worksheet")
    r.check("Estimated Seller Net Proceeds" in a, "LOCK: no Seller Net pull-down under the Authenticated Values")
    # CST Pricing Strategy = the worksheet's new-listing line
    ps = sec_html("CST Pricing Strategy")
    for k, lab in (("preview_override", "Preview"), ("coming_soon_override", "Coming Soon"),
                   ("fallback_override", "Fall Back"), ("deep_override", "0 Showings")):
        if v.get(k):
            r.check(money(v[k]) in ps, f"LOCK: CST Pricing Strategy does not show {lab} {money(v[k])} from the worksheet")
    r.check("The best way to get" in ps, "LOCK: CST Pricing Strategy has no 'best way to get' line")
    # Market Filter: actives and contracts map, gauges
    m = sec_html("Market Filter")
    r.check('class="rmm"' in m, "LOCK: Market Filter has no map of actives and contracts")
    r.check("cmi-card" in m, "LOCK: Market Filter has no gauges")
    # Marketing Plan and Negotiating Strategy links
    r.check("Show the Marketing Strategy" in h, "LOCK: no Marketing Plan link")
    r.check("Show the Negotiating Strategy" in h, "LOCK: no Negotiating Strategy link")
    # Buyer Portal card
    bp = max(h.find('class="bpv"'), h.find('class="bp-hero-card"'))
    r.check(bp > 0, "LOCK: no Buyer Portal section")
    r.check(bp < 0 or h.find("Show the Negotiating Strategy") < bp < h.find('class="ol-sec"'),
            "LOCK: Buyer Portal must sit after the Negotiating Strategy and before the track record")
    # Casey, 1 Jan 2027: the team's volume is the official $284M
    r.check(not re.search(r"\$296(\.9)?M\b", h), "LOCK: the track record still shows the old $296M volume, not $284M")
    # Casey, 31 Dec 2026: the same boxes and wording under them on both views
    import roadmap_story as _rs
    if _rs.words_on(p) and 'data-ww="' in h and 'id="es-view"' in h:
        r.check(all(h.count(f'data-ww="{k}"') in (0, 2) for k in (1, 2)) and not re.search(r"miss the 30 day selling window take", h),
                "LOCK: the window wording is not the same on the Detailed Roadmap and the Executive Summary")
    # Track record with the price range highlighted
    t = sec_html("List Price Rarely Means Sales Price")
    r.check("#F6EBCB" in t, "LOCK: track record has no highlighted price range")
    # Casey, 30 Dec 2026: 20% below to 20% above the Coming Soon price (was within $300K)
    r.check(not re.search(r"listed within \$\d+K of", t), "LOCK: track record still uses a dollar range, not 20% either way")
    # Casey, 12 Dec 2026: link from the best-way line to the highlighted range.
    r.check('href="#track-record-range"' in ps and 'id="track-record-range"' in t,
            "LOCK: no link from the best-way line to the track record's price range")
    lock_exec_summary(r, p, h)
    # The site opens on the Roadmap; a failed guides step leaves the old nav page there.
    fd = HERE / "output" / p["prefix"] / "index.html"
    r.check(fd.exists() and 'class="rm-hero"' in fd.read_text(encoding="utf-8"),
            "LOCK: the site's front page (index.html) is not the Roadmap")
    lock_buyer_summary(r, p)
    # Casey, 29 Dec 2026: our value of each active home beside its list price, on the Roadmap only.
    import market_map as _mm
    for c in p.get("competition") or []:
        if c.get("status") != "Active":
            continue
        val = _mm.sheet_value(c)
        if not val:
            r.warn.append(f"{c.get('address')}: list price alone on the active homes map (no worksheet value, or it does not add up)")
            continue
        for f in (HERE / "output" / f"{p['prefix']}_Buyer").glob("*.html"):
            r.check(f"${val:,}" not in f.read_text(encoding="utf-8"), f"LOCK: {f.name} on the Buyer Portal shows our value of {c.get('address')}")


def lock_exec_summary(r, p, h):
    """The Executive Summary lock: new listings, and a recovery that has one."""
    money = lambda v: f"${int(v):,}"
    v = p.get("values") or {}
    # Casey, 21 Dec 2026: Detailed Roadmap | Executive Summary toggle with
    # four sections (exec_summary.py), on the Sample or "exec_summary": true.
    import exec_summary as _es
    if _es.wanted(p):
        e = h[h.find('id="es-view"'):h.find("<!--/ES-->")] if 'id="es-view"' in h else ""
        r.check('class="es-tabs"' in h and e, "LOCK: no Detailed Roadmap | Executive Summary toggle")
        import top_tabs as _tt
        if _tt.on(p):
            _tt.check(r, p, h, HERE / "output" / p["prefix"])
        else:
            r.check('class="es-contact" href="#pl-letterhead"' in h, "LOCK: no Contact tab in the top bar")
            r.check('class="es-press"' in h and 'id="pr-view"' in h, "LOCK: no Press Release tab in the top bar")
        import client_email
        client_email.check(r, p, h, HERE / "output" / p["prefix"])
        r.check("<script data-ct>" in h and "'es-ct'" in h and "function foot()" not in h, "LOCK: the Contact tab does not open the Contact page")
        r.check('es-snap"' not in h, "LOCK: CSTSnapshot tab in the top bar (Casey took it out 28 Dec 2026)")
        for cls, what in (("es-win", "Two Windows"), ("es-vals", "Authenticated Values"),
                          ("es-ndl", "Moving the Needle"), ("es-ps", "Pricing Strategy")):
            r.check(re.search(rf'class="es-sec {cls}[" ]', e), f"LOCK: Executive Summary has no {what} section")
        for k, lab in (("dated", "Dated"), ("customary", "Customary"), ("premium", "Premium")):
            if v.get(k):
                r.check(money(v[k]) in e, f"LOCK: Executive Summary does not show {lab} {money(v[k])}")
        # A recovery's section 4 is its CST Recovery Plan, at the worksheet prices.
        if p.get("listing_status") == "recovery":
            rec = p.get("recovery") or {}
            r.check("CST Recovery Plan" in e, "LOCK: Executive Summary has no CST Recovery Plan")
            for k, lab in (("temp_off_price", "Step One"), ("soft_override", "A Few Interested Parties"),
                           ("hard_override", "No One Calls")):
                if rec.get(k):
                    r.check(money(rec[k]) in e, f"LOCK: Executive Summary does not show {lab} {money(rec[k])}")


def lock_pm_alert(r, p, h):
    """Casey, 30 Dec 2026: the worksheet's Alerts line shows under Authenticated Values, on both views."""
    import html as _h
    b = HERE / "output" / f"{p['prefix']}_Buyer" / "index.html"
    if p.get("pm_alert"):
        n = 2 if 'id="es-view"' in h else 1
        r.check(h.count('data-pm-alert="1"') == n and h.count(_h.escape(str(p["pm_alert"]))) >= n,
                "LOCK: the worksheet's Alert is not under Authenticated Values on every view")
        r.check(not b.exists() or "data-pm-alert" not in b.read_text(encoding="utf-8"), "LOCK: the Alert is on the Buyer Portal")
    elif "alerts:" in str((p.get("values") or {}).get("worksheet_note") or "").lower():
        r.check(False, 'LOCK: the worksheet has an Alerts line; put it in "pm_alert"')


def lock_agent_links(r, p, h):
    """Casey, 28 Dec 2026: "Roadmaps from Casey Samson can have all links but
    no one else" -- no CST or A-listers site on another agent's Roadmap."""
    import agent_links
    import exec_summary as _es
    import press_release as _pr
    if not agent_links.wanted(p):
        return
    out = HERE / "output" / p["prefix"]
    for f, what in agent_links.left(p, out).items():
        r.check(False, f"LOCK: {f} sends the client to a CST site: {', '.join(what)}")
    if agent_links.buyer_wanted(p):   # it opens under the Roadmap's folders
        b = HERE / "output" / f"{p['prefix']}_Buyer"
        for f, what in (agent_links.left(p, b) if b.exists() else {}).items():
            r.check(False, f"LOCK: Buyer Portal {f} sends the client to a CST site: {', '.join(what)}")
    if 'class="es-press"' in h:
        r.check(f'class="es-press" href="{_pr.PAGE}"' in h, "LOCK: the Press Release tab does not open the Roadmap's own copy")
        t = (out / _pr.PAGE).read_text(encoding="utf-8") if (out / _pr.PAGE).exists() else ""
        r.check(t, f"LOCK: the Roadmap has no {_pr.PAGE}")
        r.check(not _pr.site_refs(t), f"LOCK: the press release names a website: {_pr.site_refs(t)[:2]}")
        r.check(_es._e(_es.contact_agent(p).get("display") or "") in t, "LOCK: the press release does not name the home's own agent")


def lock_buyer_summary(r, p):
    money = lambda v: f"${int(v):,}"
    v = p.get("values") or {}
    # Casey, 21 Dec 2026: "all new roadmaps should have executive summary like
    # sample and Buyer Summary".
    import buyer_summary as _bs
    bf = HERE / "output" / f"{p['prefix']}_Buyer" / "index.html"
    if _bs.wanted(p) and bf.exists():
        bh = bf.read_text(encoding="utf-8")
        be = bh[bh.find('id="es-view"'):bh.find("<!--/ES-->")] if 'id="es-view"' in bh else ""
        r.check('data-es="0" aria-pressed="true">Detailed Portal</button><button type="button" data-es="1"' in bh and be,
                "LOCK: no Detailed Portal | Buyer Summary switch, detailed first")
        for k, lab in (("customary", "Customary"), ("premium", "Premium")):
            if v.get(k):
                r.check(money(v[k]) in be, f"LOCK: Buyer Summary does not show {lab} {money(v[k])}")


def main(argv):
    want = argv[1:] or None
    files = sorted((HERE / "properties").glob("*.json"))
    files = [f for f in files if not f.name.startswith("_")]
    if want:
        keys = {w.lower().removesuffix(".json") for w in want}
        files = [f for f in files
                 if f.stem.lower() in keys
                 or json.loads(f.read_text()).get("prefix", "").lower()
                 in keys]
        if not files:
            print("no property matched", ", ".join(want))
            return 2

    bad = 0
    for f in files:
        try:
            r = check_property(f)
        except Exception as e:                       # noqa: BLE001
            print(f"✗ {f.stem}: check itself failed — "
                  f"{type(e).__name__}: {e}")
            bad += 1
            continue
        if r.fail:
            bad += 1
            print(f"✗ {r.name}")
            for m in r.fail:
                print(f"    FAIL  {m}")
            for m in r.warn:
                print(f"    note  {m}")
        elif r.warn:
            print(f"✓ {r.name}")
            for m in r.warn:
                print(f"    note  {m}")
        else:
            print(f"✓ {r.name}")
    print(f"\n{len(files) - bad} of {len(files)} clean.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
