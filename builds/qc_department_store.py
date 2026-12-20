"""qc_department_store.py — Quarterton's department store, from qckit templates (Shorts batch 9:
round-8 vote option A next to qc_glass_arcade, "a department store"; pre-chosen, no audience
answer for this lot).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time"): an inverted ziggurat.  Only a 5x5 core of shop floors stands on the
ground; every two storeys the store steps *out* one cell over the boulevard on all four sides
(qckit spans over road cells), so it grows wider as it climbs, a stepped funnel of floors
hanging over the street: 25 cells at street level, 121 at the top (11x11).  Four corner kiosks stand
under the overhang's tips.

    E  the store: a 5x5 core on the ground (8 storeys, a 3x3 crown rising 3 more over
       the roof garden); ring 1 hangs over the street from storey 2, ring 2 from 4,
       ring 3 from 6 (spans), so the roof is 11x11 cells (trimmed from 4 rings and 10
       storeys, which made a 136 s Short)
    K  corner kiosks (one storey) under the overhang's tips
    #  the boulevard (15x15 cells) under the overhangs

Blocks, chosen for this store (the glass arcade next door is sandstone, quartz and copper):
deep emerald prismarine bricks on a dark-prismarine frame, waxed cut copper dressings (warm on
the green), a garden roof; kiosks in the same family with copper roofs.  Streets in polished
diorite and calcite with copper-lantern joints.

    python3 builds/qc_department_store.py
    QC_RENDER=1 python3 builds/qc_department_store.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_department_store"
NAMES = {"E": "Department store", "K": "Kiosk", "#": "Boulevard"}
BUILD_ORDER = ["E", "K"]

N = 15                      # map is N x N cells
C = N // 2                  # centre cell
CORE = 2                    # core half-width (5x5)
TOP = 8                     # storeys of the store
RINGS = {1: 2, 2: 4, 3: 6}   # ring (cells out from the core) -> first storey it has

grid = [["#"] * N for _ in range(N)]
for x, z in ((1, 1), (N - 2, 1), (1, N - 2), (N - 2, N - 2)):
    grid[z][x] = "K"
SPAN, STOREYS = {}, {}
for z in range(N):
    for x in range(N):
        d = max(abs(x - C), abs(z - C))
        if d <= CORE:
            grid[z][x] = "E"
            STOREYS[(x, z)] = TOP + (3 if d <= 1 else 0)     # a 3x3 crown over the roof garden
        elif d - CORE in RINGS:
            SPAN[(x, z)] = (RINGS[d - CORE], TOP)
for x, z in ((1, 1), (N - 2, 1), (1, N - 2), (N - 2, N - 2)):
    STOREYS[(x, z)] = 1
LAYOUT = "\n".join("".join(r) for r in grid)

STREET = dict(
    floor={1: "minecraft:polished_diorite", 2: "minecraft:calcite",
           3: "minecraft:polished_diorite", 4: "minecraft:smooth_stone"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:waxed_cut_copper", centre="minecraft:lantern")

STORE = dict(
    frame="minecraft:dark_prismarine", beam="minecraft:dark_prismarine",
    quoin="minecraft:dark_prismarine",
    floor="minecraft:dark_oak_planks", wall="minecraft:prismarine_bricks",
    glass="create:framed_glass",
    row="minecraft:prismarine_brick_stairs", coping="minecraft:prismarine_brick_stairs",
    roof="minecraft:dark_prismarine_stairs", roof_slab="minecraft:dark_prismarine_slab",
    roof_full="minecraft:dark_prismarine", sill="minecraft:prismarine_brick_slab",
    capital="minecraft:waxed_cut_copper", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:waxed_cut_copper_slab", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:lantern", crown="minecraft:waxed_cut_copper",
    accent="minecraft:waxed_cut_copper", trim="minecraft:waxed_cut_copper_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:waxed_cut_copper_slab", shutter=None,
    deck="minecraft:polished_diorite")
KIOSK = dict(STORE, roof="minecraft:waxed_cut_copper_stairs",
             roof_slab="minecraft:waxed_cut_copper_slab", roof_full="minecraft:waxed_cut_copper",
             wall="minecraft:dark_prismarine", accent="minecraft:prismarine_bricks")

DECOR = dict(
    pot=["minecraft:potted_azalea_bush", "minecraft:potted_fern"],
    planter="minecraft:moss_block", flower=["minecraft:white_tulip", "minecraft:grass"],
    seat="minecraft:dark_oak_stairs", goods=["minecraft:barrel", "minecraft:chest"],
    awning=["minecraft:cyan_wool", "minecraft:white_wool"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    lo, hi = C - CORE, C + CORE
    p.building("E", "office", blocks=STORE, storeys=STOREYS, roof="garden", span=SPAN,
               doors=[(C, hi, "S"), (C, lo, "N"), (lo, C, "W"), (hi, C, "E")], door_width=3,
               facade_ground="arcade", facade=["mullioned", "pilastered"],
               facade_top="arched", facade_end="bay", portal=True)
    p.building("K", "shop", blocks=KIOSK, storeys=STOREYS, roof="hip",
               doors=[(1, 1, "E"), (N - 2, 1, "W"), (1, N - 2, "E"), (N - 2, N - 2, "W")],
               facade="arcade")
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
