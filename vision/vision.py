"""vision.py — the read-only pre-flight renderer CLI.

    vision terrain <region_dir> <x0> <x1> <z0> <z1> [--y-min N --y-max N] [--out p.png]
    vision build   (--schem F | --nbt F | --script M | --module M:build)
                   [--site <region_dir> <x0> <y0> <z0>] [--paint material|verdict|state]
                   [--ghost] [--arrows] [--only y=N] [--yaw NE|NW|SE|SW|plan]
                   [--ss 1|2|4] [--scale F] [--json out/render.json] [--out out/x.png]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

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
        sc, mod = scene_mod.load_script(stem, func or "build", stack)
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

    Format: {"origin": [X0,Y0,Z0], "box": [W,H,L], "cells": {"x,y,z": state}} with
    the cells in WORLD coordinates. design = world - origin, the same mapping the
    build scripts use, so the snapshot is read, never re-derived from the live save.
    """
    with open(path) as fh:
        doc = json.load(fh)
    anchor = tuple(doc["origin"])
    box = tuple(doc.get("box") or ())
    cells = {}
    for key, state in doc["cells"].items():
        x, y, z = (int(v) for v in key.split(","))
        cells[(x - anchor[0], y - anchor[1], z - anchor[2])] = state
    return anchor, box, cells


def cmd_build(args) -> int:
    stack = _stack()
    sc, label, mod = _load_design(args, stack)
    yaw = args.yaw
    (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
    anchor, existing, site_label = None, {}, "none"
    if args.site_snapshot:
        anchor, snap_box, existing = _load_snapshot(args.site_snapshot)
        site_label = (f"frozen snapshot {args.site_snapshot} @ {anchor}"
                      + (f" box {snap_box}" if snap_box else ""))
        outside = [c for c in sc.blocks
                   if snap_box and not (0 <= c[0] < snap_box[0]
                                        and 0 <= c[1] < snap_box[1]
                                        and 0 <= c[2] < snap_box[2])]
        if outside:
            print(f"warning: {len(outside)} design cells fall outside the frozen "
                  f"snapshot box {snap_box}; they are judged with no world state")
    elif args.site:
        region_dir, sx0, sy0, sz0 = args.site
        anchor = (sx0, sy0, sz0)
        # site box = design bounds shifted by the anchor
        existing = _read_site(region_dir, anchor,
                              (sx0 + bx0, sx0 + bx1, sz0 + bz0, sz0 + bz1,
                               sy0 + by0, sy0 + by1), stack)
        site_label = f"live world {region_dir} @ {anchor}"
    elif mod is not None:
        found = _module_site(mod, sc)
        if found:
            region_dir, anchor, box = found
            existing = _read_site(region_dir, anchor, box, stack)
            site_label = f"module site {region_dir} @ {anchor}"
    if existing:
        base_sc = scene_mod.Scene(existing, stack)
        composite = scene_mod.overlay(sc, base_sc, base=(0, 0, 0))
    else:
        composite = sc
    compare = bool(existing)
    flagged = verdict_mod.verdicts(sc.blocks, existing, stack=stack, base_y=by0,
                                   compare=compare)

    img, meta = raster.render(
        composite, raster.Camera(yaw=yaw, px_per_block=args.px_per_block),
        paint=args.paint, ss=args.ss, scale=args.scale,
        only_y=args.only_, arrows=args.arrows,
        verdicts=flagged if args.paint == "verdict" else None)
    payload = verdict_mod.render_json(sc.blocks, existing, flagged, meta, stack=stack,
                                      compare=compare, existing_drawn=len(composite.ghost))
    legend_key = {}
    if args.paint == "verdict":
        seen = {c["kind"] for c in payload["cells"]}
        legend_key = {k: v for k, v in raster.legend().items() if k in seen}
    caption = _caption(label, sc, args, payload["counts"], site_label, anchor,
                       len(stack.source_names))
    if caption or legend_key:
        img = raster.annotate(img, caption, legend_key)
    meta.update({"label": label, "caption": caption, "legend": legend_key,
                 "w": img.width, "h": img.height,
                 "asset_sources": stack.source_names})
    payload["meta"] = meta
    out = args.out or _auto_out("out", os.path.splitext(label)[0], yaw)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)

    if args.json:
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
    print(f"site: {site_label}, {len(existing)} existing cells")
    print("approximations: "
          + ", ".join(f"{k}={payload['counts'].get(k, 0)}" for k in
                      ("placeholder", "unrenderable", "faceless", "unresolved",
                       "state_mismatch", "collide", "unsupported")))
    print(out)
    return 0


