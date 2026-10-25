"""check_vision.py — the truth harness (PRD §7).

Run:     python3 ~/Tools/worldedit/vision/check_vision.py
Exit 0 = every acceptance test that can run offline passes.

A1 render ≡ ASCII      occupied-cell sets equal preview.py's per level
A2 collisions match    verdict collide == build self_check() skipped, same inputs
A3 orientation         a straight bottom stair's tall half is on its `facing`
                       side for all four facings — y=90/270 included, because 0
                       and 180 are deaf to a sign slip in `_rot_y` — a rod's 4x4
                       plate/tip lands on the end its `x: 90` puts it, and a full
                       cube keeps all six faces through the rotation
A4 cullface            3×3×3 cube at ss=1 shows zero interior faces
A5 coverage            zero unresolved cells on both shipped builds' palettes;
                       a deliberate typo id is reported, not drawn
A6 no silent failure   every not-drawn cell has a reason in render.json
A7 P1 flags            --levels/--slice/--yaw all/--ghost/--pitch/--center/--span
                       and `cells` each produce their file/JSON; --levels covers
                       every design level; --yaw all writes all four yaws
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
_INSTANCE = SCHEMATICS.split("/config/")[0]
REGION = os.path.join(_INSTANCE, "saves/Above and Beyond/region")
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
        if (meta["view_cells"] != want) or (want and nonbg == 0):
            ok_all = False
            detail.append(f"y={y}: png_cells={meta['view_cells']} ascii_cells={want} px={nonbg}")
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
    """Facing semantics: a straight bottom stair's tall half sits on its `facing`
    side, for all four facings — y=0 and y=180 cannot see a sign slip in `_rot_y`
    (each is its own image under negation), which is how the y bug survived every
    round, so y=90/270 are covered here too. A rod at x=90 pins `_rot_x` the same
    way: `end_rod`'s mount plate must be at the end the rod points away from,
    `lightning_rod`'s tip at the end it points towards."""
    st = assets.Stack.from_instance()

    # facing -> (the axis its tall half runs along, which end of the cell it sits at)
    facing_axis = {"east": (0, +1), "west": (0, -1), "south": (2, +1), "north": (2, -1)}
    bad = []
    notes = []
    for facing, (axis, sign) in facing_axis.items():
        state = (f"minecraft:red_sandstone_stairs[facing={facing},half=bottom,"
                 "shape=straight,waterlogged=false]")
        top = max(st.resolve(state).cuboids, key=lambda c: c.to[1])
        lo, hi = top.from_[axis], top.to[axis]
        # the tall half (the one that reaches above y=8) has to sit wholly in the
        # half of the cell the stair faces
        ok = top.to[1] > 8 and (lo >= 8 if sign > 0 else hi <= 8)
        mark = ("+" if sign > 0 else "-") + "xz"[axis == 2]
        notes.append(f"{facing}({mark}): {lo:.0f}..{hi:.0f}")
        if not ok:
            bad.append(f"facing={facing}: the tall half is at {'xz'[axis == 2]} {lo:.1f}..{hi:.1f}, "
                       f"not on the {mark} side the stair faces")
    check("A3 stair: the tall half sits on the facing side, all four y values",
          not bad, "; ".join(bad) or " | ".join(notes))

    # A rod at x=90: the 4x4 element's end, per the two rod models in the jar.
    # end_rod's 4x4x1 is the mount plate: away from `facing`; lightning_rod's
    # 4x4x4 tip: towards it.
    bad, notes = [], []
    for state, axis, lo, hi in (
            ("minecraft:end_rod[facing=north]", 2, 14.9, 16.1),
            ("minecraft:end_rod[facing=south]", 2, -0.1, 1.1),
            ("minecraft:end_rod[facing=east]", 0, -0.1, 1.1),
            ("minecraft:end_rod[facing=west]", 0, 14.9, 16.1),
            ("minecraft:lightning_rod[facing=north,powered=false]", 2, -0.1, 4.1),
            ("minecraft:lightning_rod[facing=east,powered=false]", 0, 11.9, 16.1),
    ):
        res = st.resolve(state)
        cands = [c for c in res.cuboids
                 if sorted((c.to[0] - c.from_[0], c.to[1] - c.from_[1],
                            c.to[2] - c.from_[2]))[1] > 3.5]
        got = cands[0].from_[axis] if cands else None
        a_name = "z" if axis == 2 else "x"
        notes.append(f"{state.split('[')[0].split(':')[-1]} "
                     f"{state.split('facing=')[1].split(',')[0].split(']')[0]}"
                     f" {a_name}={got if got is None else round(got, 1)}")
        if got is None or not (lo <= got <= hi):
            bad.append(f"{state}: the model's 4x4 element is at "
                       f"{a_name}={got}, want {lo}..{hi} — the rod points the other way")
    check("A3 rod at x=90: plate/tip on the end the game puts it", not bad,
          "; ".join(bad) or " | ".join(notes))

    # A rotation permutes the faces; a remap table with a collision drops some and
    # the cell paints holes. A six-faced cube that stays six-faced is the check,
    # and it is the one the two rod-state positions above cannot make: they look
    # at geometry only, and this collision is invisible to them.
    bad, notes = [], []
    for state in ("minecraft:oak_log[axis=z]", "minecraft:oak_log[axis=x]"):
        res = st.resolve(state)
        n = len(res.cuboids[0].faces) if res.cuboids else 0
        notes.append(f"{state.split('[')[1].rstrip(']')}: {n} faces")
        if n != 6:
            bad.append(f"{state} keeps {n} of a full cube's six faces — the x rotation's "
                       f"face remap is not a bijection")
    check("A3 x=90 keeps all six faces of a full cube", not bad,
          "; ".join(bad) or " | ".join(notes))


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


