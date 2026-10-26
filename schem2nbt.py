"""schem2nbt.py — convert WorldEdit .schem files to vanilla structure .nbt.

Create's schematicannon can only read `*.nbt` (vanilla structure template), and
Litematica loads them too (converting internally), so this is the step that turns
a WorldEdit schematic into something usable in survival.

    python3 schem2nbt.py ab_library.schem [more.schem ...] [options]

    --out DIR          where to write the .nbt (default: the instance's schematics/)
    --air              write the full box including air instead of omitting it
                       (sparse is what the game's own saves do; the schematicannon
                       then places blocks on top of existing terrain)
    --name NAME        output name, only valid with a single input file
    --mc-version VER   DataVersion to stamp (default: taken from the .schem)
    --no-verify        skip the read-back check

Every conversion is checked by re-reading the .nbt with an independent decoder
and comparing it position by position against the source .schem.
"""
from __future__ import annotations

import gzip
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import schemgen   # noqa: E402
import verify     # noqa: E402


def _norm(state: str) -> tuple:
    """(name, sorted properties) — WorldEdit and vanilla need not agree on order."""
    name, _, rest = state.partition("[")
    props = {}
    for part in rest.rstrip("]").split(","):
        if part and "=" in part:
            k, _, v = part.partition("=")
            props[k.strip()] = v.strip()
    return name, tuple(sorted(props.items()))


def version_of(dv: int) -> str:
    for name, value in schemgen.DATA_VERSIONS.items():
        if value == dv:
            return name
    return "1.20.1"


def convert(path: str, out_dir: str, include_air: bool = False,
            name: str | None = None, mc_version: str | None = None,
            do_verify: bool = True) -> bool:
    src = verify.decode(path)                    # independent .schem reader
    W, H, L = src["dims"]
    dv = src["data_version"]

    if include_air:
        # decode() drops air; rebuild every cell from the raw index stream
        shifted = {}
        k = 0
        for y in range(H):
            for z in range(L):
                for x in range(W):
                    shifted[(x, y, z)] = src["palette"][src["idxs"][k]]
                    k += 1
    else:
        shifted = dict(src["blocks"])

    stem = name or os.path.splitext(os.path.basename(path))[0]
    raw = schemgen.structure_nbt(
        shifted, (W, H, L),
        mc_version or version_of(dv),
        include_air,
    )
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, stem + ".nbt")
    with gzip.GzipFile(out, "wb", mtime=0) as fh:
        fh.write(raw)

    listed = sum(1 for s in shifted.values() if include_air or not schemgen.is_air(s))
    print(f"{os.path.basename(path)}  ->  {out}")
    print(f"  {W} x {H} x {L}   {listed} blocks listed"
          f"   {'full box (air included)' if include_air else 'sparse (air omitted)'}"
          f"   DataVersion {schemgen.DATA_VERSIONS.get(mc_version or version_of(dv), dv)}"
          f"   {os.path.getsize(out) / 1024:.1f} KiB")
    if not do_verify:
        return True
    return _verify(path, out, src, (W, H, L), include_air)


def _verify(src_path: str, nbt_path: str, src: dict, dims: tuple, include_air: bool) -> bool:
    got = verify.decode_structure(nbt_path)      # different reader from the writer
    ok = True

    if got["dims"] != dims:
        print(f"  [FAIL] dims {got['dims']} != {dims}")
        ok = False
    if got["root_name"] != "":
        print(f"  [FAIL] root tag name {got['root_name']!r}, the game writes ''")
        ok = False
    if got["data_version"] != src["data_version"]:
        print(f"  [FAIL] DataVersion {got['data_version']} != {src['data_version']}")
        ok = False

    want_raw = {pos: st for pos, st in src["blocks"].items() if st != "minecraft:air"}
    if include_air:
        want_raw = dict(src["blocks"])           # sparse source: compare non-air only
        got_raw = {p: s for p, s in got["blocks"].items()
                   if _norm(s)[0] not in ("minecraft:air", "minecraft:cave_air")}
    else:
        got_raw = got["blocks"]

    want = {p: _norm(s) for p, s in want_raw.items()}
    have = {p: _norm(s) for p, s in got_raw.items()}
    missing = {p: s for p, s in want.items() if p not in have}
    extra = {p: s for p, s in have.items() if p not in want}
    wrong = {p: (want[p], have[p]) for p in want if p in have and want[p] != have[p]}

    for label, bad in (("missing", missing), ("extra", extra), ("wrong state", wrong)):
        if bad:
            ok = False
            sample = list(bad.items())[:4]
            print(f"  [FAIL] {len(bad)} {label} block(s): {sample}")

    if include_air:
        cells = dims[0] * dims[1] * dims[2]
        if len(got["blocks"]) != cells:
            print(f"  [FAIL] full-box export holds {len(got['blocks'])} cells, expected {cells}")
            ok = False

    if ok:
        print(f"  [OK ] read back: {len(have)} blocks, palette {len(got['palette'])} entries, "
              f"identical to the .schem position by position")
    return ok


def main(argv: list[str]) -> int:
    files, out_dir, include_air, name = [], schemgen.DEFAULT_STRUCTURE_DIR, False, None
    mc_version, do_verify = None, True
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--out":
            i += 1; out_dir = os.path.expanduser(argv[i])
        elif a == "--air":
            include_air = True
        elif a == "--name":
            i += 1; name = argv[i]
        elif a == "--mc-version":
            i += 1; mc_version = argv[i]
        elif a == "--no-verify":
            do_verify = False
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            files.append(a)
        i += 1

    if not files:
        print(__doc__)
        return 2
    if name and len(files) > 1:
        print("--name only works with a single input file")
        return 2
    if mc_version and mc_version not in schemgen.DATA_VERSIONS:
        print(f"unknown --mc-version {mc_version!r}; known: {', '.join(schemgen.DATA_VERSIONS)}")
        return 2

    ok = True
    for f in files:
        if not os.path.exists(f):
            print(f"[FAIL] no such file: {f}")
            ok = False
            continue
        ok &= convert(f, out_dir, include_air, name, mc_version, do_verify)
    print("\nRESULT: " + ("ALL CHECKS PASS" if ok else "FAILURES ABOVE"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
