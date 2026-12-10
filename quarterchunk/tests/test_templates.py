"""qckit templates keep the house rules: a cornice at every floor level (QC Style Rules)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), TREE]

sys.path.insert(0, os.path.join(TREE, "builds"))

from qckit import Plan                                              # noqa: E402
from qckit import building as B                                     # noqa: E402
import qc_planetarium as planetarium                                # noqa: E402


def hall(storeys, **kw):
    """A 3x1 hall with a road all round."""
    p = Plan("facades")
    p.map("""
        #####
        #DDD#
        #####
    """)
    p.road("#", blocks=planetarium.AVENUE)
    p.building("D", "hall", blocks=dict(planetarium.DOME), storeys=storeys,
               doors=[(2, 1, "S")], **kw)
    return p.build()


def facade_notes(p):
    return [n for n in p.notes if "facade " in n]


class CorniceRule(unittest.TestCase):
    def test_every_template_lays_floor_cornices(self):
        # "A cornice at every floor level is compulsory" (user, 2026-10-31). A build may still
        # pass row=False, as the older warehouse builds do to regenerate as rendered.
        off = [name for name, t in B.TEMPLATES.items() if not t["row"]]
        self.assertEqual(off, [])


class FacadeVariety(unittest.TestCase):
    # "Design the outer walls, don't just glaze them: use varied facade pieces per storey,
    # along a run and at the ends" (QC Style Rules, 2026-11-08). report() says when a
    # building has one facade on every face; it stays a note, not a problem.
    def test_one_facade_everywhere_is_noted(self):
        p = hall(2, facade="arched")
        self.assertEqual(len(facade_notes(p)), 1, p.notes)
        self.assertEqual(p.problems, [])

    def test_check_again_does_not_repeat_notes(self):
        p = hall(2, facade="arched")
        p.check()                                # build scripts often call it after build()
        self.assertEqual(len(facade_notes(p)), 1, p.notes)

    def test_varied_facades_are_not_noted(self):
        self.assertEqual(facade_notes(hall(2, facade="arched", facade_ground="arcade")), [])
        self.assertEqual(facade_notes(hall(1, facade="arched", facade_end="oculus")), [])


def plain(template, storeys, pieces=True):
    """A 3x1 building of a template with a road all round, nothing overridden."""
    p = Plan("pieces", pieces=pieces)
    p.map("""
        #####
        #DDD#
        #####
    """)
    p.road("#", blocks=planetarium.AVENUE)
    p.building("D", template, blocks=dict(planetarium.DOME), storeys=storeys,
               doors=[(2, 1, "S")])
    return p.build()


class TemplatePieces(unittest.TestCase):
    # #150 (user, 2026-12-09, option 1): the templates get their own facades, so a plain
    # building follows the walls rule without being told; qc_raw's blind walls are on purpose.
    def test_no_template_is_one_facade_all_over(self):
        for name in B.TEMPLATES:
            for storeys in (1, 2):
                with self.subTest(template=name, storeys=storeys):
                    self.assertEqual(facade_notes(plain(name, storeys)), [])

    def test_pinned_builds_keep_one_facade(self):
        self.assertEqual(len(facade_notes(plain("house", 2, pieces=False))), 1)

    def test_a_facade_of_its_own_takes_no_template_pieces(self):
        t = B.template("house", {"facade": "arched"})
        self.assertEqual((t["facade_ground"], t["facade_end"]), ("arched", None))
        t = B.template("house", {"facade": "arched", "facade_end": "bay"})
        self.assertEqual(t["facade_end"], "bay")
        self.assertEqual(B.template("house", {"facade_top": "twin"})["facade_ground"], "framed")


if __name__ == "__main__":
    unittest.main()
