"""library_gallery_above_and_beyond.py — the upper gallery of the sandstone hall.

Companion piece to `library_above_and_beyond.py`. That build filled the hall's
lower volume (world y 119..126). What was left bare is everything above it:

    upper gallery   world x -119..-97   z 313..327   y 127..133
                    floor y 127 (new), ceiling y 134 (existing roof),
                    open arch bays at y 128..131 in all four walls,
                    bridge slot down the middle (deck y 126 at x -109..-107,
                    glass-pane kerbs at x -110 / -106, y 127),
                    existing piers at x -112 / -104, z 320, floor to ceiling.

Same design frame as the library build, so the paste anchor is identical:

    design x  0..22 -> world x -119..-97     design y 0 -> world y 119
    design z  0..14 -> world z  313..327     design +x east, +z south

    design y 8  = world 127  <-- the gallery floor slab added here
    design y 9  = world 128  <-- walk surface on top of it
    design y 7  = world 126  <-- beams under the slab (the library's light band)
    design y 9..14 = world 128..133  <-- the room being furnished

Per the brief the file is **sparse on purpose**: the hall's own blocks (bridge
deck, kerbs, piers) are left as air so Create's schematicannon can be layered on
top of them. That also means a WorldEdit `//paste` must be `//paste -a` — a plain
paste would clear the volume.

What goes in:

  * a gallery floor either side of the bridge slot, grey stone to match the deck
    it continues from, with cut red-sandstone bands on the pier lines — pierced
    by two long wells per side so the library below keeps its height (each
    gallery keeps a one-wide lip along the slot, so the bridge kerb still lands
    on floor, plus cross-walks at z 0/1, 6 and 13/14);
  * cut red-sandstone beams under the slab on the same lines, so the library
    gains a coffered ceiling with its own lanterns sitting between the beams;
  * per gallery: a reading desk run along each window wall with seats, lecterns
    and lanterns; two low stack islands (bookshelf + carved top + slab cap);
    potted plants along the bridge edge and on the stack caps; hanging lanterns
    over the desks.

No stair: the bridge itself is the way up — its glass-pane kerbs at design y 8
are one block above the deck, so you step over them straight onto the gallery.
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

# --- roles -> the states the hall actually uses --------------------------------
PALETTE = {
    "floor":   "minecraft:smooth_stone",                       # matches the deck
    "band":    "minecraft:cut_red_sandstone",                  # the hall's accents
    "beam":    "minecraft:cut_red_sandstone",
    "frame":   "minecraft:cut_red_sandstone",
    "desk":    "minecraft:cut_sandstone",                      # the library's tables
    "shelf":   "minecraft:bookshelf",
    "cap":     "minecraft:smooth_stone_slab[type=top,waterlogged=false]",
    "lantern": "minecraft:lantern[hanging=false,waterlogged=false]",
    "hang":    "minecraft:lantern[hanging=true,waterlogged=false]",
    "chain":   "minecraft:chain[axis=y,waterlogged=false]",
    "plant":   "minecraft:potted_fern",
    "cactus":  "minecraft:potted_cactus",
    "dead":    "minecraft:potted_dead_bush",
    "azalea":  "minecraft:potted_azalea_bush",
}

# --- the room, in design coordinates ------------------------------------------
W, H, L = 23, 15, 15
X0, Y0, Z0 = -119, 119, 313
REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")

FLOOR_Y = 8                 # world 127: the new gallery slab
BEAM_Y = 7                  # world 126: beams under it (the library's light band)
DECK_Y = 7                  # world 126: the existing bridge deck
RAIL_Y = 8                  # world 127: the existing glass-pane kerbs
SLOT_X = (9, 10, 11, 12, 13)          # bridge space: kerbs + deck, must stay clear
GALLERIES = ((0, 8), (14, 22))        # floor bands either side of the slot
PIERS = ((7, 7), (15, 7))             # existing columns (x, z), design y 8..14
BEAM_Z = (1, 5, 10, 14)               # beam lines; clear of the library lanterns (z 2/7/12)
CROSS_Z = (0, 1, 6, 13, 14)           # rows where the slab runs the full gallery width
HALL_CELLS = {(x, BEAM_Y, z) for x in (10, 11, 12) for z in (1, 5, 10, 14)}
                                      # the bridge deck where the beams cross: the hall's own
                                      # cells, left as air (pinned — see build())
PLANTS = ("plant", "cactus", "dead", "azalea")   # one per edge pot, all potted (never bare flower_pot)
NAME = "ab_library_gallery"
ORIGIN = (0, 0, 0)
VOLUME = ((0, 0, 0), (W - 1, H - 1, L - 1))   # same box as the library build


def step(facing: str) -> str:
    return (f"minecraft:red_sandstone_stairs[facing={facing},half=bottom,"
            "shape=straight,waterlogged=false]")


def lectern(facing: str) -> str:
    return f"minecraft:lectern[facing={facing},has_book=false,powered=false]"


def chiseled(facing: str, z: int) -> str:
    """Carved top row of a stack: a plausible spread of books in its six slots."""
    slots = [((z + i) % 3) != 0 for i in range(6)]
    props = ",".join(f"slot_{i}_occupied={'true' if s else 'false'}" for i, s in enumerate(slots))
    return f"minecraft:chiseled_bookshelf[facing={facing},{props}]"


def existing_blocks() -> dict:
    """What the hall already has inside the box — read-only, from the save.

    One level taller than the room box so the roof above the gallery counts as
    support for the chains that hang from it.
    """
    blocks, _names = worldscan.read_box(REGION_DIR, X0, X0 + W - 1, Z0, Z0 + L - 1, Y0, Y0 + H)
    return {(x - X0, y - Y0, z - Z0): name for (x, y, z), name in blocks.items()}


def build_design() -> schemgen.Build:
    b = schemgen.Build(PALETTE)

    # --- gallery floor slab, either side of the bridge slot --------------------
    # Deliberately pierced. Along the slot each gallery keeps an unbroken one-wide
    # lip (x 8 / x 14) so that stepping over the bridge kerb always lands on floor;
    # the two columns inboard of that lip stay open as long wells (z 2..5 and
    # z 7..12), with cross-walks at z 0/1, 6 and 13/14 tying the lip back to the
    # furniture side. Four openings in all, so the library below keeps its height.
    for w, s in ((0, 8), (22, 14)):            # wall edge, slot edge of each gallery
        d = 1 if s > w else -1
        furniture = [w + i * d for i in range(6)]
        full = list(range(w, s + d, d))
        for z in range(L):
            for x in (full if z in CROSS_Z else furniture + [s]):
                b.set(x, FLOOR_Y, z, "floor")
    # accents on the hall's own pier lines, but only where the slab is present
    for x in (7, 15):
        for z in range(L):
            if (x, FLOOR_Y, z) in b.blocks:
                b.set(x, FLOOR_Y, z, "band")
    for xa, xb in GALLERIES:
        for x in range(xa, xb + 1):
            if (x, FLOOR_Y, 7) in b.blocks:
                b.set(x, FLOOR_Y, 7, "band")

    # --- beams under the slab -------------------------------------------------
    for z in BEAM_Z:
        b.fill((0, BEAM_Y, z), (W - 1, BEAM_Y, z), "beam")

    # --- one gallery, mirrored about design x = 11 ----------------------------
    for mirror in (False, True):
        def mx(x: int) -> int:
            return 22 - x if mirror else x

        def face(d: str) -> str:
            return {"west": "east", "east": "west"}.get(d, d) if mirror else d

        # reading desk run along each window wall, split around mid-gallery
        for za, zb in ((0, 5), (9, 14)):
            b.fill((mx(1), FLOOR_Y + 1, za), (mx(2), FLOOR_Y + 1, zb), "desk")
            for z in range(za, zb + 1, 2):
                b.set(mx(3), FLOOR_Y + 1, z, step(face("east")))     # seat: back to the aisle,
                                                                     # facing the desk (library rule)
                b.set(mx(1), FLOOR_Y + 2, z, "lantern")             # standing on the desk
            b.set(mx(2), FLOOR_Y + 2, za + 2, lectern(face("east")))
        # two stack islands between the desk and the bridge edge
        for za, zb in ((0, 3), (11, 14)):
            b.fill((mx(4), FLOOR_Y + 1, za), (mx(5), FLOOR_Y + 1, zb), "shelf")
            for z in range(za, zb + 1):
                b.set(mx(4), FLOOR_Y + 2, z, chiseled(face("west"), z))   # faces the aisle
                b.set(mx(5), FLOOR_Y + 2, z, chiseled(face("east"), z))   # faces the slot
            b.fill((mx(4), FLOOR_Y + 3, za), (mx(5), FLOOR_Y + 3, zb), "cap")
        # plants and hanging lanterns along the bridge edge — every pot stands on
        # the slab or on a stack cap, and every one is a potted plant (a bare
        # minecraft:flower_pot is an empty pot, so it is never used)
        for z, role in zip((1, 6, 10, 13), PLANTS):
            b.set(mx(8), FLOOR_Y + 1, z, role)
        for z in (2, 11):
            b.set(mx(2), FLOOR_Y + 5, z, "hang")
            b.set(mx(2), FLOOR_Y + 6, z, "chain")
        b.set(mx(4), FLOOR_Y + 4, 1, "plant")              # on the stack cap at y 11
    return b


def build(skip_existing: bool = True) -> schemgen.Build:
    """The shipped design: drawn furniture, minus the cells the hall already has.

    Skipping happens here rather than in `main()` so every consumer — the
    `.schem` writer, the `.nbt` exporter and check_build.py — saves the same
    sparse geometry. Leaving the hall's own blocks as air is the point: Create's
    schematicannon layers on top of them instead of fighting them.

    The skip set is **pinned**, not re-derived from the save. Once this build has
    been pasted the world contains the gallery itself, so a live diff would
    "skip" every one of its own blocks and re-save a near-empty file. These are
    the only cells the hall occupied before the paste: the bridge deck where the
    beams cross it (design x 10..12 on the four beam rows). Re-derive them only
    from a save that predates the paste.
    """
    b = build_design()
    if not skip_existing:
        return b
    for cell in HALL_CELLS:
        b.blocks.pop(cell, None)
    return b


def skipped_cells() -> list:
    """The cells the design wants but the hall filled first (pinned set)."""
    design = build_design().blocks
    return [(x, y, z, "minecraft:rechiseled:stone_squares_connecting", design[(x, y, z)])
            for (x, y, z) in sorted(HALL_CELLS) if (x, y, z) in design]


def self_check(b: schemgen.Build, old: dict) -> tuple:
    """-> (fatal problems, cells left as air because the hall already has something)."""
    bad, skipped = [], []
    for (x, y, z), name in b.blocks.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append(f"outside the room box: {(x, y, z)} {name}")
            continue
        prev = old.get((x, y, z))
        if prev is not None:
            skipped.append((x, y, z, prev, name))              # Create resolves this
            continue
        if FLOOR_Y <= y and 9 <= x <= 13:
            bad.append(f"intrudes on the bridge slot: {(x, y, z)} {name}")
    # nothing may float: every placed block rests on the slab, on another placed
    # block, or on something the hall already has; chains and hanging lanterns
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
        if y in (FLOOR_Y, BEAM_Y):
            continue                                           # the slab and its beams
        if "flower_pot" == name.split("[")[0].split(":")[1]:
            bad.append(f"bare flower_pot (empty pot): {(x, y, z)}")
        if not supported(x, y - 1, z):
            bad.append(f"floating: {(x, y, z)} {name}")
    return bad, skipped


def walk_model(b: schemgen.Build, old: dict):
    """-> (stand_level, neighbours): where a player can stand and how cells link.

    Standable = solid support below, two free cells above. A move between
    neighbours is allowed across a one-block step (the pane kerbs are 1 high, so
    the gallery and the bridge deck connect).
    """
    def solid(x, y, z):
        return (x, y, z) in b.blocks or (x, y, z) in old

    def passable(x, y, z):
        name = b.blocks.get((x, y, z))
        if name is None:
            return (x, y, z) not in old or "pane" in old[(x, y, z)]
        return "stairs" in name or "slab" in name

    levels: dict = {}
    for x in range(W):
        for z in range(L):
            for feet in (FLOOR_Y + 1, FLOOR_Y, DECK_Y + 1):
                if solid(x, feet - 1, z) and passable(x, feet, z) and passable(x, feet + 1, z):
                    levels[(x, z)] = feet
                    break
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


def save_schematic(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, volume=VOLUME,
                         mc_version=mc_version,
                         metadata={"Source": "upper gallery interior for the sandstone hall"})


def save_nbt(b: schemgen.Build | None = None, directory: str = schemgen.DEFAULT_STRUCTURE_DIR,
             name: str = NAME, include_air: bool = False) -> str:
    b = b or build()
    return schemgen.save_structure(b, name, directory=directory, origin_at=ORIGIN,
                                   include_air=include_air, volume=VOLUME)


def main() -> int:
    b = build()
    old = existing_blocks()
    bad, skipped = self_check(b, old)
    if any(c in HALL_CELLS for c in b.blocks):                # build() must already be sparse
        bad.append("build() still holds cells the hall occupied before the paste")
    if bad:
        print("SELF-CHECK FAILED:")
        for m in bad[:40]:
            print("  ", m)
        return 1
    placed_new = len(b.blocks)
    print(f"self-check: clean — {placed_new} new blocks placed")
    print(f"  left as air over the hall's own blocks: {len(skipped_cells())}")
    for (x, y, z, prev, _new) in skipped_cells():
        print(f"    design {(x, y, z)} = world ({X0 + x}, {Y0 + y}, {Z0 + z})  {prev}")

    levels = walk_model(b, old)
    start = (11, 7)                                           # the bridge deck
    walk = reachable(levels, start)
    spots = {"west lip (8, 3)": (8, 3), "west lip (8, 11)": (8, 11),
             "west cross-walk (6, 6)": (6, 6), "west desk aisle (3, 3)": (3, 3),
             "west window aisle (0, 2)": (0, 2), "west lane between the stacks (4, 5)": (4, 5),
             "east lip (14, 3)": (14, 3), "east cross-walk (16, 6)": (16, 6),
             "east desk aisle (19, 11)": (19, 11), "south end (19, 14)": (19, 14),
             "bridge deck (11, 7)": (11, 7)}
    print(f"walkable cells reachable from the bridge deck: {len(walk)}")
    for label, cell in spots.items():
        print(f"    {'OK ' if cell in walk else 'NO '} {label}  level={levels.get(cell)}")
    open_wells = [(x, z) for x in (6, 7, 15, 16) for z in range(L)
                  if z not in CROSS_Z and (x, FLOOR_Y, z) not in b.blocks]
    standable = [c for c in open_wells if c in levels]
    print(f"open floor cells (the wells): {len(open_wells)} across 4 openings;"
          f" {len(standable)} of them standable (only where a beam line crosses,"
          f" z {BEAM_Z[1]}/{BEAM_Z[2]}) — the rest drop into the library")

    wpath = save_schematic(b)
    npath = save_nbt(b)
    print(f"\npaste at world ({X0}, {Y0}, {Z0})  (same anchor as ab_library)")
    print(f"  .schem  {wpath}")
    print(f"  .nbt    {npath}   (Create schematicannon / Litematica, sparse)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
