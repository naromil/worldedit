"""qcsurvey.py — read a QC complex out of the world in CELL coordinates.

    python3 qcsurvey.py <region_dir> <x0> <x1> <z0> <z1> <y0> <y1> <ax> <ay> <az> [--pickle f]

`ax/ay/az` are the lattice residues mod 8 (a unit origin is at (ax+8i, ay+8j, az+8k)).
The report answers, per storey (a floor plane at local 0, walk at local 1, ceiling at
local 8):

  * which cells are built and what kind they are (room / open floor / empty),
  * what material sits on each position class of a cell (floor, ceiling, the four
    wall planes, corner piers, the interior),
  * where light sources and glass sit relative to the cell (dy from the floor, and
    dx/dz inside the 9x9 cell) -- the light and window conventions,
  * what the building's skin is (the ring outside the cell, local -2..-1 / 9..10)
    -- the exterior decoration and column thickness.

Read-only.
"""
from __future__ import annotations

import collections
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from worldscan import chunk_nbt  # noqa: E402

LIGHT = ("lantern", "torch", "candle", "glowstone", "sea_lantern", "shroomlight", "lamp",
         "light", "froglight", "redstone_lamp", "end_rod", "soul_lantern", "soul_torch",
         "campfire", "fire", "amulet", "crystal", "glow")
GLASS = ("glass",)
PAVING = ("path", "paving", "tile", "brick", "bricks", "stone", "asphalt", "road", "concrete")
NATURAL = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:water",
           "minecraft:lava", "minecraft:stone", "minecraft:deepslate", "minecraft:dirt",
           "minecraft:grass_block", "minecraft:gravel", "minecraft:sand", "minecraft:bedrock",
           "minecraft:andesite", "minecraft:diorite", "minecraft:granite", "minecraft:tuff",
           "minecraft:netherrack"}


def short(name: str) -> str:
    return name.split("[")[0].replace("minecraft:", "")


def is_light(name):
    s = short(name)
    return any(k in s for k in LIGHT)


def is_glass(name):
    s = short(name)
    return any(k in s for k in GLASS)


def read_box(region_dir, x0, x1, z0, z1, y0, y1):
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
                    if name.endswith("air"):
                        continue
                    props = entry.get("Properties")
                    if props:
                        name += "[" + ",".join(f"{k}={p}" for k, p in sorted(props.items())) + "]"
                    x = cx * 16 + (i & 15)
                    yy = sy * 16 + (i >> 8)
                    z = cz * 16 + ((i >> 4) & 15)
                    if x0 <= x <= x1 and y0 <= yy <= y1 and z0 <= z <= z1:
                        out[(x, yy, z)] = name
    return out


class Cell:
    """One QC cell: its 9x9x9 box, addressed by lattice index."""

    def __init__(self, blocks, i, j, k, lat):
        self.blocks, self.lat = blocks, lat
        self.i, self.j, self.k = i, j, k
        self.x0 = lat[0] + 8 * i
        self.y0 = lat[1] + 8 * j
        self.z0 = lat[2] + 8 * k

    def at(self, x, y, z):
        return self.blocks.get((self.x0 + x, self.y0 + y, self.z0 + z))

    def cells(self, x0, x1, y0, y1, z0, z1):
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    n = self.at(x, y, z)
                    if n:
                        yield (x, y, z), n

    def solid_count(self, y=None):
        n = 0
        for x in range(9):
            for yy in (range(9) if y is None else (y,)):
                for z in range(9):
                    if self.at(x, yy, z):
                        n += 1
        return n

    def kind(self):
        """room / floor (a storey with a floor but nothing else) / shell / empty."""
        floor = sum(1 for x in range(9) for z in range(9) if self.at(x, 0, z))
        ceil = sum(1 for x in range(9) for z in range(9) if self.at(x, 8, z))
        walls = sum(1 for y in range(1, 8) for x in range(9) for z in (0, 8) if self.at(x, y, z))
        walls += sum(1 for y in range(1, 8) for z in range(1, 8) for x in (0, 8) if self.at(x, y, z))
        if floor == 0 and ceil == 0 and walls == 0:
            return "empty"
        if walls >= 6:
            return "room"
        if floor >= 20:
            return "floor"
        return "shell"


