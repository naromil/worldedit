"""raster.py — orthographic quads rasterizer for block scenes.

A Scene (see scene.py) pairs a sparse block map {(x,y,z)->state} with the Stack
that resolves each state into cuboids. This module:

  * projects cuboid faces into one of five cameras (plan / NE / NW / SE / SW);
  * sorts whole CELLS by depth along the camera direction (cuboids never
    interpenetrate across cells, so cell ordering is exact — PRD §3.3);
  * culls faces against the sampled neighbour cell via each face's `cullface`;
  * fills each face's *projected quad*: under the ortho camera a face's rectangle
    projects to a parallelogram (a rhombus for a top face in isometric), so the
    fill is the quad itself — one affine inverse map from screen pixels back to
    face coordinates, not the quad's bounding rectangle. Filling the bbox instead
    paints a perfect rectangle per cell and makes a block read as a 2-D icon;
  * (optional) darkens each face's own outline by one pixel, inside the face, so
    a mass of same-material blocks reads as separate volumes;
  * shades flat: up 1.0 down 0.5 N/S 0.8 E/W 0.6 (the game's own factors);
  * ghosts (desaturate + alpha) whatever the caller marks as background, i.e.
    the site's existing blocks under a design.
"""
from __future__ import annotations

import math

import numpy as np

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover — Pillow is a verified dependency
    Image = None

import assets as assets_mod
import tex as tex_mod

FACE_SHADE = {"up": 1.0, "down": 0.5, "north": 0.8, "south": 0.8,
              "west": 0.6, "east": 0.6}
YAW_PRESETS = ("plan", "NE", "NW", "SE", "SW")

# --paint verdict: one colour per kind. The key is rendered into the image and
# mirrored in render.json's meta.legend, so a picture is never read colour-blind.
VERDICT_COLORS = {
    "already_in_world": (120, 200, 140, 255),
    "state_mismatch": (255, 64, 200, 255),
    "collide": (255, 96, 96, 255),
    "unsupported": (255, 176, 64, 255),
    "unresolved": (170, 80, 240, 255),
    "unrenderable": (150, 150, 170, 255),
    "faceless": (200, 120, 90, 255),
    "placeholder": (110, 110, 140, 255),
    "inferred": (90, 170, 255, 255),
    "mirror": (255, 240, 90, 255),
    "ok": (255, 255, 255, 255),
}

# --paint diff: the four categories of "the design against the world it is being
# built in". Every one is drawn *opaque* — the view exists to compare, so no
# ghost alpha may mute a category, not even the world's own surplus — and the key
# is written into the image and mirrored in render.json's meta.legend.
# match/differs deliberately reuse the verdict paint's already_in_world /
# state_mismatch colours: the two views name the same cells.
DIFF_COLORS = {
    "match": (120, 200, 140, 255),      # the world holds that cell identically
    "differs": (255, 64, 200, 255),     # the world holds it with another state
    "missing": (255, 200, 60, 255),     # in the design, not in the world
    "extra": (110, 150, 235, 255),      # in the world, not in the design
}


def hex_color(rgba) -> str:
    return "#%02x%02x%02x" % tuple(rgba[:3])


def color_map(paint: str) -> dict:
    """-> the flat RGBA palette a paint mode draws its kinds in."""
    return DIFF_COLORS if paint == "diff" else VERDICT_COLORS


def legend(paint: str = "verdict") -> dict:
    """-> {kind: '#rrggbb'} key for a flat paint mode, in report order."""
    return {k: hex_color(v) for k, v in color_map(paint).items()}


def kind_color(paint: str, kind, default=None):
    """-> the flat RGBA `kind` is painted in under `paint`.

    `legend(paint)` is the same mapping, so the key drawn beside the picture and
    the pixels in it cannot disagree. An unknown kind is never guessed silently:
    it takes `default` (the caller's own neutral), else the mode's own.
    """
    palette = color_map(paint)
    if kind in palette:
        return palette[kind]
    if default is not None:
        return default
    return palette.get("ok", (128, 128, 128, 255))


