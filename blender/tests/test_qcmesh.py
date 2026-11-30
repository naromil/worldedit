"""Quad baking, checked against what the game's own models and blockstates say."""
import os
import sys
import unittest

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import qcmesh              # noqa: E402
import assets              # noqa: E402
import qcfilm              # noqa: E402

STACK = assets.Stack.from_instance()


def normal(q):
    c = np.asarray(q.corners)
    n = np.cross(c[1] - c[0], c[3] - c[0])
    return n / np.linalg.norm(n)


class QuadTest(unittest.TestCase):
    def setUp(self):
        self.baker = qcmesh.Baker(STACK)

    def by_face(self, state):
        return {q.face: q for q in self.baker.model(state).quads}

    def test_every_quad_winds_outward(self):
        for state in ("minecraft:bricks", "minecraft:oak_log[axis=x]",
                      "minecraft:oak_stairs[facing=south,half=top,shape=straight,waterlogged=false]"):
            for q in self.baker.model(state).quads:
                self.assertTrue(np.allclose(normal(q), qcmesh.DIRS[q.face], atol=1e-6), (state, q.face))

    def test_horizontal_log_keeps_its_rings_on_the_end(self):
        for axis, ends in (("x", {"west", "east"}), ("z", {"north", "south"}), ("y", {"up", "down"})):
            faces = self.by_face(f"minecraft:oak_log[axis={axis}]")
            for face, q in faces.items():
                want = "oak_log_top" if face in ends else "oak_log"
                self.assertTrue(q.texture.endswith(want), (axis, face, q.texture))

    def test_horizontal_log_grain_runs_along_the_log(self):
        """The bark's v axis (the grain) must lie along the log's axis on every side face."""
        q = self.by_face("minecraft:oak_log[axis=x]")["up"]
        tl, bl = np.asarray(q.corners[0]), np.asarray(q.corners[1])
        uv_tl, uv_bl = np.asarray(q.uvs[0]), np.asarray(q.uvs[1])
        c = np.asarray(q.corners)
        uv = np.asarray(q.uvs, float)
        # find the world direction along which v changes
        for i in range(4):
            j = (i + 1) % 4
            if abs(uv[j][1] - uv[i][1]) > 1:
                grain = c[j] - c[i]
                self.assertGreater(abs(grain[0]), 0.9)      # along x
                self.assertLess(abs(grain[2]), 0.01)
                break
        else:
            self.fail("no v edge")

    def test_stairs_put_the_tall_half_where_the_game_does(self):
        # the game: facing=east has its tall half at x 8..16 (see assets._rot_y's anchors)
        qs = self.baker.model("minecraft:oak_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]").quads
        top = max(max(c[1] for c in q.corners) for q in qs)
        tall = [c for q in qs for c in q.corners if abs(c[1] - top) < 1e-6]
        self.assertGreaterEqual(min(c[0] for c in tall), 0.5 - 1e-6)

    def test_upside_down_stairs_keep_the_slab_on_top(self):
        qs = self.baker.model("minecraft:oak_stairs[facing=east,half=top,shape=straight,waterlogged=false]").quads
        low = [c for q in qs for c in q.corners if c[1] < 0.01]
        self.assertGreaterEqual(min(c[0] for c in low), 0.5 - 1e-6)

    def test_cross_plants_are_diagonal(self):
        c = np.asarray(self.baker.model("minecraft:poppy").quads[0].corners)
        self.assertGreater(np.ptp(c[:, 0]), 0.5)
        self.assertGreater(np.ptp(c[:, 2]), 0.5)

    def test_animated_strip_is_cut_to_its_first_frame(self):
        img = self.baker.texture("minecraft:block/water_still")
        self.assertEqual(img.shape[0], img.shape[1])

    def test_the_problem_blocks_of_the_qc_builds_draw_as_themselves(self):
        for state in ("rechiseled:stone_path_connecting", "minecraft:chest[facing=east,type=single,waterlogged=false]",
                      "amendments:wall_lantern[attachment=wall,facing=west]"):
            m = self.baker.model(state)
            self.assertTrue(m.quads, state)
            self.assertIsNone(m.standin, state)

    def test_wall_lantern_has_a_bracket_on_the_wall_and_a_lit_lantern(self):
        m = self.baker.model("amendments:wall_lantern[attachment=wall,facing=west]")
        lit = [q for q in m.quads if q.emit]
        bracket = [q for q in m.quads if not q.emit]
        self.assertTrue(lit and bracket)
        self.assertTrue(all("lantern" in q.texture for q in lit))
        # facing=west: it hangs from the side opposite its facing, so the bracket reaches east,
        # and the mod's model embeds its plate a little into the wall block
        self.assertGreaterEqual(max(c[0] for q in bracket for c in q.corners), 1.0)
        self.assertGreater(min(c[0] for q in bracket for c in q.corners), 0.25)

    def test_a_bare_id_draws_its_default_state_as_the_game_places_it(self):
        # batch 6: the power station's redstone_lamp and the planetarium's end_rod were grey boxes
        for bare, full in (("minecraft:redstone_lamp", "minecraft:redstone_lamp[lit=false]"),
                           ("minecraft:end_rod", "minecraft:end_rod[facing=up]"),
                           ("minecraft:lantern", "minecraft:lantern[hanging=false,waterlogged=false]"),
                           ("minecraft:oak_stairs", "minecraft:oak_stairs[facing=north,half=bottom,"
                                                    "shape=straight,waterlogged=false]")):
            m, want = self.baker.model(bare), self.baker.model(full)
            self.assertIsNone(m.standin, bare)
            self.assertEqual([(q.corners, q.texture) for q in m.quads],
                             [(q.corners, q.texture) for q in want.quads], bare)

    def test_a_given_property_is_never_overridden_by_a_default(self):
        down = self.baker.model("minecraft:end_rod[facing=down]")
        up = self.baker.model("minecraft:end_rod")
        self.assertNotEqual([q.corners for q in down.quads], [q.corners for q in up.quads])

    def test_unknown_block_is_a_declared_stand_in_never_a_crash(self):
        m = self.baker.model("nosuchmod:nosuchblock")
        self.assertTrue(m.quads)
        self.assertIn("grey box", m.standin)


