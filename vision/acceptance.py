"""acceptance.py — SUPERVISOR GATE for vision/. Owned by Hermes, not by the worker.

    cd ~/Tools/worldedit/vision && python3 acceptance.py

Exit 0 = every acceptance check passes. This file is hash-checked at startup
(tests/acceptance.sha256): if it differs, the gate fails before running anything.
Do NOT edit it, and do not "fix" a failure by changing the test — the test defines
the contract. Checks marked (fails-now) are the round-1 work list.

Why this exists next to check_vision.py: check_vision.py compares the renderer's own
reported numbers with its own inputs (counts, not pixels), so it passes while the
render is off by a pixel per block. This gate consults *pixels* and *JSON* only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE, os.path.join(ROOT, "builds")):
    if p not in sys.path:
        sys.path.insert(0, p)

import verify                      # noqa: E402
import scene as scene_mod          # noqa: E402
import raster                      # noqa: E402
import assets as assets_mod        # noqa: E402

INST = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
        "CABIN- Create Above & Beyond In Newer/minecraft")
SCHEM_DIR = os.path.join(INST, "config/worldedit/schematics")
GALLERY = os.path.join(SCHEM_DIR, "ab_library_gallery.schem")
REGION = os.path.join(INST, "saves/Above and Beyond/region")
SNAPSHOT = os.path.join(HERE, "tests/room_ab_library_gallery.json")
MODULE = "builds/library_gallery_above_and_beyond.py"
OUT = os.path.join(HERE, "out")
BG = np.array([24, 24, 28])        # raster background

results: list[tuple[str, bool, str]] = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"\n        {detail}" if detail else ""))


def cli(*args, timeout=600):
    """Run the CLI; -> (exit code, stdout+stderr, parsed json path or None)."""
    cmd = [sys.executable, os.path.join(HERE, "vision.py"), *args]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    return r.returncode, (r.stdout + r.stderr).strip()


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


def pixels(cells, yaw="plan", ppb=1):
    """-> (painted boolean mask, meta) for a scene, as rendered."""
    img, meta = raster.render(scene_mod.Scene(cells),
                              raster.Camera(yaw=yaw, px_per_block=ppb), paint="material")
    a = np.asarray(img.convert("RGB")).astype(int)
    return (np.abs(a - BG).sum(-1) > 0), meta


def content_bbox(mask):
    ys, xs = np.where(mask)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


# ---------------------------------------------------------------- A1
def a1_pixel_truth():
    """(fails-now) One block must paint exactly ppb x ppb pixels; two adjacent
    blocks exactly 2*ppb x ppb. The current fill is inclusive of both edges, so
    every block bleeds one pixel over its neighbour and no pixel maps to a cell."""
    bad = []
    for ppb in (1, 2, 4):
        m, _ = pixels({(0, 0, 0): "minecraft:smooth_stone"}, ppb=ppb)
        b = content_bbox(m)
        w, h = b[2] - b[0] + 1, b[3] - b[1] + 1
        if (w, h) != (ppb, ppb):
            bad.append(f"ppb={ppb}: 1 block paints {w}x{h}, want {ppb}x{ppb}")
    for ppb in (1, 4):
        m, _ = pixels({(0, 0, 0): "minecraft:smooth_stone",
                       (1, 0, 0): "minecraft:smooth_stone"}, ppb=ppb)
        b = content_bbox(m)
        w, h = b[2] - b[0] + 1, b[3] - b[1] + 1
        if (w, h) != (2 * ppb, ppb):
            bad.append(f"ppb={ppb}: 2 adjacent blocks paint {w}x{h}, want {2 * ppb}x{ppb}")
    check("A1 block == ppb x ppb pixels, no overhang", not bad, "; ".join(bad))


# ---------------------------------------------------------------- A2
def a2_level_sets():
    """(fails-now) Per level, the set of painted cells must equal the block set —
    the PRD's A1, measured in pixels. preview.py's ASCII is the same set, so this
    is the oracle check, not a count comparison."""
    blocks = verify.decode(GALLERY)["blocks"]
    bad, checked = [], 0
    for y in sorted({c[1] for c in blocks}):
        lvl = {c: s for c, s in blocks.items() if c[1] == y}
        m, _ = pixels(lvl, ppb=1)
        b = content_bbox(m)
        if b is None:
            bad.append(f"y={y}: nothing painted for {len(lvl)} blocks")
            continue
        px0, py0 = b[0], b[1]
        minx = min(c[0] for c in lvl)
        minz = min(c[2] for c in lvl)
        got = {(minx + (px - px0), minz + (py - py0))
               for py, px in zip(*np.where(m))}
        want = {(c[0], c[2]) for c in lvl}
        checked += 1
        if got != want:
            extra = sorted(got - want)[:4]
            missing = sorted(want - got)[:4]
            bad.append(f"y={y}: {len(got)} painted cells vs {len(want)} blocks; "
                       f"extra={extra} missing={missing}")
    check(f"A2 painted cell set == block set, per level ({checked} levels)",
          not bad, "; ".join(bad[:3]))


# ---------------------------------------------------------------- A3
def a3_cullface():
    """Visibly drawn faces must be exactly 3n^2 for an n-cube (up + two sides per
    column, no interior faces). Regression guard: this passes today."""
    bad = []
    for n in (1, 2, 3):
        cells = {(x, y, z): "minecraft:smooth_stone"
                 for x in range(n) for y in range(n) for z in range(n)}
        _, meta = pixels(cells, yaw="NE", ppb=8)
        if meta["drawn"] != 3 * n * n:
            bad.append(f"{n}cube drew {meta['drawn']} faces, want {3 * n * n}")
    check("A3 cullface: drawn == 3n^2 interior faces culled", not bad, "; ".join(bad))


# ---------------------------------------------------------------- A4
def a4_module_site():
    """(fails-now) `build --module` must take the site (region dir + box) from the
    build script's own constants — REGION_DIR / X0,Y0,Z0 — with no --site flag, so
    the documented one-argument workflow works and support/collide verdicts are not
    computed against an empty room."""
    jpath = os.path.join(OUT, "acc_module.json")
    code, log = cli("build", "--module", MODULE, "--paint", "verdict",
                    "--json", jpath, "--out", os.path.join(OUT, "acc_module.png"))
    if code != 0 or not os.path.exists(jpath):
        check("A4 module path uses the module's own site", False, f"exit={code} {log[:200]}")
        return
    c = load_json(jpath)["counts"]
    ok = c.get("existing_cells", 0) > 0 and c.get("unsupported", 999) <= 20
    check("A4 module path uses the module's own site", ok,
          f"existing_cells={c.get('existing_cells')} (want >0) "
          f"unsupported={c.get('unsupported')} (want <=20) "
          f"collide={c.get('collide')} counts={c}")


# ---------------------------------------------------------------- A5
def a5_reasons_and_caption():
    """(fails-now) render.json must carry a caption, and every cell that is not
    drawn as its real model — unresolved, placeholder, faceless — must be named with
    a reason. 45 cells of the gallery render as placeholders today
    (rechiseled:stone_squares_connecting) and the image says nothing about it."""
    jpath = os.path.join(OUT, "acc_caption.json")
    code, log = cli("build", "--module", MODULE, "--site", REGION, "-119", "119", "313",
                    "--paint", "verdict", "--json", jpath,
                    "--out", os.path.join(OUT, "acc_caption.png"))
    if code != 0 or not os.path.exists(jpath):
        check("A5 caption + a reason for every not-drawn cell", False,
              f"exit={code} {log[:200]}")
        return
    doc = load_json(jpath)
    cap = (doc.get("meta") or {}).get("caption") or ""
    kinds = {"unresolved", "placeholder", "unrenderable", "faceless", "state_mismatch"}
    flagged = [c for c in doc.get("cells", []) if c.get("kind") in kinds]
    no_reason = [c for c in flagged if not (c.get("reason") or c.get("error"))]
    bad = []
    if not cap.strip():
        bad.append("meta.caption missing or empty")
    if not flagged:
        bad.append("no flagged cells at all — check is vacuous")
    if no_reason:
        bad.append(f"{len(no_reason)} flagged cells carry no reason, e.g. {no_reason[0]}")
    check("A5 caption + a reason for every not-drawn cell", not bad,
          "; ".join(bad) or f"caption={cap[:60]!r} flagged={len(flagged)}")


# ---------------------------------------------------------------- A6
def a6_terrain_elevation():
    """(fails-now) Terrain must encode elevation, not just surface colour: the PNG's
    luminance must correlate with the height grid *within* the modal surface
    material. A flat categorical map has zero within-material variance."""
    jpath = os.path.join(OUT, "acc_terrain.json")
    png = os.path.join(OUT, "acc_terrain.png")
    x0, x1, z0, z1 = -256, -160, -32, 64
    code, log = cli("terrain", REGION, str(x0), str(x1), str(z0), str(z1),
                    "--json", jpath, "--out", png)
    if code != 0 or not os.path.exists(jpath) or not os.path.exists(png):
        check("A6 terrain encodes elevation (within-material relief)", False,
              f"terrain --json missing or failed: exit={code} {log[:200]}")
        return
    doc = load_json(jpath)
    h = np.asarray(doc.get("heights") or [], dtype=float)
    mats = doc.get("materials")
    if h.ndim != 2 or h.size == 0 or mats is None:
        check("A6 terrain encodes elevation (within-material relief)", False,
              f"terrain --json lacks a 2-D 'heights' grid + 'materials' "
              f"(keys={sorted(doc)})")
        return
    img = np.asarray(Image.open(png).convert("L").resize((h.shape[1], h.shape[0]),
                                                         Image.NEAREST), dtype=float)
    mats = np.asarray(mats).astype(str)
    vals, counts = np.unique(mats, return_counts=True)
    modal = vals[counts.argmax()]
    sel = (mats == modal) & (h > np.nanmin(h))
    bad = []
    if sel.sum() < 30:
        bad.append(f"only {sel.sum()} cells in the modal material {modal} — check not meaningful")
    else:
        r_modal = float(np.corrcoef(h[sel], img[sel])[0, 1])
        r_all = float(np.corrcoef(h.ravel(), img.ravel())[0, 1])
        if not (r_modal >= 0.4 and r_all >= 0.5):
            bad.append(f"luminance vs height: within-material r={r_modal:.2f} "
                       f"(want >=0.4), overall r={r_all:.2f} (want >=0.5)")
        # A correlation alone can be met by a material-only ramp (or by one flat
        # colour): require the modal material's own luminance to actually vary.
        uniq = int(len(np.unique(img[sel])))
        spread = float(np.ptp(img[sel]))
        if uniq < 8 or spread < 6:
            bad.append(f"luminance within {modal} takes {uniq} values over a spread of "
                       f"{spread:.0f} grey levels — relief not actually drawn, so the "
                       f"correlation above is hollow")
    if not str(doc.get("legend", "")).strip():
        bad.append("no legend in terrain json")
    check("A6 terrain encodes elevation (within-material relief)", not bad,
          "; ".join(bad) or f"modal material {modal} on {sel.sum()} cells")


# ---------------------------------------------------------------- A7
def a7_frozen_room_state():
    """(fails-now) Verdicts must be computed from a frozen room snapshot, and the two
    classes that only exist against the world must be reported: cells already in the
    world unchanged, and cells whose *state* differs. Right now 403 of the shipped
    500 cells are already in the save identically, and 39 differ only in
    chiseled_bookshelf[slot_N_occupied] — states a paste does not carry."""
    jpath = os.path.join(OUT, "acc_frozen.json")
    code, log = cli("build", "--schem", GALLERY, "--site-snapshot", SNAPSHOT,
                    "--paint", "verdict", "--json", jpath,
                    "--out", os.path.join(OUT, "acc_frozen.png"))
    if code != 0 or not os.path.exists(jpath):
        check("A7 frozen room snapshot + already_in_world / state_mismatch", False,
              f"exit={code} {log[:220]}")
        return
    c = load_json(jpath)["counts"]
    bad = []
    for k, want in (("already_in_world", 403), ("state_mismatch", 39)):
        if c.get(k) != want:
            bad.append(f"counts[{k}]={c.get(k)} want {want}")
    check("A7 frozen room snapshot + already_in_world / state_mismatch", not bad,
          "; ".join(bad) or f"counts={c}")


# ---------------------------------------------------------------- A8
def a8_no_undrawn_cell_unreported():
    """(fails-now) No cell may be drawn without its own model and go unmentioned.
    45 cells of the room are `rechiseled:stone_squares_connecting` — a connectable
    block whose custom model loader yields no cuboids — so they are drawn as a
    stand-in while render.json carries only the design's 500 cells and every caption
    reports `placeholder=0 unrenderable=0 faceless=0`. The expected set is derived
    here independently: the module's own cells resolved through assets.Stack, not
    the tool's counts."""
    import importlib
    import assets as assets_mod
    g = importlib.import_module("library_gallery_above_and_beyond")
    design = dict(g.build_design().blocks)
    site = g.existing_blocks()
    st = assets_mod.Stack.from_instance()
    expected = {}
    for cell, state in list(design.items()) + list(site.items()):
        r = st.resolve(state)
        no_geom = not (getattr(r, "cuboids", None) or [])
        if isinstance(r, assets_mod.Unresolved) or no_geom:
            expected[cell] = (state, str(getattr(r, "reason", None)
                                         or getattr(r, "placeholder", "") or "no model geometry"))
    if len(expected) < 5:
        check("A8 every model-less cell named in render.json", False,
              f"only {len(expected)} such cells — check not meaningful")
        return

    jpath = os.path.join(OUT, "acc_fakery.json")
    code, log = cli("build", "--module", MODULE, "--paint", "verdict",
                    "--json", jpath, "--out", os.path.join(OUT, "acc_fakery.png"))
    if code != 0 or not os.path.exists(jpath):
        check("A8 every model-less cell named in render.json", False, f"exit={code} {log[:200]}")
        return
    doc = load_json(jpath)
    counts = doc.get("counts", {})
    keys = ("placeholder", "unresolved", "unrenderable", "faceless")
    reported = sum(int(counts.get(k, 0) or 0) for k in keys)
    named = {(c.get("x"), c.get("y"), c.get("z"))
             for c in doc.get("cells", []) if c.get("kind") in keys}
    with_reason = [c for c in doc.get("cells", [])
                   if c.get("kind") in keys and (c.get("reason") or c.get("error"))]
    caption = str((doc.get("meta") or {}).get("caption", ""))
    bad = []
    if reported < len(expected):
        bad.append(f"counts name {reported} model-less cells, {len(expected)} exist "
                   f"(e.g. {expected[next(iter(expected))][0]})")
    if len(named) < len(expected):
        bad.append(f"only {len(named)} of {len(expected)} appear in render.json cells[] with a "
                   f"placeholder-kind entry")
    if len(with_reason) < len(expected):
        bad.append(f"only {len(with_reason)} of {len(expected)} carry a reason")
    for k in keys:
        if f"{k}={counts.get(k, 0)}" not in caption:
            bad.append(f"caption omits {k}=<n> (counts say {counts.get(k)})")
    wrong = [s for s, r in expected.values() if "block entity" in r.lower()]
    if wrong:
        bad.append(f"reason text calls a non-block-entity block a 'block entity': {wrong[0]}")
    check("A8 every model-less cell named in render.json", not bad,
          "; ".join(bad[:3]) or f"{len(expected)} model-less cells, all named with reasons")


