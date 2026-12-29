#!/usr/bin/env python3
"""Export working notes from the Obsidian vault into clean, publishable Markdown.

Usage:  python3 tools/export_from_obsidian.py <vault "01 Рамка" folder> [text-slug ...]

What it does: drops YAML properties, the team call-out at the top and the editorial
layer at the bottom of a note, turns Obsidian wiki-links into ordinary Markdown links,
adds the edition line under the title, and refuses to write a file that still contains
vault-only markup or [bracketed] placeholders.

Three texts are exported, each into texts/<slug>/. Only Russian is exported: the working
notes in the vault are the source. All translations, English included, are made from the
exported Russian file and live only in this repository.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "texts"
EDITION = {"date_en": "December 29, 2026", "date_ru": "29 декабря 2026"}
CC = "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
def edition_ru(date_ru):
    return f"*Рабочая редакция · {date_ru} · Катерина Раханская, Алексей Константинов · {CC}*"
ED_RU = edition_ru(EDITION["date_ru"])
# The third text has its own edition date.
ED_RU_FIRST_PLAY = edition_ru("28 декабря 2026")
TEXTS = {
    "education-as-development": {
        "ru": ("Образование как развитие — рабочая версия.md", ED_RU),
    },
    "what-we-actually-do": {
        "ru": ("Что мы на самом деле делаем - рабочая версия.md", ED_RU),
    },
    "first-play-the-future": {
        "ru": ("Сначала сыграть в будущее — рабочая версия.md", ED_RU_FIRST_PLAY),
    },
}
EDITORIAL = re.compile(r"^# Редакторский слой.*\Z", flags=re.M | re.S)

def slug(heading: str) -> str:
    """GitHub-style anchor for a heading."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")

def export(text_slug: str, lang: str, vault: Path) -> Path:
    name, edition = TEXTS[text_slug][lang]
    text = (vault / name).read_text(encoding="utf-8")
    if text.startswith("---\n"):
        text = text.split("\n---\n", 1)[1].lstrip("\n")
    # team call-out before the title and the editorial layer after the text
    text = re.sub(r"\A(?:>.*\n)+\n*", "", text)
    text = EDITORIAL.sub("", text)
    text = re.sub(r"(\n---\s*)+\Z", "\n", text.rstrip() + "\n")
    headings = {m.group(1).strip() for m in re.finditer(r"^#{1,3} (.+)$", text, flags=re.M)}
    by_loose = {re.sub(r"[^\w ]", "", h): h for h in headings}

    def wiki(m):
        target, label = m.group(1), m.group(2) or m.group(1)
        if target.startswith("#"):
            h = target[1:]
            h = h if h in headings else by_loose.get(re.sub(r"[^\w ]", "", h), h)
            return f"[{label}](#{slug(h)})"
        return label
    text = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", wiki, text)
    # plain bold section names in the contents -> links
    text = re.sub(r"^\*\*([^*\[\]]+)\*\*(?= \()",
                  lambda m: f"**[{m.group(1)}](#{slug(m.group(1))})**" if m.group(1) in headings else m.group(0),
                  text, flags=re.M)
    text = re.sub(r"^(# .+)\n", lambda m: f"{m.group(1)}\n\n{edition}\n", text, count=1, flags=re.M)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).rstrip("\n") + "\n"

    problems = []
    if "[[" in text or "]]" in text: problems.append("wiki-links left")
    if re.search(r"^> ?\[!", text, flags=re.M): problems.append("call-out left")
    if "не публикуется" in text: problems.append("team-only section left")
    todo = re.findall(r"(?<!\])\[[^\]\[]+\](?![(\]])", text)
    if todo: problems.append(f"bracketed placeholders: {todo[:5]}")
    for a in re.findall(r"\]\(#([^)]+)\)", text):
        if a not in {slug(h) for h in headings}: problems.append(f"dead anchor: #{a}")
    if problems:
        sys.exit(f"{text_slug}/{lang}: not exported — " + "; ".join(problems))
    out = ROOT / text_slug / f"{lang}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out

if __name__ == "__main__":
    vault = Path(sys.argv[1])
    wanted = sys.argv[2:] or list(TEXTS)
    for text_slug in wanted:
        for lang in TEXTS[text_slug]:
            print("exported", export(text_slug, lang, vault).relative_to(ROOT.parent))
