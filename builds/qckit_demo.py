"""qckit_demo.py — every qckit building template and road style in one small district.

The layout is the whole design: one character per QC cell, a road style per road character,
a template + style + a few keywords per building character.

    python3 builds/qckit_demo.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qckit_demo.py   # render-only twin -> vision/out/ (stand-ins)
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))

from qckit import Plan                                          # noqa: E402

NAME = "qckit_demo"

LAYOUT = """
    ###########
    #HH#S#OO#T#
    #HH#S#OO#T#
    #=========#
    #W=AAA=QQQ#
    #W=AAA=QQQ#
    ###########
"""

HEIGHTS = """
    ...........
    .22.2.33.4.
    .21.2.33.4.
    ...........
    .1.121.111.
    .1.111.111.
    ...........
"""


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 0, 0))
    p.map(LAYOUT)
    p.road("#", "kerb_lane")
    p.road("=", "promenade")
    p.building("H", "house", "othplein_stone", storeys=HEIGHTS)
    p.building("S", "shop", "academy", storeys=HEIGHTS)
    p.building("O", "office", "othplein_industrial", storeys=HEIGHTS)
    p.building("T", "tower", "othplein_stone", storeys=HEIGHTS)
    p.building("W", "warehouse", "othplein_industrial", storeys=1)
    p.building("A", "academy", "academy", storeys=HEIGHTS)
    p.building("Q", "qc_raw", "qcsimple", storeys=1)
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
