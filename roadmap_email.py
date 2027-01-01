#!/usr/bin/env python3
"""Email links on the Seller Roadmap site.

Casey, 26 Dec 2026: "When email is activated from Roadmaps CC
casey@caseysamson.com and have Email from Roadmap as the subject."

Every contact email link on the Roadmap site's pages and PDFs still goes to
the listing agent, with Casey on CC and the fixed subject. When Casey is
already the addressee only the subject is set. Left alone: the outgoing email
drafts, the 502 MacArthur example report, "Text me this link" (no addressee),
"Request a Roadmap" (Pricing@), and links from an A-Listers agent page.

The Buyer Portal copies pages from the Roadmap site, so its build calls
apply_dir(folder, undo=True) to put the plain links back.

    python3 roadmap_email.py <roadmap folder>
"""
import re
import sys
from pathlib import Path

CC = "casey@caseysamson.com"
SUBJECT = "Email%20from%20Roadmap"
OTHER_INBOXES = {"pricing@caseysamson.com"}
EXAMPLE = "502_macarthur_buyer_report.pdf"
_LINK = re.compile(r"""(href=\\?["'])mailto:([^"'?\s<>\\]+@[^"'?\s<>\\]+)(\?[^"'<>\\]*)?""", re.I)


def link(uri, undo=False, amp="&"):
    """The mailto: address as it should read on a Roadmap."""
    to, _, query = uri[len("mailto:"):].partition("?")
    if "@" not in to or to.lower() in OTHER_INBOXES or "A%20Listers" in query:
        return uri
    if undo:
        return f"mailto:{to}" if SUBJECT in query else uri
    cc = "" if to.lower() == CC else f"cc={CC}{amp}"
    return f"mailto:{to}?{cc}subject={SUBJECT}"


def _skip(f):
    n = f.name.lower()
    return n == EXAMPLE or (f.suffix == ".html" and "_email" in n)


def _pdf_actions(pdf):
    for page in pdf.pages:
        for a in page.get("/Annots") or []:
            act = a.get_object().get("/A")
            act = act.get_object() if act else {}
            if str(act.get("/URI", "")).lower().startswith("mailto:"):
                yield a, act


def _fix_pdf(f, undo):
    from pypdf import PdfReader, PdfWriter
    from pypdf.generic import NameObject, TextStringObject
    if not any(link(str(act["/URI"]), undo) != str(act["/URI"])
               for _, act in _pdf_actions(PdfReader(f))):
        return 0
    # Incremental: the printed pages stay byte for byte as they were.
    w, n = PdfWriter(f, incremental=True), 0
    for _, act in _pdf_actions(w):
        new = link(str(act["/URI"]), undo)
        if new != str(act["/URI"]):
            act[NameObject("/URI")] = TextStringObject(new)
            n += 1
    w.write(f)
    return n


def apply_dir(folder, undo=False):
    """Set (or undo) the links in a site folder. Returns the number changed."""
    n = 0
    for f in sorted(Path(folder).iterdir()):
        if _skip(f):
            continue
        if f.suffix == ".html":
            t = f.read_bytes().decode("utf-8")
            new = _LINK.sub(lambda m: m[1] + link("mailto:" + m[2] + (m[3] or ""), undo, "&amp;"), t)
            if new != t:
                n += sum(a != b for a, b in zip(_LINK.findall(t), _LINK.findall(new)))
                f.write_bytes(new.encode("utf-8"))
        elif f.suffix == ".pdf":
            n += _fix_pdf(f, undo)
    return n


def wrong_links(folder):
    """[(file, link)] for every contact link that is not in the Roadmap form."""
    from pypdf import PdfReader
    bad = []
    for f in sorted(Path(folder).iterdir()):
        if _skip(f):
            continue
        if f.suffix == ".html":
            found = ["mailto:" + m[2] + (m[3] or "").replace("&amp;", "&")
                     for m in _LINK.finditer(f.read_text(encoding="utf-8"))]
        elif f.suffix == ".pdf":
            found = [str(act["/URI"]) for _, act in _pdf_actions(PdfReader(f))]
        else:
            continue
        bad += [(f.name, u) for u in found if link(u) != u]
    return bad


if __name__ == "__main__":
    print(apply_dir(sys.argv[1]), "email links set;", wrong_links(sys.argv[1]) or "all correct")
