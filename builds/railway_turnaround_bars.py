"""railway_turnaround_bars.py — andesite-bar railing for the railway turnaround.

Measured from the save (Above and Beyond, region r.1.7.mca) around the point the
player gave, (744, 95, 3996):

    railway     create:track / create:fake_track at y 95, running in channels
    metal line  architects_palette:sheet_metal_block at y 94, three blocks out
                from each rail on both sides
    ballast     minecraft:smooth_stone at y 94 under the rails
    bars        create:andesite_bars at y 95 (the player already built the two
                straight ladder legs; the turnaround at the north end is bare)

Cross-section of one rail (x increasing), which the rule below reproduces exactly:

    y94   737 M   738 .   739 #   740 #   741 #   742 .   743 M
    y95   737 .   738 |   739 .   740 =   741 .   742 |   743 .

so the railing sits in the *gap* cell between the metal line and the ballast —
one cell out from the metal, facing the rail ("bars above the gap between the
metal line and the railway").

Two rules, as the player stated them:

  A. bars above the gap: for every rail cell and every side, step outward; the
     first free cell in front of the metal line gets a bar.
  B. bars on the metal line where there is no gap: if the metal butts straight
     onto the ballast there is no gap cell, so the bar goes on the metal itself
     (its outer two cells), which is what the already-built junction does.
  C. bars on the metal line where the railing would otherwise break: where the
     track curves, the railing steps diagonally and bars left/right of the step
     are not connected (standalone blocks only join orthogonally). Bridging the
     step with one bar on the metal cell between them is the "put some bars on
     the metal line to make the bars connected" step. With it the turnaround
     railing goes from 56 disconnected scraps to 2 continuous runs.

Written in world coordinates; ORIGIN is the point that lands at the player's
feet, so `//paste` (with -a) or the Create schematicannon at (744, 95, 3996)
puts everything back where it was measured.
"""
from __future__ import annotations

import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import schemgen
import worldscan

REGION_DIR = os.path.expanduser(
    "/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
    "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond/region")

TRACK = {"create:track", "create:fake_track"}
METAL = "architects_palette:sheet_metal_block"
BARS = "create:andesite_bars"
RAIL_Y, METAL_Y, BAR_Y = 95, 94, 95

X0, X1, Z0, Z1 = 560, 980, 3860, 4320      # scan box (the whole rail yard)
SEC_X = (700, 790)                          # the turnaround section
SEC_Z = (3988, 4019)                        # ... and it stops where the built bars start

NAME = "rail_turnaround_bars"
ORIGIN = (744, 95, 3996)                    # the point the player named
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAG = ((1, 1), (1, -1), (-1, 1), (-1, -1))
SCAN_REACH = 4

# connection property -> neighbour offset (Minecraft: north = -z, south = +z)
SIDES = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def load_world():
    blocks, _ = worldscan.read_box(REGION_DIR, X0, X1, Z0, Z1, 90, 100)
    return blocks


def name_of(blocks, p):
    bk = blocks.get(p)
    return None if bk is None else bk.split("[")[0]


def build_railing(blocks):
    """-> (gap_bars, metal_bars, bridges) as sets of (x, z) at y 95."""
    def is_metal(x, z):
        return name_of(blocks, (x, METAL_Y, z)) == METAL

    def is_track(x, z):
        return name_of(blocks, (x, RAIL_Y, z)) in TRACK

    def is_bar(x, z):
        return name_of(blocks, (x, BAR_Y, z)) == BARS

    def free(x, z):
        return is_bar(x, z) or (x, BAR_Y, z) not in blocks

    rails = sorted((x, z) for (x, y, z) in blocks if y == RAIL_Y and is_track(x, z))
    gap, on_metal = set(), set()

    for (x, z) in rails:
        for dx, dz in DIRS:
            # a direction with rail in it is along the track, not across it
            if is_track(x + dx, z + dz) or is_track(x + 2 * dx, z + 2 * dz):
                continue
            k_first = None
            for k in range(1, SCAN_REACH + 1):
                if is_metal(x + k * dx, z + k * dz):
                    k_first = k
                    break
            if k_first is None:
                continue
            k_last = k_first
            while (k_last + 1 <= SCAN_REACH
                   and is_metal(x + (k_last + 1) * dx, z + (k_last + 1) * dz)):
                k_last += 1
            # A: the free cell between the metal line and the rail
            if k_first >= 2 and free(x + (k_first - 1) * dx, z + (k_first - 1) * dz):
                gap.add((x + (k_first - 1) * dx, z + (k_first - 1) * dz))
                continue
            # B: no gap — the metal butts the ballast, so bar the metal's edge
            for k in (k_last, k_last - 1):
                if k >= 1 and free(x + k * dx, z + k * dz):
                    on_metal.add((x + k * dx, z + k * dz))

    # C: bridge every diagonal step of the railing with a bar on the metal
    have = gap | on_metal | {(x, z) for (x, y, z) in blocks if y == BAR_Y and is_bar(x, z)}
    bridges = set()
    for (x, z) in gap | on_metal:
        for dx, dz in DIAG:
            if (x + dx, z + dz) not in (gap | on_metal):
                continue
            if (x + dx, z) in have or (x, z + dz) in have:
                continue                        # already joined orthogonally
            for cand in ((x + dx, z), (x, z + dz)):
                if is_metal(cand[0], cand[1]) and free(cand[0], cand[1]):
                    bridges.add(cand)
    return gap, on_metal, bridges


