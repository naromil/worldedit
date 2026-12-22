"""verify_suite.py — full pre-flight for any schematic handed to the game.

1. build -> save as 1.20.1 (what the game loads) and as a 1.19 twin
   (the WorldEdit CLI ships block registries only up to data version 3105)
2. WorldEdit 7.2.15 must print "Loaded '<twin>'" with no exception
3. prove the 1.20.1 file is byte-identical to that loaded twin apart from the
   DataVersion int, so nothing else can differ when the game reads it
4. decode the 1.20.1 file with the independent parser and diff every block
5. check the paste-anchoring model against the two in-game measurements
"""
import gzip
import os
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schem2nbt
import schemgen
import verify

CLI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin/wecli")  # wrapper: pins wecli's cwd to run/
SCRATCH = os.path.join(tempfile.gettempdir(), "worldedit-schems")


def build() -> schemgen.Build:
    """Everything here exists in 1.19 and 1.20.1 alike, so the twin is honest."""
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


def anchor_build() -> schemgen.Build:
    """5x5 pad around an off-centre design origin, plus corner markers.

    gold at (0,0,0) marks the design origin; the pad spans -2..2 so the file
    carries a non-zero Offset and paste anchoring is unambiguous. Red is the
    north-west corner (-Z is north, -X is west) and gets a 3-tall column so
    vertical alignment is visible too (-X is air, so nothing is placed at head
    height where the player stands).
    """
    b = schemgen.Build()
    b.fill((-2, 0, -2), (2, 0, 2), "minecraft:polished_andesite")
    b.set(0, 0, 0, "minecraft:gold_block")
    b.set(-2, 0, -2, "minecraft:red_concrete")
    b.set(2, 0, -2, "minecraft:orange_concrete")
    b.set(-2, 0, 2, "minecraft:lime_concrete")
    b.set(2, 0, 2, "minecraft:blue_concrete")
    b.fill((-2, 1, -2), (-2, 2, -2), "minecraft:red_concrete")   # NW column, 3 tall
    b.fill((2, 1, 2), (2, 2, 2), "minecraft:blue_concrete")      # SE column, 3 tall
    return b


def model_world(build: schemgen.Build, offset, paste_at, design_point):
    """world = paste + (design - build_min) + Offset — the measured paste rule."""
    mn, _mx, _dims = build.bounds()
    p = tuple(design_point[i] - mn[i] for i in range(3))
    return tuple(paste_at[i] + p[i] + offset[i] for i in range(3))


def dataversion_swap(path_a: str, path_b: str):
    """-> (identical apart from DataVersion int, (version_a, version_b))"""
    with gzip.open(path_a, "rb") as fh:
        a = fh.read()
    with gzip.open(path_b, "rb") as fh:
        b = fh.read()
    key = bytes([3]) + struct.pack(">H", len("DataVersion")) + b"DataVersion"
    ia, ib = a.find(key), b.find(key)
    if ia < 0 or ib < 0:
        return False, None
    pa, pb = ia + len(key), ib + len(key)
    va, vb = struct.unpack_from(">i", a, pa)[0], struct.unpack_from(">i", b, pb)[0]
    norm = lambda buf, p: buf[:p] + struct.pack(">i", 0) + buf[p + 4:]  # noqa: E731
    return norm(a, pa) == norm(b, pb), (va, vb)


