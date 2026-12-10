"""trial_template_pieces.py — the plain templates with their own facade pieces (#150), not a
Shorts build.

    #############
    #HHH#AAA#OOO#     each a run of three units, two storeys, on an avenue:
    #############     H house  A academy  O office
    #WWW#TTT#CCC#     W warehouse  T tower  C chapel
    #############     L loft  K hall  Q qc_raw (blind on purpose, no pieces)
    #LLL#KKK#QQQ#
    #############

Before 2026-12-09 eight of these drew one facade on every face, so report() noted each
(QC Style Rules: "use varied facade pieces ... per storey, along a run and at the ends").
Now each has a ground storey of its own and end bays (building.TEMPLATE_PIECES); the builds
made before pin `Plan(..., pieces=False)`. Blocks are the planetarium's wing.

    python3 builds/trial_template_pieces.py      # build, check, report, write .schem + .nbt
    (cd vision && python3 vision.py build --script ../builds/trial_template_pieces.py --yaw SE)
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                                     # noqa: E402
from qc_planetarium import AVENUE, WING                                    # noqa: E402

NAME = "trial_template_pieces"
LAYOUT = """
    #############
    #HHH#AAA#OOO#
    #############
    #WWW#TTT#CCC#
    #############
    #LLL#KKK#QQQ#
    #############
"""
TEMPLATES = {"H": "house", "A": "academy", "O": "office", "W": "warehouse", "T": "tower",
             "C": "chapel", "L": "loft", "K": "hall", "Q": "qc_raw"}
NAMES = {ch: t.capitalize() for ch, t in TEMPLATES.items()} | {"#": "Avenue"}
BUILD_ORDER = list(TEMPLATES)


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=AVENUE)
    for ch, t in TEMPLATES.items():
        # qc_raw has no stairs (QCSimple), so one storey
        p.building(ch, t, blocks=WING, storeys=1 if t == "qc_raw" else 2)
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    return plan().schem_build(render=os.environ.get("QC_RENDER") == "1")


def main():
    p = plan().report()
    if p.problems:
        return 1
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
