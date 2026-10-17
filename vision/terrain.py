"""terrain.py — hypsometric + hillshaded heightmap with the surface material under it.

Input: sparse {(x,y,z): state} from worldscan over the box. Output: PIL RGBA plus
the machine-readable grids (`heights`, `materials`, `water_cells`, `legend`).

Surface definition: the ground is the highest block in a column that is not water
and whose model has an up face — something you can stand on, cut or fill. Plant
cover (grass, ferns, flowers, seagrass) has no up face and is therefore skipped
rather than hidden, and water is a *drawing* treatment of a column, not a ground
material: a water column's height and material are the seabed's, so cut/fill and
the hypsometric ramp stay meaningful under a lake.

Shading: luminance = material colour × hypsometric band(height) × hillshade(NW).
The bands are discrete — BAND_Y blocks tall, each named by its world y range in
the legend — but inside a band the multiplier still rises with height. So
luminance stays monotone in height and the within-material relief the gate
measures survives, while the map reads as terraces a human can cut or fill
along. Contour lines every CONTOUR_Y blocks sit on *cell boundaries*, never on a
cell centre, so a caller sampling the grid still gets that cell's own colour.
"""
from __future__ import annotations

import collections
import math

import numpy as np

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

import assets as assets_mod
import tex as tex_mod

WATER_RGBA = (63, 118, 228, 255)
DEFAULT_CELL_PX = 8                # one world cell -> 8 px on screen
BAND_Y = 8                         # hypsometric band height, in world blocks
CONTOUR_Y = 4                      # contour interval, in world blocks
INDEX_EVERY = 5                    # every 5th contour (20 blocks) is an index contour
BAND_LO, BAND_HI = 0.22, 1.00      # luminance multipliers: darkest .. brightest band
WITHIN = 0.40                      # fraction of a band's step that is a continuous rise
SHADE_LO, SHADE_HI = 0.78, 1.00    # hillshade modulation of the bands (NW light)


def _name(state: str) -> str:
    return state.split("[")[0]


def _up_face(res) -> bool:
    return any("up" in c.faces for c in getattr(res, "cuboids", ()))


# ---------------------------------------------------------------- the grids

def surface(blocks: dict, w: int, h: int, stack):
    """One pass over the column tops -> (heights, materials, water, tops).

    heights[z, x]   int32 y of the ground surface (0 where the column is empty);
    materials[z][x] its block id, or "minecraft:water" when no ground was found
                    under the water; "minecraft:air" for an empty column;
    water[(x, z)]   = (water surface y, seabed y) for a column whose top block is
                    water — the water surface is what the picture draws;
    tops[(x, z)]    = the ground state string (to sample its texture).
    """
    bycol: dict = {}
    for (x, y, z), state in blocks.items():
        if 0 <= x < w and 0 <= z < h:
            bycol.setdefault((x, z), []).append((y, state))

    heights = np.zeros((h, w), np.int32)
    mats = [["minecraft:air"] * w for _ in range(h)]
    water: dict = {}
    tops: dict = {}
    up_cache: dict = {}
    for (x, z), col in bycol.items():
        col.sort(reverse=True)                    # highest block first
        ground = None                             # (y, state) of the ground
        water_y = None
        for y, state in col:
            if "water" in state:
                if water_y is None:
                    water_y = y
                continue
            if ground is None:
                known = up_cache.get(state)
                if known is None:
                    known = up_cache[state] = _up_face(stack.resolve(state))
                if known:
                    ground = (y, state)
                    break
        if ground is None and water_y is None:
            continue
        if water_y is not None:
            water[(x, z)] = (water_y, ground[0] if ground else None)
        if ground is not None:
            heights[z, x] = ground[0]
            mats[z][x] = _name(ground[1])
            tops[(x, z)] = ground[1]
        else:
            heights[z, x] = water_y
            mats[z][x] = "minecraft:water"
    return heights, mats, water, tops


def hillshade(heights) -> np.ndarray:
    """Light from the NW over the height grid -> luminance factor (0.45..1.15)."""
    dz_dx = np.zeros_like(heights, dtype=np.float32)
    dz_dz = np.zeros_like(heights, dtype=np.float32)
    dz_dx[:, 1:-1] = (heights[:, 2:] - heights[:, :-2]) * 0.5
    dz_dz[1:-1, :] = (heights[2:, :] - heights[:-2, :]) * 0.5
    return np.clip(1.0 - 0.35 * dz_dx - 0.35 * dz_dz, 0.45, 1.15)


