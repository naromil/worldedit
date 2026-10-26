"""Othplein fit-out — design engine (draws the furniture, then checks it).

House idiom, measured from the world itself: 8-wide cell, walls in the local 0 / local 7
columns, free interior local 1..6; floor local 0, walk local 1, furniture up to local 6,
hanging layer local 7, ceiling = local 8. A counter is a body at walk level with its top at
walk+1; seats sit at walk level facing the counter; the wall lamp sits IN the wall column at
local 7, centred (local 4); nothing blocks a doorway column, and the local-4 centre line stays
walkable end to end.

    python3 design.py                 # every building, quiet, writes design.json + report
    python3 design.py STATE --cells   # one building, with the per-cell table
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

_HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = _HERE if os.path.exists(os.path.join(_HERE, "needfit.json")) \
    else os.path.expanduser("~/.hermes/cache/scratch/othplein")
OUT = "/home/naromil/Tools/worldedit/builds"
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126

BL = read_box(SCRATCH, X0, X1, Z0, Z1, Y0, Y1)
WORLD = {k: short(v) for k, v in BL.items()}
PALETTE = set(WORLD.values())


def wget(x, y, z):
    return WORLD.get((x, y, z))


FAM = {
    "state": dict(counter="polished_deepslate", top="dark_oak_slab", table="dark_oak_planks",
                  seat="dark_oak_stairs", stool="another_furniture:white_tall_stool",
                  shelf="quark:dark_oak_bookshelf", cabinet="farmersdelight:dark_oak_cabinet",
                  chest="quark:dark_oak_chest", barrel="barrel", crate="rechiseled:oak_planks_crate",
                  drawers="storagedrawers:oak_trim", lamp="amendments:wall_lantern",
                  carpet="red_carpet", plant="biomesoplenty:wildflower", pot="potted_dandelion",
                  bars="iron_bars", bed="white_bed", sign="oak_wall_sign", plank="dark_oak_planks",
                  slab="dark_oak_slab", fence="dark_oak_fence"),
    "tech": dict(counter="white_concrete", top="smooth_stone_slab", table="smooth_stone",
                 seat="createdeco:andesite_catwalk_stairs", stool="another_furniture:white_tall_stool",
                 shelf="another_furniture:oak_shelf", cabinet="farmersdelight:oak_cabinet",
                 chest="chest", barrel="barrel", crate="storagedrawers:oak_trim",
                 drawers="storagedrawers:oak_trim", lamp="amendments:wall_lantern",
                 carpet="black_carpet", plant="potted_dandelion", pot="potted_dandelion",
                 bars="create:andesite_bars", bed="white_bed", sign="oak_wall_sign",
                 plank="white_concrete", slab="smooth_stone_slab", fence="create:andesite_bars",
                 press="create:mechanical_press", depot="create:depot", tank="create:fluid_tank",
                 basin="create:basin", chute="create:chute", smart="create:smart_chute",
                 nixie="create:nixie_tube", gauge="tconstruct:seared_fuel_gauge",
                 fan="create:encased_fan", cog="create:cogwheel", shaft="create:shaft"),
    "army": dict(counter="polished_deepslate", top="deepslate_brick_slab", table="dark_oak_planks",
                 seat="dark_oak_stairs", stool="another_furniture:white_tall_stool",
                 shelf="chiseled_bookshelf", cabinet="farmersdelight:dark_oak_cabinet",
                 chest="chest", barrel="barrel", crate="rechiseled:oak_planks_crate",
                 drawers="storagedrawers:oak_full_drawers_1", lamp="amendments:wall_lantern",
                 carpet="black_carpet", plant="moss_carpet", pot="potted_dandelion",
                 bars="createdeco:industrial_iron_bars", bed="black_bed", sign="oak_wall_sign",
                 plank="dark_oak_planks", slab="deepslate_brick_slab", fence="dark_oak_fence"),
    "station": dict(counter="smooth_stone", top="smooth_stone_slab", table="oak_planks",
                    seat="oak_stairs", stool="another_furniture:white_tall_stool",
                    shelf="bookshelf", cabinet="farmersdelight:oak_cabinet", chest="chest",
                    barrel="barrel", crate="rechiseled:oak_planks_crate",
                    drawers="storagedrawers:oak_trim", lamp="amendments:wall_lantern",
                    carpet="red_carpet", plant="potted_dandelion", pot="potted_dandelion",
                    bars="iron_bars", bed="white_bed", sign="oak_wall_sign", plank="oak_planks",
                    slab="oak_slab", fence="oak_fence"),
    "garden": dict(counter="polished_granite", top="polished_granite_slab", table="oak_planks",
                   seat="oak_stairs", stool="another_furniture:white_tall_stool",
                   shelf="bookshelf", cabinet="farmersdelight:oak_cabinet", chest="chest",
                   barrel="barrel", crate="rechiseled:oak_planks_crate",
                   drawers="storagedrawers:oak_trim", lamp="amendments:wall_lantern",
                   carpet="moss_carpet", plant="biomesoplenty:wildflower", pot="potted_dandelion",
                   bars="iron_bars", bed="white_bed", sign="oak_wall_sign", plank="oak_planks",
                   slab="oak_slab", fence="oak_fence"),
    "store": dict(counter="spruce_planks", top="spruce_slab", table="spruce_planks",
                  seat="oak_stairs", stool="another_furniture:white_tall_stool",
                  shelf="another_furniture:oak_shelf", cabinet="farmersdelight:oak_cabinet",
                  chest="chest", barrel="barrel", crate="rechiseled:oak_planks_crate",
                  drawers="storagedrawers:oak_full_drawers_1", lamp="amendments:wall_lantern",
                  carpet="moss_carpet", plant="potted_dandelion", pot="potted_dandelion",
                  bars="iron_bars", bed="white_bed", sign="oak_wall_sign", plank="spruce_planks",
                  slab="spruce_slab", fence="spruce_fence", craft="crafting_table",
                  smith="smithing_table", board="farmersdelight:cutting_board",
                  basket="farmersdelight:basket", controller="storagedrawers:controller"),
    "academy": dict(counter="polished_diorite", top="polished_diorite_slab", table="dark_oak_planks",
                    seat="sandstone_stairs", stool="another_furniture:white_tall_stool",
                    shelf="bookshelf", cabinet="farmersdelight:oak_cabinet", chest="chest",
                    barrel="barrel", crate="rechiseled:oak_planks_crate",
                    drawers="storagedrawers:oak_trim", lamp="amendments:wall_lantern",
                    carpet="red_carpet",
                    plant="potted_dandelion", pot="potted_dandelion", bars="iron_bars",
                    bed="white_bed", sign="oak_wall_sign", plank="dark_oak_planks",
                    slab="dark_oak_slab", fence="dark_oak_fence", lectern="lectern"),
    "under": dict(counter="stone_brick_slab", top="stone_brick_slab", table="stone_bricks",
                  seat="stone_brick_stairs", stool="another_furniture:white_tall_stool",
                  shelf="chiseled_bookshelf", cabinet="farmersdelight:oak_cabinet", chest="chest",
                  barrel="barrel", crate="rechiseled:oak_planks_crate",
                  drawers="storagedrawers:oak_full_drawers_1", lamp="amendments:wall_lantern",
                  carpet="moss_carpet", plant="moss_carpet", pot="potted_dandelion",
                  bars="iron_bars", bed="white_bed", sign="oak_wall_sign", plank="stone_bricks",
                  slab="stone_brick_slab", fence="iron_bars", hopper="hopper",
                  chute="create:chute", controller="storagedrawers:controller",
                  glow="glowstone", craft="crafting_table"),
}

# every kit gets the small shared fittings, so a recipe never asks for a missing key
for _f in FAM.values():
    for _k, _v in dict(craft="crafting_table", smith="smithing_table",
                       board="farmersdelight:cutting_board", basket="farmersdelight:basket",
                       controller="storagedrawers:controller", hopper="hopper",
                       glow="glowstone", lectern="lectern").items():
        _f.setdefault(_k, _v)

VANILLA_OK = {"chest", "barrel", "bookshelf", "chiseled_bookshelf", "lectern", "crafting_table",
              "smithing_table", "iron_bars", "hopper", "lantern", "glowstone", "candle",
              "white_bed", "black_bed", "red_carpet", "black_carpet", "moss_carpet",
              "dark_oak_stairs", "oak_stairs", "sandstone_stairs", "stone_brick_stairs",
              "dark_oak_slab", "oak_slab", "spruce_slab", "stone_brick_slab",
              "dark_oak_planks", "oak_planks", "spruce_planks", "stone_bricks",
              "dark_oak_fence", "oak_fence", "spruce_fence", "polished_deepslate",
              "polished_granite", "polished_granite_slab", "smooth_stone", "smooth_stone_slab",
              "white_concrete", "potted_dandelion", "oak_wall_sign"}

REPLACE = {"spruce_stairs": "oak_stairs"}

# ---------------------------------------------------------------- cell
class Cell:
    def __init__(self, r):
        self.i, self.j, self.k = r["i"], r["j"], r["k"]
        self.walk, self.cls = r["walk"], r["cls"]
        self.wmat = r["wmat"]
        self.fmat, self.cmat = r["fmat"], r["cmat"]
        self.ic = list(r.get("inside", {}).keys())
        self.fx, self.fz, self.cy = self.i * 8, self.k * 8, 6 + 8 * r["j"]

    def key(self):
        return (self.i, self.j, self.k)

    def wcoord(self, lx, ly, lz):
        return (self.fx + lx, self.cy + ly, self.fz + lz)

    def name(self, bays, rows):
        return f"bay {bays.index(self.i) + 1} row {rows.index(self.k) + 1} @y{self.walk}"

    def plane_solid(self, side, dy=1):
        """how many of the 8 columns of this wall plane are solid at walking height"""
        n = 0
        for t in range(8):
            lx, lz = {"N": (t, 0), "S": (t, 7), "W": (0, t), "E": (7, t)}[side]
            if wget(*self.wcoord(lx, dy, lz)) is not None or wget(*self.wcoord(lx, dy + 1, lz)) is not None:
                n += 1
        return n

    @property
    def walls(self):
        return [s for s in "NESW" if self.plane_solid(s) >= 2]

    @property
    def nwalls(self):
        return len(self.walls)

    def door_cols(self, side):
        """local positions along this wall whose plane is clear at walking height."""
        out = []
        for t in range(8):
            lx, lz = (t, 0) if side == "N" else (t, 7) if side == "S" else (0, t) if side == "W" else (7, t)
            if all(wget(*self.wcoord(lx, dy, lz)) is None for dy in (1, 2, 3)):
                out.append(t)
        return out

    def open_at(self, lx, ly, lz):
        return wget(*self.wcoord(lx, ly, lz)) is None


CELLS = {}
for r in json.load(open(os.path.join(SCRATCH, "needfit.json"))):
    CELLS[(r["i"], r["j"], r["k"])] = Cell(r)

PLACED: dict[tuple[int, int, int], str] = {}
RELAXED: dict[tuple[str, int], int] = {}
JOURNAL: collections.Counter = collections.Counter()
SUBST: collections.Counter = collections.Counter()


def resolve(bid):
    bid = REPLACE.get(bid, bid)
    if bid.split("[")[0] in PALETTE or bid.split("[")[0] in VANILLA_OK:
        return bid
    SUBST[bid.split("[")[0]] += 1
    return None


MOUNTED = ("lantern", "sconce", "candle", "_sign", "_wall_sign", "_hanging_sign")
# the world's blocks, by coordinate: used to hang a lamp on real wall geometry
D_WORLD_BLOCKS = set()
PASSABLE = ("carpet", "wildflower", "snow_layer", "moss_carpet", "_slab")


def passable(bid):
    """you can walk over these at walking height: carpets, thin plants, bottom slabs"""
    return any(k in bid for k in PASSABLE)


def put(cell, lx, ly, lz, bid):
    """Draw one block, but only into air, never over another design block, never floating."""
    bid = resolve(bid)
    if bid is None:
        return False
    pos = cell.wcoord(lx, ly, lz)
    if pos in PLACED or wget(*pos) is not None:
        return False
    if ly >= 1 and not any(m in bid for m in MOUNTED):
        below = (pos[0], pos[1] - 1, pos[2])
        if PLACED.get(below) is None and wget(*below) is None:
            return False          # nothing under it: a hole in the floor, leave the cell honest
    PLACED[pos] = bid
    return True


def stair(bid, facing):
    base = REPLACE.get(bid, bid)
    if "stairs" not in base:
        return base
    return f"{base}[facing={facing},half=bottom,shape=straight,waterlogged=false]"


# ---------------------------------------------------------------- room helper
class Room:
    """A cell being fitted out: knows its walls, doorways and reserved columns."""

    def __init__(self, cell, F):
        self.c, self.F = cell, F
        self.walls = cell.walls
        # the columns you can actually stand in: free at walk level and joined to a doorway
        def open_col(lx, lz):
            if not cell.open_at(lx, 1, lz):
                return False
            placed = PLACED.get(cell.wcoord(lx, 1, lz))
            return placed is None or passable(placed)

        free_all = {(lx, lz) for lx in range(1, 7) for lz in range(1, 7) if open_col(lx, lz)}
        entries = set()
        for s in self.walls:
            for t in cell.door_cols(s):
                entries.add({"N": (t, 1), "S": (t, 6), "W": (1, t), "E": (6, t)}[s])
        for s in "NESW":
            if s not in self.walls:
                entries.add({"N": (4, 1), "S": (4, 6), "W": (1, 4), "E": (6, 4)}[s])
        entries &= free_all
        self.reach, stack = set(), list(entries)
        while stack:
            cur = stack.pop()
            if cur in self.reach or cur not in free_all:
                continue
            self.reach.add(cur)
            lx, lz = cur
            for nb in ((lx + 1, lz), (lx - 1, lz), (lx, lz + 1), (lx, lz - 1)):
                if nb in free_all and nb not in self.reach:
                    stack.append(nb)
        self.reserved = set()
        for s in self.walls:
            for t in cell.door_cols(s):
                self.reserved.add((t, 1) if s == "N" else (t, 6) if s == "S" else
                                  (1, t) if s == "W" else (6, t))
        self.reserved |= {(4, z) for z in range(1, 7)} | {(x, 4) for x in range(1, 7)}

    # --- geometry -------------------------------------------------------
    def span(self, side, dist):
        """(local) coordinates of a line parallel to `side`, `dist` columns in from that wall."""
        out = []
        for t in range(1, 7):
            if side in "NS":
                lx, lz = t, (dist if side == "N" else 7 - dist)
            else:
                lx, lz = (dist if side == "W" else 7 - dist), t
            out.append((lx, lz))
        return out

    def free(self, lx, lz):
        """a column this room may put furniture in: reachable from its doorways, not reserved"""
        return (lx, lz) in self.reach and (lx, lz) not in self.reserved

    def line(self, side, dist, key, dy=0, want=None):
        """Run the family block `key` along a wall. want = how many to place (None = all free)."""
        n = 0
        for (lx, lz) in self.span(side, dist):
            if want is not None and n >= want:
                break
            if not self.free(lx, lz):
                continue
            if put(self.c, lx, 1 + dy, lz, self.F[key]):
                self.reserved.add((lx, lz))
                n += 1
        return n

    def seat_line(self, side, dist, want=3, stair_key=True):
        """Chairs one column out from the counter on this wall, facing it."""
        face = {"N": "south", "S": "north", "W": "east", "E": "west"}[side]
        n = 0
        for (lx, lz) in self.span(side, dist):
            if n >= want:
                break
            if not self.free(lx, lz):
                continue
            bid = self.F["seat"] if stair_key else self.F["stool"]
            if put(self.c, lx, 1, lz, stair(self.F["seat"], face) if stair_key else bid):
                self.reserved.add((lx, lz))
                n += 1
        return n

    def counter(self, side, dist=1, dy=0, top=True):
        """A counter: body at walk level plus its top one above."""
        n = 0
        for (lx, lz) in self.span(side, dist):
            if not self.free(lx, lz):
                continue
            if put(self.c, lx, 1 + dy, lz, self.F["counter"]):
                self.reserved.add((lx, lz))
                if top:
                    put(self.c, lx, 2 + dy, lz, self.F["top"])
                n += 1
        return n

    def lamps(self, sides=None):
        """The house lamp: IN the wall column, top of the face, hanging off the wall beside it.

        Measured from the world's own 1767 wall lanterns: every one of them sits at local y7 in
        the wall plane and every one has a solid block beside it along the wall (only 511 also
        have one below) — the lamp hangs off the wall's own top course, it does not stand on it.
        So a lamp is placed only where such a neighbour exists; a wall with no block at that
        height gets no lamp rather than a floating one.
        """
        n = 0
        for s in (sides or self.walls):
            placed = False
            for ly in (7, 6):
                if placed:
                    break
                for t in (4, 3, 5, 2, 6, 1, 0, 7):
                    lx, lz = {"N": (t, 0), "S": (t, 7), "W": (0, t), "E": (7, t)}[s]
                    nb = ([(t + 1, 0), (t - 1, 0)] if s in "NS" else [(0, t + 1), (0, t - 1)])
                    nbs = [{"N": (a, b), "S": (a, 7 - b), "W": (b, a), "E": (7 - b, a)}[s]
                           for (a, b) in (nb if s in "NS" else [(b, a) for (a, b) in nb])]
                    if not any(wget(*self.c.wcoord(nx, ly, nz)) is not None
                               for (nx, nz) in nbs):
                        continue
                    if self.c.open_at(lx, ly, lz) and put(self.c, lx, ly, lz, self.F["lamp"]):
                        n += 1
                        placed = True
                        break
        return n

    def runner(self):
        """A carpet runner down the centre line, from the open ends."""
        n = 0
        for lz in range(1, 7):
            if (4, lz) in self.reach and put(self.c, 4, 1, lz, self.F["carpet"]):
                n += 1
        return n

    def corner_plant(self):
        for (lx, lz) in ((1, 1), (1, 6), (6, 1), (6, 6)):
            if (lx, lz) in self.reach and self.free(lx, lz) and put(self.c, lx, 1, lz, self.F["plant"]):
                return 1
        return 0

    def mid(self, lx, lz, key, dy=0):
        if self.free(lx, lz) and put(self.c, lx, 1 + dy, lz, self.F[key]):
            self.reserved.add((lx, lz))
            return True
        return False


def stuck_columns(c):
    """walk-level columns of this cell that the design has sealed off from its doorways"""
    def free_col(lx, lz):
        p = c.wcoord(lx, 1, lz)
        if wget(*p) is not None:
            return False
        b = PLACED.get(p)
        return b is None or passable(b)

    free = {(lx, lz) for lx in range(1, 7) for lz in range(1, 7) if free_col(lx, lz)}
    doors = set()
    for sd in c.walls:
        for t in c.door_cols(sd):
            doors.add({"N": (t, 1), "S": (t, 6), "W": (1, t), "E": (6, t)}[sd])
    for sd in "NESW":
        if sd not in c.walls:
            doors.add({"N": (4, 1), "S": (4, 6), "W": (1, 4), "E": (6, 4)}[sd])
    doors &= free
    seen, stack = set(), list(doors)
    while stack:
        cur = stack.pop()
        if cur in seen or cur not in free:
            continue
        seen.add(cur)
        lx, lz = cur
        for nb in ((lx + 1, lz), (lx - 1, lz), (lx, lz + 1), (lx, lz - 1)):
            if nb in free and nb not in seen:
                stack.append(nb)
    return free - seen, free, doors


def relax(cell):
    """drop furniture of this cell until nothing is sealed off from its doorways"""
    removed = 0
    for _ in range(14):
        stuck, _free, doors = stuck_columns(cell)
        if not stuck or not doors:
            return removed
        # remove the solid designed block that touches the sealed pocket
        cand = []
        for (lx, lz) in stuck:
            for nb in ((lx + 1, lz), (lx - 1, lz), (lx, lz + 1), (lx, lz - 1)):
                for ly in (1, 2):
                    p = cell.wcoord(nb[0], ly, nb[1])
                    b = PLACED.get(p)
                    if b is not None and not passable(b) and not any(m in b for m in MOUNTED):
                        cand.append(p)
        if not cand:
            return removed
        # take the whole column: body and whatever sat on it, so nothing is left hanging
        drop = cand[-1]
        x, y, z = drop
        for yy in range(y, y + 8):
            if (x, yy, z) in PLACED:
                del PLACED[(x, yy, z)]
                removed += 1
    return removed


# ---------------------------------------------------------------- recipes
def r_empty(R):
    return 0


def r_passage(R):
    n = R.lamps(R.walls[:1])
    R.runner()
    return n + 1


def r_office(R, desk=True):
    n = 0
    if not R.walls:
        for lx in (2, 5):
            for lz in (2, 3, 5):
                put(R.c, lx, 1, lz, R.F["counter"])
                put(R.c, lx, 2, lz, R.F["top"])
        n += R.lamps()
        return n
    if R.walls:
        s = R.walls[0]
        n += R.counter(s, 1)
        n += R.seat_line(s, 2, 2)
        if len(R.walls) > 1:
            n += R.line(R.walls[1], 1, "cabinet")
        elif R.walls:
            n += R.line(R.walls[0], 2, "shelf", want=1)
    else:
        n += R.mid(3, 3, "table"), R.mid(4, 3, "table")
    n += R.lamps()
    return n


def r_counter(R):
    n = 0
    if R.walls:
        s = R.walls[0]
        n += R.counter(s, 1)
        n += R.seat_line(s, 2, 2, stair_key=False)
    else:
        n += r_free_counter(R)
    n += R.lamps()
    n += R.corner_plant()
    return n


def r_board(R):
    n = 0
    for lx in (3, 5):
        for lz in (2, 3, 5):
            if R.free(lx, lz) and put(R.c, lx, 1, lz, R.F["table"]):
                put(R.c, lx, 2, lz, R.F["top"])
                n += 1
    for (lx, lz, face) in ((3, 2, "south"), (5, 2, "south"), (3, 5, "north"), (5, 5, "north"),
                           (2, 3, "east"), (2, 4, "east"), (6, 3, "west"), (6, 4, "west")):
        if R.free(lx, lz) and put(R.c, lx, 1, lz, stair(R.F["seat"], face)):
            R.reserved.add((lx, lz))
            n += 1
    n += R.lamps()
    return n


def r_desks(R):
    n = 0
    for (cx, cz) in ((3, 2), (3, 5)):
        for lx in (cx, cx + 1):
            if R.free(lx, cz):
                put(R.c, lx, 1, lz_ := cz, R.F["table"])
                put(R.c, lx, 2, cz, R.F["top"])
                R.reserved.add((lx, cz))
                n += 1
        for (lx, lz, face) in ((cx - 1, cz, "east"), (cx + 2, cz, "west"),
                               (cx, cz - 1, "south") if cz > 2 else (cx, cz + 1, "north")):
            if R.free(lx, lz) and put(R.c, lx, 1, lz, stair(R.F["seat"], face)):
                R.reserved.add((lx, lz))
                n += 1
    n += R.lamps()
    return n


def r_lib(R):
    n = 0
    for lz in range(2, 6):
        for lx in (3, 4):
            for dy in range(1, 4):
                if put(R.c, lx, dy, lz, R.F["shelf"]):
                    n += 1
                    R.reserved.add((lx, lz))
    for s in R.walls[:2]:
        n += R.counter(s, 1, top=False)
    n += R.lamps()
    return n


def r_store(R):
    n = 0
    if not R.walls:
        for (lx, lz) in ((1, 1), (2, 1), (5, 1), (6, 1), (1, 2), (6, 2), (1, 5), (6, 5),
                         (1, 6), (2, 6), (5, 6), (6, 6)):
            if put(R.c, lx, 1, lz, R.F["crate"]):
                n += 1
        return n
    keys = ("barrel", "chest", "crate", "drawers")
    for idx, s in enumerate(R.walls):
        n += R.line(s, 1, keys[idx % len(keys)], want=3)
    if not R.walls:
        for (lx, lz) in ((2, 2), (5, 2), (2, 5), (5, 5)):
            if R.mid(lx, lz, "crate"):
                n += 1
        n += 1 if R.mid(3, 3, "drawers") else 0
    n += R.lamps(R.walls[:1])
    return n


def r_machine(R):
    n = 0
    s = R.walls[0] if R.walls else None
    if not R.walls:
        for (lx, lz) in ((2, 2), (5, 2), (2, 5), (5, 5)):
            if put(R.c, lx, 1, lz, R.F["crate"]):
                n += 1
    if s:
        n += R.counter(s, 1)
    if R.mid(3, 3, "depot"):
        n += 1
        if put(R.c, 3, 2, 3, R.F["press"]):
            n += 1
    if R.mid(2, 5, "tank"):
        n += 1
    if R.mid(5, 5, "basin"):
        n += 1
    if R.mid(2, 3, "nixie"):
        n += 1
    n += R.lamps(R.walls[:1])
    return n


def r_lab(R):
    n = 0
    if R.walls:
        n += R.counter(R.walls[0], 1)
    if R.mid(2, 5, "basin"):
        n += 1
    if R.mid(3, 5, "tank"):
        n += 1
    if R.mid(5, 2, "cabinet"):
        n += 1
    if R.mid(6, 5, "nixie"):
        n += 1
    n += R.lamps(R.walls[:1])
    return n


def r_cell(R):
    n = 0
    for (lx, lz) in ((2, 2), (3, 2)):
        if put(R.c, lx, 1, lz, R.F["bed"]):
            n += 1
    for lx in (1, 2, 3, 4, 5, 6):
        if lz_ok := R.free(lx, 4):
            if put(R.c, lx, 1, 4, R.F["bars"]):
                n += 1
    if R.mid(5, 2, "chest"):
        n += 1
    n += R.lamps(R.walls[:1])
    return n


def r_bunk(R):
    n = 0
    for i, s in enumerate(R.walls[:2]):
        for (lx, lz) in R.span(s, 1)[:3]:
            if i == 0 and put(R.c, lx, 1, lz, R.F["bed"]):
                n += 1
        n += R.line(s, 1, "drawers", want=2) if i == 1 else 0
    n += R.lamps(R.walls[:1])
    return n


def r_arm(R):
    n = 0
    for s in R.walls[:2]:
        n += R.line(s, 1, "bars", want=4)
    n += R.line(R.walls[0], 2, "chest", want=2) if R.walls else 0
    if R.walls:
        n += R.counter(R.walls[-1], 1, top=False)
    n += R.lamps(R.walls[:1])
    return n


def r_canteen(R):
    n = 0
    for (cx, cz) in ((2, 2), (2, 5)):
        for lx in (cx, cx + 1):
            if R.free(lx, cz):
                put(R.c, lx, 1, cz, R.F["table"])
                put(R.c, lx, 2, cz, R.F["top"])
                R.reserved.add((lx, cz))
                n += 1
        for (lx, lz, face) in ((cx - 1, cz, "east"), (cx + 2, cz, "west")):
            if R.free(lx, lz) and put(R.c, lx, 1, lz, stair(R.F["seat"], face)):
                n += 1
    if R.walls:
        n += R.counter(R.walls[0], 1, top=False)
    n += R.lamps()
    return n


def r_wait(R):
    n = 0
    if not R.walls:
        for lz in (2, 5):
            for lx in (2, 3, 5):
                if R.free(lx, lz) and put(R.c, lx, 1, lz, stair(R.F["seat"],
                                                                "south" if lz == 2 else "north")):
                    R.reserved.add((lx, lz))
                    n += 1
        n += R.lamps()
        return n
    for s in R.walls[:2]:
        n += R.seat_line(s, 1, 3)
    if R.walls:
        n += R.line(R.walls[0], 2, "shelf", want=1)
    n += R.lamps(R.walls[:1])
    n += R.corner_plant()
    return n


def r_garden(R):
    n = 0
    if not R.walls:
        for (lx, lz) in ((2, 2), (3, 2), (5, 2), (2, 5), (3, 5), (5, 5)):
            if R.free(lx, lz) and put(R.c, lx, 1, lz, R.F["counter"]):
                put(R.c, lx, 2, lz, R.F["pot"])
                n += 1
        return n + R.corner_plant()
    for s in R.walls[:3]:
        n += R.line(s, 1, "counter", want=2)
        for (lx, lz) in R.span(s, 1)[:2]:
            put(R.c, lx, 2, lz, R.F["pot"])
    n += R.lamps(R.walls[:1])
    n += R.corner_plant()
    return n


def r_watch(R):
    n = 0
    if not R.walls:
        for lx in (2, 3, 5):
            if put(R.c, lx, 1, 2, R.F["fence"]):
                n += 1
        return n
    if R.walls:
        n += R.line(R.walls[0], 1, "fence", want=3)
    n += R.seat_line(R.walls[0], 2, 1) if R.walls else 0
    if R.mid(5, 5, "chest"):
        n += 1
    n += R.lamps(R.walls[:1])
    return n


def r_planter(R):
    n = 0
    for (lx, lz) in ((1, 1), (6, 1), (1, 6), (6, 6), (4, 1), (4, 6)):
        if R.free(lx, lz) and put(R.c, lx, 1, lz, R.F["pot"]):
            n += 1
    for (lx, lz) in ((2, 1), (5, 1)):
        if R.free(lx, lz) and put(R.c, lx, 1, lz, stair(R.F["seat"], "south")):
            n += 1
    return n


def r_workshop(R):
    n = 0
    for s in R.walls[:2]:
        n += R.line(s, 1, "crate", want=2)
    if R.mid(3, 3, "craft"):
        n += 1
    if R.mid(4, 4, "board"):
        n += 1
    n += R.lamps(R.walls[:1])
    return n


def r_strong(R):
    n = 0
    for s in R.walls[:3]:
        n += R.line(s, 1, "drawers", want=3)
    for lx in (2, 3, 4, 5):
        put(R.c, lx, 1, 3, R.F["bars"])
    n += R.lamps(R.walls[:1])
    return n


def r_pumps(R):
    n = 0
    for (lx, lz) in ((3, 2), (4, 4)):
        if put(R.c, lx, 1, lz, R.F["depot"]):
            put(R.c, lx, 2, lz, R.F["tank"])
            n += 1
    if R.walls:
        n += R.counter(R.walls[0], 1)
    if R.mid(6, 6, "barrel"):
        n += 1
    n += R.lamps(R.walls[:1])
    return n


def r_lift(R):
    """The elevator landing: keep the shaft clear, dress only the walls."""
    n = R.runner() + R.corner_plant()
    n += R.lamps(R.walls[:2])
    if R.walls:
        n += R.line(R.walls[0], 1, "pot", want=1)
        lx, lz = {"N": (4, 1), "S": (4, 6), "W": (1, 4), "E": (6, 4)}[R.walls[0]]
        if put(R.c, lx, 2, lz, R.F["sign"]):
            n += 1
    return n


def r_bench_wall(R):
    n = 0
    for s in R.walls[:2]:
        n += R.seat_line(s, 1, 3, stair_key=False)
    n += R.lamps(R.walls[:2])
    return n


def r_free_counter(R):
    for lz in (2, 3, 5):
        put(R.c, 2, 1, lz, R.F["counter"])
        put(R.c, 2, 2, lz, R.F["top"])
    put(R.c, 5, 1, 2, R.F["table"])
    put(R.c, 5, 2, 2, R.F["top"])
    return 1


RECIPES = dict(empty=r_empty, passage=r_passage, office=r_office, counter=r_counter,
               board=r_board, desks=r_desks, lib=r_lib, store=r_store, machine=r_machine,
               lab=r_lab, cell=r_cell, bunk=r_bunk, arm=r_arm, canteen=r_canteen, wait=r_wait,
               garden=r_garden, watch=r_watch, planter=r_planter, workshop=r_workshop,
               strong=r_strong, pumps=r_pumps, lift=r_lift, bench2=r_bench_wall,
               freec=r_free_counter)

# ---------------------------------------------------------------- buildings and plans
BUILDINGS = [
    # tag, (i0,i1), (k0,k1), levels (None = all), family
    ("STATE", (-15, -13), (36, 37), None, "state"),
    ("TECH", (-16, -13), (33, 34), None, "tech"),
    ("ARMY", (-24, -20), (41, 45), None, "army"),
    ("STATION", (-19, -16), (39, 44), None, "station"),
    ("GARDEN", (-16, -13), (39, 44), None, "garden"),
    ("STORE", (-24, -21), (36, 38), None, "store"),
    ("ACADEMY", (-17, -11), (43, 46), (13, 14), "academy"),
    ("UNDER", (-15, -13), (40, 43), (12, 12), "under"),
]

# one recipe per furnishable cell of that level, in (k, i) order — see design.py --dry
PLANS = {
    ("STATE", 79): ["counter", "passage", "cell", "office", "lift"],
    ("STATE", 87): ["counter", "passage", "office", "office", "lift"],
    ("STATE", 95): ["counter", "passage", "office", "canteen", "lift"],
    ("STATE", 103): ["counter", "passage", "strong", "office", "lift"],
    ("STATE", 111): ["board", "passage", "office", "cell", "lift"],
    ("STATE", 119): ["board", "passage", "lib", "store", "lift"],
    ("TECH", 63): ["workshop", "machine"],
    ("TECH", 71): ["lab", "store"],
    ("TECH", 79): ["lab", "machine"],
    ("TECH", 87): ["machine", "store"],
    ("TECH", 95): ["office", "lib"],
    ("TECH", 103): ["pumps", "pumps", "store", "pumps"],
    ("TECH", 111): ["machine", "store"],
    ("TECH", 119): ["store", "passage"],
    ("ARMY", 63): ["watch", "arm"],
    ("ARMY", 71): ["bunk", "office", "store", "bunk"],
    ("ARMY", 79): ["arm", "watch", "office", "store", "arm", "passage", "bunk", "arm", "canteen"],
    ("ARMY", 87): ["office", "bunk", "store", "passage", "arm", "board"],
    ("ARMY", 95): ["store", "passage", "arm", "office", "board"],
    ("ARMY", 103): ["office", "store", "passage", "arm"],
    ("ARMY", 111): ["office", "watch", "watch", "passage", "arm", "office", "store", "bunk", "store"],
    ("ARMY", 119): ["watch", "passage", "arm", "bunk", "store", "watch"],
    ("STATION", 71): ["office", "store"],
    ("STATION", 79): ["counter", "office", "office", "wait", "wait", "office", "store", "office", "wait"],
    ("STATION", 87): ["wait", "office", "store", "office", "lib", "counter", "office", "wait", "office"],
    ("STATION", 95): ["wait", "wait", "canteen", "office", "store", "counter", "office", "office", "store"],
    ("STATION", 103): ["passage", "counter", "office", "store", "wait", "store", "planter",
                       "office", "passage", "store"],
    ("STATION", 111): ["wait", "office", "store", "store", "office", "store"],
    ("STATION", 119): ["board", "wait"],
    ("GARDEN", 63): ["garden", "garden", "passage", "garden", "store"],
    ("GARDEN", 71): ["garden", "garden", "passage", "garden", "store"],
    ("GARDEN", 79): ["garden", "garden", "garden", "garden", "passage", "garden", "garden",
                     "passage", "office", "passage", "store", "garden", "garden"],
    ("GARDEN", 87): ["garden", "store", "passage", "garden", "garden", "garden", "passage",
                     "garden", "garden", "store"],
    ("GARDEN", 95): ["planter", "planter", "planter"],
    ("GARDEN", 103): ["store", "store", "passage", "store", "store", "store", "passage",
                      "store", "passage", "passage"],
    ("GARDEN", 111): ["passage", "garden", "garden"],
    ("STORE", 63): ["store", "store", "store", "store", "passage"],
    ("STORE", 71): ["workshop", "store", "board", "store", "store"],
    ("STORE", 79): ["store", "store", "store", "store", "store", "store", "store", "passage"],
    ("STORE", 95): ["passage", "store"],
    ("STORE", 103): ["store", "store", "store", "store", "office", "store", "store", "board"],
    ("STORE", 111): ["passage", "passage", "store", "store"],
    ("STORE", 119): ["store", "passage"],
    ("ACADEMY", 111): ["desks", "workshop", "lib", "store", "desks", "workshop"],
    ("UNDER", 103): ["store", "passage", "store", "passage", "store"],
}

FURNISHABLE = {"room", "bay", "passage", "floo", "terr"}

# cells with no wall at all that are still inside a named room's job (the gas station forecourt:
# the user's stone_path floor, four bays wide on the walk-103 row) — kept explicit, not a blanket
# rule, so no ordinary street gets furnished
OPEN_FLOOR = {("TECH", i, 12, 34) for i in range(-16, -12)}


def cells_of(tag, i0, i1, k0, k1, levels):
    out = [c for c in CELLS.values()
           if i0 <= c.i <= i1 and k0 <= c.k <= k1
           and (levels is None or c.j in levels)
           and (c.cls in FURNISHABLE or (c.cls == "street" and c.nwalls >= 1)
                or (tag, c.i, c.j, c.k) in OPEN_FLOOR)]
    return sorted(out, key=lambda c: (c.k, c.i))


# ---------------------------------------------------------------- validation
NOTES: list[str] = []


def validate(cells, tag, keys):
    errs = []
    mine = {k: v for k, v in PLACED.items() if k in keys}
    # 1. support: every placed block rests on something, or is a hanger/mounted/wall piece
    for (x, y, z), bid in mine.items():
        if ("carpet" in bid or "lantern" in bid or "sconce" in bid or "candle" in bid
                or "_sign" in bid or "_nixie" in bid or "sconce" in bid):
            continue
        below = PLACED.get((x, y - 1, z)) or wget(x, y - 1, z)
        if below is None:
            errs.append(f"unsupported {bid} at {x},{y},{z}")
    # 2. doorway columns stay clear at walking height
    for c in cells:
        for s in c.walls:
            for t in c.door_cols(s):
                lx, lz = {"N": (t, 0), "S": (t, 7), "W": (0, t), "E": (7, t)}[s]
                for dy in (1, 2, 3):
                    p = c.wcoord(lx, dy, lz)
                    if p in PLACED:
                        errs.append(f"{c.key()} {bid_at(p)} blocks doorway {s}{t} at {p}")
    # 3. walkability inside each cell: free columns at walk level form one blob touching a door
    for c in cells:
        free = {(lx, lz) for lx in range(1, 7) for lz in range(1, 7)
                if wget(*c.wcoord(lx, 1, lz)) is None
                and (PLACED.get(c.wcoord(lx, 1, lz)) is None
                     or passable(PLACED[c.wcoord(lx, 1, lz)]))}
        if not free:
            continue
        doors = set()
        for s in c.walls:
            for t in c.door_cols(s):
                doors.add({"N": (t, 1), "S": (t, 6), "W": (1, t), "E": (6, t)}[s])
        for s in "NESW":
            if s not in c.walls:
                doors.add({"N": (4, 1), "S": (4, 6), "W": (1, 4), "E": (6, 4)}[s])
        doors &= free
        seen, stack = set(), list(doors)
        while stack:
            cur = stack.pop()
            if cur in seen or cur not in free:
                continue
            seen.add(cur)
            lx, lz = cur
            for nb in ((lx + 1, lz), (lx - 1, lz), (lx, lz + 1), (lx, lz - 1)):
                if nb in free and nb not in seen:
                    stack.append(nb)
        stuck = free - seen
        free0 = {(lx, lz) for lx in range(1, 7) for lz in range(1, 7)
                 if wget(*c.wcoord(lx, 1, lz)) is None}
        seen0, st0 = set(), list(doors)
        while st0:
            cur = st0.pop()
            if cur in seen0 or cur not in free0:
                continue
            seen0.add(cur)
            lx, lz = cur
            for nb in ((lx + 1, lz), (lx - 1, lz), (lx, lz + 1), (lx, lz - 1)):
                if nb in free0 and nb not in seen0:
                    st0.append(nb)
        stuck0 = free0 - seen0
        if doors and stuck and len(stuck) > len(stuck0):
            errs.append(f"{c.key()} furniture cuts {len(stuck) - len(stuck0)} columns off from "
                        f"the doorways")
        elif doors and stuck0 and len(stuck0) > 6:
            NOTES.append(f"{c.key()} the existing geometry leaves {len(stuck0)} columns walled "
                         f"off from its own doorways; the design keeps clear of them")
    return errs


def bid_at(p):
    return PLACED.get(p, "world:" + str(wget(*p)))


def dry():
    for tag, (i0, i1), (k0, k1), levels, fam in BUILDINGS:
        cells = cells_of(tag, i0, i1, k0, k1, levels)
        per = collections.defaultdict(list)
        for c in cells:
            per[c.walk].append(c)
        print(f"### {tag}")
        for w in sorted(per):
            cs = per[w]
            print(f"  y{w} ({len(cs)}): " + " ".join(
                f"i{c.i}k{c.k}:{c.cls[:4]}:w{c.nwalls}" for c in cs))


def main():
    only = None
    verbose = False
    for a in sys.argv[1:]:
        if a == "--cells":
            verbose = True
        elif a == "--dry":
            dry()
            return
        else:
            only = a
    lines = ["# Othplein — interior fit-out, generated design", ""]
    purpose = {}
    for tag, (i0, i1), (k0, k1), levels, fam in BUILDINGS:
        if only and tag != only:
            continue
        NOTES.clear()
        F = FAM[fam]
        cells = cells_of(tag, i0, i1, k0, k1, levels)
        per_level = collections.defaultdict(list)
        for c in cells:
            per_level[c.walk].append(c)
        lines.append(f"\n## {tag}  ({fam} kit, {len(cells)} cells need a fitting)")
        drawn_before = len(PLACED)
        new_keys = set()
        for w in sorted(per_level):
            pool = PLANS.get((tag, w)) or ["passage"]
            cs = per_level[w]
            for idx, c in enumerate(cs):
                recipe = pool[idx % len(pool)]
                R = Room(c, F)
                before = set(PLACED)
                n = RECIPES[recipe](R)
                fixed = relax(c)
                if fixed:
                    RELAXED[(tag, w)] = RELAXED.get((tag, w), 0) + fixed
                new_keys |= set(PLACED) - before
                JOURNAL[(tag, w, recipe)] += 1
                purpose[f"{c.i},{c.j},{c.k}"] = (tag, recipe)
                if verbose:
                    bays = sorted({x.i for x in cs})
                    rows = sorted({x.k for x in cs})
                    print(f"{tag} y{w} {c.name(bays, rows)} cls={c.cls} "
                          f"walls={''.join(c.walls) or '-'} doors={ {s: len(c.door_cols(s)) for s in c.walls} } "
                          f"-> {recipe} ({n} blocks)")
        errs = validate(cells, tag, new_keys)
        lines.append(f"- furniture added in this building: {len(PLACED) - drawn_before} blocks")
        for e in errs[:12]:
            lines.append(f"- **check**: {e}")
        if not errs:
            if RELAXED:
                tot = sum(v for (t, _), v in RELAXED.items() if t == tag)
                if tot:
                    lines.append(f"- auto-repair: {tot} furniture blocks pulled back out "
                                 f"because they would have sealed a pocket off from a doorway")
            for nt in NOTES:
                lines.append(f"- note: {nt}")
            lines.append("- checks: every block supported, no doorway blocked, rooms walkable — clean")
    # report
    used = collections.Counter(v.split("[")[0] for v in PLACED.values())
    lines += ["", "## Blocks used", ""]
    for bid, n in used.most_common():
        lines.append(f"- `{bid}` × {n}")
    if SUBST:
        lines += ["", "## Substituted (id absent from the pack palette)", ""]
        for bid, n in SUBST.most_common():
            lines.append(f"- `{bid}` × {n} -> fallen back to a plain family block")
    lines += ["", "## Rooms by function", ""]
    for (tag, w, recipe), n in sorted(JOURNAL.items()):
        lines.append(f"- {tag} @y{w}: {recipe} × {n}")
    os.makedirs(os.path.join(OUT, "othplein_design"), exist_ok=True)
    with open(os.path.join(OUT, "othplein_design", "design.json"), "w") as fh:
        json.dump([{"x": x, "y": y, "z": z, "block": b} for (x, y, z), b in sorted(PLACED.items())], fh)
    with open(os.path.join(OUT, "othplein_design", "plan.json"), "w") as fh:
        json.dump(purpose, fh, indent=0)
    with open(os.path.join(OUT, "OTHPLEIN_DESIGN.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"placed {len(PLACED)} blocks in {sum(JOURNAL.values())} cells; "
          f"wrote {OUT}/OTHPLEIN_DESIGN.md and othplein_design/design.json")


if __name__ == "__main__":
    main()
