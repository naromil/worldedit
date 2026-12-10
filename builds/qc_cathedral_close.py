"""qc_cathedral_close.py — a Gothic cathedral on its close, from qckit templates (Shorts batch 3).

The layout is the design: one building in the shape of a cross. A nave runs east-west between
two lower aisles, the transepts cross it, a tower rises over the crossing, two towers stand at
the west front, and the choir runs on, lower, to the east end. Around it, the lawns of the
close, the canons' houses, the bishop's palace and an octagonal chapter house.

    ##################
    #HHHHHH~~KKK~~PPP#     K  the cathedral, one building, heights by part:
    #HHHHHH~~KKK~~PPP#          aisles 1, nave/transepts 3, crossing 4 with an 8-storey
    #~KK~~~~~KKK~~PPP#          lantern tower in the middle, west towers 6, choir and apse 2
    #~KKKKKKKKKKKKK~~#     H  the canons' row      P  the bishop's palace
    #~KKKKKKKKKKKKKKK#     O  the chapter house    ~  the lawns of the close
    #~KKKKKKKKKKKKKKK#     #  the street round the close
    #~KKKKKKKKKKKKKKK#
    #~KKKKKKKKKKKKK~~#
    #~KK~~~~~KKK~~~~~#
    #~~~~~~~~KKK~~OO~#
    #~~~~~~~~KKK~~OO~#
    ##################

Every block was chosen for this quarter (qckit has no defaults):

  cathedral       end-stone-brick walls (a pale limestone), polished-andesite buttresses
                  (thick columns) and dressings, deepslate-tile roofs, light-blue stained
                  glass, ochre froglights, end-rod finials on the buttress crowns
  canons' row     end-stone-brick ground floor, white-terracotta infill between dark-oak
                  studs above, the cathedral's deepslate tiles
  palace          end stone and andesite, a manor; chapter house: the cathedral's stone
  close / street  grass lawns with an andesite path and froglight joints; the street in
                  polished andesite, andesite and smooth stone

Facades (qckit facade pieces):
  cathedral       lancet triplets everywhere, a rose window (oculus) high in the west front
                  and in each transept end, twin lights on the tower tops
  canons' row     framed ground floor with spruce shutters, timbering above
  palace          the manor rhythm (pilastered, framed/twin, oriel ends, arched top)
  chapter house   lancets, an oculus under the eaves

    python3 builds/qc_cathedral_close.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_cathedral_close.py   # render-only twin -> vision/out/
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

NAME = "qc_cathedral_close"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"K": "Cathedral", "H": "Canons' row", "P": "Bishop's palace",
         "O": "Chapter house", "#": "Street", "~": "The close"}

LAYOUT = """
    ##################
    #HHHHHH~~KKK~~PPP#
    #HHHHHH~~KKK~~PPP#
    #~KK~~~~~KKK~~PPP#
    #~KKKKKKKKKKKKK~~#
    #~KKKKKKKKKKKKKKK#
    #~KKKKKKKKKKKKKKK#
    #~KKKKKKKKKKKKKKK#
    #~KKKKKKKKKKKKK~~#
    #~KK~~~~~KKK~~~~~#
    #~~~~~~~~KKK~~OO~#
    #~~~~~~~~KKK~~OO~#
    ##################
"""

HEIGHTS = """
    ..................
    .222222..333..333.
    .222222..333..333.
    ..66.....333..333.
    ..6611111333111...
    ..333333344433322.
    ..333333348433322.
    ..333333344433322.
    ..6611111333111...
    ..66.....333......
    .........333..33..
    .........333..33..
    ..................
"""

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
           3: "minecraft:stone", 4: "minecraft:smooth_stone"},
    joint={1: "minecraft:ochre_froglight"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:ochre_froglight")

CLOSE = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:ochre_froglight"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:ochre_froglight")

CATHEDRAL = dict(
    frame="minecraft:polished_andesite", beam="minecraft:polished_andesite",
    quoin="minecraft:polished_andesite",
    floor="minecraft:smooth_stone", wall="minecraft:end_stone_bricks",
    glass="minecraft:light_blue_stained_glass",
    row="minecraft:end_stone_brick_stairs", coping="minecraft:end_stone_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill=None,
    capital="minecraft:chiseled_stone_bricks", light="minecraft:ochre_froglight",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:end_stone_brick_wall", flight="minecraft:end_stone_brick_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:end_rod[facing=up]",
    accent="minecraft:polished_andesite", trim="minecraft:polished_andesite_stairs")

CANONS = dict(CATHEDRAL, frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
              quoin="minecraft:polished_andesite", floor="minecraft:spruce_planks",
              wall_upper="minecraft:white_terracotta", glass="create:framed_glass",
              sill="minecraft:spruce_slab", door="minecraft:spruce_door",
              accent="minecraft:dark_oak_log", trim="minecraft:dark_oak_stairs",
              shutter="minecraft:spruce_trapdoor", finial=None)

PALACE = dict(CATHEDRAL, glass="create:framed_glass", sill="minecraft:end_stone_brick_slab",
              rail="minecraft:end_stone_brick_wall", finial="minecraft:lantern")

COLUMNS = {
    "K": soften(cap="minecraft:polished_andesite_stairs", base="minecraft:andesite"),
    "H": soften(cap="minecraft:dark_oak_stairs", base="minecraft:andesite"),
    "P": soften(cap="minecraft:polished_andesite_stairs", base="minecraft:andesite"),
    "O": soften(cap="minecraft:polished_andesite_stairs", base="minecraft:andesite"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=CLOSE)
    common = dict(storeys=HEIGHTS, piers="thick", portal=True)
    # cathedral: lancets, a rose window high in the west front and in each transept end
    p.building("K", "chapel", blocks=CATHEDRAL, doors=[(2, 6, "W"), (10, 1, "N"), (10, 11, "S")],
               facade="lancet", facade_end="lancet",
               facade_at={(2, 6, 2, "W"): "oculus", (10, 1, 2, "N"): "oculus",
                          (10, 11, 2, "S"): "oculus", (2, 3, 5): "twin", (3, 3, 5): "twin",
                          (2, 9, 5): "twin", (3, 9, 5): "twin"},
               party={(9, 5, 2, "W"): "wall", (10, 6, 3, "N"): "wall"}, finish=COLUMNS["K"], **common)
    p.building("H", "cottage", blocks=CANONS, facade_ground="framed", facade="timber",
               finish=COLUMNS["H"], **common)
    p.building("P", "manor", blocks=PALACE, finish=COLUMNS["P"], **common)
    p.building("O", "chapel", blocks=CATHEDRAL, facade="lancet", facade_top="oculus",
               finish=COLUMNS["O"], **common)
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
