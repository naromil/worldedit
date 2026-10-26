"""Write the empty-room identification report for above-ground Othplein.

Reads the group/bay/row table (groups.json) and the world (region copy), then emits a
markdown report: every empty cell named by relative position and block, its measured
enclosure on all four sides, what its neighbours are, and the purpose guess.
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126
blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)

TERRAIN = {"dirt", "grass_block", "water", "farmland", "sand", "gravel", "snow", "stone",
           "andesite", "deepslate", "granite", "diorite", "tuff", "bedrock", "cobblestone",
           "moss_block", "podzol", "mycelium", "clay", "grass", "snow_block"}
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves")
SHELLY = ("_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail", "pane",
          "glass", "chain", "track", "ladder", "carpet", "_slab", "_stairs", "_trapdoor",
          "_door", "_window", "sconce", "shaft", "_sign")
LIGHTY = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp",
          "illuminator", "sea_lantern", "magma", "fire")


def at(i, j, k, x, y, z):
    return blocks.get((LAT[0] + 8 * i + x, LAT[1] + 8 * j + y, LAT[2] + 8 * k + z))


def base(n):
    return short(n).split(":")[-1] if n else ""


def interior(i, j, k):
    c = collections.Counter()
    for x in range(1, 8):
        for y in range(1, 8):
            for z in range(1, 8):
                b = at(i, j, k, x, y, z)
                if b:
                    c[short(b)] += 1
    return c


def floor_mat(i, j, k):
    c = collections.Counter()
    for x in range(9):
        for z in range(9):
            b = at(i, j, k, x, 0, z)
            if b and base(b) not in TERRAIN:
                c[short(b)] += 1
    return c


def role(i, j, k):
    """One short phrase for what a neighbour cell holds."""
    ic = interior(i, j, k)
    if ic:
        fur = [n for n, _v in ic.most_common() if not any(s in base(n) for s in SHELLY + LIGHTY)]
        if fur:
            return "furnished:" + ",".join(base(n) for n in fur[:2])
    fm = floor_mat(i, j, k)
    if fm:
        f = base(fm.most_common(1)[0][0])
        if any(p in f for p in PAVING):
            return "paved/street"
        return "bare:" + f
    return "none"


def side_txt(sd):
    if not sd or sd["solids"] == 0:
        return "open"
    run = sd["run"]
    mat = base(sd["mat"]) if sd["mat"] else "?"
    if run >= 7:
        return "open"
    if run == 0:
        return f"wall {mat}"
    if run == 1:
        return f"wall {mat}, slot 1"
    return f"wall {mat}, door {run}"


def main():
    groups = json.load(open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/groups.json")))
    inv = {(r["i"], r["j"], r["k"]): r
           for r in json.load(open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/inventory.json")))}
    for r in groups:
        r["sides"] = inv[(r["i"], r["j"], r["k"])]["sides"]
    byg = collections.defaultdict(list)
    for r in groups:
        byg[r["g"]].append(r)

    order = sorted(byg, key=lambda g: -len(byg[g]))
    out = []
    for g in order:
        rs = byg[g]
        isets = sorted({r["i"] for r in rs})
        ksets = sorted({r["k"] for r in rs})
        levels = sorted({r["y"] for r in rs})
        x0, x1 = 8 * min(r["i"] for r in rs), 8 * max(r["i"] for r in rs) + 8
        z0, z1 = 8 * min(r["k"] for r in rs), 8 * max(r["k"] for r in rs) + 8
        fmat = collections.Counter(base(r["fmat"]) for r in rs)
        paved = sum(1 for r in rs if any(p in base(r["fmat"] or "") for p in PAVING))
        out.append(f"\n### G{g} — {len(rs)} cells, footprint x {x0}..{x1} z {z0}..{z1} "
                   f"({len(isets)} bays x {len(ksets)} rows), floors "
                   f"{', '.join('y' + str(y) for y in levels)}"
                   + (f"  ·  paving-floor cells {paved}" if paved else ""))
        out.append(f"\nfloor material: {dict(fmat.most_common(3))}\n")
        out.append("| # | bay | row | walk | cell origin (x, z) | floor / ceiling | walls at walking "
                   "height (N E S W) | interior | around |")
        out.append("|---|---|---|---|---|---|---|---|---|")
        for r in sorted(rs, key=lambda r: (r["y"], r["k"], r["i"])):
            sd = r["sides"]
            top = at(r["i"], r["j"], r["k"], 0, 0, 0)
            hall = at(r["i"], r["j"], r["k"], 0, 8, 0)
            cen = at(r["i"], r["j"], r["k"], 4, 4, 4)
            nb = []
            for s, di, dk in (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0)):
                if sd[s]["solids"] and sd[s]["run"] <= 4:
                    nb.append(f"{s}:{role(r['i'] + di, r['j'], r['k'] + dk)}")
            around = " ".join(nb) if nb else "—"
            out.append(
                f"| {r['bay']}.{r['row']} | {r['bay']} | {r['row']} | {r['walk']} | "
                f"{r['x']}, {r['z']} | {base(r['fmat'])} / {base(r['cmat'])} | "
                f"{side_txt(sd['N'])} · {side_txt(sd['E'])} · {side_txt(sd['S'])} · "
                f"{side_txt(sd['W'])} | empty | {around} |")
    open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/tables.md"), "w").write(
        "\n".join(out))
    print("\n".join(out)[:3000])


if __name__ == "__main__":
    main()