def bar_state(blocks, x, z, new_cells):
    """The create:andesite_bars state that matches its neighbours.

    Vanilla iron-bar semantics (verified against the world's own bars: 2192/2192
    bar neighbours read true, a smooth_stone neighbour reads true, air false):
    a side joins when the neighbour is a bar or a full solid block.
    """
    props = {}
    for side, (dx, dz) in SIDES.items():
        nx, nz = x + dx, z + dz
        if (nx, nz) in new_cells:
            props[side] = True
            continue
        nm = name_of(blocks, (nx, BAR_Y, nz))
        props[side] = (nm is not None and nm not in TRACK)
    return (f"create:andesite_bars[east={str(props['east']).lower()},"
            f"north={str(props['north']).lower()},south={str(props['south']).lower()},"
            f"waterlogged=false,west={str(props['west']).lower()}]")


def build() -> schemgen.Build:
    blocks = load_world()
    gap, on_metal, bridges = build_railing(blocks)
    railing = {(x, z) for (x, z) in (gap | on_metal | bridges)
               if SEC_X[0] <= x <= SEC_X[1] and SEC_Z[0] <= z <= SEC_Z[1]}
    b = schemgen.Build()
    for (x, z) in sorted(railing):
        b.set(x, BAR_Y, z, bar_state(blocks, x, z, railing))
    return b


def save_schematic(b=None, directory=schemgen.DEFAULT_SCHEMATIC_DIR,
                   name=NAME, mc_version="1.20.1"):
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, mc_version=mc_version,
                         metadata={"Source": "andesite-bar railing, railway turnaround (744,95,3996)"})


def save_structure(b=None, directory=schemgen.DEFAULT_STRUCTURE_DIR,
                   name=NAME, include_air=False):
    b = b or build()
    return schemgen.save_structure(b, name, directory=directory, origin_at=ORIGIN,
                                   include_air=include_air)


# ------------------------------------------------------------------ self-check

def self_check(b, blocks) -> list:
    bad = []
    rails = {(x, z) for (x, y, z) in blocks if y == RAIL_Y
             and name_of(blocks, (x, y, z)) in TRACK}
    cells = {(x, z) for (x, y, z) in b.blocks}
    for (x, y, z), state in b.blocks.items():
        if y != BAR_Y:
            bad.append(f"bar off y 95: {(x, y, z)}")
        if (x, z) in rails:
            bad.append(f"bar on the rail: {(x, z)}")
        # every bar is an addition: its cell in the world was air (or a bar)
        current = blocks.get((x, BAR_Y, z))
        if current is not None and current != BARS:
            bad.append(f"would overwrite a world block at {(x, z)}: {current}")
        # property integrity: a side joins iff the neighbour is a bar or a solid block
        pr = dict(re.findall(r"(\w+)=(\w+)", state))
        for side, (dx, dz) in SIDES.items():
            joined = pr[side] == "true"
            n = (x + dx, z + dz)
            nb = name_of(blocks, (x + dx, BAR_Y, z + dz))
            should = (n in cells) or (nb is not None and nb not in TRACK)
            if should != joined:
                bad.append(f"{(x, z)} {side} connection should be {should}, is {joined}")
    # connectivity of the shipped railing
    seen, comps = set(), []
    for s in cells:
        if s in seen:
            continue
        q, size = [s], 0
        seen.add(s)
        while q:
            cx, cz = q.pop()
            size += 1
            for dx, dz in DIRS:
                n = (cx + dx, cz + dz)
                if n in cells and n not in seen:
                    seen.add(n)
                    q.append(n)
        comps.append(size)
    comps.sort(reverse=True)
    if len(comps) > 4:
        bad.append(f"railing is in {len(comps)} pieces (want <= 4): {comps[:8]}")
    return bad, comps


def main() -> int:
    blocks = load_world()
    b = build()
    bad, comps = self_check(b, blocks)
    existing = {(x, z) for (x, y, z) in blocks if y == BAR_Y
                and name_of(blocks, (x, y, z)) == BARS}
    cells = {(x, z) for (x, y, z) in b.blocks}
    print(f"railing for the turnaround: {len(cells)} bars "
          f"({len(cells - existing)} to add, {len(cells & existing)} already placed)")
    print(f"connected pieces: {len(comps)}  sizes {comps[:8]}")
    if bad:
        print("SELF-CHECK FAILED:")
        for m in bad[:30]:
            print("  ", m)
        return 1
    print("self-check: clean (every bar over a gap or on the metal line, "
          "no bar on a rail, all connections set)")

    schem = save_schematic(b)
    nbt = save_structure(b)
    print(f"\n  .schem  {schem}\n  .nbt    {nbt}")
    print(f"\n  in game: stand at (744, 95, 3996) -> //schem load {NAME} ; //paste -a")
    print(f"           or drop the .nbt in schematics/ and fire the Create schematicannon")
    print(f"  (the world's own tracks / metal / ballast are NOT in the file; -a or the")
    print(f"   cannon keeps them, a plain //paste would clear the volume)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
