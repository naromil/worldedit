"""The designated cover frame of a rendered QC Short: cover.png + the time to pick in YouTube.

The cover is the finished build at its largest whole-build view: `--after` seconds into the
finale, when the last placement's close-up has eased out far enough to show the whole plot
and before the town pull-back starts. It is a frame of the video itself, so it works with
YouTube's Shorts frame picker (mobile app: Edit → thumbnail → scrub to the time) as well as
with a custom image upload, where the channel has it.

    python3 blender/qccover.py qc_hanging_gardens [qc_rail_terminus ...]
    python3 blender/qccover.py --no-town qc_x      # a Short rendered without --town/--vote
"""
import argparse
import json
import os
import subprocess
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qcshorts  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cover_frame(frames, fps=24, finale=6.0, town=True, vote=True, after=1.05):
    """-> output frame index of the cover. The finale is the last max(finale, need) seconds."""
    need = qcshorts.finale_need(SimpleNamespace(town=town, vote=["A", "B"] if vote else None))
    fin = frames - round(max(finale, need) * fps)
    return min(frames - 1, fin + round(after * fps))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="+")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--after", type=float, default=1.05, help="seconds into the finale")
    ap.add_argument("--no-town", action="store_true", help="the Short has no town pull-back or vote")
    args = ap.parse_args()
    for name in args.names:
        out = os.path.join(ROOT, "out", "shorts", name)
        report = json.load(open(os.path.join(out, "report.json")))
        n = cover_frame(report["frames"], args.fps, town=not args.no_town, vote=not args.no_town,
                        after=args.after)
        png = os.path.join(out, "cover.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(out, f"{name}.mp4"),
                        "-vf", f"select=eq(n\\,{n})", "-frames:v", "1", "-update", "1", png], check=True)
        t = n / args.fps
        print(f"{name}: frame {n}, {int(t // 60)}:{t % 60:05.2f} -> {png}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
