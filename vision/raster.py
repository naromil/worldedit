"""raster.py — the quads rasterizer for block scenes, orthographic or free.

A Scene (see scene.py) pairs a sparse block map {(x,y,z)->state} with the Stack
that resolves each state into cuboids. This module:

  * projects cuboid faces into one of five orthographic cameras (plan / NE / NW /
    SE / SW) or into `PerspectiveCamera`, the free `--eye/--look/--fov` camera,
    which divides by depth the way a lens does;
  * sorts whole CELLS by depth along the camera direction (cuboids never
    interpenetrate across cells, so cell ordering is exact — PRD §3.3);
  * culls faces: against the yaw's hidden set for an orthographic camera, against
    the *eye* for a free one — which is what lets it draw the inside of a room;
  * culls a face whose neighbour cell is occupied via each face's `cullface`;
  * fills each face's *projected quad*: under the ortho camera a face's rectangle
    projects to a parallelogram (a rhombus for a top face in isometric), so the
    fill is the quad itself — one affine inverse map from screen pixels back to
    face coordinates, not the quad's bounding rectangle. Filling the bbox instead
    paints a perfect rectangle per cell and makes a block read as a 2-D icon. Under
    a divide that affine map is simply wrong (a face's texture coordinate is a
    rational function of the screen position, and the quad warps), so the free
    camera fills each face by per-pixel ray/plane inverse projection instead;
  * (optional) darkens each face's own outline by one pixel, inside the face, so
    a mass of same-material blocks reads as separate volumes;
  * shades flat: up 1.0 down 0.5 N/S 0.8 E/W 0.6 (the game's own factors);
  * ghosts (desaturate + alpha) whatever the caller marks as background, i.e.
    the site's existing blocks under a design — except in `--paint diff` and
    `--paint review`, which draw every cell opaque: diff's categories are the
    whole point, and review needs the world present at full opacity while it
    recedes (dimmed + desaturated) behind an accent-rimmed design;
  * paints the flat modes: one colour per verdict kind, per state string, or per
    diff category (match / differs / missing / extra), with `legend()` the same
    mapping the caption's colour key is drawn from.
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

# --paint review: a design reviewed inside a finished building. The world is
# drawn *opaque* but desaturated and dimmed (ghost alpha would mute the design
# that this view exists to show), and the design keeps its material textures —
# the same picture as material, with two differences that make the split
# readable: the world recedes, and the design carries an accent rim.
# --paint walk: each standing spot's floor block, by what a player can do there
# (walk.py). Everything that is not a floor under a standing spot is `other`, a
# flat neutral, so the four findings are the only colour in the picture.
WALK_COLORS = {
    "unreachable": (235, 70, 70, 255),   # covered floor the entrance never reaches
    "trapped": (255, 160, 40, 255),      # reachable, no way back out
    "dark": (150, 90, 230, 255),         # covered, block light 0: mobs spawn
    "reachable": (90, 190, 110, 255),    # a player can walk here
    "other": (112, 114, 122, 255),
}

# --paint revision (`--against`): this design against an earlier revision of
# itself. `unchanged` is muted so the edit is the only colour in the picture.
REVISION_COLORS = {
    "unchanged": (92, 96, 106, 255),
    "changed": (255, 64, 200, 255),
    "added": (90, 210, 120, 255),
    "removed": (235, 70, 70, 255),
}

# every paint that draws one flat colour per kind rather than a material
FLAT_PAINTS = ("verdict", "diff", "walk", "revision")

REVIEW_HIGHLIGHT = (255, 210, 90, 255)
REVIEW_COLORS = {"world": "#6a6e78", "design": "#ffd25a"}


def hex_color(rgba) -> str:
    return "#%02x%02x%02x" % tuple(rgba[:3])


def color_map(paint: str) -> dict:
    """-> the flat RGBA palette a paint mode draws its kinds in.

    `review` paints materials, not kinds: its two-entry key names the dim world
    and the accent-highlighted design, already in legend form.
    """
    if paint == "review":
        return REVIEW_COLORS
    return {"diff": DIFF_COLORS, "walk": WALK_COLORS,
            "revision": REVISION_COLORS}.get(paint, VERDICT_COLORS)


def legend(paint: str = "verdict") -> dict:
    """-> {kind: '#rrggbb'} key for a flat paint mode, in report order."""
    if paint == "review":
        return dict(REVIEW_COLORS)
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
    return palette.get("ok", palette.get("other", (128, 128, 128, 255)))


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


# Faces a camera can never see, by yaw. `_basis` puts the camera at
# d = (look_x, 1, look_z)/|·| (the yaw names where the camera *is*: NE is
# +x,-z), so a yaw's hidden faces are exactly those whose outward normal points
# away from d. Drawing the other pair paints each cell's far faces and leaves the
# near bottom corner unpainted — a see-through notch a bounding-box fill used to
# hide. The free camera has no octant: it culls each face against the eye itself
# (`_FACE_NORMAL`).
INVISIBLE_FACES = {
    "plan": {"down"},
    "NE": {"west", "south", "down"},     # camera at +x,-z: sees E & N faces
    "NW": {"east", "south", "down"},     # camera at -x,-z: sees W & N faces
    "SE": {"west", "north", "down"},     # camera at +x,+z: sees E & S faces
    "SW": {"east", "north", "down"},     # camera at -x,+z: sees W & S faces
}

# outward normal per face name, for culling against an eye instead of a yaw
_FACE_NORMAL = {"down": (0, -1, 0), "up": (0, 1, 0),
                "north": (0, 0, -1), "south": (0, 0, 1),
                "west": (-1, 0, 0), "east": (1, 0, 0)}

_NEAR = 0.05                  # the free camera's near plane, in blocks


class Camera:
    """An orthographic camera: one of the five yaw octants, at `px_per_block`.

    The methods below are the projection seam the renderer works through — where
    a point lands on screen, which cell paints last, whether a cell is in front
    of the camera at all, and which faces it can see. `PerspectiveCamera` (the
    free `--eye/--look/--fov` camera) satisfies the same seam with a divide, so
    the rest of this module does not know which camera it is drawing.
    """
    def __init__(self, yaw: str = "NE", px_per_block: float = 16.0, scale: float = 1.0,
                 pitch: float | None = None):
        assert yaw in YAW_PRESETS, yaw
        self.yaw = yaw
        self.ppb = float(px_per_block)
        self.scale = float(scale)
        self.pitch = pitch

    def name(self) -> str:
        """How the caption names this camera's projection."""
        return "ortho"

    def rebuilt(self, scale: float = 1.0) -> "Camera":
        """-> this same camera with `scale` applied (the renderer's own copy)."""
        return Camera(self.yaw, px_per_block=self.ppb, scale=scale, pitch=self.pitch)

    def basis(self):
        return _basis(self.yaw, self.pitch)

    def project(self, p):
        """-> (u, v): `p`'s screen position, in this camera's own units."""
        r, u, _d = self.basis()
        return (r[0] * p[0] + r[1] * p[1] + r[2] * p[2],
                u[0] * p[0] + u[1] * p[1] + u[2] * p[2])

    def ortho_uv(self, p):
        """-> (u, v) with no divide: the silhouette the camera frames on.

        The frame must not depend on where the viewer is (`px_per_block` is px
        per block *of the scene's silhouette*, in both cameras), so the framing
        is asked for here and the divide only ever changes what the frame holds.
        """
        return self.project(p)

    def frame(self, u0, u1, v0, v1):
        """-> the clip window (u0, u1, v0, v1) this camera will draw.

        An orthographic camera's window *is* its projected bbox at ppb; a
        perspective camera has to choose a focal length inside the same window.
        """
        return u0, u1, v0, v1

    def paint_key(self, cell):
        """-> the painter's sort key: ascending draws the farthest cell first."""
        _r, _u, d = self.basis()
        return d[0] * cell[0] + d[1] * cell[1] + d[2] * cell[2]

    def ahead(self, p) -> bool:
        """Is `p` in front of the camera (and so paintable at all)?"""
        return True                   # an orthographic camera has no behind

    def face_hidden(self, face: str, centre) -> bool:
        """Is this face — at world/design point `centre` — turned away?"""
        return face in INVISIBLE_FACES[self.yaw]

    def footprint(self):
        """How many screen px one block spans horizontally/vertically."""
        r, u, _d = self.basis()
        return (sum(abs(v) for v in r), sum(abs(v) for v in u))


