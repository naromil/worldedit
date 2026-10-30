"""styles.py — the block palettes: one dict per style, role -> block id.

A *style* is a level's material family (the theme changes level by level, not cell by
cell); a *template* (building.py / road.py) is the geometry.  Any template takes any style,
and any role can be overridden per building: `Plan.building(..., style="academy",
blocks={"glass": "minecraft:light_blue_stained_glass"})`.

Every id below was measured in the user's own world (Othplein, `saves/Above and Beyond`,
2026-10-30) or is QCSimple's own default; the level each one comes from is noted.
"""
from __future__ import annotations

from .blocks import LANTERN

# --- building roles ---------------------------------------------------------------------
#
# frame      vertical edges of every unit (QC framework): the piers.  Axis blocks get axis=y
# beam       horizontal edges at the storey planes (QC framework); axis along the edge
# quoin      the outward pier mass for piers="dense"/"2x2" (QC column)       default frame
# floor      the 7x7 at every storey plane (QC floor) — floor below, ceiling above
# wall       exterior faces, ground storey, 1 thick on the boundary plane
# wall_upper exterior faces above the ground storey                         default wall
# party      walls between two units of one building (QC inner wall / gate) default wall
# glass      window / curtain glass, a full block (panes need connections the paste won't make)
# row        the cornice one block outside every intermediate storey plane (QC row); stairs
#            go upside-down against the wall.  None = off
# coping     stairs in the wall plane on the top plane (under a hip roof)
# roof       hip roof stairs;  roof_slab its flat top;  roof_full the valley block
# sill       slab under a window, one outside (None = off)
# capital    QC inner column: the plus-shaped capital/base round an open-hall crossing
# light      wall light, walk+6 centred on every walled face; a full block (sea_lantern…)
#            is set *into* the wall instead (the palace's way)
# hang       the centre light of an open bay
# door       door id, None = an open 3-high archway
# parapet    a *_wall block: the flat-roof parapet
# deck       flat-roof surface (default floor);  bed / plant: the roof-garden bed + its plant
# flight     stairs id for the interior stair flights                      default row/coping
# plinth     the QC "wall" ring one under the lowest floor (None = off)
# foundation fill under the ground floor when Plan(foundation=n)

