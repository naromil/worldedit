"""
schemgen — author Minecraft builds as WorldEdit .schem (Sponge Schematic v2) files.

Verified against WorldEdit 7.2.15's own SpongeSchematicReader bytecode:
  * root compound named "Schematic"
  * Version: Int = 2, DataVersion: Int = 3465 (Minecraft 1.20.1)
  * Width / Height / Length: Short
  * Offset: IntArray of exactly 3 ints   (reader throws "Invalid offset specified" otherwise)
  * PaletteMax: Int must equal len(Palette)
  * Palette: Compound { "namespace:block[state=v]": Int index }
  * BlockData: ByteArray of varints (7-bit groups, LSB first), ordered y -> z -> x

Design convention: (0,0,0) is the point that lands at the player's feet on //paste.
Ground plane goes at y=0, and the build may use negative coordinates freely;
save() normalises to a non-negative region and stores Offset = -min so the
design origin keeps its meaning.
"""
from __future__ import annotations

import gzip
import os
import struct
from typing import Dict, Iterable, List, Tuple

Vec = Tuple[int, int, int]


def _minecraft_dir() -> str:
    """The game's `minecraft/` folder that every tool here reads from and saves schematics to:
    $WORLDEDIT_MINECRAFT, else the path in ~/.config/worldedit/minecraft, else ~/.minecraft."""
    path = os.environ.get("WORLDEDIT_MINECRAFT", "").strip()
    if not path:
        try:
            with open(os.path.expanduser("~/.config/worldedit/minecraft")) as fh:
                path = fh.read().strip()
        except FileNotFoundError:
            pass
    return os.path.expanduser(path or "~/.minecraft")


MINECRAFT_DIR = _minecraft_dir()
DEFAULT_SCHEMATIC_DIR = os.path.join(MINECRAFT_DIR, "config/worldedit/schematics")

# Create's schematicannon reads .nbt only, and Litematica's default schematic
# directory is the same `schematics/` folder, so one .nbt serves both.
DEFAULT_STRUCTURE_DIR = os.path.join(MINECRAFT_DIR, "schematics")

# DataVersion per Minecraft release (data/data_versions.json era values)
DATA_VERSIONS = {
    "1.16.5": 2586,
    "1.18.2": 2975,
    "1.19": 3105,
    "1.19.2": 3120,
    "1.20.1": 3465,
    "1.21.1": 3955,
}

# ---------------------------------------------------------------- NBT writer

_TAG_BYTE, _TAG_SHORT, _TAG_INT, _TAG_LONG = 1, 2, 3, 4
_TAG_BYTE_ARRAY, _TAG_STRING, _TAG_LIST, _TAG_COMPOUND, _TAG_INT_ARRAY = 7, 8, 9, 10, 11
_TAG_END = 0


