"""vision.py — the read-only pre-flight renderer CLI.

    vision terrain <region_dir> <x0> <x1> <z0> <z1>
                   [--y-min N] [--y-max N] [--json out/terrain.json] [--out t.png]

    vision build   (--schem F | --nbt F | --script M.py[:func] | --module M.py[:func])
                   [--site <region_dir> X Y Z | --site-snapshot FROZEN.json]
                   [--write-site-snapshot FROZEN.json]
                   [--site-type origin]
                   [--paint material|verdict|state|diff|review|walk|revision]
                   [--compare world|design|diff|all]
                   [--ghost existing|off] [--arrows] [--only y=N] [--slice y=N]
                   [--yaw NE|NW|SE|SW|plan|all] [--pitch D] [--scale N]
                   [--eye x,y,z --look x,y,z [--fov DEG] [--eye-space world|design]]
                   [--px-per-block N] [--center x,y,z] [--span N] [--ss 1|2|4]
                   [--edges auto|on|off] [--zoom x0,y0,z0,x1,y1,z1]
                   [--focus x,y,z --span N]
                   [--levels] [--grid N] [--walk [--walk-from x,y,z]]
                   [--against F.schem|F.nbt|M.py[:func]|git:REV:M.py[:func]]
                   [--json out/render.json] [--out out/x.png]

    vision cells   (--schem F | --nbt F | --script M.py[:func] | --module M.py[:func])
                   [--site <region_dir> X Y Z | --site-snapshot FROZEN.json]
                   [--write-site-snapshot FROZEN.json]
                   [--site-type origin] [--walk [--walk-from x,y,z]]
                   [--against ...] [--json out/cells.json]

Every parameter defaults from the artifact (PRD §5.2): a build script supplies its
own dims, its X0/Y0/Z0 anchor and its REGION_DIR, so `build --script path.py` needs
no --site. Nothing is ever prompted. All reads are read-only over the game tree;
the only writes are the PNG/JSON under the given --out/--json paths.

There are two cameras (PRD §5.1). The five fixed yaw views are orthographic and
stay the default; `--eye/--look/--fov` is a free perspective camera in world
coordinates for looking *inside* a build (`--eye-space design` takes them in the
design's own frame instead, the one `--zoom`/`--only`/`--focus` use). `--compare` puts 2 or 3 views of the
same camera side by side in one PNG.

`--paint review` is the fit-out view: the site's world is drawn opaque, dimmed
and desaturated, while the design keeps its own material textures and a 1-px
accent rim, so what the paste adds inside the finished building is readable at
one glance (its key is `meta.legend` = world/design). The rim is the design
marker, so review forces it on even when `--edges off` is passed, warning that
it overrode the request.

View cuts: `--only y=N` draws one design level (the level below ghosted),
`--slice y=N` clips everything above it, and `--levels` is one plan tile per
level, honouring `--zoom`/`--focus`. `--only` and `--slice` take design y; their
no-op/empty cases warn before the PNG (exit 0), their world y is in the sidecar,
and the two are mutually exclusive — neither may be combined with `--levels`;
those conflicts exit non-zero before anything is written.

Checks beyond placement. `--walk` runs walk.py over the world after the paste:
standing spots the entrance cannot reach, pockets you can enter but not leave,
and covered spots dark enough for monsters (render.json `walk`; `--paint walk`
paints each spot's floor; pockets touching the design are listed first). Wall
mounts (torches, wall lanterns, ladders, signs, buttons) are judged by the
block they hang from, not by what is below them. `--against` diffs this design
against an earlier revision — a .schem/.nbt, a script, or `git:REV:M.py` — and
names the findings the edit introduced or cleared (render.json `revision`;
`--paint revision` is its default paint). `--grid N` labels coordinates every
N blocks around each orthographic view, in world coordinates when there is a
site; `meta.grid.pixel_from_design` maps a design point to a pixel exactly.

The `--json` sidecar's `meta` carries the view facts (`yaw`, `yaws`, `warnings`,
`only`/`slice` as design+world y, `legend`), the measured frame (`painted_px`,
`painted_fraction`, `empty_frame`), and the render ledger: `renders` has one
entry per written image (`yaw`, `out`, `w`, `h`, `map_w`, `map_h`, `view_cells`,
`painted_px`, `empty_frame`) and `outputs` lists every written path. `--yaw all`
writes one entry per yaw; `--levels` and `--compare` write one. The top-level
`yaw` still names the last render, for compatibility.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

try:
    from PIL import Image
except ImportError:  # pragma: no cover — Pillow is a verified dependency
    Image = None

_HERE = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(_HERE)
for _p in (_PARENT, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import assets
import raster
import scene as scene_mod
import tex as tex_mod
import verdict as verdict_mod
import walk as walk_mod


def _stack():
    return assets.Stack.from_instance()


def _auto_out(out_dir: str, label: str, yaw: str, ext: str = "png") -> str:
    os.makedirs(out_dir, exist_ok=True)
    safe = label.replace("/", "_")
    return os.path.join(out_dir, f"{safe}_{yaw.lower()}.{ext}")


# ------------------------------------------------------------------- terrain

def cmd_terrain(args) -> int:
    import terrain
    x0, x1, z0, z1 = args.x0, args.x1, args.z0, args.z1
    y0 = args.y_min if args.y_min is not None else 0
    y1 = args.y_max if args.y_max is not None else 255
    _here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(_here)
    for p in (parent, _here):
        if p not in sys.path:
            sys.path.insert(0, p)
    import worldscan
    blocks, _names = worldscan.read_box(args.region_dir, x0, x1, z0, z1, y0, y1)
    blocks = {(x - x0, y, z - z0): s for (x, y, z), s in blocks.items()}
    w, h = x1 - x0 + 1, z1 - z0 + 1
    img, doc = terrain.render(blocks, (w, h), _stack(), box=(x0, x1, z0, z1))
    out = args.out or _auto_out("out", "terrain", "plan")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)
    if args.json:
        os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
        with open(args.json, "w") as fh:
            json.dump(doc, fh)
        print(args.json)
    print(f"terrain: box x {x0}..{x1} z {z0}..{z1}, y {doc['y_min']}..{doc['y_max']}, "
          f"water columns {doc['water_cells']}")
    print(out)
    return 0


# ------------------------------------------------------------------- build

def _resolve_script(path: str) -> str:
    """-> an existing path for a build script.

    As given first, else relative to the project root (the tool's parent), which
    is where this toolchain keeps `builds/*.py` — so `--script
    builds/x.py` works from either directory.
    """
    if os.path.exists(path):
        return os.path.abspath(path)
    for base in (_PARENT, _HERE):
        cand = os.path.join(base, path)
        if os.path.exists(cand):
            return cand
    return path                       # let the import error name it


def _load_design(args, stack):
    """-> (Scene, label, module|None).

    The module is handed back so `build` can take the site from the script's own
    constants instead of asking for --site (PRD §5.2: the artifact knows its site).
    """
    if args.schem:
        return scene_mod.from_schem(args.schem, stack), os.path.basename(args.schem), None
    if args.nbt:
        return scene_mod.from_nbt(args.nbt, stack), os.path.basename(args.nbt), None
    spec = args.module or args.script
    if spec:
        stem, _, func = spec.partition(":")
        if not stem.endswith(".py"):
            raise SystemExit(f"a build script needs a file path: {spec}")
        path = _resolve_script(stem)
        sc, mod = scene_mod.load_script(path, func or "build", stack)
        return sc, os.path.basename(stem), mod
    raise SystemExit("one of --schem/--nbt/--script/--module is required")


def _module_site(mod, sc):
    """-> (region_dir, anchor, box) from a build script's own constants.

    anchor = X0/Y0/Z0 (+ ORIGIN): the world position of design (0,0,0). The box is
    the module's own W/H/L box unioned with the design bounds, so a design that
    sticks out of its declared box is still read — never silently cut.
    """
    region = getattr(mod, "REGION_DIR", None)
    if not region or not all(hasattr(mod, a) for a in ("X0", "Y0", "Z0")):
        return None
    origin = getattr(mod, "ORIGIN", (0, 0, 0)) or (0, 0, 0)
    anchor = (mod.X0 + origin[0], mod.Y0 + origin[1], mod.Z0 + origin[2])
    (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
    box = [anchor[0] + bx0, anchor[0] + bx1, anchor[2] + bz0, anchor[2] + bz1,
           anchor[1] + by0, anchor[1] + by1]
    W, H, L = (getattr(mod, a, None) for a in ("W", "H", "L"))
    if W and H and L:
        own = (anchor[0], anchor[0] + W - 1, anchor[2], anchor[2] + L - 1,
               anchor[1], anchor[1] + H)      # one level above the room as well
        box = [min(box[0], own[0]), max(box[1], own[1]), min(box[2], own[2]),
               max(box[3], own[3]), min(box[4], own[4]), max(box[5], own[5])]
    return region, anchor, tuple(box)


def _read_site(region_dir, anchor, box, stack):
    """-> {design_cell: state} for a world box (worldscan reads save coordinates);
    design = world - anchor, which is the mapping the build scripts themselves use."""
    ex = scene_mod.from_world(region_dir, box, stack)
    ax, ay, az = anchor
    return {(x + box[0] - ax, y - ay, z + box[2] - az): s
            for (x, y, z), s in ex.blocks.items()}


def _load_snapshot(path):
    """-> (anchor, box, {design_cell: state}) from a frozen room snapshot.

    Format: {"origin": [X0,Y0,Z0], "box": ..., "cells": {"x,y,z": state}} with
    the cells in WORLD coordinates. design = world - origin, the same mapping the
    build scripts use, so the snapshot is read, never re-derived from the live save.

    `box` is the design-space box the outside check uses, in either shape:
    the legacy 3-int upper extent [W,H,L] (cells must satisfy 0 <= c < W/H/L), or
    the current 6-int inclusive box [x0,y0,z0,x1,y1,z1] (cells must satisfy
    x0 <= x <= x1 etc.), which can cover negative design coordinates.

    Every malformed input fails as one SystemExit naming this file and the offending
    field. `version` is optional (absent means the legacy shape); `box` is optional
    (it is only the outside-check annotation); a version newer than 1 is rejected
    rather than guessed at.
    """
    def bad(field, message):
        raise SystemExit(f"site snapshot {path}: {field}: {message}")

    def is_int(v):
        return isinstance(v, int) and not isinstance(v, bool)

    try:
        with open(path) as fh:
            doc = json.load(fh)
    except OSError as exc:
        bad("<file>", f"cannot read: {exc}")
    except UnicodeDecodeError as exc:
        bad("<file>", f"is not UTF-8 text: {exc}")
    except json.JSONDecodeError as exc:
        bad("<file>", f"invalid JSON: {exc}")

    if not isinstance(doc, dict):
        bad("<root>", f"expected a JSON object, got {type(doc).__name__}")

    if "version" in doc:
        version = doc["version"]
        if not is_int(version):
            bad("version", f"expected an integer, got {version!r}")
        if version > 1:
            bad("version", f"version {version} is newer than this loader supports "
                           f"(max 1)")

    if "origin" not in doc:
        bad("origin", "missing (expected [X0,Y0,Z0])")
    origin = doc["origin"]
    if not (isinstance(origin, list) and len(origin) == 3
            and all(is_int(v) for v in origin)):
        bad("origin", f"expected a 3-integer list [X0,Y0,Z0], got {origin!r}")

    if "cells" not in doc:
        bad("cells", "missing (expected an object of \"x,y,z\" -> state)")
    raw_cells = doc["cells"]
    if not isinstance(raw_cells, dict):
        bad("cells", f"expected an object, got {type(raw_cells).__name__}")

    box = doc.get("box")
    if box is not None:
        if not (isinstance(box, list) and all(is_int(v) for v in box)
                and len(box) in (3, 6)):
            bad("box", "expected a 3-integer [W,H,L] or 6-integer "
                       f"[x0,y0,z0,x1,y1,z1] list, got {box!r}")
        if len(box) == 3:
            if any(v < 0 for v in box):
                bad("box", f"expected a 3-integer non-negative list [W,H,L], "
                           f"got {box!r}")
        else:
            x0, y0, z0, x1, y1, z1 = box
            if x0 > x1 or y0 > y1 or z0 > z1:
                bad("box", f"6-integer box must have min <= max per axis, "
                           f"got {box!r}")
        box = tuple(box)
    else:
        box = ()

    anchor = tuple(origin)
    cells = {}
    for key, state in raw_cells.items():
        field = f"cells[{key!r}]"
        parts = key.split(",") if isinstance(key, str) else []
        if len(parts) != 3:
            bad(field, 'key must be "x,y,z" (three comma-separated integers)')
        try:
            x, y, z = (int(v) for v in parts)
        except ValueError:
            bad(field, f'key must be "x,y,z" with integer coordinates, got {key!r}')
        if not (isinstance(state, str) and state):
            bad(field, f"state must be a non-empty string, got {state!r}")
        cells[(x - anchor[0], y - anchor[1], z - anchor[2])] = state
    return anchor, box, cells


def _live_region(args, mod):
    """-> the region dir a live site read came from, or None."""
    if getattr(args, "site", None):
        return args.site[0]
    if mod is not None:
        return getattr(mod, "REGION_DIR", None)
    return None


def _snapshot_box(bounds) -> list:
    """-> [x0,y0,z0,x1,y1,z1], the inclusive design-space box the snapshot covers.

    The box is min..max per axis, not an upper extent: a design may start away
    from its own origin or hold negative design coordinates, and an upper extent
    alone would make those cells look outside their own snapshot. `_load_snapshot`
    still accepts the legacy 3-int [W,H,L] form for older files.
    """
    (bx0, by0, bz0), (bx1, by1, bz1) = bounds
    return [int(bx0), int(by0), int(bz0), int(bx1), int(by1), int(bz1)]


def _write_site_snapshot(path: str, anchor, cells: dict, *, region_dir=None,
                         design_bounds=None):
    """Freeze a live site read as the JSON `_load_snapshot` reads.

    `cells` is design-space (world − anchor); the file stores world coordinates, as
    every frozen snapshot does, so reading it back reproduces the live read exactly.
    Written atomically: a reader never sees a half-written file. Returns
    (path, cell_count, box).
    """
    ax, ay, az = (int(v) for v in anchor)
    world = {f"{x + ax},{y + ay},{z + az}": state
             for (x, y, z), state in sorted(cells.items())}
    box = _snapshot_box(design_bounds) if design_bounds else None
    doc = {"version": 1,
           "origin": [ax, ay, az],
           "box": box,
           "cells": world,
           "metadata": {"region_dir": region_dir,
                        "design_bounds": ([list(design_bounds[0]), list(design_bounds[1])]
                                          if design_bounds else None)}}
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}"
    try:
        with open(tmp, "w") as fh:
            json.dump(doc, fh, indent=1)
            fh.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):        # only survives a failed write
            os.unlink(tmp)
    return path, len(world), box


def _write_snapshot_if_requested(args, sc, mod, anchor, cells):
    """Honour `--write-site-snapshot`; -> info dict or None.

    Only a live site can be frozen: a design with no site has nothing to read, and
    a `--site-snapshot` is already frozen. Both are usage errors, not silent
    no-ops.
    """
    path = getattr(args, "write_site_snapshot", None)
    if not path:
        return None
    if getattr(args, "site_snapshot", None):
        raise SystemExit("--write-site-snapshot writes the live site: drop "
                         "--site-snapshot (that site is already frozen)")
    if anchor is None:
        raise SystemExit("--write-site-snapshot needs a live site: pass --site or "
                         "a build script whose module declares REGION_DIR")
    _path, count, box = _write_site_snapshot(
        path, anchor, cells, region_dir=_live_region(args, mod),
        design_bounds=sc.bounds())
    print(f"site snapshot: wrote {path} ({count} cells, origin {tuple(anchor)}, "
          f"box {box})")
    return {"path": path, "cells": count, "origin": list(anchor), "box": box}


def _short_dir(path: str) -> str:
    """The last three parts of a path, for a caption that must stay readable."""
    parts = str(path).rstrip("/").split("/")
    return "…/" + "/".join(parts[-3:]) if len(parts) > 3 else path


def _site(args, sc, stack, mod):
    """-> (anchor|None, {design_cell: state}, short_label, full_label) for the
    site the arguments name: a frozen snapshot, an explicit --site anchor, or the
    build module's own constants (PRD §5.2). Empty when the design stands alone."""
    (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
    if getattr(args, "site_snapshot", None):
        anchor, snap_box, cells = _load_snapshot(args.site_snapshot)
        full = (f"frozen snapshot {args.site_snapshot} @ {anchor}"
                + (f" box {snap_box}" if snap_box else ""))
        if len(snap_box) == 6:
            x0, y0, z0, x1, y1, z1 = snap_box
            outside = [c for c in sc.blocks
                       if not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1
                               and z0 <= c[2] <= z1)]
        elif len(snap_box) == 3:
            outside = [c for c in sc.blocks
                       if not (0 <= c[0] < snap_box[0]
                               and 0 <= c[1] < snap_box[1]
                               and 0 <= c[2] < snap_box[2])]
        else:
            outside = []
        if outside:
            print(f"warning: {len(outside)} design cells fall outside the frozen "
                  f"snapshot box {snap_box}; they are judged with no world state")
        return anchor, cells, f"frozen snapshot {_short_dir(args.site_snapshot)} @ {anchor}", full
    if getattr(args, "site", None):
        region_dir, sx0, sy0, sz0 = args.site
        anchor = (sx0, sy0, sz0)
        # site box = design bounds shifted by the anchor
        box = (sx0 + bx0, sx0 + bx1, sz0 + bz0, sz0 + bz1, sy0 + by0, sy0 + by1)
        full = f"live world {region_dir} @ {anchor}"
        return anchor, _read_site(region_dir, anchor, box, stack), \
            f"live world {_short_dir(region_dir)} @ {anchor}", full
    if mod is not None:
        found = _module_site(mod, sc)
        if found:
            region_dir, anchor, box = found
            full = f"module site {region_dir} @ {anchor}"
            return anchor, _read_site(region_dir, anchor, box, stack), \
                f"module site {_short_dir(region_dir)} @ {anchor}", full
    return None, {}, "none", "none"


def _resolve_eye_space(args, anchor) -> None:
    """Put `--eye`/`--look` in world coordinates, whatever frame they were given in.

    `--eye-space design` takes the free camera in the design's own frame — the
    one `--zoom`/`--only`/`--focus` use — so a whole command line can stay in one
    space. The points are moved to world here, once, right after the anchor is
    known, so every guard, the caption and the camera keep one convention; the
    numbers as typed are kept in `args.eye_given`/`args.look_given` for the caption.
    """
    args.eye_given = getattr(args, "eye", None)
    args.look_given = getattr(args, "look", None)
    if getattr(args, "eye_space", "world") != "design" or args.eye_given is None:
        return
    off = tuple(anchor) if anchor else (0, 0, 0)
    args.eye = tuple(float(v) + o for v, o in zip(args.eye_given, off))
    args.look = tuple(float(v) + o for v, o in zip(args.look_given, off))


def _coordinate_space_warnings(args, sc, anchor) -> list:
    """-> one warning when the free camera stands outside the design's world box.

    `--eye`/`--look` are world coordinates while `--zoom`/`--only`/`--focus` are
    design coordinates, and the two differ by the anchor. Passing design numbers
    to the free camera is the field report's most expensive mistake (three black
    frames), so say so once, before the render, naming the world box and the
    anchor — never once per yaw, and never fatally.
    """
    if getattr(args, "eye", None) is None or getattr(args, "look", None) is None:
        return []
    (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
    ax, ay, az = anchor if anchor else (0, 0, 0)
    lo = (ax + bx0 - 2, ay + by0 - 2, az + bz0 - 2)
    hi = (ax + bx1 + 2, ay + by1 + 2, az + bz1 + 2)

    def outside(point):
        return not all(lo[i] <= point[i] <= hi[i] for i in range(3))

    bad = [name for name, point in (("--eye", args.eye), ("--look", args.look))
           if outside(point)]
    if not bad:
        return []
    who = " and ".join(f"{name} {_vec(getattr(args, 'eye' if name == '--eye' else 'look'))}"
                       for name in bad)
    verb = "is" if len(bad) == 1 else "are"
    box_text = (f"x {lo[0]}..{hi[0]}, y {lo[1]}..{hi[1]}, z {lo[2]}..{hi[2]}")
    anchor_text = f"({ax}, {ay}, {az})" if anchor else "none (the design has no site)"
    if getattr(args, "eye_space", "world") == "design":
        given = " and ".join(
            f"{name} {_vec(getattr(args, 'eye_given' if name == '--eye' else 'look_given'))}"
            for name in bad)
        tail = (f"--eye-space design: given as {given} in design coordinates "
                f"(design bounds {_vec(sc.bounds()[0])}..{_vec(sc.bounds()[1])})")
    else:
        hint = (f"; if you passed design coordinates, add {anchor_text} or pass "
                f"--eye-space design" if anchor else "")
        tail = f"--eye/--look are WORLD coordinates (world = design + anchor){hint}"
    return [f"warning: {who} {verb} outside the design's world box {box_text} "
            f"(design bounds + anchor {anchor_text}, expanded by 2 blocks); {tail}"]


def _detail_frame_warnings(args, zoom, anchor) -> list:
    """-> one warning when the free camera stands inside the framed detail box.

    `--zoom`/`--focus` are design-space cell boxes and the scene is framed, not
    clipped, so an eye inside the box puts the near plane through the room the
    detail view exists to show. The field report paid three unreadable renders
    for this; name the mistake before drawing, once per run, never fatally.
    """
    if not zoom or getattr(args, "eye", None) is None or getattr(args, "look", None) is None:
        return []
    off = tuple(anchor) if anchor else (0, 0, 0)
    x0, y0, z0, x1, y1, z1 = zoom
    lo = (x0 - 1, y0 - 1, z0 - 1)
    hi = (x1 + 2, y1 + 2, z1 + 2)          # the cell box expanded by one block

    def inside(point):
        design = tuple(float(point[i]) - off[i] for i in range(3))
        return all(lo[i] <= design[i] < hi[i] for i in range(3))

    bad = [name for name, point in (("--eye", args.eye), ("--look", args.look))
           if inside(point)]
    if not bad:
        return []
    who = " and ".join(f"{name} {_vec(getattr(args, 'eye' if name == '--eye' else 'look'))}"
                       for name in bad)
    verb = "lies" if len(bad) == 1 else "lie"
    return [f"warning: {who} {verb} inside the framed detail box "
            f"{x0},{y0},{z0}..{x1},{y1},{z1} (design) expanded by 1 block; the free "
            f"camera stands inside the framed detail box, foreground geometry is "
            f"clipped/blurred — stand off at least ~12 blocks or use --slice/--only "
            f"to look inside"]


def _level_cut_warnings(args, sc, anchor) -> list:
    """-> warnings for `--only`/`--slice` cuts that leave nothing to look at.

    Both flags take *design* y. A level outside the design's own range draws no
    cell, and a slice below the lowest level or at/above the highest changes
    nothing; each is a no-op the picture alone cannot explain, so name it once
    before drawing (never fatally — the PNG is still written).
    """
    levels = sorted({c[1] for c in sc.blocks})
    if not levels:
        return []
    lo, hi = levels[0], levels[-1]

    world = (f"world {anchor[1] + lo}..{anchor[1] + hi}" if anchor
             else "world = design")
    warnings = []
    only = getattr(args, "only_", None)
    if only is not None and not lo <= only <= hi:
        warnings.append(
            f"warning: --only design y={only} is outside the design's levels "
            f"{lo}..{hi} ({world}); no cell at that level will draw")
    elif only is not None and only not in levels:
        # inside the range but not one of the levels that exist (a design may
        # skip a storey): the render is empty for a different reason, and the
        # existing levels — design and world y — are what the caller can use
        listed = ", ".join(f"y={y} ({_level_world_text(y, anchor)})"
                           for y in levels)
        warnings.append(
            f"warning: --only design y={only} has no design cells; the design's "
            f"levels are {listed}; no cell at that level will draw")
    slice_ = getattr(args, "slice_", None)
    if slice_ is not None:
        if slice_ < lo:
            warnings.append(
                f"warning: --slice design y={slice_} is below the design's lowest "
                f"level {lo} ({_level_world_text(lo, anchor)}); it clips every "
                f"design cell, so nothing will draw")
        elif slice_ >= hi:
            warnings.append(
                f"warning: --slice design y={slice_} is at or above the design's "
                f"highest level {hi} ({_level_world_text(hi, anchor)}); it clips "
                f"nothing")
    return warnings


def _review_warnings(args, existing) -> list:
    """-> what `--paint review` had to decide about the world it reviews against.

    Review is a fit-out inside a finished building, so the world is part of the
    view by definition: with a site it is drawn (overriding `--ghost off`), and
    without one there is no building to review against. Either is worth one
    warning before the picture, never a silent substitution.
    """
    if getattr(args, "paint", None) != "review":
        return []
    if getattr(args, "compare", None) == "diff":
        # every panel is the diff view; review paints nothing, so it neither
        # forces a rim nor has a world treatment to explain
        return []
    warnings = []
    if not existing:
        warnings.append(
            "warning: --paint review has no world to review against: no "
            "site anchors the design (pass --site/--site-snapshot/--script), "
            "so only the design is drawn")
    elif getattr(args, "ghost", None) == "off":
        warnings.append("warning: --paint review draws the world opaque and "
                        "overrode --ghost off")
    if getattr(args, "edges", None) == "off":
        warnings.append("warning: --paint review forces its design rim on and "
                        "overrode --edges off")
    return warnings


def _empty_frame_warning(args, anchor) -> str:
    """-> the one line an empty frame earns: likely causes, then the values.

    A PNG that is pure background is a real answer the tool must not ship
    silently: the eye may be in design coordinates, the cut may have dropped
    every cell, the detail frame may point elsewhere, or the design may be
    empty. The chosen camera values are printed so the mistake is checkable.
    """
    space = ("design coordinates (--eye-space design)"
             if getattr(args, "eye_space", "world") == "design"
             else "world coordinates (world = design + anchor)")
    message = ("warning: the render painted no scene pixels (empty frame) — check "
               f"--eye/--look are {space}, the "
               "--only/--slice level, the --zoom/--focus frame, or whether the "
               "design is empty")
    detail = []
    if getattr(args, "eye", None) is not None:
        detail.append(f"eye {_vec(args.eye)}, look {_vec(args.look)}")
    if anchor:
        detail.append(f"anchor {tuple(anchor)}")
    elif getattr(args, "eye", None) is not None:
        detail.append("no site anchor: world = design")
    if detail:
        message += " (" + "; ".join(detail) + ")"
    return message


# ------------------------------------------------------------------- checks

def _module_anchor(mod):
    """-> a build module's X0/Y0/Z0 (+ ORIGIN), or None: where design (0,0,0) is."""
    if mod is None or not all(hasattr(mod, a) for a in ("X0", "Y0", "Z0")):
        return None
    origin = getattr(mod, "ORIGIN", (0, 0, 0)) or (0, 0, 0)
    return (mod.X0 + origin[0], mod.Y0 + origin[1], mod.Z0 + origin[2])


def _exec_script(path: str, source: str, func: str, tag: str):
    """-> (blocks, module) from a build script's *text*, run as `path`.

    `--against` often names the same script as the design (an earlier git
    revision of it), so it cannot go through `import`: the module cache would
    hand back the current one. The text runs under a private module name with
    `__file__` = `path`, so data files the script reads resolve as usual — they
    are the working tree's, not the revision's.
    """
    import types
    for p in (_PARENT, os.path.dirname(os.path.abspath(path))):
        if p not in sys.path:
            sys.path.insert(0, p)
    name = f"_vision_against_{abs(hash((path, tag))):x}"
    mod = types.ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod           # dataclasses look their module up here
    exec(compile(source, path, "exec"), mod.__dict__)
    fn = getattr(mod, func or "build", None)
    if fn is None:
        raise SystemExit(f"--against {path}: no function {func or 'build'}()")
    return dict(fn().blocks), mod


def _against(args, mod, anchor, stack):
    """-> ({cell: state} of the earlier revision in THIS design's coordinates, label).

    `--against` takes a .schem, a .nbt, a build script `M.py[:func]`, or
    `git:REV:M.py[:func]` — that script as committed at REV. When both revisions
    are build scripts that declare X0/Y0/Z0, the earlier one is shifted onto the
    current one's anchor, so a revision that moved the anchor still compares
    block for block in the world.
    """
    import subprocess
    spec = args.against
    old_anchor = None
    if spec.startswith("git:"):
        rev, _, rest = spec[4:].partition(":")
        stem, _, func = rest.partition(":")
        if not rev or not stem.endswith(".py"):
            raise SystemExit("--against git:REV:path.py[:func] — a committed build "
                             f"script: {spec}")
        path = _resolve_script(stem)
        here = os.path.dirname(os.path.abspath(path))
        try:
            top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=here,
                                 capture_output=True, text=True, check=True).stdout.strip()
            source = subprocess.run(["git", "show", f"{rev}:{os.path.relpath(path, top)}"],
                                    cwd=top, capture_output=True, text=True,
                                    check=True).stdout
        except subprocess.CalledProcessError as exc:
            raise SystemExit(f"--against {spec}: git could not read it: "
                             f"{(exc.stderr or '').strip()}")
        blocks, old_mod = _exec_script(path, source, func, rev)
        old_anchor = _module_anchor(old_mod)
        label = f"{os.path.basename(stem)} @ {rev}"
    else:
        stem, _, func = spec.partition(":") if spec.endswith(".py") or ".py:" in spec \
            else (spec, "", "")
        if stem.endswith(".schem"):
            blocks, label = scene_mod.from_schem(stem, stack).blocks, os.path.basename(stem)
        elif stem.endswith(".nbt"):
            blocks, label = scene_mod.from_nbt(stem, stack).blocks, os.path.basename(stem)
        elif stem.endswith(".py"):
            path = _resolve_script(stem)
            with open(path) as fh:
                blocks, old_mod = _exec_script(path, fh.read(), func, "file")
            old_anchor = _module_anchor(old_mod)
            label = os.path.basename(stem)
        else:
            raise SystemExit(f"--against takes a .schem, .nbt, M.py[:func] or "
                             f"git:REV:M.py[:func]: {spec}")
    new_anchor = _module_anchor(mod) or anchor
    if old_anchor and new_anchor and tuple(old_anchor) != tuple(new_anchor):
        shift = tuple(o - n for o, n in zip(old_anchor, new_anchor))
        blocks = {(c[0] + shift[0], c[1] + shift[1], c[2] + shift[2]): st
                  for c, st in blocks.items()}
        label += f" (anchor {tuple(old_anchor)}, shifted by {shift})"
    return blocks, label


def _revision(args, sc, existing, stack, mod, anchor, flagged):
    """-> the sidecar's `revision` section and the per-cell kinds, or (None, None)."""
    if not getattr(args, "against", None):
        return None, None
    old, label = _against(args, mod, anchor, stack)
    rev = verdict_mod.revision_kinds(sc.blocks, old)
    old_base = min((c[1] for c in old), default=0)
    flagged_old = verdict_mod.verdicts(old, existing, stack=stack, base_y=old_base,
                                       compare=bool(existing))
    report = verdict_mod.revision_report(sc.blocks, old, rev, flagged, flagged_old)
    report["against"] = label
    report["old_cells"] = old
    return report, rev


def _walk(args, sc, existing, stack, anchor):
    """-> walk.py's report for the world after the paste, or None when not asked."""
    if not (getattr(args, "walk", False) or getattr(args, "paint", None) == "walk"):
        return None
    world = {**existing, **sc.blocks}
    return walk_mod.analyse(world, stack, entry=getattr(args, "walk_from", None),
                            anchor=anchor, design=set(sc.blocks))


def _walk_lines(report, anchor) -> list:
    """-> the stdout summary of a walk report: counts, then the worst pockets."""
    if report is None:
        return []
    c = report["counts"]
    if not c:
        return ["walk: empty design, nothing to walk"]
    lines = [f"walk: {c['nodes']} standing spots, {c['reachable']} reachable from "
             f"{c['entries']} entry spots; unreachable {c['unreachable']} in "
             f"{c['unreachable_pockets']} pockets, trapped {c['trapped']} in "
             f"{c['trapped_pockets']}, dark (mob spawn) {c['dark']} in "
             f"{c['dark_patches']} patches; {c['light_sources']} light sources, "
             f"{c['lifts']} lifts",
             f"    touching the design: unreachable {c['unreachable_design']}, "
             f"trapped {c['trapped_design']}, dark {c['dark_design']} (the rest is "
             f"the site's own)"]
    for g in (report["pockets"] + report["dark"])[:8]:
        f = g["first"]
        where = f"design ({f['x']},{f['y']},{f['z']})"
        if f.get("world"):
            where += " world ({},{},{})".format(*f["world"])
        mark = f"{g['design_cells']} design cells" if g["design_cells"] else "site only"
        lines.append(f"    {g['kind']:<11} {g['size']:>4} spots ({mark}), e.g. {where}, "
                     f"box {g['box']}")
    if report.get("assumed_light"):
        lines.append("    light assumed (modded, by name): "
                     + ", ".join(f"{k}={v}" for k, v in report["assumed_light"].items()))
    return lines


def _revision_lines(report) -> list:
    if report is None:
        return []
    c = report["counts"]
    lines = [f"against {report['against']}: unchanged {c['unchanged']}, changed "
             f"{c['changed']}, added {c['added']}, removed {c['removed']}; edit box "
             f"{report['changed_box']}"]
    before, after = report["findings_before"], report["findings_after"]
    moved = ", ".join(f"{k} {before[k]}->{after[k]}" for k in before
                      if before[k] or after[k]) or "none either side"
    lines.append(f"    findings {moved}; introduced {report['introduced_total']}, "
                 f"cleared {report['cleared_total']}")
    for row in report["introduced"][:8]:
        lines.append(f"    + ({row['x']},{row['y']},{row['z']}) {row['kind']}: "
                     f"{row['reason']}")
    return lines


def _check_notes(walk_report, rev_report, grid) -> list:
    """-> caption clauses for the checks this run made (the JSON has the detail)."""
    notes = []
    if walk_report is not None and walk_report["counts"]:
        c = walk_report["counts"]
        notes.append(f"walk from {walk_report['entry']}: {c['reachable']}/{c['nodes']} "
                     f"spots reachable, unreachable={c['unreachable']} "
                     f"trapped={c['trapped']} dark={c['dark']}, of which touching "
                     f"the design {c['unreachable_design']}/{c['trapped_design']}/"
                     f"{c['dark_design']} (approximate: render.json walk.assumptions)")
    if rev_report is not None:
        c = rev_report["counts"]
        notes.append(f"against {rev_report['against']}: " + " ".join(
            f"{k}={c[k]}" for k in verdict_mod.REVISION_KINDS)
            + f", findings introduced={rev_report['introduced_total']} "
              f"cleared={rev_report['cleared_total']}")
    if grid:
        notes.append(f"grid every {grid['step']} blocks, labels in {grid['space']} "
                     f"coordinates" + (f" (world = design + {tuple(grid['offset'])})"
                                       if grid["space"] == "world" else ""))
    return notes


def _grid(args, anchor):
    """-> the render's grid request, or None (`--grid 0`, the default)."""
    step = getattr(args, "grid", 0) or 0
    if step <= 0:
        return None
    return {"step": step, "offset": tuple(anchor) if anchor else (0, 0, 0),
            "space": "world" if anchor else "design"}


def _add_checks(payload, walk_report, rev_report):
    """Put the walk and revision sections in a render.json payload."""
    if walk_report is not None:
        payload["walk"] = walk_mod.public(walk_report)
    if rev_report is not None:
        payload["revision"] = {k: v for k, v in rev_report.items() if k != "old_cells"}


def _camera(args, yaw: str, anchor):
    """-> the camera this render draws with (PRD §5.1: there are two cameras).

    `--eye`/`--look` are in world coordinates — the frame `--site`'s X Y Z are
    in — so the design's own frame is reached by subtracting the site anchor,
    the same mapping every other part of the tool uses. With no site to anchor
    to (a bare `.schem` and no `--site`/`--site-snapshot`/`--script`) there is no
    world frame to name: the design stands at its own coordinates, and the
    caption says so rather than pretending otherwise.
    """
    if args.eye is None:
        return raster.Camera(yaw=yaw, px_per_block=args.px_per_block, pitch=args.pitch)
    off = tuple(anchor) if anchor else (0, 0, 0)
    eye = tuple(float(v) - o for v, o in zip(args.eye, off))
    look = tuple(float(v) - o for v, o in zip(args.look, off))
    return raster.PerspectiveCamera(eye, look, fov=args.fov,
                                    px_per_block=args.px_per_block)


# --compare: the panels each spec draws, left to right (PRD §5.1's review views)
COMPARE_PANELS = {"world": ("world", "design"), "all": ("world", "design", "diff"),
                  "design": ("design",), "diff": ("diff",)}

# what each panel is, for its label and the caption's statement of the order
PANEL_GLOSS = {"world": "the world as it stands",
               "design": "the design",
               "diff": "match / differs / missing / extra"}


def _panel_scene(name, sc, existing, args, stack):
    """-> the scene one `--compare` panel draws.

    `world` is the site as it stands; `design` is the design — over the ghosted
    world when `--ghost existing` (the default), because the question this view
    answers is what the paste will *add*; `diff` is the four-category view, which
    paints the design and the world's own surplus together.
    """
    if name == "world":
        # review's world treatment keys off the ghost set (opaque, dim,
        # desaturated). The world panel has no design in front of it, so without
        # this every world cell would get the design's amber rim and full
        # material — the opposite of the mode's promise
        return scene_mod.Scene(existing, stack, label=f"{sc.label} — the world",
                               ghost=set(existing) if args.paint == "review" else None)
    if name == "design":
        if existing and (args.ghost == "existing" or args.paint == "review"):
            return scene_mod.overlay(sc, scene_mod.Scene(existing, stack), base=(0, 0, 0))
        return sc
    return scene_mod.Scene({**{c: s for c, s in existing.items() if c not in sc.blocks},
                            **sc.blocks}, stack, label=f"{sc.label} — diff",
                           box=sc.box)


def _compare_frame(cam, blocks):
    """-> (center, span): one clip box holding every cell of `blocks`.

    `--compare` exists so that a block is the same size in every panel, so the
    framing is computed once — over the union of everything the panels draw — and
    handed to each of them. A free camera's frame is anchored on its look target,
    which projects to the origin, because that is where its divide is centred.
    """
    xs = [c[0] for c in blocks]
    ys = [c[1] for c in blocks]
    zs = [c[2] for c in blocks]
    (bx0, bx1) = (min(xs), max(xs) + 1)
    (by0, by1) = (min(ys), max(ys) + 1)
    (bz0, bz1) = (min(zs), max(zs) + 1)
    centre = ((bx0 + bx1) / 2.0, (by0 + by1) / 2.0, (bz0 + bz1) / 2.0)
    corners = [(x, y, z) for x in (bx0, bx1) for y in (by0, by1) for z in (bz0, bz1)]
    if isinstance(cam, raster.PerspectiveCamera):
        uv = [cam.ortho_uv(p) for p in corners]
        du = (max(q[0] for q in uv) - min(q[0] for q in uv)) / 2.0
        dv = (max(q[1] for q in uv) - min(q[1] for q in uv)) / 2.0
        return tuple(cam.look), 2 * max(du, dv) * 1.02 + 0.5
    cu, cv = cam.project(centre)
    span = 2 * max(max(abs(cam.project(p)[0] - cu), abs(cam.project(p)[1] - cv))
                   for p in corners) * 1.02 + 0.5
    return centre, span


def _compare(args, sc, existing, stack, anchor, label, flagged, diff, site_label,
             site_full, zoom, edges, snapshot_info=None, warnings=(), grid=None,
             walk_report=None, rev_report=None):
    """`--compare`: one composite PNG of 2 or 3 panels, one camera and one scale.

    The panels are `world` (the site as it stands), `design` (the design, over the
    ghosted world when `--ghost existing`) and `diff` (the four-category view).
    They share one camera *and* one clip box, so a block is the same size in each
    and the eye can flick between them; the rectangles are declared in
    `meta.panels` so the alignment is checkable rather than assumed. Returns the
    CLI's exit status; writes the PNG (and `--json`, when asked).
    """
    from PIL import ImageDraw
    spec = COMPARE_PANELS[args.compare]
    if args.compare in ("world", "all") and not existing:
        raise SystemExit(f"--compare {args.compare} needs the world: pass "
                         "--site/--site-snapshot/--script, or compare the design "
                         "against itself")
    cam = _camera(args, args.yaw, anchor)
    gloss = dict(PANEL_GLOSS)
    if existing and args.ghost == "existing":
        gloss["design"] = "the design, over the world it replaces"

    panels: list = []
    for name in spec:
        scene = _panel_scene(name, sc, existing, args, stack)
        paint = args.paint if name != "diff" else "diff"
        if paint == "diff" and name != "diff":
            paint = "material"     # a diff paint of the world alone says nothing
        panels.append({"name": name, "scene": scene, "paint": paint})

    if zoom:
        center, span = _zoom_frame(args, zoom, cam)
    else:
        union: dict = {}
        for p in panels:
            union.update(p["scene"].blocks)
        # the cut is part of the view, so the shared frame must be built from
        # the cells it keeps, not from everything the panels hold — otherwise
        # the composite would still be scaled for geometry no panel draws.
        # --only and --slice are mutually exclusive (cmd_build rejects both).
        cut_y = args.only_ if args.only_ is not None else args.slice_
        kept = (union if cut_y is None else
                {c: s for c, s in union.items() if c[1] <= cut_y})
        center, span = _compare_frame(cam, kept or union)

    # the diff panel is a flat category map: a dark per-face rim would redraw
    # boundaries the four colours already state. Review forces edges on for its
    # own panels, so per-panel resolution is what keeps diff flat.
    edges_used = any(edges and p["paint"] != "diff" for p in panels)
    for p in panels:
        paint = p["paint"]
        kinds = (diff if paint == "diff" else
                 verdict_mod.drawn_kinds(p["scene"].blocks, flagged, stack)
                 if paint == "verdict" else None)
        panel_edges = edges if paint != "diff" else False
        p["img"], p["draw_meta"] = raster.render(
            p["scene"], cam, paint=paint, ss=args.ss, scale=args.scale,
            center=center, span=span, verdicts=kinds, edges=panel_edges,
            only_y=args.only_, slice_y=args.slice_, grid=grid)

    sheet = Image.new("RGBA",
                      (sum(p["img"].width for p in panels),
                       max(p["img"].height for p in panels)), (24, 24, 28, 255))
    dr = ImageDraw.Draw(sheet)
    font = raster.default_font(13)
    x = 0
    for p in panels:
        sheet.paste(p["img"], (x, 0))
        p["rect"] = {"x": x, "y": 0, "w": p["img"].width, "h": p["img"].height,
                     "label": f"{p['name']} — {gloss[p['name']]}",
                     "painted_px": p["draw_meta"].get("painted_px", 0),
                     "painted_fraction": p["draw_meta"].get("painted_fraction", 0.0),
                     "empty_frame": p["draw_meta"].get("empty_frame", False)}
        dr.text((x + 6, 6), p["rect"]["label"], fill=(240, 240, 245, 255), font=font)
        x += p["img"].width

    # the payload describes the panel that carries the findings: the diff view
    # when there is one (its four counts and per-cell diff_kind), else the design
    describe = next((p for p in panels if p["name"] == "diff"), None) or \
        next(p for p in panels if p["name"] == "design")
    meta = dict(describe["draw_meta"])
    meta.update({"label": label, "site": site_full, "yaws": [cam.yaw],
                 "compare": args.compare,
                 "panels": [p["rect"] for p in panels],
                 "warnings": list(warnings),
                 "asset_sources": stack.source_names})
    meta.update(_level_meta(args, anchor))
    payload = verdict_mod.render_json(
        sc.blocks, existing, flagged, meta, stack=stack, compare=bool(existing),
        existing_drawn=len(describe["scene"].ghost),
        offered=describe["scene"].blocks,
        diff=diff if describe["name"] == "diff" else None)
    _add_checks(payload, walk_report, rev_report)
    order = " then ".join(f"{i + 1} {p['name']} ({p['paint']})"
                          for i, p in enumerate(panels))
    caption = _caption(
        label, sc, args, payload["counts"], site_label, anchor,
        len(stack.source_names), cam.yaw, edges="on" if edges_used else "off",
        zoom=zoom, notes=_camera_notes(meta) + _face_hole_notes(payload["cells"])
        + _check_notes(walk_report, rev_report, grid),
        title=f"vision compare {args.compare} — panels left to right: {order}")
    if describe["name"] == "diff":
        legend = raster.legend("diff")
    elif describe["paint"] == "review":
        legend = raster.legend("review")
    elif any(p["paint"] == "verdict" for p in panels):
        seen = {c["kind"] for c in payload["cells"]}
        legend = {k: v for k, v in raster.legend("verdict").items() if k in seen}
    else:
        legend = {}
    img = raster.annotate(sheet, caption, legend) if (caption or legend) else sheet
    # every panel's own count, aggregated: the composite is empty only when no
    # panel painted anything (one live panel is a composite still worth reading)
    painted = sum(int(p["draw_meta"].get("painted_px", 0)) for p in panels)
    painted_fraction = painted / float(max(1, sheet.width * sheet.height))
    meta.update({"caption": caption, "legend": legend, "w": img.width,
                 "h": img.height, "map_w": sheet.width, "map_h": sheet.height,
                 "painted_px": painted, "painted_fraction": painted_fraction,
                 "empty_frame": painted == 0 or painted_fraction < 1e-6})
    if snapshot_info:
        meta["site_snapshot_written"] = snapshot_info["path"]
    if meta["empty_frame"]:
        message = _empty_frame_warning(args, anchor)
        print(message)
        meta["warnings"] = list(warnings) + [message]
    payload["meta"] = meta
    out = args.out or _auto_out("out", os.path.splitext(label)[0],
                                f"compare_{args.compare}")
    meta["renders"] = [{
        "yaw": meta.get("yaw", cam.yaw), "out": out,
        "w": img.width, "h": img.height,
        "map_w": meta["map_w"], "map_h": meta["map_h"],
        "view_cells": meta.get("view_cells"),
        "painted_px": meta.get("painted_px"),
        "empty_frame": meta.get("empty_frame", False)}]
    meta["outputs"] = [out]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)
    if args.json:
        os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
        with open(args.json, "w") as fh:
            json.dump(payload, fh, indent=1)
        print(args.json)
    print(f"compare {args.compare}: {len(panels)} panels, one camera and one "
          f"scale ({panels[0]['img'].width}x{panels[0]['img'].height} each)")
    for line in _walk_lines(walk_report, anchor) + _revision_lines(rev_report):
        print(line)
    print(out)
    return 0


