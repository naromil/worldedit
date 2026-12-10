"""qc_mudbrick_arena.py — an amphitheatre in mud brick and granite, from qckit templates
(Shorts batch 3).

The layout is the design: an oval drawn in square cells. Two rings, stepped — a four-storey
arcade outside, a two-storey ring inside it — enclose a sand arena with a victory column in the
middle. Four gates on the axes run through both rings, each under a gatehouse span, so from
the air the rings read as a single stepped bowl cut by a cross.

    ###############
    ###OOOO#OOOO###    O  the outer ring: 4 storeys of arcades, flat crenellated roof,
    ##OOiii#iiiOO##       spans over the four gates (storeys 1-3)
    #OOii-----iiOO#    i  the inner ring: 2 storeys (the lower tier), spans over the gates
    #Oii-------iiO#    -  the arena: sandstone inside a packed-mud edge
    #Oi---------iO#    V  the victory column, 5 storeys, diapered
    ###----V----###    #  the road outside and the four gate passages
    #Oi---------iO#
    #Oii-------iiO#
    #OOii-----iiOO#
    ##OOiii#iiiOO##
    ###OOOO#OOOO###
    ###############

Every block was chosen for this quarter (qckit has no defaults):

  rings     mud bricks (a warm travertine) dressed in pale smooth sandstone (frames,
            columns, jambs), thick columns outside, dense piers on the inner tier,
            mud-brick cornices and a mud-brick-wall parapet, packed-mud decks, glowstone lamps
  column    mud bricks in a polished-granite diaper, a lantern finial
  arena     sandstone (sand that does not fall) inside a packed-mud edge, a chiseled
            sandstone medallion
  road      packed mud and mud bricks, polished-granite kerb lane, glowstone joints

Facades (qckit facade pieces):
  outer     arcades on three storeys, round-headed (arched) windows on the top one
  inner     arcades below, pilastered windows above
  column    diaper, an oculus at the top

    python3 builds/qc_mudbrick_arena.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_mudbrick_arena.py   # render-only twin -> vision/out/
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

NAME = "qc_mudbrick_arena"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"O": "Outer ring", "i": "Inner ring", "V": "Victory column", "-": "Arena",
         "#": "Road"}

LAYOUT = """
    ###############
    ###OOOO#OOOO###
    ##OOiii#iiiOO##
    #OOii-----iiOO#
    #Oii-------iiO#
    #Oi---------iO#
    ###----V----###
    #Oi---------iO#
    #Oii-------iiO#
    #OOii-----iiOO#
    ##OOiii#iiiOO##
    ###OOOO#OOOO###
    ###############
"""

STOREYS = {"O": 4, "i": 2, "V": 5}
OUTER_GATES = {(7, 1): (1, 4), (7, 11): (1, 4), (1, 6): (1, 4), (13, 6): (1, 4)}
INNER_GATES = {(7, 2): (1, 2), (7, 10): (1, 2), (2, 6): (1, 2), (12, 6): (1, 2)}

ROAD = dict(
    floor={1: "minecraft:polished_granite", 2: "minecraft:packed_mud",
           3: "minecraft:packed_mud", 4: "minecraft:mud_bricks"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:mud_bricks", centre="minecraft:glowstone")

ARENA = dict(
    floor={1: "minecraft:packed_mud", 2: "minecraft:sandstone",
           3: "minecraft:sandstone", 4: "minecraft:sandstone"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_sandstone", centre="minecraft:chiseled_sandstone")

MUD = dict(
    frame="minecraft:smooth_sandstone", beam="minecraft:smooth_sandstone",
    quoin="minecraft:smooth_sandstone",
    floor="minecraft:smooth_sandstone", deck="minecraft:packed_mud",
    wall="minecraft:mud_bricks", glass="create:framed_glass",
    row="minecraft:mud_brick_stairs", coping="minecraft:mud_brick_stairs",
    roof="minecraft:mud_brick_stairs", roof_slab="minecraft:mud_brick_slab",
    roof_full="minecraft:mud_bricks", sill="minecraft:mud_brick_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:acacia_door",
    parapet="minecraft:mud_brick_wall", flight="minecraft:mud_brick_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:smooth_sandstone", trim="minecraft:smooth_sandstone_stairs")

# the column is a diaper of granite on the mud brick
COLUMN = dict(MUD, accent="minecraft:polished_granite", trim="minecraft:polished_granite_stairs")

COLUMNS = soften(cap="minecraft:smooth_sandstone_stairs", base="minecraft:polished_granite")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("-", blocks=ARENA)
    common = dict(piers="thick", portal=True, finish=COLUMNS)
    p.building("O", "house", blocks=MUD, storeys=STOREYS["O"], span=OUTER_GATES, roof="flat",
               facade_ground="arcade", facade="arcade", facade_top="arched",
               doors=[(6, 1, "N"), (8, 11, "S"), (1, 5, "W"), (13, 7, "E")], **common)
    # the inner tier takes the lighter dense pier, so the arena stays open
    p.building("i", "house", blocks=MUD, storeys=STOREYS["i"], span=INNER_GATES, roof="flat",
               facade_ground="arcade", facade="pilastered",
               doors=[(6, 2, "S"), (8, 10, "N"), (2, 5, "E"), (12, 7, "W")],
               **dict(common, piers="dense", finish=None))
    p.building("V", "tower", blocks=COLUMN, storeys=STOREYS["V"], facade="diaper",
               facade_top="oculus", **common)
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
