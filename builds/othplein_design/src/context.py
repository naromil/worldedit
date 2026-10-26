"""For each group of empty cells: what the *same building* contains on the levels around
them (the furnished rooms), and what the immediate neighbours hold.

That is the context a purpose guess has to come from: an empty room beside a kitchen, a
dormitory, a classroom or a stair is a different room.
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from buildings import Cell  # noqa
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126
blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)
I0, I1 = (X0 - LAT[0]) // 8, (X1 - LAT[0]) // 8
K0, K1 = (Z0 - LAT[2]) // 8, (Z1 - LAT[2]) // 8
J0, J1 = (Y0 - LAT[1]) // 8, (Y1 - LAT[1]) // 8


def main():
    groups = json.load(open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/groups.json")))
    C = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    C[(i, j, k)] = c

    byg = collections.defaultdict(list)
    for r in groups:
        byg[r["g"]].append(r)
    for g in sorted(byg, key=lambda g: -len(byg[g])):
        rs = byg[g]
        i0, i1 = min(r["i"] for r in rs), max(r["i"] for r in rs)
        k0, k1 = min(r["k"] for r in rs), max(r["k"] for r in rs)
        j0, j1 = min(r["j"] for r in rs), max(r["j"] for r in rs)
        print(f"\n===== G{g}: {len(rs)} empty cells, footprint x {8*i0}..{8*i1+8} "
              f"z {8*k0}..{8*k1+8}, empty levels y {6+8*j0}..{6+8*j1}")
        print(f"      empty cells: " + " ".join(
            f"(i{r['i']},y{r['y']},k{r['k']})" for r in sorted(rs, key=lambda r: (r['j'], r['k'], r['i']))))
        # furnished cells in the same footprint and the two levels around it
        print("      same footprint, other rooms:")
        for j in range(max(J0, j0 - 1), min(J1, j1 + 1) + 1):
            for i in range(i0, i1 + 1):
                for k in range(k0, k1 + 1):
                    c = C.get((i, j, k))
                    if c is None or not c.ic:
                        continue
                    f = c.furniture.most_common(4)
                    d = c.decor.most_common(3)
                    print(f"        y{c.y} i{i}k{k}: {sum(c.furniture.values())}f "
                          + ",".join(f"{n}:{v}" for n, v in f)
                          + ("  |shell " + ",".join(f"{n}:{v}" for n, v in d) if d else "")
                          + f"  floor={c.fmat}")
        # neighbours just outside the footprint
        print("      just outside the footprint:")
        ring = set()
        for r in rs:
            i, j, k = r["i"], r["j"], r["k"]
            for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if i0 <= i + di <= i1 and k0 <= k + dk <= k1:
                    continue
                ring.add((i + di, j, k + dk))
        for (i, j, k) in sorted(ring, key=lambda t: (t[1], t[2], t[0])):
            c = C.get((i, j, k))
            if c is None or not c.ic:
                continue
            f = c.furniture.most_common(4)
            d = c.decor.most_common(3)
            print(f"        y{c.y} i{i}k{k}: {sum(c.furniture.values())}f "
                  + ",".join(f"{n}:{v}" for n, v in f)
                  + ("  |shell " + ",".join(f"{n}:{v}" for n, v in d) if d else "")
                  + f"  floor={c.fmat}")


if __name__ == "__main__":
    main()
