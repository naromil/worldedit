"""qckit_sample.py — a sample QC town quarter built only from qckit templates.

A market square (one 2x2 plaza) under a guild hall, a shop arcade, a tower house and an academy; a
clock tower and houses along a garden walk; an office block and a warehouse on the kerb-lane loop.

    python3 builds/qckit_sample.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qckit_sample.py   # render-only twin -> vision/out/ (stand-ins)
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))

from qckit import Plan                                          # noqa: E402

NAME = "qckit_sample"

LAYOUT = """
    #############
    #GGG#SSS#T#J#
    #GGG#SSS#T#J#
    #=====++=~~~#
    #OO#PP++Q~KK#
    #OO#PPPPQ~KK#
    #########~###
    #WWW#AA#M~LL#
    #WWW#AA#M~LL#
    #############
"""

HEIGHTS = """
    .............
    .222.212.5.3.
    .222.222.5.2.
    .............
    .44.22..2.33.
    .43.22222.21.
    .............
    .111.33.2.22.
    .111.32.3.21.
    .............
"""


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 0, 0))
    p.map(LAYOUT)
    p.road("#", "kerb_lane")
    p.road("=", "promenade")
    p.road("+", "plaza")
    p.road("~", "garden_walk")
    p.building("G", "hall", "othplein_stone", storeys=HEIGHTS)
    p.building("S", "shop", "othplein_stone", storeys=HEIGHTS)
    p.building("T", "tower", "othplein_stone", storeys=HEIGHTS)
    for ch in "JKLM":
        p.building(ch, "house", "othplein_stone", storeys=HEIGHTS)
    p.building("P", "shop", "academy", storeys=HEIGHTS)
    p.building("Q", "tower", "othplein_stone", storeys=HEIGHTS)
    p.building("O", "office", "othplein_industrial", storeys=HEIGHTS)
    p.building("W", "warehouse", "othplein_industrial", storeys=HEIGHTS)
    p.building("A", "academy", "academy", storeys=HEIGHTS)
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    return plan().schem_build(render=os.environ.get("QC_RENDER") == "1")


def main():
    p = plan().report()
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
