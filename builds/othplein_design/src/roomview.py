"""Print one finished room as a local 8x8 grid, every layer, to learn the exact idiom."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
i, k, j = (int(v) for v in sys.argv[1:4])
x0, z0, y0 = i * 8, k * 8, 6 + 8 * j
bl = read_box(SCRATCH, x0 - 1, x0 + 8, z0 - 1, z0 + 8, y0 - 1, y0 + 9)
LEG = {}
def code(b):
    if b is None:
        return ".."
    if b not in LEG:
        LEG[b] = len(LEG)
    n = LEG[b]
    return (chr(ord("a") + n) if n < 26 else chr(ord("A") + n - 26)) * 2

print(f"# cell i{i} k{k} j{j}  world x {x0}..{x0+7}  z {z0}..{z0+7}  y {y0}..{y0+8}")
for y in range(y0 + 8, y0 - 1, -1):
    print(f"\n--- y{y} (local {(y - 6) % 8}) ---")
    for z in range(z0 - 1, z0 + 9):
        row = " ".join(code(bl.get((x, y, z))) for x in range(x0 - 1, x0 + 9))
        mark = "<" if z == z0 or z == z0 + 7 else " "
        print(f"{z:5d}{mark} {row}")
print("\n## legend")
for b, n in sorted(LEG.items(), key=lambda kv: kv[1]):
    c = chr(ord("a") + n) if n < 26 else chr(ord("A") + n - 26)
    print(f"  {c*2}  {b}")
