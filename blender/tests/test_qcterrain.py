"""The land around a site: what its shape promises, checked without Blender."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import qcterrain                                                    # noqa: E402

LO, HI, R = (-50.0, -30.0), (70.0, 40.0), 260.0


class Shape(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(1)

    def each(self):
        for kind in qcterrain.KINDS:
            yield qcterrain.Terrain(LO, HI, R, kind, "test")

    def test_the_site_and_its_margin_are_completely_flat(self):
        for t in self.each():
            x = self.rng.uniform(LO[0] - qcterrain.FLAT, HI[0] + qcterrain.FLAT, 20000)
            y = self.rng.uniform(LO[1] - qcterrain.FLAT, HI[1] + qcterrain.FLAT, 20000)
            self.assertEqual(float(np.abs(t.steps(x, y)).max()), 0.0)
            verts, _ = t.quads()
            c = verts.mean(axis=1)
            on = ((c[:, 0] > LO[0]) & (c[:, 0] < HI[0]) & (c[:, 1] > LO[1]) & (c[:, 1] < HI[1]))
            self.assertFalse(on.any())

    def test_it_never_rises_faster_than_the_slope_cap_and_never_dips(self):
        for t in self.each():
            p = self.rng.uniform(-4 * R, 4 * R, (100000, 2))
            h = t.height(p[:, 0], p[:, 1])
            self.assertGreaterEqual(float(h.min()), 0.0)
            self.assertTrue(np.all(h <= t.slope * t.distance(p[:, 0], p[:, 1]) + 1e-9))
            self.assertGreater(float(h.max()), 10.0)                    # and there is land to see

    def test_a_low_sun_lowers_the_cap_so_no_shadow_reaches_the_plot(self):
        t = qcterrain.Terrain(LO, HI, R, "hills", "test", sun_elev=7.0)
        self.assertLess(t.slope, np.tan(np.radians(7.0)))
        self.assertEqual(qcterrain.Terrain(LO, HI, R, "hills", "test").slope, qcterrain.SLOPE)

    def test_it_is_back_on_the_plain_before_the_mesh_ends(self):
        for t in self.each():
            a = self.rng.uniform(0, 2 * np.pi, 5000)
            d = qcterrain.REACH * R * 0.97
            self.assertEqual(float(t.steps(d * np.cos(a), d * np.sin(a)).max()), 0.0)

    def test_the_same_name_gives_the_same_land_and_another_name_another(self):
        a = qcterrain.Terrain(LO, HI, R, "hills", "one").quads()[0]
        b = qcterrain.Terrain(LO, HI, R, "hills", "one").quads()[0]
        c = qcterrain.Terrain(LO, HI, R, "hills", "two").quads()[0]
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(a.shape == c.shape and np.array_equal(a, c))


class Mesh(unittest.TestCase):
    def test_tops_are_level_walls_are_upright_and_nothing_sits_on_the_plane(self):
        verts, side = qcterrain.Terrain(LO, HI, R, "hills", "test").quads()
        self.assertEqual(verts.shape[1:], (4, 3))
        tops, walls = verts[~side], verts[side]
        self.assertTrue(np.all(np.ptp(tops[..., 2], axis=1) == 0))
        self.assertTrue(np.all(tops[..., 2] >= 1))
        self.assertTrue(np.all(np.ptp(walls[..., 2], axis=1) >= 1))
        flat = (np.ptp(walls[..., 0], axis=1) == 0) | (np.ptp(walls[..., 1], axis=1) == 0)
        self.assertTrue(flat.all())
        self.assertLess(len(verts), 900000)

    def test_rings_do_not_overlap(self):
        verts, side = qcterrain.Terrain(LO, HI, R, "hills", "test").quads()
        tops = verts[~side]
        size = np.ptp(tops[..., 0], axis=1)
        fine, mid = tops[size == 1], tops[size == 4]
        if len(fine) and len(mid):
            box = fine[..., :2].reshape(-1, 2)
            lo, hi = box.min(axis=0), box.max(axis=0)
            c = mid[..., :2].mean(axis=1)
            self.assertFalse(np.any(np.all((c > lo) & (c < hi), axis=1)))


class Checks(unittest.TestCase):
    def test_a_camera_looking_down_at_the_plot_sees_it_and_one_in_a_hill_does_not(self):
        t = qcterrain.Terrain(LO, HI, R, "hills", "test")
        plot = [(LO[0], LO[1], 0.0), (HI[0], HI[1], 0.0), (10.0, 5.0, 0.0)]
        for a in np.radians(np.arange(0, 360, 15)):
            eye = (10 + R * 0.95 * np.cos(a), 5 + R * 0.95 * np.sin(a), R * np.sin(np.radians(16)))
            self.assertEqual(t.blocked(eye, plot), 0)
        p = np.random.default_rng(2).uniform(-3 * R, 3 * R, (50000, 2))
        h = t.steps(p[:, 0], p[:, 1])
        top = p[np.argmax(h)]
        self.assertGreater(t.blocked((2 * top[0], 2 * top[1], 1.0), plot), 0)
        self.assertLess(t.clearance([(top[0], top[1], 1.0)]), 0)


if __name__ == "__main__":
    unittest.main()