# ---------------------------------------------------------------- A9
def a9_blocks_read_as_blocks():
    """(fails-now) A block must read as a 3-D volume, not a flat icon: the default
    `build` invocation must render at >= 16 px/block with antialiasing, and at that
    default an isolated full block must show its three visible faces as three
    measurable surfaces. The clause failing today is the default itself
    (`--px-per-block 12 --ss 1`) — at 12 px the top face is a sliver and the
    silhouette stair-steps, which is what makes a render read as icons on a grid.
    The default is read back out of the caption, so this does not depend on argparse
    internals."""
    jpath = os.path.join(OUT, "acc_defaults.json")
    code, log = cli("build", "--module", MODULE, "--json", jpath,
                    "--out", os.path.join(OUT, "acc_defaults.png"))
    if code != 0 or not os.path.exists(jpath):
        check("A9 blocks read as volumes at the default scale", False, f"exit={code} {log[:200]}")
        return
    caption = str(load_json(jpath)["meta"].get("caption", ""))
    m_ppb = re.search(r"px_per_block=([\d.]+)", caption)
    m_ss = re.search(r"\bss=(\d+)", caption)
    if not (m_ppb and m_ss):
        check("A9 blocks read as volumes at the default scale", False,
              f"caption does not report px_per_block/ss: {caption[:120]}")
        return
    ppb, ss = float(m_ppb.group(1)), int(m_ss.group(1))
    bad = []
    if ppb < 16:
        bad.append(f"default px_per_block={ppb:g} (< 16): a block is {ppb / 2:g} px of side "
                   f"face and a sliver of top")
    if ss < 2:
        bad.append(f"default ss={ss} (< 2): no antialiasing, so every edge stair-steps")

    img, _meta = raster.render(scene_mod.Scene({(0, 0, 0): "minecraft:smooth_stone"}),
                               raster.Camera(yaw="NE", px_per_block=ppb), paint="material")
    mask, _ = pixels({(0, 0, 0): "minecraft:smooth_stone"}, yaw="NE", ppb=int(round(ppb)))
    total = int(mask.sum())
    lum = np.asarray(img.convert("L")).astype(int)
    uniq = int(len(np.unique(lum[mask])))
    rows = np.where(mask.any(1))[0]
    cols = np.where(mask.any(0))[0]
    top_w = max_w = 0
    if total < 50 or not len(rows):
        bad.append(f"an isolated block paints only {total} px at ppb={ppb:g}")
    else:
        sub = mask[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
        top_w = int(sub[0].sum())
        max_w = int(sub.sum(1).max())
        # In isometric (d=(±1,1,±1)/√3) a cube's silhouette is a hexagon: the top row
        # is the single back corner of the top face, and the bounding box's top
        # corners are empty. A face filled as its axis-aligned bounding *rectangle*
        # instead of its projected quad gives a filled rectangle instead — that is
        # what makes a block read as a 2-D icon rather than a volume.
        if top_w > 0.55 * max_w:
            bad.append(f"the silhouette's top row spans {top_w}/{max_w} px — an isometric "
                       f"cube's top row is one corner wide, so faces are being filled as "
                       f"axis-aligned rectangles, not projected quads")
        elif not (not sub[0, 0] and not sub[0, -1]):
            bad.append("the silhouette fills its bounding-box top corners — faces are drawn "
                       "as bboxes, not projected quads")
    if uniq < 6:
        bad.append(f"a block's pixels take only {uniq} distinct luminances — three shaded "
                   f"faces of a multi-tone texture give more; this is close to a flat fill")
    check("A9 blocks read as volumes at the default scale", not bad,
          "; ".join(bad) or f"default {ppb:g} px/block, ss={ss}, {total} px, "
                            f"{uniq} luminances, top row {top_w}/{max_w}")


def painted_px(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    return int((np.abs(a - BG).sum(-1) > 0).sum())


def differing_frac(p1, p2):
    a = np.asarray(Image.open(p1).convert("RGB")).astype(int)
    b = np.asarray(Image.open(p2).convert("RGB")).astype(int)
    if a.shape != b.shape:
        return 1.0
    return float((np.abs(a - b).sum(-1) > 0).mean())


# ---------------------------------------------------------------- A10
def a10_diff_against_world():
    """(fails-now) `--paint diff` must classify every design cell and every world cell
    into exactly one of four categories, and say so in the legend, the counts and the
    pixels: match (the world holds it identically), differs (the world holds a different
    state), missing (in the design, not in the world), extra (in the world, not in the
    design). Without a world every design cell is missing and nothing can match."""
    bad = []
    j0 = os.path.join(OUT, "acc_diff_nosite.json")
    code, log = cli("build", "--schem", GALLERY, "--paint", "diff", "--json", j0,
                    "--out", os.path.join(OUT, "acc_diff_nosite.png"))
    if code != 0 or not os.path.exists(j0):
        check("A10 diff paint partitions design vs world", False,
              f"no-site run: exit={code} {log[:200]}")
        return
    c0 = load_json(j0)["counts"]
    if (c0.get("match"), c0.get("differs"), c0.get("extra")) != (0, 0, 0):
        bad.append(f"no world offered yet match/differs/extra = "
                   f"{c0.get('match')}/{c0.get('differs')}/{c0.get('extra')} (want 0/0/0)")
    if c0.get("missing") != 500:
        bad.append(f"no world offered: missing={c0.get('missing')} want 500")

    j1 = os.path.join(OUT, "acc_diff_room.json")
    png = os.path.join(OUT, "acc_diff_room.png")
    code, log = cli("build", "--schem", GALLERY, "--site-snapshot", SNAPSHOT,
                    "--paint", "diff", "--json", j1, "--out", png)
    if code != 0 or not os.path.exists(j1):
        bad.append(f"room run: exit={code} {log[:180]}")
    else:
        d = load_json(j1)
        c = d["counts"]
        for k, want in (("match", 403), ("differs", 39), ("missing", 58), ("extra", 854)):
            if c.get(k) != want:
                bad.append(f"counts[{k}]={c.get(k)} want {want}")
        if sum(c.get(k, 0) for k in ("match", "differs", "missing")) != 500:
            bad.append("match+differs+missing != the 500 design cells")
        legend = d["meta"].get("legend") or {}
        absent = [k for k in ("match", "differs", "missing", "extra") if k not in legend]
        if absent:
            bad.append(f"legend lacks {absent} (has {sorted(legend)})")
        else:
            arr = np.asarray(Image.open(png).convert("RGB")).astype(int)
            for k in ("match", "differs", "missing", "extra"):
                h = str(legend[k]).lstrip("#")
                rgb = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])
                n = int((np.abs(arr - rgb).sum(-1) == 0).sum())
                if n < 50:
                    bad.append(f"legend colour {k}={legend[k]} covers only {n} px — a "
                               f"world-only cell must be drawn opaque in this view, "
                               f"not as a muted ghost")
    check("A10 diff paint partitions design vs world", not bad,
          "; ".join(bad) or "403 match / 39 differs / 58 missing / 854 extra, legend in pixels")


