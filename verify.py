"""verify.py — independent reader for Sponge v2 .schem files (stdlib only).

Used to prove a generated schematic decodes back to exactly the blocks that
went in, and to diff against WorldEdit's own re-save of the same file.
"""
from __future__ import annotations

import gzip
import struct
import sys
from typing import Dict, Tuple

Vec = Tuple[int, int, int]


class _R:
    def __init__(self, buf: bytes):
        self.b = buf
        self.i = 0

    def u1(self) -> int:
        v = self.b[self.i]; self.i += 1; return v

    def i1(self) -> int:
        v = struct.unpack_from(">b", self.b, self.i)[0]; self.i += 1; return v

    def i2(self) -> int:
        v = struct.unpack_from(">h", self.b, self.i)[0]; self.i += 2; return v

    def i4(self) -> int:
        v = struct.unpack_from(">i", self.b, self.i)[0]; self.i += 4; return v

    def i8(self) -> int:
        v = struct.unpack_from(">q", self.b, self.i)[0]; self.i += 8; return v

    def f4(self) -> float:
        v = struct.unpack_from(">f", self.b, self.i)[0]; self.i += 4; return v

    def f8(self) -> float:
        v = struct.unpack_from(">d", self.b, self.i)[0]; self.i += 8; return v

    def s(self) -> str:
        n = struct.unpack_from(">H", self.b, self.i)[0]; self.i += 2
        v = self.b[self.i:self.i + n].decode("utf-8"); self.i += n
        return v

    def raw(self, n: int) -> bytes:
        v = self.b[self.i:self.i + n]; self.i += n; return v


def _read_payload(r: _R, t: int):
    if t == 1:
        return r.i1()
    if t == 2:
        return r.i2()
    if t == 3:
        return r.i4()
    if t == 4:
        return r.i8()
    if t == 5:
        return r.f4()
    if t == 6:
        return r.f8()
    if t == 7:
        n = r.i4(); return list(r.raw(n))
    if t == 8:
        return r.s()
    if t == 9:
        et = r.u1(); n = r.i4()
        return [_read_payload(r, et) for _ in range(n)]
    if t == 10:
        out = {}
        while True:
            tt = r.u1()
            if tt == 0:
                return out
            name = r.s()
            out[name] = _read_payload(r, tt)
    if t == 11:
        n = r.i4()
        values = list(struct.unpack_from(f">{n}i", r.b, r.i)) if n else []
        r.i += n * 4
        return values
    if t == 12:
        n = r.i4()
        values = list(struct.unpack_from(f">{n}q", r.b, r.i)) if n else []
        r.i += n * 8
        return values
    raise ValueError(f"unknown tag type {t} at {r.i}")


def read_schem(path: str) -> dict:
    with gzip.open(path, "rb") as fh:
        raw = fh.read()
    r = _R(raw)
    root_type = r.u1()
    assert root_type == 10, f"root tag is {root_type}, expected Compound(10)"
    root_name = r.s()
    root = _read_payload(r, 10)
    if r.i < len(raw):
        assert all(b == 0 for b in raw[r.i:]), f"{len(raw) - r.i} trailing non-zero bytes"
    return {"root_name": root_name, "nbt": root}


def decode(path: str) -> dict:
    """-> {version, data_version, dims, offset, palette, blocks{(x,y,z):state}, metadata}"""
    doc = read_schem(path)
    n = doc["nbt"]
    W, H, L = n["Width"], n["Height"], n["Length"]
    palette = {v: k for k, v in n["Palette"].items()}   # index -> state
    if n["PaletteMax"] != len(n["Palette"]):
        raise ValueError(f"PaletteMax {n['PaletteMax']} != palette size {len(n['Palette'])}")

    data = n["BlockData"]
    idxs, i, shift = [], 0, 0
    cur = 0
    for b in data:
        cur |= (b & 0x7F) << shift
        if b & 0x80:
            shift += 7
        else:
            idxs.append(cur); cur = 0; shift = 0
    if len(idxs) != W * H * L:
        raise ValueError(f"BlockData holds {len(idxs)} entries, expected {W * H * L}")

    blocks: Dict[Vec, str] = {}
    k = 0
    for y in range(H):
        for z in range(L):
            for x in range(W):
                state = palette[idxs[k]]; k += 1
                if state != "minecraft:air":
                    blocks[(x, y, z)] = state
    return {
        "root_name": doc["root_name"],
        "version": n["Version"],
        "data_version": n["DataVersion"],
        "dims": (W, H, L),
        "offset": tuple(n["Offset"]),
        "palette": palette,
        "blocks": blocks,
        "metadata": n.get("Metadata", {}),
        "keys": sorted(n.keys()),
        "idxs": idxs,
        "blockdata": bytes(n["BlockData"]),
    }


def decode_structure(path: str) -> dict:
    """Independent reader for vanilla structure-template .nbt (Create / Litematica).

    -> {data_version, dims, palette, blocks, entities, keys}

    Blocks are keyed (x, y, z) in template space and valued by the Sponge-style
    state string ("minecraft:oak_stairs[facing=east,half=bottom]") so the result
    is directly comparable with decode() of the matching .schem. Air is included
    only when the file actually lists it — the game's own saves omit it.
    """
    with gzip.open(path, "rb") as fh:
        raw = fh.read()
    r = _R(raw)
    root_type = r.u1()
    assert root_type == 10, f"root tag is {root_type}, expected Compound(10)"
    root_name = r.s()
    n = _read_payload(r, 10)
    if r.i < len(raw):
        assert all(b == 0 for b in raw[r.i:]), f"{len(raw) - r.i} trailing non-zero bytes"

    def state_of(entry: dict) -> str:
        name = entry["Name"]
        props = entry.get("Properties") or {}
        if not props:
            return name
        return f"{name}[{','.join(f'{k}={props[k]}' for k in sorted(props))}]"

    palette = [state_of(p) for p in n["palette"]]
    blocks: Dict[Vec, str] = {}
    for e in n["blocks"]:
        x, y, z = e["pos"]
        blocks[(x, y, z)] = palette[e["state"]]
    return {
        "root_name": root_name,
        "data_version": n["DataVersion"],
        "dims": tuple(n["size"]),          # vanilla order is already x, y, z
        "palette": palette,
        "blocks": blocks,
        "block_entities": sum(1 for e in n["blocks"] if "nbt" in e),
        "entities": len(n.get("entities", [])),
        "keys": sorted(n.keys()),
    }


def summarize(path: str) -> dict:
    d = decode(path)
    Counts: Dict[str, int] = {}
    for b in d["blocks"].values():
        Counts[b] = Counts.get(b, 0) + 1
    d["counts"] = Counts
    return d


if __name__ == "__main__":
    for p in sys.argv[1:]:
        d = summarize(p)
        print(f"{p}")
        print(f"  root tag name : {d['root_name']}")
        print(f"  version       : {d['version']}  (DataVersion {d['data_version']})")
        print(f"  dims WxHxL    : {d['dims'][0]} x {d['dims'][1]} x {d['dims'][2]}")
        print(f"  offset        : {d['offset']}")
        print(f"  palette       : {len(d['palette'])} entries, {len(d['blocks'])} non-air blocks")
        print(f"  tags          : {', '.join(d['keys'])}")
        for state, c in sorted(d["counts"].items(), key=lambda kv: -kv[1])[:12]:
            print(f"      {c:6d}  {state}")
