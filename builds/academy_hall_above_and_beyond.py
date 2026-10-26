"""Academy, second floor: the interior of the 5-QC hall south of the library.

The building (sandstone and red sandstone) is an academy. The ground floor is
classrooms; the floor above holds the library hall (ab_library / the gallery in
ab_library_gallery) and, south of it, this room. It is the academy's upstairs
hub: the stairwell down to the classrooms, the library to the north and the bath
to the south all meet here.

A Quarterchunk Unit (QC) is a 9x9x9 room with a 7x7x7 interior. Measured from
the save, this room is exactly one QC tall (world y 118 floor .. y 126 ceiling,
so a 7-high interior) and 3 QC bays by 2 QC rows in plan:

    world x -118..-98 (design x 1..21) = 3 bays, piers at world x -112 / -104
    world z  329..343 (design z 16..30) = 2 rows, the dividing row at world z 336

Six QC cells, of which the north-west one holds the stairwell, so **five** are
open space. Filled here with the academy's upstairs furniture, one use per cell.

What goes in — one repeated motif per bay, mirrored about design x = 11, and
nothing standing within two cells of any opening:

  * M-N, x 8..14, z 1..7    — the landing inside the library's central doorway:
    two reading stands flanking it, floor lanterns, and lanterns hung from the
    bridge that crosses the ceiling overhead at design x 10..12;
  * M-S, x 8..14, z 9..15   — the washroom before the bath: the stone trough
    holding water, on the axis, with a lantern over it and a plant each side;
  * the three desk bays — W-S (x 1..6), E-S (x 16..21) and E-N (x 16..21) — each
    carry the same four-seat desk, set at the bay's own centre, so the room
    reads as a grid.

The stairwell bay W-N (x 1..6, z 1..7) is left completely empty, so the space
around the stair stays open.

Kept clear on purpose: the stairwell and its railings (design x 1..4, z 2..7),
the library doorway and both side arcades — the only walk-throughs at floor
level, since the south wall is solid there and its arches start one block up —
the two piers, the bridge over design x 10..12, the iron-trapdoor panels in the
ceiling (design y 6), and every wall/floor cell. No furniture stands within
three cells of any arcade, so the east passage out of the south-east bay (and
its twin on the west) stays open.

Sparse by construction: existing geometry is left as air, so the file must be
applied with Create's schematicannon (places only, never clears) or, in
WorldEdit, `//paste -a`. A plain `//paste` would clear the room first.

Design frame: design (0, 0, 0) = world (-119, 119, 328), the room's own
north-west corner.
"""

import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

# --- roles -> the states this room actually uses -------------------------------
PALETTE = {
    "table":   "minecraft:cut_sandstone",                      # the academy's desks
    "rim":     "minecraft:cut_red_sandstone",                  # the hall's accent stone
    "shelf":   "minecraft:bookshelf",
    "book":    "minecraft:chiseled_bookshelf[facing=north,slot_0_occupied=false,"
               "slot_1_occupied=false,slot_2_occupied=false,slot_3_occupied=false,"
               "slot_4_occupied=false,slot_5_occupied=false]",
    "cap":     "minecraft:smooth_stone_slab[type=top,waterlogged=false]",
    "seat":    "minecraft:red_sandstone_stairs[facing=north,half=bottom,"
               "shape=straight,waterlogged=false]",
    "lectern": "minecraft:lectern[facing=north,has_book=false,powered=false]",
    "lantern": "minecraft:lantern[hanging=false,waterlogged=false]",
    "hang":    "minecraft:lantern[hanging=true,waterlogged=false]",
    "chain":   "minecraft:chain[axis=y,waterlogged=false]",
    "water":   "minecraft:water[level=0]",
    "plant":   "minecraft:potted_fern",
    "cactus":  "minecraft:potted_cactus",
    "dead":    "minecraft:potted_dead_bush",
    "azalea":  "minecraft:potted_azalea_bush",
}

