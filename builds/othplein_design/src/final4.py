"""Extended scan: every UNFURNISHED cell in above-ground Othplein.

A cell is unfurnished when its free interior (local 1..7) holds **no furniture-class block**.
Shell, structure, weather and light do not count as furnishing (that is what the builder's own
layout looks like), so this set is larger than "not one block inside":

  shell / not-furnishing  : *_wall, fence, bars, railing, girder, catwalk, guard_rail, pane,
                            glass, chain, track, ladder, carpet, slab, stairs, trapdoor, door,
                            window, sconce, chiseled_*, snow, pressure plate, button, lever
  light / not-furnishing  : lantern, torch, candle, froglight, glowstone, *_light, lamp,
                            illuminator, sea_lantern, magma, fire
  everything else         : furniture  (chests, barrels, benches, desks, machines, storage,
                            plants, water, machines of any mod, signs, item frames, ...)

Stair flights are reported separately, not as rooms: a cell whose interior holds >= 16 stairs or
stairs at >= 3 distinct heights is a stair bay.

    python3 final4.py summary       # counts per stack
    python3 final4.py cells         # every cell, one line each
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from buildings import Cell, base  # noqa
from qcsurvey import read_box, short  # noqa

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
blocks = read_box(SCRATCH, -204, -76, 244, 372, 62, 126)
I0, I1, K0, K1 = -26, -9, 30, 47
J0, J1 = 7, 15
SIDES = ("N", "E", "S", "W")

SHELL = ("_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail", "pane",
         "chain", "track", "ladder", "carpet", "_slab", "_stairs", "_trapdoor", "_door",
         "_window", "sconce", "chiseled_", "snow", "_pressure_plate", "_button", "_lever",
         "glass")
LIGHT = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp",
         "illuminator", "sea_lantern", "magma", "fire")
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves")
TERRAIN = {"dirt", "grass_block", "water", "farmland", "sand", "gravel", "snow", "stone",
           "andesite", "deepslate", "granite", "diorite", "tuff", "bedrock", "cobblestone",
           "moss_block", "podzol", "mycelium", "clay", "grass", "snow_block"}


def is_shellish(n):
    b = base(n)
    return any(k in b for k in SHELL + LIGHT)


def run():
    cells = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    cells[(i, j, k)] = c
    out = []
    for (i, j, k), c in cells.items():
        if c.fb < 40 or c.cb < 40:
            continue
        furn = {n: v for n, v in c.ic.items() if not is_shellish(n)}
        stair_y = {y for x in range(1, 8) for y in range(1, 8) for z in range(1, 8)
                   if (b := blocks.get((8 * i + x, 6 + 8 * j + y, 8 * k + z)))
                   and "_stairs" in base(b)}
        stairs = sum(v for n, v in c.ic.items() if "_stairs" in base(n))
        stairbay = stairs >= 16 or len(stair_y) >= 3
        walls = sum(1 for s in SIDES if c.band[s][0] >= 8)
        door = {s: c.band[s][1] for s in SIDES if 0 < c.band[s][1] < 7}
        f = c.fmat or ""
        out.append(dict(
            i=i, j=j, k=k, y=c.y, walk=c.y + 1, x=8 * i, z=8 * k,
            fmat=base(f), cmat=base(c.cmat or ""),
            fb=c.fb, cb=c.cb, n_blocks=sum(c.ic.values()),
            blocks=dict(sorted(c.ic.items(), key=lambda t: -t[1])[:5]),
            furn=dict(sorted(furn.items(), key=lambda t: -t[1])[:5]),
            n_furn=sum(furn.values()), stairs=stairs, stairbay=stairbay,
            walls=walls, door=door, paved=any(p in f for p in PAVING),
            sides={s: (c.band[s][0], c.band[s][1],
                       base(c.wmat(s)) if c.wmat(s) else None) for s in SIDES},
        ))
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "summary"
    rows = run()
    unf = [r for r in rows if r["n_furn"] == 0 and not r["stairbay"]]
    print(f"# cells with floor+ceiling: {len(rows)}")
    print(f"# UNFURNISHED (no furniture-class block, stair bays excluded): {len(unf)}")
    print(f"#   of which bare (0 interior blocks): {sum(1 for r in unf if r['n_blocks'] == 0)}")
    print(f"#   shell-only (1..20 interior blocks): "
          f"{sum(1 for r in unf if 0 < r['n_blocks'] <= 20)}")
    print(f"#   more than 20 shell blocks: {sum(1 for r in unf if r['n_blocks'] > 20)}")
    print(f"# stair bays (excluded): {sum(1 for r in rows if r['stairbay'])}")
    print(f"# paved-floor cells among unfurnished: {sum(1 for r in unf if r['paved'])}")
    print(f"# unfurnished walled on 0/1/2/3/4 sides: "
          + "/".join(str(sum(1 for r in unf if r['walls'] == n)) for n in (0, 1, 2, 3, 4)))
    lv = collections.Counter(r["walk"] for r in unf)
    print("# per walk level: " + ", ".join(f"y{w}:{lv[w]}" for w in sorted(lv)))
    json.dump(rows, open(os.path.join(SCRATCH, "unfurnished.json"), "w"), indent=1)
    if mode == "cells":
        for r in sorted(unf, key=lambda r: (r["walk"], r["k"], r["i"])):
            print(f"y{r['walk']:4d} i{r['i']}k{r['k']} x{r['x']:5d} z{r['z']:5d} "
                  f"walls{r['walls']} f={r['fmat']} in={r['blocks']}")


if __name__ == "__main__":
    main()
