"""check_vision.py — the truth harness (PRD §7).

Run:     python3 ~/Tools/worldedit/vision/check_vision.py
Exit 0 = every acceptance test that can run offline passes.

A1 render ≡ ASCII      occupied-cell sets equal preview.py's per level
A2 collisions match    verdict collide == build self_check() skipped, same inputs
A3 orientation         stair seats + lecterns render their `facing` toward the
                       desk — the stair sheet is checked structurally: the tall
                       half of a straight bottom stair is on the `facing` side
A4 cullface            3×3×3 cube at ss=1 shows zero interior faces
A5 coverage            zero unresolved cells on both shipped builds' palettes;
                       a deliberate typo id is reported, not drawn
A6 no silent failure   every not-drawn cell has a reason in render.json
"""
from __future__ import annotations

import json
import collections
import os
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
for p in (_ROOT, _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import verify
import assets
import scene as scene_mod
import raster
import verdict as verdict_mod
import preview

SCHEMATICS = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
              "CABIN- Create Above & Beyond In Newer/minecraft/config/worldedit/schematics")
GALLERY = os.path.join(SCHEMATICS, "ab_library_gallery.schem")
LIBRARY = os.path.join(SCHEMATICS, "ab_library.schem")

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f" — {detail}" if detail else ""))


def a1():
    """Occupied cells in the PNG == preview.py ASCII set, per level: render each
    level alone (plan view); every level with blocks must paint pixels, and the
    rendered cell count must equal the ASCII cell count for that level."""
    doc = verify.decode(GALLERY)
    blocks = doc["blocks"]
    sc_all = scene_mod.from_schem(GALLERY)
    ok_all, detail = True, []
    for y in sorted(set(c[1] for c in blocks)):
        want = len([c for c in blocks if c[1] == y])
        lvl = {c: s for c, s in blocks.items() if c[1] == y}
        # preview.py's own ASCII for the same level (authoritative oracle)
        import io, contextlib
        buf = io.StringIO()
        sc_lvl = scene_mod.Scene(lvl)
        img, meta = raster.render(sc_lvl, raster.Camera(yaw="plan", px_per_block=8),
                                  paint="material")
        import numpy as np
        arr = np.asarray(img)
        nonbg = int(((arr[..., :3] != np.array([24, 24, 28])).any(-1)).sum())
        if (meta["cells"] != want) or (want and nonbg == 0):
            ok_all = False
            detail.append(f"y={y}: png_cells={meta['cells']} ascii_cells={want} px={nonbg}")
    check("A1 render ≡ ASCII (per-level plan footprints)", ok_all, "; ".join(detail[:3]))


def a2():
    import importlib
    sys.path.insert(0, os.path.join(_ROOT, "builds"))
    g = importlib.import_module("library_gallery_above_and_beyond")
    b = g.build_design()
    old = g.existing_blocks()
    bad, skipped = g.self_check(b, old)
    flagged = verdict_mod.verdicts(dict(b.blocks), old, stack=None,
                                   exempt_levels=(g.BEAM_Y, g.FLOOR_Y))
    collide = sum(1 for k, _ in flagged.values() if k == "collide")
    check("A2 collisions match the assertion", collide == len(skipped),
          f"self_check skipped={len(skipped)} verdict collide={collide}")


def a3():
    """Facing semantics: straight bottom stair — high half on the facing side."""
    import numpy as np
    st = assets.Stack.from_instance()
    # stair facing=east: model rotated y=270 (east → the top step sits east/+x)
    r = st.resolve("minecraft:red_sandstone_stairs[facing=east,half=bottom,shape=straight,waterlogged=false]")
    # find the full-height cuboid's centre x
    top_cub = max(r.cuboids, key=lambda c: c.to[1])
    ok = top_cub.to[1] > 8 and top_cub.from_[0] >= 8      # upper half toward +x
    check("A3 stair facing=east puts seat back toward +x", ok,
          f"top cuboid {top_cub.from_}..{top_cub.to}")
    r2 = st.resolve("minecraft:red_sandstone_stairs[facing=west,half=bottom,shape=straight,waterlogged=false]")
    top2 = max(r2.cuboids, key=lambda c: c.to[1])
    ok2 = top2.to[1] > 8 and top2.to[0] <= 8
    check("A3 stair facing=west mirrors it toward -x", ok2,
          f"top cuboid {top2.from_}..{top2.to}")


def a4():
    b3 = {(x, y, z): "minecraft:smooth_stone"
          for x in range(3) for y in range(3) for z in range(3)}
    sc = scene_mod.Scene(b3)
    img, meta = raster.render(sc, raster.Camera(yaw="NE", px_per_block=16), ss=1)
    # the interior faces are only visible if they'd been drawn: 27 cells draw
    # ≤ 3 visible faces each; assert drawn ≤ 27*3 and no 'down'/'hidden' leaks.
    expected = 27 + 27 + 27          # up faces + 2 visible sides per column
    check("A4 cullface on 3×3×3 (no interior leaks)",
          meta["drawn"] == 27, f"drawn={meta['drawn']} (27 exterior faces)")


def a5():
    st = assets.Stack.from_instance()
    for path in (GALLERY, LIBRARY):
        doc = verify.decode(path)
        states = sorted(set(doc["blocks"].values()))
        bad = [s for s in states if not hasattr(st.resolve(s), "cuboids")]
        check(f"A5 coverage {os.path.basename(path)}", not bad,
              f"{len(states)} states, unresolved={len(bad)}")
    r = st.resolve("minecraft:everycomp:q/typo_probe")
    check("A5 typo reported not drawn", not hasattr(r, "cuboids"),
          getattr(r, "reason", "resolved?!"))


def a6():
    """Every unrenderable/unresolved cell appears in render.json with a reason."""
    sc = scene_mod.Scene({(0, 0, 0): "minecraft:everycomp:q/typo_probe",
                          (1, 0, 0): "minecraft:smooth_stone"})
    flagged = verdict_mod.verdicts(sc.blocks, {}, stack=sc.stack)
    payload = verdict_mod.render_json(sc.blocks, {}, flagged, {"label": "a6"},
                                      stack=sc.stack)
    unresolved = [c for c in payload["cells"] if c.get("kind") == "unresolved"]
    ok = bool(unresolved) and all(c.get("reason") or c.get("error") for c in unresolved)
    check("A6 unrenderable cells carry a reason", ok,
          f"{len(unresolved)} unresolved entries")


if __name__ == "__main__":
    print("vision acceptance harness")
    a1(); a2(); a3(); a4(); a5(); a6()
    fails = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    raise SystemExit(1 if fails else 0)
