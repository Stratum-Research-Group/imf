#!/usr/bin/env python3
"""Check the three Sacred Sanctum PDFs: trim, folios, blank pages, plates, embedded fonts."""
import os, re, sys, glob
import pymupdf

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "thesis")
MM = 72 / 25.4
EXPECT = {
    "v01": (199, 5),   # (pages, plates besides the two covers)
    "v02": (183, 6),
    "v03": (162, 1),
}

def check(vid, want_pages, want_plates):
    path = os.path.join(DOCS, "The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_%s.pdf" % vid)
    if not os.path.exists(path):
        return ["%s: missing %s" % (vid, path)]
    doc = pymupdf.open(path)
    errs = []
    if len(doc) != want_pages:
        errs.append("%s: %d pages, expected %d" % (vid, len(doc), want_pages))
    plates = 0
    for i, page in enumerate(doc):
        w, h = page.rect.width / MM, page.rect.height / MM
        if abs(w - 210) > 1 or abs(h - 297) > 1:
            errs.append("%s p%d: trim %.1fx%.1f mm, expected A4" % (vid, i + 1, w, h))
        if i in (0, len(doc) - 1):
            continue
        blocks = [b for b in page.get_text("blocks") if b[4].strip()]
        if sum(len(b[4].split()) for b in blocks) < 20:
            errs.append("%s p%d: blank or near-blank page" % (vid, i + 1))
        if i != 1 and not any(re.fullmatch(r"\d+", b[4].strip()) for b in blocks):
            errs.append("%s p%d: no folio" % (vid, i + 1))
        for info in page.get_image_info():
            if info["width"] > 1200 and info["height"] < 200:
                errs.append("%s p%d: blank image strip" % (vid, i + 1))
            elif info["width"] > 1200:
                plates += 1
    if plates != want_plates:
        errs.append("%s: %d plates, expected %d" % (vid, plates, want_plates))
    fonts = {f[3] for p in range(len(doc)) for f in doc.get_page_fonts(p)}
    if not any("KaTeX" in f for f in fonts):
        errs.append("%s: KaTeX fonts not embedded" % vid)
    doc.close()
    return errs

def main():
    bad = []
    for vid, (pages, plates) in EXPECT.items():
        bad += check(vid, pages, plates)
    if bad:
        print("FAIL")
        for b in bad[:40]:
            print("  " + b)
        sys.exit(1)
    print("OK: three volumes, trim A4, folios present, no blank pages, plates present, KaTeX embedded")

if __name__ == "__main__":
    main()
