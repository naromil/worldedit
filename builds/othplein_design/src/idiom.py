"""Measure the furniture idiom: where the world puts a desk, a seat, a lamp, a shelf.

    python3 idiom.py
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

SCRATCH = os.path.expanduser("~/.hermes/cache/scratch/othplein")
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126
bl = read_box(SCRATCH, X0, X1, Z0, Z1, Y0, Y1)

# group every block by its cell + local offset, keeping "furniture-ish" ids
FURN = ("lantern", "sconce", "bench", "stool", "chair", "table", "lectern", "desk", "chest",
        "barrel", "cabinet", "drawer", "_shelf", "bookshelf", "_stairs", "_slab", "carpet",
        "flower_pot", "potted", "wildflower", "_bed", "crate", "basket", "_sign", "shelf",
        "nixie", "gauge", "press", "depot", "belt", "tank", "basin", "cutting_board")
OFF = collections.defaultdict(collections.Counter)
WANT = ("amendments:wall_lantern", "lantern", "lectern", "another_furniture:oak_bench",
        "another_furniture:white_tall_stool", "chest", "barrel", "bookshelf",
        "create:andesite_table_cloth", "create:nixie_tube", "oak_wall_sign", "red_carpet",
        "farmersdelight:oak_cabinet", "another_furniture:oak_shelf", "create:mechanical_press",
        "storagedrawers:oak_trim", "iron_bars")
for (x, y, z), bid in bl.items():
    b = short(bid)
    for w in WANT:
        if b == w or b.endswith(":" + w):
            i, k = x // 8, z // 8
            j = (y - 6) // 8
            if 0 <= ((y - 6) % 8) <= 7:
                OFF[w][((x % 8), (y - 6) % 8, (z % 8))] += 1
            break
for w in WANT:
    c = OFF.get(w)
    if not c:
        print(f"{w:42s} — none in this box")
        continue
    top = c.most_common(6)
    print(f"{w:42s} n={sum(c.values()):5d}  top local offsets (x,y,z within the 9^3 cell): "
          + ", ".join(f"{o}x{n}" for o, n in top))