def main() -> int:
    os.makedirs(SCRATCH, exist_ok=True)
    fails = []

    # --- 1/2/3: encoder correctness -----------------------------------
    b = build()
    # same name in both copies: Metadata carries it, and the byte-identity proof
    # below must not be defeated by a differing Name string
    game = schemgen.save(b, "hermes_pipeline_test", mc_version="1.20.1")
    twin = schemgen.save(b, "hermes_pipeline_test", directory=SCRATCH, mc_version="1.19")

    out = subprocess.run([CLI, "-f", twin], capture_output=True, text=True, timeout=300)
    log = out.stdout + out.stderr
    loaded = f"Loaded '{twin}'" in log
    print(f"[{'OK ' if loaded else 'FAIL'}] WorldEdit 7.2.15 loaded the encoding twin")
    if not loaded:
        fails.append("twin load")
        print("    " + "\n    ".join(l for l in log.splitlines()
                                     if "Exception" in l or "rror" in l)[:600])

    identical, versions = dataversion_swap(game, twin)
    same_ok = bool(identical) and versions == (3465, 3105)
    print(f"[{'OK ' if same_ok else 'FAIL'}] 1.20.1 file byte-identical to the loaded twin "
          f"apart from DataVersion {versions}")
    if not same_ok:
        fails.append("data version swap")

    d = verify.decode(game)
    lost = {k: v for k, v in b.blocks.items() if d["blocks"].get(k) != v}
    extra = {k: v for k, v in d["blocks"].items() if b.blocks.get(k) != v}
    ok = not lost and not extra and d["dims"] == (7, 5, 4) and d["offset"] == (0, 0, 0)
    print(f"[{'OK ' if ok else 'FAIL'}] decode: dims={d['dims']} offset={d['offset']} "
          f"blocks={len(d['blocks'])} lost={len(lost)} extra={len(extra)} dv={d['data_version']}")
    if not ok:
        fails.append("decode")

    # --- 4: anchoring model vs the two in-game measurements ------------
    a = anchor_build()
    apath = schemgen.save(a, "hermes_anchor_test", mc_version="1.20.1", origin_at=(0, 0, 0))
    ad = verify.decode(apath)

    checks = [
        # label, build, offset, paste position, design point, expected, source
        ("pipeline_test gold @ (0,100,0) [was observed]", b, (0, 0, 0),
         (0, 100, 0), (0, 0, 0), (0, 100, 0), "measured in game"),
        ("old anchor file red @ (2,100,2) [was observed]", a, (2, 0, 2),
         (0, 100, 0), (-2, 0, -2), (2, 100, 2), "measured in game"),
        ("new anchor gold @ (0,100,0)", a, (-2, 0, -2),
         (0, 100, 0), (0, 0, 0), (0, 100, 0), "model prediction"),
        ("new anchor red @ (-2,100,-2)", a, (-2, 0, -2),
         (0, 100, 0), (-2, 0, -2), (-2, 100, -2), "model prediction"),
    ]
    for label, bld, offset, paste_at, design_pt, expected, source in checks:
        got = model_world(bld, offset, paste_at, design_pt)
        good = got == expected
        print(f"[{'OK ' if good else 'FAIL'}] {label} — {source}")
        if not good:
            fails.append(label)
            print(f"     model says {got}, expected {expected}")

    if ad["offset"] != (-2, 0, -2):
        fails.append("anchor file offset")
        print(f"[FAIL] anchor file carries Offset {ad['offset']}, expected (-2, 0, -2)")
    else:
        print(f"[OK ] anchor test file: Offset {ad['offset']} dims={ad['dims']} "
              f"({len(ad['blocks'])} blocks) -> //schem load hermes_anchor_test ; //paste")

    # --- 5: .nbt export for Create / Litematica ------------------------
    # same region, same blocks, but in the vanilla structure format the
    # schematicannon and Litematica read. Checked by re-reading the written
    # file with verify.decode_structure — a different code path from the writer.
    print()
    nbt_dir = os.path.join(SCRATCH, "nbt")
    for air in (False, True):
        out = schem2nbt.convert(game, nbt_dir, include_air=air,
                                name=f"hermes_nbt_{'full' if air else 'sparse'}",
                                do_verify=False)
        assert out, "convert() reported failure"
        got = verify.decode_structure(
            os.path.join(nbt_dir, f"hermes_nbt_{'full' if air else 'sparse'}.nbt"))

        want, have = {}, {}
        for pos, state in d["blocks"].items():
            n, props = schemgen.split_state(state)
            want[pos] = (n, tuple(sorted(props.items())))
        for pos, state in got["blocks"].items():
            n, props = schemgen.split_state(state)
            if n in ("minecraft:air", "minecraft:cave_air"):
                continue                      # full-box mode also lists air
            have[pos] = (n, tuple(sorted(props.items())))

        cells = d["dims"][0] * d["dims"][1] * d["dims"][2]
        listed = len(got["blocks"])
        good = (want == have and got["dims"] == d["dims"]
                and got["data_version"] == d["data_version"]
                and (listed == cells if air else listed == len(want)))
        mode = "full box" if air else "sparse"
        print(f"[{'OK ' if good else 'FAIL'}] .nbt export ({mode}): dims={got['dims']} "
              f"listed={listed}{'' if air else f'/{cells} cells'} "
              f"non-air identical={want == have} dv={got['data_version']}")
        if not good:
            fails.append(f"nbt export ({mode})")

    print("\nRESULT:", "ALL CHECKS PASS" if not fails else f"FAILURES: {fails}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
