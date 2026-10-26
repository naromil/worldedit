"""cape_haven.py — the island town of Cape Haven, built at (700, 4044).

Reconnaissance (read-only, from the save) established:

  * the site is a real island in open ocean: terrain land surface y62..78,
    ocean surface top block y62 (so the sea plane is Y=63.0), the island
    body spanning world x622..774, z3986..4129;
  * a player-built stone-brick plaza already sits at world y63, x669..745,
    z4023..4064 — that paved floor is reused as Cape Haven's market square,
    with its centre a few blocks from the megatorch the player left at
    (700, 64, 4044);
  * a large Create rail complex runs overhead: a plate at world y94-95 with
    smooth_stone / sheet_metal_block / andesite_bars / create:track, carried
    by 63 smooth_stone columns and a long support wall filling world y79..93.

Therefore the region spans world y59..93.  The town itself only ever reaches
world y78, so it can never touch the rail structure above; the existing
smooth_stone/andesite_bars/... cells at y79..93 are copied verbatim into the
file (see existing_to_keep) so a plain //paste reproduces them instead of
erasing the viaduct, and the 110 stray leaf cells up there are deliberately
left out (their trunks are inside the town's box, so they would otherwise
float).

Design anchors:

    design dx = world x - 608      0..172 (W=173)
    design dy = world y - 59       0..34  (H=35)   sea dy0..3, ground dy4
    design dz = world z - 3980     0..156 (L=157)

    ORIGIN = design (92, 5, 64)  ==  world (700, 64, 4044)
    so: stand where the old megatorch was, //schem load cape_haven, //paste.

Everything below ground level is the town's own fill (the paste clears the
box), and the shore/sea is re-drawn as water so the square region of ocean
inside the box lines up with the ocean outside it.
"""
from __future__ import annotations

import collections
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

# ---------------------------------------------------------------- region
NAME = "cape_haven"
X0, Y0, Z0 = 608, 59, 3980
W, H, L = 173, 35, 157
VOLUME = ((0, 0, 0), (W - 1, H - 1, L - 1))

SEA = 62                  # world y of the top water block (sea plane Y=63.0)
GROUND = 63               # world y of the town's ground surface block
SEA_DY = SEA - Y0         # 3
GROUND_DY = GROUND - Y0   # 4
TOPDY = 19                # highest block this design places (world y 78)

ORG_WORLD = (700, 64, 4044)
ORIGIN = (ORG_WORLD[0] - X0, ORG_WORLD[1] - Y0, ORG_WORLD[2] - Z0)   # (92, 5, 64)

REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")

RNG = random.Random(20261009)

# ---------------------------------------------------------------- palette
PALETTE = {
    # terrain
    "stone":   "minecraft:stone",
    "dirt":    "minecraft:dirt",
    "grass":   "minecraft:grass_block[snowy=false]",
    "sand":    "minecraft:sand",
    "gravel":  "minecraft:gravel",
    "rock":    "minecraft:andesite",
    "water":   "minecraft:water[level=0]",
    # paving
    "path":    "minecraft:coarse_dirt",
    "cobble":  "minecraft:cobblestone",
    "cobmoss": "minecraft:mossy_cobblestone",
    "pave":    "minecraft:stone_bricks",
    "pave2":   "minecraft:mossy_stone_bricks",
    "kerb":    "minecraft:stone_brick_slab[type=bottom,waterlogged=false]",
    "chisel":  "minecraft:chiseled_stone_bricks",
    # walls / structure
    "plaster": "minecraft:white_terracotta",
    "plaster2":"minecraft:smooth_sandstone",
    "plaster3":"minecraft:light_gray_terracotta",
    "beam":    "minecraft:dark_oak_log[axis=y]",
    "beamx":   "minecraft:dark_oak_log[axis=x]",
    "beamz":   "minecraft:dark_oak_log[axis=z]",
    "plank":   "minecraft:dark_oak_planks",
    "planko":  "minecraft:oak_planks",
    "planks":  "minecraft:spruce_planks",
    "glass":   "minecraft:glass",
    "brick":   "minecraft:bricks",
    # roofs
    "roof1":   "minecraft:red_terracotta",
    "roof2":   "minecraft:brown_terracotta",
    "roof3":   "minecraft:dark_oak_planks",
    "roof4":   "minecraft:deepslate_tiles",
    # light & fittings
    "lantern": "minecraft:lantern[hanging=false,waterlogged=false]",
    "lanternh":"minecraft:lantern[hanging=true,waterlogged=false]",
    "fence":   "minecraft:dark_oak_fence[east=false,north=false,south=false,waterlogged=false,west=false]",
    "fenceo":  "minecraft:oak_fence[east=false,north=false,south=false,waterlogged=false,west=false]",
    "post":    "minecraft:stripped_dark_oak_log[axis=y]",
    "postx":   "minecraft:stripped_dark_oak_log[axis=x]",
    "postz":   "minecraft:stripped_dark_oak_log[axis=z]",
    "crate":   "minecraft:barrel[facing=up,open=false]",
    "hay":     "minecraft:hay_block[axis=y]",
    "wool_r":  "minecraft:red_wool",
    "wool_w":  "minecraft:white_wool",
    "wool_b":  "minecraft:blue_wool",
    "sealant": "minecraft:sea_lantern",
    "glow":    "minecraft:glowstone",
    "farmland": "minecraft:farmland[moisture=7]",
    "wheat":    "minecraft:wheat[age=7]",
    "flowerpot":"minecraft:potted_red_tulip",
    "flowerpot2":"minecraft:potted_oxeye_daisy",
    "sugarcane":"minecraft:sugar_cane[age=0]",
    "ironbar": "minecraft:iron_bars[east=false,north=false,south=false,waterlogged=false,west=false]",
}

# ---------------------------------------------------------------- save scan
_SCAN = {}


def scan():
    """Read the region once: {(x,y,z): 'minecraft:name[state]'} in the box."""
    if "blocks" not in _SCAN:
        blocks, _names = worldscan.read_box(
            REGION_DIR, X0, X0 + W - 1, Z0, Z0 + L - 1, 0, 210)
        _SCAN["blocks"] = blocks
    return _SCAN["blocks"]


NOT_SOLID = ("minecraft:air", "minecraft:water", "minecraft:seagrass",
             "minecraft:tall_seagrass", "minecraft:kelp", "minecraft:kelp_plant",
             "minecraft:bubble_column", "minecraft:lily_pad")

GROUND_BASE = {
    "stone", "dirt", "grass_block", "coarse_dirt", "podzol", "sand", "sandstone",
    "red_sand", "gravel", "andesite", "granite", "diorite", "deepslate", "tuff",
    "calcite", "clay", "moss_block", "mud", "rooted_dirt", "mycelium",
    "snow_block", "ice", "packed_ice", "terracotta", "basalt",
}
_MOD_GROUND_PREFIX = ("create:limestone", "create:ochrum", "create:scoria",
                      "create:asurine", "create:crimsite", "create:veridium",
                      "create:zinc_ore", "create:copper_ore", "create:deepslate_zinc_ore",
                      "thermal:", "biomesoplenty:")


