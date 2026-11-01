"""cape_haven_qc_merged.py — the nine Cape Haven QC complexes merged into three files.

Each file is one box: the union of its members' boxes, holding the finished town
(`cape_haven_qc_town.town()`), so it is still a plain `//paste`.  The grouping is the smallest
total volume whose three boxes contain no block entity and no rail track (y95); no two-file
grouping manages that.  The nine single-complex files stay valid alternatives.

    CAPE_QC_REGION=<copy of region/> python3 builds/cape_haven_qc_merged.py
    CAPE_QC_REGION=<copy> CAPE_MERGED=<group> python3 check_build.py builds/cape_haven_qc_merged.py \
        --swap create: --swap amendments: --swap biomesoplenty: --swap thermal: \
        --swap supplementaries: --swap quark:

Set CAPE_QC_REGION to a copy made *before* the town is pasted: the plan is read from the save.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import cape_haven_qc_town as T                   # noqa: E402
import schemgen                                  # noqa: E402
import verify                                    # noqa: E402
import worldscan                                 # noqa: E402

T.REGION = os.environ.get("CAPE_QC_REGION", T.REGION)

GROUPS = {
    "westgate": ("westgate_hall", "westgate_house"),
    "midtown": ("market_row", "westgate_terrace", "south_inn"),
    "east_harbour": ("harbour", "east_quarter", "east_store_north", "east_store_south"),
}


def box(group):
    boxes = [T.complex_(n).box() for n in GROUPS[group]]
    return (tuple(min(b[0][i] for b in boxes) for i in range(3)),
            tuple(max(b[1][i] for b in boxes) for i in range(3)))


def inside(p, mn, mx):
    return all(mn[i] <= p[i] <= mx[i] for i in range(3))


def block_entities(mn, mx):
    """Real block entities in the box, plus chunks the save does not have (they would read as air)."""
    found, missing = [], []
    for cx in range(mn[0] >> 4, (mx[0] >> 4) + 1):
        for cz in range(mn[2] >> 4, (mx[2] >> 4) + 1):
            path = os.path.join(T.REGION, f"r.{cx >> 5}.{cz >> 5}.mca")
            with open(path, "rb") as fh:
                doc = worldscan.chunk_nbt(fh.read(), cx, cz)
            if doc is None:
                missing.append((cx, cz))
                continue
            for e in doc.get("block_entities") or []:
                if inside((e["x"], e["y"], e["z"]), mn, mx):
                    found.append((e["x"], e["y"], e["z"], e["id"]))
    return found, missing


def anchor(group):
    """First member's door cell that is still standable in the finished town."""
    t = T.town()
    for n in GROUPS[group]:
        x, y, z = T.complex_(n).anchor()
        if (x, y, z) not in t and (x, y + 1, z) not in t and (x, y - 1, z) in t:
            return (x, y, z)
    raise SystemExit(f"{group}: no standable anchor")


def check(group):
    """The box must be safe to paste, and agree with every member's own closed() file."""
    mn, mx = box(group)
    t = T.town()
    bad = []
    found, missing = block_entities(mn, mx)
    if found:
        bad.append(f"block entities {found[:4]}")
    if missing:
        bad.append(f"ungenerated chunks {missing[:4]}")
    risky = [(p, s) for p, s in T.world().items()
             if inside(p, mn, mx) and any(k in s for k in T.BLOCK_ENTITY)]
    if risky:
        bad.append(f"block-entity names {risky[:4]}")
    for n in GROUPS[group]:
        c = T.complex_(n)
        closed, _ = c.closed()
        cmn, cmx = c.box()
        for x in range(cmn[0], cmx[0] + 1):
            for y in range(cmn[1], cmx[1] + 1):
                for z in range(cmn[2], cmx[2] + 1):
                    if closed.get((x, y, z)) != t.get((x, y, z)):
                        bad.append(f"{n} {(x, y, z)}: {closed.get((x, y, z))} / {t.get((x, y, z))}")
    return bad


# --- module interface for check_build.py (one group at a time, CAPE_MERGED=<group>) --------

def _selected():
    return os.environ.get("CAPE_MERGED", "westgate")


NAME = "cape_haven_qc_merged_" + _selected()
ORIGIN = None


def build(group=None) -> schemgen.Build:
    global ORIGIN
    group = group or _selected()
    mn, mx = box(group)
    b = schemgen.Build()
    for p, s in T.town().items():
        if inside(p, mn, mx):
            b.set(*p, s)
    ORIGIN = anchor(group)
    return b


def save_schematic(b: schemgen.Build | None = None,
                   directory: str = schemgen.DEFAULT_SCHEMATIC_DIR,
                   name: str | None = None, mc_version: str = "1.20.1") -> str:
    group = _selected()
    b = b or build(group)
    return schemgen.save(b, name or ("cape_haven_qc_merged_" + group), directory=directory,
                         origin_at=anchor(group), mc_version=mc_version, volume=box(group))


def main():
    failed = bool(T.cross_check())
    for group in GROUPS:
        mn, mx = box(group)
        bad = check(group)
        for v in bad[:12]:
            print("   !", v)
        failed |= bool(bad)
        print(f"{group:<13} box {mn}..{mx}  {'OK' if not bad else 'FAIL'}")
    if failed:
        print("check FAIL")
        return 1
    ok = True
    for group in GROUPS:
        os.environ["CAPE_MERGED"] = group
        b = build(group)
        mn, _ = box(group)
        path = schemgen.save(b, "cape_haven_qc_merged_" + group, origin_at=anchor(group),
                             volume=box(group))
        got = {p: s for p, s in verify.decode(path)["blocks"].items() if s != "minecraft:air"}
        want = {(x - mn[0], y - mn[1], z - mn[2]): s for (x, y, z), s in b.blocks.items()}
        same = got == want
        ok &= same
        a = anchor(group)
        print(f"  decode {group:<13} {'OK' if same else 'MISMATCH'} {len(got)}/{len(want)}"
              f"   /tp @s {a[0]} {a[1]} {a[2]}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
