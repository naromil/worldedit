"""QC unit recovery, checked against qcmodel layouts whose real units are known."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(ROOT, "quarterchunk")]

import qcmodel as Q        # noqa: E402
import qcsplit             # noqa: E402


def tower(w, h, d, shift=(0, 0, 0)):
    lay = Q.Layout()
    for dx in range(w):
        for dz in range(d):
            for layer in range(1, h + 1):
                walls = []
                if dx > 0: walls.append("west")
                if dx < w - 1: walls.append("east")
                if dz > 0: walls.append("north")
                if dz < d - 1: walls.append("south")
                lay.add(dx, layer, dz, Q.QCUnit(walls=tuple(walls), gates=tuple(walls)))
    return {(x + shift[0], y + shift[1], z + shift[2]) for (x, y, z) in Q.export(lay)}


class SplitTest(unittest.TestCase):
    def test_recovers_every_real_unit_on_any_residue(self):
        for shift in ((0, 0, 0), (3, 5, 2), (7, 1, 6)):
            s = qcsplit.split(tower(3, 2, 2, shift))
            self.assertEqual(s.counts().get("enclosed"), 12, shift)
            lat = tuple((shift[i]) % 8 for i in range(3))
            self.assertEqual(s.lattice, lat)

    def test_explicit_lattice_is_honoured(self):
        s = qcsplit.split(tower(2, 1, 2), lattice=(0, 0, 0))
        self.assertEqual(s.lattice, (0, 0, 0))
        self.assertEqual(s.counts().get("enclosed"), 4)

    def test_every_block_lands_in_exactly_one_unit(self):
        cells = tower(3, 2, 2, (3, 5, 2))
        s = qcsplit.split(cells)
        seen = [p for u in s.units for p in u.blocks]
        self.assertEqual(len(seen), len(cells))
        self.assertEqual(set(seen), cells)

    def test_order_climbs_and_comes_toward_the_camera(self):
        s = qcsplit.split(tower(3, 3, 3))
        enclosed = [u for u in s.units if u.kind == "enclosed"]
        storeys = [u.cell[1] for u in enclosed]
        self.assertEqual(storeys, sorted(storeys))
        first_storey = [u for u in enclosed if u.cell[1] == storeys[0]]
        rows = [u.cell[2] for u in first_storey]
        self.assertEqual(rows, sorted(rows))             # SE camera: north row first
        rows_nw = [u.cell[2] for u in qcsplit.split(tower(3, 1, 3), yaw="NW").units]
        self.assertEqual(rows_nw, sorted(rows_nw, reverse=True))

    def test_consecutive_units_in_a_storey_touch(self):
        units = [u for u in qcsplit.split(tower(4, 1, 3)).units if u.kind == "enclosed"]
        for a, b in zip(units, units[1:]):
            dist = sum(abs(a.cell[i] - b.cell[i]) for i in range(3))
            self.assertEqual(dist, 1, (a.cell, b.cell))

    def test_buildings_finish_one_at_a_time(self):
        cells = tower(1, 2, 1) | tower(1, 2, 1, (32, 0, 0))
        s = qcsplit.split(cells, order="building")
        xs = [u.cell[0] for u in s.units if u.kind == "enclosed"]
        self.assertEqual(xs, sorted(xs))
        s = qcsplit.split(cells, order="storey")
        storeys = [u.cell[1] for u in s.units if u.kind == "enclosed"]
        self.assertEqual(storeys, sorted(storeys))

    def test_road_floor_is_a_road_and_stays_out_of_the_building(self):
        cells = tower(1, 1, 1)
        road = {(x, 0, z) for x in range(9, 16) for z in range(1, 8)}   # a 7-wide road cell east
        s = qcsplit.split(cells | road, lattice=(0, 0, 0))
        roads = [u for u in s.units if u.kind == "road"]
        self.assertEqual(len(roads), 1)
        self.assertTrue(road <= set(roads[0].blocks))
        self.assertEqual(s.units[0].kind, "road")        # the street is laid first

    def test_weave_lays_each_road_just_before_the_unit_it_touches(self):
        cells = tower(1, 1, 1) | tower(1, 1, 1, (32, 0, 0))
        near = {(x, 0, z) for x in range(9, 16) for z in range(1, 8)}     # beside the first tower
        far = {(x, 0, z) for x in range(41, 48) for z in range(1, 8)}     # beside the second
        s = qcsplit.split(cells | near | far, lattice=(0, 0, 0), order="weave")
        self.assertEqual([u.kind for u in s.units], ["road", "enclosed", "road", "enclosed"])
        self.assertEqual(sum(len(u.blocks) for u in s.units), len(cells | near | far))
        b = qcsplit.split(cells | near | far, lattice=(0, 0, 0), order="building")
        self.assertEqual(sorted(u.cell for u in s.units), sorted(u.cell for u in b.units))

    def test_a_road_cell_with_a_hedge_is_still_one_step(self):
        road = {(x, 0, z) for x in range(1, 8) for z in range(1, 8)}
        hedge = {(x, 1, 1) for x in range(1, 8)} | {(x, 1, 7) for x in range(1, 8)}
        s = qcsplit.split(road | hedge, lattice=(0, 0, 0))
        self.assertEqual([u.kind for u in s.units], ["road"])
        self.assertEqual([u.index for u in s.units], [0])
        self.assertEqual(set(s.units[0].blocks), road | hedge)

    def test_roof_above_the_shell_is_its_own_last_step(self):
        cells = tower(1, 1, 1)
        top = max(c[1] for c in cells)
        roof = {(x, top + 3, z) for x in range(2, 7) for z in range(2, 7)}
        s = qcsplit.split(cells | roof, lattice=(0, 0, 0))
        self.assertEqual(s.units[-1].kind, "misc")
        self.assertTrue(roof <= set(s.units[-1].blocks))

    def test_a_detached_piece_up_high_waits_for_the_building(self):
        # East Quarter: a rooftop beam in a cell of its own, on the far side, was placed first
        cells = tower(2, 2, 2, (16, 0, 16))
        top = max(c[1] for c in cells)
        beam = {(x, top + 10, 4) for x in range(1, 8)} | {(4, top + 10, z) for z in range(1, 8)}
        s = qcsplit.split(cells | beam, lattice=(0, 0, 0))
        self.assertTrue(beam <= set(s.units[-1].blocks))
        self.assertEqual(s.units[0].kind, "enclosed")

    def test_a_sliver_too_small_for_a_step_joins_a_unit(self):
        cells = tower(1, 1, 1)
        top = max(c[1] for c in cells)
        s = qcsplit.split(cells | {(4, top + 4, 4)}, lattice=(0, 0, 0))
        self.assertEqual(len(s.units), 1)

    def test_a_gap_between_cornices_is_not_a_room(self):
        # two rings of decoration 3 wide on a gap cell's planes: 54+ blocks, nothing in the middle
        ring = {(x, y, z) for x in range(9) for z in range(9) for y in (0, 8)
                if x <= 2 or x >= 6}
        s = qcsplit.split(ring, lattice=(0, 0, 0), min_unit=1)
        self.assertEqual(s.counts().get("enclosed"), None)

    def test_a_unit_is_known_by_its_framework_not_its_floor(self):
        cells = tower(1, 2, 1)
        mid = sorted({p[1] for p in cells})[len({p[1] for p in cells}) // 2]
        y = min(p[1] for p in cells if p[1] >= mid and p[1] % 8 == 0)      # the shared plane
        inside = lambda p: p[1] == y and 1 <= p[0] <= 7 and 1 <= p[2] <= 7  # noqa: E731
        well = {p for p in cells if inside(p) and 2 <= p[0] <= 6 and 3 <= p[2] <= 5}
        hall = {p for p in cells if inside(p)}
        for label, gone in (("stairwell", well), ("no floor at all", hall)):
            s = qcsplit.split(cells - gone, lattice=(0, 0, 0))
            self.assertEqual(s.counts().get("enclosed"), 2, label)

    def test_a_street_between_buildings_is_not_a_unit(self):
        cells = tower(1, 1, 1) | tower(1, 1, 1, (16, 0, 0))
        cells |= {(x, 8, z) for x in range(8, 17) for z in range(0, 9)}       # the street's floor
        s = qcsplit.split(cells, lattice=(0, 0, 0))
        self.assertEqual(s.counts().get("enclosed"), 2)
        self.assertEqual(s.counts().get("road"), 1)

    def test_brickworks_units_match_its_own_layout(self):
        sys.path[:0] = [ROOT, os.path.join(ROOT, "builds")]
        import qc_brickworks as m
        plan = m.plan() if hasattr(m, "plan") else m.build()
        blocks = plan.schem_build().blocks if hasattr(plan, "schem_build") else plan.blocks
        cells = [p for p, s in blocks.items() if not s.endswith(":air")]
        got = {u.cell for u in qcsplit.split(cells).units if u.kind == "enclosed"}
        heights = [r.strip() for r in m.HEIGHTS.strip().splitlines()]
        want = {(i, j, k) for k, row in enumerate(heights) for i, ch in enumerate(row)
                if ch.isdigit() for j in range(int(ch))}
        i0, j0, k0 = (min(c[a] for c in got) for a in range(3))
        i1, k1 = (min(c[a] for c in want) for a in (0, 2))
        self.assertEqual({(c[0] - i0 + i1, c[1] - j0, c[2] - k0 + k1) for c in got}, want)

    def test_a_hollows_floor_and_ceiling_are_their_own_steps_after_its_ring(self):
        # T61 / review #93: a qckit hollow (no unit inside a big room) has a floor and a
        # ceiling no unit owns. Given as rooms=, each plane cell is a step of its own, right
        # after the ring units round it; without it the ground floor passed for a road.
        sys.path.insert(0, HERE)
        from rooms_plan import hollow_hall
        p, rooms = hollow_hall()
        cells = set(p.blocks)
        plain = qcsplit.split(cells, lattice=(0, 0, 0))
        self.assertTrue(any(u.kind == "road" and (u.cell[0], u.cell[2]) == (3, 3)
                            for u in plain.units))          # the old reading: a road
        for order in ("building", "weave"):
            sp = qcsplit.split(cells, lattice=(0, 0, 0), order=order, rooms=rooms)
            rank = {u.cell: u.index for u in sp.units}
            floors = sorted(rank[c] for c, r in sp.rooms.items() if r == "floor")
            ceils = sorted(rank[c] for c, r in sp.rooms.items() if r == "ceiling")
            self.assertEqual(len(floors), 9)
            self.assertEqual(len(ceils), 9)
            self.assertEqual(floors, list(range(floors[0], floors[0] + 9)))   # one run
            self.assertEqual(ceils, list(range(ceils[0], ceils[0] + 9)))
            ring0 = [rank[u.cell] for u in sp.units if u.kind == "enclosed" and u.cell[1] == 0]
            ring2 = [rank[u.cell] for u in sp.units if u.kind == "enclosed" and u.cell[1] == 2]
            self.assertEqual(floors[0], max(ring0) + 1, order)   # right after the ring
            self.assertEqual(ceils[0], max(ring2) + 1, order)
            self.assertFalse(any(u.kind == "road" and 2 <= u.cell[0] <= 4 and 2 <= u.cell[2] <= 4
                                 for u in sp.units))
            self.assertEqual(sum(len(u.blocks) for u in sp.units), len(cells))
            self.assertTrue(all(c[1] in (0, 2) for c in sp.rooms))  # keyed on the room's cells

    def test_empty_build_is_refused(self):
        with self.assertRaises(ValueError):
            qcsplit.split([])


if __name__ == "__main__":
    unittest.main()
