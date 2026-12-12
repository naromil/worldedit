"""styles.py — the block roles a template fills, and the check that every role was chosen.

There are no preset palettes and no default blocks: the template (building.py / road.py) is
the geometry and the house style, and the blocks are chosen for each build, role by role,
and passed as `Plan.building(..., blocks={...})` / `Plan.road(..., blocks={...})`.  A role
the template reaches without a block chosen raises; set an optional role (row, sill, door,
plinth, joint, over, post, medallion, centre) to None to leave it out.
"""
from __future__ import annotations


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
# crown      piers="thick", every roof kind: the block the column converges in above the
#            cornice — the palace's quartz_block head (2 out and the diagonal stop flush at
#            the roof plane, 1 out one higher, the axis post two higher; a hip roof flows
#            round it)                                                       default quoin
# finial     optional light on each 1-out crown block, two above the roof plane (the
#            palace's end_rod, a lantern); unset or None = none
# column_base  piers="thick": a plinth course where each column starts (two blocks at street
#            level, one on a terrace or lower roof)                      unset or None = none
# column_cap   piers="thick": a stairs id; the column's outer layer steps back where it ends
#            under no crown (top block gone, a stair sloping outward under it)   unset = square
# gable      the triangle under a gable / gambrel roof's open ends         default wall_upper
#
# facade pieces (facades.py) — only reached by a template / keyword that uses a piece:
# accent     jambs, keystones, mullions, timber, pilasters                  default quoin
# trim       stairs for hoods, arch shoulders, canopies, corbels   default row / coping
# shutter    a trapdoor id: open shutters beside framed windows      unset or None = none
# rail       fence / wall / bars: the balcony railing                 needed by "balcony"
# balcony    slab: the balcony floor                                         default sill
# wall_mix   {block: share} weathered blocks scattered through piece walls  (optional)
# wall_upper_mix  the same for a wall_upper that is not the wall block      (optional)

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


class Palette(dict):
    """role -> block id; reading a role nobody chose is an error, not a fallback."""

    def __init__(self, kind, roles):
        super().__init__(roles)
        self.kind = kind

    def __missing__(self, role):
        raise KeyError(f"{self.kind} role {role!r} has no block chosen: pass it in blocks= "
                       f"(None leaves an optional role out)")

    def get(self, role, *_):
        return self[role]


def building_style(blocks: dict) -> Palette:
    st = dict(blocks or {})
    # role-to-role: an unset role repeats a block that *was* chosen, never a preset id
    for role, src in (("wall_upper", "wall"), ("party", "wall"), ("quoin", "frame"),
                      ("beam", "frame"), ("deck", "floor"), ("crown", "quoin")):
        if role not in st and src in st:
            st[role] = st[src]
    if "crown" not in st and "quoin" in st:
        st["crown"] = st["quoin"]
    # facade pieces (facades.py): accent / trim / balcony repeat chosen roles when unset
    if "accent" not in st and "quoin" in st:
        st["accent"] = st["quoin"]
    if "trim" not in st:
        for src in ("row", "coping"):
            if str(st.get(src) or "").endswith("_stairs"):
                st["trim"] = st[src]
                break
    if "balcony" not in st and st.get("sill"):
        st["balcony"] = st["sill"]
    if "flight" not in st and str(st.get("coping") or "").endswith("_stairs"):
        st["flight"] = st["coping"]
    return Palette("building", st)


def road_style(blocks: dict) -> Palette:
    st = {k: (dict(v) if isinstance(v, dict) else v) for k, v in (blocks or {}).items()}
    floor = st.get("floor") or {}
    if any(ln not in floor for ln in (1, 2, 3, 4)):
        raise KeyError("road role 'floor' needs a block for every lane 1-4: "
                       "blocks={'floor': {1: ..., 2: ..., 3: ..., 4: ...}, ...}")
    return Palette("road", st)
