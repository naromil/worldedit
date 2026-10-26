"""City-wide inventory: every cell that still needs a fitting, classified by role.

    python3 final5.py            # summary per building group
    python3 final5.py <group>    # every cell of one group

Classification per cell (all read off the walking-level band and the floor):
  room      walls on 3-4 sides
  bay       walls on 2 sides            (a bay of a hall — designable as a room here)
  passage   walls on 1 side, or 0 walls but enclosed by built sides at the ends
  floor     no walls at all inside a hall
  street    paving floor and 0-1 walls  (road, platform, arcade — circulation)
  terrace   paving floor, no walls, carries guard rails/railings
  stair     a stair flight filling the cell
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
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves", "tiles", "smooth_stone", "plating")

FITTING = ("chest", "barrel", "bench", "table", "chair", "stool", "seat", "desk", "lectern",
           "bookshelf", "shelf", "cabinet", "drawer", "crate", "bed", "flower_pot",
           "flower", "sapling", "bush", "berry", "leaves", "vine", "crop", "sign", "frame",
           "painting", "anvil", "cauldron", "furnace", "smoker", "nixie", "gauge", "valve",
           "fan", "pump", "mixer", "mechanical", "saw", "drill", "belt", "chute", "funnel",
           "tank", "basin", "deployer", "harvester", "plough", "sail", "bearing", "piston",
           "clutch", "gearbox", "shaft", "cog", "cable", "bus", "terminal", "storage",
           "drive", "inscriber", "charger", "import", "export", "interface", "pattern",
           "wire", "pipe", "spout", "lamp", "torch", "candle", "lantern", "propeller",
           "conveyor", "silo", "hopper", "crafting", "stonecutter", "loom", "smithing",
           "grindstone", "composter", "beehive", "campfire", "bell", "armor_stand", "banner",
           "head", "skull", "pot", "seed", "hoe", "bucket", "bottle", "basket", "sofa",
           "counter", "cab", "wardrobe", "carpet", "banner", "chandelier", "window",
           "scaffolding", "ladder", "spout", "filter", "item", "fluid", "craft", "farm",
           "bee", "net", "rope", "bunting", "statue", "clock", "brick_bench", "stool")


def fitting(n):
    b = base(n)
    if b in ("glass", "water", "snow", "chiseled_stone_bricks", "chiseled_sandstone"):
        return False
    return any(k in b for k in FITTING)


def main():
    cells = {}
    for j in range(7, 16):
        for i in range(-26, -9):
            for k in range(30, 48):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    cells[(i, j, k)] = c
    rows = []
    for (i, j, k), c in cells.items():
        if c.fb < 40 or c.cb < 40:
            continue
        if any(fitting(n) for n in c.ic):
            continue
        st = sum(v for n, v in c.ic.items() if "_stairs" in base(n))
        rails = any(x in base(n) for n in c.ic
                    for x in ("guard_rail", "railing", "catwalk"))
        track = any("track" in base(n) for n in c.ic)
        walls = sum(1 for s in SIDES if c.band[s][0] >= 8)
        paved = any(p in base(c.fmat or "") for p in PAVING)
        if st >= 16:
            cls = "stair"
        elif track:
            cls = "rail"
        elif paved and walls <= 1 and rails:
            cls = "terrace"
        elif paved and walls <= 1:
            cls = "street"
        elif walls >= 3:
            cls = "room"
        elif walls == 2:
            cls = "bay"
        elif walls == 1:
            cls = "passage"
        else:
            cls = "floor"
        rows.append(dict(i=i, j=j, k=k, y=c.y, walk=c.y + 1, x=8 * i, z=8 * k,
                         fmat=base(c.fmat or ""), cmat=base(c.cmat or ""), walls=walls,
                         cls=cls, paved=paved, n=sum(c.ic.values()),
                         doors={s: c.band[s][1] for s in SIDES if 0 < c.band[s][1] < 7},
                         inside=dict(sorted(c.ic.items(), key=lambda t: -t[1])[:4]),
                         wmat={s: base(c.wmat(s)) if c.wmat(s) else None for s in SIDES}))
    json.dump(rows, open(os.path.join(SCRATCH, "needfit.json"), "w"), indent=1)

    # group into buildings: same coarse family, adjacency in plan, overlap in levels
    def fam(f):
        for k, v in (("prismarine", "prismarine"), ("sandstone", "sandstone"),
                     ("deepslate", "deepslate"), ("granite", "granite"),
                     ("diorite", "diorite"), ("concrete", "concrete"),
                     ("sheet_metal", "metal"), ("plating", "metal"),
                     ("industrial_iron", "metal"), ("stone_brick", "stone"),
                     ("smooth_stone", "stone"), ("obsidian", "obsidian"), ("basalt", "basalt"),
                     ("spruce", "wood"), ("dark_oak", "wood"), ("plank", "wood"),
                     ("stone_path", "paving"), ("stone_crushed", "paving"),
                     ("connecting", "paving"), ("tiles", "paving"), ("waves", "paving")):
            if k in f:
                return v
        return "other"
    keys = {(r["i"], r["j"], r["k"]) for r in rows}
    seen, groups = set(), []
    for r in sorted(rows, key=lambda r: (r["j"], r["k"], r["i"])):
        key = (r["i"], r["j"], r["k"])
        if key in seen:
            continue
        comp, stack = [], [key]
        seen.add(key)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            ci, cj, ck = cur
            for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dj in (-2, -1, 0, 1, 2):
                    nb = (ci + di, cj + dj, ck + dk)
                    if nb in keys and nb not in seen and fam(cells[nb].fmat or "") == \
                            fam(cells[cur].fmat or ""):
                        seen.add(nb)
                        stack.append(nb)
        groups.append(sorted(comp))
    groups.sort(key=lambda comp: -len(comp))
    print(f"# cells needing a fit-out: {len(rows)} in {len(groups)} groups "
          f"(city-wide, above ground)")
    print("# by class: " + ", ".join(f"{k}:{v}" for k, v in
                                     collections.Counter(r["cls"] for r in rows).most_common()))
    print("# by walk level: " + ", ".join(
        f"y{w}:{n}" for w, n in sorted(collections.Counter(r["walk"] for r in rows).items())))
    print()
    rmap = {(r["i"], r["j"], r["k"]): r for r in rows}
    for n, comp in enumerate(groups, 1):
        rs = [rmap[t] for t in comp]
        isets = sorted({r["i"] for r in rs})
        ksets = sorted({r["k"] for r in rs})
        cl = collections.Counter(r["cls"] for r in rs)
        fm = collections.Counter(fam(r["fmat"]) for r in rs)
        print(f"### G{n}: {len(rs)} cells | x {8*min(isets)}..{8*max(isets)+8} "
              f"z {8*min(ksets)}..{8*max(ksets)+8} | {dict(fm)} | {dict(cl)}")
    print()
    if len(sys.argv) > 1:
        n = int(sys.argv[1])
        rs = [rmap[t] for t in groups[n - 1]]
        isets = sorted({r["i"] for r in rs})
        ksets = sorted({r["k"] for r in rs})
        for r in sorted(rs, key=lambda r: (r["walk"], r["k"], r["i"])):
            ins = ",".join(f"{k.split(':')[-1]}x{v}" for k, v in r["inside"].items())
            print(f" y{r['walk']:4d} b{isets.index(r['i'])+1}r{ksets.index(r['k'])+1} "
                  f"i{r['i']}k{r['k']} x{r['x']:5d} z{r['z']:5d} w{r['walls']} {r['cls']:8s} "
                  f"f={r['fmat']:24s} in={ins}")


if __name__ == "__main__":
    main()
