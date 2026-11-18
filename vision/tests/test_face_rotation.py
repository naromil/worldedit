"""A variant's y turns the top texture with the model unless uvlock holds it, and the raster
draws a face's texture rotation.  Anchors: the flat rail (a y=90 variant whose rails must run
along the track) and magenta glazed terracotta (its arrow points away from `facing`, all four
quarter turns, so a sign slip in the turn cannot pass)."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import assets                                                       # noqa: E402
import tex as tex_mod                                               # noqa: E402

STACK = assets.Stack.from_instance()


def up_face(state):
    cubs = STACK.resolve(state).cuboids
    return max(cubs, key=lambda c: c.to[1]).faces["up"]


class FaceRotation(unittest.TestCase):
    def test_rail_east_west_turns_its_top(self):
        self.assertIn(up_face("minecraft:rail[shape=north_south,waterlogged=false]").rotation,
                      (None, 0))
        self.assertEqual(up_face("minecraft:rail[shape=east_west,waterlogged=false]").rotation, 90)

    def test_uvlock_holds_the_top_to_the_world(self):
        # vanilla stairs carry uvlock on their turned variants: the top stays unturned
        for facing in ("north", "east", "south", "west"):
            st = (f"minecraft:oak_stairs[facing={facing},half=bottom,shape=straight,"
                  "waterlogged=false]")
            self.assertIn(up_face(st).rotation, (None, 0), facing)

    def test_turning_one_state_leaves_the_shared_model_alone(self):
        up_face("minecraft:rail[shape=east_west,waterlogged=false]")
        self.assertIn(up_face("minecraft:rail[shape=north_south,waterlogged=false]").rotation,
                      (None, 0))

    def test_glazed_terracotta_turns_a_quarter_per_facing(self):
        # the arrow points away from `facing` (checked by eye in a plan render: north's
        # points south): each facing's top is north's turned clockwise, seen from above, by
        # the angle from south to where its arrow must point — east 90 (west), south 180
        # (north), west 270 (east)
        t = tex_mod.Tex(STACK)

        def top(facing):
            fc = up_face(f"minecraft:magenta_glazed_terracotta[facing={facing}]")
            return t.sample(fc.texture, fc.uv or (0, 0, 16, 16), rotation=fc.rotation)
        north = top("north")
        for facing, cw in (("east", 1), ("south", 2), ("west", 3)):
            self.assertTrue(np.array_equal(top(facing), np.rot90(north, -cw)), facing)
            self.assertFalse(np.array_equal(top(facing), north), facing)


if __name__ == "__main__":
    unittest.main()
