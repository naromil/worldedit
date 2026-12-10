"""qc_granary.py — Quarterton's grain estate, from qckit templates (Shorts batch 6: round-5
vote option A next to qc_watermill, "a granary"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): the granary is the centrepiece of an estate,
not a lone barn.  The signature move is the grain elevator: a nine-storey timber tower rising
from the middle of a five-storey gambrel granary, beside a yard of four tall silos.

    ###############
    #fff#GGGGG#s#s#     G  the granary: 5 x 4 cells, four storeys under a steep gambrel,
    #fff#GGGGG#####        the grain elevator (9 storeys) in its middle
    #fff#GGGGG#s#s#     s  four silos (seven storeys, hip caps), a lane between them
    #####GGGGG#####     B  the barns (two storeys, gambrel)
    #BBB#######HHH#     H  the farmhouse (three storeys, timbered)
    #BBB#fffff#HHH#     f  wheat fields with an irrigation channel
    #BBB#fffff#HHH#     #  farm tracks
    ###############

Every block was chosen for this estate (qckit has no defaults):

  granary     packed-mud infill in spruce timbering on a cobblestone ground storey, spruce-log frames,
              dark-oak dressings, a dark-oak gambrel, hay-coloured (oak) shutters
  elevator    the granary's blocks, a lantern finial on each crown
  silos       smooth stone with stone-brick bands and andesite hip caps
  barns       red terracotta under a dark-oak gambrel with spruce frames (barn red)
  farmhouse   calcite infill in dark-oak half-timber over a cobblestone ground floor
  tracks      dirt path and coarse dirt, hay bales on the joints
  fields      farmland under ripe wheat, a water channel down the axis

    python3 builds/qc_granary.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_granary.py   # render-only twin -> vision/out/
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

NAME = "qc_granary"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"G": "Granary", "s": "Silo", "B": "Barns", "H": "Farmhouse", "f": "Wheat field",
         "#": "Farm track"}
BUILD_ORDER = ["G", "s", "B", "H"]

LAYOUT = """
    ###############
    #fff#GGGGG#s#s#
    #fff#GGGGG#####
    #fff#GGGGG#s#s#
    #####GGGGG#####
    #BBB#######HHH#
    #BBB#fffff#HHH#
    #BBB#fffff#HHH#
    ###############
"""
HEIGHTS = """
    ...............
    .....44444.7.7.
    .....45954.....
    .....45554.7.7.
    .....44444.....
    .222.......333.
    .222.......333.
    .222.......333.
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)
# the elevator's open hall needs walls to climb on its way up from the granary floor
ELEVATOR_FLIGHTS = {(7, 1, 3, "S"): "wall", (7, 2, 4, "N"): "wall"}
FACES = {(7, 2, 9, side): "oculus" for side in "NESW"}

TRACK = dict(
    floor={1: "minecraft:coarse_dirt", 2: "minecraft:dirt_path",
           3: "minecraft:dirt_path", 4: "minecraft:coarse_dirt"},
    joint={1: "minecraft:hay_block"}, over=None, post=None,
    medallion="minecraft:packed_mud", centre="minecraft:hay_block")
FIELD = dict(
    floor={1: "minecraft:coarse_dirt", 2: "minecraft:farmland",
           3: "minecraft:farmland", 4: "minecraft:water"},
    joint={1: "minecraft:hay_block"}, over={2: "minecraft:wheat[age=7]",
                                            3: "minecraft:wheat[age=7]"}, post=None,
    medallion="minecraft:water", centre="minecraft:water")

GRANARY = dict(
    frame="minecraft:spruce_log", beam="minecraft:spruce_log",
    quoin="minecraft:spruce_log",
    floor="minecraft:spruce_planks", wall="minecraft:cobblestone",
    wall_upper="minecraft:packed_mud",
    glass="create:framed_glass",
    row="minecraft:spruce_stairs", coping="minecraft:spruce_stairs",
    roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
    roof_full="minecraft:dark_oak_planks", sill="minecraft:spruce_slab",
    capital="minecraft:spruce_log", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:spruce_fence", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:hay_block", plant="minecraft:grass",
    finial="minecraft:lantern",
    accent="minecraft:dark_oak_log", trim="minecraft:dark_oak_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:spruce_slab",
    shutter="minecraft:oak_trapdoor", crown="minecraft:spruce_log")
SILO = dict(GRANARY, wall="minecraft:smooth_stone", wall_upper="minecraft:smooth_stone",
            frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
            quoin="minecraft:stone_bricks", crown="minecraft:stone_bricks",
            accent="minecraft:stone_bricks", row="minecraft:stone_brick_stairs",
            coping="minecraft:stone_brick_stairs", trim="minecraft:stone_brick_stairs",
            roof="minecraft:andesite_stairs", roof_slab="minecraft:andesite_slab",
            roof_full="minecraft:andesite", shutter=None, door="minecraft:iron_door")
BARN = dict(GRANARY, wall="minecraft:terracotta", wall_upper="minecraft:red_terracotta",
            accent="minecraft:white_terracotta", trim="minecraft:spruce_stairs",
            shutter=None, door=None)
FARMHOUSE = dict(GRANARY, wall_upper="minecraft:calcite", frame="minecraft:dark_oak_log",
                 beam="minecraft:dark_oak_log", quoin="minecraft:dark_oak_log",
                 accent="minecraft:dark_oak_log", glass="create:framed_glass",
                 roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
                 roof_full="minecraft:spruce_planks", door="minecraft:dark_oak_door",
                 shutter="minecraft:spruce_trapdoor")

DECOR = dict(
    pot=["minecraft:potted_dandelion", "minecraft:potted_poppy", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:dandelion", "minecraft:poppy", "minecraft:cornflower",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:hay_block", "minecraft:barrel", "minecraft:composter"],
    logs="minecraft:oak_log",
    bush=["minecraft:oak_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves")

COLUMNS = {
    "G": soften(cap="minecraft:spruce_stairs", base="minecraft:cobblestone"),
    "s": soften(cap="minecraft:stone_brick_stairs", base="minecraft:cobblestone"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=TRACK)
    p.road("f", blocks=FIELD)
    p.building("G", "warehouse", row=False, blocks=GRANARY, storeys=STOREYS, piers="thick",
               roof="gambrel", roof_steep=4, roof_rise=12,
               doors=[(7, 4, "S"), (7, 1, "N"), (5, 2, "W"), (9, 2, "E")], door_width=3,
               facade_ground="arcade", facade="timber", facade_top="louvred",
               facade_at=FACES, party=ELEVATOR_FLIGHTS, portal=True,
               finish=COLUMNS["G"])
    p.building("s", "tower", blocks=SILO, storeys=STOREYS, piers="thick",
               doors=[(11, 1, "W"), (13, 1, "E"), (11, 3, "W"), (13, 3, "E")],
               facade="blind", facade_top="louvred", finish=COLUMNS["s"])
    p.building("B", "warehouse", row=False, blocks=BARN, storeys=STOREYS, roof="gambrel",
               roof_steep=4, roof_rise=12, facade_ground="arcade", facade="louvred",
               doors=[(2, 5, "N"), (2, 7, "S")], door_width=3)
    p.building("H", "cottage", blocks=FARMHOUSE, storeys=STOREYS, roof="gable")
    p.decor(DECOR, density=0.6, variety="order")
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
