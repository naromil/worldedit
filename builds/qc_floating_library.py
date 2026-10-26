"""qc_floating_library.py — a floating, pale library for one 3x2x3 QC space.

The space (measured from the save, read-only):

    world x -184..-160   z 288..304   y -56..-32
    = 3 QC cells in x, 2 in z, 3 in y, on the building's own 8-block grid
      (cell walls/piers on x -184/-176/-168/-160, z 288/296/304, and floor
      slabs on y -56/-48/-40/-32).

    design dx = x + 184   ->  0..24      storey 1 walk dy  1  (world y -55)
    design dy = y + 56    ->  0..24      storey 1 ceil dy  8  (world y -48)
    design dz = z - 288   ->  0..16      storey 2 walk dy  9  (world y -47)
                                        storey 2 ceil dy 16  (world y -40)
                                        storey 3 walk dy 17  (world y -39)
                                        storey 3 ceil dy 24  (world y -32)

Six bays to a storey (three in x, two in z), and between them the building
keeps a genuine three-storey atrium: the two lower ceilings are open over a
15 x 7 patch (design dx 5..19, dz 5..11) whose cells are clear all the way from
dy 2 to dy 23, with the top ceiling solid above. That void is the heart of the
design — everything in the library hangs, and the longest chains drop through
two floor openings from the roof.

What the building already contains decided the rest, so it was measured first
(see NOTES): its own jacaranda rails and chiselled-quartz sconces drape the bay
walls, and its fences sit in the middle of several bay floors. The hook columns
that are clear on *all three* storeys are the dz 13/14 pair and little else, so
that is the one row every storey shares.

  * eight hanging book columns in the atrium, on a regular 4 x 2 grid
    (dx 6/10/14/18, dz 6/10): a chain from the roof down to dy 2, carrying a
    3-wide jacaranda bookshelf at each storey's shoulder and a white inverted
    lamp at each storey's chest height — one lamp glowing on each floor, seen
    through the floor openings from above and below;
  * two-tier hanging stacks along dz 13 in all three bays, on all three
    storeys; the top storey gets a second row at dz 3;
  * six reading desks, one in every bay of the ground floor — the one storey with
    a floor under it — each running along x with a quartz-stair seat either side,
    a lamp standing on it, an open lectern at one end and a potted azalea at the
    other. The two upper storeys get ten hanging desks instead: a tabletop on
    chains, two blocks above the walk level, because up there the floor is a
    narrow bridge and a standing desk would dam it. No desk or chair may cut a
    walkable area in two — self_check proves that against the save, on every
    storey, rather than trusting the placement.

Sparse on purpose: the building's own blocks are left as air, so Create's
schematicannon can be layered on top. A WorldEdit paste must be `//paste -a`.

NOTES on the measured hooks (design coords, from
`Above and Beyond/region/r.-1.0.mca`, before this build existed):

  storey  walk  ceiling  clean hook columns
  1       1     8        dz 1: dx 3..5, 8, 11..13, 16, 19..21; dz 13/14: dx 2..22;
                         dz 15: dx 3..5, 11..13, 19..21; dz 2..4: dx 16..22
  2       9     16       dz 13/14: dx 2..22; dz 2/3: dx 2..8; dz 1: dx 8, 16
  3       17    24       dz 2..6 and dz 10..14: dx 2..22 (a full ceiling)
  all three storeys: dz 13/14 across dx 2..22, plus the atrium columns

Because the hook set was measured against a save that predates this build, the
layouts below are pinned as literals rather than re-derived: once this file has
been pasted, the world contains the library itself and a live diff would "skip"
every one of its own blocks.

Palette is the requested modded pair plus the building's pale quartz family:
`everycomp:q/biomesoplenty/jacaranda_bookshelf` for books, and
`projectred_illumination:white_inverted_illumar_lamp[lit=true]` for light.

  Caveat, checked against the jars: ProjectRed's *lanterns*
  (`projectred_illumination:*_lantern`) are multipart lights — the mod ships
  them as items with a custom renderer (`MultipartLightProperties`) and no
  blockstate at all, so no schematic or schematicannon can place one. The only
  real ProjectRed light *blocks* are the `<colour>_illumar_lamp` family (33
  `block.` keys in the mod's lang, and the only blockstates in the jar). This
  build therefore uses `white_inverted_illumar_lamp[lit=true]`: the same white
  light with the same "inverted" behaviour (lit with no redstone signal), as a
  placeable block. Swap the LAMP entry in PALETTE for vanilla
  `minecraft:lantern[hanging=true,waterlogged=false]` if you would rather have
  the lantern shape and will place the ProjectRed ones by hand.
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

# --- roles -------------------------------------------------------------------
PALETTE = {
    "shelf":   "everycomp:q/biomesoplenty/jacaranda_bookshelf",
    "lamp":    "projectred_illumination:white_inverted_illumar_lamp[lit=true]",
    "chain":   "minecraft:chain[axis=y,waterlogged=false]",
    "desk":    "minecraft:quartz_block",
    "seat_n":  "minecraft:quartz_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]",
    "seat_s":  "minecraft:quartz_stairs[facing=south,half=bottom,shape=straight,waterlogged=false]",
    "lectern": "minecraft:lectern[facing=west,has_book=true,powered=false]",
    "fern":    "minecraft:potted_azalea_bush",
}

# --- the space, in design coordinates ---------------------------------------
W, H, L = 25, 25, 17          # 3 QC x, 3 QC y, 2 QC z
X0, Y0, Z0 = -184, -56, 288
NAME = "qc_floating_library"
ORIGIN = (0, 0, 0)
VOLUME = ((0, 0, 0), (W - 1, H - 1, L - 1))
REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")

STOREYS = (1, 9, 17)                  # design dy of each storey's walk surface
CEIL = {1: 8, 9: 16, 17: 24}          # design dy of each storey's ceiling slab

# hanging stacks: the one row clear on every storey, plus the top storey's extra
STACK_ROWS = {1: (13,), 9: (13,), 17: (13, 3)}
RUNS_X = ((2, 6), (10, 14), (18, 22))         # one run per bay column

# the atrium: a 4 x 2 grid of columns clear through all three storeys
ATRIUM_X = (6, 10, 14, 18)
ATRIUM_Z = (6, 10)
# one column, top down: (design dy, what). 'shelf3' is a 3-wide bookshelf tier.
COLUMN = ((23, "chain"), (22, "shelf3"), (21, "chain"), (20, "chain"), (19, "lamp"),
          (18, "chain"), (17, "chain"), (16, "chain"), (15, "chain"), (14, "shelf3"),
          (13, "chain"), (12, "chain"), (11, "lamp"), (10, "chain"), (9, "chain"),
          (8, "chain"), (7, "chain"), (6, "shelf3"), (5, "chain"), (4, "chain"),
          (3, "lamp"), (2, "chain"))

# Reading desks, (storey walk, desk x centre, desk z centre). These stand on the
# floor and run along x, each with a chair on either side — so they are only used
# on the ground floor, and only at bay-centred spots the floor search proved will
# not cut a walkable area in two. Every one of them is 5 long with two chairs.
DESKS = ((1, 4, 6), (1, 12, 4), (1, 20, 4), (1, 4, 13), (1, 12, 13), (1, 20, 13))
# Where an on-desk item would land inside the building's own furniture — or in
# one of this library's own atrium chains — the item slides along the desk, or is
# dropped: (dy, x0, z0) -> (lectern x, pot x), either of which may be None.
DESK_OVERRIDES = {(1, 4, 6): (5, None)}

# Hanging desks for the two upper storeys: a tabletop suspended on chains, with
# nothing at all at floor level, because up there the floor is a narrow bridge
# and a standing desk would dam it. (storey walk, x centre, z centre).
HANGING_DESKS = ((9, 4, 3), (9, 4, 14), (9, 12, 14), (9, 20, 14),
                 (17, 4, 4), (17, 12, 4), (17, 20, 4),
                 (17, 4, 12), (17, 12, 12), (17, 20, 12))


def design() -> tuple:
    """-> (build, journal), where journal counts how many times each cell was
    drawn: a cell written twice means the later write silently clobbered the
    earlier one, which is exactly how a flower pot can vanish."""
    journal: dict = {}
    b = schemgen.Build(PALETTE)

    def put(x, y, z, what) -> None:
        cell = (int(x), int(y), int(z))
        journal[cell] = journal.get(cell, 0) + 1
        b.set(x, y, z, what)

    for dy_w in STOREYS:
        C = CEIL[dy_w]

        # --- hanging stacks: two tiers of books on chain hangers -------------
        for dz in STACK_ROWS[dy_w]:
            for a, z in RUNS_X:
                hangers = (a, (a + z) // 2, z)
                for x in hangers:                     # chains up to the ceiling
                    put(x, C - 1, dz, "chain")
                for x in range(a, z + 1):             # upper tier
                    put(x, C - 2, dz, "shelf")
                for x in hangers:                     # chains between the tiers
                    put(x, C - 3, dz, "chain")
                for x in range(a, z + 1):             # lower tier
                    put(x, C - 4, dz, "shelf")
                for x in (a, z):                      # a lamp under each end
                    put(x, C - 5, dz, "lamp")

        # --- reading desks, on the floor bands the building left clear ------
        for dy, x0, z0 in DESKS:
            if dy != dy_w:
                continue
            for x in range(x0 - 2, x0 + 3):
                put(x, dy, z0, "desk")
            lx, px = DESK_OVERRIDES.get((dy, x0, z0), (x0 - 2, x0 + 2))
            put(x0, dy, z0 - 1, "seat_n")             # backrests away from the desk
            put(x0, dy, z0 + 1, "seat_s")
            put(x0, dy + 1, z0, "lamp")               # standing on the desk
            if lx is not None:                        # open book at the west end
                put(lx, dy + 1, z0, "lectern")
            if px is not None:                        # potted, at the east end
                put(px, dy + 1, z0, "fern")

        # --- hanging desks: a tabletop on chains, clear of the floor ---------
        for dy, x0, z0 in HANGING_DESKS:
            if dy != dy_w:
                continue
            for x in range(x0 - 2, x0 + 3):           # tabletop, up out of the way
                put(x, dy + 2, z0, "desk")
            for x in (x0 - 2, x0, x0 + 2):            # chains up to the ceiling
                for y in range(dy + 3, C):
                    put(x, y, z0, "chain")
            put(x0 - 1, dy + 3, z0, "lectern")        # open book on the tabletop
            put(x0 + 1, dy + 3, z0, "lamp")           # its lamp, hanging with it

    # --- the atrium: one long chain per column, tied to the roof ------------
    for dx in ATRIUM_X:
        for dz in ATRIUM_Z:
            for y, what in COLUMN:
                if what == "shelf3":
                    for x in (dx - 1, dx, dx + 1):
                        put(x, y, dz, "shelf")
                else:
                    put(dx, y, dz, what)
    return b, journal


def build_design() -> schemgen.Build:
    return design()[0]


def build() -> schemgen.Build:
    """The shipped design. No skips: the layout was drawn onto the building's
    clean hook columns, so it collides with nothing (asserted below)."""
    return build_design()


def existing_blocks() -> dict:
    """What the space already holds, read-only from the save, in design coords."""
    blocks, _n = worldscan.read_box(REGION_DIR, X0 - 1, X0 + W, Z0 - 1, Z0 + L,
                                    Y0 - 1, Y0 + H + 1)
    return {(x - X0, y - Y0, z - Z0): n for (x, y, z), n in blocks.items()}


def self_check(b: schemgen.Build, old: dict, journal: dict | None = None) -> tuple:
    """-> (fatal problems, collisions with the building's own blocks)."""
    bad, hits = [], []
    for cell, draws in (journal or {}).items():
        if draws > 1:
            bad.append(f"drawn {draws}x — a later write silently clobbered this "
                       f"cell: {cell}")
    for (x, y, z), name in b.blocks.items():
        if not (0 <= x < W and 0 <= y < H and 0 <= z < L):
            bad.append(f"outside the space box: {(x, y, z)} {name}")
        if (x, y, z) in old:
            hits.append(((x, y, z), old[(x, y, z)], name))
        if name.split("[")[0] == "minecraft:flower_pot":
            bad.append(f"bare flower_pot (an empty pot): {(x, y, z)}")

    # Assembly rule: every placed block must hang from / rest on the building or
    # on another placed block. Anchors are cells touching existing geometry above
    # or below; the rest must be 6-connected to an anchor through placed cells.
    anchors = {c for c in b.blocks
               if (c[0], c[1] - 1, c[2]) in old or (c[0], c[1] + 1, c[2]) in old}
    seen, q = set(anchors), collections.deque(anchors)
    while q:
        x, y, z = q.popleft()
        for n in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z),
                  (x, y, z + 1), (x, y, z - 1)):
            if n in b.blocks and n not in seen:
                seen.add(n)
                q.append(n)
    for c in sorted(b.blocks):
        if c not in seen:
            bad.append(f"floating, hangs from nothing: {c} {b.blocks[c]}")

    # Circulation: an area the building lets you walk must stay walkable as one
    # piece. Chains have no collision in game, so only the solid blocks this
    # build adds can dam a passage — a desk or a chair parked in the only gap.
    solid = {c for c, n in b.blocks.items() if n.split("[")[0] != "minecraft:chain"}

    def walk_areas(extra: set, dy_w: int) -> dict:
        obs = set(old) | extra
        live = {(x, z) for x in range(W) for z in range(L)
                if (x, dy_w, z) not in obs and (x, dy_w + 1, z) not in obs
                and (x, dy_w - 1, z) in old}
        lab, n = {}, 0
        for c in sorted(live):
            if c in lab:
                continue
            n += 1
            q = collections.deque([c])
            lab[c] = n
            while q:
                cx, cz = q.popleft()
                for nxt in ((cx + 1, cz), (cx - 1, cz), (cx, cz + 1), (cx, cz - 1)):
                    if nxt in live and nxt not in lab:
                        lab[nxt] = n
                        q.append(nxt)
        return lab

    for dy_w in STOREYS:
        before, after = walk_areas(set(), dy_w), walk_areas(solid, dy_w)
        for area in set(before.values()):
            members = [c for c, a in before.items() if a == area and c in after]
            pieces = {after[c] for c in members}
            if len(pieces) > 1:
                bad.append(f"storey dy {dy_w}: a desk or chair dams a walkable "
                           f"area — {len(members)} floor cells now in "
                           f"{len(pieces)} unreachable pieces")
    return bad, hits


