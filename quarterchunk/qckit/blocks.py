"""blocks.py — block-state helpers and the connection pass.

A WorldEdit paste does not update block shapes, so every pane, bar, fence and wall has to
carry its connections in the file, and every stair, log, door and lantern its orientation.
The property sets here are the ones the user's own world stores (sampled from Othplein,
`saves/Above and Beyond`), so the game accepts them unchanged.
"""
from __future__ import annotations

# side letter -> (dx, dz); north = -z, east = +x (QC UnitSide)
DIRS = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
OPP = {"N": "S", "S": "N", "E": "W", "W": "E"}
FACING = {"N": "north", "E": "east", "S": "south", "W": "west"}
SIDES = ("N", "E", "S", "W")

LANTERN = "minecraft:lantern[hanging=false,waterlogged=false]"
LANTERN_HANG = "minecraft:lantern[hanging=true,waterlogged=false]"


def base(s: str) -> str:
    return s.split("[")[0]


def short(s: str) -> str:
    return base(s).split(":")[-1]


def has_state(s: str) -> bool:
    return "[" in s


def stair(sid: str, side: str, half: str = "bottom", shape: str = "straight") -> str:
    """`side` is the stair's facing as a side letter: the tall back of the step."""
    return f"{sid}[facing={FACING[side]},half={half},shape={shape},waterlogged=false]"


def slab(sid: str, kind: str = "bottom") -> str:
    return f"{sid}[type={kind},waterlogged=false]"


def door(sid: str, side: str, half: str, hinge: str = "left") -> str:
    """`side` = the way a player faces walking in through the door."""
    extra = ",visible=true" if base(sid).endswith("framed_glass_door") else ""
    return (f"{sid}[facing={FACING[side]},half={half},hinge={hinge},open=false,"
            f"powered=false{extra}]")


def wall_light(sid: str, side: str) -> str:
    """A wall-hung light; `side` = the way it faces, i.e. away from the wall it hangs on."""
    if base(sid) == "amendments:wall_lantern":
        return f"{sid}[attachment=block,facing={FACING[side]},light_level=15,lit=true,waterlogged=false]"
    if base(sid).endswith("wall_torch"):
        return f"{sid}[facing={FACING[side]}]"
    return sid


_AXIS_SUFFIX = ("_log", "_wood", "_stem", "_hyphae", "basalt", "quartz_pillar", "purpur_pillar",
                "hay_block", "bone_block", "froglight", "_pillar")


# axis blocks whose id has no telling suffix ("cobbled_deepslate" has no axis, "deepslate" has)
_AXIS_IDS = {"minecraft:deepslate", "minecraft:infested_deepslate", "minecraft:bamboo_block",
             "minecraft:stripped_bamboo_block", "minecraft:muddy_mangrove_roots",
             "minecraft:ochre_froglight", "minecraft:verdant_froglight",
             "minecraft:pearlescent_froglight"}


def oriented(sid: str, axis: str = "y") -> str:
    """Give an axis block its axis; anything else passes through unchanged."""
    if has_state(sid):
        return sid
    b = base(sid)
    if b.startswith("rechiseled:"):
        return sid                              # connecting textures, no axis property
    if b.startswith("create:") and b.endswith("_pillar"):
        return f"{sid}[axis={axis},east=false,north=false,south=false,west=false]"
    if b.endswith(_AXIS_SUFFIX) or b in _AXIS_IDS:
        return f"{sid}[axis={axis}]"
    return sid


def leaves(sid: str) -> str:
    if has_state(sid) or "leaves" not in sid:
        return sid
    return f"{sid}[distance=1,persistent=true,waterlogged=false]"


def cornice(sid: str, out_side: str) -> str:
    """A row block one outside the wall plane: stairs go upside-down with their back to the
    wall (the measured `*_stairs[half=top]` corbel), anything else is placed as it is."""
    if base(sid).endswith("_stairs"):
        return stair(sid, OPP[out_side], "top")
    if base(sid).endswith("_slab"):
        return slab(sid, "top")
    return sid


