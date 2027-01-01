"""The sentence under "Don't Miss The Window".

Casey, 29 Dec 2026: "Change this Everywhere" -- "Selling 7.7 times faster, making
6% more and eliminating the risk of withdrawal that 62% of sellers face makes a
strong case for selling in the first 30 days" becomes "If you miss the selling
window, homes take 7.7 times longer, you get 6% less and have 62% chance of
withdrawing unsold." Each page keeps its own market's figures.

patch() changes the script that writes it
on a home's copy of a Market Snapshot page (the Snapshot site itself is not
edited here). apply_dir() does every page of a built site.
"""
import re
from pathlib import Path


OLD = (("pp.push('selling '+x+' times faster')", "pp.push('homes take '+x+' times longer')"),
       ("pp.push('making '+lp+'% more')", "pp.push('you get '+Math.round(100*(1-sa/fa))+'% less')"),
       ("pp.push('eliminating the risk of withdrawal that '+(100-s2)+'% of sellers face')",
        "pp.push((pp.length?'':'homes ')+'have '+(100-s2)+'% chance of withdrawing unsold')"),
       ("var tx=pp.length?(pp.length>1?", "var tx=pp.length?'If you miss the selling window, '+(pp.length>1?"),
       ("+pp[pp.length-1]+' makes a strong case for selling in the first 30 days.'", "+pp[pp.length-1]+'.'"))


def patch(h):
    """The page with the new sentence; unchanged when it has none of the old."""
    if "makes a strong case for selling" not in h:
        return h
    for a, b in OLD:
        if h.count(a) != 1:
            raise ValueError(f"the Snapshot's sentence script has changed: {a}")
        h = h.replace(a, b)
    return h


def apply_dir(folder):
    done = []
    for f in Path(folder).glob("*.html"):
        if f.name.startswith("client_email"):   # Casey's approved email wording stays as it is
            continue
        h = f.read_text(encoding="utf-8")
        n = patch(h)
        if n != h:
            f.write_text(n, encoding="utf-8")
            done.append(f.name)
    return done