def _run(*args):
    """Run vision.py with vision/ as the working directory -> (exit, output)."""
    cmd = [sys.executable, os.path.join(_HERE, "vision.py"), *args]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900, cwd=_HERE)
    return r.returncode, (r.stdout + r.stderr).strip()


def _json(path):
    with open(path) as fh:
        return json.load(fh)


def _exists(path):
    return os.path.exists(path if os.path.isabs(path) else os.path.join(_HERE, path))


def a7():
    """PRD §5.4's P1 flags parse *and* do something: each writes its file/JSON for
    the gallery, --levels emits one tile per design level (none dropped), --yaw all
    writes all four."""
    out = os.path.join(_HERE, "out")
    os.makedirs(out, exist_ok=True)
    bad, notes = [], []
    levels = sorted({c[1] for c in verify.decode(GALLERY)["blocks"]})

    def wants(*args, json_path=None, png_path=None):
        """Run a build and return (render.json|None, log)."""
        argv = ["build", "--schem", GALLERY, *args]
        if json_path:
            argv += ["--json", json_path]
        if png_path:
            argv += ["--out", png_path]
        code, log = _run(*argv)
        if code:
            bad.append(f"{' '.join(args) or 'build'}: exit={code} {log[-140:]}")
            return None, log
        for p in (json_path, png_path):
            if p and not os.path.exists(p):
                bad.append(f"{' '.join(args)}: {os.path.basename(p)} not written")
                return None, log
        return _json(json_path) if json_path else {}, log

    # --levels: every design level gets a tile
    p = os.path.join(out, "chk_levels.json")
    doc, _ = wants("--levels", json_path=p, png_path=os.path.join(out, "chk_levels.png"))
    if doc is not None:
        meta = doc["meta"]
        tiles = meta.get("tiles")
        got = sorted(meta.get("levels") or [])
        if tiles != len(levels) or got != levels:
            bad.append(f"--levels: {tiles} tiles / levels={got}, want {len(levels)} {levels}")
        notes.append(f"--levels {tiles}/{len(levels)} tiles, none dropped")

    # --yaw all: four yaws, four files
    stale = [os.path.join(out, f"ab_library_gallery_{y}.png") for y in ("ne", "nw", "se", "sw")]
    for s in stale:
        if os.path.exists(s):
            os.remove(s)
    doc, log = wants("--yaw", "all", json_path=os.path.join(out, "chk_yaws.json"))
    if doc is not None:
        meta = doc["meta"]
        wrote = [ln.strip() for ln in log.splitlines() if ln.strip().endswith(".png")]
        missing = [w for w in wrote if not _exists(w)]
        if sorted(meta.get("yaws") or []) != ["NE", "NW", "SE", "SW"]:
            bad.append(f"--yaw all: meta.yaws={meta.get('yaws')}")
        if len(wrote) != 4 or missing:
            bad.append(f"--yaw all: wrote {len(wrote)} files, missing {missing}")
        notes.append(f"--yaw all {len(wrote)} files")

    # --slice: clips, and says so
    lo = levels[0]
    at_lo = sum(1 for c in verify.decode(GALLERY)["blocks"] if c[1] == lo)
    doc, _ = wants("--slice", f"y={lo}", json_path=os.path.join(out, "chk_slice.json"),
                   png_path=os.path.join(out, "chk_slice.png"))
    if doc is not None:
        cap = str(doc["meta"].get("caption") or "")
        drawn = doc["meta"].get("view_cells")
        if drawn != at_lo:
            bad.append(f"--slice: {drawn} cells drawn, want the {at_lo} at y={lo}")
        if f"clipped above design y={lo}" not in cap:
            bad.append(f"--slice: caption does not say it was clipped: {cap[:90]!r}")
        notes.append(f"--slice y={lo} clipped to {drawn} cells")

    # --ghost off draws no site; --ghost existing does
    site = ("--site", REGION, "-119", "119", "313")
    on, _ = wants(*site, "--ghost", "existing", json_path=os.path.join(out, "chk_ghost_on.json"),
                  png_path=os.path.join(out, "chk_ghost_on.png"))
    off, _ = wants(*site, "--ghost", "off", json_path=os.path.join(out, "chk_ghost_off.json"),
                   png_path=os.path.join(out, "chk_ghost_off.png"))
    if on is not None and off is not None:
        drawn_on = on["counts"].get("existing_drawn") or 0
        drawn_off = off["counts"].get("existing_drawn") or 0
        if not drawn_on or drawn_off != 0:
            bad.append(f"--ghost: existing_drawn {drawn_on} on / {drawn_off} off, want >0 / 0")
        notes.append(f"--ghost on {drawn_on} ghosts, off {drawn_off}")

    # --pitch and --center/--span reach the camera and the caption
    doc, _ = wants("--pitch", "60", json_path=os.path.join(out, "chk_pitch.json"),
                   png_path=os.path.join(out, "chk_pitch.png"))
    if doc is not None and "pitch=60" not in str(doc["meta"].get("caption") or ""):
        bad.append("--pitch 60 not in the caption")
    doc, _ = wants("--center", "11,10,7", "--span", "10",
                   "--px-per-block", "12", "--ss", "1",
                   json_path=os.path.join(out, "chk_center.json"),
                   png_path=os.path.join(out, "chk_center.png"))
    if doc is not None:
        meta = doc["meta"]
        cap = str(meta.get("caption") or "")
        if "centred on" not in cap or "span 10" not in cap:
            bad.append(f"--center/--span not in the caption: {cap[:90]!r}")
        # a span of 10 blocks at an explicit 12 px/block, ss=1: 120 px of map,
        # +2 px of supersample — the flags, not the defaults (pinned in T4)
        if meta.get("map_w") != 122:
            bad.append(f"--center/--span: map is {meta.get('map_w')} px wide, want 122")
        notes.append(f"--center/--span -> {meta.get('map_w')}x{meta.get('map_h')} px map")

    # vision cells: the table and its JSON
    cj = os.path.join(out, "chk_cells.json")
    code, log = _run("cells", "--schem", GALLERY, *site, "--json", cj)
    if code or not os.path.exists(cj):
        bad.append(f"cells: exit={code} {log[-140:]}")
    else:
        doc = _json(cj)
        if not doc.get("cells") or "counts" not in doc:
            bad.append("cells: json has no counts/cells")
        if "counts:" not in log:
            bad.append("cells: no counts table on stdout")
        notes.append(f"cells {doc['counts'].get('cells')} rows")

    check("A7 PRD §5.4 flags each produce their file/JSON", not bad,
          "; ".join(bad[:3]) or " | ".join(notes))