def band_y_for(y_min: int, y_max: int, want: int = 10) -> int:
    """-> a band height giving about `want` bands over the range, rounded up to a
    multiple of the contour interval so band edges and index contours line up."""
    span = max(1, int(y_max) - int(y_min) + 1)
    step = max(1, math.ceil(span / want))
    return max(CONTOUR_Y, math.ceil(step / CONTOUR_Y) * CONTOUR_Y)


def band_steps(heights, band_y: int | None = None):
    """-> (band_y, first, last): the discrete bands this grid's heights land in.

    Bands are aligned to world y (y // band_y), so a band's number means the same
    thing in every render of the same world and the legend can name real y ranges.
    """
    h = np.asarray(heights, np.float32)
    if band_y is None:
        band_y = band_y_for(float(h.min()), float(h.max()))
    b = np.floor(h / float(band_y)).astype(np.int32)
    return int(band_y), int(b.min()), int(b.max())


def band_level(band, first: int, last: int, frac):
    """-> luminance multiplier for a band index + position inside the band.

    A step per band (so the bands read as terraces) plus a continuous rise of
    WITHIN of one step inside the band, so the mapping is monotone in height and
    the gate's luminance-vs-height correlation stays intact. A flat grid (one
    band) gets the whole range back instead of one colour.
    """
    n = max(1, last - first)
    return BAND_LO + (BAND_HI - BAND_LO) * (
        (band - first) + WITHIN * frac) / (n - 1 + WITHIN)


def shade_factor(heights, band_y: int | None = None) -> np.ndarray:
    """-> per-cell luminance factor: hypsometric band x hillshade.

    The band step is the dominant term and the NW hillshade modulates it
    (0.78..1.00), so luminance tracks elevation *within* one material — a flat
    categorical material map has zero within-material variance — while the band
    edges and the hillshade still read as slopes. The factor never exceeds 1.0,
    so a bright texture cannot clip its own relief away.
    """
    h = np.asarray(heights, np.float32)
    band_y, first, last = band_steps(heights, band_y)
    band = np.clip(np.floor(h / float(band_y)), first, last)
    frac = np.clip((h - band * band_y) / float(band_y), 0.0, 1.0)
    level = band_level(band, first, last, frac)
    light = np.clip(hillshade(heights), 0.45, 1.15)
    shade = (light - 0.45) / 0.70
    return level * (SHADE_LO + (SHADE_HI - SHADE_LO) * shade)


def heightmap(blocks: dict, w: int, h: int):
    """-> (top {(col_x,col_z): (y, state)}, light np (h,w), heights np).

    The raw highest-block helper (water included, cover included); `surface()`
    is the one the terrain view draws, because it separates ground from cover
    and water. Kept for callers that want the naive column top.
    """
    top = {}
    for (x, y, z), state in blocks.items():
        cur = top.get((x, z))
        if cur is None or y > cur[0]:
            top[(x, z)] = (y, state)
    heights = np.zeros((h, w), np.float32)
    for (x, z), (y, _s) in top.items():
        if 0 <= x < w and 0 <= z < h:
            heights[z, x] = y
    return top, hillshade(heights), heights


def materials(blocks: dict, dims: tuple):
    """-> (h, w) uint8 category grid for machine checks: 0 none, 1 stone,
    2 dirt/grass, 3 wood, 4 water, 5 other."""
    top, _light, _heights = heightmap(blocks, dims[0], dims[1])
    out = np.zeros((dims[1], dims[0]), np.uint8)
    for (x, z), (y, state) in top.items():
        base = state.split("[")[0]
        if "water" in base:
            out[z, x] = 4
        elif any(k in base for k in ("grass", "dirt", "moss", "podzol", "mud")):
            out[z, x] = 2
        elif any(k in base for k in ("_log", "_planks", "_wood")):
            out[z, x] = 3
        elif any(k in base for k in ("stone", "cobble", "gravel", "andesite", "diorite",
                                     "granite", "deepslate", "terracotta", "sandstone")):
            out[z, x] = 1
        else:
            out[z, x] = 5
    return out


# ---------------------------------------------------------------- the picture

