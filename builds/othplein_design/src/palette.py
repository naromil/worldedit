"""What block ids does the pack actually have in this city? (for picking furniture safely)

    python3 palette.py            # candidate families with counts over above-ground Othplein
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

SCRATCH = os.path.expanduser("~/.hermes/cache/scratch/othplein")
bl = read_box(SCRATCH, -204, -76, 244, 372, 62, 126)
cnt = collections.Counter(short(b) for b in bl.values())
print("# distinct ids", len(cnt), " blocks", len(bl))
GROUPS = {
    "seat/stair": ("_stairs",),
    "table/slab": ("_slab",),
    "bench": ("bench",),
    "chair/stool": ("chair", "stool", "sofa"),
    "storage": ("chest", "barrel", "crate", "drawer", "cabinet", "basket", "sack"),
    "shelf": ("bookshelf", "shelf", "bookcase"),
    "desk/lectern": ("desk", "lectern", "table"),
    "plant": ("flower_pot", "potted", "plant", "sapling", "flower", "leaves", "bush",
              "clover", "fern", "vine"),
    "light": ("lantern", "torch", "candle", "froglight", "glowstone", "lamp", "sconce",
              "sea_lantern"),
    "sign": ("_sign",),
    "carpet/rug": ("carpet", "rug"),
    "machine": ("press", "mixer", "saw", "drill", "fan", "pump", "basin", "tank", "spout",
                "depot", "belt", "cogwheel", "shaft", "gearbox", "bearing", "piston",
                "deployer", "chute", "funnel", "hopper", "millstone", "crushing"),
    "display": ("display", "nixie", "gauge", "frame", "painting", "board", "clock"),
    "bars/fence": ("iron_bars", "bars", "fence", "_wall"),
    "bed": ("bed",),
    "door/window": ("_door", "_window", "trapdoor"),
}
for label, keys in GROUPS.items():
    hits = [(n, c) for n, c in cnt.most_common() if any(k in n for k in keys)]
    print(f"\n## {label} ({len(hits)})")
    print("   " + ", ".join(f"{n}:{c}" for n, c in hits[:40]))