class PerspectiveCamera(Camera):
    """The free camera: `--eye x,y,z --look x,y,z [--fov DEG]`, a real divide.

    The frame is the scene's own silhouette at `ppb` px/block — the size the
    orthographic camera would draw it at, and *independent of where the eye
    stands* — so the frame's pixel size does not move when the eye moves and a
    painted pixel count is a measurement of the divide rather than of the frame:
    doubling the distance to the scene shrinks the painted area ~4x (an
    orthographic camera, fitting the scene to the frame every time, gives 1.0x).

    `fov` is the lens, the frame's angular height as seen from the eye: the focal
    length is `(frame_height / 2) / tan(fov / 2)`, so a narrow fov is a long lens
    (less of the world in the same frame) and a wide one shows more. The look
    target is on the view axis, and everything at its depth is drawn at
    `--px-per-block` px/block.

    Faces are culled against the eye rather than against a yaw octant and each
    face is filled by per-pixel ray/plane intersection — the screen-space affine
    map an orthographic camera may use warps a perspective quad, which at 70
    degrees is plainly visible on a wall or a floor.
    """
    def __init__(self, eye, look, fov: float = 70.0, px_per_block: float = 16.0,
                 scale: float = 1.0):
        e, l = np.array(eye, float), np.array(look, float)
        n = float(np.linalg.norm(l - e))
        if n < 1e-6:
            raise ValueError("--look must differ from --eye")
        self.eye = tuple(float(v) for v in eye)
        self.look = tuple(float(v) for v in look)
        self.fov = float(fov)
        self.ppb = float(px_per_block)
        self.scale = float(scale)
        self.yaw = "eye"              # no octant: the caption says so
        self.pitch = None
        fwd = (l - e) / n
        ref = np.array((0.0, 1.0, 0.0)) if abs(float(fwd[1])) < 0.999 \
            else np.array((0.0, 0.0, 1.0))       # looking straight up or down
        right = np.cross(fwd, ref)
        right /= float(np.linalg.norm(right))
        self.fwd, self.right, self.up = fwd, right, np.cross(right, fwd)
        self.d_ref = n                # eye → look target, in blocks
        self.F = n                    # the focal, in blocks: `frame` fixes it
        self.window = None

    def name(self) -> str:
        return "perspective"

    def rebuilt(self, scale: float = 1.0) -> "PerspectiveCamera":
        return PerspectiveCamera(self.eye, self.look, self.fov, self.ppb, scale)

    def basis(self):
        return tuple(self.right), tuple(self.up), tuple(self.fwd)

    def frame(self, u0, u1, v0, v1):
        """Fix the focal from the window's height and `--fov`, and keep it.

        The window is in "blocks at the look target's depth" — one unit is what
        one block spans there — so a window `h` units tall seen from the eye is
        `h` blocks tall at the look target, and the fov that makes the *frame*
        span that angle is `2·atan((h/2)/F)`. Solving for the focal is the whole
        of this method, and it is what makes `fov` a lens: the same window with a
        wider fov shows more of the world, not the same picture re-scaled.
        """
        self.window = (u0, u1, v0, v1)
        self.F = max(1e-6, (v1 - v0) / 2.0) / math.tan(math.radians(self.fov) / 2.0)
        return self.window

    def project(self, p):
        """-> (u, v): the same units as the orthographic camera's bbox, so the
        shared canvas arithmetic (`to_px`, `cell_rect`, `--center/--span`) works
        unchanged: one unit is one block at the look target's depth."""
        d = np.array(p, float) - self.eye
        depth = float(d @ self.fwd)
        if depth < _NEAR:
            depth = _NEAR             # behind the eye: pinned to the near plane,
        s = self.F / depth            # so the coordinate cannot mirror across it
        return (float(d @ self.right) * s, float(d @ self.up) * s)

    def ortho_uv(self, p):
        d = np.array(p, float) - self.eye
        return (float(d @ self.right), float(d @ self.up))

    def paint_key(self, cell):
        centre = (cell[0] + 0.5, cell[1] + 0.5, cell[2] + 0.5)
        return -float((np.array(centre, float) - self.eye) @ self.fwd)

    def ahead(self, p) -> bool:
        return float((np.array(p, float) - self.eye) @ self.fwd) >= _NEAR

    def face_hidden(self, face: str, centre) -> bool:
        """Cull against the eye: a face is drawn only from its outward side.

        This is what makes the camera work from inside a room — the yaw octants
        cannot say which faces an eye at an arbitrary point can see, and the
        neighbouring rooms' faces must be culled on their own geometry, not on a
        single direction for the whole scene.
        """
        return float((np.array(centre, float) - self.eye) @
                     np.array(_FACE_NORMAL[face], float)) >= 0.0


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


