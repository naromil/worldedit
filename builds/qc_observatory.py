"""qc_observatory.py — an observatory on a stepped brick base, from qckit templates (Shorts
batch 5 candidate: round-4 vote option A next to qc_botanic_garden, ghost 5 x 5 cells x 6
storeys).

The layout is the design: a cross of brick wings steps up to a six-storey tower in the
middle, and the tower carries a green copper dome with an open-looking observing slit.  The
outer ring of cells is two storeys (offices, the library of star charts), the inner ring
three (the instrument rooms, flat roofs as observing terraces), and the tower six.  Four
corner gardens fill the gaps of the cross.

    #######
    #gOOOg#      O  one building, storeys by ring: outer 2, inner 3, the tower 6
    #OOOOO#         (flat roofs: terraces), a copper dome on the tower (`dome()`)
    #OOTOO#      g  corner gardens
    #OOOOO#      #  the street
    #gOOOg#
    #######      (T marks the tower cell here only; on the map it is O)

The dome is laid after the template, on the tower's flat roof: a one-block drum ring, then a
hemisphere of radius 4.5 filling the cell between its corner posts, its slit (tinted glass) running from the drum
over the crown towards the south, and a lightning rod on top.

Every block was chosen for this site (qckit has no defaults):

  walls    red bricks; smooth-sandstone frames, quoins, dressings and cornices (a Greenwich
           look: red brick with pale stone), cut-sandstone capitals
  dome     waxed oxidized cut copper (green), a tinted-glass slit, a lightning rod
  roofs    flat, smooth-sandstone parapet walls (sandstone wall)
  lights   sea lanterns set in the wall, lanterns hung inside
  gardens  grass with a smooth-sandstone edge, flowers and small trees from the decor
  street   stone bricks with a smooth-sandstone edge, mossy-stone-brick medallions

    python3 builds/qc_observatory.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_observatory.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_observatory"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"O": "Observatory", "g": "Garden", "#": "Street"}
BUILD_ORDER = ["O"]

LAYOUT = """
    #######
    #gOOOg#
    #OOOOO#
    #OOOOO#
    #OOOOO#
    #gOOOg#
    #######
"""
TOWER = (3, 3)
TOWER_STOREYS = 6


def _storeys():
    out = {}
    for cx in range(1, 6):
        for cz in range(1, 6):
            if (cx in (1, 5)) and (cz in (1, 5)):
                continue                                # a corner garden
            ring = max(abs(cx - 3), abs(cz - 3))
            out[(cx, cz)] = {0: TOWER_STOREYS, 1: 3, 2: 2}[ring]
    return out


STOREYS = _storeys()
# the inner cells have rooms on all four sides: give the flights up to the inner ring
# (storey 1) and into the tower (storey 2) a wall to climb along
CLIMB = {(2, 3, 1, "W"): "wall", (TOWER[0], TOWER[1], 2, "N"): "wall"}
# the tower's faces: tall arched windows, round ones in the top storey under the dome
FACES = {(TOWER[0], TOWER[1], s, side): ("oculus" if s == TOWER_STOREYS - 1 else "lancet")
         for s in range(3, TOWER_STOREYS) for side in "NESW"}

DOME = "minecraft:waxed_oxidized_cut_copper"
SLIT = "minecraft:tinted_glass"
ROD = "minecraft:lightning_rod[facing=up,powered=false,waterlogged=false]"   # full state
DRUM = "minecraft:smooth_sandstone"

STREET = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:mossy_stone_bricks", centre="minecraft:sea_lantern")

GARDEN = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

BLOCKS = dict(
    frame="minecraft:smooth_sandstone", beam="minecraft:smooth_sandstone",
    quoin="minecraft:smooth_sandstone",
    floor="minecraft:spruce_planks", deck="minecraft:stone_bricks", wall="minecraft:bricks",
    glass="minecraft:glass_pane",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:smooth_sandstone_stairs", roof_slab="minecraft:smooth_sandstone_slab",
    roof_full="minecraft:smooth_sandstone", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:cut_sandstone", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door", parapet="minecraft:sandstone_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:smooth_sandstone", trim="minecraft:smooth_sandstone_stairs",
    rail="minecraft:sandstone_wall", balcony="minecraft:smooth_sandstone_slab",
    shutter=None)

DECOR = dict(
    pot=["minecraft:potted_blue_orchid", "minecraft:potted_fern", "minecraft:potted_allium"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:cornflower", "minecraft:allium", "minecraft:oxeye_daisy",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:bookshelf", "minecraft:spruce_planks"],
    logs="minecraft:spruce_log",
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves",
    basin="minecraft:stone_brick_wall")

_SOFT = soften(cap="minecraft:smooth_sandstone_stairs", base="minecraft:cut_sandstone")


def dome(b):
    """Clear the tower's flat roof inside its corner posts and set the dome on it: a
    hemisphere of radius 4.5 springing from a sandstone drum ring at the top plane + 1, so it
    fills the cell edge to edge; a slit to the south; a rod on top."""
    _SOFT(b)
    x0, z0 = TOWER[0] * 8, TOWER[1] * 8
    yt = TOWER_STOREYS * 8                              # the tower's top plane
    xc, zc = x0 + 4, z0 + 4
    for q in [q for q in b.b if q[1] > yt and math.hypot(q[0] - xc, q[2] - zc) < 4.6]:
        del b.b[q]
    yc = yt + 1                                         # the dome's springing
    for dx in range(-4, 5):
        for dz in range(-4, 5):
            d = math.hypot(dx, dz)
            if 3.5 <= d < 4.6:
                b.b[(xc + dx, yc, zc + dz)] = DRUM
            for dy in range(1, 6):
                r = math.sqrt(dx * dx + dy * dy + dz * dz)
                if 3.5 <= r < 4.6:
                    slit = dx == 0 and dz >= 0
                    b.b[(xc + dx, yc + dy, zc + dz)] = SLIT if slit else DOME
    top = max(y for (x, y, z) in b.b if x == xc and z == zc)
    b.b[(xc, top + 1, zc)] = ROD


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("g", blocks=GARDEN)
    p.building("O", "library", blocks=BLOCKS, storeys=STOREYS, piers="thick", roof="flat",
               doors=[(3, 1, "N"), (3, 5, "S"), (1, 3, "W"), (5, 3, "E")], door_width=3,
               facade_ground="pilastered", facade="arched", facade_top="arched",
               facade_at=FACES, portal=True, party=CLIMB, finish=dome)
    p.decor(DECOR, density=0.6, yards="g", variety="order")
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
