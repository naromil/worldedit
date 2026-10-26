"""roadscan.py — find and read the streets of one QC storey (read-only).

    cd ~/Tools/worldedit/quarterchunk   # or anywhere; QC_DIR is resolved for you
    python3 roadscan.py <region_dir> <x0> <x1> <z0> <z1> <floor_y> \
        [--lat ax ay az] [--png out.png] [--edge z=288] [--edge-y 0,1]

Prints, for one storey (floor_y .. floor_y+7):

  * a cell map — `S` = street (>= 40/81 paving-family blocks at local y0 and walled on at
    most two sides), `b` = a built cell with a paved floor, `B` = any other built cell,
    `.` = nothing. `qcanalyse.py roads` cannot do this: it keeps only cells with no block in
    any side plane, and a 1-cell street shares both long sides with buildings.
  * the paving, kerb-ring (y0 and y1) and light censuses over the street cells only.
  * with `--edge`, the run-length profile of one edge line — that is how the
    `pier x1 / kerb x7 repeating every 8` rule is read.
  * with `--png`, a colour-coded plan of the floor plane, the fastest way to see a district's
    street network before trusting any number.

`--lat` is the storey lattice residue (default `0 6 0`, the above-ground Othplein city);
pass the complex's own residue for a different one.
"""
from __future__ import annotations

import argparse
import collections
import os
import sys

QC = os.environ.get("QC_DIR", os.path.expanduser("~/Tools/worldedit/quarterchunk"))
sys.path.insert(0, QC)
from qcsurvey import read_box, short, is_light          # noqa: E402

PAVING = ("path", "paving", "tile", "asphalt", "road", "concrete", "gravel", "cobble",
          "small_bricks", "squares", "waves", "crushed", "plating", "catwalk",
          "smooth_stone", "prismarine", "deepslate_tiles")

COLOURS = {
    "path": (150, 150, 160), "waves": (110, 110, 125), "crushed": (95, 95, 105),
    "squares": (175, 175, 185), "small_bricks": (200, 195, 180),
    "cobble": (130, 125, 115), "tile": (165, 160, 150),
    "smooth_stone": (215, 215, 210), "white_concrete": (245, 245, 240),
    "gray_concrete": (140, 140, 140), "asphalt": (55, 55, 58),
    "sheet_metal": (120, 125, 135), "catwalk": (80, 85, 95),
    "stone_bricks": (190, 185, 175), "deepslate": (70, 70, 80),
    "prismarine": (90, 160, 160), "glass": (150, 220, 255), "water": (40, 90, 220),
    "lava": (255, 120, 20), "grass": (90, 160, 80), "leaves": (60, 120, 60),
    "log": (110, 80, 50), "planks": (170, 140, 95), "tuff": (150, 150, 130),
    "froglight": (230, 255, 180), "glowstone": (255, 220, 130), "lantern": (255, 230, 150),
    "track": (140, 120, 90), "bar": (170, 170, 170), "girder": (100, 100, 105),
}


def paved(state: str) -> bool:
    return any(k in short(state) for k in PAVING)


def colour(state: str):
    name = short(state)
    for key, rgb in COLOURS.items():
        if key in name:
            return rgb
    return (30, 30, 30)


