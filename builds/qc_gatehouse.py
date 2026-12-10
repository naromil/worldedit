"""qc_gatehouse.py — Quarterton's town gate, from qckit templates (Shorts batch 6: round-5
vote option A next to qc_stone_bridge, "a gatehouse"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): the gatehouse is the centrepiece of a gate
quarter, not a lone arch.  The signature move is the twin-towered gate: two seven-storey
towers joined by a three-storey span that the street passes under, set in a stretch of town
wall, with the market inside the gate and the fair field outside it.

    ###############
    #HHH#ttttt#MMM#     G  the gate: two 2 x 2-cell towers (7 storeys) and the span over
    #HHH#ttttt#MMM#        the gate passage (storeys 1-3)
    #####ttttt#####     W  the town wall: two cells thick, three storeys, battlemented
    #WWWWGG#GGWWWW#     H  the guard houses (three storeys)
    #WWWWGG#GGWWWW#     M  the toll house (three storeys, pilastered)
    ###############     t  the market inside the gate
    #BBB#ppppp#AAA#     p  the fair field outside it
    #BBB#ppppp#AAA#     B  the stables (two storeys, gambrel)
    ###############     A  the gate inn (three storeys, timbered)

Every block was chosen for this quarter (qckit has no defaults):

  gate, wall   cobblestone-and-stone-brick masonry with mossy weathering, polished-
               deepslate frames and dressings, deepslate-tile caps on the towers
  guard houses stone bricks under a slate hip, spruce shutters
  toll house   smooth stone with polished-deepslate pilasters
  stables      spruce timber over a cobblestone ground storey, dark-oak gambrel
  inn          calcite infill in dark-oak half-timber, a spruce gable roof
  streets      cobblestone lanes, a stone-brick axis, lanterns on the joints
  market       stone and polished andesite, a fountain on each node
  fair field   grass and coarse dirt

    python3 builds/qc_gatehouse.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_gatehouse.py   # render-only twin -> vision/out/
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

NAME = "qc_gatehouse"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"G": "Town gate", "W": "Town wall", "H": "Guard houses", "M": "Toll house",
         "B": "Stables", "A": "Gate inn", "t": "Market", "p": "Fair field", "#": "Street"}
BUILD_ORDER = ["W", "G", "H", "M", "B", "A"]

LAYOUT = """
    ###############
    #HHH#ttttt#MMM#
    #HHH#ttttt#MMM#
    #####ttttt#####
    #WWWWGG#GGWWWW#
    #WWWWGG#GGWWWW#
    ###############
    #BBB#ppppp#AAA#
    #BBB#ppppp#AAA#
    ###############
"""
HEIGHTS = """
    ...............
    .333.......333.
    .333.......333.
    ...............
    .333377.773333.
    .333377.773333.
    ...............
    .222.......333.
    .222.......333.
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)
SPAN = {(7, 4): (1, 4), (7, 5): (1, 4)}        # over the gate passage, storeys 1-3
FACES = {}
for cx in (5, 6, 8, 9):
    for cz in (4, 5):
        FACES[(cx, cz, 7)] = "lancet"
FACES[(7, 5, 3, "S")] = "oculus"                # the town's clock over the outer arch

STREET = dict(
    floor={1: "minecraft:cobblestone", 2: "minecraft:cobblestone",
           3: "minecraft:stone", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")
MARKET = dict(
    floor={1: "minecraft:stone", 2: "minecraft:polished_andesite",
           3: "minecraft:stone", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")
FAIR = dict(
    floor={1: "minecraft:coarse_dirt", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:coarse_dirt"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

WALL = dict(
    frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
    quoin="minecraft:stone_bricks",
    floor="minecraft:spruce_planks", wall="minecraft:stone_bricks",
    wall_mix={"minecraft:mossy_cobblestone": 0.12, "minecraft:cobblestone": 0.18,
              "minecraft:cracked_stone_bricks": 0.08},
    glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:cobblestone_wall", flight="minecraft:spruce_stairs",
    deck="minecraft:stone_bricks",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:grass",
    accent="minecraft:polished_deepslate", trim="minecraft:polished_deepslate_stairs",
    rail="minecraft:cobblestone_wall", balcony="minecraft:stone_brick_slab",
    shutter=None, crown="minecraft:stone_bricks")
GATE = dict(WALL, quoin="minecraft:chiseled_stone_bricks",
            crown="minecraft:chiseled_stone_bricks", finial="minecraft:lantern")
GUARD = dict(WALL, wall_mix=None, shutter="minecraft:spruce_trapdoor")
GUARD.pop("wall_mix")
TOLL = dict(GUARD, wall="minecraft:smooth_stone", quoin="minecraft:polished_deepslate",
            crown="minecraft:polished_deepslate", shutter=None)
STABLES = dict(GUARD, wall="minecraft:cobblestone", wall_upper="minecraft:stripped_spruce_wood",
               frame="minecraft:spruce_log", beam="minecraft:spruce_log",
               quoin="minecraft:spruce_log", accent="minecraft:dark_oak_log",
               roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
               roof_full="minecraft:dark_oak_planks", trim="minecraft:spruce_stairs",
               shutter=None, door=None)
INN = dict(GUARD, wall="minecraft:cobblestone", wall_upper="minecraft:calcite",
           frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
           quoin="minecraft:dark_oak_log", accent="minecraft:dark_oak_log",
           roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
           roof_full="minecraft:spruce_planks", trim="minecraft:spruce_stairs",
           door="minecraft:dark_oak_door")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:poppy", "minecraft:dandelion", "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:hay_block", "minecraft:chest"],
    logs="minecraft:spruce_log",
    bush=["minecraft:oak_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    awning="minecraft:red_wool",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:cobblestone_wall")

COLUMNS = {
    "G": soften(cap="minecraft:stone_brick_stairs", base="minecraft:cobblestone"),
    "W": soften(cap="minecraft:stone_brick_stairs", base="minecraft:cobblestone"),
    "M": soften(cap="minecraft:polished_deepslate_stairs", base="minecraft:cobblestone"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("t", blocks=MARKET)
    p.road("p", blocks=FAIR)
    p.building("W", "house", blocks=WALL, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(2, 4, "N"), (12, 4, "N")], facade="lancet", facade_ground="blind",
               finish=COLUMNS["W"])
    p.building("G", "tower", blocks=GATE, storeys=STOREYS, roof="hip", piers="thick",
               span=SPAN, doors=[(5, 5, "S"), (9, 5, "S")],
               facade="twin", facade_ground="blind", facade_at=FACES, portal=True,
               finish=COLUMNS["G"])
    p.building("H", "house", blocks=GUARD, storeys=STOREYS, facade="framed")
    p.building("M", "manor", blocks=TOLL, storeys=STOREYS, piers="thick",
               facade_ground="pilastered", portal=True, finish=COLUMNS["M"])
    p.building("B", "warehouse", row=False, blocks=STABLES, storeys=STOREYS, roof="gambrel",
               roof_steep=4, roof_rise=12, facade_ground="arcade", facade="louvred",
               doors=[(2, 7, "N")], door_width=3)
    p.building("A", "cottage", blocks=INN, storeys=STOREYS, roof="gable")
    p.decor(DECOR, density=0.6, yards="p", variety="order")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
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
