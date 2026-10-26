"""Final grouping: empty cells -> buildings, with a coarse material family per cell."""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from buildings import Cell  # noqa

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126
I0, I1 = (X0 - LAT[0]) // 8, (X1 - LAT[0]) // 8
K0, K1 = (Z0 - LAT[2]) // 8, (Z1 - LAT[2]) // 8
J0, J1 = (Y0 - LAT[1]) // 8, (Y1 - LAT[1]) // 8

COARSE = [("prismarine", "prismarine"), ("sandstone", "sandstone"), ("deepslate", "deepslate"),
          ("granite", "granite"), ("diorite", "diorite"), ("limestone", "limestone"),
          ("concrete", "concrete"), ("sheet_metal", "metal"), ("plating_block", "metal"),
          ("industrial_iron", "metal"), ("iron", "metal"), ("stone_brick", "stone_brick"),
          ("smooth_stone", "stone"), ("obsidian", "obsidian"), ("blackstone", "blackstone"),
          ("basalt", "basalt"), ("tuff", "tuff"), ("spruce", "wood"), ("plank", "wood"),
          ("log", "wood"), ("stone_path", "paving"), ("stone_crushed", "paving"),
          ("stone_small_bricks", "paving"), ("cobblestone_brick", "paving"),
          ("cobblestone_small", "paving"), ("connecting", "paving"), ("asphalt", "paving"),
          ("quartz", "quartz")]


def coarse(name):
    if not name:
        return "none"
    b = short(name).split(":")[-1]
    for k, v in COARSE:
        if k in b:
            return v
    return "other"


def main():
    cells = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    cells[(i, j, k)] = c
    empty = [c for c in cells.values() if c.fb >= 40 and c.cb >= 40 and not c.ic]
    emptyset = {(c.i, c.j, c.k) for c in empty}

    def fam(c):
        return coarse(c.fmat)

    seen, buildings = set(), []
    for c in sorted(empty, key=lambda c: (c.j, c.k, c.i)):
        if (c.i, c.j, c.k) in seen:
            continue
        comp, stack = [], [(c.i, c.j, c.k)]
        seen.add((c.i, c.j, c.k))
        while stack:
            cur = stack.pop()
            comp.append(cur)
            ci, cj, ck = cur
            for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dj in (-2, -1, 0, 1, 2):
                    nb = (ci + di, cj + dj, ck + dk)
                    if nb in emptyset and nb not in seen and fam(cells[nb]) == fam(cells[cur]):
                        seen.add(nb)
                        stack.append(nb)
        buildings.append(sorted(comp))

    buildings.sort(key=lambda comp: (-len(comp), comp[0]))
    print(f"# empty cells {len(empty)}   groups {len(buildings)}\n")
    out = []
    for n, comp in enumerate(buildings, 1):
        cs = [cells[t] for t in comp]
        isets = sorted({c.i for c in cs})
        ksets = sorted({c.k for c in cs})
        jjs = sorted({c.j for c in cs})
        fm = collections.Counter(coarse(c.fmat) for c in cs)
        wm = collections.Counter(coarse(c.wmat(s)) for c in cs for s, _a, _b in
                                 (("N", 0, 0), ("E", 0, 0), ("S", 0, 0), ("W", 0, 0))
                                 if c.band[s][0] >= 8 and c.wmat(s))
        print(f"### G{n}: {len(cs)} cells | x {8*min(isets)}..{8*max(isets)+8} "
              f"z {8*min(ksets)}..{8*max(ksets)+8} | floors "
              f"{[6+8*j for j in jjs]} | footprint {len(isets)}x{len(ksets)} cells | fams "
              f"{dict(fm)} | walls {dict(wm)}")
        for c in sorted(cs, key=lambda c: (c.j, c.k, c.i)):
            bay = isets.index(c.i) + 1
            row = ksets.index(c.k) + 1
            sides = " ".join((("W" if c.band[s][0] >= 8 else "o")) +
                             (str(c.band[s][1]) if c.band[s][1] else "") +
                             (f"/{coarse(c.wmat(s))}" if c.band[s][0] >= 8 and c.wmat(s) else "")
                             for s, _a, _b in (("N", 0, 0), ("E", 0, 0), ("S", 0, 0), ("W", 0, 0)))
            print(f"    y{c.y:4d} w{c.y+1:4d} b{bay}r{row} i{c.i}k{c.k} "
                  f"x{8*c.i:5d} z{8*c.k:5d} [{sides}] f={c.fmat} c={c.cmat} "
                  f"decor={sum(c.decor.values())} lights={sum(c.lights.values())}")
        print()
        for c in cs:
            out.append(dict(g=n, y=c.y, walk=c.y + 1, i=c.i, j=c.j, k=c.k, x=8 * c.i, z=8 * c.k,
                            bay=isets.index(c.i) + 1, row=ksets.index(c.k) + 1,
                            fmat=c.fmat, cmat=c.cmat, fam=coarse(c.fmat)))
    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/groups.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
