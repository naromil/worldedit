"""qc_opera_house.py — Quarterton's opera house, from qckit templates (Shorts batch 7: round-6
vote option A next to qc_town_hall, "an opera house"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): an opera quarter, not one hall.  The
signature move is the auditorium itself, the first Short with qckit's bigger rooms (T61, user
#92/#93): a 5 x 5-cell ring of boxes, four tiers high, round a pillar-free room (`hollow`:
the middle 3 x 3 has no unit at all), open straight up into its verdigris hip
(`hollow_top="roof"`): the pyramid over it is the room's ceiling, a chandelier hangs from it.
Behind it the fly tower is one room eight storeys high with its framework showing
(`floorless`), and the foyer's middle bays are a double-height hall with a gallery.

    ###############
    #WWW#FFFFF#WWW#     F  the fly tower: 5 x 2, eight storeys, floorless above the stage
    #WWW#FFFFF#WWW#     O  the auditorium: a ring of boxes (four tiers) round a hollow
    #WWW#OOOOO#WWW#        3 x 3, open to its copper pyramid
    #WWW#OOOOO#WWW#     G  the grand foyer: two storeys of arcades, a double-height hall
    #####OOOOO#####     W  two wings (rehearsal rooms, the restaurant), mansard roofs
    #ggg#OOOOO#ggg#     g  the opera gardens
    #ggg#OOOOO#ggg#     c  the piazza
    #ggg#GGGGG#ggg#     #  avenues
    #ggg#GGGGG#ggg#
    #ccccccccccccc#
    #ccccccccccccc#
    ###############

Every block was chosen for this quarter (qckit has no defaults):

  auditorium  smooth sandstone with polished-granite columns (the red marble of an opera
              house's colonnades) and cut-red-sandstone dressings, a weathered-copper hip,
              dark-oak floors and box rails, glowstone set in the walls, end-rod finials
  fly tower   the same stone, blind diaper walls (nothing to see in a stage house), oculi
              on top, a dark-prismarine hip
  foyer       the auditorium's stone, arcades below, pilastered windows above, a terrace
  wings       cut sandstone over smooth sandstone, a copper mansard
  avenues     smooth sandstone and polished granite, glowstone on the joints
  piazza      polished granite and smooth sandstone with chiseled-sandstone medallions
  gardens     grass and moss with a sandstone path, birch and azalea

    python3 builds/qc_opera_house.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_opera_house.py   # render-only twin -> vision/out/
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

NAME = "qc_opera_house"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"O": "Auditorium", "F": "Fly tower", "G": "Grand foyer", "W": "Opera wing",
         "g": "Opera garden", "c": "Piazza", "#": "Avenue"}
BUILD_ORDER = ["O", "F", "G", "W"]

LAYOUT = """
    ###############
    #WWW#FFFFF#WWW#
    #WWW#FFFFF#WWW#
    #WWW#OOOOO#WWW#
    #WWW#OOOOO#WWW#
    #####OOOOO#####
    #ggg#OOOOO#ggg#
    #ggg#OOOOO#ggg#
    #ggg#GGGGG#ggg#
    #ggg#GGGGG#ggg#
    #ccccccccccccc#
    #ccccccccccccc#
    ###############
"""
HEIGHTS = """
    ...............
    .333.88888.333.
    .333.88888.333.
    .333.44444.333.
    .333.44444.333.
    .....44444.....
    .....44444.....
    .....44444.....
    .....33333.....
    .....33333.....
    ...............
    ...............
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the auditorium: no unit in the middle 3 x 3 for its four tiers, so no post stands in the
# room; it opens straight up into the copper pyramid of its hip
HALL = {(cx, cz): (0, 4) for cx in (6, 7, 8) for cz in (4, 5, 6)}
# the fly tower: one room from the stage to the grid, eight storeys of framework
FLY = {(cx, cz): (1, 8) for cx in range(5, 10) for cz in (1, 2)}
# the foyer: its three middle bays are one hall two storeys high, a gallery round them
FOYER = {(cx, cz): (1, 2) for cx in (6, 7, 8) for cz in (8, 9)}
FACES = {}

