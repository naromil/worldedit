"""qc_rope_walk.py — Quarterton's rope walk, from qckit templates (Shorts batch 9: round-8 vote
option B next to qc_dry_dock, "a rope walk"; the audience's pick, user 2026-12-20).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time, likely use more unconventional shapes and constructs"): a rope walk is
one very long, very narrow shed where yarn is laid out and twisted.  Here the whole walk is
coiled like a rope on a quay: one building, one cell wide, 95 cells (~760 blocks) long, wound
into a square spiral with a lane between the coils.  It climbs as it winds in, from a single
storey at the outer end to five at the centre, and ends in the hemp tower, where the hemp is
stored and hackled before it is spun down the coil.

    #################
    #RRRRRRRRRRRRRRR#      R  the rope walk, one building wound in a spiral (1 -> 5 storeys)
    ###############R#      H  the hemp tower at the spiral's heart (9 storeys)
    #RRRRRRRRRRRRR#R#      #  the lanes between the coils
    #R###########R#R#
    #R#RRRRRRRRR#R#R#
    #R#R#######R#R#R#
    #R#R#HHHRRRR#R#R#
    #R#R#########R#R#
    #R#RRRRRRRRRRR#R#
    #R#############R#
    #RRRRRRRRRRRRRRR#
    #################

Blocks, chosen for this yard (the dry dock next door is stone and terracotta, so the walk is
the warmer brick of a working shed):

  walk   red brick walls, stripped dark-oak frames, sandstone dressings (pale on brick, so the
         window heads read), spruce-shingle hip roof, louvred and framed windows in a rhythm
  tower  the same brick on a polished-deepslate frame, thick columns with a stepped cap,
         lancet and twin windows, a deepslate-tile hip
  lanes  packed mud and coarse dirt (a working yard), stripped-spruce joints, lanterns

    python3 builds/qc_rope_walk.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_rope_walk.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan, soften                                  # noqa: E402

NAME = "qc_rope_walk"
NAMES = {"R": "Rope walk", "H": "Hemp tower", "#": "Lane"}
BUILD_ORDER = ["H", "R"]

W, H = 17, 13


def spiral(w, h, x0=1, z0=1):
    """A one-cell-wide square spiral with a one-cell lane between its coils, outer end first."""
    inside = lambda x, z: x0 <= x < w - x0 and z0 <= z < h - z0
    path, seen = [(x0, z0)], {(x0, z0)}
    dirs, k, turns = [(1, 0), (0, 1), (-1, 0), (0, -1)], 0, 0

    def free(x, z, dx, dz):
        n1, n2 = (x + dx, z + dz), (x + 2 * dx, z + 2 * dz)
        if not inside(*n1) or n1 in seen or n2 in seen:
            return False
        return all((n1[0] + sx, n1[1] + sz) not in seen for sx, sz in ((dz, dx), (-dz, -dx)))

    while turns < 2:
        x, z = path[-1]
        dx, dz = dirs[k]
        if free(x, z, dx, dz):
            path.append((x + dx, z + dz))
            seen.add(path[-1])
            turns = 0
        else:
            k, turns = (k + 1) % 4, turns + 1
    return path


PATH = spiral(W, H)
TOWER = PATH[-3:]
WALK = [c for c in PATH if c not in TOWER]
STOREYS = {c: 1 + (i * 5) // len(WALK) for i, c in enumerate(WALK)}
STOREYS.update({c: 9 for c in TOWER})

LAYOUT = [["#"] * W for _ in range(H)]
for c in WALK:
    LAYOUT[c[1]][c[0]] = "R"
for c in TOWER:
    LAYOUT[c[1]][c[0]] = "H"
LAYOUT = "\n".join("".join(r) for r in LAYOUT)

LANE = dict(
    floor={1: "minecraft:packed_mud", 2: "minecraft:coarse_dirt",
           3: "minecraft:packed_mud", 4: "minecraft:coarse_dirt"},
    joint={1: "minecraft:lantern", 2: "minecraft:stripped_spruce_wood"}, over=None, post=None,
    medallion="minecraft:stripped_spruce_wood", centre="minecraft:lantern")

WALKB = dict(
    frame="minecraft:stripped_dark_oak_log", beam="minecraft:stripped_dark_oak_log",
    quoin="minecraft:stripped_dark_oak_log",
    floor="minecraft:spruce_planks", wall="minecraft:bricks", glass="create:framed_glass",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
    roof_full="minecraft:spruce_planks", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:spruce_fence", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:coarse_dirt", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_sandstone",
    accent="minecraft:smooth_sandstone", trim="minecraft:smooth_sandstone_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:smooth_sandstone_slab", shutter=None,
    gable="minecraft:bricks", deck="minecraft:spruce_planks")
TOWERB = dict(WALKB, frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
              quoin="minecraft:polished_deepslate",
              roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
              roof_full="minecraft:deepslate_tiles", crown="minecraft:chiseled_deepslate")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_dead_bush"],
    planter="minecraft:coarse_dirt", flower=["minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:hay_block", "minecraft:barrel", "minecraft:target"],
    logs="minecraft:stripped_spruce_log",
    post="minecraft:spruce_fence", lamp="minecraft:lantern")


def _doors():
    """The outer end of the coil opens west onto the outer lane; a few side doors along it."""
    out = [(PATH[0][0], PATH[0][1], "W")]
    for i in range(12, len(WALK), 24):
        x, z = WALK[i]
        for side, (dx, dz) in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
            if 0 <= z + dz < H and 0 <= x + dx < W and LAYOUT.splitlines()[z + dz][x + dx] == "#":
                out.append((x, z, side))
                break
    return out


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=LANE)
    p.building("R", "workshop", blocks=WALKB, storeys=STOREYS, roof="hip",
               doors=_doors(), facade_ground="framed", facade=["louvred", "framed", "framed"],
               facade_top="louvred", facade_end="oculus", portal=True)
    tx, tz = TOWER[-1]
    p.building("H", "tower", blocks=TOWERB, storeys=STOREYS, roof="hip", piers="thick",
               roof_rise=10, doors=[(tx, tz, "S")], facade_ground="arched",
               facade=["lancet", "twin"], facade_top="oculus",
               finish=soften(cap="minecraft:brick_stairs", base="minecraft:polished_deepslate"))
    p.decor(DECOR, density=0.6)
    return p.build()


def build():
    return plan().schem_build(render=os.environ.get("QC_RENDER") == "1")


def main():
    p = plan().report()
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
