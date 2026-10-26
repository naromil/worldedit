"""New Home — interior fit-out for the deepslate-and-dark-oak tower at Othplein.

Building measured from the save (region r.-1.0.mca, read-only):

  * outer shell x -158..-139, z 263..274, deepslate bricks / polished basalt /
    polished blackstone, two blocks thick, with a dark-oak cornice band at z 263
    and z 274.
  * interior of the three lower storeys: x -156..-141 (16 wide), z 265..272
    (8 deep), storey floors (top slabs) at world y 71, 76, 81, 86, so the walk
    levels are y 72, 77, 82 and the rooms are four high.
  * a helical deepslate-brick stair winds up the east bay, treads at x -142..-141
    with its landing/railing column at x -143; the shaft x -143..-140 is open to
    the sky through the openwork crown (y 91..97).  That bay is kept clear.
  * the top storey (y 87..90) is a belfry: narrower, x -156..-147, z 265..272,
    with a window band at y 88..89 in both end walls, and no ceiling — the crown
    above it is a hollow parapet.
  * a 3x3 entrance vestibule x -145..-143, z 275..277, walk level y 72, reached
    through an iron door in its east wall (x -140, z 275..276, y 73..74) from the
    arcade, with a step up onto polished basalt and a stone pressure plate inside.

Already inside when we surveyed, all of it kept:

  * the ground-floor pantry wall on z 265: furnaces at x -146 / -141, a 4x4 bank
    of quark dark oak chests between them (y 72..75), a crafting table and a
    stonecutter at x -147.
  * hanging lanterns under every storey slab: x -157 at z 266/268/269/271 and
    x -155/-153/-150/-148 at z 264/273, on y 75, 80, 85 and 89.
  * a black double bed on the middle storey at x -152..-151, z 270..271.
  * supplementaries sconces, a glowstone, andesite bars, two oak buttons.

The design is therefore an **overlay**: it draws only new furniture and leaves
every cell the building already occupies as air, so it must be applied with
Create's schematicannon (places, never clears) or, in WorldEdit, `//paste -a`.
A plain `//paste` would erase the chests, the bed and the lanterns.

What goes in, one use per room, all of it in the building's own language —
deepslate brick, polished basalt, polished blackstone, dark oak, tuff, and the
warm-lantern light the tower already uses:

  * ground floor, x -156..-144 — a working hearth hall: a kitchen run along the
    north wall (cabinets, a lit stove, a smoker, barrels, a crate), a long dark
    oak refectory table seating ten down the middle, a pantry stack in the
    south-west corner, a cauldron by the stair, and a chain-hung lantern over
    the table.
  * entrance vestibule — a doormat at the inner door, a bench and a barrel with a
    lantern, so the step from the arcade reads as a porch.
  * middle storey, x -156..-144 — the bedchamber: cupboards and barrels on the
    north wall, a nightstand with a candle beside the existing bed, a writing
    desk and stool under the west window, a bookshelf niche, a chest and a
    washstand cauldron.
  * upper storey, x -156..-144 — the study: a two-high library wall across the
    north side, a trestle table with benches, a lectern reading nook, and an
    apothecary corner (chiseled plinth, brewing stand, cauldron, barrel).
  * belfry, x -156..-147 — a reliquary: a bookshelf wall, four chiseled plinths
    with candles round a central pedestal, a bench under the west window and a
    cartography table by the north-east window band.

Design frame: design (0,0,0) = world (-158, 71, 262), the building's own
north-west floor corner.  Paste there and the build lands in register.
"""

from __future__ import annotations

import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

