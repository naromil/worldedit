"""building.py — the QC building template: a set of units -> blocks, in the house style.

A building is a set of QC units on the 8-grid: `{(cx, cz): storeys}`.  Each unit is the
9x9x9 cell of qcmodel.py (local 0 and 8 are shared boundary planes, interior 1..7), and the
template places the nine QC components in the shape measured on Othplein
(`references/conventions.md`) instead of QCSimple's raw default structures:

    QC role        here
    framework      `frame` on every vertical edge (axis y), `beam` on the horizontal edges at
                   each storey plane (axis along the edge) — open-hall crossings keep their pier
    floor          `floor` 7x7 at every storey plane (the storey below's ceiling)
    outer wall     exterior faces 1 thick ON the plane, glazed by the template's facade
    inner wall     a party wall on the shared plane                 (partition "walls")
    gate           the same with a 3x3 passage at floor level      (partition "rooms")
    inner column   a plus-shaped `capital` at y1 and y7 round an open-hall crossing
    row            `row` one block outside every storey plane of an exposed face, the roof
                   plane included: there it runs directly under the eave / parapet
    column         piers "dense"/"2x2": the outward quoin at the convex corners;
                   piers "thick": QCSimple's 2-out column at every exposed vertical edge
    wall           `plinth` ring one under the lowest floor (off unless asked)

plus what the review rules add: one light per walled face at walk+6 (centre light in an open
bay), coping in the wall plane and the roof one block proud of it, doors on the road faces,
a stair flight between storeys, sills under windows.

Coordinates are plan-local (see road.py); storey s of cell (cx, cz) has its floor plane at
y 8s.  Everything outside the building's own columns is *outward* decoration and is handed
back separately, so the planner can drop what would land on a road or a neighbour.
"""
from __future__ import annotations

import collections

from . import facades as FP
from .blocks import (DIRS, FACING, LANTERN, LANTERN_HANG, OPP, SIDES, base, cornice,
                     cornice_corner, cornice_inner, door, oriented, slab, stair, wall_light)

CHAIN = "minecraft:chain[axis=y,waterlogged=false]"
_SIDE = {(-1, 0): "W", (1, 0): "E", (0, -1): "N", (0, 1): "S"}


def _cap_stair(sid, kind, out):
    """The stair that ends a thick column's outer layer, sloping outward (soften_columns)."""
    ox, oz = out
    if kind == "arm":
        return stair(sid, OPP[_SIDE[out]])             # back to the wall, sloping outward
    sx, sz = _SIDE[(ox, 0)], _SIDE[(0, oz)]
    fac = OPP[sx]
    left = {"N": "W", "W": "S", "S": "E", "E": "N"}[fac]
    return stair(sid, fac, "bottom", "outer_left" if OPP[sz] == left else "outer_right")


class soften:
    """soften(cap=..., base=...): the thick columns' ends as the `column_cap` / `column_base`
    roles (#161).  Pass it as `finish=` (the old hook spelling, which Plan.building turns into
    the two roles) or put the roles in `blocks=` yourself.  Still callable on a Building, so a
    build's own finish hook can run it first and then add its own touches."""

    def __init__(self, cap=None, base=None):
        self.cap, self.base = cap, base

    def roles(self):
        return {k: v for k, v in (("column_cap", self.cap), ("column_base", self.base)) if v}

    def __call__(self, b):
        saved = {k: b.m[k] for k in ("column_cap", "column_base") if k in b.m}
        b.m.update({"column_cap": self.cap, "column_base": self.base})
        try:
            b.soften_columns()
        finally:
            for k in ("column_cap", "column_base"):
                b.m.pop(k, None)
            b.m.update(saved)
CCW = {"N": "W", "W": "S", "S": "E", "E": "N"}
PITCHED = ("hip", "gable", "gambrel", "mansard")

# --- facades: (a along the face 1..7, y 1..7 in the storey) -> glass? ---------------------
FACADES = {
    "blind": lambda a, y: False,
    "punched": lambda a, y: 3 <= a <= 5 and 2 <= y <= 4,      # Cape Haven house, qc10 cottage
    "tall": lambda a, y: 3 <= a <= 5 and 2 <= y <= 6,
    "band": lambda a, y: 2 <= a <= 6 and 2 <= y <= 5,
    "curtain": lambda a, y: True,                            # Othplein: glass over the storey
    "shopfront": lambda a, y: y <= 4,
    "clerestory": lambda a, y: 2 <= a <= 6 and 5 <= y <= 6,
}