AVENUE = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:polished_granite",
           3: "minecraft:smooth_sandstone", 4: "minecraft:cut_sandstone"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_sandstone", centre="minecraft:glowstone")
PIAZZA = dict(AVENUE, floor={1: "minecraft:smooth_sandstone", 2: "minecraft:polished_granite",
                             3: "minecraft:smooth_sandstone", 4: "minecraft:polished_granite"},
              medallion="minecraft:chiseled_sandstone", centre="minecraft:water")
GARDEN = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:cut_sandstone",
           3: "minecraft:moss_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:glowstone"}, over={2: "minecraft:azalea_leaves"}, post=None,
    medallion="minecraft:cut_sandstone", centre="minecraft:water")

STONE = dict(
    frame="minecraft:polished_granite", beam="minecraft:cut_sandstone",
    quoin="minecraft:polished_granite",
    floor="minecraft:dark_oak_planks", wall="minecraft:smooth_sandstone",
    glass="create:framed_glass",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:weathered_cut_copper_stairs",
    roof_slab="minecraft:weathered_cut_copper_slab",
    roof_full="minecraft:weathered_cut_copper", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:sandstone_wall", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:end_rod",
    accent="minecraft:cut_red_sandstone", trim="minecraft:smooth_sandstone_stairs",
    rail="minecraft:dark_oak_fence", balcony="minecraft:smooth_sandstone_slab",
    shutter=None, crown="minecraft:chiseled_sandstone")
FLYTOWER = dict(STONE, roof="minecraft:dark_prismarine_stairs",
                roof_slab="minecraft:dark_prismarine_slab", roof_full="minecraft:dark_prismarine",
                finial="minecraft:lantern")
FOYERS = dict(STONE, deck="minecraft:polished_granite")
WINGS = dict(STONE, wall="minecraft:smooth_sandstone", wall_upper="minecraft:cut_sandstone",
             frame="minecraft:cut_red_sandstone", quoin="minecraft:cut_red_sandstone",
             beam="minecraft:cut_red_sandstone", accent="minecraft:polished_granite",
             roof="minecraft:oxidized_cut_copper_stairs",
             roof_slab="minecraft:oxidized_cut_copper_slab",
             roof_full="minecraft:oxidized_cut_copper", floor="minecraft:spruce_planks")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_poppy", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:red_tulip", "minecraft:poppy", "minecraft:oxeye_daisy",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:dark_oak_stairs",
    goods=["minecraft:barrel"],
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves",
    basin="minecraft:sandstone_wall")

COLUMNS = {
    "O": soften(cap="minecraft:smooth_sandstone_stairs", base="minecraft:cut_red_sandstone"),
    "G": soften(cap="minecraft:smooth_sandstone_stairs", base="minecraft:cut_red_sandstone"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=AVENUE)
    p.road("c", blocks=PIAZZA)
    p.road("g", blocks=GARDEN)
    p.building("O", "hall", blocks=STONE, storeys=STOREYS, roof="hip", roof_rise=16,
               piers="thick", partition="rooms", hollow=HALL,
               hollow_top="roof", doors=[(5, 5, "W"), (9, 5, "E")], door_width=3,
               facade_ground="arcade", facade=["arched", "pilastered"], facade_top="oculus",
               facade_at=FACES, portal=True, finish=COLUMNS["O"])
    p.building("F", "hall", blocks=FLYTOWER, storeys=STOREYS, roof="hip", piers="dense",
               floorless=FLY, doors=[(7, 1, "N")], door_width=3,
               facade_ground="arched", facade="diaper", facade_top="oculus", portal=True)
    p.building("G", "library", blocks=FOYERS, storeys=STOREYS, roof="flat", piers="thick",
               floorless=FOYER, doors=[(7, 9, "S"), (5, 9, "S"), (9, 9, "S")],
               facade_ground="arcade", facade="pilastered", facade_top="arched", portal=True,
               finish=COLUMNS["G"])
    p.building("W", "manor", blocks=WINGS, storeys=STOREYS, roof="mansard", roof_steep=2,
               doors=[(2, 4, "S"), (12, 4, "S")], facade_ground="arcade")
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
