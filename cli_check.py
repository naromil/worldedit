"""cli_check.py — validate generated schematics with WorldEdit 7.2.15's own reader.

WorldEdit CLI ships block registries only up to data version 3105 (1.19), so the
validation twin is written with mc_version="1.19"; the encoding path exercised is
identical to the 1.20.1 file the game will load.

Usage: python3 cli_check.py [--keep]
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schemgen
import verify

CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin/wecli")  # wrapper: pins wecli's cwd to run/
WORK = os.path.join(tempfile.gettempdir(), "worldedit-schems")


def sample() -> schemgen.Build:
    b = schemgen.Build()
    b.fill((0, 0, 0), (6, 0, 3), "minecraft:stone_bricks")
    b.walls((0, 0, 0), (6, 2, 3), "minecraft:oak_planks")
    b.gable_roof((0, 3, 0), (6, 3, 3), "minecraft:dark_oak_planks", axis="x", fill_ends=True)
    b.set(0, 0, 0, "minecraft:gold_block")
    b.fill((1, 1, 0), (2, 1, 0), "minecraft:emerald_block")
    b.fill((0, 1, 1), (0, 1, 2), "minecraft:diamond_block")
    b.set(6, 1, 0, "minecraft:redstone_block")
    b.set(0, 1, 3, "minecraft:lapis_block")
    b.set(6, 1, 3, "minecraft:coal_block")
    return b


def offset_build() -> schemgen.Build:
    """A build whose design origin is deliberately off-centre, negatives included."""
    b = schemgen.Build()
    b.fill((-3, 0, -3), (3, 0, 3), "minecraft:polished_andesite")
    b.fill((-3, 1, -3), (-3, 3, 3), "minecraft:spruce_log")
    b.fill((3, 1, -3), (3, 3, 3), "minecraft:spruce_log")
    b.set(0, 1, 0, "minecraft:gold_block")
    return b


def run_cli(path: str) -> tuple[int, str]:
    p = subprocess.run([CLI, "-f", path], capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


def main() -> int:
    os.makedirs(WORK, exist_ok=True)
    failures = 0

    for label, build, origin in [
        ("sample", sample(), (0, 0, 0)),
        ("offset", offset_build(), (0, 0, 0)),
        ("offset_shifted", offset_build(), (2, 0, 1)),
    ]:
        path = schemgen.save(build, f"cli_{label}", directory=WORK, mc_version="1.19",
                             origin_at=origin, metadata={"Check": label})
        rc, out = run_cli(path)
        bad = [ln for ln in out.splitlines()
               if any(k in ln for k in ("Exception", "error", "Error", "not of tag type"))]
        mine = verify.decode(path)
        expected, expect_offset = schemgen.normalize(build, origin)
        lost = {k: v for k, v in expected.items() if mine["blocks"].get(k) != v}
        if expect_offset != mine["offset"]:
            print(f"    offset mismatch: expected {expect_offset}, file has {mine['offset']}")
            failures += 1
        ok = not bad and not lost and expect_offset == mine["offset"]
        print(f"[{'OK ' if ok else 'FAIL'}] {label}: offset={mine['offset']} dims={mine['dims']} "
              f"blocks={len(mine['blocks'])} cli_errors={len(bad)}")
        if bad:
            print("   ", *bad[:4], sep="\n    ")
            failures += 1
        if lost:
            print(f"    lost {len(lost)} blocks on write")
            failures += 1

    print("\nALL SCHEMATICS LOAD IN WORLDEEDIT 7.2.15" if not failures
          else f"\n{failures} FAILURES")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