# --- templates: geometry choices only; blocks come from the style --------------------------
#
# partition  "open" (hall bays, capitals at crossings) | "rooms" (party wall + gate on every
#            shared side) | "walls" (party wall, no gate — say how the rooms are reached)
# facade / facade_ground / facade_top   the window pattern of exterior faces
# roof       "hip" | "gable" (two slopes, gable walls) | "gambrel" (gable, steep lower pitch:
#            a barn) | "mansard" (four steep slopes, flat top) | "flat" (parapet) | "garden"
#            (flat + moss bed + plant) | "none";  roof_axis "x"/"z" (gable ridge, default the
#            longer side), roof_steep (gambrel/mansard steep steps, default 2)
# piers      "normal" (in the plane) | "dense" (+1 out along each edge) | "2x2" (+ diagonal)
#            | "thick" (QCSimple's column: +2 out from every exposed face at every vertical
#            edge, bay joints included, + the diagonal at convex corners; it is kept over a
#            road and the road gives way under it)
# doors      "one" | "every" (every ground unit on a road) | [(cx, cz, side), ...]
# door_width 1 (a real door) | 3 (an archway, also used when the style has door=None)
# lights     "wall" (walk+6 per walled face, centre light in open bays) | "centre" | "none"
# stairs     True: one flight per storey change per connected group (a dog-leg; a centre
#            flight through a hall with open sides at both ends)
# row, sills, plinth   on/off;  roof_rise: the hip stops rising after this many blocks
# floorless  bigger rooms, 1 (T60): units with no floor on their lower plane, so each joins
#            the unit below into one room of 2+ storeys.  {(cx, cz): (lo, hi)} (storeys
#            lo..hi-1, lo >= 1) or [(cx, cz, storey), ...].  The framework stays (beams and
#            posts at the open plane), so each is still a unit; nobody walks on that storey.
# hollow     bigger rooms, 2 (T60): cells of the building left with no unit at all, so no post
#            or beam stands in the middle of a big room.  {(cx, cz): (lo, hi)} (storeys
#            lo..hi-1), {(cx, cz): lo} (lo up to the cell's top) or [(cx, cz), ...] (the whole
#            cell).  The room is the ring of units round it: every side of a hollow storey
#            must be a unit or another hollow one.  The hollow gets a floor on its lowest
#            plane (unless units stand under it) and a ceiling on its top plane (unless units
#            stand over it); the roof covers it like a unit.  Not units: QC splits leave them
#            out, so their floor and ceiling are not any unit's blocks.
# hollow_top what a hollow's top storey (nothing built over it) has above it (T61):
#            "ceiling" (default): its own ceiling on the top plane, the roof over that;
#            "roof": no ceiling of its own, so the room opens straight up into a pitched roof
#            (the light hangs on a chain from the roof), and under a flat or garden roof the
#            roof's deck is its one ceiling, laid over the joints too.  A building with no
#            roof keeps the ceiling.  A str, or {(cx, cz): "roof" | "ceiling"} per hollow cell.
TEMPLATES = {
    "house": dict(partition="rooms", facade="punched", roof="hip", piers="normal",
                  doors="one", door_width=1, lights="wall", stairs=True, row=True,
                  sills=True, plinth=False, roof_rise=6),
    "shop": dict(partition="rooms", facade="punched", facade_ground="shopfront", roof="hip",
                 piers="normal", doors="every", door_width=1, lights="wall", stairs=True,
                 row=True, sills=True, plinth=False, roof_rise=6),
    "hall": dict(partition="open", facade="band", roof="hip", piers="dense", doors="one",
                 door_width=3, lights="wall", stairs=True, row=True, sills=True,
                 plinth=False, roof_rise=6),
    "office": dict(partition="open", facade="curtain", roof="flat", piers="normal",
                   doors="one", door_width=1, lights="wall", stairs=True, row=True,
                   sills=False, plinth=False, roof_rise=6),
    "warehouse": dict(partition="open", facade="clerestory", roof="hip", piers="dense",
                      doors="one", door_width=3, lights="wall", stairs=True, row=True,
                      sills=False, plinth=False, roof_rise=4),
    "tower": dict(partition="rooms", facade="tall", roof="hip", piers="2x2", doors="one",
                  door_width=1, lights="wall", stairs=True, row=True, sills=True,
                  plinth=False, roof_rise=8),
    "academy": dict(partition="rooms", facade="punched", roof="garden", piers="2x2",
                    doors="one", door_width=1, lights="wall", stairs=True, row=True,
                    sills=True, plinth=False, roof_rise=6),
    # --- piece templates (facades.py): faces designed in depth, rhythms along a run ---
    # a narrow town house: framed ground floor round a portal, oriels and balconies
    # alternating above, paired lights under the eaves
    "townhouse": dict(partition="rooms", facade_ground="framed", facade=["bay", "balcony"],
                      facade_top="twin", roof="hip", piers="2x2", doors="one", door_width=1,
                      lights="wall", stairs=True, row=True, sills=False, plinth=False,
                      roof_rise=6, portal=True),
    # a villa: an arcaded ground floor, balconies between round-headed windows, a roof garden
    "villa": dict(partition="rooms", facade_ground="arcade", facade=["arched", "balcony"],
                  facade_top="arched", roof="garden", piers="dense", doors="one",
                  door_width=1, lights="wall", stairs=True, row=True, sills=False,
                  plinth=False, roof_rise=6, portal=True),
    # a chapel / hall of worship: lancet triplets, round windows in the end bays
    "chapel": dict(partition="open", facade="lancet", facade_end="oculus", roof="hip",
                   piers="2x2", doors="one", door_width=3, lights="wall", stairs=True,
                   row=True, sills=False, plinth=False, roof_rise=8, portal=True),
    # a manor: pilastered ground floor, framed / twin / framed rhythm, oriels at the ends,
    # arched windows under the cornice
    "manor": dict(partition="rooms", facade_ground="pilastered",
                  facade=["framed", "twin"], facade_end="bay", facade_top="arched",
                  roof="hip", piers="2x2", doors="one", door_width=1, lights="wall",
                  stairs=True, row=True, sills=False, plinth=False, roof_rise=6,
                  portal=True),
    # a cottage: framed (shuttered, if a shutter is chosen) ground floor, timbered above
    "cottage": dict(partition="rooms", facade_ground="framed", facade="timber",
                    roof="hip", piers="normal", doors="one", door_width=1, lights="wall",
                    stairs=True, row=True, sills=False, plinth=False, roof_rise=5,
                    portal=True),
    # a workshop / mill: framed ground floor, louvred clerestories, diaper on blind faces
    "workshop": dict(partition="open", facade_ground="framed", facade="louvred",
                     facade_blind="diaper", roof="hip", piers="dense", doors="one",
                     door_width=3, lights="wall", stairs=True, row=True, sills=False,
                     plinth=False, roof_rise=4, portal=True),
    # a library / museum: arcaded ground floor, arched reading rooms, round windows on top
    "library": dict(partition="open", facade_ground="arcade", facade="arched",
                    facade_top="oculus", roof="flat", piers="2x2", doors="one",
                    door_width=3, lights="wall", stairs=True, row=True, sills=False,
                    plinth=False, roof_rise=6, portal=True),
    # a loft / modern block: curtain glass on accent mullions, framed end bays
    "loft": dict(partition="open", facade="mullioned", facade_end="framed", roof="flat",
                 piers="normal", doors="one", door_width=1, lights="wall", stairs=True,
                 row=True, sills=False, plinth=False, roof_rise=6, portal=True),
    # QCSimple's look: solid outer walls, gates, plinth ring, nothing on top
    "qc_raw": dict(partition="rooms", facade="blind", roof="none", piers="dense",
                   doors="one", door_width=3, lights="none", stairs=False, row=True,
                   sills=False, plinth=True, roof_rise=0),
}


# Pieces that vary the plain templates' walls (#150, user 2026-12-09, option 1: "templates get
# their own facades"), per QC Style Rules: "use varied facade pieces (arched, bay, timber,
# arcade, lancet ...) per storey, along a run and at the ends". A ground storey of its own and,
# where the template had none, end bays, so a two-storey building or a run of three (one
# storey too) is never one facade all over. They go with the template's own facade: a building that sets `facade`
# itself gets none of them (unless it names them too), and `pieces=False` (a Plan's or a
# building's) turns them off, as the builds made before 2026-12-09 do. qc_raw has none: its
# blind walls are QCSimple's look on purpose.
TEMPLATE_PIECES = {
    "house": dict(facade_ground="framed", facade_end="bay"),
    "hall": dict(facade_ground="arcade", facade_end="arched"),
    "office": dict(facade_ground="pilastered", facade_end="mullioned"),
    "warehouse": dict(facade_ground="framed", facade_end="louvred"),
    "tower": dict(facade_ground="arched", facade_end="twin"),
    "academy": dict(facade_ground="arcade", facade_end="bay"),
    "chapel": dict(facade_ground="arched"),
    "loft": dict(facade_ground="french"),
    # the piece templates had a ground storey of their own but nothing at the ends, so one
    # storey of them was still one facade along a run
    "shop": dict(facade_end="framed"),
    "townhouse": dict(facade_end="pilastered"),
    "villa": dict(facade_end="bay"),
    "cottage": dict(facade_end="bay"),
    "workshop": dict(facade_end="louvred"),
    "library": dict(facade_end="pilastered"),
}


def template(name: str, overrides: dict | None = None) -> dict:
    t = dict(TEMPLATES[name])
    o = dict(overrides or {})
    if o.pop("pieces", True) and "facade" not in o:
        t.update(TEMPLATE_PIECES.get(name, {}))
    t.update(o)
    t.setdefault("facade_ground", t["facade"])
    t.setdefault("facade_top", t["facade"])
    t.setdefault("door_sides", ("S", "E", "W", "N"))
    t.setdefault("party", {})
    t.setdefault("facade_end", None)      # the end units of a run of >= 3 (a piece name)
    t.setdefault("facade_blind", "blind")  # faces against a taller neighbour
    t.setdefault("portal", False)          # dress every door bay (facades.portal)
    t.setdefault("facade_at", {})          # {(cx, cz, storey[, side]): name} per unit
    t.setdefault("floorless", {})          # bigger rooms (T60), see the comment above TEMPLATES
    t.setdefault("hollow", {})
    t.setdefault("hollow_top", "ceiling")  # T61: "roof" opens a top hollow onto the roof
    for key in ("facade", "facade_ground", "facade_top", "facade_end", "facade_blind",
                "facade_at"):
        v = t[key]
        for f in (v.values() if isinstance(v, dict) else v if isinstance(v, (list, tuple))
                  else [v]):
            if f is not None and f not in FACADES and f not in FP.PIECES:
                raise KeyError(f"{key}={f!r}: not a facade ({sorted(FACADES)}) "
                               f"or a piece ({sorted(FP.PIECES)})")
    return t


