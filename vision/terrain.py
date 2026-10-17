"""terrain.py — shaded heightmap + surface-material render of a save box.

Input: sparse {(x,y,z): state} from worldscan over the box. Output: PIL RGBA.

Height shading: a hillshade (NW light) over the highest non-air block per
column, so slopes and pits read at a glance. Materials paint through the same
pack stack as the build renderer, so a project viewer sees the same colours in
both views. Water is drawn translucent-with-blue; cliffs (≥3-block drop across
one column step) get an edge darkening.
"""
from __future__ import annotations

import numpy as np

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None

import assets as assets_mod
import tex as tex_mod


def heightmap(blocks: dict, w: int, h: int):
    """-> (top {(col_x,col_z): (y, state)}, lights np (h,w) float, heights np)."""
    top = {}
    for (x, y, z), state in blocks.items():
        cur = top.get((x, z))
        if cur is None or y > cur[0]:
            top[(x, z)] = (y, state)
    heights = np.zeros((h, w), np.float32)
    for (x, z), (y, _s) in top.items():
        if 0 <= x < w and 0 <= z < h:
            heights[z, x] = y
    # hillshade: light from NW
    dz_dx = np.zeros_like(heights)
    dz_dz = np.zeros_like(heights)
    dz_dx[:, 1:-1] = (heights[:, 2:] - heights[:, :-2]) * 0.5
    dz_dz[1:-1, :] = (heights[2:, :] - heights[:-2, :]) * 0.5
    light = np.clip(1.0 - 0.35 * dz_dx - 0.35 * dz_dz, 0.45, 1.15)
    return top, light, heights


def render_png(blocks: dict, dims: tuple):
    """-> PIL Image for the box (w,h)."""
    w, h = dims
    top, light, heights = heightmap(blocks, w, h)
    stack = assets_mod.Stack.from_instance()
    t = tex_mod.Tex(stack)
    img = np.zeros((h, w, 4), np.uint8)

    for (x, z), (y, state) in top.items():
        if not (0 <= x < w and 0 <= z < h):
            continue
        name = state.split("[")[0]
        res = stack.resolve(state)
        if isinstance(res, assets_mod.Unresolved):
            img[z, x] = (160, 60, 220, 255)
            continue
        # sample the top face of the resolved model
        tile = None
        for cub in res.cuboids:
            fc = cub.faces.get("up")
            if fc is not None:
                tile = t.sample(fc.texture, fc.uv or (0, 0, 16, 16))
                break
        if tile is None:
            img[z, x] = (128, 40, 40, 255)
            continue
        c = tile[int(tile.shape[0] / 2), int(tile.shape[1] / 2)].astype(np.float32)
        # tint grass/leaves/water fixed-plains like the build view
        base = name.rsplit(":", 1)[-1]
        if "leaves" in base or "grass" in base or "fern" in base:
            c[:3] = c[:3] * (np.array(t.plains_tint("foliage"), np.float32) / 255.0) * 2
        if "water" in name:
            c = np.array([63, 118, 228, 200], np.float32)
        c[:3] = np.clip(c[:3] * light[z, x], 0, 255)
        img[z, x] = c.astype(np.uint8)

    # cliff edge shading: a column much taller than its light-side neighbour (-z)
    for (x, z) in top:
        y = heights[z, x]
        ym = heights[z - 1, x] if z > 0 else y
        if y - ym > 2:
            img[z, x, :3] = np.clip(img[z, x, :3].astype(np.float32) * 0.75, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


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
