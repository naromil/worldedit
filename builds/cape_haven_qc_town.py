"""cape_haven_qc_town.py — Cape Haven built out in QC units, on the player's own marker plan.

The player had already laid the town out in the save (read-only here):

* two graded terraces, ground y62 (floor plane y63) and y70 (floor plane y71) — one storey
  apart, both `y % 8 == 7`, on the `x % 8 == 0`, `z % 8 == 0` lattice;
* QC road cells paved in slabs with `chiseled_stone_bricks` kerbs at local 1 and 7 — birch in
  the west, oak in the south, dark oak along the rail in the east — plus stair cells between
  the tiers and the stone-brick plaza;
* **building footprints drawn in `smooth_stone` on the floor plane**: a ring round each
  building, and a line on every plane where one unit is meant to be walled off from the next.

This script turns every footprint into a QC complex (`COMPLEXES`): one unit per marked cell,
a party wall wherever the player drew a divider, an open hall (framework pillar + inner-column
capitals at the crossing) wherever they did not.  Components, house style (`conventions.md`):

    framework  the 12 edges of every unit, the district's log, axis along the edge
    floor      7x7 at every storey plane, the district's planks
    wall       exterior faces on the boundary plane, 1 thick; glazing in the plane
    inner wall a party wall on the plane where the marker drew one (gate = 3x3 passage)
    inner col  plus-shaped capital/base round each open hall crossing
    light      amendments:wall_lantern at walk+6, centred on every walled face
    row        stone_brick_stairs (half=top) one out on every intermediate storey plane
    column     QCSimple's thick column: 2 out at every exposed vertical edge (bay joints too)
               plus the corner diagonal, in the district's column block
    coping     stone_brick_stairs in the wall plane on the top plane
    cornice    the row again, one out at the roof plane, continuous under the eave / parapet
    roof       hip over the top units (truncated under the rail deck), or a roof garden; the
               hip eave starts two out at Y+1 and rises one per row

The column and the cornice converge as on the White Palace's top: the 2-out layer and the
diagonal stop flush with the cornice, the 1-out layer rises one more, the wall-plane axis one
more again, in the district's crown block — under a hip the head is lifted two so the roof
meets its sides.  A column that ends under a storey instead steps its outer layer back with a
stair; every column starts on a plinth course (2 at street level, 1 on a roof).

The road gives way under the columns: where a column stands, the save's paving, kerb or
railing block is replaced, so a street narrows at each joint.  A column is left out wherever
it would hang over a drop, stand in water, a tree, a stair flight, a viaduct pier or another
complex.

Each complex is its own `.schem` (`cape_haven_qc_<name>`) whose box is *closed*: every cell of
the box the building does not own is copied verbatim from the save, so a **plain `//paste`**
clears grass and flowers out of the rooms and leaves roads, kerbs, terrain and rail piers as
they are.  The script refuses to copy any block that carries a block entity.

    python3 builds/cape_haven_qc_town.py                     # checks + all nine .schem
    CAPE_QC=harbour python3 check_build.py builds/cape_haven_qc_town.py --swap ...
    QC_RENDER=1 python3 builds/cape_haven_qc_town.py         # whole-town render twin -> vision/out/
"""
from __future__ import annotations

import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import schemgen                                  # noqa: E402
import verify                                    # noqa: E402
import worldscan                                 # noqa: E402

GAME = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
        "CABIN- Create Above & Beyond In Newer/minecraft")
REGION = GAME + "/saves/Above and Beyond/region"
SCAN = (608, 784, 4008, 4144, 48, 127)            # x0 x1 z0 z1 y0 y1, read once
RAIL_Y = 94                                       # the viaduct deck: nothing of ours touches it

N, E, S, W = "north", "east", "south", "west"
DIRS = {N: (0, -1), S: (0, 1), W: (-1, 0), E: (1, 0)}
OPP = {N: S, S: N, E: W, W: E}
CCW = {N: W, W: S, S: E, E: N}

# --- district palettes: the wood is the wood of the road the buildings stand on --------

#
# The thick column (QCSimple's, `conventions.md`) gets its own blocks per district — the pier
# must read as a pier against the wall it stands on:
#   column  the 2-out column at every exposed vertical edge
#   crown   the head it converges in above the cornice (palace: quartz_block on quartz_pillar)
#   base    the plinth course where a column starts (2 at street level, 1 on a roof/terrace)
#   cap     the stair the outer layer steps back with where a column ends under a storey
DISTRICTS = {
    # birch + stone bricks under deepslate: a dark column picks up the roof
    "west":    dict(wood="birch", wall0="minecraft:stone_bricks", wall1="minecraft:stone_bricks",
                    roof="deepslate_tile", roof_full="minecraft:deepslate_tiles",
                    column="minecraft:deepslate_bricks", crown="minecraft:polished_deepslate",
                    base="minecraft:cobbled_deepslate", cap="minecraft:deepslate_brick_stairs"),
    # stone bricks below, oak planks above: grey andesite stands out against both
    "central": dict(wood="oak", wall0="minecraft:stone_bricks", wall1="minecraft:oak_planks",
                    roof="dark_oak", roof_full="minecraft:dark_oak_planks",
                    column="minecraft:polished_andesite", crown="minecraft:chiseled_stone_bricks",
                    base="minecraft:mossy_stone_bricks", cap="minecraft:polished_andesite_stairs"),
    # smooth stone by the rail: black basalt, never mistaken for the viaduct's smooth piers
    "east":    dict(wood="dark_oak", wall0="minecraft:smooth_stone", wall1="minecraft:smooth_stone",
                    roof="stone_brick", roof_full="minecraft:stone_bricks",
                    column="minecraft:polished_basalt", crown="minecraft:polished_blackstone",
                    base="minecraft:blackstone", cap="minecraft:polished_blackstone_stairs"),
    # the quay: pale, sea-washed diorite with a calcite head and a weedy cobble foot
    "harbour": dict(wood="oak", wall0="minecraft:stone_bricks", wall1="minecraft:stone_bricks",
                    roof="dark_oak", roof_full="minecraft:dark_oak_planks",
                    column="minecraft:polished_diorite", crown="minecraft:calcite",
                    base="minecraft:mossy_cobblestone", cap="minecraft:polished_diorite_stairs"),
}
GLASS = "create:framed_glass"
COPING = "stone_brick"
ROW = "minecraft:stone_brick_stairs"              # the row / roof cornice, one out, half=top
CAPITAL = "minecraft:chiseled_stone_bricks"
FOUND = "minecraft:stone_bricks"
DECK = "minecraft:smooth_stone"
MOSS = "minecraft:moss_block"
AZALEA = "minecraft:flowering_azalea"


def log(wood, axis="y"):
    return f"minecraft:{wood}_log[axis={axis}]"


def stair(mat, facing, shape="straight", half="bottom"):
    return f"minecraft:{mat}_stairs[facing={facing},half={half},shape={shape},waterlogged=false]"


def slab(mat):
    return f"minecraft:{mat}_slab[type=bottom,waterlogged=false]"


def door(wood, facing, half):
    return f"minecraft:{wood}_door[facing={facing},half={half},hinge=left,open=false,powered=false]"


def lantern_wall(facing):
    """facing = away from the wall it hangs on (measured on Othplein, vision/verdict.py)."""
    return f"amendments:wall_lantern[attachment=wall,facing={facing}]"


LANTERN_HANG = "minecraft:lantern[hanging=true,waterlogged=false]"
LANTERN_POST = "minecraft:lantern[hanging=false,waterlogged=false]"


def axis_y(sid):
    b = sid.split("[")[0]
    return f"{sid}[axis=y]" if "[" not in sid and (b.endswith(("_log", "basalt", "_pillar"))) else sid