# --- the room, in design coordinates -------------------------------------------
# design (0,0,0) = world (-119, 119, 313).  Thus world = (X0+x, Y0+y, Z0+z).
W, H, L = 23, 7, 17
X0, Y0, Z0 = -119, 119, 328
REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")

WALK_Y = 0                  # world 119: the room's walking level (the floor is at world 118)
AXIS = (W - 1) // 2         # design x 11 = world -108: the room's centre line
CEIL_Y = H - 1              # design y 6 = world 125: the ceiling's trapdoor panels
WALL_N, WALL_S = 0, L - 1   # design z 0 / 16 = world 328 / 344: the two wall rows
MID_Z = (WALL_N + WALL_S) // 2            # design z 8 = world 336: the dividing row
DOOR_N = (10, 11, 12)   # the library doorway: the north wall's only walk-through at floor level
DOOR_S = ()             # the south wall is solid at floor level; its arches start one up
ARC_W = (9, 10, 11, 12, 13, 14, 15)   # the walk-through arcades in either side wall (x 0 / 22).
ARC_E = ARC_W                          # Their z 2..7 twins are windows over the stairwell: no
                                       # floor inside them, so nobody walks through those.
PIERS = ((7, MID_Z), (15, MID_Z))      # existing columns on the dividing row
STAIR_WELL_X = (1, 4)                  # the floor opening down to the classrooms
STAIR_WELL_Z = (2, 7)
BRIDGE_X = (10, 11, 12)                # the library's bridge crosses the ceiling here
BAYS = {"M-N": (8, 14, 1, 7), "E-N": (16, 21, 1, 7),
        "W-S": (1, 6, 9, 15), "M-S": (8, 14, 9, 15), "E-S": (16, 21, 9, 15)}
NAME = "ab_academy_hall"
ORIGIN = (0, 0, 0)
VOLUME = ((0, 0, 0), (W - 1, H - 1, L - 1))

# --- small helpers -------------------------------------------------------------
def facing(state: str, f: str) -> str:
    return re.sub(r"facing=\w+", f"facing={f}", state)


def table(b: schemgen.Build, cells) -> None:
    """A run of desk blocks (cut sandstone, the library's own table stone)."""
    for (x, z) in cells:
        b.set(x, WALK_Y, z, "table")


def seat(b: schemgen.Build, x: int, z: int, back: str) -> None:
    """A chair whose backrest is on `back` (so the sitter faces the other way)."""
    b.set(x, WALK_Y, z, facing(PALETTE["seat"], back))


def stand(b: schemgen.Build, x: int, y: int, z: int, front: str) -> None:
    """A reading stand; `front` is the side the reader stands on."""
    b.set(x, y, z, facing(PALETTE["lectern"], front))


def lantern(b: schemgen.Build, x: int, y: int, z: int) -> None:
    b.set(x, y, z, "lantern")


def hanglamp(b: schemgen.Build, x: int, z: int, ceil: int = CEIL_Y) -> None:
    """A lantern hung on a chain from the ceiling (chain at ceil, lamp under it)."""
    b.set(x, ceil, z, "chain")
    b.set(x, ceil - 1, z, "hang")


def desk_motif(b: schemgen.Build, x: int, z: int, flip: bool = False) -> None:
    """One four-seat desk: table across (x, z)..(x+1, z), a lantern on it, a seat
    either side. `flip` puts the lantern and seats on the table's other cell, so
    the east bays come out as true mirror images of the west ones."""
    xi = x + 1 if flip else x
    table(b, [(x, z), (x + 1, z)])
    lantern(b, xi, WALK_Y + 1, z)
    for zz in (z - 1, z + 1):
        back = "north" if zz < z else "south"     # back to the outside, facing the table
        seat(b, x, zz, back)
        seat(b, x + 1, zz, back)


def pot(b: schemgen.Build, x: int, y: int, z: int, which: str = "plant") -> None:
    b.set(x, y, z, which)


