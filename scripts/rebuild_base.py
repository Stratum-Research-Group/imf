#!/usr/bin/env python3
"""Rebuild Sacred Sanctum Vol I-III on the original stylesheet with the agreed repairs."""
import os, re, sys, base64, subprocess, shutil
import markdown, pymupdf
from pypdf import PdfWriter, PdfReader

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(REPO, "docs", "thesis")
OUT = "/tmp/build/out"
SERIF = next((p for p in ("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf") if os.path.exists(p)), "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf")
SANS = next((p for p in ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/liberation/LiberationSans-Bold.ttf") if os.path.exists(p)), "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")

VOLS = [
    dict(vid="v01", num="I",
         md="The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.md",
         pdf="The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v01.pdf",
         title="THE SACRED SANCTUM: Volume I — Dimensional Spaces (d <= 4)",
         head="The Sacred Sanctum \u00b7 Volume I"),
    dict(vid="v02", num="II",
         md="The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.md",
         pdf="The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v02.pdf",
         title="THE SACRED SANCTUM: Volume II — Higher-Dimensional Spaces (4 < d <= 24)",
         head="The Sacred Sanctum \u00b7 Volume II"),
    dict(vid="v03", num="III",
         md="The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.md",
         pdf="The_Sacred_Sanctum-Foundations_of_Sovereign_Intelligence_v03.pdf",
         title="THE SACRED SANCTUM: Volume III — Transfinite and Ultra-Dimensional Spaces (d -> inf)",
         head="The Sacred Sanctum \u00b7 Volume III"),
]


def load_css():
    src = open(os.path.join(REPO, "scripts", "generate_thesis_pdfs.py"), encoding="utf-8").read()
    css = re.search(r'CSS_STYLES = """(.*?)"""', src, re.S).group(1)
    return css


def repaired_css(base):
    css = base
    # 1. page margins on every page (was margin: 0, with padding on a single wrapper block)
    css = css.replace("@page {\n    size: 210mm 297mm;\n    margin: 0;\n}",
                      "@page {\n    size: 210mm 297mm;\n    margin: 27mm 22mm 24mm 22mm;\n}")
    # 2. html/body no longer pinned to the paper width
    css = css.replace("    width: 210mm;\n    background-color: #ffffff;",
                      "    width: auto;\n    background-color: #ffffff;")
    # 3. the wrapper no longer supplies the margins; the page does
    css = css.replace("""    width: 210mm;
    max-width: 210mm;
    padding: 27mm 22mm 24mm 22mm;
    margin: 0 auto;""",
                      """    width: auto;
    max-width: none;
    padding: 0;
    margin: 0;""")
    # 4. h1 no longer has to fake the top margin; it starts a page, so the page margin applies
    css = css.replace("""    padding-bottom: 8px;
    margin-top: 2.4em;
    margin-bottom: 0.9em;""",
                      """    padding-bottom: 8px;
    margin-top: 0;
    margin-bottom: 0.9em;""")
    css = css.replace("""h1:first-of-type {
    page-break-before: avoid !important;
    break-before: avoid !important;
    margin-top: 0.5em;
}""", """h1:first-of-type {
    page-break-before: avoid !important;
    break-before: avoid !important;
}""")
    return css


def inline_images(md_text, src_dir):
    def repl(m):
        alt, rel = m.group(1), m.group(2)
        if rel.startswith(("http://", "https://", "data:")):
            return m.group(0)
        p = os.path.normpath(os.path.join(src_dir, rel))
        if not os.path.exists(p):
            return m.group(0)
        data = open(p, "rb").read()
        if p.endswith(".svg"):
            # repair: &mdash; is not a defined XML entity, the SVG fails to parse as an image
            data = data.replace(b"&mdash;", "\u2014".encode("utf-8"))
            mime = "image/svg+xml"
        elif p.endswith(".png"):
            mime = "image/png"
        elif p.endswith((".jpg", ".jpeg")):
            mime = "image/jpeg"
        else:
            mime = "application/octet-stream"
        return '  <img src="data:%s;base64,%s" alt="%s"/>' % (mime, base64.b64encode(data).decode(), alt)
    return re.sub(r'!\[([^\]]*)\]\(([^\)]+)\)', repl, md_text)


def build_body(vol):
    md_path = os.path.join(DOCS, vol["md"])
    md = open(md_path, encoding="utf-8").read()
    md = re.sub(r'<div class="cover-page front-cover">[\s\S]*?</div>', '', md)
    md = re.sub(r'<div class="cover-page back-cover">[\s\S]*?</div>', '', md)
    md = inline_images(md, os.path.dirname(md_path))

    stash = []
    def keep(m):
        stash.append(m.group(0))
        return "MATHPLACEHOLDER%dZ" % (len(stash) - 1)
    md = re.sub(r'\$\$[\s\S]*?\$\$', keep, md)
    md = re.sub(r'(?<!\\)\$([^\$\n]+?)(?<!\\)\$', keep, md)

    html_body = markdown.markdown(md, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    # a decorative --- immediately before a chapter heading lands alone on its own page
    # (the hr is pushed, then the h1 forces another break). The h1 carries its own rule.
    html_body = re.sub(r"<hr\s*/?>\s*(?=<h1)", "", html_body)
    for i, b in enumerate(stash):
        html_body = html_body.replace("MATHPLACEHOLDER%dZ" % i, b)

    css = repaired_css(load_css())
    doc = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>%s</title>
<link rel="stylesheet" href="file://__KATEX_DIR__/katex.min.css"/>
<script defer src="file://__KATEX_DIR__/katex.min.js"></script>
<script defer src="file://__KATEX_DIR__/contrib/auto-render.min.js"
 onload="renderMathInElement(document.body,{delimiters:[{left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false}],throwOnError:false});"></script>
<style>%s</style></head><body><div class="content-wrapper">
%s
</div></body></html>""" % (vol["title"], css, html_body)
    doc = doc.replace("__KATEX_DIR__", os.path.join(REPO, "scripts", "vendor", "katex"))

    html_path = "/tmp/build/%s.html" % vol["vid"]
    open(html_path, "w", encoding="utf-8").write(doc)
    raw = "/tmp/build/%s_body_raw.pdf" % vol["vid"]
    import shutil
    chrome_bin = shutil.which("google-chrome") or shutil.which("chromium") or "google-chrome"
    cmd = [chrome_bin, "--headless", "--disable-gpu", "--no-sandbox",
           "--run-all-compositor-stages-before-draw", "--force-device-scale-factor=2",
           "--virtual-time-budget=45000", "--no-pdf-header-footer",
           "--print-to-pdf=" + raw, html_path]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not os.path.exists(raw):
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit("chrome failed for %s" % vol["vid"])
    return raw



def strip_blank_strips(path):
    """Drop the uniform soft-mask groups Chrome emits as thin blank image strips.

    Chrome writes each one as an ExtGState /SMask whose /G form draws a single 2067x105 grey
    image. The mask is uniform, so removing the /SMask entry changes nothing on the page.
    """
    import pikepdf
    pdf = pikepdf.open(path)
    removed = []
    for obj in pdf.objects:
        try:
            if not isinstance(obj, pikepdf.Dictionary) or "/SMask" not in obj:
                continue
            sm = obj.get("/SMask")
            form = sm.get("/G")
            if form is None:
                continue
            res = form.get("/Resources")
            xo = res.get("/XObject") if res is not None else None
            if xo is None:
                continue
            imgs = [xo[k] for k in xo.keys() if xo[k].get("/Subtype") == "/Image"]
            if len(imgs) == 1 and int(imgs[0].get("/Height", 999)) <= 200 and int(imgs[0].get("/Width", 0)) >= 1200:
                del obj["/SMask"]
                removed.append((str(obj.objgen), int(imgs[0].get("/Width")), int(imgs[0].get("/Height"))))
        except Exception:
            continue
    out = path.replace(".pdf", "_clean.pdf")
    pdf.save(out, object_stream_mode=pikepdf.ObjectStreamMode.generate)
    pdf.close()
    return out, removed

def cover_page(jpg, out):
    d = pymupdf.open()
    p = d.new_page(width=595.276, height=841.89)  # A4 points
    p.insert_image(p.rect, filename=jpg)
    d.save(out)
    d.close()


def chapter_starts(doc):
    """page index -> chapter title, taken from the h1 that starts the page."""
    starts = {}
    for i, page in enumerate(doc):
        blocks = page.get_text("blocks")
        if not blocks:
            continue
        first = re.sub(r"\s+", " ", blocks[0][4]).strip()
        if re.match(r"^(Chapter \d|Prologue|Appendix [A-Z]|Table of Contents|THE SACRED SANCTUM|Pilot Formalization|Formal Verification)", first):
            starts[i] = first
    return starts


def clean_head(text, limit=64):
    t = re.sub(r"\s+", " ", text).strip()
    t = t.replace("$", "").replace("\\le", "\u2264").replace("\\ge", "\u2265")
    t = re.sub(r"\\[a-zA-Z]+", "", t)
    t = t.replace("{", "").replace("}", "")
    if len(t) > limit:
        t = t[:limit].rsplit(" ", 1)[0]
    return t


def stamp(vol, body_pdf, out_pdf):
    doc = pymupdf.open(body_pdf)
    n = len(doc)
    starts = chapter_starts(doc)
    order = sorted(starts)
    serif = pymupdf.Font(fontfile=SERIF)
    page_h = doc[0].rect.height
    page_w = doc[0].rect.width
    mm = 72 / 25.4
    left = 22 * mm
    right = page_w - 22 * mm
    for i, page in enumerate(doc):
        folio = i + 1
        # chapter title currently in force
        cur = ""
        for s in order:
            if s <= i:
                cur = clean_head(starts[s])
        is_chapter_page = i in starts
        # folio, centred in the bottom margin
        if folio != 1:
            t = str(folio)
            w = serif.text_length(t, 9.5)
            page.insert_text((page_w / 2 - w / 2, page_h - 11 * mm), t,
                             fontsize=9.5, fontname="liberationserif", fontfile=SERIF,
                             color=(0.10, 0.10, 0.10))
        # running head: verso volume title, recto chapter title
        if folio > 1 and not is_chapter_page:
            txt = vol["head"] if folio % 2 == 0 else cur
            if txt:
                w = serif.text_length(txt, 8.2)
                x = left if folio % 2 == 0 else right - w
                page.insert_text((x, 17 * mm), txt, fontsize=8.2,
                                 fontname="liberationserif", fontfile=SERIF,
                                 color=(0.34, 0.38, 0.42))
    doc.save(out_pdf)
    doc.close()
    return n


def merge(front, body, back, out):
    w = PdfWriter()
    for p in PdfReader(front).pages:
        w.add_page(p)
    for p in PdfReader(body).pages:
        w.add_page(p)
    for p in PdfReader(back).pages:
        w.add_page(p)
    with open(out, "wb") as f:
        w.write(f)


def main(which):
    os.makedirs(OUT, exist_ok=True)
    for vol in VOLS:
        if which and vol["vid"] not in which:
            continue
        print("== building", vol["vid"], flush=True)
        raw = build_body(vol)
        raw, strips = strip_blank_strips(raw)
        if strips:
            print("   removed blank image strips on pages", [s[0] for s in strips], flush=True)
        stamped = "/tmp/build/%s_body_stamped.pdf" % vol["vid"]
        nbody = stamp(vol, raw, stamped)
        front = "/tmp/build/%s_front.pdf" % vol["vid"]
        back = "/tmp/build/%s_back.pdf" % vol["vid"]
        cover_page(os.path.join(DOCS, "%s Frontcover.jpg" % vol["pdf"][:-4]), front)
        cover_page(os.path.join(DOCS, "%s Backcover.jpg" % vol["pdf"][:-4]), back)
        final = os.path.join(OUT, vol["pdf"])
        merge(front, stamped, back, final)
        d = pymupdf.open(final)
        print("   body pages %d, total %d, %.2f MB" % (nbody, len(d), os.path.getsize(final) / 1048576), flush=True)
        d.close()


if __name__ == "__main__":
    main(sys.argv[1:])