BUILDING_STYLES = {
    # QCSimple's own defaults (BlockConfig.applyDefaultConfig) — the reference palette
    "qcsimple": dict(
        frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
        quoin="minecraft:spruce_log", floor="minecraft:spruce_planks",
        wall="minecraft:deepslate_bricks", party="minecraft:deepslate_bricks",
        glass="create:framed_glass", row="minecraft:chiseled_deepslate",
        coping="minecraft:deepslate_brick_stairs", roof="minecraft:deepslate_tile_stairs",
        roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
        sill="minecraft:deepslate_tile_slab", capital="minecraft:stripped_spruce_log",
        light="amendments:wall_lantern", hang="minecraft:lantern", door="minecraft:spruce_door",
        parapet="minecraft:deepslate_brick_wall", plinth="minecraft:deepslate_tiles",
        foundation="minecraft:cobbled_deepslate", bed="minecraft:moss_block",
        plant="minecraft:flowering_azalea"),
    # floors y78-86: stone bricks / small bricks + polished deepslate, framed-glass curtain,
    # stone-brick-stairs cornice (half=top, 1036 placements), stone_brick_wall rails (2576)
    "othplein_stone": dict(
        frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
        floor="minecraft:smooth_stone", wall="rechiseled:stone_small_bricks",
        wall_upper="rechiseled:stone_small_bricks", party="minecraft:stone_bricks",
        glass="create:framed_glass", row="minecraft:stone_brick_stairs",
        coping="minecraft:stone_brick_stairs", roof="minecraft:deepslate_tile_stairs",
        roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
        sill="minecraft:smooth_stone_slab", capital="minecraft:chiseled_stone_bricks",
        light="amendments:wall_lantern", hang="minecraft:lantern",
        door="minecraft:spruce_door", parapet="minecraft:stone_brick_wall",
        plinth="minecraft:chiseled_stone_bricks", foundation="minecraft:stone_bricks",
        bed="minecraft:moss_block", plant="minecraft:flowering_azalea"),
    # floor y94, the transport level: smooth stone + tuff, framed glass dominant in the wall
    # planes (1308 per face side), andesite bars rails, oak log frame (243 in wall planes)
    "othplein_industrial": dict(
        frame="minecraft:oak_log", beam="minecraft:stripped_oak_log",
        floor="minecraft:smooth_stone", wall="quark:polished_tuff", party="quark:tuff_bricks",
        glass="create:framed_glass", row="minecraft:smooth_stone_slab",
        coping="minecraft:stone_brick_stairs", roof="minecraft:deepslate_tile_stairs",
        roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
        sill=None, capital="minecraft:polished_basalt", light="amendments:wall_lantern",
        hang="minecraft:lantern", door="create:framed_glass_door",
        parapet="create:andesite_bars", plinth="minecraft:smooth_stone",
        foundation="minecraft:stone_bricks", bed="minecraft:moss_block",
        plant="minecraft:flowering_azalea"),
    # floor y118, the academy: cut sandstone + dark oak, red-sandstone piers, sandstone-stairs
    # cornice (1690 in the skin), lanterns; the 95%-rated review cell is this family
    "academy": dict(
        frame="minecraft:red_sandstone", beam="minecraft:cut_red_sandstone",
        floor="minecraft:cut_sandstone", wall="minecraft:sandstone",
        party="minecraft:cut_sandstone", glass="minecraft:light_blue_stained_glass",
        row="minecraft:sandstone_stairs", coping="minecraft:sandstone_stairs",
        roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
        roof_full="minecraft:dark_oak_planks", sill="minecraft:cut_sandstone_slab",
        capital="minecraft:chiseled_sandstone", light="minecraft:lantern",
        hang="minecraft:lantern", door="minecraft:dark_oak_door",
        parapet="minecraft:sandstone_wall", plinth="minecraft:cut_red_sandstone",
        foundation="minecraft:sandstone", bed="minecraft:moss_block",
        plant="minecraft:flowering_azalea"),
    # the underground White Palace (floors y%8==0): quartz, sea lanterns set into the wall
    "palace": dict(
        frame="minecraft:quartz_pillar", beam="minecraft:quartz_pillar",
        floor="minecraft:smooth_quartz", wall="minecraft:quartz_bricks",
        party="minecraft:quartz_block", glass="minecraft:white_stained_glass",
        row="minecraft:quartz_stairs", coping="minecraft:quartz_stairs",
        roof="minecraft:quartz_stairs", roof_slab="minecraft:quartz_slab",
        roof_full="minecraft:quartz_block", sill="minecraft:quartz_slab",
        capital="minecraft:chiseled_quartz_block", light="minecraft:sea_lantern",
        hang="minecraft:sea_lantern", door="minecraft:birch_door",
        parapet="biomesoplenty:jacaranda_fence", plinth="minecraft:quartz_bricks",
        foundation="minecraft:quartz_block", bed="minecraft:moss_block",
        plant="minecraft:flowering_azalea"),
}

# --- road roles --------------------------------------------------------------------------
#
# A road is 7 wide.  Its blocks are addressed by *lane*: the Chebyshev distance to the
# nearest block that is not road (a building's plane, a corner post), capped at 4.  So a
# straight street reads 1 2 3 4 3 2 1 across, and the lanes turn every bend and wrap every
# corner post by themselves.
#
# floor[lane]   the surface, y0
# joint[lane]   the surface on a transverse cell plane (x%8 == 0 or z%8 == 0): the light and
#               joint line, every 8 blocks, both sides — the measured light pitch
# over[lane]    furniture at y1, continuous (a hedge, a parapet); never at a door opening
# post[lane]    a column standing on the joint, y1 upward (a lantern post); never at a door
# medallion     the 3x3 at the centre of a bend / tee / cross;  centre: its middle block
#
# Nothing a road places is outside the 7: the plane either side belongs to the buildings.

_PAVE = "rechiseled:stone_path_connecting"
_SQUARES = "rechiseled:stone_squares_connecting"
_GLOW = "rechiseled:glowstone_small_tiles_connecting"
_WAVES = "rechiseled:stone_waves_connecting"

