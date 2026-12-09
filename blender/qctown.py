#!/usr/bin/env python3
"""qctown.py — one growing town for the QC Shorts (SHORTS_IDEAS #10) and the lots of the
next-build vote (#12).

    python3 blender/qctown.py blender/town.json                # the layout, lot by lot
    python3 blender/qctown.py blender/town.json --upto qc_rail_terminus

A town plan (`town.json`) lists the builds in the order they were published:

    {"name": "Quarterton", "gap": 16, "lots": ["cape_haven_qc_market_row", ...]}

Each Short is one lot. Lots are placed in that order, each at the free spot nearest the town's
middle that keeps `gap` blocks from every earlier lot, so a lot never moves once it is placed:
adding builds only adds lots. The video of lot N shows lots 1..N-1 standing round it in the
finale's pull-back ("building N of the town"), and the vote's two candidates as ghosts on the
next two free spots.

A lot filmed with `--tint regions` (batch 8) is listed in the plan's `"tinted"` too, and the
town then shows its `<name>_tinted.schem` twin, as in its own Short and as pasted in game
(`source`). A twin alone is not enough: a review clip may have written one for a lot that was
published plain.

Positions are Minecraft (x, z) of a lot's footprint's min corner; every build sits on y = its
own lowest block, so all grounds line up.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import qcsplit                                                      # noqa: E402

STEP = 4                    # blocks between candidate spots
CELL = qcsplit.PITCH        # one QC cell, for the ghosts' massing


def load(path):
    with open(path) as f:
        plan = json.load(f)
    plan.setdefault("gap", 20)
    plan.setdefault("name", "the town")
    plan.setdefault("tinted", [])
    return plan


def source(plan, name, schem_dir):
    """-> the schematic a lot is loaded from: `<name>_tinted` when the plan lists it as filmed
    tinted and the twin is in schem_dir, else `name`. -> (source, note): note says why a listed
    lot falls back to its plain blocks (None otherwise)."""
    if name not in plan.get("tinted", ()):
        return name, None
    twin = name + "_tinted"
    if os.path.exists(os.path.join(schem_dir, twin + ".schem")):
        return twin, None
    return name, f"{name} is listed as tinted but {twin}.schem is missing: shown plain"


def footprint(blocks):
    """-> (min x, min z, size x, size z, min y, height) of a build's blocks."""
    a = np.asarray(list(blocks.keys()) if isinstance(blocks, dict) else blocks)
    lo, hi = a.min(axis=0), a.max(axis=0)
    return int(lo[0]), int(lo[2]), int(hi[0] - lo[0] + 1), int(hi[2] - lo[2] + 1), int(lo[1]), int(hi[1] - lo[1] + 1)


