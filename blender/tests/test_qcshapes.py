"""The puzzle order (--order shapes): its rules, not its looks."""
import collections
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(ROOT, "quarterchunk")]

import qcsemantic          # noqa: E402
import qcshapes            # noqa: E402
import qcsplit             # noqa: E402
from test_qcsplit import tower     # noqa: E402

SE = lambda progress: qcsemantic.view_dir(45)      # noqa: E731


def tag(group, role="ground floor", kind="building"):
    return qcsemantic.Tag(group, group.upper(), kind, role, "stone", {"stone": 1.0})


def block(x0, z0, w, d, h):
    return {(x, y, z) for x in range(x0, x0 + w) for z in range(z0, z0 + d) for y in range(h)}


class District(unittest.TestCase):
    """A hall 12x6x3, a court 7x7x2, a tower 3x3x6 and a row 10x2x2, streets between, and a
    bridge over the street from the hall to the court."""

    def setUp(self):
        groups = {"h": block(0, 0, 12, 6, 3), "c": block(14, 0, 7, 7, 2),
                  "t": block(0, 8, 3, 3, 6), "r": block(5, 8, 10, 2, 2)}
        self.enclosed = set().union(*groups.values()) | {(12, 1, 2), (13, 1, 2)}
        self.roads = {(x, 0, 6) for x in range(0, 22)} | {(12, 0, z) for z in range(0, 6)} | \
                     {(13, 0, z) for z in range(0, 6)} | {(4, 0, z) for z in range(7, 12)}
        self.roads -= self.enclosed
        self.tags = {c: tag(g) for g, cs in groups.items() for c in cs}
        self.tags[(12, 1, 2)] = self.tags[(13, 1, 2)] = tag("h", "bridge")
        self.tags.update({c: tag("#", "street", "street") for c in self.roads})
        self.order = qcshapes.shapes_order(self.tags, SE, "qc_district")
        self.seq = self.order(self.enclosed, self.roads, set(), "SE")
        self.body = self.enclosed

    def test_every_cell_once(self):
        self.assertEqual(sorted(self.seq), sorted(self.enclosed | self.roads))

    def test_more_than_fifteen_pieces_none_over_a_fifth(self):
        # the essay, rewritten 2026-12-06: "more than 15" shapes, the largest at most 20%
        st = self.order.stats
        self.assertGreaterEqual(st["pieces"], 16)
        self.assertLessEqual(st["pieces"], 24)
        self.assertLessEqual(st["largest"], 0.20)
        for _, cells, _ in self.order.pieces:
            self.assertLessEqual(len(cells), 0.20 * len(self.body))

    def test_never_disconnected_from_the_ground(self):
        ground = qcshapes.ground_cells(self.enclosed | self.roads)
        self.assertTrue(qcshapes.connected_prefixes(self.seq, ground))

    def test_the_same_name_gives_the_same_puzzle(self):
        again = qcshapes.shapes_order(self.tags, SE, "qc_district")(self.enclosed, self.roads, set(), "SE")
        other = qcshapes.shapes_order(self.tags, SE, "qc_elsewhere")(self.enclosed, self.roads, set(), "SE")
        self.assertEqual(again, self.seq)
        self.assertNotEqual(other, self.seq)

    def test_whole_keeps_every_shape_one_part(self):
        # batch 8 (T72): with whole=True no shape is left in two parts by the boundary jitter
        for name in ("qc_district", "qc_district#1", "qc_district#2", "qc_elsewhere"):
            order = qcshapes.shapes_order(self.tags, SE, name, whole=True)
            seq = order(self.enclosed, self.roads, set(), "SE")
            self.assertEqual(sorted(seq), sorted(self.enclosed | self.roads))
            for _, cells, _ in order.shapes:
                self.assertEqual(len(qcsplit._components(cells)), 1, name)

    def test_randomness_is_there(self):
        st = self.order.stats
        self.assertGreater(st["swaps"], 0)
        self.assertGreater(st["jittered"], 0)
        self.assertGreater(len(set(st["processes"])), 2)
        for a, b in zip(st["processes"], st["processes"][1:]):
            self.assertNotEqual(a, b)                      # never the same process twice running

    def test_capped_swaps_keep_the_rules(self):
        order = qcshapes.shapes_order(self.tags, SE, "qc_district", **qcshapes.SWAPS["capped"])
        seq = order(self.enclosed, self.roads, set(), "SE")
        self.assertEqual(sorted(seq), sorted(self.enclosed | self.roads))
        self.assertLessEqual(order.stats["pair_swaps"], 2)
        self.assertGreater(order.stats["swaps"], 0)
        self.assertLess(order.stats["swaps"], self.order.stats["swaps"])   # chance 0.3, not 0.6
        ground = qcshapes.ground_cells(self.enclosed | self.roads)
        self.assertTrue(qcshapes.connected_prefixes(seq, ground))

    def test_the_bridge_comes_after_both_ends(self):
        bridge = min(self.seq.index((12, 1, 2)), self.seq.index((13, 1, 2)))
        self.assertLess(self.seq.index((11, 1, 2)), bridge)
        self.assertLess(self.seq.index((14, 1, 2)), bridge)

    def test_the_structures_are_interleaved_not_one_after_another(self):
        rooms = [self.tags[c].group for c in self.seq if c in self.enclosed]
        runs = sum(1 for a, b in zip(rooms, rooms[1:]) if a != b) + 1
        self.assertGreater(runs, 4)                         # semantic would give 4 runs


