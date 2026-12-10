"""qc_dry_dock.py — Quarterton's dry dock, from qckit templates (Shorts batch 8: round-7 vote
option A next to qc_naval_dockyard, "a dry dock"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a graving-dock yard, not one basin.  The
signature move is the pair of gantry cranes: each stands on a tower on either quay and
crosses the whole dock three storeys up (qckit's `span`), so the dock runs under two bridges
from its head to the caisson, the floating gate that keeps the sea out at the east end.  A
pump house and its tall chimney drain the dock; the engine works, the mould loft, the dock
office and the timber sheds line both quays.

    ##################
    #PPPT#EEEEEEEE#MM#     d  the dock: 14 x 3 cells, drained, its floor stepped in stone
    #PPPT#EEEEEEEE#MM#     C  the caisson (one storey across the dock mouth)
    #qqqqqKqqqqLqqqqqq     ~  the sea outside it
    #ddddddddddddddC~~     K L  two gantry cranes: towers of five on the quays, the gantry
    #ddddddddddddddC~~        across the dock on storeys 3-4
    #ddddddddddddddC~~     P  pump house (three storeys)   T  its chimney (eleven)
    #qqqqqKqqqqLqqqqqq     E  engine works (two, a gable)  M  mould loft (four)
    #OOOO#SSSSS#BBBBB#     O  dock office (three)  S  timber sheds (two)  B  boiler shop
    #OOOO#SSSSS#BBBBB#     q  quays   #  dock roads
    #################~

Every block was chosen for this yard (qckit has no defaults; the naval dockyard next door is
red brick and slate, so the dock is the older stone engineering beside it):

  pump house terracotta (a warm engine-house brick) with polished-deepslate frames and
             stone-brick dressings, arched windows, a slate hip
  chimney    bricks with deepslate quoins, diapered, a blackstone crown
  works      stone-brick ground storey, terracotta above, spruce framework, louvred, a slate
             gable
  cranes     smooth basalt and polished blackstone (iron), exposed-copper dressings and cap
  caisson    polished blackstone bricks, a flat deck
  office     calcite and stone bricks, pilastered, a slate hip
  dock       stone bricks, mossy stone bricks and andesite stepping down to its floor
  quays      stone bricks and polished andesite, lanterns on the joints; the sea water

    python3 builds/qc_dry_dock.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_dry_dock.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_dry_dock"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"d": "Dry dock", "C": "Caisson", "~": "Sea", "K": "West gantry crane",
         "L": "East gantry crane", "P": "Pump house", "T": "Chimney", "E": "Engine works",
         "M": "Mould loft", "O": "Dock office", "S": "Timber sheds", "B": "Boiler shop",
         "q": "Quay", "#": "Dock road"}
BUILD_ORDER = ["C", "K", "L", "P", "T", "E", "M", "O", "S", "B"]

LAYOUT = """
    ##################
    #PPPT#EEEEEEEE#MM#
    #PPPT#EEEEEEEE#MM#
    #qqqqqKqqqqLqqqqqq
    #ddddddddddddddC~~
    #ddddddddddddddC~~
    #ddddddddddddddC~~
    #qqqqqKqqqqLqqqqqq
    #OOOO#SSSSS#BBBBB#
    #OOOO#SSSSS#BBBBB#
    #################~
"""
HEIGHTS = """
    ..................
    .333b.22222222.44.
    .333b.22222222.44.
    ......5....5......
    ...............1..
    ...............1..
    ...............1..
    ......5....5......
    .3333.22222.22222.
    .3333.22222.22222.
    ..................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)


def gantry(cx):
    """A crane's bridge: storeys 3-4 over the three dock cells between its two towers."""
    return {(cx, cz): (3, 5) for cz in (4, 5, 6)}


ROAD = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:polished_andesite",
           3: "minecraft:stone_bricks", 4: "minecraft:andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:lantern")
QUAY = dict(ROAD, floor={1: "minecraft:stone_bricks", 2: "minecraft:polished_andesite",
                         3: "minecraft:polished_andesite", 4: "minecraft:stone_bricks"},
            medallion="minecraft:polished_andesite")
DOCK = dict(ROAD, floor={1: "minecraft:stone_bricks", 2: "minecraft:mossy_stone_bricks",
                         3: "minecraft:andesite", 4: "minecraft:polished_andesite"},
            joint={1: "minecraft:stone_bricks"},
            medallion="minecraft:polished_andesite", centre="minecraft:polished_andesite")
SEA = dict(ROAD, floor={1: "minecraft:stone_bricks", 2: "minecraft:water",
                        3: "minecraft:water", 4: "minecraft:water"},
           joint={1: "minecraft:stone_bricks"},
           medallion="minecraft:water", centre="minecraft:water")

PUMP = dict(
    frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
    quoin="minecraft:polished_deepslate",
    floor="minecraft:spruce_planks", wall="minecraft:terracotta",
    glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:stone_brick_wall", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_stone_bricks",
    accent="minecraft:stone_bricks", trim="minecraft:stone_brick_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:stone_brick_slab",
    shutter=None, gable="minecraft:terracotta", deck="minecraft:stone_bricks")
CHIMNEY = dict(PUMP, wall="minecraft:bricks", frame="minecraft:deepslate_bricks",
               beam="minecraft:deepslate_bricks", quoin="minecraft:deepslate_bricks",
               accent="minecraft:deepslate_bricks", row="minecraft:brick_stairs",
               coping="minecraft:brick_stairs", trim="minecraft:brick_stairs",
               crown="minecraft:polished_blackstone", finial=None,
               roof="minecraft:polished_blackstone_stairs",
               roof_slab="minecraft:polished_blackstone_slab",
               roof_full="minecraft:polished_blackstone")