def _w_string(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _tag(tag_type: int, name: str, payload: bytes) -> bytes:
    return bytes([tag_type]) + _w_string(name) + payload


def t_int(name: str, v: int) -> bytes:
    return _tag(_TAG_INT, name, struct.pack(">i", v))


def t_short(name: str, v: int) -> bytes:
    return _tag(_TAG_SHORT, name, struct.pack(">h", v))


def t_byte_array(name: str, data: bytes) -> bytes:
    return _tag(_TAG_BYTE_ARRAY, name, struct.pack(">i", len(data)) + data)


def t_int_array(name: str, values: Iterable[int]) -> bytes:
    values = list(values)
    return _tag(_TAG_INT_ARRAY, name, struct.pack(">i", len(values)) + struct.pack(f">{len(values)}i", *values))


def t_compound(name: str, body: bytes) -> bytes:
    return _tag(_TAG_COMPOUND, name, body) + bytes([_TAG_END])


def t_string_compound(name: str, entries: Dict[str, str]) -> bytes:
    """Compound of String tags (used for Metadata)."""
    body = b""
    for k, v in entries.items():
        body += _tag(_TAG_STRING, k, _w_string(v))
    return t_compound(name, body)


def t_metadata(name: str, strings: Dict[str, str], ints: Dict[str, int]) -> bytes:
    """Metadata compound mixing String and Int tags.

    WorldEdit's reader (SpongeSchematicReader.readVersion1) requires
    Metadata.WEOffsetX/Y/Z to be IntTag or it throws
    "WEOffsetX tag is not of tag type com.sk89q.jnbt.IntTag".
    """
    body = b""
    for k, v in strings.items():
        body += _tag(_TAG_STRING, k, _w_string(v))
    for k, v in ints.items():
        body += t_int(k, int(v))
    return t_compound(name, body)


def t_palette(name: str, palette: Dict[str, int]) -> bytes:
    body = b""
    for state, idx in palette.items():
        body += t_int(state, idx)
    return t_compound(name, body)


def t_string(name: str, v: str) -> bytes:
    return _tag(_TAG_STRING, name, _w_string(v))


def _compound_body(body: bytes) -> bytes:
    """A compound's payload with no tag header — for elements inside a LIST."""
    return body + bytes([_TAG_END])


def t_list_int(name: str, values: Iterable[int]) -> bytes:
    values = list(values)
    head = bytes([_TAG_INT]) + struct.pack(">i", len(values))
    return _tag(_TAG_LIST, name, head + struct.pack(f">{len(values)}i", *values))


def t_list_compound(name: str, bodies: Iterable[bytes]) -> bytes:
    """LIST of Compound. An EMPTY list must declare element type 0, not 10 —
    verified against the game's own structure files (`/entities` in
    ab_library.nbt, room.nbt and vanilla log_cabin.nbt all say elem_type=0)."""
    bodies = list(bodies)
    if not bodies:
        return _tag(_TAG_LIST, name, bytes([_TAG_END]) + struct.pack(">i", 0))
    head = bytes([_TAG_COMPOUND]) + struct.pack(">i", len(bodies))
    return _tag(_TAG_LIST, name, head + b"".join(_compound_body(b) for b in bodies))


_AIR_NAMES = ("minecraft:air", "minecraft:cave_air", "minecraft:void_air")


def split_state(state: str) -> Tuple[str, Dict[str, str]]:
    """'minecraft:oak_stairs[facing=east,half=bottom]' -> (name, properties).

    Sponge stores a block state as one string; vanilla structure templates store
    it as {Name: String, Properties: {k: String}}.
    """
    if "[" not in state:
        return state, {}
    name, _, rest = state.partition("[")
    props: Dict[str, str] = {}
    for part in rest.rstrip("]").split(","):
        if part:
            k, _, v = part.partition("=")
            props[k.strip()] = v.strip()
    return name, props


def is_air(state: str) -> bool:
    return split_state(state)[0] in _AIR_NAMES


def write_varint(out: bytearray, value: int) -> None:
    """Sponge v2 BlockData encoding: 7 bits per byte, LSB first, high bit = continue."""
    if value < 0:
        raise ValueError("varint must be non-negative")
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            return


# ---------------------------------------------------------------- build model


class Build:
    """Sparse block store with drawing helpers and a role->block palette."""

    def __init__(self, palette: Dict[str, str] | None = None):
        self.blocks: Dict[Vec, str] = {}
        # role -> block state, e.g. {"wall": "minecraft:stone_bricks"}
        self.palette: Dict[str, str] = palette or {}

    # -- palette ---------------------------------------------------------
    def resolve(self, block: str) -> str:
        if block in self.palette:
            return self.palette[block]
        if ":" not in block and block not in self.palette:
            # a bare unknown role is almost always a typo
            raise KeyError(f"unknown palette role or un-namespaced block: {block!r}")
        return block

    # -- primitives ------------------------------------------------------
    def set(self, x: int, y: int, z: int, block: str) -> "Build":
        self.blocks[(int(x), int(y), int(z))] = self.resolve(block)
        return self

    def clear(self, x: int, y: int, z: int) -> "Build":
        self.blocks.pop((int(x), int(y), int(z)), None)
        return self

    def carve(self, a: Vec, b: Vec) -> "Build":
        """Delete every stored block in the (inclusive) box — used for interiors."""
        (x1, y1, z1), (x2, y2, z2) = a, b
        if x1 > x2 or y1 > y2 or z1 > z2:
            return self
        for x in range(x1, x2 + 1):
            for y in range(y1, y2 + 1):
                for z in range(z1, z2 + 1):
                    self.blocks.pop((x, y, z), None)
        return self

    def fill(self, a: Vec, b: Vec, block: str) -> "Build":
        (x1, y1, z1), (x2, y2, z2) = a, b
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    self.blocks[(x, y, z)] = self.resolve(block)
        return self

    def box(self, a: Vec, b: Vec, block: str) -> "Build":
        """Hollow rectangular shell (floor, ceiling, 4 walls)."""
        return self.hollow(a, b, block, block)

    def hollow(self, a: Vec, b: Vec, shell: str, floor: str | None = None,
               ceiling: str | None = None) -> "Build":
        (x1, y1, z1), (x2, y2, z2) = a, b
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)
        z1, z2 = min(z1, z2), max(z1, z2)
        self.carve((x1 + 1, y1 + 1, z1 + 1), (x2 - 1, y2 - 1, z2 - 1))
        self.fill((x1, y1, z1), (x2, y1, z2), floor or shell)
        self.fill((x1, y2, z1), (x2, y2, z2), ceiling or shell)
        for y in range(y1, y2 + 1):
            self.fill((x1, y, z1), (x1, y, z2), shell)
            self.fill((x2, y, z1), (x2, y, z2), shell)
            self.fill((x1, y, z1), (x2, y, z1), shell)
            self.fill((x1, y, z2), (x2, y, z2), shell)
        return self

    def walls(self, a: Vec, b: Vec, block: str) -> "Build":
        (x1, y1, z1), (x2, y2, z2) = a, b
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)
        z1, z2 = min(z1, z2), max(z1, z2)
        for y in range(y1, y2 + 1):
            self.fill((x1, y, z1), (x1, y, z2), block)
            self.fill((x2, y, z1), (x2, y, z2), block)
            self.fill((x1, y, z1), (x2, y, z1), block)
            self.fill((x1, y, z2), (x2, y, z2), block)
        return self

    def pillar(self, x: int, z: int, y1: int, y2: int, block: str) -> "Build":
        return self.fill((x, y1, z), (x, y2, z), block)

    def cylinder(self, cx: int, cz: int, y1: int, y2: int, r: float, block: str,
                 hollow_thickness: int = 0) -> "Build":
        x0, x1 = int(cx - r - 1), int(cx + r + 1)
        z0, z1 = int(cz - r - 1), int(cz + r + 1)
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                d = ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5
                if d > r:
                    continue
                if hollow_thickness and d < r - hollow_thickness:
                    continue
                self.fill((x, y1, z), (x, y2, z), block)
        return self

    def sphere(self, c: Vec, r: float, block: str, hollow: bool = False) -> "Build":
        cx, cy, cz = c
        x0, x1 = int(cx - r - 1), int(cx + r + 1)
        y0, y1 = int(cy - r - 1), int(cy + r + 1)
        z0, z1 = int(cz - r - 1), int(cz + r + 1)
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    d = ((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) ** 0.5
                    if d > r or (hollow and d < r - 1):
                        continue
                    self.blocks[(x, y, z)] = self.resolve(block)
        return self

    def gable_roof(self, a: Vec, b: Vec, block: str, axis: str = "x",
                   roof_block: str | None = None, fill_ends: bool = False) -> "Build":
        """Triangular prism roof over a footprint. axis='x' means the ridge runs along X.

        a is the origin corner (its Y is the eave height), b the far corner.
        fill_ends=True also fills the two triangular gable faces.
        """
        (x1, y1, z1), (x2, y2, z2) = a, b
        x1, x2 = min(x1, x2), max(x1, x2)
        z1, z2 = min(z1, z2), max(z1, z2)
        block = self.resolve(roof_block or block)
        span = (z2 - z1) if axis == "x" else (x2 - x1)
        if span < 1:
            raise ValueError("gable_roof needs a span of at least 2 blocks")
        half = span // 2
        for step in range(half + 1):
            y = y1 + step
            lo, hi = (z1 + step, z2 - step) if axis == "x" else (x1 + step, x2 - step)
            if axis == "x":
                for x in range(x1, x2 + 1):
                    self.blocks[(x, y, lo)] = block
                    self.blocks[(x, y, hi)] = block
            else:
                for z in range(z1, z2 + 1):
                    self.blocks[(lo, y, z)] = block
                    self.blocks[(hi, y, z)] = block
        if fill_ends:
            for step in range(1, half + 1):
                y = y1 + step
                lo, hi = (z1 + step, z2 - step) if axis == "x" else (x1 + step, x2 - step)
                if axis == "x":
                    for z in range(lo, hi + 1):
                        self.blocks[(x1, y, z)] = block
                        self.blocks[(x2, y, z)] = block
                else:
                    for x in range(lo, hi + 1):
                        self.blocks[(x, y, z1)] = block
                        self.blocks[(x, y, z2)] = block
        return self

    # -- bookkeeping -----------------------------------------------------
    def bounds(self) -> Tuple[Vec, Vec, Vec]:
        keys = list(self.blocks)
        xs = [k[0] for k in keys]; ys = [k[1] for k in keys]; zs = [k[2] for k in keys]
        mn = (min(xs), min(ys), min(zs))
        mx = (max(xs), max(ys), max(zs))
        dims = (mx[0] - mn[0] + 1, mx[1] - mn[1] + 1, mx[2] - mn[2] + 1)
        return mn, mx, dims

    def stats(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for b in self.blocks.values():
            out[b] = out.get(b, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: -kv[1]))


# ---------------------------------------------------------------- serialiser


def normalize(build: Build, origin_at: Vec | None = None, volume=None):
    """-> (blocks shifted so the region min is (0,0,0), Offset IntArray values).

    MEASURED PASTE BEHAVIOUR (WorldEdit 7.2.15, verified in game):
        world = paste_pos + (design - region_min) + Offset
    so the design point `origin_at` lands at paste_pos exactly when
        Offset = region_min - origin_at
    (For a build whose min corner is already the design origin this is (0,0,0).)
    The first version of this file had the sign inverted; a 5x5 pad with min
    (-2,0,-2) and Offset (2,0,2) pasted with its NW corner at paste_pos+(2,0,2)
    instead of centred on it, which pinned the rule down.

    `volume` forces the saved region to a given (min, max) box — use it to make a
    schematic cover exactly a known room, including its empty aisles.
    """
    if volume is not None:
        mn, mx = volume
        dims = (mx[0] - mn[0] + 1, mx[1] - mn[1] + 1, mx[2] - mn[2] + 1)
        outside = [c for c in build.blocks
                   if not (mn[0] <= c[0] <= mx[0] and mn[1] <= c[1] <= mx[1] and mn[2] <= c[2] <= mx[2])]
        if outside:
            raise ValueError(f"volume {volume} does not contain {outside[:4]}")
    else:
        mn, mx, dims = build.bounds()
    origin = origin_at or (0, 0, 0)
    offset = (mn[0] - origin[0], mn[1] - origin[1], mn[2] - origin[2])
    shifted = {(x - mn[0], y - mn[1], z - mn[2]): b for (x, y, z), b in build.blocks.items()}
    return shifted, offset


def pasted_world(build: Build, origin_at: Vec | None, paste_at: Vec, design_point: Vec,
                 volume=None) -> Vec:
    """Where `design_point` ends up in the world after //paste at `paste_at`."""
    if volume is not None:
        mn = volume[0]
    else:
        mn = build.bounds()[0]
    origin = origin_at or (0, 0, 0)
    offset = (mn[0] - origin[0], mn[1] - origin[1], mn[2] - origin[2])
    p = (design_point[0] - mn[0], design_point[1] - mn[1], design_point[2] - mn[2])
    return tuple(paste_at[i] + p[i] + offset[i] for i in range(3))


def save(build: Build, name: str, directory: str = DEFAULT_SCHEMATIC_DIR,
         mc_version: str = "1.20.1", origin_at: Vec | None = None,
         metadata: Dict[str, str] | None = None, volume=None) -> str:
    """Write <name>.schem. Returns the path.

    origin_at: the design coordinate that should land at the player's feet on
    //paste. Defaults to (0, 0, 0) — the convention used by the drawing helpers.
    volume: (min, max) design box to save even where it is empty — use it to make
    the file cover a known room exactly, aisles included.
    """
    if not build.blocks:
        raise ValueError("build is empty")
    origin = origin_at or (0, 0, 0)
    blocks, (off_x, off_y, off_z) = normalize(build, origin, volume)
    if volume is not None:
        mn, mx = volume
        dims = (mx[0] - mn[0] + 1, mx[1] - mn[1] + 1, mx[2] - mn[2] + 1)
    else:
        mn, _mx, dims = build.bounds()
    W, H, L = dims
    if max(W, H, L) > 32767:
        raise ValueError("dimension exceeds Short range")

    palette: Dict[str, int] = {"minecraft:air": 0}
    for b in blocks.values():
        if b not in palette:
            palette[b] = len(palette)

    data = bytearray()
    for y in range(H):
        for z in range(L):
            for x in range(W):
                write_varint(data, palette[blocks.get((x, y, z), "minecraft:air")])

    body = b"".join([
        t_int("Version", 2),
        t_int("DataVersion", DATA_VERSIONS[mc_version]),
        t_short("Width", W),
        t_short("Height", H),
        t_short("Length", L),
        t_int_array("Offset", (off_x, off_y, off_z)),
        t_int("PaletteMax", len(palette)),
        t_palette("Palette", palette),
        t_byte_array("BlockData", bytes(data)),
        t_metadata("Metadata",
                   {"Name": name, "Author": "Hermes Agent", **(metadata or {})},
                   {"WEOffsetX": off_x, "WEOffsetY": off_y, "WEOffsetZ": off_z}),
    ])
    raw = _tag(_TAG_COMPOUND, "Schematic", body) + bytes([_TAG_END])

    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, name if name.endswith(".schem") else name + ".schem")
    with gzip.GzipFile(path, "wb", mtime=0) as fh:
        fh.write(raw)

    ratio = 1 - len(build.blocks) / (dims[0] * dims[1] * dims[2])
    print(f"saved {path}")
    print(f"  size    {W} x {H} x {L}  ({len(build.blocks)} blocks, {len(palette)} palette entries, "
          f"{ratio:.0%} air)")
    print(f"  offset  ({off_x}, {off_y}, {off_z})   design {origin} lands exactly at the paste position")
    print(f"  span    x {off_x}..{off_x + W - 1}  y {off_y}..{off_y + H - 1}  "
          f"z {off_z}..{off_z + L - 1}    (relative to the paste position)")
    print(f"  in game: //schem load {name}   then   //paste")
    print(f"  file    {os.path.getsize(path) / 1024:.1f} KiB")
    return path