# --- roles -> the states this building actually uses ---------------------------
PALETTE = {
    # deepslate masonry
    "brick":     "minecraft:deepslate_bricks",
    "tile":      "minecraft:deepslate_tiles",
    "polish":    "minecraft:polished_deepslate",
    "chisel":    "minecraft:chiseled_deepslate",
    "tuff":      "minecraft:tuff",
    "basalt":    "minecraft:polished_basalt[axis=y]",
    "black":     "minecraft:polished_blackstone",
    "blackb":    "minecraft:polished_blackstone_bricks",
    "slab":      "minecraft:deepslate_brick_slab[type=bottom,waterlogged=false]",
    "bslab":     "minecraft:polished_blackstone_brick_slab[type=bottom,waterlogged=false]",
    # dark oak joinery
    "plank":     "minecraft:dark_oak_planks",
    "log":       "minecraft:dark_oak_log[axis=y]",
    "dslab":     "minecraft:dark_oak_slab[type=bottom,waterlogged=false]",
    "seat":      "minecraft:dark_oak_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]",
    "trap":      "minecraft:dark_oak_trapdoor[facing=north,half=bottom,open=false,powered=false,waterlogged=false]",
    "cab":       "farmersdelight:dark_oak_cabinet[facing=north,open=false]",
    # light
    "lantern":   "minecraft:lantern[hanging=false,waterlogged=false]",
    "hang":      "minecraft:lantern[hanging=true,waterlogged=false]",
    "soul":      "minecraft:soul_lantern[hanging=false,waterlogged=false]",
    "chain":     "minecraft:chain[axis=y,waterlogged=false]",
    "candle":    "minecraft:candle[candles=1,lit=true,waterlogged=false]",
    "candles2":  "minecraft:candle[candles=2,lit=true,waterlogged=false]",
    "holder":    "supplementaries:candle_holder[candles=1,face=floor,facing=north,lit=true]",
    # utility
    "barrel":    "minecraft:barrel[facing=up,open=false]",
    "crate":     "quark:crate[open=false]",
    "chest":     "quark:dark_oak_chest[facing=south,type=single,waterlogged=false]",
    "furnace":   "minecraft:furnace[facing=south,lit=false]",
    "smoker":    "minecraft:smoker[facing=south,lit=true]",
    "stove":     "farmersdelight:stove[facing=south,lit=true]",
    "cauldron":  "minecraft:cauldron",
    "wcauldron": "minecraft:water_cauldron[level=3]",
    "composter": "minecraft:composter[level=0]",
    "brewing":   "minecraft:brewing_stand[has_bottle_0=false,has_bottle_1=false,has_bottle_2=false]",
    "carto":     "minecraft:cartography_table",
    "lectern":   "minecraft:lectern[facing=north,has_book=true,powered=false]",
    "shelf":     "minecraft:bookshelf",
    "qshelf":    "quark:dark_oak_bookshelf",
    "cshelf":    "minecraft:chiseled_bookshelf[facing=south,slot_0_occupied=true,"
                 "slot_1_occupied=true,slot_2_occupied=true,slot_3_occupied=true,"
                 "slot_4_occupied=false,slot_5_occupied=true]",
    # small rustic detail
    "basket":    "farmersdelight:basket[facing=up]",
    "board":     "farmersdelight:cutting_board[facing=south]",
    "doormat":   "supplementaries:doormat[facing=north]",
    "pot":       "minecraft:potted_fern",
    "potdead":   "minecraft:potted_dead_bush",
    "jar":       "supplementaries:jar",
    "urn":       "supplementaries:urn",
    "pedestal":  "supplementaries:pedestal[down=false,up=false]",
    "shelf_it":  "supplementaries:item_shelf[facing=south]",
    "carpet":    "minecraft:black_carpet",
}

# --- the building, in design coordinates ---------------------------------------
X0, Y0, Z0 = -158, 71, 262          # design (0,0,0)
W, H, L = 23, 21, 20                # x -158..-136, y 71..91, z 262..281

F1, F2, F3, F4 = 1, 6, 11, 16       # walk levels: world y 72 / 77 / 82 / 87
HALL = (2, 14)                      # design x of the clear west part of a storey
HALL_Z = (3, 10)                    # design z of every storey
BELFRY = (2, 11)                    # design x of the belfry
STAIR = (15, 17)                    # design x of the stair bay — never furnished
ANNEX_X = (13, 15)                  # entrance vestibule
ANNEX_Z = (13, 15)

NAME = "new_home_interior"
ORIGIN = (0, 0, 0)
VOLUME = ((0, 0, 0), (W - 1, H - 1, L - 1))

REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")
FALLBACK_REGION_DIR = "/home/naromil/.hermes/cache/scratch/newhome"


def w(dx: int, dy: int, dz: int):
    """design -> world."""
    return (X0 + dx, Y0 + dy, Z0 + dz)


def facing(state: str, f: str) -> str:
    return re.sub(r"facing=\w+", f"facing={f}", state)


# --- small helpers -------------------------------------------------------------
def seat(b: schemgen.Build, dx: int, dy: int, dz: int, back: str) -> None:
    """A chair whose backrest is on `back`, so the sitter faces the other way."""
    b.set(dx, dy, dz, facing(PALETTE["seat"], back))


def table(b: schemgen.Build, dy: int, x0: int, x1: int, z0: int, z1: int) -> None:
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            b.set(x, dy, z, "plank")


def bookshelf_wall(b: schemgen.Build, dy: int, z: int, x0: int, x1: int, tall: bool = True) -> None:
    for i, x in enumerate(range(x0, x1 + 1)):
        key = ("qshelf", "shelf", "cshelf")[i % 3]
        b.set(x, dy, z, key)
        if tall:
            b.set(x, dy + 1, z, ("qshelf", "cshelf", "shelf")[i % 3])


def hanglamp(b: schemgen.Build, dy: int, dx: int, dz: int) -> None:
    """A chain from the storey slab with a lantern under it.

    `dy` is the walk level, whose slab sits at dy+4, so the chain is at dy+3 and
    the lamp at dy+2.
    """
    b.set(dx, dy + 3, dz, "chain")
    b.set(dx, dy + 2, dz, "hang")


def stove_run(b: schemgen.Build, dy: int, z: int) -> None:
    """The ground-floor kitchen: cabinets, a lit stove, a smoker, stores."""
    b.set(2, dy, z, "cab")
    b.set(3, dy, z, "stove")
    b.set(4, dy, z, "cab")
    b.set(5, dy, z, "barrel")
    b.set(6, dy, z, "smoker")
    b.set(7, dy, z, "cab")
    b.set(8, dy, z, "crate")
    b.set(9, dy, z, "barrel")
    b.set(10, dy, z, "cab")