# ---------------------------------------------------------------- A11
def map_px(png, jsonpath):
    """Painted pixels *inside the map*, ignoring the caption panel — round 1 requires a
    render to carry its own caption, so the whole PNG is not the picture, and a metric
    that counts the caption measures the caption."""
    m = load_json(jsonpath)["meta"]
    w, h = int(m["map_w"]), int(m["map_h"])
    a = np.asarray(Image.open(png).convert("RGB")).astype(int)[:h, :w]
    return int((np.abs(a - BG).sum(-1) > 0).sum()), a


def a11_interior_camera():
    """(fails-now) A free camera for looking *inside* the build: `--eye x,y,z
    --look x,y,z [--fov deg]`, perspective, in world coordinates, with the caption saying
    so; the five orthographic views stay the default. Both measurements crop to the map.

    Perspective is proved by the eye moving: an orthographic camera paints the same
    pixels wherever the eye stands, so the painted area must fall as it retreats. The
    design is anchored with `--script` so the eye sits in the world the build is really
    in — measured on the gallery: 10 -> 20 blocks gives ~1.4x, 10 -> 40 gives ~8.9x, and
    --fov 70 vs 120 changes ~90% of the map."""
    bad = []
    cx, cy, cz = -119 + 11, 119 + 10, 313 + 7          # design centre, world coords
    shots = {}
    for tag, dist, fov in (("near", 10, 70), ("mid", 20, 70), ("far", 40, 70),
                           ("wide", 10, 120)):
        jp = os.path.join(OUT, f"acc_eye_{tag}.json")
        pp = os.path.join(OUT, f"acc_eye_{tag}.png")
        code, log = cli("build", "--script", MODULE, "--paint", "material",
                        "--eye", f"{cx},{cy},{cz + dist}", "--look", f"{cx},{cy},{cz}",
                        "--fov", str(fov), "--json", jp, "--out", pp)
        if code != 0 or not os.path.exists(jp):
            check("A11 free perspective camera (--eye/--look/--fov)", False,
                  f"{tag}: exit={code} {log[:200]}")
            return
        shots[tag] = map_px(pp, jp)
    n = {t: shots[t][0] for t in shots}
    if min(n["near"], n["mid"], n["far"]) < 500:
        bad.append(f"painted map area at 10/20/40 blocks = "
                   f"{n['near']}/{n['mid']}/{n['far']} px")
    else:
        if not n["near"] > n["mid"] > n["far"]:
            bad.append(f"painted area must fall as the eye retreats, got "
                       f"{n['near']}/{n['mid']}/{n['far']}")
        r1, r4 = n["near"] / n["mid"], n["near"] / n["far"]
        if r1 < 1.25:
            bad.append(f"doubling the eye distance changed the painted area only {r1:.2f}x "
                       f"(want >=1.25; an orthographic camera gives 1.00x)")
        if r4 < 3.0:
            bad.append(f"four times the eye distance changed the painted area only {r4:.2f}x "
                       f"(want >=3.0; ortho gives 1.00x)")
    dfov = float((np.abs(shots["near"][1] - shots["wide"][1]).sum(-1) > 0).mean())
    if dfov < 0.05:
        bad.append(f"fov 70 vs 120 changed only {dfov:.1%} of the map — fov is not "
                   f"reaching the projection")
    cap = load_json(os.path.join(OUT, "acc_eye_near.json"))["meta"].get("caption", "")
    for token in ("eye=", "look=", "fov=", "perspective"):
        if token not in cap:
            bad.append(f"caption lacks {token}")
    check("A11 free perspective camera (--eye/--look/--fov)", not bad,
          "; ".join(bad) or f"{n['near']}/{n['mid']}/{n['far']} px of map at 10/20/40 "
                            f"blocks ({n['near'] / n['mid']:.2f}x and "
                            f"{n['near'] / n['far']:.2f}x), fov changed {dfov:.0%} of the "
                            f"map, caption names the camera")