class RepeatCuts(District):
    """Batch 8 (#123): tetris, chessboard and boxes, cuts into copies of one shape."""

    def run_cut(self, cut, **kw):
        order = qcshapes.shapes_order(self.tags, SE, "qc_district", cuts=cut, **kw)
        return order, order(self.enclosed, self.roads, set(), "SE")

    def test_each_repeat_cut_keeps_every_rule(self):
        ground = qcshapes.ground_cells(self.enclosed | self.roads)
        for cut in qcshapes.REPEATS + ("nine",):
            order, seq = self.run_cut(cut)
            self.assertEqual(sorted(seq), sorted(self.enclosed | self.roads), cut)
            self.assertGreaterEqual(order.stats["pieces"], 16, cut)
            self.assertLessEqual(order.stats["largest"], 0.20, cut)
            self.assertTrue(qcshapes.connected_prefixes(seq, ground), cut)
            for _, cells, _ in order.pieces:              # copies whole (jitter may split the rest)
                if cells[0] in order.repeat_cells:
                    self.assertEqual(len(qcsplit._components(cells)), 1, cut)
            if cut != "nine":
                self.assertTrue(order.stats["repeats"], cut)
                self.assertTrue(order.repeat_cells, cut)

    def test_copies_are_built_one_after_another_in_one_process(self):
        for cut in qcshapes.REPEATS:
            order, _ = self.run_cut(cut)
            suites = collections.defaultdict(list)
            for n, (_, cells, proc) in enumerate(order.pieces):
                if cells[0] in order.repeat_cells:
                    suites[order.metas_by_cell[cells[0]]["suite"]].append((n, proc))
            for runs in suites.values():
                at = [n for n, _ in runs]
                self.assertEqual(at, list(range(at[0], at[0] + len(at))), cut)    # back to back
                self.assertEqual(len({proc for _, proc in runs}), 1, cut)          # the same way

    def test_boxes_on_a_block_are_equal_boxes(self):
        cells = sorted(block(0, 0, 12, 6, 3))
        pieces, metas = qcshapes._repeat_cut(cells, "boxes", 6, 40, random.Random(1))
        self.assertGreaterEqual(len(pieces), 6)
        self.assertEqual(len({len(p) for p in pieces}), 1)
        shapes = {tuple(sorted((c[0] - min(p)[0], c[1] - min(q[1] for q in p), c[2] - min(q[2] for q in p))
                               for c in p)) for p in pieces}
        self.assertEqual(len(shapes), 1)

    def test_chessboard_dark_squares_rise_before_light_ones_in_each_tier(self):
        cells = sorted(block(0, 0, 12, 12, 2))
        pieces, metas = qcshapes._repeat_cut(cells, "chessboard", 8, 60, random.Random(1))
        self.assertEqual({m["cls"] for m in metas}, {"dark", "light"})
        at = qcshapes.suite_order(pieces, metas, qcsemantic.view_dir(45))
        seen = [(metas[n]["tier"], metas[n]["phase"]) for n in at]
        self.assertEqual(seen, sorted(seen))
        for n, m in enumerate(metas):                     # squares that touch alternate colour
            for k, o in enumerate(metas):
                if m["tier"] == o["tier"] and m["at"] != o["at"] and \
                        abs(m["at"][0] - o["at"][0]) + abs(m["at"][1] - o["at"][1]) == 1:
                    self.assertNotEqual(m["cls"], o["cls"])

    def test_tetris_tiles_with_two_or_three_kinds_of_four_square_pieces(self):
        minos = {(x, z) for x in range(8) for z in range(6)}
        for seed in range(5):
            rng = random.Random(seed)
            kinds = ["L"] + rng.sample(["I", "O", "S", "T"], 1 + seed % 2)
            tiles, kind_of, left = qcshapes._tile(minos, kinds, rng)
            self.assertEqual(set(tiles), minos)              # every square in a tile
            self.assertEqual(left, 0, kinds)                 # with L, a 8x6 block tiles exactly
            self.assertEqual(set(collections.Counter(tiles.values()).values()), {4})
            self.assertTrue(set(kind_of.values()) <= set(kinds))

    def test_copies_are_not_jittered(self):
        order, _ = self.run_cut("boxes")
        self.assertEqual(order.stats["jittered"], 0)


