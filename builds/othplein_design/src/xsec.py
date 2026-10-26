"""Vertical cross-section (fixed z) or horizontal slice (fixed y) as ASCII.

    python3 xsec.py z <z> <x0> <x1> <y0> <y1>
    python3 xsec.py x <x> <z0> <z1> <y0> <y1>
    python3 xsec.py y <y> <x0> <x1> <z0> <z1>
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")

FAM = [("prismarine", "P"), ("sandstone", "s"), ("deepslate", "D"), ("granite", "G"),
       ("diorite", "I"), ("limestone", "L"), ("blackstone", "B"), ("sheet_metal", "M"),
       ("concrete", "C"), ("stone_brick", "b"), ("smooth_stone", "o"), ("basalt", "z"),
       ("tuff", "u"), ("obsidian", "O"), ("quartz", "Q"), ("iron_plate", "R"),
       ("log", "w"), ("planks", "w"), ("wood", "w"), ("leaves", "v"), ("glass", "g"),
       ("bars", "B"), ("fence", "f"), ("wall$", "W"), ("track", "t"), ("lava", "!"),
       ("water", "~"), ("dirt", "d"), ("grass", "v"), ("stone", "o"), ("cobble", "o"),
       ("andesite", "A")]
LIGHT = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "sea_lantern",
         "illuminator", "sconce", "lamp")


def ch(name):
    s = short(name).split(":")[-1]
    if any(l in s for l in LIGHT):
        return "*"
    for k, c in FAM:
        if k.endswith("$"):
            if s == k[:-1] or s.startswith(k[:-1] + "_"):
                return c
        elif k in s:
            return c
    return "#"


def main():
    axis, fixed = sys.argv[1], int(sys.argv[2])
    a0, a1, b0, b1 = (int(x) for x in sys.argv[3:7])
    if axis == "z":
        x0, x1, y0, y1 = a0, a1, b0, b1
        blocks = read_box(REGION, x0, x1, fixed, fixed, y0, y1)
        print(f"# cross-section z={fixed}, x {x0}..{x1}, y {y0}..{y1}")
        for y in range(y1, y0 - 1, -1):
            row = "".join(ch(blocks[(x, y, fixed)]) if (x, y, fixed) in blocks else "."
                          for x in range(x0, x1 + 1))
            print(f"  y{y:5d} {row}")
        print("        " + "".join("|" if x % 8 == 0 else " " for x in range(x0, x1 + 1)))
        print("        " + "".join(str(abs(x) // 8 % 10) if x % 8 == 0 else " "
                                   for x in range(x0, x1 + 1)))
    elif axis == "x":
        z0, z1, y0, y1 = a0, a1, b0, b1
        blocks = read_box(REGION, fixed, fixed, z0, z1, y0, y1)
        print(f"# cross-section x={fixed}, z {z0}..{z1}, y {y0}..{y1}")
        for y in range(y1, y0 - 1, -1):
            row = "".join(ch(blocks[(fixed, y, z)]) if (fixed, y, z) in blocks else "."
                          for z in range(z0, z1 + 1))
            print(f"  y{y:5d} {row}")
        print("        " + "".join("|" if z % 8 == 0 else " " for z in range(z0, z1 + 1)))
        print("        " + "".join(str(abs(z) // 8 % 10) if z % 8 == 0 else " "
                                   for z in range(z0, z1 + 1)))
    else:
        x0, x1, z0, z1 = a0, a1, b0, b1
        blocks = read_box(REGION, x0, x1, z0, z1, fixed, fixed)
        print(f"# slice y={fixed}, x {x0}..{x1}, z {z0}..{z1}")
        print("        " + "".join("|" if x % 8 == 0 else " " for x in range(x0, x1 + 1)))
        for z in range(z0, z1 + 1):
            row = "".join(ch(blocks[(x, fixed, z)]) if (x, fixed, z) in blocks else "."
                          for x in range(x0, x1 + 1))
            print(f"  z{z:5d} {row}")


if __name__ == "__main__":
    main()