# ---------------------------------------------------------------- A12
def a12_compare_panels():
    """(fails-now) The design and the world side by side, one camera, one scale:
    `--compare world|design|diff|all` writes a composite whose panels are declared in
    meta.panels. `world` = the world as it stands, `design` = the design complete,
    `diff` = the four-category view, `all` = the three together."""
    bad = []
    for spec, want in (("world", 2), ("all", 3)):
        jp = os.path.join(OUT, f"acc_cmp_{spec}.json")
        pp = os.path.join(OUT, f"acc_cmp_{spec}.png")
        code, log = cli("build", "--schem", GALLERY, "--site-snapshot", SNAPSHOT,
                        "--compare", spec, "--json", jp, "--out", pp)
        if code != 0 or not os.path.exists(jp):
            check("A12 design+world panels share one camera and scale", False,
                  f"--compare {spec}: exit={code} {log[:200]}")
            return
        panels = load_json(jp)["meta"].get("panels")
        if not isinstance(panels, list) or len(panels) != want:
            bad.append(f"--compare {spec} declared {panels!r}, want {want} panels")
            continue
        wh = {(int(p["w"]), int(p["h"])) for p in panels}
        if len(wh) != 1:
            bad.append(f"--compare {spec}: panels differ in size {sorted(wh)} — one camera "
                       f"and one scale is the point of the view")
        xs = sorted(int(p["x"]) for p in panels)
        ws = int(panels[0]["w"])
        if any(b - a != ws for a, b in zip(xs, xs[1:])):
            bad.append(f"--compare {spec}: panels are not adjacent at x={xs} (w={ws})")
        img_w, _ = Image.open(pp).size
        if sum(int(p["w"]) for p in panels) > img_w:
            bad.append(f"--compare {spec}: panel widths {sum(int(p['w']) for p in panels)} "
                       f"exceed the image width {img_w}")
        for k, label in enumerate(("world", "design")):
            if k < len(panels) and label not in str(panels[k].get("label", "")).lower():
                bad.append(f"--compare {spec}: panel {k} is labelled "
                           f"{panels[k].get('label')!r}, not {label!r}")
    check("A12 design+world panels share one camera and scale", not bad,
          "; ".join(bad) or "2- and 3-panel composites, equal panels, adjacent, labelled")

