"""qckit templates keep the house rules: a cornice at every floor level (QC Style Rules)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), TREE]

from qckit import building as B                                     # noqa: E402


class CorniceRule(unittest.TestCase):
    def test_every_template_lays_floor_cornices(self):
        # "A cornice at every floor level is compulsory" (user, 2026-10-31). A build may still
        # pass row=False, as the older warehouse builds do to regenerate as rendered.
        off = [name for name, t in B.TEMPLATES.items() if not t["row"]]
        self.assertEqual(off, [])


if __name__ == "__main__":
    unittest.main()
