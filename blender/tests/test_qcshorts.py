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


class Prelay(unittest.TestCase):
    def site(self):
        units = [types.SimpleNamespace(kind="road", cell=(i, 0, 0), blocks=[(i, 0, 0)] * 10, index=i)
                 for i in range(8)]
        units.insert(3, types.SimpleNamespace(kind="road", cell=(3, 1, 0), blocks=[(0, 0, 0)] * 10, index=0))
        units.insert(5, types.SimpleNamespace(kind="enclosed", cell=(9, 0, 0), blocks=[(0, 0, 0)] * 100, index=0))
        return types.SimpleNamespace(units=units)

    def test_half_the_ground_roads_come_first_and_the_rest_keep_their_order(self):
        split = self.site()
        before = [u.cell for u in split.units]
        pre = qcshorts.prelay(split, 0.5, "x")
        self.assertEqual(pre, 4)
        head, tail = split.units[:pre], split.units[pre:]
        self.assertTrue(all(u.kind == "road" and u.cell[1] == 0 for u in head))
        self.assertEqual([u.cell for u in tail], [c for c in before if c not in {u.cell for u in head}])
        self.assertEqual([u.index for u in split.units], list(range(10)))
        again = self.site()
        qcshorts.prelay(again, 0.5, "x")
        self.assertEqual([u.cell for u in again.units], [u.cell for u in split.units])

    def test_none_is_the_old_empty_plot(self):
        split = self.site()
        before = list(split.units)
        self.assertEqual(qcshorts.prelay(split, 0.0, "x"), 0)
        self.assertEqual(split.units, before)

    def test_prelaid_cells_are_there_from_the_empty_plot_and_counted(self):
        split = self.site()
        pre = qcshorts.prelay(split, 0.5, "x")
        frames, hook, dissolve, total, landings, blocks = qcshorts.timeline(split, ARGS, pre)
        empty = [f for f in frames if f["phase"] == "empty"]
        self.assertTrue(all(f["visible"] == pre and f["placed"] == 40 for f in empty))
        build = [f for f in frames if f["phase"] == "build"]
        self.assertEqual(build[0]["moving"], pre)
        self.assertEqual(sorted({f["moving"] for f in build}), list(range(pre, 10)))
        self.assertEqual(len(landings), 10 - pre)
        self.assertEqual(frames[-1]["placed"], blocks)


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

    def test_material_voices_one_at_a_time(self):
        sr = qcaudio.SR
        times = [0.5, 0.7, 0.9]
        voices = [("metal", 1.0, 0), ("glass", 1.0, 0), ("stone", 0.7, -12)]
        a = qcaudio.score(3.0, times, voices=voices)
        self.assertTrue(np.isfinite(a).all())
        self.assertLessEqual(np.abs(a).max(), 0.9 + 1e-9)
        # a note is cut where the next lands: a short fade, then nothing (metal rings 1.1 s alone)
        ring = qcaudio.qcsfx.voice("metal", 60)
        cut = qcaudio._until(ring, 0.2)
        self.assertEqual(len(cut), int(0.2 * sr) + int(qcaudio.TAIL_FADE * sr))
        self.assertAlmostEqual(cut[-1], 0.0, places=6)
        self.assertGreater(len(ring), 4 * len(cut))

    def test_every_tok_is_equally_loud(self):
        quiet = qcaudio.score(3.0, [0.5])
        self.assertAlmostEqual(np.abs(quiet).max(), qcaudio.LEVEL, delta=0.03)


CAM = argparse.Namespace(**vars(ARGS), camera="site", zoom=0.6, follow=0.5, site_pitch=50.0, yaw="SE",
                         start_turn=0.0, turn=360.0, pitch=26.0, lens=55.0, samples=8, noise=0.03,
                         time="golden", lamp=None, exposure=0.0, ground="paving", no_cage=False,
                         transparent_bounces=12, diffuse_bounces=3)


def street(n=12):
    """n rooms in a row, 8 apart, each a 9x9x9 hollow box: a long building to glide along."""
    units = []
    for k in range(n):
        x0 = k * 8
        blocks = [(x0 + x, y, z) for x in range(9) for y in range(9) for z in range(9)
                  if min(x, y, z) == 0 or max(x, y, z) == 8]
        units.append(types.SimpleNamespace(kind="enclosed", blocks=blocks, storey=1))
    return types.SimpleNamespace(units=units)