def _basis(yaw: str, pitch: float | None = None):
    """-> (right[3], up[3], depth[3]) unit vectors in block space.

    The camera looks along `d` (pointing from the scene INTO the camera), so
    block positions with larger d·p are nearer the camera and paint later.
    up[1] > 0 so y up on screen stays up.

    A yaw names the octant the camera SITS IN, which is the only reading `r`, `u`
    and `d` can encode together: r = (-look_z, 0, look_x) is the horizontal
    screen-right, u is picked so +y is up on screen, and d = (look_x, 1, look_z)
    is then the direction toward the camera. NE is therefore the view from the
    north-east, seeing a block's east and north faces (see INVISIBLE_FACES).

    pitch: elevation in degrees; None keeps the isometric default of 35.264°
    (d = (±1, 1, ±1)/√3) exactly as before.
    """
    if yaw == "plan":
        # top-down: +x right, +z DOWN on screen (so north is at the top),
        # +y = nearer camera
        return (1, 0, 0), (0, 0, -1), (0, 1, 0)
    # the horizontal direction from the design origin toward the camera:
    # NE → north-east (+x,-z), NW → -x,-z, SE → +x,+z, SW → -x,+z
    look = {"NE": (1, 0, -1), "NW": (-1, 0, -1), "SE": (1, 0, 1), "SW": (-1, 0, 1)}[yaw]
    if pitch is None:
        d = np.array((look[0], 1.0, look[2]), float)   # isometric: d=(±1,1,±1)/√3
    else:
        elev = math.radians(max(0.1, min(89.9, float(pitch))))
        d = np.array((look[0] * math.cos(elev), math.sin(elev),
                      look[2] * math.cos(elev)), float)
    d /= np.linalg.norm(d)                        # view direction INTO the camera
    r = np.array((-float(look[2]), 0, float(look[0])), float)
    r /= np.linalg.norm(r)
    u = np.cross(r, d)   # points screen-UP: (-x_r)*d cross… sign checked by smoke
    return tuple(r), tuple(u), tuple(d)


class Camera:
    def __init__(self, yaw: str = "NE", px_per_block: float = 16.0, scale: float = 1.0,
                 pitch: float | None = None):
        assert yaw in YAW_PRESETS, yaw
        self.yaw = yaw
        self.ppb = float(px_per_block)
        self.scale = float(scale)
        self.pitch = pitch

    def footprint(self):
        """How many screen px one block spans horizontally/vertically."""
        r, u, _d = _basis(self.yaw, self.pitch)
        return (sum(abs(v) for v in r), sum(abs(v) for v in u))

    def cell_depth(self, cell):
        _r, _u, d = _basis(self.yaw, self.pitch)
        x, y, z = cell
        return d[0] * x + d[1] * y + d[2] * z


def project(cam: Camera, p):
    r, u, _ = _basis(cam.yaw, getattr(cam, "pitch", None))
    return (r[0] * p[0] + r[1] * p[1] + r[2] * p[2],
            u[0] * p[0] + u[1] * p[1] + u[2] * p[2])


