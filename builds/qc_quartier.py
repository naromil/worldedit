"""qc_quartier.py — a small QC quartier: six buildings on a 7x5-cell grid of 7-wide roads.

Composed from two reviewed kits, nothing new invented:

* the road cells are `qcroads_system.road_cell` — the 7-wide negative space, edge course,
  lights on the transverse planes, medallions at the crossings;
* the six buildings are `qc10` designs (academy, cottage, shop, watchtower, gallery,
  greenhouse), one per site, every door on the south face, every south face on a road.

    col  0    1         2    3         4    5         6
    row0 ES   EW        ESW  EW        ESW  EW        SW
    row1 NS   cottage   NS   academy   NS   shop      NS
    row2 NES  EW        +    EW        +    EW        NSW
    row3 NS   watchtwr  NS   greenhs   NS   gallery   NS
    row4 NE   EW        NEW  EW        NEW  EW        NW

The plane rule decides who owns what: a site owns its whole 9x9 (plane and corner posts
included), a road owns only its `area()`.  A qc10 design was drawn as a lone cell and grows
outward (apron, threshold, sills, extruded piers, bay window); **outside its 9x9 a building
keeps only what is at y >= 8** — the coping and the roof eave overhanging the street.  Below
that the outward band is the road's outer lane, and the road is the building's pavement.

The road floor and every building floor are at design y 0, so each doorway steps straight
onto the road's edge course with no threshold.

    python3 builds/qc_quartier.py                 # checks + writes .schem and .nbt
    QC_RENDER=1 python3 builds/qc_quartier.py     # render twin to vision/out/ (vanilla stand-ins)
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import schemgen                                  # noqa: E402
import verify                                    # noqa: E402
import qc10                                      # noqa: E402
import qcroads_system as R                       # noqa: E402

NAME = "qc_quartier"
PITCH = R.PITCH
COLS, ROWS = 7, 5
SITES = {
    (1, 1): "cottage", (3, 1): "academy", (5, 1): "shop",
    (1, 3): "watchtower", (3, 3): "greenhouse", (5, 3): "gallery",
}
OVERHANG_Y = 8          # outside its 9x9 a building keeps only blocks at y >= this
ORIGIN = (2 * PITCH + 4, 1, 2 * PITCH + 4)   # centre of the west crossing, walk level

# render-only stand-ins (Rechiseled draws as slivers offline); the .schem keeps the real ids
SUB = {
    R.PAVING: "minecraft:polished_andesite",
    R.EDGE: "minecraft:deepslate_tiles",
    R.MEDALLION: "minecraft:polished_diorite",
}
DIRS = {"N": (0, -1), "S": (0, 1), "W": (-1, 0), "E": (1, 0)}


def is_road(bx, bz):
    return 0 <= bx < COLS and 0 <= bz < ROWS and (bx, bz) not in SITES


def masks():
    """(bx, bz) -> arm string for every road cell: an arm wherever the neighbour is road."""
    out = {}
    for bz in range(ROWS):
        for bx in range(COLS):
            if is_road(bx, bz):
                out[(bx, bz)] = "".join(s for s in R.ORDER
                                        if is_road(bx + DIRS[s][0], bz + DIRS[s][1]))
    return out


def site_blocks(design):
    """A qc10 design, trimmed to its own 9x9 below the eaves."""
    return {(x, y, z): s for (x, y, z), s in qc10.DESIGNS[design]().items()
            if (0 <= x <= 8 and 0 <= z <= 8) or y >= OVERHANG_Y}


def compose():
    """-> (blocks, owner, clashes); owner maps each position to the cell that wrote it."""
    blocks, owner, clashes = {}, {}, []

    def put(p, s, who):
        if p in blocks and blocks[p] != s:
            clashes.append((p, owner[p], blocks[p], who, s))
        blocks[p] = s
        owner[p] = who

    for (bx, bz), mask in masks().items():
        for (x, y, z), s in R.road_cell(mask).blocks.items():
            put((bx * PITCH + x, y, bz * PITCH + z), s, ("road", bx, bz))
    for (bx, bz), design in SITES.items():
        for (x, y, z), s in site_blocks(design).items():
            put((bx * PITCH + x, y, bz * PITCH + z), s, (design, bx, bz))
    return blocks, owner, clashes


def self_check():
    blocks, owner, clashes = compose()
    bad = [f"clash at {p}: {a} {sa} vs {b} {sb}" for p, a, sa, b, sb in clashes]
    m = masks()

    # every arm faces an arm (the network tiles)
    for (bx, bz), mask in m.items():
        for s in mask:
            nb = (bx + DIRS[s][0], bz + DIRS[s][1])
            if R.OPPOSITE[s] not in m.get(nb, ""):
                bad.append(f"road {(bx, bz)} opens {s} into {nb}, which does not open back")

    # nothing below the eaves on a road's surface lane except the road itself
    road_xz = {(x, z) for (x, y, z), o in owner.items() if o[0] == "road"}
    for (x, y, z), o in owner.items():
        if o[0] != "road" and (x, z) in road_xz and y < OVERHANG_Y:
            bad.append(f"{o[0]} block over the road at {(x, y, z)}")

    # every straight road cell is 7 wide on every row across it
    for (bx, bz), mask in m.items():
        if not R.is_straight(mask):
            continue
        rows = ([[(bx * PITCH + x, bz * PITCH + z) for x in range(9)] for z in range(9)]
                if set(mask) == {"N", "S"}
                else [[(bx * PITCH + x, bz * PITCH + z) for z in range(9)] for x in range(9)])
        for r in rows:
            n = sum(1 for p in r if p in road_xz)
            if n != R.ROAD_W:
                bad.append(f"street {(bx, bz)} is {n} wide at {r[0]}")

    # one connected road network
    seen, todo = set(), [min(road_xz)]
    while todo:
        p = todo.pop()
        if p in seen or p not in road_xz:
            continue
        seen.add(p)
        todo += [(p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)]
    if seen != road_xz:
        bad.append(f"road network split: {len(seen)} of {len(road_xz)} reachable")

    # every door opens onto road: the cell outside the doorway is road, feet and head free
    for (bx, bz), design in SITES.items():
        x, z = bx * PITCH + 4, bz * PITCH + 8
        if (x, 1, z) in blocks or (x, 2, z) in blocks:
            bad.append(f"{design}: doorway at {(x, 1, z)} is not open")
        if (x, z + 1) not in road_xz or (x, 1, z + 1) in blocks or (x, 2, z + 1) in blocks:
            bad.append(f"{design}: no clear road in front of the door at {(x, 0, z + 1)}")

    # the anchor is standable: solid underfoot, feet and head free
    ax, ay, az = ORIGIN
    if (ax, ay - 1, az) not in blocks or (ax, ay, az) in blocks or (ax, ay + 1, az) in blocks:
        bad.append(f"anchor {ORIGIN} is not standable")

    # no bare ids
    bad += [f"bare id {s}" for s in {s for s in blocks.values() if ":" not in s.split("[")[0]}]
    return bad, blocks, road_xz


def build() -> schemgen.Build:
    blocks, _, _ = compose()
    render = os.environ.get("QC_RENDER") == "1"
    b = schemgen.Build()
    for (x, y, z), s in blocks.items():
        b.set(x, y, z, SUB.get(s, s) if render else s)
    return b


def save_schematic(b: schemgen.Build | None = None,
                   directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str = NAME, mc_version: str = "1.20.1") -> str:
    b = b or build()
    return schemgen.save(b, name, directory=directory, origin_at=ORIGIN, mc_version=mc_version)


def main():
    bad, blocks, road_xz = self_check()
    print(f"quartier: {COLS}x{ROWS} cells, {len(SITES)} buildings, "
          f"{len(masks())} road cells ({len(road_xz)} road columns), {len(blocks)} blocks")
    for (bx, bz), d in sorted(SITES.items(), key=lambda t: (t[0][1], t[0][0])):
        print(f"  site {(bx, bz)} {d:<11} {len(site_blocks(d)):>5} blocks")
    for v in bad[:15]:
        print("  !", v)
    print("self-check", "OK" if not bad else f"FAIL ({len(bad)})")
    if bad:
        return 1

    if os.environ.get("QC_RENDER") == "1":
        out = os.path.join(os.path.dirname(HERE), "vision", "out")
        os.makedirs(out, exist_ok=True)
        path = save_schematic(directory=out)
        print("render twin:", path)
        return 0

    b = build()
    path = save_schematic(b)
    dec = verify.decode(path)
    mn, _, _ = b.bounds()
    got = {p: s for p, s in dec["blocks"].items() if s != "minecraft:air"}
    want = {(x - mn[0], y - mn[1], z - mn[2]): s for (x, y, z), s in b.blocks.items()}
    print("decode", "OK" if got == want else "MISMATCH", f"{len(got)}/{len(want)}")
    nbt = schemgen.save_structure(b, NAME, origin_at=ORIGIN)
    d = verify.decode_structure(nbt)
    n = len([s for s in d["blocks"].values() if s != "minecraft:air"])
    print("nbt   ", "OK" if n == len(b.blocks) else "MISMATCH", f"{n}/{len(b.blocks)}", nbt)
    print("anchor (design):", ORIGIN, " world-min corner sits at Offset from the paste point")
    return 0 if got == want else 1


if __name__ == "__main__":
    raise SystemExit(main())
