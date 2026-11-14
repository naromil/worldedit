"""The short's timeline and soundtrack: the parts that are arithmetic, not looks."""
import argparse
import os
import sys
import types
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import qcaudio                                                      # noqa: E402
import qcshorts                                                     # noqa: E402


def unit(kind="enclosed", blocks=100):
    return types.SimpleNamespace(kind=kind, blocks=[(0, 0, 0)] * blocks, storey=1)


ARGS = argparse.Namespace(fps=24, hook=1.6, dissolve=0.4, build=None, finale=6.0, fall=8)


class StepFrames(unittest.TestCase):
    def test_sums_to_the_budget_and_rooms_outlast_roads(self):
        units = [unit("road")] * 10 + [unit()] * 10
        frames = qcshorts.step_frames(units, 300)
        self.assertEqual(sum(frames), 300)
        self.assertGreater(frames[-1], frames[0])

    def test_never_below_the_minimum_even_past_the_budget(self):
        frames = qcshorts.step_frames([unit()] * 100, 50)
        self.assertEqual(min(frames), 3)
        self.assertEqual(sum(frames), 300)


class Timeline(unittest.TestCase):
    def setUp(self):
        self.split = types.SimpleNamespace(units=[unit(blocks=50), unit(blocks=150), unit("misc", 20)])
        self.frames, self.hook, self.dissolve, self.total, self.landings, self.blocks = \
            qcshorts.timeline(self.split, ARGS)

    def test_output_covers_every_frame_once_and_dissolves_only_at_the_cut(self):
        mapping = qcshorts.output_map(len(self.frames), self.hook, self.dissolve)
        self.assertEqual(len(mapping), self.total)
        self.assertEqual(sum(1 for m in mapping if m[1] is not None), self.dissolve)
        used = [m[0] for m in mapping] + [m[1] for m in mapping if m[1] is not None]
        self.assertEqual(sorted(used), list(range(len(self.frames))))

    def test_counter_rises_to_the_total_and_never_falls(self):
        counts = [f["placed"] for f in self.frames if f["placed"] is not None]
        self.assertEqual(counts, sorted(counts))
        self.assertEqual(counts[-1], 220)
        self.assertEqual(self.blocks, 220)

    def test_a_landing_is_the_frame_its_unit_touches_down(self):
        mapping = qcshorts.output_map(len(self.frames), self.hook, self.dissolve)
        for land in self.landings:
            rendered = mapping[land["frame"]][0]
            f = self.frames[rendered]
            self.assertEqual(f["moving"], land["step"])
            self.assertEqual(f["drop"], 0.0)
            self.assertGreater(self.frames[rendered - 1]["drop"], 0.0)


class TitleHold(unittest.TestCase):
    def test_title_through_the_hook_then_a_crossfade_to_the_counter(self):
        share = [qcshorts.title_share(i, 38, 48, 10) for i in range(120)]
        self.assertTrue(all(v == 1.0 for v in share[:38 + 48]))
        self.assertTrue(all(v == 0.0 for v in share[38 + 48 + 10:]))
        self.assertEqual(share, sorted(share, reverse=True))
        self.assertEqual(qcshorts.title_share(50, 38, 0, 0), 0.0)     # default: counter at once


class Sound(unittest.TestCase):
    def test_score_is_finite_unclipped_and_the_right_length(self):
        a = qcaudio.score(5.0, [0.5 + i * 0.1 for i in range(30)])
        self.assertEqual(a.shape, (5 * qcaudio.SR,))
        self.assertTrue(np.isfinite(a).all())
        self.assertLessEqual(np.abs(a).max(), 0.9 + 1e-9)

    def test_pitch_climbs_evenly_by_small_steps(self):
        p = qcaudio.pitches(12)
        steps = np.diff(p)
        self.assertEqual(p[0], qcaudio.START)
        self.assertAlmostEqual(p[-1], qcaudio.START + qcaudio.RISE)
        self.assertTrue(np.allclose(steps, steps[0]) and 0 < steps[0] <= 1.0)

    def test_every_tok_is_equally_loud(self):
        quiet = qcaudio.score(3.0, [0.5])
        self.assertAlmostEqual(np.abs(quiet).max(), qcaudio.LEVEL, delta=0.03)


if __name__ == "__main__":
    unittest.main()