ROAD_STYLES = {
    # the interior street (qcroads_system): paving, dark edge course, lights inlaid in the
    # course on every transverse plane, squares medallion with a light at the crossing
    "kerb_lane": dict(
        floor={1: "minecraft:dark_prismarine", 2: _PAVE, 3: _PAVE, 4: _PAVE},
        joint={1: "minecraft:sea_lantern"},
        over={}, post={}, medallion=_SQUARES, centre="minecraft:sea_lantern"),
    # Othplein's roof-level street (floor y126), read block by block on 2026-10-30:
    #   lane 1  smooth_stone + yellow-maple hedge;  post = smooth_stone + lantern every 8
    #   lane 2  glowstone tiles, quark framed-glass-pane parapet;  joint = smooth_stone
    #   lane 3-4  stone squares, 3 wide;  crossing = stone-waves 3x3 with a glowstone centre
    "promenade": dict(
        floor={1: "minecraft:smooth_stone", 2: _GLOW, 3: _SQUARES, 4: _SQUARES},
        joint={2: "minecraft:smooth_stone"},
        over={1: "biomesoplenty:yellow_maple_leaves", 2: "quark:framed_glass_pane"},
        post={1: ["minecraft:smooth_stone", LANTERN]},
        medallion=_WAVES, centre="rechiseled:glowstone_small_tiles"),
    # the same street's other side: grass + lavender bed, obsidian-pillar posts every 8
    "garden_walk": dict(
        floor={1: "minecraft:grass_block", 2: _GLOW, 3: _SQUARES, 4: _SQUARES},
        joint={1: "minecraft:polished_blackstone", 2: "minecraft:smooth_stone"},
        over={1: "biomesoplenty:lavender", 2: "quark:framed_glass_pane"},
        post={1: ["rechiseled:obsidian_pillars_connecting", "rechiseled:obsidian_pillars_connecting"]},
        medallion=_WAVES, centre="rechiseled:glowstone_small_tiles"),
    # the concrete plaza (spaceport level): white field, gray border 2 wide, froglights set
    # into the border on every transverse plane; a surface, so nothing stands on it
    "plaza": dict(
        floor={1: "minecraft:gray_concrete", 2: "minecraft:gray_concrete",
               3: "minecraft:white_concrete", 4: "minecraft:white_concrete"},
        joint={1: "minecraft:pearlescent_froglight[axis=y]"},
        over={}, post={}, medallion="minecraft:white_concrete",
        centre="minecraft:pearlescent_froglight[axis=y]"),
    # the industrial walk (y126 x-168, z307): iron catwalk, andesite-bars rail in lane 1
    "catwalk": dict(
        floor={1: "minecraft:smooth_stone", 2: "createdeco:industrial_iron_catwalk[bottom=false,waterlogged=false]",
               3: "createdeco:industrial_iron_catwalk[bottom=false,waterlogged=false]",
               4: "createdeco:industrial_iron_catwalk[bottom=false,waterlogged=false]"},
        joint={1: "minecraft:smooth_stone"},
        over={1: "create:andesite_bars"},
        post={1: ["create:andesite_encased_shaft[axis=y]", LANTERN]},
        medallion="minecraft:smooth_stone", centre="minecraft:pearlescent_froglight[axis=y]"),
}

# The measured y126 crossing also carries a 5x5 fountain.  On a 9x9 QC crossing a basin that
# size would close the 3-wide body, so the road templates keep the crossing flush.


def building_style(name: str, overrides: dict | None = None) -> dict:
    st = dict(BUILDING_STYLES[name])
    st.update(overrides or {})
    st.setdefault("wall_upper", st["wall"])
    st.setdefault("party", st["wall"])
    st.setdefault("quoin", st["frame"])
    st.setdefault("beam", st["frame"])
    st.setdefault("deck", st["floor"])
    st.setdefault("flight", st.get("coping") if str(st.get("coping", "")).endswith("_stairs")
                  else "minecraft:stone_brick_stairs")
    return st


def road_style(name: str, overrides: dict | None = None) -> dict:
    st = {k: (dict(v) if isinstance(v, dict) else v) for k, v in ROAD_STYLES[name].items()}
    for k, v in (overrides or {}).items():
        if isinstance(v, dict) and isinstance(st.get(k), dict):
            st[k].update(v)
        else:
            st[k] = v
    return st