def _painted(cells, **kw):
    """Painted pixel count of a scene through the raster API — no caption, so the count
    is geometry only."""
    cam = kw.pop("cam", raster.Camera(yaw="NE", px_per_block=16))
    img, _m = raster.render(scene_mod.Scene(cells), cam, paint="material", **kw)
    a = np.asarray(img.convert("RGB")).astype(int)
    return int((np.abs(a - BG).sum(-1) > 0).sum()), img


# ---------------------------------------------------------------- A13
def a13_clips_must_not_cull():
    """(fails-now) A face may only be culled by a cell this view actually draws.

    `--slice y=N` and `--only y=N` filter the drawing list, but the culling set
    (`occupied`) is built from the whole scene, so a block whose neighbour the cut
    removed loses the face the cut just exposed and you see the background through it.
    Measured on a 2-high column with `slice_y=0`: 301 px where the same column with its
    top block physically gone paints 449 — a 148 px hole where the top face should be.
    The free camera's behind-the-eye skip is the same class."""
    bad = []
    lone = {(0, 0, 0): "minecraft:stone"}
    col = {(0, 0, 0): "minecraft:stone", (0, 1, 0): "minecraft:stone"}
    want, _ = _painted(lone)
    for label, kw in (("--slice y=0", {"slice_y": 0}), ("--only y=0", {"only_y": 0})):
        got, _img = _painted(col, **kw)
        if abs(got - want) > 0.02 * want:
            bad.append(f"{label}: a 2-high column clipped to one block paints {got} px, "
                       f"where the same column with that block physically removed paints "
                       f"{want} — the exposed face is culled against a cell the view does "
                       f"not draw")
    free = raster.PerspectiveCamera(eye=(0.5, 0.5, -1.0), look=(0.5, 0.5, -12.0), fov=70.0)
    ahead = {(0, 0, -2): "minecraft:stone"}
    both = {(0, 0, -2): "minecraft:stone", (0, 0, 0): "minecraft:stone"}
    w2, _ = _painted(ahead, cam=free)
    g2, _ = _painted(both, cam=free)
    if w2 > 0 and abs(g2 - w2) > 0.02 * w2:
        bad.append(f"free camera: the block in front paints {g2} px where it paints {w2} "
                   f"alone — its neighbour sits behind the eye and is not drawn, so it may "
                   f"not cull")
    check("A13 a cell the view does not draw must not cull", not bad,
          "; ".join(bad) or f"clipped column paints {want} px, the same as its own "
                            f"surviving block")