class CameraPath(unittest.TestCase):
    def plan(self, camera):
        split = street()
        args = argparse.Namespace(**{**vars(CAM), "camera": camera})
        frames, hook, dissolve, total, landings, _ = qcshorts.timeline(split, args)
        return qcshorts.build_plan(split, frames, total, args, "/nonexistent"), frames, total, args, split

    def test_the_site_camera_still_loops(self):
        plan, frames, total, _, _ = self.plan("site")
        # the last frame is one turn-step before the first: same centre, same distance, same pitch
        first, last = plan["frames"][0], plan["frames"][-1]
        self.assertTrue(np.allclose(first["look"], last["look"], atol=1e-6))
        d0 = np.subtract(first["eye"], first["look"])
        d1 = np.subtract(last["eye"], last["look"])
        self.assertAlmostEqual(np.linalg.norm(d0), np.linalg.norm(d1), places=4)
        self.assertAlmostEqual(d0[2], d1[2], places=4)

    def test_it_glides_and_closes_in_during_the_build(self):
        plan, frames, total, _, _ = self.plan("site")
        build = [i for i, f in enumerate(frames) if f["phase"] == "build"]
        steady = build[round(qcshorts.EASE_IN * CAM.fps):]                # after the push-in
        look = np.array([plan["frames"][i]["look"] for i in steady])
        self.assertLess(np.abs(np.diff(look, axis=0)).max(), 2.0)       # blocks a frame: no jumps
        self.assertGreater(np.ptp(look[:, 0]), 40)                      # it does travel along the row
        eye = np.array([f["eye"] for f in plan["frames"]])
        dist = np.linalg.norm(eye - np.array([f["look"] for f in plan["frames"]]), axis=1)
        self.assertLess(dist[build].min(), dist[0] * 0.8)

    def test_every_placement_stays_in_frame(self):
        plan, frames, total, args, split = self.plan("site")
        rep = qcshorts.view_report(split, plan, frames, args)
        self.assertEqual(rep["in_frame"], 1.0, rep["out_of_frame"])

    def tight(self, camera):
        split = street()
        args = argparse.Namespace(**{**vars(CAM), "camera": camera, "framing": "tight"})
        frames, hook, dissolve, total, landings, _ = qcshorts.timeline(split, args)
        return qcshorts.build_plan(split, frames, total, args, "/nonexistent"), frames, args, split

    def test_tight_framing_is_nearer_fits_the_safe_zone_and_still_loops(self):
        loose = self.plan("site")[0]
        plan, frames, args, split = self.tight("site")
        self.assertLess(plan["wide_radius"], loose["wide_radius"] * 0.97)
        first, last = plan["frames"][0], plan["frames"][-1]
        self.assertTrue(np.allclose(first["look"], last["look"], atol=1e-6))
        self.assertAlmostEqual(np.linalg.norm(np.subtract(first["eye"], first["look"])),
                               np.linalg.norm(np.subtract(last["eye"], last["look"])), places=4)
        half_w = 18.0 / args.lens
        half_h = half_w * qcshorts.H / qcshorts.W
        pts = np.concatenate([qcshorts._corners(*qcshorts.unit_box(u)) for u in split.units])
        for i, f in enumerate(frames):
            if f["phase"] not in ("hook", "finale") or i % 5:
                continue
            eye, look = np.array(plan["frames"][i]["eye"]), np.array(plan["frames"][i]["look"])
            if abs(np.linalg.norm(eye - look) - plan["wide_radius"]) > 1e-6:
                continue                                                  # still easing out
            fwd = (look - eye) / np.linalg.norm(look - eye)
            right = np.cross(fwd, (0, 0, 1))
            right /= np.linalg.norm(right)
            up = np.cross(right, fwd)
            d = pts - eye
            y = 0.5 - (d @ up) / (d @ fwd) / (2 * half_h)
            self.assertLessEqual(np.abs((d @ right) / (d @ fwd)).max(), half_w)
            self.assertGreaterEqual(y.min(), qcshorts.SAFE_WIDE[0] - 1e-9)
            self.assertLessEqual(y.max(), qcshorts.SAFE_WIDE[1] + 1e-9)

    def test_tight_framing_leaves_the_site_camera_where_it_was(self):
        loose, frames, _, _, _ = self.plan("site")
        plan = self.tight("site")[0]
        build = [i for i, f in enumerate(frames) if f["phase"] == "build"]
        mid = build[len(build) // 2]
        self.assertTrue(np.allclose(plan["frames"][mid]["eye"], loose["frames"][mid]["eye"], atol=1e-6))
        self.assertTrue(np.allclose(plan["frames"][mid]["look"], loose["frames"][mid]["look"], atol=1e-6))

    def test_orbit_is_the_old_turntable(self):
        plan, frames, _, _, _ = self.plan("orbit")
        looks = {tuple(np.round(f["look"], 6)) for f in plan["frames"]}
        self.assertEqual(len(looks), 1)


class Labels(unittest.TestCase):
    def test_short_runs_hold_the_last_label_and_fades_stay_in_range(self):
        units = [unit() for _ in range(100)]                            # ~4 frames a step
        split = types.SimpleNamespace(units=units)
        frames, hook, dissolve, total, _, _ = qcshorts.timeline(split, ARGS)
        names = ["Hall"] * 30 + ["Roof"] + ["Hall"] * 19 + ["Tower"] * 50
        shown = [types.SimpleNamespace(label=lambda n=n: n) for n in names]
        track = qcshorts.label_track(frames, total, shown, ARGS.fps)
        seen = [max(t, key=lambda x: x[1])[0] for t in track if t]
        self.assertNotIn("Roof", seen)                                  # a blip is not shown
        self.assertEqual(list(dict.fromkeys(seen)), ["Hall", "Tower"])
        self.assertTrue(all(0.0 <= a <= 1.0 for t in track for _, a in t))
        self.assertFalse(track[0])                                      # nothing over the title


if __name__ == "__main__":
    unittest.main()


class StoryCamera(unittest.TestCase):
    """--camera story: one structure at a time, a close-up after each, and the loop still closes."""

    def plan(self):
        split = street(14)
        tags = [types.SimpleNamespace(group="A" if k < 7 else "B", kind="building") for k in range(14)]
        looks = qcshorts.story_looks(split.units, tags, 0)
        args = argparse.Namespace(**{**vars(CAM), "camera": "story"})
        frames, hook, dissolve, total, landings, _ = qcshorts.timeline(split, args, 0, looks)
        plan = qcshorts.build_plan(split, frames, total, args, "/nonexistent", groups=[t.group for t in tags])
        return plan, frames, total, args, split, looks

    def test_a_close_up_follows_each_structure(self):
        plan, frames, total, args, split, looks = self.plan()
        self.assertEqual(looks, {6: "A", 13: "B"})
        n = round(qcshorts.LOOK * args.fps)
        self.assertEqual(sum(f["phase"] == "look" for f in frames), 2 * n)
        self.assertEqual(total, len(frames) - (len(frames) - total))
        ins = [i for i, f in enumerate(frames) if f["phase"] == "look" and abs(f["look_s"] - 0.5) < 0.5 / n]
        before = [i for i, f in enumerate(frames) if f["phase"] == "build" and f["moving"] == 6][-1]
        dist = lambda i: np.linalg.norm(np.subtract(plan["frames"][i]["eye"], plan["frames"][i]["look"]))
        self.assertLess(dist(ins[0]), dist(before) * 0.8)       # it pushes in on the finished structure

    def test_it_still_loops_and_keeps_placements_in_frame(self):
        plan, frames, total, args, split, _ = self.plan()
        first, last = plan["frames"][0], plan["frames"][-1]
        self.assertTrue(np.allclose(first["look"], last["look"], atol=1e-6))
        self.assertAlmostEqual(np.linalg.norm(np.subtract(first["eye"], first["look"])),
                               np.linalg.norm(np.subtract(last["eye"], last["look"])), places=4)
        self.assertEqual(qcshorts.view_report(split, plan, frames, args)["in_frame"], 1.0)

    def test_the_eye_stays_over_the_roofs(self):
        plan, frames, *_ = self.plan()
        for f in plan["frames"]:
            self.assertFalse(-1 <= f["eye"][0] <= 113 and -9 <= f["eye"][1] <= 0 and f["eye"][2] < 9 + 3)
