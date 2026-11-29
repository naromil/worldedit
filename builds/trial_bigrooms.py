"""trial_bigrooms.py — a trial of qckit's two bigger-room options (T60), not a Shorts build.

    ###########
    #DDDDD#RRR#     D  the star hall: a 5 x 5 ring of units round a pillar-free room
    #DDDDD#RRR#        (`hollow`: the middle 3 x 3 has no unit at all for three storeys),
    #DDDDD#RRR#        with a two-storey lantern over the middle (`floorless` units standing
    #DDDDD#RRR#        on the beams round the opening)
    #DDDDD#RRR#     R  the reading hall: 3 x 5 units, the middle three cells `floorless` on
    ###########        storeys 2 and 3, so a three-storey nave with galleries round it
                    #  avenue

Blocks are the planetarium's (builds/qc_planetarium.py, batch 6), so the two halls can be
compared with the star hall built there with posts at every crossing.

    python3 builds/trial_bigrooms.py             # build, check, report, write .schem + .nbt
    (cd vision && python3 vision.py build --script ../builds/trial_bigrooms.py --yaw SE)
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                                     # noqa: E402
from qc_planetarium import AVENUE, COLUMNS, DECOR, DOME, WING              # noqa: E402

NAME = "trial_bigrooms"
NAMES = {"D": "Star hall", "R": "Reading hall", "#": "Avenue"}
BUILD_ORDER = ["D", "R"]

LAYOUT = """
    ###########
    #DDDDD#RRR#
    #DDDDD#RRR#
    #DDDDD#RRR#
    #DDDDD#RRR#
    #DDDDD#RRR#
    ###########
"""
HEIGHTS = """
    ...........
    .23332.333.
    .33333.333.
    .33533.333.
    .33333.333.
    .23332.333.
    ...........
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch)

# the star hall: no unit in the middle 3 x 3 for storeys 0-2 (one room 23 blocks high, no post
# inside it); the middle cell's lantern (storeys 3-4) has no floors, so it opens onto the room
HOLLOW = {(cx, cz): (0, 3) for cx in (2, 3, 4) for cz in (2, 3, 4)}
LANTERN = {(3, 3): (3, 5)}
# the reading hall: the middle column's storeys 1 and 2 have no floor -> a 3-storey nave
NAVE = {(8, cz): (1, 3) for cz in (2, 3, 4)}

STAR = dict(DOME, floor="minecraft:polished_deepslate")
READING = dict(WING)


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=AVENUE)
    p.building("D", "hall", blocks=STAR, storeys=STOREYS, roof="hip", piers="thick",
               partition="rooms", hollow=HOLLOW, floorless=LANTERN,
               doors=[(3, 5, "S"), (1, 3, "W")], door_width=3,
               facade_ground="arcade", facade="lancet", facade_top="oculus",
               portal=True, finish=COLUMNS["D"])
    p.building("R", "hall", blocks=READING, storeys=STOREYS, roof="hip", piers="2x2",
               floorless=NAVE, doors=[(8, 5, "S")], door_width=3,
               facade_ground="arcade", facade=["arched", "pilastered"], portal=True)
    p.decor(DECOR, density=0.6)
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
