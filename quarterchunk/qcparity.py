"""qcparity.py: sample plans built by qckit, written as fixtures for QCCore's parity test (#130).

QCCore (`~/Projects/QCCore`) is a Java port of qckit, kept in step by hand.  This script builds a
few small sample plans here, the reference, and writes for each

    <name>.qcplan.json   the plan file (qckit/qcplan.py), what QCCore loads
    <name>.blocks.json.gz  {"x,y,z": block state} in QCCore's plan coordinates (qckit y + 8)

into QCCore's test resources.  QCCore's `QcParityTest` builds every plan file there with its own
port and compares block for block, so a rule that drifts between the two copies fails the
QCCore build instead of turning up in a bug hunt.  Decor is left out: the two seed their props
differently.  Re-run after a qckit rule change, then run `./gradlew build` in QCCore:

    python3 quarterchunk/qcparity.py                      # -> QCCore common/src/test/resources/qcparity
    python3 quarterchunk/qcparity.py --out DIR --only NAME

Every sample has blocks for every role it reaches and nothing a plan file cannot carry
(no finish=, facade_at, ...): `to_qcplan()["unsupported"]` must be empty.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qckit import Plan, qcplan, soften                              # noqa: E402

DEFAULT_OUT = os.path.expanduser("~/Projects/QCCore/common/src/test/resources/qcparity")

STONE = {
    "frame": "minecraft:stripped_spruce_log", "beam": "minecraft:spruce_log",
    "quoin": "minecraft:polished_andesite", "floor": "minecraft:spruce_planks",
    "wall": "minecraft:bricks", "wall_upper": "minecraft:white_terracotta",
    "glass": "minecraft:glass_pane", "row": "minecraft:brick_stairs",
    "coping": "minecraft:stone_brick_stairs", "roof": "minecraft:dark_oak_stairs",
    "roof_slab": "minecraft:dark_oak_slab", "roof_full": "minecraft:dark_oak_planks",
    "sill": "minecraft:spruce_slab", "capital": "minecraft:chiseled_stone_bricks",
    "light": "minecraft:shroomlight", "hang": "minecraft:lantern",
    "door": "minecraft:spruce_door", "parapet": "minecraft:brick_wall",
    "flight": "minecraft:spruce_stairs", "plinth": "minecraft:stone_bricks",
    "bed": "minecraft:moss_block", "plant": "minecraft:azalea",
    "shutter": "minecraft:spruce_trapdoor", "rail": "minecraft:spruce_fence",
    "wall_mix": {"minecraft:cracked_stone_bricks": 0.15},
}
PALE = dict(STONE, wall="minecraft:calcite", wall_upper="minecraft:calcite",
            quoin="minecraft:smooth_quartz", roof="minecraft:deepslate_tile_stairs",
            roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
            row="minecraft:quartz_stairs", coping="minecraft:quartz_stairs",
            wall_mix=None, shutter=None)
STREET = {"floor": {1: "minecraft:polished_granite", 2: "minecraft:packed_mud",
                    3: "minecraft:packed_mud", 4: "minecraft:mud_bricks"},
          "joint": {1: "minecraft:shroomlight"}, "over": None,
          "post": {1: ["minecraft:stone_brick_wall", "minecraft:lantern"]},
          "medallion": "minecraft:polished_granite", "centre": "minecraft:shroomlight"}


def row_of_houses():
    """Three plain templates side by side on a street: pieces, party planes, hip roofs."""
    p = Plan("row_of_houses")
    p.map("""
        ##########
        #AABBBCCC#
        #AABBBCCC#
        ##########
    """)
    p.road("#", blocks=STREET)
    p.building("A", "house", blocks=STONE, storeys=2)
    p.building("B", "shop", blocks=PALE, storeys=3)
    p.building("C", "tower", blocks=STONE, storeys={(6, 1): 4, (7, 1): 4, (8, 1): 2,
                                                    (6, 2): 3, (7, 2): 3, (8, 2): 2})
    return p


def piece_templates():
    """The piece templates: rhythms, end bays, portals, a gable and a garden roof."""
    p = Plan("piece_templates")
    p.map("""
        ###########
        #TTTT#VVV##
        #TTTT#VVV#
        ######MMMM#
        ######MMMM#
        ###########
    """)
    p.road("#", blocks=STREET)
    p.building("T", "townhouse", blocks=STONE, storeys=3, roof="gable", roof_axis="x")
    p.building("V", "villa", blocks=PALE, storeys=2)
    p.building("M", "manor", blocks=STONE, storeys=2, roof="mansard")
    return p


def open_hall():
    """A hall with a hollow middle and a floorless storey: the bigger rooms."""
    p = Plan("open_hall")
    p.map("""
        #######
        #HHHHH#
        #HHHHH#
        #HHHHH#
        #HHHHH#
        #HHHHH#
        #######
    """)
    p.road("#", blocks=STREET)
    p.building("H", "hall", blocks=STONE, storeys=3, hollow={(3, 3): (0, 3)},
               floorless={(1, 1): (1, 2)}, hollow_top="roof", roof="gable")
    return p


def partitions_and_doors():
    """Party overrides (open, wall, gate) and a listed door; plinth and lights."""
    p = Plan("partitions_and_doors")
    p.map("""
        #######
        #RRRRR#
        #RRRRR#
        #######
    """)
    p.road("#", blocks=STREET)
    p.building("R", "qc_raw", blocks=PALE, storeys=2, roof="flat", lights="centre", stairs=True,
               party={(1, 1, "E"): "open", (3, 1, 1, "S"): "wall", (4, 2, "E"): "gate"},
               doors=[(5, 2, "S"), (1, 1, "N")], door_width=1)
    return p


def thick_piers_and_crossing():
    """Thick columns standing on the road, a warehouse and a workshop round a crossing."""
    p = Plan("thick_piers_and_crossing")
    p.map("""
        ...#....
        .WW#KKK.
        .WW#KKK.
        ########
        .LL#....
        .LL#....
    """)
    p.road("#", blocks=STREET)
    p.building("W", "warehouse", blocks=STONE, storeys=2, piers="thick")
    p.building("K", "workshop", blocks=PALE, storeys=2)
    p.building("L", "loft", blocks=PALE, storeys=3)
    return p


def bridge_span():
    """A building bridging a street on its second storey (a span)."""
    p = Plan("bridge_span")
    p.map("""
        .......
        .AA#BB.
        .AA#BB.
        ###.###
    """)
    p.road("#", blocks=STREET)
    p.building("A", "house", blocks=STONE, storeys=3)
    p.building("B", "library", blocks=PALE, storeys=3,
               span={(3, 1): (1, 3), (3, 2): (1, 3)})
    return p


def softened_columns():
    """Thick columns with their ends softened (#161): column_base / column_cap, through
    soften() as finish= on a stepped gate spanning a street (caps where a run ends under
    the span or a setback, a two-block base on the ground, one on the terraces) and as roles
    in blocks= on a flat-roofed house."""
    p = Plan("softened_columns")
    p.map("""
        .......
        .TT#TT.
        .TT#TT.
        ###.###
        .HH....
    """)
    p.road("#", blocks=STREET)
    p.building("T", "hall", blocks=STONE, piers="thick", roof="flat",
               storeys={(1, 1): 3, (2, 1): 4, (1, 2): 3, (2, 2): 4,
                        (4, 1): 4, (5, 1): 3, (4, 2): 4, (5, 2): 3},
               span={(3, 1): (2, 4), (3, 2): (2, 4)},
               finish=soften(cap="minecraft:mud_brick_stairs",
                             base="minecraft:mossy_stone_bricks"))
    p.building("H", "house", blocks={**PALE, "column_cap": "minecraft:spruce_stairs",
                                      "column_base": "minecraft:tuff"},
               storeys=2, piers="thick", roof="flat")
    return p


SAMPLES = [row_of_houses, piece_templates, open_hall, partitions_and_doors,
           thick_piers_and_crossing, bridge_span, softened_columns]


def blocks(p):
    """The plan's blocks in QCCore's plan coordinates, decor left out."""
    return {f"{x},{y + 8},{z}": s for (x, y, z), s in sorted(p.blocks.items())
            if p.owner.get((x, y, z)) != "decor"}


def write(sample, out):
    p = sample().build()
    if p.problems:
        raise SystemExit(f"{p.name}: {p.problems[:4]}")
    d = qcplan.to_qcplan(p)
    if d["unsupported"]:
        raise SystemExit(f"{p.name}: a parity sample must carry over whole: {d['unsupported']}")
    with open(os.path.join(out, p.name + ".qcplan.json"), "w") as f:
        json.dump(d, f, indent=1)
        f.write("\n")
    bl = blocks(p)
    # gzip, fixed mtime: the same blocks give the same bytes, so git sees no change
    with open(os.path.join(out, p.name + ".blocks.json.gz"), "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
            f.write(json.dumps(bl, separators=(",", ":"), sort_keys=True).encode())
    print(f"{p.name}: {len(d['buildings'])} buildings, {len(bl)} blocks")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--only", help="one sample by name")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for s in SAMPLES:
        if not a.only or s.__name__ == a.only:
            write(s, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