def structure_nbt(shifted: Dict[Vec, str], dims: Tuple[int, int, int],
                  mc_version: str = "1.20.1", include_air: bool = False) -> bytes:
    """Vanilla structure-template NBT bytes for a region of blocks.

    `shifted` is a normalized (non-negative) {pos: state-string} map, exactly
    what normalize() returns and what verify.decode() reads back out of a .schem.
    Used for the .nbt export, so a .schem and its .nbt carry the same block grid.
    """
    W, H, L = dims
    for c in shifted:
        if not (0 <= c[0] < W and 0 <= c[1] < H and 0 <= c[2] < L):
            raise ValueError(f"block at {c} lies outside the {W}x{H}x{L} region")

    palette: Dict[str, int] = {}
    cells: List[Vec] = []
    for y in range(H):
        for z in range(L):
            for x in range(W):
                state = shifted.get((x, y, z), "minecraft:air")
                if is_air(state) and not include_air:
                    continue                      # sparse: air is simply absent
                if state not in palette:
                    palette[state] = len(palette)
                cells.append((x, y, z))
    if not palette:
        raise ValueError("nothing to export — the region is entirely air")

    pal_entries = []
    for state in palette:
        name, props = split_state(state)
        body = t_string("Name", name)
        if props:
            body += t_compound("Properties", b"".join(
                _tag(_TAG_STRING, k, _w_string(v)) for k, v in props.items()))
        pal_entries.append(body)

    blk_entries = [
        t_list_int("pos", (x, y, z)) + t_int("state", palette[shifted[(x, y, z)]])
        for (x, y, z) in cells
    ]

    body = b"".join([
        t_int("DataVersion", DATA_VERSIONS[mc_version]),
        t_list_int("size", (W, H, L)),            # vanilla size is x, y, z
        t_list_compound("palette", pal_entries),
        t_list_compound("blocks", blk_entries),
        t_list_compound("entities", []),          # the game always writes this key
    ])
    return _tag(_TAG_COMPOUND, "", body) + bytes([_TAG_END])