class Canvas:
    def __init__(self, w, h, bg=(24, 24, 28, 255)):
        self.w, self.h = int(w), int(h)
        self.img = np.zeros((self.h, self.w, 4), np.uint8)
        self.img[..., :3] = bg[:3]
        self.img[..., 3] = 255
        self.mask = np.zeros((self.h, self.w), bool)   # occupied-pixel coverage

    def blit(self, x0, y0, arr, alpha=1.0, desat=0.0):
        h, w = arr.shape[:2]
        xs0, ys0 = max(0, int(x0)), max(0, int(y0))
        xs1, ys1 = min(self.w, int(x0) + w), min(self.h, int(y0) + h)
        if xs1 <= xs0 or ys1 <= ys0:
            return
        src = arr[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0].astype(np.float32)
        if desat:
            lum = src[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
            lum = lum[..., None]
            src[..., :3] = src[..., :3] * (1 - desat) + lum * desat
        if alpha < 1.0:
            src[..., 3] *= alpha
        dst = self.img[ys0:ys1, xs0:xs1].astype(np.float32)
        a = src[..., 3:4] / 255.0
        self.img[ys0:ys1, xs0:xs1] = (src * a + dst * (1 - a)).astype(np.uint8)
        self.mask[ys0:ys1, xs0:xs1] |= a[..., 0] > 0.05

    def draw_line(self, p0, p1, color=(255, 80, 80, 255), w=1):
        if Image is None:
            return
        img = Image.fromarray(self.img.copy(), "RGBA")
        dr = ImageDraw.Draw(img)
        dr.line([p0, p1], fill=color, width=w)
        self.img = np.array(img)
        self.mask |= np.zeros(self.mask.shape, bool)    # keep dtype/writability

    def to_pil(self):
        return Image.fromarray(self.img, "RGBA")


# ---------------------------------------------------------------- faces

def _corners(face, lo, hi):
    """4 corners of the named face of a (lo,hi) box in 1/16 units."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    c = {
        "down":  ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),
        "up":    ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)),
        "north": ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)),
        "south": ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)),
        "west":  ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)),
        "east":  ((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)),
    }
    return c[face]


def _span(lo, hi, c0, cw):
    """-> (start, width) of a half-open pixel span for projected interval [lo, hi]
    that belongs to a cell owning the pixel rect [c0, c0 + cw).

    Fills are half-open (low edge inclusive, high edge exclusive) so one block
    covers exactly its own pixels. A degenerate (edge-on) plane still gets one
    pixel — the game draws cursor-thin silhouettes for chains/panes seen exactly
    from the side — but it is snapped *inside* the owning cell, so a block never
    paints over its neighbour."""
    a, b = int(round(lo)), int(round(hi))
    if b <= a:
        b = a + 1
    a, b = max(a, c0), min(b, c0 + cw)
    if b <= a:                       # degenerate span at/over the cell's high edge
        if a >= c0 + cw:
            a, b = c0 + cw - 1, c0 + cw
        else:
            b = a + 1
    return a, b - a


def _resample(tile, wpx, hpx):
    """NEAREST-resample an RGBA tile to exactly (hpx, wpx) — never a mean, so a
    one-pixel stroke (chain link, pane edge) survives the squash."""
    if tile.shape[:2] == (hpx, wpx):
        return tile
    return np.asarray(Image.fromarray(tile, "RGBA").resize((wpx, hpx),
                                                           Image.Resampling.NEAREST))


_EDGE_DARKEN = 0.88
# Faces whose texture v axis runs with world -y: the tile's top row belongs at the
# face's high edge (the game draws side textures upright).
_VERTICAL_FACES = ("north", "south", "west", "east")


def _quad_fill(quad2d, tile, cellrect, canvas, edges=False, face=""):
    """Fill the projected quad `quad2d` -> (patch, x0, y0), or None when no pixel
    centre falls inside it.

    Under an orthographic camera the map from a face's plane to the screen is
    affine, so the face's rectangle projects to a parallelogram (a rhombus for a
    top face in isometric) and `quad2d[0..3]` are p0, p1, p0+E, p0+F with
    E = p1-p0 and F = p3-p0 its two edges. For every pixel centre inside, the
    single inverse of the 2x2 system [E F] recovers the face coordinates exactly
    — no per-triangle interpolation seam, no bounding-rectangle overdraw. The
    patch is built clipped to `cellrect` (the owning block's pixel rect, half-open
    like the old span fill) and to the canvas.

    `edges` darkens a one-pixel rim just inside the quad's own outline; `face`
    names the cuboid face, so a side texture is sampled with its v axis up.
    """
    (p0, p1, p2, p3) = [(float(u), float(v)) for u, v in quad2d]
    ex, ey = p1[0] - p0[0], p1[1] - p0[1]
    fx, fy = p3[0] - p0[0], p3[1] - p0[1]
    det = ex * fy - ey * fx
    if abs(det) < 1e-9:                 # edge-on plane: no area on screen at all
        return None
    th, tw = tile.shape[:2]
    xs = [p[0] for p in (p0, p1, p2, p3)]
    ys = [p[1] for p in (p0, p1, p2, p3)]
    cx, cy, cw, ch = cellrect
    x0 = max(int(math.floor(min(xs))), cx, 0)
    x1 = min(int(math.ceil(max(xs))), cx + cw, canvas.w)
    y0 = max(int(math.floor(min(ys))), cy, 0)
    y1 = min(int(math.ceil(max(ys))), cy + ch, canvas.h)
    if x1 <= x0 or y1 <= y0:
        return None
    qx = (np.arange(x0, x1) + 0.5)[None, :] - p0[0]
    qy = (np.arange(y0, y1) + 0.5)[:, None] - p0[1]
    a = (qx * fy - qy * fx) / det                       # face coords, both in (0,1)
    b = (ex * qy - ey * qx) / det
    inside = (a >= 0.0) & (a <= 1.0) & (b >= 0.0) & (b <= 1.0)
    if not inside.any():
        return None
    col = np.clip((a * tw).astype(np.intp), 0, tw - 1)
    v = (1.0 - b) if face in _VERTICAL_FACES else b
    row = np.clip((v * th).astype(np.intp), 0, th - 1)
    patch = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    patch[inside] = tile[row[inside], col[inside]]
    if edges:
        # The distance from a pixel to the edge a=const is (delta a) * |det| /
        # |F|: invert that so the rim is one pixel wide along each direction.
        inset_a = math.hypot(fx, fy) / abs(det)
        inset_b = math.hypot(ex, ey) / abs(det)
        rim = inside & ((a < inset_a) | (a > 1.0 - inset_a)
                        | (b < inset_b) | (b > 1.0 - inset_b))
        patch[rim, :3] = (patch[rim, :3] * _EDGE_DARKEN).astype(np.uint8)
    return patch, x0, y0


def _flat_quad(quad2d, tile, canvas, ox, oy, shade, alpha, desat, cellrect,
               edges=False, face=""):
    """Fill a face's projected quad, clamped to the owning cell's pixel rect.

    `quad2d` is 4 (u, v) screen-coord points; tile is (h, w, 4); `cellrect` is
    the (x, y, w, h) pixel rect of the owning block cell. The quad is filled as
    the quad (see `_quad_fill`); a quad that collapses to a sub-pixel sliver —
    a chain or pane seen exactly edge-on — falls back to the half-open span fill
    so it still paints its one-pixel silhouette."""
    exact = _quad_fill(quad2d, tile, cellrect, canvas, edges=edges, face=face)
    if exact is not None:
        patch, px, py = exact
        mul = np.array([shade, shade, shade, 1.0], np.float32)
        patch = np.clip(patch.astype(np.float32) * mul, 0, 255).astype(np.uint8)
        canvas.blit(px + ox, py + oy, patch, alpha=alpha, desat=desat)
        return (px + ox, py + oy, patch.shape[1], patch.shape[0])

    us = [p[0] for p in quad2d]
    vs = [p[1] for p in quad2d]
    cx, cy, cw, ch = cellrect
    sx, wpx = _span(min(us), max(us), cx, cw)
    sy, hpx = _span(min(vs), max(vs), cy, ch)
    tile2 = tile
    if wpx == 1 and hpx == 1:
        # 1 px both axes: pick the most opaque pixel of the strip — a squashed
        # chain/pane face is transparent almost everywhere, so a resample that
        # could pick a transparent pixel would drop it entirely
        flat = tile2.reshape(-1, 4)
        tile2 = flat[int(np.argmax(flat[:, 3]))][None, None, :]      # → (1,1,4)
    elif wpx == 1 and tile2.shape[1] > 1:
        # edge-on vertical plane: one pixel wide — sample the texture's central
        # column (a chain's stroke runs through it), then take the target height
        mid = tile2.shape[1] // 2
        tile2 = _resample(tile2[:, mid:mid + 1], wpx, hpx)
    elif hpx == 1 and tile2.shape[0] > 1:
        midr = tile2.shape[0] // 2
        tile2 = _resample(tile2[midr:midr + 1, :], wpx, hpx)
    else:
        tile2 = _resample(tile2, wpx, hpx)
    if tile2.dtype != np.uint8:
        tile2 = tile2.astype(np.uint8)
    mul = np.array([shade, shade, shade, 1.0], np.float32)
    tile2 = np.clip(tile2.astype(np.float32) * mul, 0, 255).astype(np.uint8)
    sx += ox
    sy += oy
    canvas.blit(sx, sy, tile2, alpha=alpha, desat=desat)
    return (sx, sy, wpx, hpx)


# ---------------------------------------------------------------- main

def render(scene, cam: Camera, paint: str = "material", ss: int = 1, scale: float = 1.0,
           only_y: int | None = None, arrows: bool = False, verdicts: dict | None = None,
           slice_y: int | None = None, caption: str = "", legend_key: dict | None = None,
           center=None, span: float | None = None, edges: bool = False):
    """-> (PIL Image, meta dict).

    scene: Scene (blocks, stack, ghost set, origin offsets)
    paint: 'material' | 'verdict' | 'state'
    ss:    1 | 2 | 4 supersampling then downscale.
    only_y: restrict to a design level (the level below renders ghosted).
    slice_y: clip everything above this level (see inside a room).
    caption/legend_key: text strip + verdict colour key drawn into the image.
    center/span: override the auto-fit with an explicit clip box, in blocks.
    edges: darken each face's own 1-px outline inside the face (volume readability);
           the CLI leaves it off for verdict/state diagrams and for plan view.
    """
    blocks = scene.blocks
    if not blocks:
        img = Image.new("RGBA", (64, 64), (24, 24, 28, 255))
        return img, {"cells": 0, "w": 64, "h": 64}

    # camera basis + pixel positions of every block corner; an explicit yaw on
    # this Camera wins; otherwise the scene's stored yaw
    cam = Camera(cam.yaw, px_per_block=cam.ppb, scale=scale,
                 pitch=getattr(cam, "pitch", None))
    r, u, d = _basis(cam.yaw, cam.pitch)

    # project all 8 corners; painter sort the CELLS
    cells = sorted(blocks, key=lambda c: cam.cell_depth(c))
    if slice_y is not None:
        cells = [c for c in cells if c[1] <= slice_y]
    if only_y is not None:
        cells = [c for c in cells if c[1] == only_y] + \
                sorted((c for c in cells if c[1] < only_y),
                       key=lambda c: cam.cell_depth(c))

    allpts = []
    for c in cells:
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    allpts.append(project(cam, (c[0] + sx, c[1] + sy, c[2] + sz)))
    if not allpts:
        img = Image.new("RGBA", (64, 64), (24, 24, 28, 255))
        return img, {"cells": 0, "w": 64, "h": 64}
    us = [p[0] for p in allpts]; vs = [p[1] for p in allpts]
    umin, umax = min(us), max(us)
    vmin, vmax = min(vs), max(vs)
    if center is not None and span:
        # explicit clip box: `span` blocks across, centred on `center`
        cu, cv = project(cam, tuple(center))
        umin, umax = cu - span / 2, cu + span / 2
        vmin, vmax = cv - span / 2, cv + span / 2

    ppb = cam.ppb * scale * ss
    W = int(math.ceil((umax - umin) * ppb)) + 2 * ss
    H = int(math.ceil((vmax - vmin) * ppb)) + 2 * ss
    canvas = Canvas(W, H)

    def to_px(uv):
        # v grows downward on the canvas: flip
        return ((uv[0] - umin) * ppb + ss, (vmax - uv[1]) * ppb + ss)

    # stack + tex used to draw
    stack = scene.stack
    t = tex_mod.Tex(stack)

    ghost = scene.ghost if hasattr(scene, "ghost") else set()
    origin = scene.origin if hasattr(scene, "origin") else (0, 0, 0)
    drawmeta = {"drawn": 0, "culled": 0, "placeholders": 0, "faceless": 0}

    # faces a camera can never see, by yaw. `_basis` puts the camera at
    # d = (look_x, 1, look_z)/|·| (the yaw names where the camera *is*: NE is
    # +x,-z), so a yaw's hidden faces are exactly those whose outward normal
    # points away from d. Drawing the other pair paints each cell's far faces and
    # leaves the near bottom corner unpainted — a see-through notch a bounding-box
    # fill used to hide.
    INVISIBLE_FACES = {
        "plan": {"down"},
        "NE": {"west", "south", "down"},     # camera at +x,-z: sees E & N faces
        "NW": {"east", "south", "down"},     # camera at -x,-z: sees W & N faces
        "SE": {"west", "north", "down"},     # camera at +x,+z: sees E & S faces
        "SW": {"east", "north", "down"},     # camera at -x,+z: sees W & S faces
    }
    hidden = INVISIBLE_FACES[cam.yaw]

    occupied = set(blocks) | (scene.other if hasattr(scene, "other") else set())
    dirmap = {"down": (0, -1, 0), "up": (0, 1, 0),
              "north": (0, 0, -1), "south": (0, 0, 1),
              "west": (-1, 0, 0), "east": (1, 0, 0)}

    def cell_rect(gx, gy, gz):
        """-> (x, y, w, h) pixel rect of one block cell: the clamp every fill of
        that cell is confined to, half-open like the fills themselves.

        The rect is the *full* projected bbox of the cell's 8 corners. Two
        diagonal corners are not enough once the camera is isometric: there the
        silhouette's extremes come from mixed corners, and a 2-corner rect is
        barely half the height a block needs (it would clip every block). In plan
        view both readings coincide — u depends on x alone, v on z alone — so the
        A1/A2 half-open cell arithmetic is unchanged.
        """
        us, vs = [], []
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    px_, py_ = to_px(project(cam, (gx + dx, gy + dy, gz + dz)))
                    us.append(px_)
                    vs.append(py_)
        x0, y0 = int(round(min(us))), int(round(min(vs)))
        x1, y1 = int(round(max(us))), int(round(max(vs)))
        return x0, y0, max(1, x1 - x0), max(1, y1 - y0)

    for cell in cells:
        state = blocks[cell]
        is_ghost = cell in ghost
        res = stack.resolve(state)
        gx, gy, gz = cell[0] + origin[0], cell[1] + origin[1], cell[2] + origin[2]
        crect = cell_rect(gx, gy, gz)

        if isinstance(res, assets_mod.Unresolved):
            # draw a small unresolved marker: translucent voxel — or, in the
            # diff view, an opaque one in the cell's own category colour (that
            # view draws every cell opaque and its key is read from the pixels)
            v = (verdicts or {}).get(cell)
            if paint == "diff":
                _flat_ghost_voxel(canvas, cam, (gx, gy, gz),
                                  kind_color("diff", v[0] if v else None),
                                  to_px, project, crect, flat=True)
            else:
                _flat_ghost_voxel(canvas, cam, (gx, gy, gz),
                                  VERDICT_COLORS["unresolved"][:3] + (160,),
                                  to_px, project, crect)
            drawmeta["drawn"] += 1
            continue

        # cullface: skip each face whose neighbour cell is occupied
        for cub in res.cuboids:
            if res.placeholder and not cub.faces:
                continue
            for fname, fc in cub.faces.items():
                if fname in hidden:
                    drawmeta["culled"] += 1
                    continue
                if fc.cullface:
                    nbg = (cell[0] + dirmap[fname][0], cell[1] + dirmap[fname][1],
                           cell[2] + dirmap[fname][2])
                    if nbg in occupied:
                        drawmeta["culled"] += 1
                        continue
                texn = fc.texture
                uv = fc.uv or (0, 0, 16, 16)
                if paint in ("verdict", "diff"):
                    v = (verdicts or {}).get(cell)
                    tile = _solid_tile(kind_color(paint, v[0] if v else None))
                    shade = 1.0
                elif paint == "state":
                    idx = hash(state.rsplit(":", -1)[-1]) % 6
                    tile = _solid_tile((*[int(x * 255) for x in
                                          np.array([(1.,0,0),(0,1,0),(0,0,1.),(1,1,0.),(1,0,1.),(0,1,1.)][idx])], 255))
                    shade = 1.0
                else:
                    tile = t.sample(texn, uv, face=fname)
                    if tile is None:
                        # texture hole: mid-grey, never silent
                        tile = _solid_tile((128, 40, 40, 255))
                    if fc.tintindex is not None:
                        tile = tile if tile is not None else t.sample(texn, uv)
                        tile = _apply_fixed_tint(tile, texn, t)
                    shade = FACE_SHADE[fname] if fc.shade else 1.0

                quad3 = _corners(fname, cub.from_, cub.to)
                screenq = [to_px(project(cam, (gx + p[0] / 16, gy + p[1] / 16, gz + p[2] / 16)))
                           for p in quad3]
                _flat_quad(screenq, tile, canvas, 0, 0,
                           shade=1.0 if paint != "material" else shade,
                           alpha=0.45 if is_ghost else 1.0,
                           desat=0.6 if is_ghost else 0.0, cellrect=crect,
                           edges=edges, face=fname)
                drawmeta["drawn"] += 1

        if res.placeholder:
            # labelled placeholder voxel: a distinct flat colour — the label lives
            # in render.json (the cell is declared); drawing text into the PNG
            # needs a font, so the marker stays a distinct flat colour. Under
            # --paint verdict it carries the cell's own kind colour, so the picture
            # and the colour key agree.
            rgba = (70, 70, 90, 220)
            if paint in ("verdict", "diff"):
                v = (verdicts or {}).get(cell)
                default = ((70, 70, 90, 220) if paint == "diff"
                           else VERDICT_COLORS["placeholder"])
                rgba = kind_color(paint, v[0] if v else None, default=default)
            q = [to_px(project(cam, (gx + a / 16, gy + b / 16, gz + c2 / 16)))
                 for a, b, c2 in _corners("up", (0, 0, 0), (16, 15, 16))]
            tile = _solid_tile(rgba)
            _flat_quad(q, tile, canvas, 0, 0, shade=1.0, alpha=1.0, desat=0.0,
                       cellrect=crect, face="up")
            drawmeta["placeholders"] += 1
        if res.unsupported and not res.cuboids:
            drawmeta["faceless"] += 1

        if arrows:
            if _draw_orientation_arrow(canvas, cam, cell, state,
                                       dict(getattr(res, "props", {}) or {}),
                                       to_px, project):
                drawmeta["arrows"] = drawmeta.get("arrows", 0) + 1

    out = canvas.to_pil()
    if ss > 1:
        out = out.resize((max(1, W // ss), max(1, H // ss)), Image.Resampling.LANCZOS)
    if caption or legend_key:
        out = annotate(out, caption, legend_key)
    meta = {"cells": len(cells), "w": out.width, "h": out.height,
            "yaw": cam.yaw, "paint": paint, **drawmeta}
    if caption:
        meta["caption"] = caption
    if legend_key:
        meta["legend"] = dict(legend_key)
    return out, meta


def _wrap_text(text, width: int) -> list:
    import textwrap
    lines: list = []
    for para in str(text).split("\n"):
        lines.extend(textwrap.wrap(para, width) or [""])
    return lines


def _hex_rgba(col):
    h = str(col).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def default_font(size: int):
    """PIL's built-in default font (load_default only — no new dependency), asked
    for a size so the annotation scales with the render it labels."""
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=max(6, int(size)))
    except TypeError:                     # older Pillow: the fixed bitmap font
        return ImageFont.load_default()


def annotate(img, caption: str = "", legend_key: dict | None = None, pad: int = 6,
             bg=(18, 18, 22, 255), fg=(225, 225, 232, 255), overlay: bool = False):
    """-> `img` with the caption and the colour key.

    overlay=True draws the panel on top of the image's lower edge, keeping the
    image the same size as the rendered grid — what a caller measuring pixels
    against that grid needs (the terrain view).
    overlay=False puts the panel where it stays legible: below the render for a
    wide one, beside it for a tall one (the build view). Text uses PIL's built-in
    default font — no new dependency.
    """
    if Image is None or (not caption and not legend_key):
        return img
    from PIL import ImageDraw
    font = default_font(min(16, max(8, img.width // 55)))
    box = font.getbbox("M")
    cw = max(1, box[2] - box[0])
    lh = max(10, font.getbbox("Ag")[3] + 5)
    legend_key = dict(legend_key or {})

    def _legend_rows(pw):
        rows, row = [], []
        for kind, col in legend_key.items():
            w = 12 + cw * (len(kind) + 2)
            if row and sum(e[2] for e in row) + w > pw - 2 * pad:
                rows.append(row)
                row = []
            row.append((kind, col, w))
        if row:
            rows.append(row)
        return rows

    pw, side = img.width, False
    if not overlay and caption:
        n_below = len(_wrap_text(caption, max(16, (img.width - 2 * pad) // cw)))
        tall = pad + n_below * lh + len(_legend_rows(img.width)) * lh + pad
        side = tall > max(48, img.height // 3)
        if side:
            pw = max(240, min(360, img.width))
    lines = _wrap_text(caption, max(16, (pw - 2 * pad) // cw)) if caption else []
    rows = _legend_rows(pw)
    panel_h = pad + len(lines) * lh + len(rows) * lh + pad

    if overlay:
        panel_h = min(panel_h, img.height)
        out = img.copy()
        out.alpha_composite(Image.new("RGBA", (pw, panel_h), tuple(bg)),
                            (0, img.height - panel_h))
        x0, y = 0, img.height - panel_h + pad
    elif side:
        out = Image.new("RGBA", (img.width + pw, max(img.height, panel_h)),
                        tuple(bg[:3]) + (255,))
        out.paste(img, (0, 0))
        x0, y = img.width, pad
    else:
        out = Image.new("RGBA", (img.width, img.height + panel_h), tuple(bg[:3]) + (255,))
        out.paste(img, (0, 0))
        x0, y = 0, img.height + pad
    dr = ImageDraw.Draw(out)
    for ln in lines:
        dr.text((x0 + pad, y), ln, fill=fg, font=font)
        y += lh
    for row in rows:
        x = x0 + pad
        for kind, col, w in row:
            dr.rectangle([x, y + 1, x + 9, y + 10], fill=_hex_rgba(col))
            dr.text((x + 12, y), kind, fill=fg, font=font)
            x += w
        y += lh
    return out


def _solid_tile(rgba):
    a = np.empty((4, 4, 4), np.uint8)
    a[..., 0], a[..., 1], a[..., 2] = rgba[0], rgba[1], rgba[2]
    a[..., 3] = rgba[3]
    return a


def _flat_ghost_voxel(canvas, cam, cell, color, to_px, project, cellrect, flat=False):
    """Top face + 2 sides — the unresolved marker.

    Translucent by default, so a cell with no model of its own reads as a
    stand-in rather than as a real block. `flat=True` (the diff view) draws the
    same voxel opaque and unshaded, because that view's colour key is read off
    the pixels: there a cell's category must be exactly the legend's colour.
    """
    for fname in ("up", "north", "west"):
        q = [to_px(project(cam, (cell[0] + a / 16, cell[1] + b / 16, cell[2] + c2 / 16)))
             for a, b, c2 in _corners(fname, (0, 0, 0), (16, 16, 16))]
        if flat:
            _flat_quad(q, _solid_tile(tuple(color[:3]) + (255,)), canvas, 0, 0,
                       shade=1.0, alpha=1.0, desat=0.0, cellrect=cellrect, face=fname)
            continue
        tile = np.empty((4, 4, 4), np.uint8)
        tile[..., :] = color[0]
        _flat_quad(q, tile, canvas, 0, 0, shade=FACE_SHADE[fname], alpha=0.6,
                   desat=0.0, cellrect=cellrect, face=fname)


def _draw_orientation_arrow(canvas, cam, cell, state, props, to_px, project):
    """Draw a red direction arrow on the cell's top face for states that carry
    facing/axis/hinge/rotation. -> True when drawn."""
    ORIENT_PROPS = ("facing", "axis", "hinge", "rotation", "shape")
    if not (set(props) & set(ORIENT_PROPS)):
        return False
    gx, gy, gz = cell[0] + 0.5, cell[1] + 1.0, cell[2] + 0.5   # top centre
    # direction the prop points, in block space (facing=east → +x)
    d = (0.0, 0.0)
    if "facing" in props:
        d = {"north": (0, -1), "south": (0, 1), "west": (-1, 0),
             "east": (1, 0)}.get(props["facing"], (0, 0))
    elif "axis" in props:
        if props["axis"] == "x":
            d = (1, 0)
        elif props["axis"] == "z":
            d = (0, 1)
    if d == (0, 0) and "hinge" not in props:
        return False
    tip = project(cam, (gx + d[0] * 0.38, gy, gz + d[1] * 0.38))
    tail = project(cam, (gx - d[0] * 0.38, gy, gz - d[1] * 0.38))
    p0 = to_px(tail)
    p1 = to_px(tip)
    red = (255, 60, 60, 255)
    canvas.draw_line(p0, p1, red, max(1, int(cam.ppb * 0.08)))
    # arrowhead: two short lines from the tip
    import math as _m
    ang = _m.atan2(p1[1] - p0[1], p1[0] - p0[0])
    L = 0.28 * cam.ppb
    for da in (2.5, -2.5):
        canvas.draw_line(p1,
                         (p1[0] - L * _m.cos(ang + da / 3), p1[1] - L * _m.sin(ang + da / 3)),
                         red, max(1, int(cam.ppb * 0.06)))
    return True


_LEAF_RE = None

def _apply_fixed_tint(tile, texname, t):
    """P2 deferral: fixed plains-biome tint on named texture patterns."""
    if tile is None:
        return tile
    base = texname.split("/")[-1]
    if "leaves" in base or "fern" in base or "grass" in base:
        rgb = np.asarray(t.plains_tint("foliage"), np.float32) / 255.0
        f = tile[..., :3].astype(np.float32) / 255.0
        f = f * rgb * 2.0
        tile = np.concatenate([np.clip(f * 255, 0, 255).astype(np.uint8), tile[..., 3:]], -1)
    return tile