class RealLifeOrder(unittest.TestCase):
    """Batch 8 (#124): ground storeys and foundations, then frames, then walls, floors, roofs."""

    def setUp(self):
        self.cells = tower(4, 3, 3) | tower(3, 2, 2, (48, 0, 0))
        first = qcsplit.split(self.cells, order="weave")
        self.tags = qcsemantic.tag_units(first, {p: "minecraft:stone" for p in self.cells})
        self.order = qcshapes.shapes_order(self.tags, SE, "qc_test", stages="real")
        self.raw = qcsplit.split(self.cells, order=self.order)
        self.split = qcshapes.restage(self.raw, self.order.stage3, self.order.shape_of)
        self.j0 = min(u.cell[1] for u in self.split.units)

    def test_every_block_once(self):
        got = [p for u in self.split.units for p in u.blocks]
        self.assertEqual(len(got), len(self.cells))
        self.assertEqual(set(got), self.cells)

    def test_the_three_stages_follow_each_other(self):
        a, b, c = self.split.stage_steps
        self.assertEqual(a + b + c, len(self.split.units))
        self.assertGreater(b, 0)
        self.assertGreater(c, 0)
        units = self.split.units
        for u in units[:a]:                                # 1: the ground storey, whole
            self.assertEqual(u.cell[1], self.j0)
        for u in units[a:a + b]:                           # 2: frameworks, only edge blocks, above it
            self.assertGreater(u.cell[1], self.j0)
            self.assertTrue(all(any(qcshapes.on_frame(p, c, self.split.lattice)
                                    for c in self.order.stage3) for p in u.blocks))
        for u in units[a + b:]:                            # 3: walls, floors and roofs above it
            self.assertGreater(u.cell[1], self.j0)

    def test_a_shapes_framework_is_one_step_and_stands(self):
        a, b, c = self.split.stage_steps
        shapes = {self.order.shape_of[c] for c in self.order.stage3 if c in self.order.shape_of}
        self.assertEqual(b, len(shapes))
        y0 = min(p[1] for p in self.cells)
        placed = {p for u in self.split.units[:a] for p in u.blocks}
        for u in self.split.units[a:]:                     # after every step, every block placed is
            placed |= set(u.blocks)                        # joined to the ground through placed blocks
            seen, todo = set(), [p for p in placed if p[1] == y0]
            seen.update(todo)
            while todo:
                q = todo.pop()
                for n in qcshapes._nbrs(q):
                    if n in placed and n not in seen:
                        seen.add(n)
                        todo.append(n)
            self.assertEqual(len(seen), len(placed))

    def test_puzzle_is_unchanged(self):
        plain = qcshapes.shapes_order(self.tags, SE, "qc_test")
        again = qcshapes.shapes_order(self.tags, SE, "qc_test", stages="puzzle")
        a = qcsplit.split(self.cells, order=plain)
        b = qcshapes.restage(qcsplit.split(self.cells, order=again), again.stage3, again.shape_of)
        self.assertEqual([(u.cell, sorted(u.blocks)) for u in a.units], [(u.cell, sorted(u.blocks)) for u in b.units])


