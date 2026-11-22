"""SHORTS_IDEAS #1 (rewind open), #10 (one growing town), #12 (vote): the arithmetic, not looks."""
import argparse
import os
import sys
import types
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import qcaudio                                                      # noqa: E402
import qcshorts                                                     # noqa: E402
import qctown                                                       # noqa: E402


def unit(kind="enclosed", blocks=100):
    return types.SimpleNamespace(kind=kind, blocks=[(0, 0, 0)] * blocks, storey=1)


def args(**kw):
    base = dict(fps=24, hook=1.6, dissolve=0.4, build=None, finale=6.0, fall=8, open="hero", rewind=1.2,
                town=None, vote=None)
    base.update(kw)
    return argparse.Namespace(**base)


class Rewind(unittest.TestCase):
    def setUp(self):
        self.split = types.SimpleNamespace(units=[unit("road", 10)] * 3 + [unit()] * 40)
        self.a = args(open="rewind")
        self.frames, self.hook, self.dissolve, self.total, _, _ = qcshorts.timeline(self.split, self.a, pre=3)

    def test_no_dissolve_and_the_open_is_the_rewind(self):
        self.assertEqual(self.dissolve, 0)
        self.assertEqual(self.hook, round(1.2 * 24))
        self.assertEqual(len(self.frames), self.total)

    def test_motion_from_the_first_frame_and_the_last_piece_leaves_first(self):
        first = self.frames[0]
        self.assertTrue(first["lifts"])
        self.assertIn(42, first["lifts"])
        self.assertEqual(max(first["lifts"], key=first["lifts"].get), 42)

    def test_ends_on_the_prelaid_plot_the_build_starts_from(self):
        last = self.frames[self.hook - 1]
        self.assertEqual(sorted(last["gone"]), list(range(3, 43)))
        self.assertEqual(last["lifts"], {})
        empty = self.frames[self.hook]
        self.assertEqual((empty["phase"], empty["visible"]), ("empty", 3))

    def test_a_piece_only_rises_then_goes(self):
        seen = {}
        for f in self.frames[:self.hook]:
            for u, dz in f["lifts"].items():
                self.assertGreaterEqual(dz, seen.get(u, 0.0))
                seen[u] = dz
                self.assertNotIn(u, f["gone"])
        for u in seen:
            self.assertLessEqual(seen[u], qcshorts.REWIND_LIFT)

    def test_the_hero_open_is_unchanged(self):
        frames, hook, dissolve, total, _, _ = qcshorts.timeline(self.split, args(), pre=3)
        self.assertEqual((hook, dissolve), (round(1.6 * 24), round(0.4 * 24)))
        self.assertNotIn("lifts", frames[0])

    def test_rewind_notes_come_down_one_at_a_time(self):
        times = list(np.linspace(0.04, 1.12, qcaudio.REWIND_NOTES))
        s = qcaudio.score(3.0, [1.5, 2.0], rewind=times)
        self.assertTrue(np.isfinite(s).all())
        self.assertGreater(np.abs(s[:int(1.2 * qcaudio.SR)]).max(), 0.01)


class Finale(unittest.TestCase):
    def track(self, **kw):
        a = args(**kw)
        split = types.SimpleNamespace(units=[unit()] * 30)
        frames, hook, dissolve, total, _, _ = qcshorts.timeline(split, a)
        return a, frames, total, qcshorts.finale_track(frames, total, a)

    def test_nothing_without_town_or_vote(self):
        _, _, _, tr = self.track()
        self.assertTrue(all(t["z"] == t["town"] == t["vote"] == 0 for t in tr))

    def test_the_finale_grows_to_fit_the_vote(self):
        a, frames, _, _ = self.track(town="t.json", vote=("a", "b"))
        fin = sum(1 for f in frames if f["phase"] == "finale")
        self.assertEqual(fin, round(qcshorts.finale_need(a) * 24))
        self.assertGreater(fin, 6 * 24)

    def test_out_to_the_town_and_back_so_the_short_still_loops(self):
        _, _, _, tr = self.track(town="t.json", vote=("a", "b"))
        z = [t["z"] for t in tr]
        self.assertAlmostEqual(max(z), 1.0)
        self.assertLess(z[-1], 0.01)            # one step short of the first frame, which is 0
        self.assertEqual(tr[-1]["vote"], 0.0)
        self.assertEqual(tr[-1]["town"], 0.0)

    def test_the_card_takes_over_from_the_caption_and_the_two_take_turns(self):
        _, _, _, tr = self.track(town="t.json", vote=("a", "b"))
        peak = max(range(len(tr)), key=lambda t: tr[t]["vote"])
        self.assertGreater(tr[peak]["vote"], 0.99)
        self.assertLess(tr[peak]["town"], 0.01)
        self.assertEqual({t["hl"] for t in tr if t["vote"] > 0.5}, {0, 1})


