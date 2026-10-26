"""probe_lights.py — which light blocks read as light in the offline render."""
BLOCKS = [
    "minecraft:sea_lantern",
    "minecraft:glowstone",
    "minecraft:lantern[hanging=false,waterlogged=false]",
    "minecraft:ochre_froglight",
    "minecraft:shroomlight",
    "minecraft:pearlescent_froglight",
    "rechiseled:glowstone_small_tiles_connecting",
    "minecraft:redstone_lamp[lit=true]",
]


class _Build:
    pass


def build():
    blocks = {}
    for n, mat in enumerate(BLOCKS):
        for dx in range(2):
            for dz in range(2):
                blocks[(n * 3 + dx, 0, dz)] = "minecraft:stone_bricks"
        blocks[(n * 3, 1, 0)] = mat
    b = _Build()
    b.blocks = blocks
    for n, mat in enumerate(BLOCKS, 1):
        print(f"  {n} {mat}")
    return b
