"""qckit roofs: gable / gambrel / mansard shapes, and a gable overhang never floats."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), os.path.join(TREE, "builds"), TREE]

from qckit import Plan                                              # noqa: E402
from qckit import probe                                             # noqa: E402
import qc_alpine_village as alpine                                  # noqa: E402

GABLE_WALL = "minecraft:calcite"
STYLE = dict(alpine.CHALET, gable=GABLE_WALL)


def plan(roof, **kw):
    """One 3x1 building of `roof`, one storey, with a 2-storey neighbour against its east
    end (the case that once left a gable overhang floating)."""
    p = Plan(f"roof_{roof}")
    p.map("""
        #######
        #AAAB##
        #######
    """)
    p.road("#", blocks=alpine.LANE)
    p.building("A", "cottage", blocks=STYLE, storeys=1, roof=roof, **kw)
    p.building("B", "cottage", blocks=alpine.CHALET, storeys=2)
    return p.build()


def owned(p, ch):
    return {q: s for q, s in p.blocks.items() if p.owner.get(q) == ch}


def roof_tops(p, ch):
    """(x, z) -> top y of the roof blocks over A (y > 8)."""
    top = {}
    for (x, y, z), s in owned(p, ch).items():
        if y > 8 and "roof" not in s and ("stairs" in s or "slab" in s or "planks" in s):
            top[(x, z)] = max(top.get((x, z), 0), y)
    return top


class Roofs(unittest.TestCase):
    def check_clean(self, p):
        self.assertEqual(p.problems, [])
        bad = [c for c in probe.checks(p) if c[0] != "edge-only" or "slab" not in c[2]]
        self.assertEqual(bad, [], bad)

    def test_gable_ridge_runs_along_the_long_side_with_gable_walls(self):
        p = plan("gable", roof_rise=6)
        self.check_clean(p)
        tops = roof_tops(p, "A")
        # ridge along x: the top is the same along x and falls off across z
        mid = 12
        ridge = {tops.get((x, mid)) for x in range(4, 20)}
        self.assertEqual(len(ridge - {None}), 1, ridge)
        self.assertLess(tops[(10, mid - 5)], tops[(10, mid)])
        walls = [q for q, s in owned(p, "A").items() if s == GABLE_WALL and q[1] > 8]
        self.assertTrue(walls)
        self.assertEqual({q[0] for q in walls}, {8})        # the open (west) end only

    def test_gambrel_is_steeper_low_than_high(self):
        p = plan("gambrel", roof_steep=2, roof_rise=8)
        self.check_clean(p)
        tops = roof_tops(p, "A")
        x = 12
        col = [tops.get((x, z)) for z in range(6, 13)]      # eave (2 out) .. ridge
        rises = [b - a for a, b in zip(col, col[1:]) if a and b]
        self.assertIn(2, rises)
        self.assertIn(1, rises)
        self.assertLess(rises.index(1), len(rises))
        self.assertEqual(rises[0], 2)

    def test_mansard_is_flat_on_top(self):
        p = plan("mansard", roof_steep=2)
        self.check_clean(p)
        tops = roof_tops(p, "A")
        self.assertEqual(max(tops.values()), 8 + 3)
        flat = [c for c, y in tops.items() if y == 8 + 3]
        self.assertGreater(len(flat), 20)

    def test_hip_is_unchanged_by_the_new_kinds(self):
        p = plan("hip", roof_rise=6)
        self.check_clean(p)
        self.assertFalse([q for q, s in owned(p, "A").items() if s == GABLE_WALL])


if __name__ == "__main__":
    unittest.main()
