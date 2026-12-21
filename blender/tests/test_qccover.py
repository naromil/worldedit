import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import qccover  # noqa: E402


class HalfwayFrames(unittest.TestCase):
    def test_snaps_to_landed_frames_inside_the_build(self):
        hook = [dict(moving=None, drop=0.0)] * 10
        build = [dict(moving=s, drop=d) for s in range(20) for d in (2.5, 1.0, 0.0)]
        finale = [dict(moving=None, drop=0.0)] * 10
        at = qccover.halfway_frames(hook + build + finale)
        self.assertEqual(set(at), {"h40", "h50", "h60"})
        for n in at.values():
            self.assertTrue(10 <= n < 70)
            self.assertEqual((hook + build + finale)[n]["drop"], 0.0)
        self.assertLess(at["h40"], at["h50"])
        self.assertLess(at["h50"], at["h60"])

    def test_no_build_phase(self):
        self.assertEqual(qccover.halfway_frames([dict(moving=None, drop=0.0)] * 5), {})


class DefaultPick(unittest.TestCase):
    def test_whole_building_from_the_opening_corner_first(self):
        cands = {"open": 0, "h50": 9, "done": 20, "whole_SE": None, "whole_NW": None}
        self.assertEqual(qccover.default_pick(cands), "whole_SE")
        self.assertEqual(qccover.default_pick(cands, yaw="NW"), "whole_NW")
        self.assertEqual(qccover.default_pick(cands, yaw="SW"), "whole_SE")

    def test_an_earlier_pick_is_kept(self):
        self.assertEqual(qccover.default_pick({"h50": 9, "whole_SE": None}, old="h50"), "h50")

    def test_older_shorts_fall_back_to_the_finished_frame(self):
        self.assertEqual(qccover.default_pick({"open": 0, "h50": 9, "done": 20}, old="whole_NE"), "done")


if __name__ == "__main__":
    unittest.main()