# ---------------------------------------------------------------- A14
def a14_only_occluding_neighbours_cull():
    """(fails-now) The game hides a face only when the neighbour is opaque *and* its
    occlusion shape is full at that face. Culling on mere occupancy lets a see-through or
    inset neighbour eat the face beside it: measured, glass, a potted plant and a banner
    each make the pair paint *fewer* pixels than the single block alone (406, 348 and 440
    against 449) because they cull the stone's own face — those culls are the holes. A
    full cube must still be drawn and must still hide the faces it really covers."""
    bad = []
    stone = {(0, 0, 0): "minecraft:stone"}
    base, _ = _painted(stone)
    for label, nb in (("glass", "minecraft:glass"),
                      ("potted cactus", "minecraft:potted_cactus"),
                      ("banner", "minecraft:white_banner[rotation=8]"),
                      ("bottom slab", "minecraft:stone_slab[type=bottom]"),
                      ("top slab", "minecraft:stone_slab[type=top]")):
        got, _img = _painted({**stone, (1, 0, 0): nb})
        if got < base:
            bad.append(f"a {label} east of a stone paints {got} px, fewer than the {base} px "
                       f"of the stone alone — it culled the stone's own face")
    got, _img = _painted({**stone, (1, 0, 0): "minecraft:stone"})
    if got <= base:
        bad.append(f"an opaque cube east of a stone paints {got} px, not more than {base} — "
                   f"a full neighbour must still be drawn")
    check("A14 only an occluding neighbour may cull a face", not bad,
          "; ".join(bad) or f"a lone stone paints {base} px and no neighbour reduces it")


