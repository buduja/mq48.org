#!/usr/bin/env python3
"""List the blocks that changed between two editions of a Russian source text.

Usage:  python3 tools/diff_blocks.py <old ru.md> <new ru.md> > changes.md

A block is a run of lines between blank lines: the same unit that
check_translation.py counts. Block numbers are the same in the Russian text and in
every translation, so the list tells a translator exactly which blocks to redo.

To compare with the last published edition:
    git show HEAD:texts/<slug>/ru.md > /tmp/old.md
    python3 tools/diff_blocks.py /tmp/old.md texts/<slug>/ru.md
"""
import difflib, re, sys

def blocks(path):
    t = open(path, encoding="utf-8").read()
    return [b.strip() for b in re.split(r"\n\s*\n", t) if b.strip()]

def quote(block):
    """A block as a Markdown quote, so that headings inside it stay text."""
    return ["> " + line for line in block.split("\n")] + [""]

def main(old_path, new_path):
    old, new = blocks(old_path), blocks(new_path)
    out, changed, structural = [], 0, False
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                changed += 1
                out += [f"## Block {j1 + k + 1}", "", "**Old:**", ""] + quote(old[i1 + k]) \
                     + ["**New:**", ""] + quote(new[j1 + k])
            continue
        structural = True
        if i2 == i1:
            out += [f"## Added: new blocks {j1 + 1}–{j2} (after old block {i1})", ""]
        elif j2 == j1:
            out += [f"## Removed: old blocks {i1 + 1}–{i2} (after new block {j1})", ""]
        else:
            out += [f"## Rewritten: old blocks {i1 + 1}–{i2} → new blocks {j1 + 1}–{j2}", ""]
        if i2 > i1:
            out += ["**Old:**", ""] + [x for blk in old[i1:i2] for x in quote(blk)]
        if j2 > j1:
            out += ["**New:**", ""] + [x for blk in new[j1:j2] for x in quote(blk)]
    head = [f"# Changed blocks: {old_path} → {new_path}", "",
            f"Blocks: {len(old)} → {len(new)}. Changed in place: {changed}."]
    if structural:
        head.append("Blocks were added or removed: every later block number has shifted, "
                    "so translations must add or remove the same blocks in the same places.")
    if not out:
        head.append("No differences.")
    print("\n".join(head + [""] + out))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
