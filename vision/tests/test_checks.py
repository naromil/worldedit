"""Regression tests for the playability checks, the revision diff and the grid.

Stdlib unittest only. Run from the tool root:

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent))

import assets  # noqa: E402
import raster  # noqa: E402
import scene as scene_mod  # noqa: E402
import verdict  # noqa: E402
import walk  # noqa: E402

INST = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
        "CABIN- Create Above & Beyond In Newer/minecraft")
GALLERY = os.path.join(INST, "config/worldedit/schematics/ab_library_gallery.schem")
SNAPSHOT = str(HERE / "room_ab_library_gallery.json")

BRICK = "minecraft:stone_bricks"
DOOR_LO = "minecraft:oak_door[facing=north,half=lower,hinge=left,open=false,powered=false]"
DOOR_HI = "minecraft:oak_door[facing=north,half=upper,hinge=left,open=false,powered=false]"
LANTERN = "minecraft:lantern[hanging=true,waterlogged=false]"
STAIR = "minecraft:oak_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]"

_STACK = None


def stack():
    global _STACK
    if _STACK is None:
        _STACK = assets.Stack.from_instance()
    return _STACK


def cli(*args):
    cmd = [sys.executable, str(ROOT / "vision.py"), *args]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, timeout=600)


def room(door=False, lamp=False):
    """A 7x7 stone-brick box, walls three high, roofed — sealed unless `door`."""
    w = {}
    for x in range(7):
        for z in range(7):
            w[(x, 0, z)] = BRICK
            w[(x, 4, z)] = BRICK
            if x in (0, 6) or z in (0, 6):
                for y in (1, 2, 3):
                    w[(x, y, z)] = BRICK
    if door:
        w[(3, 1, 0)] = DOOR_LO
        w[(3, 2, 0)] = DOOR_HI
    if lamp:
        w[(3, 3, 3)] = LANTERN
    return w


class MountedSupportTests(unittest.TestCase):
    """A wall mount is held by its back, not by what is under it."""

    def test_attach_side(self):
        self.assertEqual(verdict.attach_side("minecraft:wall_torch[facing=north]"), "south")
        self.assertEqual(verdict.attach_side(
            "amendments:wall_lantern[attachment=block,facing=east]"), "west")
        self.assertEqual(verdict.attach_side(
            "minecraft:stone_button[face=floor,facing=north,powered=false]"), "down")
        self.assertEqual(verdict.attach_side(
            "minecraft:lever[face=ceiling,facing=east,powered=false]"), "up")
        self.assertEqual(verdict.attach_side(
            "minecraft:oak_button[face=wall,facing=west,powered=false]"), "east")
        self.assertIsNone(verdict.attach_side(LANTERN))
        self.assertIsNone(verdict.attach_side("minecraft:oak_stairs[facing=north]"))

    def test_wall_mount_with_its_wall_is_supported_in_the_air(self):
        torch = "minecraft:wall_torch[facing=north]"
        design = {(0, 0, 0): BRICK, (0, 5, 1): BRICK, (0, 5, 0): torch}
        flagged = verdict.verdicts(design, {}, base_y=0)
        self.assertNotIn((0, 5, 0), flagged)

    def test_wall_mount_without_its_wall_is_unsupported(self):
        torch = "minecraft:wall_torch[facing=north]"
        # a block below and one on the *facing* side: neither holds it
        design = {(0, 0, 0): BRICK, (0, 1, -1): BRICK, (0, 1, 0): torch}
        kind, reason = verdict.verdicts(design, {}, base_y=0)[(0, 1, 0)]
        self.assertEqual(kind, "unsupported")
        self.assertIn("mounted on its south side", reason)

    def test_the_site_can_hold_a_mount(self):
        torch = "minecraft:wall_torch[facing=north]"
        design = {(0, 3, 0): torch}
        self.assertNotIn((0, 3, 0), verdict.verdicts(design, {(0, 3, 1): BRICK}, base_y=0))


class RevisionTests(unittest.TestCase):
    def test_partition(self):
        old = {(0, 0, 0): "a", (1, 0, 0): "b", (2, 0, 0): "c"}
        new = {(0, 0, 0): "a", (1, 0, 0): "B", (3, 0, 0): "d"}
        rev = verdict.revision_kinds(new, old)
        kinds = {c: k for c, (k, _r) in rev.items()}
        self.assertEqual(kinds, {(0, 0, 0): "unchanged", (1, 0, 0): "changed",
                                 (3, 0, 0): "added", (2, 0, 0): "removed"})

    def test_report_names_introduced_and_cleared_findings(self):
        old = {(0, 0, 0): BRICK, (0, 3, 0): BRICK}
        new = {(0, 0, 0): BRICK, (5, 3, 0): BRICK}
        rev = verdict.revision_kinds(new, old)
        f_old = verdict.verdicts(old, {}, base_y=0)
        f_new = verdict.verdicts(new, {}, base_y=0)
        rep = verdict.revision_report(new, old, rev, f_new, f_old)
        self.assertEqual(rep["counts"], {"unchanged": 1, "changed": 0,
                                         "added": 1, "removed": 1})
        self.assertEqual([(r["x"], r["y"], r["z"]) for r in rep["introduced"]], [(5, 3, 0)])
        self.assertEqual([(r["x"], r["y"], r["z"]) for r in rep["cleared"]], [(0, 3, 0)])
        self.assertEqual(rep["changed_box"], [0, 3, 0, 5, 3, 0])

    def test_cli_against_itself_is_all_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "rev.json")
            r = cli("cells", "--schem", GALLERY, "--against", GALLERY, "--json", out)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out) as fh:
                doc = json.load(fh)
        c = doc["revision"]["counts"]
        self.assertEqual((c["changed"], c["added"], c["removed"]), (0, 0, 0))
        self.assertEqual(c["unchanged"], doc["counts"]["cells"])
        self.assertEqual(doc["revision"]["introduced_total"], 0)

    def test_cli_revision_paint_needs_against(self):
        r = cli("build", "--schem", GALLERY, "--paint", "revision", "--out",
                os.devnull)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--against", r.stderr + r.stdout)


class WalkTests(unittest.TestCase):
    def test_sealed_room_is_unreachable_and_dark(self):
        rep = walk.analyse(room(), stack())
        self.assertEqual(rep["counts"]["unreachable"], 25)      # the 5x5 floor
        self.assertEqual(rep["counts"]["dark"], 25)
        self.assertEqual(rep["pockets"][0]["kind"], "unreachable")

    def test_a_door_opens_it(self):
        rep = walk.analyse(room(door=True), stack())
        self.assertEqual(rep["counts"]["unreachable"], 0)
        self.assertEqual(rep["counts"]["trapped"], 0)
        self.assertGreater(rep["counts"]["dark"], 0)

    def test_a_lantern_lights_it(self):
        rep = walk.analyse(room(door=True, lamp=True), stack())
        self.assertEqual(rep["counts"]["dark"], 0)
        self.assertEqual(rep["counts"]["light_sources"], 1)

    def test_two_block_ledge_needs_a_stair(self):
        w = {(x, 0, z): BRICK for x in range(6) for z in range(3)}
        for x in range(3, 6):
            for z in range(3):
                w[(x, 1, z)] = BRICK
                w[(x, 2, z)] = BRICK
        self.assertGreater(walk.analyse(w, stack())["counts"]["unreachable_open"], 0)
        w[(2, 1, 1)] = STAIR
        self.assertEqual(walk.analyse(w, stack())["counts"]["unreachable_open"], 0)

    def test_elevator_contacts_link_floors(self):
        w = room(door=True)
        # a second, stairless storey on top, reachable only by the lift
        for x in range(7):
            for z in range(7):
                if x in (0, 6) or z in (0, 6):
                    for y in (5, 6, 7):
                        w[(x, y, z)] = BRICK
                w[(x, 8, z)] = BRICK
        contact = "create:elevator_contact[calling=false,facing=east,powered=false]"
        w[(1, 2, 3)] = contact
        w[(1, 6, 3)] = contact
        rep = walk.analyse(w, stack())
        self.assertEqual(rep["counts"]["lifts"], 1)
        self.assertEqual(rep["counts"]["unreachable"], 0)

    def test_pockets_touching_the_design_come_first(self):
        site = room()
        site.update({(x + 10, y, z): s for (x, y, z), s in room().items()})
        design = {(13, 1, 3): "minecraft:crafting_table"}
        rep = walk.analyse({**site, **design}, stack(), design=set(design))
        first = rep["pockets"][0]
        self.assertGreater(first["design_cells"], 0)
        self.assertGreaterEqual(first["first"]["x"], 10)
        self.assertGreater(rep["counts"]["unreachable_design"], 0)
        self.assertLess(rep["counts"]["unreachable_design"],
                        rep["counts"]["unreachable"])

    def test_floor_kinds_paint_the_floor_under_a_spot(self):
        w = room()
        kinds = walk.floor_kinds(walk.analyse(w, stack()), w)
        self.assertEqual(kinds[(3, 0, 3)][0], "unreachable")
        self.assertEqual(kinds[(0, 2, 0)][0], "other")

    def test_cli_walk_section(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "walk.json")
            png = os.path.join(td, "walk.png")
            r = cli("build", "--schem", GALLERY, "--site-snapshot", SNAPSHOT,
                    "--paint", "walk", "--yaw", "plan", "--json", out, "--out", png)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out) as fh:
                doc = json.load(fh)
        self.assertIn("walk", doc)
        self.assertIn("assumptions", doc["walk"])
        self.assertNotIn("_nodes", doc["walk"])
        self.assertEqual(set(doc["meta"]["legend"]), set(raster.WALK_COLORS))
        self.assertIn("walk:", r.stdout)


class GridTests(unittest.TestCase):
    def _scene(self):
        cells = {(0, 0, 0): BRICK, (4, 0, 0): BRICK, (0, 0, 6): BRICK}
        kinds = {(0, 0, 0): ("added", ""), (4, 0, 0): ("changed", ""),
                 (0, 0, 6): ("removed", "")}
        return scene_mod.Scene(cells, stack()), kinds

    def test_grid_leaves_the_scene_pixels_alone(self):
        sc, kinds = self._scene()
        cam = raster.Camera(yaw="plan", px_per_block=16)
        _img, bare = raster.render(sc, cam, paint="revision", ss=1, verdicts=kinds)
        _img, gridded = raster.render(sc, cam, paint="revision", ss=1, verdicts=kinds,
                                      grid={"step": 2, "offset": (100, 64, -50),
                                            "space": "world"})
        self.assertEqual(bare["painted_px"], gridded["painted_px"])
        self.assertNotIn("grid", bare)
        self.assertGreater(gridded["grid"]["labels"], 0)
        self.assertEqual(gridded["grid"]["space"], "world")

    def test_pixel_from_design_lands_on_the_cell(self):
        sc, kinds = self._scene()
        cam = raster.Camera(yaw="plan", px_per_block=16)
        img, meta = raster.render(sc, cam, paint="revision", ss=1, verdicts=kinds,
                                  grid={"step": 2, "offset": (0, 0, 0),
                                        "space": "design"})
        (a, b, c, d), (e, f, g, h) = meta["grid"]["pixel_from_design"]
        for cell, (kind, _r) in kinds.items():
            p = (cell[0] + 0.5, cell[1] + 1, cell[2] + 0.5)
            px = (a * p[0] + b * p[1] + c * p[2] + d, e * p[0] + f * p[1] + g * p[2] + h)
            got = img.getpixel((int(px[0]), int(px[1])))[:3]
            self.assertEqual(got, raster.REVISION_COLORS[kind][:3], (cell, px))

    def test_iso_view_labels_all_three_axes(self):
        sc, kinds = self._scene()
        _img, meta = raster.render(sc, raster.Camera(yaw="NE", px_per_block=16),
                                   paint="revision", ss=1, verdicts=kinds,
                                   grid={"step": 1, "offset": (0, 0, 0),
                                         "space": "design"})
        self.assertEqual(set(meta["grid"]["steps"]), {"x", "y", "z"})


if __name__ == "__main__":
    unittest.main()
