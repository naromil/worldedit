"""qcroads_system_map.py — draw the system's plan diagrams from the saved .schem files.

Not from a render: block textures and top-face shading make a sampled render wrong (a
glowstone lane once came back dark olive).  One pixel per block, role colours first, so the
legend and the map cannot disagree.

    python3 builds/qcroads_system_map.py

Writes, into ~/Tools/worldedit/builds/:
    qcs_pieces.png    the four pieces, one scale, labelled, with the role legend
    qcs_network.png   the 6x6 demo district, with the building sites drawn in
"""
from __future__ import annotations

import os
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import verify                                     # noqa: E402
import schemgen                                   # noqa: E402
import qcroads_system as R                        # noqa: E402

from PIL import Image, ImageDraw, ImageFont        # noqa: E402

FONTS_B = ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf")
FONTS_P = ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf")


def font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# role -> (rgb, label).  Colour comes from the role, so the drawing is a diagram of the
# decomposition, not a picture of a texture.
ROLE = {
    R.PAVING: ((250, 249, 244), "paving — the carriageway  (floor)"),
    R.EDGE: ((72, 84, 106), "edge course — outer lane, a floor band  (row)"),
    R.LIGHT: ((255, 194, 40), "light, inlaid in the edge course  (floor)"),
    R.MEDALLION: ((198, 148, 72), "junction medallion, 3x3  (floor)"),
}
AIR = (255, 255, 255)
SITE = (204, 196, 180)          # a building's plane / a building site: NOT road
SITE_LINE = (176, 168, 152)
GRID = (214, 208, 196)


def load(name):
    """-> (blocks in DESIGN coordinates, cell/box size).

    A decoded .schem is region-local, so the blocks are put back where the design drew them:
    region_min = Offset + anchor, because `save()` stores Offset = region_min - anchor.  Without
    that shift every layer that uses design coordinates — the 9-wide cell outline, the building
    sites — lands a block off and appears to overlap the road.
    """
    path = os.path.join(schemgen.DEFAULT_SCHEMATIC_DIR, name + ".schem")
    dec = verify.decode(path)
    mn = tuple(o + a for o, a in zip(dec["offset"], R.ANCHOR))
    blocks = {(p[0] + mn[0], p[1] + mn[1], p[2] + mn[2]): s
              for p, s in dec["blocks"].items() if s != "minecraft:air"}
    return blocks, dec["dims"]


def plan(blocks, size, px, air=AIR, grid=True):
    """-> an Image of the design in plan: design coordinates, `size` cells square."""
    im = Image.new("RGB", (size * px, size * px), air)
    d = ImageDraw.Draw(im)
    for (x, y, z), s in blocks.items():
        if not (0 <= x < size and 0 <= z < size):
            raise ValueError(f"block {(x, y, z)} is outside the {size}x{size} frame")
        rgb = ROLE.get(s, ((255, 0, 255), "?"))[0]
        x0, z0 = x * px, z * px
        d.rectangle([x0, z0, x0 + px - 1, z0 + px - 1], fill=rgb)
        if grid and px >= 12:
            d.rectangle([x0, z0, x0 + px - 1, z0 + px - 1], outline=GRID)
    return im


def draw_cell_outline(im, px, cell=(0, 0), label_cell=True):
    """Outline the 9-wide QC cell and mark the buildings' plane strips either side."""
    d = ImageDraw.Draw(im)
    x0, z0 = cell[0] * px, cell[1] * px
    d.rectangle([x0, z0, x0 + 9 * px - 1, z0 + 9 * px - 1], outline=(150, 60, 60), width=2)


