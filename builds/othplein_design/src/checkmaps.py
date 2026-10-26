"""Cell-resolution check maps: one PNG per walk level, the empty cells highlighted.

    python3 checkmaps.py            # writes checkmap_y<walk>.png into the scratch dir

Cells are drawn 26 px square on the QC lattice, grey = not one of the 143, coloured = an
empty cell, labelled with the report section number and the bay.row handle.
"""
from __future__ import annotations

import collections
import json
import os

from PIL import Image, ImageDraw

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
groups = json.load(open(os.path.join(SCRATCH, "groups.json")))

# section numbers in the report, keyed by group id
ORDER = [(1, [1]), (2, [6, 10, 17]), (3, [5]), (4, [4]), (5, [3]), (6, [2]), (7, [8]),
         (8, [9]), (9, [7]), (10, [11, 12, 13, 14, 15, 16]), (11, [18]), (12, [19]),
         (13, [20]), (14, [21])]
SEC = {g: sec for sec, (_t, gids) in enumerate(ORDER, 1) for g in gids}
WARM = {1: (150, 150, 150), 2: (60, 200, 200), 3: (230, 170, 60), 4: (120, 90, 220),
        5: (60, 90, 200), 6: (90, 180, 90), 7: (200, 200, 90), 8: (240, 140, 160),
        9: (170, 110, 60), 10: (120, 120, 130), 11: (240, 140, 160), 12: (220, 80, 60),
        13: (160, 160, 180), 14: (200, 60, 60)}

I0, I1, K0, K1 = -26, -9, 29, 47
CELL, PAD = 26, 46
LEG = [(1, "§1 central paving gallery"), (2, "§2 lift landings"), (3, "§3 warehouse"),
       (4, "§4 Prismarine Station"), (5, "§5 west loggia"), (6, "§6 garden block"),
       (7, "§7 station annex"), (8, "§8 pool-side row"), (9, "§9 academy roof terrace"),
       (10, "§10 SW street column"), (11, "§11 pool-side bay"), (12, "§12 lava-feature room"),
       (13, "§13 industrial bay"), (14, "§14 lava walkway bay")]

bylevel = collections.defaultdict(dict)
for r in groups:
    bylevel[r["walk"]][(r["i"], r["k"])] = r

for walk, cells in sorted(bylevel.items()):
    W = PAD + (I1 - I0 + 1) * CELL + 10
    H = PAD + (K1 - K0 + 1) * CELL + 10 + 30 + 26 * len(LEG)
    img = Image.new("RGB", (W, H), (28, 28, 32))
    d = ImageDraw.Draw(img)
    d.text((8, 6), f"Othplein above ground — walk y{walk}: "
                   f"{len(cells)} empty QC cell(s) highlighted", fill=(240, 240, 240))
    for i in range(I0, I1 + 2):
        for k in range(K0, K1 + 2):
            x0 = PAD + (i - I0) * CELL
            y0 = PAD + (k - K0) * CELL
            r = cells.get((i, k))
            if r:
                sec = SEC[r["g"]]
                d.rectangle([x0 + 1, y0 + 1, x0 + CELL - 1, y0 + CELL - 1],
                            fill=WARM[sec], outline=(255, 255, 255))
                d.text((x0 + 3, y0 + 4), f"§{sec}", fill=(20, 20, 20))
                d.text((x0 + 3, y0 + 14), f"{r['bay']}.{r['row']}", fill=(20, 20, 20))
            else:
                d.rectangle([x0 + 1, y0 + 1, x0 + CELL - 1, y0 + CELL - 1],
                            fill=(58, 58, 64), outline=(80, 80, 88))
    for j, i in enumerate(range(I0, I1 + 2)):
        d.text((PAD + (i - I0) * CELL + 2, 30), f"{8 * i}", fill=(180, 180, 180))
    d.text((PAD + (I1 - I0) * CELL + 30, 30), "x →", fill=(240, 240, 240))
    for j, k in enumerate(range(K0, K1 + 2)):
        d.text((6, PAD + (k - K0) * CELL + 6), f"{8 * k}", fill=(180, 180, 180))
    d.text((6, PAD + (K1 - K0 + 1) * CELL + 6), "z ↓ (north at top)", fill=(240, 240, 240))
    for n, (sec, label) in enumerate(LEG):
        y = PAD + (K1 - K0 + 1) * CELL + 20 + 26 * n
        if sec in {SEC[r["g"]] for r in cells.values()}:
            d.rectangle([10, y, 24, y + 12], fill=WARM[sec], outline=(230, 230, 230))
        d.text((30, y), label, fill=(200, 200, 200))
    out = os.path.join(SCRATCH, f"checkmap_y{walk}.png")
    img.save(out)
    print(out)
