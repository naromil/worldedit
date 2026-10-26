"""probe_floor.py — six floor textures at 1:1, plan view, to choose a paving stand-in."""
BLOCKS = [
    "rechiseled:cobblestone_brick_paving",
    "rechiseled:stone_small_bricks",
    "rechiseled:stone_tiles",
    "minecraft:stone_bricks",
    "minecraft:polished_andesite",
    "minecraft:smooth_stone",
]


class _Build:
    pass


def build():
    blocks = {}
    for n, mat in enumerate(BLOCKS):
        for dx in range(4):
            for dz in range(4):
                blocks[(n * 5 + dx, 0, dz)] = mat
    b = _Build()
    b.blocks = blocks
    return b
