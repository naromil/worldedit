"""Othplein interior fit-out — the generated furniture, for the offline renderer.

The design itself is `othplein_design/design.json` (world coordinates, written by
`~/.hermes/cache/scratch/othplein/design.py`). This module is only the bridge the renderer
wants: design-space coordinates, the site constants, and a self_check.

    python3 vision/vision.py build --script builds/othplein_fitout.py --yaw plan
    python3 vision/vision.py build --script builds/othplein_fitout.py --only y=79 --ghost existing
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "othplein_design", "design.json")
REGION_DIR = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
              "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")
FLOOR_Y = 62

_rows = json.load(open(DATA))
X0 = min(r["x"] for r in _rows)
Y0 = min(r["y"] for r in _rows)
Z0 = min(r["z"] for r in _rows)
W = max(r["x"] for r in _rows) - X0 + 1
H = max(r["y"] for r in _rows) - Y0 + 1
L = max(r["z"] for r in _rows) - Z0 + 1
ORIGIN = (0, 0, 0)


def _full(bid: str) -> str:
    """`barrel` -> `minecraft:barrel`; a state already namespaced is kept as it is."""
    return bid if ":" in bid.split("[")[0] else "minecraft:" + bid


def _blocks() -> dict:
    out = {}
    for r in _rows:
        out[(r["x"] - X0, r["y"] - Y0, r["z"] - Z0)] = _full(r["block"])
    return out


class Build:
    def __init__(self, blocks: dict):
        self.blocks = blocks
        self.W, self.H, self.L = W, H, L
        self.names = sorted(set(blocks.values()))


def build() -> Build:
    return Build(_blocks())


def self_check(b: Build, old: dict) -> tuple:
    """-> (fatal, cells left as air because the world already holds something).

    Same three rules the design was generated under: inside the box, never into an occupied
    world cell, and never stacked on air.
    """
    bad, skipped = [], []
    blocks = b.blocks
    for (x, y, z), name in blocks.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append(f"outside the box: {(x, y, z)} {name}")
            continue
        if old.get((x, y, z)) is not None:
            skipped.append((x, y, z, old[(x, y, z)], name))
            continue
        if y > 0 and not any(k in name for k in ("lantern", "sconce", "_sign", "candle")):
            below = old.get((x, y - 1, z)) or blocks.get((x, y - 1, z))
            if below is None:
                bad.append(f"nothing under it: {(x, y, z)} {name}")
    return bad, skipped


if __name__ == "__main__":
    b = build()
    print(f"dims {W}x{H}x{L}  design (0,0,0) = world ({X0}, {Y0}, {Z0})  "
          f"{len(b.blocks)} blocks, {len(b.names)} distinct states")
    from collections import Counter
    for n, c in Counter(v.split("[")[0] for v in b.blocks.values()).most_common(12):
        print(f"  {n} x{c}")
