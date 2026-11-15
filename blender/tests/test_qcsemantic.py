"""Unit meaning, the builder's order and the sound library: the parts that are rules, not looks."""
import os
import sys
import types
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(ROOT, "quarterchunk")]

import qcsemantic          # noqa: E402
import qcsfx               # noqa: E402
import qcsplit             # noqa: E402
from test_qcsplit import tower     # noqa: E402


def tag(group, role="ground floor", kind="building"):
    return qcsemantic.Tag(group, group.upper(), kind, role, "stone", {"stone": 1.0})


SE = lambda progress: qcsemantic.view_dir(45)      # noqa: E731  camera fixed at SE


class SemanticOrder(unittest.TestCase):
    def setUp(self):
        # two buildings a street apart, 2 storeys each, a road cell between, a span on top of it
        self.enclosed = {(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (3, 0, 0), (3, 1, 0), (2, 1, 0)}
        self.roads = {(2, 0, 0), (0, 0, 1), (3, 0, 1)}
        self.tags = {c: tag("a") for c in self.enclosed if c[0] < 2}
        self.tags.update({c: tag("b") for c in self.enclosed if c[0] == 3})
        self.tags[(2, 1, 0)] = tag("a", "bridge")
        self.tags.update({c: tag("#", "street", "street") for c in self.roads})
        self.seq = qcsemantic.semantic_order(self.tags, SE)(self.enclosed, self.roads, set(), "SE")

    def test_every_cell_once(self):
        self.assertEqual(sorted(self.seq), sorted(self.enclosed | self.roads))

    def test_one_structure_at_a_time_bottom_up(self):
        rooms = [c for c in self.seq if c in self.enclosed and self.tags[c].role != "bridge"]
        groups = [self.tags[c].group for c in rooms]
        self.assertEqual(groups, sorted(groups, key=groups.index))     # contiguous runs
        self.assertEqual(len(set(groups)), 2)
        for g in "ab":
            ys = [c[1] for c in rooms if self.tags[c].group == g]
            self.assertEqual(ys, sorted(ys))

    def test_a_bridge_waits_for_both_ends(self):
        bridge = self.seq.index((2, 1, 0))
        for end in ((1, 1, 0), (3, 1, 0)):
            self.assertLess(self.seq.index(end), bridge)

    def test_a_road_goes_down_just_before_the_room_it_serves(self):
        r = self.seq.index((0, 0, 1))
        nxt = next(c for c in self.seq[r:] if c in self.enclosed)
        self.assertLessEqual(max(abs(nxt[0] - 0), abs(nxt[2] - 1)), 1)

    def test_the_split_accepts_the_order(self):
        cells = tower(2, 2, 1) | tower(1, 2, 1, (24, 0, 0))
        first = qcsplit.split(cells, order="weave")
        tags = qcsemantic.tag_units(first, {p: "minecraft:stone" for p in cells})
        s = qcsplit.split(cells, order=qcsemantic.semantic_order(tags, SE))
        self.assertEqual(sorted(u.cell for u in s.units), sorted(u.cell for u in first.units))
        self.assertEqual(sum(len(u.blocks) for u in s.units), len(cells))


class Tagging(unittest.TestCase):
    def test_geometry_only_groups_rooms_and_counts_storeys(self):
        cells = tower(1, 3, 1) | tower(1, 1, 1, (24, 0, 0))
        s = qcsplit.split(cells)
        tags = qcsemantic.tag_units(s, {p: "minecraft:spruce_planks" for p in cells})
        rooms = [u for u in s.units if u.kind == "enclosed"]
        self.assertEqual(len({tags[u.cell].group for u in rooms}), 2)
        roles = sorted(tags[u.cell].role for u in rooms)
        self.assertIn("ground floor", roles)
        self.assertIn("floor 3", roles)
        self.assertTrue(all(t.family == "wood" for t in tags.values()))
        self.assertTrue(all(t.label() == "" for t in tags.values() if t.kind == "building"))

    def test_a_road_is_shown_as_part_of_what_it_serves(self):
        units = [types.SimpleNamespace(cell=c) for c in ("r1", "a1", "r2", "b1", "r3")]
        tags = {"r1": tag("#", "street", "street"), "a1": tag("a"), "r2": tag("#", "street", "street"),
                "b1": tag("b"), "r3": tag("#", "street", "street")}
        shown = [t.group for t in qcsemantic.serving(units, tags)]
        self.assertEqual(shown, ["a", "a", "b", "b", "#"])

    def test_the_plan_names_the_foundry(self):
        sys.path.insert(0, os.path.join(ROOT, "builds"))
        import qc_deepslate_foundry as F
        p = F.plan()
        blocks = {(x + 5, y + 2, z - 3): s for (x, y, z), s in p.blocks.items()}   # shifted: aligned back
        m = qcsemantic.plan_owners(os.path.join(ROOT, "builds", "qc_deepslate_foundry.py"), blocks)
        self.assertIsNotNone(m)
        self.assertEqual(m["offset"], (5, 2, -3))
        s = qcsplit.split(blocks)
        tags = qcsemantic.tag_units(s, blocks, m)
        names = {t.name for t in tags.values()}
        self.assertTrue({"Casting hall", "Boiler house", "Works street"} <= names)
        # the two gantries: two cells each, a room and the roof on it
        self.assertEqual(sum(1 for t in tags.values() if t.role == "bridge"), 8)


class Library(unittest.TestCase):
    def test_classify(self):
        cases = {"minecraft:spruce_planks": "wood", "minecraft:dark_oak_stairs[facing=north]": "wood",
                 "minecraft:deepslate_bricks": "stone", "minecraft:bricks": "brick",
                 "minecraft:white_terracotta": "brick", "minecraft:mossy_stone_bricks": "stone",
                 "create:framed_glass": "glass", "minecraft:sea_lantern": "light",
                 "minecraft:waxed_weathered_cut_copper": "metal", "minecraft:cherry_leaves": "plant",
                 "minecraft:water": "water", "minecraft:sand": "earth", "minecraft:smooth_sandstone": "stone",
                 "minecraft:red_wool": "cloth", "minecraft:nether_bricks": "brick", "minecraft:calcite": "stone"}
        for block, family in cases.items():
            self.assertEqual(qcsfx.classify(block), family, block)

    def test_one_voice_the_most_telling_material(self):
        self.assertEqual(qcsfx.pick({"stone": 0.9, "glass": 0.1}), ("stone", 1.0, 0))
        self.assertEqual(qcsfx.pick({"stone": 0.6, "glass": 0.4})[0], "glass")
        self.assertEqual(qcsfx.pick({"stone": 0.85, "light": 0.15})[0], "stone")    # a few lamps
        self.assertEqual(qcsfx.pick({}), ("wood", 1.0, 0))

    def test_in_a_stone_quarter_what_stands_out_is_heard(self):
        build = {"stone": 0.85, "wood": 0.1, "glass": 0.05}
        self.assertEqual(qcsfx.pick({"stone": 0.9, "wood": 0.1}, build=build)[0], "stone")
        self.assertEqual(qcsfx.pick({"stone": 0.65, "wood": 0.35}, build=build)[0], "wood")
        self.assertEqual(qcsfx.pick({"stone": 0.95, "glass": 0.05}, build=build)[0], "stone")   # under PICK_MIN

    def test_a_road_sounds_lower_and_softer(self):
        name, gain, semis = qcsfx.pick({"stone": 0.9, "glass": 0.1}, "road")
        self.assertEqual((name, semis), ("stone", -12))
        self.assertLess(gain, 1.0)

    def test_every_voice_is_finite_soft_and_matched(self):
        ref = None
        for name in qcsfx.VOICES:
            x = qcsfx.voice(name, 62)
            self.assertTrue(np.isfinite(x).all(), name)
            self.assertLessEqual(np.abs(x).max(), 1.25 + 1e-9, name)
            self.assertLess(abs(x[0]), 0.05, name)                      # no click at the start
            rms = qcsfx._rms(x)
            ref = ref or rms
            self.assertLess(abs(rms - ref) / ref, 0.35, name)

    def test_voices_are_deterministic(self):
        qcsfx._cache.clear()
        a = qcsfx.voice("plant", 60).copy()
        qcsfx._cache.clear()
        self.assertTrue(np.array_equal(a, qcsfx.voice("plant", 60)))


if __name__ == "__main__":
    unittest.main()