def stair_id(sid, facing, half="bottom", shape="straight"):
    return f"{sid}[facing={facing},half={half},shape={shape},waterlogged=false]"


def cornice(sid, out):
    """The row block one outside the plane on side `out`: upside-down, back to the wall."""
    return stair_id(sid, OPP[out], "top")


def cornice_corner(sid, sx, sz):
    """On the diagonal outside a convex corner (outward sides sx, sz): outer-corner stair."""
    fac = OPP[sx]
    return stair_id(sid, fac, "top", "outer_left" if OPP[sz] == CCW[fac] else "outer_right")


def cornice_inner(sid, s1, s2):
    """In a concave corner, outside both the s1 and the s2 face: inner-corner stair."""
    fac = OPP[s1]
    return stair_id(sid, fac, "top", "inner_left" if OPP[s2] == CCW[fac] else "inner_right")


def wall_post(conn):
    """stone_brick_wall with its connections spelled out (a paste does not update shapes)."""
    p = {d: ("low" if d in conn else "none") for d in (N, E, S, W)}
    up = "false" if (set(conn) in ({N, S}, {E, W})) else "true"
    return ("minecraft:stone_brick_wall[" + ",".join(f"{d}={p[d]}" for d in (E, N, S))
            + f",up={up},waterlogged=false,west={p[W]}]")


# --- the plan: one entry per marked footprint ------------------------------------------
#
# units: (cx, floor_y, cz) -> kind.  cx/cz are lattice origins (x%8 == z%8 == 0), floor_y the
# storey's floor plane.  A column of storeys is spelled out unit by unit.

def stack(cells, fy, storeys, kind):
    return {(cx, fy + 8 * i, cz): kind for (cx, cz) in cells for i in range(storeys)}


def rect(x0, z0, nx, nz):
    return [(x0 + 8 * i, z0 + 8 * k) for i in range(nx) for k in range(nz)]


COMPLEXES = {
    # Westgate — birch district, upper tier
    "westgate_house": dict(
        district="west", roof="hip", doors=(S, N, E, W),
        units=stack([(632, 4056)], 71, 2, "house")),
    "westgate_hall": dict(                     # the town hall: 3x3 hall + clock tower
        district="west", roof="hip", doors=(E, S, N, W),
        finial=LANTERN_POST,                   # the landmark: a lantern on every column head
        units={**stack(rect(648, 4056, 3, 3), 71, 2, "hall"),
               **stack([(656, 4064)], 87, 2, "tower")}),
    "westgate_terrace": dict(
        district="west", roof="hip", doors=(N, S, E, W),
        units=stack(rect(656, 4088, 3, 1), 71, 2, "house")),
    # the south side of the plaza — oak district
    "market_row": dict(
        district="central", roof="hip", doors=(N, S, E, W),
        units=stack(rect(696, 4072, 3, 1), 71, 2, "shop")),
    "south_inn": dict(
        district="central", roof="hip", doors=(N, E, S, W),
        units=stack([(704, 4088), (712, 4088), (712, 4096)], 71, 2, "house")),
    # the rail side — dark oak district; the y87 marker plane is its roof terrace
    "east_quarter": dict(
        district="east", roof="flat", doors=(W, N, S, E),
        units={**stack([(736, 4032)], 63, 3, "tower"),
               **stack(rect(736, 4040, 1, 4), 71, 2, "house"),
               **stack(rect(728, 4072, 2, 2), 71, 2, "hall")}),
    "east_store_north": dict(
        district="east", roof="hip", doors=(W, N, S, E),
        units=stack(rect(752, 4032, 2, 2), 63, 2, "warehouse")),
    "east_store_south": dict(
        district="east", roof="hip", doors=(W, N, S, E),
        units=stack(rect(752, 4056, 2, 2), 63, 2, "warehouse")),
    # the harbour block: quay hall on the lower tier, its roof the upper tier's terrace
    "harbour": dict(
        district="harbour", roof="hip", doors=(W, E, N, S),
        flat_regions={71},                          # the quay hall's roof is a terrace
        units={**stack(rect(720, 4120, 6, 1), 63, 1, "quay"),
               **stack([(728, 4112), (752, 4112)], 63, 1, "house"),
               **stack(rect(728, 4096, 2, 3), 71, 2, "hall"),
               **stack([(744, 4112), (752, 4112), (752, 4096), (760, 4096), (752, 4104)],
                       71, 2, "house")},
        extra_doors=[((728, 71, 4112), S), ((736, 71, 4112), S),
                     ((744, 71, 4112), S), ((752, 71, 4112), S)],
        # the stair flight down from the oak road lands through the hall's north plane
        openings=[((720, 63, 4120), N)],
        # the player drew this south line one block inside the plane, at z4119
        marker_shift={((736, 71, 4112), S): -1, ((744, 71, 4112), S): -1}),
}

# --- the world (read-only) ---------------------------------------------------------------

_WORLD = None


def world():
    global _WORLD
    if _WORLD is None:
        x0, x1, z0, z1, y0, y1 = SCAN
        _WORLD, _ = worldscan.read_box(REGION, x0, x1, z0, z1, y0, y1)
    return _WORLD


def bid(s):
    return None if s is None else s.split("[")[0].split(":")[-1]


PAVING = ("slab", "stone_bricks", "glowstone", "stairs")
PLANT = ("grass", "fern", "bush", "flower", "poppy", "dandelion", "tulip", "daisy", "orchid",
         "allium", "bluet", "cornflower", "lily", "reed", "flax", "mushroom", "sugar_cane",
         "sapling", "berry", "rose", "lilac", "peony", "sunflower", "azalea", "vine", "dead_bush")
NATURAL = {"stone", "granite", "diorite", "andesite", "deepslate", "tuff", "dirt", "grass_block",
           "coarse_dirt", "gravel", "sand", "sandstone", "clay", "limestone", "scoria", "ochrum",
           "calcite", "rooted_dirt", "mud", "moss_block", "podzol", "cobblestone"}
LIQUID = {"water", "kelp", "kelp_plant", "seagrass", "tall_seagrass", "bubble_column"}
# blocks whose state lives partly in a block entity: never copy them through a plain paste
BLOCK_ENTITY = ("chest", "barrel", "drawers", "ae2:", "bed", "sign", "banner", "furnace",
                "track", "portal", "spawner", "lectern", "hopper", "shulker", "jukebox",
                "beehive", "bee_nest", "campfire", "skull", "head", "megatorch", "station")


def is_plant(s):
    b = bid(s)
    return b is not None and b != "grass_block" and any(p in b for p in PLANT)


def is_natural(s):
    b = bid(s)
    return b is not None and (b in NATURAL or b.endswith("_ore") or "leaves" in b or "log" in b
                              or b in LIQUID or is_plant(s))


def pier_columns():
    """The rail viaduct's 3x3 smooth-stone piers: (x, z) columns solid from y73 to y92."""
    w = world()
    return {(x, z) for (x, y, z), s in w.items()
            if y == 80 and bid(s) == "smooth_stone"
            and all(bid(w.get((x, yy, z))) == "smooth_stone" for yy in range(73, 93))}


def road_cell(cx, cz, y):
    """A road/plaza cell at floor plane y (>= 20 of its 49 interior cells paved), or a stair
    cell climbing out of it (>= 6 stair blocks in the storey above the plane)."""
    w = world()
    n = steps = 0
    for x in range(cx + 1, cx + 8):
        for z in range(cz + 1, cz + 8):
            b = bid(w.get((x, y, z)))
            if b and any(p in b for p in PAVING):
                n += 1
            steps += sum(1 for yy in range(y + 1, y + 9)
                         if (bid(w.get((x, yy, z))) or "").endswith("_stairs"))
    return n >= 20 or steps >= 6


