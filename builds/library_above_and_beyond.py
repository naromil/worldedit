"""library_above_and_beyond.py — library interior for the sandstone hall.

Room measured from the save file (Above and Beyond, region r.-1.0.mca):

    interior   x -119..-97  (23 wide)   z 313..327 (15 deep)   y 119..133 (15 tall)
    floor top  y 118 (sandstone / cut_sandstone)
    ceiling    y 134 (red_sandstone / cut_red_sandstone)
    walls      solid bands at y 119, 124..127, 132..133; window bays at 120..123 and 128..131
    existing   bridge deck y 126 (rechiseled:stone_squares_connecting, x -109..-107, full depth)
               bridge rails y 127 (quark:framed_glass_pane at x -110 and -106, full depth)
               piers x -112 and -104 at z 320, floor to ceiling (cut_red_sandstone)
    entrance   doorway in the south wall at floor level, x -109..-107 (under the bridge)

Everything is written in design coordinates:

    design x 0..22  ->  world x -119..-97        design y 0 -> world y 119 (walk surface)
    design z 0..14  ->  world z  313..327        design +x east, +z south

The 105 existing blocks are copied **verbatim** from the world so that a plain
`//paste` reproduces them exactly instead of erasing them.
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

# --- measured materials (roles -> the states actually used by the hall) ---------
PALETTE = {
    "shelf":    "minecraft:bookshelf",
    "frame":    "minecraft:cut_red_sandstone",       # piers and bookcase end posts
    "cap":      "minecraft:smooth_stone_slab[type=top,waterlogged=false]",
    "table":    "minecraft:cut_sandstone",           # matches the floor's accents
    "seat":     "minecraft:red_sandstone_stairs[half=bottom,shape=straight,waterlogged=false]",
    "lamp":     "minecraft:redstone_lamp[lit=true]",  # the hall's own wall fixtures
    "power":    "minecraft:redstone_block",
    "lantern":  "minecraft:lantern[hanging=false,waterlogged=false]",
    "hang":     "minecraft:lantern[hanging=true,waterlogged=false]",
}

# --- the room, in design coordinates -------------------------------------------
W, H, L = 23, 15, 15
X0, Y0, Z0 = -119, 119, 313           # design (0,0,0) in world coordinates
REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")

SHELF_ROW_X = ((2, 3), (19, 20))       # bookcase rows, mirror image about x=11
BAY_RUNS = ((1, 3), (6, 8), (11, 13))  # z spans of each bookcase bay; gaps at 4..5 and 9..10
PIERS = ((7, 7), (15, 7))              # existing columns: (x, z), full height
DECK_Y, RAIL_Y = 7, 8                  # bridge deck / railing level
DECK_X = (10, 11, 12)
RAIL_X = (9, 13)
CORRIDOR = (9, 13)                     # x range of the bridge space that must stay clear above DECK_Y
NAME = "ab_library"
ORIGIN = (0, 0, 0)                     # design (0,0,0) lands at the paste position
VOLUME = ((0, 0, 0), (W - 1, H - 1, L - 1))   # the file covers the whole room box


def seat(facing: str) -> str:
    return (f"minecraft:red_sandstone_stairs[facing={facing},half=bottom,"
            "shape=straight,waterlogged=false]")


def lectern(facing: str) -> str:
    return f"minecraft:lectern[facing={facing},has_book=false,powered=false]"


def chiseled(facing: str, z: int) -> str:
    """Chiseled bookshelf with a plausible spread of books in its six slots."""
    slots = [((z + i) % 3) != 0 for i in range(6)]
    props = ",".join(f"slot_{i}_occupied={'true' if s else 'false'}" for i, s in enumerate(slots))
    return f"minecraft:chiseled_bookshelf[facing={facing},{props}]"


def existing_blocks() -> dict:
    """The room's contents inside the interior box, straight out of the save."""
    blocks, _names = worldscan.read_box(REGION_DIR, X0, X0 + W - 1, Z0, Z0 + L - 1, Y0, Y0 + H - 1)
    return {(x - X0, y - Y0, z - Z0): name for (x, y, z), name in blocks.items()}


