"""cityscan.py — coarse read-only survey of a region box: what is built, and where.

    python3 cityscan.py <region_dir> <x0> <x1> <z0> <z1> <y0> <y1> [--dump out.pickle]

Separates "built" blocks (anything a player places) from natural terrain, then
reports, per Y level: total solids, built blocks, the built/total ratio, and the
dominant built blocks.  Also reports the solid-column height histogram and saves
the raw (x,y,z)->name map as a pickle for follow-up analysis.
"""
from __future__ import annotations

import collections
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from worldscan import chunk_nbt  # noqa: E402

NATURAL = {
    "minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:water",
    "minecraft:lava", "minecraft:stone", "minecraft:deepslate", "minecraft:dirt",
    "minecraft:grass_block", "minecraft:coarse_dirt", "minecraft:podzol",
    "minecraft:mycelium", "minecraft:gravel", "minecraft:sand", "minecraft:red_sand",
    "minecraft:sandstone", "minecraft:clay", "minecraft:snow", "minecraft:snow_block",
    "minecraft:ice", "minecraft:packed_ice", "minecraft:bedrock", "minecraft:andesite",
    "minecraft:diorite", "minecraft:granite", "minecraft:tuff", "minecraft:calcite",
    "minecraft:dripstone_block", "minecraft:terracotta", "minecraft:mossy_cobblestone",
    "minecraft:cobblestone", "minecraft:mud", "minecraft:soul_sand", "minecraft:soul_soil",
    "minecraft:tall_grass", "minecraft:short_grass", "minecraft:grass",
    "minecraft:fern", "minecraft:large_fern", "minecraft:dead_bush", "minecraft:cactus",
    "minecraft:vine", "minecraft:seagrass", "minecraft:kelp", "minecraft:kelp_plant",
    "minecraft:lily_pad", "minecraft:sugar_cane", "minecraft:bamboo",
    "minecraft:brown_mushroom", "minecraft:red_mushroom", "minecraft:oak_sapling",
    "minecraft:spruce_sapling", "minecraft:birch_sapling", "minecraft:poppy",
    "minecraft:dandelion", "minecraft:cornflower", "minecraft:azure_bluet",
    "minecraft:oxeye_daisy", "minecraft:pumpkin", "minecraft:melon", "minecraft:bee_nest",
}
NATURAL_SUFFIX = ("_leaves", "_log", "_wood", "_ore", "_grass", "_roots", "_sapling",
                  "_tulip", "_bush", "_seeds")


def natural(name: str) -> bool:
    if name in NATURAL:
        return True
    short = name.split("[")[0].replace("minecraft:", "")
    return any(short.endswith(s) for s in NATURAL_SUFFIX) or short.startswith("potted_")


def read_box(region_dir, x0, x1, z0, z1, y0, y1, progress=False):
    out = {}
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            path = os.path.join(region_dir, f"r.{cx >> 5}.{cz >> 5}.mca")
            if not os.path.exists(path) or os.path.getsize(path) == 0:
                continue
            with open(path, "rb") as fh:
                region = fh.read()
            doc = chunk_nbt(region, cx, cz)
            if doc is None:
                continue
            for sec in doc.get("sections", []):
                sy = sec.get("Y", 0)
                if sy * 16 > y1 or sy * 16 + 15 < y0:
                    continue
                bs = sec.get("block_states")
                if not bs:
                    continue
                palette = bs.get("palette") or []
                data = bs.get("data")
                bits = max(4, max(1, (len(palette) - 1).bit_length()))
                per = 64 // bits
                mask = (1 << bits) - 1
                for i in range(4096):
                    v = 0 if data is None else (data[i // per] >> ((i % per) * bits)) & mask
                    if v >= len(palette):
                        continue
                    entry = palette[v]
                    name = entry.get("Name", "?")
                    if name.endswith("air") or name == "minecraft:water":
                        continue
                    props = entry.get("Properties")
                    if props:
                        name += "[" + ",".join(f"{k}={p}" for k, p in sorted(props.items())) + "]"
                    x = cx * 16 + (i & 15)
                    yy = sy * 16 + (i >> 8)
                    z = cz * 16 + ((i >> 4) & 15)
                    if x0 <= x <= x1 and y0 <= yy <= y1 and z0 <= z <= z1:
                        out[(x, yy, z)] = name
            if progress:
                print(f"  chunk {cx},{cz}: {len(out)} blocks", file=sys.stderr)
    return out


def main() -> int:
    region_dir = sys.argv[1]
    x0, x1, z0, z1, y0, y1 = (int(a) for a in sys.argv[2:8])
    dump = None
    if "--dump" in sys.argv:
        dump = sys.argv[sys.argv.index("--dump") + 1]

    blocks = read_box(region_dir, x0, x1, z0, z1, y0, y1)
    print(f"{len(blocks)} non-air blocks in x {x0}..{x1}  y {y0}..{y1}  z {z0}..{z1}")

    built = {p: n for p, n in blocks.items() if not natural(n)}
    print(f"{len(built)} of them are player-placed (not terrain)")

    per_y = collections.defaultdict(collections.Counter)
    for (x, y, z), n in built.items():
        per_y[y][n.split("[")[0]] += 1

    print("\ny   built  solid   top built blocks")
    by_y_solid = collections.Counter(p[1] for p in blocks)
    for y in sorted(set(per_y) | set(by_y_solid), reverse=True):
        c = per_y.get(y, collections.Counter())
        if not c:
            continue
        top = "  ".join(f"{n.replace('minecraft:','')}:{v}" for n, v in c.most_common(6))
        print(f"{y:5d} {sum(c.values()):6d} {by_y_solid.get(y,0):6d}   {top}")

    if dump:
        with open(dump, "wb") as fh:
            pickle.dump({p: n for p, n in built.items()}, fh)
        print(f"\nwrote {dump} ({len(built)} built blocks)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