def _quad_fill(quad2d, tile, cellrect, canvas, edges=False, face="", highlight=False):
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
        if highlight:
            patch[rim, :3] = REVIEW_HIGHLIGHT[:3]
        else:
            patch[rim, :3] = (patch[rim, :3] * _EDGE_DARKEN).astype(np.uint8)
    return patch, x0, y0


def _flat_quad(quad2d, tile, canvas, ox, oy, shade, alpha, desat, cellrect,
               edges=False, face="", highlight=False):
    """Fill a face's projected quad, clamped to the owning cell's pixel rect.

    `quad2d` is 4 (u, v) screen-coord points; tile is (h, w, 4); `cellrect` is
    the (x, y, w, h) pixel rect of the owning block cell. The quad is filled as
    the quad (see `_quad_fill`); a quad that collapses to a sub-pixel sliver —
    a chain or pane seen exactly edge-on — falls back to the half-open span fill
    so it still paints its one-pixel silhouette."""
    exact = _quad_fill(quad2d, tile, cellrect, canvas, edges=edges, face=face,
                       highlight=highlight)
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


def _perspective_quad(cam: "PerspectiveCamera", corners, tile, cellrect, canvas,
                      to_px, uv_of, edges: bool = False, face: str = "",
                      highlight: bool = False):
    """Fill one planar face by per-pixel inverse projection (ray/plane).

    Under a divide a face's texture coordinate is a *rational* function of the
    screen position, so the affine inverse `_quad_fill` uses — exact for the
    orthographic camera — interpolates the texture wrongly and the quad warps
    (the classic bug; at 70 degrees it is plainly visible on a floor or a wall).
    Here every pixel centre's ray is intersected with the face's own plane and
    the hit is turned back into the face's coordinates: the inverse projection
    itself, not an approximation of it. No two-triangle split is needed and none
    would help — a split cannot fix the interpolation, it only hides which half
    warps.

    `to_px`/`uv_of` are the canvas' screen mapping and its inverse; `cellrect` is
    the owning cell's pixel rect, which no fill may leave (PRD A1's arithmetic
    depends on it).
    """
    p0 = np.array(corners[0], float)
    e1 = np.array(corners[1], float) - p0
    e2 = np.array(corners[3], float) - p0
    nrm = np.cross(e1, e2)
    ln = float(np.linalg.norm(nrm))
    ee, ff = float(e1 @ e1), float(e2 @ e2)
    if ln < 1e-9 or ee < 1e-9 or ff < 1e-9:
        return None                    # a degenerate face has no screen area
    nrm = nrm / ln
    scr = [to_px(cam.project(p)) for p in corners]
    xs = [s[0] for s in scr]
    ys = [s[1] for s in scr]
    fx0, fx1 = int(math.floor(min(xs))), int(math.ceil(max(xs)))
    fy0, fy1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
    cx, cy, cw, ch = cellrect
    x0, x1 = max(fx0, cx, 0), min(fx1, cx + cw, canvas.w)
    y0, y1 = max(fy0, cy, 0), min(fy1, cy + ch, canvas.h)
    if x1 <= x0 or y1 <= y0:
        return None
    cut = (x0 != fx0 or x1 != fx1 or y0 != fy0 or y1 != fy1)

    px = (np.arange(x0, x1) + 0.5)[None, :]
    py = (np.arange(y0, y1) + 0.5)[:, None]
    uu, vv = uv_of(px, py)             # (1, w) and (h, 1): they broadcast
    eye = np.array(cam.eye, float)
    dirs = (cam.F * cam.fwd[None, None, :]
            + uu[..., None] * cam.right[None, None, :]
            + vv[..., None] * cam.up[None, None, :])
    denom = dirs @ nrm
    with np.errstate(divide="ignore", invalid="ignore"):
        t = float(nrm @ (p0 - eye)) / denom
    hit = eye[None, None, :] + t[..., None] * dirs
    rel = hit - p0
    a = (rel @ e1) / ee
    b = (rel @ e2) / ff
    inside = (np.isfinite(t) & (t >= _NEAR)
              & (a >= 0.0) & (a <= 1.0) & (b >= 0.0) & (b <= 1.0))
    if not inside.any():
        return None
    th, tw = tile.shape[:2]
    col = np.clip((a * tw).astype(np.intp), 0, tw - 1)
    v = (1.0 - b) if face in _VERTICAL_FACES else b
    row = np.clip((v * th).astype(np.intp), 0, th - 1)
    patch = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    patch[inside] = tile[row[inside], col[inside]]
    if edges and not cut:
        # A one-pixel rim just inside the face's own outline. Only when the
        # whole face is in the patch: a face cut by the frame or the cell rect
        # would otherwise get a rim along the cut, which is not a face edge.
        core = inside[1:-1, 1:-1]
        neigh = (inside[:-2, 1:-1] & inside[2:, 1:-1]
                 & inside[1:-1, :-2] & inside[1:-1, 2:])
        rim = np.zeros_like(inside)
        rim[1:-1, 1:-1] = core & ~neigh
        if highlight:
            patch[rim, :3] = REVIEW_HIGHLIGHT[:3]
        else:
            patch[rim, :3] = (patch[rim, :3] * _EDGE_DARKEN).astype(np.uint8)
    return patch, x0, y0