def main() -> int:
    b, journal = design()
    old = existing_blocks()
    bad, hits = self_check(b, old, journal)
    if bad or hits:
        print("SELF-CHECK FAILED:")
        for m in bad[:40]:
            print("  ", m)
        for c, prev, new in hits[:40]:
            print(f"   collides with the building: {c} has {prev}, build wants {new}")
        return 1
    print(f"self-check: clean — {len(b.blocks)} blocks placed")
    print(f"  collisions with the building's own blocks: {len(hits)}")
    for c, prev, _new in hits[:20]:
        print(f"    {c}  building has {prev}")

    kinds = collections.Counter()
    for name in b.blocks.values():
        kinds[name.split("[")[0]] += 1
    print("  by block:")
    for n, k in kinds.most_common():
        print(f"    {k:4d}  {n}")

    for dy_w in STOREYS:
        C = CEIL[dy_w]
        n = sum(1 for (x, y, z) in b.blocks if dy_w <= y <= C - 1)
        print(f"  storey walk dy {dy_w} (world y {Y0 + dy_w}): {n} blocks, "
              f"ceiling dy {C} (world y {Y0 + C})")

    wpath = save_schematic(b)
    npath = save_nbt(b)
    print(f"\npaste/cannon anchor: world ({X0}, {Y0}, {Z0}) — the space's own "
          f"north-west-floor corner")
    print(f"  .schem  {wpath}")
    print(f"  .nbt    {npath}   (Create schematicannon / Litematica, sparse)")
    return 0


def save_schematic(b: schemgen.Build | None = None,
                   directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, volume=VOLUME,
                         mc_version=mc_version,
                         metadata={"Source": "floating library for a 3x2x3 QC space"})


def save_nbt(b: schemgen.Build | None = None,
             directory: str = schemgen.DEFAULT_STRUCTURE_DIR,
             name: str = NAME, include_air: bool = False) -> str:
    b = b or build()
    return schemgen.save_structure(b, name, directory=directory, origin_at=ORIGIN,
                                   include_air=include_air, volume=VOLUME)


if __name__ == "__main__":
    raise SystemExit(main())
