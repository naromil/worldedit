"""Print one real state string per id I intend to reuse, so the design writes states the pack knows."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
bl = read_box(SCRATCH, -204, -76, 244, 372, 62, 126)
WANT = ["amendments:wall_lantern", "lantern", "create:rose_quartz_lamp", "candle",
        "supplementaries:sconce", "supplementaries:sconce_wall",
        "another_furniture:white_tall_stool", "another_furniture:oak_bench",
        "another_furniture:dark_oak_bench", "another_furniture:oak_table",
        "everycomp:af/quark/blossom_bench", "dark_oak_stairs", "oak_stairs", "spruce_stairs",
        "sandstone_stairs", "stone_brick_stairs", "createdeco:andesite_catwalk_stairs",
        "deepslate_tile_stairs", "quark:dark_oak_chest", "chest", "barrel",
        "farmersdelight:oak_cabinet", "farmersdelight:dark_oak_cabinet",
        "another_furniture:oak_shelf", "another_furniture:oak_drawer", "bookshelf",
        "chiseled_bookshelf", "quark:dark_oak_bookshelf", "lectern", "create:nixie_tube",
        "create:andesite_table_cloth", "create:depot", "create:mechanical_press",
        "create:fluid_tank", "create:basin", "create:chute", "create:smart_chute",
        "create:encased_fan", "create:cogwheel", "create:gearbox", "create:shaft",
        "create:belt", "tconstruct:seared_fuel_gauge", "storagedrawers:oak_trim",
        "storagedrawers:oak_full_drawers_1", "storagedrawers:controller",
        "rechiseled:oak_planks_crate", "farmersdelight:basket", "iron_bars",
        "createdeco:industrial_iron_bars", "create:andesite_bars", "oak_wall_sign",
        "spruce_wall_hanging_sign", "red_carpet", "black_carpet", "moss_carpet",
        "white_bed", "black_bed", "potted_dandelion", "biomesoplenty:wildflower",
        "sweet_berry_bush", "crafting_table", "smithing_table", "farmersdelight:cutting_board",
        "hopper", "oak_fence", "dark_oak_fence", "spruce_fence", "stone_brick_slab",
        "dark_oak_slab", "oak_slab", "cave_vines", "vine", "oak_leaves", "glowstone"]
seen = {}
for (x, y, z), v in bl.items():
    b = short(v)
    for w in WANT:
        if w in seen:
            continue
        _ns = b.split("[")[0]
        if _ns == w or _ns.endswith(":" + w):
            seen[w] = (b, (x, y, z))
    if len(seen) == len(WANT):
        break
for w in WANT:
    if w in seen:
        print(f"{w:46s} {seen[w][0]}")
    else:
        print(f"{w:46s} -- absent from the box")
