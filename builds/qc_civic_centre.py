"""qc_civic_centre.py — a monumental civic quarter in quartz and glass, from qckit templates
(Shorts batch 2).

The layout is the design: one axis, symmetric about it — a civic square closed on three
sides by the town hall and on the fourth by a bridge in the sky.

    #############
    #HHHHHHHHHHH#     town hall: a U of quartz, its clock tower on the axis
    #HH#######HH#
    #HH#######HH#     the square: 7 cells wide, 4 deep, open to the sky, with an
    #HH###M###HH#     obelisk (M) on the axis
    #AA=======CC#     twin glass towers at the square's outer corners, and the sky bridge
    #AA#######CC#     (=): two storeys of glass, 7 cells (57 blocks) long, on storeys 6-7,
    #############     the gateway every street into the square passes under

  town hall       smooth quartz, tall windows, quartz-pillar frame, a roof garden on the
                  wings and the clock tower rising on the axis from the middle of the back range
  obelisk         a one-cell quartz-brick tower, four storeys, blackstone quoins and a
                  sea-lantern finial: the focus of the square, on the town hall's axis
  twin towers     nine storeys of framed-glass curtain on polished-blackstone quoins, flat
                  roofs with sea-lantern finials; the west tower owns the sky bridge, which
                  stands on its frames and lands on the east tower's face
  plaza/avenues   polished-andesite edge course, smooth-stone pavement, grey-concrete
                  carriageway, a white-concrete centre line, sea-lantern joints; in the plaza
                  the same lanes pave the square and the medallions mark its grid

Facades (qckit facade pieces):
  town hall       a quartz arcade round the square, pilastered / arched rhythm above in
                  quartz-brick dressings, and the clock face (an oculus, `facade_at`) at the
                  top of the tower on the axis
  twin towers     polished-blackstone mullions and transoms on the curtain glass
  obelisk         a polished-blackstone diaper over the quartz bricks, oculus at the top

Every building wears QCSimple's thick column (piers="thick"), its ends softened per building
(`soften` from qc_brickworks: a plinth course and a stepped cap).

    python3 builds/qc_civic_centre.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_civic_centre.py   # render-only twin -> vision/out/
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

NAME = "qc_civic_centre"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"H": "Town hall", "A": "West tower", "C": "East tower", "M": "Obelisk",
         "#": "Civic square"}

LAYOUT = """
    #############
    #HHHHHHHHHHH#
    #HH#######HH#
    #HH#######HH#
    #HH###M###HH#
    #AA#######CC#
    #AA#######CC#
    #############
"""

HEIGHTS = """
    .............
    .33333733333.
    .22.......22.
    .22.......22.
    .22...4...22.
    .99.......99.
    .99.......99.
    .............
"""

SKY_BRIDGE = {(cx, 5): (6, 8) for cx in range(3, 10)}   # across the square's open side

AVENUE = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:smooth_stone",
           3: "minecraft:gray_concrete", 4: "minecraft:white_concrete"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:light_gray_concrete", centre="minecraft:sea_lantern")

OFFICE = dict(
    frame="minecraft:quartz_pillar", beam="minecraft:quartz_pillar",
    quoin="minecraft:smooth_quartz",
    floor="minecraft:smooth_stone", wall="minecraft:smooth_quartz",
    glass="create:framed_glass",
    row="minecraft:smooth_quartz_stairs", coping="minecraft:quartz_stairs",
    roof="minecraft:quartz_stairs", roof_slab="minecraft:quartz_slab",
    roof_full="minecraft:quartz_block", sill="minecraft:smooth_quartz_slab",
    capital="minecraft:quartz_block", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:birch_door", parapet="minecraft:diorite_wall",
    deck="minecraft:smooth_quartz", flight="minecraft:quartz_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea")

# glass towers: dark mullions and transoms on the curtain wall
TOWER = dict(OFFICE, quoin="minecraft:polished_blackstone",
             parapet="minecraft:polished_blackstone_wall", finial="minecraft:sea_lantern",
             accent="minecraft:polished_blackstone", trim="minecraft:polished_blackstone_stairs")

# town hall: quartz-brick dressings on the smooth quartz
HALL = dict(OFFICE, finial="minecraft:lantern", accent="minecraft:quartz_bricks",
            trim="minecraft:quartz_stairs")

# obelisk: a blackstone diaper over the quartz bricks
OBELISK = dict(OFFICE, wall="minecraft:quartz_bricks", quoin="minecraft:polished_blackstone",
               glass="minecraft:quartz_bricks", finial="minecraft:sea_lantern",
               accent="minecraft:polished_blackstone", trim="minecraft:polished_blackstone_stairs")

COLUMNS = {
    "H": soften(cap="minecraft:quartz_stairs", base="minecraft:polished_andesite"),
    "A": soften(cap="minecraft:polished_blackstone_stairs"),
    "C": soften(cap="minecraft:polished_blackstone_stairs"),
    "M": soften(cap="minecraft:polished_blackstone_stairs", base="minecraft:polished_andesite"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=AVENUE)
    common = dict(storeys=HEIGHTS, piers="thick")
    # town hall: an arcade round the square, pilasters and round-headed windows above,
    # and the clock face (an oculus) at the top of the tower on the axis
    p.building("H", "academy", blocks=HALL, doors=[(6, 1, "S")], facade_ground="arcade",
               facade=["pilastered", "arched"], facade_top="arched",
               facade_at={(6, 1, 6): "oculus"}, portal=True, finish=COLUMNS["H"], **common)
    p.building("A", "office", blocks=TOWER, span=SKY_BRIDGE, facade="mullioned",
               portal=True, finish=COLUMNS["A"], **common)
    p.building("C", "office", blocks=TOWER, facade="mullioned", portal=True,
               finish=COLUMNS["C"], **common)
    p.building("M", "tower", blocks=OBELISK, facade="diaper", facade_top="oculus",
               portal=True, finish=COLUMNS["M"], **common)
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
