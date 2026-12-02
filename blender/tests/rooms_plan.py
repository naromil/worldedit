"""A qckit hall with a hollow 3x3 middle (T60/T61), for the Shorts tests."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "quarterchunk"), os.path.join(ROOT, "builds"), ROOT]

from qckit import Plan                      # noqa: E402
import qc_planetarium as planetarium        # noqa: E402


def hollow_hall(**kw):
    """-> (plan, rooms): a 5x5 hall, 3 storeys, its middle 3x3 hollow, a road all round;
    rooms as qcsemantic.plan_owners gives them (plan coordinates, no offset)."""
    p = Plan("rooms")
    p.map("""
        #######
        #DDDDD#
        #DDDDD#
        #DDDDD#
        #DDDDD#
        #DDDDD#
        #######
    """)
    p.road("#", blocks=planetarium.AVENUE)
    p.building("D", "hall", blocks=dict(planetarium.DOME), storeys=3, doors=[(3, 5, "S")],
               hollow={(cx, cz): (0, 3) for cx in (2, 3, 4) for cz in (2, 3, 4)}, **kw)
    p = p.build()
    b = p.made["D"]
    rooms = [(b.L(v, 4, 0 if r == "floor" else 8, 4), r) for v, r in b.room_plane]
    return p, rooms