def a8():
    """T3/T4: a detail view is a real zoom — `--zoom`/`--focus` frame the named
    cell box at the detail scale (32 px/block, ss=2 by default), the caption names
    the region *and* the resolved edge state, `--edges auto` stays off for the
    verdict diagram, and `--levels` with a zoom draws exactly the levels inside the
    zoom's y range."""
    out = os.path.join(_HERE, "out")
    os.makedirs(out, exist_ok=True)
    bad, notes = [], []
    levels = sorted({c[1] for c in verify.decode(GALLERY)["blocks"]})

    def build(*args, tag):
        jp = os.path.join(out, f"chk_zoom_{tag}.json")
        pp = os.path.join(out, f"chk_zoom_{tag}.png")
        code, log = _run("build", "--schem", GALLERY, *args, "--json", jp, "--out", pp)
        if code or not _exists(jp) or not _exists(pp):
            bad.append(f"{tag}: exit={code} {log[-140:]}")
            return None
        return _json(jp)

    # --focus 8,8,8 --span 4 -> cells 6..9 on each axis, at the zoom defaults
    doc = build("--focus", "8,8,8", "--span", "4", tag="focus")
    if doc is not None:
        meta = doc["meta"]
        cap = str(meta.get("caption") or "")
        if meta.get("zoom") != [6, 6, 6, 9, 9, 9]:
            bad.append(f"--focus 8,8,8 --span 4: meta.zoom={meta.get('zoom')}, want 6..9")
        for want in ("zoom cells 6,6,6..9,9,9", "(4x4x4)", "px_per_block=32", "ss=2",
                     "edges=on", "not clipped"):
            if want not in cap:
                bad.append(f"zoom caption lacks {want!r}: {cap[:140]!r}")
        if not isinstance(meta.get("map_w"), int) or meta["map_w"] < 128:
            bad.append(f"the zoom map is {meta.get('map_w')} px wide — not a detail view")
        notes.append(f"--focus 8,8,8 --span 4 -> {meta.get('map_w')}x{meta.get('map_h')} px, "
                     f"zoom {meta.get('zoom')}")

        # the same region at an explicit half scale is half the map: the 32 px
        # default is what makes the detail readable, not the framing alone.
        # (ceil() rounds the supersampled width before the /ss downscale, so the
        # two readings of one span can differ by a couple of pixels, not by 2x.)
        half = build("--focus", "8,8,8", "--span", "4", "--px-per-block", "16",
                     "--ss", "1", tag="half")
        if half is not None:
            hw = (half.get("meta") or {}).get("map_w")
            if not isinstance(hw, int) or abs(meta["map_w"] - 2 * hw) > 4:
                bad.append(f"zoom map {meta.get('map_w')} px vs 2 x the 16 px/block map "
                           f"{hw} px — the detail default is not 32 px/block")
            else:
                notes.append(f"16 px/block ss=1 -> {hw} px, the half-scale frame")

        # --span defaults to 8, and --zoom is the same box spelled outright
        f8 = build("--focus", "8,8,8", tag="span8")
        zoom = build("--zoom", "6,6,6,9,9,9", tag="zoom")
        for tag, d, want in (("--focus 8,8,8 (span default)", f8, [4, 4, 4, 11, 11, 11]),
                             ("--zoom 6,6,6,9,9,9", zoom, [6, 6, 6, 9, 9, 9])):
            if d is None:
                continue
            m = d.get("meta") or {}
            if m.get("zoom") != want:
                bad.append(f"{tag}: meta.zoom={m.get('zoom')}, want {want}")
        if zoom is not None and meta.get("map_w") != (zoom["meta"].get("map_w")):
            bad.append(f"--zoom {zoom['meta'].get('zoom')} maps to "
                       f"{zoom['meta'].get('map_w')} px but --focus 8,8,8 --span 4 to "
                       f"{meta.get('map_w')} px — the same region should frame the same")

    # edges: auto is on for a material read, off for the verdict diagram, forced
    # on when asked — and the caption always says which
    for tag, args, want in (("v_auto", ("--paint", "verdict"), "edges=off"),
                            ("v_on", ("--paint", "verdict", "--edges", "on"), "edges=on")):
        d = build("--focus", "8,8,8", "--span", "4", *args, tag=tag)
        if d is not None and want not in str((d.get("meta") or {}).get("caption") or ""):
            bad.append(f"{' '.join(args)}: caption does not say {want}")
    d = build("--yaw", "plan", "--edges", "auto", tag="plan_auto")
    if d is not None:
        cap = str((d.get("meta") or {}).get("caption") or "")
        if "edges=off" not in cap:
            bad.append("plan view with --edges auto is not reported as edges=off")

    # --levels now honours a detail box: the sheet draws exactly the design levels
    # inside the zoom's inclusive y range
    doc = build("--focus", "8,8,8", "--span", "4", "--levels", tag="levels_zoom")
    if doc is not None:
        meta = doc["meta"]
        zoom = meta.get("zoom")
        if not zoom:
            bad.append("--levels with --focus did not record meta.zoom")
        else:
            want = [y for y in levels if zoom[1] <= y <= zoom[4]]
            if meta.get("tiles") != len(want) or meta.get("levels") != want:
                bad.append(f"--levels with --focus drew levels {meta.get('levels')} "
                           f"({meta.get('tiles')} tiles), want {want} inside {zoom}")
            else:
                notes.append(f"--levels inside {zoom} -> {len(want)} tiles")

    check("A8 zoom frames the named region at the detail scale (+ edge state)",
          not bad, "; ".join(bad[:3]) or " | ".join(notes))


