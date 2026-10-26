"""probe_paving.py — swatch board: which grey paving blocks the offline render draws.

    python3 vision/vision.py build --script builds/probe_paving.py --yaw plan \
        --ss 2 --px-per-block 24 --paint material --out out/probe.png
"""
BLOCKS = [
    "rechiseled:stone_tiles",                    # 1
    "rechiseled:stone_small_bricks",             # 2
    "rechiseled:cobblestone_brick_paving",       # 3
    "minecraft:polished_andesite",               # 4
    "minecraft:smooth_stone",                    # 5
    "minecraft:stone_bricks",                    # 6
    "minecraft:andesite",                        # 7
    "minecraft:cobblestone",                     # 8
    "quark:polished_tuff",                       # 9
    "create:cut_limestone_bricks",               # 10
]


class _Build:
    pass


def build():
    blocks = {}
    for n, mat in enumerate(BLOCKS):
        gx, gz = n % 5, n // 5
        for x in range(3):
            for z in range(3):
                blocks[(gx * 4 + x, 0, gz * 4 + z)] = mat
        # a sea lantern on the north-west corner of each patch marks the reading order
        blocks[(gx * 4, 1, gz * 4)] = "minecraft:sea_lantern"
    print("patch order (left to right, top row then bottom):")
    for n, mat in enumerate(BLOCKS, 1):
        print(f"  {n:2d} {mat}")
    b = _Build()
    b.blocks = blocks
    return b