class CullTest(unittest.TestCase):
    def faces(self, order_a, order_b):
        a, b = (0, 0, 0), (1, 0, 0)
        blocks = {a: "minecraft:stone", b: "minecraft:stone"}
        arrays, _, _ = qcmesh.bake(blocks, {a: order_a, b: order_b}, qcmesh.Baker(STACK))
        return arrays

    def test_same_step_hides_the_shared_faces(self):
        self.assertEqual(len(self.faces(0, 0)["mat"]), 10)

    def test_a_later_neighbour_cannot_hide_a_face_yet(self):
        arrays = self.faces(0, 1)
        self.assertEqual(int((arrays["unit"] == 0).sum()), 6)    # the first block keeps its side
        self.assertEqual(int((arrays["unit"] == 1).sum()), 5)    # the later one needs none

    def test_coordinates_stay_right_handed_and_y_up(self):
        arrays = self.faces(0, 0)
        v = arrays["verts"]
        self.assertEqual(float(v[..., 2].max()), 1.0)            # Minecraft y -> Blender z
        self.assertEqual(float(v[..., 1].min()), -1.0)           # Minecraft +z -> Blender -y


class CameraTest(unittest.TestCase):
    def test_the_whole_build_fits_in_frame_and_south_east_is_nearest(self):
        pts = np.array([(0, -40, 0), (80, 0, 0), (0, 0, 30), (80, -40, 30)], float)
        eye, target, r = qcfilm.fit_camera(pts, 45, 26, 50, 16 / 9)
        self.assertGreater(eye[0], target[0])                    # +x: east
        self.assertLess(eye[1], target[1])                       # -y: Minecraft +z, south
        back = (np.asarray(eye) - target) / r
        right = np.cross(-back, (0, 0, 1)); right /= np.linalg.norm(right)
        up = np.cross(right, -back)
        d = pts - eye
        depth = -(d @ back)
        self.assertLessEqual(float(np.abs((d @ right) / depth).max()), 18 / 50 + 1e-6)
        self.assertLessEqual(float(np.abs((d @ up) / depth).max()), 18 / 50 * 9 / 16 + 1e-6)

    def test_seen_from_the_south_east_the_south_west_corner_is_on_the_left(self):
        pts = np.array([(0, -40, 0), (40, 0, 0)], float)
        eye, target, r = qcfilm.fit_camera(pts, 45, 26, 50, 16 / 9)
        back = (np.asarray(eye) - target) / r
        right = np.cross(-back, (0, 0, 1))
        sw = np.array([0, -40, 0]) - target                      # x small, Minecraft z large
        ne = np.array([40, 0, 0]) - target
        self.assertLess(sw @ right, 0)
        self.assertGreater(ne @ right, 0)