class Pieces(unittest.TestCase):
    def test_every_template_covers_its_cells_in_connected_pieces(self):
        cells = sorted(block(0, 0, 12, 8, 2))
        for t in qcshapes.TEMPLATES:
            parts = qcshapes._mend(qcshapes._template_cut(cells, t, 5, random.Random(1)), len(cells))
            self.assertEqual(sorted(c for p in parts for c in p), cells, t)
            for p in parts:
                self.assertEqual(len(qcsplit._components(p)), 1, t)

    def test_jitter_never_grows_a_piece_past_the_cap(self):
        # two 10-unit strips side by side, cap 10: no boundary unit may move, at any share
        a = [(x, 0, 0) for x in range(10)]
        b = [(x, 0, 1) for x in range(10)]
        out, moved = qcshapes.jitter([("g", a), ("g", b)], random.Random(1), share=1.0, cap=10)
        self.assertEqual(moved, 0)
        self.assertEqual(sorted(map(len, (p for _, p in out))), [10, 10])
        out, moved = qcshapes.jitter([("g", a), ("g", b)], random.Random(1), share=1.0, cap=14)
        self.assertGreater(moved, 0)
        self.assertLessEqual(max(len(p) for _, p in out), 14)

    def test_jitter_whole_never_splits_a_shape_in_two(self):
        # two 1-wide strips side by side: taking any middle unit cuts a strip in two
        a = [(x, 0, 0) for x in range(12)]
        b = [(x, 0, 1) for x in range(12)]
        loose = [qcshapes.jitter([("g", a), ("g", b)], random.Random(s), share=0.5)[0] for s in range(20)]
        self.assertTrue(any(len(qcsplit._components(p)) > 1 for out in loose for _, p in out))
        for s in range(20):
            out, moved = qcshapes.jitter([("g", a), ("g", b)], random.Random(s), share=0.5, whole=True)
            self.assertEqual(sorted(c for _, p in out for c in p), sorted(a + b))
            for _, p in out:
                self.assertEqual(len(qcsplit._components(p)), 1, s)

    def test_jitter_whole_still_moves_boundary_units(self):
        a = sorted(block(0, 0, 6, 3, 2))
        b = sorted(block(0, 3, 6, 3, 2))
        out, moved = qcshapes.jitter([("g", a), ("g", b)], random.Random(2), share=0.5, whole=True)
        self.assertGreater(moved, 0)
        for _, p in out:
            self.assertEqual(len(qcsplit._components(p)), 1)

    def test_a_slim_tower_is_cut_by_height(self):
        cells = sorted(block(0, 0, 1, 2, 12))
        parts = qcshapes._template_cut(cells, "stripes", 3, random.Random(1))
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(len({c[1] for c in p}) == 4 for p in parts))

    def test_every_process_raises_a_unit_after_the_one_under_it(self):
        cells = block(0, 0, 5, 4, 3)
        for proc in qcshapes.PROCESSES:
            seq = qcshapes.raise_piece(cells, proc, qcsemantic.view_dir(45), None)
            self.assertEqual(sorted(seq), sorted(cells), proc)
            at = {c: n for n, c in enumerate(seq)}
            for c in cells:
                if c[1]:
                    self.assertLess(at[(c[0], c[1] - 1, c[2])], at[c], proc)

    def test_swaps_stay_within_five_steps(self):
        seq = list(range(200))
        out, swaps = qcshapes.swap_near(seq, random.Random(3))
        self.assertGreater(swaps, 20)
        self.assertEqual(sorted(out), seq)
        self.assertTrue(all(abs(v - n) <= 5 for n, v in enumerate(out)))

    def test_capped_swaps_stay_within_four_steps_and_two_per_pair_of_shapes(self):
        # batch 8 (#122): reach 4, chance 0.3, at most 2 swaps between any two shapes
        seq = list(range(400))
        shape_of = {c: c // 5 for c in seq}             # 80 shapes of 5, so many swaps cross
        pairs = collections.Counter()
        out, swaps = qcshapes.swap_near(seq, random.Random(3), shape_of=shape_of, pairs=pairs,
                                        **{k: v for k, v in qcshapes.SWAPS["capped"].items()
                                           if k != "swap_p"}, p=qcshapes.SWAPS["capped"]["swap_p"])
        self.assertEqual(sorted(out), seq)
        self.assertTrue(all(abs(v - n) <= 4 for n, v in enumerate(out)))
        self.assertGreater(swaps, 20)
        self.assertLessEqual(max(pairs.values()), 2)
        # the cap binds: with every shape the same pair (2 shapes), only 2 swaps may cross
        two = {c: c % 2 for c in seq}
        pairs = collections.Counter()
        out, swaps = qcshapes.swap_near(seq, random.Random(3), p=1.0, reach=1, shape_of=two,
                                        pair_cap=2, pairs=pairs)
        self.assertEqual(sum(pairs.values()), 2)
        self.assertEqual(swaps, 2)

    def test_swaps_inside_one_shape_are_not_capped(self):
        seq = list(range(100))
        pairs = collections.Counter()
        out, swaps = qcshapes.swap_near(seq, random.Random(1), p=1.0, reach=2,
                                        shape_of={c: 0 for c in seq}, pair_cap=2, pairs=pairs)
        self.assertGreater(swaps, 20)
        self.assertEqual(sum(pairs.values()), 0)

    def test_a_unit_is_never_placed_under_one_already_standing(self):
        ground = {(0, 0, 0), (1, 0, 0)}
        out, held = qcshapes.grounded([(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)], ground)
        self.assertEqual(held, 1)
        self.assertLess(out.index((1, 0, 0)), out.index((1, 1, 0)))

    def test_a_swap_never_puts_a_unit_behind_or_under_a_later_one(self):
        v = qcsemantic.view_dir(45)
        seq = [(x, y, z) for y in range(3) for x in range(6) for z in range(6)]
        out, swaps = qcshapes.swap_near(seq, random.Random(5), p=0.9, view=lambda t: v)
        self.assertGreater(swaps, 0)
        for n, c in enumerate(seq):
            if out[n] != c:                       # c moved: where did it go?
                m = out.index(c)
                if m > n:                         # went later, out[n] came earlier
                    self.assertGreaterEqual(c[1], out[n][1])
                    self.assertGreaterEqual((c[0] - out[n][0]) * v[0] + (c[2] - out[n][2]) * v[1], -0.5)

    def test_the_physics_pass_holds_a_floating_unit_back(self):
        ground = {(0, 0, 0)}                      # (1, 1, 0) juts out over nothing
        out, held = qcshapes.grounded([(1, 1, 0), (0, 0, 0), (0, 1, 0)], ground)
        self.assertEqual(held, 1)
        self.assertTrue(qcshapes.connected_prefixes(out, ground))
        self.assertEqual(out.index((1, 1, 0)), 2)            # placed as soon as it touches (0, 1, 0)


class Pipeline(unittest.TestCase):
    def test_the_split_accepts_the_order(self):
        cells = tower(3, 2, 2) | tower(2, 3, 1, (40, 0, 0))
        first = qcsplit.split(cells, order="weave")
        tags = qcsemantic.tag_units(first, {p: "minecraft:stone" for p in cells})
        s = qcsplit.split(cells, order=qcshapes.shapes_order(tags, SE, "qc_test"))
        self.assertEqual(sorted(u.cell for u in s.units), sorted(u.cell for u in first.units))
        self.assertEqual(sum(len(u.blocks) for u in s.units), len(cells))

    def test_semantic_weave_is_the_shared_one(self):
        seq = [(0, 0, 0), (3, 0, 0)]
        flat = {(1, 0, 0), (4, 0, 1)}
        self.assertEqual(qcsemantic.weave(seq, flat, SE), [(1, 0, 0), (0, 0, 0), (4, 0, 1), (3, 0, 0)])


class Spread(District):
    """--shape-order spread (T143; user, 2026-12-21: "the shapes need to be more independent"):
    every rule of the puzzle order still holds (the inherited tests), and the shapes stand apart."""

    def setUp(self):
        super().setUp()
        self.far = self.order
        self.order = qcshapes.shapes_order(self.tags, SE, "qc_district", spread=True)
        self.seq = self.order(self.enclosed, self.roads, set(), "SE")

    def test_randomness_is_there(self):
        # no jitter and no swaps between shapes: both blur a shape's outline
        st = self.order.stats
        self.assertEqual((st["jittered"], st["cross_swaps"]), (0, 0))
        self.assertGreater(st["swaps"], 0)

    def test_the_same_name_gives_the_same_puzzle(self):
        order = lambda n: qcshapes.shapes_order(self.tags, SE, n, spread=True)      # noqa: E731
        again = order("qc_district")(self.enclosed, self.roads, set(), "SE")
        self.assertEqual(self.seq, again)
        self.assertNotEqual(self.seq, order("qc_other")(self.enclosed, self.roads, set(), "SE"))

    def test_shapes_stand_further_apart_than_far_first(self):
        far, spread = self.far.stats["apart"], self.order.stats["apart"]
        self.assertGreater(qcshapes.apart_score(spread), qcshapes.apart_score(far))
        self.assertLessEqual(spread["next"], 0.2)

    def test_a_shape_is_finished_before_the_next_starts(self):
        # but for units the physics holds back: few
        body = [self.order.shape_of[c] for c in self.seq if isinstance(self.order.shape_of.get(c), int)]
        runs = 1 + sum(1 for a, b in zip(body, body[1:]) if a != b)
        self.assertLessEqual(runs, len(set(body)) + 2 * self.order.stats["held"])

    def test_every_cut_and_the_real_stages_keep_the_ground_rule(self):
        ground = qcshapes.ground_cells(self.enclosed | self.roads)
        for cuts in qcshapes.CUTS:
            for seed in ("a", "b", "c"):
                o = qcshapes.shapes_order(self.tags, SE, seed, cuts=cuts, spread=True)
                seq = o(self.enclosed, self.roads, set(), "SE")
                self.assertEqual(sorted(seq), sorted(self.enclosed | self.roads))
                self.assertTrue(qcshapes.connected_prefixes(seq, ground), (cuts, seed))
        o = qcshapes.shapes_order(self.tags, SE, "a", stages="real", spread=True)
        self.assertEqual(sorted(o(self.enclosed, self.roads, set(), "SE")), sorted(self.enclosed | self.roads))


class Apart(unittest.TestCase):
    COLUMNS = [[(x, y, 0) for y in range(3)] for x in range(8)]

    def test_a_sweep_and_islands(self):
        sweep = qcshapes.apart(self.COLUMNS)
        self.assertAlmostEqual(sweep["sweep"], 1.0)
        self.assertEqual((sweep["next"], sweep["clear"]), (1.0, 0.0))
        islands = qcshapes.apart([self.COLUMNS[n] for n in (4, 0, 6, 2, 5, 1, 7, 3)])
        self.assertEqual((islands["next"], islands["clear"]), (0.0, 1.0))
        self.assertGreater(qcshapes.apart_score(islands), qcshapes.apart_score(sweep) + 1)

    def test_blocked_asks_what_grounded_asks(self):
        build = {(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)}
        ground = {(0, 0, 0), (1, 0, 0)}
        self.assertEqual(qcshapes.blocked([(0, 1, 0), (1, 1, 0)], set(), ground, build), 1.0)
        self.assertEqual(qcshapes.blocked([(0, 1, 0), (1, 1, 0)], {(0, 0, 0)}, ground, build), 0.5)
        self.assertEqual(qcshapes.blocked([(0, 0, 0), (0, 1, 0)], set(), ground, build), 0.0)


class Pairs(unittest.TestCase):
    def split(self):
        units = [qcsplit.Unit((x, 0, z), "enclosed", [(8 * x, 0, 8 * z)], 1) for z in (0, 5) for x in range(10)]
        for n, u in enumerate(units):
            u.index = n
        return qcsplit.Split((0, 0, 0), (1, 1, 1), units)

    def test_pairs_only_as_many_as_needed_neighbours_of_one_shape(self):
        s = self.split()
        blocks = sorted(p for u in s.units for p in u.blocks)
        self.assertEqual(qcshapes.pair_steps(s, 2, 14, lambda u: u.cell[2]), 4)
        self.assertEqual(len(s.units) - 2, 14)
        self.assertEqual(sorted(p for u in s.units for p in u.blocks), blocks)
        self.assertEqual([u.index for u in s.units], list(range(16)))
        for u in s.units:
            if u.cells:
                a, b = u.cells
                self.assertEqual((abs(a[0] - b[0]), a[2]), (1, b[2]))

    def test_nothing_to_do_and_no_more_than_there_are(self):
        s = self.split()
        self.assertEqual(qcshapes.pair_steps(s, 0, 20, lambda u: 0), 0)
        self.assertEqual(qcshapes.pair_steps(s, 0, 1, lambda u: u.cell[2]), 10)

    def test_a_pair_shares_one_cage(self):
        import qcfilm
        s = self.split()
        qcshapes.pair_steps(s, 0, 19, lambda u: u.cell[2])
        (lo, hi), = [b for u, b in zip(s.units, qcfilm.unit_boxes(s)) if u.cells]
        self.assertEqual(hi[0] - lo[0], 2 * qcsplit.PITCH + 1)

    def test_shape_ends_skip_roads_and_stragglers(self):
        U = lambda c: qcsplit.Unit(c, "enclosed", [], 1)             # noqa: E731
        cells = [(0, 0, 0), (0, 1, 0), (9, 0, 9), (0, 2, 0), (5, 0, 0), (0, 3, 0), (5, 1, 0), (5, 2, 0), (5, 3, 0)]
        shape_of = {c: c[0] for c in cells if c[0] != 9}
        self.assertEqual(qcshapes.shape_ends([U(c) for c in cells], shape_of), {3, 8})


if __name__ == "__main__":
    unittest.main()
