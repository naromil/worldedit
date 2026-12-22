#!/usr/bin/env python3
"""qcfilm.py — render a QC building and its construction, one QC at a time, in Blender.

    python3 blender/qcfilm.py qc_brickworks                      # a name in the schematics folder
    python3 blender/qcfilm.py path/to/x.schem --quality final --time dusk
    python3 blender/qcfilm.py builds/qc_quartier.py --func build
    python3 blender/qcfilm.py x --dry-run                        # the split and the cost, no render

Output, in out/qcfilm/<name>/: hero.png, contact.png, build.mp4, frames/, bundle/, report.json.
Re-running reuses finished frames; change a look setting and it renders into a new frames folder.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT, os.path.join(ROOT, "vision")]

import qcmesh                                                       # noqa: E402
import qcsplit                                                      # noqa: E402
import assets                                                       # noqa: E402
import scene as vscene                                              # noqa: E402

QUALITY = {  # resolution, samples per step frame, hero samples, noise threshold, anim frames
    "draft": dict(res=(960, 540), samples=48, hero=128, noise=0.05, step_frames=1),
    "good":  dict(res=(1600, 900), samples=128, hero=512, noise=0.02, step_frames=1),
    "final": dict(res=(1920, 1080), samples=256, hero=1024, noise=0.01, step_frames=8),
}
YAW_AZIMUTH = {"SE": 45, "SW": 135, "NW": 225, "NE": 315}   # Blender degrees, camera from +x/-y = SE
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:structure_void"}


def schem_dir():
    return os.path.join(assets.find_mc_dir(), "config", "worldedit", "schematics")


_QCPLANS = {}


def load_qcplan(path):
    """A `.qcplan.json` (qckit's or QCCore's *Export plan file*) as a built qckit Plan, once per
    path: qcsemantic reads the same plan for its owners.  Prints what the file could not carry."""
    path = os.path.abspath(path)
    if path not in _QCPLANS:
        q = os.path.join(ROOT, "quarterchunk")
        if q not in sys.path:
            sys.path.insert(0, q)
        from qckit import qcplan
        with open(path) as f:
            d = json.load(f)
        plan = qcplan.from_qcplan(d).build()
        for line in d.get("unsupported", []):
            print(f"  qcplan: not in the file, so not filmed: {line}")
        for line in plan.problems[:8]:
            print(f"  qcplan: problem: {line}")
        _QCPLANS[path] = plan
    return _QCPLANS[path]


def load_blocks(source, func):
    """-> (name, {pos: state}) from a schematic name, .schem, .nbt or build script."""
    stack = assets.Stack.from_instance()
    path = source
    if not os.path.exists(path):
        candidate = os.path.join(schem_dir(), source if source.endswith(".schem") else source + ".schem")
        if not os.path.exists(candidate):
            sys.exit(f"qcfilm: no file {source!r} and no {candidate!r}")
        path = candidate
    stem = os.path.splitext(os.path.basename(path))[0]
    if path.endswith(".qcplan.json"):             # a plan file, e.g. a lot designed in QCCore (#162)
        stem = os.path.basename(path)[:-len(".qcplan.json")]
        plan = load_qcplan(path)
        sc = vscene.Scene(plan.schem_build().blocks, stack, label=stem)
    elif path.endswith(".py"):
        sc = vscene.from_script(path, func, stack)
    elif path.endswith(".nbt"):
        sc = vscene.from_nbt(path, stack)
    elif path.endswith(".schem"):
        sc = vscene.from_schem(path, stack)
    else:
        sys.exit(f"qcfilm: cannot read {path!r}: use .schem, .nbt, .qcplan.json or a build script .py")
    blocks = {p: s for p, s in sc.blocks.items() if s.split("[")[0] not in AIR}
    return stem, blocks, stack


def to_blender(p):
    return (float(p[0]), float(-p[2]), float(p[1]))


def unit_boxes(split):
    """Each unit's cage in Blender coordinates: its 9x9x9 cell, or its blocks if it spills out."""
    lat = split.lattice
    boxes = []
    for u in split.units:
        cells = u.cells or (u.cell,)              # two units landing together share one cage
        lo = [lat[i] + min(c[i] for c in cells) * qcsplit.PITCH for i in range(3)]
        hi = [lat[i] + (max(c[i] for c in cells) + 1) * qcsplit.PITCH + 1 for i in range(3)]
        if u.kind == "road":
            hi[1] = lo[1] + 1
        elif u.kind == "misc":
            ys = [p[1] for p in u.blocks]
            lo[1], hi[1] = min(ys), max(ys) + 1
        # Minecraft z runs south, Blender y north, so z's hi becomes y's lo
        boxes.append(((lo[0], -hi[2], lo[1]), (hi[0], -lo[2], hi[1])))
    return boxes