def cmd_build(args) -> int:
    # a contact sheet already draws every level, and one render takes one cut:
    # stacking the view-cut flags would silently honour just one of them, so
    # refuse before loading assets rather than write a picture that lies
    if args.levels and (args.only_ is not None or args.slice_ is not None):
        raise SystemExit("--levels is a contact sheet: drop --only/--slice")
    if args.only_ is not None and args.slice_ is not None:
        raise SystemExit("pick one cut: --only y=N or --slice y=N")
    # Defaults for a *render* (PRD A9): 16 px/block so a cube's side faces are a
    # readable 8 px, and ss=2 so every edge is antialiased. A detail view wants
    # more: 32 px/block (PRD §5.3 reading furniture and stairs). Explicit flags —
    # and --scale — keep working exactly as before.
    zoom = _zoom_box(args)
    if zoom and args.center:
        raise SystemExit("--zoom/--focus already frames a region: drop --center")
    if (args.eye is None) != (args.look is None):
        raise SystemExit("--eye and --look go together: pass both, or neither")
    if args.eye is not None:
        # the free camera *is* the view; an octant or an elevation would only
        # contradict it, and a contact sheet of plan tiles cannot use it
        if args.yaw != "NE":
            raise SystemExit("--eye/--look already define the view: drop --yaw")
        if args.pitch is not None:
            raise SystemExit("--eye/--look already define the elevation: drop --pitch")
        if args.levels:
            raise SystemExit("--levels draws one plan tile per level: drop "
                             "--eye/--look")
        if not 1.0 < args.fov < 179.0:
            raise SystemExit(f"--fov {args.fov:g} is not a lens: give 1..179 degrees")
    if args.px_per_block is None:
        args.px_per_block = 32.0 if zoom else 16.0
    if args.ss is None:
        args.ss = 2
    stack = _stack()
    sc, label, mod = _load_design(args, stack)
    anchor, existing, site_label, site_full = _site(args, sc, stack, mod)
    _resolve_eye_space(args, anchor)
    snapshot_info = _write_snapshot_if_requested(args, sc, mod, anchor, existing)
    warnings = _coordinate_space_warnings(args, sc, anchor)
    warnings += _detail_frame_warnings(args, zoom, anchor)
    warnings += _level_cut_warnings(args, sc, anchor)
    warnings += _review_warnings(args, existing)
    for warning in warnings:
        print(warning)
    by0 = sc.bounds()[0][1]
    compare = bool(existing)
    flagged = verdict_mod.verdicts(sc.blocks, existing, stack=stack, base_y=by0,
                                   compare=compare)
    if args.paint == "revision" and not args.against:
        raise SystemExit("--paint revision paints --against: name the earlier "
                         "revision (a .schem/.nbt, M.py, or git:REV:M.py)")
    if args.compare and args.paint in ("walk", "revision"):
        raise SystemExit(f"--paint {args.paint} is its own view: drop --compare")
    walk_report = _walk(args, sc, existing, stack, anchor)
    rev_report, rev = _revision(args, sc, existing, stack, mod, anchor, flagged)
    if rev is not None and args.paint == "material":
        args.paint = "revision"       # what --against is for, unless told otherwise
    grid = _grid(args, anchor)
    if grid and args.eye is not None:
        message = ("warning: --grid labels the orthographic views; the free "
                   "camera draws no grid")
        print(message)
        warnings.append(message)
        grid = None
    # --paint diff: the design against the world it is being built in. The view
    # paints the design *and* the world's own surplus inside the site box, and
    # paints every one of them opaque: ghosting would mute a category, and the
    # categories are the whole point of this view (PRD §5.1, gate A10).
    # the diff classification is also what the diff *panel* of `--compare` paints
    wants_diff = args.paint == "diff" or (
        args.compare is not None and "diff" in COMPARE_PANELS[args.compare])
    diff = verdict_mod.diff_kinds(sc.blocks, existing) if wants_diff else None

    if args.compare:
        # a composite builds its own scenes, one per panel
        if args.levels:
            raise SystemExit("--compare is one composite: drop --levels")
        if args.yaw == "all":
            raise SystemExit("--compare is one composite: drop --yaw all")
        return _compare(args, sc, existing, stack, anchor, label, flagged, diff,
                        site_label, site_full, zoom, _edges_on(args, args.yaw),
                        snapshot_info=snapshot_info, warnings=warnings,
                        grid=grid, walk_report=walk_report, rev_report=rev_report)

    if args.paint == "walk":
        # the world after the paste, all opaque: a floor is a floor whoever
        # placed it, and ghosting would mute the category it is painted in
        composite = scene_mod.Scene({**existing, **sc.blocks}, sc.stack,
                                    label=sc.label, box=sc.box)
    elif args.paint == "revision":
        removed = {c: rev_report["old_cells"][c] for c, (k, _r) in rev.items()
                   if k == "removed"}
        composite = scene_mod.Scene({**removed, **sc.blocks}, sc.stack,
                                    label=sc.label, box=sc.box)
    elif diff is not None:
        composite = scene_mod.Scene({**{c: s for c, s in existing.items()
                                        if c not in sc.blocks}, **sc.blocks},
                                    sc.stack, label=sc.label, box=sc.box)
    elif not existing or (args.ghost == "off" and args.paint != "review"):
        # review is *about* the world it sits in: a site always overlays, even
        # when --ghost off asked for the design alone (the warning above says so)
        composite = sc
    else:
        composite = scene_mod.overlay(sc, scene_mod.Scene(existing, stack), base=(0, 0, 0))

    if args.levels and args.yaw == "all":
        raise SystemExit("--levels draws one plan tile per level: drop --yaw all")
    yaws = ["NE", "NW", "SE", "SW"] if args.yaw == "all" else [args.yaw]
    stem = os.path.splitext(label)[0]
    level_selection = None
    if args.levels:
        level_selection = _levels_for_zoom(sc, zoom)
        if zoom and not level_selection:
            message = (f"warning: --zoom y {zoom[1]}..{zoom[4]} contains no design "
                       f"level; writing an empty level contact sheet")
            print(message)
            warnings.append(message)
    # every cell of the drawn scene with the kind it is painted as, so the verdict
    # paint speaks for the site's own cells too, not just the design's — and the
    # diff view speaks for the world's surplus as well as the design's cells
    if args.paint == "verdict":
        drawn = verdict_mod.drawn_kinds(composite.blocks, flagged, stack)
    elif args.paint == "walk":
        drawn = walk_mod.floor_kinds(walk_report, composite.blocks)
    elif args.paint == "revision":
        drawn = rev
    else:
        drawn = diff

    payload, written, renders, meta = None, [], [], None
    for yaw in yaws:
        edges = _edges_on(args, yaw)
        cam = _camera(args, yaw, anchor)
        # clip box: the zoom region's projected frame, or the explicit --center/--span
        center_arg, span_arg = (tuple(args.center) if args.center else None), args.span
        if zoom:
            center_arg, span_arg = _zoom_frame(args, zoom, cam)
        if args.levels:
            img, meta = _levels_sheet(composite, args, stack, drawn, edges=edges,
                                      levels=level_selection, zoom=zoom,
                                      anchor=anchor, grid=grid)
        else:
            img, meta = raster.render(
                composite, cam,
                paint=args.paint, ss=args.ss, scale=args.scale,
                only_y=args.only_, arrows=args.arrows, slice_y=args.slice_,
                center=center_arg, span=span_arg,
                verdicts=drawn, edges=edges, grid=grid)
        payload = verdict_mod.render_json(sc.blocks, existing, flagged, meta, stack=stack,
                                          compare=compare,
                                          existing_drawn=len(composite.ghost),
                                          offered=composite.blocks, diff=diff)
        _add_checks(payload, walk_report, rev_report)
        legend_key = {}
        if args.paint in ("walk", "revision"):
            legend_key = raster.legend(args.paint)
        elif args.paint == "review":
            legend_key = raster.legend("review")
        elif args.paint == "verdict":
            seen = {c["kind"] for c in payload["cells"]}
            legend_key = {k: v for k, v in raster.legend().items() if k in seen}
        elif diff is not None:
            # the diff view's key is complete and fixed — it is the only place the
            # four category colours are stated, and `extra` exists only in the
            # world, so a key built from "kinds seen among the design's cells"
            # would drop it and the picture could no longer be read
            legend_key = raster.legend("diff")
        caption = _caption(label, sc, args, payload["counts"], site_label, anchor,
                           len(stack.source_names), meta.get("yaw", yaw),
                           edges="on" if edges else "off", zoom=zoom,
                           notes=_camera_notes(meta) + _face_hole_notes(payload["cells"])
                           + _check_notes(walk_report, rev_report, grid))
        # the size of the map itself, before the caption panel is added — the only
        # size a caller can measure a --center/--span render against
        map_w, map_h = img.width, img.height
        if caption or legend_key:
            img = raster.annotate(img, caption, legend_key)
        meta.update({"label": label, "caption": caption, "legend": legend_key,
                     "w": img.width, "h": img.height,
                     "map_w": map_w, "map_h": map_h,
                     "yaws": yaws, "site": site_full,
                     "warnings": list(warnings),
                     "asset_sources": stack.source_names})
        meta.update(_level_meta(args, anchor))
        if snapshot_info:
            meta["site_snapshot_written"] = snapshot_info["path"]
        if zoom:
            meta["zoom"] = list(zoom)
        payload["meta"] = meta
        if args.levels:
            out = args.out or _auto_out("out", stem, "levels")
        elif len(yaws) == 1 and args.out:
            out = args.out
        else:
            out = _auto_out("out", stem, meta.get("yaw", yaw))
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        img.save(out)
        written.append(out)
        # one ledger entry per written image: `--yaw all` used to leave a payload
        # describing only the last yaw, with no record of the other three files
        renders.append({
            "yaw": meta.get("yaw", yaw), "out": out,
            "w": img.width, "h": img.height,
            "map_w": map_w, "map_h": map_h,
            "view_cells": meta.get("view_cells"),
            "painted_px": meta.get("painted_px"),
            "empty_frame": meta.get("empty_frame", False)})

    # one warning per run, not per yaw: the run is empty only when every frame
    # it wrote painted nothing (the per-image flags stay in meta.renders), and
    # the PNG/JSON are still written — an empty frame is a finding, not a crash
    empty = bool(renders) and all(r["empty_frame"] for r in renders)
    payload["meta"]["empty_frame"] = empty
    if empty:
        message = _empty_frame_warning(args, anchor)
        print(message)
        warnings.append(message)
        payload["meta"]["warnings"] = list(warnings)

    if args.json:
        payload["meta"]["renders"] = renders
        payload["meta"]["outputs"] = written
        os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
        with open(args.json, "w") as fh:
            json.dump(payload, fh, indent=1)
        print(args.json)
    # coverage report: unresolved states, drawn-but-unsupported
    bad = [(c, s) for c, s in sorted(sc.blocks.items())
           if isinstance(stack.resolve(s), assets.Unresolved)]
    if bad:
        print(f"unresolved cells: {len(bad)}")
        for cell, s in bad[:10]:
            print(f"    {cell} {s}")
    else:
        print(f"resolution: clean ({len(sc.palette)} states)")
    print(f"site: {site_full}, {len(existing)} existing cells")
    print("approximations: "
          + ", ".join(f"{k}={payload['counts'][k]}"
                      for k in verdict_mod.SUMMARY_KINDS))
    for line in _walk_lines(walk_report, anchor) + _revision_lines(rev_report):
        print(line)
    for p in written:
        print(p)
    return 0


