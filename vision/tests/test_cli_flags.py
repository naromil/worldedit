"""Regression tests for the usability flags on the vision CLI.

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
from types import SimpleNamespace

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import vision  # noqa: E402

INST = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
        "CABIN- Create Above & Beyond In Newer/minecraft")
REGION = os.path.join(INST, "saves/Above and Beyond/region")
GALLERY = os.path.join(INST, "config/worldedit/schematics/ab_library_gallery.schem")
MODULE = str(ROOT.parent / "builds" / "library_gallery_above_and_beyond.py")


def cli(*args):
    cmd = [sys.executable, str(ROOT / "vision.py"), *args]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT, timeout=600)


class _Scene:
    def __init__(self, bounds):
        self._bounds = bounds

    def bounds(self):
        return self._bounds


class SiteSnapshotWriterTests(unittest.TestCase):
    """Item 1: `--write-site-snapshot` freezes a live site read."""

    def test_writer_shape_and_round_trip(self):
        cells = {(0, 0, 0): "minecraft:stone",
                 (2, 1, 2): "minecraft:dirt"}
        bounds = ((0, 0, 0), (2, 1, 2))
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "site.json")
            written, count, box = vision._write_site_snapshot(
                path, (10, 20, 30), cells, region_dir="/region", design_bounds=bounds)

            self.assertEqual(written, path)
            self.assertEqual(count, 2)
            self.assertEqual(box, [0, 0, 0, 2, 1, 2])
            with open(path) as fh:
                doc = json.load(fh)
            self.assertEqual(doc["version"], 1)
            self.assertEqual(doc["origin"], [10, 20, 30])
            self.assertEqual(doc["box"], [0, 0, 0, 2, 1, 2])
            self.assertIn("10,20,30", doc["cells"])
            self.assertEqual(doc["cells"]["12,21,32"], "minecraft:dirt")
            self.assertEqual(doc["metadata"]["region_dir"], "/region")
            self.assertEqual(doc["metadata"]["design_bounds"], [[0, 0, 0], [2, 1, 2]])

            # the loader's own mapping reproduces the live read exactly
            anchor, loaded_box, design = vision._load_snapshot(path)
            self.assertEqual(anchor, (10, 20, 30))
            self.assertEqual(loaded_box, (0, 0, 0, 2, 1, 2))
            self.assertEqual(design, cells)

            leftovers = [p for p in os.listdir(td) if ".tmp." in p]
            self.assertEqual(leftovers, [], "atomic write left a temporary file")

    def test_cli_negative_design_box_reloads_without_outside_warning(self):
        cells = {(-2, 0, 0): "minecraft:stone", (5, 3, 4): "minecraft:dirt"}
        bounds = ((-2, 0, 0), (5, 3, 4))
        with tempfile.TemporaryDirectory() as td:
            module = os.path.join(td, f"neg_design_{os.getpid()}.py")
            with open(module, "w") as fh:
                fh.write("class _Build:\n"
                         "    blocks = {(-2, 0, 0): 'minecraft:stone',\n"
                         "              (5, 3, 4): 'minecraft:dirt'}\n\n"
                         "def build():\n"
                         "    return _Build()\n")
            snap = os.path.join(td, "neg.json")
            _path, count, box = vision._write_site_snapshot(
                snap, (10, 20, 30), cells, design_bounds=bounds)
            self.assertEqual(box, [-2, 0, 0, 5, 3, 4])
            self.assertEqual(count, 2)

            run = cli("build", "--script", module, "--site-snapshot", snap,
                      "--json", os.path.join(td, "neg-out.json"),
                      "--out", os.path.join(td, "neg-out.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertNotIn("outside the frozen snapshot box", run.stdout)
            self.assertNotIn("outside the frozen snapshot box", run.stderr)
            with open(os.path.join(td, "neg-out.json")) as fh:
                meta = json.load(fh)["meta"]
            self.assertNotIn("outside the frozen snapshot box",
                             " ".join(meta["warnings"]))
            self.assertNotIn("outside the frozen snapshot box", meta["caption"])

            anchor, loaded_box, design = vision._load_snapshot(snap)
            self.assertEqual(anchor, (10, 20, 30))
            self.assertEqual(loaded_box, (-2, 0, 0, 5, 3, 4))
            self.assertEqual(design, cells)

    def test_requires_a_live_site(self):
        args = SimpleNamespace(write_site_snapshot="/tmp/x.json", site_snapshot=None)
        with tempfile.TemporaryDirectory() as td:
            args.write_site_snapshot = os.path.join(td, "x.json")
            with self.assertRaises(SystemExit) as caught:
                vision._write_snapshot_if_requested(
                    args, _Scene(((0, 0, 0), (1, 1, 1))), None, None, {})
            self.assertIn("needs a live site", str(caught.exception))

    def test_rejects_an_already_frozen_site(self):
        args = SimpleNamespace(write_site_snapshot="/tmp/x.json",
                               site_snapshot="frozen.json")
        with self.assertRaises(SystemExit) as caught:
            vision._write_snapshot_if_requested(
                args, _Scene(((0, 0, 0), (1, 1, 1))), None, (0, 0, 0), {})
        self.assertIn("already frozen", str(caught.exception))

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_writes_snapshot_and_names_it_in_json(self):
        with tempfile.TemporaryDirectory() as td:
            snap = os.path.join(td, "gallery.json")
            live_json = os.path.join(td, "live.json")
            snap_json = os.path.join(td, "snap.json")
            run = cli("cells", "--script", MODULE,
                      "--write-site-snapshot", snap, "--json", live_json)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn("site snapshot: wrote", run.stdout)
            self.assertTrue(os.path.exists(snap))
            with open(live_json) as fh:
                live = json.load(fh)
            self.assertEqual(live["meta"]["site_snapshot_written"], snap)

            run = cli("cells", "--script", MODULE,
                      "--site-snapshot", snap, "--json", snap_json)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            with open(snap_json) as fh:
                frozen = json.load(fh)
            self.assertEqual(frozen["counts"], live["counts"])
            self.assertEqual(frozen["cells"], live["cells"])


class SnapshotLoaderValidationTests(unittest.TestCase):
    """Item 2: `_load_snapshot` rejects malformed input with a clear SystemExit."""

    def _write(self, td, doc, name="snap.json"):
        path = os.path.join(td, name)
        with open(path, "w") as fh:
            if isinstance(doc, str):
                fh.write(doc)
            else:
                json.dump(doc, fh)
        return path

    def _error(self, path):
        with self.assertRaises(SystemExit) as caught:
            vision._load_snapshot(path)
        msg = str(caught.exception)
        self.assertIn(path, msg)
        return msg

    def test_legacy_fixture_still_loads(self):
        path = str(HERE / "room_ab_library_gallery.json")
        anchor, box, cells = vision._load_snapshot(path)
        self.assertEqual(anchor, (-119, 119, 313))
        self.assertEqual(box, (23, 16, 15))
        self.assertEqual(len(cells), 1296)
        self.assertEqual(cells[(2, 7, 1)], "minecraft:cut_red_sandstone")

    def test_legacy_and_six_int_boxes_both_load(self):
        with tempfile.TemporaryDirectory() as td:
            legacy = self._write(td, {"version": 1, "origin": [0, 0, 0],
                                      "box": [3, 2, 4], "cells": {}}, "legacy.json")
            self.assertEqual(vision._load_snapshot(legacy)[1], (3, 2, 4))
            modern = self._write(td, {"version": 1, "origin": [0, 0, 0],
                                      "box": [-2, 0, -1, 5, 3, 4], "cells": {}},
                                 "modern.json")
            self.assertEqual(vision._load_snapshot(modern)[1],
                             (-2, 0, -1, 5, 3, 4))

    def test_six_int_box_with_inverted_axis_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            msg = self._error(self._write(
                td, {"origin": [0, 0, 0], "box": [5, 0, 0, 2, 3, 4],
                     "cells": {}}, "inverted.json"))
            self.assertIn("box", msg)
            self.assertIn("min <= max", msg)

    def test_malformed_json(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(td, "{ this is not json")
            msg = self._error(path)
            self.assertIn("<file>", msg)
            self.assertIn("invalid JSON", msg)

    def test_missing_origin(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(td, {"cells": {}})
            msg = self._error(path)
            self.assertIn("origin: missing", msg)

    def test_bad_cell_key(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(td, {"origin": [0, 0, 0],
                                    "cells": {"1,2": "minecraft:stone"}})
            msg = self._error(path)
            self.assertIn("cells['1,2']", msg)
            self.assertIn('key must be "x,y,z"', msg)

    def test_non_integer_cell_key(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(td, {"origin": [0, 0, 0],
                                    "cells": {"1,2,x": "minecraft:stone"}})
            self.assertIn("integer coordinates", self._error(path))

    def test_future_version_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(td, {"version": 2, "origin": [0, 0, 0],
                                    "cells": {}})
            msg = self._error(path)
            self.assertIn("version", msg)
            self.assertIn("newer than this loader supports", msg)

    def test_bad_origin_box_and_state(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIn("origin", self._error(self._write(
                td, {"origin": [0, "x", 0], "cells": {}}, "a.json")))
            self.assertIn("box", self._error(self._write(
                td, {"origin": [0, 0, 0], "box": [1, -1, 1], "cells": {}}, "b.json")))
            self.assertIn("state must be a non-empty string", self._error(self._write(
                td, {"origin": [0, 0, 0], "cells": {"0,0,0": ""}}, "c.json")))
            self.assertIn("<root>", self._error(self._write(td, [1, 2, 3], "d.json")))


class EyeCoordinateGuardTests(unittest.TestCase):
    """Item 3: the free camera outside the design's world box is called out once."""

    BOUNDS = ((0, 7, 0), (22, 14, 14))
    ANCHOR = (-119, 119, 313)

    def _warnings(self, eye, look):
        args = SimpleNamespace(eye=eye, look=look)
        return vision._coordinate_space_warnings(args, _Scene(self.BOUNDS), self.ANCHOR)

    def test_design_coordinates_warn_once(self):
        warnings = self._warnings((74, 17.6, 25), (91, 16.5, 27))
        self.assertEqual(len(warnings), 1)
        msg = warnings[0]
        self.assertTrue(msg.startswith("warning: --eye (74, 17.6, 25) and --look"))
        self.assertIn("outside the design's world box", msg)
        self.assertIn("WORLD coordinates", msg)
        self.assertIn("add (-119, 119, 313)", msg)

    def test_inside_the_world_box_is_silent(self):
        self.assertEqual(self._warnings((-110, 127, 320), (-104, 127, 324)), [])

    def test_two_block_tolerance(self):
        # design x 0..22 + anchor = -119..-97; expanded by 2 -> -121..-95
        self.assertEqual(self._warnings((-121, 124, 311), (-95, 135, 329)), [])
        self.assertEqual(len(self._warnings((-122, 124, 311), (-95, 135, 329))), 1)

    def test_no_eye_no_warning(self):
        self.assertEqual(self._warnings(None, None), [])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE)
                         and os.path.exists(str(HERE / "room_ab_library_gallery.json")),
                         "the game tree / gallery module is not available")
    def test_reproduced_field_report(self):
        snapshot = str(HERE / "room_ab_library_gallery.json")
        with tempfile.TemporaryDirectory() as td:
            for cmd in ("build", "cells"):
                run = cli(cmd, "--script", MODULE, "--site-snapshot", snapshot,
                          "--eye", "74,17.6,25", "--look", "91,16.5,27",
                          "--json", os.path.join(td, f"{cmd}.json"),
                          *(["--out", os.path.join(td, "bad.png")] if cmd == "build" else []))
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                lines = [line for line in run.stdout.splitlines()
                         if line.startswith("warning:")]
                self.assertTrue(lines[0].startswith(
                    "warning: --eye (74, 17.6, 25) and --look"), run.stdout)
                # build also renders: this is the 3-black-frames case, so the
                # empty-frame warning is a second, independent warning; cells
                # writes no image and so has only the coordinate guard
                self.assertEqual(len(lines), 2 if cmd == "build" else 1, run.stdout)
                if cmd == "build":
                    self.assertIn("painted no scene pixels (empty frame)", lines[1])
                with open(os.path.join(td, f"{cmd}.json")) as fh:
                    meta = json.load(fh)["meta"]
                self.assertEqual(meta["warnings"], lines)
                if cmd == "build":
                    self.assertTrue(meta["empty_frame"])

            # --compare takes the same guard, once for the composite, and its
            # empty frame earns the same second warning
            run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                      "--compare", "design", "--eye", "74,17.6,25",
                      "--look", "91,16.5,27",
                      "--json", os.path.join(td, "cmp.json"),
                      "--out", os.path.join(td, "cmp.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            lines = [line for line in run.stdout.splitlines()
                     if line.startswith("warning:")]
            self.assertTrue(lines[0].startswith("warning: --eye"), run.stdout)
            self.assertEqual(len(lines), 2, run.stdout)
            self.assertIn("painted no scene pixels (empty frame)", lines[1])
            with open(os.path.join(td, "cmp.json")) as fh:
                meta = json.load(fh)["meta"]
            self.assertEqual(meta["warnings"], lines)
            self.assertTrue(meta["empty_frame"])

            # an eye inside the gallery's world box says nothing
            run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                      "--eye", "-110,127,320", "--look", "-104,127,324",
                      "--json", os.path.join(td, "ok.json"),
                      "--out", os.path.join(td, "ok.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertNotIn("warning:", run.stdout)
            with open(os.path.join(td, "ok.json")) as fh:
                self.assertEqual(json.load(fh)["meta"]["warnings"], [])


class EyeSpaceDesignTests(unittest.TestCase):
    """`--eye-space design` takes the free camera in the design's own frame."""

    BOUNDS = EyeCoordinateGuardTests.BOUNDS
    ANCHOR = EyeCoordinateGuardTests.ANCHOR

    def _args(self, eye, look, space="design"):
        return SimpleNamespace(eye=eye, look=look, eye_space=space)

    def test_design_points_move_to_world(self):
        args = self._args((9, 8, 7), (11, 8, 11))
        vision._resolve_eye_space(args, self.ANCHOR)
        self.assertEqual(args.eye, (-110.0, 127.0, 320.0))
        self.assertEqual(args.look, (-108.0, 127.0, 324.0))
        self.assertEqual(args.eye_given, (9, 8, 7))
        self.assertEqual(vision._coordinate_space_warnings(
            args, _Scene(self.BOUNDS), self.ANCHOR), [])

    def test_world_space_is_untouched(self):
        args = self._args((-110, 127, 320), (-104, 127, 324), space="world")
        vision._resolve_eye_space(args, self.ANCHOR)
        self.assertEqual(args.eye, (-110, 127, 320))

    def test_no_anchor_means_design_is_world(self):
        args = self._args((1, 2, 3), (4, 5, 6))
        vision._resolve_eye_space(args, None)
        self.assertEqual(args.eye, (1.0, 2.0, 3.0))

    def test_outside_warning_names_the_design_points(self):
        args = self._args((200, 8, 7), (11, 8, 11))
        vision._resolve_eye_space(args, self.ANCHOR)
        warnings = vision._coordinate_space_warnings(args, _Scene(self.BOUNDS), self.ANCHOR)
        self.assertEqual(len(warnings), 1)
        self.assertIn("--eye-space design: given as --eye (200, 8, 7)", warnings[0])
        self.assertNotIn("if you passed design coordinates", warnings[0])

    def test_world_warning_suggests_the_flag(self):
        args = self._args((74, 17.6, 25), (91, 16.5, 27), space="world")
        vision._resolve_eye_space(args, self.ANCHOR)
        msg = vision._coordinate_space_warnings(args, _Scene(self.BOUNDS), self.ANCHOR)[0]
        self.assertIn("or pass --eye-space design", msg)

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE)
                         and os.path.exists(str(HERE / "room_ab_library_gallery.json")),
                         "the game tree / gallery module is not available")
    def test_design_eye_renders_like_the_world_eye(self):
        snapshot = str(HERE / "room_ab_library_gallery.json")
        with tempfile.TemporaryDirectory() as td:
            metas = []
            for name, cam in (("w", ("--eye", "-110,127,320", "--look", "-104,127,324")),
                              ("d", ("--eye-space", "design", "--eye", "9,8,7",
                                     "--look", "15,8,11"))):
                run = cli("build", "--script", MODULE, "--site-snapshot", snapshot, *cam,
                          "--json", os.path.join(td, f"{name}.json"),
                          "--out", os.path.join(td, f"{name}.png"))
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertNotIn("warning:", run.stdout)
                with open(os.path.join(td, f"{name}.json")) as fh:
                    metas.append(json.load(fh)["meta"])
            self.assertEqual(metas[0]["eye"], metas[1]["eye"])
            self.assertEqual(metas[0]["look"], metas[1]["look"])


