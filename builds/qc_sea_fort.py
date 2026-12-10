"""qc_sea_fort.py — Quarterton's sea fort, from qckit templates (Shorts batch 6: round-5 vote
option B next to qc_lighthouse, "a sea fort"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a whole fortress on the harbour, not one
tower.  The signature move is the keep: a seven-storey donjon in the middle of a walled
parade ground, its four bastions and the gatehouse over the sea gate around it.

    ###############
    #BWWWWWWWWWWWB#     W  the curtain wall: two storeys of casemates round the parade,
    #W~~~~~~~~~~~W#        a gatehouse (storeys 1-3) spanning the sea gate
    #W~~~KKKKK~~~W#     B  four corner bastions (four storeys)
    #W~~~KKKKK~~~W#     K  the keep: 5 x 2 cells, five storeys, a seven-storey donjon in
    #W~~~~~~~~~~~W#        the middle
    #BWWWWW#WWWWWB#     ~  the parade ground
    #qqqqqqqqqqqqq#     q  the quay: a stone wharf with the harbour water down its axis
    ###############     #  the shore road

Every block was chosen for this fort (qckit has no defaults):

  walls      stone bricks weathered with mossy and cracked bricks, polished-andesite frames
             and dressings, cobblestone plinth course, stone-brick parapets
  bastions   the same with chiseled-stone quoins and lantern finials on the crowns
  keep       deepslate bricks with polished-blackstone dressings, a dark-prismarine hip
             (salt-stained copper green would be the other choice; prismarine keeps the sea
             in it), sea-lantern wall lights
  parade     gravel and stone, a stone-brick axis, sea lanterns on the joints
  quay       stone bricks at the walls, water down the middle lanes

    python3 builds/qc_sea_fort.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_sea_fort.py   # render-only twin -> vision/out/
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

NAME = "qc_sea_fort"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"W": "Curtain wall", "B": "Bastion", "K": "Keep", "~": "Parade ground",
         "q": "Quay", "#": "Shore road"}
BUILD_ORDER = ["W", "B", "K"]

LAYOUT = """
    ###############
    #BWWWWWWWWWWWB#
    #W~~~~~~~~~~~W#
    #W~~~KKKKK~~~W#
    #W~~~KKKKK~~~W#
    #W~~~~~~~~~~~W#
    #BWWWWW#WWWWWB#
    #qqqqqqqqqqqqq#
    ###############
"""
HEIGHTS = """
    ...............
    .4222222222224.
    .2...........2.
    .2...55755...2.
    .2...55555...2.
    .2...........2.
    .422222.222224.
    ...............
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)
GATEHOUSE = {(7, 6): (1, 3)}          # over the sea gate, storeys 1-2
FACES = {(7, 3, 7, side): "oculus" for side in "NESW"}
for cx in (6, 7, 8):
    FACES[(cx, 4, 2, "S")] = "balcony"

ROAD = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:cobblestone",
           3: "minecraft:stone", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:sea_lantern")
PARADE = dict(
    floor={1: "minecraft:stone", 2: "minecraft:gravel",
           3: "minecraft:gravel", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:sea_lantern")
QUAY = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:stone_bricks",
           3: "minecraft:water", 4: "minecraft:water"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:water", centre="minecraft:water")

WALL = dict(
    frame="minecraft:polished_andesite", beam="minecraft:polished_andesite",
    quoin="minecraft:stone_bricks",
    floor="minecraft:spruce_planks", wall="minecraft:stone_bricks",
    wall_mix={"minecraft:mossy_stone_bricks": 0.15, "minecraft:cracked_stone_bricks": 0.1},
    glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:stone_brick_stairs", roof_slab="minecraft:stone_brick_slab",
    roof_full="minecraft:stone_bricks", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:stone_brick_wall", flight="minecraft:spruce_stairs",
    deck="minecraft:stone_bricks",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:grass",
    accent="minecraft:polished_andesite", trim="minecraft:andesite_stairs",
    rail="minecraft:stone_brick_wall", balcony="minecraft:stone_brick_slab",
    shutter=None, crown="minecraft:stone_bricks")
BASTION = dict(WALL, quoin="minecraft:chiseled_stone_bricks",
               crown="minecraft:chiseled_stone_bricks", finial="minecraft:lantern")
KEEP = dict(WALL, wall="minecraft:deepslate_bricks", wall_mix=None,
            frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
            quoin="minecraft:polished_deepslate", crown="minecraft:polished_deepslate",
            accent="minecraft:polished_andesite", trim="minecraft:polished_deepslate_stairs",
            row="minecraft:polished_deepslate_stairs", coping="minecraft:polished_deepslate_stairs",
            roof="minecraft:dark_prismarine_stairs", roof_slab="minecraft:dark_prismarine_slab",
            roof_full="minecraft:dark_prismarine", parapet="minecraft:polished_deepslate_wall",
            rail="minecraft:polished_deepslate_wall", finial="minecraft:lantern")
KEEP.pop("wall_mix")

DECOR = dict(
    pot=["minecraft:potted_fern"],
    planter="minecraft:coarse_dirt",
    flower=["minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:chest"],
    logs="minecraft:spruce_log",
    post="minecraft:stone_brick_wall", lamp="minecraft:lantern")

COLUMNS = {
    "W": soften(cap="minecraft:stone_brick_stairs", base="minecraft:cobblestone"),
    "B": soften(cap="minecraft:stone_brick_stairs", base="minecraft:cobblestone"),
    "K": soften(cap="minecraft:polished_deepslate_stairs", base="minecraft:cobbled_deepslate"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("~", blocks=PARADE)
    p.road("q", blocks=QUAY)
    p.building("W", "house", blocks=WALL, storeys=STOREYS, roof="flat", piers="thick",
               span=GATEHOUSE, doors="every", facade="arched", facade_ground="twin",
               facade_blind="diaper", portal=True, finish=COLUMNS["W"])
    p.building("B", "tower", blocks=BASTION, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(1, 1, "N"), (13, 1, "N"), (1, 6, "S"), (13, 6, "S")],
               facade="lancet", facade_ground="blind", finish=COLUMNS["B"])
    p.building("K", "hall", blocks=KEEP, storeys=STOREYS, roof="hip", piers="thick",
               partition="rooms", doors=[(7, 4, "S"), (7, 3, "N")], door_width=3,
               facade_ground="arcade", facade="twin", facade_top="lancet",
               facade_at=FACES, portal=True, finish=COLUMNS["K"])
    p.decor(DECOR, density=0.5, kinds=["crates", "woodpile", "lamp", "pots", "bench"], variety="order")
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
