"""tex.py — texture cache + per-face UV sampling + layering + tint, from the pack stack.

Textures are RGBA numpy arrays at their native game resolution (16×16 everywhere
here unless a pack ships HD). `sample()` maps a face's uv rect onto the texture
like the game's block renderer: UV (0,0) is the top-left of the texture, v grows
towards the bottom of the block texture.

Tint is fixed-biome (plains) per PRD P2 deferral — colormap work stays out.
"""
from __future__ import annotations

import io
import re

import numpy as np

try:
    from PIL import Image
except ImportError:  # pragma: no cover - Pillow is a verified dependency
    Image = None

# The game's grass/leaf/water tint at a plains biome, multiplied onto tinted faces.
_PLAINS_GRASS = (145, 189, 89)          # minecraft plains grass color
_PLAINS_FOLIAGE = (119, 171, 47)
_PLAINS_WATER = (63, 118, 228)

_TINT_NAME_RE = re.compile(r"(grass|leaves|fern|vine|water|stem|foliage)")


class Tex:
    def __init__(self, stack):
        self._stack = stack
        self._cache: dict = {}          # texture name -> ndarray (H,W,4) uint8

    # -- loading --------------------------------------------------------
    def get(self, tex_name: str | None):
        """-> (np.ndarray|None, is_tinted_bool) for 'minecraft:block/x'."""
        if tex_name is None:
            return None, False
        if tex_name in self._cache:
            return self._cache[tex_name]
        raw = self._stack._tex_raw(tex_name)
        if raw is None:
            self._cache[tex_name] = (None, False)
            return None, False
        img = np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA"), dtype=np.uint8)
        tinted = bool(_TINT_NAME_RE.search(tex_name.split("/")[-1])) \
            or tex_name.endswith(("leaves", "grass_block_side_overlay", "grass"))
        self._cache[tex_name] = (img, tinted)
        return self._cache[tex_name]

    # -- the main entry point -------------------------------------------
    def sample(self, tex_name: str | None, uv_rect, size: tuple | None = None,
               tint: bool = False, tint_rgb=None, face: str = "", rotation: int | None = None):
        """-> (H,W,4) uint8 RGBA for a face's uv rect, resampled to `size`.

        uv_rect is (u0,v0,u1,v1) in 0..16 units; when the face carries no uv the
        rect is (0,0,16,16).  rotation: the face's texture rotation, clockwise degrees
        as in the model JSON (and as a variant's y turns a top face without uvlock).
        """
        img, was_tinted = self.get(tex_name)
        if img is None:
            return None
        u0, v0, u1, v1 = uv_rect
        # a model may mirror a face by giving its uv backwards ([0, 16, 16, 0]: the
        # spruce trapdoor's panel): sample the sorted rect, then mirror the texels —
        # slicing it as given came back empty and drew the placeholder checker
        flip_u, flip_v = u1 < u0, v1 < v0
        u0, u1 = sorted((u0, u1))
        v0, v1 = sorted((v0, v1))
        th, tw = img.shape[:2]
        # texture-units -> texel space (one unit = one 16th of a vanilla texture)
        sx, sy = tw / 16.0, th / 16.0
        x0, y0 = int(round(u0 * sx)), int(round(v0 * sy))
        x1, y1 = max(x0 + 1, int(round(u1 * sx))), max(y0 + 1, int(round(v1 * sy)))
        tile = img[y0:y1, x0:x1]
        if tile.size == 0:
            return None
        if flip_u:
            tile = tile[:, ::-1]
        if flip_v:
            tile = tile[::-1]
        if rotation and rotation % 360:
            tile = np.rot90(tile, -((rotation % 360) // 90))
        if size is not None and tuple(tile.shape[:2]) != tuple(size):
            from PIL import Image as _I
            tile = np.asarray(_I.fromarray(tile).resize((size[1], size[0]),
                                                        _I.Resampling.NEAREST))
        if tint and was_tinted:
            rgb = tint_rgb or _PLAINS_GRASS
            a = tile[..., 3:4].astype(np.float32) / 255.0
            base = tile[..., :3].astype(np.float32)
            mixed = base * (np.asarray(rgb, dtype=np.float32) / 255.0) * 2.0
            tile = np.concatenate([np.clip(mixed, 0, 255).astype(np.uint8),
                                   tile[..., 3:]], axis=-1)
        return tile

    # -- placeholders ----------------------------------------------------
    def placeholder_rgba(self, label_ok: bool = True):
        """Checkerboard used for unrenderable/block-entity cells."""
        key = "?"
        if key in self._cache:
            return self._cache[key][0]
        # 8×8 two-tone checker
        a = np.full((8, 8, 4), 200, np.uint8)
        a[..., :3] = (90, 90, 90)
        a[::2, 1::2, :3] = (140, 60, 60)
        a[1::2, ::2, :3] = (140, 60, 60)
        a[..., 3] = 255
        self._cache[key] = (a, False)
        return a

    # -- tint data --------------------------------------------------------
    def plains_tint(self, kind: str = "grass"):
        return {"grass": _PLAINS_GRASS,
                "foliage": _PLAINS_FOLIAGE,
                "water": _PLAINS_WATER}.get(kind, _PLAINS_GRASS)