class Town(unittest.TestCase):
    SIZES = [(29, 13), (21, 21), (95, 55), (119, 79), (103, 103), (143, 103), (151, 119)]

    def test_lots_keep_the_gap_and_never_overlap(self):
        pos = qctown.place(self.SIZES, 16)
        for i, ((x, z), (sx, sz)) in enumerate(zip(pos, self.SIZES)):
            for (ox, oz), (ax, az) in zip(pos[:i], self.SIZES[:i]):
                apart = x >= ox + ax + 16 or ox >= x + sx + 16 or z >= oz + az + 16 or oz >= z + sz + 16
                self.assertTrue(apart)

    def test_a_lot_never_moves_when_later_ones_are_added(self):
        self.assertEqual(qctown.place(self.SIZES[:4], 16), qctown.place(self.SIZES, 16)[:4])

    def test_ghosts_go_next_door_to_this_lot(self):
        blocks = {(x, 0, z): "minecraft:stone" for x in range(0, 40, 4) for z in range(0, 30, 3)}
        others = {f"b{k}": {(x, 0, z): "minecraft:stone" for x in range(0, 60, 6) for z in range(0, 50, 5)}
                  for k in range(5)}
        plan = dict(name="T", gap=16, lots=list(others) + ["here"])
        lay = qctown.layout(plan, "here", blocks, others.get, ["2x2x6", "4x3x2"])
        self.assertEqual(lay["number"], 6)
        self.assertEqual(len(lay["neighbours"]), 5)
        here = np.array([20, 15])
        for g in lay["ghosts"]:
            centre = (np.array(g["lo"])[[0, 2]] + np.array(g["hi"])[[0, 2]]) / 2
            self.assertLess(np.linalg.norm(centre - here), 140)
            self.assertEqual(g["lo"][1], 0)                     # on this build's ground
        self.assertEqual(len(lay["ghosts"][0]["cells"]), 2 * 2 * 6)

    def test_neighbours_stand_on_this_builds_ground(self):
        blocks = {(5, 64, 5): "minecraft:stone", (6, 70, 6): "minecraft:stone"}
        other = {(100, -3, 100): "minecraft:stone", (101, 2, 101): "minecraft:stone"}
        lay = qctown.layout(dict(name="T", gap=16, lots=["o", "h"]), "h", blocks, {"o": other}.get)
        ys = [p[1] for p in lay["neighbours"][0]["blocks"]]
        self.assertEqual(min(ys), 64)


class Engine(unittest.TestCase):
    def test_eevee_frames_key_carries_the_look_version(self):
        self.assertIsNone(qcshorts.engine_key("cycles"))      # batches 1-4 keep their frames folders
        self.assertEqual(qcshorts.engine_key("eevee"), ["eevee", qcshorts.EEVEE_VERSION])
        self.assertGreaterEqual(qcshorts.EEVEE_VERSION, 2)    # 1 was the look before 0b7ee50


class Votes(unittest.TestCase):
    def test_letters_on_top_of_each_other_are_pushed_apart(self):
        a, b = qcshorts.spread_labels([(500, 600), (520, 590)])
        self.assertGreaterEqual(abs(a[0] - b[0]), qcshorts.LABEL_GAP)
        self.assertGreater(b[0], a[0])                       # B stays on its side
        self.assertEqual((a[1], b[1]), (600, 590))
        far = [(100, 600), (700, 600)]
        self.assertEqual(qcshorts.spread_labels(far), far)

    def test_every_batch_4_short_has_two_candidates_and_shapes(self):
        path = os.path.join(os.path.dirname(qcshorts.__file__), "votes.json")
        for name in ("qc_hanging_gardens", "qc_rail_terminus", "qc_windmill_farm", "qc_botanic_garden",
                     "qc_college_quads"):
            pair, shapes = qcshorts.votes_for(path, name)
            self.assertEqual(len(pair), 2)
            self.assertEqual(len(shapes), 2)
            for sh in shapes:
                qctown.ghost_size(sh)


if __name__ == "__main__":
    unittest.main()
