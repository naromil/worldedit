"""qc_alpine_village.py — a mountain village scattered over a meadow, from qckit templates
(Shorts batch 3).

The layout is the design: no streets and no grid of blocks. Ten chalets of different shapes —
squares, L's, pairs — stand loose in one meadow, turned every way, each in its own spruce-fenced
yard, round a whitewashed church whose bell tower rises from its south porch. Only a lane
round the edge is paved.

    #############
    #AA~~~~B~~~C#    A..J  chalets (two or three storeys; an L, a pair or a square each)
    #AA~~~~B~~CC#    S     the church: a nave with a raised crossing, a 7-storey bell tower
    #~~~~~~~~~~~#          over the south porch
    #~~D~~~~~~E~#    ~     the meadow, a spruce fence round every yard
    #~~D~SSS~~E~#    #     the lane round the village
    #F~~~SSS~~~~#
    #F~~~~S~~GG~#
    #~~~~~~~~~G~#
    #~HH~~~~~~~~#
    #~H~~~I~~JJ~#
    #~~~~~I~~~J~#
    #############

Every block was chosen for this quarter (qckit has no defaults):

  chalets   cobblestone ground floor (a little moss in it) on pale stripped-spruce frames and
            columns; above, dark-oak studs on birch-plank or white-terracotta infill;
            deepslate-tile (slate) roofs with dark-oak cornices; dark-oak shutters, spruce-fence balcony rails, shroomlight lamps
  church    calcite (whitewash) on spruce, dark-oak roofs, lantern finials
  meadow    grass, a coarse-dirt strip round each house under the fence
  lane      mossy cobblestone, cobblestone and coarse dirt, shroomlight joints

Facades (qckit facade pieces):
  chalets   shuttered windows on the stone floor; balconies, timbering and oriels (bays)
            above, a different rhythm per house; twin lights in the gables
  church    lancets along the nave, an oculus in the tower top

    python3 builds/qc_alpine_village.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_alpine_village.py   # render-only twin -> vision/out/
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

NAME = "qc_alpine_village"
CHALETS = "ABCDEFGHIJ"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {c: f"Chalet {i + 1}" for i, c in enumerate(CHALETS)}
NAMES.update({"S": "Church", "~": "Meadow", "#": "Lane"})

LAYOUT = """
    #############
    #AA~~~~B~~~C#
    #AA~~~~B~~CC#
    #~~~~~~~~~~~#
    #~~D~~~~~~E~#
    #~~D~SSS~~E~#
    #F~~~SSS~~~~#
    #F~~~~S~~GG~#
    #~~~~~~~~~G~#
    #~HH~~~~~~~~#
    #~H~~~I~~JJ~#
    #~~~~~I~~~J~#
    #############
"""

HEIGHTS = """
    .............
    .33....2...2.
    .33....2..32.
    .............
    ...2......3..
    ...2.232..2..
    .2...222.....
    .2....7..32..
    ..........2..
    ..23.........
    ..2...2..23..
    ......2...2..
    .............
"""

LANE = dict(
    floor={1: "minecraft:mossy_cobblestone", 2: "minecraft:cobblestone",
           3: "minecraft:coarse_dirt", 4: "minecraft:coarse_dirt"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:cobblestone", centre="minecraft:shroomlight")

MEADOW = dict(
    floor={1: "minecraft:coarse_dirt", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint=None, over={1: "minecraft:spruce_fence"}, post=None,
    medallion="minecraft:grass_block", centre="minecraft:shroomlight")

CHALET = dict(
    frame="minecraft:stripped_spruce_log", beam="minecraft:stripped_spruce_log",
    quoin="minecraft:stripped_spruce_log",
    floor="minecraft:spruce_planks", wall="minecraft:cobblestone",
    wall_mix={"minecraft:mossy_cobblestone": 0.15},
    wall_upper="minecraft:birch_planks", glass="create:framed_glass",
    row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:spruce_slab",
    capital="minecraft:spruce_planks", light="minecraft:shroomlight",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:cobblestone_wall", flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial=None,
    accent="minecraft:dark_oak_log", trim="minecraft:dark_oak_stairs",
    shutter="minecraft:dark_oak_trapdoor", rail="minecraft:spruce_fence",
    balcony="minecraft:spruce_slab")

PLASTER = dict(CHALET, wall_upper="minecraft:white_terracotta")

CHURCH = dict(CHALET, wall="minecraft:calcite", wall_mix=None, wall_upper="minecraft:calcite",
              roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
              roof_full="minecraft:dark_oak_planks", row="minecraft:spruce_stairs",
              coping="minecraft:spruce_stairs", finial="minecraft:lantern",
              accent="minecraft:stripped_spruce_log", trim="minecraft:spruce_stairs")
del CHURCH["wall_mix"]

# a rhythm per chalet, so no two houses read alike
UPPER = {
    "A": dict(facade=["balcony", "timber"], facade_top="twin"),
    "B": dict(facade="timber", facade_top="timber"),
    "C": dict(facade=["bay", "timber"], facade_top="twin"),
    "D": dict(facade="balcony", facade_top="balcony"),
    "E": dict(facade="timber", facade_top="timber"),
    "F": dict(facade=["timber", "balcony"], facade_top="twin"),
    "G": dict(facade=["bay", "timber"], facade_top="timber"),
    "H": dict(facade=["balcony", "timber"], facade_top="twin"),
    "I": dict(facade="timber", facade_top="balcony"),
    "J": dict(facade=["timber", "bay"], facade_top="timber"),
}
INFILL = {c: (PLASTER if c in "BDGI" else CHALET) for c in CHALETS}

COLUMNS = soften(cap="minecraft:dark_oak_stairs", base="minecraft:mossy_cobblestone")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=LANE)
    p.road("~", blocks=MEADOW)
    common = dict(storeys=HEIGHTS, piers="thick", portal=True, finish=COLUMNS)
    for c in CHALETS:
        p.building(c, "cottage", blocks=INFILL[c], facade_ground="framed", **UPPER[c], **common)
    p.building("S", "chapel", blocks=CHURCH, doors=[(6, 7, "S")], facade="lancet",
               facade_end="lancet", facade_at={(6, 7, 6): "oculus"}, **common)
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
