"""Spread out crowded pins on the MSS "Active and Under Contract" maps.

Casey, 2 Dec 2026: "We need to organize the labels for Oakton Falls Church
Annandale and Springfield it is crowded and labels can not be seen."

Pins that sit on top of each other are pushed apart on screen (re-run at
every zoom) until each number can be read. A pin that had to move gets a
thin leader line back to a small dot on the home's true spot. Pins that
are not crowded do not move.

Usage:
    python3 mss_declutter.py <folder-or-file> [...]      # patch MSS pages
    python3 mss_declutter.py --script add_home_maps.py   # patch the MSS build script
"""
import re
import sys
from pathlib import Path

MARK = "/* hm-declutter */"

JS = MARK + r"""
  function hmDeclutter(map, pts){
    var GAP = 32, DOTGAP = 20;
    function run(){
      var items = [];
      pts.forEach(function(p){
        if (!p.__m || p.w === 'g') return;
        var el = p.__m.getElement(); if (!el) return;
        var pin = el.querySelector('.hm-pin');
        var c = map.latLngToContainerPoint(p.__m.getLatLng());
        items.push({p:p, el:el, pin:pin, x:c.x, y:c.y, ox:0, oy:0, fixed:!pin});
      });
      for (var it = 0; it < 120; it++){
        var moved = false;
        for (var i = 0; i < items.length; i++){
          for (var j = i + 1; j < items.length; j++){
            var a = items[i], b = items[j];
            if (a.fixed && b.fixed) continue;
            var need = (a.fixed || b.fixed) ? DOTGAP : GAP;
            var dx = (b.x + b.ox) - (a.x + a.ox), dy = (b.y + b.oy) - (a.y + a.oy);
            var d = Math.sqrt(dx*dx + dy*dy);
            if (d >= need) continue;
            if (d < 0.01){ var ang = (i * 2.4 + j) ; dx = Math.cos(ang); dy = Math.sin(ang); d = 1; }
            var push = (need - d) / d;
            var sa = a.fixed ? 0 : (b.fixed ? 1 : 0.5), sb = 1 - sa;
            a.ox -= dx * push * sa; a.oy -= dy * push * sa;
            b.ox += dx * push * sb; b.oy += dy * push * sb;
            moved = true;
          }
        }
        if (!moved) break;
      }
      items.forEach(function(t){
        if (!t.pin) return;
        var ox = Math.round(t.ox), oy = Math.round(t.oy);
        var off = Math.abs(ox) > 1 || Math.abs(oy) > 1;
        t.pin.style.translate = off ? (ox + 'px ' + oy + 'px') : '';
        t.pin.style.position = 'relative'; t.pin.style.zIndex = off ? 2 : '';
        var ln = t.el.querySelector('.hm-lead');
        if (!off){ if (ln) ln.remove(); return; }
        if (!ln){
          ln = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
          ln.setAttribute('class', 'hm-lead');
          ln.style.cssText = 'position:absolute;left:15px;top:15px;width:1px;height:1px;overflow:visible;pointer-events:none;z-index:1';
          ln.innerHTML = '<line stroke="#1F2A44" stroke-width="1.5" stroke-opacity=".75"/>'
                       + '<circle r="3.5" fill="#1F2A44" stroke="#fff" stroke-width="1"/>';
          t.el.insertBefore(ln, t.el.firstChild);
        }
        var l = ln.querySelector('line');
        l.setAttribute('x1', 0); l.setAttribute('y1', 0);
        l.setAttribute('x2', ox); l.setAttribute('y2', oy);
      });
    }
    map.on('zoomend resize', run);
    map.whenReady(function(){ setTimeout(run, 60); });
    run();
  }
"""

CALL_OLD = "    replay(id, map, pts, hist, canPlay);\n"
CALL_NEW = "    replay(id, map, pts, hist, canPlay);\n    hmDeclutter(map, pts);\n"
ANCHOR = "  function draw(id, pts, home, hist, canPlay){"


def patch_text(s):
    if MARK in s or ANCHOR not in s or CALL_OLD not in s:
        return s, False
    s = s.replace(ANCHOR, JS + "\n" + ANCHOR, 1)
    s = s.replace(CALL_OLD, CALL_NEW, 1)
    return s, True


def main(args):
    if args and args[0] == "--script":
        for f in args[1:]:
            p = Path(f)
            s, ok = patch_text(p.read_text())
            if ok:
                p.write_text(s)
            print(("patched " if ok else "unchanged ") + str(p))
        return
    n = 0
    for a in args:
        a = Path(a)
        files = [a] if a.is_file() else sorted(a.glob("*.html"))
        for f in files:
            s = f.read_text(errors="ignore")
            s2, ok = patch_text(s)
            if ok:
                f.write_text(s2)
                n += 1
    print(f"{n} page(s) patched")


if __name__ == "__main__":
    main(sys.argv[1:])
