#!/bin/sh
# Build a PDF for every language file of every text in texts/<text>/, except Arabic:
# ar.md is written right to left and is built by build_pdf_ar.py.
# Needs pandoc and xelatex; DejaVu Serif covers Latin, Cyrillic and Kazakh letters.
# "+smart" turns straight quotes and apostrophes into typographic ones; without it
# LaTeX prints every straight double quote as a closing one.
# Usage: tools/build_pdf.sh [text-slug ...]   (no arguments = all texts)
set -e
cd "$(dirname "$0")/../texts"
[ $# -gt 0 ] || set -- */
for text in "$@"; do
  text="${text%/}"
  ( cd "$text"
    mkdir -p pdf
    for f in ??.md; do
      lang="${f%.md}"
      [ "$lang" = ar ] && continue
      pandoc "$f" -f gfm+smart -o "pdf/$text-$lang.pdf" \
        --pdf-engine=xelatex \
        -V mainfont="DejaVu Serif" -V monofont="DejaVu Sans Mono" \
        -V fontsize=11pt -V papersize=a4 -V geometry:margin=2.5cm \
        -V colorlinks=true -V linkcolor=black -V urlcolor=blue
      echo "built $text/pdf/$text-$lang.pdf"
    done )
done