class Building:
    """One building.  `units` {(cx, cz): storeys}; `ctx` answers for the cells around it:

        ctx.kind(cell)    -> "road" | "building" | None
        ctx.storeys(cell) -> how many storeys stand there (0 for road / empty)

    `base` {(cx, cz): lowest storey} lifts a cell's units off the ground: a *span* — a bridge,
    an arch or a cantilever over a road or an empty cell, its units standing on its neighbours'
    frames.  `cols` (the building's own ground) leaves span cells out, so the road under a
    span stays the road's; `allcols` has every cell.
    """

    def __init__(self, name, units, tpl, style, ctx, base=None):
        self.name = name
        self.cells = dict(units)
        self.base = dict(base or {})
        self.t = tpl
        self.m = style
        self.ctx = ctx
        self.units = {(cx, s, cz) for (cx, cz), n in self.cells.items()
                      for s in range(self.base.get((cx, cz), 0), n)}
        self.allcols = {(cx * 8 + x, cz * 8 + z) for (cx, cz) in self.cells
                        for x in range(9) for z in range(9)}
        self.cols = {(cx * 8 + x, cz * 8 + z) for (cx, cz) in self.cells
                     if not self.base.get((cx, cz)) for x in range(9) for z in range(9)}
        self.b = {}
        self.outward = set()        # positions outside our columns (cornice, sill, eave…)
        self.pier = {}              # outward pier block -> what it overwrote (None: nothing);
                                    # a pier over a road is dropped whole, uncovering that
        self.thick = set()          # plan (x, z) of piers="thick" columns: kept over roads
        self.doors = []             # (unit, side)
        self.flights = []           # (unit, side)
        self.stair_room = set()     # air a flight needs: 3 over every step, 2 before/after (lights keep out)
        self.openings = set()       # plan (x, z) in front of a door: road keeps it free
        self.notes = []
        self.facade_seen = {}       # facade / piece name -> {(unit, side)} on non-blind faces
        self.crowned = set()        # (x, z, y1) of thick_runs whose top was crowned
        self.relief = []            # sets of relief positions the planner drops together
        self.piece_faces = set()    # (unit, side) drawn by a facade piece (facades.py)
        self.room_plane = []        # (hollow storey, "floor" | "ceiling") of each plane laid
        self.voids = self._hollow()  # (cx, s, cz) of the building with no unit: room, no frame
        self.units -= self.voids
        self.floorless = self._floorless()
        self._check_rooms()

    # -- bigger rooms (T60) ----------------------------------------------------------------
    def _hollow(self):
        spec = self.t.get("hollow") or {}
        if not isinstance(spec, dict):
            spec = {c: (0, self.cells[c]) if c in self.cells else (0, 0) for c in spec}
        out = set()
        for c, r in spec.items():
            if c not in self.cells or self.base.get(c):
                raise ValueError(f"{self.name}: hollow {c} is not one of the building's own "
                                 "ground cells")
            lo, hi = (r, self.cells[c]) if isinstance(r, int) else r
            if not 0 <= lo < hi <= self.cells[c]:
                raise ValueError(f"{self.name}: hollow {c} {(lo, hi)}: needs "
                                 f"0 <= lo < hi <= {self.cells[c]} (the cell's storeys)")
            out |= {(c[0], s, c[1]) for s in range(lo, hi)}
        return out

    def _floorless(self):
        spec = self.t.get("floorless") or {}
        if isinstance(spec, dict):
            out = {(c[0], s, c[1]) for c, (lo, hi) in spec.items() for s in range(lo, hi)}
        else:
            out = {(cx, s, cz) for (cx, cz, s) in spec}
        for u in sorted(out):
            if u not in self.units:
                raise ValueError(f"{self.name}: floorless {u}: no unit there (cx, storey, cz)")
            under = (u[0], u[1] - 1, u[2])
            if under not in self.units and under not in self.voids:
                raise ValueError(f"{self.name}: floorless {u}: needs a unit or a hollow under "
                                 "it to join")
        return out

    def _check_rooms(self):
        for v in sorted(self.voids):
            for side in SIDES:
                if not self.nb(v, side):
                    raise ValueError(f"{self.name}: hollow {v} is open to the {side}: a hollow "
                                     "storey needs a unit or another hollow one on every side")

    def top_kind(self, v):
        """For a hollow storey with nothing built over it: "ceiling" (its own, the roof over
        it), "open" (no ceiling: the room opens into a pitched roof) or "deck" (a flat roof's
        deck is the ceiling).  None for a storey that has something over it."""
        up = (v[0], v[1] + 1, v[2])
        if up in self.voids or up in self.units:
            return None
        spec = self.t.get("hollow_top") or "ceiling"
        want = spec.get((v[0], v[2]), "ceiling") if isinstance(spec, dict) else spec
        if want not in ("ceiling", "roof"):
            raise ValueError(f"{self.name}: hollow_top {want!r}: use 'ceiling' or 'roof'")
        kind = self.t["roof"]
        if want == "ceiling" or kind not in PITCHED and kind not in ("flat", "garden"):
            return "ceiling"
        return "open" if kind in PITCHED else "deck"

    def walkable(self, u):
        """A floor to stand on in u: a unit's own floor, or a hollow's lowest storey."""
        if u in self.units:
            return u not in self.floorless
        return u in self.voids and (u[0], u[1] - 1, u[2]) not in self.voids

    def joined_above(self, u):
        """The floorless units over u (through the rest of its hollow, if u is one), bottom-
        up: one room with u.  Over a hollow that is a lantern on the room: its posts stand on
        the ring of beams round the opening."""
        out, prev, w = [], u, (u[0], u[1] + 1, u[2])
        while w in self.floorless or (prev in self.voids and w in self.voids):
            if w in self.floorless:
                out.append(w)
            prev, w = w, (w[0], w[1] + 1, w[2])
        return out

    def balustrades(self):
        """A `rail` along a floor's edge where it opens onto a taller room (a floorless unit
        or a hollow storey with no floor of its own): the gallery round a big room."""
        if not (self.voids or self.floorless):
            return
        rail = self.m["rail"]                   # a role like any other: None leaves it open
        if not rail:
            return
        for u in sorted(self.units | self.voids):
            if not self.walkable(u):
                continue
            for side in SIDES:
                v = self.nb(u, side)
                if v and not self.walkable(v) and self.party_kind(u, side) == "open":
                    for a in range(1, 8):
                        p = self.face(u, side, a, 1)
                        if p not in self.b and p not in self.stair_room:
                            self.put(p, rail)

    def room_planes(self):
        """A hollow's floor (its lowest plane, unless units stand under it) and ceiling (its
        top plane, unless units stand over it), edge lines included: no beam runs there."""
        for v in sorted(self.voids):
            for y, w in ((0, (v[0], v[1] - 1, v[2])), (8, (v[0], v[1] + 1, v[2]))):
                if w in self.voids or w in self.units:
                    continue
                top = self.top_kind(v) if y == 8 else None
                if top == "open":
                    continue                    # the room opens into the roof (T61)
                blk = self.m["deck"] if top == "deck" else self.m["floor"]
                for x in range(9):
                    for z in range(9):
                        p = self.L(v, x, y, z)
                        if p not in self.b:
                            self.put(p, blk)
                self.room_plane.append((v, "ceiling" if y == 8 else "floor"))

    def void_lights(self):
        """A hanging light under the ceiling of every top hollow storey."""
        h = self.m["hang"]
        for v in sorted(self.voids):
            up = (v[0], v[1] + 1, v[2])
            if up in self.voids or up in self.floorless or self.top_kind(v) == "open":
                continue                        # nothing over it to hang from (yet)
            p = self.L(v, 4, 7, 4)
            if p not in self.b and p not in self.stair_room:
                self.b[p] = LANTERN_HANG if base(h) == "minecraft:lantern" else h

    def roof_lights(self):
        """Under a roof a hollow opens into (hollow_top="roof"), the light hangs on a chain
        from the roof's underside down to where a ceiling light would hang."""
        if self.t["lights"] == "none":
            return
        h = self.m["hang"]
        for v in sorted(self.voids):
            if self.top_kind(v) != "open":
                continue
            x, y0, z = self.L(v, 4, 7, 4)
            roof = [y for y in range(y0 + 2, y0 + 40) if (x, y, z) in self.b]
            if not roof or (x, y0, z) in self.b:
                continue
            for y in range(y0 + 1, roof[0]):
                if (x, y, z) in self.b:
                    break
            else:
                for y in range(y0 + 1, roof[0]):
                    self.b[(x, y, z)] = CHAIN
                self.b[(x, y0, z)] = LANTERN_HANG if base(h) == "minecraft:lantern" else h

    # -- topology -------------------------------------------------------------------------
    def has(self, u):
        return u in self.units

    def nb(self, u, side):
        cx, s, cz = u
        dx, dz = DIRS[side]
        v = (cx + dx, s, cz + dz)
        return v if v in self.units or v in self.voids else None

    def face_kind(self, u, side):
        """inner | roof (our own lower roof) | blind (a neighbour's wall) | road | open"""
        if self.nb(u, side):
            return "inner"
        cx, s, cz = u
        dx, dz = DIRS[side]
        c = (cx + dx, cz + dz)
        if c in self.cells and s >= self.base.get(c, 0):
            return "roof"
        if getattr(self.ctx, "spanned", None) and self.ctx.spanned(c, s):
            return "blind"                          # another building's span lands here
        k = self.ctx.kind(c)
        if k == "building":
            return "blind" if self.ctx.storeys(c) > s else "open"
        if k == "road":
            return "road" if s == 0 else "open"
        return "open"

    def party_kind(self, u, side):
        """open | wall | gate, for a shared side (looked up from either unit)."""
        v = self.nb(u, side)
        if u in self.voids or v in self.voids:
            return "open"                       # a hollow is one room with its ring
        cx, s, cz = u
        p = self.t["party"]
        for key in ((cx, cz, s, side), (cx, cz, side),
                    (v[0], v[2], s, OPP[side]), (v[0], v[2], OPP[side])):
            if key in p:
                return p[key]
        return {"open": "open", "rooms": "gate", "walls": "wall"}[self.t["partition"]]

    # -- coordinates ----------------------------------------------------------------------
    @staticmethod
    def O(u):
        return (u[0] * 8, u[1] * 8, u[2] * 8)

    def L(self, u, x, y, z):
        ox, oy, oz = self.O(u)
        return (ox + x, oy + y, oz + z)

    def face(self, u, side, a, y):
        ox, oy, oz = self.O(u)
        return {"N": (ox + a, oy + y, oz), "S": (ox + a, oy + y, oz + 8),
                "W": (ox, oy + y, oz + a), "E": (ox + 8, oy + y, oz + a)}[side]

    def out(self, u, side, a, y, d=1):
        x, yy, z = self.face(u, side, a, y)
        dx, dz = DIRS[side]
        return (x + dx * d, yy, z + dz * d)

    def inside(self, u, side, a, y, d=1):
        return self.out(u, side, a, y, -d)

    # -- writing --------------------------------------------------------------------------
    def put(self, p, s):
        if s:
            self.b[p] = s
            if (p[0], p[2]) not in self.cols:
                self.outward.add(p)

    def put_if_absent(self, p, s):
        if p not in self.b:
            self.put(p, s)
        elif s and self.pier.get(p, s) is None:
            self.pier[p] = s                    # stands here once the pier is dropped

    # -- the build ------------------------------------------------------------------------
    def build(self):
        for u in sorted(self.units):
            self.floor(u)
        for u in sorted(self.units):
            for side in SIDES:
                self.side(u, side)
        for u in sorted(self.units):
            self.framework(u)
        self.room_planes()
        self.capitals()
        self.place_doors()
        if self.t["portal"]:
            width = 3 if (self.t["door_width"] == 3 or not self.m.get("door")) else 1
            for (u, side) in self.doors:
                FP.portal(self, u, side, width)
        if self.t["stairs"]:
            self.stairs()
        self.balustrades()
        if self.t["lights"] != "none":
            for u in sorted(self.units):
                self.lights(u)
            self.void_lights()
        if self.t["row"] and self.m["row"]:
            self.rows()
        if self.t["piers"] in ("dense", "2x2"):
            self.piers()
        elif self.t["piers"] == "thick":
            self.thick_piers()
        if self.t["plinth"] and self.m.get("plinth"):
            self.plinth()
        self.roofs()
        if self.t["piers"] == "thick":
            self.crown()
        if self.t["lights"] != "none":
            self.roof_lights()
        if self.t["piers"] == "thick":
            self.soften_columns()
        self.facade_variety()
        return self

    def facade_variety(self):
        """A note when one facade covers every non-blind face of a building that has two
        storeys or a run of three units: QC Style Rules ask for varied pieces per storey,
        along a run and at the ends ("Design the outer walls, don't just glaze them"). Only a
        note: a deliberate single skin (a glasshouse) stays allowed."""
        if len(self.facade_seen) != 1:
            return
        (name, faces), = self.facade_seen.items()
        if name == "blind":
            return                              # blind walls are chosen, not left unglazed (qc_raw)
        storeys = {u[1] for u, _ in faces}
        run = max((FP.run_position(self, u, side)[1] for u, side in faces), default=0)
        if len(storeys) >= 2 or run >= 3:
            self.notes.append(f"facade {name!r} on all {len(faces)} faces ({len(storeys)} "
                              "storey(s)): vary it per storey, along a run or at the ends "
                              "(facade_ground / facade_top / facade_end / a rhythm list)")

    def floor(self, u):
        for y in (0, 8):
            if (u if y == 0 else (u[0], u[1] + 1, u[2])) in self.floorless:
                continue                        # one room with the unit below / above
            for x in range(1, 8):
                for z in range(1, 8):
                    self.put(self.L(u, x, y, z), self.m["floor"])

    def facade(self, u, side):
        top = (u[0], u[1] + 1, u[2]) not in self.units
        if u[1] == 0:
            return self.t["facade_ground"]
        return self.t["facade_top"] if top else self.t["facade"]

    def facade_name(self, u, side, k):
        """The facade / piece for this face: blind faces their own, then the end units of
        a run of three or more, then the storey's facade — a list is a rhythm, mirrored
        about the run's middle (["A", "B"] over five units reads A B A B A)."""
        if k == "blind":
            return self.t["facade_blind"]
        at = self.t.get("facade_at") or {}
        for key in ((u[0], u[2], u[1], side), (u[0], u[2], u[1])):
            if key in at:
                return at[key]
        f = self.facade(u, side)
        if isinstance(f, (list, tuple)) or self.t["facade_end"]:
            i, n = FP.run_position(self, u, side)
            if self.t["facade_end"] and n >= 3 and i in (0, n - 1):
                return self.t["facade_end"]
            if isinstance(f, (list, tuple)):
                f = f[min(i, n - 1 - i) % len(f)]
        return f

    def side(self, u, side):
        k = self.face_kind(u, side)
        if k == "inner":
            if side not in ("S", "E"):
                return                          # a shared plane is drawn once, from S / E
            pk = self.party_kind(u, side)
            if pk == "open":
                return
            for a in range(1, 8):
                for y in range(1, 8):
                    if pk == "gate" and 3 <= a <= 5 and y <= 3:
                        continue
                    self.put(self.face(u, side, a, y), self.m["party"])
            return
        name = self.facade_name(u, side, k)
        if k != "blind":
            self.facade_seen.setdefault(name, set()).add((u, side))
        if name in FP.PIECES:
            FP.place(self, u, side, k, name)
            self.piece_faces.add((u, side))
            return
        wall = self.m["wall"] if u[1] == 0 else self.m["wall_upper"]
        pattern = FACADES[name]
        for a in range(1, 8):
            for y in range(1, 8):
                self.put(self.face(u, side, a, y), self.m["glass"] if pattern(a, y) else wall)
        if self.t["sills"] and self.m.get("sill") and k != "blind":
            ys = [y for y in range(1, 8) if any(pattern(a, y) for a in range(1, 8))]
            if ys and min(ys) >= 2:
                for a in range(1, 8):
                    if pattern(a, min(ys)):
                        self.put_if_absent(self.out(u, side, a, min(ys) - 1),
                                           slab(self.m["sill"], "top"))

    def framework(self, u):
        for x in (0, 8):
            for z in (0, 8):
                for y in range(9):
                    self.put(self.L(u, x, y, z), oriented(self.m["frame"], "y"))
        for y in (0, 8):
            for a in range(1, 8):
                for z in (0, 8):
                    self.put(self.L(u, a, y, z), oriented(self.m["beam"], "x"))
                for x in (0, 8):
                    self.put(self.L(u, x, y, a), oriented(self.m["beam"], "z"))

    def capitals(self):
        """QC inner column: round every crossing of four units that share no wall."""
        for u in self.units | self.voids:
            e, s = self.nb(u, "E"), self.nb(u, "S")
            se = self.nb(e, "S") if e else None
            if not (e and s and se):
                continue
            if not {u, e, s, se} & self.units:
                continue                        # no post stands in the middle of a hollow
            if any(self.party_kind(a, d) != "open"
                   for a, d in ((u, "E"), (u, "S"), (e, "S"), (s, "E"))):
                continue
            x, y0, z = u[0] * 8 + 8, u[1] * 8, u[2] * 8 + 8
            for y in (1, 7):
                for dx, dz in DIRS.values():
                    self.put((x + dx, y0 + y, z + dz), self.m["capital"])

    # -- doors ----------------------------------------------------------------------------
    def plan_doors(self):
        spec = self.t["doors"]
        ground = sorted(u for u in self.units if u[1] == 0)
        if isinstance(spec, (list, tuple)):
            return [((cx, 0, cz), side) for (cx, cz, side) in spec]
        order = self.t["door_sides"]
        cands = [(u, s) for s in order for u in ground if self.face_kind(u, s) == "road"]
        if not cands:
            cands = [(u, s) for s in order for u in ground if self.face_kind(u, s) == "open"]
            if cands:
                self.notes.append("no road frontage: door on an open face")
        if not cands:
            self.notes.append("no door: every ground face is inner or blind")
            return []
        if spec == "every":
            seen, out = set(), []
            for (u, s) in cands:
                if u not in seen:
                    seen.add(u)
                    out.append((u, s))
            return out
        side = cands[0][1]
        run = sorted(u for (u, s) in cands if s == side)
        return [(run[len(run) // 2], side)]

    def place_doors(self):
        width = 3 if (self.t["door_width"] == 3 or not self.m.get("door")) else 1
        for (u, side) in self.plan_doors():
            self.doors.append((u, side))
            if width == 3:
                for a in (3, 4, 5):
                    for y in (1, 2, 3):
                        self.b.pop(self.face(u, side, a, y), None)
            else:
                walk_in = OPP[side]
                self.b[self.face(u, side, 4, 1)] = door(self.m["door"], walk_in, "lower")
                self.b[self.face(u, side, 4, 2)] = door(self.m["door"], walk_in, "upper")
            for a in (3, 4, 5):
                for d in (1, 2, 3):
                    p = self.out(u, side, a, 0, d)
                    self.openings.add((p[0], p[2]))

    # -- circulation ----------------------------------------------------------------------
    def groups(self, s):
        """Connected units of storey s (through open sides and gates)."""
        units = [u for u in self.units | self.voids if u[1] == s and self.walkable(u)]
        gid, n = {}, 0
        for u in sorted(units):
            if u in gid:
                continue
            gid[u] = n
            todo = [u]
            while todo:
                q = todo.pop()
                for side in SIDES:
                    v = self.nb(q, side)
                    if v and v not in gid and self.walkable(v) and \
                            self.party_kind(q, side) != "wall":
                        gid[v] = n
                        todo.append(v)
            n += 1
        return gid

    def stairs(self):
        """One flight per storey change per connected group — and one more for every group of
        the storey above that the first did not reach (a ring with four corner towers needs
        a flight into each tower, not one for the whole ring).  A hall (open sides at both
        ends) gets a `centre_flight` through its middle; everywhere else a `dog_leg` stands in
        a corner against a walled side.  Rules (the user's, QCCore T35): flights 2+ wide, a
        pass-through left beside them, 3 free blocks over every step, 2 free before the
        first step and after the last."""
        doors = set(self.doors)
        top = max(u[1] for u in self.units)
        for s in range(top):
            gid = self.groups(s)
            gup = self.groups(s + 1)
            done, reached = set(), set()
            # from a unit's floor to the floor of the unit over it (hollows and floorless
            # storeys have none to leave from or land on)
            order = sorted((q for q in gid if q in self.units and self.walkable((q[0], s + 1, q[2]))
                            and (q[0], s + 1, q[2]) in self.units),
                           key=lambda q: (q[0], q[2]))
            for build in (self.centre_flight, lambda u: self.dog_leg(u, doors)):
                for u in order:
                    v = (u[0], s + 1, u[2])
                    if gid[u] in done and gup[v] in reached:
                        continue
                    if build(u):
                        done.add(gid[u])
                        reached.add(gup[v])
            need = {gid[q] for q in order}
            if len(done) < len(need):
                self.notes.append(f"storey {s}: {len(need) - len(done)} group(s) "
                                  "with no stair up")

    def walled(self, u, side):
        return self.face_kind(u, side) != "inner" or self.party_kind(u, side) == "wall"

    def room(self, u, side, a, y, d):
        """Clear and reserve the three blocks over a step or landing (the floor above too)."""
        for h in (1, 2, 3):
            q = self.inside(u, side, a, y + h, d)
            self.b.pop(q, None)
            self.stair_room.add(q)

    def dog_leg(self, u, doors):
        """The default flight: two 2-wide runs with a half landing, in a corner against a
        walled side.  Run one climbs 3 steps along the wall (depth 1-2), a 2x4 landing turns,
        run two climbs 3 back (depth 3-4) onto the floor above; depth 5-7 stays a 3-wide lane.
        Stacked storeys make a stair tower.  Sides: blind first, then E < N < S < W."""
        v = (u[0], u[1] + 1, u[2])
        faces = []
        for side in ("W", "N", "E", "S"):
            if (u, side) in doors:
                continue
            kl, ku = self.face_kind(u, side), self.face_kind(v, side)
            if kl == "inner" and self.party_kind(u, side) != "wall":
                continue
            if ku == "inner" and self.party_kind(v, side) != "wall":
                continue
            faces.append((kl != "blind", side))
        if not faces:
            return False
        faces.sort()
        side = faces[0][1]
        self.flights.append((u, side))
        lo = "W" if side in ("N", "S") else "N"      # a = 1 end
        hi = OPP[lo]
        flip = self.walled(u, lo) and not self.walled(u, hi)
        land = lo if flip else hi
        foot = OPP[land]
        A = (lambda a: 8 - a) if flip else (lambda a: a)
        st, floor = self.m["flight"], self.m["floor"]
        for i in (1, 2, 3):
            a = A(2 + i)
            for d in (1, 2):
                self.b[self.inside(u, side, a, i, d)] = stair(st, land)
                if i >= 2:
                    self.b[self.inside(u, side, a, i - 1, d)] = stair(st, foot, "top")
                if i == 3:
                    self.b[self.inside(u, side, a, 1, d)] = floor
                self.room(u, side, a, i, d)
        for a0 in (6, 7):
            for d in (1, 2, 3, 4):
                self.b[self.inside(u, side, A(a0), 4, d)] = floor
                self.room(u, side, A(a0), 4, d)
        for i in (5, 6, 7):
            a = A(10 - i)
            for d in (3, 4):
                self.b[self.inside(u, side, a, i, d)] = stair(st, foot)
                self.b[self.inside(u, side, a, i - 1, d)] = stair(st, land, "top")
                self.room(u, side, a, i, d)
        for a0 in (1, 2):
            for d in (1, 2, 3, 4):
                y0 = 1 if d <= 2 else 9
                for y in range(y0, y0 + 3):
                    self.stair_room.add(self.inside(u, side, A(a0), y, d))
        return True

    def hall(self, u, d, along, y, c):
        """Unit-local position `along` from the plane behind toward side d, `c` across."""
        return {"E": lambda: self.L(u, along, y, c), "W": lambda: self.L(u, 8 - along, y, c),
                "S": lambda: self.L(u, c, y, along), "N": lambda: self.L(u, c, y, 8 - along)}[d]()

    def centre_flight(self, u):
        """A hall's flight: eight 3-wide steps up the middle, 2-wide aisles both sides.  The
        first step sits on the framework in the open side behind (the shared plane), the
        eighth is set into the floor above and leans on the framework of the open side ahead,
        so it starts and ends with two free blocks in the next units, never against a wall.
        Needs the side behind open to a unit of this storey, the side ahead open on the next."""
        v = (u[0], u[1] + 1, u[2])
        for d in ("E", "S", "W", "N"):
            if not self.nb(u, OPP[d]) or not self.nb(v, d):
                continue
            if not self.walkable(self.nb(u, OPP[d])) or not self.walkable(self.nb(v, d)):
                continue                        # it starts and lands on a floor
            if self.party_kind(u, OPP[d]) != "open" or self.party_kind(v, d) != "open":
                continue
            if any(self.hall(u, d, i - 1, i, c) in self.b for c in (3, 4, 5) for i in range(1, 8)) or \
                    any(self.hall(u, d, al, y, c) in self.b for c in (3, 4, 5) for al in (-2, -1) for y in (1, 2, 3)):
                continue
            self.flights.append((u, d))
            st = self.m["flight"]
            for c in (3, 4, 5):
                for i in range(1, 9):
                    self.b[self.hall(u, d, i - 1, i, c)] = stair(st, d)
                    if i >= 2:
                        self.b[self.hall(u, d, i - 1, i - 1, c)] = stair(st, OPP[d], "top")
                    for h in (1, 2, 3):
                        q = self.hall(u, d, i - 1, i + h, c)
                        self.b.pop(q, None)
                        self.stair_room.add(q)
                for al in (-2, -1):
                    for y in (1, 2, 3):
                        self.stair_room.add(self.hall(u, d, al, y, c))
                for al in (8, 9):
                    for y in (9, 10, 11):
                        self.stair_room.add(self.hall(u, d, al, y, c))
            return True
        return False

    def lights(self, u):
        flight_faces = {(f, s) for (f, s) in self.flights}
        light = self.m["light"]
        walled = 0
        for side in SIDES:
            k = self.face_kind(u, side)
            if k == "inner" and self.party_kind(u, side) == "open":
                continue
            walled += 1
            if self.t["lights"] != "wall" or (u, side) in flight_faces:
                continue
            face = self.face(u, side, 4, 7)
            fs = self.b.get(face)
            if not fs or base(fs) == base(self.m["glass"]):
                continue
            if base(light).endswith(("wall_lantern", "wall_torch")):
                p = self.inside(u, side, 4, 7)
                if p not in self.b and p not in self.stair_room:
                    self.b[p] = wall_light(light, OPP[side])
            elif base(light) == "minecraft:lantern":
                p = self.inside(u, side, 4, 7)
                if p not in self.b and p not in self.stair_room:
                    self.b[p] = LANTERN_HANG
            elif (u, side) in self.piece_faces:          # set into plain wall, never glass
                walls = {base(self.m["wall"]), base(self.m["wall_upper"])}
                for mk in ("wall_mix", "wall_upper_mix"):
                    walls |= {base(w) for w in (self.m[mk] if mk in self.m else None) or ()}
                for y in (6, 7):
                    q = self.face(u, side, 4, y)
                    if q in self.b and base(self.b[q]) in walls:
                        self.b[q] = light
                        break
            else:                                         # a light block set into the wall
                self.b[self.face(u, side, 4, 6)] = light
        if (walled < 2 or self.t["lights"] == "centre") and \
                (u[0], u[1] + 1, u[2]) not in self.floorless:   # no ceiling to hang from
            p = self.L(u, 4, 7, 4)
            if p not in self.b and p not in self.stair_room:
                h = self.m["hang"]
                self.b[p] = LANTERN_HANG if base(h) == "minecraft:lantern" else h

    # -- skin -----------------------------------------------------------------------------
    def rows(self):
        """The row: one block out on every intermediate storey plane of an exposed face (the
        roof plane's cornice is laid by the roof itself, see `roof_cornice`)."""
        for u in self.units:
            if (u[0], u[1] + 1, u[2]) not in self.units:
                continue
            up = (u[0], u[1] + 1, u[2])
            for side in SIDES:
                # a face over our own lower roof keeps its row: it is at least a storey
                # above that roof's plane, and the roof (laid after) flows round it
                if self.face_kind(u, side) in ("inner", "blind"):
                    continue
                if self.face_kind(up, side) in ("inner", "blind"):
                    continue
                for a in range(0, 9):
                    self.put_if_absent(self.out(u, side, a, 8), cornice(self.m["row"], side))
        # a convex corner turns the row: the diagonal block outside it, where both runs meet
        for s in range(max(u[1] for u in self.units)):
            for (x, z, sx, sz) in self.corners(s):
                dx, dz = DIRS[sx][0], DIRS[sz][1]
                y = s * 8 + 8
                if self.b.get((x + dx, y, z)) == cornice(self.m["row"], sx) and \
                        self.b.get((x, y, z + dz)) == cornice(self.m["row"], sz):
                    self.put_if_absent((x + dx, y, z + dz), cornice_corner(self.m["row"], sx, sz))

    def corners(self, s):
        """Convex corners of storey s's footprint -> [(x, z, (sx, sz))] with the outward
        x side and z side."""
        out = []
        for u in self.units:
            if u[1] != s:
                continue
            for sx in ("W", "E"):
                for sz in ("N", "S"):
                    if self.nb(u, sx) or self.nb(u, sz):
                        continue
                    x = u[0] * 8 + (0 if sx == "W" else 8)
                    z = u[2] * 8 + (0 if sz == "N" else 8)
                    out.append((x, z, sx, sz))
        return out

    def piers(self):
        top_of = collections.defaultdict(int)
        for (cx, s, cz) in self.units:
            top_of[(cx, cz)] = max(top_of[(cx, cz)], s)
        for s in range(max(u[1] for u in self.units) + 1):
            for (x, z, sx, sz) in self.corners(s):
                dx, dz = DIRS[sx][0], DIRS[sz][1]
                cols = [(x + dx, z), (x, z + dz)]
                if self.t["piers"] == "2x2":
                    cols.append((x + dx, z + dz))
                for (px, pz) in cols:
                    if (px, pz) in self.cols:
                        continue
                    y0 = s * 8 if s == 0 else s * 8 + 1
                    last = all((cx, s + 1, cz) not in self.units
                               for (cx, ss, cz) in self.units if ss == s
                               and cx * 8 <= x <= cx * 8 + 8 and cz * 8 <= z <= cz * 8 + 8)
                    y1 = s * 8 + 7 if last else s * 8 + 8
                    for y in range(y0, y1 + 1):
                        self.pier.setdefault((px, y, pz), self.b.get((px, y, pz)))
                        self.put((px, y, pz), oriented(self.m["quoin"], "y"))

    def thick_arms(self, s):
        """Plan (x, z) -> (kind, (ox, oz), depth) of QCSimple's column at storey s
        (UnitBlockConverter 1.3/1.4): at each vertical edge, 2 blocks out along every axis
        whose two cells beyond are not ours ("arm", depth 1-2, outward (ox, oz)), and the
        diagonal block where the edge is a convex corner ("diag", outward on both axes)."""
        foot = {(cx, cz) for (cx, ss, cz) in self.units | self.voids if ss == s}
        pts = {((cx + i) * 8, (cz + k) * 8) for (cx, cz) in foot for i in (0, 1) for k in (0, 1)}
        out = {}
        for (X, Z) in pts:
            gx, gz = X // 8, Z // 8
            q = {(dx, dz): (gx + (dx - 1) // 2, gz + (dz - 1) // 2) in foot
                 for dx in (-1, 1) for dz in (-1, 1)}
            for d in (-1, 1):
                if not q[(d, -1)] and not q[(d, 1)]:          # x side d is free
                    out[(X + d, Z)] = ("arm", (d, 0), 1)
                    out[(X + 2 * d, Z)] = ("arm", (d, 0), 2)
                if not q[(-1, d)] and not q[(1, d)]:          # z side d is free
                    out[(X, Z + d)] = ("arm", (0, d), 1)
                    out[(X, Z + 2 * d)] = ("arm", (0, d), 2)
            mine = [k for k, v in q.items() if v]
            if len(mine) == 1:
                (dx, dz), = mine
                out[(X - dx, Z - dz)] = ("diag", (-dx, -dz), 1)
        return out

    def thick_piers(self):
        """Place the thick columns.  A column block outside our own columns must stand on the
        same column one storey down: an upper storey's setback corner would otherwise hang
        its diagonal over the street (the road then had a hole under it).  The runs are
        kept in `thick_runs` for a build script to shape their ends piece by piece."""
        top = max(u[1] for u in self.units)
        arms = {s: self.thick_arms(s) for s in range(top + 2)}
        for s in range(1, top + 1):                       # drop what would hang in the air
            for c in list(arms[s]):
                if c not in self.allcols and c not in arms[s - 1]:
                    del arms[s][c]
        ys = collections.defaultdict(list)
        info = {}
        self.thick_tops = []            # (x, z, storey, kind, (ox, oz), depth): a run ends here
        for s in range(top + 1):
            for (px, pz), k in sorted(arms[s].items()):
                y0 = 0 if s == 0 else s * 8 + 1
                y1 = s * 8 + 8 if (px, pz) in arms[s + 1] else s * 8 + 7
                if (px, pz) not in arms[s + 1]:
                    self.thick_tops.append((px, pz, s) + k)
                for y in range(y0, y1 + 1):
                    self.pier.setdefault((px, y, pz), self.b.get((px, y, pz)))
                    self.put((px, y, pz), oriented(self.m["quoin"], "y"))
                    ys[(px, pz)].append(y)
                self.thick.add((px, pz))
                info.setdefault((px, pz), k)
        self.thick_runs = []            # (x, z, y0, y1, kind, (ox, oz), depth), bottom-up
        for (px, pz), yy in sorted(ys.items()):
            yy = sorted(set(yy))
            start = yy[0]
            for i, y in enumerate(yy):
                if i + 1 == len(yy) or yy[i + 1] != y + 1:
                    self.thick_runs.append((px, pz, start, y) + info[(px, pz)])
                    if i + 1 < len(yy):
                        start = yy[i + 1]

    def soften_columns(self):
        """The ends of the thick columns (#161; was `soften()`, copied into the build files):
        `column_base` lays a plinth course where a run starts, two blocks at street level
        (floor + walk), one on a terrace or a lower roof; `column_cap` steps a run's outer
        layer (2 out, and the corner diagonal) back where it ends under no crown: its top
        block goes (or gives back what the pier overwrote) and the one under it becomes a
        stair sloping outward, so the column weathers back to the 1-deep layer.  Runs
        shorter than 4 keep a square top.  Both roles optional; unset = as before."""
        cap = self.m["column_cap"] if "column_cap" in self.m else None
        foot = self.m["column_base"] if "column_base" in self.m else None
        if not (cap or foot):
            return
        for (x, z, y0, y1, kind, out, depth) in self.thick_runs:
            if foot:
                for y in range(y0, y0 + (2 if y0 == 0 else 1)):
                    self.put((x, y, z), oriented(foot, "y"))
            if cap and (kind == "diag" or depth == 2) and y1 - y0 >= 4 \
                    and (x, z, y1) not in self.crowned:       # a crowned top goes on up
                top = (x, y1, z)
                if self.pier.get(top) is None:
                    self.b.pop(top, None)
                else:
                    self.b[top] = self.pier[top]
                self.put((x, y1 - 1, z), _cap_stair(cap, kind, out))

    def plinth(self):
        for u in self.units:
            if u[1] != 0:
                continue
            for side in SIDES:
                if self.face_kind(u, side) == "inner":
                    continue
                for a in range(0, 9):
                    self.put_if_absent(self.face(u, side, a, -1), self.m["plinth"])

    # -- roofs ----------------------------------------------------------------------------
    def roofs(self):
        kind = self.t["roof"]
        cells = self.units | self.voids
        tops = [u for u in cells if (u[0], u[1] + 1, u[2]) not in cells]
        by_y = collections.defaultdict(set)
        for u in tops:
            by_y[u[1] * 8 + 8].add(u)
        for Y, us in sorted(by_y.items()):
            left = set(us)
            while left:
                seed = left.pop()
                reg, todo = {seed}, [seed]
                while todo:
                    q = todo.pop()
                    for side in SIDES:
                        v = self.nb(q, side)
                        if v in left:
                            left.discard(v)
                            reg.add(v)
                            todo.append(v)
                if kind in PITCHED:
                    self.pitched(reg, Y, kind)
                elif kind in ("flat", "garden"):
                    self.flat(reg, Y, kind == "garden")
                else:                                       # no roof: the cornice still runs
                    F = self.footprint(reg)
                    self.roof_cornice(F, self.skirt(F, self.blocked(F, Y)) - F, Y)

    @staticmethod
    def footprint(units):
        return {(u[0] * 8 + x, u[2] * 8 + z) for u in units for x in range(9) for z in range(9)}

    def blocked(self, F, Y, reach=1):
        """Columns a roof at plane Y must not touch: our taller units, a neighbour building
        (looked for up to `reach` blocks outside F)."""
        T = self.footprint([u for u in self.units | self.voids if u[1] * 8 >= Y]) - F
        r = range(-reach, reach + 1)
        for (x, z) in {(x + dx, z + dz) for (x, z) in F for dx in r for dz in r}:
            if (x, z) in F or (x, z) in self.cols:
                continue
            for c in {((x - e) // 8, (z - f) // 8) for e in (0, 1) for f in (0, 1)}:
                if c in self.cells:
                    continue
                if self.ctx.kind(c) == "building" and self.ctx.storeys(c) * 8 >= Y:
                    T.add((x, z))
                elif getattr(self.ctx, "spanned", None) and self.ctx.spanned(c, Y // 8):
                    T.add((x, z))               # another building's span stands there
        return T

    @staticmethod
    def ring(F):
        """The edge of F, inside corners included (a diagonal gap counts as an edge)."""
        return {(x, z) for (x, z) in F if any((x + dx, z + dz) not in F
                                              for dx in (-1, 0, 1) for dz in (-1, 0, 1))}

    def hip(self, reg, Y):
        self.pitched(reg, Y, "hip")

    def ridge_axis(self, F):
        """The axis a gable's ridge runs along: `roof_axis` if the template sets it, else
        the region's longer side ("x": ridge east-west, slopes face north and south)."""
        ax = self.t.get("roof_axis")
        if ax in ("x", "z"):
            return ax
        xs = [x for x, _ in F]
        zs = [z for _, z in F]
        return "x" if max(xs) - min(xs) >= max(zs) - min(zs) else "z"

    def pitched(self, reg, Y, kind):
        """Every sloped roof.  The kinds differ in two things only:
        how far a column is up the slope (`d`, 1 at the eave) —
            hip, mansard     from the nearest edge in any direction: four slopes
            gable, gambrel   from the nearest edge across the ridge only: two slopes and
                             a gable wall (`gable` block, default the upper wall) at each end
        and the height profile over d (the eave sits at Y + 1) —
            hip, gable       one up per step, stopping at `roof_rise`
            gambrel          two up per step for `roof_steep` steps (a steep lower pitch,
                             stairs over full blocks), then one up per step
            mansard          two up per step for `roof_steep` steps, then flat on top
        Steep faces are closed with `roof_full` under each stair, so the shell has no gap."""
        F = self.footprint(reg)
        T = self.blocked(F, Y, reach=2)
        for (x, z) in self.ring(F) - T:              # coping in the wall plane
            lower = [s for s, (dx, dz) in DIRS.items() if (x + dx, z + dz) not in F]
            if not lower or any((x + DIRS[s][0], z + DIRS[s][1]) in T for s in lower):
                continue
            self.put((x, Y, z), stair(self.m["coping"], lower[0]))
        # the eave starts 2 out at Y+1 and every row rises: a continuous slope, no flat
        # slab tread between the eave and the roof above it
        self.roof_cornice(F, self.skirt(F, T) - F, Y)
        E = self.skirt(F, T, 2)
        two_slope = kind in ("gable", "gambrel")
        if two_slope:
            ax = self.ridge_axis(F)
            step = (0, 1) if ax == "x" else (1, 0)          # across the ridge
            # a gable's overhang past the end wall must hang off the roof inside it: where the
            # skirt lost an inner column (against a taller neighbour) the outer one goes too
            i = 0 if ax == "x" else 1
            mid = sum(c[i] for c in F) / len(F)
            while True:
                lone = set()
                for c in E - F:
                    inner = list(c)
                    inner[i] += 1 if c[i] < mid else -1
                    if tuple(inner) not in E:
                        lone.add(c)
                if not lone:
                    break
                E -= lone
            slope_dirs = [s for s, v in DIRS.items() if v in (step, (-step[0], -step[1]))]
            d = {}
            for (x, z) in E:
                n = []
                for sg in (1, -1):
                    k = 0
                    while (x + sg * step[0] * (k + 1), z + sg * step[1] * (k + 1)) in E:
                        k += 1
                    n.append(k)
                d[(x, z)] = min(n) + 1
        else:
            slope_dirs = list(DIRS)
            d, frontier = {}, [c for c in E if any((c[0] + dx, c[1] + dz) not in E
                                                   for dx in (-1, 0, 1) for dz in (-1, 0, 1))]
            for c in frontier:
                d[c] = 1
            k = 1
            while frontier:
                nxt = []
                for (x, z) in frontier:
                    for dx in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            c = (x + dx, z + dz)
                            if c in E and c not in d:
                                d[c] = k + 1
                                nxt.append(c)
                frontier = nxt
                k += 1
        steep = max(1, self.t.get("roof_steep", 2))
        rise = max(1, self.t["roof_rise"])

        def profile(n):
            if kind in ("gambrel", "mansard"):
                if n <= steep:
                    return 2 * n - 1
                return 2 * steep - 1 if kind == "mansard" else min(2 * steep - 1 + n - steep,
                                                                   max(rise, 2 * steep - 1))
            return min(n, rise)
        h = {c: Y + profile(d[c]) for c in E}
        sdirs = {s: DIRS[s] for s in slope_dirs}
        for (x, z), y in h.items():
            low = [s for s, (dx, dz) in sdirs.items() if h.get((x + dx, z + dz), Y) < y]
            if len(low) == 1:
                s = stair(self.m["roof"], OPP[low[0]])
            elif len(low) == 2 and DIRS[low[0]][0] != DIRS[low[1]][0] and \
                    DIRS[low[0]][1] != DIRS[low[1]][1] and \
                    h.get((x - DIRS[low[0]][0] - DIRS[low[1]][0],
                           z - DIRS[low[0]][1] - DIRS[low[1]][1]), Y) > y:
                # an outer corner has the roof rising behind it on the inner diagonal; where
                # it does not (two ridges meeting at the top) it is the ridge: a slab
                a, b = low
                fac = OPP[a]
                shape = "outer_left" if OPP[b] == CCW[fac] else "outer_right"
                s = stair(self.m["roof"], fac, shape=shape)
            elif not low and any(h.get((x + dx, z + dz), Y) < y
                                 for dx in (-1, 1) for dz in (-1, 1)):
                s = self.m["roof_full"]
            else:
                s = slab(self.m["roof_slab"])
            self.put_if_absent((x, y, z), s)
            # a steep step: close the face under the stair down to the lower neighbour
            under = min([h[(x + dx, z + dz)] for dx, dz in sdirs.values() if (x + dx, z + dz) in h]
                        + [y])
            for yy in range(max(under + 1, Y + 1), y):
                self.put_if_absent((x, yy, z), self.m["roof_full"])
        if two_slope:                                 # the gable walls, in the wall plane
            gid = self.m["gable"] if "gable" in self.m else self.m["wall_upper"]
            along = [v for v in DIRS.values() if v not in (step, (-step[0], -step[1]))]
            for (x, z) in F - T:
                ends = [(x + dx, z + dz) for dx, dz in along if (x + dx, z + dz) not in F]
                # an end against a taller neighbour is that neighbour's wall, not a gable
                if (x, z) not in h or not ends or any(c in T for c in ends):
                    continue
                for yy in range(Y + 1, h[(x, z)]):
                    self.put_if_absent((x, yy, z), gid)

    def skirt(self, F, T, n=1):
        """F plus the n rings outside it, minus blocked columns.  No ring block against a
        taller unit's wall: it would stand there as a lone stub."""
        E = set(F)
        for _ in range(n):
            E = {(x + dx, z + dz) for (x, z) in E for dx in (-1, 0, 1) for dz in (-1, 0, 1)} - T
            E = {(x, z) for (x, z) in E
                 if (x, z) in F or not any((x + dx, z + dz) in T for dx, dz in DIRS.values())}
        return E

    def roof_cornice(self, F, ring, Y):
        """The compulsory roof-level cornice: the row one block outside the wall at the roof
        plane Y, on every column of `ring` (the eave's outer ring), so each lowest eave block
        at Y+1 stands on it.  Runs turn convex corners on the diagonal and close concave ones
        with an inner-corner stair.  Uses `row`, or `coping` where a style has no row."""
        sid = self.m["row"] or self.m["coping"]
        if not sid:
            return
        for (x, z) in sorted(ring):
            out = [s for s, (dx, dz) in DIRS.items() if (x - dx, z - dz) in F]
            if len(out) == 1:
                blk = cornice(sid, out[0])
            elif len(out) == 2 and DIRS[out[0]][0] != DIRS[out[1]][0]:
                blk = cornice_inner(sid, *out)
            elif not out:
                d = [(dx, dz) for dx in (-1, 1) for dz in (-1, 1) if (x - dx, z - dz) in F]
                if len(d) != 1:
                    continue
                (dx, dz), = d
                blk = cornice_corner(sid, "E" if dx > 0 else "W", "S" if dz > 0 else "N")
            else:
                continue
            self.put_if_absent((x, Y, z), blk)

    def crown(self):
        """Every thick column ends the way the White Palace's do (measured on its top,
        y -9..-6, x -114..-84, z 262..264), under any roof: the column's outer layer (2 out, and the corner diagonal) runs up to the roof plane and stops
        flush with the cornice, the 1-out layer rises one more, the axis on the wall plane
        one more again — a stepped head in `crown` — and a `finial` stands on each 1-out
        top.  A crown block replaces the cornice where they meet: the column is solid
        through it.  It runs after the roof, so a hip roof coexists with it: the crown takes
        the eave / coping / roof blocks it stands in, and the roof flows round the joint.
        The finial (a light: lantern, end_rod...) is optional; unset = none."""
        fin = self.m["finial"] if "finial" in self.m else None
        axes = set()
        # under a hip the whole head rises two levels, one above the slope at every layer: the
        # roof then meets the sides of the head instead of resting on it
        lift = 2 if self.t["roof"] in PITCHED else 0
        for (px, pz, s, kind, (ox, oz), depth) in self.thick_tops:
            if any((u[0], s + 1, u[2]) in self.units for u in self.units if u[1] == s
                   and u[0] * 8 <= px - ox * depth <= u[0] * 8 + 8
                   and u[2] * 8 <= pz - oz * depth <= u[2] * 8 + 8):
                continue                       # a storey above stands on this axis: no top
            Y = s * 8 + 8
            top = (Y if (kind == "diag" or depth == 2) else Y + 1) + lift
            for y in range(Y, top + 1):
                self.put((px, y, pz), oriented(self.m["crown"], "y"))
            self.crowned.add((px, pz, Y - 1))
            if kind == "diag":                 # the notch above the corner head is never roof
                self.b.pop((px, top + 1, pz), None)
                self.outward.discard((px, top + 1, pz))
                # the eave stops at the column on both faces: nothing wraps round the
                # front of the corner (it would float there, on no cornice)
                for q in ((px + ox, Y + 1, pz), (px, Y + 1, pz + oz), (px + ox, Y + 1, pz + oz)):
                    if lift and q in self.b and (q[0], q[2]) not in self.thick:
                        self.b.pop(q)
                        self.outward.discard(q)
            if kind == "arm" and depth == 1:
                axes.add((px - ox, Y, pz - oz))
                if fin:
                    self.put((px, top + 1, pz), fin)
        for (x, Y, z) in axes:
            if (x, Y, z) not in self.b:
                continue
            for y in range(Y, Y + 3 + lift):     # solid through the coping line
                self.put((x, y, z), oriented(self.m["crown"], "y"))

    def flat(self, reg, Y, garden):
        F = self.footprint(reg)
        T = self.blocked(F, Y)
        self.roof_cornice(F, self.skirt(F, T) - F, Y)
        for u in reg:
            for x in range(1, 8):
                for z in range(1, 8):
                    self.put(self.L(u, x, 8, z), self.m["deck"])
            if garden:
                for x in range(3, 6):
                    for z in range(3, 6):
                        self.put(self.L(u, x, 8, z), self.m["bed"])
                self.put(self.L(u, 4, 9, 4), self.m["plant"])
        edge = self.ring(F) - T
        for (x, z) in edge:
            self.put_if_absent((x, Y + 1, z), self.m["parapet"])
        for (x, z) in edge:
            conn = [s for s, (dx, dz) in DIRS.items() if (x + dx, z + dz) in edge]
            if len(conn) == 2 and set(conn) not in ({"N", "S"}, {"E", "W"}):
                self.put_if_absent((x, Y + 2, z), LANTERN)
