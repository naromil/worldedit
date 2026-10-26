"""othplein_roads_extract.py — pull the QC street cells of Othplein floors y110/118/126
out of the live save as schematics, with the buildings left behind (read-only on the save).

    cd ~/Tools/worldedit && python3 builds/othplein_roads_extract.py

A cell is a street exactly as `roadscan.py` (quarterchunk skill) defines it: >= 40 of the
81 blocks of the floor plane are in the paving family, and the cell is walled on at most
two of its four sides. A cell walled on three sides is a room with a paved floor.

For every street cell the whole 9x9 footprint is carried for that storey (local y0..y7) —
the street has no ceiling of its own, the storey above is its ceiling. The shared boundary
plane is one block thick and holds the pier / kerb course / the building's wall face, so it
comes along; nothing of a building's interior or its outward skin does.

Writes, into the instance's config/worldedit/schematics/:
    othplein_roads_fl7-9.schem     the three storeys stacked, y110..133
    othplein_roads_fl7_y110.schem  one per storey (for a plan render)
    othplein_roads_fl8_y118.schem
    othplein_roads_fl9_y126.schem
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
sys.path.insert(0, TREE)
sys.path.insert(0, os.path.join(TREE, "quarterchunk"))
sys.path.insert(0, os.path.expanduser(
    "~/.hermes/skills/gaming/quarterchunk-buildings/scripts"))

import schemgen                                    # noqa: E402
import verify                                      # noqa: E402
from qcsurvey import read_box, short               # noqa: E402
import roadscan                                    # noqa: E402  (paved(), PAVING)

WORLD = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
         "CABIN- Create Above & Beyond In Newer/minecraft/saves/Above and Beyond")
REGION = os.path.join(WORLD, "region")

# the Othplein column's own lattice: x%8==0, z%8==0, floors y%8==6
X0, X1 = -200, -64
Z0, Z1 = 248, 376
AX, AZ = 0, 0
STOREYS = [(7, 110), (8, 118), (9, 126)]      # (floor number, floor y)


def cell_map(blocks, floor):
    """-> {(i,k): 'S'|'b'|'B'|'.'} for every lattice cell of one storey."""
    i0, i1 = (X0 - AX) // 8, (X1 - AX) // 8
    k0, k1 = (Z0 - AZ) // 8, (Z1 - AZ) // 8

    def at(i, k, x, y, z):
        return blocks.get((AX + 8 * i + x, floor + y, AZ + 8 * k + z))

    out = {}
    for i in range(i0, i1 + 1):
        for k in range(k0, k1 + 1):
            pave = sum(1 for x in range(9) for z in range(9)
                       if at(i, k, x, 0, z) and roadscan.paved(at(i, k, x, 0, z)))
            if pave == 0:
                out[(i, k)] = "."
                continue
            walled = 0
            for side in "NSWE":
                xs = range(1, 8) if side in "NS" else [0 if side == "W" else 8]
                zs = range(1, 8) if side in "WE" else [0 if side == "N" else 8]
                n = sum(1 for x in xs for z in zs for y in (1, 2, 3) if at(i, k, x, y, z))
                walled += n >= 12
            out[(i, k)] = ("S" if pave >= 40 and walled <= 2
                           else "b" if pave >= 40 else "B")
    return out, (i0, i1, k0, k1)


def main() -> int:
    combined = schemgen.Build()
    summary = {}
    maps = {}

    for floor_no, floor in STOREYS:
        blocks = read_box(REGION, X0, X1, Z0, Z1, floor, floor + 7)
        cells, span = cell_map(blocks, floor)
        street = {c for c, v in cells.items() if v == "S"}
        maps[floor] = (cells, span)

        print(f"\n=== floor {floor} (storey {floor_no})  cells i {span[0]}..{span[1]} "
              f"k {span[2]}..{span[3]}")
        for i in range(span[0], span[1] + 1):
            print(f" i={i:3d} " + "".join(cells[(i, k)] for k in
                                          range(span[2], span[3] + 1)))
        print(" legend: S street  b built+paved  B built  . nothing")

        b = schemgen.Build()
        n = 0
        for (x, y, z), state in blocks.items():
            if (x // 8, z // 8) not in street:
                continue            # a building cell (or nothing at all)
            b.set(x, y, z, state)
            combined.set(x, y, z, state)
            n += 1

        name = f"othplein_roads_fl{floor_no}_y{floor}"
        path = schemgen.save(b, name, origin_at=(X0, floor, Z0),
                             volume=((X0, floor, Z0), (X1, floor + 7, Z1)),
                             metadata={"floors": f"Othplein storey {floor_no}, floor y{floor}",
                                       "cells": f"{len(street)} street cells"})
        # prove the file: decode it, drop air, compare with what was drawn
        got = verify.decode(path)
        got_blocks = {p: s for p, s in got["blocks"].items() if s != "minecraft:air"}
        # decode() is in region-local space: design - (X0, floor, Z0)
        same = got_blocks == {(x - X0, y - floor, z - Z0): s
                              for (x, y, z), s in b.blocks.items()}
        print(f" street cells {len(street)}  blocks {n}  states {len(set(b.blocks.values()))}")
        print(f" -> {os.path.basename(path)}  decode {len(got_blocks)} "
              f"{'OK identical' if same else 'MISMATCH'}")
        summary[f"y{floor}"] = dict(storey=floor_no, cells=len(street), blocks=n,
                                    states=len(set(b.blocks.values())), file=path,
                                    decode=len(got_blocks), roundtrip=bool(same))

    name = "othplein_roads_fl7-9"
    y0, y1 = STOREYS[0][1], STOREYS[-1][1] + 7
    path = schemgen.save(combined, name, origin_at=(X0, y0, Z0),
                         volume=((X0, y0, Z0), (X1, y1, Z1)),
                         metadata={"floors": "Othplein storeys 7-9 (floor y110/118/126)",
                                   "kind": "road cells only — buildings left behind"})
    got = verify.decode(path)
    got_blocks = {p: s for p, s in got["blocks"].items() if s != "minecraft:air"}
    same = got_blocks == {(x - X0, y - y0, z - Z0): s
                          for (x, y, z), s in combined.blocks.items()}
    print(f"\n=== stacked {y0}..{y1}: {len(combined.blocks)} blocks, "
          f"{len(set(combined.blocks.values()))} states")
    print(f" -> {os.path.basename(path)}  decode {len(got_blocks)} "
          f"{'OK identical' if same else 'MISMATCH'}")
    print(" size:", got["dims"], " offset:", got.get("offset"))
    summary["stack"] = dict(y0=y0, y1=y1, blocks=len(combined.blocks),
                            states=len(set(combined.blocks.values())), file=path,
                            decode=len(got_blocks), roundtrip=bool(same),
                            size=list(got["dims"]), offset=got.get("offset"))

    with open(os.path.join(HERE, "othplein_roads_extract.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    print("\nsummary -> builds/othplein_roads_extract.json")
    return 0 if all(v["roundtrip"] for v in summary.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