def fit_camera(points, azimuth_deg, pitch_deg, lens, aspect, margin=1.08):
    """-> (eye, target, radius): the nearest camera on this view that frames these points.

    Fits the blocks themselves, not their bounding box, and centres their image in the frame:
    a long low quarter otherwise leaves a third of the picture empty.
    """
    pts = np.asarray(points, float)
    az, pi_ = math.radians(azimuth_deg), math.radians(pitch_deg)
    back = np.array([math.cos(pi_) * math.cos(az), -math.cos(pi_) * math.sin(az), math.sin(pi_)])
    right = np.cross(-back, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, -back)
    half_w = 18.0 / lens
    half_h = half_w / aspect
    target = (pts.min(axis=0) + pts.max(axis=0)) / 2
    radius = 1.0
    for _ in range(12):                       # perspective couples centre and distance: iterate
        d = pts - target
        depth = radius - d @ back             # distance along the view from the eye
        depth = np.maximum(depth, 1e-3)
        u, v = (d @ right) / depth, (d @ up) / depth
        umid, vmid = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
        target = target + right * umid * radius + up * vmid * radius
        d = pts - target
        need = np.maximum(np.abs(d @ right) * margin / half_w, np.abs(d @ up) * margin / half_h)
        radius = float((need + d @ back).max())
    return (target + back * radius).tolist(), target.tolist(), radius


def build_plan(split, boxes, args, q, frames_dir):
    """Every frame of the film as data. Blender only executes this."""
    all_blocks = [p for u in split.units for p in u.blocks]
    b = np.asarray([to_blender(p) for p in all_blocks])
    # the eight corners of each block would be exact; its min and max corner are close enough
    hull = np.concatenate([b + (0, -1, 0), b + (1, 0, 1)])
    span_z = hull[:, 2].max() - hull[:, 2].min()
    w, h = q["res"]
    az = YAW_AZIMUTH[args.yaw]
    eye, look, radius = fit_camera(hull, az, args.pitch, args.lens, w / h)
    drop = max(9.0, span_z * 0.35)
    frames, timeline = [], []
    n = len(split.units)
    steps = range(n) if not args.only_steps else _pick_steps(args.only_steps, n)
    step_frames = args.step_frames or q["step_frames"]
    for s in steps:
        visible = list(range(s + 1))
        for f in range(step_frames):
            p = (f + 1) / step_frames
            offset = drop * (1 - p) ** 3
            path = os.path.join(frames_dir, f"s{s:04d}_{f:02d}.png")
            frames.append(dict(path=path, visible=visible, moving=s, drop=offset,
                               cage=None if args.no_cage else s, eye=eye, look=look,
                               samples=args.samples or q["samples"]))
            timeline.append(dict(path=path, step=s, settled=f == step_frames - 1))
    hero = os.path.join(frames_dir, "hero.png")
    frames.append(dict(path=hero, visible=list(range(n)), moving=None, drop=0, cage=None, eye=eye,
                       look=look, samples=args.hero_samples or q["hero"]))
    orbit = []
    t = np.asarray(look)
    for i in range(args.turntable):
        a = math.radians(az + 360.0 * (i + 1) / args.turntable)
        e0 = np.asarray(eye) - t
        r_xy = math.hypot(e0[0], e0[1])
        pos = [float(t[0] + r_xy * math.cos(a)), float(t[1] - r_xy * math.sin(a)), float(eye[2])]
        path = os.path.join(frames_dir, f"t{i:04d}.png")
        frames.append(dict(path=path, visible=list(range(n)), moving=None, drop=0, cage=None,
                           eye=pos, look=look, samples=args.samples or q["samples"]))
        orbit.append(path)
    return dict(frames=frames, resolution=[w, h], noise=q["noise"], lens=args.lens,
                time=args.time, lamp=args.lamp, exposure=args.exposure, look="AgX - Medium High Contrast",
                camera_radius=radius,
                camera_azimuth=math.radians(az)), timeline, hero, orbit


