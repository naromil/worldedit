"""Placement effects (qcfx.py): deterministic, short-lived, and where the landing is."""
import argparse
import os
import sys
import types
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import qcfx                                                         # noqa: E402
import qcshorts                                                     # noqa: E402

ARGS = argparse.Namespace(fps=24, hook=1.6, dissolve=0.4, build=None, finale=6.0, fall=10,
                          placement="settle")


def unit(kind="enclosed", blocks=100):
    return types.SimpleNamespace(kind=kind, blocks=[(0, 0, 0)] * blocks, storey=1)


BOX = ((0.0, -9.0, 0.0), (9.0, 0.0, 9.0))


class Settle(unittest.TestCase):
    def test_comes_down_smoothly_and_rests(self):
        h = [qcfx.settle((f + 1) / 10) for f in range(10)]
        self.assertEqual(h[-1], 0.0)
        self.assertEqual(h, sorted(h, reverse=True))
        self.assertLess(h[0], 1.0)

    def test_timeline_marks_one_landing_per_step_at_rest(self):
        split = types.SimpleNamespace(units=[unit(), unit(), unit("road", 30)])
        frames, *_ = qcshorts.timeline(split, ARGS)
        landed = [f for f in frames if f.get("landed")]
        self.assertEqual([f["moving"] for f in landed], [0, 1, 2])
        self.assertTrue(all(f["drop"] == 0.0 for f in landed))


class Burst(unittest.TestCase):
    def test_same_unit_same_particles(self):
        a = qcfx.Burst(7, BOX, (0.5, 0.5, 0.5), "enclosed", 24).dust(5)
        b = qcfx.Burst(7, BOX, (0.5, 0.5, 0.5), "enclosed", 24).dust(5)
        np.testing.assert_array_equal(a, b)

    def test_dust_starts_at_the_foot_outside_and_never_sinks_into_the_floor(self):
        b = qcfx.Burst(3, BOX, (0.5, 0.5, 0.5), "enclosed", 24)
        for age in range(b.lifetime()):
            d = b.dust(age)
            if len(d):
                self.assertTrue((d[:, 2] - d[:, 3] / 2 >= 1.0 - 1e-6).all())
                self.assertTrue((d[:, 2] < 4.0).all())
        self.assertGreater(len(b.dust(1)), 0)
        self.assertEqual(len(b.dust(b.lifetime())), 0)

    def test_roads_get_dust_but_no_motes(self):
        b = qcfx.Burst(1, ((0.0, -9.0, 0.0), (9.0, 0.0, 1.0)), (0.5, 0.5, 0.5), "road", 24)
        self.assertEqual(len(b.motes(10)), 0)
        self.assertGreater(len(b.dust(2)), 0)


class Effects(unittest.TestCase):
    def test_glow_while_coming_down_then_fades_and_everything_ends(self):
        split = types.SimpleNamespace(units=[unit(), unit()])
        frames, *_ = qcshorts.timeline(split, ARGS)
        fx = qcfx.effects(frames, [BOX, BOX], [(0.5, 0.5, 0.5)] * 2, ["enclosed"] * 2, 24)
        self.assertEqual(len(fx), len(frames))
        land = [i for i, f in enumerate(frames) if f.get("landed")]
        self.assertTrue(any(g[0] == 0 for g in fx[land[0] - 1]["glow"]))
        self.assertTrue(fx[land[0] + 1]["dust"])
        self.assertFalse(fx[-1]["dust"] or fx[-1]["motes"] or fx[-1]["glow"])
        self.assertFalse(any(fx[i]["dust"] for i in range(land[0])))

    def test_dust_colour_is_the_solid_material(self):
        self.assertEqual(qcfx.dust_colour({"glass": 0.6, "brick": 0.4}), qcfx.dust_colour({"brick": 1.0}))
        self.assertEqual(len(qcfx.dust_colour({})), 3)


if __name__ == "__main__":
    unittest.main()
