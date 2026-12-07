"""qctint.py — colour by region (`qcshorts --tint regions`, batch 8 proposal #125).

From the essay "The Narrative of Building Order" (vault, rewritten 2026-12-06): "not to add more
designs to a building ... but to use different blocks to adjust colors of different regions, so
as to enhance the sense of regionality, like the mod Axiom does. This can work together with the
building order."

About a third of the puzzle's shapes (a group of matching copies counts as one: a chessboard's
dark squares, one tetromino kind) swap their main fill blocks for a near colour of the same
kind: stone bricks to polished andesite, tuff or mossy bricks, oak planks to spruce or birch,
a terracotta or concrete to the next shade, copper to the next weathering. What never changes:
a unit's framework (its blocks on the cell's 12 edges), glass, and trim (any block that is not
one of the region's main fills, or that has no near variant). A block's state is kept, so stairs,
slabs, walls and fences keep their shape; a variant is only chosen when it has every form
(stairs, slab, wall, fence, gate) the region uses.

The twin: `<name>_tinted.schem` beside the original, with the original's size and offset, so
`//schem load <name>_tinted` + `//paste` puts down what the Short shows. The original is read,
never written.
"""
from __future__ import annotations

import collections
import os
import sys

FORMS = ("full", "stairs", "slab", "wall", "fence", "fence_gate")


def _fam(full, stairs=None, slab=None, wall=None, fence=None, fence_gate=None):
    return {k: f"minecraft:{v}" for k, v in dict(full=full, stairs=stairs, slab=slab, wall=wall,
                                                    fence=fence, fence_gate=fence_gate).items() if v}


FAMILIES = {
    "stone": _fam("stone", "stone_stairs", "stone_slab"),
    "smooth_stone": _fam("smooth_stone", slab="smooth_stone_slab"),
    "cobblestone": _fam("cobblestone", "cobblestone_stairs", "cobblestone_slab", "cobblestone_wall"),
    "mossy_cobblestone": _fam("mossy_cobblestone", "mossy_cobblestone_stairs", "mossy_cobblestone_slab",
                              "mossy_cobblestone_wall"),
    "stone_bricks": _fam("stone_bricks", "stone_brick_stairs", "stone_brick_slab", "stone_brick_wall"),
    "mossy_stone_bricks": _fam("mossy_stone_bricks", "mossy_stone_brick_stairs", "mossy_stone_brick_slab",
                               "mossy_stone_brick_wall"),
    "cracked_stone_bricks": _fam("cracked_stone_bricks"),
    "andesite": _fam("andesite", "andesite_stairs", "andesite_slab", "andesite_wall"),
    "polished_andesite": _fam("polished_andesite", "polished_andesite_stairs", "polished_andesite_slab"),
    "diorite": _fam("diorite", "diorite_stairs", "diorite_slab", "diorite_wall"),
    "polished_diorite": _fam("polished_diorite", "polished_diorite_stairs", "polished_diorite_slab"),
    "granite": _fam("granite", "granite_stairs", "granite_slab", "granite_wall"),
    "polished_granite": _fam("polished_granite", "polished_granite_stairs", "polished_granite_slab"),
    "tuff": _fam("tuff"),                                     # 1.20.1: no tuff stairs or slabs yet
    "calcite": _fam("calcite"),
    "cobbled_deepslate": _fam("cobbled_deepslate", "cobbled_deepslate_stairs", "cobbled_deepslate_slab",
                              "cobbled_deepslate_wall"),
    "polished_deepslate": _fam("polished_deepslate", "polished_deepslate_stairs", "polished_deepslate_slab",
                               "polished_deepslate_wall"),
    "deepslate_bricks": _fam("deepslate_bricks", "deepslate_brick_stairs", "deepslate_brick_slab",
                             "deepslate_brick_wall"),
    "deepslate_tiles": _fam("deepslate_tiles", "deepslate_tile_stairs", "deepslate_tile_slab",
                            "deepslate_tile_wall"),
    "bricks": _fam("bricks", "brick_stairs", "brick_slab", "brick_wall"),
    "mud_bricks": _fam("mud_bricks", "mud_brick_stairs", "mud_brick_slab", "mud_brick_wall"),
    "packed_mud": _fam("packed_mud"),
    "sandstone": _fam("sandstone", "sandstone_stairs", "sandstone_slab", "sandstone_wall"),
    "smooth_sandstone": _fam("smooth_sandstone", "smooth_sandstone_stairs", "smooth_sandstone_slab"),
    "cut_sandstone": _fam("cut_sandstone", slab="cut_sandstone_slab"),
    "red_sandstone": _fam("red_sandstone", "red_sandstone_stairs", "red_sandstone_slab", "red_sandstone_wall"),
    "smooth_red_sandstone": _fam("smooth_red_sandstone", "smooth_red_sandstone_stairs",
                                 "smooth_red_sandstone_slab"),
    "cut_red_sandstone": _fam("cut_red_sandstone", slab="cut_red_sandstone_slab"),
    "quartz_block": _fam("quartz_block", "quartz_stairs", "quartz_slab"),
    "smooth_quartz": _fam("smooth_quartz", "smooth_quartz_stairs", "smooth_quartz_slab"),
    "quartz_bricks": _fam("quartz_bricks"),
    "blackstone": _fam("blackstone", "blackstone_stairs", "blackstone_slab", "blackstone_wall"),
    "polished_blackstone": _fam("polished_blackstone", "polished_blackstone_stairs", "polished_blackstone_slab",
                                "polished_blackstone_wall"),
    "polished_blackstone_bricks": _fam("polished_blackstone_bricks", "polished_blackstone_brick_stairs",
                                       "polished_blackstone_brick_slab", "polished_blackstone_brick_wall"),
    "prismarine": _fam("prismarine", "prismarine_stairs", "prismarine_slab", "prismarine_wall"),
    "prismarine_bricks": _fam("prismarine_bricks", "prismarine_brick_stairs", "prismarine_brick_slab"),
    "dark_prismarine": _fam("dark_prismarine", "dark_prismarine_stairs", "dark_prismarine_slab"),
    "nether_bricks": _fam("nether_bricks", "nether_brick_stairs", "nether_brick_slab", "nether_brick_wall",
                          "nether_brick_fence"),
}
for _w in ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "crimson",
           "warped", "bamboo"):
    FAMILIES[f"{_w}_planks"] = _fam(f"{_w}_planks", f"{_w}_stairs", f"{_w}_slab", fence=f"{_w}_fence",
                                    fence_gate=f"{_w}_fence_gate")
