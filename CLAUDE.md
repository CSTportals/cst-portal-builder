# Session start (every session, before building anything)

The build workspace can be reset between sessions. This repository is the
source of truth for the CST portal builder.

1. Clone or pull this repo into /home/claude/pbc2.
2. `pip install segno pypdf` if missing; build with `python3` (has Pillow + Playwright).
3. Build:  python3 build_portal.py properties/X.json
           python3 build_buyer_portal.py properties/X.json   (also writes <prefix>_Buyer_Small)
           python3 check_portal.py <stem>
           python3 netlify_deploy.py properties/X.json   (DRAFT previews of the Roadmap and
           Buyer Portal for Casey to review; after Casey says Go public, rerun with --go-public.
           Sites are named in each folder's DEPLOY.txt, created if new;
           refuses on a check_portal failure; needs api.netlify.com allowed and a Netlify
           token as a Network secret or NETLIFY_AUTH_TOKEN)
4. After EVERY builder change: commit and push here.
5. New MSS package each week: copy its *_Market_Snapshot.html pages into mss_pages/,
   copy its *_Flier.html pages and flier-fonts.css into mss_fliers/ (private-label homes
   get a branded copy of their market's flier and snapshot), run `python3 refresh_cache_from_mss.py`
   (also rebuilds the "Two Windows for <Town> Sellers" pages in mss_windows/ and links them from
   mss_pages/; see market_windows.py), swap templates/MSS_Map.html, commit. Run `python3 mss_cta.py
   <package folder>` so the package Casey uploads carries the *_Market_Windows.html pages and links.
   Also run `python3 state_market.py <index.html> <th_index.html> <co_index.html>` on the package's front
   pages: Virginia's figures beside the home's market on the Executive Summary (mss_state.json).
6. Town home MSS package (csttownhomes.netlify.app, same page names): copy its
   *_Market_Snapshot.html pages into mss_pages_townhome/, save its map_embed.html as
   templates/MSS_Map_Townhome.html (keep the ?seg=/resize snippet), run
   `python3 refresh_cache_from_mss.py` (caches them as TH_<page>), commit.
   A town home property uses "market": {"slug": "TH_<page>"}; see townhome_mss.py.

7. Condo pages (CO_<Town>_<Segment>_Market_Snapshot.html, in the weekly MSS package) go into
   mss_pages/ with their CO_ name; only Centreville is saved so far (13639 Orchard Dr). A condo uses
   "property_type": "condo" and "market": {"slug": "CO_<page>"}.

## Rules for working in this repo
- The Sample's market figures never change (Casey, 28 Dec 2026: "don't change original stats from Sample"):
  `"market_frozen": "frozen_market/sample"` keeps its December 9 figures; see market_freeze.py. Weekly loads leave it alone.
- Another agent's Roadmap (private label, and the sample recovery) never links to or names a CST site or the A-listers
  site; Casey's own keep every link (Casey, 28 Dec 2026). See agent_links.py; LOCK-checked. Its Press Release tab opens
  its own copy, with that agent as the contact.
- Choice of two releases (Casey, 1 Jan 2027: "When you select Press release, it has just the two selections"): the public press release page has
  its own two buttons, so the Press Release tab opens that page and nothing of ours goes above it. Do not add a row of choices to a Roadmap.
- Press release (Casey, 29 Dec 2026): every Roadmap built from 29 Dec 2026 on gets each new release. Builds stamp their
  date; a daily scheduled check runs `python3 press_release.py --sync`, which publishes what is out of date. Roadmaps
  from before that date keep the release they have. New address for the release: `--moved ADDRESS`, then `--sync`.
- Bad home photo (small or blurry): the pages use the Executive Summary's navy header instead of the
  large photo header (Casey, 25 Dec 2026). Automatic for a blurry photo or one under 500 px wide;
  "summary_header": true / false on the property overrides it. See exec_summary.bad_photo.
- This repo IS the builder. Never keep builder changes only in the workspace.
- Commit and push after every change to code, templates, property files or photos:
  `git add -A && git commit -m "<what changed>" && git -c push.negotiate=true push`
- If /home/claude/pbc2 is missing at session start, clone this repo there
  (`git clone --depth 1 https://github.com/CSTportals/cst-portal-builder /home/claude/pbc2`)
  before building anything.
- Pricing worksheet (Casey, 29 Dec 2026): on every row that is not a main comp, the "Sales Price" column is our customary
  value of that home and "Customary" is its gap from the list price. For each ACT row put both on the competition row as
  `cst_value` and `cst_gap`: the Roadmap's active homes map then shows list price / our customary value (market_map.sheet_value;
  a row that does not add up shows the list price alone). Never on the Buyer Portal (LOCK).
- Thursday (Casey, 29 Dec 2026): `python3 weekly_refresh.py` puts each new week's market figures on the live Roadmaps in
  weekly_refresh.json. Add every new listing's site there; take a sold home off. Never the Sample.
- Under "The Current Market" on the Roadmap's map (Casey, 29 Dec 2026): "Vienna Family: 35% Under Contract - Buyer's Market", then
  "22 Active, 4 Contingent, 8 Pending" (state_market.now_lines). The whole market's counts from the Snapshot's front pages
  (mss_counts.json), never the worksheet's homes; counts that do not make the percentage are left off.
- Track record range (Casey, 30 Dec 2026): CST sales listed from 20% below to 20% above the home's Coming Soon price
  (gimmicks_pdf.track_span), from the whole track record. Replaces "within $300K".
- Folder tabs (Casey, 30 Dec 2026): every new listing with a report_date of 30 Dec 2026 or later, private label included, gets
  200 Tapawingo's folders (Roadmap with its Detailed | Executive Summary switch, Buyer Portal, Track Record, Press Release,
  Contact) by default; "top_tabs": true / false on the property overrides it (top_tabs.on). An agent's Buyer Portal then
  has no caseysamson.com menu and no CST links either (agent_links.apply_buyer; LOCK-checked).
- The pricing worksheet's Alerts line (Casey, 30 Dec 2026): put it on the property as "pm_alert", a sentence of the facts with no
  dollar effect, and copy the line into worksheet_note ("Alerts: ..."). It shows under Authenticated Values on the Roadmap and
  the Executive Summary, never on the Buyer Portal (LOCK). No line, nothing shows.
- Two Windows (Casey, 31 Dec 2026): the Detailed Roadmap shows the Executive Summary's boxes, and both carry Casey's new wording
  under them (roadmap_story.window_words, rules in window_verdict). None under contract, or 0-19%: Closed. 1 or 2 listings with one
  under contract: Open, lack of inventory. 20-30 very cautious, 31-40 selective, 41-60 buyers are out, 61-70 aggressive, 71 and up
  feeding frenzy. Default for new builds; weekly_refresh.py keeps each live page on the wording it has. The client email's own
  Two Windows wording is separate.
- Gold boxes (Casey, 31 Dec 2026, "Yes, this is the look!"): that text sits in two gold-bordered boxes with gold headings. Default for new
  builds; "window_gold": false keeps plain lines, and weekly_refresh.py keeps each live page on the look it has.
- Official production (Casey, 1 Jan 2027): our 2026 volume is $284M (roadmap_story.CST_VOLUME), never $296M / $296.9M. Copied Snapshot pages and
  fliers are corrected on the way in (official_volume); LOCK-checked.
- Sample only so far (Casey, 1 Jan 2027): "pricing_third" puts Pricing Strategy third and Moving the Needle fourth on the Executive Summary;
  "track_record_over" makes its track record link open the over $1.5M record.
