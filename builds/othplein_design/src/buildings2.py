"""Per-building inventory of cells that still need fitting out.

For each named building box, list every cell that has a built floor and ceiling and holds no
*fitting*: no small furniture, no machinery cluster, no planting. Structure (walls, floors,
glass, stairs, railings, girders, catwalks, tracks, roads, concrete/stone mass) does not count
as a fitting — a bay that only carries a platform or a road is still an empty space to design.

    python3 buildings2.py
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from buildings import Cell, base  # noqa

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
SIDES = ("N", "E", "S", "W")

SMALL = ("chest", "barrel", "bench", "table", "chair", "stool", "seat", "desk", "lectern",
         "bookshelf", "shelf", "cabinet", "drawer", "crate", "bed", "pot", "flower",
         "sapling", "bush", "berry", "leaves", "vine", "crop", "sign", "frame", "painting",
         "anvil", "cauldron", "furnace", "smoker", "nixie", "gauge", "valve", "fan", "pump",
         "mixer", "press", "saw", "drill", "belt", "chute", "funnel", "tank", "basin",
         "deployer", "harvester", "plough", "sail", "bearing", "piston", "clutch", "gearbox",
         "shaft", "cog", "cable", "bus", "terminal", "storage", "drive", "inscriber",
         "charger", "import", "export", "interface", "pattern", "wire", "pipe", "spout",
         "tool", "wrench", "lamp", "torch", "candle", "lantern", "propeller", "conveyor",
         "spout", "silo", "hopper", "dispenser", "dropper", "crafting", "stonecutter",
         "loom", "cartography", "smithing", "grindstone", "composter", "beehive", "campfire",
         "bell", "armor_stand", "banner", "head", "skull", "candle", "chain?")

PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves", "tiles")

BUILDINGS = [
    ("STATE", "state building (Sovereignty)", "paving",
     (-15, -13), (36, 37), (7, 15)),
    ("TECH", "tech building", "concrete",
     (-16, -13), (32, 34), (7, 15)),
    ("ARMY", "military / army building (deepslate)", "deepslate",
     (-24, -19), (41, 46), (7, 15)),
    ("STATION", "Prismarine Station", "prismarine",
     (-19, -16), (39, 45), (7, 15)),
    ("GARDEN", "garden block (granite/diorite, stone brick)", "granite",
     (-16, -12), (39, 45), (7, 13)),
    ("DEPT", "deepslate / spruce warehouse", "wood",
     (-24, -21), (36, 38), (7, 15)),
    ("ACADEMY", "academy (sandstone)", "sandstone",
     (-17, -11), (42, 46), (12, 15)),
    ("ACADEMY_UNDER", "under the academy (paving)", "paving",
     (-15, -13), (40, 43), (12, 13)),
]


def fitting_count(c):
    n = 0
    for name, v in c.ic.items():
        b = base(name)
        if any(k.strip("?") in b for k in SMALL):
            n += v
    return n


def main():
    for tag, label, fam, (i0, i1), (k0, k1), (j0, j1) in BUILDINGS:
        rows = []
        for j in range(j0, j1 + 1):
            for k in range(k0, k1 + 1):
                for i in range(i0, i1 + 1):
                    c = Cell(i, j, k)
                    if c.fb < 40 or c.cb < 40:
                        continue
                    if fitting_count(c) > 0:
                        continue
                    if any("_stairs" in base(n) for n in c.ic) and \
                            sum(v for n, v in c.ic.items() if "_stairs" in base(n)) >= 16:
                        cls = "stairbay"
                    elif not c.ic:
                        cls = "bare"
                    else:
                        cls = "shell"
                    if any(k2 in base(c.fmat or "") for k2 in PAVING):
                        cls = "paved" if cls != "bare" else "bare-paved"
                    rows.append(dict(i=i, j=j, k=k, y=c.y, walk=c.y + 1, x=8 * i, z=8 * k,
                                     fmat=base(c.fmat or ""), cmat=base(c.cmat or ""),
                                     walls=sum(1 for s in SIDES if c.band[s][0] >= 8),
                                     doors={s: c.band[s][1] for s in SIDES
                                            if 0 < c.band[s][1] < 7},
                                     inside=dict(sorted(c.ic.items(), key=lambda t: -t[1])[:4]),
                                     cls=cls))
        print(f"\n=== {tag} — {label}: {len(rows)} cells needing a fit-out")
        bywal = collections.defaultdict(list)
        for r in rows:
            bywal[r["walk"]].append(r)
        for w in sorted(bywal):
            print(f"  y{w}:")
            for r in sorted(bywal[w], key=lambda r: (r["k"], r["i"])):
                ins = ",".join(f"{k.split(':')[-1]}x{v}" for k, v in r["inside"].items())
                print(f"    i{r['i']}k{r['k']} x{r['x']:5d} z{r['z']:5d} w{r['walls']} "
                      f"{r['cls']:11s} f={r['fmat']:26s} in={ins}")
        json.dump(rows, open(os.path.join(SCRATCH, f"b_{tag}.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
