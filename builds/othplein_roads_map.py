"""othplein_roads_map.py — draw the rebuilt road kit as a labelled plan map.

    cd ~/Tools/worldedit && python3 builds/othplein_roads_map.py

The panel is drawn from the .schem itself, one pixel per block, so the legend and the map
cannot disagree: the colour of a material on the map is the colour in its legend swatch.
Role colours first (glowstone lane, leaf row, fence/rail, lantern), then one grey per
carriageway material so the paving families stay distinguishable. The vision renders
(`vision/out/oth_roads_kit_plan.png`, `oth_roads_kit_iso.png`) are the material picture and
keep the render's own stand-ins; this map is the diagram.
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
sys.path.insert(0, TREE)

import verify                                        # noqa: E402
from PIL import Image, ImageDraw, ImageFont          # noqa: E402

SCHEM = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
         "CABIN- Create Above & Beyond In Newer/minecraft/config/worldedit/schematics")
NAME = "othplein_roads_y126_kit"
VISION = os.path.join(TREE, "vision", "out")
OUT = os.path.join(VISION, "oth_roads_kit_map.png")
PX = 7                      # pixels per block in the map panel
BG = (18, 18, 22)
FG = (238, 238, 238)
DIM = (152, 157, 172)

ROLE = (                    # (match, colour, label) — first match wins
    ("glowstone", (255, 168, 40), "glowstone lane"),
    ("froglight", (252, 240, 190), "froglight (set into the lane)"),
    ("leaves", (96, 152, 74), "leaf row"),
    ("lantern", (255, 226, 120), "lantern"),
    ("torch", (255, 214, 90), "torch"),
    ("fence", (236, 236, 236), "fence / railing"),
    ("bars", (222, 222, 226), "fence / railing"),
    ("railing", (222, 222, 226), "fence / railing"),
)
BODY = {
    "stone_path_connecting": (150, 150, 158),
    "stone_squares_connecting": (178, 178, 184),
    "stone_crushed_connecting": (116, 116, 122),
    "stone_waves_connecting": (96, 100, 112),
    "stone_small_bricks": (196, 192, 180),
    "smooth_stone": (208, 208, 208),
    "white_concrete": (234, 234, 232),
    "gray_concrete": (126, 126, 132),
    "industrial_iron_catwalk": (88, 88, 94),
    "pearlescent_froglight": (252, 248, 226),
    "prismarine": (110, 170, 168),
    "stone_bricks": (188, 184, 172),
    "sheet_metal_block": (150, 156, 166),
}
DEFAULT_BODY = (165, 165, 170)


def font(size, bold=False):
    p = ("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold
         else "/usr/share/fonts/TTF/DejaVuSans.ttf")
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def short(state: str) -> str:
    return state.replace("minecraft:", "").split("[")[0]


def role(name: str):
    for key, rgb, label in ROLE:
        if key in name:
            return rgb, label
    return None


def main() -> int:
    d = verify.decode(os.path.join(SCHEM, NAME + ".schem"))
    W, H, L = d["dims"]
    blocks = {p: s for p, s in d["blocks"].items() if s != "minecraft:air"}
    floor = {p: s for p, s in blocks.items() if p[1] == 0}
    above = {p: s for p, s in blocks.items() if p[1] > 0}

    counts = collections.Counter(short(s) for s in blocks.values())
    # legend rows: role rows first, then each carriageway material
    legend, seen = [], set()
    lum = {}
    for (x, y, z), state in blocks.items():
        n = short(state)
        r = role(n)
        if r:
            if r[1] not in seen:
                seen.add(r[1])
                legend.append((r[0], r[1], sum(1 for s in blocks.values()
                                               if role(short(s)) and role(short(s))[1] == r[1])))
        elif n in BODY and n not in lum:
            lum[n] = counts[n]
    for n in sorted(lum, key=lambda k: -lum[k]):
        legend.append((BODY[n], n, lum[n]))

    map_w, map_h = W * PX, L * PX
    panel = Image.new("RGB", (map_w, map_h), (26, 26, 30))
    px = panel.load()
    for (x, y, z), state in floor.items():
        n = short(state)
        r = role(n)
        rgb = r[0] if r else BODY.get(n, DEFAULT_BODY)
        for dx in range(PX):
            for dz in range(PX):
                px[x * PX + dx, z * PX + dz] = rgb
    # what stands on the road: fences as white dots, lanterns as warm dots
    for (x, y, z), state in above.items():
        n = short(state)
        r = role(n)
        if not r:
            continue
        cx, cz = x * PX + PX // 2, z * PX + PX // 2
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if 0 <= cx + dx < map_w and 0 <= cz + dz < map_h:
                    px[cx + dx, cz + dz] = r[0]

    f_title, f_sub = font(28, True), font(16)
    f_leg, f_small, f_tiny = font(15), font(14, True), font(13)
    pad, leg_w, head, foot = 22, 400, 86, 86
    sheet = Image.new("RGB", (pad * 3 + map_w + leg_w, head + map_h + foot), BG)
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 16), "Othplein — roof-level road, rebuilt as if no building stood on it",
            font=f_title, fill=FG)
    dr.text((pad, 54),
            f"floor y126 (storey 9) · {len(blocks):,} blocks · cross-section "
            "leaves 1 · glowstone 1 · body 3 · glowstone 1 · leaves 1 · fences and lanterns kept",
            font=f_sub, fill=DIM)

    mx, my = pad, head
    sheet.paste(panel, (mx, my))
    dr.rectangle([mx - 1, my - 1, mx + map_w, my + map_h], outline=(58, 58, 68))

    lx, ly = mx + map_w + pad, head + 2
    right = lx + leg_w - pad
    dr.text((lx, ly), "legend", font=f_small, fill=FG)
    dr.text((right - 46, ly), "blocks", font=f_small, fill=FG)
    ly += 24
    for rgb, label, n in legend:
        dr.rectangle([lx, ly + 3, lx + 14, ly + 17], fill=rgb, outline=(70, 70, 80))
        lab = label if len(label) <= 32 else label[:31] + "…"
        dr.text((lx + 22, ly), lab, font=f_leg, fill=FG)
        num = f"{n:,}"
        dr.text((right - dr.textlength(num, font=f_leg), ly), num, font=f_leg, fill=DIM)
        ly += 21

    ly += 14
    dr.line([(lx, ly - 6), (right, ly - 6)], fill=(60, 60, 70))
    for line in ("Rebuilt, not copied: the street network is read from the",
                 "save, healed where a building cut through it, thinned to",
                 "its centreline and stamped at the fixed 7-wide profile —",
                 "so no notch or gap the buildings made survives. Paving is",
                 "the world's own; a bridged cell takes the nearest",
                 "street's material; empty lanes take the road's ids.",
                 "",
                 "/tp @s -200 126 250",
                 "//schem load othplein_roads_y126_kit",
                 "//paste"):
        dr.text((lx, ly), line, font=f_tiny, fill=DIM)
        ly += 20

    sx, sy = pad, my + map_h + 28
    dr.line([(sx, sy), (sx + 16 * PX, sy)], fill=FG, width=3)
    dr.line([(sx, sy - 5), (sx, sy + 5)], fill=FG, width=3)
    dr.line([(sx + 16 * PX, sy - 5), (sx + 16 * PX, sy + 5)], fill=FG, width=3)
    dr.text((sx - 4, sy + 9), "0", font=f_tiny, fill=DIM)
    dr.text((sx + 16 * PX - 34, sy + 9), "16 blocks", font=f_tiny, fill=DIM)
    ax = sx + 16 * PX + 90
    dr.polygon([(ax, sy - 22), (ax - 8, sy - 2), (ax + 8, sy - 2)], fill=FG)
    dr.text((ax - 4, sy + 4), "N", font=f_small, fill=FG)
    dr.text((ax + 26, sy - 4), "+x east · +z south · north up",
            font=f_tiny, fill=DIM)

    sheet.save(OUT)
    print(OUT, sheet.size, "legend rows:", len(legend))
    print("extent", W, "x", L, "blocks at", PX, "px/block")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
