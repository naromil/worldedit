"""Render top-down block-resolution maps of the above-ground Othplein box.

    python3 render.py <mode> <j...>

mode "level": per storey, two panels side by side: local y=1 (walk) and local y=4 (mid).
mode "top":   the topmost solid block per column.
Colours are semantic (keyword match), the legend lists which blocks share a colour.
"""
from __future__ import annotations

import collections
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
OUT = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126

RULES = [
    (("glass",), (120, 195, 225), "glass"),
    (("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp", "sconce"),
     (255, 240, 120), "light"),
    (("lava",), (255, 110, 20), "lava"),
    (("water",), (40, 80, 200), "water"),
    (("leaves", "_log", "_wood", "sapling", "flower", "grass", "moss", "fern", "vine"),
     (70, 150, 60), "plant/timber"),
    (("track", "rail", "_car", "cart"), (150, 90, 200), "rail"),
    (("carpet",), (200, 50, 60), "carpet"),
    (("desk", "table", "chair", "stool", "bench", "lectern", "bookshelf", "shelf", "cabinet",
      "drawer", "crate", "chest", "barrel", "bed", "sink", "stove", "oven", "pot", "crop",
      "sign", "painting", "item_frame", "flower_pot", "furniture", "sofa", "counter"),
     (235, 130, 190), "furniture"),
    (("pane", "bars", "fence", "wall", "girder", "catwalk", "guard_rail"), (230, 230, 230), "barrier/rail"),
    (("paving", "path", "tile", "small_bricks", "cobble", "gravel", "asphalt", "concrete"),
     (140, 140, 130), "paving"),
    (("sandstone",), (225, 205, 140), "sandstone"),
    (("quartz",), (245, 245, 240), "quartz"),
    (("deepslate", "blackstone", "basalt", "obsidian"), (75, 75, 85), "dark stone"),
    (("plank", "stairs", "slab", "door", "trapdoor", "_stem", "bamboo"), (150, 105, 60), "wood/step"),
    (("brick",), (175, 120, 105), "brick"),
    (("prismarine",), (110, 190, 170), "prismarine"),
    (("limestone", "calcite", "diorite", "quartz"), (220, 220, 205), "pale stone"),
    (("stone", "andesite", "granite", "tuff", "smooth"), (170, 170, 165), "stone"),
]
FALLBACK = (110, 110, 110)


def colour(name):
    s = short(name)
    for keys, col, label in RULES:
        if any(k in s for k in keys):
            return col, label
    return FALLBACK, "other"


def main():
    mode = sys.argv[1]
    js = [int(a) for a in sys.argv[2:]] or list(range(7, 16))
    blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)
    seed = np.full((Z1 - Z0 + 1, X1 - X0 + 1, 4), (22, 22, 26, 255), np.uint8)
    legend = collections.Counter()

    def paint(y_local_of_j, j, panel):
        for (x, y, z), nm in blocks.items():
            if (y - LAT[1]) % 8 != y_local_of_j % 8:
                continue
            pass

    for j in js:
        fig = np.full((Z1 - Z0 + 1, 2 * (X1 - X0 + 1) + 6, 4), (10, 10, 12, 255), np.uint8)
        for panel, yl in ((0, 1), (1, 4)):
            off = panel * ((X1 - X0 + 1) + 6)
            fig[:, off:off + (X1 - X0 + 1)] = seed[:, :, :]
            yw = LAT[1] + 8 * j + yl
            for x in range(X0, X1 + 1):
                for z in range(Z0, Z1 + 1):
                    nm = blocks.get((x, yw, z))
                    if not nm:
                        continue
                    col, label = colour(nm)
                    legend[label] += 1
                    fig[z - Z0, off + x - X0] = (*col, 255)
        im = Image.fromarray(fig, "RGBA").resize(
            (fig.shape[1] * 3, fig.shape[0] * 3), Image.NEAREST)
        p = f"{OUT}/level_j{j}_y{LAT[1]+8*j}.png"
        im.save(p)
        print(p, f"panels: local y=1 (walk y {LAT[1]+8*j+1}) | local y=4 (y {LAT[1]+8*j+4})")
    print("legend:", dict(legend.most_common()))


if __name__ == "__main__":
    main()
