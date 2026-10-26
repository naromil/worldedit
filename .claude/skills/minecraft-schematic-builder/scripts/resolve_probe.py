"""resolve_probe.py — can the offline renderer actually draw these block states?

    VISION_DIR=~/Tools/worldedit/vision python3 resolve_probe.py \
        minecraft:stone_bricks rechiseled:stone_path_connecting \
        minecraft:stone_brick_wall "minecraft:stone_brick_wall[up=true,east=low,north=none,south=none,west=low,waterlogged=false]"

    python3 resolve_probe.py --states-file ids.txt

Run this BEFORE designing in a palette. A state that resolves with no geometry is drawn as a
labelled placeholder — the render then shows a checkerboard where your paving should be, and
nothing about the build fails, so the defect only shows up when the player looks at it.

Prints `ok` (with a cuboid count), `NOGEOM` (blockstate found, no model geometry — an added
model loader such as `fusion:connecting`, or a multipart block given a bare id) or `UNRESOLVED`
(no blockstate / no variant matches) plus the resolver's own reason.
"""
from __future__ import annotations

import os
import sys

VISION = os.environ.get("VISION_DIR", os.path.expanduser("~/Tools/worldedit/vision"))
sys.path.insert(0, VISION)
import assets                                            # noqa: E402


def main(argv):
    states, i = [], 0
    while i < len(argv):
        if argv[i] == "--states-file":
            i += 1
            with open(os.path.expanduser(argv[i])) as fh:
                states += [ln.strip() for ln in fh if ln.strip() and not ln.startswith("#")]
        elif argv[i].startswith("--"):
            i += 1
            continue
        else:
            states.append(argv[i])
        i += 1
    if not states:
        print(__doc__)
        return 2

    stack = assets.Stack.from_instance()
    bad = 0
    for state in states:
        res = stack.resolve(state)
        if isinstance(res, assets.Unresolved):
            kind = "UNRESOLVED"
            why = str(getattr(res, "reason", "") or "")
        elif not (getattr(res, "cuboids", None) or []):
            kind = "NOGEOM"
            why = str(getattr(res, "reason", "") or getattr(res, "placeholder", "") or "")
        else:
            kind, why = "ok", ""
        bad += kind != "ok"
        print(f"{kind:11s} {state}" + (f"   {why[:100]}" if why else ""))
    print(f"\n{len(states) - bad}/{len(states)} drawable")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
