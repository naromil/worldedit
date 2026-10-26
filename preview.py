"""preview.py — print a .schem's levels as ASCII so a build can be eyeballed.

    python3 preview.py <file.schem> [y] [y] ...     # default: every level with blocks
    python3 preview.py <file.schem> --plan          # top-down footprint of each level

The file is read with the independent reader (verify.py), so what you see is what
is actually stored, not what the generator thought it wrote.
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify

CATS = [
    ("bookshelf", "B"), ("chiseled_bookshelf", "B"),
    ("_pane", "g"), ("glass", "g"), ("_bars", "i"),
    ("lectern", "L"), ("lantern", "*"), ("chain", "|"),
    ("redstone_lamp", "@"), ("redstone_block", "%"),
    ("cut_sandstone", "s"), ("sandstone", "s"), ("smooth_stone", "s"),
    ("red_sandstone", "r"), ("cut_red_sandstone", "r"),
    ("rechiseled", ":"), ("create", ":"), ("createdeco", ":"), ("quark", ":")]
LEGEND = {
    "B": "books", "g": "glass", "i": "bars", "L": "lectern", "*": "lantern", "|": "chain",
    "@": "lamp", "%": "redstone block", "s": "sandstone family", "r": "red sandstone family",
    ":": "modded stone / deck", "?": "other",
}


def char(state: str) -> str:
    name = state.split("[")[0].replace("minecraft:", "")
    for needle, c in CATS:
        if needle in name:
            return c
    return "?"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    doc = verify.decode(path)
    W, H, L = doc["dims"]
    blocks = doc["blocks"]
    print(f"{os.path.basename(path)}  {W}x{H}x{L}  offset={doc['offset']}  "
          f"dv={doc['data_version']}  {len(blocks)} blocks")
    print(f"legend: " + "  ".join(f"{c}={t}" for c, t in LEGEND.items()))
    print(f"x runs left->right as stored (0..{W - 1}), z runs top->bottom (0..{L - 1})")

    args = [a for a in sys.argv[2:]]
    if "--plan" in args:
        print("\ntop-down: highest block in each column, or '.' when the column is empty")
        for z in range(L):
            line = ""
            for x in range(W):
                col = [y for (xx, y, zz) in blocks if xx == x and zz == z]
                line += "." if not col else char(blocks[(x, max(col), z)])
            print(f"  {line}  z={z}")
        return 0

    levels = sorted({y for (_x, y, _z) in blocks}, reverse=True) if not args else \
        [int(a) for a in args]
    for y in levels:
        cells = [((x, z), s) for (x, yy, z), s in blocks.items() if yy == y]
        counts = collections.Counter(s.split("[")[0].replace("minecraft:", "") for _c, s in cells)
        print(f"\n--- y={y}   ({len(cells)} blocks) " +
              " ".join(f"{n}x{c}" for n, c in counts.most_common(6)))
        grid = {(x, z): char(s) for (x, z), s in cells}
        for z in range(L):
            print("  " + "".join(grid.get((x, z), ".") for x in range(W)) + f"  z={z}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