class DetailFrameGuardTests(unittest.TestCase):
    """Item 4: an eye inside the framed detail box is called out once."""

    ZOOM = (0, 9, 0, 10, 12, 10)
    ANCHOR = (-119, 119, 313)

    def _warnings(self, eye, look, zoom=ZOOM):
        args = SimpleNamespace(eye=eye, look=look)
        return vision._detail_frame_warnings(args, zoom, self.ANCHOR)

    def test_eye_inside_box_warns(self):
        # design (5,10,5) -> world (-114,129,318)
        warnings = self._warnings((-114, 129, 318), (-113, 129, 319))
        self.assertEqual(len(warnings), 1)
        msg = warnings[0]
        self.assertIn("inside the framed detail box", msg)
        self.assertIn("foreground geometry is clipped/blurred", msg)
        self.assertIn("at least ~12 blocks", msg)
        self.assertIn("--slice/--only", msg)

    def test_eye_twelve_blocks_outside_is_silent(self):
        # design x=22 is 12 blocks past the box's x1=10, and still inside the design
        self.assertEqual(self._warnings((-97, 129, 318), (-97, 129, 319)), [])

    def test_look_inside_alone_warns(self):
        warnings = self._warnings((-125, 140, 340), (-113, 129, 319))
        self.assertEqual(len(warnings), 1)
        self.assertTrue(warnings[0].startswith("warning: --look"))

    def test_no_zoom_or_no_eye_is_silent(self):
        self.assertEqual(self._warnings((-114, 129, 318), (-113, 129, 319),
                                        zoom=None), [])
        args = SimpleNamespace(eye=None, look=None)
        self.assertEqual(vision._detail_frame_warnings(args, self.ZOOM,
                                                       self.ANCHOR), [])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE)
                         and os.path.exists(str(HERE / "room_ab_library_gallery.json")),
                         "the game tree / gallery module is not available")
    def test_cli_reports_once_in_build_cells_and_compare(self):
        snapshot = str(HERE / "room_ab_library_gallery.json")
        zoom = ["--zoom", "0,9,0,10,12,10"]
        inside = ["--eye", "-114,129,318", "--look", "-113,129,319"]
        with tempfile.TemporaryDirectory() as td:
            for cmd in ("build", "cells"):
                run = cli(cmd, "--script", MODULE, "--site-snapshot", snapshot,
                          *zoom, *inside, "--json", os.path.join(td, f"{cmd}.json"),
                          *(["--out", os.path.join(td, "d.png")] if cmd == "build" else []))
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                lines = [line for line in run.stdout.splitlines()
                         if line.startswith("warning:")]
                self.assertEqual(len(lines), 1, run.stdout)
                self.assertIn("framed detail box", lines[0])
                with open(os.path.join(td, f"{cmd}.json")) as fh:
                    warnings = json.load(fh)["meta"]["warnings"]
                self.assertEqual(len(warnings), 1)
                self.assertIn("framed detail box", warnings[0])

            run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                      "--compare", "design", *zoom, *inside,
                      "--json", os.path.join(td, "cmp.json"),
                      "--out", os.path.join(td, "cmp.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            lines = [line for line in run.stdout.splitlines()
                     if line.startswith("warning:")]
            self.assertEqual(len(lines), 1, run.stdout)
            with open(os.path.join(td, "cmp.json")) as fh:
                self.assertEqual(len(json.load(fh)["meta"]["warnings"]), 1)


