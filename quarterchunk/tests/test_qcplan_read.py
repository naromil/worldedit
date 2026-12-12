"""Reading a .qcplan.json back into qckit (#162, #130 step 5): what a plan file carries builds
the same blocks as the plan that wrote it."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

TREE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), os.path.join(TREE, "builds"), TREE]

from qckit import qcplan                                            # noqa: E402
import qcparity                                                     # noqa: E402


def round_trip(plan):
    d = json.loads(json.dumps(qcplan.to_qcplan(plan)))
    return d, qcplan.from_qcplan(d).build()


class ReadTest(unittest.TestCase):
    def test_parity_samples_come_back_block_for_block(self):
        for sample in qcparity.SAMPLES:
            with self.subTest(sample.__name__):
                orig = sample().build()
                d, back = round_trip(orig)
                self.assertEqual(d["unsupported"], [])
                self.assertEqual(qcparity.blocks(back), qcparity.blocks(orig))
                self.assertEqual(back.problems, [])

    def test_a_whole_build_without_decor(self):
        from qckit import plan as P
        decor = P.Plan.decor
        P.Plan.decor = lambda self, *a, **k: self
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                import qc_brickworks
                orig = qc_brickworks.plan()
        finally:
            P.Plan.decor = decor
        d, back = round_trip(orig)
        self.assertEqual(d["unsupported"], [])
        self.assertEqual(back.blocks, orig.blocks)
        self.assertEqual(back.name, orig.name)
        self.assertEqual(back.origin, orig.origin)

    def test_load_from_a_file(self):
        orig = qcparity.bridge_span().build()
        with tempfile.TemporaryDirectory() as tmp:
            path = qcplan.save(orig, os.path.join(tmp, "lot.qcplan.json"))
            back = qcplan.load(path).build()
        self.assertEqual(qcparity.blocks(back), qcparity.blocks(orig))

    def test_values(self):
        self.assertEqual(qcplan.parse_option("none"), None)
        self.assertEqual(qcplan.parse_option("true"), True)
        self.assertEqual(qcplan.parse_option("3"), 3)
        self.assertEqual(qcplan.parse_option("arched|twin"), ["arched", "twin"])
        self.assertEqual(qcplan._value("minecraft:a=0.15,minecraft:b=0.1"),
                         {"minecraft:a": 0.15, "minecraft:b": 0.1})
        self.assertEqual(qcplan._value("minecraft:end_rod[facing=up]"), "minecraft:end_rod[facing=up]")
        self.assertEqual(qcplan._value("minecraft:x[a=1,b=2],minecraft:y"),
                         ["minecraft:x[a=1,b=2]", "minecraft:y"])

    def test_changes_after_build_are_listed(self):
        p = qcparity.row_of_houses().build()
        p.blocks[(0, 40, 0)] = "minecraft:stone"
        self.assertTrue(any("changed after build()" in x for x in qcplan.to_qcplan(p)["unsupported"]))


if __name__ == "__main__":
    unittest.main()