def trough(b: schemgen.Build, xs, z0: int, z1: int) -> None:
    """A wash trough: rims all round, water source cells inside.

    Enclosed on all four sides at its own level, so the water cannot flow.
    """
    x0, x1 = xs
    for x in range(x0, x1 + 1):
        b.set(x, WALK_Y, z0, "rim")
        b.set(x, WALK_Y, z1, "rim")
    for z in range(z0 + 1, z1):
        b.set(x0, WALK_Y, z, "rim")
        b.set(x1, WALK_Y, z, "rim")
        for x in range(x0 + 1, x1):
            b.set(x, WALK_Y, z, "water")


def existing_blocks() -> dict:
    """What the room already has inside the box — read-only, from the save.

    One level below and one above the room box, so the floor counts as support
    and the ceiling counts as something a chain may hang from.
    """
    blocks, _names = worldscan.read_box(REGION_DIR, X0, X0 + W - 1, Z0, Z0 + L - 1,
                                        Y0 - 1, Y0 + H)
    return {(x - X0, y - Y0, z - Z0): name for (x, y, z), name in blocks.items()}


def passage_cells() -> list:
    """One cell inboard of every wall opening — these must stay free to walk."""
    return ([(x, WALK_Y, WALL_N + 1) for x in DOOR_N] +
            [(x, WALK_Y, WALL_S - 1) for x in DOOR_S] +
            [(1, WALK_Y, z) for z in ARC_W] +
            [(W - 2, WALK_Y, z) for z in ARC_E])


def build_design() -> schemgen.Build:
    """The furniture, drawn in full: mirrored about AXIS (see the module docstring)."""
    b = schemgen.Build(palette=PALETTE)

    def mirror(x: int) -> int:
        return 2 * AXIS - x

    # --- the middle column, on the axis ---------------------------------------
    # M-N, z 1..7: the landing inside the library's central doorway (x 10..12)
    stand(b, AXIS - 2, WALK_Y, 2, "north")
    stand(b, AXIS + 2, WALK_Y, 2, "north")
    lantern(b, AXIS - 2, WALK_Y, 1)
    lantern(b, AXIS + 2, WALK_Y, 1)
    hanglamp(b, AXIS, 3)
    hanglamp(b, AXIS, 6)
    hanglamp(b, AXIS, MID_Z)                  # over the crossing

    # M-S, z 9..15: the washroom before the bath — the trough sits on the axis
    trough(b, (AXIS - 2, AXIS + 2), 10, 12)
    lantern(b, AXIS, WALK_Y + 1, 10)          # standing on the trough's north rim
    hanglamp(b, AXIS, 11)                     # over the water
    pot(b, AXIS - 3, WALK_Y, 9, "cactus")
    pot(b, AXIS + 3, WALK_Y, 9, "plant")

    # --- the three desk bays --------------------------------------------------
    # W-S (x 1..6) and its mirror E-S (x 16..21) share design z 12; E-N
    # (x 16..21) carries the same desk in the north row at z 4. Each sits at its
    # bay's own centre, three cells clear of every wall opening.
    desk_motif(b, 3, 12)                      # W-S
    desk_motif(b, mirror(4), 12, flip=True)   # E-S, mirrored
    desk_motif(b, mirror(4), 4, flip=True)    # E-N, mirrored, north row

    return b


def build(skip_existing: bool = True) -> schemgen.Build:
    """The shipped geometry: the design minus everything the room already has.

    Skipping happens here rather than in `main()` so every consumer —
    `check_build.py`, `save_schematic()`, anything that re-runs `build()` —
    gets the same sparse build, and a re-save cannot reintroduce the cells the
    cannon is supposed to leave alone.
    """
    b = build_design()
    if not skip_existing:
        return b
    old = existing_blocks()
    for cell in [c for c in b.blocks if c in old]:
        del b.blocks[cell]
    return b