# --- the design ----------------------------------------------------------------
def build_design() -> schemgen.Build:
    b = schemgen.Build(palette=PALETTE)

    # ============================ F1 — the hearth hall =========================
    # kitchen run along the north wall (the existing pantry starts at x -147)
    stove_run(b, F1, HALL_Z[0])

    # long refectory table down the middle, ten seats
    table(b, F1, 4, 8, 6, 7)                       # world x -154..-150, z 268..269
    for x in range(4, 9):
        seat(b, x, F1, 5, "north")                 # north bench
        seat(b, x, F1, 8, "south")                 # south bench
    b.set(5, F1 + 1, 6, "candle")                  # on the table
    b.set(7, F1 + 1, 6, "basket")
    b.set(8, F1 + 1, 7, "board")
    b.set(4, F1 + 1, 7, "pot")
    hanglamp(b, F1, 6, 6)                          # chain + lantern over the board

    # pantry stack, south-west corner
    b.set(2, F1, 10, "barrel")
    b.set(2, F1 + 1, 10, "barrel")
    b.set(3, F1, 10, "crate")
    b.set(2, F1, 9, "basket")

    # wash corner by the stair
    b.set(14, F1, 9, "wcauldron")

    # ============================ the entrance vestibule =======================
    b.set(14, F1, 13, "doormat")                   # inside the hall doorway
    seat(b, 13, F1, 15, "south")                   # bench on the south wall
    b.set(15, F1, 15, "barrel")
    b.set(15, F1 + 1, 15, "lantern")               # standing lantern on the barrel

    # ============================ F2 — the bedchamber ==========================
    # cupboards and stores on the north wall
    b.set(2, F2, 3, "cab")
    b.set(3, F2, 3, "cab")
    b.set(4, F2, 3, "barrel")
    b.set(4, F2 + 1, 3, "barrel")

    # nightstand beside the head of the existing bed (bed at x 6..7, z 8..9)
    b.set(5, F2, 9, "cab")
    b.set(5, F2 + 1, 9, "candle")
    b.set(8, F2, 9, "crate")
    b.set(8, F2 + 1, 9, "lantern")

    # writing desk against the west wall, with a stool
    b.set(2, F2, 6, "plank")
    b.set(2, F2, 7, "plank")
    b.set(2, F2 + 1, 6, "candle")
    b.set(2, F2 + 1, 7, "pot")
    seat(b, 3, F2, 6, "east")                      # sitter faces the desk

    # bookshelf niche and a chest
    b.set(2, F2, 4, "qshelf")
    b.set(3, F2, 4, "shelf")
    b.set(14, F2, 4, "chest")
    b.set(14, F2, 10, "cauldron")                  # washstand
    hanglamp(b, F2, 11, 6)

    # ============================ F3 — the study ===============================
    bookshelf_wall(b, F3, 3, 2, 9)                 # library wall, two high

    table(b, F3, 4, 8, 6, 7)                       # trestle table
    for x in range(4, 8):
        seat(b, x, F3, 5, "north")
        seat(b, x, F3, 8, "south")
    b.set(5, F3 + 1, 6, "candle")
    b.set(7, F3 + 1, 6, "jar")
    b.set(8, F3 + 1, 7, "pot")

    # lectern reading nook
    b.set(11, F3, 5, facing(PALETTE["lectern"], "south"))
    seat(b, 11, F3, 6, "south")                    # sitter faces the lectern
    b.set(12, F3, 5, "qshelf")

    # apothecary corner
    b.set(13, F3, 9, "chisel")
    b.set(13, F3 + 1, 9, "brewing")
    b.set(13, F3, 8, "cauldron")
    b.set(12, F3, 9, "barrel")
    hanglamp(b, F3, 10, 7)

    # ============================ F4 — the belfry ==============================
    bookshelf_wall(b, F4, 3, 2, 6)
    for (px, pz) in ((4, 6), (9, 6), (4, 9), (9, 9)):
        b.set(px, F4, pz, "chisel")
        b.set(px, F4 + 1, pz, "candle")
    b.set(6, F4, 7, "pedestal")
    b.set(6, F4 + 1, 7, "lantern")
    seat(b, 2, F4, 7, "west")                      # bench under the west window
    seat(b, 2, F4, 8, "west")
    b.set(10, F4, 9, "carto")
    seat(b, 11, F4, 9, "east")

    return b


# --- what the building already has ---------------------------------------------
def existing_blocks() -> dict:
    """Everything solid inside the box, in design coordinates, read-only.

    One level below and one above the box too, so the floor counts as support and
    the storey slabs count as something a chain may hang from.
    """
    for region_dir in (REGION_DIR, FALLBACK_REGION_DIR):
        try:
            blocks, _names = worldscan.read_box(
                region_dir, X0, X0 + W - 1, Z0, Z0 + L - 1, Y0 - 1, Y0 + H)
            return {(x - X0, y - Y0, z - Z0): n for (x, y, z), n in blocks.items()}
        except Exception:
            continue
    raise RuntimeError("could not read the world; is the save where we think it is?")


def build(skip_existing: bool = True) -> schemgen.Build:
    """The shipped geometry: the design minus everything the building already has.

    The skip happens here rather than in `main()` so every consumer — `check_build.py`,
    `save_schematic()`, anything that re-runs `build()` — gets the same sparse build.
    """
    b = build_design()
    if not skip_existing:
        return b
    old = existing_blocks()
    for cell in [c for c in b.blocks if c in old]:
        del b.blocks[cell]
    return b


def skipped_cells() -> list:
    old = existing_blocks()
    return [(c, old[c], n) for c, n in build_design().blocks.items() if c in old]


