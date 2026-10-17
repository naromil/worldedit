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
    blocks, names = None, None
    _here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(_here)
    for p in (parent, _here):
        if p not in sys.path:
            sys.path.insert(0, p)
    import worldscan
    blocks, _names = worldscan.read_box(args.region_dir, x0, x1, z0, z1, y0, y1)
    blocks = {(x - x0, y, z - z0): s for (x, y, z), s in blocks.items()}
    img = terrain.render_png(blocks, (x1 - x0 + 1, z1 - z0 + 1))
    out = args.out or _auto_out("out", "terrain", "plan")
    img.save(out)
    print(out)
    return 0


# ------------------------------------------------------------------- build

def _load_design(args, stack):
    if args.schem:
        return scene_mod.from_schem(args.schem, stack), os.path.basename(args.schem)
    if args.nbt:
        return scene_mod.from_nbt(args.nbt, stack), os.path.basename(args.nbt)
    if args.module:
        stem, _, func = args.module.partition(":")
        path = stem if stem.endswith(".py") else None
        if path:
            return scene_mod.from_script(path, func or "build", stack), os.path.basename(stem)
        raise SystemExit(f"--module needs a file path: {args.module}")
    raise SystemExit("one of --schem/--nbt/--module is required")


def cmd_build(args) -> int:
    stack = _stack()
    sc, label = _load_design(args, stack)
    yaw = args.yaw
    if args.site:
        region_dir, sx0, sy0, sz0 = args.site
        # site box = design bounds shifted by the anchor
        (bx0, by0, bz0), (bx1, by1, bz1) = sc.bounds()
        existing_sc = scene_mod.from_world(region_dir, (sx0 + bx0, sx0 + bx1,
                                                        sz0 + bz0, sz0 + bz1,
                                                        sy0 + by0, sy0 + by1), stack)
        # from_world shifts (x,z) to 0-based; re-map into design space. Note y is
        # still world-space: design y by0 == world sy0+by0, so shift down.
        existing = {(x + bx0, y - sy0, z + bz0): s
                    for (x, y, z), s in existing_sc.blocks.items()}
        base_sc = scene_mod.Scene(existing, stack)
        composite = scene_mod.overlay(sc, base_sc, base=(0, 0, 0))
        by0 = sc.bounds()[0][1]
        flagged = verdict_mod.verdicts(sc.blocks, existing, stack=stack, base_y=by0)
    else:
        composite = sc
        by0 = sc.bounds()[0][1]
        flagged = verdict_mod.verdicts(sc.blocks, {}, stack=stack, base_y=by0) \
            if args.paint in ("verdict",) else {}

    img, meta = raster.render(
        composite, raster.Camera(yaw=yaw, px_per_block=args.px_per_block),
        paint=args.paint, ss=args.ss, scale=args.scale,
        only_y=args.only_, arrows=args.arrows,
        verdicts=flagged if args.paint == "verdict" else None)
    out = args.out or _auto_out("out", os.path.splitext(label)[0], yaw)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)

    if args.json:
        payload = verdict_mod.render_json(sc.blocks, {}, flagged,
                                          {"label": label, **meta}, stack=stack)
        if args.site:
            existing_states = existing
            payload["counts"]["existing_cells"] = len(existing_states)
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
    print(out)
    return 0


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
    t.add_argument("--out", default=None)
    t.set_defaults(fn=cmd_terrain)

    b = sub.add_parser("build", help="render a design")
    src = b.add_mutually_exclusive_group(required=True)
    src.add_argument("--schem")
    src.add_argument("--nbt")
    src.add_argument("--module")
    b.add_argument("--site", nargs=4, metavar=("REGION_DIR", "X", "Y", "Z"),
                   help="existing-world scene to composite + verdict against")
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
