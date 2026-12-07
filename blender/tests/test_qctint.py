"""Colour by region (qctint.py, qcshorts --tint regions): which blocks change, and the twin."""
import hashlib
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), ROOT]

import qctint                                                       # noqa: E402

S = "minecraft:"


class Tables(unittest.TestCase):
    def test_every_near_variant_is_a_known_family(self):
        for fam, near in qctint.NEAR.items():
            self.assertIn(fam, qctint.FAMILIES, fam)
            for n in near:
                self.assertIn(n, qctint.FAMILIES, (fam, n))
                self.assertNotEqual(n, fam)

    def test_ids_are_namespaced_and_unique(self):
        ids = [b for forms in qctint.FAMILIES.values() for b in forms.values()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(b.startswith(S) for b in ids))
        self.assertEqual(qctint.FAMILIES["copper"]["full"], S + "copper_block")
        self.assertEqual(qctint.FAMILIES["waxed_copper"]["full"], S + "waxed_copper_block")

    def test_glass_logs_and_modded_blocks_are_never_tinted(self):
        for b in ("minecraft:glass", "minecraft:white_stained_glass_pane[east=true]", "minecraft:spruce_log[axis=y]",
                  "create:framed_glass", "minecraft:lantern[hanging=false]"):
            self.assertIsNone(qctint.family(b), b)

    def test_a_swap_keeps_the_block_state(self):
        st = S + "stone_brick_stairs[facing=east,half=top,shape=outer_left,waterlogged=false]"
        self.assertEqual(qctint.swap(st, "andesite"),
                         S + "andesite_stairs[facing=east,half=top,shape=outer_left,waterlogged=false]")
        self.assertEqual(qctint.swap(S + "oak_slab[type=double,waterlogged=false]", "spruce_planks"),
                         S + "spruce_slab[type=double,waterlogged=false]")
        self.assertEqual(qctint.swap(S + "stone_brick_wall[east=low,up=true]", "mossy_stone_bricks"),
                         S + "mossy_stone_brick_wall[east=low,up=true]")

    def test_a_variant_needs_every_form_the_region_uses(self):
        rng = random.Random(1)
        for _ in range(30):            # tuff (1.20.1) has no stairs, polished andesite no wall
            v = qctint.variant_for("stone_bricks", {"full", "stairs", "wall"}, rng)
            self.assertIn(v, ("mossy_stone_bricks", "andesite"))
        self.assertIsNone(qctint.variant_for("glass", {"full"}, rng))


class Plan(unittest.TestCase):
    def setUp(self):
        # 9 regions of 30 blocks: stone bricks with stairs and a slab, an oak floor, glass and a
        # framework column (x == 0) that never changes
        self.blocks, self.regions = {}, []
        for r in range(9):
            pts = []
            for k in range(30):
                p = (k % 6, r, k // 6)
                if k < 12:
                    s = S + "stone_bricks"
                elif k < 15:
                    s = S + "stone_brick_stairs[facing=north,half=bottom]"
                elif k < 16:
                    s = S + "stone_brick_slab[type=top]"
                elif k < 25:
                    s = S + "oak_planks"
                else:
                    s = S + "glass"
                self.blocks[p] = s
                pts.append(p)
            self.regions.append((("shape", r), pts))
        self.keep = lambda p: p[0] == 0

    def test_about_a_third_of_the_regions_change_and_only_their_main_fills(self):
        out, chosen = qctint.plan(self.regions, self.blocks, self.keep, random.Random(3))
        self.assertEqual(len(chosen), 3)
        rows = {p[1] for p in out}
        self.assertEqual(len(rows), 3)
        for p, s in out.items():
            self.assertNotEqual(p[0], 0)                                   # framework kept
            self.assertNotIn("glass", self.blocks[p])                      # glass kept
            self.assertEqual(qctint.family(s)[1], qctint.family(self.blocks[p])[1])   # same form
            self.assertEqual(qctint.split_state(s)[1], qctint.split_state(self.blocks[p])[1])

    def test_the_same_seed_gives_the_same_colours(self):
        a = qctint.plan(self.regions, self.blocks, self.keep, random.Random(3))
        b = qctint.plan(self.regions, self.blocks, self.keep, random.Random(3))
        self.assertEqual(a, b)


class Twin(unittest.TestCase):
    def test_the_twin_sits_beside_the_original_which_stays_byte_identical(self):
        import schemgen
        import verify
        with tempfile.TemporaryDirectory() as d:
            sb = schemgen.Build()
            design = {}
            for x in range(4):
                for y in range(3):
                    for z in range(5):
                        design[(x + 10, y + 62, z - 3)] = S + ("stone_bricks" if y else "oak_planks")
            design[(11, 65, -1)] = S + "stone_brick_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]"
            for p, s in design.items():
                sb.set(*p, s)
            orig = schemgen.save(sb, "qc_tiny", directory=d, origin_at=(12, 62, 0))
            with open(orig, "rb") as f:
                before = hashlib.sha256(f.read()).hexdigest()
            film = dict(design)                    # the film sees the script's own coordinates
            tinted = {(11, 65, -1): qctint.swap(design[(11, 65, -1)], "andesite"),
                      (10, 62, -3): S + "spruce_planks"}
            twin = qctint.write_twin(orig, film, tinted)
            self.assertEqual(twin, os.path.join(d, "qc_tiny_tinted.schem"))
            with open(orig, "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), before)
            a, b = verify.decode(orig), verify.decode(twin)
            self.assertEqual(a["dims"], b["dims"])
            self.assertEqual(a["offset"], b["offset"])
            diff = {p for p in set(a["blocks"]) | set(b["blocks"]) if a["blocks"].get(p) != b["blocks"].get(p)}
            self.assertEqual(len(diff), 2)
            self.assertIn(S + "andesite_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]",
                          b["blocks"].values())

    def test_a_twin_is_refused_when_the_original_is_not_the_films_build(self):
        import schemgen
        with tempfile.TemporaryDirectory() as d:
            sb = schemgen.Build()
            sb.set(0, 0, 0, S + "stone")
            sb.set(1, 0, 0, S + "stone")
            orig = schemgen.save(sb, "qc_other", directory=d)
            with self.assertRaises(ValueError):
                qctint.write_twin(orig, {(0, 0, 0): S + "stone", (1, 0, 0): S + "dirt"}, {})
            self.assertFalse(os.path.exists(os.path.join(d, "qc_other_tinted.schem")))


if __name__ == "__main__":
    unittest.main()