def _caption(label, sc, args, counts, site_label, anchor, n_sources):
    """The caption strip text: file, dims, offset, camera, ss, and every
    approximation this render made (PRD §5.1 annotations, G6 no silent lies)."""
    (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
    dims = (bx1 - bx0 + 1, by1 - by0 + 1, bz1 - bz0 + 1)
    return " | ".join([
        f"vision build — {label}",
        f"dims {dims[0]}x{dims[1]}x{dims[2]}, design bounds "
        f"{bx0},{by0},{bz0}..{bx1},{by1},{bz1}",
        f"design->world offset {anchor if anchor else 'none'}",
        f"camera orthographic yaw={args.yaw} px_per_block={args.px_per_block:g} "
        f"scale={args.scale:g} ss={args.ss} paint={args.paint}",
        f"site {site_label}",
        "approximations: "
        + ", ".join(f"{k}={counts.get(k, 0)}" for k in
                    ("placeholder", "unrenderable", "faceless", "unresolved",
                     "state_mismatch", "collide", "unsupported")),
        "tinted faces use the fixed plains biome colour (P2 deferral); connected "
        "textures (CTM) are not emulated — every texture is sampled per face from "
        f"{n_sources} asset sources",
    ])


# ------------------------------------------------------------------- parser

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="vision", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("terrain", help="shaded heightmap + materials of a save box")
    t.add_argument("region_dir")
    t.add_argument("x0", type=int); t.add_argument("x1", type=int)
    t.add_argument("z0", type=int); t.add_argument("z1", type=int)
    t.add_argument("--y-min", dest="y_min", type=int, default=None)
    t.add_argument("--y-max", dest="y_max", type=int, default=None)
    t.add_argument("--json", default=None)
    t.add_argument("--out", default=None)
    t.set_defaults(fn=cmd_terrain)

    b = sub.add_parser("build", help="render a design")
    src = b.add_mutually_exclusive_group(required=True)
    src.add_argument("--schem")
    src.add_argument("--nbt")
    src.add_argument("--script", help="a build script: its own constants say where it goes")
    src.add_argument("--module", help="alias of --script, as 'path.py[:function]'")
    site_grp = b.add_mutually_exclusive_group()
    site_grp.add_argument("--site", nargs=4, metavar=("REGION_DIR", "X", "Y", "Z"),
                          help="existing-world scene to composite + verdict against")
    site_grp.add_argument("--site-snapshot", dest="site_snapshot", default=None,
                          metavar="JSON",
                          help="frozen room snapshot (origin/box/cells, world coords)")
    b.add_argument("--site-type", choices=("origin",), default="origin")
    b.add_argument("--paint", choices=("material", "verdict", "state"), default="material")
    b.add_argument("--arrows", action="store_true", help="annotate facing/axis cells")
    b.add_argument("--only", dest="only_", type=int, default=None,
                   help="single level y=N (level below ghosts)")
    b.add_argument("--yaw", choices=raster.YAW_PRESETS, default="NE")
    b.add_argument("--ss", type=int, choices=(1, 2, 4), default=1)
    b.add_argument("--scale", type=float, default=1.0)
    b.add_argument("--px-per-block", dest="px_per_block", type=float, default=12.0)
    b.add_argument("--json", default=None)
    b.add_argument("--out", default=None)
    b.set_defaults(fn=cmd_build)

    def _coerce_site(ns):
        if getattr(ns, "site", None):
            d, x, y, z = ns.site
            ns.site = (d, int(x), int(y), int(z))
    args = ap.parse_args(argv)
    _coerce_site(args)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
