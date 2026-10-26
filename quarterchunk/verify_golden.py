#!/usr/bin/env python3
"""verify_golden.py — prove qcmodel.py still matches QCSimple's own export.

Rebuilds the fixture of `QCSimple/src/test/resources/golden/unit-export-baseline.txt`
(TestFixtures.buildFixtureLayers) with qcmodel, rebases the block map the way
BlockNBTConverter.convertMapToTag does, and compares block for block.

    python3 verify_golden.py            # -> "PASS: 7254 / 7254 blocks identical"

A mismatch means qcmodel.py drifted from the Java rules, not that the baseline is
wrong: the baseline is the app's checked-in golden file and the Java app owns the
contract.  Fix qcmodel.py, never the baseline.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qcmodel as Q

BASELINE = os.path.expanduser(
    "~/Projects/QCSimple/src/test/resources/golden/unit-export-baseline.txt")

# the checked-in golden file has moved around the QCSimple tree as gradle copied it; take the
# first that exists rather than failing on a path the project no longer uses.
BASELINE_PATHS = [
    BASELINE,
    os.path.expanduser("~/Projects/QCSimple/build/resources/test/golden/unit-export-baseline.txt"),
    os.path.expanduser("~/Projects/QCSimple/bin/test/golden/unit-export-baseline.txt"),
]
BASELINE = next((p for p in BASELINE_PATHS if os.path.exists(p)), BASELINE)


def flagged_square(dx, dz):
    """TestFixtures.flaggedSquare: every wall/gate case on a 2x2 group."""
    return [
        ((dx, dz), Q.QCUnit(walls=("east", "south"))),
        ((dx + 1, dz), Q.QCUnit(walls=("west", "south"), gates=("south",))),
        ((dx, dz + 1), Q.QCUnit(walls=("north", "east"), gates=("east",))),
        ((dx + 1, dz + 1), Q.QCUnit(walls=("west", "north"), gates=("west", "north"))),
    ]


def fixture_layout():
    lay = Q.Layout()
    for (dx, dz), u in flagged_square(3, 3):          # layer 1
        lay.add(dx, 1, dz, u)
    for dx, dz in ((20, 20), (21, 20), (20, 21)):     # layer 1, L-shaped group
        lay.add(dx, 1, dz)
    for (dx, dz), u in flagged_square(3, 3):          # layer 2
        lay.add(dx, 2, dz, u)
    for dx, dz in ((14, 14), (15, 14), (14, 15), (15, 15)):   # layer 2, 2x2 open
        lay.add(dx, 2, dz)
    lay.add(10, 3, 10)                                # layer 3, isolated unit
    return lay


def read_baseline(path):
    gold = {}
    with open(path) as fh:
        for line in fh:
            if not line.strip():
                continue
            x, y, z, name = line.split()
            gold[(int(x), int(y), int(z))] = name
    return gold


def main():
    if not os.path.exists(BASELINE):
        print(f"baseline not found: {BASELINE}")
        return 2

    blocks = Q.export(fixture_layout())
    ox, oy, oz = (min(p[i] for p in blocks) for i in range(3))
    mine = {(x - ox, y - oy, z - oz): n for (x, y, z), n in blocks.items()}
    gold = read_baseline(BASELINE)

    bad = sorted(p for p in set(mine) | set(gold) if mine.get(p) != gold.get(p))
    if bad:
        print(f"FAIL: {len(bad)} of {len(gold)} cells differ")
        for p in bad[:20]:
            print(f"   {p}  qcmodel={mine.get(p)}  baseline={gold.get(p)}")
        return 1

    print(f"PASS: {len(gold)} / {len(gold)} blocks identical to "
          f"QCSimple's golden export baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