def save_structure(build: Build, name: str, directory: str = DEFAULT_STRUCTURE_DIR,
                   mc_version: str = "1.20.1", origin_at: Vec | None = None,
                   include_air: bool = False, volume=None) -> str:
    """Write <name>.nbt (vanilla structure template) for Create / Litematica.

    Same region as save() — `origin_at` only ever affects the .schem's Offset
    metadata, because the vanilla format has no offset field at all.
    include_air=False (the default) omits air, which is what the game's own
    saves do: Create's schematicannon then only places the blocks it is given
    and leaves existing terrain alone. include_air=True writes the full box,
    which is the right choice when the paste should also clear the volume.
    """
    if not build.blocks:
        raise ValueError("build is empty")
    shifted, _offset = normalize(build, origin_at, volume)
    if volume is not None:
        dims = (volume[1][0] - volume[0][0] + 1,
                volume[1][1] - volume[0][1] + 1,
                volume[1][2] - volume[0][2] + 1)
    else:
        _mn, _mx, dims = build.bounds()

    raw = structure_nbt(shifted, dims, mc_version, include_air)
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, name if name.endswith(".nbt") else name + ".nbt")
    with gzip.GzipFile(path, "wb", mtime=0) as fh:
        fh.write(raw)

    W, H, L = dims
    placed = sum(1 for s in shifted.values() if include_air or not is_air(s))
    print(f"saved {path}")
    print(f"  size    {W} x {H} x {L}   blocks listed: {placed}"
          f"   mode: {'full box (air included)' if include_air else 'sparse (air omitted)'}")
    print(f"  in game: Create — put it in schematics/ and use the Schematicannon")
    print(f"           Litematica — M > Load Schematics > pick the file")
    print(f"  file    {os.path.getsize(path) / 1024:.1f} KiB")
    return path


def air_ratio(build: Build) -> float:
    _mn, _mx, dims = build.bounds()
    vol = dims[0] * dims[1] * dims[2]
    return 1 - (len(build.blocks) / vol)
