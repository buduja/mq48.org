#!/usr/bin/env python3
"""Export working notes from the Obsidian vault into clean, publishable Markdown.

Usage:  python3 tools/export_from_obsidian.py <vault "01 Рамка" folder>

What it does: drops YAML properties, turns Obsidian wiki-links into ordinary
Markdown links, adds the edition line under the title, and refuses to write a
file that still contains vault-only markup or [bracketed] placeholders.
"""
import re, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "texts" / "education-as-development"
EDITION = {"date_en": "December 6, 2026", "date_ru": "6 декабря 2026"}
CC = "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
SOURCES = {
    "ru": ("Образование как развитие — полная версия, вторая редакция — рабочая копия (06.12.2026).md",
           f"*Рабочая редакция · {EDITION['date_ru']} · Катерина Раханская, Алексей Константинов · {CC}*"),
    "en": ("Education as Development — full text, EN draft (06.12.2026).md",
           f"*Working edition · {EDITION['date_en']} · Katerina Rakhanskaya, Alexey Konstantinov · {CC}*"),
}

def slug(heading: str) -> str:
    """GitHub-style anchor for a heading."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")

def export(lang: str, vault: Path) -> Path:
    name, edition = SOURCES[lang]
    text = (vault / name).read_text(encoding="utf-8")
    if text.startswith("---\n"):
        text = text.split("\n---\n", 1)[1].lstrip("\n")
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
    text = re.sub(r"[ \t]+\n", "\n", text).rstrip("\n") + "\n"

    problems = []
    if "[[" in text or "]]" in text: problems.append("wiki-links left")
    todo = re.findall(r"(?<!\])\[[^\]\[]+\](?![(\]])", text)
    if todo: problems.append(f"bracketed placeholders: {todo[:5]}")
    for a in re.findall(r"\]\(#([^)]+)\)", text):
        if a not in {slug(h) for h in headings}: problems.append(f"dead anchor: #{a}")
    if problems:
        sys.exit(f"{lang}: not exported — " + "; ".join(problems))
    out = OUT / f"{lang}.md"
    out.write_text(text, encoding="utf-8")
    return out

if __name__ == "__main__":
    vault = Path(sys.argv[1])
    for lang in SOURCES:
        print("exported", export(lang, vault).relative_to(OUT.parent.parent))
