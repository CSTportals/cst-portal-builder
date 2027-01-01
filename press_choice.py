#!/usr/bin/env python3
"""A choice of two releases under a Roadmap's Press Release tab (Casey, 1 Jan
2027: "have selection when people Press release in Roadmaps").

press_releases.html shows "The Sky Is Not Falling, but It Is Definitely
Raining" (templates/Its_Raining.html, from Casey's PDF) or the public release,
each with Print and Copy for Email at the bottom. The public one is read live
through the site's /mss/ rule (live_mss.py), so a new one shows by itself; the
public page is not edited. On with "press_choice": true. Casey's own Roadmaps
only: another agent's keeps press_release.html until Casey says otherwise.
"""
import re
import shutil
from pathlib import Path

T = Path(__file__).resolve().parent / "templates"
PAGE = "press_releases.html"
FILES = {PAGE: "Press_Choice.html", "its_raining.html": "Its_Raining.html", "its_raining.jpg": "its_raining.jpg"}


def on(p):
    import agent_links
    return bool(p.get("press_choice")) and not agent_links.wanted(p)


def write(out):
    for name, src in FILES.items():
        shutil.copyfile(T / src, Path(out) / name)
    return list(FILES)


def point_tab(h):
    """A built or live Roadmap page with its Press Release tab on the choice."""
    return re.sub(r'(<a class="es-press" href=")[^"]*(?=" data-hash="#press-release")', r"\g<1>" + PAGE, h)


def check(r, p, h, out):
    if not on(p):
        return
    r.check(f'href="{PAGE}" data-hash="#press-release"' in h, "LOCK: the Press Release tab does not open the choice of releases")
    r.check(all((Path(out) / f).exists() for f in FILES), "LOCK: a press release page is missing")
    f = Path(out) / "_redirects"
    r.check(f.exists() and "/mss/*" in f.read_text(), "LOCK: no /mss/ rule, so the public release would not open")