def _levels_for_zoom(sc, zoom):
    """-> the design levels a `--levels` sheet draws, in order.

    No detail box: every design level, exactly as before. A `--zoom`/`--focus`
    box selects the design levels inside its inclusive y range.
    """
    levels = sorted({c[1] for c in sc.blocks})
    if zoom is None:
        return levels
    y0, y1 = zoom[1], zoom[4]
    return [y for y in levels if y0 <= y <= y1]


def _levels_sheet(scene, args, stack, drawn, levels=None, edges=False,
                  zoom=None, anchor=None, grid=None):
    """-> (PIL Image, meta): every design level as a numbered plan tile in ONE
    image (PRD §5.3). All tiles share one framing — the scene box, or the
    `--zoom`/`--focus` box when one is given — so a cell sits at the same pixel
    in every level.

    `levels` are the *design's* levels; the site's own levels are only drawn as the
    ghosted support context below each tile.
    """
    levels = sorted(set(levels if levels is not None else
                        {c[1] for c in scene.blocks}))
    cam = raster.Camera(yaw="plan", px_per_block=args.px_per_block, pitch=args.pitch)
    if zoom:
        x0, y0, z0, x1, y1, z1 = zoom
        center = ((x0 + x1 + 1) / 2.0, (y0 + y1 + 1) / 2.0, (z0 + z1 + 1) / 2.0)
        span = max(x1 - x0 + 1, z1 - z0 + 1)
    else:
        (bx0, by0, bz0), (bx1, by1, bz1) = scene.bounds()
        pts = [cam.project((x, y, z)) for x in (bx0, bx1 + 1)
               for y in (by0, by1 + 1) for z in (bz0, bz1 + 1)]
        us = [p[0] for p in pts]
        vs = [p[1] for p in pts]
        span = max(max(us) - min(us), max(vs) - min(vs)) + 1.0
        center = ((bx0 + bx1 + 1) / 2.0, (by0 + by1 + 1) / 2.0,
                  (bz0 + bz1 + 1) / 2.0)

    tiles, tile_painted = [], []
    for y in levels:
        below = {c: s for c, s in scene.blocks.items() if c[1] < y}
        lvl = scene_mod.Scene({**below, **{c: s for c, s in scene.blocks.items()
                                           if c[1] == y}},
                              scene.stack, ghost=set(below))
        img, tile_meta = raster.render(lvl, cam, paint=args.paint, ss=args.ss,
                                       scale=args.scale, center=center, span=span,
                                       verdicts=drawn, edges=edges, grid=grid)
        tiles.append((y, img))
        tile_painted.append(int(tile_meta.get("painted_px", 0)))

    meta_base = {"view_cells": len(scene.blocks), "levels": levels,
                 "world_levels": ([anchor[1] + y for y in levels]
                                  if anchor else None),
                 "zoom": list(zoom) if zoom else None}
    if not tiles:
        # no level selected: the sheet is the blank canvas, and that is empty
        return (Image.new("RGBA", (64, 64), (24, 24, 28, 255)),
                {**meta_base, "tiles": 0, "yaw": "plan", "paint": args.paint,
                 "painted_px": 0, "painted_fraction": 0.0, "empty_frame": True})

    from PIL import ImageDraw
    font = raster.default_font(9)
    lh = max(12, font.getbbox("Ag")[3] + 6)
    labels = []
    for y in levels:
        if zoom:
            labels.append(f"y={y} (world {anchor[1] + y})" if anchor
                          else f"y={y} (world = design)")
        else:
            labels.append(f"y={y}")
    tw = max(max(t.width for _y, t in tiles),
             max(font.getbbox(text)[2] - font.getbbox(text)[0]
                 for text in labels)) + 8
    th = max(t.height for _y, t in tiles) + lh + 8
    cols = math.ceil(math.sqrt(len(tiles)))
    rows = math.ceil(len(tiles) / cols)
    sheet = Image.new("RGBA", (cols * tw, rows * th), (24, 24, 28, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (y, tile) in enumerate(tiles):
        cx, cy = (i % cols) * tw, (i // cols) * th
        dr.text((cx + 4, cy + 3), labels[i], fill=(235, 235, 240, 255), font=font)
        sheet.paste(tile, (cx + 4, cy + lh + 4))
    # the sheet's own count is the sum of what its tiles painted; the labels and
    # margins drawn between them are not scene pixels. Empty only if every tile
    # is empty — one painted level makes the contact sheet worth reading.
    painted = sum(tile_painted)
    painted_fraction = painted / float(max(1, sheet.width * sheet.height))
    meta = {**meta_base, "tiles": len(tiles), "yaw": "plan", "paint": args.paint,
            "w": sheet.width, "h": sheet.height,
            "painted_px": painted, "painted_fraction": painted_fraction,
            "empty_frame": painted == 0 or painted_fraction < 1e-6}
    return sheet, meta


def cmd_cells(args) -> int:
    """The verdict table: same inputs as `build`, no image (PRD §5.4)."""
    stack = _stack()
    zoom = _zoom_box(args)
    sc, label, mod = _load_design(args, stack)
    anchor, existing, _site_short, site_full = _site(args, sc, stack, mod)
    _resolve_eye_space(args, anchor)
    snapshot_info = _write_snapshot_if_requested(args, sc, mod, anchor, existing)
    warnings = _coordinate_space_warnings(args, sc, anchor)
    warnings += _detail_frame_warnings(args, zoom, anchor)
    for warning in warnings:
        print(warning)
    by0 = sc.bounds()[0][1]
    compare = bool(existing)
    flagged = verdict_mod.verdicts(sc.blocks, existing, stack=stack, base_y=by0,
                                   compare=compare)
    meta = {"label": label, "site": site_full, "view_cells": len(sc.blocks),
            "warnings": list(warnings)}
    meta.update(_level_meta(args, anchor))
    if snapshot_info:
        meta["site_snapshot_written"] = snapshot_info["path"]
    payload = verdict_mod.render_json(sc.blocks, existing, flagged, meta, stack=stack,
                                      compare=compare,
                                      offered={**existing, **sc.blocks})
    walk_report = _walk(args, sc, existing, stack, anchor)
    rev_report, _rev = _revision(args, sc, existing, stack, mod, anchor, flagged)
    _add_checks(payload, walk_report, rev_report)
    counts = payload["counts"]
    print(f"{label}: {counts['cells']} cells, site {site_full}")
    print("counts: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    per_level: dict = {}
    for c in payload["cells"]:
        row = per_level.setdefault(c["y"], {"cells": 0, "flagged": 0, "kinds": {}})
        row["cells"] += 1
        if c["kind"] in verdict_mod.NOTABLE_KINDS:
            row["flagged"] += 1
            row["kinds"][c["kind"]] = row["kinds"].get(c["kind"], 0) + 1
    print(f"{'level':>5} {'cells':>6} {'flagged':>7}  kinds")
    for y in sorted(per_level):
        row = per_level[y]
        kinds = ", ".join(f"{k} {v}" for k, v in sorted(row["kinds"].items())) or "-"
        print(f"{y:>5} {row['cells']:>6} {row['flagged']:>7}  {kinds}")
    flagged_cells = [c for c in payload["cells"]
                     if c["kind"] in verdict_mod.NOTABLE_KINDS]
    if flagged_cells:
        print(f"\n{'cell':>18} {'kind':<15} state / reason")
        for c in flagged_cells:
            cell = f"({c['x']},{c['y']},{c['z']})"
            print(f"{cell:>18} {c['kind']:<15} {c['state']}")
            if c.get("reason"):
                print(f"{'':>34} {c['reason']}")
    checks = _walk_lines(walk_report, anchor) + _revision_lines(rev_report)
    if checks:
        print()
    for line in checks:
        print(line)
    if args.json:
        os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
        with open(args.json, "w") as fh:
            json.dump(payload, fh, indent=1)
        print(args.json)
    return 0


def _zoom_box(args):
    """-> (x0,y0,z0,x1,y1,z1) cell box to detail, or None.

    `--zoom x0,y0,z0,x1,y1,z1` gives the box outright; `--focus x,y,z --span N`
    centres an N-cell box on a cell (both bounds inclusive, normalised per axis).
    """
    if getattr(args, "zoom", None):
        xa, ya, za, xb, yb, zb = args.zoom
        xs = sorted((int(round(xa)), int(round(xb))))
        ys = sorted((int(round(ya)), int(round(yb))))
        zs = sorted((int(round(za)), int(round(zb))))
        return (xs[0], ys[0], zs[0], xs[1], ys[1], zs[1])
    if getattr(args, "focus", None) is not None:
        half = (float(args.span) if args.span else 8.0) / 2.0
        lo = [int(math.floor(c - half)) for c in args.focus]
        hi = [int(math.ceil(c + half)) - 1 for c in args.focus]
        return (lo[0], lo[1], lo[2], hi[0], hi[1], hi[2])
    return None


def _zoom_frame(args, box, cam):
    """-> (center, span) — render()'s explicit clip box, framing `box`.

    The region's projected bbox plus a little air, in the camera's own units and
    with no divide (`ortho_uv`), so the framing is a property of the region and
    the scale, not of where the viewer stands. This is a framing change only: the
    scene is not cut, so cells around the region still occlude it exactly as they
    do in the world — a detail view, not a different verdict.
    """
    x0, y0, z0, x1, y1, z1 = box
    us, vs = [], []
    for x in (x0, x1 + 1):
        for y in (y0, y1 + 1):
            for z in (z0, z1 + 1):
                u, v = cam.ortho_uv((x, y, z))
                us.append(u)
                vs.append(v)
    center = ((x0 + x1 + 1) / 2.0, (y0 + y1 + 1) / 2.0, (z0 + z1 + 1) / 2.0)
    return center, max(max(us) - min(us), max(vs) - min(vs)) * 1.05 + 0.5


def _edges_on(args, yaw: str) -> bool:
    """Resolve `--edges auto|on|off` for one yaw.

    auto = on for a material volume read and for review (its rim is the design
    marker), off for the verdict/state diagrams (those are flat by design) and
    off in plan view, where a cube's top face already tiles into a legible grid
    and a rim per cell would just stripe it. Review forces it on even when
    `--edges off` is given, because the rim is what marks the design; the CLI
    warns that it overrode the request.
    """
    if args.paint == "review":
        # the accent rim is review's design marker, not an edge finish: it is
        # forced on even when --edges off asks otherwise (with a warning)
        return True
    if args.edges == "on":
        return True
    if args.edges == "off":
        return False
    return args.paint == "material" and yaw != "plan"


def _level_meta(args, anchor) -> dict:
    """-> the JSON's only/slice rows: design y and its world y (None if no site).

    `--only`/`--slice` take design coordinates, while the caption's free camera
    and the world box are world coordinates; a bare y is therefore ambiguous and
    the sidecar says both.
    """
    def row(value):
        if value is None:
            return None
        return {"design": value,
                "world": (anchor[1] + value if anchor else None)}

    return {"only": row(getattr(args, "only_", None)),
            "slice": row(getattr(args, "slice_", None))}


def _level_world_text(design_y, anchor) -> str:
    """-> `world y=N`, or `world = design` when the design has no site."""
    return f"world y={anchor[1] + design_y}" if anchor else "world = design"


def _view(args, zoom=None, anchor=None) -> str:
    """How this render is cut up (PRD §5.3), for the caption."""
    bits = []
    if zoom:
        x0, y0, z0, x1, y1, z1 = zoom
        bits.append(f"zoom cells {x0},{y0},{z0}..{x1},{y1},{z1} "
                    f"({x1 - x0 + 1}x{y1 - y0 + 1}x{z1 - z0 + 1}), framed at "
                    f"{args.px_per_block:g} px/block and not clipped — cells outside "
                    f"the box still occlude it")
    if args.levels:
        bits.append("contact sheet, one plan tile per level")
    if args.only_ is not None:
        bits.append(f"single level design y={args.only_} "
                    f"({_level_world_text(args.only_, anchor)}), level below ghosted")
    if args.slice_ is not None:
        bits.append(f"clipped above design y={args.slice_} "
                    f"({_level_world_text(args.slice_, anchor)})")
    if args.center:
        bits.append(f"centred on {tuple(args.center)}, span {args.span}")
    return "; ".join(bits) or "whole design"


def _vec(t) -> str:
    """-> `(x, y, z)` for a coordinate triple, short enough for a caption."""
    return "(" + ", ".join(f"{float(v):g}" for v in t) + ")"


def _camera_notes(meta) -> list:
    """-> what the free camera did that the picture alone would not say.

    An eye standing inside a solid cell (that cell is not drawn) and a frame that
    clips geometry near the eye are both real, both invisible in the PNG, and
    both the kind of thing this tool never leaves unsaid.
    """
    notes = []
    if meta.get("eye_cell"):
        notes.append(f"the eye stands inside the solid cell "
                     f"{tuple(meta['eye_cell'])}: that cell is not drawn")
    if meta.get("frame_clipped"):
        notes.append("the frame clips geometry near the eye — a free camera's "
                     "frame is a window the size of the scene, not a fit")
    return notes


def _face_hole_notes(cells) -> list:
    """-> what this render did about a model that fills its cell but omits a face.

    The model has no face there, and no state-driven part of its blockstate
    supplies one (`minecraft:chiseled_bookshelf`'s front is supplied by six
    `_slot_*` parts, so it is closed whenever those apply), so the render sees
    through it. The honest answer is to say so and name the cells in render.json,
    not to invent geometry or a texture for a face the model does not have.
    """
    holes = [c for c in cells if c.get("missing_faces")]
    if not holes:
        return []
    names = sorted({c["state"].split("[")[0].split(":")[-1].replace("_", " ")
                    for c in holes})
    sides = sorted({d for c in holes for d in c["missing_faces"]})
    return [f"{len(holes)} cells ({', '.join(names)}) draw no face on their "
            f"{'/'.join(sides)} side and no state-driven part supplies one, so this "
            f"render sees through — cell by cell in render.json"]


def _caption(label, sc, args, counts, site_label, anchor, n_sources, yaw,
             edges: str = "off", zoom=None, notes=(), title=None):
    """The caption strip text: file, extent vs declared box, offset, camera, ss,
    edges, and every approximation this render made (PRD §5.1 annotations, G6 no
    silent lies). `title` replaces the default first clause — a composite says
    which panels it drew instead of pretending to be a single view."""
    (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
    dims = (bx1 - bx0 + 1, by1 - by0 + 1, bz1 - bz0 + 1)
    if sc.box:
        (ox0, oy0, oz0), (ox1, oy1, oz1) = sc.box
        extent = (f"extent {dims[0]}x{dims[1]}x{dims[2]} within the "
                  f"{ox1 - ox0 + 1}x{oy1 - oy0 + 1}x{oz1 - oz0 + 1} box")
    else:
        extent = f"extent {dims[0]}x{dims[1]}x{dims[2]}"
    approx = " ".join(f"{k}={counts[k]}" for k in verdict_mod.SUMMARY_KINDS)
    # the diff view mutes nothing, so its ghost clause is not the flag's value
    ghost = args.ghost
    if args.paint == "diff":
        ghost = "n/a (diff draws every cell opaque)"
    elif args.paint == "review":
        ghost = "n/a (review draws the world opaque)"
    elif args.paint in ("walk", "revision"):
        ghost = f"n/a ({args.paint} draws every cell opaque)"
    if args.eye is not None:
        # world coordinates, as given; the design's own frame is world − offset
        camera = (f"camera perspective eye={_vec(args.eye)} look={_vec(args.look)} "
                  f"fov={args.fov:g} px_per_block={args.px_per_block:g} ss={args.ss} "
                  f"scale={args.scale:g} paint={args.paint} ghost={ghost} "
                  f"edges={edges}")
    else:
        camera = (f"camera ortho yaw={yaw} px_per_block={args.px_per_block:g} "
                  f"ss={args.ss} scale={args.scale:g} pitch={args.pitch} "
                  f"paint={args.paint} ghost={ghost} edges={edges}")
    bits = [
        title or f"vision build — {label}",
        extent,
        f"design {bx0},{by0},{bz0}..{bx1},{by1},{bz1}",
        f"offset {anchor if anchor else 'none'}",
        camera,
        f"view {_view(args, zoom, anchor)}",
    ]
    if args.eye is not None and getattr(args, "eye_space", "world") == "design":
        bits.append(f"--eye-space design: given as eye={_vec(args.eye_given)} "
                    f"look={_vec(args.look_given)} in design coordinates")
    if args.eye is not None:
        frame = (f" (world = design + {tuple(anchor)})" if anchor else
                 " (no site given: the design stands at its own coordinates — "
                 "pass --site/--site-snapshot/--script to place it in the world)")
        bits.append(
            f"free camera: eye and look are world coordinates{frame}; the frame is "
            f"the scene's silhouette at {args.px_per_block:g} px/block and --fov is "
            f"its angular height, so doubling the eye distance shrinks the painted "
            f"area ~4x")
    if args.paint == "diff" and all(k in counts for k in verdict_mod.DIFF_KINDS):
        # the clause states the four categories only when the payload carries
        # them: a caption must not print a zero counts never stored
        bits.append("diff " + " ".join(f"{k}={counts[k]}"
                                       for k in verdict_mod.DIFF_KINDS))
    for note in notes:
        bits.append(note)
    bits += [
        f"site {site_label}",
        f"approximations: {approx}",
        "cells with no model of their own are drawn as a labelled stand-in, "
        "never guessed",
        f"tint fixed plains (P2 deferral), no CTM; {n_sources} asset sources",
    ]
    return " | ".join(bits)


# ------------------------------------------------------------------- parser

def _level(text) -> int:
    """A level number, in either spelling: `9` or the PRD's `y=9`."""
    t = str(text).strip().lower()
    return int(t[2:] if t.startswith("y=") else t)


def _xyz(text):
    parts = [float(v) for v in str(text).split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("expected x,y,z")
    return tuple(parts)


def _box6(text):
    """A cell box: `x0,y0,z0,x1,y1,z1` (inclusive corners)."""
    parts = [float(v) for v in str(text).split(",")]
    if len(parts) != 6:
        raise argparse.ArgumentTypeError("expected x0,y0,z0,x1,y1,z1")
    return tuple(parts)


def _add_source(p):
    """The four design inputs (PRD §5.4) — exactly one is required."""
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--schem", metavar="F", help="a .schem (Sponge v2) file")
    src.add_argument("--nbt", metavar="F", help="a vanilla structure .nbt file")
    src.add_argument("--script", metavar="M.py[:func]",
                     help="a build script; its own constants say where it goes")
    src.add_argument("--module", metavar="M.py[:func]", help="alias of --script")


def _add_site(p):
    """Where the design sits and what it is judged against (PRD §5.2)."""
    grp = p.add_mutually_exclusive_group()
    grp.add_argument("--site", nargs=4, metavar=("REGION_DIR", "X", "Y", "Z"),
                     help="site anchor: world position of design (0,0,0)")
    grp.add_argument("--site-snapshot", dest="site_snapshot", metavar="JSON",
                     help="frozen room snapshot (origin/box/cells, world coords)")
    p.add_argument("--write-site-snapshot", dest="write_site_snapshot", metavar="JSON",
                   help="freeze the live site read (module REGION_DIR or --site) "
                        "to JSON, in the shape --site-snapshot reads")
    p.add_argument("--site-type", choices=("origin",), default="origin")


def _add_eye_look(p):
    """The free camera's two world-space points.

    `cells` takes them too though it writes no image: the coordinate-space guard is
    about the flags, and the field report hit the mistake before the render existed.
    """
    p.add_argument("--eye", type=_xyz, default=None, metavar="x,y,z",
                   help="free perspective camera: where to stand, in world "
                        "coordinates (the frame --site's X Y Z are in; floats "
                        "allowed, so you can stand between blocks)")
    p.add_argument("--look", type=_xyz, default=None, metavar="x,y,z",
                   help="free perspective camera: the point to aim at, in world "
                        "coordinates (with --eye)")
    p.add_argument("--eye-space", choices=("world", "design"), default="world",
                   help="the frame --eye/--look are given in: world (default) or "
                        "design, the frame --zoom/--only/--focus use "
                        "(world = design + anchor)")


def _add_render(p):
    """Paint, camera and view flags (PRD §5.1, §5.3, §5.4)."""
    p.add_argument("--paint", choices=("material", "verdict", "state", "diff",
                                       "review", "walk", "revision"),
                   default="material",
                   help="material = the game's own textures (default); verdict = "
                        "one flat colour per verdict kind; state = one flat colour "
                        "per state string; diff = the design against the world in "
                        "four opaque categories (match/differs/missing/extra); "
                        "review = a fit-out inside the finished building: the "
                        "world opaque, dim and desaturated, the design in its "
                        "own textures with an accent rim that is always drawn "
                        "(it overrides --edges off, with a warning); walk = each "
                        "standing spot's floor by reachable/unreachable/trapped/"
                        "dark (implies --walk); revision = the design against "
                        "--against (unchanged/changed/added/removed; the default "
                        "paint when --against is given)")
    p.add_argument("--grid", type=int, default=0, metavar="N",
                   help="label coordinates every N blocks (grown when labels "
                        "would collide) in a margin around each orthographic "
                        "view, in world coordinates when the design has a site; "
                        "meta.grid holds the exact design->pixel map")
    p.add_argument("--ghost", choices=("existing", "off"), default="existing",
                   help="draw the site's blocks behind the design, or not")
    p.add_argument("--compare", choices=tuple(COMPARE_PANELS), default=None,
                   metavar="world|design|diff|all",
                   help="one composite PNG of 2 or 3 panels — the world as it "
                        "stands, the design, and the four-category diff — sharing "
                        "one camera and one scale, with their rectangles in "
                        "meta.panels")
    p.add_argument("--edges", choices=("auto", "on", "off"), default="auto",
                   help="darken each face's own 1-px outline so a mass of "
                        "same-material blocks reads as separate volumes "
                        "(auto: on for material and review, off for verdict/"
                        "state and plan; review forces it on even if off is "
                        "given, and warns)")
    p.add_argument("--arrows", action="store_true", help="annotate facing/axis cells")
    p.add_argument("--only", dest="only_", type=_level, default=None, metavar="y=N",
                   help="one storey: design level y=N with the level below "
                        "ghosted; warns when the design has no cell there; not "
                        "with --levels or --slice")
    p.add_argument("--slice", dest="slice_", type=_level, default=None, metavar="y=N",
                   help="clip everything above design y=N (see inside a room); "
                        "warns when it clips every design cell or nothing; not "
                        "with --levels or --only")
    p.add_argument("--yaw", choices=raster.YAW_PRESETS + ("all",), default="NE",
                   help="camera yaw; 'all' writes NE, NW, SE and SW")
    p.add_argument("--pitch", type=float, default=None,
                   help="camera elevation in degrees (default: isometric 35.264)")
    _add_eye_look(p)
    p.add_argument("--fov", type=float, default=70.0, metavar="DEG",
                   help="free camera: the frame's vertical field of view — the "
                        "lens (default 70; narrow is a long lens)")
    p.add_argument("--scale", type=float, default=1.0, help="px per block multiplier")
    p.add_argument("--px-per-block", dest="px_per_block", type=float, default=None,
                   help="px per block (default 16; a cube's side face is then 8 px)")
    p.add_argument("--center", type=_xyz, default=None, metavar="x,y,z",
                   help="clip-box centre in design coordinates")
    _add_detail(p)
    p.add_argument("--ss", type=int, choices=(1, 2, 4), default=None,
                   help="supersample then downscale (default 2: every edge is "
                        "antialiased)")


def _add_detail(p):
    """The design-space detail box (`--zoom`, or `--focus` + `--span`).

    `cells` takes them too: the free camera's detail-frame guard is about the
    flags, and the field report hit the mistake before any image was produced.
    """
    p.add_argument("--span", type=float, default=None,
                   help="clip box width in blocks (with --center), or the width "
                        "of a --focus detail box")
    p.add_argument("--zoom", type=_box6, default=None,
                   metavar="x0,y0,z0,x1,y1,z1",
                   help="detail view of that cell box (inclusive), framed at a "
                        "higher px/block; the scene is framed, not clipped")
    p.add_argument("--focus", type=_xyz, default=None, metavar="x,y,z",
                   help="detail view centred on a cell (with --span, default 8)")


def _add_checks_flags(p):
    """The playability checks and the revision diff (`build` and `cells`)."""
    p.add_argument("--walk", action="store_true",
                   help="walkability over the world after the paste: standing "
                        "spots the entrance cannot reach, pockets you cannot "
                        "leave, and covered spots dark enough for monsters to "
                        "spawn (render.json `walk`, approximations listed there)")
    p.add_argument("--walk-from", dest="walk_from", type=_xyz, default=None,
                   metavar="x,y,z",
                   help="the entrance, as a design cell a player stands in "
                        "(default: the ground ring around the design)")
    p.add_argument("--against", default=None,
                   metavar="F.schem|F.nbt|M.py[:func]|git:REV:M.py[:func]",
                   help="an earlier revision of this design: what changed, cell "
                        "by cell, and which findings the edit introduced or "
                        "cleared (render.json `revision`)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vision", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("terrain", help="hypsometric + hillshaded heightmap of a save box")
    t.add_argument("region_dir")
    t.add_argument("x0", type=int); t.add_argument("x1", type=int)
    t.add_argument("z0", type=int); t.add_argument("z1", type=int)
    t.add_argument("--y-min", dest="y_min", type=int, default=None)
    t.add_argument("--y-max", dest="y_max", type=int, default=None)
    t.add_argument("--json", default=None)
    t.add_argument("--out", default=None)
    t.set_defaults(fn=cmd_terrain)

    b = sub.add_parser("build", help="render a design")
    _add_source(b); _add_site(b); _add_render(b); _add_checks_flags(b)
    b.add_argument("--levels", action="store_true",
                   help="one plan tile per level, tiled into one PNG; --zoom/"
                        "--focus select the levels it draws (and exclude --only/"
                        "--slice)")
    b.add_argument("--json", default=None,
                   help="render sidecar: counts and per-cell verdicts plus meta "
                        "(warnings, legend, only/slice design+world y, "
                        "painted_px/painted_fraction/empty_frame, and the "
                        "renders/outputs ledger of every written PNG)")
    b.add_argument("--out", default=None)
    b.set_defaults(fn=cmd_build)

    c = sub.add_parser("cells", help="the verdict table, no image")
    _add_source(c); _add_site(c); _add_eye_look(c); _add_detail(c)
    _add_checks_flags(c)
    c.add_argument("--json", default=None)
    c.set_defaults(fn=cmd_cells)

    args = ap.parse_args(argv)
    if getattr(args, "site", None):
        d, x, y, z = args.site
        args.site = (d, int(x), int(y), int(z))
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
