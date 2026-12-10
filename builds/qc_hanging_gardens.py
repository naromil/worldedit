"""qc_hanging_gardens.py — a stepped ziggurat with a garden on every terrace, from qckit
templates (Shorts batch 4).

The layout is the design: one building, a square of 9 x 9 cells, every ring of cells a storey
taller than the ring outside it, so the roof of each tier is a terrace garden in front of the
tier above, and a shrine of one cell stands on the summit. A processional way leads from the
south face through a palm garden to a blue gate with gold lattice, spanning the way.

    #############
    #~~~~~~~~~~~#      Z  the ziggurat: rings of 1, 2, 3, 4, 5 storeys, the shrine 6
    #~ZZZZZZZZZ~#      ~  the palm garden round it
    #~ZZZZZZZZZ~#      #  the street round the garden and the processional way
    #~ZZZZZZZZZ~#      G  the gate: two towers each side, a span over the way
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~~~~~#~~~~~#
    #~~~~~#~~~~~#
    ####GG#GG####
    #############

Every block was chosen for this quarter (qckit has no defaults):

  ziggurat    white-terracotta walls (a lime plaster) on cut-sandstone frames, lapis
              dressings and smooth-sandstone cornices, cyan glass, shroomlight lamps; every
              terrace a grass garden behind a parapet of flowering azalea (the gardens
              "hang" over each tier's edge), a flowering azalea in its middle bed
  gate        blue terracotta with a gold-block lattice (the glazed brick of a Babylonian
              gate), cut-sandstone frames, sandstone crenellations
  garden      grass with a smooth-sandstone edge course, palms (jungle) from the decor
  street      smooth sandstone with a cut-sandstone edge course, lapis medallions

Facades (qckit facade pieces):
  ziggurat    a ground arcade looking out over the palms, arched and pilastered bays
              alternating up the tiers, lancets at the corners of each run
  gate        the gold lattice (diaper) on every face, a round-headed portal under the span

    python3 builds/qc_hanging_gardens.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_hanging_gardens.py   # render-only twin -> vision/out/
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

NAME = "qc_hanging_gardens"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"Z": "Ziggurat", "G": "Gate", "#": "Processional way", "~": "Palm garden"}
BUILD_ORDER = ["G", "Z"]

LAYOUT = """
    #############
    #~~~~~~~~~~~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~ZZZZZZZZZ~#
    #~~~~~#~~~~~#
    #~~~~~#~~~~~#
    ####GG#GG####
    #############
"""
Z0, Z1 = 2, 10                       # the ziggurat's cells, both axes
GATE_SPAN = {(6, 13): (1, 3)}        # storeys 1-2 over the processional way


def tiers() -> dict:
    """{cell: storeys}: one more storey per ring inwards, the shrine one more on the summit."""
    n = {}
    for cx in range(Z0, Z1 + 1):
        for cz in range(Z0, Z1 + 1):
            n[(cx, cz)] = 1 + min(cx - Z0, Z1 - cx, cz - Z0, Z1 - cz)
    n[(6, 6)] += 1
    return n


# every unit of a tier has rooms on all four sides, so nothing to climb: one wall per storey
# on the west axis, where the flight runs up to the window of the tier above
CLIMB = {(Z0 + s + 1, 6, s, "W"): "wall" for s in range(5)}

GATE_HEIGHTS = {(4, 13): 3, (5, 13): 4, (7, 13): 4, (8, 13): 3}

STREET = dict(
    floor={1: "minecraft:cut_sandstone", 2: "minecraft:smooth_sandstone",
           3: "minecraft:smooth_sandstone", 4: "minecraft:smooth_sandstone"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:lapis_block", centre="minecraft:shroomlight")

GARDEN = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:shroomlight")

HEDGE = "minecraft:flowering_azalea_leaves[persistent=true]"
ZIGGURAT = dict(
    frame="minecraft:cut_sandstone", beam="minecraft:cut_sandstone",
    quoin="minecraft:cut_sandstone",
    floor="minecraft:smooth_sandstone", deck="minecraft:grass_block",
    wall="minecraft:white_terracotta", glass="minecraft:cyan_stained_glass",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:smooth_sandstone_stairs", roof_slab="minecraft:smooth_sandstone_slab",
    roof_full="minecraft:smooth_sandstone", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:shroomlight",
    hang="minecraft:lantern", door=None, parapet=HEDGE,
    flight="minecraft:smooth_sandstone_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:flowering_azalea",
    accent="minecraft:lapis_block", trim="minecraft:smooth_sandstone_stairs")

GATE = dict(
    ZIGGURAT, wall="minecraft:blue_terracotta", deck="minecraft:smooth_sandstone",
    accent="minecraft:gold_block", parapet="minecraft:sandstone_wall",
    finial="minecraft:lantern")

COLUMNS = {
    "G": soften(cap="minecraft:smooth_sandstone_stairs", base="minecraft:cut_sandstone"),
}

DECOR = dict(
    pot=["minecraft:potted_cactus", "minecraft:potted_flowering_azalea_bush",
         "minecraft:potted_orange_tulip", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:dandelion", "minecraft:orange_tulip", "minecraft:allium",
            "minecraft:cornflower", "minecraft:grass", "minecraft:fern"],
    seat="minecraft:smooth_sandstone_stairs",
    goods=["minecraft:barrel", "minecraft:melon", "minecraft:hay_block"],
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves",
          "minecraft:jungle_leaves"],
    post="minecraft:jungle_fence", lamp="minecraft:lantern",
    awning=["minecraft:blue_wool", "minecraft:white_wool", "minecraft:yellow_wool"],
    trunk="minecraft:jungle_log", crown="minecraft:jungle_leaves",
    basin="minecraft:sandstone_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=GARDEN)
    p.building("Z", "villa", blocks=ZIGGURAT, storeys=tiers(), piers="2x2", roof="garden",
               doors=[(6, Z1, "S"), (6, Z0, "N"), (Z0, 6, "W"), (Z1, 6, "E")], door_width=3,
               facade_ground="arcade", facade=["arched", "pilastered"],
               facade_top=["arched", "pilastered"], facade_at={(6, 6, 5): "oculus"},
               facade_end="lancet", portal=True, party=CLIMB)
    p.building("G", "hall", blocks=GATE, storeys=GATE_HEIGHTS, span=GATE_SPAN,
               piers="thick", roof="flat", doors=[(5, 13, "E"), (7, 13, "W")], facade="diaper", facade_ground="diaper",
               portal=True, finish=COLUMNS["G"])
    p.decor(DECOR, density=0.6, yards="~", variety="order")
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
