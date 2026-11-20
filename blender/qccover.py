"""The cover frame of a rendered QC Short: cover.png + the time to pick in YouTube.

Two kinds of cover, chosen per Short by which looks better (user, 2026-11-20):
  - halfway (h40 / h50 / h60): the build 40/50/60 % through, on a frame where the last piece
    has landed (no motion). It explains what the video does: a building going up piece by piece.
  - done: the finished build at its largest whole-build view, `--after` seconds into the finale,
    after the last close-up eases out and before the town pull-back. It shows the design.
    Use it when no halfway frame looks good.

Every run writes the candidates and a side-by-side sheet, covers.png, to look at. cover.png is
the picked one (`--pick`, remembered in cover.json), else the earlier pick, else `done`.
All are frames of the video itself, so they work with YouTube's Shorts frame picker (mobile app:
Edit → thumbnail → scrub to the time) as well as with a custom image upload.

    python3 blender/qccover.py qc_hanging_gardens [qc_rail_terminus ...]   # candidates + sheet
    python3 blender/qccover.py qc_hanging_gardens --pick h50                # set the cover
    python3 blender/qccover.py --no-town qc_x      # a Short rendered without --town/--vote
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qcshorts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HALVES = (("h40", 0.40), ("h50", 0.50), ("h60", 0.60))


def cover_frame(frames, fps=24, finale=6.0, town=True, vote=True, after=1.05):
    """-> output frame index of the finished cover. The finale is the last max(finale, need) seconds."""
    need = qcshorts.finale_need(SimpleNamespace(town=town, vote=["A", "B"] if vote else None))
    fin = frames - round(max(finale, need) * fps)
    return min(frames - 1, fin + round(after * fps))


def halfway_frames(plan_frames, shares=HALVES):
    """plan.json's frames -> {key: output frame index} at each share of the build phase, snapped
    to the nearest frame where the moving piece has landed (drop 0), so nothing is mid-air."""
    build = [i for i, f in enumerate(plan_frames) if f.get("moving") is not None]
    if not build:
        return {}
    still = [i for i in build if not f_drop(plan_frames[i])] or build
    a, b = build[0], build[-1]
    return {k: min(still, key=lambda i: abs(i - (a + s * (b - a)))) for k, s in shares}


def f_drop(f):
    return abs(f.get("drop") or 0.0) > 1e-6


def grab(mp4, n, png):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", mp4, "-vf", f"select=eq(n\\,{n})",
                    "-frames:v", "1", "-update", "1", png], check=True)


def stamp(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def sheet(cands, fps, png, pick):
    """Candidates side by side at quarter size, each captioned with its key and time."""
    from PIL import Image, ImageDraw, ImageFont
    tiles = []
    for key, (n, path) in cands.items():
        im = Image.open(path).convert("RGB")
        im = im.resize((im.width // 4, im.height // 4), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        label = f"{key}  {stamp(n / fps)}" + ("  *" if key == pick else "")
        d.rectangle([0, im.height - 34, im.width, im.height], fill=(0, 0, 0))
        d.text((8, im.height - 30), label, fill=(255, 255, 255), font=ImageFont.load_default(22))
        tiles.append(im)
    out = Image.new("RGB", (sum(t.width for t in tiles) + 8 * (len(tiles) - 1), tiles[0].height), "white")
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width + 8
    out.save(png)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--after", type=float, default=1.05, help="seconds into the finale (the done cover)")
    ap.add_argument("--no-town", action="store_true", help="the Short has no town pull-back or vote")
    ap.add_argument("--pick", choices=[k for k, _ in HALVES] + ["done"],
                    help="which candidate becomes cover.png (one Short at a time)")
    args = ap.parse_args()
    if args.pick and len(args.names) > 1:
        ap.error("--pick takes one Short")
    for name in args.names:
        out = os.path.join(ROOT, "out", "shorts", name)
        mp4 = os.path.join(out, f"{name}.mp4")
        report = json.load(open(os.path.join(out, "report.json")))
        plan = json.load(open(os.path.join(out, "plan.json")))
        at = halfway_frames(plan["frames"])
        at["done"] = cover_frame(report["frames"], args.fps, town=not args.no_town,
                                 vote=not args.no_town, after=args.after)
        cdir = os.path.join(out, "cover_candidates")
        os.makedirs(cdir, exist_ok=True)
        cands = {}
        for key, n in at.items():
            png = os.path.join(cdir, f"{key}.png")
            grab(mp4, n, png)
            cands[key] = (n, png)
        meta = os.path.join(out, "cover.json")
        old = json.load(open(meta)).get("pick") if os.path.exists(meta) else None
        pick = args.pick or (old if old in cands else "done")
        n = cands[pick][0]
        shutil.copyfile(cands[pick][1], os.path.join(out, "cover.png"))
        json.dump(dict(pick=pick, frame=n, time=stamp(n / args.fps),
                       candidates={k: dict(frame=v[0], time=stamp(v[0] / args.fps)) for k, v in cands.items()}),
                  open(meta, "w"), indent=1)
        sheet(cands, args.fps, os.path.join(out, "covers.png"), pick)
        times = "  ".join(f"{k} {stamp(v[0] / args.fps)}" for k, v in cands.items())
        print(f"{name}: cover = {pick} (frame {n}, {stamp(n / args.fps)})   [{times}]")
        print(f"  sheet {os.path.join(out, 'covers.png')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