COLOURS = ("white", "light_gray", "gray", "black", "brown", "red", "orange", "yellow", "lime", "green",
           "cyan", "light_blue", "blue", "purple", "magenta", "pink")
FAMILIES["terracotta"] = _fam("terracotta")
for _c in COLOURS:
    FAMILIES[f"{_c}_terracotta"] = _fam(f"{_c}_terracotta")
    FAMILIES[f"{_c}_concrete"] = _fam(f"{_c}_concrete")
for _wax in ("", "waxed_"):
    for _age in ("", "exposed_", "weathered_", "oxidized_"):
        FAMILIES[f"{_wax}{_age}copper"] = _fam(f"{_wax}{_age}copper" if _age else f"{_wax}copper_block")
        FAMILIES[f"{_wax}{_age}cut_copper"] = _fam(f"{_wax}{_age}cut_copper", f"{_wax}{_age}cut_copper_stairs",
                                                   f"{_wax}{_age}cut_copper_slab")

_SHADES = {   # the next shades over, for terracotta and concrete alike
    "white": ("light_gray",), "light_gray": ("white", "gray"), "gray": ("light_gray", "cyan"),
    "black": ("gray",), "brown": ("red", "orange"), "red": ("brown", "orange"), "orange": ("red", "yellow"),
    "yellow": ("orange",), "lime": ("green", "yellow"), "green": ("lime",), "cyan": ("light_blue", "gray"),
    "light_blue": ("cyan", "light_gray"), "blue": ("light_blue", "purple"), "purple": ("magenta", "blue"),
    "magenta": ("purple", "pink"), "pink": ("magenta",),
}
NEAR = {
    "stone": ("andesite", "smooth_stone", "stone_bricks"),
    "smooth_stone": ("stone", "polished_andesite"),
    "cobblestone": ("mossy_cobblestone", "andesite"),
    "mossy_cobblestone": ("cobblestone",),
    "stone_bricks": ("polished_andesite", "tuff", "mossy_stone_bricks", "andesite", "cracked_stone_bricks"),
    "mossy_stone_bricks": ("stone_bricks",),
    "cracked_stone_bricks": ("stone_bricks", "tuff"),
    "andesite": ("polished_andesite", "stone_bricks", "tuff", "cobblestone"),
    "polished_andesite": ("stone_bricks", "andesite", "tuff", "smooth_stone"),
    "diorite": ("polished_diorite", "calcite"),
    "polished_diorite": ("diorite", "smooth_quartz", "calcite"),
    "granite": ("polished_granite",),
    "polished_granite": ("granite", "bricks"),
    "tuff": ("andesite", "polished_andesite", "stone_bricks"),
    "calcite": ("polished_diorite", "smooth_quartz"),
    "cobbled_deepslate": ("polished_deepslate", "deepslate_bricks"),
    "polished_deepslate": ("deepslate_bricks", "deepslate_tiles", "cobbled_deepslate"),
    "deepslate_bricks": ("deepslate_tiles", "polished_deepslate", "cobbled_deepslate"),
    "deepslate_tiles": ("deepslate_bricks", "polished_deepslate"),
    "bricks": ("polished_granite", "granite"),
    "mud_bricks": ("packed_mud",),
    "packed_mud": ("mud_bricks",),
    "sandstone": ("smooth_sandstone", "cut_sandstone"),
    "smooth_sandstone": ("sandstone", "cut_sandstone"),
    "cut_sandstone": ("smooth_sandstone", "sandstone"),
    "red_sandstone": ("smooth_red_sandstone", "cut_red_sandstone"),
    "smooth_red_sandstone": ("red_sandstone", "cut_red_sandstone"),
    "cut_red_sandstone": ("smooth_red_sandstone", "red_sandstone"),
    "quartz_block": ("smooth_quartz", "quartz_bricks", "polished_diorite", "calcite"),
    "smooth_quartz": ("quartz_block", "polished_diorite", "calcite"),
    "quartz_bricks": ("quartz_block", "smooth_quartz"),
    "blackstone": ("polished_blackstone", "polished_blackstone_bricks"),
    "polished_blackstone": ("polished_blackstone_bricks", "blackstone"),
    "polished_blackstone_bricks": ("polished_blackstone", "blackstone"),
    "prismarine": ("prismarine_bricks",),
    "prismarine_bricks": ("prismarine", "dark_prismarine"),
    "dark_prismarine": ("prismarine_bricks",),
    "nether_bricks": ("polished_blackstone_bricks",),
    "oak_planks": ("spruce_planks", "birch_planks", "jungle_planks"),
    "spruce_planks": ("dark_oak_planks", "oak_planks"),
    "birch_planks": ("oak_planks", "jungle_planks", "bamboo_planks"),
    "jungle_planks": ("oak_planks", "birch_planks", "acacia_planks"),
    "dark_oak_planks": ("spruce_planks", "mangrove_planks"),
    "acacia_planks": ("jungle_planks", "mangrove_planks"),
    "mangrove_planks": ("acacia_planks", "dark_oak_planks", "crimson_planks"),
    "cherry_planks": ("birch_planks",),
    "crimson_planks": ("mangrove_planks",),
    "warped_planks": ("dark_prismarine",),
    "bamboo_planks": ("birch_planks",),
    "terracotta": ("orange_terracotta", "brown_terracotta"),
}
for _c, _ns in _SHADES.items():
    NEAR[f"{_c}_terracotta"] = tuple(f"{n}_terracotta" for n in _ns) + (("terracotta",) if _c in (
        "orange", "brown") else ())
    NEAR[f"{_c}_concrete"] = tuple(f"{n}_concrete" for n in _ns)
