"""qc_brickworks.py — a sample QC quarter built only from qckit templates, blocks chosen for it.

A brickmakers' quarter: a terrace of brick houses and a shop row on the high street, a
mud-brick market hall under a copper roof, a clock tower, a granite-and-birch academy, and an
andesite workshop with a Create-style clerestory, with a moss-edged garden walk through the
middle.  Every block below was chosen for this quarter (qckit has no defaults):

  houses / shops  bricks on spruce — the warm everyday fabric; shroomlight lamps, spruce doors
  market hall     mud bricks on dark oak, a cut-copper roof that will weather in game
  tower           the house blocks, granite quoins so it reads as the landmark
  academy         polished granite + birch — paler and more formal than the houses, with a
                  lantern finial on its column heads (the others go without)

Every thick column ends as on the White Palace's top: the head rises through the cornice and
steps back (2 out flush with the roof cornice, 1 out one higher, the axis two higher), and the
hip roofs flow round it.
  workshop        polished andesite on stripped birch, framed glass clerestory, froglight lamps
  high street     granite edge course, packed-mud lanes, mud-brick axis, shroomlight joints
  garden walk     moss edge under an azalea hedge, mud-brick paving, ochre froglight joints

Every building wears QCSimple's thick column (piers="thick"): 2 blocks out from each exposed
face at every vertical edge, plus the diagonal at convex corners.  The roads give way under it
(paving and joint lamps there are left out), so a street row is narrower at each column joint.
Each building softens its columns' ends itself (COLUMNS: a plinth course, a stepped-back cap).

    python3 builds/qc_brickworks.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_brickworks.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))

from qckit import Plan                                          # noqa: E402
from qckit.blocks import OPP, oriented, stair                   # noqa: E402

sys.path.insert(0, os.path.dirname(HERE))
import schemgen                                                 # noqa: E402

NAME = "qc_brickworks"

LAYOUT = """
    ############
    #HHH#SS#MMM#
    #HHH#SS#MMM#
    #~~~~~~~~~~#
    #TT#AAA#WWW#
    #TT#AAA#WWW#
    ############
"""

HEIGHTS = """
    ............
    .332.22.222.
    .332.22.222.
    ............
    .54.333.111.
    .44.322.111.
    ............
