"""qckit bigger rooms (T60): floorless units (a room 2+ storeys high, framework kept) and
hollow cells (no unit at all, so no post stands in the middle of a big room)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), os.path.join(TREE, "builds"), TREE]

from qckit import Plan                                              # noqa: E402
from qckit import probe                                             # noqa: E402
import qc_planetarium as planetarium                                # noqa: E402

STYLE = dict(planetarium.DOME)
FLOOR = STYLE["floor"]
FRAME = STYLE["frame"]
RAIL = STYLE["rail"]
MIDDLE = [(cx, cz) for cx in (2, 3, 4) for cz in (2, 3, 4)]


def hall(storeys=3, **kw):
    """A 5x5 open hall, three storeys, a road all round."""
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
    p.building("D", "hall", blocks=STYLE, storeys=storeys, doors=[(3, 5, "S")], **kw)
    return p.build()


def at(p, q):
    return p.blocks.get(q, "")


class Rooms(unittest.TestCase):
    def check_clean(self, p):
        self.assertEqual(p.problems, [])
        self.assertEqual(p.unreachable(p.made["D"]), [])

    def test_floorless_units_drop_the_floor_and_keep_the_framework(self):
        p = hall(floorless={c: (1, 3) for c in MIDDLE})
        self.check_clean(p)
        for y in (8, 16):                         # no floor between storeys in the middle
            self.assertNotIn(FLOOR, at(p, (28, y, 28)))
        self.assertIn(FLOOR, at(p, (28, 0, 28)))  # the room's floor and ceiling stay
        self.assertIn(FLOOR, at(p, (28, 24, 28)))
        self.assertIn(FLOOR, at(p, (12, 8, 12)))  # the ring keeps its floors
        for y in range(1, 24):                    # every post still stands
            self.assertIn("quartz", at(p, (24, y, 24)), y)
        self.assertIn(RAIL.split(":")[1], at(p, (16, 9, 28)))   # the gallery's rail

    def test_hollow_cells_leave_no_post_inside_the_room(self):
        p = hall(hollow={c: (0, 3) for c in MIDDLE})
        self.check_clean(p)
        b = p.made["D"]
        self.assertEqual(len(b.units), 16 * 3)
        self.assertEqual(len(b.voids), 9 * 3)
        for (x, z) in ((24, 24), (24, 32), (32, 24), (32, 32)):
            for y in range(1, 24):
                self.assertNotIn((x, y, z), p.blocks, (x, y, z))
            self.assertIn(FLOOR, at(p, (x, 0, z)))    # floor and ceiling run over the joints
            self.assertIn(FLOOR, at(p, (x, 24, z)))
        for y in range(1, 24):                    # the ring's inner posts stand
            self.assertIn("quartz", at(p, (16, y, 16)), y)
        self.assertIn(RAIL.split(":")[1], at(p, (16, 9, 28)))
        self.assertFalse(any(c[0] == "floating" for c in probe.checks(p)))

    def test_a_lantern_over_a_hollow_opens_onto_it_and_is_reached(self):
        st = {(cx, cz): 3 for cx in range(1, 6) for cz in range(1, 6)}
        st[(3, 3)] = 5
        p = hall(storeys=st, hollow={c: (0, 3) for c in MIDDLE},
                 floorless={(3, 3): (3, 5)})
        self.check_clean(p)
        for y in (24, 32):
            self.assertNotIn(FLOOR, at(p, (28, y, 28)))
        self.assertIn(FLOOR, at(p, (28, 40, 28)))    # the lantern's ceiling
        self.assertIn("quartz", at(p, (28, 24, 24)))  # the beams round the opening
        hang = STYLE["hang"].split(":")[1]
        self.assertNotIn(hang, at(p, (28, 23, 28)))   # nothing hangs from the open plane

    def test_a_hollow_open_to_the_outside_is_refused(self):
        with self.assertRaisesRegex(ValueError, "open to the"):
            hall(hollow={(3, 1): (0, 3)})

    def test_a_floorless_ground_unit_is_refused(self):
        with self.assertRaisesRegex(ValueError, "needs a unit or a hollow under it"):
            hall(floorless={(3, 3): (0, 1)})

    # -- the roof straight over a hollow (T61) ---------------------------------------------
    def test_a_hollow_opens_into_a_pitched_roof(self):
        p = hall(roof="hip", roof_rise=8, hollow={c: (0, 3) for c in MIDDLE}, hollow_top="roof")
        self.check_clean(p)
        for (x, z) in ((28, 28), (24, 24), (20, 28)):
            self.assertNotIn(FLOOR, at(p, (x, 24, z)), (x, z))   # no ceiling of its own
        self.assertIn("quartz", at(p, (16, 24, 28)))  # the ring's beam frames the opening
        self.assertIn(FLOOR, at(p, (12, 24, 12)))     # the ring keeps its own ceilings
        roof = min(y for y in range(24, 50) if (28, y, 28) in p.blocks
                   and "chain" not in at(p, (28, y, 28)))
        self.assertGreater(roof, 26)                  # the roof is the room's top
        self.assertIn("chain", at(p, (28, roof - 1, 28)))
        self.assertIn("lantern", at(p, (28, 23, 28)))  # where a ceiling light would hang
        self.assertFalse(any(c[0] == "floating" for c in probe.checks(p)))
        b = p.made["D"]
        self.assertEqual(sum(1 for _, k in b.room_plane if k == "ceiling"), 0)
        self.assertEqual(sum(1 for _, k in b.room_plane if k == "floor"), 9)

    def test_a_flat_roofs_deck_is_the_hollows_one_ceiling(self):
        p = hall(roof="flat", hollow={c: (0, 3) for c in MIDDLE}, hollow_top="roof")
        self.check_clean(p)
        deck = p.made["D"].m["deck"]
        for (x, z) in ((28, 28), (24, 24), (24, 28)):  # over the joints too
            self.assertEqual(at(p, (x, 24, z)), deck, (x, z))
        self.assertNotIn((28, 23, 28), {q for q, s in p.blocks.items() if "chain" in s})

    def test_hollow_top_per_cell_and_no_roof_keeps_the_ceiling(self):
        p = hall(roof="hip", hollow={c: (0, 3) for c in MIDDLE},
                 hollow_top={(3, 3): "roof"})
        self.check_clean(p)
        self.assertNotIn(FLOOR, at(p, (28, 24, 28)))
        self.assertIn(FLOOR, at(p, (20, 24, 20)))
        q = hall(roof="none", hollow={c: (0, 3) for c in MIDDLE}, hollow_top="roof")
        self.assertIn(FLOOR, at(q, (28, 24, 28)))
        with self.assertRaisesRegex(ValueError, "hollow_top"):
            hall(hollow={c: (0, 3) for c in MIDDLE}, hollow_top="sky")

    def test_without_the_options_nothing_changes(self):
        a, b = hall(), hall(floorless={}, hollow={})
        self.assertEqual(a.blocks, b.blocks)


if __name__ == "__main__":
    unittest.main()
