"""contact_sheet.py — compose vision renders into one labelled review sheet.

    python3 contact_sheet.py out.png --tiles ~/Tools/worldedit/vision/out/qcroads/p 1-10 \
        --labels labels.txt --cols 2 --title "qcroads — ten road cells"

`vision.py build` writes its drawing into the top-left `meta.map_w` x `meta.map_h` of the PNG
and its caption beside (or below) it; there is no caption-off, and the caption's numbers are
routinely misread, so a tile here is the PNG cropped to that map area, padded, and labelled by
the caller. `render.json` stays the record.

`--tiles PREFIX FIRST-LAST` reads `<PREFIX><n>.png` and `<PREFIX><n>.json`. `labels.txt` is one
`title|note` line per tile, in order; the note wraps to the tile width.
"""
from __future__ import annotations

import argparse
import json
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

FONTS_BOLD = ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf")
FONTS_PLAIN = ("/usr/share/fonts/TTF/DejaVuSans.ttf",
               "/usr/share/fonts/dejavu/DejaVuSans.ttf")


def font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def tile(png, margin, bg):
    """-> the render's drawing only, padded to give a design that fills its frame some air."""
    im = Image.open(png).convert("RGB")
    meta = png[:-4] + ".json"
    if os.path.exists(meta):
        m = json.load(open(meta))["meta"]
        im = im.crop((0, 0, m["map_w"], m["map_h"]))
    out = Image.new("RGB", (im.size[0] + 2 * margin, im.size[1] + 2 * margin), bg)
    out.paste(im, (margin, margin))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--tiles", nargs=2, required=True, metavar=("PREFIX", "FIRST-LAST"))
    ap.add_argument("--labels")
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--margin", type=int, default=16)
    ap.add_argument("--title")
    ap.add_argument("--bg", default="18,18,22")
    args = ap.parse_args()

    bg = tuple(int(v) for v in args.bg.split(","))
    prefix, span = args.tiles
    first, _, last = span.partition("-")
    first, last = int(first), int(last or first)
    pngs = [f"{prefix}{n}.png" for n in range(first, last + 1)]

    labels = []
    if args.labels:
        for line in open(os.path.expanduser(args.labels)):
            line = line.rstrip("\n")
            if line and not line.startswith("#"):
                title, _, note = line.partition("|")
                labels.append((title.strip(), note.strip()))

    tiles = [tile(p, args.margin, bg) for p in pngs]
    tw = max(t.size[0] for t in tiles)
    th = max(t.size[1] for t in tiles)
    f1, f2 = font(FONTS_BOLD, 24), font(FONTS_PLAIN, 17)
    pad, cap = 18, 76
    rows = (len(tiles) + args.cols - 1) // args.cols
    head = 46 if args.title else 0
    W = args.cols * (tw + pad) + pad
    H = head + rows * (th + cap + pad) + pad
    sheet = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(sheet)
    if args.title:
        d.text((pad, 12), args.title, font=f1, fill=(240, 240, 240))

    for n, (im, png) in enumerate(zip(tiles, pngs)):
        c, r = n % args.cols, n // args.cols
        x = pad + c * (tw + pad)
        y = head + pad + r * (th + cap + pad)
        sheet.paste(im, (x + (tw - im.size[0]) // 2, y))
        d.rectangle([x, y, x + tw - 1, y + th - 1], outline=(60, 60, 70))
        title, note = labels[n] if n < len(labels) else (os.path.basename(png), "")
        d.text((x + 2, y + th + 6), title, font=f1, fill=(240, 240, 240))
        wrap = max(24, int((tw - 4) / (f2.getlength("n") * 1.02)))
        ty = y + th + 36
        for line in textwrap.wrap(note, wrap)[:2]:
            d.text((x + 2, ty), line, font=f2, fill=(155, 160, 172))
            ty += 20

    sheet.save(args.out)
    print(f"{args.out}  {sheet.size[0]}x{sheet.size[1]}  ({len(tiles)} tiles)")


if __name__ == "__main__":
    main()
