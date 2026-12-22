"""check_build.py — the gate a build has to pass before it goes in the game.

    python3 check_build.py builds/library_above_and_beyond.py [--swap <block-name>] ...

1. decode the saved file with the independent reader and diff it block by block
   against what the build module says it built (including the room's own blocks)
2. write a structurally identical twin whose blocks listed with --swap (ones the
   WorldEdit CLI's 1.19 block registry does not know, e.g. chiseled_bookshelf)
   are replaced by unused 1.19 blocks, and require WorldEdit 7.2.15 to print
   "Loaded" for it with no exception
3. prove the twin differs from the real file in nothing but those block names:
   same dims, same Offset, same palette order and count, identical BlockData bytes

Only chiseled_bookshelf needs --swap for a 1.20.1 build; its own property names
were taken from the game's blockstate assets, and the game re-checks them on paste.
"""
from __future__ import annotations

import gzip
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schemgen
import verify

CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin/wecli")  # wrapper: pins wecli's cwd to run/
SCRATCH = os.path.join(tempfile.gettempdir(), "worldedit-schems")
# 1.19 blocks that a 1.20.1 library build is not otherwise using, for the twin
POOL = ["minecraft:deepslate_tiles", "minecraft:polished_blackstone", "minecraft:cracked_stone_bricks",
        "minecraft:mossy_stone_bricks", "minecraft:polished_deepslate", "minecraft:chiseled_deepslate",
        "minecraft:mud_bricks", "minecraft:packed_mud", "minecraft:smooth_basalt", "minecraft:basalt",
        "minecraft:polished_basalt", "minecraft:calcite", "minecraft:tuff", "minecraft:cobbled_deepslate",
        "minecraft:deepslate_bricks", "minecraft:dripstone_block"]


def load_module(path: str):
    spec = importlib.util.spec_from_file_location("buildmod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["buildmod"] = mod
    spec.loader.exec_module(mod)
    return mod


def twin(mod, prefixes):
    """-> (twin file path, {swapped name -> replacement})"""
    used = {s.split("[")[0] for s in mod.build().blocks.values()}
    variants, pool = [], [p for p in POOL if p not in used]
    for s in mod.build().blocks.values():
        if any(s.startswith(p) for p in prefixes) and s not in variants:
            variants.append(s)
    if len(variants) > len(pool):
        raise SystemExit(f"need {len(variants)} spare 1.19 blocks for the twin, have {len(pool)}")
    swap = {v: pool[i] for i, v in enumerate(variants)}
    print(f"  twin swaps {len(swap)} state(s): "
          + ", ".join(f"{k.split('[')[0]}[...] -> {v.replace('minecraft:', '')}" for k, v in list(swap.items())[:3])
          + (" ..." if len(swap) > 3 else ""))
    b = mod.build()
    b.blocks = {c: swap.get(n, n) for c, n in b.blocks.items()}
    # 1.19 DataVersion so the CLI finds a block registry it ships
    return mod.save_schematic(b, directory=SCRATCH, name="twin_" + mod.NAME,
                              mc_version="1.19"), swap


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    mod = load_module(sys.argv[1])
    prefixes = [a for i, a in enumerate(sys.argv) if i > 0 and sys.argv[i - 1] == "--swap"]
    fails = []

    path = mod.save_schematic()
    doc = verify.decode(path)
    want = mod.build().blocks
    shifted = {c: n for c, n in want.items()}
    # file coords are design - volume_min, and volume_min = Offset + origin
    org = getattr(mod, "ORIGIN", (0, 0, 0))
    ox, oy, oz = (doc["offset"][i] + org[i] for i in range(3))
    got = {(x + ox, y + oy, z + oz): n for (x, y, z), n in doc["blocks"].items()}
    lost = {c: v for c, v in shifted.items() if got.get(c) != v}
    extra = {c: v for c, v in got.items() if shifted.get(c) != v}
    ok = not lost and not extra
    print(f"[{'OK ' if ok else 'FAIL'}] decode: dims={doc['dims']} offset={doc['offset']} "
          f"blocks={len(got)}/{len(shifted)} lost={len(lost)} extra={len(extra)}")
    if not ok:
        fails.append("decode")
        print("   first lost:", list(lost.items())[:3])
        print("   first extra:", list(extra.items())[:3])

    if prefixes:
        twin_path, swap = twin(mod, prefixes)
        # stdin closed: the CLI ends at an interactive prompt and waits forever on an open pipe
        out = subprocess.run([CLI, "-f", twin_path], capture_output=True, text=True, timeout=300,
                             stdin=subprocess.DEVNULL)
        log = out.stdout + out.stderr
        errs = [l for l in log.splitlines() if "Exception" in l or re.search(r"\berror\b", l, re.I)]
        loaded = f"Loaded '{twin_path}'" in log
        print(f"[{'OK ' if loaded and not errs else 'FAIL'}] WorldEdit 7.2.15 loaded the twin "
              f"({len(mod.build().blocks)} blocks)")
        if not (loaded and not errs):
            fails.append("cli load")
            print("   " + "\n   ".join((errs or ["no 'Loaded' line"])[:6]))

        a = verify.decode(path)
        t = verify.decode(twin_path)
        # everything must match; the DataVersion int differs by construction
        same_meta = (a["dims"] == t["dims"] and a["offset"] == t["offset"]
                     and (a["data_version"], t["data_version"]) == (3465, 3105))
        pal_a = [p for p in a["palette"].values()]
        pal_t = [p for p in t["palette"].values()]
        inv = {v: k for k, v in swap.items()}
        pal_norm = [inv.get(s, s) for s in pal_t]
        same_pal = pal_norm == pal_a
        same_data = a["blockdata"] == t["blockdata"]
        ok2 = same_meta and same_pal and same_data
        print(f"[{'OK ' if ok2 else 'FAIL'}] twin is identical to the real file except the swapped "
              f"blocks (meta={same_meta} palette={same_pal} blockdata={same_data})")
        if not ok2:
            fails.append("twin identity")

    print("\nRESULT:", "ALL CHECKS PASS" if not fails else f"FAILURES: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
