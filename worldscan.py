"""worldscan.py — read a Minecraft Anvil region file and map blocks around a point.

Used to measure an existing room from the save file (floor level, interior
footprint, window rows, bridge clearance, real block palette) before generating
an interior schematic that has to fit inside it.

    python3 worldscan.py <region_dir> <center_x> <center_z> <y_min> <y_max> [radius]

Read-only: copy the .mca somewhere else first if the game is running.
"""
from __future__ import annotations

import collections
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify import _R, _read_payload  # stdlib NBT reader already in this toolchain


def chunk_nbt(region: bytes, cx: int, cz: int):
    """-> parsed NBT dict for chunk (cx,cz), or None when absent.

    A region file that exists but was never written (0 bytes, or truncated
    below the 4 KiB location header) has no chunks at all: Minecraft leaves
    those behind for every region it touched but never saved. Return None for
    them instead of raising -- `read_box` is used to probe terrain whose
    extent is not known in advance, so absent regions are the normal case.
    """
    if len(region) < 8192:  # 4 KiB locations + 4 KiB timestamps
        return None
    idx = (cx & 31) + (cz & 31) * 32
    off = int.from_bytes(region[idx * 4:idx * 4 + 3], "big")
    cnt = region[idx * 4 + 3]
    if off == 0 or cnt == 0:
        return None
    start = off * 4096
    if start + 5 > len(region):
        return None
    length = struct.unpack_from(">i", region, start)[0]
    if length <= 0 or start + 4 + length > len(region):
        return None
    comp = region[start + 4]
    payload = region[start + 5:start + 4 + length]
    if comp == 1:
        import gzip
        raw = gzip.decompress(payload)
    elif comp == 2:
        raw = zlib.decompress(payload)
    elif comp == 3:
        raw = payload
    else:
        raise ValueError(f"unsupported chunk compression {comp}")
    r = _R(raw)
    tag = r.u1()
    assert tag == 10, f"chunk root is tag {tag}"
    r.s()  # root name
    return _read_payload(r, 10)


def read_box(region_dir: str, x0, x1, z0, z1, y0, y1):
    """-> ({(x,y,z): "minecraft:name[key=val]"}, Counter of block names) for solid blocks."""
    out: dict = {}
    names: collections.Counter = collections.Counter()
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            path = os.path.join(region_dir, f"r.{cx >> 5}.{cz >> 5}.mca")
            if not os.path.exists(path):
                continue
            with open(path, "rb") as fh:
                region = fh.read()
            doc = chunk_nbt(region, cx, cz)
            if doc is None:
                continue
            for sec in doc.get("sections", []):
                sy = sec.get("Y", 0)
                if sy * 16 > y1 or sy * 16 + 15 < y0:
                    continue
                bs = sec.get("block_states")
                if not bs:
                    continue
                palette = bs.get("palette") or []
                data = bs.get("data")
                bits = max(4, max(1, (len(palette) - 1).bit_length()))
                per = 64 // bits
                mask = (1 << bits) - 1
                for i in range(4096):
                    v = 0 if data is None else (data[i // per] >> ((i % per) * bits)) & mask
                    if v >= len(palette):
                        continue
                    entry = palette[v]
                    name = entry.get("Name", "?")
                    if name in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
                        continue
                    props = entry.get("Properties")
                    if props:
                        name += "[" + ",".join(f"{k}={v2}" for k, v2 in sorted(props.items())) + "]"
                    x = cx * 16 + (i & 15)
                    yy = sy * 16 + (i >> 8)
                    z = cz * 16 + ((i >> 4) & 15)
                    if x0 <= x <= x1 and y0 <= yy <= y1 and z0 <= z <= z1:
                        out[(x, yy, z)] = name
                        names[name.split("[")[0]] += 1
    return out, names


def cat(name: str) -> str:
    n = name.split("[")[0].replace("minecraft:", "")
    if "glass" in n:
        return "g"
    if n in ("iron_bars", "cobweb"):
        return "i"
    if "copper" in n:
        return "C"
    if "bookshelf" in n or "lectern" in n:
        return "B"
    if any(k in n for k in ("planks", "log", "wood", "fence", "stripped", "door", "trapdoor",
                            "sign", "ladder", "scaffolding", "stairs")):
        return "W"
    if any(k in n for k in ("lantern", "torch", "candle", "glowstone", "sea_lantern",
                            "shroomlight", "light", "lamp", "chain", "soul_")):
        return "*"
    if any(k in n for k in ("carpet", "wool", "concrete", "terracotta", "banner")):
        return "o"
    if any(k in n for k in ("leaves", "grass_block", "dirt", "farmland", "moss", "vine", "snow")):
        return "v"
    return "#"


def flood_air(blocks, start, box):
    """Bounded flood fill of non-solid cells from `start`."""
    (x0, x1), (y0, y1), (z0, z1) = box
    seen = {start}
    q = collections.deque([start])
    hit_edge = False
    while q:
        x, y, z = q.popleft()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)):
            n = (x + dx, y + dy, z + dz)
            if n in seen or n in blocks:
                continue
            if not (x0 <= n[0] <= x1 and y0 <= n[1] <= y1 and z0 <= n[2] <= z1):
                hit_edge = True
                continue
            seen.add(n)
            q.append(n)
    return seen, hit_edge


