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


class OneMinute(unittest.TestCase):
    """--max-seconds (user, 2026-12-21: "the length of one short should not exceed one minute")."""

    def args(self, **k):
        return argparse.Namespace(**{**vars(ARGS), "open": "rewind", "rewind": 1.2, "max_seconds": 59.0, **k})

    def seconds(self, n, **k):
        a = self.args(**k)
        frames, _, _, total, landings, _ = qcshorts.timeline(types.SimpleNamespace(units=[unit()] * n), a)
        self.assertEqual(len(landings), n)
        return total / a.fps

    def test_never_over_the_limit_whatever_the_build(self):
        for n in (5, 100, 380, 420, 500, 700, 1100):
            self.assertLessEqual(self.seconds(n), 59.0, n)
        self.assertGreater(self.seconds(700), 58.5)          # and it uses the time there is
        self.assertGreater(self.seconds(700, max_seconds=0), 90)

    def test_a_short_build_is_as_long_as_before(self):
        self.assertEqual(self.seconds(20), self.seconds(20, max_seconds=0))

    def test_beats_hold_after_the_landing_and_count_in_the_limit(self):
        s = types.SimpleNamespace(units=[unit()] * 420)
        a = self.args(beats={9: 6, 200: 6})
        frames, _, _, total, landings, _ = qcshorts.timeline(s, a)
        self.assertLessEqual(total / a.fps, 59.0)
        at = [n for n, f in enumerate(frames) if f["moving"] == 9]
        self.assertGreaterEqual(len(at), 8)
        self.assertTrue(all(frames[n]["drop"] == 0 for n in at[-6:]))


