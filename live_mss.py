"""Live market stats on deployed portals (Casey, 7 Dec 2026).

Casey: "I can not rebuild 20-40 sites every week, they should pull stats and
headlines from https://cstmarketupdate.netlify.app/ or their market pages
https://cstmarketupdate.netlify.app/vienna_luxury_market_snapshot".

How it works
  * Every seller site gets a Netlify `_redirects` rule that proxies
        /mss/*     -> https://cstmarketupdate.netlify.app/*
        /mss-th/*  -> https://csttownhomes.netlify.app/*
    so the page can read its market's live MSS page from its own domain
    (a browser will not read another site's page without CORS headers; a
    Netlify rewrite makes it same-origin).
  * The Roadmap carries a small script that, when the page opens, fetches
    /mss/<market>_market_snapshot, reads the CST Market Intelligence band
    (headline, flags, read) and the gauge cards, and the "Rest of <Market>"
    row, and writes them over the figures baked in at build time.
  * Only MSS-sourced blocks are marked live (data-mss-live). A home whose
    Current Market Conditions come from its own competing homes (the local
    snapshot) keeps those -- they come from the worksheet, not the MSS.
  * Prices, posture and the pricing text never change by themselves: those
    are the CST Pricing Team's calls and change only on a rebuild.
  * If the fetch fails (offline, opened from a file, MSS format change) the
    built figures simply stay.
"""
import re

MSS_HOST = "https://cstmarketupdate.netlify.app"
TH_HOST = "https://csttownhomes.netlify.app"

REDIRECTS = (f"/mss/*  {MSS_HOST}/:splat  200\n"
             f"/mss-th/*  {TH_HOST}/:splat  200\n")


def page_path(slug):
    """Market slug -> the proxied live path. "Vienna_Luxury_Market_Snapshot"
    -> /mss/vienna_luxury_market_snapshot; "TH_Arlington_Family_Market_Snapshot"
    -> /mss-th/arlington_family_market_snapshot."""
    if not slug:
        return None
    s = re.sub(r"\.html$", "", slug)
    if s.startswith("TH_"):
        return "/mss-th/" + s[3:].lower()
    return "/mss/" + s.lower()


