#!/usr/bin/env python3
"""Check that a translation has the same structure as the Russian original.

Usage:  python3 tools/check_translation.py <translation.md> <ru.md>   (any of the texts)
Exit code 0 means the structure matches.
"""
import re, sys

def load(path):
    return open(path, encoding="utf-8").read()

def blocks(t):
    return [b.strip() for b in re.split(r"\n\s*\n", t) if b.strip()]

SUF = {"а": "a", "б": "b", "в": "c", "г": "d", "д": "e", "е": "f"}
def ids(t):
    """Numbered paragraphs: **A1. …** in "Education as Development", **1.1. …** in "What We Actually Do",
    **1.4a.** (a label with no title) in "First, Play the Future"."""
    out = []
    for letter, num, suf in re.findall(r"^\*\*([A-F])(\d+)([а-вa-c]?)\. ", t, flags=re.M):
        out.append(letter + num + SUF.get(suf, suf))
    out += re.findall(r"^\*\*(\d+\.\d+)\. ", t, flags=re.M)
    for num, suf in re.findall(r"^\*\*(\d+\.\d+)([а-еa-f]?)\.\*\*", t, flags=re.M):
        out.append(num + SUF.get(suf, suf))
    return out

def refs(t):
    t = re.sub(r"\]\([^)]*\)", "]()", t)  # letters and digits inside URLs are not references
    return sorted(l + n + SUF.get(s, s) for l, n, s in re.findall(r"(?<![A-Za-z0-9/])([A-F])(\d+)([а-вa-c]?)(?![A-Za-z0-9])", t))

def main(tr_path, ru_path):
    tr, ru = load(tr_path), load(ru_path)
    problems = []
    bt, br = blocks(tr), blocks(ru)
    if len(bt) != len(br):
        problems.append(f"blocks: {len(bt)} vs {len(br)} in the original")
    ht = [len(m) for m in re.findall(r"^(#{1,3}) ", tr, flags=re.M)]
    hr = [len(m) for m in re.findall(r"^(#{1,3}) ", ru, flags=re.M)]
    if ht != hr:
        problems.append(f"headings: {len(ht)} vs {len(hr)}, or their levels differ")
    if ids(tr) != ids(ru):
        missing = [i for i in ids(ru) if i not in ids(tr)]
        problems.append(f"numbered paragraphs differ; missing: {missing[:10]}")
    if refs(tr) != refs(ru):
        problems.append(f"paragraph references differ: {len(refs(tr))} vs {len(refs(ru))}")
    link = lambda t: sorted(re.findall(r"\]\((https?://[^)]+|mailto:[^)]+)\)", t))
    if link(tr) != link(ru):
        problems.append(f"external links differ: {len(link(tr))} vs {len(link(ru))}")
    anchors = set(re.findall(r"\]\(#([^)]+)\)", tr))
    slug = lambda h: re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")
    heads = {slug(h) for h in re.findall(r"^#{1,3} (.+)$", tr, flags=re.M)}
    dead = sorted(anchors - heads)
    if dead:
        problems.append(f"dead internal links: {dead[:5]}")
    if len(re.findall(r"\]\(#", tr)) != len(re.findall(r"\]\(#", ru)):
        problems.append("number of internal links differs")
    if len(bt) == len(br):
        for i, (a, b) in enumerate(zip(bt, br)):
            if len(b) > 200 and not (0.55 < len(a) / len(b) < 1.9):
                problems.append(f"block {i+1} length looks wrong ({len(a)} vs {len(b)} chars): {b[:50]}…")
            if a.count("**") != b.count("**"):
                problems.append(f"block {i+1}: bold markers {a.count('**')} vs {b.count('**')}: {b[:50]}…")
    if "[[" in tr:
        problems.append("wiki-links left")
    if problems:
        print("NOT OK")
        for p in problems[:40]:
            print(" -", p)
        return 1
    print(f"OK: {len(bt)} blocks, {len(ids(tr))} numbered paragraphs, {len(link(tr))} external links")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
