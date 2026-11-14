#!/usr/bin/env python3
"""qcshorts.py — a portrait, YouTube-Shorts cut of a QC build, with its own soundtrack.

    python3 blender/qcshorts.py cape_haven_qc_market_row --title "Market Row" --dry-run
    python3 blender/qcshorts.py cape_haven_qc_market_row --title "Market Row" --preview 12
    python3 blender/qcshorts.py cape_haven_qc_market_row --title "Market Row"

A full turn of the camera over the whole video, light fixed to the camera (a turntable), so the
last frame runs into the first and the short loops. Opens on the finished building, dissolves to
the empty plot, builds one QC unit per step, each road cell just before the first unit it touches.
The title stays 2 s into the build, then crossfades to the only number: the blocks placed.

Output, in out/shorts/<name>/: <name>.mp4, audio.wav, preview.png, frames/, bundle/, report.json.
Finished frames are reused; change anything that affects them and they go in a new frames folder.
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

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import qcaudio                                                      # noqa: E402
import qcfilm                                                       # noqa: E402
import qcmesh                                                       # noqa: E402
import qcsplit                                                      # noqa: E402

W, H = 1080, 1920
ROAD_WEIGHT, MISC_WEIGHT = 0.45, 0.7     # roads and roof pieces go by faster than rooms
BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
# Shorts covers the bottom with its title and the top with its search bar: keep clear of them
SAFE_BUILD = (0.25, 0.80)               # the building stays in this share of the frame's height


def font(size, bold=True):
    path = BOLD if bold else BOLD.replace("-Bold", "")
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return qcfilm.font(size)


def step_frames(units, build_frames, least=3):
    """Frames per unit: proportional to its weight, at least `least`, summing to build_frames."""
    weight = {"road": ROAD_WEIGHT, "misc": MISC_WEIGHT}
    w = np.array([weight.get(u.kind, 1.0) for u in units], float)
    if build_frames < least * len(units):
        build_frames = least * len(units)
    spare = build_frames - least * len(units)
    raw = w / w.sum() * spare
    frames = np.floor(raw).astype(int)
    for i in np.argsort(frames - raw)[:spare - int(frames.sum())]:
        frames[i] += 1
    return (frames + least).tolist()


def orbit_radius(points, target, azimuths, pitch_deg, lens, margin=1.06):
    """The nearest distance at which these points stay in the safe frame at every azimuth."""
    half_w = 18.0 / lens
    half_h = half_w * H / W * (SAFE_BUILD[1] - SAFE_BUILD[0])
    pi_ = math.radians(pitch_deg)
    d = np.asarray(points, float) - target
    radius = 0.0
    for az in azimuths:
        a = math.radians(az)
        back = np.array([math.cos(pi_) * math.cos(a), -math.cos(pi_) * math.sin(a), math.sin(pi_)])
        right = np.cross(-back, (0, 0, 1))
        right /= np.linalg.norm(right)
        up = np.cross(right, -back)
        need = np.maximum(np.abs(d @ right) * margin / half_w, np.abs(d @ up) * margin / half_h)
        radius = max(radius, float((need + d @ back).max()))
    return radius


def timeline(split, args):
    """Every output frame as data: which units show, what falls, how many blocks are counted."""
    fps = args.fps
    hook = round(args.hook * fps)
    dissolve = round(args.dissolve * fps)
    empty = dissolve + round(0.25 * fps)
    n = len(split.units)
    build = round((args.build or max(18.0, min(34.0, n * 1.3))) * fps)
    per_step = step_frames(split.units, build)
    build = sum(per_step)
    finale = round(args.finale * fps)
    total = hook - dissolve + empty + build + finale
    frames = []
    for i in range(hook):
        frames.append(dict(phase="hook", visible=n, moving=None, drop=0.0, placed=None))
    for i in range(empty):
        frames.append(dict(phase="empty", visible=0, moving=None, drop=0.0, placed=0))
    start = len(frames) - dissolve            # output index of the first empty frame
    total_blocks = sum(len(u.blocks) for u in split.units)
    placed = 0
    landings = []
    for s, (u, count) in enumerate(zip(split.units, per_step)):
        fall = min(count, args.fall)
        for f in range(count):
            p = min(1.0, (f + 1) / fall)
            frames.append(dict(phase="build", visible=s + 1, moving=s, drop=(1 - p) ** 3,
                               placed=placed + len(u.blocks) * p, cage=f < fall))
        landings.append(dict(step=s, frame=len(frames) - dissolve - count + fall - 1))
        placed += len(u.blocks)
    for i in range(finale):
        frames.append(dict(phase="finale", visible=n, moving=None, drop=0.0, placed=total_blocks))
    # frames holds hook + the rest; the rest overlaps the hook's last `dissolve` frames
    assert total == len(frames) - dissolve
    return frames, hook, dissolve, total, landings, total_blocks


def output_map(n_rendered, hook, dissolve):
    """Output frame -> (rendered a, rendered b, b's share): only the dissolve blends two."""
    out = []
    for i in range(n_rendered - dissolve):
        if i < hook - dissolve:
            out.append((i, None, 0.0))
        elif i < hook:
            k = i - (hook - dissolve)
            out.append((i, hook + k, (k + 1) / (dissolve + 1)))
        else:
            out.append((i + dissolve, None, 0.0))
    return out


def build_plan(split, frames, total, args, frames_dir, scale=1.0):
    b = np.asarray([qcfilm.to_blender(p) for u in split.units for p in u.blocks])
    hull = np.concatenate([b + (0, -1, 0), b + (1, 0, 1)])
    mid = (hull.min(axis=0) + hull.max(axis=0)) / 2
    target = np.array([mid[0], mid[1], mid[2]])
    az0 = qcfilm.YAW_AZIMUTH[args.yaw] - args.start_turn
    radius = orbit_radius(hull, target, range(0, 360, 10), args.pitch, args.lens)
    pi_ = math.radians(args.pitch)
    span_z = hull[:, 2].max() - hull[:, 2].min()
    drop = max(9.0, span_z * 0.35)
    hook = sum(1 for f in frames if f["phase"] == "hook")
    dissolve = len(frames) - total
    plan_frames = []
    for i, f in enumerate(frames):
        # output time: frames after the hook run `dissolve` frames earlier than their list index
        t = i if i < hook else i - dissolve
        az = az0 + args.turn * t / total
        a = math.radians(az)
        eye = target + radius * np.array([math.cos(pi_) * math.cos(a), -math.cos(pi_) * math.sin(a),
                                          math.sin(pi_)])
        m = f["moving"]
        plan_frames.append(dict(path=os.path.join(frames_dir, f"f{i:05d}.png"),
                                visible=list(range(f["visible"])), moving=m,
                                drop=drop * f["drop"], cage=m if f.get("cage") and not args.no_cage else None,
                                eye=eye.tolist(), look=target.tolist(), samples=args.samples,
                                sun_az=a))
    return dict(frames=plan_frames, resolution=[round(W * scale), round(H * scale)], noise=args.noise,
                lens=args.lens,
                time=args.time, lamp=args.lamp, exposure=args.exposure, ground=args.ground,
                look="AgX - Medium High Contrast", camera_radius=radius,
                camera_azimuth=math.radians(az0))


class Overlay:
    """Title on the hook; afterwards one big number, its word and a bar. Nothing else."""

    def __init__(self, title):
        self.title = title
        self.fnum = font(132)
        self.fword = font(46)
        self.ftitle = font(92)
        self.fsub = font(50)

    def _text(self, layer, y, text, fnt, fill=(255, 255, 255, 255)):
        d = ImageDraw.Draw(layer)
        w = d.textlength(text, font=fnt)
        d.text(((W - w) / 2, y), text, font=fnt, fill=fill)

    def _wrap(self, text, fnt, width):
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if d.textlength(trial, font=fnt) <= width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        return lines + [line] if line else lines

    def _title(self, im):
        y = 250
        for line in self._wrap(self.title, self.ftitle, W - 160):
            self._text(im, y, line, self.ftitle)
            y += 108
        self._text(im, y + 12, "watch it build", self.fsub)

    def _counter(self, im, placed, total):
        d = ImageDraw.Draw(im)
        self._text(im, 235, f"{int(round(placed)):,}", self.fnum)
        self._text(im, 385, "blocks", self.fword)
        x0, x1, y0 = 240, W - 240, 462
        d.rounded_rectangle((x0, y0, x1, y0 + 12), 6, fill=(255, 255, 255, 70))
        done = x0 + (x1 - x0) * min(1.0, placed / total)
        if done > x0 + 12:
            d.rounded_rectangle((x0, y0, done, y0 + 12), 6, fill=(255, 255, 255, 240))

    def layer(self, placed, total, alpha=1.0, title=0.0):
        """title: the title's share while it crossfades into the counter (1 = title only)."""
        if placed is None:
            title = 1.0
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if title >= 1.0:
            self._title(im)
        elif title <= 0.0:
            self._counter(im, placed, total)
        else:
            a, b = Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self._title(a)
            self._counter(b, placed, total)
            a.putalpha(a.getchannel("A").point(lambda v: int(v * title)))
            b.putalpha(b.getchannel("A").point(lambda v: int(v * (1 - title))))
            im = Image.alpha_composite(a, b)
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shadow.putalpha(im.getchannel("A"))
        tight = shadow.filter(ImageFilter.GaussianBlur(3))     # pale sky: a close edge and a soft halo
        soft = shadow.filter(ImageFilter.GaussianBlur(14))
        out = Image.alpha_composite(Image.alpha_composite(soft, tight), im)
        if alpha < 1.0:
            out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
        return out


def title_share(i, hook, hold, fade):
    """Output frame i -> how much of the title shows (the counter shows the rest)."""
    if i < hook:
        return 1.0
    if fade <= 0:
        return 1.0 if i < hook + hold else 0.0
    return min(1.0, max(0.0, (hook + hold + fade - i) / fade))


def assemble_frame(frames, plan, mapping_item, overlay, total_blocks, title=0.0):
    a, b, share = mapping_item
    im = Image.open(plan["frames"][a]["path"]).convert("RGB")
    if b is not None:
        im = Image.blend(im, Image.open(plan["frames"][b]["path"]).convert("RGB"), share)
    if im.size != (W, H):                         # a low-res preview: overlay stays full size
        im = im.resize((W, H), Image.BILINEAR)
    f = frames[b if b is not None and share > 0.5 else a]
    im = im.convert("RGBA")
    im.alpha_composite(overlay.layer(f["placed"], total_blocks, title=title))
    return im.convert("RGB")


DONE_DELAY = 0.3    # seconds after the last piece lands before the completion chime


def write_sound(landings, total, fps, wav):
    """One tok as each piece lands, its pitch rising gently; a short chime once the build is done."""
    times = [land["frame"] / fps for land in landings]
    done = times[-1] + DONE_DELAY if times else None
    qcaudio.write_wav(wav, qcaudio.score(total / fps + 0.05, times, done))


def swap_sound(mp4, wav):
    """Put a new soundtrack on a finished video; the picture is copied, not re-encoded."""
    tmp = mp4 + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, mp4)