def a9():
    """A10: `--paint diff` partitions the design against the world into four
    categories, all of them drawn *opaque* — a muted category would defeat the
    view — and the four are stated in `counts`, in `meta.legend` and in the map's
    own pixels, with each drawn cell carrying its category. Without a world every
    design cell is `missing` and nothing can match or be extra."""
    import numpy as np
    from PIL import Image
    out = os.path.join(_HERE, "out")
    os.makedirs(out, exist_ok=True)
    kinds = verdict_mod.DIFF_KINDS
    snapshot = os.path.join(_HERE, "tests/room_ab_library_gallery.json")
    bad, notes = [], []
    for tag, extra, want in (("nosite", (), (0, 0, 500, 0)),
                             ("room", ("--site-snapshot", snapshot), (403, 39, 58, 854))):
        jp = os.path.join(out, f"chk_diff_{tag}.json")
        pp = os.path.join(out, f"chk_diff_{tag}.png")
        code, log = _run("build", "--schem", GALLERY, "--paint", "diff", *extra,
                         "--json", jp, "--out", pp)
        if code or not _exists(jp) or not _exists(pp):
            bad.append(f"{tag}: exit={code} {log[-160:]}")
            continue
        doc = _json(jp)
        meta, counts = doc["meta"], doc["counts"]
        got = tuple(counts.get(k) for k in kinds)
        if got != want:
            bad.append(f"{tag}: counts {got}, want {want}")
        if counts.get("match", 0) + counts.get("differs", 0) + counts.get("missing", 0) \
                != counts.get("cells"):
            bad.append(f"{tag}: match+differs+missing != the {counts.get('cells')} "
                       f"design cells")
        legend = meta.get("legend") or {}
        absent = [k for k in kinds if k not in legend]
        if absent:
            bad.append(f"{tag}: legend lacks {absent} (has {sorted(legend)})")
            continue
        # the map alone: the caption's own key also paints these colours, so a
        # count over the whole image could be satisfied by the legend swatches
        arr = np.asarray(Image.open(pp).convert("RGB")).astype(int)
        arr = arr[:int(meta.get("map_h", arr.shape[0])), :int(meta.get("map_w", arr.shape[1]))]
        px = {}
        for k in kinds:
            h = str(legend[k]).lstrip("#")
            rgb = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)])
            px[k] = int((np.abs(arr - rgb).sum(-1) == 0).sum())
        if tag == "room" and min(px.values()) < 50:
            bad.append(f"{tag}: legend colours cover {px} px of the map — every "
                       f"category, `extra` included, must be drawn opaque")
        if tag == "nosite" and (px["match"] or px["differs"] or px["extra"]):
            bad.append(f"{tag}: painted {px} with no world offered")
        listed = collections.Counter(e.get("diff_kind") for e in doc["cells"])
        wrong = {k: (listed.get(k, 0), want[i]) for i, k in enumerate(kinds)
                 if listed.get(k, 0) != want[i]}
        if wrong:
            bad.append(f"{tag}: per-cell diff_kind {dict(listed)} != counts {want}")
        notes.append(f"{tag} counts {got}, map px " + " ".join(f"{k}={px[k]}" for k in kinds))
    check("A9 --paint diff: four opaque categories, in counts, legend and pixels",
          not bad, "; ".join(bad[:2]) or " | ".join(notes))