def is_ground(base: str) -> bool:
    if base.startswith("minecraft:"):
        n = base.split(":")[1]
        return n in GROUND_BASE or n.endswith("_ore")
    return base.startswith(_MOD_GROUND_PREFIX)


def terrain():
    """-> {(x, z): world y of the natural ground surface}, for the confident land."""
    if "terrain" in _SCAN:
        return _SCAN["terrain"]
    out = {}
    for (x, y, z), n in scan().items():
        if y < 50 or y > 90:
            continue
        base = n.split("[")[0]
        if not is_ground(base):
            continue
        k = (x, z)
        if k not in out or y > out[k]:
            out[k] = y
    _SCAN["terrain"] = out
    return out


def island_mask():
    """-> set of (x, z) on the island carrying (700, 4044)."""
    g = terrain()
    land = {c for c, y in g.items() if y >= GROUND}
    # Built ground counts as island too: the player's plaza is a stone-brick
    # platform whose natural floor sits one block lower (y62), so those columns
    # are dry land even though nothing natural reaches the surface there.
    sc = scan()
    for c, y in g.items():
        if y >= GROUND:
            continue
        if y == SEA:                       # the shelf sitting right at the waterline
            land.add(c)
            continue
        for yy in (GROUND, GROUND + 1):
            b = sc.get((c[0], yy, c[1]))
            if b and b.split("[")[0] not in NOT_SOLID:
                land.add(c)
                break
    start = (700, 4044)
    if start not in land:
        start = min(land, key=lambda c: (c[0] - 700) ** 2 + (c[1] - 4044) ** 2)
    seen = {start}
    q = collections.deque([start])
    while q:
        x, z = q.popleft()
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n in land and n not in seen:
                seen.add(n)
                q.append(n)
    # Reclaim water the sea cannot reach: the island's inland pools become
    # buildable ground, which is what a town on this rock needs.
    box = {(x, z) for x in range(X0, X0 + W) for z in range(Z0, Z0 + L)}
    waters = box - seen
    edge = {c for c in waters if c[0] in (X0, X0 + W - 1) or c[1] in (Z0, Z0 + L - 1)}
    out = set(edge)
    q = collections.deque(edge)
    while q:
        x, z = q.popleft()
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n in waters and n not in out:
                out.add(n)
                q.append(n)
    seen |= (waters - out)
    return seen


def existing_to_keep():
    """Existing player structure inside the box that the paste must reproduce.

    Above the town (y79..93) that is the rail viaduct: copy everything but the
    stray tree canopy.  Below it (y59..78) only the megatorch is kept — the
    plaza paving and its wall/stairs at y63..72 are deliberately redeveloped
    into the town's own square.
    """
    out = {}
    for (x, y, z), n in scan().items():
        base = n.split("[")[0]
        if 79 <= y <= 93:
            if any(k in base for k in ("leaves", "_log", "_wood")):
                continue
            if is_ground(base):
                continue
            out[(x - X0, y - Y0, z - Z0)] = n
    return out


def megatorch():
    """The player's megatorch, which the new square carries at its own level."""
    for (x, y, z), n in scan().items():
        if 76 <= x - X0 <= 120 and 52 <= z - Z0 <= 82 and n.startswith("torchmaster:"):
            return (x - X0, z - Z0, n)
    return None


# ---------------------------------------------------------------- painter
class Painter:
    """Block store that remembers who wrote a cell, so a silent clobber fails."""

    def __init__(self):
        self.b = schemgen.Build(PALETTE)
        self.core = {}
        self.over = {}
        self.clash = []

    def put(self, x, y, z, role):
        c = (x, y, z)
        if c in self.core:
            self.clash.append((c, self.core[c], role))
        self.core[c] = role
        self.b.set(x, y, z, role)

    def ov(self, x, y, z, role):
        """Deliberate surface overlay (paving / flooring laid on the terrain)."""
        self.over[(x, y, z)] = role
        self.b.set(x, y, z, role)

    def redo(self, x, y, z, role):
        """Re-lay ground whose level was changed after the first terrain pass."""
        self.core[(x, y, z)] = role
        self.b.set(x, y, z, role)

    def fill(self, x0, y0, z0, x1, y1, z1, role, overlay=False):
        fn = self.ov if overlay else self.put
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    fn(x, y, z, role)

    def rect(self, x0, z0, x1, z1, y, role, overlay=False):
        self.fill(x0, y, z0, x1, y, z1, role, overlay)


def stair(p, x, y, z, facing, mat="cobblestone", half="bottom"):
    p.put(x, y, z, f"minecraft:{mat}_stairs[facing={facing},half={half},"
                   f"shape=straight,waterlogged=false]")


def slab(p, x, y, z, mat="stone_brick"):
    p.put(x, y, z, f"minecraft:{mat}_slab[type=bottom,waterlogged=false]")


def door(p, x, y, z, facing, mat="dark_oak"):
    p.put(x, y, z, f"minecraft:{mat}_door[facing={facing},half=lower,hinge=left,"
                   f"open=false,powered=false]")
    p.put(x, y + 1, z, f"minecraft:{mat}_door[facing={facing},half=upper,hinge=left,"
                       f"open=false,powered=false]")


LEAF = {"oak": "minecraft:oak_leaves", "birch": "minecraft:birch_leaves",
        "spruce": "minecraft:spruce_leaves", "dark": "minecraft:dark_oak_leaves"}
LOG = {"oak": "minecraft:oak_log[axis=y]", "birch": "minecraft:birch_log[axis=y]",
       "spruce": "minecraft:spruce_log[axis=y]", "dark": "minecraft:dark_oak_log[axis=y]"}


def tree(p, x, y, z, kind="oak", tall=5):
    for i in range(tall):
        p.put(x, y + i, z, LOG[kind])
    top = y + tall
    r = 2
    for dy in range(-2, 3):
        yy = top + dy
        rr = r if dy < 0 else (r if dy == 0 else 1)
        for dx in range(-rr, rr + 1):
            for dz in range(-rr, rr + 1):
                if abs(dx) == rr and abs(dz) == rr and dy >= 0:
                    continue
                p.ov(x + dx, yy, z + dz, f"{LEAF[kind]}[distance=7,persistent=true,waterlogged=false]")
    p.ov(x, top + 2, z, f"{LEAF[kind]}[distance=7,persistent=true,waterlogged=false]")


# ---------------------------------------------------------------- plan model


