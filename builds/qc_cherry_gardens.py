"""qc_cherry_gardens.py — a temple garden in cherry wood, built from qckit templates (Shorts batch 2).

The layout is the design: a cloister ring encloses a garden, and in the middle of the garden
stands a pagoda; a blossom walk leads in under the cloister's gatehouse.

    #############
    #CCCCCCC#HHH#     C  the cloister: a 7x7 ring of 23 units, one storey, a pavilion on
    #C~~~~~C#HHH#        each corner, entered on the east through a gatehouse (=) that
    #C~PPP~C#HHH#        spans the gate between two pavilions
    #C~PPP~=~~~~#     ~  the garden ring and the blossom walk, hedged in cherry leaves
    #C~PPP~C#TTT#     P  the pagoda: a 3x3 two-storey hall under a hip, its central tower
    #C~~~~~C#TTT#        rising five more storeys, each with its own eave
    #CCCCCCC#TTT#     H  tea houses     T  the academy, a roof garden
    #############

Every block was chosen for this quarter (qckit has no defaults):

  cloister / tea  white terracotta on stripped cherry, cherry cornices, polished-blackstone-
  houses          brick hips, pearlescent froglight lamps
  pagoda          the same, polished-blackstone quoins, a lantern finial on the crown, and
                  a blackstone-brick eave (three stepped rings, wrapping the corner
                  columns) at every storey of the tower — `pagoda_eaves()`
  academy         calcite and cherry, tall windows, a moss-and-azalea roof garden
  garden / walk   moss edge under a cherry-leaf hedge, polished andesite, a calcite path,
                  pearlescent froglight joints
  outer paths     mossy stone-brick edge course, stone bricks, a polished-andesite axis

Facades (qckit facade pieces):
  cloister        shoji-like timbering, dark cherry bark on white terracotta; a round moon
                  window (oculus) in every corner pavilion
  pagoda          shuttered hall, timbered storeys, a moon window under the top eave
  tea houses      shuttered ground floor, balconies on cherry rails between timbered bays
  academy         twin lights either side of a moon window, in stripped cherry on calcite

Every building wears QCSimple's thick column (piers="thick"), its ends softened per building
(`soften` from qc_brickworks: a plinth course and a stepped cap).

    python3 builds/qc_cherry_gardens.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_cherry_gardens.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qckit.blocks import OPP, SIDES, stair                      # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_cherry_gardens"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"C": "Cloister", "P": "Pagoda", "H": "Tea houses", "T": "Academy",
         "#": "Outer path", "~": "Temple garden"}

LAYOUT = """
    #############
    #CCCCCCC#HHH#
    #C~~~~~C#HHH#
    #C~PPP~C#HHH#
    #C~PPP~~~~~~#
    #C~PPP~C#TTT#
    #C~~~~~C#TTT#
    #CCCCCCC#TTT#
    #############
"""

HEIGHTS = """
    .............
    .2111112.222.
    .1.....1.232.
    .1.222.2.222.
    .1.272.......
    .1.222.2.222.
    .1.....1.222.
    .2111112.222.
    .............