# The gauge geometry mirrors build_portal.CMI_SPECS / _cmi_geom.
SCRIPT = r"""<script>/* live_mss: CST Market Snapshot figures, refreshed when the page opens */
(function(){
  var P = %(path)s;
  if (!P || location.protocol === 'file:') return;
  var SPEC = {
    "%% of Homes Under Contract": {k:"uc", lo:0, hi:100, u:"%%"},
    "Average Days on Market": {k:"dom", lo:60, hi:0, u:""},
    "Under Contract (Last 30 Days)": {k:"u30", lo:0, hi:70, u:"%%"},
    "Success Rate": {k:"sr", lo:0, hi:100, u:"%%"},
    "14-Day Absorption Rate": {k:"u14", lo:0, hi:60, u:"%%"}
  };
  function pos(s, v){ var p = Math.max(0, Math.min(1, (v - s.lo) / (s.hi - s.lo))) * 100; return Math.min(97, Math.max(3, p)); }
  fetch(P, {cache: 'no-store'}).then(function(r){ return r.ok ? r.text() : null; }).then(function(t){
    if (!t || t.indexOf('lms-head') < 0) return;
    var d = new DOMParser().parseFromString(t, 'text/html');
    // Text nodes joined with spaces: body.textContent runs a gauge's label
    // into its figure ("Avg. Days on Market63"), so the gauge patterns
    // below never matched (found 14 Dec 2026).
    var T = '', w = d.createTreeWalker(d.body, NodeFilter.SHOW_TEXT), tn;
    while ((tn = w.nextNode())) { var pn = tn.parentNode && tn.parentNode.nodeName; if (pn !== 'SCRIPT' && pn !== 'STYLE') T += ' ' + tn.nodeValue; }
    T = T.replace(/\s+/g, ' ');
    function g(re){ var m = T.match(re); return m ? m[1] : null; }
    var S = {
      uc: g(/Total (?:Town )?Homes Under Contract (\d+%%)/) || g(/%% Under Contract (\d+%%)/) ||
          g(/(\d+%%) of (?:Inventory|All Listings|Listings) Under Contract/) ||
          (function(n){ return n ? (100 - parseInt(n, 10)) + '%%' : null; })(g(/(\d+)%% of the \d+ (?:new |town )?homes standing today have no contract/)),
      dom: g(/Avg\. Days on Market (\d+)/),
      u30: g(/%% Listed in Last 30 Days (\d+%%)/) || g(/New Listings Under Contract (\d+%%)/) || g(/Under Contract \(Last 30 Days\) (\d+%%)/),
      sr: g(/Success Rate (\d+%%) (?:\d+ sales|\d+ of \d+ listings)/),
      u14: g(/and (\d+%%) of the listin\w* here went under contract in the last 14 days/)
    };
    // 9 Dec 2026 package: the market name sits in .mssed-mk and the line
    // under the headline is h3.mssed-sub (no .lms-news any more).
    var NH = /_new_homes_market_snapshot$/.test(P);
    var head = d.querySelector('.lms-head'), news = d.querySelector('.lms-news') || d.querySelector('.mssed-sub');
    var mk = d.querySelector('.mssed-mk');
    var cap = d.querySelector('.lms-cap');
    var capTxt = cap ? (cap.textContent || '').toUpperCase() : '';
    var col = cap ? (cap.classList.contains('red') ? '#B3261E' : cap.classList.contains('green') ? '#1B9E4B' : '#F2C117') : null;
    var nflags = capTxt.indexOf('DOUBLE') >= 0 ? 2 : (cap ? 1 : 0);
    var NAME = %(name)s, SRC = %(src)s;
    document.querySelectorAll('[data-mss-live]').forEach(function(mc){
      var h = mc.querySelector('.mc-head');
      if (h && head) {
        var txt = head.textContent.trim();
        if (mk && txt.toLowerCase().indexOf(mk.textContent.trim().toLowerCase()) !== 0) txt = mk.textContent.trim() + ': ' + txt;
        if (SRC && NAME) txt = txt.split(SRC).join(NAME);
        // Casey, 22 Dec 2026: new homes read on the overall %% under contract,
        // not the 30-day window the MSS headline is about.
        if (NH) { if (!S.uc) return; txt = h.textContent.trim().replace(/\d+%%/, S.uc); }
        // Casey, 9 Dec 2026: a Double Red market reads "with only 17%% of all".
        txt = txt.replace(/Double Red Flag, with (?!only )/, 'Double Red Flag, with only ');
        var fl = h.querySelector('.mc-flags');
        if (fl && col && nflags) {
          var one = fl.querySelector('svg');
          if (one) {
            one.querySelectorAll('path').forEach(function(p){ p.setAttribute('fill', col); });
            fl.innerHTML = ''; for (var i = 0; i < nflags; i++) fl.appendChild(one.cloneNode(true));
          }
        }
        Array.prototype.slice.call(h.childNodes).forEach(function(n){ if (n !== fl) h.removeChild(n); });
        h.appendChild(document.createTextNode(txt));
      }
      var sub = mc.querySelector('.mc-sub');
      if (sub && news) sub.textContent = news.textContent.trim();
      mc.querySelectorAll('.cmi-card').forEach(function(c){
        var tt = c.querySelector('.cmi-t'); if (!tt) return;
        var key = Object.keys(SPEC).filter(function(k){ return tt.textContent.indexOf(k) === 0; })[0];
        if (!key) return;
        var s = SPEC[key], raw = S[s.k]; if (!raw) return;
        var v = parseFloat(raw), read = (v %% 1 ? v : Math.round(v)) + s.u;
        var n = c.querySelector('.cmi-n'); if (n) { var inner = n.querySelector('.mk') || n; inner.textContent = read; }
        var ptr = c.querySelector('.cmi-ptr i'); if (ptr) { ptr.style.left = pos(s, v) + '%%'; var b = ptr.querySelector('b'); if (b) b.textContent = read; }
        if (s.k === 'sr') { var dd = c.querySelector('.cmi-d'); if (dd && /withdrew|withdrawn/.test(dd.textContent)) dd.textContent = dd.textContent.replace(/^\d+%%/, (100 - v) + '%%'); }
      });
    });
    var row = d.querySelector('.cstf-row.mkt');
    if (row) {
      var vals = Array.prototype.map.call(row.querySelectorAll('.n'), function(e){ return e.textContent.trim(); });
      document.querySelectorAll('[data-mss-rest]').forEach(function(r){
        var cells = r.querySelectorAll('.fact:not(.rowlabel):not(.empty) .n');
        var off = vals.length - cells.length;
        cells.forEach(function(c, i){ if (vals[i + off]) c.textContent = vals[i + off]; });
      });
    }
    var wk = g(/Week of ([A-Z][a-z]+ \d+, \d{4})/);
    if (wk) document.querySelectorAll('[data-mss-week]').forEach(function(e){ e.textContent = 'Market data: week of ' + wk; });
  }).catch(function(){});
})();
</script>
"""


def script(p):
    """The live-update script for this property's Roadmap, or "" when the
    property has no MSS market."""
    import json
    mk = p.get("market") or {}
    path = page_path(mk.get("slug"))
    if not path or p.get("market_frozen"):   # the Sample keeps its week
        return ""
    name = re.sub(r"\s+Market$", "", mk.get("name") or "") if mk.get("segment_source") else ""
    return SCRIPT % {"path": json.dumps(path), "name": json.dumps(name),
                     "src": json.dumps(mk.get("segment_source") or "")}


def write_redirects(out):
    """Add the proxy rules to the site's _redirects (kept if it has others)."""
    f = out / "_redirects"
    old = f.read_text() if f.exists() else ""
    if "/mss/*" in old:
        return
    f.write_text(old + ("" if not old or old.endswith("\n") else "\n") + REDIRECTS)