class Plan:
    """Ground heights, land mask and a claim grid so nothing overlaps."""

    def __init__(self):
        self.hd = {}          # (dx, dz) -> design dy of the ground's top block
        self.land = set()
        self.claim = {}       # (dx, dz) -> label
        self.overlap = []
        self.roads = set()

    def is_land(self, x, z):
        return (x, z) in self.land

    def pad(self, x0, z0, x1, z1):
        return max(self.hd.get((x, z), GROUND_DY)
                   for x in range(x0, x1 + 1) for z in range(z0, z1 + 1))

    def level(self, x0, z0, x1, z1, reach=4):
        """Force a rectangle to one level — the typical ground around it."""
        near = [self.hd[(x, z)] for x in range(x0 - reach, x1 + 1 + reach)
                for z in range(z0 - reach, z1 + 1 + reach) if (x, z) in self.hd]
        near.sort()
        y = near[len(near) // 2] if near else GROUND_DY
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if (x, z) in self.hd:
                    self.hd[(x, z)] = y
        return y

    def on_land(self, x0, z0, x1, z1):
        return all((x, z) in self.land
                   for x in range(x0, x1 + 1) for z in range(z0, z1 + 1))

    def find_site(self, w, d, cx, cz, buffer=0, max_pad=9):
        """The free w*d island rectangle whose centre is nearest design (cx, cz)."""
        F = [[0] * (L + 1) for _ in range(W + 1)]
        for x in range(W):
            frow, fnext = F[x], F[x + 1]
            for z in range(L):
                fnext[z + 1] = (frow[z + 1] + fnext[z] - frow[z]
                                + (1 if (x, z) in self.land and (x, z) not in self.claim
                                   else 0))

        def free_rect(x0, z0, x1, z1):
            if x0 < 0 or z0 < 0 or x1 >= W or z1 >= L:
                return False
            return (F[x1 + 1][z1 + 1] - F[x0][z1 + 1] - F[x1 + 1][z0] + F[x0][z0]
                    == (x1 - x0 + 1) * (z1 - z0 + 1))

        best, bd = None, 1 << 30
        for x0 in range(W - w + 1):
            for z0 in range(L - d + 1):
                x1, z1 = x0 + w - 1, z0 + d - 1
                if not free_rect(x0 - buffer, z0 - buffer, x1 + buffer, z1 + buffer):
                    continue
                if self.pad(x0, z0, x1, z1) > max_pad:
                    continue
                dd = ((x0 + x1) / 2.0 - cx) ** 2 + ((z0 + z1) / 2.0 - cz) ** 2
                if dd < bd:
                    bd, best = dd, (x0, z0, x1, z1)
        return best

    def claim_rect(self, x0, z0, x1, z1, label, buffer=0):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if not (0 <= x < W and 0 <= z < L):
                    self.overlap.append(((x, z), "outside", label))
                    continue
                prev = self.claim.get((x, z))
                if prev is not None and prev != label:
                    self.overlap.append(((x, z), prev, label))
                self.claim[(x, z)] = label
        for x in range(x0 - buffer, x1 + 1 + buffer):        # soft ring, no clashes
            for z in range(z0 - buffer, z1 + 1 + buffer):
                if 0 <= x < W and 0 <= z < L and (x, z) not in self.claim:
                    self.claim[(x, z)] = label

    def plot_ok(self, x0, z0, x1, z1, max_pad=9):
        if not (0 <= x0 and x1 < W and 0 <= z0 and z1 < L):
            return False
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if (x, z) not in self.land or (x, z) in self.claim:
                    return False
        return self.pad(x0, z0, x1, z1) <= max_pad

    def near_road(self, x0, z0, x1, z1, reach=3):
        for x in range(x0 - reach, x1 + 1 + reach):
            for z in range(z0 - reach, z1 + 1 + reach):
                if (x, z) in self.roads:
                    return True
        return False


# ---------------------------------------------------------------- terrain


HILLS = [(80, 14, 17, 3), (156, 64, 15, 2), (110, 143, 13, 2)]


def designed_heights():
    """-> (land set, {(dx,dz): ground dy}) — a smooth island rising from the sea."""
    g = terrain()
    land = island_mask()
    landd = {(x - X0, z - Z0) for (x, z) in land}
    hd, pending = {}, []
    for (wx, wz) in land:
        dx, dz = wx - X0, wz - Z0
        if (wx, wz) not in g or g[(wx, wz)] < GROUND:
            # no natural floor here: reclaimed water, or the player's dug-out
            # plaza.  Either way the ground level comes from what surrounds it.
            pending.append((dx, dz))
            continue
        v = GROUND_DY + min(5, max(0, g[(wx, wz)] - GROUND))
        for (cx, cz, r, amp) in HILLS:              # a few designed rises
            d = ((dx - cx) ** 2 + (dz - cz) ** 2) ** 0.5
            if d < r:
                v = max(v, GROUND_DY + amp + int(round(amp * (1.0 - d / r))))
        hd[(dx, dz)] = min(v, GROUND_DY + 6)
    for _ in range(90):                             # spread ground into the fill
        for c in pending:
            x, z = c
            vals = [hd[n] for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1))
                    if n in hd]
            if vals:
                hd[c] = int(round(sum(vals) / float(len(vals))))
        pending = [c for c in pending if c not in hd]
        if not pending:
            break
    for c in pending:
        hd[c] = GROUND_DY
    for _ in range(140):                       # Lipschitz-1 against the sea (dy 3)
        ch = False
        for c in landd:
            x, z = c
            mn = hd[c]
            for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
                v = hd.get(n, 3)
                if v < mn:
                    mn = v
            if hd[c] > mn + 1:
                hd[c] = mn + 1
                ch = True
        if not ch:
            break
    return landd, hd