if __name__ == "__main__":
    unittest.main()


class CreateConnectedGlassTest(unittest.TestCase):
    """A wall of create:framed_glass draws from Create's connected sheet, as the game does."""
    GLASS = "create:framed_glass"
    SHEET = "create:block/palettes/framed_glass_connected"

    def test_index_matches_the_sheet(self):
        idx = qcmesh.create_ct_index
        self.assertEqual(idx(0, 0, 0, 0, 0, 0, 0, 0), 0)          # alone: the full frame
        self.assertEqual(idx(1, 0, 0, 0, 0, 0, 0, 0), 1)          # open at the top
        self.assertEqual(idx(0, 0, 0, 1, 0, 0, 0, 0), 8)          # open on the left
        self.assertEqual(idx(1, 1, 1, 1, 0, 0, 0, 0), 27)         # middle, four corner dots
        self.assertEqual(idx(1, 1, 1, 1, 1, 1, 1, 1), 54)         # middle of a big window

    def tiles(self):
        blocks = {(x, y, 0): self.GLASS for x in range(3) for y in range(3)}
        baker = qcmesh.Baker(STACK)
        arrays, table, _ = qcmesh.bake(blocks, {p: 0 for p in blocks}, baker)
        sheet = {m["id"] for m in table if m["texture"] == self.SHEET}
        self.assertTrue(sheet, [m["texture"] for m in table])
        out = {}
        for verts, uv, mat in zip(arrays["verts"], arrays["uv"], arrays["mat"]):
            if int(mat) not in sheet:
                continue
            # Blender (x, -z, y): the north face of the wall is at Blender y = 0 (z = 0)
            if np.allclose(verts[:, 1], 0.0):
                cx, cy = verts[:, 0].mean(), verts[:, 2].mean()
                u, v = uv[:, 0].min(), 1.0 - uv[:, 1].max()
                out[(int(cx), int(cy))] = int(round(u * 8)) + 8 * int(round(v * 8))
        return out

    def test_a_three_by_three_wall_frames_only_its_outside(self):
        t = self.tiles()
        self.assertEqual(len(t), 9)
        self.assertEqual(t[(1, 1)], 54)                            # the middle: no frame at all
        self.assertNotEqual(t[(0, 0)], 0)                          # a corner joins its neighbours

    def test_a_row_opens_toward_its_neighbour_as_seen_from_each_side(self):
        # seen from the north +x is on the left: x=0 is open on its left there, on its right
        # from the south (tile 8 = open left, 16 = open right, 24 = open both)
        blocks = {(x, 0, 0): self.GLASS for x in range(3)}
        arrays, table, _ = qcmesh.bake(blocks, {p: 0 for p in blocks}, qcmesh.Baker(STACK))
        sheet = {m["id"] for m in table if m["texture"] == self.SHEET}
        got = {}
        for verts, uv, mat in zip(arrays["verts"], arrays["uv"], arrays["mat"]):
            by = verts[:, 1]
            face = "north" if np.allclose(by, 0) else "south" if np.allclose(by, -1) else None
            if int(mat) in sheet and face:
                tile = int(round(uv[:, 0].min() * 8)) + 8 * int(round((1 - uv[:, 1].max()) * 8))
                got[(face, int(verts[:, 0].mean()))] = tile
        self.assertEqual(got, {("north", 0): 8, ("south", 0): 16, ("north", 1): 24,
                               ("south", 1): 24, ("north", 2): 16, ("south", 2): 8})
