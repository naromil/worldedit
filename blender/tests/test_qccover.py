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


if __name__ == "__main__":
    unittest.main()