# ---------------------------------------------------------------- A15
def a15_multipart_conditions():
    """(fails-now) A blockstate's `multipart` parts may be conditioned on `AND` (and `OR`)
    lists, and `_when_matches` only evaluates a plain property match or `OR` — an `"AND"`
    key is read as a property name, so it never matches. Every chiseled_bookshelf slot
    part is `{"AND": [{"facing": ...}, {"slot_N_occupied": ...}]}` and none of them apply:
    the shelf resolves to its five-face base model and the front the game draws with
    `chiseled_bookshelf_occupied` / `_empty` is missing — which is what makes the render
    see straight through a shelf. A JSON `true` in a condition is the property being true,
    not a wildcard."""
    bad = []
    st = assets_mod.Stack.from_instance(INST)

    def resolve(state):
        r = st.resolve(state)
        tex = set()
        for c in r.cuboids:
            for fc in c.faces.values():
                if fc.texture:
                    tex.add(fc.texture)
        return r, tex

    def shelf(n_occupied, facing="west"):
        slots = "".join(f",slot_{i}_occupied={'true' if i < n_occupied else 'false'}"
                        for i in range(6))
        return f"minecraft:chiseled_bookshelf[facing={facing}{slots}]"

    r_full, t_full = resolve(shelf(3))
    r_none, t_none = resolve(shelf(0))
    OCC = "minecraft:block/chiseled_bookshelf_occupied"
    EMP = "minecraft:block/chiseled_bookshelf_empty"
    if len(r_full.cuboids) < 7:
        bad.append(f"a shelf with three slots occupied resolves to {len(r_full.cuboids)} "
                   f"cuboid(s) — one five-face base plus six slot parts is 7; the "
                   f"'AND' slot conditions are not being evaluated")
    if OCC not in t_full:
        bad.append(f"no occupied-slot texture in a shelf with slots occupied "
                   f"(textures: {sorted(t_full)})")
    if EMP not in t_full:
        bad.append(f"no empty-slot texture in the same shelf (textures: {sorted(t_full)})")
    if OCC in t_none:
        bad.append("a shelf with every slot empty still draws the occupied texture — the "
                   "conditions are being ignored, not evaluated")
    if [c.from_ for c in r_full.cuboids] == [c.from_ for c in r_none.cuboids] and t_full == t_none:
        bad.append("occupied and all-empty shelves resolve identically — the slot state "
                   "reaches nothing")
    # The slot plates sit on the shelf's *front*, so the camera has to be able to see
    # that front: NE sees a block's east and north faces, hence a shelf facing east.
    # From behind, the closed back of the body hides the plates and the two states are
    # correctly identical.
    try:
        a = np.asarray(raster.render(scene_mod.Scene({(0, 0, 0): shelf(3, "east")}),
                                     raster.Camera(yaw="NE", px_per_block=16),
                                     paint="material")[0].convert("RGB")).astype(int)
        b = np.asarray(raster.render(scene_mod.Scene({(0, 0, 0): shelf(0, "east")}),
                                     raster.Camera(yaw="NE", px_per_block=16),
                                     paint="material")[0].convert("RGB")).astype(int)
        d = int((np.abs(a - b).sum(-1) > 0).sum()) if a.shape == b.shape else 0
        if d < 20:
            bad.append(f"an occupied shelf and an empty shelf differ by only {d} px from a "
                       f"camera that can see the front (measured 46 when the slot "
                       f"conditions reach the model)")
    except Exception as exc:
        bad.append(f"rendering the two shelf states raised {type(exc).__name__}: {exc}")
    check("A15 multipart AND conditions reach the model", not bad,
          "; ".join(bad) or f"{len(r_full.cuboids)} cuboids, occupied+empty slot textures "
                            f"present, occupied != empty")

def a16_x_rotation_sense():
    """(fails now) An `x` rotation runs the wrong way round, exactly as `y` did before
    round 4c. The game's rule for a rod is that `facing` is the direction it *points*,
    so the model's mount plate ends up at the opposite end of the cell: `end_rod`'s
    plate is the 4x4 element, at y 0..1 when the rod points up. Measured now, every
    horizontal facing puts the plate at the wrong end — all four rods point backwards.
    The blockstates all ask for `x: 90`, so they all ride on `_rot_x`'s sign.
    """
    bad = []
    st = assets_mod.Stack.from_instance(INST)

    def mount_plate(state):
        """The model's one 4x4 element: `end_rod`'s mount plate (a 4x4x1 slab on the
        floor when the rod points up) or `lightning_rod`'s 4x4x4 tip. The 2x2 rod
        itself has its two *smaller* dims at 2, so picking the element whose two
        largest dimensions are both about 4 works whatever way the model is turned."""
        r = st.resolve(state)
        if not hasattr(r, "cuboids"):
            return None
        for c in r.cuboids:
            d = sorted((c.to[0] - c.from_[0], c.to[1] - c.from_[1], c.to[2] - c.from_[2]))
            if d[1] > 3.5 and d[2] > 3.5:
                return c
        return None

    # state, the axis the plate travels along, and where the plate has to land
    # end_rod's 4x4 element is its mount plate, at the end the rod points *away* from;
    # lightning_rod's 4x4 element is the tip, at the end it points *towards*.
    for state, axis, lo, hi in (
            ("minecraft:end_rod[facing=north]",                     "z", 14.9, 16.1),
            ("minecraft:end_rod[facing=south]",                     "z", -0.1,  0.1),
            ("minecraft:end_rod[facing=east]",                      "x", -0.1,  0.1),
            ("minecraft:end_rod[facing=west]",                      "x", 14.9, 16.1),
            ("minecraft:lightning_rod[facing=north,powered=false]",  "z", -0.1,  0.1),
            ("minecraft:lightning_rod[facing=east,powered=false]",   "x", 11.9, 12.1),
    ):
        c = mount_plate(state)
        facing = state.split("facing=")[1].split(",")[0].split("]")[0]
        if c is None:
            bad.append(f"{state} resolves without a mount plate")
            continue
        i = 2 if axis == "z" else 0
        got = c.from_[i]
        if not (lo <= got <= hi):
            bad.append(f"{state}: the model's 4x4 element sits at {axis}={got:.1f}, expected "
                       f"{lo:.0f}..{hi:.0f} — the rod is drawn pointing the opposite way")
    check("A16 the x rotation runs the same way as the game's", not bad,
          "; ".join(bad) or "six rod states place their 4x4 element on the end the game does")


