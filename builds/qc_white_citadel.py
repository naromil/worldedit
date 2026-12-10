"""qc_white_citadel.py — a concentric castle in white stone, from qckit templates (Shorts batch 3).

The layout is the design: rings inside rings. An outer curtain wall with seven towers, a grass
bailey, an inner wall with four corner towers under teal spires, a paved ward, and the keep
at the centre with its great tower. The two gates are on opposite sides — in at the south,
round the bailey, in again at the north — and each is a gatehouse spanning the gateway.

    #############
    #WWWWWWWWWWW#     W  outer curtain: walls 1 storey, seven towers 3, flat and
    #W~~~~~~~~~W#        crenellated, a gatehouse (span) over the south gate
    #W~UII:IIU~W#     ~  the bailey (grass)
    #W~I:::::I~W#     I  inner wall: 2 storeys, gate towers 3, a gatehouse over the
    #W~I:KKK:I~W#        north gate (:) — flat and crenellated
    #W~I:KKK:I~W#     U  inner corner towers: 5 storeys under prismarine spires
    #W~I:KKK:I~W#     :  the inner ward (paved)
    #W~I:::::I~W#     K  the keep: 5 storeys, its great tower 8, prismarine hips
    #W~UIIIIIU~W#
    #W~~~~~~~~~W#
    #WWWWW~WWWWW#
    #############

Every block was chosen for this quarter (qckit has no defaults):

  walls/towers  dense piers on the walls, the thick column on towers and keep;
                calcite, tuff frames and dressings, polished-diorite cornices, a diorite-wall
                parapet (the crenellation), spruce doors and stairs, sea-lantern lights
  spires/keep   the same stone under prismarine-brick hips, lantern finials
  bailey        grass inside a coarse-dirt edge; the ward paved in calcite and diorite with
                prismarine medallions; the road outside in andesite

Facades (qckit facade pieces):
  walls         blind ground storey, lancet slits above
  towers        blind ground storey, lancets, an oculus at the top
  keep          framed ground floor with spruce shutters, twin lights, arched windows under
                the eaves, an oculus at the top of the great tower

    python3 builds/qc_white_citadel.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_white_citadel.py   # render-only twin -> vision/out/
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

NAME = "qc_white_citadel"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"W": "Outer wall", "I": "Inner wall", "U": "Corner tower", "K": "Keep",
         "~": "Bailey", ":": "Inner ward", "#": "Road"}

LAYOUT = """
    #############
    #WWWWWWWWWWW#
    #W~~~~~~~~~W#
    #W~UII:IIU~W#
    #W~I:::::I~W#
    #W~I:KKK:I~W#
    #W~I:KKK:I~W#
    #W~I:KKK:I~W#
    #W~I:::::I~W#
    #W~UIIIIIU~W#
    #W~~~~~~~~~W#
    #WWWWW~WWWWW#
    #############
"""

HEIGHTS = """
    .............
    .31111311113.
    .1.........1.
    .1.523.325.1.
    .1.2.....2.1.
    .1.2.555.2.1.
    .3.2.585.2.3.
    .1.2.555.2.1.
    .1.2.....2.1.
    .1.5222225.1.
    .1.........1.
    .31113.31113.
    .............
"""

OUTER_GATE = {(6, 11): (1, 3)}      # between the south gate towers, storeys 1-2
INNER_GATE = {(6, 3): (1, 3)}       # between the north gate towers, storeys 1-2

ROAD = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
           3: "minecraft:andesite", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:polished_andesite", centre="minecraft:sea_lantern")

BAILEY = dict(
    floor={1: "minecraft:coarse_dirt", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:sea_lantern")

WARD = dict(
    floor={1: "minecraft:polished_diorite", 2: "minecraft:calcite",
           3: "minecraft:calcite", 4: "minecraft:polished_diorite"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:prismarine_bricks", centre="minecraft:sea_lantern")

STONE = dict(
    frame="minecraft:tuff", beam="minecraft:tuff", quoin="minecraft:tuff",
    floor="minecraft:spruce_planks", deck="minecraft:polished_diorite",
    wall="minecraft:calcite", glass="create:framed_glass",
    row="minecraft:polished_diorite_stairs", coping="minecraft:polished_diorite_stairs",
    roof="minecraft:prismarine_brick_stairs", roof_slab="minecraft:prismarine_brick_slab",
    roof_full="minecraft:prismarine_bricks", sill="minecraft:polished_diorite_slab",
    capital="minecraft:tuff", light="minecraft:sea_lantern", hang="minecraft:lantern",
    door="minecraft:spruce_door", parapet="minecraft:diorite_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:tuff", trim="minecraft:polished_diorite_stairs",
    shutter="minecraft:spruce_trapdoor")

COLUMNS = soften(cap="minecraft:polished_diorite_stairs", base="minecraft:tuff")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("~", blocks=BAILEY)
    p.road(":", blocks=WARD)
    common = dict(storeys=HEIGHTS, piers="thick", portal=True, finish=COLUMNS)
    # the curtain walls take the lighter dense pier, so the bailey between them stays open
    # and the thick-columned towers stand out of the walls
    walls = dict(common, piers="dense", finish=None, roof="flat", facade_ground="blind",
                 facade="lancet")
    # the outer curtain: one ring, entered under the south gatehouse
    p.building("W", "house", blocks=STONE, span=OUTER_GATE,
               doors=[(5, 11, "N"), (7, 11, "N"), (6, 1, "S")], **walls)
    # the inner wall: four runs between the corner towers, joined over the north gate
    p.building("I", "house", blocks=STONE, span=INNER_GATE,
               doors=[(5, 3, "S"), (7, 3, "S"), (3, 6, "E"), (9, 6, "W"), (6, 9, "N")],
               **walls)
    p.building("U", "tower", blocks=STONE, facade_ground="blind", facade="lancet",
               facade_top="oculus", doors=[(3, 3, "N"), (9, 3, "N"), (3, 9, "S"), (9, 9, "S")],
               **common)
    p.building("K", "manor", blocks=STONE, doors=[(6, 7, "S")],
               facade_ground="framed", facade="twin", facade_end="twin", facade_top="arched",
               facade_at={(6, 6, 7): "oculus"}, party={(6, 6, 4, "N"): "wall"}, **common)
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
