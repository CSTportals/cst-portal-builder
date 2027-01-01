"""Patch a folder of MSS pages with the 9 Dec 2026 Seller Roadmap block
("If you are thinking of selling...", See a Sample Seller Roadmap, Request a
Roadmap for My Home). For the CST-branded cstmarketupdate package before it
is uploaded; private-label copies get it automatically (private_label.mss_copy).

It also writes <Town>_<Seg>_Market_Windows.html into the package folder and
links each resale snapshot page to it (market_windows.py).

Usage: python3 mss_cta.py <folder-of-unzipped-MSS-package>
"""
import sys
from pathlib import Path

import private_label

n = 0
for f in Path(sys.argv[1]).rglob("*_Market_Snapshot*.html"):
    h = f.read_text(encoding="utf-8")
    new = private_label.roadmap_cta(h, {})
    if new != h:
        f.write_text(new, encoding="utf-8")
        n += 1
print(f"  {n} market pages updated")
# Casey, 15 Dec 2026: the "Two Windows for <Town> Sellers" pages go into the
# package beside the snapshot pages, each snapshot linking to its own.
import market_windows
market_windows.main([sys.argv[1]])