def _face_colour(t, stack, state: str):
    """The top-face texel of a surface state (plains tint on foliage), RGB float."""
    res = stack.resolve(state)
    if isinstance(res, assets_mod.Unresolved):
        return np.array([160, 60, 220], np.float32)
    for cub in res.cuboids:
        fc = cub.faces.get("up")
        if fc is None:
            continue
        tile = t.sample(fc.texture, fc.uv or (0, 0, 16, 16))
        if tile is None:
            break
        c = tile[tile.shape[0] // 2, tile.shape[1] // 2].astype(np.float32)[:3]
        base = _name(state).rsplit(":", 1)[-1]
        if "leaves" in base or "grass" in base or "fern" in base:
            c = c * (np.array(t.plains_tint("foliage"), np.float32) / 255.0) * 2
        return np.clip(c, 0, 255)
    return np.array([128, 40, 40], np.float32)          # texture hole: never silent


def render(blocks: dict, dims: tuple, stack=None, cell: int = DEFAULT_CELL_PX,
           box: tuple | None = None, scale_bar_blocks: int = 16):
    """-> (PIL Image, doc) for the box (w, h).

    The map occupies exactly (w*cell, h*cell). The caption, the colour key, the
    scale bar, the north arrow and the contour lines are all drawn *over* it, and
    the contour lines sit on cell boundaries — so every screen cell still maps to
    its world cell for a caller measuring pixels against the grids.

    box: the world (x0, x1, z0, z1) the grid was read from — what the edge
    coordinate ticks need, so a feature on the map can be named in the world.

    doc = {"heights": [[int per (x,z)]], "materials": [[id per (x,z)]],
           "water_cells": int, "legend": {...}, "shaded": True, "cell_px": int,
           "y_min": int, "y_max": int, "band_y": int, "bands": [{y0,y1,rgb}],
           "contour_y": int, "index_contour_y": int} — plus box/size/caption.
    """
    w, h = dims
    stack = stack or assets_mod.Stack.from_instance()
    t = tex_mod.Tex(stack)
    heights, mats, water, tops = surface(blocks, w, h, stack)
    y_min, y_max = int(heights.min()), int(heights.max())
    band_y, b_first, b_last = band_steps(heights)
    factor = shade_factor(heights, band_y)

    # one representative state per surface material: the map draws its top face,
    # so the legend swatch is that same texel at full brightness
    rep: dict = {}
    for _cell, state in tops.items():
        rep.setdefault(_name(state), state)
    rep_rgb = {name: np.asarray(_face_colour(t, stack, state)[:3], np.float32)
               for name, state in rep.items()}
    rep_rgb.setdefault("minecraft:water", np.array(WATER_RGBA[:3], np.float32))
    swatch = {name: _hex_rgb(rgb) for name, rgb in rep_rgb.items()}
    counts = collections.Counter(m for row in mats for m in row)
    modal = counts.most_common(1)[0][0] if counts else "minecraft:grass_block"
    bands = _band_doc(band_y, b_first, b_last, rep_rgb.get(modal))

    img = np.zeros((h, w, 4), np.uint8)
    for z in range(h):
        for x in range(w):
            state = tops.get((x, z))
            base = (np.array([90, 90, 96], np.float32) if state is None
                    else _face_colour(t, stack, state))
            if (x, z) in water:
                base = np.array(WATER_RGBA[:3], np.float32)
            img[z, x] = (*np.clip(base * float(factor[z, x]), 0, 255).astype(np.uint8), 255)

    legend = _legend(bands, counts, swatch, len(water), y_min, y_max)
    doc = {"heights": heights.tolist(), "materials": mats, "water_cells": len(water),
           "legend": legend, "shaded": True, "cell_px": cell,
           "y_min": y_min, "y_max": y_max, "band_y": band_y, "bands": bands,
           "contour_y": CONTOUR_Y, "index_contour_y": CONTOUR_Y * INDEX_EVERY,
           "size": [w, h], "scale_bar_blocks": scale_bar_blocks}
    if box:
        doc["box"] = list(box)
    doc["caption"] = _caption(doc, box)
    if Image is None:                                # pragma: no cover
        return None, doc

    import raster as raster_mod
    from PIL import ImageDraw
    out = Image.fromarray(img, "RGBA").resize(
        (w * cell, h * cell), Image.Resampling.NEAREST)
    dr = ImageDraw.Draw(out)
    font = raster_mod.default_font(max(9, min(13, cell + 3)))
    doc["contour_segments"] = _contours(dr, heights, cell, font=font)
    doc["coord_labels"] = _coords(dr, cell, (w, h), box, font) if box else 0
    if scale_bar_blocks > 0:
        _scale_bar(dr, cell, scale_bar_blocks, top=DECOR_TOP)
    _north_arrow(dr, out.width, cell, font, top=DECOR_TOP)
    out = raster_mod.annotate(
        out, doc["caption"],
        {k: v for k, v in legend.items() if str(v).startswith("#")},
        overlay=True, bg=(10, 10, 14, 170))
    return out, doc


def _caption(doc: dict, box) -> str:
    """The scale + coordinate annotation drawn into the map (same text facility
    as the build caption)."""
    where = (f"box x {box[0]}..{box[1]}, z {box[2]}..{box[3]}" if box else
             f"grid {doc['size'][0]}x{doc['size'][1]}")
    return " | ".join([
        f"vision terrain — {where} ({doc['size'][0]}x{doc['size'][1]} cells), "
        f"y {doc['y_min']}..{doc['y_max']}",
        f"1 cell = {doc['cell_px']} px, bar = {doc['scale_bar_blocks']} cells; "
        f"north up (-z), +x right; top ticks = world x, left ticks = world z",
        f"{len(doc['bands'])} bands of {doc['band_y']} y-blocks; contour every "
        f"{doc['contour_y']}, index every {doc['index_contour_y']} (labelled); "
        f"water columns {doc['water_cells']}",
        "ground surface (the seabed under water); plant cover has no up face and is "
        "not drawn; luminance = material colour x band x NW hillshade",
    ])


def _legend(bands, counts, swatch: dict, water_n: int, y_min: int, y_max: int) -> dict:
    """-> the map's colour key and explanation.

    Every value that is "#rrggbb" is drawn as a swatch beside its key (see
    raster.annotate); the rest is prose for render.json. The bands come first,
    because elevation is what the map is for; then every material that actually
    appears, with the number of cells it grounds — so a lone white speck is not
    a mystery.
    """
    out = {f"y {b['y0']}..{b['y1']}": b["rgb"] for b in bands}
    out[f"water {water_n}"] = _hex_rgb(np.array(WATER_RGBA[:3], np.float32))
    for name, n in counts.most_common():
        out[f"{name.split(':')[-1]} {n}"] = swatch.get(name, "#808080")
    if bands:
        out["bands"] = (f"elevation is {len(bands)} discrete bands of "
                        f"{bands[0]['y1'] - bands[0]['y0'] + 1} blocks; a band swatch "
                        f"is that band applied to the commonest material")
    out["contours"] = (f"a contour every {CONTOUR_Y} blocks; every {INDEX_EVERY}th "
                       f"({CONTOUR_Y * INDEX_EVERY}) is an index contour — thicker "
                       f"and labelled with its y")
    out["hillshade"] = "NW light; luminance carries elevation within one material"
    out["ground"] = (f"y {y_min}..{y_max} is the ground surface (the seabed under "
                     f"water); plant cover has no up face and is not drawn")
    return out


def render_png(blocks: dict, dims: tuple, stack=None):
    """-> PIL Image only (the older entry point; `render` also returns the grids)."""
    img, _doc = render(blocks, dims, stack)
    return img


# ---------------------------------------------------------------- decoration
#
# Everything here is drawn on the *upscaled* map. The contour lines keep off the
# centre of a cell because a caller reading a cell from the PNG samples that
# pixel; the labels and the compass do not, so they are kept few and small.

DECOR_TOP = 22                     # below the row of top-edge coordinate labels


def _hex_rgb(rgb) -> str:
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, round(float(c))))) for c in rgb[:3])


