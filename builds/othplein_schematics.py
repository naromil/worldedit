"""Othplein fit-out -> paste-ready schematics.

The design is `othplein_design/design.json`: 1,501 furniture blocks in **world
coordinates**, every one of them in a cell that was empty when the design was
measured. This script turns that one list into files you can actually paste:

    python3 builds/othplein_schematics.py            # write + verify every file
    python3 builds/othplein_schematics.py --guide     # also rewrite PASTE_GUIDE.md

One `.schem` per building plus one for the whole fit-out, each anchored on a
standable cell in the world: `//paste` while your feet are in that cell
reproduces the design **at its designed world coordinates**, no nudge-into-place.

Anchoring maths (measured, see minecraft-schematic-builder):
    world = paste_pos + (design - region_min) + Offset,   Offset = region_min - origin_at
so with `origin_at` = the anchor cell and `paste_pos` = the same cell, every
block lands on its designed coordinate exactly.

The files carry `minecraft:air` (a Sponge schematic always does) and the region
box around a building includes street, other buildings and sky, so the paste MUST
be `//paste -a` (ignore air).  Without `-a` the paste clears that whole box.
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import schemgen   # noqa: E402
import verify     # noqa: E402

DESIGN_DIR = os.path.join(HERE, "othplein_design")
DESIGN = os.path.join(DESIGN_DIR, "design.json")
PLAN = os.path.join(DESIGN_DIR, "plan.json")
GUIDE = os.path.join(DESIGN_DIR, "PASTE_GUIDE.md")

INSTANCE = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
            "CABIN- Create Above & Beyond In Newer/minecraft")
LIVE_REGION = os.path.join(INSTANCE, "saves", "Above and Beyond", "region")
SNAPSHOT = os.path.join(DESIGN_DIR, "src")          # copy of the region the design measured

STEM = {                      # building tag -> schematic name
    "STATE":   "othplein_state",
    "TECH":    "othplein_tech",
    "ARMY":    "othplein_army",
    "STATION": "othplein_station",
    "GARDEN":  "othplein_garden",
    "STORE":   "othplein_store",
    "ACADEMY": "othplein_academy",
    "UNDER":   "othplein_under",
    "ALL":     "othplein_fitout",
}
TITLE = {
    "STATE": "State building (stone_crushed)",
    "TECH": "Tech building (white concrete)",
    "ARMY": "Military / army block (deepslate)",
    "STATION": "Prismarine Station",
    "GARDEN": "Garden block (granite/diorite)",
    "STORE": "Warehouse (spruce/deepslate)",
    "ACADEMY": "Academy (sandstone)",
    "UNDER": "Under the academy (walk 103) — the one below ground",
    "ALL": "the whole fit-out, all buildings in one file",
}


def full_id(state: str) -> str:
    """`barrel[facing=east]` -> `minecraft:barrel[facing=east]`.

    design.json stores 1,048 of its 1,501 rows with a BARE id (`chest`, `oak_stairs`,
    `moss_carpet`).  WorldEdit refuses a palette entry without a namespace — the paste
    reports `Unknown block` and places air — so namespacing is not cosmetic here.
    """
    head, _, rest = state.partition("[")
    if ":" in head:
        return state
    return "minecraft:" + head + ("[" + rest if rest else "")


# ------------------------------------------------------------------ design
def load_groups() -> dict:
    """-> {tag: {(x, y, z): state}} — tags from plan.json, cells from the 8-grid."""
    rows = json.load(open(DESIGN))
    plan = json.load(open(PLAN))
    groups = collections.defaultdict(dict)
    unmapped = []
    for r in rows:
        # a cell's origin is x=8i, z=8k, floor y=8j+6, walk y=8j+7 (measured)
        key = (r["x"] // 8, (r["y"] - 6) // 8, r["z"] // 8)
        p = plan.get("%d,%d,%d" % key)
        if p is None:
            unmapped.append(r)
            continue
        groups[p[0]][(r["x"], r["y"], r["z"])] = full_id(r["block"])
    if unmapped:
        raise SystemExit(f"{len(unmapped)} block(s) belong to no planned cell: {unmapped[:3]}")
    return dict(groups)


def box(blocks: dict):
    xs = [p[0] for p in blocks]
    ys = [p[1] for p in blocks]
    zs = [p[2] for p in blocks]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def walk_levels(blocks: dict):
    return sorted({8 * ((p[1] - 6) // 8) + 7 for p in blocks})


# ------------------------------------------------------------------ anchors
def read_world(only_live: bool = False) -> dict:
    """World blocks over the design box, from the live save when it is safe.

    Reading region files while the game runs can hit a half-written chunk, so the
    frozen snapshot is used whenever Minecraft is up.
    """
    import subprocess
    import worldscan

    running = bool(subprocess.run(["pgrep", "-f", "PrismLauncher|net.minecraft"],
                                  capture_output=True).stdout.strip())
    where = SNAPSHOT if (running or not only_live) else LIVE_REGION
    mn, mx = box({p: 1 for g in load_groups().values() for p in g})
    blocks, _census = worldscan.read_box(where, mn[0] - 1, mx[0] + 1, mn[2] - 1, mx[2] + 1,
                                         min(walk_levels({p: 1 for g in load_groups().values()
                                                          for p in g})) - 1, mx[1] + 2)
    return blocks, ("live save" if where == LIVE_REGION else "frozen snapshot (game running)")


AIR = ("minecraft:air", "minecraft:cave_air", "minecraft:void_air")
NON_FLOOR = AIR + ("minecraft:water", "minecraft:lava")


def solid(name) -> bool:
    """A block you can stand on. (`'stairs'` contains `'air'` — never substring-match.)"""
    if name is None:
        return False
    return name.split("[")[0] not in NON_FLOOR


def pick_anchor(blocks: dict, world: dict, volumes: dict | None = None):
    """Lowest storey, then west, then north — an interior cell you can stand in.

    Interior centre of an 8-wide cell is local 3, i.e. world x = 8i+3.
    """
    lo, hi = box(blocks)
    for w in walk_levels(blocks):
        if lo[1] > w:            # this level has furniture only above the walk line
            pass
        cands = []
        for x in range(lo[0] - 4, hi[0] + 5):
            if x % 8 != 3:
                continue
            for z in range(lo[2] - 4, hi[2] + 5):
                if z % 8 != 3:
                    continue
                if (x, w, z) in blocks or (x, w + 1, z) in blocks:
                    continue
                if world.get((x, w, z)) is not None or world.get((x, w + 1, z)) is not None:
                    continue
                if not solid(world.get((x, w - 1, z))):
                    continue
                if volumes and not (volumes[0][0] <= x <= volumes[1][0]
                                    and volumes[0][2] <= z <= volumes[1][2]):
                    continue
                cands.append((x, z))
        if cands:
            return (min(cands)[0], w, min(cands)[1])
    return None


# ------------------------------------------------------------------ emit
def emit(tag: str, blocks: dict, world: dict, directory=None) -> dict:
    mn, mx = box(blocks)
    anchor = pick_anchor(blocks, world, volumes=(mn, mx))
    if anchor is None:
        raise SystemExit(f"{tag}: no standable anchor cell inside its box")
    build = schemgen.Build()
    build.blocks = dict(blocks)
    kwargs = dict(origin_at=anchor, volume=(mn, mx))
    if directory:
        kwargs["directory"] = directory
    schem = schemgen.save(build, STEM[tag], **kwargs)
    nbt = schemgen.save_structure(build, STEM[tag], origin_at=anchor, volume=(mn, mx),
                                  include_air=False, **( {"directory": directory} if directory else {}))
    return {"tag": tag, "stem": STEM[tag], "schem": schem, "nbt": nbt,
            "anchor": anchor, "min": mn, "max": mx,
            "dims": (mx[0] - mn[0] + 1, mx[1] - mn[1] + 1, mx[2] - mn[2] + 1),
            "blocks": len(blocks)}


# ------------------------------------------------------------------ checks
POOL = """deepslate_tiles polished_blackstone cracked_stone_bricks mossy_stone_bricks
chiseled_deepslate mud_bricks packed_mud smooth_basalt polished_basalt calcite tuff
cobbled_deepslate dripstone_block blackstone gilded_blackstone polished_granite
polished_diorite polished_andesite stone_bricks chiseled_stone_bricks andesite granite
diorite bedrock obsidian crying_obsidian netherrack soul_sand glass white_wool
orange_wool magenta_wool light_blue_wool yellow_wool lime_wool pink_wool gray_wool
light_gray_wool cyan_wool purple_wool blue_wool brown_wool green_wool red_wool
black_wool terracotta white_terracotta orange_terracotta""".split()


def vanilla19(state: str) -> bool:
    name = state.split("[")[0]
    if not name.startswith("minecraft:"):
        return False
    return name != "minecraft:chiseled_bookshelf"       # 1.20 block, absent from 1.19


def cli_load(path: str) -> tuple:
    import subprocess
    out = subprocess.run([os.path.expanduser("~/Tools/worldedit/bin/wecli"), "-f", path],
                         capture_output=True, text=True, timeout=300)
    log = (out.stdout or "") + (out.stderr or "")
    return log, (f"Loaded '{path}'" in log), out.returncode


def check(info: dict, blocks: dict) -> list:
    """Decode the real file back and re-derive world coordinates; then a CLI load."""
    bad = []
    d = verify.decode(info["schem"])
    mn = info["min"]
    got = {tuple(mn[i] + p[i] for i in range(3)): s for p, s in d["blocks"].items()}
    want = {p: s for p, s in blocks.items() if s != "minecraft:air"}
    bare = sorted({s for s in want.values() if ":" not in s.split("[")[0]})
    if bare:
        bad.append(f"{len(bare)} block id(s) carry no namespace (the game would place air): {bare[:3]}")
    if got != want:
        missing = set(want) - set(got)
        extra = set(got) - set(want)
        diffr = {p for p in set(want) & set(got) if want[p] != got[p]}
        bad.append(f"decode mismatch: {len(missing)} missing / {len(extra)} extra / {len(diffr)} differ")
    if d["dims"] != info["dims"]:
        bad.append(f"dims {d['dims']} != {info['dims']}")
    off = d["offset"]
    want_off = (mn[0] - info["anchor"][0], mn[1] - info["anchor"][1], mn[2] - info["anchor"][2])
    if tuple(off) != want_off:
        bad.append(f"Offset {off} != {want_off}")

    # .nbt: sparse, region-relative, no offset field
    n = verify.decode_structure(info["nbt"])
    ngot = {tuple(mn[i] + p[i] for i in range(3)): s for p, s in n["blocks"].items()
            if not s.startswith("minecraft:air")}
    if ngot != want:
        bad.append(f".nbt carries {len(ngot)} blocks, design has {len(want)} — "
                   f"{len(set(want) - set(ngot))} missing")

    # WorldEdit CLI: only speaks <=1.19, so load a twin with the modded states swapped
    states = sorted({s for s in blocks.values() if not vanilla19(s)})
    used = {s.split("[")[0] for s in blocks.values() if vanilla19(s)}
    spare = [f"minecraft:{p}" for p in POOL if f"minecraft:{p}" not in used]
    if len(states) > len(spare):
        bad.append(f"twin needs {len(states)} spare 1.19 blocks, have {len(spare)}")
        return bad
    swap = dict(zip(states, spare))
    twin = schemgen.Build()
    twin.blocks = {p: swap.get(s, s) for p, s in blocks.items()}
    scratch = os.path.expanduser("~/.hermes/cache/scratch/schems")
    os.makedirs(scratch, exist_ok=True)
    twin_path = schemgen.save(twin, "twin_" + info["stem"], directory=scratch,
                              origin_at=info["anchor"], volume=(info["min"], info["max"]),
                              mc_version="1.19")
    log, loaded, rc = cli_load(twin_path)
    if not loaded:
        bad.append("WorldEdit CLI did not print 'Loaded': "
                   + "; ".join(l for l in log.splitlines() if l.strip())[-300:])
    return bad


# ------------------------------------------------------------------ guide
def write_guide(infos: list, world_src: str, collide: int) -> str:
    all_info = [i for i in infos if i["tag"] == "ALL"][0]
    per = [i for i in infos if i["tag"] != "ALL"]
    lines = [
        "# Othplein fit-out — how to paste it",
        "",
        f"{all_info['blocks']:,} furniture blocks in {len(per)} buildings. Every block was drawn into a "
        "cell that was empty, so nothing existing is overwritten. Files are in "
        "`config/worldedit/schematics/` (`.schem`, WorldEdit) and `schematics/` (`.nbt`, Create cannon / "
        "Litematica).",
        "",
        f"Anchors were checked against the {world_src}; collisions with existing world blocks: {collide}.",
        "",
        "## The one-line recipe",
        "",
        "In the world **Above and Beyond**, with cheats on (Esc → Open to LAN → Allow Cheats):",
        "",
        "```",
        "/tp @s <anchor x> <anchor y> <anchor z>      # the row of your building below",
        "//schem load othplein_<building>",
        "//paste -a",
        "```",
        "",
        "`-a` is not optional: the file's box contains street, sky and neighbouring rooms, and a plain "
        "`//paste` would clear all of it. With `-a` only the furniture is placed.",
        "",
        "One anchor = one exact fit. Every block lands on its designed world coordinate — no nudging.",
        "",
        "## Per building",
        "",
        "| building | file | blocks | anchor: stand with your feet here | box (x, y, z) | size |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i in per:
        a = i["anchor"]
        lines.append(f"| {TITLE[i['tag']]} | `{i['stem']}` | {i['blocks']} | "
                     f"`/tp @s {a[0]} {a[1]} {a[2]}` | "
                     f"{i['min'][0]}..{i['max'][0]}, {i['min'][1]}..{i['max'][1]}, "
                     f"{i['min'][2]}..{i['max'][2]} | {i['dims'][0]}×{i['dims'][1]}×{i['dims'][2]} |")
    a = all_info["anchor"]
    lines += [
        f"| {TITLE['ALL']} | `{all_info['stem']}` | {all_info['blocks']} | "
        f"`/tp @s {a[0]} {a[1]} {a[2]}` | "
        f"{all_info['min'][0]}..{all_info['max'][0]}, {all_info['min'][1]}..{all_info['max'][1]}, "
        f"{all_info['min'][2]}..{all_info['max'][2]} | {all_info['dims'][0]}×{all_info['dims'][1]}"
        f"×{all_info['dims'][2]} |",
        "",
        "## Survival / Create",
        "",
        "The `.nbt` files in `minecraft/schematics/` carry the same blocks, sparse (no air) — "
        "that is what Create's schematicannon places on top of what is already there, and what "
        "Litematica loads as a ghost. A `.nbt` has **no offset field**, so it is anchored by its "
        "region corner: the box's minimum corner above is where position (0,0,0) of that file sits. "
        "The schematicannon is happier with the per-building files than with `othplein_fitout`.",
        "",
        "## What a paste does not carry",
        "",
        "Chests, barrels, beds, signs and bookshelves paste as **empty** containers — inventories and "
        "sign text are block-entity data the format does not hold. WorldEdit may print `Unknown block "
        "<id>` in chat for anything the pack cannot resolve; that is the one line worth reporting back.",
        "",
        "## Re-generating",
        "",
        "```sh",
        "cd ~/Tools/worldedit",
        "python3 builds/othplein_schematics.py --guide",
        "```",
        "",
    ]
    open(GUIDE, "w").write("\n".join(lines))
    return GUIDE


# ------------------------------------------------------------------ main
def main() -> int:
    do_guide = "--guide" in sys.argv
    groups = load_groups()
    total = sum(len(v) for v in groups.values())
    print(f"design: {total} blocks in {len(groups)} buildings")
    world, world_src = read_world()
    print(f"world scan: {len(world)} cells from the {world_src}")

    collide = sum(1 for g in groups.values() for p in g if world.get(p) is not None)
    print(f"collisions with existing world blocks: {collide}")

    infos = []
    for tag in ["STATE", "TECH", "ARMY", "STATION", "GARDEN", "STORE", "ACADEMY", "UNDER"]:
        if tag not in groups:
            print(f"  !! {tag} has no blocks in the design")
            continue
        infos.append(emit(tag, groups[tag], world))
    every = {p: s for g in groups.values() for p, s in g.items()}
    infos.append(emit("ALL", every, world))

    fails = 0
    for info in infos:
        blocks = every if info["tag"] == "ALL" else groups[info["tag"]]
        bad = check(info, blocks)
        a = info["anchor"]
        print(f"\n[{'OK ' if not bad else 'FAIL'}] {info['stem']}: {info['blocks']} blocks, "
              f"{info['dims'][0]}x{info['dims'][1]}x{info['dims'][2]}, "
              f"anchor /tp @s {a[0]} {a[1]} {a[2]}")
        print(f"        {info['schem']}")
        print(f"        {info['nbt']}")
        for b in bad:
            print("        " + b)
        fails += bool(bad)

    if do_guide:
        print("\nwrote", write_guide(infos, world_src, collide))
    print("\nRESULT:", "ALL FILES VERIFIED" if not fails else f"{fails} FILE(S) FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