def place(sizes, gap, near=None, fixed=()):
    """sizes: [(sx, sz)] in lot order -> [(x, z)] min corners. The first lot is centred on 0;
    each later one takes the free spot whose centre is nearest 0 (or `near`), ties broken by
    angle, so the layout is the same every run and earlier lots never move. fixed: lots already
    placed ([(x, z), (sx, sz)]) to keep clear of."""
    out = [p for p, _ in fixed]
    sizes = [s for _, s in fixed] + list(sizes)
    ax0, az0 = near if near is not None else (0.0, 0.0)
    for sx, sz in sizes[len(out):]:
        if not out:
            out.append((-(sx // 2), -(sz // 2)))
            continue
        best = None
        reach = max(max(abs(x) + a, abs(z) + b) for (x, z), (a, b) in zip(out, sizes)) + max(sx, sz) + gap + STEP
        for x in range(-reach, reach + 1, STEP):
            for z in range(-reach, reach + 1, STEP):
                if any(x < ox + ax + gap and ox < x + sx + gap and z < oz + az + gap and oz < z + sz + gap
                       for (ox, oz), (ax, az) in zip(out, sizes)):
                    continue
                cx, cz = x + sx / 2 - ax0, z + sz / 2 - az0
                key = (round(math.hypot(cx, cz), 3), round(math.atan2(cz, cx), 3))
                if best is None or key < best[0]:
                    best = (key, (x, z))
        out.append(best[1])
    return out[len(fixed):]


def ghost_size(shape):
    """'2x2x6' (cells across x, z, up) -> blocks (sx, sz, h)."""
    a, b, c = (int(v) for v in shape.lower().split("x"))
    return a * CELL, b * CELL, c * CELL


def layout(plan, current, current_blocks, load_blocks, ghosts=()):
    """-> dict for one Short: the current build's lot number, its neighbours' blocks moved into
    the current build's coordinates, and the ghost lots' cell boxes (Minecraft coordinates).

    plan: load(); current: the build's name (must be in the plan's lots, or it is appended as the
    next lot); load_blocks(name) -> {pos: state}; ghosts: shapes ('2x2x6') of vote candidates,
    placed on the next free spots after the current lot."""
    lots = list(plan["lots"])
    if current not in lots:
        lots.append(current)
    n = lots.index(current)
    prints, blocks_of = [], {}
    for name in lots[:n + 1]:
        b = current_blocks if name == current else load_blocks(name)
        blocks_of[name] = b
        prints.append(footprint(b))
    gs = [ghost_size(s) for s in ghosts]
    pos = place([(p[2], p[3]) for p in prints], plan["gap"])
    # the candidates go next door: the free spots nearest this lot (not the town's middle)
    here = (pos[n][0] + prints[n][2] / 2, pos[n][1] + prints[n][3] / 2)
    pos += place([(g[0], g[1]) for g in gs], plan["gap"], near=here,
                 fixed=[(q, (p[2], p[3])) for q, p in zip(pos, prints)])
    cx, cz, _, _, cy, _ = prints[n]
    ox, oz = pos[n]
    neighbours = []
    for k, name in enumerate(lots[:n]):
        x0, z0, sx, sz, y0, h = prints[k]
        dx, dz, dy = pos[k][0] - ox + cx - x0, pos[k][1] - oz + cz - z0, cy - y0
        moved = {(p[0] + dx, p[1] + dy, p[2] + dz): s for p, s in blocks_of[name].items()}
        neighbours.append(dict(name=name, blocks=moved, height=h,
                               centre=(pos[k][0] - ox + cx + sx / 2, pos[k][1] - oz + cz + sz / 2)))
    ghost_lots = []
    for g, (gx, gz) in zip(gs, pos[n + 1:]):
        sx, sz, h = g
        x0, z0 = gx - ox + cx, gz - oz + cz
        cells = [((x0 + i * CELL, cy + k * CELL, z0 + j * CELL), (x0 + (i + 1) * CELL, cy + (k + 1) * CELL,
                                                                  z0 + (j + 1) * CELL))
                 for i in range(sx // CELL) for j in range(sz // CELL) for k in range(h // CELL)]
        ghost_lots.append(dict(lo=(x0, cy, z0), hi=(x0 + sx, cy + h, z0 + sz), cells=cells))
    return dict(name=plan["name"], number=n + 1, neighbours=neighbours, ghosts=ghost_lots)


def main(argv=None):
    import qcfilm
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--upto", help="lay out up to this build (default: all lots)")
    args = ap.parse_args(argv)
    plan = load(args.plan)
    lots = plan["lots"]
    upto = lots.index(args.upto) + 1 if args.upto else len(lots)
    prints = []
    for name in lots[:upto]:
        prints.append(footprint(qcfilm.load_blocks(name, "build")[1]))
    pos = place([(p[2], p[3]) for p in prints], plan["gap"])
    print(f"{plan['name']}: {upto} lots, gap {plan['gap']}")
    for k, (name, p, (x, z)) in enumerate(zip(lots, prints, pos), 1):
        print(f"  {k:2d} {name:34s} at x {x:5d} z {z:5d}  {p[2]}x{p[3]}, {p[5]} high")
    xs = [x for x, _ in pos] + [x + p[2] for (x, _), p in zip(pos, prints)]
    zs = [z for _, z in pos] + [z + p[3] for (_, z), p in zip(pos, prints)]
    print(f"  town: {max(xs) - min(xs)} x {max(zs) - min(zs)} blocks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
