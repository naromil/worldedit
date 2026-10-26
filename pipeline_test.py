"""pipeline_test.py — build a marker structure, save it, and self-verify."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schemgen
import verify

OUT = os.environ.get("SCHEM_DIR") or schemgen.DEFAULT_SCHEMATIC_DIR

b = schemgen.Build()
# 7 wide (X) x 4 deep (Z), walls 3 high, gable roof, all in 1.20.1-valid blocks
b.fill((0, 0, 0), (6, 0, 3), "minecraft:stone_bricks")          # floor
b.walls((0, 0, 0), (6, 2, 3), "minecraft:oak_planks")            # walls
b.gable_roof((0, 3, 0), (6, 3, 3), "minecraft:dark_oak_planks", axis="x", fill_ends=True)
b.fill((2, 1, 1), (4, 2, 2), "minecraft:glass")                  # carve windows-ish
# orientation markers: gold at the design origin, emerald along +X, diamond along +Z
b.set(0, 0, 0, "minecraft:gold_block")
b.fill((1, 1, 0), (2, 1, 0), "minecraft:emerald_block")
b.fill((0, 1, 1), (0, 1, 2), "minecraft:diamond_block")
b.set(6, 1, 0, "minecraft:redstone_block")   # far corner on X
b.set(0, 1, 3, "minecraft:lapis_block")      # far corner on Z
b.set(6, 1, 3, "minecraft:coal_block")       # far corner X+Z

path = schemgen.save(b, "hermes_pipeline_test", directory=OUT, mc_version="1.20.1")

d = verify.decode(path)
assert d["version"] == 2, d["version"]
assert d["data_version"] == 3465, d["data_version"]
assert d["dims"] == (7, 5, 4), d["dims"]
assert d["offset"] == (0, 0, 0), d["offset"]

# round-trip: the file must decode to exactly what we drew
missing = {k: v for k, v in b.blocks.items() if d["blocks"].get(k) != v}
extra = {k: v for k, v in d["blocks"].items() if b.blocks.get(k) != v}
assert not missing, f"lost on write: {list(missing.items())[:5]}"
assert not extra, f"phantom blocks: {list(extra.items())[:5]}"
print(f"ROUND-TRIP OK: {len(b.blocks)} blocks identical, palette {len(d['palette'])}")
print("tag keys:", d["keys"])
print("metadata:", d["metadata"])