def build() -> schemgen.Build:
    b = schemgen.Build(PALETTE)
    old = existing_blocks()
    for cell, name in old.items():
        b.set(*cell, name)

    # --- bookcase bays: stone base, 4 rows of books, carved top row, cornice ---
    # runs sit 2 blocks off the window walls and are split so the window aisles
    # stay reachable and visible from the room
    for xa, xb in SHELF_ROW_X:
        west_side = xa < 11
        outer, inner = (xa, xb) if west_side else (xb, xa)   # outer = window side
        for za, zb in BAY_RUNS:
            b.fill((xa, 0, za), (xb, 0, zb), "frame")        # plinth, matching the hall
            b.fill((xa, 1, za), (xb, 4, zb), "shelf")        # four rows of books
            for z in range(za, zb + 1):                      # carved top row, faces the aisles
                b.set(outer, 5, z, chiseled("west" if west_side else "east", z))
                b.set(inner, 5, z, chiseled("east" if west_side else "west", z))
            b.fill((xa, 6, za), (xb, 6, zb), "cap")          # cornice
            b.set(inner, 7, (za + zb) // 2, "lantern")       # lantern standing on the cornice

    # --- central reading hall under the bridge ---------------------------------
    b.fill((10, 0, 4), (12, 0, 10), "table")                # one long table
    for z in (4, 7, 10):
        b.set(10, 0, z, lectern("west"))                    # readers stand in the aisle
        b.set(12, 0, z, lectern("east"))
    for z in (5, 9):
        b.set(11, 1, z, "lantern")                          # on the table
    for x in (9, 13):                                        # lamp posts flanking the entrance
        b.set(x, 0, 13, "power")
        b.set(x, 1, 13, "lamp")
    for z in (2, 7, 12):                                     # lamps under the bridge deck
        b.set(11, 6, z, "hang")

    # --- four study nooks in the gaps between the bookcase bays ----------------
    for x0, z0, face in ((4, 4, "east"), (4, 9, "east"), (16, 4, "west"), (16, 9, "west")):
        b.fill((x0, 0, z0), (x0 + 1, 0, z0 + 1), "table")
        near = x0 + 1 if face == "east" else x0              # table block on the reader's side
        b.set(near, 0, z0, lectern(face))
        b.set(x0 if face == "east" else x0 + 1, 1, z0 + 1, "lantern")   # on the table
        seat_x = x0 + 2 if face == "east" else x0 - 1
        b.set(seat_x, 0, z0, seat(face))
        b.set(seat_x, 0, z0 + 1, seat(face))

    # --- lamp posts beside the existing piers ---------------------------------
    for x in (6, 16):
        b.set(x, 0, 7, "power")
        b.set(x, 1, 7, "lamp")
    return b


def self_check(b: schemgen.Build, old: dict) -> list:
    """Fail loudly rather than hand over a schematic that damages the room."""
    bad = []
    for (x, y, z), name in b.blocks.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append(f"outside the room box: {(x, y, z)} {name}")
            continue
        prev = old.get((x, y, z))
        if prev is None and y >= DECK_Y and CORRIDOR[0] <= x <= CORRIDOR[1]:
            bad.append(f"intrudes on the bridge space: {(x, y, z)} {name}")
        if prev is not None and prev != name:
            bad.append(f"would overwrite the room's own {(x, y, z)}: {prev} -> {name}")
    return bad


def reachable(b: schemgen.Build, start=(11, 14)) -> set:
    """Floor cells a player can stand in (feet and head free) and walk to.

    A block only stops the walker if it is something you cannot step onto;
    stairs and slabs are treated as passable.
    """
    def blocking(x, y, z):
        name = b.blocks.get((x, y, z))
        if name is None:
            return False
        return not ("stairs" in name or "slab" in name)

    def free(x, z):
        return not blocking(x, 0, z) and not blocking(x, 1, z)

    seen = {start}
    q = collections.deque([start])
    while q:
        x, z = q.popleft()
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, z + dz)
            if n in seen or not (0 <= n[0] < W and 0 <= n[1] < L) or not free(*n):
                continue
            seen.add(n)
            q.append(n)
    return seen


def save_schematic(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    """Write the file (same parameters the game-dir copy uses; mc_version only
    changes the DataVersion int, which check_build.py uses to write a 1.19 twin
    the WorldEdit CLI can actually read)."""
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, volume=VOLUME,
                         mc_version=mc_version,
                         metadata={"Source": "library interior for the sandstone hall"})


def main() -> int:
    b = build()
    old = existing_blocks()
    bad = self_check(b, old)
    if bad:
        print("SELF-CHECK FAILED:")
        for m in bad[:40]:
            print("  ", m)
        return 1
    print(f"self-check: clean ({len(b.blocks)} blocks, {len(old)} of them existing)")

    walk = reachable(b)
    window_aisles = {(x, z) for x in (0, 1, 21, 22) for z in range(L)}
    stranded = sorted(window_aisles - walk)
    nooks = {(4, 4), (5, 6), (4, 9), (5, 10), (17, 6), (18, 4), (17, 9), (18, 10)}
    print(f"walkable floor: {len(walk)} cells reachable from the south doorway")
    if stranded:
        print(f"  UNREACHABLE window-aisle cells: {stranded[:12]} (+{max(0, len(stranded) - 12)})")
    else:
        print("  window aisles on both sides are reachable from the room")
    print(f"  nook/aisle sample cells reachable: "
          f"{sum(1 for c in nooks if c in walk)}/{len(nooks)}")

    path = save_schematic(b)
    n_old = sum(1 for c in b.blocks if c in old)
    print(f"  existing blocks preserved: {n_old}   new blocks: {len(b.blocks) - n_old}")
    print(f"\npaste at world ({X0}, {Y0}, {Z0}) -> fills x {X0}..{X0 + W - 1}, "
          f"y {Y0}..{Y0 + H - 1}, z {Z0}..{Z0 + L - 1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
