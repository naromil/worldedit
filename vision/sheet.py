#!/usr/bin/env python3
"""Put several renders on one contact sheet, one labelled tile each.

    python3 sheet.py --out out/batch5_sheet.png out/a.png out/b.png ...
    python3 sheet.py --out out/s.png "out/a.png=Rail terminus A: lighthouse" ...

Each input is a `vision.py` PNG. When its `.json` sidecar sits next to it, the
tile is cropped to the map region the sidecar reports (`map_w`/`map_h`), so
the caption panel is dropped; the caption stays in each full-size PNG. A label
after `=` replaces the default label (the file stem without `preview_`).
"""
import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (22, 22, 28)
FONT = "/usr/share/fonts/TTF/DejaVuSans.ttf"


def load(spec):
    path, _, label = spec.partition("=")
    p = Path(path)
    im = Image.open(p).convert("RGB")
    side = p.with_suffix(".json")
    if side.exists():
        meta = json.loads(side.read_text()).get("meta", {})
        if meta.get("map_w") and meta.get("map_h"):
            im = im.crop((0, 0, meta["map_w"], meta["map_h"]))
    return im, label or p.stem.removeprefix("preview_")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("images", nargs="+", help="PNG paths, optionally PATH=LABEL")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tile", type=int, default=900, help="tile edge in px (default 900)")
    ap.add_argument("--cols", type=int, help="columns (default: up to 4)")
    a = ap.parse_args()

    items = [load(s) for s in a.images]
    cols = a.cols or min(4, len(items))
    rows = math.ceil(len(items) / cols)
    T, head = a.tile, max(40, a.tile // 18)
    try:
        font = ImageFont.truetype(FONT, head * 3 // 5)
    except OSError:
        font = ImageFont.load_default()
    sheet = Image.new("RGB", (cols * T, rows * (T + head)), BG)
    draw = ImageDraw.Draw(sheet)
    for i, (im, label) in enumerate(items):
        x, y = (i % cols) * T, (i // cols) * (T + head)
        im.thumbnail((T - 10, T - 10))
        sheet.paste(im, (x + (T - im.width) // 2, y + head + (T - im.height) // 2))
        draw.text((x + 12, y + head // 5), label, fill=(235, 235, 235), font=font)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out)
    print(a.out, sheet.size)


if __name__ == "__main__":
    main()
