"""othplein_roads_render_twin.py — a RENDER-ONLY copy of the road extract.

Rechiseled's `*_connecting` paving (the road surface itself) is a `fusion:connecting`
model: the offline renderer has no geometry for it, so 4,193 of the extract's cells draw
as labelled placeholders and the street reads as blank plates. This writes a twin with
vanilla stand-ins, chosen for contrast between courses, purely for the picture.

    cd ~/Tools/worldedit && python3 builds/othplein_roads_render_twin.py

The twin is written to vision/out/, NOT to the instance's schematics folder: the real
files (othplein_roads_fl*.schem) are the artifact and keep the world's own ids.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
sys.path.insert(0, TREE)

import schemgen      # noqa: E402
import verify        # noqa: E402

SCHEM = schemgen.DEFAULT_SCHEMATIC_DIR
OUT = os.path.join(TREE, "vision", "out")

SUB = {
    # chosen for CONTRAST between courses, not for likeness: the map has to separate
    # carriageway from kerb from plaza in one flat plan view.
    "rechiseled:stone_squares_connecting": "minecraft:polished_andesite",
    "rechiseled:stone_path_connecting": "minecraft:polished_diorite",
    "rechiseled:stone_crushed_connecting": "minecraft:deepslate_tiles",
    "rechiseled:stone_waves_connecting": "minecraft:polished_blackstone",
    "rechiseled:stone_small_bricks": "minecraft:stone_bricks",
    "rechiseled:cobblestone_brick_paving": "minecraft:cobblestone",
    "rechiseled:cobblestone_pillar_connecting": "minecraft:cobblestone",
    "rechiseled:obsidian_pillars_connecting": "minecraft:polished_blackstone",
    "rechiseled:glowstone_small_tiles_connecting": "minecraft:glowstone",
    "rechiseled:glowstone_crushed": "minecraft:glowstone",
    "amendments:wall_lantern": "minecraft:sea_lantern",
    "tconstruct:red_clear_stained_glass_pane": "minecraft:red_stained_glass_pane",
    "everycomp:af/quark/blossom_bench": "minecraft:oak_stairs",
    "supplementaries:rope_buntings": "minecraft:white_banner",
}

FILES = ["othplein_roads_y126_kit"]


def twin(name: str) -> dict:
    src = os.path.join(SCHEM, name + ".schem")
    d = verify.decode(src)
    b = schemgen.Build()
    swapped, kept = {}, {}
    for (x, y, z), state in d["blocks"].items():
        if state == "minecraft:air":
            continue
        head, _, props = state.partition("[")
        if head in SUB:
            new = SUB[head]
            # the stand-in carries its own defaults; the source props do not apply
            swapped[head] = swapped.get(head, 0) + 1
            state = new
        else:
            kept[head] = kept.get(head, 0) + 1
        b.set(x, y, z, state)
    # crop to the blocks' own box: the design's frame is its volume, so empty
    # margins only shrink the drawing
    mn, mx, dims = b.bounds()
    crop = schemgen.Build()
    for (x, y, z), state in b.blocks.items():
        crop.set(x - mn[0], y - mn[1], z - mn[2], state)
    out = os.path.join(OUT, name + "_RENDERONLY.schem")
    schemgen.save(crop, os.path.basename(out)[:-6], directory=OUT,
                  origin_at=(0, 0, 0), volume=((0, 0, 0), (dims[0] - 1, dims[1] - 1, dims[2] - 1)),
                  metadata={"note": "render-only twin, vanilla stand-ins, do not paste"})
    print(f"  crop {d['dims']} -> {dims} (origin was {mn})")
    chk = verify.decode(out)
    n = sum(1 for s in chk["blocks"].values() if s != "minecraft:air")
    print(f"{name}: {len(d['blocks']) and sum(1 for s in d['blocks'].values() if s != 'minecraft:air')}"
          f" -> {n} blocks, dims {d['dims']}, twin {'OK' if n == len(b.blocks) else 'MISMATCH'}")
    print("  substituted:", dict(sorted(swapped.items(), key=lambda kv: -kv[1])))
    return dict(twin=out, substituted=swapped, kept=kept)


if __name__ == "__main__":
    info = {name: twin(name) for name in FILES}
    with open(os.path.join(OUT, "oth_roads_render_twin.json"), "w") as fh:
        json.dump(info, fh, indent=2)