"""

GATEHOUSE = {(7, 4): (1, 2)}          # over the cloister's east gate, storey 1
PAGODA_TOWER = (4, 4)
# the centre units are rooms on every side: a party wall on storey 1 gives each a flight up
FLIGHT_WALL = {"P": {(4, 4, 1, "N"): "wall"}, "H": {(10, 2, 1, "N"): "wall"}}

PATHS = dict(
    floor={1: "minecraft:mossy_stone_bricks", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:pearlescent_froglight"}, over=None, post=None,
    medallion="minecraft:polished_andesite", centre="minecraft:pearlescent_froglight")

GARDEN = dict(
    floor={1: "minecraft:moss_block", 2: "minecraft:polished_andesite",
           3: "minecraft:calcite", 4: "minecraft:calcite"},
    joint={1: "minecraft:pearlescent_froglight"}, over={1: "minecraft:cherry_leaves"},
    post=None, medallion="minecraft:polished_andesite",
    centre="minecraft:pearlescent_froglight")

TEA_HOUSE = dict(
    frame="minecraft:stripped_cherry_log", beam="minecraft:cherry_log",
    floor="minecraft:cherry_planks", wall="minecraft:white_terracotta",
    glass="create:framed_glass",
    row="minecraft:cherry_stairs", coping="minecraft:cherry_stairs",
    roof="minecraft:polished_blackstone_brick_stairs",
    roof_slab="minecraft:polished_blackstone_brick_slab",
    roof_full="minecraft:polished_blackstone_bricks", sill="minecraft:cherry_slab",
    capital="minecraft:cherry_planks", light="minecraft:pearlescent_froglight",
    hang="minecraft:lantern", door="minecraft:cherry_door",
    parapet="minecraft:polished_blackstone_brick_wall", flight="minecraft:cherry_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:flowering_azalea",
    # facade pieces: a shoji grid of dark cherry bark on the white terracotta, cherry
    # shutters and balcony rails, cherry hoods
    accent="minecraft:cherry_log", trim="minecraft:cherry_stairs",
    shutter="minecraft:cherry_trapdoor", rail="minecraft:cherry_fence")

PAGODA = dict(TEA_HOUSE, quoin="minecraft:polished_blackstone", finial="minecraft:lantern")

ACADEMY = dict(TEA_HOUSE, wall="minecraft:calcite", parapet="minecraft:diorite_wall",
               row="minecraft:polished_diorite_stairs", coping="minecraft:polished_diorite_stairs",
               quoin="minecraft:stripped_cherry_log", accent="minecraft:stripped_cherry_log")


def pagoda_eaves(cell, eave, corner, then=None):
    """-> a finish hook: an eave at every intermediate storey plane Y of the tower on `cell` —
    three square rings round the tower, each one lower and further out (1 out at Y + 1,
    2 out at Y, 3 out at Y - 1): `eave` stairs with their backs to the tower along the sides,
    a `corner` block on each ring's corners.  The rings wrap round the corner columns and
    never replace a block already there, so the columns run up through the eaves."""
    def finish(b):
        if then:
            then(b)
        cx, cz = cell
        storeys = sorted(s for (x, s, z) in b.units if (x, z) == cell)
        base = min(s for s in storeys
                   if all((cx + dx, s, cz + dz) not in b.units
                          for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))))
        x0, z0 = cx * 8, cz * 8
        for s in storeys:
            if s <= base:
                continue                      # the plane at the tower's foot is the hall roof
            Y = s * 8
            for k in (1, 2, 3):
                y = Y + 2 - k
                for x in range(x0 - k, x0 + 9 + k):
                    for z in range(z0 - k, z0 + 9 + k):
                        if max(x0 - x, x - x0 - 8, z0 - z, z - z0 - 8) != k:
                            continue          # only the ring k out
                        if (x, y, z) in b.b:
                            continue
                        sides = [sd for sd, hit in (("W", x < x0), ("E", x > x0 + 8),
                                                    ("N", z < z0), ("S", z > z0 + 8)) if hit]
                        b.put((x, y, z), stair(eave, OPP[sides[0]]) if len(sides) == 1
                              else corner)
    return finish


COLUMNS = {
    "C": soften(cap="minecraft:cherry_stairs", base="minecraft:polished_blackstone_bricks"),
    "H": soften(cap="minecraft:cherry_stairs", base="minecraft:polished_blackstone_bricks"),
    "T": soften(cap="minecraft:cherry_stairs", base="minecraft:polished_andesite"),
    "P": pagoda_eaves(PAGODA_TOWER, "minecraft:polished_blackstone_brick_stairs",
                      "minecraft:polished_blackstone_bricks", then=soften(cap="minecraft:polished_blackstone_brick_stairs",
                                  base="minecraft:polished_blackstone_bricks")),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=PATHS)
    p.road("~", blocks=GARDEN)
    common = dict(storeys=HEIGHTS, piers="thick")
    # cloister: shoji-timbered walks, a round moon window in each corner pavilion
    p.building("C", "house", blocks=TEA_HOUSE, facade="timber", facade_end="oculus",
               span=GATEHOUSE, door_sides=("W", "N", "S", "E"), portal=True,
               finish=COLUMNS["C"], **common)
    # pagoda: shuttered hall, timbered storeys, a moon window under the top eave
    p.building("P", "tower", blocks=PAGODA, doors=[(4, 5, "S")], party=FLIGHT_WALL["P"],
               facade_ground="framed", facade="timber", facade_top="oculus", portal=True,
               finish=COLUMNS["P"], **common)
    # tea houses: shuttered ground floor, balconies between timbered bays
    p.building("H", "house", blocks=TEA_HOUSE, party=FLIGHT_WALL["H"],
               facade_ground="framed", facade=["timber", "balcony"], facade_top="timber",
               portal=True, finish=COLUMNS["H"], **common)
    # academy: framed ground floor, paired lights either side of a moon window above
    p.building("T", "academy", blocks=ACADEMY, facade_ground="framed",
               facade=["twin", "oculus"], facade_top=["twin", "oculus"], portal=True,
               finish=COLUMNS["T"], **common)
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