def _band_doc(band_y: int, first: int, last: int, ref) -> list:
    """-> [{y0, y1, rgb}] — one entry per band: its world y range, and the colour
    that band paints `ref` (the commonest material, so the key matches the map)."""
    base = np.asarray(ref if ref is not None else (190, 190, 190), np.float32)[:3]
    return [{"y0": i * band_y, "y1": i * band_y + band_y - 1,
             "rgb": _hex_rgb(np.clip(base * float(band_level(i, first, last, 0.35)), 0, 255))}
            for i in range(first, last + 1)]


def _coord_step(size: int, want: int = 6) -> int:
    """-> a round world-coordinate interval giving about `want` edge labels."""
    for s in (8, 16, 32, 64, 128, 256):
        if size / s <= want:
            return s
    return 512


def _coords(dr, cell: int, dims: tuple, box, font) -> int:
    """World-coordinate ticks down the left (z) and along the top (x) edge.

    -> how many labels were drawn. Without these a feature on the map cannot be
    named as a world position, which is the point of a terrain view. A label that
    would run off the map is pulled back inside it; the top-left corner belongs to
    the x label, so the z labels start one tick down.
    """
    w, h = dims
    px_w, px_h = w * cell, h * cell
    x0, _x1, z0, _z1 = box
    step = _coord_step(max(w, h))
    fg, bg = (235, 235, 240, 255), (10, 10, 14, 200)
    n = 0

    def label(text, ax, ay, tick):
        nonlocal n
        bb0 = dr.textbbox((0, 0), text, font=font)
        tw, th = bb0[2] - bb0[0], bb0[3] - bb0[1]
        ax = min(ax, max(0, px_w - 2 - tw))
        ay = min(ay, max(0, px_h - 2 - th))
        bb = dr.textbbox((ax, ay), text, font=font)
        dr.rectangle([bb[0] - 2, bb[1] - 2, bb[2] + 2, bb[3] + 2], fill=bg)
        dr.text((ax, ay), text, fill=fg, font=font)
        dr.rectangle(tick, fill=(10, 10, 14, 235))
        n += 1

    for i in range(0, w, step):
        label(str(int(x0) + i), i * cell + 4, 6, [i * cell, 0, i * cell + 3, 5])
    for j in range(step, h, step):
        label(str(int(z0) + j), 4, j * cell + 4, [0, j * cell, 5, j * cell + 3])
    return n


