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
            self.assertEqual(box, [3, 2, 3])
            with open(path) as fh:
                doc = json.load(fh)
            self.assertEqual(doc["version"], 1)
            self.assertEqual(doc["origin"], [10, 20, 30])
            self.assertEqual(doc["box"], [3, 2, 3])
            self.assertIn("10,20,30", doc["cells"])
            self.assertEqual(doc["cells"]["12,21,32"], "minecraft:dirt")
            self.assertEqual(doc["metadata"]["region_dir"], "/region")
            self.assertEqual(doc["metadata"]["design_bounds"], [[0, 0, 0], [2, 1, 2]])

            # the loader's own mapping reproduces the live read exactly
            anchor, loaded_box, design = vision._load_snapshot(path)
            self.assertEqual(anchor, (10, 20, 30))
            self.assertEqual(loaded_box, (3, 2, 3))
            self.assertEqual(design, cells)

            leftovers = [p for p in os.listdir(td) if ".tmp." in p]
            self.assertEqual(leftovers, [], "atomic write left a temporary file")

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


if __name__ == "__main__":
    unittest.main()
