#!/bin/sh
# Build a PDF for every language file in texts/education-as-development/.
# Needs pandoc and xelatex; DejaVu Serif covers Latin, Cyrillic and Kazakh letters.
set -e
cd "$(dirname "$0")/../texts/education-as-development"
mkdir -p pdf
for f in ??.md; do
  lang="${f%.md}"
  pandoc "$f" -f gfm -o "pdf/education-as-development-$lang.pdf" \
    --pdf-engine=xelatex \
    -V mainfont="DejaVu Serif" -V monofont="DejaVu Sans Mono" \
    -V fontsize=11pt -V papersize=a4 -V geometry:margin=2.5cm \
    -V colorlinks=true -V linkcolor=black -V urlcolor=blue
  echo "built pdf/education-as-development-$lang.pdf"
done