def skipped_cells(b: schemgen.Build | None = None) -> list:
    """The cells the design wanted but the room already occupies."""
    old = existing_blocks()
    return [(x, y, z, old[(x, y, z)], name)
            for (x, y, z), name in build_design().blocks.items() if (x, y, z) in old]


def self_check(b: schemgen.Build, old: dict) -> tuple:
    """-> (fatal problems, cells left as air because the room already has something)."""
    bad, skipped = [], []
    for (x, y, z), name in b.blocks.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append(f"outside the room box: {(x, y, z)} {name}")
            continue
        prev = old.get((x, y, z))
        if prev is not None:
            skipped.append((x, y, z, prev, name))               # Create resolves this
            continue
        if y == WALK_Y and (x, z) in STAIR_WELL_CELLS:
            bad.append(f"stands in the stairwell: {(x, y, z)} {name}")
        if x in BRIDGE_X and y >= CEIL_Y and not ("chain" in name or "hanging=true" in name):
            bad.append(f"blocks the bridge above: {(x, y, z)} {name}")
        if (x, y, z) in passage_cells():
            bad.append(f"obstructs a wall opening: {(x, y, z)} {name}")
    # nothing may float: every placed block rests on the floor, on another placed
    # block, or on something the room already has; chains and hanging lanterns
    # must hang from the cell above instead
    def supported(x, y, z) -> bool:
        return (x, y, z) in b.blocks or (x, y, z) in old

    for (x, y, z), name in b.blocks.items():
        if (x, y, z) in old:
            continue
        if "hanging=true" in name or name.startswith("minecraft:chain"):
            if not supported(x, y + 1, z):
                bad.append(f"hangs from nothing: {(x, y, z)} {name}")
            continue
        if "flower_pot" == name.split("[")[0].split(":")[1]:
            bad.append(f"bare flower_pot (empty pot): {(x, y, z)}")
        if not supported(x, y - 1, z):
            bad.append(f"floating: {(x, y, z)} {name}")
    # a water source must be walled in at its own level or it will flow
    for (x, y, z), name in b.blocks.items():
        if name.startswith("minecraft:water"):
            for n in ((x - 1, y, z), (x + 1, y, z), (x, y, z - 1), (x, y, z + 1)):
                if n not in b.blocks and n not in old:
                    bad.append(f"water can escape at {(x, y, z)} -> {n}")
    return bad, skipped


def walk_model(b: schemgen.Build, old: dict) -> dict:
    """-> {(x, z): feet level} for every cell a player can stand in."""
    def solid(x, y, z):
        return (x, y, z) in b.blocks or (x, y, z) in old

    def passable(x, y, z):
        name = b.blocks.get((x, y, z))
        if name is None:
            return (x, y, z) not in old or "pane" in old[(x, y, z)]
        return "stairs" in name or "slab" in name or "water" in name

    levels = {}
    for x in range(W):
        for z in range(L):
            if solid(x, WALK_Y - 1, z) and passable(x, WALK_Y, z) and passable(x, WALK_Y + 1, z):
                levels[(x, z)] = WALK_Y
    return levels


def reachable(levels: dict, start) -> set:
    seen, q = {start}, collections.deque([start])
    while q:
        x, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, z + dz)
            if n in seen or n not in levels:
                continue
            if abs(levels[n] - levels[(x, z)]) > 1:
                continue
            seen.add(n)
            q.append(n)
    return seen


STAIR_WELL_CELLS = {(x, z) for x in range(STAIR_WELL_X[0], STAIR_WELL_X[1] + 1)
                    for z in range(STAIR_WELL_Z[0], STAIR_WELL_Z[1] + 1)}


def save_schematic(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, volume=VOLUME,
                         mc_version=mc_version,
                         metadata={"Source": "second floor hall (5 QC) for the sandstone academy"})


def save_nbt(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_STRUCTURE_DIR,
             name: str = NAME, include_air: bool = False) -> str:
    b = b or build()
    return schemgen.save_structure(b, name, directory=directory, origin_at=ORIGIN,
                                   include_air=include_air, volume=VOLUME)


