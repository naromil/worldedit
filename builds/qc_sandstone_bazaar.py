"""qc_sandstone_bazaar.py — a desert trading quarter, built from qckit templates (Shorts batch 2).

The layout is the design: a caravanserai round a courtyard, a ziggurat of hanging gardens,
a minaret, and the souk.

    ###############
    #KKKKK#ZZZZZ#T#     K  caravanserai: a ring of 15 units round a 3x3 courtyard garden,
    #K~~~K#ZZZZZ#T#        two storeys, a four-storey tower on each corner, entered through
    #K~~~K#ZZZZZ###        a gatehouse that spans its gate (the street passes under it)
    #K~~~K#ZZZZZ#R#     Z  the ziggurat: 5x5 cells stepping 1 / 2 / 4 storeys, every
    #KK#KK#ZZZZZ#R#        terrace a roof garden behind a parapet
    ###############     T  the minaret, seven storeys on one cell
    #SSSSSSS#BBBBB#     R  merchants' houses
    #SSSSSSS#BBBBB#     S  the souk: a 7x2 arcade of shopfronts, a door on every unit
    ###############     B  the bazaar hall: two open storeys under a red-sandstone hip

Every block was chosen for this quarter (qckit has no defaults):

  houses / souk     smooth sandstone on acacia — pale walls, warm orange timber; ochre
                    froglight lamps; roof gardens of moss and flowering azalea
  caravanserai      cut sandstone, chiseled-sandstone quoins, tall windows, red-sandstone hips
  ziggurat          smooth sandstone terraces with sandstone-wall parapets and a garden
                    on every terrace, chiseled red sandstone quoins
  bazaar hall       smooth red sandstone under a red-sandstone hip, a pale cornice band
  minaret           the house blocks with chiseled red sandstone quoins, a lantern finial
  bazaar street     cut red sandstone edge course, smooth sandstone lanes, a cut-sandstone
                    axis, ochre froglight joints, chiseled red sandstone medallions
  courtyard         sandstone edge, moss lanes under a flowering-azalea hedge, a water
                    basin at the centre of the medallion

Every building wears QCSimple's thick column (piers="thick"), its ends softened per building
(`soften` from qc_brickworks: a plinth course and a stepped cap).

    python3 builds/qc_sandstone_bazaar.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_sandstone_bazaar.py   # render-only twin -> vision/out/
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

NAME = "qc_sandstone_bazaar"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"K": "Caravanserai", "Z": "Ziggurat", "T": "Minaret", "R": "Merchants' houses",
         "S": "Souk", "B": "Bazaar hall", "#": "Bazaar street", "~": "Courtyard garden"}

LAYOUT = """
    ###############
    #KKKKK#ZZZZZ#T#
    #K~~~K#ZZZZZ#T#
    #K~~~K#ZZZZZ###
    #K~~~K#ZZZZZ#R#
    #KK#KK#ZZZZZ#R#
    ###############
    #SSSSSSS#BBBBB#
    #SSSSSSS#BBBBB#
    ###############
"""

HEIGHTS = """
    ...............
    .42224.11111.7.
    .2...2.12221.7.
    .2...2.12421...
    .2...2.12221.3.
    .42.24.11111.3.
    ...............
    .1111111.22222.
    .1111111.22222.
    ...............
"""

GATEHOUSE = {(3, 5): (1, 3)}          # over the courtyard's gate, storeys 1-2

# the ziggurat's inner units are rooms on every side, so its two flights get a party wall to
# climb: terrace 1 from the ground, the crown from terrace 1
ZIGGURAT_FLIGHTS = {(8, 2, 0, "N"): "wall", (9, 3, 1, "N"): "wall"}

STREET = dict(
    floor={1: "minecraft:cut_red_sandstone", 2: "minecraft:smooth_sandstone",
           3: "minecraft:smooth_sandstone", 4: "minecraft:cut_sandstone"},
    joint={1: "minecraft:ochre_froglight"}, over=None, post=None,
    medallion="minecraft:chiseled_red_sandstone", centre="minecraft:ochre_froglight")

COURTYARD = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:moss_block",
           3: "minecraft:cut_sandstone", 4: "minecraft:cut_sandstone"},
    joint={1: "minecraft:ochre_froglight"}, over={2: "minecraft:flowering_azalea_leaves"},
    post=None, medallion="minecraft:chiseled_sandstone", centre="minecraft:water")

HOUSE = dict(
    frame="minecraft:stripped_acacia_log", beam="minecraft:acacia_log",
    floor="minecraft:acacia_planks", wall="minecraft:smooth_sandstone",
    glass="create:framed_glass",
    row="minecraft:sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:red_sandstone_stairs", roof_slab="minecraft:cut_red_sandstone_slab",
    roof_full="minecraft:cut_red_sandstone", sill="minecraft:acacia_slab",
    capital="minecraft:cut_sandstone", light="minecraft:ochre_froglight",
    hang="minecraft:lantern", door="minecraft:acacia_door", parapet="minecraft:sandstone_wall",
    flight="minecraft:acacia_stairs", plinth=None,
    deck="minecraft:smooth_sandstone", bed="minecraft:moss_block",
    plant="minecraft:flowering_azalea")

CARAVANSERAI = dict(
    HOUSE, wall="minecraft:cut_sandstone", quoin="minecraft:chiseled_sandstone",
    floor="minecraft:smooth_sandstone", finial="minecraft:lantern")

ZIGGURAT = dict(HOUSE, quoin="minecraft:chiseled_red_sandstone")

BAZAAR = dict(
    HOUSE, wall="minecraft:smooth_red_sandstone", row="minecraft:smooth_sandstone_stairs",
    coping="minecraft:smooth_red_sandstone_stairs", capital="minecraft:cut_red_sandstone",
    parapet="minecraft:red_sandstone_wall")

MINARET = dict(HOUSE, quoin="minecraft:chiseled_red_sandstone", finial="minecraft:lantern")

COLUMNS = {
    "K": soften(cap="minecraft:sandstone_stairs", base="minecraft:cut_red_sandstone"),
    "Z": soften(cap="minecraft:red_sandstone_stairs", base="minecraft:cut_red_sandstone"),
    "T": soften(cap="minecraft:red_sandstone_stairs"),
    "R": soften(cap="minecraft:acacia_stairs", base="minecraft:cut_red_sandstone"),
    "S": soften(cap="minecraft:acacia_stairs", base="minecraft:cut_red_sandstone"),
    "B": soften(cap="minecraft:sandstone_stairs", base="minecraft:cut_sandstone"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=COURTYARD)
    common = dict(storeys=HEIGHTS, piers="thick")
    p.building("K", "house", blocks=CARAVANSERAI, facade="tall", span=GATEHOUSE,
               doors=[(1, 1, "N")], finish=COLUMNS["K"], **common)
    p.building("Z", "house", blocks=ZIGGURAT, roof="garden", doors=[(9, 5, "S")],
               party=ZIGGURAT_FLIGHTS,
               finish=COLUMNS["Z"], **common)
    p.building("T", "tower", blocks=MINARET, finish=COLUMNS["T"], **common)
    p.building("R", "house", blocks=HOUSE, roof="garden", finish=COLUMNS["R"], **common)
    p.building("S", "shop", blocks=HOUSE, roof="garden", finish=COLUMNS["S"], **common)
    p.building("B", "hall", blocks=BAZAAR, finish=COLUMNS["B"], **common)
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