def survey(blocks, lat, i0, i1, j0, j1, k0, k1, label=""):
    print(f"\n=== {label}  cells i {i0}..{i1}  j {j0}..{j1}  k {k0}..{k1}  (lattice {lat})")
    kinds = {}
    for j in range(j1, j0 - 1, -1):
        grid = []
        for k in range(k0, k1 + 1):
            row = ""
            for i in range(i0, i1 + 1):
                c = Cell(blocks, i, j, k, lat)
                kd = c.kind()
                kinds[(i, j, k)] = (c, kd)
                row += {"room": "R", "floor": "#", "shell": "o", "empty": "."}[kd]
            grid.append(row)
        print(f"  j={j:4d} (world y {lat[1]+8*j:5d}, walk {lat[1]+8*j+1:5d})   k={k0}..{k1} down")
        for k, row in zip(range(k0, k1 + 1), grid):
            print(f"      k={k:4d} (z {lat[2]+8*k:5d})  {row}")

    # per-position-class materials, over the rooms
    cls = collections.defaultdict(collections.Counter)
    lights = collections.Counter()
    glasses = collections.Counter()
    skin = collections.Counter()
    for (i, j, k), (c, kd) in kinds.items():
        if kd != "room":
            continue
        for x in range(9):
            for z in range(9):
                if c.at(x, 0, z):
                    cls["floor"][short(c.at(x, 0, z))] += 1
                if c.at(x, 8, z):
                    cls["ceiling"][short(c.at(x, 8, z))] += 1
        for y in range(1, 8):
            for (x, z), side in (((x, 0), "wallN") for x in range(9)):
                if c.at(x, y, 0):
                    cls[side][short(c.at(x, y, 0))] += 1
            for (x, z), side in (((x, 8), "wallS") for x in range(9)):
                if c.at(x, y, 8):
                    cls[side][short(c.at(x, y, 8))] += 1
            for x, side in ((0, "wallW"), (8, "wallE")):
                for z in range(1, 8):
                    if c.at(x, y, z):
                        cls[side][short(c.at(x, y, z))] += 1
        for (x, y, z), n in c.cells(0, 8, 1, 7, 0, 8):
            if 0 < x < 8 and 0 < z < 8:
                cls["interior"][short(n)] += 1
            if is_light(n):
                lights[(y, x, z)] += 1
            if is_glass(n):
                glasses[(y, x, z)] += 1
        # the skin just outside the cell
        for (x, y, z), n in list(c.cells(-2, 10, 0, 8, -2, 10)):
            if -2 <= x < 0 or 8 < x <= 10 or -2 <= z < 0 or 8 < z <= 10:
                skin[short(n)] += 1

    for name in ("floor", "ceiling", "wallN", "wallS", "wallW", "wallE", "interior"):
        c = cls.get(name)
        if c:
            print(f"\n  {name:9s}: " + "  ".join(f"{n}:{v}" for n, v in c.most_common(8)))
    if skin:
        print("\n  skin (outside the cell): " + "  ".join(f"{n}:{v}" for n, v in skin.most_common(12)))

    if lights:
        by_dy = collections.Counter(dy for (dy, x, z) in lights)
        print(f"\n  lights: {sum(lights.values())} placements")
        print("    dy histogram (from the floor plane): " +
              "  ".join(f"{dy}:{v}" for dy, v in sorted(by_dy.items())))
        pos = collections.Counter(sum(lights[(dy, x, z)] for dy in range(9))
                                 for x in range(9) for z in range(9))
        del pos  # keep it simple: print the in-cell footprint of lights at each dy
        for dy in sorted(by_dy):
            here = {(x, z) for (d, x, z) in lights if d == dy}
            if len(here) <= 12:
                print(f"    dy {dy}: in-cell (x,z) {sorted(here)}")
            else:
                xs = collections.Counter(x for (x, z) in here)
                zs = collections.Counter(z for (x, z) in here)
                print(f"    dy {dy}: {len(here)} cells; x counts {dict(sorted(xs.items()))}"
                      f" z counts {dict(sorted(zs.items()))}")
    if glasses:
        by_dy = collections.Counter(dy for (dy, x, z) in glasses)
        print(f"\n  glass: {sum(glasses.values())} placements, dy histogram " +
              "  ".join(f"{dy}:{v}" for dy, v in sorted(by_dy.items())))


def main() -> int:
    region_dir = sys.argv[1]
    x0, x1, z0, z1, y0, y1, ax, ay, az = (int(a) for a in sys.argv[2:11])
    blocks = read_box(region_dir, x0, x1, z0, z1, y0, y1)
    print(f"{len(blocks)} non-air blocks in x {x0}..{x1} y {y0}..{y1} z {z0}..{z1}")
    lat = (ax, ay, az)
    i0, i1 = (x0 - ax) // 8, (x1 - ax) // 8
    j0, j1 = (y0 - ay) // 8, (y1 - ay) // 8
    k0, k1 = (z0 - az) // 8, (z1 - az) // 8
    survey(blocks, lat, i0, i1, j0, j1, k0, k1, "survey")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