GLYPH = [("water", "~"), ("bookshelf", "B"), ("chiseled_bookshelf", "b"),
         ("cut_red_sandstone", "R"), ("cut_sandstone", "T"), ("smooth_stone_slab", "_"),
         ("red_sandstone_stairs", "s"), ("lectern", "L"), ("chain", "|"),
         ("lantern", "*"), ("potted_", "p")]


def glyph(name: str) -> str:
    base = name.split("[")[0]
    if "hanging=true" in name:
        return "o"
    for k, ch in GLYPH:
        if k in base:
            return ch
    return "?"


def render_plan(b: schemgen.Build, old: dict) -> None:
    print("     " + "".join(str((X0 + x) % 10) for x in range(W)) + "  (world x -119..-97)")
    for y in range(0, 4):
        rows = [(z, "".join(glyph(b.blocks[(x, y, z)]) if (x, y, z) in b.blocks
                            else ("S" if (x, y, z) in old else ".")
                            for x in range(W))) for z in range(L)]
        if any(r.strip(".S") for _z, r in rows):
            print(f"--- design y={y} (world y{Y0 + y})   S = a cell the room already fills")
            for z, r in rows:
                print(f" z{Z0 + z} {r}")


def main() -> int:
    b = build()
    old = existing_blocks()
    bad, skipped = self_check(b, old)
    if any(c for c in b.blocks if c in old):                  # build() must already be sparse
        bad.append("build() still holds cells the room occupies")
    if bad:
        print("SELF-CHECK FAILED:")
        for m in bad[:40]:
            print("  ", m)
        return 1
    print(f"self-check: clean — {len(b.blocks)} new blocks placed")
    print(f"  left as air over the room's own blocks: {len(skipped_cells())}")
    for (x, y, z, prev, _new) in skipped_cells():
        print(f"    design {(x, y, z)} = world ({X0 + x}, {Y0 + y}, {Z0 + z})  {prev}")

    levels = walk_model(b, old)
    start = (11, WALL_N)                                      # inside the library doorway
    walk = reachable(levels, start)
    spots = {"library doorway (11, 0)": (11, 0), "landing (11, 3)": (11, 3),
             "E-N desk aisle (20, 4)": (20, 4), "E-N desk seat (19, 5)": (19, 5),
             "the crossing (11, 8)": (11, 8), "W-S desk aisle (2, 12)": (2, 12),
             "E-S desk aisle (20, 12)": (20, 12), "washroom floor (8, 11)": (8, 11),
             "south end (10, 15)": (10, 15), "north doors (10, 1)": (10, 1),
             "west arcade W-S (1, 12)": (1, 12), "east arcade E-S (21, 12)": (21, 12),
             "east arcade E-N (21, 4)": (21, 4),
             "stairwell (2, 4) — open on purpose": (2, 4)}
    print(f"walkable cells reachable from the library doorway: {len(walk)}")
    for label, cell in spots.items():
        print(f"    {'OK ' if cell in walk else 'NO '} {label}  level={levels.get(cell)}")
    landed = [c for c in passage_cells() if (c[0], c[2]) in walk]
    print(f"wall openings with a walkable landing inside: {len(landed)}/{len(passage_cells())}")
    for c in passage_cells():
        if (c[0], c[2]) not in walk:
            print(f"    NO  opening inboard cell {c} is not reachable")
    water = sorted(c for c, n in b.blocks.items() if n.startswith("minecraft:water"))
    print(f"water source cells (all enclosed at their own level): {len(water)} {water}")

    render_plan(b, old)
    wpath = save_schematic(b)
    npath = save_nbt(b)
    print()
    print(f"paste at world ({X0 + ORIGIN[0]}, {Y0 + ORIGIN[1]}, {Z0 + ORIGIN[2]})"
          f"  — the room's own north-west corner")
    print(f"  .schem  {wpath}")
    print(f"  .nbt    {npath}   (Create schematicannon / Litematica, sparse)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
