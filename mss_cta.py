"""Patch a folder of MSS pages with the 9 Dec 2026 Seller Roadmap block
("If you are thinking of selling...", See a Sample Seller Roadmap, Request a
Roadmap for My Home). For the CST-branded cstmarketupdate package before it
is uploaded; private-label copies get it automatically (private_label.mss_copy).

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
