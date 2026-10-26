"""save_qcroads_system.py — write the QC road system's tiles, prove every file, tile the demo.

    python3 builds/save_qcroads_system.py [--nbt] [--twin DIR]

For every tile in qcroads_system.TILES, plus the demo district: draw it, assert the contract
block by block, save it into the instance's WorldEdit schematic folder, decode the file again
with the independent reader, and require the decoded block map to equal the drawn one exactly.

The files hold **only the road** — no air padding over the buildings' planes. The paste anchor
is still the cell's centre at walk level (`origin_at=(4,1,4)`), carried by the `.schem` Offset,
so `//paste` standing in the middle of the cell puts the road where it belongs and touches
nothing else. A 9x9x1 box of air would be a claim on the buildings' planes; this file has none.

`--twin DIR` also writes a render-only copy with the Rechiseled ids swapped for vanilla blocks
(that family resolves to no geometry offline), which is what `vision.py` draws; the .schem in
the game folder always carries the real ids.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import schemgen                                  # noqa: E402
import verify                                    # noqa: E402
import qcroads_system as R                       # noqa: E402

SUB = {
    # Rechiseled draws every variant through its own model layer, which the offline renderer
    # cannot evaluate: the picture would be a slab sliver per block.  The stand-ins are picked
    # for contrast between courses (carriageway / edge / inlay), not for likeness; the saved
    # .schem keeps the real ids.
    R.PAVING: "minecraft:polished_andesite",
    R.EDGE: "minecraft:deepslate_tiles",   # darker than the paving, so the edge reads in a render
    R.MEDALLION: "minecraft:polished_diorite",
}

ANCHOR = (4, 1, 4)          # the cell centre at walk level: stand in the middle of the road


def write(name, blocks, anchor, want_nbt, twin_dir):
    build = schemgen.Build()
    for (x, y, z), s in blocks.items():
        build.set(x, y, z, s)
    path = schemgen.save(build, name, origin_at=anchor)

    dec = verify.decode(path)
    got = {p: s for p, s in dec["blocks"].items() if s != "minecraft:air"}
    mn = (min(p[0] for p in blocks), min(p[1] for p in blocks), min(p[2] for p in blocks))
    want = {(x - mn[0], y - mn[1], z - mn[2]): s for (x, y, z), s in blocks.items()}
    ok = got == want
    if not ok:
        print(f"  ! decode MISMATCH missing {len(set(want)-set(got))} "
              f"extra {len(set(got)-set(want))} "
              f"differing {sum(1 for p in set(want)&set(got) if want[p]!=got[p])}")

    if want_nbt:
        nbt = schemgen.save_structure(build, name, origin_at=anchor)
        d = verify.decode_structure(nbt)
        n_ok = len({p for p, s in d["blocks"].items() if s != "minecraft:air"}) == len(blocks)
        print(f"  nbt  {'OK  ' if n_ok else 'FAIL'} {os.path.basename(nbt)} "
              f"{os.path.getsize(nbt)/1024:.1f} KiB")

    if twin_dir:
        tbuild = schemgen.Build()
        for (x, y, z), s in blocks.items():
            tbuild.set(x, y, z, SUB.get(s, s))
        tpath = schemgen.save(tbuild, name, directory=twin_dir, origin_at=anchor)
        print(f"  twin {os.path.basename(tpath)}")
    return ok, path


def main():
    want_nbt = "--nbt" in sys.argv
    twin_dir = None
    if "--twin" in sys.argv:
        twin_dir = sys.argv[sys.argv.index("--twin") + 1]
        os.makedirs(twin_dir, exist_ok=True)

    bad = 0
    print("== tiles (every rotation baked, road only) ==")
    for name, arms in R.TILES:
        v = R.check_piece(name, arms)
        if v:
            bad += 1
            print(f"{name}: contract FAIL")
            for x in v[:5]:
                print("  !", x)
        blocks = R.road_cell(arms).blocks
        ok, _ = write(name, blocks, ANCHOR, want_nbt, twin_dir)
        bad += 0 if ok else 1
        print(f"  {name:<16} arms {arms:<4} {len(blocks):>3} road cells  "
              f"{'OK' if ok else 'FAIL'}")

    print("\n== demo district (6x6 cells) ==")
    checks, dblocks, cells, nwalk = R.check_district()
    for c in checks[:10]:
        print("  !", c)
    bad += len(checks)
    print(f"  {len(cells)} road cells, {len(dblocks)} road blocks, every row across every "
          f"street {R.ROAD_W} wide, tiling {'OK' if not checks else 'FAIL'}")
    ok, _ = write("qcs_district", dblocks, ANCHOR, want_nbt, twin_dir)
    bad += 0 if ok else 1

    print("\nALL WRITTEN AND READ BACK IDENTICALLY" if not bad else f"\n{bad} PROBLEM(S)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