def _flat_quad_persp(cam, corners, tile, canvas, to_px, uv_of, shade, alpha, desat,
                     cellrect, edges: bool = False, face: str = "",
                     highlight: bool = False):
    """`_flat_quad`'s job for the free camera: fill, shade, blit."""
    got = _perspective_quad(cam, corners, tile, cellrect, canvas, to_px, uv_of,
                            edges=edges, face=face, highlight=highlight)
    if got is None:
        return
    patch, px, py = got
    mul = np.array([shade, shade, shade, 1.0], np.float32)
    patch = np.clip(patch.astype(np.float32) * mul, 0, 255).astype(np.uint8)
    canvas.blit(px, py, patch, alpha=alpha, desat=desat)


def _fill_face(cam, face, corners3, tile, canvas, to_px, uv_of, shade, alpha=1.0,
               desat=0.0, cellrect=None, edges: bool = False,
               highlight: bool = False):
    """Fill one planar face given by its 3-D corners, under either camera.

    The affine screen-space inverse is exact for the orthographic camera (and its
    half-open span fill is what gives an edge-on chain or pane its one-pixel
    silhouette); the ray/plane inverse is exact for the free one. Dispatching
    here keeps both guarantees instead of applying either camera's approximation
    to the other.
    """
    if isinstance(cam, PerspectiveCamera):
        _flat_quad_persp(cam, corners3, tile, canvas, to_px, uv_of, shade=shade,
                         alpha=alpha, desat=desat, cellrect=cellrect, edges=edges,
                         face=face, highlight=highlight)
        return
    screenq = [to_px(cam.project(p)) for p in corners3]
    _flat_quad(screenq, tile, canvas, 0, 0, shade=shade, alpha=alpha, desat=desat,
               cellrect=cellrect, edges=edges, face=face, highlight=highlight)


# ---------------------------------------------------------------- main

# A neighbour may hide the face beside it only if it can occlude there, and a
# see-through texture cannot (glass, ice, leaves) whatever its shape. The test
# is the covering face's own alpha, so it is a property of the pack in use
# rather than a list of block names: opaque here means >= 98% of the face's
# texels at alpha >= 250. Ice (alpha 190 everywhere) and a cutout leaf (a third
# of its texels clear) both fail it; solid stone has no texel below 255.
_OPAQUE_ALPHA = 250
_OPAQUE_MIN_FRACTION = 0.02


def _opaque_face(t, fc, face: str) -> bool:
    """Is this face opaque enough to occlude what is behind it?

    A face we cannot resolve — no entry on the covering cuboid, no texture, no
    texels — occludes nothing. Guessing the other way would punch the hole this
    rule exists to close.
    """
    if fc is None or fc.texture is None:
        return False
    tile = t.sample(fc.texture, fc.uv or (0, 0, 16, 16), face=face)
    if tile is None:
        return False
    return float((tile[..., 3] < _OPAQUE_ALPHA).mean()) <= _OPAQUE_MIN_FRACTION