def cell_report(blocks, ax, ay, az, args):
    """-> {(i, k): dict} for every cell of the storey, keyed off the lattice."""
    y0 = args.floor
    i0, i1 = (args.x0 - ax) // 8, (args.x1 - ax) // 8
    k0, k1 = (args.z0 - az) // 8, (args.z1 - az) // 8

    def at(i, k, x, y, z):
        return blocks.get((ax + 8 * i + x, y0 + y, az + 8 * k + z))

    out = {}
    for i in range(i0, i1 + 1):
        for k in range(k0, k1 + 1):
            floor = collections.Counter(short(at(i, k, x, 0, z))
                                        for x in range(9) for z in range(9)
                                        if at(i, k, x, 0, z))
            if not floor:
                out[(i, k)] = None
                continue
            pave = sum(n for m, n in floor.items() if paved(m))
            sides = {}
            for side in "NSWE":
                xs = range(1, 8) if side in "NS" else [0 if side == "W" else 8]
                zs = range(1, 8) if side in "WE" else [0 if side == "N" else 8]
                sides[side] = sum(1 for x in xs for z in zs for y in (1, 2, 3)
                                  if at(i, k, x, y, z))
            walled = sum(1 for n in sides.values() if n >= 12)
            kerb = collections.Counter()
            for x in range(9):
                for z in range(9):
                    if x in (0, 8) or z in (0, 8):
                        for y in (0, 1):
                            v = at(i, k, x, y, z)
                            if v:
                                kerb[(y, short(v))] += 1
            lights = collections.Counter()
            for x in range(9):
                for y in range(1, 8):
                    for z in range(9):
                        v = at(i, k, x, y, z)
                        if v and is_light(v):
                            lights[(x, y, z, short(v))] += 1
            out[(i, k)] = dict(floor=floor, paved=pave, walled=walled, sides=sides,
                               kerb=kerb, lights=lights,
                               ceil=sum(1 for x in range(9) for z in range(9)
                                        if at(i, k, x, 8, z)))
    return out, (i0, i1, k0, k1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("region")
    for name in ("x0", "x1", "z0", "z1"):
        ap.add_argument(name, type=int)
    ap.add_argument("floor", type=int)
    ap.add_argument("--lat", nargs=3, type=int, default=[0, 6, 0])
    ap.add_argument("--png")
    ap.add_argument("--edge", help="z=<n> or x=<n>")
    ap.add_argument("--edge-y", default="0,1")
    args = ap.parse_args(argv)
    ax, _, az = args.lat

    blocks = read_box(args.region, args.x0, args.x1, args.z0, args.z1,
                      args.floor, args.floor + 7)
    cells, (i0, i1, k0, k1) = cell_report(blocks, ax, args.lat[1], az, args)

    print(f"# floor {args.floor}  cells i {i0}..{i1}  k {k0}..{k1}")
    for i in range(i0, i1 + 1):
        row = ""
        for k in range(k0, k1 + 1):
            c = cells[(i, k)]
            row += "." if not c else ("S" if c["paved"] >= 40 and c["walled"] <= 2 else
                                      "b" if c["paved"] >= 40 else "B")
        print(f" i={i:3d} {row}")
    print(" legend: S street  b built+paved  B built  . nothing")

    pave, kerb, lights, n = collections.Counter(), collections.Counter(), collections.Counter(), 0
    for c in cells.values():
        if not c or c["paved"] < 40 or c["walled"] > 2:
            continue
        n += 1
        for m, v in c["floor"].items():
            pave[m] += v
        for key, v in c["kerb"].items():
            kerb[key] += v
        for key, v in c["lights"].items():
            lights[key] += v
    print(f"\nstreet cells: {n}")
    print(" paving:", dict(pave.most_common(15)))
    print(" kerb ring (y, block):", [((y, m), v) for (y, m), v in kerb.most_common(15)])
    print(" lights in street cells:", [(k, v) for k, v in lights.most_common(12)])
    print(" standing/lamp blocks on the paving: see the y1-x4 entries above — a road's light")
    print(" belongs in the kerb ring (y0) or the wall plane at walk+5/+6, never on the paving")

    if args.edge:
        axis, _, val = args.edge.partition("=")
        axis, fixed = axis.strip(), int(val)
        levels = [int(v) for v in args.edge_y.split(",")]
        lo, hi = (args.x0, args.x1) if axis == "z" else (args.z0, args.z1)
        for y in levels:
            print(f"\n-- edge {axis}={fixed}  y={args.floor + y}")
            prev, start, runs = object(), lo, []
            for a in range(lo, hi + 1):
                p = (a, args.floor + y, fixed) if axis == "z" else (fixed, args.floor + y, a)
                v = short(blocks[p]) if p in blocks else None
                if v != prev:
                    if a > lo:
                        runs.append((start, a - 1, prev))
                    start, prev = a, v
            runs.append((start, hi, prev))
            for a, b, v in runs:
                print(f"   {a:6d}..{b:6d} ({b - a + 1:3d})  {v}")

    if args.png:
        try:
            from PIL import Image
        except ImportError:
            print("\n(no PIL — skipping the plan PNG)")
            return 0
        w, h = args.x1 - args.x0 + 1, args.z1 - args.z0 + 1
        img = Image.new("RGB", (w, h))
        for x in range(w):
            for z in range(h):
                v = blocks.get((args.x0 + x, args.floor, args.z0 + z))
                img.putpixel((x, z), (12, 12, 16) if not v else colour(v))
        img = img.resize((w * 6, h * 6), Image.NEAREST)
        img.save(args.png)
        print(f"\nplan -> {args.png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