for _wax in ("", "waxed_"):
    _ages = ("", "exposed_", "weathered_", "oxidized_")
    for _i, _age in enumerate(_ages):
        _next = [_ages[j] for j in (_i - 1, _i + 1) if 0 <= j < 4]
        NEAR[f"{_wax}{_age}copper"] = tuple(f"{_wax}{a}copper" for a in _next)
        NEAR[f"{_wax}{_age}cut_copper"] = tuple(f"{_wax}{a}cut_copper" for a in _next)

FORM_OF = {bid: (fam, form) for fam, forms in FAMILIES.items() for form, bid in forms.items()}
MAIN_SHARE = 0.25          # a family is a region's main fill at this share of its tintable blocks


def split_state(state):
    i = state.find("[")
    return (state, "") if i < 0 else (state[:i], state[i:])


def family(state):
    """-> (family, form) of a block state, or None for anything outside the tables (glass, trim,
    logs, modded blocks...)."""
    return FORM_OF.get(split_state(state)[0])


def variant_for(fam, forms, rng):
    """A near family that has every form in `forms`, or None."""
    ok = [n for n in NEAR.get(fam, ()) if n in FAMILIES and all(f in FAMILIES[n] for f in forms)]
    return rng.choice(ok) if ok else None


def swap(state, to):
    """The same block in family `to`, its state (facing, half, shape, waterlogged...) kept."""
    bid, props = split_state(state)
    fam, form = FORM_OF[bid]
    return FAMILIES[to][form] + props