def caption(im, text, sub=""):
    """Pad a panel with its label underneath, wrapped to the panel's own width."""
    f1, f2 = font(FONTS_B, 14), font(FONTS_P, 11)
    pad = 8
    lines = textwrap.wrap(sub, width=max(18, im.width // 6)) if sub else []
    h = 22 + 15 * len(lines)
    out = Image.new("RGB", (im.width + 2 * pad, im.height + h + pad), (255, 255, 255))
    out.paste(im, (pad, pad))
    d = ImageDraw.Draw(out)
    d.text((pad, im.height + pad + 3), text, font=f1, fill=(20, 20, 20))
    for i, ln in enumerate(lines):
        d.text((pad, im.height + pad + 21 + 15 * i), ln, font=f2, fill=(80, 80, 80))
    return out


NOTES = [
    "red outline = one QC cell, 9 wide on an 8 pitch.  The 1 + 1 inside it that is not road is the",
    "buildings' boundary plane, where their walls stand — the road never goes there.",
    "the road is the 7 in the middle, and everything it owns is inside those 7: paving, edge course,",
    "lights, and any railing.  A QC road is 7 wide, at most, always.",
]


def legend(width):
    f1, f2 = font(FONTS_B, 13), font(FONTS_P, 12)
    rows = list(ROLE.items())
    h = 22 + (len(rows) + 1) * 20 + 20 * len(NOTES) + 12
    im = Image.new("RGB", (width, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.text((0, 0), "roles — the QC decomposition with the wall components switched off",
           font=f1, fill=(20, 20, 20))
    y = 22
    for bid, (rgb, label) in rows:
        d.rectangle([0, y + 2, 16, y + 16], fill=rgb, outline=(120, 120, 120))
        d.text((24, y), label, font=f2, fill=(30, 30, 30))
        d.text((360, y), bid, font=f2, fill=(110, 110, 110))
        y += 20
    d.rectangle([0, y + 2, 16, y + 16], fill=SITE, outline=(150, 150, 150))
    d.text((24, y), "building's plane / building site — not road, never touched", font=f2,
           fill=(60, 60, 60))
    d.text((360, y), "—", font=f2, fill=(110, 110, 110))
    y += 26
    for note in NOTES:
        bold = note.startswith("the road is the 7")
        d.text((0, y), note, font=f1 if bold else f2,
               fill=(150, 40, 40) if bold else (40, 40, 40))
        y += 20
    return im


def hstack(panels, gap=14, bg=(255, 255, 255)):
    w = sum(p.width for p in panels) + gap * (len(panels) + 1)
    h = max(p.height for p in panels) + 2 * gap
    out = Image.new("RGB", (w, h), bg)
    x = gap
    for p in panels:
        out.paste(p, (x, gap))
        x += p.width + gap
    return out


def vstack(panels, gap=10, bg=(255, 255, 255)):
    w = max(p.width for p in panels) + 2 * gap
    h = sum(p.height for p in panels) + gap * (len(panels) + 1)
    out = Image.new("RGB", (w, h), bg)
    y = gap
    for p in panels:
        out.paste(p, (gap, y))
        y += p.height + gap
    return out


def main():
    panels = []
    for key, spec in R.PIECES.items():
        name = {"street": "qcs_street_ns", "corner": "qcs_corner_ne", "tee": "qcs_tee_nes",
                "cross": "qcs_cross"}[key]
        blocks, dims = load(name)
        arms = spec["arms"]
        rots = " / ".join(R.ROTATIONS[key])
        im = plan(blocks, 9, 30, air=SITE)
        draw_cell_outline(im, 30)
        panels.append(caption(im, key, f"arms {arms} · {len(blocks)} road blocks · "
                                      f"{R.ROAD_W} wide · rotations {rots}"))

    leg = legend(820)
    sheet = vstack([hstack(panels[:2]), hstack(panels[2:]), leg])
    d = ImageDraw.Draw(sheet)
    d.text((14, 8), "QC road system — the pieces (one pixel per block; the block is 1 tall)",
           font=font(FONTS_B, 18), fill=(10, 10, 10))
    out1 = os.path.join(HERE, "qcs_pieces.png")
    sheet.save(out1)
    print("wrote", out1, sheet.size)

    # the district: draw the building sites in, so the negative space reads as the road it is
    dist, ddims = load("qcs_district")
    # proof that the design-space shift is right: the site fill may not touch a road block
    for bz, row in enumerate(R.DISTRICT_ROWS):
        for bx, mask in enumerate(row):
            if mask != ".":
                continue
            clash = [(x, z) for x in range(bx * R.PITCH, bx * R.PITCH + 9)
                     for z in range(bz * R.PITCH, bz * R.PITCH + 9) if (x, 0, z) in dist]
            if clash:
                raise SystemExit(f"drawing error: road block inside site {(bx, bz)} at {clash[:3]}")
    px = 12
    frame = 6 * R.PITCH + 1
    im = plan(dist, frame, px, air=AIR)
    d = ImageDraw.Draw(im)
    for bz, row in enumerate(R.DISTRICT_ROWS):
        for bx, mask in enumerate(row):
            if mask != ".":
                continue
            x0, z0 = bx * R.PITCH * px, bz * R.PITCH * px
            d.rectangle([x0, z0, x0 + 9 * px - 1, z0 + 9 * px - 1], fill=SITE)
            d.rectangle([x0 + px, z0 + px, x0 + 8 * px - 1, z0 + 8 * px - 1],
                        outline=SITE_LINE)
            d.text((x0 + 2 * px, z0 + 3 * px), "site", font=font(FONTS_P, 10), fill=(120, 112, 98))
    net = hstack([
        caption(im, "demo district — 6x6 cells, ring + two middle streets",
                f"{ddims[0]}x{ddims[2]} · 27 road cells · {len(dist)} road blocks · 9 building "
                f"sites (filled) · every street {R.ROAD_W} wide, wall face to wall face"),
    ])
    d = ImageDraw.Draw(net)
    d.text((14, 8), "QC road system — assembled (11 px per block)", font=font(FONTS_B, 18),
           fill=(10, 10, 10))
    out2 = os.path.join(HERE, "qcs_network.png")
    net.save(out2)
    print("wrote", out2, net.size)


if __name__ == "__main__":
    main()