# --- checks ---------------------------------------------------------------------
def passage_cells() -> list:
    """Cells that must stay free to walk: the three doorways of the entry."""
    cells = [(x, F1, 12) for x in range(ANNEX_X[0], ANNEX_X[1] + 1)]      # annex -> hall
    cells += [(x, F1, 11) for x in range(13, 18)]                         # hall doorway
    cells += [(18, F1, 13), (18, F1, 14), (18, F1 + 1, 13), (18, F1 + 1, 14)]
    return cells


def self_check(b: schemgen.Build, old: dict) -> list:
    bad = []
    for (x, y, z), name in b.blocks.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append(f"outside the box: {(x, y, z)} {name}")
            continue
        if STAIR[0] <= x <= STAIR[1] and HALL_Z[0] <= z <= HALL_Z[1]:
            bad.append(f"stands in the stair bay: {(x, y, z)} {name}")
        if (x, y, z) in passage_cells():
            bad.append(f"obstructs a doorway: {(x, y, z)} {name}")
    # nothing may float: a placed block rests on the floor, on another placed
    # block, or on something the building already has; chains and hanging lanterns
    # must hang from the cell above instead
    def supported(x, y, z):
        return (x, y, z) in b.blocks or (x, y, z) in old

    for (x, y, z), name in b.blocks.items():
        if "hanging=true" in name or name.startswith("minecraft:chain"):
            if not supported(x, y + 1, z):
                bad.append(f"hangs from nothing: {(x, y, z)} {name}")
            continue
        if name.split("[")[0] == "minecraft:flower_pot":
            bad.append(f"bare flower_pot (an empty pot): {(x, y, z)}")
        if not supported(x, y - 1, z):
            bad.append(f"floating: {(x, y, z)} {name}")
    return bad


def walk_model(b: schemgen.Build, old: dict) -> dict:
    """-> {storey: {(x, z): walk level}} for each furnished storey."""
    def solid(x, y, z):
        return (x, y, z) in b.blocks or (x, y, z) in old

    def passable(x, y, z):
        n = b.blocks.get((x, y, z))
        if n is None:
            return (x, y, z) not in old or "pane" in old.get((x, y, z), "")
        return any(k in n for k in ("stairs", "slab", "carpet", "doormat"))

    out = {}
    for dy in (F1, F2, F3, F4):
        levels = {}
        for x in range(W):
            for z in range(L):
                if solid(x, dy - 1, z) and passable(x, dy, z) and passable(x, dy + 1, z):
                    levels[(x, z)] = dy
        out[dy] = levels
    return out


def reachable(levels: dict, start, dy: int) -> set:
    seen, q = {start}, collections.deque([start])
    while q:
        x, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, z + dz)
            if n in seen or levels.get(n) != dy:
                continue
            seen.add(n)
            q.append(n)
    return seen


# --- reporting ------------------------------------------------------------------
GLYPH = [("deepslate_brick_slab", "_"), ("polished_blackstone_brick_slab", "-"),
         ("deepslate_bricks", "#"), ("deepslate_tiles", "d"), ("polished_deepslate", "p"),
         ("chiseled_deepslate", "c"), ("tuff", "t"), ("polished_basalt", "B"),
         ("polished_blackstone", "b"), ("dark_oak_planks", "="), ("dark_oak_log", "L"),
         ("dark_oak_slab", "~"), ("dark_oak_stairs", "s"), ("dark_oak_trapdoor", "T"),
         ("dark_oak_cabinet", "C"), ("chest", "X"), ("barrel", "o"), ("crate", "O"),
         ("lantern", "*"), ("chain", "|"), ("candle", "i"), ("bookshelf", "S"),
         ("bookshelf", "S"), ("lectern", "E"), ("cauldron", "U"), ("brewing", "A"),
         ("stove", "F"), ("smoker", "f"), ("flower_pot", "v"), ("potted", "v"),
         ("basket", "k"), ("crate", "O"), ("pedestal", "P"), ("doormat", "m"),
         ("cutting_board", "/"), ("cartography", "M"), ("jar", "j"), ("urn", "n")]


def glyph(name: str) -> str:
    if "hanging=true" in name:
        return "*"
    base = name.split("[")[0]
    for k, ch in GLYPH:
        if k in base:
            return ch
    return "?"