def run_blender(bundle, plan_path, log):
    blender = shutil.which("blender")
    if not blender:
        sys.exit("qcshorts: blender is not on PATH")
    with open(log, "w") as lf:
        proc = subprocess.Popen([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                                 os.path.join(HERE, "bl_render.py"), "--", bundle, plan_path],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        last = ""
        for line in proc.stdout:
            lf.write(line)
            if line.startswith("[qcfilm]"):
                last = line[9:].rstrip()
                if "frame " not in last or last.split("/")[0].endswith("0"):
                    print(" ", last, flush=True)
        if proc.wait():
            sys.exit(f"qcshorts: blender failed; see {log}")
    print(" ", last, flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("--title", required=True, help="what the audience reads, not the file name")
    ap.add_argument("--name")
    ap.add_argument("--lattice")
    ap.add_argument("--func", default="build")
    ap.add_argument("--order", choices=("weave", "building", "storey"), default="weave",
                    help="weave (default): each road cell just before the first unit it touches; "
                         "building: every road first (batches 1-2)")
    ap.add_argument("--time", choices=("golden", "noon", "dusk"), default="golden")
    ap.add_argument("--ground", choices=("paving", "grass", "sand"), default="paving")
    ap.add_argument("--yaw", choices=sorted(qcfilm.YAW_AZIMUTH), default="SE")
    ap.add_argument("--start-turn", type=float, default=0.0, help="degrees before --yaw to open on")
    ap.add_argument("--turn", type=float, default=360.0, help="degrees of orbit over the video")
    ap.add_argument("--pitch", type=float, default=16.0)
    ap.add_argument("--lens", type=float, default=55.0)
    ap.add_argument("--lamp", type=float)
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--samples", type=int, default=24)   # denoised; 64 looks the same at 1.7x the cost
    ap.add_argument("--noise", type=float, default=0.03)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--hook", type=float, default=1.6, help="seconds on the finished building")
    ap.add_argument("--dissolve", type=float, default=0.4)
    ap.add_argument("--build", type=float, help="seconds of construction (default: from the steps)")
    ap.add_argument("--finale", type=float, default=6.0)
    ap.add_argument("--fall", type=int, default=8, help="frames a unit takes to land")
    ap.add_argument("--no-cage", action="store_true")
    ap.add_argument("--title-hold", type=float, default=2.0,
                    help="seconds the title stays into the build before crossfading to the counter")
    ap.add_argument("--clip", help="A:B seconds: render only this part as a low-res review clip")
    ap.add_argument("--scale", type=float, default=1.0, help="render resolution share (clips: default 0.4)")
    ap.add_argument("--preview", type=int, help="render this many evenly spaced frames, make a sheet, stop")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--sound-only", action="store_true",
                    help="re-make only the soundtrack of the finished video, no render")
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    stem, blocks, stack = qcfilm.load_blocks(args.source, args.func)
    name = args.name or stem
    out = os.path.abspath(args.out or os.path.join(qcfilm.ROOT, "out", "shorts", name))
    lattice = tuple(int(v) for v in args.lattice.split(",")) if args.lattice else None
    split = qcsplit.split(blocks, lattice=lattice, order=args.order, yaw=args.yaw)
    frames, hook, dissolve, total, landings, total_blocks = timeline(split, args)
    print(f"{name}: {total_blocks:,} blocks, {len(split.units)} steps {split.counts()}, "
          f"{len(frames)} frames to render, {total / args.fps:.1f} s")
    if args.dry_run:
        return 0
    if args.sound_only:
        mp4 = os.path.join(out, f"{name}.mp4")
        if not os.path.exists(mp4):
            sys.exit(f"qcshorts: no {mp4} to put a soundtrack on")
        wav = os.path.join(out, "audio.wav")
        write_sound(landings, total, args.fps, wav)
        swap_sound(mp4, wav)
        print(f"  video {mp4} (new sound)")
        return 0

    unit_of = {p: u.index for u in split.units for p in u.blocks}
    baker = qcmesh.Baker(stack)
    arrays, table, standins = qcmesh.bake(blocks, unit_of, baker)
    for block, info in sorted(standins.items()):
        print(f"  stand-in: {block} x{info['count']}: {info['why']}")
    digest = hashlib.sha1(json.dumps(dict(
        blocks=sorted((list(p), s) for p, s in blocks.items()),
        units=[(u.index, u.cell) for u in split.units]), sort_keys=True).encode()).hexdigest()[:10]
    if args.clip and args.scale == 1.0:
        args.scale = 0.4
    extra = {}                      # keys only when not default, so earlier renders keep their frames
    if args.scale != 1.0:
        extra.update(scale=args.scale)
    look = hashlib.sha1(json.dumps(dict(
        digest=digest, **{k: getattr(args, k) for k in (
            "time", "ground", "yaw", "start_turn", "turn", "pitch", "lens", "lamp", "exposure", "samples",
            "noise", "fps", "hook", "dissolve", "build", "finale", "fall", "no_cage")}, **extra, version=1),
        sort_keys=True).encode()).hexdigest()[:8]
    frames_dir = os.path.join(out, "frames", look)
    plan = build_plan(split, frames, total, args, frames_dir, scale=args.scale)

    bundle = os.path.join(out, "bundle")
    if os.path.exists(bundle):
        shutil.rmtree(bundle)
    os.makedirs(bundle)
    table = qcmesh.write_textures(baker, table, os.path.join(bundle, "textures"))
    np.savez(os.path.join(bundle, "geometry.npz"), **arrays)
    ground_z = min(p[1] for p in blocks) - 0.02
    with open(os.path.join(bundle, "scene.json"), "w") as f:
        json.dump(dict(materials=table, n_units=len(split.units), unit_boxes=qcfilm.unit_boxes(split),
                       ground_z=ground_z), f)
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(dict(name=name, title=args.title, blocks=total_blocks, steps=len(split.units),
                       counts=split.counts(), standins=standins, frames=len(frames),
                       seconds=total / args.fps, frames_dir=frames_dir), f, indent=1)

    work = dict(plan)
    mapping = output_map(len(frames), hook, dissolve)
    hold, fade = round(args.title_hold * args.fps), round(0.4 * args.fps)
    clip = None
    if args.clip:
        a0, b0 = (float(v) for v in args.clip.split(":"))
        clip = range(max(0, round(a0 * args.fps)), min(len(mapping), round(b0 * args.fps)))
        keep = {m for i in clip for m in mapping[i][:2] if m is not None}
        work["frames"] = [plan["frames"][i] for i in sorted(keep)]
    if args.preview:
        picks = np.linspace(0, len(mapping) - 1, args.preview).round().astype(int)
        keep = set()
        for i in picks:
            keep.add(mapping[i][0])
        work["frames"] = [plan["frames"][i] for i in sorted(keep)]
    plan_path = os.path.join(out, "plan.json")
    with open(plan_path, "w") as f:
        json.dump(work, f)
    run_blender(bundle, plan_path, os.path.join(out, "blender.log"))
    overlay = Overlay(args.title)

    if args.preview:
        tiles = []
        for i in picks:
            a, _, _ = mapping[i]
            tiles.append(assemble_frame(frames, plan, (a, None, 0.0), overlay, total_blocks,
                                        title=title_share(i, hook, hold, fade)))
        cols = min(6, len(tiles))
        rows = math.ceil(len(tiles) / cols)
        tw, th = 330, 586
        sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 24))
        for i, t in enumerate(tiles):
            sheet.paste(t.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
        sheet.save(os.path.join(out, "preview.png"))
        print(f"  preview {os.path.join(out, 'preview.png')}")
        return 0

    # sound
    fps = args.fps
    wav = os.path.join(out, "audio.wav")
    write_sound(landings, total, fps, wav)

    if clip is not None:
        tag = args.clip.replace(":", "-")
        mp4 = os.path.join(out, f"clip_{tag}.mp4")
        cw, ch = round(W * 0.5) // 2 * 2, round(H * 0.5) // 2 * 2
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{cw}x{ch}", "-r", str(fps), "-i", "-",
                               "-ss", f"{clip.start / fps:.3f}", "-t", f"{len(clip) / fps:.3f}", "-i", wav,
                               "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
                               "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", mp4],
                              stdin=subprocess.PIPE)
        for i in clip:
            im = assemble_frame(frames, plan, mapping[i], overlay, total_blocks, title=title_share(i, hook, hold, fade))
            ff.stdin.write(im.resize((cw, ch), Image.LANCZOS).tobytes())
        ff.stdin.close()
        if ff.wait():
            sys.exit("qcshorts: ffmpeg failed")
        print(f"  clip {mp4}")
        return 0

    # picture + sound
    mp4 = os.path.join(out, f"{name}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", wav,
                           "-ar", "48000",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4],
                          stdin=subprocess.PIPE)
    for i, item in enumerate(mapping):
        ff.stdin.write(assemble_frame(frames, plan, item, overlay, total_blocks,
                                      title=title_share(i, hook, hold, fade)).tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("qcshorts: ffmpeg failed")
    print(f"  video {mp4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