def _scale_bar(dr, cell: int, blocks: int, top: int) -> None:
    """A 0..blocks bar, top-left, below the coordinate-label row."""
    x, w = cell, blocks * cell
    bh = max(3, cell // 2)
    dr.rectangle([x - 1, top - 1, x + w, top + bh], outline=(12, 12, 14, 255),
                 fill=(240, 240, 245, 255))
    for i in (0, blocks):
        dr.line([x + i * cell, top - cell // 2, x + i * cell, top + bh + cell // 2],
                fill=(240, 240, 245, 255), width=2)


def _north_arrow(dr, width_px: int, cell: int, font, top: int) -> None:
    """The compass rose, top-right. Plan view puts north (-z) at the top."""
    size = max(16, cell * 2)
    x1, x0 = width_px - 6, width_px - 6 - size
    dr.rectangle([x0 - 8, top - 4, x1 + 6, top + size + 24], fill=(10, 10, 14, 195))
    cx, apex = (x0 + x1 - 2) // 2, top
    dr.polygon([(cx, apex), (cx - size // 2, apex + size), (cx + size // 2, apex + size)],
               fill=(240, 240, 245, 255), outline=(12, 12, 14, 255))
    dr.text((cx - 4, apex + size + 3), "N", fill=(240, 240, 245, 255), font=font)


def _contours(dr, heights, cell: int, contour: int = CONTOUR_Y,
              index_every: int = INDEX_EVERY, font=None) -> int:
    """Contour lines on the upscaled map -> the number of segments drawn.

    A segment goes on the *boundary* between two neighbours whose heights straddle
    a contour level, so it falls between pixel columns/rows and never on a cell
    centre. Index contours (multiples of contour x index_every) are thicker and
    each is labelled once with its y.
    """
    h, w = heights.shape
    segs = 0
    labelled: set = set()
    labels: list = []

    def stroke(x, y, vertical, lv):
        nonlocal segs
        index = lv % (contour * index_every) == 0
        lw = 2 if index else 1
        col = (14, 14, 18, 225) if index else (26, 26, 32, 150)
        if vertical:
            px = x * cell - lw // 2
            dr.rectangle([px, y * cell, px + lw - 1, (y + 1) * cell - 1], fill=col)
        else:
            py = y * cell - lw // 2
            dr.rectangle([x * cell, py, (x + 1) * cell - 1, py + lw - 1], fill=col)
        segs += 1
        if index and lv not in labelled:
            labelled.add(lv)
            labels.append((lv, x * cell + 3, y * cell + 2))

    def crossed(a: int, b: int) -> list:
        lo, hi = (a, b) if a <= b else (b, a)
        lv = (lo // contour + 1) * contour
        out = []
        while lv <= (hi // contour) * contour:
            out.append(lv)
            lv += contour
        return out

    for z in range(h):
        for x in range(w):
            hv = int(heights[z, x])
            if x > 0:
                for lv in crossed(hv, int(heights[z, x - 1])):
                    stroke(x, z, True, lv)
            if z > 0:
                for lv in crossed(hv, int(heights[z - 1, x])):
                    stroke(x, z, False, lv)
    if font is not None:
        for lv, px, py in labels:
            bb = dr.textbbox((px, py), str(lv), font=font)
            dr.rectangle([bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1],
                         fill=(10, 10, 14, 215))
            dr.text((px, py), str(lv), fill=(240, 240, 245, 255), font=font)
    return segs