def plan(regions, blocks, keep, rng, share=1 / 3):
    """regions: [(key, [positions])] in a stable order; blocks: {pos: state}; keep(pos) -> True
    for a block that never changes (a framework edge). -> ({pos: new state}, [(key, {family:
    variant})]) with about `share` of the regions that have a main fill given a variant."""
    cands = []
    for key, pts in regions:
        count, forms = collections.Counter(), collections.defaultdict(set)
        for p in pts:
            if keep(p) or p not in blocks:
                continue
            f = family(blocks[p])
            if f:
                count[f[0]] += 1
                forms[f[0]].add(f[1])
        tintable = sum(count.values())
        mains = {}
        for fam, n in count.most_common(2):
            if n >= MAIN_SHARE * tintable:
                to = variant_for(fam, forms[fam], rng)
                if to:
                    mains[fam] = to
        if mains:
            cands.append((key, pts, mains))
    pick = set(rng.sample(range(len(cands)), min(len(cands), max(1, round(share * len(regions))))
                          )) if cands else set()
    out, chosen = {}, []
    for n, (key, pts, mains) in enumerate(cands):
        if n not in pick:
            continue
        chosen.append((key, mains))
        for p in pts:
            if keep(p) or p not in blocks:
                continue
            f = family(blocks[p])
            if f and f[0] in mains:
                out[p] = swap(blocks[p], mains[f[0]])
    return out, chosen


def write_twin(original, film_blocks, tinted, name=None):
    """Write `<original stem>_tinted.schem` beside `original` (never touched): the original's
    blocks, size and offset, with `tinted` ({film pos: state}) in place. film_blocks: the film's
    {pos: state} before tinting, aligned onto the file by their least corner and checked block by
    block. -> the twin's path."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(here))
    import schemgen
    import verify
    dec = verify.decode(original)
    got = dec["blocks"]
    fmin = tuple(min(p[i] for p in film_blocks) for i in range(3))
    gmin = tuple(min(p[i] for p in got) for i in range(3))
    shift = tuple(gmin[i] - fmin[i] for i in range(3))
    for p, s in film_blocks.items():
        q = (p[0] + shift[0], p[1] + shift[1], p[2] + shift[2])
        if got.get(q) != s:
            raise ValueError(f"{original} does not hold the film's blocks (at {q}: {got.get(q)!r}, film "
                             f"{s!r}): rebuild it from its script before writing a twin")
    sb = schemgen.Build()
    sb.blocks = dict(got)
    for p, s in tinted.items():
        sb.blocks[(p[0] + shift[0], p[1] + shift[1], p[2] + shift[2])] = s
    W, H, L = dec["dims"]
    off = dec["offset"]
    stem = name or os.path.splitext(os.path.basename(original))[0] + "_tinted"
    return schemgen.save(sb, stem, directory=os.path.dirname(os.path.abspath(original)),
                         origin_at=(-off[0], -off[1], -off[2]), volume=((0, 0, 0), (W - 1, H - 1, L - 1)),
                         metadata={"TintOf": os.path.basename(original)})