def render(scene, cam: Camera, paint: str = "material", ss: int = 1, scale: float = 1.0,
           only_y: int | None = None, arrows: bool = False, verdicts: dict | None = None,
           slice_y: int | None = None, caption: str = "", legend_key: dict | None = None,
           center=None, span: float | None = None, edges: bool = False,
           grid: dict | None = None):
    """-> (PIL Image, meta dict).

    scene: Scene (blocks, stack, ghost set, origin offsets)
    paint: 'material' | 'verdict' | 'state' | 'diff' | 'review'
    ss:    1 | 2 | 4 supersampling then downscale.
    only_y: restrict to a design level (the level below renders ghosted).
    slice_y: clip everything above this level (see inside a room).
    caption/legend_key: text strip + verdict colour key drawn into the image.
    center/span: override the auto-fit with an explicit clip box, in blocks.
    edges: darken each face's own 1-px outline inside the face (volume readability);
           the CLI leaves it off for verdict/state diagrams and for plan view.
    grid:  {"step": N, "offset": (x, y, z), "space": "world"|"design"} labels the
           view's coordinates every N blocks in a margin around the map (see
           `_draw_grid`); orthographic cameras only. Scene pixels are measured
           before it is drawn.
    """
    blocks = scene.blocks
    if not blocks:
        img = Image.new("RGBA", (64, 64), (24, 24, 28, 255))
        return img, {"view_cells": 0, "w": 64, "h": 64,
                     "painted_px": 0, "painted_fraction": 0.0,
                     "empty_frame": True}

    # the renderer's own copy of the camera at this run's scale — an explicit
    # Camera wins over the scene's stored yaw, and a free camera stays free
    cam = cam.rebuilt(scale=scale)
    is_free = isinstance(cam, PerspectiveCamera)

    # painter sort the CELLS: a divide does not change that cells never
    # interpenetrate, and the free camera sorts them by distance to the eye
    cells = sorted(blocks, key=cam.paint_key)
    if slice_y is not None:
        cells = [c for c in cells if c[1] <= slice_y]
    if only_y is not None:
        cells = [c for c in cells if c[1] == only_y] + \
                sorted((c for c in cells if c[1] < only_y), key=cam.paint_key)

    # an eye standing inside a solid cell: drop that one cell and report it,
    # rather than fill the frame with a slab of its own interior
    eye_cell = None
    origin = scene.origin if hasattr(scene, "origin") else (0, 0, 0)
    if is_free:
        eye_cell = tuple(int(math.floor(v)) for v in cam.eye)
        if eye_cell in blocks:
            cells = [c for c in cells if c != eye_cell]

    # the cells this view will actually paint: the slice/only list, less the
    # eye's own cell, less anything wholly behind a free camera's eye. Only these
    # may hide a face (A13) — a block the cut dropped, the eye's own cell or a
    # block behind the eye paints nothing here, so nothing that cell holds is
    # covered. A ghosted world cell *is* in this set: it is painted, only dimmed.
    def _in_view(cell):
        if not is_free:
            return True
        gx, gy, gz = cell[0] + origin[0], cell[1] + origin[1], cell[2] + origin[2]
        return any(cam.ahead((gx + dx, gy + dy, gz + dz))
                   for dx in (0, 1) for dy in (0, 1) for dz in (0, 1))

    visible = [c for c in cells if _in_view(c)]
    behind = len(cells) - len(visible)
    occupied = set(visible)

    # the frame: the scene's own silhouette at ppb px/block, in the camera's own
    # units. The free camera asks for it *without* the divide (`ortho_uv`), so
    # its frame does not move when the eye moves — that is what makes a painted
    # pixel count a measurement of the divide rather than of the framing (A11).
    frame_pts = []
    for c in cells:
        for sx in (0, 1):
            for sy in (0, 1):
                for sz in (0, 1):
                    frame_pts.append((c[0] + sx, c[1] + sy, c[2] + sz))
    if is_free and scene.box:
        # a sparse design would frame on its few blocks; the volume it declares
        # is the stabler frame, and the drawn cells are inside it anyway
        (bx0, by0, bz0), (bx1, by1, bz1) = scene.box
        for x in (bx0, bx1 + 1):
            for y in (by0, by1 + 1):
                for z in (bz0, bz1 + 1):
                    frame_pts.append((x, y, z))
    if not frame_pts:
        img = Image.new("RGBA", (64, 64), (24, 24, 28, 255))
        return img, {"view_cells": 0, "w": 64, "h": 64,
                     "painted_px": 0, "painted_fraction": 0.0,
                     "empty_frame": True}
    uvs = [cam.ortho_uv(p) for p in frame_pts]
    u_lo, u_hi = min(q[0] for q in uvs), max(q[0] for q in uvs)
    v_lo, v_hi = min(q[1] for q in uvs), max(q[1] for q in uvs)
    if is_free:
        # the free camera's frame is the scene's own silhouette *centred on the
        # view axis* (the look target projects to the origin): a camera frames
        # where it points. Its size does not change when the eye steps back,
        # which is what lets a painted-pixel count measure the divide (A11)
        # rather than the framing.
        u_lo, u_hi = -(u_hi - u_lo) / 2, (u_hi - u_lo) / 2
        v_lo, v_hi = -(v_hi - v_lo) / 2, (v_hi - v_lo) / 2
    umin, umax, vmin, vmax = u_lo, u_hi, v_lo, v_hi
    if center is not None and span:
        # explicit clip box: `span` blocks across, centred on `center`
        cu, cv = cam.project(tuple(center))
        umin, umax = cu - span / 2, cu + span / 2
        vmin, vmax = cv - span / 2, cv + span / 2
    umin, umax, vmin, vmax = cam.frame(umin, umax, vmin, vmax)
    # a free camera's frame is a window, not a fit: geometry near the eye can
    # overflow it, so say when that happened instead of letting the cut pass
    clipped = is_free and any(
        not (umin <= q[0] <= umax and vmin <= q[1] <= vmax)
        for q in (cam.project(p) for p in frame_pts))

    ppb = cam.ppb * scale * ss
    W = int(math.ceil((umax - umin) * ppb)) + 2 * ss
    H = int(math.ceil((vmax - vmin) * ppb)) + 2 * ss
    canvas = Canvas(W, H)

    def to_px(uv):
        # v grows downward on the canvas: flip
        return ((uv[0] - umin) * ppb + ss, (vmax - uv[1]) * ppb + ss)

    def uv_of(px, py):
        """`to_px` inverted: where in the frame a pixel's ray points."""
        return ((px - ss) / ppb + umin, vmax - (py - ss) / ppb)

    # stack + tex used to draw
    stack = scene.stack
    t = tex_mod.Tex(stack)

    ghost = scene.ghost if hasattr(scene, "ghost") else set()
    review = paint == "review"
    # the view's own counters: faces painted and culled, cells drawn as a
    # labelled stand-in box, and those of them whose model carried no geometry.
    # Never named after a verdict kind, so `meta` cannot read as `counts` (A17).
    drawmeta = {"drawn": 0, "culled": 0, "standin_cells": 0,
                "no_geometry_cells": 0}
    if is_free:
        drawmeta["behind"] = behind

    # the orthographic path's cull table (a free camera culls per face instead)
    hidden = INVISIBLE_FACES[cam.yaw] if not is_free else None

    # A face is hidden only under the game's rule (A14): the neighbour is drawn
    # here (`occupied`), it can occlude at all, and its shape covers the whole
    # shared face. Culling on bare occupancy let glass, a potted plant and a
    # banner eat the wall beside them — a see-through texture hides nothing even
    # when its shape is a full cube. Both halves are properties of the model and
    # the pack, not of the view, so they are cached per (state, face).
    _occludes: dict = {}

    def occludes(state: str, face: str) -> bool:
        """May a cell in `state` hide the `face` side of the cell beside it?"""
        key = (state, face)
        if key not in _occludes:
            _occludes[key] = _neighbour_occludes(state, face)
        return _occludes[key]

    def _neighbour_occludes(state: str, face: str) -> bool:
        res = stack.resolve(state)
        if isinstance(res, assets_mod.Unresolved):
            return False             # an unresolved cell draws a marker, not a face
        opp = assets_mod.OPPOSITE[face]
        for cub in assets_mod.covering_cuboids(res, face):
            if _opaque_face(t, cub.faces.get(opp), opp):
                return True
        return False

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
                    px_, py_ = to_px(cam.project((gx + dx, gy + dy, gz + dz)))
                    us.append(px_)
                    vs.append(py_)
        x0, y0 = int(round(min(us))), int(round(min(vs)))
        x1, y1 = int(round(max(us))), int(round(max(vs)))
        return x0, y0, max(1, x1 - x0), max(1, y1 - y0)

    for cell in visible:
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
            if paint in ("diff", "walk", "revision"):
                _flat_ghost_voxel(canvas, cam, (gx, gy, gz),
                                  kind_color(paint, v[0] if v else None),
                                  to_px, uv_of, crect, flat=True)
            elif review:
                # review's promise is an opaque world and a live design: a cell
                # with no model of its own is still part of whichever mass it
                # belongs to, so its stand-in is opaque too (dim in the world)
                if is_ghost:
                    grey = tuple(int(c * 0.55)
                                 for c in _hex_rgba(REVIEW_COLORS["world"])[:3])
                    rgba = grey + (255,)
                else:
                    rgba = VERDICT_COLORS["unresolved"]
                _flat_ghost_voxel(canvas, cam, (gx, gy, gz), rgba,
                                  to_px, uv_of, crect, flat=True)
            else:
                _flat_ghost_voxel(canvas, cam, (gx, gy, gz),
                                  VERDICT_COLORS["unresolved"][:3] + (160,),
                                  to_px, uv_of, crect)
            drawmeta["drawn"] += 1
            continue

        # cullface: skip each face whose neighbour cell is occupied
        for cub in res.cuboids:
            if res.placeholder and not cub.faces:
                continue
            for fname, fc in cub.faces.items():
                if is_free:
                    cs = _corners(fname, cub.from_, cub.to)
                    centre = (gx + sum(c[0] for c in cs) / 64.0,
                              gy + sum(c[1] for c in cs) / 64.0,
                              gz + sum(c[2] for c in cs) / 64.0)
                    if cam.face_hidden(fname, centre):
                        drawmeta["culled"] += 1
                        continue
                elif fname in hidden:
                    drawmeta["culled"] += 1
                    continue
                if fc.cullface:
                    nbg = (cell[0] + dirmap[fname][0], cell[1] + dirmap[fname][1],
                           cell[2] + dirmap[fname][2])
                    if nbg in occupied and occludes(blocks[nbg], fname):
                        drawmeta["culled"] += 1
                        continue
                texn = fc.texture
                uv = fc.uv or (0, 0, 16, 16)
                if paint in FLAT_PAINTS:
                    v = (verdicts or {}).get(cell)
                    tile = _solid_tile(kind_color(paint, v[0] if v else None))
                    shade = 1.0
                elif paint == "state":
                    idx = hash(state.rsplit(":", -1)[-1]) % 6
                    tile = _solid_tile((*[int(x * 255) for x in
                                          np.array([(1.,0,0),(0,1,0),(0,0,1.),(1,1,0.),(1,0,1.),(0,1,1.)][idx])], 255))
                    shade = 1.0
                else:
                    tile = t.sample(texn, uv, face=fname, rotation=fc.rotation)
                    if tile is None:
                        # texture hole: mid-grey, never silent
                        tile = _solid_tile((128, 40, 40, 255))
                    if fc.tintindex is not None:
                        tile = tile if tile is not None else t.sample(texn, uv,
                                                                      rotation=fc.rotation)
                        tile = _apply_fixed_tint(tile, texn, t)
                    shade = FACE_SHADE[fname] if fc.shade else 1.0

                corners3 = [(gx + p[0] / 16, gy + p[1] / 16, gz + p[2] / 16)
                            for p in _corners(fname, cub.from_, cub.to)]
                # review paints materials with the material face shading, but
                # its world is opaque, desaturated and dimmed while its design
                # carries an accent rim; every other mode keeps its old fill
                review_world = review and is_ghost
                _fill_face(cam, fname, corners3, tile, canvas, to_px, uv_of,
                           shade=(1.0 if paint in FLAT_PAINTS + ("state",)
                                  else shade * (0.55 if review_world else 1.0)),
                           alpha=1.0 if review else (0.45 if is_ghost else 1.0),
                           desat=(0.5 if review_world else
                                  0.6 if is_ghost else 0.0), cellrect=crect,
                           edges=edges, highlight=review and not is_ghost)
                drawmeta["drawn"] += 1

        if res.placeholder:
            # labelled placeholder voxel: a distinct flat colour — the label lives
            # in render.json (the cell is declared); drawing text into the PNG
            # needs a font, so the marker stays a distinct flat colour. Under
            # --paint verdict it carries the cell's own kind colour, so the picture
            # and the colour key agree.
            rgba = (70, 70, 90, 220)
            if paint in FLAT_PAINTS:
                v = (verdicts or {}).get(cell)
                default = ((70, 70, 90, 220) if paint != "verdict"
                           else VERDICT_COLORS["placeholder"])
                rgba = kind_color(paint, v[0] if v else None, default=default)
            elif review:
                # no translucent cell in review: the world's stand-in is the
                # opaque dim grey of the world, the design's stays distinctive
                rgba = ((70, 70, 90, 255) if is_ghost
                        else VERDICT_COLORS["placeholder"])
            corners3 = [(gx + a / 16, gy + b / 16, gz + c2 / 16)
                        for a, b, c2 in _corners("up", (0, 0, 0), (16, 15, 16))]
            _fill_face(cam, "up", corners3, _solid_tile(rgba), canvas, to_px, uv_of,
                       shade=1.0, cellrect=crect)
            drawmeta["standin_cells"] += 1
        if res.unsupported and not res.cuboids:
            drawmeta["no_geometry_cells"] += 1

        if arrows:
            if _draw_orientation_arrow(canvas, cam, cell, state,
                                       dict(getattr(res, "props", {}) or {}),
                                       to_px):
                drawmeta["arrows"] = drawmeta.get("arrows", 0) + 1

    out = canvas.to_pil()
    if ss > 1:
        out = out.resize((max(1, W // ss), max(1, H // ss)), Image.Resampling.LANCZOS)
    # painted pixels are measured on the map itself, before the caption/legend
    # panel: the panel's text and swatches are not scene pixels, and calling an
    # empty frame painted because its caption drew would hide the failure
    map_px = np.asarray(out.convert("RGBA"))
    bg = np.array((24, 24, 28), np.uint8)
    painted = int(np.any(map_px[..., :3] != bg, axis=-1).sum())
    painted_fraction = painted / float(max(1, out.width * out.height))
    grid_meta = None
    if grid and grid.get("step") and not is_free:
        fx, fy = out.width / float(W), out.height / float(H)

        def to_final(p3):
            px_, py_ = to_px(cam.project((p3[0] + origin[0], p3[1] + origin[1],
                                          p3[2] + origin[2])))
            return px_ * fx, py_ * fy

        out, grid_meta = _draw_grid(out, cam, grid, visible, to_final)
    if caption or legend_key:
        out = annotate(out, caption, legend_key)
    meta = {"view_cells": len(cells), "w": out.width, "h": out.height,
            "yaw": cam.yaw, "projection": cam.name(), "paint": paint,
            "painted_px": painted, "painted_fraction": painted_fraction,
            "empty_frame": painted == 0 or painted_fraction < 1e-6, **drawmeta}
    if is_free:
        # the free camera's own parameters, so render.json can be read without
        # decoding the caption; the eye's own cell is reported, never hidden
        meta.update({"eye": list(cam.eye), "look": list(cam.look), "fov": cam.fov,
                     "eye_cell": list(eye_cell) if eye_cell in blocks else None,
                     "frame_clipped": bool(clipped)})
    if grid_meta:
        meta["grid"] = grid_meta
    if caption:
        meta["caption"] = caption
    if legend_key:
        meta["legend"] = dict(legend_key)
    return out, meta


def _draw_grid(img, cam, grid, cells, to_final):
    """-> (img with coordinate labels in a margin, grid meta).

    The labels say which block is where, so a cell seen in the picture can be
    named without a second render: x and z ticks along the floor edges nearest the
    bottom of the image (north and west edges in plan, with faint grid lines over
    the map), and y ticks up the left-most vertical corner in the iso views. Each
    label sits at its block's centre — `x=12` is written over the column x 12..13 —
    and reads in `grid["space"]` (world = design + offset). The step grows when
    the labels would overlap at this scale; `steps` records what was drawn.

    `pixel_from_design` is the exact affine map from a design point to a pixel of
    the returned image, so a pixel can be turned back into coordinates in plan
    view (where it is invertible) without trusting the labels at all.
    """
    from PIL import ImageDraw
    if not cells:
        return img, None
    step0 = max(1, int(grid["step"]))
    off = tuple(grid.get("offset") or (0, 0, 0))
    space = grid.get("space", "design")
    lo = [min(c[i] for c in cells) for i in range(3)]
    hi = [max(c[i] for c in cells) for i in range(3)]
    plan = cam.yaw == "plan"
    font = default_font(11)

    def size(text):
        b = font.getbbox(text)
        return b[2] - b[0], b[3] - b[1]

    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1])

    def unit(v):
        n = math.hypot(v[0], v[1]) or 1.0
        return (v[0] / n, v[1] / n)

    def step_for(axis, name):
        """The smallest multiple of the asked step whose labels do not collide."""
        e = [0, 0, 0]
        e[axis] = 1
        per = math.hypot(*sub(to_final(tuple(e)), to_final((0, 0, 0)))) or 1.0
        wide = max(size(f"{name}={lo[axis] + off[axis]}")[0],
                   size(f"{name}={hi[axis] + off[axis]}")[0])
        need = (wide + 8 if name != "y" else size("y=0")[1] + 6) / per
        return step0 * max(1, math.ceil(need / step0))

    def ticks(axis, step):
        first = lo[axis] + ((-(lo[axis] + off[axis])) % step)
        return list(range(first, hi[axis] + 1, step))

    labels, lines = [], []           # (centre, text) and (p0, p1, alpha)
    steps = {}
    y_floor = lo[1] if not plan else hi[1] + 1
    for axis, name, edge_axis in ((0, "x", 2), (2, "z", 0)):
        step = steps[name] = step_for(axis, name)
        # the floor edge to write on: in plan the north (z) / west (x) one; in an
        # iso view whichever of the two lies lower in the picture
        e_lo, e_hi = lo[edge_axis], hi[edge_axis] + 1

        def at(v, e):
            p = [0.0, float(y_floor), 0.0]
            p[axis], p[edge_axis] = v, e
            return p

        mid = (lo[axis] + hi[axis] + 1) / 2.0
        if plan:
            edge, outward = e_lo, -1
        else:
            low = to_final(at(mid, e_lo))[1] >= to_final(at(mid, e_hi))[1]
            edge, outward = (e_lo, -1) if low else (e_hi, 1)
        for v in ticks(axis, step):
            anchor = to_final(at(v + 0.5, edge))
            d = unit(sub(to_final(at(v + 0.5, edge + outward)), anchor))
            text = f"{name}={v + off[axis]}"
            w, h = size(text)
            reach = 6 + abs(d[0]) * w / 2 + abs(d[1]) * h / 2
            labels.append(((anchor[0] + d[0] * reach, anchor[1] + d[1] * reach), text))
            lines.append((anchor, (anchor[0] + d[0] * 4, anchor[1] + d[1] * 4), 255))
            if plan:
                a = to_final(at(v, e_lo))
                b = to_final(at(v, e_hi))
                lines.append((a, b, 70))
    if not plan:
        step = steps["y"] = step_for(1, "y")
        corners = [(x, z) for x in (lo[0], hi[0] + 1) for z in (lo[2], hi[2] + 1)]
        cx, cz = min(corners, key=lambda c: to_final((c[0], lo[1], c[1]))[0])
        for v in ticks(1, step):
            anchor = to_final((cx, v + 0.5, cz))
            text = f"y={v + off[1]}"
            w, _h = size(text)
            labels.append(((anchor[0] - 6 - w / 2, anchor[1]), text))
            lines.append((anchor, (anchor[0] - 4, anchor[1]), 255))

    # grow the canvas until every label fits, then draw at the shifted origin
    boxes = []
    for (cx_, cy_), text in labels:
        w, h = size(text)
        boxes.append((cx_ - w / 2, cy_ - h / 2, cx_ + w / 2, cy_ + h / 2))
    left = int(math.ceil(max([0.0] + [-b[0] for b in boxes]))) + 3
    top = int(math.ceil(max([0.0] + [-b[1] for b in boxes]))) + 3
    right = int(math.ceil(max([0.0] + [b[2] - img.width for b in boxes]))) + 3
    bottom = int(math.ceil(max([0.0] + [b[3] - img.height for b in boxes]))) + 3
    out = Image.new("RGBA", (img.width + left + right, img.height + top + bottom),
                    (24, 24, 28, 255))
    out.paste(img, (left, top))
    over = Image.new("RGBA", out.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(over)
    for a, b, alpha in lines:
        dr.line([(a[0] + left, a[1] + top), (b[0] + left, b[1] + top)],
                fill=(235, 235, 240, alpha), width=1)
    for ((cx_, cy_), text), bx in zip(labels, boxes):
        dr.rectangle([bx[0] + left - 2, bx[1] + top - 1, bx[2] + left + 1,
                      bx[3] + top + 2], fill=(24, 24, 28, 200))
        dr.text((bx[0] + left, bx[1] + top - font.getbbox(text)[1]), text,
                fill=(235, 235, 240, 255), font=font)
    out = Image.alpha_composite(out, over)
    o = to_final((0, 0, 0))
    cols = [sub(to_final(e), o) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    affine = [[round(cols[0][r], 6), round(cols[1][r], 6), round(cols[2][r], 6),
               round(o[r] + (left, top)[r], 6)] for r in (0, 1)]
    return out, {"requested": step0, "steps": steps, "space": space,
                 "offset": list(off), "margin": [left, top, right, bottom],
                 "labels": len(labels), "pixel_from_design": affine,
                 "label_rule": "a label names the block whose column it sits on"}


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


def _flat_ghost_voxel(canvas, cam, cell, color, to_px, uv_of, cellrect, flat=False):
    """Top face + 2 sides — the unresolved marker.

    Translucent by default, so a cell with no model of its own reads as a
    stand-in rather than as a real block. `flat=True` (the diff view) draws the
    same voxel opaque and unshaded, because that view's colour key is read off
    the pixels: there a cell's category must be exactly the legend's colour.
    """
    for fname in ("up", "north", "west"):
        corners3 = [(cell[0] + a / 16, cell[1] + b / 16, cell[2] + c2 / 16)
                    for a, b, c2 in _corners(fname, (0, 0, 0), (16, 16, 16))]
        if flat:
            _fill_face(cam, fname, corners3, _solid_tile(tuple(color[:3]) + (255,)),
                       canvas, to_px, uv_of, shade=1.0, cellrect=cellrect)
            continue
        tile = np.empty((4, 4, 4), np.uint8)
        tile[..., :] = color[0]
        _fill_face(cam, fname, corners3, tile, canvas, to_px, uv_of,
                   shade=FACE_SHADE[fname], alpha=0.6, cellrect=cellrect)


def _draw_orientation_arrow(canvas, cam, cell, state, props, to_px):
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
    tip = cam.project((gx + d[0] * 0.38, gy, gz + d[1] * 0.38))
    tail = cam.project((gx - d[0] * 0.38, gy, gz - d[1] * 0.38))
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
