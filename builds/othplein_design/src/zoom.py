"""Zoom render of one floor: walls at walking height, floor, and the new furniture.

    python3 zoom.py <walk> <x0> <x1> <z0> <z1> <out.png>
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
import design as D  # noqa
from design_report import cat_of  # noqa
from PIL import Image, ImageDraw  # noqa

OUTD = "/home/naromil/Tools/worldedit/builds/othplein_design"
PLACED = {(r["x"], r["y"], r["z"]): r["block"]
          for r in json.load(open(os.path.join(OUTD, "design.json")))}
COLOUR = {"lamp": (255, 226, 120), "seat": (250, 150, 60), "counter/table": (120, 180, 255),
          "storage": (170, 120, 70), "machine": (230, 70, 70), "plant": (110, 220, 110),
          "runner": (200, 120, 240), "sign/bars": (210, 210, 210), "other": (255, 255, 255)}

w = int(sys.argv[1]); x0, x1, z0, z1 = (int(v) for v in sys.argv[2:6])
out = sys.argv[6] if len(sys.argv) > 6 else os.path.join(OUTD, f"zoom_y{w}.png")
SC = 16
img = Image.new("RGB", ((x1 - x0) * SC + 40, (z1 - z0) * SC + 60), (10, 10, 12))
dr = ImageDraw.Draw(img)
for x in range(x0, x1):
    for z in range(z0, z1):
        px = 20 + (x - x0) * SC
        pz = 40 + (z - z0) * SC
        col = (18, 18, 20)                                        # open air
        if D.wget(x, w, z) is not None:
            col = (200, 200, 205)                                 # wall / obstacle at walking height
        elif D.wget(x, w - 1, z) is not None:
            col = (72, 72, 80)                                    # floor
        if D.wget(x, w + 5, z) is not None or D.wget(x, w + 6, z) is not None:
            col = tuple(min(255, c + 25) for c in col)            # ceiling beam
        dr.rectangle([(px, pz), (px + SC - 1, pz + SC - 1)], fill=col)
        if (x - x0) % 8 == 0:
            dr.line([(px, 40), (px, 40 + (z1 - z0) * SC)], fill=(90, 90, 110))
        if (z - z0) % 8 == 0:
            dr.line([(20, pz), (20 + (x1 - x0) * SC, pz)], fill=(90, 90, 110))
for (x, y, z), b in PLACED.items():
    if not (x0 <= x < x1 and z0 <= z < z1):
        continue
    if not (w <= y <= w + 6):
        continue
    px = 20 + (x - x0) * SC
    pz = 40 + (z - z0) * SC
    dr.rectangle([(px + 2, pz + 2), (px + SC - 3, pz + SC - 3)], fill=COLOUR[cat_of(b)])
dr.text((20, 14), f"walk {w}  x{x0}..{x1}  z{z0}..{z1}   wall=grey floor=dark "
                  f"lamp=yellow seat=orange counter=blue store=brown machine=red plant=green",
        fill=(255, 255, 255))
img.save(out)
print("wrote", out)
