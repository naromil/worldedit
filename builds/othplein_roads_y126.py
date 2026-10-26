"""othplein_roads_y126.py — the roof-level road system of Othplein, extracted road-only.

    cd ~/Tools/worldedit && python3 builds/othplein_roads_y126.py

Why this is *not* the QC-cell reading: the roof-level streets do not sit on the x%8/z%8
lattice, and a cell is 9 wide while a street here is 7. So the road is found block by
block at the floor plane (y126):

  * a **road block** is a paving-family block at y126 with **no building standing on it** —
    at most one "mass" block in the 7 levels above, where mass means a building block
    (walls, roof) as opposed to road furniture (glass parapet, bars, fence, lantern,
    trapdoor, slab/stairs, plant, tree trunk, snow, shaft/casing).
  * the road **network** is the largest 4-connected component of that mask. Anything
    disconnected and small (a roofed courtyard, a stair landing) is not street.

Nothing of a building is written: no wall planes, no interiors, no outward skin.

Writes othplein_roads_y126.schem (single layer, the pavement) into the instance's
config/worldedit/schematics/, anchored so `//paste` at the box's NW corner lands every
block on its own world coordinate.
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
sys.path.insert(0, TREE)
sys.path.insert(0, os.path.join(TREE, "quarterchunk"))

import schemgen                                    # noqa: E402
import verify                                      # noqa: E402
from qcsurvey import read_box, short               # noqa: E402

WORLD = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
         "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond")
REGION = os.path.join(WORLD, "region")

X0, X1, Z0, Z1, Y = -200, -76, 250, 372, 126
MIN_COMPONENT = 1000          # a street network is one piece; smaller = courtyard/landing

PAVE = ("stone_path", "stone_squares", "stone_crushed", "stone_waves", "stone_small_bricks",
        "cobblestone_brick_paving", "smooth_stone", "white_concrete", "gray_concrete",
        "prismarine", "stone_bricks", "sheet_metal_block", "industrial_iron_catwalk",
        "asphalt", "glowstone_small_tiles", "glowstone_crushed", "froglight", "stone_tiles",
        "cut_limestone", "polished_cut_limestone", "deepslate_tiles")
NOT_PAVE = ("stairs", "slab", "wall", "fence", "bars", "pane", "door", "trapdoor", "button",
            "pressure_plate", "carpet", "sign", "rail", "pillar")
FURNITURE = ("pane", "bars", "fence", "wall", "lantern", "torch", "glass", "trapdoor", "button",
             "carpet", "plant", "flower", "leaves", "slab", "stairs", "snow", "rail", "chain",
             "vine", "sign", "candle", "pot", "sapling", "ladder", "door", "crop", "stem",
             "grass", "fern", "moss_carpet", "light", "seeds", "sprouts", "roots", "bud",
             "log", "wood", "track", "shaft", "casing", "belt", "pipe", "valve")

blocks = read_box(REGION, X0, X1, Z0, Z1, Y, Y + 7)


def nm(x, y, z):
    v = blocks.get((x, y, z))
    return short(v) if v else "air"


def is_pave(n):
    return any(k in n for k in PAVE) and not any(k in n for k in NOT_PAVE)


def is_mass(n):
    return n != "air" and not any(k in n for k in FURNITURE)


cand = set()
for x in range(X0, X1 + 1):
    for z in range(Z0, Z1 + 1):
        if is_pave(nm(x, Y, z)) and sum(is_mass(nm(x, Y + dy, z))
                                        for dy in range(1, 7)) < 2:
            cand.add((x, z))

seen, comps = set(), []
for p in sorted(cand):
    if p in seen:
        continue
    stack, comp = [p], set()
    seen.add(p)
    while stack:
        x, z = stack.pop()
        comp.add((x, z))
        for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if q in cand and q not in seen:
                seen.add(q)
                stack.append(q)
    comps.append(comp)
comps.sort(key=len, reverse=True)

road = set()
for c in comps:
    if len(c) >= MIN_COMPONENT:
        road |= c
xs = [p[0] for p in road]; zs = [p[1] for p in road]
print(f"paving candidates {len(cand)} in {len(comps)} components; "
      f"road = {len(road)} blocks in {sum(1 for c in comps if len(c) >= MIN_COMPONENT)} "
      f"component(s)")
print(f"extent x {min(xs)}..{max(xs)} z {min(zs)}..{max(zs)} "
      f"({max(xs)-min(xs)+1} x {max(zs)-min(zs)+1})")

build = schemgen.Build()
for (x, z) in road:
    build.set(x, Y, z, blocks[(x, Y, z)])

surface = collections.Counter(short(build.blocks[(x, Y, z)]) for (x, z) in road)
print("surface:", surface.most_common())

name = "othplein_roads_y126"
path = schemgen.save(build, name, origin_at=(X0, Y, Z0),
                     volume=((X0, Y, Z0), (X1, Y, Z1)),
                     metadata={"floor": "y126 (storey 9, open-air roof level)",
                               "kind": "road only — block-level, no cells, no buildings",
                               "blocks": str(len(road))})
got = verify.decode(path)
got_blocks = {p: s for p, s in got["blocks"].items() if s != "minecraft:air"}
same = got_blocks == {(x - X0, y - Y, z - Z0): s for (x, y, z), s in build.blocks.items()}
print(f"decode {len(got_blocks)} vs {len(build.blocks)} -> "
      f"{'OK identical' if same else 'MISMATCH'}")

# width of the network, measured as runs across x inside the mask
runs = collections.Counter()
for (x, z) in road:
    if (x - 1, z) not in road:
        n = 0
        while (x + n, z) in road:
            n += 1
        runs[min(n, 24)] += 1
print("x-runs:", dict(sorted(runs.items(), key=lambda kv: -kv[1])[:12]))

json.dump(dict(floor=Y, box=[X0, X1, Z0, Z1], blocks=len(road),
               surface=surface.most_common(), file=path, roundtrip=bool(same),
               components=[[len(c)] for c in comps[:6]],
               dropped=[[len(c), min(p[0] for p in c), max(p[0] for p in c),
                         min(p[1] for p in c), max(p[1] for p in c)]
                        for c in comps if len(c) < MIN_COMPONENT][:8]),
          open(os.path.join(HERE, "othplein_roads_y126.json"), "w"), indent=2)
print("summary -> builds/othplein_roads_y126.json")
raise SystemExit(0 if same else 1)