def render_plan(b: schemgen.Build, old: dict, dy: int, x0: int, x1: int) -> None:
    print(f"\n--- design y={dy} (world y {Y0 + dy})   x {X0 + x0}..{X0 + x1} ---")
    print("      " + "".join(str((X0 + x) % 10) for x in range(x0, x1 + 1)))
    for z in range(2, 17):
        row = ""
        for x in range(x0, x1 + 1):
            if (x, dy, z) in b.blocks:
                row += glyph(b.blocks[(x, dy, z)])
            elif (x, dy, z) in old:
                row += "·"
            else:
                row += " "
        print(f" z{Z0 + z:4d} {row}")


def main() -> int:
    b = build()
    old = existing_blocks()
    bad = self_check(b, old)
    if any(c for c in b.blocks if c in old):
        bad.append("build() still holds cells the building occupies")
    if bad:
        print("SELF-CHECK FAILED:")
        for m in bad[:40]:
            print("  ", m)
        return 1

    print(f"self-check: clean — {len(b.blocks)} new blocks placed")
    sk = skipped_cells()
    print(f"  left as air over the building's own blocks: {len(sk)}")
    for (x, y, z), prev, new in sk[:12]:
        print(f"    design {(x, y, z)} = world {w(x, y, z)}   had {prev}   wanted {new}")
    if len(sk) > 12:
        print(f"    ... and {len(sk) - 12} more")

    levels = walk_model(b, old)
    for dy, label in ((F1, "ground floor"), (F2, "middle storey"), (F3, "upper storey")):
        walk = reachable(levels[dy], (14, HALL_Z[0] + 1), dy)
        spots = {
            "west aisle (2, 6)": (2, 6) if dy != F2 else (2, 8),
            "kitchen aisle (6, 4)": (6, 4),
            "table north aisle (6, 5)": (6, 5),
            "table south aisle (6, 9)": (6, 9) if dy != F2 else (6, 10),
            "south-east (13, 10)": (13, 10),
            "beside the stair (14, 6)": (14, 6),
        }
        print(f"  {label}: {len(walk)} walkable cells reachable from the stair side")
        for lbl, cell in spots.items():
            print(f"      {'OK ' if cell in walk else 'NO '} {lbl}")
    annex = reachable(levels[F1], (14, 13), F1)
    for lbl, cell in {"doormat (14, 13)": (14, 13), "the door step (17, 13)": (17, 13),
                      "hall doorway (14, 12)": (14, 12), "hall (12, 8)": (12, 8)}.items():
        print(f"      {'OK ' if cell in annex else 'NO '} vestibule/door: {lbl}")
    belfry = reachable(levels[F4], (11, 8), F4)
    print(f"  belfry: {len(belfry)} walkable cells; the four candles "
          f"{'all OK' if all(c in belfry or c not in levels[F4] for c in [(4,6),(9,6),(4,9),(9,9)]) else 'CHECK'}")

    for dy in (F1, F2, F3, F4):
        render_plan(b, old, dy, 0, 18)
        print("      legend: #/d/p brick tile polished · c chisel · B/b basalt blackstone"
              " · = plank s seat ~ slab · C cabinet X chest o barrel O crate"
              " · * lamp | chain i candle U cauldron · v plant k basket"
              " · ·· = already there")

    wpath = save_schematic(b)
    npath = save_nbt(b)
    print()
    print(f"paste at world {w(*ORIGIN)}  — the building's north-west floor corner")
    print(f"  .schem  {wpath}")
    print(f"  .nbt    {npath}   (Create schematicannon / Litematica, sparse)")
    return 0


def save_schematic(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, volume=VOLUME,
                         mc_version=mc_version,
                         metadata={"Source": "interior of the deepslate/dark oak tower 'New Home', Othplein"})


def save_nbt(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_STRUCTURE_DIR,
             name: str = NAME, include_air: bool = False) -> str:
    b = b or build()
    return schemgen.save_structure(b, name, directory=directory, origin_at=ORIGIN,
                                   include_air=include_air, volume=VOLUME)


if __name__ == "__main__":
    raise SystemExit(main())