def build_terrain_rect(p, plan, x0, z0, x1, z1):
    """Re-lay the ground inside a rectangle after its level has been changed."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) not in plan.land:
                continue
            top = plan.hd[(x, z)]
            for y in range(0, top - 1):
                p.redo(x, y, z, "stone")
            p.redo(x, top - 1, z, "dirt")
            p.redo(x, top, z, "sand" if (x, z) in plan.beach else "grass")


def build_terrain(p, plan):
    landd, hd = designed_heights()
    plan.land, plan.hd = landd, hd
    plan.beach = beach = set()
    for (x, z) in landd:
        for n in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if n not in landd:
                beach.add((x, z))
                break
    for (x, z) in beach:                       # the strand sits one above the water
        hd[(x, z)] = GROUND_DY
    for x in range(W):
        for z in range(L):
            if (x, z) in landd:
                top = hd[(x, z)]
                for y in range(0, top - 1):
                    p.put(x, y, z, "stone")
                p.put(x, top - 1, z, "dirt")
                p.put(x, top, z, "sand" if (x, z) in beach else "grass")
            else:
                for y in range(0, SEA_DY + 1):
                    p.put(x, y, z, "water")


# ---------------------------------------------------------------- paving


def pave_rect(p, plan, x0, z0, x1, z1, role, label="paving", kerb=False):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) not in plan.land:
                continue
            p.ov(x, plan.hd[(x, z)], z, role)
    if kerb:
        for x in range(x0, x1 + 1):
            for z in (z0, z1):
                if (x, z) in plan.land:
                    p.ov(x, plan.hd[(x, z)] + 1, z, "kerb")
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                if (x, z) in plan.land:
                    p.ov(x, plan.hd[(x, z)] + 1, z, "kerb")


def road(p, plan, x0, z0, x1, z1, label="road"):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) in plan.land and (x, z) not in plan.claim:
                plan.roads.add((x, z))
                plan.claim[(x, z)] = "road"
                p.ov(x, plan.hd[(x, z)], z, "path" if (x + z) % 5 else "gravel")


def steps(p, plan, x0, z0, x1, z1):
    """A stair tread wherever the street steps up by one block."""
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x, z) not in plan.roads:
                continue
            h = plan.hd[(x, z)]
            for (nx, nz, facing) in ((x, z + 1, "south"), (x, z - 1, "north"),
                                     (x + 1, z, "east"), (x - 1, z, "west")):
                if plan.hd.get((nx, nz), h) == h + 1 and \
                        plan.claim.get((nx, nz)) in (None, "road"):
                    p.ov(nx, h + 1, nz, "minecraft:cobblestone_stairs[facing=%s,"
                                         "half=bottom,shape=straight,waterlogged=false]"
                         % facing)


# ---------------------------------------------------------------- buildings


STYLES = [
    {"wall": "plaster",  "roof": "roof1", "floor": "plank"},
    {"wall": "plaster2", "roof": "roof2", "floor": "cobble"},
    {"wall": "plaster3", "roof": "roof3", "floor": "planko"},
    {"wall": "plain",    "roof": "roof4", "floor": "plank"},
]


def flatten(p, plan, x0, z0, x1, z1, floor_role):
    """Level a footprint to its highest ground block and lay the floor."""
    pad = plan.pad(x0, z0, x1, z1)
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(plan.hd[(x, z)] + 1, pad):
                p.put(x, y, z, "stone")
            p.ov(x, pad, z, floor_role)
    plan.hd_override = pad
    return pad


def perimeter(x0, z0, x1, z1):
    for x in range(x0, x1 + 1):
        yield (x, z0)
        yield (x, z1)
    for z in range(z0 + 1, z1):
        yield (x0, z)
        yield (x1, z)


def door_side(plan, x0, z0, x1, z1):
    sides = (("north", [(x, z0 - 1) for x in range(x0, x1 + 1)]),
             ("south", [(x, z1 + 1) for x in range(x0, x1 + 1)]),
             ("west",  [(x0 - 1, z) for z in range(z0, z1 + 1)]),
             ("east",  [(x1 + 1, z) for z in range(z0, z1 + 1)]))
    best, bd = "south", 99
    for name, cells in sides:
        for c in cells:
            if c in plan.roads:
                return name
    return best


def house(p, plan, x0, z0, x1, z1, storeys=None, style=0, shop=False):
    st = STYLES[style % len(STYLES)]
    wall = st["wall"] if st["wall"] != "plain" else "plaster"
    pad = flatten(p, plan, x0, z0, x1, z1, st["floor"])
    if storeys is None:                      # fit the storeys to the ground level
        storeys = 2 if pad + 9 + (z1 - z0) // 2 <= TOPDY else 1
    storeys = max(1, min(storeys, (TOPDY - 2 - pad) // 4))   # keep the roof cap on
    side = door_side(plan, x0, z0, x1, z1)
    # door: middle of the road-facing wall
    if side in ("north", "south"):
        dx_ = (x0 + x1) // 2
        door_cell = (dx_, z0 if side == "north" else z1)
        facing = side
    else:
        dz_ = (z0 + z1) // 2
        door_cell = (x0 if side == "west" else x1, dz_)
        facing = side
    door_rows = {pad + 1, pad + 2}
    for k in range(storeys):
        base = pad + 1 + 4 * k
        if k:
            p.fill(x0, pad + 4 * k, z0, x1, pad + 4 * k, z1, st["floor"])
        for y in range(base, base + 3):
            for (x, z) in perimeter(x0, z0, x1, z1):
                if (x, z) == door_cell and y in door_rows:
                    continue
                corner = x in (x0, x1) and z in (z0, z1)
                if corner:
                    p.put(x, y, z, "beam")
                    continue
                if y == base + 1 and not corner:
                    run = (x - x0) if z in (z0, z1) else (z - z0)
                    if run % 3 == 2:
                        p.put(x, y, z, "glass")
                        continue
                p.put(x, y, z, wall)
    door(p, door_cell[0], pad + 1, door_cell[1], facing)
    ceiling = pad + 4 * storeys
    p.fill(x0, ceiling, z0, x1, ceiling, z1, st["floor"])
    # roof
    eave = ceiling + 1
    rise = (z1 - z0) // 2
    if eave + rise <= TOPDY:
        p.b.gable_roof((x0, eave, z0), (x1, eave, z1), st["roof"], axis="x", fill_ends=True)
    else:                                    # a roof deck, never bare paving
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                p.ov(x, ceiling + 1, z, st["roof"])
        for (x, z) in perimeter(x0, z0, x1, z1):
            p.ov(x, ceiling + 2, z, "kerb")
        for x in range(x0 + 2, x1 - 1):
            p.ov(x, ceiling + 2, (z0 + z1) // 2, st["roof"])
    # chimney
    if RNG.random() < 0.7:
        cx, cz = x0 + 1, z0 + 1
        ch = min(eave + 2, TOPDY)                  # the stack never pierces the cap
        for y in range(ch - 2, ch + 1):
            p.ov(cx, y, cz, "brick")
    if shop:
        awning(p, x0, z0, x1, z1, pad, side)
    return pad


def awning(p, x0, z0, x1, z1, pad, side):
    """A striped cloth over the shop door, on two posts."""
    if side in ("north", "south"):
        z = z0 - 1 if side == "north" else z1 + 1
        x = (x0 + x1) // 2
        cells = [(x + d, z) for d in (-2, -1, 0, 1, 2)]
        for i, (ax, az) in enumerate(cells):
            p.ov(ax, pad + 3, az, "wool_r" if i % 2 else "wool_w")
        for ax in (x - 2, x + 2):
            p.ov(ax, pad + 1, az if False else z, "fence")
            p.ov(ax, pad + 2, z, "fence")
    else:
        x = x0 - 1 if side == "west" else x1 + 1
        z = (z0 + z1) // 2
        cells = [(x, z + d) for d in (-2, -1, 0, 1, 2)]
        for i, (ax, az) in enumerate(cells):
            p.ov(ax, pad + 3, az, "wool_r" if i % 2 else "wool_w")
        for az in (z - 2, z + 2):
            p.ov(x, pad + 1, az, "fence")
            p.ov(x, pad + 2, az, "fence")


def hall(p, plan, x0, z0, x1, z1):
    """The town hall: two storeys, clock tower, tall windows, paved forecourt."""
    st = STYLES[0]
    pad = flatten(p, plan, x0, z0, x1, z1, "cobble")
    side = door_side(plan, x0, z0, x1, z1)
    door_cell = ((x0 + x1) // 2, z0 if side == "north" else z1) if side in ("north", "south") \
        else (x0 if side == "west" else x1, (z0 + z1) // 2)
    for k in range(2):
        base = pad + 1 + 4 * k
        if k:
            p.fill(x0, pad + 4 * k, z0, x1, pad + 4 * k, z1, "plank")
        for y in range(base, base + 3):
            for (x, z) in perimeter(x0, z0, x1, z1):
                if (x, z) == door_cell and y in (pad + 1, pad + 2):
                    continue
                corner = x in (x0, x1) and z in (z0, z1)
                if corner:
                    p.put(x, y, z, "chisel" if y == base else "beam")
                elif y == base + 1 and ((x + z) % 3 == 1):
                    p.put(x, y, z, "glass")
                else:
                    p.put(x, y, z, "plaster2")
    door(p, door_cell[0], pad + 1, door_cell[1], side)
    ceiling = pad + 8
    p.fill(x0, ceiling, z0, x1, ceiling, z1, "plank")
    tx0, tz0, tx1, tz1 = x0 + 2, z0 + 2, x0 + 8, z0 + 8
    for (x, z) in perimeter(x0, z0, x1, z1):        # roof deck + cornice
        if tx0 <= x <= tx1 and tz0 <= z <= tz1:
            continue                                # the tower rises through here
        p.ov(x, ceiling + 1, z, "roof4")
        p.ov(x, ceiling + 2, z, "kerb")
    # the clock tower
    for y in range(pad + 1, TOPDY - 1):
        for (x, z) in perimeter(tx0, tz0, tx1, tz1):
            corner = x in (tx0, tx1) and z in (tz0, tz1)
            if y == pad + 10 and not corner:
                p.ov(x, y, z, "sealant" if (x + z) % 2 else "glass")
            elif corner:
                p.ov(x, y, z, "beam")
            else:
                p.ov(x, y, z, "plaster2")
    # a raised lantern-ridge so the hall does not read as a bare deck
    gx0, gz0, gx1, gz1 = x0 + 12, z0 + 6, x1 - 4, z1 - 6
    for y in range(ceiling + 1, min(ceiling + 3, TOPDY)):
        for (x, z) in perimeter(gx0, gz0, gx1, gz1):
            p.ov(x, y, z, "plaster2" if y == ceiling + 1 else "glass")
    if ceiling + 2 + (gz1 - gz0) // 2 <= TOPDY:
        p.b.gable_roof((gx0, ceiling + 2, gz0), (gx1, ceiling + 2, gz1), "roof1",
                       axis="x", fill_ends=True)
    else:
        p.fill(gx0, ceiling + 2, gz0, gx1, ceiling + 2, gz1, "roof4", overlay=True)
    p.fill(tx0, TOPDY - 1, tz0, tx1, TOPDY - 1, tz1, "pave")
    p.ov((tx0 + tx1) // 2, TOPDY, (tz0 + tz1) // 2, "glow")


def chapel(p, plan, x0, z0, x1, z1):
    pad = flatten(p, plan, x0, z0, x1, z1, "plank")
    side = door_side(plan, x0, z0, x1, z1)
    door_cell = ((x0 + x1) // 2, z0 if side == "north" else z1) if side in ("north", "south") \
        else (x0 if side == "west" else x1, (z0 + z1) // 2)
    for y in range(pad + 1, pad + 8):
        for (x, z) in perimeter(x0, z0, x1, z1):
            if (x, z) == door_cell and y in (pad + 1, pad + 2):
                continue
            corner = x in (x0, x1) and z in (z0, z1)
            if corner:
                p.put(x, y, z, "beam")
            elif y in (pad + 4, pad + 5) and (x + z) % 2 == 0:
                p.put(x, y, z, "glass")
            else:
                p.put(x, y, z, "plaster2")
    door(p, door_cell[0], pad + 1, door_cell[1], side)
    ceiling = pad + 8
    p.fill(x0, ceiling, z0, x1, ceiling, z1, "plank")
    eave = ceiling + 1
    rise = (z1 - z0) // 2
    if eave + rise <= TOPDY:
        p.b.gable_roof((x0, eave, z0), (x1, eave, z1), "roof2", axis="x", fill_ends=True)
    else:
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                p.ov(x, ceiling + 1, z, "roof2")
    # steeple over the west end
    sx0, sz0 = x0 + 1, z0 + (z1 - z0) // 2 - 3
    sx1, sz1 = sx0 + 6, sz0 + 6
    for y in range(pad + 1, TOPDY - 1):
        for (x, z) in perimeter(sx0, sz0, sx1, sz1):
            if y in (pad + 11, pad + 12) and (x + z) % 2:
                p.ov(x, y, z, "ironbar")
            else:
                p.ov(x, y, z, "plaster2")
    p.fill(sx0, TOPDY - 1, sz0, sx1, TOPDY - 1, sz1, "pave")
    p.ov((sx0 + sx1) // 2, TOPDY, (sz0 + sz1) // 2, "sealant")


def warehouse(p, plan, x0, z0, x1, z1):
    pad = flatten(p, plan, x0, z0, x1, z1, "cobble")
    side = door_side(plan, x0, z0, x1, z1)
    door_cell = ((x0 + x1) // 2, z0 if side == "north" else z1) if side in ("north", "south") \
        else (x0 if side == "west" else x1, (z0 + z1) // 2)
    for y in range(pad + 1, pad + 5):
        for (x, z) in perimeter(x0, z0, x1, z1):
            corner = x in (x0, x1) and z in (z0, z1)
            if (x, z) == door_cell and y in (pad + 1, pad + 2, pad + 3):
                continue
            p.put(x, y, z, "beam" if corner else "planko")
    for y in range(pad + 1, pad + 4):                # a wide cargo door
        for dz in (-1, 0, 1):
            cx, cz = (door_cell[0], door_cell[1] + dz) if side in ("north", "south") \
                else (door_cell[0] + dz, door_cell[1])
            if (cx, cz) in plan.land and y <= pad + 3:
                p.put(cx, y, cz, "plank")
    ceiling = pad + 5
    p.fill(x0, ceiling, z0, x1, ceiling, z1, "plank")
    eave = ceiling + 1
    rise = (z1 - z0) // 2
    if eave + rise <= TOPDY:
        p.b.gable_roof((x0, eave, z0), (x1, eave, z1), "roof4", axis="x", fill_ends=True)
    else:
        p.fill(x0, ceiling + 1, z0, x1, ceiling + 1, z1, "plank")


def lighthouse(p, plan, cx, cz, pad):
    """A tapered tower: white/red bands, a gallery and a lamp."""
    hgt = max(7, min(14, TOPDY - pad - 3))
    for i in range(hgt):
        y = pad + 1 + i
        r = 3 if i < 2 else (2 if i < hgt - 4 else 1)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if max(abs(dx), abs(dz)) != r:
                    continue
                role = "plaster" if (i // 3) % 2 == 0 else "roof1"
                p.put(cx + dx, y, cz + dz, role)
    top = pad + hgt
    p.fill(cx - 2, top + 1, cz - 2, cx + 2, top + 1, cz + 2, "pave")
    for (x, z) in perimeter(cx - 2, cz - 2, cx + 2, cz + 2):
        p.put(x, top + 2, z, "fence")
    p.put(cx, top + 2, cz, "sealant")
    p.put(cx, top + 3, cz, "glow")


def windmill(p, plan, cx, cz, pad):
    hgt = max(8, min(12, TOPDY - pad - 4))
    for i in range(hgt):
        y = pad + 1 + i
        r = 3 if i > hgt - 4 else 4
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if max(abs(dx), abs(dz)) != r:
                    continue
                p.put(cx + dx, y, cz + dz, "plaster" if i % 3 else "plank")
    p.fill(cx - 4, pad + hgt + 1, cz - 4, cx + 4, pad + hgt + 1, cz + 4, "plank")
    p.ov(cx, pad + 1, cz - 4, "post")
    sy = pad + hgt - 3
    for i in range(-4, 5):                       # the sails, in the XY plane
        if i == 0:
            continue
        p.ov(cx + i, sy, cz - 4, "wool_w" if abs(i) < 3 else "wool_b")
    for i in range(-4, 5):
        if i == 0:
            continue
        p.ov(cx, sy + i, cz - 4, "wool_w" if abs(i) < 3 else "wool_b")


# ---------------------------------------------------------------- harbour


def pier(p, plan, x0, z0, x1, z1):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            p.ov(x, GROUND_DY, z, "plank")
    for (x, z) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        for y in range(0, GROUND_DY):
            p.ov(x, y, z, "post")


def boat(p, x, y, z, colour="wool_r"):
    for dx in range(-2, 3):
        for dz in range(-1, 2):
            if abs(dx) == 2 or abs(dz) == 1:
                p.ov(x + dx, y, z + dz, "plank")
                p.ov(x + dx, y + 1, z + dz, "post")
            else:
                p.ov(x + dx, y, z + dz, "plank")
    p.ov(x, y + 1, z, "post")
    p.ov(x, y + 2, z, "wool_w")
    p.ov(x + 1, y + 3, z, colour)


def crane(p, plan, x, z, pad):
    for dx in (-1, 1):
        for dz in (-1, 1):
            for y in range(pad + 1, pad + 4):
                p.put(x + dx, y, z + dz, "post")
    p.fill(x - 1, pad + 4, z - 1, x + 1, pad + 4, z + 1, "plank")
    for i in range(1, 5):
        p.put(x + 1, pad + 5, z + i, "postx")
    p.put(x + 1, pad + 4, z + 5, "lantern")


# ---------------------------------------------------------------- furniture


def lamp_post(p, plan, x, z):
    if (x, z) not in plan.land or (x, z) in plan.claim:
        return
    h = plan.hd[(x, z)]
    p.ov(x, h + 1, z, "post")
    p.ov(x, h + 2, z, "post")
    p.ov(x, h + 3, z, "lantern")


def bench(p, plan, x, z, along="x"):
    if (x, z) not in plan.land:
        return
    h = plan.hd[(x, z)]
    if along == "x":
        for dx in (-1, 0, 1):
            p.ov(x + dx, h + 1, z, "kerb" if dx == 0 else "planko")
    else:
        for dz in (-1, 0, 1):
            p.ov(x, h + 1, z + dz, "kerb" if dz == 0 else "planko")


def stall(p, plan, x, z, roof="wool_r"):
    if not all((x + dx, z + dz) in plan.land for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
        return
    h = plan.hd[(x, z)]
    for dx in (-1, 1):
        for dz in (-1, 1):
            p.ov(x + dx, h + 1, z + dz, "fence")
            p.ov(x + dx, h + 2, z + dz, "fence")
    p.fill(x - 1, h + 3, z - 1, x + 1, h + 3, z + 1, roof)
    p.ov(x, h + 3, z, "kerb")
    for dx in (-1, 0, 1):
        p.ov(x + dx, h + 1, z + 1, "planko")
    p.ov(x - 1, h + 2, z + 1, "crate")
    p.ov(x + 1, h + 2, z + 1, "hay")


def planter(p, plan, x, z):
    if ((x, z) not in plan.land or (x, z) in plan.claim
            or (x + 1, z) not in plan.land or (x + 1, z) in plan.claim):
        return
    h = plan.hd[(x, z)] if (x, z) in plan.land else plan.hd[(x + 1, z)]
    p.ov(x, h + 1, z, "fence")
    p.ov(x + 1, h + 1, z, "fence")
    p.ov(x, h + 2, z, "flowerpot")
    p.ov(x + 1, h + 2, z, "flowerpot2")


# ---------------------------------------------------------------- assembly


HOUSE_ZONES = [
    (48, 42, 140, 52),       # north of the market square
    (24, 66, 72, 106),       # west of the square, down to the harbour
    (126, 88, 140, 106),     # east of the square
    (92, 114, 118, 134),     # south-east of the harbour street
    (48, 114, 88, 134),      # south, west half
    (80, 18, 100, 30),       # the north lobe
    (126, 20, 138, 32),
    (130, 44, 158, 56),
]


def design():
    RNG.seed(20261009)
    p = Painter()
    plan = Plan()
    build_terrain(p, plan)

    # the rail viaduct above the town, reproduced verbatim
    for c, state in existing_to_keep().items():
        p.redo(c[0], c[1], c[2], state)

    # ---- the market square, on the player's own plaza -------------------
    plan.claim_rect(76, 52, 120, 82, "square")
    sq = plan.level(76, 52, 120, 82)
    build_terrain_rect(p, plan, 76, 52, 120, 82)
    print("   square      level dy", sq)
    pave_rect(p, plan, 76, 52, 120, 82, "pave", kerb=True)
    for x in range(78, 119):
        for z in range(54, 81):
            if (x, z) in plan.land and (x + z) % 7 == 0:
                p.ov(x, plan.hd[(x, z)], z, "pave2")
    # the fountain at the square's heart
    fx, fz = 98, 64
    if (fx, fz) in plan.land:
        h = plan.hd[(fx, fz)]
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                p.ov(fx + dx, h, fz + dz,
                     "pave" if max(abs(dx), abs(dz)) == 2 else "water")
        p.ov(fx, h + 1, fz, "pave")
        p.ov(fx, h + 2, fz, "sealant")
        p.ov(fx, h + 3, fz, "glow")
    for (sx, sz) in ((84, 58), (92, 78), (112, 58), (108, 78), (84, 78), (116, 66)):
        stall(p, plan, sx, sz)
    for (bx, bz, along) in ((96, 53, "x"), (96, 81, "x"), (78, 66, "z"), (118, 66, "z")):
        bench(p, plan, bx, bz, along)
    mt = megatorch()
    if mt:
        p.redo(mt[0], sq + 1, mt[1], mt[2])
        print("   megatorch    kept, raised to world y", Y0 + sq + 1)

    # ---- reserve the civic sites before the roads take the ground --------
    civic = []
    for (label, w, d, cx, cz, mp) in (("townhall", 29, 17, 98, 98, 7),
                                      ("inn", 19, 19, 142, 72, 9),
                                      ("warehouse", 23, 17, 32, 94, 9),
                                      ("chapel", 21, 13, 132, 122, 9)):
        s = plan.find_site(w, d, cx, cz, max_pad=mp)
        if s is None:
            plan.overlap.append((("NO-SITE", label), label, "specials"))
            print("   " + label.ljust(12), "NO SITE")
        else:
            plan.claim_rect(*s, label)
            civic.append((label, s))
    for (label, size, cands) in (("lighthouse", 13,
                                  ((74, 18), (74, 30), (110, 18), (56, 20))),
                                 ("windmill", 17,
                                  ((150, 126), (124, 134), (152, 98), (118, 122),
                                   (60, 120)))):
        s = None
        for (ax, az) in cands:
            s = plan.find_site(size, size, ax, az)
            if s:
                break
        if s is None:
            plan.overlap.append((("NO-SITE", label), label, "specials"))
            print("   " + label.ljust(12), "NO SITE")
        else:
            plan.claim_rect(*s, label)
            civic.append((label, s))

    # ---- roads ----------------------------------------------------------
    roads = [
        (92, 26, 96, 134),        # main street, north to south
        (24, 60, 152, 63),        # market street, west to east
        (24, 74, 152, 77),        # square-side street, west to east
        (24, 108, 152, 111),      # harbour street, west to east
        (48, 36, 146, 39),        # north row
        (48, 118, 152, 121),      # south street
        (96, 136, 154, 139),      # south row
        (20, 60, 22, 110),        # quay lane
        (62, 16, 64, 28),         # lighthouse lane, north to south
        (62, 26, 96, 28),         # lighthouse lane, east to west
        (92, 10, 94, 30),         # north lane
        (114, 60, 116, 106),      # square-side lane, north to south
        (130, 88, 132, 138),      # east lane
        (56, 40, 58, 106),        # west lane
        (108, 110, 110, 142),     # south lane
        (24, 88, 152, 91),        # mid-island street
    ]
    for r in roads:
        road(p, plan, *r)
    steps(p, plan, 20, 36, 154, 142)

    # ---- build the civic buildings now that the streets are cut ---------
    for (label, site) in civic:
        if label == "townhall":
            hall(p, plan, *site)
        elif label == "inn":
            house(p, plan, *site, storeys=3, style=1, shop=True)
        elif label == "warehouse":
            warehouse(p, plan, *site)
        elif label == "chapel":
            chapel(p, plan, *site)
        else:
            pad0 = flatten(p, plan, site[0] + 2, site[1] + 2,
                           site[2] - 2, site[3] - 2, "grass")
            (lighthouse if label == "lighthouse" else windmill)(
                p, plan, (site[0] + site[2]) // 2, (site[1] + site[3]) // 2, pad0)
        print("   " + label.ljust(12), site, "pad dy", plan.pad(*site))

    # ---- houses ---------------------------------------------------------
    def all_sites(w, d):
        low = [[1 if plan.hd.get((x, z), GROUND_DY) <= 9 else 0 for z in range(L)]
               for x in range(W)]
        near = [[0] * L for _ in range(W)]
        for (rx, rz) in plan.roads:                  # dilate the roads by 3
            for x in range(rx - 3, rx + 4):
                for z in range(rz - 3, rz + 4):
                    if 0 <= x < W and 0 <= z < L:
                        near[x][z] = 1
        F = [[0] * (L + 1) for _ in range(W + 1)]
        N = [[0] * (L + 1) for _ in range(W + 1)]
        for x in range(W):
            fr, fn, nr, nn = F[x], F[x + 1], N[x], N[x + 1]
            for z in range(L):
                fn[z + 1] = (fr[z + 1] + fn[z] - fr[z]
                             + (1 if (x, z) in plan.land and (x, z) not in plan.claim
                                and low[x][z] else 0))
                nn[z + 1] = nr[z + 1] + nn[z] - nr[z] + near[x][z]

        def rsum(T, a, b, c2, d2):
            return T[c2 + 1][d2 + 1] - T[a][d2 + 1] - T[c2 + 1][b] + T[a][b]

        out = []
        for x0 in range(0, W - w + 1):
            for z0 in range(0, L - d + 1):
                x1, z1 = x0 + w - 1, z0 + d - 1
                if rsum(F, x0, z0, x1, z1) != w * d:
                    continue
                if rsum(N, x0, z0, x1, z1) == 0:
                    continue
                out.append((x0, z0, x1, z1))
        out.sort(key=lambda s: ((s[0] + s[2]) / 2.0 - 98) ** 2
                 + ((s[1] + s[3]) / 2.0 - 66) ** 2)
        return out

    total = 0
    for (w, d, cap, tag) in ((13, 11, 40, "house"), (9, 7, 70, "cottage")):
        n = 0
        _sites = all_sites(w, d)
        print("     sites", tag, len(_sites), "first", _sites[:3])
        for site in _sites:
            if n >= cap:
                break
            x0, z0, x1, z1 = site
            if not all((x, z) in plan.land and (x, z) not in plan.claim
                       for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)):
                continue
            house(p, plan, x0, z0, x1, z1, style=RNG.randrange(4),
                  shop=(RNG.random() < 0.16))
            plan.claim_rect(x0, z0, x1, z1, f"{tag}{n}", buffer=0)
            n += 1
        print("   " + tag.ljust(12), n)
        total += n
    print("   houses      ", total)

    # ---- harbour: everything is measured off the west shore --------------
    def west_edge(z):
        for x in range(W):
            if (x, z) in plan.land:
                return x
        return None

    for (za, zb) in ((70, 74), (90, 94), (116, 120)):
        edge = None
        for z in range(za, zb + 1):
            e = west_edge(z)
            if e is not None:
                edge = e if edge is None else min(edge, e)
        if edge is not None and edge > 6:
            pier(p, plan, max(1, edge - 9), za, edge - 1, zb)
            print("   pier        z", za, "->", zb, "shore x", edge)
    for (zz, col) in ((64, "wool_r"), (80, "wool_b"), (100, "wool_r"), (110, "wool_w")):
        e = west_edge(zz)
        if e is not None and e >= 6:
            boat(p, e - 3, GROUND_DY, zz, col)
    for (cx, cz) in ((24, 66), (26, 64), (22, 70), (30, 62)):
        if all((cx + dx, cz + dz) in plan.land and (cx + dx, cz + dz) not in plan.claim
               for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
            crane(p, plan, cx, cz, plan.pad(cx - 1, cz - 1, cx + 1, cz + 1))
            break
    for (cx, cz) in ((24, 68), (24, 70), (25, 76), (24, 78), (32, 88), (33, 90),
                     (24, 96), (26, 58), (30, 56), (22, 84)):
        if (cx, cz) in plan.land and (cx, cz) not in plan.claim:
            p.ov(cx, plan.hd[(cx, cz)] + 1, cz, "crate")

    # ---- street furniture, greenery ------------------------------------
    for (x0, z0, x1, z1) in roads:
        for t in range(x0, x1 + 1, 9):
            lamp_post(p, plan, t, z0 - 1)
        for t in range(z0, z1 + 1, 9):
            lamp_post(p, plan, x0 - 1, t)
    for (bx, bz, along) in ((96, 52, "z"), (96, 80, "z"), (76, 60, "x"), (120, 72, "x")):
        bench(p, plan, bx, bz, along)
    planters = 0
    for x in range(16, 168, 6):
        for z in range(8, 152, 6):
            if planters > 26:
                break
            if (x, z) in plan.land and (x, z) not in plan.claim and plan.hd[(x, z)] <= 5:
                if RNG.random() < 0.25:
                    planter(p, plan, x, z)
                    planters += 1
    trees = 0
    for x in range(12, 170, 3):
        for z in range(5, 153, 3):
            if trees > 150:
                break
            if (x, z) in plan.land and (x, z) not in plan.claim and plan.hd[(x, z)] >= 5:
                if RNG.random() < 0.30:
                    tree(p, x, plan.hd[(x, z)] + 1, z,
                         RNG.choice(["oak", "spruce", "birch", "dark"]), RNG.randint(4, 6))
                    trees += 1
    print("   trees       ", trees)
    # kitchen gardens in the open ground
    farms = 0
    plots = [(fx, fz) for fz in range(6, L - 8, 7) for fx in range(6, W - 10, 9)]
    RNG.shuffle(plots)
    for (fx, fz) in plots:
        if farms >= 10:
            break
        if plan.on_land(fx - 1, fz - 1, fx + 8, fz + 6) and not any(
                (x, z) in plan.claim for x in range(fx - 1, fx + 9)
                for z in range(fz - 1, fz + 7)):
            h = plan.pad(fx, fz, fx + 7, fz + 5)
            for x in range(fx, fx + 8):
                for z in range(fz, fz + 6):
                    p.ov(x, h, z, "farmland")
                    p.ov(x, h + 1, z, "wheat")
            for x in range(fx - 1, fx + 9):
                p.ov(x, h + 1, fz - 1, "fenceo")
                p.ov(x, h + 1, fz + 6, "fenceo")
            for z in range(fz - 1, fz + 7):
                p.ov(fx - 1, h + 1, z, "fenceo")
                p.ov(fx + 8, h + 1, z, "fenceo")
            plan.claim_rect(fx, fz, fx + 8, fz + 6, f"farm{farms}")
            farms += 1
    print("   gardens     ", farms)
    # meadow flowers
    flowers = 0
    for x in range(10, 170, 2):
        for z in range(6, 152, 2):
            if flowers > 260:
                break
            if (x, z) in plan.land and (x, z) not in plan.claim and plan.hd[(x, z)] >= 5 \
                    and RNG.random() < 0.05:
                p.ov(x, plan.hd[(x, z)] + 1, z,
                     RNG.choice(["minecraft:dandelion", "minecraft:poppy",
                                 "minecraft:cornflower", "minecraft:azure_bluet",
                                 "minecraft:oxeye_daisy"]))
                flowers += 1
    print("   flowers     ", flowers)
    # a hedge along the seaward edge of the square
    for x in range(76, 121):
        if (x, 51) in plan.land and (x, 51) not in plan.claim:
            p.ov(x, plan.hd[(x, 51)] + 1, 51, "fence")
    return p, plan


# ---------------------------------------------------------------- checks


def self_check(p, plan):
    bad = list(plan.overlap)
    out = []
    for c, prev, new in p.clash:
        if c[1] > TOPDY:          # the copied viaduct is allowed to sit anywhere
            continue
        out.append((c, prev, new))
    for (x, y, z), role in p.core.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append((("outside", x, y, z), role, "volume"))
    for (x, y, z), role in p.over.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append((("outside", x, y, z), role, "volume"))
    kept = set(existing_to_keep())
    for c, role in p.core.items():           # nothing of ours may reach the viaduct
        if c[1] > TOPDY and c not in kept:
            bad.append((c, role, "above TOPDY"))
    for c, role in p.over.items():
        if c[1] > TOPDY:
            bad.append((c, role, "above TOPDY"))
    return bad, out


_BUILD = {}


def build():
    """The shipped design (built once per process; design() reseeds the RNG)."""
    if "p" not in _BUILD:
        _BUILD["p"], _BUILD["plan"] = design()
    return _BUILD["p"].b


def main() -> int:
    p, plan = design()
    bad, clash = self_check(p, plan)
    print(f"blocks: {len(p.b.blocks)}   core: {len(p.core)}   overlays: {len(p.over)}")
    print(f"land columns: {len(plan.land)}   claimed: {len(plan.claim)}   roads: {len(plan.roads)}")
    if bad or clash:
        print("SELF-CHECK FAILED")
        for b in bad[:30]:
            print("  overlap:", b)
        for b in clash[:30]:
            print("  clobber:", b)
        return 1
    print("self-check: clean")
    kinds = collections.Counter(n.split("[")[0] for n in p.b.blocks.values())
    print("  by block (top 20):")
    for n, k in kinds.most_common(20):
        print(f"    {k:6d}  {n}")
    print(f"paste anchor: stand at world {ORG_WORLD} and //paste")
    sp = schemgen.save(p.b, NAME, origin_at=ORIGIN, volume=VOLUME, mc_version="1.20.1",
                       metadata={"Source": "Cape Haven, island town at 700/4044"})
    npth = schemgen.save_structure(p.b, NAME, origin_at=ORIGIN, volume=VOLUME)
    print(f"  .schem {sp}")
    print(f"  .nbt   {npth}")
    return 0


def save_schematic(b=None, directory=schemgen.DEFAULT_SCHEMATIC_DIR,
                   name=NAME, mc_version="1.20.1"):
    build_ = b if b is not None else build()
    return schemgen.save(build_, name, directory=directory, origin_at=ORIGIN,
                         volume=VOLUME, mc_version=mc_version,
                         metadata={"Source": "Cape Haven, island town at 700/4044"})


def save_nbt(b=None, directory=schemgen.DEFAULT_STRUCTURE_DIR,
             name=NAME, include_air=False):
    build_ = b if b is not None else build()
    return schemgen.save_structure(build_, name, directory=directory, origin_at=ORIGIN,
                                   include_air=include_air, volume=VOLUME)


if __name__ == "__main__":
    raise SystemExit(main())
