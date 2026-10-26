"""Reachability of the 143 empty cells: can you walk into each one from the city?

Per storey, build a graph over the lattice cells, with an edge between two neighbours when
the shared 7x3 walking-level band has any free run (a door, a slot, or a fully open side —
`solids == 0`). Then, per empty cell, report the size of its component, whether the
component holds a paved (street) cell, and whether it holds furnished rooms.
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
sys.path.insert(0, os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src"))
from buildings import Cell, base, PAVING  # noqa
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
blocks = read_box(REGION, -204, -76, 244, 372, 62, 126)
I0, I1, K0, K1 = -26, -9, 30, 47
J0, J1 = 7, 15

SHELLY = ("_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail", "pane",
          "glass", "chain", "track", "ladder", "carpet", "_slab", "_stairs", "_trapdoor",
          "_door", "_window", "sconce", "shaft", "_sign")
LIGHTY = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp",
          "illuminator", "sea_lantern", "magma", "fire")


def main():
    cells = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    cells[(i, j, k)] = c
    empty = {key for key, c in cells.items() if c.fb >= 40 and c.cb >= 40 and not c.ic}
    print(f"# cells {len(cells)}  empty {len(empty)}")

    def open_between(a, b, s):
        """is the plane between a and b on side s of a passable?"""
        return a.band[s][1] >= 1

    def paved(c):
        f = c.fmat
        return bool(f and any(p in base(f) for p in PAVING))

    def furniture(c):
        return sum(v for n, v in c.ic.items()
                   if not any(x in base(n) for x in SHELLY + LIGHTY))

    comp = {}
    rows = []
    for j in range(J0, J1 + 1):
        # union-find over the storey
        par = {}

        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x

        def union(x, y):
            rx, ry = find(x), find(y)
            if rx != ry:
                par[rx] = ry

        for (i, jj, k) in cells:
            if jj == j:
                par[(i, k)] = (i, k)
        for (i, k) in list(par):
            a = cells[(i, j, k)]
            for s, di, dk in (("E", 1, 0), ("S", 0, 1)):
                nb = (i + di, j, k + dk)
                if (nb[0], nb[2]) in par and open_between(a, cells[nb], s):
                    union((i, k), (nb[0], nb[2]))
        groups = collections.defaultdict(list)
        for node in par:
            groups[find(node)].append(node)
        for root, members in groups.items():
            street = any(paved(cells[(i, j, k)]) for (i, k) in members)
            nfun = sum(1 for (i, k) in members if furniture(cells[(i, j, k)]) > 0)
            for (i, k) in members:
                if (i, j, k) in empty:
                    comp[(i, j, k)] = (len(members), street, nfun)
    iso = [c for c, (n, st, nf) in comp.items() if n == 1]
    nostreet = [c for c, (n, st, nf) in comp.items() if not st]
    nofun = [c for c, (n, st, nf) in comp.items() if nf == 0]
    print(f"# empty cells with a component entry {len(comp)}")
    print(f"# alone in their storey component: {len(iso)}  -> {sorted(iso)[:12]}")
    print(f"# components with no paved/street cell: {len(nostreet)} -> {sorted(nostreet)[:12]}")
    print(f"# components with no furnished room: {len(nofun)} -> {sorted(nofun)[:12]}")
    small = sorted((v[0], c) for c, v in comp.items())[:10]
    print("# smallest components:", [(n, c) for n, c in small])
    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/reach.json"), "w") as fh:
        json.dump({f"{i},{j},{k}": v for (i, j, k), v in comp.items()}, fh)


if __name__ == "__main__":
    main()
