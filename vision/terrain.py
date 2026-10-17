"""terrain.py — hypsometric + hillshaded heightmap with the surface material under it.

Input: sparse {(x,y,z): state} from worldscan over the box. Output: PIL RGBA plus
the machine-readable grids (`heights`, `materials`, `water_cells`, `legend`).

Surface definition: the ground is the highest block in a column that is not water
and whose model has an up face — something you can stand on, cut or fill. Plant
cover (grass, ferns, flowers, seagrass) has no up face and is therefore skipped
rather than hidden, and water is a *drawing* treatment of a column, not a ground
material: a water column's height and material are the seabed's, so cut/fill and
the hypsometric ramp stay meaningful under a lake.

Shading: luminance = material colour × hypsometric ramp(height) × hillshade(NW).
That is what makes elevation readable *within* one material — a flat categorical
material map has zero within-material variance.
"""
from __future__ import annotations

import numpy as np

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

import assets as assets_mod
import tex as tex_mod

WATER_RGBA = (63, 118, 228, 255)
DEFAULT_CELL_PX = 6                # one world cell -> 6 px on screen
RAMP_LO, RAMP_HI = 0.45, 1.00      # hypsometric luminance multipliers
SHADE_LO, SHADE_HI = 0.78, 1.00    # hillshade modulation of the ramp (NW light)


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


def shade_factor(heights) -> np.ndarray:
    """-> per-cell luminance factor: hypsometric ramp x hillshade.

    The ramp is the dominant term (0.45..1.00 over the box's height range) and the
    NW hillshade modulates it (0.78..1.00), so luminance tracks elevation *within*
    one material while slopes and pits still read. The factor never exceeds 1.0, so
    a bright texture cannot clip its own relief away.
    """
    h = np.asarray(heights, dtype=np.float32)
    lo, hi = float(h.min()), float(h.max())
    t_rel = (h - lo) / max(1.0, hi - lo)
    light = np.clip(hillshade(heights), 0.45, 1.15)
    shade = (light - 0.45) / 0.70
    return (RAMP_LO + (RAMP_HI - RAMP_LO) * t_rel) * (SHADE_LO + (SHADE_HI - SHADE_LO) * shade)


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

    The image is exactly (w*cell, h*cell): the caption, the colour key and the
    scale bar are drawn *over* the map's lower edge, so every screen cell still
    maps to its world cell for a caller measuring pixels against the grids.

    box: the world (x0, x1, z0, z1) the grid was read from, for the coordinate
    annotation.

    doc = {"heights": [[int per (x,z)]], "materials": [[id per (x,z)]],
           "water_cells": int, "legend": {...}, "shaded": True, "cell_px": int,
           "y_min": int, "y_max": int} — plus box/size/caption when known.
    """
    w, h = dims
    stack = stack or assets_mod.Stack.from_instance()
    t = tex_mod.Tex(stack)
    heights, mats, water, tops = surface(blocks, w, h, stack)
    y_min, y_max = int(heights.min()), int(heights.max())
    factor = shade_factor(heights)

    img = np.zeros((h, w, 4), np.uint8)
    for z in range(h):
        for x in range(w):
            state = tops.get((x, z))
            base = (np.array([90, 90, 96], np.float32) if state is None
                    else _face_colour(t, stack, state))
            if (x, z) in water:
                base = np.array(WATER_RGBA[:3], np.float32)
            img[z, x] = (*np.clip(base * float(factor[z, x]), 0, 255).astype(np.uint8), 255)

    if Image is None:                                # pragma: no cover
        legend = _legend(water, y_min, y_max)
        return None, {"heights": heights.tolist(), "materials": mats,
                      "water_cells": len(water), "legend": legend, "shaded": True,
                      "cell_px": cell, "y_min": y_min, "y_max": y_max}
    out = Image.fromarray(img, "RGBA").resize(
        (w * cell, h * cell), Image.Resampling.NEAREST)
    doc = {"heights": heights.tolist(), "materials": mats, "water_cells": len(water),
           "legend": _legend(water, y_min, y_max), "shaded": True,
           "cell_px": cell, "y_min": y_min, "y_max": y_max,
           "size": [w, h], "scale_bar_blocks": scale_bar_blocks}
    if box:
        doc["box"] = list(box)
    doc["caption"] = _caption(doc, box)
    if scale_bar_blocks > 0:
        from PIL import ImageDraw
        d = ImageDraw.Draw(out)
        # top-left, clear of the caption panel along the bottom edge
        bx, by = cell, cell
        bw, bh = scale_bar_blocks * cell, max(3, cell // 2)
        d.rectangle([bx - 1, by - 1, bx + bw, by + bh], outline=(12, 12, 14, 255),
                    fill=(240, 240, 245, 255))
        for i in (0, scale_bar_blocks):
            d.line([bx + i * cell, by - cell // 2, bx + i * cell, by + bh + cell // 2],
                   fill=(240, 240, 245, 255), width=2)
    if Image is not None:
        import raster as raster_mod
        out = raster_mod.annotate(
            out, doc["caption"],
            {k: v for k, v in doc["legend"].items() if str(v).startswith("#")},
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
        f"scale 1 cell = {doc['cell_px']} px, scale bar = "
        f"{doc['scale_bar_blocks']} cells",
        f"water columns {doc['water_cells']}",
        "heights/materials are the ground surface (the seabed under water); plant "
        "cover has no up face and is not drawn",
        "luminance = material colour x hypsometric ramp x NW hillshade",
    ])


def _legend(water: dict, y_min: int, y_max: int) -> dict:
    return {
        "water": "#%02x%02x%02x" % WATER_RGBA[:3],
        "ground": f"y {y_min}..{y_max}: dark -> bright (hypsometric ramp)",
        "hillshade": "NW light; luminance carries elevation within one material",
        "water_cells": f"{len(water)} columns whose top block is water "
                       f"(height/material are the seabed's)",
        "cover": "plant cover has no up face and is not drawn; "
                 "its id is the column's 'materials' entry only if it has an up face",
    }


def render_png(blocks: dict, dims: tuple, stack=None):
    """-> PIL Image only (the older entry point; `render` also returns the grids)."""
    img, _doc = render(blocks, dims, stack)
    return img
