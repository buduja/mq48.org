#!/usr/bin/env python3
"""Build the Arabic PDF of every text that has an ar.md (right-to-left script).

The other languages are built by build_pdf.sh with xelatex. Arabic needs joined letters,
right-to-left lines and mixed Arabic-Latin text, so it is laid out by Chrome instead.

Needs: pandoc; Google Chrome or Chromium 131+; the Amiri font, version 1.000
       (https://github.com/aliftype/amiri/releases, SIL Open Font License).
Usage: AMIRI_DIR=<folder with Amiri-*.ttf> python3 tools/build_pdf_ar.py [text-slug ...]
       CHROME=<path to the browser> if it is not found by itself.
"""
import os, pathlib, re, shutil, subprocess, sys, tempfile
from urllib.parse import unquote

TEXTS = pathlib.Path(__file__).resolve().parent.parent / "texts"
CHROMES = ("google-chrome", "chromium", "chromium-browser",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

CSS = """
@font-face { font-family: Amiri; src: url("Amiri-Regular.ttf"); }
@font-face { font-family: Amiri; font-weight: bold; src: url("Amiri-Bold.ttf"); }
@font-face { font-family: Amiri; font-style: italic; src: url("Amiri-Italic.ttf"); }
@font-face { font-family: Amiri; font-weight: bold; font-style: italic; src: url("Amiri-BoldItalic.ttf"); }
@page { size: A4; margin: 2.4cm 2.5cm 2.5cm;
        @bottom-center { content: counter(page); font: 10pt Amiri; } }
html { font-family: Amiri, serif; font-size: 13pt; line-height: 1.9; }
body { margin: 0; text-align: right; }
/* Hides the tips of vowel marks that Chrome leaks from the next page. */
.edge { position: fixed; inset: auto 0 -2px 0; height: 5px; background: #fff; }
p { margin: 0 0 .62em; orphans: 2; widows: 2; }
h1, h2, h3 { line-height: 1.45; break-after: avoid; }
h1 { font-size: 1.6em; margin: 0 0 .5em; }
h2 { font-size: 1.3em; margin: 1.3em 0 .5em; }
h3 { font-size: 1.1em; margin: 1.1em 0 .4em; }
ul, ol { margin: 0 0 .62em; padding: 0 1.6em 0 0; }
li { margin: 0 0 .25em; }
li > p { margin: 0 0 .25em; }
blockquote { margin: .8em 1.6em; }
hr { border: 0; margin: 1.2em 0; text-align: center; }
hr::after { content: "* * *"; }
a { unicode-bidi: isolate; text-decoration: none; color: #00c; }
a[href^="#"] { color: inherit; }
em, strong { unicode-bidi: isolate; }
"""


def chrome():
    found = [os.environ.get("CHROME")] + [shutil.which(c) or (c if os.path.exists(c) else None) for c in CHROMES]
    for c in found:
        if c:
            return c
    sys.exit("Chrome or Chromium not found; set CHROME")


def short_ids(body):
    """Arabic heading ids are too long for PDF link names, so number them."""
    ids = {old: f"s{n}" for n, old in enumerate(re.findall(r'<h[1-6]\s+id="([^"]+)"', body), start=1)}
    body = re.sub(r'(<h[1-6]\s+id=")([^"]+)"', lambda m: f'{m[1]}{ids[m[2]]}"', body)
    return re.sub(r'href="#([^"]+)"', lambda m: f'href="#{ids[unquote(m[1])]}"', body)


def main():
    fonts = pathlib.Path(os.environ.get("AMIRI_DIR", ""))
    names = [f"Amiri-{s}.ttf" for s in ("Regular", "Bold", "Italic", "BoldItalic")]
    if not all((fonts / n).is_file() for n in names):
        sys.exit("Set AMIRI_DIR to the folder with " + ", ".join(names))
    browser = chrome()
    slugs = sys.argv[1:] or sorted(p.parent.name for p in TEXTS.glob("*/ar.md"))
    for slug in slugs:
        src = TEXTS / slug / "ar.md"
        out = TEXTS / slug / "pdf" / f"{slug}-ar.pdf"
        title = src.read_text(encoding="utf-8").split("\n", 1)[0].lstrip("# ").strip()
        out.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            for n in names:
                shutil.copyfile(fonts / n, tmp / n)
            body = subprocess.run(["pandoc", str(src), "-f", "gfm", "-t", "html", "--wrap=none"],
                                  check=True, capture_output=True, text=True).stdout
            body = short_ids(body)
            (tmp / "text.html").write_text(
                f'<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
                f"<title>{title}</title><style>{CSS}</style></head><body>"
                f'<div class="edge"></div>{body}</body></html>',
                encoding="utf-8")
            subprocess.run([browser, "--headless", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                            "--generate-pdf-document-outline", f"--user-data-dir={tmp / 'profile'}",
                            f"--print-to-pdf={tmp / 'text.pdf'}", (tmp / "text.html").as_uri()],
                           check=True, capture_output=True)
            shutil.copyfile(tmp / "text.pdf", out)
        print(f"built {slug}/pdf/{out.name}")


if __name__ == "__main__":
    main()