def main() -> int:
    region_dir = sys.argv[1]
    cxs, czs, ys, ye = (int(a) for a in sys.argv[2:6])
    radius = int(sys.argv[6]) if len(sys.argv) > 6 else 24
    box = ((cxs - radius, cxs + radius), (ys, ye), (czs - radius, czs + radius))
    print(f"scanning x {box[0][0]}..{box[0][1]}  y {ys}..{ye}  z {box[2][0]}..{box[2][1]}")
    blocks, names = read_box(region_dir, *box[0], *box[2], ys, ye)
    print(f"{len(blocks)} solid blocks in box\n")

    print("block types present (top 30):")
    for n, c in names.most_common(30):
        print(f"  {c:6d}  {n}")

    col = [(y, blocks.get((cxs, y, czs))) for y in range(ys, ye + 1)]
    air_cols = [y for y, b in col if b is None]
    if not air_cols:
        print("no air at the centre column; pick another point")
        return 1
    print(f"\ncentre column {cxs},{czs} free at y={air_cols}")
    print("  solids in that column: " + str([(y, b.split('[')[0]) for y, b in col if b]))

    seed = (cxs, max(air_cols), czs)
    cells, hit_edge = flood_air(blocks, seed, box)
    xs = [c[0] for c in cells]
    ysv = [c[1] for c in cells]
    zs = [c[2] for c in cells]
    print(f"\nair reachable from {seed}: {len(cells)} cells"
          f"{'   *** LEAKED past the scan box ***' if hit_edge else ''}")
    print(f"  x {min(xs)}..{max(xs)}   span {max(xs) - min(xs) + 1}")
    print(f"  y {min(ysv)}..{max(ysv)}   span {max(ysv) - min(ysv) + 1}")
    print(f"  z {min(zs)}..{max(zs)}   span {max(zs) - min(zs) + 1}")

    ax0, ax1, az0, az1 = min(xs), max(xs), min(zs), max(zs)

    # what is solid *inside* the air bounding box, per level: walls open to air, bridge, pillars
    print("\nsolid cells inside the air bbox, per y (glass g, bars i, wood W, copper C, other #):")
    for y in range(max(ysv), min(ysv) - 1, -1):
        inner = sorted({(x, z) for (x, yy, z) in blocks if yy == y and ax0 < x < ax1 and az0 < z < az1})
        if inner:
            byz = collections.defaultdict(list)
            for x, z in inner:
                byz[z].append(x)
            desc = " ".join(f"z={z}:" + ",".join(str(x) for x in sorted(v)) for z, v in sorted(byz.items()))
            print(f"  y={y:4d}  {len(inner):3d} cells  {desc[:150]}")

    # window rows: glass/bars count per level on the boundary ring
    print("\nboundary ring per y (glass/bars = window rows):")
    for y in range(max(ysv), min(ysv) - 1, -1):
        ring = collections.Counter()
        for (x, yy, z), name in blocks.items():
            if yy != y:
                continue
            if x in (ax0, ax1) and az0 <= z <= az1 or z in (az0, az1) and ax0 <= x <= ax1:
                ring[cat(name)] += 1
        tot = sum(ring.values())
        print(f"  y={y:4d}  ring={tot:4d}  " + " ".join(f"{k}:{v}" for k, v in sorted(ring.items())))

    print("\nslices, X across / Z down, one block per char "
          "('.', air  '#' stone  'g' glass  'i' bars  'W' wood  'C' copper  'o' soft  '*' light)")
    print("       " + "".join(str(x % 10) for x in range(ax0, ax1 + 1)))
    for y in range(max(ysv), min(ysv) - 1, -1):
        print(f"  y={y:4d}")
        for z in range(az0, az1 + 1):
            line = "".join(cat(blocks[(x, y, z)]) if (x, y, z) in blocks else
                           ("." if (x, y, z) in cells else " ")
                           for x in range(ax0, ax1 + 1))
            print(f"    {line}  z={z}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