def _pick_steps(text, n):
    """'1,5,-1' or 'every:10': a subset of steps (1-based; the last is always useful for review)."""
    if text.startswith("every:"):
        k = int(text.split(":")[1])
        return sorted(set(range(k - 1, n, k)) | {0, n - 1})
    out = set()
    for tok in text.split(","):
        v = int(tok)
        out.add(n + v if v < 0 else v - 1)
    if any(not 0 <= v < n for v in out):
        sys.exit(f"qcfilm: --only-steps {text!r} is outside 1..{n}")
    return sorted(out)


def font(size):
    for f in ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def caption(src, dst, text, progress):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    d = ImageDraw.Draw(im, "RGBA")
    fnt = font(max(14, h // 34))
    pad = h // 60
    box = d.textbbox((0, 0), text, font=fnt)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.rectangle((pad, pad, pad * 3 + tw, pad * 3 + th), fill=(12, 14, 18, 165))
    d.text((pad * 2, pad * 2 - box[1]), text, font=fnt, fill=(240, 243, 248, 255))
    bar = max(3, h // 180)
    d.rectangle((0, h - bar, w, h), fill=(12, 14, 18, 150))
    d.rectangle((0, h - bar, int(w * progress), h), fill=(90, 190, 255, 255))
    im.save(dst, compress_level=1)


def step_text(u, total_blocks, placed, n):
    kind = {"enclosed": "QC", "road": "road", "misc": "roof/yard"}[u.kind]
    return (f"{u.index + 1} / {n}   {kind} · storey {u.storey} · cell {u.cell[0]},{u.cell[1]},{u.cell[2]}"
            f" · +{len(u.blocks)} blocks · {placed:,} / {total_blocks:,}")


def contact_sheet(split, timeline, path, cols=6, max_tiles=24):
    settled = [t for t in timeline if t["settled"] and os.path.exists(t["path"])]
    if not settled:
        return None
    if len(settled) > max_tiles:
        idx = np.linspace(0, len(settled) - 1, max_tiles).round().astype(int)
        settled = [settled[i] for i in idx]
    sample = Image.open(settled[0]["path"])
    tw = 360
    th = int(tw * sample.height / sample.width)
    cols = min(cols, len(settled))
    rows = math.ceil(len(settled) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 24))
    d = ImageDraw.Draw(sheet, "RGBA")
    fnt = font(15)
    for i, t in enumerate(settled):
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(Image.open(t["path"]).convert("RGB").resize((tw, th), Image.LANCZOS), (x, y))
        label = f"{t['step'] + 1} / {len(split.units)}"
        d.rectangle((x, y, x + 10 + d.textlength(label, font=fnt), y + 22), fill=(12, 14, 18, 190))
        d.text((x + 5, y + 3), label, font=fnt, fill=(240, 243, 248))
    sheet.save(path)
    return path


def assemble(split, timeline, hero, orbit, out, fps, hold, end_hold, name):
    """Caption the frames and cut build.mp4. Raw frames stay clean; captions live only here."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("qcfilm: no ffmpeg on PATH, skipping build.mp4")
        return None
    cap = os.path.join(out, "captioned")
    os.makedirs(cap, exist_ok=True)
    total = sum(len(u.blocks) for u in split.units)
    placed_at = {}
    placed = 0
    for u in split.units:
        placed += len(u.blocks)
        placed_at[u.index] = placed
    lines = []
    for i, t in enumerate(timeline):
        if not os.path.exists(t["path"]):
            continue
        u = split.units[t["step"]]
        dst = os.path.join(cap, os.path.basename(t["path"]))
        caption(t["path"], dst, step_text(u, total, placed_at[u.index], len(split.units)),
                placed_at[u.index] / total)
        lines += [f"file '{dst}'", f"duration {hold if t['settled'] else 1 / fps:.4f}"]
    lines += [f"file '{hero}'", f"duration {end_hold:.4f}"]
    for p in orbit:
        if os.path.exists(p):
            lines += [f"file '{p}'", f"duration {1 / fps:.4f}"]
    if orbit and os.path.exists(orbit[-1]):
        lines += [f"file '{orbit[-1]}'"]
    else:
        lines += [f"file '{hero}'"]
    listing = os.path.join(out, "concat.txt")
    with open(listing, "w") as f:
        f.write("\n".join(lines) + "\n")
    mp4 = os.path.join(out, "build.mp4")
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing,
                    "-vf", f"fps={fps},pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264",
                    "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    mp4], check=True)
    shutil.rmtree(cap)      # captioned copies are large and rebuilt from the raw frames on demand
    return mp4


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="schematic name, .schem, .nbt or build script .py")
    ap.add_argument("--func", default="build", help="the build function of a script (default: build)")
    ap.add_argument("--name", help="output folder name (default: the file's stem)")
    ap.add_argument("--lattice", help="a,b,c residues of the unit planes; default: detected")
    ap.add_argument("--order", choices=("building", "storey"), default="building",
                    help="building: roads, then each building bottom-up; storey: whole site storey by storey")
    ap.add_argument("--quality", choices=sorted(QUALITY), default="good")
    ap.add_argument("--time", choices=("golden", "noon", "dusk"), default="golden")
    ap.add_argument("--yaw", choices=sorted(YAW_AZIMUTH), default="SE",
                    help="side the camera stands on (SE shows the south face, where doors are)")
    ap.add_argument("--pitch", type=float, default=26.0, help="camera elevation in degrees")
    ap.add_argument("--lens", type=float, default=50.0, help="lens in mm (36 mm sensor)")
    ap.add_argument("--lamp", type=float, help="emission strength of a level-15 block (default: per --time)")
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--samples", type=int, help="samples per step frame (default: from --quality)")
    ap.add_argument("--hero-samples", type=int)
    ap.add_argument("--step-frames", type=int, help="frames of each unit's drop (1 = stills)")
    ap.add_argument("--hold", type=float, default=0.45, help="seconds each settled step stays on screen")
    ap.add_argument("--end-hold", type=float, default=2.5, help="seconds on the finished building")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--turntable", type=int, default=0, help="frames of a closing orbit (0 = none)")
    ap.add_argument("--no-cage", action="store_true", help="no glowing outline on the unit being placed")
    ap.add_argument("--only-steps", help="render a subset: 1,5,-1 or every:10 (for review)")
    ap.add_argument("--dry-run", action="store_true", help="print the split and the frame count, then stop")
    ap.add_argument("--out", help="output folder (default: out/qcfilm/<name>)")
    args = ap.parse_args(argv)

    stem, blocks, stack = load_blocks(args.source, args.func)
    name = args.name or stem
    out = os.path.abspath(args.out or os.path.join(ROOT, "out", "qcfilm", name))
    q = QUALITY[args.quality]
    lattice = tuple(int(v) for v in args.lattice.split(",")) if args.lattice else None

    split = qcsplit.split(blocks, lattice=lattice, order=args.order, yaw=args.yaw)
    print(f"{name}: {len(blocks):,} blocks, lattice {split.lattice}, "
          f"plane share {split.plane_share}, units {split.counts()} = {len(split.units)} steps")
    if split.counts().get("enclosed", 0) * 3 < len(split.units):
        print("  warning: under a third of the steps are real QC rooms. The build may mix grids or "
              "not be QC; steps are then a coarse cut into 8-block chunks. Try --lattice a,b,c.")

    # the bundle depends only on the blocks and the split
    unit_of = {p: u.index for u in split.units for p in u.blocks}
    baker = qcmesh.Baker(stack)
    arrays, table, standins = qcmesh.bake(blocks, unit_of, baker)
    boxes = unit_boxes(split)
    digest = hashlib.sha1(json.dumps(dict(
        blocks=sorted((list(p), s) for p, s in blocks.items()),
        units=[(u.index, u.cell) for u in split.units]), sort_keys=True).encode()).hexdigest()[:10]
    look = hashlib.sha1(json.dumps(dict(
        digest=digest, res=q["res"], samples=args.samples or q["samples"], hero=args.hero_samples or q["hero"],
        noise=q["noise"], time=args.time, yaw=args.yaw, pitch=args.pitch, lens=args.lens, lamp=args.lamp,
        exposure=args.exposure, cage=not args.no_cage, version=6)).encode()).hexdigest()[:8]
    frames_dir = os.path.join(out, "frames", look)
    plan, timeline, hero, orbit = build_plan(split, boxes, args, q, frames_dir)

    print(f"  {len(arrays['mat']):,} faces, {len(table)} materials, {len(plan['frames'])} frames "
          f"at {plan['resolution'][0]}x{plan['resolution'][1]}")
    for block, info in sorted(standins.items()):
        print(f"  stand-in: {block} x{info['count']}: {info['why']}")
    for tex in sorted(baker.missing_textures):
        print(f"  missing texture: {tex}")
    report = dict(name=name, source=os.path.abspath(args.source) if os.path.exists(args.source) else args.source,
                  blocks=len(blocks), lattice=split.lattice, plane_share=split.plane_share,
                  counts=split.counts(), standins=standins, missing_textures=sorted(baker.missing_textures),
                  order=args.order, frames=len(plan["frames"]), frames_dir=frames_dir,
                  units=[dict(index=u.index, kind=u.kind, storey=u.storey, cell=u.cell, blocks=len(u.blocks))
                         for u in split.units])
    if args.dry_run:
        for u in split.units[:12]:
            print(f"    {step_text(u, len(blocks), 0, len(split.units))}")
        if len(split.units) > 12:
            print(f"    ... {len(split.units) - 12} more")
        return 0

    bundle = os.path.join(out, "bundle")
    if os.path.exists(bundle):
        shutil.rmtree(bundle)
    os.makedirs(bundle)
    table = qcmesh.write_textures(baker, table, os.path.join(bundle, "textures"))
    np.savez(os.path.join(bundle, "geometry.npz"), **arrays)
    ground_z = min(p[1] for p in blocks) - 0.02
    with open(os.path.join(bundle, "scene.json"), "w") as f:
        json.dump(dict(materials=table, n_units=len(split.units), unit_boxes=boxes, ground_z=ground_z), f)
    plan_path = os.path.join(out, "plan.json")
    with open(plan_path, "w") as f:
        json.dump(plan, f)
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(report, f, indent=1)

    blender = shutil.which("blender")
    if not blender:
        sys.exit("qcfilm: blender is not on PATH")
    log = os.path.join(out, "blender.log")
    t0 = time.time()
    with open(log, "w") as lf:
        proc = subprocess.Popen([blender, "-b", "--factory-startup", "--python-exit-code", "1",
                                 "--python", os.path.join(HERE, "bl_render.py"), "--", bundle, plan_path],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            lf.write(line)
            if line.startswith("[qcfilm]"):
                print(" ", line[9:].rstrip(), flush=True)
        code = proc.wait()
    if code:
        sys.exit(f"qcfilm: blender exited {code}; see {log}")
    print(f"  rendered in {(time.time() - t0) / 60:.1f} min")

    if os.path.exists(hero):
        shutil.copyfile(hero, os.path.join(out, "hero.png"))
    sheet = contact_sheet(split, timeline, os.path.join(out, "contact.png"))
    mp4 = assemble(split, timeline, hero, orbit, out, args.fps, args.hold, args.end_hold, name)
    print(f"  hero    {os.path.join(out, 'hero.png')}")
    print(f"  contact {sheet}")
    print(f"  video   {mp4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
