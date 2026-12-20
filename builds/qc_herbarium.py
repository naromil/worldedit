"""qc_herbarium.py — Quarterton's herbarium, from qckit templates (Shorts batch 9: round-8 vote
option A next to qc_botanical_garden, "a herbarium"; pre-chosen, no audience answer for this lot).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time"): the herbarium is built as a tree.  A three-by-three trunk of specimen
stores rises twelve storeys from a physic garden; four branches of pressing rooms reach six cells
out to the north, south, east and west on storeys 5-6, and from each branch tip a seed pod (a
two-storey room) hangs down to storey 3, over the garden paths; a canopy ring of archive
floors on storeys 9-10 spreads seven cells wide round the trunk, its roof a garden.  Nothing but
the trunk touches the ground: every branch, pod and canopy cell is a qckit span.

    plan (ground)                          V  trunk (12 storeys)
    ###############                        branches: spans on storeys 5-6, d 2..6 from the
    #PP~~~~#~~~~PP#                           centre on the N/S/E/W lines (d 2-3: 5-10,
    #PP~~~~#~~~~PP#                           tied into the canopy)
    #~~~~~~#~~~~~~#                        pods: the branch tips (d 6) hang to storey 3
    ...    #       (paths on the axes)     canopy: spans on storeys 9-10, d 2-3 round it
    #######VVV#####                        P  corner pressing houses (glass, 2)
    ...                                    ~  physic-garden beds   #  paths

Blocks: the tree in packed mud (bark brown) on dark-oak frames with dark-oak dressings and
lanterns, its roofs garden beds of moss and azalea, so the canopy reads green from above; the
pressing houses calcite on waxed oxidized-copper frames, curtain glass; paths in mossy stone
bricks and gravel, beds of grass and moss.

    python3 builds/qc_herbarium.py
    QC_RENDER=1 python3 builds/qc_herbarium.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_herbarium"
NAMES = {"V": "Herbarium tree", "P": "Pressing house", "~": "Physic garden", "#": "Path"}
BUILD_ORDER = ["V", "P"]

N, C = 15, 7
grid = [["~"] * N for _ in range(N)]
for i in range(N):
    grid[0][i] = grid[N - 1][i] = grid[i][0] = grid[i][N - 1] = "#"
    grid[C][i] = grid[i][C] = "#"
STOREYS, SPAN = {}, {}
for x in range(C - 1, C + 2):
    for z in range(C - 1, C + 2):
        grid[z][x] = "V"
        STOREYS[(x, z)] = 12
for x, z in [(x, z) for x in (1, 2, 12, 13) for z in (1, 2, 12, 13)]:
    grid[z][x] = "P"
    STOREYS[(x, z)] = 2
for z in range(N):
    for x in range(N):
        d = max(abs(x - C), abs(z - C))
        axis = x == C or z == C
        if axis and d == 6:
            SPAN[(x, z)] = (3, 7)          # the pod under the branch tip
        elif axis and d in (4, 5):
            SPAN[(x, z)] = (5, 7)          # the branch
        elif axis and d in (2, 3):
            SPAN[(x, z)] = (5, 11)         # branch tied into the canopy
        elif d in (2, 3):
            SPAN[(x, z)] = (9, 11)         # the canopy
LAYOUT = "\n".join("".join(r) for r in grid)

PATH = dict(
    floor={1: "minecraft:mossy_stone_bricks", 2: "minecraft:gravel",
           3: "minecraft:mossy_stone_bricks", 4: "minecraft:gravel"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:mossy_stone_bricks", centre="minecraft:lantern")
BEDS = dict(PATH, floor={1: "minecraft:mossy_stone_bricks", 2: "minecraft:grass_block",
                         3: "minecraft:moss_block", 4: "minecraft:grass_block"},
            medallion="minecraft:moss_block", centre="minecraft:grass_block")

TREE = dict(
    frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:dark_oak_log",
    floor="minecraft:spruce_planks", wall="minecraft:packed_mud", glass="create:framed_glass",
    row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
    roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
    roof_full="minecraft:dark_oak_planks", sill="minecraft:dark_oak_slab",
    capital="minecraft:stripped_dark_oak_log", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:azalea_leaves", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:flowering_azalea",
    finial="minecraft:lantern", crown="minecraft:stripped_dark_oak_log",
    accent="minecraft:dark_oak_planks", trim="minecraft:dark_oak_stairs",
    rail="minecraft:dark_oak_fence", balcony="minecraft:dark_oak_slab", shutter=None,
    deck="minecraft:moss_block")
PRESS = dict(TREE, frame="minecraft:waxed_oxidized_copper", beam="minecraft:waxed_oxidized_copper",
             quoin="minecraft:waxed_oxidized_copper", wall="minecraft:calcite",
             accent="minecraft:waxed_oxidized_cut_copper",
             roof="minecraft:waxed_oxidized_cut_copper_stairs",
             roof_slab="minecraft:waxed_oxidized_cut_copper_slab",
             roof_full="minecraft:waxed_oxidized_cut_copper", deck="minecraft:smooth_stone",
             parapet="minecraft:iron_bars", row="minecraft:smooth_quartz_stairs",
             coping="minecraft:smooth_quartz_stairs", trim="minecraft:smooth_quartz_stairs",
             sill="minecraft:smooth_quartz_slab", capital="minecraft:chiseled_quartz_block")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_blue_orchid", "minecraft:potted_allium"],
    planter="minecraft:moss_block",
    flower=["minecraft:allium", "minecraft:blue_orchid", "minecraft:oxeye_daisy", "minecraft:fern"],
    seat="minecraft:dark_oak_stairs", goods=["minecraft:barrel", "minecraft:composter"],
    bush="minecraft:azalea_leaves", post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:dark_oak_log", crown="minecraft:azalea_leaves")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=PATH)
    p.road("~", blocks=BEDS)
    lo, hi = C - 1, C + 1
    p.building("V", "library", blocks=TREE, storeys=STOREYS, roof="garden", span=SPAN,
               doors=[(C, lo, "N"), (C, hi, "S"), (lo, C, "W"), (hi, C, "E")],
               facade_ground="arched", facade=["timber", "framed"], facade_top="oculus",
               facade_end="bay", portal=True)
    p.building("P", "office", blocks=PRESS, storeys=STOREYS, roof="hip",
               doors=[(2, 1, "E"), (12, 1, "W"), (2, 13, "E"), (12, 13, "W")],
               facade="mullioned", facade_ground="arcade")
    p.decor(DECOR, density=0.7, yards="~")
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
