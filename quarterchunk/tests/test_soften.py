"""soften() as the column_cap / column_base roles (#161)."""
import os
import sys
import unittest

TREE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), TREE]

from qckit import Plan, qcplan, soften                              # noqa: E402
import qcparity                                                     # noqa: E402


def gate(**kw):
    p = Plan("gate")
    p.map("""
        .......
        .TT#TT.
        .TT#TT.
        ###.###
    """)
    p.road("#", blocks=qcparity.STREET)
    p.building("T", "hall", piers="thick", roof="flat",
               storeys={(1, 1): 3, (2, 1): 4, (1, 2): 3, (2, 2): 4,
                        (4, 1): 4, (5, 1): 3, (4, 2): 4, (5, 2): 3},
               span={(3, 1): (2, 4), (3, 2): (2, 4)}, **kw)
    return p.build()


CAP, BASE = "minecraft:mud_brick_stairs", "minecraft:mossy_stone_bricks"


class SoftenTest(unittest.TestCase):
    def test_finish_and_roles_build_the_same(self):
        hook = gate(blocks=qcparity.STONE, finish=soften(cap=CAP, base=BASE))
        roles = gate(blocks={**qcparity.STONE, "column_cap": CAP, "column_base": BASE})
        self.assertEqual(hook.blocks, roles.blocks)

    def test_caps_and_bases_placed(self):
        b = gate(blocks=qcparity.STONE, finish=soften(cap=CAP, base=BASE)).blocks
        plain = gate(blocks=qcparity.STONE).blocks
        self.assertGreater(sum(CAP in str(v) for v in b.values()), 0)
        self.assertGreater(sum(BASE in str(v) for v in b.values()), 0)
        self.assertFalse(any(CAP in str(v) or BASE in str(v) for v in plain.values()))

    def test_still_callable_inside_a_hook(self):
        def hook(bl):
            soften(cap=CAP, base=BASE)(bl)
        called = gate(blocks=qcparity.STONE, finish=hook)
        roles = gate(blocks={**qcparity.STONE, "column_cap": CAP, "column_base": BASE})
        self.assertEqual(called.blocks, roles.blocks)
        self.assertNotIn("column_cap", called.made["T"].m)   # the hook leaves no role behind

    def test_plan_file_carries_the_roles(self):
        d = qcplan.to_qcplan(gate(blocks=qcparity.STONE, finish=soften(cap=CAP, base=BASE)))
        self.assertEqual(d["unsupported"], [])
        (style,) = [s for s in d["styles"].values() if s["kind"] == "building"]
        self.assertEqual(style["blocks"]["column_cap"], CAP)
        self.assertEqual(style["blocks"]["column_base"], BASE)


if __name__ == "__main__":
    unittest.main()
