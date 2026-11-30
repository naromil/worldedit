"""qcmesh.py — block states -> textured quads, baked the way the game bakes them.

vision/assets.py gives us the resource stack (blockstates, model chains, textures), but its
Cuboids drop what a beauty render needs: element rotation and the turn a variant's x/y gives a
face's texture. So quads are baked here from the raw model elements, corners and UVs together
(the order of net.minecraft's FaceBakery: top-left, bottom-left, bottom-right, top-right).

Culling depends on build order: a face is hidden only by a neighbour already placed at that
step, so a wall placed before its neighbour shows its full side until the neighbour arrives.
"""
from __future__ import annotations

import io
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "vision"), os.path.dirname(HERE)]

import assets as A                                                   # noqa: E402
import walk                                                          # noqa: E402

DIRS = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
        "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}
OPP = A.OPPOSITE
NUDGE = 0.0012                # blocks; separates coplanar faces of one model


def _corners(face, lo, hi):
    """Top-left, bottom-left, bottom-right, top-right, seen from outside (1/16 units)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    return {
        "down":  [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)],
        "up":    [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
        "north": [(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)],
        "south": [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)],
        "west":  [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
        "east":  [(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)],
    }[face]


def _default_uv(face, lo, hi):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    return {
        "down":  (x0, 16 - z1, x1, 16 - z0),
        "up":    (x0, z0, x1, z1),
        "north": (16 - x1, 16 - y1, 16 - x0, 16 - y0),
        "south": (x0, 16 - y1, x1, 16 - y0),
        "west":  (z0, 16 - y1, z1, 16 - y0),
        "east":  (16 - z1, 16 - y1, 16 - z0, 16 - y0),
    }[face]


def _uv_corners(uv, rotation):
    """Per corner (u, v), honouring a face's texture rotation like BlockFaceUV."""
    shift = (int(rotation or 0) // 90) % 4
    out = []
    for i in range(4):
        s = (i + shift) % 4
        out.append((uv[0] if s in (0, 1) else uv[2], uv[1] if s in (0, 3) else uv[3]))
    return out


def _plane_uv(face, p):
    """The texture coordinate a world-locked face reads at point p (what uvlock asks for)."""
    x, y, z = p
    return {"down": (x, 16 - z), "up": (x, z), "north": (16 - x, 16 - y),
            "south": (x, 16 - y), "west": (z, 16 - y), "east": (16 - z, 16 - y)}[face]


def _rot_x(p, deg):
    a = math.radians(-deg)
    y, z = p[1] - 8, p[2] - 8
    return (p[0], y * math.cos(a) - z * math.sin(a) + 8, y * math.sin(a) + z * math.cos(a) + 8)


def _rot_y(p, deg):
    a = math.radians(-deg)
    x, z = p[0] - 8, p[2] - 8
    return (x * math.cos(a) + z * math.sin(a) + 8, p[1], -x * math.sin(a) + z * math.cos(a) + 8)


def _rot_dir(face, x, y):
    d = DIRS[face]
    v = (d[0] + 8.0, d[1] + 8.0, d[2] + 8.0)
    v = _rot_y(_rot_x(v, x), y)
    v = tuple(round(c - 8) for c in v)
    return next(k for k, w in DIRS.items() if w == v)


def _element_rotate(p, rot):
    """An element's own rotation (plants' 45-degree cross, torches' 22.5 lean)."""
    if not rot or not rot.get("angle"):
        return p
    ang = math.radians(float(rot["angle"]))
    o = rot.get("origin", (8, 8, 8))
    axis = rot.get("axis", "y")
    x, y, z = p[0] - o[0], p[1] - o[1], p[2] - o[2]
    c, s = math.cos(ang), math.sin(ang)
    if axis == "x":
        y, z = y * c - z * s, y * s + z * c
    elif axis == "y":
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    if rot.get("rescale"):
        scale = 1 / max(abs(c), abs(s))
        if axis != "x": x *= scale
        if axis != "y": y *= scale
        if axis != "z": z *= scale
    return (x + o[0], y + o[1], z + o[2])


@dataclass
class Quad:
    corners: list                # 4 x (x, y, z), block-local in 0..1
    uvs: list                    # 4 x (u, v) in 0..16
    texture: str | None
    face: str                    # the world direction it points after rotation
    cull: str | None             # the world direction whose neighbour may hide it
    tint: bool = False
    emit: int = 0                # block light level, 0..15
    connect: bool = False        # a fusion:connecting texture, tile chosen per neighbour


@dataclass
class BlockModel:
    name: str
    tail: str
    props: dict
    quads: list = field(default_factory=list)
    standin: str | None = None   # why this is not what the game draws


def _parse_state(state):
    name, _, body = state.partition("[")
    props = {}
    for part in body.rstrip("]").split(","):
        if part:
            k, _, v = part.partition("=")
            props[k.strip()] = v.strip()
    return name, props


def light_level(tail, props):
    if props.get("lit") == "false":
        return 0
    if "light_level" in props:
        return int(props["light_level"])
    if tail in walk.LIGHT:
        return walk.LIGHT[tail]
    if tail in walk.LIT_LIGHT:
        return walk.LIT_LIGHT[tail] if props.get("lit") == "true" else 0
    if tail == "redstone_lamp":
        return 0
    if "soul" in tail and "lantern" in tail:
        return 10
    if "lantern" in tail or "froglight" in tail or tail.endswith("_lamp"):
        return 15
    return 0


class Baker:
    def __init__(self, stack):
        self.stack = stack
        self.models: dict = {}
        self.textures: dict = {}      # name -> RGBA ndarray, first animation frame
        self._connect: dict = {}
        self._opaque: dict = {}
        self.missing_textures: set = set()

    # ------------------------------------------------------------- textures
    def texture(self, name):
        if name in self.textures:
            return self.textures[name]
        raw = self.stack._tex_raw(name) if name else None
        if raw is None:
            self.textures[name] = None
            if name:
                self.missing_textures.add(name)
            return None
        img = np.asarray(Image.open(io.BytesIO(raw)).convert("RGBA"), dtype=np.uint8)
        h, w = img.shape[:2]
        if h > w and h % w == 0:      # an animation strip: the first frame
            img = img[:w]
        self.textures[name] = img
        return img

    def is_connecting(self, name):
        """fusion:connecting textures are a grid of 16 tiles per neighbour pattern."""
        if name in self._connect:
            return self._connect[name]
        ns, _, path = (name or "").partition(":")
        rel = f"assets/{ns}/textures/{path}.png.mcmeta"
        found = False
        for src in reversed(self.stack.sources):
            raw = src.read(rel)
            if raw:
                try:
                    found = json.loads(raw).get("fusion", {}).get("type") == "connecting"
                except ValueError:
                    pass
                break
        self._connect[name] = found
        return found

    # --------------------------------------------------------------- models
    def _chain(self, ref):
        """(textures, elements, extra) walking parents *through* custom loaders."""
        textures, elements, extra = {}, None, {}
        seen = set()
        while ref and ref not in seen:
            seen.add(ref)
            doc = self.stack._json("models", ref, ns_default=None)
            if isinstance(doc, A.Unresolved):
                break
            for k, v in doc.get("textures", {}).items():
                textures.setdefault(k, v)
            if elements is None and "elements" in doc:
                elements = doc["elements"]
            for k in ("support", "loader"):
                if k in doc:
                    extra.setdefault(k, doc[k])
            p = doc.get("parent")
            if not p:
                break
            ref = p if ":" in p else f"minecraft:{p}"
        return textures, elements, extra

    def _applied(self, name, props):
        doc = self.stack._json("blockstates", name, ns_default=None)
        if isinstance(doc, A.Unresolved):
            return None
        as_list = lambda v: v if isinstance(v, list) else [v]
        if "variants" in doc:
            entry, _ = self.stack._pick_variant(doc["variants"], props, name)
            return as_list(entry)[:1] if entry else None
        if "multipart" in doc:
            out = []
            for part in doc["multipart"]:
                if self.stack._when_matches(part.get("when"), props):
                    out += as_list(part["apply"])[:1]
            return out or None
        return None

    def _bake_model(self, ref, x, y, uvlock, emit, out, offset=(0, 0, 0), overrides=None):
        textures, elements, extra = self._chain(ref)
        textures = {**textures, **(overrides or {})}
        if "support" in extra:        # amendments' wall lantern: bracket + a hanging lantern
            sup = extra["support"]    # either a model name or an inline {parent, textures}
            inline = sup if isinstance(sup, dict) else {"parent": sup}
            self._bake_model(inline["parent"], x, y, uvlock, 0, out, overrides=inline.get("textures"))
            self._bake_state("minecraft:lantern[hanging=true,waterlogged=false]", out, y_turn=y)
            return True
        if elements is None:
            return False
        for el in elements:
            lo = tuple(float(v) for v in el["from"])
            hi = tuple(float(v) for v in el["to"])
            for fname, fd in (el.get("faces") or {}).items():
                tex = self.stack._resolve_tex_var(textures, fd.get("texture", "")) \
                    if fd.get("texture") else None
                tex = A._ensure_ns(tex)
                pts = [_element_rotate(p, el.get("rotation")) for p in _corners(fname, lo, hi)]
                uv = fd.get("uv") or _default_uv(fname, lo, hi)
                uvs = _uv_corners(uv, fd.get("rotation"))
                pts = [_rot_y(_rot_x(p, x), y) for p in pts]
                world = _rot_dir(fname, x, y)
                if uvlock:
                    uvs = [_plane_uv(world, p) for p in pts]
                cull = fd.get("cullface")
                out.append(Quad(
                    corners=[tuple((p[i] + offset[i]) / 16.0 for i in range(3)) for p in pts],
                    uvs=uvs, texture=tex, face=world,
                    cull=_rot_dir(cull, x, y) if cull else None,
                    tint=fd.get("tintindex") is not None,
                    emit=emit, connect=self.is_connecting(tex)))
        return True

    def _bake_state(self, state, out, y_turn=0):
        name, props = _parse_state(state)
        tail = name.split(":")[-1]
        emit = light_level(tail, props)
        applied = self._applied(name, props)
        if not applied:
            return False
        ok = False
        for e in applied:
            if e.get("model"):
                x = int(e.get("x") or 0) % 360
                y = (int(e.get("y") or 0) + y_turn) % 360
                ok |= self._bake_model(e["model"], x, y, e.get("uvlock", False), emit, out)
        return ok

    def model(self, state) -> BlockModel:
        if state in self.models:
            return self.models[state]
        name, props = _parse_state(state)
        tail = name.split(":")[-1]
        m = BlockModel(name, tail, props)
        if tail in ("water", "lava"):
            pass                                   # geometry depends on neighbours: see bake()
        elif tail == "chest" or tail == "trapped_chest":
            m.quads = _chest_quads(props.get("facing", "north"), tail)
        elif tail.endswith("_bed"):
            m.quads = _bed_quads(tail, props)
            m.standin = "bed drawn as wool boxes (game: block entity)"
        elif not self._bake_state(state, m.quads):
            fallback = _fallback_state(tail)
            if fallback and self._bake_state(fallback, m.quads):
                m.standin = f"drawn as {fallback} (no resources for it here)"
            else:
                m.quads = _box_quads((3, 0, 3), (13, 10, 13), "minecraft:block/gray_concrete")
                m.standin = "grey box (no model the pipeline can read)"
        self._dedupe_coplanar(m)
        self.models[state] = m
        return m

    @staticmethod
    def _dedupe_coplanar(m):
        """Push later coplanar faces out a hair (grass overlay, cross planes' back faces)."""
        seen = {}
        for q in m.quads:
            d = DIRS[q.face]
            axis = next(i for i in range(3) if d[i])
            pos = round(q.corners[0][axis], 4)
            flat = all(abs(c[axis] - q.corners[0][axis]) < 1e-6 for c in q.corners)
            key = (axis, pos) if flat else None
            n = seen.get(key, 0) if key else 0
            if key:
                seen[key] = n + 1
            if n:
                s = NUDGE * n
                q.corners = [tuple(c[i] + d[i] * s for i in range(3)) for c in q.corners]

    # ------------------------------------------------------------ occlusion
    def occludes(self, state, direction):
        """Does a block in `state` fully and opaquely cover its `direction` side?"""
        key = (state, direction)
        if key in self._opaque:
            return self._opaque[key]
        m = self.model(state)
        axis = next(i for i in range(3) if DIRS[direction][i])
        plane = 1.0 if DIRS[direction][axis] > 0 else 0.0
        hit = False
        for q in m.quads:
            if q.face != direction:
                continue
            cs = q.corners
            if any(abs(c[axis] - plane) > 0.01 for c in cs):
                continue
            others = [i for i in range(3) if i != axis]
            if not all(min(c[i] for c in cs) < 0.01 and max(c[i] for c in cs) > 0.99 for i in others):
                continue
            if self._opaque_quad(q):
                hit = True
                break
        self._opaque[key] = hit
        return hit

    def _opaque_quad(self, q):
        if "glass" in (q.texture or ""):
            return False
        img = self.texture(q.texture)
        if img is None:
            return False
        h, w = img.shape[:2]
        us = [u for u, _ in q.uvs]
        vs = [v for _, v in q.uvs]
        u0, u1 = sorted((min(us), max(us)))
        v0, v1 = sorted((min(vs), max(vs)))
        crop = img[int(v0 / 16 * h):max(int(v0 / 16 * h) + 1, int(v1 / 16 * h)),
                   int(u0 / 16 * w):max(int(u0 / 16 * w) + 1, int(u1 / 16 * w))]
        return crop.size > 0 and float((crop[..., 3] < 128).mean()) <= 0.02


def _fallback_state(tail):
    """A plain relative for a block whose resources this instance generates at run time."""
    if tail.endswith("bookshelf"):
        return "minecraft:bookshelf"
    if "cauldron" in tail:
        return "minecraft:cauldron"
    return None


def _box_quads(lo, hi, tex, emit=0):
    out = []
    for face in DIRS:
        out.append(Quad([tuple(v / 16.0 for v in p) for p in _corners(face, lo, hi)],
                        _uv_corners(_default_uv(face, lo, hi), 0), tex, face, None, emit=emit))
    return out


def _px_uv(rect):
    """A rect in 64x64 entity-texture pixels, in the 0..16 units quads carry."""
    return tuple(v / 4.0 for v in rect)


def _chest_quads(facing, tail):
    """The game draws chests from a block entity; this is that box from its own texture."""
    tex = "minecraft:entity/chest/" + ("trapped" if tail.startswith("trapped") else "normal")
    # faces for a chest whose front looks north, then turned to `facing`
    parts = [
        ((1, 0, 1), (15, 10, 15), {"down": (28, 19, 42, 33), "south": (42, 33, 56, 43),
                                   "north": (14, 33, 28, 43), "west": (28, 33, 42, 43),
                                   "east": (0, 33, 14, 43)}),
        ((1, 9, 1), (15, 14, 15), {"up": (14, 0, 28, 14), "south": (42, 14, 56, 19),
                                   "north": (14, 14, 28, 19), "west": (28, 14, 42, 19),
                                   "east": (0, 14, 14, 19)}),
        ((7, 7, 0), (9, 11, 1), {"north": (1, 1, 3, 5), "up": (1, 0, 3, 1), "down": (3, 0, 5, 1),
                                 "west": (3, 1, 4, 5), "east": (0, 1, 1, 5)}),
    ]
    turn = {"north": 0, "east": 90, "south": 180, "west": 270}.get(facing, 0)
    out = []
    for lo, hi, faces in parts:
        for face, rect in faces.items():
            pts = [_rot_y(p, turn) for p in _corners(face, lo, hi)]
            out.append(Quad([tuple(v / 16.0 for v in p) for p in pts],
                            _uv_corners(_px_uv(rect), 0), tex, _rot_dir(face, 0, turn), None))
    return out


def _bed_quads(tail, props):
    wool = f"minecraft:block/{tail[:-4]}_wool"
    out = _box_quads((0, 3, 0), (16, 9, 16), wool)
    if props.get("part") == "head":
        out += _box_quads((1, 9, 1), (15, 11, 15), "minecraft:block/white_wool")
    for lo in ((0, 0, 0), (13, 0, 0), (0, 0, 13), (13, 0, 13)):
        out += _box_quads(lo, (lo[0] + 3, 3, lo[2] + 3), "minecraft:block/oak_planks")
    return out


# ------------------------------------------------------------------ materials
_METAL = re.compile(r"iron|gold|copper|netherite|chain|anvil|steel|brass|zinc|sheet_metal|lantern")
_POLISH = re.compile(r"polished|quartz|smooth|concrete|glazed|prismarine|calcite|obsidian|amethyst")
_WOOD = re.compile(r"plank|log|wood|door|fence|stairs|slab|trapdoor|barrel|bookshelf|crafting")
_SOFT = re.compile(r"wool|carpet|moss|hay|sand|dirt|mud|gravel|grass|leaves|concrete_powder|bed")
_FOLIAGE = re.compile(r"leaves|azalea|vine|fern|grass|flower|sapling|tulip|rose|lily|moss_carpet|bush")
_GLASS = re.compile(r"glass|^ice$|packed_ice")


def material_class(tail, texture):
    """-> dict of look parameters for a (block, texture) pair."""
    tex = (texture or "").split("/")[-1]
    both = f"{tail} {tex}"
    if tail == "water":
        return {"cls": "water", "rough": 0.08, "metal": 0.0}
    if tail == "lava":
        return {"cls": "lava", "rough": 0.6, "metal": 0.0}
    if _GLASS.search(tail) or "glass" in tex:
        return {"cls": "glass", "rough": 0.06, "metal": 0.0}
    if _FOLIAGE.search(tail):
        return {"cls": "foliage", "rough": 0.55, "metal": 0.0}
    if _METAL.search(both) and "lantern" not in tail:
        rough = 0.5 if ("oxidized" in both or "weathered" in both) else 0.34
        return {"cls": "solid", "rough": rough, "metal": 0.85}
    if "lantern" in both:
        return {"cls": "solid", "rough": 0.4, "metal": 0.6}
    if _POLISH.search(both):
        return {"cls": "solid", "rough": 0.36, "metal": 0.0}
    if _SOFT.search(both):
        return {"cls": "solid", "rough": 0.95, "metal": 0.0}
    if _WOOD.search(both):
        return {"cls": "solid", "rough": 0.62, "metal": 0.0}
    return {"cls": "solid", "rough": 0.78, "metal": 0.0}


def _srgb_to_linear(c):
    c = c / 255.0
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def _tint_rgb(tail):
    if tail == "birch_leaves":
        rgb = (128, 167, 85)
    elif tail == "spruce_leaves":
        rgb = (97, 153, 97)
    elif "leaves" in tail or "vine" in tail:
        rgb = (119, 171, 47)
    elif tail == "water":
        rgb = (63, 118, 228)
    else:
        rgb = (145, 189, 89)
    return tuple(_srgb_to_linear(c) for c in rgb)


# -------------------------------------------------------------- whole-build bake
def _connect_uv(baker, q, block, name, blocks_names):
    """Pick the tile of a fusion 'connecting' grid from the same-block neighbours of this face."""
    c = q.corners
    right = tuple(np.sign(np.round(np.subtract(c[3], c[0]), 3)).astype(int))
    down = tuple(np.sign(np.round(np.subtract(c[1], c[0]), 3)).astype(int))

    def same(d):
        return blocks_names.get((block[0] + d[0], block[1] + d[1], block[2] + d[2])) == name
    r, l = same(right), same(tuple(-v for v in right))
    b, t = same(down), same(tuple(-v for v in down))
    col = {(False, False): 0, (False, True): 1, (True, True): 2, (True, False): 3}[(l, r)]
    row = {(False, False): 0, (False, True): 1, (True, True): 2, (True, False): 3}[(t, b)]
    size = 2.0                  # the grid is 8 tiles across, so one tile is 2 of 16 units
    u0, v0 = col * size, row * size
    return [(u0, v0), (u0, v0 + size), (u0 + size, v0 + size), (u0 + size, v0)]


# Create's connected textures live in its code, not its assets: texture -> 8x8 sheet
# (CTType OMNIDIRECTIONAL, AllCTTypes.java).  The game draws framed glass from the sheet, so a
# wall of it reads as one window with a frame round the outside, not a grid of little frames.
CREATE_CT = {"create:block/palettes/framed_glass": "create:block/palettes/framed_glass_connected"}


def create_ct_index(up, right, down, left, tl, tr, bl, br):
    """Create's OMNIDIRECTIONAL tile index (tileX + 8 * tileY) from the 8 neighbours."""
    borders = (not up) + (not right) + (not down) + (not left)
    tx = up + 2 * down
    ty = left + 2 * right
    if borders == 0:
        tx += tr + 2 * tl
        ty += 2 * br + bl
    if borders == 1:
        if not right and (tl or bl):
            ty, tx = 4, -1 + bl + 2 * tl
        if not left and (tr or br):
            ty, tx = 5, -1 + br + 2 * tr
        if not down and (tl or tr):
            ty, tx = 6, -1 + tl + 2 * tr
        if not up and (bl or br):
            ty, tx = 7, -1 + bl + 2 * br
    if borders == 2 and ((up and left and tl) or (down and left and bl) or
                         (up and right and tr) or (down and right and br)):
        tx += 3
    return tx + 8 * ty


def _create_ct_uv(q, block, name, blocks_names):
    """The tile of a Create connected sheet for this face: a neighbour connects when it is the
    same block and the block in front of it (along the face normal) is not (Create's
    isBeingBlocked)."""
    c = q.corners
    right = tuple(np.sign(np.round(np.subtract(c[3], c[0]), 3)).astype(int))
    down = tuple(np.sign(np.round(np.subtract(c[1], c[0]), 3)).astype(int))
    nrm = DIRS[q.face]

    def same(*ds):
        d = tuple(sum(v) for v in zip(*ds))
        p = (block[0] + d[0], block[1] + d[1], block[2] + d[2])
        front = (p[0] + nrm[0], p[1] + nrm[1], p[2] + nrm[2])
        return blocks_names.get(p) == name and blocks_names.get(front) != name
    up = tuple(-v for v in down)
    left = tuple(-v for v in right)
    i = create_ct_index(same(up), same(right), same(down), same(left),
                        same(up, left), same(up, right), same(down, left), same(down, right))
    u0, v0 = (i % 8) * 2.0, (i // 8) * 2.0
    return [(u0, v0), (u0, v0 + 2.0), (u0 + 2.0, v0 + 2.0), (u0 + 2.0, v0)]


def _fluid_quads(pos, state, tail, blocks, baker):
    """Water and lava: a top at 14/16 unless the same fluid is above, sides where exposed."""
    tex = f"minecraft:block/{tail}_still"
    above = blocks.get((pos[0], pos[1] + 1, pos[2]), "")
    high = 16 if above.split("[")[0].endswith(f":{tail}") else 14
    out = []
    for face, d in DIRS.items():
        n = blocks.get((pos[0] + d[0], pos[1] + d[1], pos[2] + d[2]))
        if n is not None:
            if n.split("[")[0].endswith(f":{tail}") or baker.occludes(n, OPP[face]):
                continue
        if face == "down" and n is None:
            pass
        lo, hi = (0, 0, 0), (16, high, 16)
        out.append(Quad([tuple(v / 16.0 for v in p) for p in _corners(face, lo, hi)],
                        _uv_corners(_default_uv(face, lo, hi), 0), tex, face, None,
                        tint=tail == "water", emit=15 if tail == "lava" else 0))
    return out


def bake(blocks: dict, unit_of: dict, baker: Baker):
    """-> geometry arrays and the material table.

    blocks: {pos: state}; unit_of: {pos: build-order index}. A face culled by a neighbour needs
    that neighbour placed no later than itself.
    """
    positions, uvs, tints, mats, units = [], [], [], [], []
    materials = {}
    standins = {}
    names = {p: s.split("[")[0] for p, s in blocks.items()}
    for pos, state in blocks.items():
        m = baker.model(state)
        if m.standin:
            standins.setdefault(m.name, {"count": 0, "why": m.standin})
            standins[m.name]["count"] += 1
        quads = _fluid_quads(pos, state, m.tail, blocks, baker) if m.tail in ("water", "lava") \
            else m.quads
        step = unit_of[pos]
        h = hash(pos) & 0xffff
        shade = 0.965 + 0.07 * (h / 0xffff)    # a little per-block variation
        for q in quads:
            if q.cull:
                d = DIRS[q.cull]
                npos = (pos[0] + d[0], pos[1] + d[1], pos[2] + d[2])
                ns = blocks.get(npos)
                if ns is not None and unit_of[npos] <= step:
                    same_glass = names[npos] == m.name and material_class(m.tail, q.texture)["cls"] == "glass"
                    if same_glass or baker.occludes(ns, OPP[q.cull]):
                        continue
            tex, quv = q.texture, None
            if q.texture in CREATE_CT and baker.texture(CREATE_CT[q.texture]) is not None:
                tex = CREATE_CT[q.texture]
                quv = _create_ct_uv(q, pos, m.name, names)
            key = (tex, m.tail if q.emit or m.tail in ("water", "lava") else _look_key(m.tail, tex),
                   q.emit)
            mid = materials.get(key)
            if mid is None:
                mid = len(materials)
                materials[key] = mid
            if quv is None:
                quv = _connect_uv(baker, q, pos, m.name, names) if q.connect else q.uvs
            positions.append([(pos[0] + c[0], pos[1] + c[1], pos[2] + c[2]) for c in q.corners])
            uvs.append(quv)
            t = _tint_rgb(m.tail) if q.tint else (1.0, 1.0, 1.0)
            tints.append((t[0] * shade, t[1] * shade, t[2] * shade))
            mats.append(mid)
            units.append(step)
    P = np.asarray(positions, np.float32).reshape(-1, 4, 3)
    # Minecraft (x east, y up, z south) -> Blender (x, -z, y); both right-handed
    verts = np.stack([P[..., 0], -P[..., 2], P[..., 1]], axis=-1)
    uv = np.asarray(uvs, np.float32).reshape(-1, 4, 2) / 16.0
    uv[..., 1] = 1.0 - uv[..., 1]
    arrays = {"verts": verts, "uv": uv, "tint": np.asarray(tints, np.float32).reshape(-1, 3),
              "mat": np.asarray(mats, np.int32), "unit": np.asarray(units, np.int32)}
    table = []
    for (tex, tail, emit), mid in sorted(materials.items(), key=lambda kv: kv[1]):
        look = material_class(tail, tex)
        table.append({"id": mid, "texture": tex, "tail": tail, "emit": emit, **look})
    return arrays, table, standins


def _look_key(tail, tex):
    """Materials can be shared between blocks with the same texture and the same look."""
    return tail if material_class(tail, tex)["cls"] != "solid" else \
        "|".join(str(v) for v in material_class(tail, tex).values())


def write_textures(baker, table, directory):
    """Write each used texture once; return material table entries with `file` + `has_alpha`."""
    os.makedirs(directory, exist_ok=True)
    files = {}
    for m in table:
        tex = m["texture"]
        if tex not in files:
            img = baker.texture(tex)
            if img is None:
                files[tex] = (None, False)
            else:
                fn = re.sub(r"[^a-zA-Z0-9_.-]+", "_", tex) + ".png"
                Image.fromarray(img).save(os.path.join(directory, fn))
                files[tex] = (fn, bool((img[..., 3] < 250).any()))
        m["file"], m["has_alpha"] = files[tex]
    return table