"""

HIGH_STREET = dict(
    floor={1: "minecraft:polished_granite", 2: "minecraft:packed_mud",
           3: "minecraft:packed_mud", 4: "minecraft:mud_bricks"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:polished_granite", centre="minecraft:shroomlight")

GARDEN_WALK = dict(
    floor={1: "minecraft:moss_block", 2: "minecraft:mud_bricks",
           3: "minecraft:mud_bricks", 4: "minecraft:packed_mud"},
    joint={1: "minecraft:ochre_froglight"}, over={1: "minecraft:flowering_azalea_leaves"},
    post=None, medallion="minecraft:mud_bricks", centre="minecraft:ochre_froglight")

HOUSE = dict(
    frame="minecraft:stripped_spruce_log", beam="minecraft:spruce_log",
    floor="minecraft:spruce_planks", wall="minecraft:bricks", glass="create:framed_glass",
    row="minecraft:brick_stairs", coping="minecraft:brick_stairs",
    roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
    roof_full="minecraft:dark_oak_planks", sill="minecraft:spruce_slab",
    capital="minecraft:spruce_planks", light="minecraft:shroomlight",
    hang="minecraft:lantern", door="minecraft:spruce_door", parapet="minecraft:brick_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea")

MARKET = dict(
    HOUSE, frame="minecraft:stripped_dark_oak_log", beam="minecraft:dark_oak_log",
    floor="minecraft:dark_oak_planks", wall="minecraft:mud_bricks",
    row="minecraft:mud_brick_stairs", coping="minecraft:mud_brick_stairs",
    roof="minecraft:cut_copper_stairs", roof_slab="minecraft:cut_copper_slab",
    roof_full="minecraft:cut_copper", sill="minecraft:dark_oak_slab",
    capital="minecraft:dark_oak_planks", parapet="minecraft:mud_brick_wall",
    flight="minecraft:dark_oak_stairs")

TOWER = dict(HOUSE, quoin="minecraft:polished_granite")

ACADEMY = dict(
    HOUSE, frame="minecraft:stripped_birch_log", beam="minecraft:birch_log",
    floor="minecraft:birch_planks", wall="minecraft:polished_granite",
    row="minecraft:granite_stairs", coping="minecraft:granite_stairs",
    quoin="minecraft:bricks", sill="minecraft:birch_slab", capital="minecraft:birch_planks",
    door="minecraft:birch_door", parapet="minecraft:granite_wall",
    flight="minecraft:birch_stairs", finial="minecraft:lantern")   # crown = the brick quoin

WORKSHOP = dict(
    HOUSE, frame="minecraft:stripped_birch_log", beam="minecraft:stripped_birch_log",
    floor="minecraft:smooth_stone", wall="minecraft:polished_andesite",
    row=None, coping="minecraft:andesite_stairs",
    roof="minecraft:cut_copper_stairs", roof_slab="minecraft:cut_copper_slab",
    roof_full="minecraft:cut_copper", sill=None, capital="minecraft:polished_andesite",
    light="minecraft:pearlescent_froglight", hang="minecraft:lantern", door=None,
    parapet="minecraft:andesite_wall", flight="minecraft:andesite_stairs")


# --- thick columns, finished piece by piece -------------------------------------------------
#
# The template places QCSimple's column as a plain mass that starts and stops square.  Each
# building here softens its own ends:
#   base  a plinth course where a column starts: two blocks at street level (floor + walk),
#         one where it stands on a terrace or a lower roof
#   cap   where a column ends, the outer layer (2 out, and the corner diagonal) steps back:
#         its top block goes and the one under it becomes a stair sloping outward, so the
#         column weathers back to the 1-deep layer that runs on up under the eave
_SIDE = {(-1, 0): "W", (1, 0): "E", (0, -1): "N", (0, 1): "S"}


def _cap_stair(sid, kind, out):
    ox, oz = out
    if kind == "arm":
        return stair(sid, OPP[_SIDE[out]])             # back to the wall, sloping outward
    sx, sz = _SIDE[(ox, 0)], _SIDE[(0, oz)]
    fac = OPP[sx]
    left = {"N": "W", "W": "S", "S": "E", "E": "N"}[fac]
    return stair(sid, fac, "bottom", "outer_left" if OPP[sz] == left else "outer_right")


def soften(cap=None, base=None):
    """-> a Plan.building(finish=...) hook shaping where each thick column starts and ends."""
    def finish(b):
        for (x, z, y0, y1, kind, out, depth) in b.thick_runs:
            if base:
                for y in range(y0, y0 + (2 if y0 == 0 else 1)):
                    b.put((x, y, z), oriented(base, "y"))
            if cap and (kind == "diag" or depth == 2) and y1 - y0 >= 4 \
                    and (x, z, y1) not in b.crowned:          # a crowned top goes on up
                top = (x, y1, z)
                if b.pier.get(top) is None:
                    b.b.pop(top, None)
                else:
                    b.b[top] = b.pier[top]
                b.put((x, y1 - 1, z), _cap_stair(cap, kind, out))
    return finish


COLUMNS = {
    "H": soften(cap="minecraft:spruce_stairs", base="minecraft:bricks"),
    "S": soften(cap="minecraft:spruce_stairs", base="minecraft:bricks"),
    "M": soften(cap="minecraft:dark_oak_stairs", base="minecraft:mud_bricks"),
    "T": soften(cap="minecraft:granite_stairs"),
    "A": soften(cap="minecraft:brick_stairs", base="minecraft:polished_granite"),
    "W": soften(cap="minecraft:birch_stairs", base="minecraft:polished_andesite"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=HIGH_STREET)
    p.road("~", blocks=GARDEN_WALK)
    p.building("H", "house", blocks=HOUSE, storeys=HEIGHTS, piers="thick",
               finish=COLUMNS["H"])
    p.building("S", "shop", blocks=HOUSE, storeys=HEIGHTS, piers="thick",
               finish=COLUMNS["S"])
    p.building("M", "hall", blocks=MARKET, storeys=HEIGHTS, piers="thick",
               finish=COLUMNS["M"])
    p.building("T", "tower", blocks=TOWER, storeys=HEIGHTS, piers="thick",
               finish=COLUMNS["T"])
    p.building("A", "academy", blocks=ACADEMY, storeys=HEIGHTS, piers="thick",
               finish=COLUMNS["A"])
    p.building("W", "warehouse", row=False, blocks=WORKSHOP, storeys=HEIGHTS, piers="thick",
               finish=COLUMNS["W"])
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    return plan().schem_build(render=os.environ.get("QC_RENDER") == "1")


ORIGIN = (4, 63, 4)                           # the paste anchor, world coordinates (check_build.py)


def save_schematic(b: schemgen.Build | None = None,
                   directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    p = plan()
    assert p.world(p.anchor()) == ORIGIN, p.world(p.anchor())
    return schemgen.save(b or p.schem_build(), name, directory=directory, origin_at=ORIGIN,
                         mc_version=mc_version)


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