class DesignWorldYTests(unittest.TestCase):
    """Item 5: `--only`/`--slice` report design y and world y, in JSON and caption."""

    ANCHOR = (-119, 119, 313)

    def _view(self, anchor, **kw):
        base = dict(only_=None, slice_=None, levels=False, center=None,
                    px_per_block=16.0)
        base.update(kw)
        return vision._view(SimpleNamespace(**base), anchor=anchor)

    def test_meta_rows(self):
        args = SimpleNamespace(only_=9, slice_=4)
        self.assertEqual(vision._level_meta(args, self.ANCHOR),
                         {"only": {"design": 9, "world": 128},
                          "slice": {"design": 4, "world": 123}})
        self.assertEqual(vision._level_meta(args, None),
                         {"only": {"design": 9, "world": None},
                          "slice": {"design": 4, "world": None}})

    def test_caption_names_both_spaces(self):
        self.assertIn("single level design y=9 (world y=128), level below ghosted",
                      self._view(self.ANCHOR, only_=9))
        self.assertIn("clipped above design y=9 (world y=128)",
                      self._view(self.ANCHOR, slice_=9))
        self.assertIn("single level design y=9 (world = design), level below ghosted",
                      self._view(None, only_=9))

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE)
                         and os.path.exists(str(HERE / "room_ab_library_gallery.json"))
                         and os.path.exists(GALLERY),
                         "the game tree / gallery module is not available")
    def test_cli_build_and_compare_json(self):
        snapshot = str(HERE / "room_ab_library_gallery.json")
        with tempfile.TemporaryDirectory() as td:
            for flag, key, y in (("--only", "only", 9), ("--slice", "slice", 9)):
                jp = os.path.join(td, f"{key}.json")
                run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                          flag, f"y={y}", "--json", jp,
                          "--out", os.path.join(td, f"{key}.png"))
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                with open(jp) as fh:
                    meta = json.load(fh)["meta"]
                self.assertEqual(meta[key], {"design": y, "world": 128})
                self.assertIn(f"design y={y} (world y=128)", meta["caption"])

            run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                      "--compare", "design", "--only", "y=9",
                      "--json", os.path.join(td, "cmp.json"),
                      "--out", os.path.join(td, "cmp.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            with open(os.path.join(td, "cmp.json")) as fh:
                meta = json.load(fh)["meta"]
            self.assertEqual(meta["only"], {"design": 9, "world": 128})
            self.assertIn("design y=9 (world y=128)", meta["caption"])

            # the cut is drawn, not merely recorded: the same composite without
            # it has other pixels and another painted count
            run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                      "--compare", "design",
                      "--json", os.path.join(td, "cmp_all.json"),
                      "--out", os.path.join(td, "cmp_all.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            with open(os.path.join(td, "cmp_all.json")) as fh:
                whole = json.load(fh)["meta"]
            self.assertNotEqual(meta["painted_px"], whole["painted_px"])
            import numpy as np
            from PIL import Image
            with Image.open(os.path.join(td, "cmp.png")) as img:
                cut_map = np.asarray(img.convert("RGBA"))[:meta["map_h"],
                                                          :meta["map_w"]]
            with Image.open(os.path.join(td, "cmp_all.png")) as img:
                whole_map = np.asarray(img.convert("RGBA"))[:whole["map_h"],
                                                            :whole["map_w"]]
            self.assertTrue(cut_map.shape != whole_map.shape
                            or bool((cut_map != whole_map).any()),
                            "the compare cut changed no map pixel")

            # a cut that keeps nothing is still a valid composite: empty frame,
            # warning, PNG written, exit 0
            run = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                      "--compare", "design", "--only", "y=-99",
                      "--json", os.path.join(td, "cmp_empty.json"),
                      "--out", os.path.join(td, "cmp_empty.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn("painted no scene pixels (empty frame)", run.stdout)
            self.assertTrue(os.path.exists(os.path.join(td, "cmp_empty.png")))
            with open(os.path.join(td, "cmp_empty.json")) as fh:
                empty = json.load(fh)["meta"]
            self.assertTrue(empty["empty_frame"])
            self.assertEqual(empty["painted_px"], 0)

            run = cli("build", "--schem", GALLERY, "--only", "y=9",
                      "--json", os.path.join(td, "ns.json"),
                      "--out", os.path.join(td, "ns.png"))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            with open(os.path.join(td, "ns.json")) as fh:
                meta = json.load(fh)["meta"]
            self.assertEqual(meta["only"], {"design": 9, "world": None})
            self.assertIn("(world = design)", meta["caption"])


class LevelsZoomTests(unittest.TestCase):
    """Item 6: `--levels` honours `--zoom`/`--focus`."""

    def test_level_selection(self):
        sc = SimpleNamespace(blocks={(0, y, 0): "minecraft:stone"
                                     for y in (7, 8, 9, 10, 12, 14)})
        self.assertEqual(vision._levels_for_zoom(sc, None), [7, 8, 9, 10, 12, 14])
        self.assertEqual(vision._levels_for_zoom(sc, (0, 9, 0, 10, 12, 10)),
                         [9, 10, 12])
        self.assertEqual(vision._levels_for_zoom(sc, (0, 20, 0, 10, 22, 10)), [])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE)
                         and os.path.exists(str(HERE / "room_ab_library_gallery.json")),
                         "the game tree / gallery module is not available")
    def test_cli_levels_honour_zoom_and_focus(self):
        snapshot = str(HERE / "room_ab_library_gallery.json")
        with tempfile.TemporaryDirectory() as td:
            def run(tag, *extra):
                jp = os.path.join(td, f"{tag}.json")
                res = cli("build", "--script", MODULE, "--site-snapshot", snapshot,
                          "--levels", *extra, "--json", jp,
                          "--out", os.path.join(td, f"{tag}.png"))
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                with open(jp) as fh:
                    return json.load(fh)["meta"], res

            plain, _ = run("plain")
            self.assertEqual(plain["levels"], [7, 8, 9, 10, 11, 12, 13, 14])
            self.assertEqual(plain["tiles"], 8)
            self.assertIsNone(plain["zoom"])

            zoom, _ = run("zoom", "--zoom", "0,9,0,10,12,10")
            self.assertEqual(zoom["tiles"], 4)
            self.assertEqual(zoom["levels"], [9, 10, 11, 12])
            self.assertEqual(zoom["world_levels"], [128, 129, 130, 131])
            self.assertEqual(zoom["zoom"], [0, 9, 0, 10, 12, 10])
            self.assertLess(zoom["w"], plain["w"])
            self.assertLess(zoom["h"], plain["h"])

            focus, _ = run("focus", "--focus", "5,10,5", "--span", "6")
            self.assertEqual(focus["zoom"], [2, 7, 2, 7, 12, 7])
            self.assertEqual(focus["levels"], [7, 8, 9, 10, 11, 12])
            self.assertEqual(focus["tiles"], 6)

            empty, res = run("empty", "--zoom", "0,20,0,10,22,10")
            self.assertEqual(empty["tiles"], 0)
            self.assertEqual(empty["levels"], [])
            self.assertEqual(empty["world_levels"], [])
            self.assertIn("contains no design level", empty["warnings"][0])
            self.assertIn("contains no design level", res.stdout)


class LevelCutValidationTests(unittest.TestCase):
    """Item 9: a no-op cut warns and still draws; exclusive cuts are refused."""

    ANCHOR = (-119, 119, 313)
    SNAPSHOT = str(HERE / "room_ab_library_gallery.json")

    def _warnings(self, anchor, **kw):
        args = SimpleNamespace(only_=None, slice_=None)
        for key, value in kw.items():
            setattr(args, key, value)
        sc = SimpleNamespace(blocks={(0, y, 0): "minecraft:stone"
                                     for y in (7, 8, 10, 14)})
        return vision._level_cut_warnings(args, sc, anchor)

    def test_messages(self):
        self.assertEqual(
            self._warnings(self.ANCHOR, only_=99),
            ["warning: --only design y=99 is outside the design's levels 7..14 "
             "(world 126..133); no cell at that level will draw"])
        self.assertIn("(world = design)", self._warnings(None, only_=6)[0])
        self.assertEqual(self._warnings(self.ANCHOR, only_=7), [])
        self.assertEqual(self._warnings(self.ANCHOR, only_=14), [])
        # inside 7..14 but not an authored level: name the gap and the levels
        gap = self._warnings(self.ANCHOR, only_=9)
        self.assertEqual(len(gap), 1)
        self.assertIn("--only design y=9 has no design cells", gap[0])
        self.assertIn("y=7 (world y=126)", gap[0])
        self.assertIn("y=8 (world y=127)", gap[0])
        self.assertIn("y=10 (world y=129)", gap[0])
        self.assertIn("y=14 (world y=133)", gap[0])
        # outside the range keeps its own message
        for outside_y in (6, 15):
            outside = self._warnings(self.ANCHOR, only_=outside_y)
            self.assertEqual(len(outside), 1)
            self.assertIn("outside the design's levels 7..14", outside[0])
        low = self._warnings(self.ANCHOR, slice_=6)
        self.assertEqual(len(low), 1)
        self.assertIn("below the design's lowest level 7", low[0])
        self.assertIn("clips every design cell", low[0])
        high = self._warnings(self.ANCHOR, slice_=14)
        self.assertEqual(len(high), 1)
        self.assertIn("clips nothing", high[0])
        self.assertEqual(self._warnings(self.ANCHOR, slice_=13), [])
        self.assertEqual(self._warnings(self.ANCHOR), [])

    def _run(self, td, *args):
        return subprocess.run([sys.executable, str(ROOT / "vision.py"), *args],
                              capture_output=True, text=True, cwd=td, timeout=600)

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_noop_cuts_warn_and_still_write(self):
        with tempfile.TemporaryDirectory() as td:
            cases = (("only", ("--only", "y=99"),
                      "no cell at that level will draw", False),
                     ("slice-high", ("--slice", "y=99"), "clips nothing", False),
                     ("slice-low", ("--slice", "y=-5"),
                      "clips every design cell", True))
            for tag, cut, text, empty in cases:
                png = os.path.join(td, f"{tag}.png")
                jp = os.path.join(td, f"{tag}.json")
                run = self._run(td, "build", "--script", MODULE,
                                "--site-snapshot", self.SNAPSHOT, *cut,
                                "--json", jp, "--out", png)
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertTrue(os.path.exists(png))
                lines = [line for line in run.stdout.splitlines()
                         if line.startswith("warning:")]
                # a slice below every cell leaves an empty frame, which earns
                # its own warning; the two cuts that still paint pixels keep one
                self.assertEqual(len(lines), 2 if empty else 1, run.stdout)
                self.assertTrue(any(text in line for line in lines), run.stdout)
                with open(jp) as fh:
                    meta = json.load(fh)["meta"]
                self.assertEqual(meta["warnings"], lines)
                self.assertEqual(meta["empty_frame"], empty)
                if empty:
                    self.assertIn("painted no scene pixels (empty frame)", lines[1])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_valid_cuts_stay_silent(self):
        with tempfile.TemporaryDirectory() as td:
            for tag, extra in (("only", ("--only", "y=9")),
                               ("slice", ("--slice", "y=9")),
                               ("levels", ("--levels",))):
                jp = os.path.join(td, f"{tag}.json")
                run = self._run(td, "build", "--script", MODULE,
                                "--site-snapshot", self.SNAPSHOT, *extra,
                                "--json", jp, "--out", os.path.join(td, f"{tag}.png"))
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertNotIn("warning:", run.stdout)
                with open(jp) as fh:
                    self.assertEqual(json.load(fh)["meta"]["warnings"], [])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_exclusive_cuts_are_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cases = (
                (("--levels", "--only", "y=9"),
                 "--levels is a contact sheet: drop --only/--slice"),
                (("--levels", "--slice", "y=9"),
                 "--levels is a contact sheet: drop --only/--slice"),
                (("--only", "y=9", "--slice", "y=9"),
                 "pick one cut: --only y=N or --slice y=N"),
            )
            for i, (cut, message) in enumerate(cases):
                png = os.path.join(td, f"no{i}.png")
                jp = os.path.join(td, f"no{i}.json")
                run = self._run(td, "build", "--script", MODULE,
                                "--site-snapshot", self.SNAPSHOT, *cut,
                                "--json", jp, "--out", png)
                self.assertNotEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertIn(message, run.stderr)
                self.assertFalse(os.path.exists(png))
                self.assertFalse(os.path.exists(jp))


class RenderLedgerTests(unittest.TestCase):
    """Item 10: the sidecar records every written image, not just the last yaw."""

    SNAPSHOT = str(HERE / "room_ab_library_gallery.json")

    def _run(self, td, *args):
        return subprocess.run([sys.executable, str(ROOT / "vision.py"), *args],
                              capture_output=True, text=True, cwd=td, timeout=600)

    def _build(self, td, tag, *extra):
        jp = os.path.join(td, f"{tag}.json")
        run = self._run(td, "build", "--script", MODULE,
                        "--site-snapshot", self.SNAPSHOT, *extra, "--json", jp)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        with open(jp) as fh:
            return json.load(fh)["meta"]

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_yaw_all_records_every_render(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            meta = self._build(td, "yaws", "--yaw", "all")
            renders = meta["renders"]
            self.assertEqual([r["yaw"] for r in renders],
                             ["NE", "NW", "SE", "SW"])
            self.assertEqual(meta["outputs"], [r["out"] for r in renders])
            self.assertEqual(len(meta["outputs"]), 4)
            self.assertEqual(meta["yaw"], "SW")   # last yaw stays, for compatibility
            for entry in renders:
                # `out` is relative to the render's cwd (td), not this process's: checked
                # from vision/ it would find a stale out/ PNG of an earlier run instead
                out = os.path.join(td, entry["out"])
                self.assertTrue(os.path.exists(out), out)
                with Image.open(out) as img:
                    self.assertEqual((entry["w"], entry["h"]), img.size)
                self.assertGreater(entry["map_w"], 0)
                self.assertGreater(entry["map_h"], 0)
                self.assertGreater(entry["view_cells"], 0)
                self.assertIn("painted_px", entry)
                self.assertFalse(entry["empty_frame"])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_single_render_has_one_entry(self):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "one.png")
            meta = self._build(td, "one", "--yaw", "NE", "--out", out)
            self.assertEqual(len(meta["renders"]), 1)
            self.assertEqual(meta["renders"][0]["yaw"], "NE")
            self.assertEqual(meta["renders"][0]["out"], out)
            self.assertEqual(meta["outputs"], [out])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_levels_and_compare_record_their_output(self):
        with tempfile.TemporaryDirectory() as td:
            levels_out = os.path.join(td, "levels.png")
            meta = self._build(td, "levels", "--levels", "--out", levels_out)
            self.assertEqual(len(meta["renders"]), 1)
            self.assertEqual(meta["renders"][0]["yaw"], "plan")
            self.assertEqual(meta["outputs"], [levels_out])

            compare_out = os.path.join(td, "compare.png")
            meta = self._build(td, "compare", "--compare", "design",
                               "--out", compare_out)
            self.assertEqual(len(meta["renders"]), 1)
            self.assertEqual(meta["renders"][0]["yaw"], "NE")
            self.assertEqual(meta["renders"][0]["out"], compare_out)
            self.assertEqual(meta["outputs"], [compare_out])


class ReviewPaintTests(unittest.TestCase):
    """Item 7: review paints the world opaque and marks the design with accents."""

    SNAPSHOT = str(HERE / "room_ab_library_gallery.json")

    def test_palette_and_legend(self):
        self.assertEqual(vision.raster.REVIEW_HIGHLIGHT, (255, 210, 90, 255))
        self.assertEqual(vision.raster.legend("review"),
                         {"world": "#6a6e78", "design": "#ffd25a"})
        self.assertEqual(vision.raster.color_map("review"),
                         vision.raster.REVIEW_COLORS)
        # the older palettes are untouched
        self.assertEqual(set(vision.raster.legend("diff")),
                         {"match", "differs", "missing", "extra"})
        self.assertIn("collide", vision.raster.legend("verdict"))

    def _build(self, td, tag, *extra):
        jp = os.path.join(td, f"{tag}.json")
        out = os.path.join(td, f"{tag}.png")
        run = subprocess.run([sys.executable, str(ROOT / "vision.py"), "build",
                              "--script", MODULE, "--site-snapshot", self.SNAPSHOT,
                              *extra, "--json", jp, "--out", out],
                             capture_output=True, text=True, cwd=td, timeout=600)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        with open(jp) as fh:
            return json.load(fh)["meta"], out, run

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_review_is_opaque_and_accented(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            meta, out, _run = self._build(td, "review", "--paint", "review")
            with Image.open(out) as img:
                review = np.asarray(img.convert("RGBA"))
            map_px = review[:meta["map_h"], :meta["map_w"]]
            # Canvas.blit writes the blended source alpha, so a ghost left at
            # 0.45 would show up here: review's whole map must be opaque
            self.assertTrue((map_px[..., 3] == 255).all(),
                            "review left translucent pixels in the map")
            self.assertEqual(meta["paint"], "review")
            self.assertEqual(set(meta["legend"]), {"world", "design"})
            self.assertIn("n/a (review draws the world opaque)", meta["caption"])

            material, mout, _run = self._build(td, "material", "--paint", "material")
            with Image.open(mout) as img:
                material_px = np.asarray(img.convert("RGBA"))
            self.assertFalse(review.shape == material_px.shape
                             and bool((review == material_px).all()),
                             "review is pixel-identical to material")

            acc, aout, _run = self._build(td, "accent", "--paint", "review", "--ss", "1")
            with Image.open(aout) as img:
                accent = np.asarray(img.convert("RGBA"))[:acc["map_h"], :acc["map_w"]]
            exact = np.all(accent[..., :3] == np.array((255, 210, 90)), axis=-1)
            self.assertGreater(int(exact.sum()), 100,
                               "no REVIEW_HIGHLIGHT rim pixels in the map")

    def test_review_ghost_is_opaque_not_blended(self):
        """Isolate one ghost cell's alpha blend with a solid white tile.

        `Canvas.blit` writes the blended source alpha, so a translucent ghost
        leaves alpha below 255 in the map — the whole-map alpha check in the CLI
        test catches any such pixel. This test isolates one ghost: the same cell
        is drawn twice over the background with Tex.sample patched to solid
        white, material's 0.45 ghost blends toward the background, review's
        opaque world lands clearly closer to white, and their alphas differ.
        """
        import numpy as np
        from unittest import mock
        stack = vision._stack()
        # `minecraft:stone` resolves to four identical cuboids in this pack, so
        # a ghosted stone cell composites four 0.45 layers and reads *lighter*
        # than one opaque dim layer; smooth_stone is a single cuboid, which is
        # what makes one alpha blend vs one opaque layer measurable.
        sc = vision.scene_mod.Scene({(0, 0, 0): "minecraft:smooth_stone"}, stack,
                                    ghost={(0, 0, 0)})
        cam = vision.raster.Camera(yaw="plan", px_per_block=16)

        def white_sample(self, *args, **kwargs):
            return np.full((16, 16, 4), 255, np.uint8)

        frame = {"ss": 1, "scale": 1.0, "center": (0.5, 0.5, 0.5), "span": 3.0}
        with mock.patch.object(vision.raster.tex_mod.Tex, "sample", white_sample):
            mat_img, _mat_meta = vision.raster.render(sc, cam, paint="material",
                                                      **frame)
            rev_img, _rev_meta = vision.raster.render(sc, cam, paint="review",
                                                      **frame)
        mid = (mat_img.width // 2, mat_img.height // 2)
        mat_px = mat_img.getpixel(mid)
        rev_px = rev_img.getpixel(mid)
        bg = (24, 24, 28)

        def distance(px):
            return sum(abs(px[i] - bg[i]) for i in range(3))

        self.assertGreater(distance(rev_px), distance(mat_px) + 20,
                           f"review {rev_px} is not clearly more opaque than the "
                           f"material ghost {mat_px}")
        self.assertEqual(rev_px[3], 255)
        self.assertLess(mat_px[3], 255)

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_compare_diff_stays_flat_under_review(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            rv_meta, rv_out, rv_run = self._build(
                td, "rv-diff", "--paint", "review", "--compare", "diff",
                "--edges", "off", "--ss", "1")
            df_meta, df_out, _df_run = self._build(
                td, "df-diff", "--paint", "diff", "--compare", "diff",
                "--edges", "off", "--ss", "1")
            # no review panel exists here, so review has nothing to override
            self.assertEqual(rv_meta["warnings"], [])
            self.assertNotIn("overrode --edges off", rv_run.stdout)
            self.assertEqual(rv_meta["painted_px"], df_meta["painted_px"])
            self.assertEqual(rv_meta["renders"][0]["painted_px"],
                             df_meta["renders"][0]["painted_px"])
            with Image.open(rv_out) as img:
                rv_map = np.asarray(img.convert("RGBA"))[:rv_meta["map_h"],
                                                         :rv_meta["map_w"]]
            with Image.open(df_out) as img:
                df_map = np.asarray(img.convert("RGBA"))[:df_meta["map_h"],
                                                         :df_meta["map_w"]]
            self.assertEqual(rv_map.shape, df_map.shape)
            self.assertTrue((rv_map == df_map).all(),
                            "review paint changed the diff panel")

            # all: world/design keep review's forced edges, diff stays the flat
            # panel that the diff-only composite drew
            all_meta, all_out, _run = self._build(
                td, "rv-all", "--paint", "review", "--compare", "all",
                "--edges", "off", "--ss", "1")
            self.assertIn("edges=on", all_meta["caption"])
            self.assertEqual(len(all_meta["warnings"]), 1)
            self.assertIn("overrode --edges off", all_meta["warnings"][0])
            panel = next(p for p in all_meta["panels"]
                         if p["label"].startswith("diff"))
            with Image.open(all_out) as img:
                sheet = np.asarray(img.convert("RGBA"))
            diff_panel = sheet[panel["y"]:panel["y"] + panel["h"],
                               panel["x"]:panel["x"] + panel["w"]]
            self.assertEqual(diff_panel.shape, df_map.shape)
            self.assertTrue((diff_panel == df_map).all(),
                            "the diff panel picked up review's edges")

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_review_edges_off_still_rims_and_warns(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            meta, out, run = self._build(td, "edges-off", "--paint", "review",
                                         "--edges", "off", "--ss", "1")
            self.assertEqual(len(meta["warnings"]), 1)
            self.assertIn("overrode --edges off", meta["warnings"][0])
            lines = [line for line in run.stdout.splitlines()
                     if line.startswith("warning:")]
            self.assertEqual(lines, meta["warnings"])
            self.assertIn("edges=on", meta["caption"])
            with Image.open(out) as img:
                arr = np.asarray(img.convert("RGBA"))[:meta["map_h"],
                                                      :meta["map_w"]]
            exact = np.all(arr[..., :3] == np.array((255, 210, 90)), axis=-1)
            self.assertGreater(int(exact.sum()), 100,
                               "review dropped its rim under --edges off")

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_review_ghost_off_still_draws_the_world_and_warns(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            base, bout, _run = self._build(td, "base", "--paint", "review")
            off, oout, run = self._build(td, "off", "--paint", "review",
                                         "--ghost", "off")
            self.assertEqual(len(off["warnings"]), 1)
            self.assertIn("draws the world opaque and overrode --ghost off",
                          off["warnings"][0])
            lines = [line for line in run.stdout.splitlines()
                     if line.startswith("warning:")]
            self.assertEqual(len(lines), 1, run.stdout)
            with Image.open(bout) as img:
                a = np.asarray(img.convert("RGBA"))
            with Image.open(oout) as img:
                b = np.asarray(img.convert("RGBA"))
            self.assertTrue(a.shape == b.shape and bool((a == b).all()),
                            "--ghost off dropped the world review exists to show")

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_compare_review_world_panel_is_the_dim_world(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            meta, out, _run = self._build(td, "cmp-world", "--paint", "review",
                                          "--compare", "world", "--ss", "1")
            with Image.open(out) as img:
                arr = np.asarray(img.convert("RGBA"))
            accent = np.array((255, 210, 90), np.uint8)
            counts = {}
            for panel in meta["panels"]:
                name = panel["label"].split(" — ")[0]
                crop = arr[panel["y"]:panel["y"] + panel["h"],
                           panel["x"]:panel["x"] + panel["w"]]
                counts[name] = int(np.all(crop[..., :3] == accent, axis=-1).sum())
            self.assertEqual(counts["world"], 0,
                             "review's world panel got the design's amber rim")
            self.assertGreater(counts["design"], 0)
            self.assertEqual(set(meta["legend"]), {"world", "design"})

    @unittest.skipUnless(os.path.exists(GALLERY),
                         "the gallery schematic is not available")
    def test_cli_review_without_a_site_warns(self):
        with tempfile.TemporaryDirectory() as td:
            jp = os.path.join(td, "ns.json")
            out = os.path.join(td, "ns.png")
            run = subprocess.run([sys.executable, str(ROOT / "vision.py"), "build",
                                  "--schem", GALLERY, "--paint", "review",
                                  "--json", jp, "--out", out],
                                 capture_output=True, text=True, cwd=td, timeout=600)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            with open(jp) as fh:
                meta = json.load(fh)["meta"]
            self.assertEqual(len(meta["warnings"]), 1)
            self.assertIn("no world to review against", meta["warnings"][0])
            self.assertEqual(set(meta["legend"]), {"world", "design"})
            self.assertTrue(os.path.exists(out))

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_compare_review_does_not_crash_and_uses_review_legend(self):
        with tempfile.TemporaryDirectory() as td:
            meta, _out, _run = self._build(td, "cmp", "--paint", "review",
                                           "--compare", "design")
            self.assertEqual(set(meta["legend"]), {"world", "design"})
            self.assertEqual(len(meta["panels"]), 1)
            self.assertEqual(meta.get("paint"), "review")


class EmptyFrameTests(unittest.TestCase):
    """Item 8: a frame that paints no scene pixels is measured and called out."""

    SNAPSHOT = str(HERE / "room_ab_library_gallery.json")
    FAR = ("--eye", "10000,10000,10000", "--look", "10001,10001,10001")

    def test_raster_measures_the_map_before_the_caption(self):
        stack = vision._stack()
        sc = vision.scene_mod.Scene({(0, 0, 0): "minecraft:stone"}, stack)
        cam = vision.raster.Camera(yaw="NE", px_per_block=16)
        _img, plain = vision.raster.render(sc, cam, paint="material")
        _img2, captioned = vision.raster.render(sc, cam, paint="material",
                                                caption="a caption panel")
        self.assertGreater(plain["painted_px"], 0)
        self.assertGreater(plain["painted_fraction"], 0.0)
        self.assertFalse(plain["empty_frame"])
        # the caption panel is not scene pixels: it must not change the count
        self.assertEqual(plain["painted_px"], captioned["painted_px"])

        _blank, empty = vision.raster.render(vision.scene_mod.Scene({}, stack), cam)
        self.assertEqual(empty["painted_px"], 0)
        self.assertEqual(empty["painted_fraction"], 0.0)
        self.assertTrue(empty["empty_frame"])

    def _build(self, td, tag, *extra):
        jp = os.path.join(td, f"{tag}.json")
        out = os.path.join(td, f"{tag}.png")
        run = subprocess.run([sys.executable, str(ROOT / "vision.py"), "build",
                              "--script", MODULE, "--site-snapshot", self.SNAPSHOT,
                              *extra, "--json", jp, "--out", out],
                             capture_output=True, text=True, cwd=td, timeout=600)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        with open(jp) as fh:
            return json.load(fh)["meta"], out, run

    def _empty_lines(self, run):
        return [line for line in run.stdout.splitlines() if "(empty frame)" in line]

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_normal_and_empty_build(self):
        with tempfile.TemporaryDirectory() as td:
            meta, out, run = self._build(td, "norm")
            self.assertTrue(os.path.exists(out))
            self.assertGreater(meta["painted_px"], 0)
            self.assertGreater(meta["painted_fraction"], 0.0)
            self.assertFalse(meta["empty_frame"])
            self.assertEqual(meta["renders"][0]["painted_px"], meta["painted_px"])
            self.assertFalse(meta["renders"][0]["empty_frame"])
            self.assertEqual(self._empty_lines(run), [])

            meta, out, run = self._build(td, "far", *self.FAR)
            self.assertTrue(os.path.exists(out), "the empty PNG must still be written")
            self.assertEqual(meta["painted_px"], 0)
            self.assertEqual(meta["painted_fraction"], 0.0)
            self.assertTrue(meta["empty_frame"])
            self.assertTrue(meta["renders"][0]["empty_frame"])
            lines = self._empty_lines(run)
            self.assertEqual(len(lines), 1, run.stdout)
            self.assertIn("eye (10000, 10000, 10000)", lines[0])
            self.assertIn("anchor (-119, 119, 313)", lines[0])
            self.assertIn(lines[0], meta["warnings"])

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_levels_aggregate_their_tiles(self):
        with tempfile.TemporaryDirectory() as td:
            meta, _out, run = self._build(td, "levels", "--levels")
            self.assertEqual(meta["tiles"], 8)
            self.assertGreater(meta["painted_px"], 0)
            self.assertFalse(meta["empty_frame"])
            self.assertEqual(meta["renders"][0]["painted_px"], meta["painted_px"])
            self.assertFalse(meta["renders"][0]["empty_frame"])
            self.assertEqual(self._empty_lines(run), [])

            # a zoom box holding no design level selects no tile: blank sheet
            meta, _out, run = self._build(td, "none", "--levels",
                                          "--zoom", "0,20,0,10,22,10")
            self.assertEqual(meta["tiles"], 0)
            self.assertEqual(meta["painted_px"], 0)
            self.assertTrue(meta["empty_frame"])
            self.assertEqual(meta["renders"][0]["yaw"], "plan")
            lines = self._empty_lines(run)
            self.assertEqual(len(lines), 1, run.stdout)

    @unittest.skipUnless(os.path.isdir(REGION) and os.path.exists(MODULE),
                         "the game tree / gallery module is not available")
    def test_cli_compare_aggregates_its_panels(self):
        with tempfile.TemporaryDirectory() as td:
            meta, _out, run = self._build(td, "cmp", "--compare", "world")
            self.assertGreater(meta["painted_px"], 0)
            self.assertFalse(meta["empty_frame"])
            self.assertEqual(meta["painted_px"],
                             sum(p["painted_px"] for p in meta["panels"]))
            self.assertTrue(all(not p["empty_frame"] for p in meta["panels"]))
            self.assertEqual(self._empty_lines(run), [])

            meta, _out, run = self._build(td, "cmp0", "--compare", "world",
                                          *self.FAR)
            self.assertEqual(meta["painted_px"], 0)
            self.assertEqual(meta["painted_fraction"], 0.0)
            self.assertTrue(meta["empty_frame"])
            self.assertTrue(all(p["empty_frame"] for p in meta["panels"]))
            lines = self._empty_lines(run)
            self.assertEqual(len(lines), 1, run.stdout)
            self.assertIn(lines[0], meta["warnings"])


if __name__ == "__main__":
    unittest.main()
