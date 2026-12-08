"""qckit/decor.py: props stay on the road, off doors and the street's middle, and repeat."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), os.path.join(TREE, "builds"), TREE]

from qckit import Plan                                              # noqa: E402
import qc_alpine_village as alpine                                  # noqa: E402

DECOR = dict(pot="minecraft:potted_fern", planter="minecraft:rooted_dirt",
             flower=["minecraft:poppy", "minecraft:dandelion"], seat="minecraft:spruce_stairs",
             goods=["minecraft:barrel", "minecraft:hay_block"], logs="minecraft:spruce_log",
             bush="minecraft:oak_leaves", post="minecraft:spruce_fence", lamp="minecraft:lantern",
             awning="minecraft:red_wool", trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
             basin="minecraft:stone_bricks")


def plan(decor=True, density=0.9):
    p = Plan("decor_test")
    p.map("""
        #######
        #AA#BB#
        #AA#BB#
        #######
        #~~~~~#
        #######
    """)
    p.road("#", blocks=alpine.LANE)
    p.road("~", blocks=alpine.MEADOW)
    p.building("A", "cottage", blocks=alpine.CHALET, storeys=2)
    p.building("B", "shop", blocks=alpine.CHALET, storeys=2)
    if decor:
        p.decor(DECOR, density=density, yards="~")
    return p.build()


class Decor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plain, cls.p = plan(False), plan()
        cls.new = {q: s for q, s in cls.p.blocks.items() if q not in cls.plain.blocks}

    def test_places_something_and_the_checks_still_pass(self):
        self.assertTrue(self.p.decorated.placed > 20, self.p.decorated.count)
        self.assertEqual(self.p.problems, [])
        self.assertEqual(len(self.new), self.p.decorated.placed)

    def test_only_adds_on_the_road_above_its_floor(self):
        for (x, y, z) in self.new:
            self.assertGreaterEqual(y, 1)
            self.assertIn((x, z), self.p.area)
        for q, s in self.plain.blocks.items():
            self.assertEqual(self.p.blocks[q].split("[")[0], s.split("[")[0])

    def test_door_approaches_stay_free(self):
        cols = {(x, z) for (x, y, z) in self.new}
        openings = set().union(*(b.openings for b in self.p.made.values()))
        self.assertFalse(cols & openings)

    def test_frontage_belongs_to_its_building(self):
        owners = {self.p.owner[q] for q in self.new}
        self.assertTrue(owners & {"A", "B"})

    def test_same_seed_same_street(self):
        self.assertEqual(plan().blocks, self.p.blocks)

    def test_no_roles_no_props(self):
        p = Plan("bare")
        p.map("#####\n#AA##\n#####")
        p.road("#", blocks=alpine.LANE)
        p.building("A", "cottage", blocks=alpine.CHALET, storeys=1)
        p.decor({}, density=1.0)
        p.build()
        self.assertEqual(p.decorated.placed, 0)

    def test_nothing_stands_on_a_water_floor(self):
        # a field road whose node medallion and middle lane are a water channel (the
        # granary's wheat fields): crossings used to get a tree with its trunk in the water
        field = dict(floor={1: "minecraft:coarse_dirt", 2: "minecraft:farmland",
                            3: "minecraft:farmland", 4: "minecraft:water"},
                     joint={1: "minecraft:hay_block"}, post=None,
                     over={2: "minecraft:wheat[age=7]", 3: "minecraft:wheat[age=7]"},
                     medallion="minecraft:water", centre="minecraft:water")
        def water_plan(decor):
            p = Plan("decor_water")
            p.map("""
                fffffff
                fAAfBBf
                fAAfBBf
                fffffff
                fffffff
                fffffff
            """)
            p.road("f", blocks=field)
            p.building("A", "cottage", blocks=alpine.CHALET, storeys=1)
            p.building("B", "shop", blocks=alpine.CHALET, storeys=1)
            if decor:
                p.decor(DECOR, density=1.0)
            return p.build()
        plain, p = water_plan(False), water_plan(True)
        self.assertGreater(p.decorated.placed, 0)
        for (x, y, z), s in p.blocks.items():
            if (x, y, z) in plain.blocks or y != 1:
                continue
            under = p.blocks.get((x, 0, z), "")
            self.assertNotIn("water", under, f"{s} at {(x, z)} stands on {under}")

if __name__ == "__main__":
    unittest.main()


def row(variety, seed):
    """a long terrace: five ground units in a row along one street, every face dressed."""
    p = Plan(f"decor_row_{seed}")
    p.map("""
        #########
        #AAAAAAA#
        #########
    """)
    p.road("#", blocks=alpine.LANE)
    p.building("A", "house", blocks=alpine.CHALET, storeys=1)
    p.decor(DECOR, density=1.0, seed=seed, variety=variety)
    return p.build()


class Variety(unittest.TestCase):
    """The vault's QC Shorts rule: never the same prop twice running along a building."""

    @staticmethod
    def repeats(p):
        n = 0
        for line in p.decorated.lines.values():
            for at, kinds in line.items():
                n += len((kinds - {"pots"}) & (line.get(at + 8, set()) - {"pots"}))
        return n

    def test_street_never_repeats_a_prop_on_neighbouring_frontages(self):
        for seed in range(12):
            p = row("street", seed)
            self.assertGreater(p.decorated.placed, 0)
            self.assertEqual(self.repeats(p), 0, (seed, dict(p.decorated.lines)))

    def test_street_is_the_default(self):
        p = Plan("d").decor(DECOR)
        self.assertEqual(p.decor_spec["variety"], "street")

    def test_order_keeps_the_older_rule(self):
        # the softer rule lets some neighbours repeat; pinned builds rely on it staying as it was
        self.assertGreater(sum(self.repeats(row("order", s)) for s in range(12)), 0)

    def test_unknown_variety_is_refused(self):
        with self.assertRaises(ValueError):
            row("sometimes", 0)
