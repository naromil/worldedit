"""review_sheet.py — the QC Shorts batch review sheet, as batches 2 and 3 had it.

One row per build: a numbered caption, the SE isometric on the left and the top-down plan on the
right, on a dark sheet 1900 px wide. Made after a batch's builds are complete, before the Blender
render, into out/shorts/review/batch<N>.png.

    python3 blender/review_sheet.py --out out/shorts/review/batch6.png \
        "qc_town_hall=Town Hall — red-brick civic quarter, 10-storey belfry with clock faces" ...
    python3 blender/review_sheet.py --out ... --no-render ...   # recompose from existing renders

Each build is rendered from its render-only twin (QC_RENDER=1 -> vision/out/<name>_RENDERONLY.schem)
into vision/out/review/<name>_{se,plan}.png (+ .json sidecars). The twin's stand-ins apply to the
sheet only, never to the shipped .schem.
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VISION = os.path.join(ROOT, "vision")
RENDERS = os.path.join(VISION, "out", "review")
FONT = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
W, ROW_H, PAD, ISO_W = 1900, 720, 20, 1060
BG = (24, 24, 28)


def render(name):
    """Twin, then SE iso + plan (in parallel). Returns an error string or None."""
    env = dict(os.environ, QC_RENDER="1")
    r = subprocess.run([sys.executable, f"builds/{name}.py"], cwd=ROOT, env=env,
                       capture_output=True, text=True)
    if r.returncode:
        return f"{name}: twin failed\n{r.stdout[-800:]}{r.stderr[-800:]}"
    schem = f"out/{name}_RENDERONLY.schem"
    jobs = []
    for view, extra in (("se", ["--yaw", "SE"]), ("plan", ["--yaw", "plan", "--px-per-block", "6"])):
        stem = os.path.join("out", "review", f"{name}_{view}")
        jobs.append(subprocess.Popen(
            [sys.executable, "vision.py", "build", "--schem", schem, *extra,
             "--json", stem + ".json", "--out", stem + ".png"],
            cwd=VISION, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    errs = []
    for p in jobs:
        out, _ = p.communicate()
        if p.returncode:
            errs.append(out[-800:])
    return f"{name}: render failed\n" + "\n".join(errs) if errs else None


def crop(path):
    """Keep the map region the .json sidecar reports (drops the caption panel), then trim the margin."""
    im = Image.open(path).convert("RGB")
    meta = json.load(open(path[:-4] + ".json")).get("meta", {})
    if meta.get("map_w") and meta.get("map_h"):
        im = im.crop((0, 0, meta["map_w"], meta["map_h"]))
    bg = sum(im.getpixel((2, 2))) / 3
    box = Image.eval(im.convert("L"), lambda v: 255 if abs(v - bg) > 6 else 0).getbbox()
    return im.crop(box) if box else im


def fit(im, w, h):
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    return im


def compose(rows, dst):
    font = ImageFont.truetype(FONT, 30)
    sheet = Image.new("RGB", (W, len(rows) * (ROW_H + 60) + PAD), BG)
    d = ImageDraw.Draw(sheet)
    y = PAD
    for i, (name, caption) in enumerate(rows, 1):
        d.text((PAD, y), f"{i}. {caption}", font=font, fill=(240, 240, 240))
        y += 50
        iso = fit(crop(os.path.join(RENDERS, f"{name}_se.png")), ISO_W, ROW_H)
        plan = fit(crop(os.path.join(RENDERS, f"{name}_plan.png")), W - ISO_W - 3 * PAD, ROW_H)
        sheet.paste(iso, (PAD, y))
        sheet.paste(plan, (ISO_W + 2 * PAD, y + (ROW_H - plan.size[1]) // 2))
        y += ROW_H + 10
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    sheet.save(dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("builds", nargs="+", help="name=caption, e.g. 'qc_museum=Museum — twin towers ...'")
    ap.add_argument("--out", required=True, help="the sheet, e.g. out/shorts/review/batch6.png")
    ap.add_argument("--no-render", action="store_true", help="recompose from existing renders")
    ap.add_argument("--jobs", type=int, default=3, help="builds rendered at once (2 renders each)")
    a = ap.parse_args()
    rows = []
    for b in a.builds:
        name, sep, caption = b.partition("=")
        if not sep or not os.path.exists(os.path.join(ROOT, "builds", name + ".py")):
            ap.error(f"bad build {b!r}: want name=caption with builds/<name>.py present")
        rows.append((name, caption))
    if not a.no_render:
        os.makedirs(RENDERS, exist_ok=True)
        with ThreadPoolExecutor(a.jobs) as ex:
            errs = [e for e in ex.map(render, [n for n, _ in rows]) if e]
        if errs:
            sys.exit("\n".join(errs))
    dst = os.path.join(ROOT, a.out)
    compose(rows, dst)
    print(dst)


if __name__ == "__main__":
    main()
