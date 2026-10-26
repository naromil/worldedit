"""Cell-level map: per walk level, each cell's dominant wall family and floor family.

    python3 fammap.py [walk levels...]

Two chars per cell: wall family, floor family.
  families: s=stone_brick/brick  g=granite  d=diorite  p=prismarine  n=sandstone
            l=deepslate  c=concrete  m=metal/iron/plating  w=wood  o=obsidian
            a=andesite  b=basalt  q=quartz  t=tuff  #=paving/stone path  .=open/none
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from buildings import Cell, base  # noqa

FAM = [("prismarine", "p"), ("sandstone", "n"), ("deepslate", "l"), ("granite", "g"),
       ("diorite", "d"), ("limestone", "e"), ("concrete", "c"), ("sheet_metal", "m"),
       ("plating", "m"), ("industrial_iron", "m"), ("iron_", "m"), ("stone_brick", "s"),
       ("brick", "s"), ("obsidian", "o"), ("basalt", "b"), ("quartz", "q"), ("tuff", "t"),
       ("andesite", "a"), ("spruce", "w"), ("dark_oak", "w"), ("plank", "w"), ("log", "w"),
       ("stone_path", "#"), ("stone_crushed", "#"), ("stone_squares", "#"), ("connecting", "#"),
       ("small_bricks", "#"), ("cobblestone", "#"), ("asphalt", "#"), ("smooth_stone", "s"),
       ("stone", "s"), ("glass", "."), ("water", "#")]


def fam(name):
    if not name:
        return "."
    b = base(name)
    for k, v in FAM:
        if k in b:
            return v
    return "?"


I0, I1, K0, K1 = -25, -10, 31, 46
SIDES = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}


def main():
    levels = [int(a) for a in sys.argv[1:]] or [63, 79, 95, 103, 111, 119]
    for walk in levels:
        j = (walk - 1 - 6) // 8
        print(f"\n=== walk y{walk} (j{j}) — wallfam/floorfam per cell; "
              f"x {8*I0}..{8*I1+8}, z {8*K0}..{8*K1+8}")
        hdr = "      " + "".join(f"{(8*i):>4d}" for i in range(I0, I1 + 1))
        print(hdr)
        for k in range(K0, K1 + 1):
            row = []
            for i in range(I0, I1 + 1):
                c = Cell(i, j, k)
                wm = collections.Counter()
                for s in SIDES:
                    if c.band[s][0] >= 8 and c.band[s][1] <= 4:
                        m = c.wmat(s)
                        if m:
                            wm[fam(m)] += 1
                w = wm.most_common(1)[0][0] if wm else "."
                f = fam(c.fmat)
                row.append(w + f)
            print(f"z{8*k:5d} " + " ".join(f" {r:2s}" for r in row))


if __name__ == "__main__":
    main()