def cornice_corner(sid: str, sx: str, sz: str) -> str:
    """The row block on the diagonal outside a convex corner whose outward sides are sx
    (W/E) and sz (N/S): an upside-down outer-corner stair joining both runs."""
    if base(sid).endswith("_stairs"):
        fac = OPP[sx]
        left = {"N": "W", "W": "S", "S": "E", "E": "N"}[fac]       # a stair's left, facing fac
        return stair(sid, fac, "top", "outer_left" if OPP[sz] == left else "outer_right")
    return cornice(sid, sx)


def cornice_inner(sid: str, s1: str, s2: str) -> str:
    """The row block in a concave (inside) corner, walls on its sides s1 and s2 seen from the
    wall, i.e. it stands outside the s1 face and the s2 face: an upside-down inner-corner stair
    with its back against both walls."""
    if base(sid).endswith("_stairs"):
        fac = OPP[s1]
        left = {"N": "W", "W": "S", "S": "E", "E": "N"}[fac]
        return stair(sid, fac, "top", "inner_left" if OPP[s2] == left else "inner_right")
    return cornice(sid, s1)


def complete(s: str) -> str:
    """Give a bare id the state the game would choose by default, so no palette entry is
    left for the game to guess (a bare `*_slab` matches no blockstate variant)."""
    if has_state(s):
        return s
    b = base(s)
    if b.endswith("_slab"):
        return slab(s)
    if b.endswith("_stairs"):
        return stair(s, "N")
    if b == "minecraft:lantern":
        return LANTERN
    if "leaves" in b:
        return leaves(s)
    if b in ("minecraft:grass_block", "minecraft:podzol", "minecraft:mycelium"):
        return f"{s}[snowy=false]"
    return oriented(s, "y")


# --- the connection pass ---------------------------------------------------------------

def kind(s: str | None) -> str | None:
    if not s:
        return None
    b = base(s)
    if b.endswith("_pane") or b.endswith("_bars") or b == "car:guard_rail":
        return "pane"
    if b.endswith("_fence"):
        return "fence"
    if b.endswith("_wall") and not b.endswith(("_sign", "_banner", "_torch", "_head", "_skull",
                                                "_fan")):
        return "wall"
    return None


_NOT_STURDY = ("stairs", "slab", "lantern", "torch", "door", "trapdoor", "carpet", "button",
               "pressure_plate", "sign", "lavender", "flower", "tulip", "poppy", "grass", "fern",
               "azalea", "sapling", "water", "chain", "rail", "track", "candle", "pot", "bush",
               "leaves", "fence_gate", "ladder", "vine", "snow")


def sturdy(s: str | None) -> bool:
    if not s or kind(s):
        return False
    b = base(s)
    return not any(t in b for t in _NOT_STURDY)


def _joins(k: str, other: str | None) -> bool:
    ok = kind(other)
    if k == "pane":
        return ok in ("pane", "wall") or sturdy(other)
    if k == "fence":
        return ok == "fence" or sturdy(other)
    return ok in ("wall", "pane") or sturdy(other)          # wall


def connect(blocks: dict) -> int:
    """Spell out the connections of every bare pane / bars / fence / wall in `blocks`
    (in place).  Blocks that already carry a state are left alone.  -> number fixed."""
    n = 0
    for (x, y, z), s in list(blocks.items()):
        k = kind(s)
        if not k or has_state(s):
            continue
        conn = {d: _joins(k, blocks.get((x + dx, y, z + dz))) for d, (dx, dz) in DIRS.items()}
        if k == "wall":
            straight = (conn["N"] and conn["S"] and not conn["E"] and not conn["W"]) or \
                       (conn["E"] and conn["W"] and not conn["N"] and not conn["S"])
            up = (not straight) or ((x, y + 1, z) in blocks)
            v = {d: ("low" if c else "none") for d, c in conn.items()}
            blocks[(x, y, z)] = (f"{s}[east={v['E']},north={v['N']},south={v['S']},"
                                 f"up={'true' if up else 'false'},waterlogged=false,west={v['W']}]")
        else:
            v = {d: ("true" if c else "false") for d, c in conn.items()}
            blocks[(x, y, z)] = (f"{s}[east={v['E']},north={v['N']},south={v['S']},"
                                 f"waterlogged=false,west={v['W']}]")
        n += 1
    return n