def a17_summary_surfaces_agree():
    """(fails now) One word, two quantities, in one file. `counts` omits
    `placeholder`, `faceless` and `unresolved` when no cell has that kind, and the CLI
    and caption print `counts.get(k, 0)` — so a printed `placeholder=0` is an *absent
    key*, not a measured zero, and cannot be told from a real one. Meanwhile `meta`
    carries `faceless: 45` and `placeholders: 45`, which are the *drawing* counters for
    cells with no geometry, so `meta.faceless` and `counts.faceless` mean different
    things under one name. This is how round 2's false `placeholder=0` survived: a
    missing key reads as a measured zero.
    """
    jpath = os.path.join(OUT, "acc_surfaces.json")
    code, log = cli("build", "--module", MODULE, "--json", jpath,
                    "--out", os.path.join(OUT, "acc_surfaces.png"))
    if code != 0 or not os.path.exists(jpath):
        check("A17 the summary surfaces agree with the sidecar", False, f"exit={code} {log[:200]}")
        return
    doc = load_json(jpath)
    counts = doc.get("counts") or {}
    meta = doc.get("meta") or {}
    printed = ("placeholder", "unrenderable", "faceless", "unresolved",
               "state_mismatch", "already_in_world", "collide", "unsupported")
    bad = []

    # 1. a printed zero has to be a stored zero
    absent = [k for k in printed if k not in counts]
    if absent:
        bad.append(f"counts omits {absent}: the CLI and caption print counts.get(k, 0), "
                   f"so those zeros are missing keys, not measured zeros")
    # 2. no meta key may shadow a count or a kind under another meaning
    norm = lambda s: s[:-1] if s.endswith("s") else s
    shadow = sorted({m for m in meta if norm(m) in {norm(c) for c in counts} | set(printed)})
    if shadow:
        bad.append("meta carries " + ", ".join(f"{m}={meta[m]!r}" for m in shadow) +
                   " under names the counts already use for other quantities "
                   f"(counts.faceless={counts.get('faceless')!r}, counts.placeholder="
                   f"{counts.get('placeholder')!r}) — the drawing counters need names of "
                   "their own")
    # 3. what a surface prints must be the sidecar's number
    def pairs(text):
        return {k: int(v) for k, v in re.findall(r"([a-z_]{3,})=(-?\d+)", text or "")}
    line = next((l for l in log.splitlines() if l.startswith("approximations:")), "")
    for surface, got in (("the CLI's approximations line", pairs(line)),
                         ("the caption", pairs(str(meta.get("caption", ""))))):
        wrong = {k: (v, counts.get(k)) for k, v in got.items()
                 if k in printed and v != counts.get(k)}
        if wrong:
            bad.append(f"{surface} disagrees with counts: " +
                       "; ".join(f"{k} says {a}, counts has {b}" for k, (a, b) in sorted(wrong.items())))

    check("A17 the summary surfaces agree with the sidecar", not bad,
          "; ".join(bad) or f"{len(counts)} keys, every printed one stored, "
                             f"no meta counter shadows a count")


CHECKS = [a1_pixel_truth, a2_level_sets, a3_cullface, a4_module_site,
          a5_reasons_and_caption, a6_terrain_elevation, a7_frozen_room_state,
          a8_no_undrawn_cell_unreported, a9_blocks_read_as_blocks,
          a10_diff_against_world, a11_interior_camera, a12_compare_panels,
          a13_clips_must_not_cull, a14_only_occluding_neighbours_cull,
          a15_multipart_conditions, a16_x_rotation_sense, a17_summary_surfaces_agree]


def tamper_check():
    sidecar = os.path.join(HERE, "tests/acceptance.sha256")
    if not os.path.exists(sidecar):
        check("A0 gate integrity (tests/acceptance.sha256 present)", False, "missing sidecar")
        return
    want = open(sidecar).read().split()[0]
    got = hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest()
    check("A0 gate integrity — acceptance.py unmodified", want == got,
          f"acceptance.py hash {got[:12]} != recorded {want[:12]}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("vision supervisor gate (Hermes-owned; the worker must not edit this file)\n")
    tamper_check()
    for fn in CHECKS:
        try:
            fn()
        except Exception as exc:                      # a crash is a FAIL, not a stop
            check(f"{fn.__name__} (crashed)", False, f"{type(exc).__name__}: {exc}")
    fails = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    if fails:
        print("failing: " + ", ".join(n for n, _, _ in fails))
    raise SystemExit(1 if fails else 0)
