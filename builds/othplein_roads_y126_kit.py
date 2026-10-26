"""othplein_roads_y126_kit.py — the roof-level road, rebuilt as a self-contained kit.

The world's roof-level street is 7 wide and its cross-section is

    leaves(1) | glowstone(1) | carriageway body(3) | glowstone(1) | leaves(1)

Buildings around it eat into those lanes and cut the street, so a plain extract reads
ragged and incomplete. This rebuilds the road *as if no building were there*:

 1. read the pavement at y126 (a paving block with no building on it) and keep the largest
    connected network — the streets the world actually has;
 2. heal it (closing/opening + a 3x3 median) so a building standing on the street line no
    longer breaks the corridor and the nibbled edges come back straight;
 3. find the **straight corridor bands**: a row (or column) whose road run is >= 12 long
    belongs to a horizontal (vertical) corridor; consecutive such rows form a band, whose
    middle 3 rows/columns are the body, +-2 the glowstone lanes, +-3 the leaf rows. Bands
    are rebuilt at exactly that width, so the body is 3 wide everywhere, not whatever width
    the buildings happened to leave;
 4. materials are the world's own where it has them — the carriageway keeps its paving, an
    existing glowstone/froglight stays in its lane, an existing leaf row stays — and gaps
    are filled with the road's own ids;
 5. fences/railings at walk level and lanterns above it that stand in the road are carried
    over too.

    cd ~/Tools/worldedit && python3 builds/othplein_roads_y126_kit.py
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
MIN_RUN = 12                  # a road run shorter than this is not a corridor
BAND_MAX = 9                  # a band taller/wider than this is a plaza, not a street
GLOW_FILL = "rechiseled:glowstone_small_tiles_connecting"
LEAF_FILL = "biomesoplenty:yellow_maple_leaves"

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
FENCE_ID = ("fence", "bars", "railing", "wall_gate")
LIGHT_ID = ("lantern", "glowstone", "froglight", "sea_lantern", "shroomlight", "torch")
LEAF_ID = ("leaves",)

blocks = read_box(REGION, X0, X1, Z0, Z1, Y, Y + 6)


def nm(x, y, z):
    v = blocks.get((x, y, z))
    return short(v) if v else "air"


def is_pave(n):
    return any(k in n for k in PAVE) and not any(k in n for k in NOT_PAVE)


def is_mass(n):
    return n != "air" and not any(k in n for k in FURNITURE)


def comps(mask):
    seen, out = set(), []
    for p in sorted(mask):
        if p in seen:
            continue
        stack, c = [p], set()
        seen.add(p)
        while stack:
            x, z = stack.pop()
            c.add((x, z))
            for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                if q in mask and q not in seen:
                    seen.add(q)
                    stack.append(q)
        out.append(c)
    out.sort(key=len, reverse=True)
    return out


def disk(r):
    return [(dx, dz) for dx in range(-r, r + 1) for dz in range(-r, r + 1)
            if dx * dx + dz * dz <= r * r]


def dilate(m, k):
    return {(x + dx, z + dz) for (x, z) in m for dx, dz in k}


def erode(m, k):
    return {p for p in m if all((p[0] + dx, p[1] + dz) in m for dx, dz in k)}


def majority(m, passes=1):
    """3x3 median filter: straightens a ragged boundary without moving the corridor."""
    out = m
    for _ in range(passes):
        nxt = set()
        cand = {(x + dx, z + dz) for (x, z) in out
                for dx in (-1, 0, 1) for dz in (-1, 0, 1)}
        for (x, z) in cand:
            if sum((x + dx, z + dz) in out for dx in (-1, 0, 1) for dz in (-1, 0, 1)) >= 5:
                nxt.add((x, z))
        out = nxt
    return out


# ------------------------------------------------------------------ 1-2. streets, healed
cand = {(x, z) for x in range(X0, X1 + 1) for z in range(Z0, Z1 + 1)
        if is_pave(nm(x, Y, z)) and sum(is_mass(nm(x, Y + dy, z)) for dy in range(1, 7)) < 2}
base = comps(cand)[0]
healed = comps(erode(dilate(base, disk(3)), disk(3)) | base)[0]
M = comps(majority(erode(dilate(healed, disk(2)), disk(2)), passes=2))[0]
print(f"street pavement {len(base)} -> healed {len(healed)} -> straightened {len(M)}")


# ------------------------------------------------------------------ 3. the profile
# Thinning gives the corridor centreline. Stamping leaves|glow|body(3)|glow|leaves on that
# centreline is what makes the cross-section uniform: it does not follow the notches the
# buildings cut into the lanes, and it bridges a street that a building has cut in two.
def skeleton(m):
    """Zhang-Suen thinning."""
    img = {p: True for p in m}
    changed = True
    while changed:
        changed = False
        for step in (0, 1):
            rem = []
            for (x, z) in img:
                P = [img.get((x, z - 1), False), img.get((x + 1, z - 1), False),
                     img.get((x + 1, z), False), img.get((x + 1, z + 1), False),
                     img.get((x, z + 1), False), img.get((x - 1, z + 1), False),
                     img.get((x - 1, z), False), img.get((x - 1, z - 1), False)]
                n = sum(P)
                if not 2 <= n <= 6:
                    continue
                seq = P + P[:1]
                if sum(1 for i in range(8) if not seq[i] and seq[i + 1]) != 1:
                    continue
                if step == 0:
                    if (P[0] and P[2] and P[4]) or (P[2] and P[4] and P[6]):
                        continue
                else:
                    if (P[0] and P[2] and P[6]) or (P[0] and P[4] and P[6]):
                        continue
                rem.append((x, z))
            for p in rem:
                del img[p]
            changed = changed or bool(rem)
    return set(img)


sk = skeleton(M)
print(f"centreline: {len(sk)} cells")

zone: dict[tuple[int, int], str] = {}
rank = {"body": 0, "glow": 1, "leaf": 2}

# Stamp the profile as a 7x7 square on every centreline cell: Chebyshev 0-1 body (3 wide),
# 2 glowstone lane, 3 leaf row, with body winning wherever stamps overlap. The square (not
# a single perpendicular line) is what keeps the band unbroken through bends and junctions;
# at a bend the lanes thicken by a block, which is the junction medallion this city has.
for (sx, sz) in sk:
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            d = max(abs(dx), abs(dz))
            kind = "body" if d <= 1 else "glow" if d == 2 else "leaf"
            p = (sx + dx, sz + dz)
            if p not in zone or rank[kind] < rank[zone[p]]:
                zone[p] = kind

# a stray ring left by a hole in the pavement is not a street: keep the biggest piece
pieces = comps(set(zone))
if len(pieces) > 1:
    keep = pieces[0]
    zone = {p: k for p, k in zone.items() if p in keep}
print("profile cells:", dict(collections.Counter(zone.values())))

# ------------------------------------------------------------------ 4. materials
DEFAULT_PAVE = "rechiseled:stone_path_connecting"
near = {p: p for p in base}
frontier = list(base)
while frontier:
    nxt = []
    for (x, z) in frontier:
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, z + dz)
            if q in zone and q not in near:
                near[q] = near[(x, z)]
                nxt.append(q)
    frontier = nxt

build = schemgen.Build()
filled = 0
for (x, z), kind in zone.items():
    state = blocks.get((x, Y, z))
    n = short(state) if state else "air"
    if kind == "body":
        if state and is_pave(n):
            out = state
        else:
            src = near.get((x, z))
            filled += 1
            if src is None:
                out = DEFAULT_PAVE
            else:
                out = blocks.get((src[0], Y, src[1]), DEFAULT_PAVE)
    elif kind == "glow":
        out = state if (n != "air" and any(k in n for k in LIGHT_ID)) else GLOW_FILL
    else:
        out = state if (n != "air" and any(k in n for k in LEAF_ID)) else LEAF_FILL
    build.set(x, Y, z, out)

# ------------------------------------------------------------------ 5. fences + lanterns
fences = lanterns = 0
for (x, z) in list(zone):
    for dy, kinds in ((1, FENCE_ID), (2, LIGHT_ID), (3, LIGHT_ID)):
        state = blocks.get((x, Y + dy, z))
        if not state:
            continue
        if any(k in short(state) for k in kinds):
            build.set(x, Y + dy, z, state)
            fences += dy == 1
            lanterns += dy > 1
print(f"furniture carried: {fences} fence/rail cells, {lanterns} light cells")
print(f"body cells filled with the nearest street material: {filled}")

# ------------------------------------------------------------------ 6. write
name = "othplein_roads_y126_kit"
path = schemgen.save(build, name, origin_at=(X0, Y, Z0),
                     volume=((X0, Y, Z0), (X1, Y + 3, Z1)),
                     metadata={"floor": "y126 (storey 9, roof level)",
                               "kind": "road kit: leaves|glowstone|body(3)|glowstone|leaves",
                               "note": "rebuilt from the save; building damage healed"})
got = verify.decode(path)
got_blocks = {p: s for p, s in got["blocks"].items() if s != "minecraft:air"}
same = got_blocks == {(x - X0, y - Y, z - Z0): s for (x, y, z), s in build.blocks.items()}
print(f"{path}\n  {len(build.blocks)} blocks, {len(set(build.blocks.values()))} states, "
      f"decode {len(got_blocks)} -> {'OK identical' if same else 'MISMATCH'}")

json.dump(dict(floor=Y, profile=dict(collections.Counter(zone.values())),
               centreline=len(sk),
               blocks=len(build.blocks), file=path, roundtrip=bool(same),
               surface=collections.Counter(short(s) for s in build.blocks.values()).most_common(24)),
          open(os.path.join(HERE, "othplein_roads_y126_kit.json"), "w"), indent=2)
raise SystemExit(0 if same else 1)