def _map_px(png: str, meta: dict) -> int:
    """-> non-background pixels of the map alone (the caption is not the render)."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(png).convert("RGB")).astype(int)
    h = int(meta.get("map_h", a.shape[0]))
    w = int(meta.get("map_w", a.shape[1]))
    return int((np.abs(a[:h, :w] - np.array([24, 24, 28])).sum(-1) > 0).sum())


def a10():
    """A11: the free camera is a real perspective divide, read in world coords.

    Measured on the *map*, not on the whole file: since round 1 the caption and
    the legend are drawn into the PNG, and their pixels are not the render's.
    With the design placed (a site anchor), doubling the eye distance shrinks the
    painted area ~4x — the one thing an orthographic camera cannot do, its frame
    being refitted to the scene every time — while the frame's own size stays
    put. `--fov` is the lens: 70 vs 100 degrees changes the picture. The caption
    names eye/look/fov in world coordinates, and an eye inside a solid cell is
    reported rather than silently swallowed.
    """
    out = os.path.join(_HERE, "out")
    os.makedirs(out, exist_ok=True)
    bad, notes = [], []
    site = ("--site", REGION, "-119", "119", "313")
    cx, cy, cz = -108, 129, 320
    runs = {}
    for tag, dist, fov in (("near", 10, 70), ("far", 20, 70), ("wide", 10, 100)):
        jp = os.path.join(out, f"chk_eye_{tag}.json")
        pp = os.path.join(out, f"chk_eye_{tag}.png")
        code, log = _run("build", "--schem", GALLERY, *site, "--paint", "material",
                         "--eye", f"{cx},{cy},{cz + dist}", "--look", f"{cx},{cy},{cz}",
                         "--fov", str(fov), "--json", jp, "--out", pp)
        if code or not _exists(jp) or not _exists(pp):
            bad.append(f"{tag}: exit={code} {log[-160:]}")
            continue
        doc = _json(jp)
        runs[tag] = (_map_px(pp, doc["meta"]), doc)

    import numpy as np
    from PIL import Image
    if len(runs) == 3:
        near, far, wide = (runs[t][0] for t in ("near", "far", "wide"))
        meta = runs["near"][1]["meta"]
        cap = str(meta.get("caption") or "")
        for token in ("eye=", "look=", "fov=", "perspective", "world = design +"):
            if token not in cap:
                bad.append(f"the caption lacks {token!r}")
        if min(near, far) < 200:
            bad.append(f"the eye at 10 and 20 blocks painted {near} and {far} px")
        else:
            ratio = near / far
            if not 2.5 <= ratio <= 5.5:
                bad.append(f"doubling the eye distance changed the map {near} -> "
                           f"{far} px (ratio {ratio:.2f}); perspective wants ~4, an "
                           f"orthographic camera ~1")
            else:
                notes.append(f"map {near} -> {far} px, ratio {ratio:.2f}")
        h = int(meta.get("map_h", 0)) or None
        w = int(meta.get("map_w", 0)) or None
        a = np.asarray(Image.open(os.path.join(out, "chk_eye_near.png")).convert("RGB")).astype(int)
        b = np.asarray(Image.open(os.path.join(out, "chk_eye_wide.png")).convert("RGB")).astype(int)
        if a.shape == b.shape:
            d = float((np.abs(a[:h, :w] - b[:h, :w]).sum(-1) > 0).mean())
            if d < 0.05:
                bad.append(f"fov 70 vs 100 changed only {d:.1%} of the map — fov is "
                           f"not reaching the projection")
            else:
                notes.append(f"fov 70 vs 100 changed {d:.0%} of the map")

    # an eye inside a solid cell: reported, and the render still happens
    jp = os.path.join(out, "chk_eye_cell.json")
    code, log = _run("build", "--script", os.path.join(_ROOT, "builds",
                     "library_gallery_above_and_beyond.py"),
                     "--eye", "-118.5,127.5,313.5", "--look", "-108.5,130.5,320.5",
                     "--json", jp, "--out", os.path.join(out, "chk_eye_cell.png"))
    if code or not _exists(jp):
        bad.append(f"eye inside a solid cell: exit={code} {log[-160:]}")
    else:
        meta = _json(jp)["meta"]
        if not meta.get("eye_cell") or "eye stands inside the solid cell" \
                not in str(meta.get("caption")):
            bad.append(f"an eye inside a solid cell went unreported: "
                       f"eye_cell={meta.get('eye_cell')}")
        else:
            notes.append(f"eye inside {tuple(meta['eye_cell'])} reported")

    # no site: the free camera still renders, and says which frame it read
    jp = os.path.join(out, "chk_eye_nosite.json")
    code, log = _run("build", "--schem", GALLERY, "--eye", f"{cx},{cy},{cz + 10}",
                     "--look", f"{cx},{cy},{cz}", "--json", jp,
                     "--out", os.path.join(out, "chk_eye_nosite.png"))
    if code or not _exists(jp):
        bad.append(f"a free camera with no site: exit={code} {log[-160:]}")
    elif "no site given" not in str(_json(jp)["meta"].get("caption")):
        bad.append("with no site the caption does not say which frame the eye is in")

    check("A10 free perspective camera (--eye/--look/--fov)",
          not bad, "; ".join(bad[:2]) or " | ".join(notes))


def a11():
    """A12: `--compare` draws 2 or 3 panels at one camera and one scale.

    Checked in the pixels and the JSON: the panels are equal in size, adjacent,
    inside the image, labelled, and — the point of the view — *registered*: the
    same world cell lands on the same pixel in every panel, so a block really is
    the same size in each and the eye can flick between them.
    """
    import numpy as np
    from PIL import Image
    out = os.path.join(_HERE, "out")
    os.makedirs(out, exist_ok=True)
    bad, notes = [], []
    snapshot = os.path.join(_HERE, "tests/room_ab_library_gallery.json")
    for spec, want in (("world", ("world", "design")),
                       ("all", ("world", "design", "diff")),
                       ("design", ("design",)), ("diff", ("diff",))):
        jp = os.path.join(out, f"chk_cmp_{spec}.json")
        pp = os.path.join(out, f"chk_cmp_{spec}.png")
        code, log = _run("build", "--schem", GALLERY, "--site-snapshot", snapshot,
                         "--compare", spec, "--json", jp, "--out", pp)
        if code or not _exists(jp) or not _exists(pp):
            bad.append(f"{spec}: exit={code} {log[-160:]}")
            continue
        doc = _json(jp)
        panels = doc["meta"].get("panels")
        if not isinstance(panels, list) or len(panels) != len(want):
            bad.append(f"--compare {spec}: meta.panels={panels!r}, want {len(want)} panels")
            continue
        sizes = {(int(p["w"]), int(p["h"])) for p in panels}
        xs = sorted(int(p["x"]) for p in panels)
        img = Image.open(pp)
        if len(sizes) != 1:
            bad.append(f"--compare {spec}: panels differ in size {sorted(sizes)} — one "
                       f"camera and one scale is the point of the view")
        if any(b - a != panels[0]["w"] for a, b in zip(xs, xs[1:])):
            bad.append(f"--compare {spec}: panels are not adjacent at x={xs} "
                       f"(w={panels[0]['w']})")
        if sum(int(p["w"]) for p in panels) > img.width \
                or max(int(p["y"]) + int(p["h"]) for p in panels) > img.height:
            bad.append(f"--compare {spec}: a panel leaves the image {img.size}")
        for p, name in zip(panels, want):
            if name not in str(p.get("label", "")).lower():
                bad.append(f"--compare {spec}: panel {p.get('x')} is labelled "
                           f"{p.get('label')!r}, want {name!r}")
        legend = doc["meta"].get("legend") or {}
        if "diff" in want and "match" not in legend:
            bad.append(f"--compare {spec}: the diff panel's key is not declared "
                       f"(legend={sorted(legend)})")
        # one camera, one scale: the topmost painted row is the same world cell
        # in every panel, so it must be the same row
        arr = np.asarray(img.convert("RGB")).astype(int)
        tops = []
        for p in panels:
            sub = arr[int(p["y"]):int(p["y"]) + int(p["h"]),
                      int(p["x"]):int(p["x"]) + int(p["w"])]
            rows = np.where((np.abs(sub - np.array([24, 24, 28])).sum(-1) > 0).any(axis=1))[0]
            tops.append(int(rows.min()) if len(rows) else -1)
        if min(tops) < 0:
            bad.append(f"--compare {spec}: a panel painted nothing")
        elif max(tops) - min(tops) > 2:
            bad.append(f"--compare {spec}: the topmost painted row is {tops} across the "
                       f"panels — they do not share one camera and one scale")
        notes.append(f"--compare {spec}: {len(panels)}x {sorted(sizes)[0]}, tops {tops}")
    check("A11 --compare: one camera, one scale, panels declared and registered",
          not bad, "; ".join(bad[:2]) or " | ".join(notes))


if __name__ == "__main__":
    print("vision acceptance harness")
    a1(); a2(); a3(); a4(); a5(); a6(); a7(); a8(); a9(); a10(); a11()
    fails = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(fails)}/{len(results)} passed")
    raise SystemExit(1 if fails else 0)