def marked(y, a, b):
    """Is the lattice edge a-b (exclusive of its end posts) drawn in smooth stone at y?"""
    w, piers = world(), pier_columns()
    (x0, z0), (x1, z1) = a, b
    pts = [(x, z) for x in range(min(x0, x1), max(x0, x1) + 1)
           for z in range(min(z0, z1), max(z0, z1) + 1)][1:-1]
    hit = sum(1 for (x, z) in pts if (x, z) in piers or bid(w.get((x, y, z))) == "smooth_stone")
    return hit >= 6


def edge_points(cx, cz, side):
    return {N: ((cx, cz), (cx + 8, cz)), S: ((cx, cz + 8), (cx + 8, cz + 8)),
            W: ((cx, cz), (cx, cz + 8)), E: ((cx + 8, cz), (cx + 8, cz + 8))}[side]


# --- the generator -------------------------------------------------------------------------

class Complex:
    def __init__(self, name):
        spec = COMPLEXES[name]
        self.name = name
        self.spec = spec
        self.units = dict(spec["units"])
        self.pal = DISTRICTS[spec["district"]]
        self.wood = self.pal["wood"]
        self.b = {}                 # design blocks, world coordinates
        self.owned = set()          # cells this complex decides (unset = air)
        self.notes = []
        self.piers = pier_columns()
        self.doors = []             # (unit, side, outside walk cell)
        self.soft = set()           # skin a thick column may stand in (row, cornice, eave, deck)
        self.replaced = set()       # save blocks (paving, kerb, marker) a column stands in
        self.pier = {}              # column block -> the design block it overwrote (None)
        self.thick = set()          # plan (x, z) of the thick columns
        self.crowned = set()        # (x, z, y1) of runs whose top became a crown
        self.lost_lights = 0
        cols = {(u[0] + x, u[2] + z) for u in self.units for x in range(9) for z in range(9)}
        self.foreign = {(c[0] + x, c[2] + z) for n, sp in COMPLEXES.items() if n != name
                        for c in sp["units"] for x in range(9) for z in range(9)} - cols
        self.build()

    # -- topology ---------------------------------------------------------------------------
    def nb(self, u, side):
        cx, fy, cz = u
        dx, dz = DIRS[side]
        v = (cx + 8 * dx, fy, cz + 8 * dz)
        return v if v in self.units else None

    def above(self, u):
        v = (u[0], u[1] + 8, u[2])
        return v if v in self.units else None

    def below(self, u):
        v = (u[0], u[1] - 8, u[2])
        return v if v in self.units else None

    def ground_fy(self, u):
        while self.below(u):
            u = self.below(u)
        return u[1]

    def party(self, u, side):
        """A shared side carries a wall when the marker plan drew one on that plane."""
        cx, _, cz = u
        a, b = edge_points(cx, cz, side)
        fy = self.ground_fy(u)
        # a stacked storey inherits the wall of the storey the marker was drawn under
        return marked(fy, a, b) or (fy != u[1] and marked(u[1], a, b))

    def groups(self):
        """Units joined by open sides (and gates) on one storey -> {unit: group id}."""
        gid, n = {}, 0
        for u in sorted(self.units):
            if u in gid:
                continue
            todo = [u]
            gid[u] = n
            while todo:
                q = todo.pop()
                for s in DIRS:
                    v = self.nb(q, s)
                    if v and v not in gid and (not self.party(q, s) or (q, s) in self.gates
                                               or (v, OPP[s]) in self.gates):
                        gid[v] = n
                        todo.append(v)
            n += 1
        return gid

    # -- writing ----------------------------------------------------------------------------
    def is_pier(self, p):
        return (p[0], p[2]) in self.piers and bid(world().get(p)) == "smooth_stone"

    def put(self, p, s):
        if self.is_pier(p):
            return                  # the viaduct's pier stands here; it is the corner post
        self.b[p] = s

    def L(self, u, x, y, z):
        return (u[0] + x, u[1] + y, u[2] + z)

    def face_cells(self, u, side, a, y):
        """local (along-face a, height y) on a side plane -> world cell."""
        cx, fy, cz = u
        if side == N:
            return (cx + a, fy + y, cz)
        if side == S:
            return (cx + a, fy + y, cz + 8)
        if side == W:
            return (cx, fy + y, cz + a)
        return (cx + 8, fy + y, cz + a)

    def outside(self, u, side, a, y, d=1):
        x, yy, z = self.face_cells(u, side, a, y)
        dx, dz = DIRS[side]
        return (x + dx * d, yy, z + dz * d)

    def inside(self, u, side, a, y, d=1):
        x, yy, z = self.face_cells(u, side, a, y)
        dx, dz = DIRS[side]
        return (x - dx * d, yy, z - dz * d)

    def blind(self, u, side):
        """An exterior face against earth: the band outside at walk level is mostly solid."""
        w = world()
        solid = sum(1 for a in range(1, 8) for y in (1, 2, 3)
                    if is_natural(w.get(self.outside(u, side, a, y)))
                    and not is_plant(w.get(self.outside(u, side, a, y)))
                    and bid(w.get(self.outside(u, side, a, y))) not in LIQUID)
        return solid >= 11

    # -- the build --------------------------------------------------------------------------
    def build(self):
        self.gates = set()
        self.flights = set()
        self.railing_gates = []
        self.plan_doors()
        for u in self.units:
            self.own_unit(u)
        for u in self.units:
            self.floors(u)
        for u in self.units:
            for s in DIRS:
                self.side(u, s)
        for u in self.units:
            self.framework(u)
        self.capitals()
        self.place_doors()
        self.place_openings()
        self.stairs()
        for u in self.units:
            self.lights(u)
        self.rows()
        self.roofs()
        self.thick_piers()
        self.crown()
        self.soften()
        self.foundation()
        for p in self.keep():
            self.b.pop(p, None)
            self.owned.discard(p)

    def own_unit(self, u):
        for x in range(9):
            for y in range(9):
                for z in range(9):
                    self.owned.add(self.L(u, x, y, z))

    def floors(self, u):
        top = self.above(u) is None
        for y in (0, 8):
            if y == 8 and top:
                mat = f"minecraft:{self.wood}_planks"
            else:
                mat = f"minecraft:{self.wood}_planks"
            for x in range(1, 8):
                for z in range(1, 8):
                    self.put(self.L(u, x, y, z), mat)

    def wall_mat(self, u):
        return self.pal["wall0"] if u[1] == self.ground_fy(u) else self.pal["wall1"]

    def side(self, u, s):
        v = self.nb(u, s)
        if v is not None:
            if not self.party(u, s):
                return              # open hall bay: the framework pillar is all there is
            if s in (N, W):
                return              # shared plane: drawn once, from the south/east unit
            gate = (u, s) in self.gates or (v, OPP[s]) in self.gates
            for a in range(1, 8):
                for y in range(1, 8):
                    if gate and 3 <= a <= 5 and y <= 3:
                        self.owned.add(self.face_cells(u, s, a, y))
                        self.b.pop(self.face_cells(u, s, a, y), None)
                        continue
                    self.put(self.face_cells(u, s, a, y), self.wall_mat(u))
            return
        # exterior face
        kind = self.units[u]
        wm = self.wall_mat(u)
        ground = u[1] == self.ground_fy(u)
        blind = self.blind(u, s)
        for a in range(1, 8):
            for y in range(1, 8):
                g = False
                if not blind:
                    if kind == "house" or kind == "tower":
                        g = 3 <= a <= 5 and 2 <= y <= 4
                    elif kind == "shop":
                        g = (1 <= a <= 7 and 1 <= y <= 4) if ground else (3 <= a <= 5 and 2 <= y <= 4)
                    elif kind == "hall":
                        g = (2 <= a <= 6 and 2 <= y <= 5) if ground else (1 <= a <= 7 and 1 <= y <= 6)
                    elif kind == "warehouse":
                        g = 2 <= a <= 6 and 5 <= y <= 6
                    elif kind == "quay":
                        g = 3 <= a <= 5 and 2 <= y <= 4
                p = self.face_cells(u, s, a, y)
                if kind == "quay" and s == S and 2 <= a <= 6 and y <= 4:
                    self.b.pop(p, None)          # the arcade onto the jetty
                    continue
                self.put(p, GLASS if g else wm)

    def framework(self, u):
        for x in (0, 8):
            for z in (0, 8):
                for y in range(9):
                    self.put(self.L(u, x, y, z), log(self.wood, "y"))
        for y in (0, 8):
            for a in range(1, 8):
                for z in (0, 8):
                    self.put(self.L(u, a, y, z), log(self.wood, "x"))
                for x in (0, 8):
                    self.put(self.L(u, x, y, a), log(self.wood, "z"))

    def capitals(self):
        """QC inner column: a plus round every crossing of four units sharing no wall."""
        for u in self.units:
            ne, se, sw = self.nb(u, E), None, self.nb(u, S)
            if ne and sw:
                se = self.nb(ne, S)
            if not (ne and sw and se):
                continue
            if self.party(u, E) or self.party(u, S) or self.party(ne, S) or self.party(sw, E):
                continue
            x, z = u[0] + 8, u[2] + 8
            for y in (1, 7):
                for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    self.put((x + dx, u[1] + y, z + dz), CAPITAL)

    # -- doors ------------------------------------------------------------------------------
    def plan_doors(self):
        order = self.spec["doors"]
        lowest = [u for u in self.units if self.below(u) is None]
        cands = collections.defaultdict(list)          # group -> [(unit, side)]
        self.gates = set()
        gid = self.groups()
        for u in lowest:
            for s in order:
                if self.nb(u, s) or (self.units[u] == "quay" and s == S):
                    continue                    # the quay hall's south side is its arcade
                cx, fy, cz = u
                dx, dz = DIRS[s]
                if road_cell(cx + 8 * dx, cz + 8 * dz, fy) and self.standable(u, s):
                    cands[gid[u]].append((u, s))
        for (u, s) in self.spec.get("extra_doors", []):
            self.doors.append((u, s))
        chosen = []
        for g in sorted(set(gid[u] for u in lowest)):
            c = cands.get(g, [])
            if not c:
                continue
            members = [u for u in lowest if gid[u] == g]
            for s in order:
                on = [u for (u, ss) in c if ss == s]
                if not on:
                    continue
                on.sort()
                chosen.append((on[len(on) // 2], s))
                if len(members) < 3 or len([d for d in chosen if gid[d[0]] == g]) >= 2:
                    break
        self.doors += chosen
        # a ground group with no door of its own gets a gate into a neighbour that has one
        for _ in range(8):
            gid = self.groups()
            served = {gid[u] for (u, s) in self.doors}
            grew = False
            for u in sorted(lowest):
                if gid[u] in served:
                    continue
                for s in (S, N, E, W):
                    v = self.nb(u, s)
                    if v and gid[v] in served and self.party(u, s):
                        self.gates.add((u, s) if s in (S, E) else (v, OPP[s]))
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                break

    def standable(self, u, s):
        """Floor under the walk cell outside the door, and feet + head free (a railing fence
        counts as free: it becomes a gate)."""
        w = world()
        out = self.outside(u, s, 4, 1)
        under = (out[0], out[1] - 1, out[2])
        us = w.get(under)
        if not us or is_plant(us) or bid(us) in LIQUID:
            return False
        for q in (out, (out[0], out[1] + 1, out[2])):
            qs = w.get(q)
            if qs and not is_plant(qs) and not (q == out and bid(qs).endswith("_fence")):
                return False
        return True

    def place_doors(self):
        w = world()
        for (u, s) in self.doors:
            if (u, s) in self.spec.get("openings", []):
                continue
            kind = self.units[u]
            fac = OPP[s]                                  # the way you face walking in
            p1, p2 = self.face_cells(u, s, 4, 1), self.face_cells(u, s, 4, 2)
            self.b[p1] = door(self.wood, fac, "lower")
            self.b[p2] = door(self.wood, fac, "upper")
            for a in (3, 5):                              # jambs read as an entrance
                for y in (1, 2, 3):
                    self.put(self.face_cells(u, s, a, y),
                             GLASS if kind in ("shop", "hall") else self.wall_mat(u))
            self.put(self.face_cells(u, s, 4, 3), GLASS)
            out = self.outside(u, s, 4, 1)
            if out not in self.b:
                ws = w.get(out)
                if ws and bid(ws).endswith("_fence"):
                    # the road is railed here: a gate in the railing, facing the way in
                    wood = bid(ws)[:-len("_fence")]
                    self.b[out] = (f"minecraft:{wood}_fence_gate[facing={fac},in_wall=false,"
                                   f"open=false,powered=false]")
                    self.railing_gates.append(out)
                elif ws and not is_plant(ws):
                    self.notes.append(f"door {u} {s}: outside cell {out} holds {ws}")
            self.door_cells = getattr(self, "door_cells", set()) | {p1, p2}

    def place_openings(self):
        for (u, s) in self.spec.get("openings", []):
            for a in (3, 4, 5):
                for y in (1, 2, 3):
                    p = self.face_cells(u, s, a, y)
                    self.b.pop(p, None)
            self.doors.append((u, s))

    def keep(self):
        """Man-made blocks already standing in our volume (the player's stair flights):
        never overwritten, never cleared."""
        w = world()
        return {p for p in self.owned | set(self.b)
                if w.get(p) and not is_natural(w[p]) and bid(w[p]) != "smooth_stone"
                and p not in self.railing_gates and p not in self.replaced}

    # -- circulation -----------------------------------------------------------------------
    def stairs(self):
        gid = self.groups()
        done = set()
        doorfaces = {(u, s) for (u, s) in self.doors}
        for u in sorted(self.units, key=lambda t: (t[1], t[0], t[2])):
            v = self.above(u)
            if not v or (gid[u], gid[v]) in done:
                continue
            # a walled face without a door, preferring an exterior one
            faces = [s for s in (W, E, N, S)
                     if (self.nb(u, s) is None or self.party(u, s)) and (u, s) not in doorfaces
                     and (self.nb(v, s) is None or self.party(v, s))]
            if not faces:                                # an open hall bay: free-standing
                faces = [s for s in (W, E, N, S) if (u, s) not in doorfaces]
            faces.sort(key=lambda s: self.nb(u, s) is not None)
            s = faces[0]
            done.add((gid[u], gid[v]))
            self.flight(u, s)
            self.flights.add((gid[u], gid[v]))

    def flight(self, u, s):
        """Seven steps up the inside of face s, then the floor plane is the eighth riser."""
        mat = COPING
        for i in range(1, 8):
            a = 8 - i                                    # along the face, rising toward a=1
            p = self.inside(u, s, a, i)
            # along-face direction of rise is toward a=1: N/S faces run along x, W/E along z
            facing = W if s in (N, S) else N
            self.put(p, stair(mat, facing))
            for h in (1, 2):                             # headroom over every step
                q = self.inside(u, s, a, i + h)
                if q[1] - u[1] < 8:
                    self.b.pop(q, None)
        for a in (1, 2, 3):                              # the well through the floor plane
            q = self.inside(u, s, a, 8)
            self.b.pop(q, None)
            self.stairwell = getattr(self, "stairwell", set()) | {q}

    def lights(self, u):
        walled = 0
        for s in DIRS:
            v = self.nb(u, s)
            if v is not None and not self.party(u, s):
                continue
            if v is None and self.units[u] == "quay" and s == S:
                continue
            walled += 1
            p = self.inside(u, s, 4, 7)
            if p in self.b:
                continue
            face = self.face_cells(u, s, 4, 7)
            if self.b.get(face, "").startswith(GLASS) or face not in self.b:
                continue
            self.b[p] = lantern_wall(OPP[s])
        if walled < 2:
            p = self.L(u, 4, 7, 4)
            if p not in self.b:
                self.b[p] = LANTERN_HANG

    # -- roofs -----------------------------------------------------------------------------
    def roofs(self):
        tops = [u for u in self.units if self.above(u) is None]
        by_y = collections.defaultdict(list)
        for u in tops:
            by_y[u[1] + 8].append(u)
        for Y, us in sorted(by_y.items()):
            # split into connected regions
            left = set(us)
            while left:
                seed = left.pop()
                reg, todo = {seed}, [seed]
                while todo:
                    q = todo.pop()
                    for s in DIRS:
                        v = self.nb(q, s)
                        if v in left:
                            left.discard(v)
                            reg.add(v)
                            todo.append(v)
                kind = self.spec["roof"]
                if Y in self.spec.get("flat_regions", ()):
                    kind = "flat"
                if any(self.units[r] == "tower" for r in reg) and kind == "flat":
                    kind = "flat"
                self.roof_region(sorted(reg), Y, kind)

    def footprint(self, units):
        return {(u[0] + x, u[2] + z) for u in units for x in range(9) for z in range(9)}

    def taller(self, Y):
        """Columns of units that rise through the plane Y (they block a lower roof)."""
        return self.footprint([u for u in self.units if u[1] <= Y < u[1] + 8 or u[1] >= Y])

    def ring(self, F):
        return {(x, z) for (x, z) in F
                if any((x + dx, z + dz) not in F for dx, dz in DIRS.values())}

    def roof_region(self, reg, Y, kind):
        F = self.footprint(reg)
        T = self.taller(Y) - F
        edge = self.ring(F) - T
        ceiling = self.cap(F, Y)
        if kind == "flat":
            self.flat_roof(reg, F, T, edge, Y)
            return
        # coping in the wall plane on the top plane
        for (x, z) in edge:
            lower = [s for s, (dx, dz) in DIRS.items() if (x + dx, z + dz) not in F]
            if not lower or any((x + DIRS[s][0], z + DIRS[s][1]) in T for s in lower):
                continue
            self.put((x, Y, z), stair(COPING, lower[0]))
        T = T | self.foreign | self.piers
        self.roof_cornice(F, self.skirt(F, T) - F, Y)
        # the eave starts two out at Y+1 and every row rises one: one continuous slope
        step = 2 if kind == "hip2" else 1
        Ecol = self.skirt(F, T, 2)
        # Chebyshev distance to the nearest column outside the eave (or under a taller unit)
        d = {}
        frontier = [c for c in Ecol
                    if any((c[0] + dx, c[1] + dz) not in Ecol
                           for dx in (-1, 0, 1) for dz in (-1, 0, 1))]
        for c in frontier:
            d[c] = 1
        k = 1
        while frontier:
            nxt = []
            for (x, z) in frontier:
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        c = (x + dx, z + dz)
                        if c in Ecol and c not in d:
                            d[c] = k + 1
                            nxt.append(c)
            frontier = nxt
            k += 1
        h = {c: min(Y + 1 + (d[c] - 1) // step, ceiling) for c in Ecol}
        mat, full = self.pal["roof"], self.pal["roof_full"]
        w = world()
        for c, y in h.items():
            x, z = c
            p = (x, y, z)
            if c not in F:                       # the eave over the street: only into air
                ws = w.get(p)
                if (x, z) in self.piers or (ws and not is_plant(ws)):
                    continue
            low = [s for s, (dx, dz) in DIRS.items()
                   if h.get((x + dx, z + dz), Y) < y]
            if len(low) == 1:
                s = stair(mat, OPP[low[0]])
            elif len(low) == 2 and DIRS[low[0]][0] != DIRS[low[1]][0] and \
                    DIRS[low[0]][1] != DIRS[low[1]][1] and \
                    h.get((x - DIRS[low[0]][0] - DIRS[low[1]][0],
                           z - DIRS[low[0]][1] - DIRS[low[1]][1]), Y) > y:
                # an outer corner has the roof rising behind it on the inner diagonal; two
                # ridges meeting at the top (an L) do not: that cell is the ridge, a slab
                a, b = low
                fac = OPP[a]
                shape = "outer_left" if OPP[b] == CCW[fac] else "outer_right"
                s = stair(mat, fac, shape)
            elif not low and any(h.get((x + dx, z + dz), Y) < y
                                 for dx in (-1, 1) for dz in (-1, 1)):
                s = full                         # a valley at an inside corner
            else:
                s = slab(mat)
            self.put(p, s)
            self.owned.add(p)
            self.soft.add(p)
            for yy in range(Y + 1, y):           # the attic under the roof is the building's
                if c in F:
                    self.owned.add((x, yy, z))

    def cap(self, F, Y):
        """Highest roof level that keeps one block of air under anything already built above."""
        w = world()
        lim = SCAN[5] - 2
        for (x, z) in {(x + dx, z + dz) for (x, z) in F for dx in (-1, 0, 1) for dz in (-1, 0, 1)}:
            if (x, z) in self.piers:
                continue
            for y in range(Y + 1, SCAN[5] + 1):
                s = w.get((x, y, z))
                if s and not is_natural(s):
                    lim = min(lim, y - 2)
                    break
        return lim

    def flat_roof(self, reg, F, T, edge, Y):
        """Roof garden: smooth-stone deck, moss bed + flowering azalea per unit, wall parapet,
        and the roof cornice one out under the parapet line."""
        self.roof_cornice(F, self.skirt(F, T | self.foreign | self.piers) - F, Y)
        for u in reg:
            for x in range(1, 8):
                for z in range(1, 8):
                    self.put(self.L(u, x, 8, z), DECK)
                    self.soft.add(self.L(u, x, 8, z))
            if self.units[u] != "quay":
                for x in range(3, 6):
                    for z in range(3, 6):
                        self.put(self.L(u, x, 8, z), MOSS)
                self.put(self.L(u, 4, 9, 4), AZALEA)
                self.owned.add(self.L(u, 4, 9, 4))
        par = {c for c in edge}
        for (x, z) in par:
            conn = [s for s, (dx, dz) in DIRS.items() if (x + dx, z + dz) in par]
            corner = len(conn) == 2 and set(conn) not in ({N, S}, {E, W})
            self.put((x, Y + 1, z), wall_post(conn))
            self.owned.add((x, Y + 1, z))
            self.soft.add((x, Y + 1, z))
            if corner:
                self.put((x, Y + 2, z), LANTERN_POST)
                self.owned.add((x, Y + 2, z))
                self.soft.add((x, Y + 2, z))
        # the terrace is walked on where an upper unit opens a door onto it
        for (u, s) in self.doors:
            if u[1] == Y:
                for a in (3, 4, 5):
                    p = self.outside(u, s, a, 0)
                    if (p[0], p[2]) in par:
                        q = (p[0], Y + 1, p[2])
                        self.b.pop(q, None)
                        self.b.pop((p[0], Y + 2, p[2]), None)

    # -- the row, the cornice and the thick column (QCSimple's; `conventions.md`) -------------
    def free_outside(self, p):
        """May the skin (row, cornice, eave) take this cell outside the plane?  Only air or
        a plant in the save, never a viaduct pier or another complex's cells."""
        if (p[0], p[2]) in self.piers or (p[0], p[2]) in self.foreign:
            return False
        ws = world().get(p)
        return ws is None or is_plant(ws)

    def rows(self):
        """The row one block out on every intermediate storey plane of an exposed face."""
        for u in self.units:
            up = self.above(u)
            if not up:
                continue
            for s in DIRS:
                if self.nb(u, s) or self.nb(up, s) or self.blind(u, s):
                    continue
                for a in range(9):
                    p = self.outside(u, s, a, 8)
                    if self.free_outside(p):
                        self.put(p, cornice(ROW, s))
                        self.owned.add(p)
                        self.soft.add(p)
            for sx in (W, E):                    # a convex corner turns the row on the diagonal
                for sz in (N, S):
                    if self.nb(u, sx) or self.nb(u, sz) or self.nb(up, sx) or self.nb(up, sz):
                        continue
                    x = u[0] + (0 if sx == W else 8) + DIRS[sx][0]
                    z = u[2] + (0 if sz == N else 8) + DIRS[sz][1]
                    p = (x, u[1] + 8, z)
                    if self.b.get((x, p[1], z - DIRS[sz][1])) == cornice(ROW, sx) and \
                            self.b.get((x - DIRS[sx][0], p[1], z)) == cornice(ROW, sz) and \
                            self.free_outside(p):
                        self.put(p, cornice_corner(ROW, sx, sz))
                        self.owned.add(p)
                        self.soft.add(p)

    def skirt(self, F, T, n=1):
        """F plus the n rings outside it, minus blocked columns, and no ring block against a
        taller unit's wall (it would stand there as a lone stub)."""
        E = set(F)
        for _ in range(n):
            E = {(x + dx, z + dz) for (x, z) in E for dx in (-1, 0, 1) for dz in (-1, 0, 1)} - T
            E = {(x, z) for (x, z) in E
                 if (x, z) in F or not any((x + dx, z + dz) in T for dx, dz in DIRS.values())}
        return E

    def roof_cornice(self, F, ring, Y):
        """The compulsory roof-level cornice, one out at the roof plane Y: every lowest eave
        block (Y+1) stands on it.  Turns convex corners on the diagonal, closes concave ones."""
        for (x, z) in sorted(ring):
            p = (x, Y, z)
            if not self.free_outside(p):
                continue
            out = [s for s, (dx, dz) in DIRS.items() if (x - dx, z - dz) in F]
            if len(out) == 1:
                blk = cornice(ROW, out[0])
            elif len(out) == 2 and DIRS[out[0]][0] != DIRS[out[1]][0]:
                blk = cornice_inner(ROW, *out)
            elif not out:
                d = [(dx, dz) for dx in (-1, 1) for dz in (-1, 1) if (x - dx, z - dz) in F]
                if len(d) != 1:
                    continue
                (dx, dz), = d
                blk = cornice_corner(ROW, E if dx > 0 else W, S if dz > 0 else N)
            else:
                continue
            self.put(p, blk)
            self.owned.add(p)
            self.soft.add(p)

    def column_ok(self, p):
        """May a thick column block stand here?  Air, a plant, plain ground, or the road's
        own paving / kerb / railing / marker (the road gives way under the column); our own
        skin (row, cornice, eave, roof deck).  Never water, a tree, a stair flight, a viaduct
        pier, another complex, or anything else the player built."""
        x, y, z = p
        if (x, z) in self.piers or (x, z) in self.foreign or p in self.railing_gates:
            return False
        if p in self.b:
            return p in self.soft
        ws = world().get(p)
        if ws is None or is_plant(ws):
            return True
        b = bid(ws)
        if b in LIQUID or "log" in b or "leaves" in b:
            return False
        if is_natural(ws):
            return True
        return (b.endswith(("_slab", "stone_bricks", "glowstone", "_fence"))
                or b == "smooth_stone")

    def solid(self, p):
        if p in self.b:
            return not self.b[p].startswith(("minecraft:air", "minecraft:lantern"))
        ws = world().get(p)
        return ws is not None and not is_plant(ws) and bid(ws) not in LIQUID

    def thick_arms(self, fy):
        """Plan (x, z) -> (kind, (ox, oz), depth) of QCSimple's column on storey fy: at every
        vertical edge, 2 out along each axis whose two cells beyond are not ours ("arm"), and
        the diagonal where the edge is a convex corner ("diag")."""
        foot = {(cx, cz) for (cx, f, cz) in self.units if f == fy}
        pts = {(cx + i, cz + k) for (cx, cz) in foot for i in (0, 8) for k in (0, 8)}
        out = {}
        for (X, Z) in pts:
            q = {(dx, dz): (X + 8 * ((dx - 1) // 2), Z + 8 * ((dz - 1) // 2)) in foot
                 for dx in (-1, 1) for dz in (-1, 1)}
            for d in (-1, 1):
                if not q[(d, -1)] and not q[(d, 1)]:
                    out[(X + d, Z)] = ("arm", (d, 0), 1)
                    out[(X + 2 * d, Z)] = ("arm", (d, 0), 2)
                if not q[(-1, d)] and not q[(1, d)]:
                    out[(X, Z + d)] = ("arm", (0, d), 1)
                    out[(X, Z + 2 * d)] = ("arm", (0, d), 2)
            mine = [k for k, v in q.items() if v]
            if len(mine) == 1:
                (dx, dz), = mine
                out[(X - dx, Z - dz)] = ("diag", (-dx, -dz), 1)
        return out

    def thick_piers(self):
        """The thick column, storey by storey bottom-up.  A column starts on solid ground (or
        on the column one storey down, or on our own lower roof) and every block of its run
        must be free for it (`column_ok`), else that column is left out for that storey —
        never a column hanging over the street.  Runs are kept in `thick_runs`."""
        levels = sorted({u[1] for u in self.units})
        arms = {}
        for fy in levels:
            arms[fy] = {}
            # our own lower storey's top plane: a column stands on it (and replaces the
            # ceiling block there — the tower on the hall roof, the houses on the quay terrace)
            lower = {(u[0] + x, u[2] + z) for u in self.units if u[1] == fy - 8
                     for x in range(9) for z in range(9)}
            for c, k in sorted(self.thick_arms(fy).items()):
                cont = c in arms.get(fy - 8, {})
                y0 = fy + 1 if cont else fy
                on_roof = c in lower and (c[0], fy, c[1]) in self.b
                # on the road block (paving / kerb) or on the ground under it
                if not cont and not (on_roof or self.solid((c[0], fy, c[1]))
                                     or self.solid((c[0], fy - 1, c[1]))):
                    continue
                if all(self.column_ok((c[0], y, c[1])) or (on_roof and y == fy)
                       for y in range(y0, fy + 8)):
                    arms[fy][c] = k
        self.thick_tops, self.thick_runs = [], []
        spans = collections.defaultdict(list)       # (x, z) -> [[y0, y1, ground]]
        w = world()
        for fy in levels:
            for (px, pz), k in arms[fy].items():
                cont = (px, pz) in arms.get(fy - 8, {})
                up = (px, pz) in arms.get(fy + 8, {}) and self.column_ok((px, fy + 8, pz))
                y0 = fy + 1 if cont else fy
                y1 = fy + 8 if up else fy + 7
                if not up:
                    self.thick_tops.append((px, pz, fy) + k)
                for y in range(y0, y1 + 1):
                    p = (px, y, pz)
                    if p not in self.b and w.get(p) and not is_plant(w[p]):
                        self.replaced.add(p)
                        if bid(w[p]) == "glowstone":
                            self.lost_lights += 1
                    self.pier.setdefault(p, self.b.get(p))
                    self.put(p, axis_y(self.pal["column"]))
                    self.owned.add(p)
                self.thick.add((px, pz))
                if cont and spans[(px, pz)] and spans[(px, pz)][-1][1] == y0 - 1:
                    spans[(px, pz)][-1][1] = y1
                else:
                    street = (px, y0, pz) not in self.pier or self.pier[(px, y0, pz)] is None
                    spans[(px, pz)].append([y0, y1, street, k])
        for (px, pz), runs in sorted(spans.items()):
            for (y0, y1, street, k) in runs:
                self.thick_runs.append((px, pz, y0, y1, street) + k)

    def roof_kind(self, Y):
        if Y in self.spec.get("flat_regions", ()) or self.spec["roof"] == "flat":
            return "flat"
        return "hip"

    def crown_ok(self, p):
        if (p[0], p[2]) in self.piers or (p[0], p[2]) in self.foreign:
            return False
        if p in self.b:
            return True
        ws = world().get(p)
        return ws is None or is_plant(ws)

    def crown(self):
        """Every thick column ends as on the White Palace's top, under any roof: the outer
        layer (2 out, the corner diagonal) stops flush with the roof cornice, the 1-out layer
        rises one more, the axis on the wall plane one more again — a stepped head in the
        district's `crown` block.  Under a hip the whole head is lifted two, one above the
        slope at every layer, so the roof meets its sides; nothing of the eave wraps round
        the front of a corner, and the notch over the corner head is never roof."""
        fin = self.spec.get("finial")
        head = axis_y(self.pal["crown"])
        axes = set()
        for (px, pz, fy, kind, (ox, oz), depth) in self.thick_tops:
            ax, az = px - ox * depth, pz - oz * depth
            if any(f == fy + 8 and cx <= ax <= cx + 8 and cz <= az <= cz + 8
                   for (cx, f, cz) in self.units):
                continue                       # a storey stands on this axis: no top here
            Y = fy + 8
            lift = 2 if self.roof_kind(Y) == "hip" else 0
            top = (Y if (kind == "diag" or depth == 2) else Y + 1) + lift
            for y in range(Y, top + 1):
                if not self.crown_ok((px, y, pz)):
                    break
                self.put((px, y, pz), head)
                self.owned.add((px, y, pz))
            self.crowned.add((px, pz, Y - 1))
            if kind == "diag":
                n = (px, top + 1, pz)
                if n in self.b and n in self.soft:
                    del self.b[n]
                if lift:
                    for q in ((px + ox, Y + 1, pz), (px, Y + 1, pz + oz),
                              (px + ox, Y + 1, pz + oz)):
                        if q in self.b and q in self.soft and (q[0], q[2]) not in self.thick:
                            del self.b[q]
            if kind == "arm" and depth == 1:
                axes.add((px - ox, Y, pz - oz, lift))
                if fin and self.crown_ok((px, top + 1, pz)):
                    self.put((px, top + 1, pz), fin)
                    self.owned.add((px, top + 1, pz))
        for (x, Y, z, lift) in axes:
            if (x, Y, z) not in self.b:
                continue
            for y in range(Y, Y + 3 + lift):      # solid through the coping line
                if not self.crown_ok((x, y, z)):
                    break
                self.put((x, y, z), head)
                self.owned.add((x, y, z))

    def soften(self):
        """Where each column starts, a plinth course (2 at street level, 1 on a roof or a
        terrace); where it ends under a storey without a crown, the outer layer steps back:
        its top block goes and the one under becomes a stair sloping outward."""
        base, cap = self.pal["base"], self.pal["cap"]
        for (x, z, y0, y1, street, kind, out, depth) in self.thick_runs:
            for y in range(y0, y0 + (2 if street else 1)):
                self.put((x, y, z), axis_y(base))
            if (kind == "diag" or depth == 2) and y1 - y0 >= 4 and (x, z, y1) not in self.crowned:
                top = (x, y1, z)
                if self.pier.get(top) is None:
                    self.b.pop(top, None)
                else:
                    self.b[top] = self.pier[top]
                ox, oz = out
                if kind == "arm":
                    side = {(-1, 0): W, (1, 0): E, (0, -1): N, (0, 1): S}[out]
                    blk = stair_id(cap, OPP[side])
                else:
                    sx, sz = (E if ox > 0 else W), (S if oz > 0 else N)
                    fac = OPP[sx]
                    blk = stair_id(cap, fac, "bottom",
                                   "outer_left" if OPP[sz] == CCW[fac] else "outer_right")
                self.put((x, y1 - 1, z), blk)

    # -- the ground -------------------------------------------------------------------------
    def foundation(self):
        """Under the lowest floor plane: stone bricks down to the natural ground."""
        w = world()
        for u in self.units:
            if self.below(u):
                continue
            for x in range(9):
                for z in range(9):
                    p = (u[0] + x, u[1] - 1, u[2] + z)
                    depth = 0
                    while depth < 14:
                        s = w.get(p)
                        if s and not is_plant(s) and bid(s) not in LIQUID:
                            break
                        self.put(p, FOUND)
                        self.owned.add(p)
                        p = (p[0], p[1] - 1, p[2])
                        depth += 1

    # -- the file ---------------------------------------------------------------------------
    def box(self):
        cells = set(self.b) | self.owned
        xs, ys, zs = zip(*cells)
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def closed(self):
        """Design + every non-owned cell of the box copied verbatim from the save."""
        (x0, y0, z0), (x1, y1, z1) = self.box()
        w = town()                  # the save with every *other* complex already in it
        out, copied = dict(self.b), {}
        for (x, y, z), s in w.items():
            if x0 <= x <= x1 and y0 <= y <= y1 and z0 <= z <= z1:
                p = (x, y, z)
                if p in self.b:
                    continue
                if p in self.owned and not self.is_pier(p):
                    continue
                copied[p] = s
        bad = [(p, s) for p, s in copied.items() if any(t in s for t in BLOCK_ENTITY)
               and world().get(p) == s]
        if bad:
            raise SystemExit(f"{self.name}: box would copy block-entity blocks {bad[:4]}")
        out.update(copied)
        return out, copied

    def anchor(self):
        """The walk cell outside the first door — standable in the world as it is."""
        w = world()
        for (u, s, d) in [(u, s, d) for d in (1, 2, 3) for (u, s) in self.doors]:
            p = self.outside(u, s, 4, 1, d)
            under = (p[0], p[1] - 1, p[2])
            if (w.get(under) or self.b.get(under)) and p not in self.b \
                    and (p[0], p[1] + 1, p[2]) not in self.b:
                fs, hs = w.get(p), w.get((p[0], p[1] + 1, p[2]))
                if (fs is None or is_plant(fs)) and (hs is None or is_plant(hs)):
                    return p
        raise SystemExit(f"{self.name}: no standable door cell for the anchor")


# --- checks -------------------------------------------------------------------------------

_TOWN = None


def town():
    """The finished town: the save, every complex's owned cells cleared and design laid in.
    A box copies its margin from here, so the nine pastes can go in any order."""
    global _TOWN
    if _TOWN is None:
        t = dict(world())
        for name in COMPLEXES:
            c = complex_(name)
            for p in c.owned:
                if not c.is_pier(p):
                    t.pop(p, None)
        for name in COMPLEXES:
            t.update(complex_(name).b)
        _TOWN = t
    return _TOWN


def cross_check():
    """No two complexes may claim one cell differently (design vs design, design vs air)."""
    bad = []
    names = list(COMPLEXES)
    for i, a in enumerate(names):
        ca = complex_(a)
        for bname in names[i + 1:]:
            cb = complex_(bname)
            for p in (set(ca.b) | ca.owned) & (set(cb.b) | cb.owned):
                if ca.b.get(p) != cb.b.get(p):
                    bad.append(f"{a} and {bname} disagree at {p}: {ca.b.get(p)} / {cb.b.get(p)}")
    return bad


def self_check(c: Complex):
    bad = list(c.notes)
    w = world()
    # every unit on the lattice and on the y%8 == 7 storey grid
    for (cx, fy, cz) in c.units:
        if cx % 8 or cz % 8 or fy % 8 != 7:
            bad.append(f"unit off the lattice: {(cx, fy, cz)}")
    # the marker plan: every footprint ring edge is drawn (or is a road-facing plane)
    lowest = [u for u in c.units if c.below(u) is None]
    for u in lowest:
        for s in DIRS:
            if c.nb(u, s):
                continue
            a, b = edge_points(u[0], u[2], s)
            dx, dz = DIRS[s]
            sh = c.spec.get("marker_shift", {}).get((u, s), 0)
            if sh:
                a = (a[0] + sh * dx * -1 if dx else a[0], a[1] + sh * -dz if False else a[1])
                a, b = ((a[0], edge_points(u[0], u[2], s)[0][1] + sh * dz),
                        (b[0], b[1] + sh * dz)) if dz else ((a[0] + sh * dx, a[1]), (b[0] + sh * dx, b[1]))
            if not marked(u[1], a, b) and not road_cell(u[0] + 8 * dx, u[2] + 8 * dz, u[1]):
                bad.append(f"{u} {s}: footprint edge neither marked nor on a road")
    # no existing man-made block inside the owned volume, except markers and piers
    keep = c.keep()
    for p in keep:
        if not bid(w[p]).endswith("_stairs"):
            bad.append(f"owned cell {p} holds {w[p]} in the world")
    # nothing of ours lands on (or right under) something already built: rail, piers, AE2
    for p, s in c.b.items():
        for q in (p, (p[0], p[1] + 1, p[2])):
            ws = w.get(q)
            if q[1] > p[1] and q in c.b:
                continue
            if ws and not is_natural(ws) and bid(ws) != "smooth_stone" and q[1] >= 73 \
                    and q not in c.railing_gates:
                bad.append(f"{s.split('[')[0]} at {p} touches existing {ws} at {q}")
                break
    # every group reachable from a door: flood through open sides and gates
    gid = c.groups()
    lit = {gid[u] for (u, s) in c.doors}
    for _ in range(8):
        lit |= {hi for (lo, hi) in c.flights if lo in lit}
    unreached = sorted({gid[u] for u in c.units} - lit)
    if unreached:
        cells = [u for u in c.units if gid[u] in unreached]
        bad.append(f"units with no door, gate or stair from a door: {cells[:6]}")
    # doors: open walk cell outside, walkable floor under it
    for (u, s) in c.doors:
        if (u, s) in c.spec.get("openings", []):
            continue
        p = c.outside(u, s, 4, 1)
        under = (p[0], p[1] - 1, p[2])
        if not (w.get(under) or c.b.get(under)):
            bad.append(f"door {u} {s}: nothing to stand on at {under}")
    # no bare ids
    bad += [f"bare id {s}" for s in {s for s in c.b.values() if ":" not in s.split("[")[0]}]
    return bad


# --- module interface for check_build.py (one complex at a time, CAPE_QC=<name>) ---------

def _selected():
    return os.environ.get("CAPE_QC", "harbour")


NAME = "cape_haven_qc_" + _selected()
_CACHE = {}


def complex_(name):
    if name not in _CACHE:
        _CACHE[name] = Complex(name)
    return _CACHE[name]


def _anchor(name):
    return complex_(name).anchor()


ORIGIN = None


def build(name=None) -> schemgen.Build:
    global ORIGIN
    name = name or _selected()
    c = complex_(name)
    blocks, _ = c.closed()
    b = schemgen.Build()
    for (x, y, z), s in blocks.items():
        b.set(x, y, z, s)
    ORIGIN = c.anchor()
    return b


def save_schematic(b: schemgen.Build | None = None,
                   directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str | None = None, mc_version: str = "1.20.1") -> str:
    cname = _selected()
    b = b or build(cname)
    c = complex_(cname)
    return schemgen.save(b, name or ("cape_haven_qc_" + cname), directory=directory,
                         origin_at=c.anchor(), mc_version=mc_version, volume=c.box())


# --- main -----------------------------------------------------------------------------------

def render_twin():
    """The whole town in one file for the offline renderer: world box + every complex."""
    w = world()
    x0, x1, z0, z1 = 616, 784, 4016, 4136
    designed = set()
    for name in COMPLEXES:
        designed |= set(complex_(name).b)
    # the save below the rail deck (the deck would hide the town), our blocks at any height
    blocks = {p: s for p, s in town().items()
              if x0 <= p[0] <= x1 and z0 <= p[2] <= z1 and 55 <= p[1]
              and (p[1] < RAIL_Y or p in designed)}
    b = schemgen.Build()
    for (x, y, z), s in blocks.items():
        b.set(x, y, z, s)
    out = os.path.join(os.path.dirname(HERE), "vision", "out")
    os.makedirs(out, exist_ok=True)
    return schemgen.save(b, "cape_haven_qc_town_render", directory=out,
                         origin_at=(x0, 55, z0))


def main():
    names = [os.environ["CAPE_QC"]] if os.environ.get("CAPE_QC") else list(COMPLEXES)
    failed = False
    rows = []
    for name in names:
        c = complex_(name)
        bad = self_check(c)
        mn, mx = c.box()
        top = max(p[1] for p in c.b)
        print(f"{name:<18} units {len(c.units):>2}  doors {len(c.doors)}  gates {len(c.gates)}  "
              f"design {len(c.b):>5}  box {mn}..{mx}  top y{top}  "
              f"{'OK' if not bad else 'FAIL'}")
        if os.environ.get("CAPE_QC_DOORS"):
            print("     doors", [(u, s) for (u, s) in c.doors], "gates", sorted(c.gates),
                  "railing gates", c.railing_gates)
        for v in bad[:12]:
            print("   !", v)
        failed |= bool(bad)
        rows.append((name, c))
    xb = cross_check()
    for v in xb[:10]:
        print("   ! cross:", v)
    if failed or xb:
        print("self-check FAIL")
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", render_twin())
        return 0
    if os.environ.get("CAPE_QC_DRY") == "1":
        return 0
    allok = True
    for name, c in rows:
        os.environ["CAPE_QC"] = name
        b = build(name)
        path = schemgen.save(b, "cape_haven_qc_" + name, origin_at=c.anchor(), volume=c.box())
        dec = verify.decode(path)
        mn = c.box()[0]
        got = {p: s for p, s in dec["blocks"].items() if s != "minecraft:air"}
        want = {(x - mn[0], y - mn[1], z - mn[2]): s for (x, y, z), s in b.blocks.items()}
        ok = got == want
        allok &= ok
        print(f"  decode {name:<18} {'OK' if ok else 'MISMATCH'} {len(got)}/{len(want)}   "
              f"/tp @s {c.anchor()[0]} {c.anchor()[1]} {c.anchor()[2]}")
    return 0 if allok else 1


if __name__ == "__main__":
    raise SystemExit(main())