class RepeatCameraSpread(unittest.TestCase):
    """With spread, the high repeat camera is up for the whole build or not at all."""

    def steps(self, copies, others, roads):
        U = lambda c, k: qcshorts.qcsplit.Unit(c, k, [(0, 0, 0)], 1)             # noqa: E731
        cells = [(x, 0, 0) for x in range(copies + others)]
        units = [U(c, "enclosed") for c in cells] + [U((x, 0, 5), "road") for x in range(roads)]
        split = types.SimpleNamespace(units=units)
        order = types.SimpleNamespace(shape_of={c: c[0] // 5 for c in cells}, repeat_cells=set(cells[:copies]))
        a = argparse.Namespace(**{**vars(ARGS), "prelay": 0, "shape_order": "spread", "max_seconds": 0})
        qcshorts.set_steps(split, a, order, {}, "x")
        return len(a.repeat_steps)

    def test_streets_do_not_count_against_the_copies(self):
        self.assertEqual(self.steps(30, 10, 60), 100)
        self.assertEqual(self.steps(10, 30, 5), 0)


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


class Melody(unittest.TestCase):
    """--melody regions (journal 2026-12-08): a phrase per region, homes still climbing."""

    def regions(self, sizes, motif=None, dark=()):
        return [(("s", k), motif or ("s", k), k in dark) for k, n in enumerate(sizes) for _ in range(n)]

    def test_no_regions_is_the_even_climb(self):
        self.assertEqual(qcaudio.phrases([(None, None, False)] * 12), qcaudio.pitches(12))

    def test_phrases_walk_on_the_pentatonic_and_close_on_home(self):
        regs = self.regions([7, 12, 5, 9, 30, 3])
        m = qcaudio.phrases(regs)
        self.assertEqual(len(m), len(regs))
        self.assertTrue(all(int(x) % 12 in qcaudio.PENTA for x in m))
        ends = np.cumsum([7, 12, 5, 9, 30, 3]) - 1
        starts = [0] + list(ends[:-1] + 1)
        for a in starts[1:]:                       # a new phrase starts near the note before it
            self.assertLessEqual(abs(m[a] - m[a - 1]), 5)
        self.assertLessEqual(np.abs(np.diff(m)).max(), 7)
        lo, hi = qcaudio.START - 12, qcaudio.START + qcaudio.RISE + 12
        self.assertTrue(lo <= min(m) and max(m) <= hi)

    def test_a_swap_plays_its_own_regions_next_note(self):
        plain = qcaudio.phrases(self.regions([6, 6]))
        regs = self.regions([6, 6])
        regs[4], regs[7] = regs[7], regs[4]        # a unit of region 1 lands among region 0's
        swapped = qcaudio.phrases(regs)
        self.assertEqual(swapped[:4], plain[:4])
        self.assertEqual(swapped[4], plain[6])     # region 1's first note, sounded early

    def test_repeated_shapes_share_a_phrase_a_step_apart(self):
        m = qcaudio.phrases(self.regions([5, 5, 5], motif="tetris"))
        shape = [np.diff(m[i:i + 4]).tolist() for i in (0, 5, 10)]
        degrees = [qcaudio.nearest_degree(m[i]) for i in (0, 5, 10)]
        self.assertTrue(all(np.sign(s).tolist() == np.sign(shape[0]).tolist() for s in shape))
        self.assertEqual(np.diff(degrees).tolist(), [1, 1])

    def test_a_darker_region_sits_lower(self):
        light = qcaudio.phrases(self.regions([6, 6, 6]))
        dark = qcaudio.phrases(self.regions([6, 6, 6], dark={1}))
        self.assertLess(sum(dark[6:12]), sum(light[6:12]))

    def test_score_takes_the_pitches(self):
        a = qcaudio.score(3.0, [0.5, 1.0], midis=[62.0, 64.0])
        self.assertTrue(np.isfinite(a).all())
        self.assertFalse(np.allclose(a, qcaudio.score(3.0, [0.5, 1.0])))

    def test_regions_of_shapes_suites_and_buildings(self):
        order = types.SimpleNamespace(shapes=[
            (0, [(0, 0, 0), (1, 0, 0)], None),
            (0, [(2, 0, 0)], dict(cut="tetris", suite=0, cls="T")),
            (0, [(3, 0, 0)], dict(cut="tetris", suite=0, cls="T")),
            (0, [(4, 0, 0)], dict(cut="boxes", suite=1, cls=None))])
        tags = {(9, 0, 0): types.SimpleNamespace(group="Archive")}
        placed = [types.SimpleNamespace(cell=c) for c in [(0, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (9, 0, 0)]]
        dark = {("suite", 0, "T")}
        regs = qcshorts.melody_regions(placed, order, tags, dark)
        self.assertEqual([r for r, _, _ in regs], [("shape", 0), ("shape", 1), ("shape", 2), ("shape", 3),
                                                    ("group", "Archive")])
        self.assertEqual(regs[1][1], regs[2][1])            # one tetromino kind: one motif
        self.assertEqual(regs[3][1], ("suite", 1))
        self.assertEqual([d for _, _, d in regs], [False, True, True, False, False])


class TraitMelody(unittest.TestCase):
    """--melody traits (T76): each shape its own register, contour and loudness."""

    def regions(self, sizes, motif=None, dark=()):
        return [(("s", k), motif or ("s", k), k in dark) for k, n in enumerate(sizes) for _ in range(n)]

    def test_high_shapes_sound_higher_than_low_ones(self):
        regs = self.regions([8, 8, 8, 8, 8, 8])
        heights = {("s", k): h for k, h in enumerate([0, 5, 1, 4, 2, 3])}
        tr = qcaudio.region_traits(regs, heights)
        m, _ = qcaudio.trait_phrases(regs, tr)
        mean = {k: np.mean(m[8 * k:8 * k + 8]) for k in range(6)}
        self.assertGreater(mean[1] + mean[3], mean[0] + mean[2] + 6)     # top pair vs foot pair
        self.assertEqual(tr[("s", 0)]["band"], min(qcaudio.BANDS))
        self.assertEqual(tr[("s", 1)]["band"], max(qcaudio.BANDS))

    def test_shapes_differ_more_than_with_regions(self):
        regs = self.regions([10] * 8)
        heights = {("s", k): k % 4 for k in range(8)}
        m, _ = qcaudio.trait_phrases(regs, qcaudio.region_traits(regs, heights))
        old = qcaudio.phrases(regs)
        spread = lambda x: np.std([np.mean(x[10 * k:10 * k + 10]) for k in range(8)])    # noqa: E731
        self.assertGreater(spread(m), spread(old))

    def test_inside_a_shape_the_melody_walks(self):
        regs = self.regions([7, 12, 5, 9, 30, 3])
        m, _ = qcaudio.trait_phrases(regs, qcaudio.region_traits(regs, {("s", k): k for k in range(6)}))
        self.assertTrue(all(int(x) % 12 in qcaudio.PENTA for x in m))
        ends = np.cumsum([7, 12, 5, 9, 30, 3])
        for a, b in zip([0] + list(ends[:-1]), ends):
            deg = [qcaudio.nearest_degree(x) for x in m[a:b]]
            self.assertLessEqual(max(abs(p - q) for p, q in zip(deg, deg[1:])), 3)
            self.assertEqual(deg[-1], qcaudio.nearest_degree(m[b - 1]))
        lo, hi = qcaudio.degree_midi(qcaudio.HOME_SPAN[0] - 2), qcaudio.degree_midi(qcaudio.HOME_SPAN[1] + 2)
        self.assertTrue(lo <= min(m) and max(m) <= hi)

    def test_a_darker_shape_sits_lower_and_copies_share_traits(self):
        regs = self.regions([6, 6, 6])
        hs = {("s", k): 1 for k in range(3)}
        light, _ = qcaudio.trait_phrases(regs, qcaudio.region_traits(regs, hs))
        dregs = self.regions([6, 6, 6], dark={1})
        dark, _ = qcaudio.trait_phrases(dregs, qcaudio.region_traits(dregs, hs))
        self.assertLess(sum(dark[6:12]), sum(light[6:12]))
        reps = self.regions([5, 5, 5], motif="tetris")
        tr = qcaudio.region_traits(reps, {("s", k): k for k in range(3)})
        self.assertTrue(tr[("s", 0)] is tr[("s", 1)] is tr[("s", 2)])
        m, _ = qcaudio.trait_phrases(reps, tr)
        degrees = [qcaudio.nearest_degree(m[i]) for i in (0, 5, 10)]
        self.assertEqual(np.diff(degrees).tolist(), [1, 1])

    def test_first_note_of_a_shape_is_accented(self):
        regs = self.regions([4, 4, 4, 4, 4, 4, 4, 4])
        tr = qcaudio.region_traits(regs)
        _, g = qcaudio.trait_phrases(regs, tr)
        for k in range(8):
            self.assertEqual(g[4 * k], qcaudio.ACCENT)
            self.assertTrue(all(x == tr[("s", k)]["gain"] for x in g[4 * k + 1:4 * k + 4]))
        self.assertGreater(len({t["gain"] for t in tr.values()}), 1)
        self.assertGreater(len({t["contour"] for t in tr.values()}), 1)

    def test_no_region_keeps_the_climb_and_full_gains_keep_the_score(self):
        m, g = qcaudio.trait_phrases([(None, None, False)] * 6, {})
        self.assertEqual(m, qcaudio.pitches(6))
        a = qcaudio.score(3.0, [0.5, 1.0], midis=[62.0, 64.0])
        self.assertTrue(np.array_equal(a, qcaudio.score(3.0, [0.5, 1.0], midis=[62.0, 64.0], gains=[1.0, 1.0])))

    def test_woven_roads_follow_the_shape_they_are_laid_for(self):
        road = ("group", "#")
        regs = [(("s", 0), ("s", 0), False)] * 4 + [(road, road, False)] + [(("s", 1), ("s", 1), False)] * 4 \
            + [(road, road, False)] + [(("s", 1), ("s", 1), False)] * 2
        tr = qcaudio.region_traits(regs, {("s", 0): 0, ("s", 1): 9, road: 0}, follow={road})
        m, g = qcaudio.trait_phrases(regs, tr)
        for i in (4, 9):
            self.assertLessEqual(abs(qcaudio.nearest_degree(m[i]) - qcaudio.nearest_degree(m[i - 1])), 1)
            self.assertEqual(g[i], qcaudio.FOLLOW_GAIN)
        self.assertLessEqual(abs(qcaudio.nearest_degree(m[10]) - qcaudio.nearest_degree(m[8])), 3)
        placed = [types.SimpleNamespace(cell=(k, 0, 0), kind="road" if r == road else "enclosed")
                  for k, (r, _, _) in enumerate(regs)]
        tags = {(k, 0, 0): types.SimpleNamespace(kind="street" if r == road else "building")
                for k, (r, _, _) in enumerate(regs)}
        self.assertEqual(qcshorts.woven_regions(placed, regs, tags), {road})

    def test_region_heights(self):
        placed = [types.SimpleNamespace(cell=c) for c in [(0, 0, 0), (0, 2, 0), (1, 4, 0)]]
        regs = [(("s", 0), None, False), (("s", 0), None, False), (("s", 1), None, False)]
        self.assertEqual(qcshorts.region_heights(placed, regs), {("s", 0): 1.0, ("s", 1): 4.0})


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

    def test_cover_stills_show_the_whole_build_larger_from_four_corners(self):
        plan, frames, args, split = self.tight("site")
        covers = qcshorts.cover_frames(split, plan["frames"], args, "/x")
        self.assertEqual([os.path.basename(f["path"]) for f in covers],
                         [f"cover{qcshorts.COVER_VERSION}_{c}.png" for c in qcshorts.COVER_CORNERS])
        half_w = 18.0 / args.lens
        half_h = half_w * qcshorts.H / qcshorts.W
        pts = np.concatenate([qcshorts._corners(*qcshorts.unit_box(u)) for u in split.units])
        for f in covers:
            self.assertEqual(f["visible"], list(range(len(split.units))))
            self.assertIsNone(f["moving"])
            self.assertIsNone(f["cage"])
            eye, look = np.array(f["eye"]), np.array(f["look"])
            self.assertLess(np.linalg.norm(eye - look), plan["wide_radius"])     # nearer than the opening
            fwd = (look - eye) / np.linalg.norm(look - eye)
            right = np.cross(fwd, (0, 0, 1))
            right /= np.linalg.norm(right)
            up = np.cross(right, fwd)
            d = pts - eye
            x = (d @ right) / (d @ fwd) / half_w
            y = 0.5 - (d @ up) / (d @ fwd) / (2 * half_h)
            self.assertLessEqual(np.abs(x).max(), 1.0)
            self.assertGreaterEqual(y.min(), qcshorts.SAFE_COVER[0] - 1e-9)
            self.assertLessEqual(y.max(), qcshorts.SAFE_COVER[1] + 1e-9)
            self.assertGreater(max(np.abs(x).max(), (y.max() - y.min()) / (qcshorts.SAFE_COVER[1] - qcshorts.SAFE_COVER[0])),
                               0.9)                                          # and it fills one way

    def test_orbit_is_the_old_turntable(self):
        plan, frames, _, _, _ = self.plan("orbit")
        looks = {tuple(np.round(f["look"], 6)) for f in plan["frames"]}
        self.assertEqual(len(looks), 1)


class RepeatCamera(unittest.TestCase):
    """Batch 8 proposal (#123): the site camera rises over a repeat cut's copies."""

    def plan(self, mode, steps=range(4, 9)):
        split = street()
        args = argparse.Namespace(**{**vars(CAM), "repeat_camera": mode, "repeat_pitch": 65.0,
                                     "repeat_steps": set(steps)})
        frames, hook, dissolve, total, landings, _ = qcshorts.timeline(split, args)
        return qcshorts.build_plan(split, frames, total, args, "/nonexistent"), frames, args, split

    @staticmethod
    def pitch(f):
        d = np.subtract(f["eye"], f["look"])
        return np.degrees(np.arctan2(d[2], np.hypot(d[0], d[1])))

    def test_it_rises_over_the_copies_only_once_smoothly_and_still_loops(self):
        plan, frames, args, split = self.plan("high")
        base = self.plan("none")[0]
        p = np.array([self.pitch(f) for f in plan["frames"]])
        q = np.array([self.pitch(f) for f in base["frames"]])
        mid = [i for i, f in enumerate(frames) if f["moving"] == 6]
        self.assertGreater(p[mid].min(), 60)                       # over the copies: from above
        self.assertLess(q[mid].max(), 55)
        self.assertLess(np.abs(np.diff(p)).max(), 4.0)             # degrees a frame: a crane, no cut
        self.assertEqual(qcshorts.rises(p, 55), 1)
        first = [i for i, f in enumerate(frames) if f["moving"] == 0]
        self.assertTrue(np.allclose(p[first], q[first], atol=1e-6))  # elsewhere: the site camera
        self.assertAlmostEqual(p[0], p[-1], places=4)              # the loop still closes
        self.assertTrue(np.allclose(plan["frames"][0]["look"], plan["frames"][-1]["look"], atol=1e-6))

    def test_every_placement_stays_in_frame_from_above(self):
        plan, frames, args, split = self.plan("high")
        rep = qcshorts.view_report(split, plan, frames, args)
        self.assertEqual(rep["in_frame"], 1.0, rep["out_of_frame"])

    def test_repeat_steps_are_counted_after_the_prelay_moves_roads_first(self):
        units = [types.SimpleNamespace(kind="enclosed", cell=(i, 1, 0), blocks=[(0, 0, 0)], index=i)
                 for i in range(6)]
        units += [types.SimpleNamespace(kind="road", cell=(i, 0, 5), blocks=[(0, 0, 0)], index=6 + i)
                  for i in range(4)]
        units[0].cell = (0, 0, 0)
        split = types.SimpleNamespace(units=units)
        order = types.SimpleNamespace(repeat_cells={(3, 1, 0), (4, 1, 0)})
        pre = qcshorts.prelay(split, 0.5, "qc_test")
        self.assertGreater(pre, 0)
        steps = qcshorts.repeat_steps(split, order)
        self.assertEqual({split.units[n].cell for n in steps}, order.repeat_cells)

    def test_none_is_the_site_camera(self):
        a = self.plan("none")[0]
        b = CameraPath().plan("site")[0]
        self.assertEqual([f["eye"] for f in a["frames"]], [f["eye"] for f in b["frames"]])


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


class StaleFrames(unittest.TestCase):
    """Frames are reused by folder; the mesh key re-renders them when the baked meshes change."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "frames", "abcd1234")
        self.tex = os.path.join(self.tmp.name, "textures")
        os.makedirs(self.tex)
        with open(os.path.join(self.tex, "stone.png"), "wb") as f:
            f.write(b"stone v1")

    def tearDown(self):
        self.tmp.cleanup()

    def frame(self, n):
        os.makedirs(self.dir, exist_ok=True)
        with open(os.path.join(self.dir, f"f{n:05d}.png"), "wb") as f:
            f.write(b"x")

    def key(self, verts=0.0, tex=b"stone v1"):
        with open(os.path.join(self.tex, "stone.png"), "wb") as f:
            f.write(tex)
        arrays = {"verts": np.full((2, 4, 3), verts, np.float32), "mat": np.zeros(2, np.int32)}
        return qcshorts.mesh_key(arrays, [{"id": 0, "texture": "stone", "file": "stone.png"}], self.tex)

    def test_key_follows_geometry_and_texture_files_only(self):
        self.assertEqual(self.key(), self.key())
        self.assertNotEqual(self.key(), self.key(verts=1.0))
        self.assertNotEqual(self.key(), self.key(tex=b"stone v2"))

    def test_a_folder_from_before_the_key_keeps_its_frames(self):
        self.frame(0)
        self.frame(1)
        self.assertEqual(qcshorts.stale_frames(self.dir, self.key()), 0)
        self.assertEqual(len([f for f in os.listdir(self.dir) if f.endswith(".png")]), 2)

    def test_same_meshes_keep_frames_new_meshes_delete_them(self):
        k = self.key()
        qcshorts.stale_frames(self.dir, k)
        self.frame(0)
        self.assertEqual(qcshorts.stale_frames(self.dir, k), 0)
        self.assertEqual(qcshorts.stale_frames(self.dir, self.key(verts=1.0)), 1)
        self.assertEqual([f for f in os.listdir(self.dir) if f.endswith(".png")], [])
        self.frame(0)
        self.assertEqual(qcshorts.stale_frames(self.dir, self.key(verts=1.0)), 0)


class Batch8(unittest.TestCase):
    """T72: batch 8's flags switch on whole shapes; the town shows tinted lots as their twins."""

    def test_batch8_flags(self):
        plain = argparse.Namespace(swaps="wide", cuts="six", stages="puzzle", tint="none", repeat_camera="none")
        self.assertFalse(qcshorts.batch8_flags(plain))
        for k, v in (("swaps", "capped"), ("cuts", "nine"), ("cuts", "tetris"), ("stages", "real"),
                     ("tint", "regions"), ("repeat_camera", "high")):
            self.assertTrue(qcshorts.batch8_flags(argparse.Namespace(**{**vars(plain), k: v})), k)

    def test_town_shows_a_listed_lot_as_its_twin(self):
        import tempfile
        import qctown
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "qc_a_tinted.schem"), "w").close()
            open(os.path.join(d, "qc_b_tinted.schem"), "w").close()      # a review clip's twin
            plan = dict(lots=["qc_a", "qc_b", "qc_c"], tinted=["qc_a", "qc_c"])
            self.assertEqual(qctown.source(plan, "qc_a", d), ("qc_a_tinted", None))
            self.assertEqual(qctown.source(plan, "qc_b", d), ("qc_b", None))     # not listed: plain
            src, note = qctown.source(plan, "qc_c", d)                        # listed, no twin
            self.assertEqual(src, "qc_c")
            self.assertIn("missing", note)
            self.assertEqual(qctown.source(dict(lots=["qc_a"]), "qc_a", d), ("qc_a", None))

    def test_town_json_loads_with_a_tinted_list(self):
        import qctown
        plan = qctown.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "town.json"))
        self.assertIsInstance(plan["tinted"], list)
        self.assertTrue(set(plan["tinted"]) <= set(plan["lots"]))