WORKS = dict(PUMP, wall="minecraft:stone_bricks", wall_upper="minecraft:terracotta",
             frame="minecraft:stripped_spruce_log", beam="minecraft:stripped_spruce_log",
             quoin="minecraft:stripped_spruce_log", accent="minecraft:spruce_planks",
             gable="minecraft:terracotta")
CRANE = dict(PUMP, wall="minecraft:smooth_basalt", frame="minecraft:polished_blackstone",
             beam="minecraft:polished_blackstone", quoin="minecraft:polished_blackstone",
             accent="minecraft:waxed_exposed_cut_copper", floor="minecraft:spruce_planks",
             row="minecraft:polished_blackstone_stairs",
             coping="minecraft:polished_blackstone_stairs",
             trim="minecraft:polished_blackstone_stairs",
             sill="minecraft:polished_blackstone_slab",
             capital="minecraft:polished_blackstone_bricks",
             roof="minecraft:waxed_exposed_cut_copper_stairs",
             roof_slab="minecraft:waxed_exposed_cut_copper_slab",
             roof_full="minecraft:waxed_exposed_cut_copper",
             parapet="minecraft:polished_blackstone_wall", rail="minecraft:iron_bars",
             door="minecraft:iron_door", deck="minecraft:polished_blackstone",
             crown="minecraft:polished_blackstone_bricks")
CAISSON = dict(CRANE, wall="minecraft:polished_blackstone_bricks",
               accent="minecraft:polished_blackstone", deck="minecraft:spruce_planks",
               parapet="minecraft:iron_bars", door="minecraft:spruce_door")
OFFICE = dict(PUMP, wall="minecraft:calcite", wall_upper="minecraft:calcite",
              frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
              quoin="minecraft:stone_bricks", accent="minecraft:polished_andesite",
              door="minecraft:dark_oak_door", shutter="minecraft:spruce_trapdoor")
SHEDS = dict(WORKS, wall="minecraft:stripped_spruce_wood", wall_upper=None,
             frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
             quoin="minecraft:dark_oak_log", accent="minecraft:dark_oak_planks",
             gable="minecraft:stripped_spruce_wood", row="minecraft:spruce_stairs",
             coping="minecraft:spruce_stairs", trim="minecraft:spruce_stairs")
SHEDS.pop("wall_upper")
BOILER = dict(WORKS, wall="minecraft:terracotta", wall_upper="minecraft:terracotta",
              frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
              quoin="minecraft:polished_deepslate", accent="minecraft:stone_bricks")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_dead_bush"],
    planter="minecraft:coarse_dirt", flower=["minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:chest", "minecraft:stripped_spruce_log"],
    logs="minecraft:stripped_spruce_log",
    post="minecraft:spruce_fence", lamp="minecraft:lantern")

COLUMNS = {"T": soften(cap="minecraft:brick_stairs", base="minecraft:polished_deepslate")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("q", blocks=QUAY)
    p.road("d", blocks=DOCK)
    p.road("~", blocks=SEA)
    p.building("K", "tower", blocks=CRANE, storeys=STOREYS, roof="flat", piers="2x2",
               span=gantry(6), doors=[(6, 3, "W"), (6, 7, "E")],
               facade_ground="framed", facade="louvred", facade_top="diaper")
    p.building("L", "tower", blocks=CRANE, storeys=STOREYS, roof="flat", piers="2x2",
               span=gantry(11), doors=[(11, 3, "E"), (11, 7, "W")],
               facade_ground="framed", facade="louvred", facade_top="diaper")
    p.building("C", "warehouse", blocks=CAISSON, storeys=STOREYS, roof="flat",
               doors=[(15, 4, "W")], facade="louvred", facade_end="oculus")
    p.building("P", "hall", blocks=PUMP, storeys=STOREYS, roof="hip",
               doors=[(2, 2, "S")], door_width=3, facade_ground="arcade",
               facade="arched", facade_top="oculus", facade_end="twin", portal=True)
    p.building("T", "tower", blocks=CHIMNEY, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(4, 2, "S")], facade="diaper", facade_ground="framed",
               finish=COLUMNS["T"])
    p.building("E", "workshop", blocks=WORKS, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=8, doors=[(9, 2, "S"), (6, 1, "N")], door_width=3)
    p.building("M", "warehouse", blocks=BOILER, storeys=STOREYS, roof="hip",
               doors=[(15, 2, "S")], facade_ground="arcade", facade=["framed", "louvred"],
               facade_top="oculus")
    p.building("O", "manor", blocks=OFFICE, storeys=STOREYS, roof="hip",
               doors=[(2, 8, "N")], door_width=3)
    p.building("S", "workshop", blocks=SHEDS, storeys=STOREYS, roof="gable", roof_axis="z",
               roof_rise=8, doors=[(8, 8, "N")], door_width=3,
               facade_ground="arcade", facade="louvred", facade_end="framed")
    p.building("B", "workshop", blocks=BOILER, storeys=STOREYS, roof="gambrel", roof_axis="x",
               roof_steep=4, roof_rise=12, doors=[(14, 8, "N")], door_width=3)
    p.decor(DECOR, density=0.6)
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the sea
        for q, s in list(b.blocks.items()):
            if s.startswith("minecraft:water"):
                b.blocks[q] = "minecraft:blue_ice"
    return b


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
