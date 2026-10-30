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
    row            `row` one block outside every intermediate storey plane
    column         piers "dense"/"2x2": the outward quoin at the convex corners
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

from .blocks import (DIRS, FACING, LANTERN, LANTERN_HANG, OPP, SIDES, base, cornice,
                     cornice_corner, door, oriented, slab, stair, wall_light)

CCW = {"N": "W", "W": "S", "S": "E", "E": "N"}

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
# roof       "hip" | "flat" (parapet) | "garden" (flat + moss bed + plant) | "none"
# piers      "normal" (in the plane) | "dense" (+1 out along each edge) | "2x2" (+ diagonal)
# doors      "one" | "every" (every ground unit on a road) | [(cx, cz, side), ...]
# door_width 1 (a real door) | 3 (an archway, also used when the style has door=None)
# lights     "wall" (walk+6 per walled face, centre light in open bays) | "centre" | "none"
# stairs     True: one flight per storey change per connected group
# row, sills, plinth   on/off;  roof_rise: the hip stops rising after this many blocks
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
                      doors="one", door_width=3, lights="wall", stairs=True, row=False,
                      sills=False, plinth=False, roof_rise=4),
    "tower": dict(partition="rooms", facade="tall", roof="hip", piers="2x2", doors="one",
                  door_width=1, lights="wall", stairs=True, row=True, sills=True,
                  plinth=False, roof_rise=8),
    "academy": dict(partition="rooms", facade="punched", roof="garden", piers="2x2",
                    doors="one", door_width=1, lights="wall", stairs=True, row=True,
                    sills=True, plinth=False, roof_rise=6),
    # QCSimple's look: solid outer walls, gates, plinth ring, nothing on top
    "qc_raw": dict(partition="rooms", facade="blind", roof="none", piers="dense",
                   doors="one", door_width=3, lights="none", stairs=False, row=True,
                   sills=False, plinth=True, roof_rise=0),
}


def template(name: str, overrides: dict | None = None) -> dict:
    t = dict(TEMPLATES[name])
    t.update(overrides or {})
    t.setdefault("facade_ground", t["facade"])
    t.setdefault("facade_top", t["facade"])
    t.setdefault("door_sides", ("S", "E", "W", "N"))
    t.setdefault("party", {})
    return t


class Building:
    """One building.  `units` {(cx, cz): storeys}; `ctx` answers for the cells around it:

        ctx.kind(cell)    -> "road" | "building" | None
        ctx.storeys(cell) -> how many storeys stand there (0 for road / empty)
    """

    def __init__(self, name, units, tpl, style, ctx):
        self.name = name
        self.cells = dict(units)
        self.t = tpl
        self.m = style
        self.ctx = ctx
        self.units = {(cx, s, cz) for (cx, cz), n in self.cells.items() for s in range(n)}
        self.cols = {(cx * 8 + x, cz * 8 + z) for (cx, cz) in self.cells
                     for x in range(9) for z in range(9)}
        self.b = {}
        self.outward = set()        # positions outside our columns (cornice, sill, eave…)
        self.pier = {}              # outward pier block -> what it overwrote (None: nothing);
                                    # a pier over a road is dropped whole, uncovering that
        self.doors = []             # (unit, side)
        self.flights = []           # (unit, side)
        self.openings = set()       # plan (x, z) in front of a door: road keeps it free
        self.notes = []

    # -- topology -------------------------------------------------------------------------
    def has(self, u):
        return u in self.units

    def nb(self, u, side):
        cx, s, cz = u
        dx, dz = DIRS[side]
        v = (cx + dx, s, cz + dz)
        return v if v in self.units else None

    def face_kind(self, u, side):
        """inner | roof (our own lower roof) | blind (a neighbour's wall) | road | open"""
        if self.nb(u, side):
            return "inner"
        cx, s, cz = u
        dx, dz = DIRS[side]
        c = (cx + dx, cz + dz)
        if c in self.cells:
            return "roof"
        k = self.ctx.kind(c)
        if k == "building":
            return "blind" if self.ctx.storeys(c) > s else "open"
        if k == "road":
            return "road" if s == 0 else "open"
        return "open"

    def party_kind(self, u, side):
        """open | wall | gate, for a shared side (looked up from either unit)."""
        v = self.nb(u, side)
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
        self.capitals()
        self.place_doors()
        if self.t["stairs"]:
            self.stairs()
        if self.t["lights"] != "none":
            for u in sorted(self.units):
                self.lights(u)
        if self.t["row"] and self.m["row"]:
            self.rows()
        if self.t["piers"] in ("dense", "2x2"):
            self.piers()
        if self.t["plinth"] and self.m.get("plinth"):
            self.plinth()
        self.roofs()
        return self

    def floor(self, u):
        for y in (0, 8):
            for x in range(1, 8):
                for z in range(1, 8):
                    self.put(self.L(u, x, y, z), self.m["floor"])

    def facade(self, u, side):
        top = (u[0], u[1] + 1, u[2]) not in self.units
        if u[1] == 0:
            return self.t["facade_ground"]
        return self.t["facade_top"] if top else self.t["facade"]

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
        wall = self.m["wall"] if u[1] == 0 else self.m["wall_upper"]
        pattern = FACADES["blind" if k == "blind" else self.facade(u, side)]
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
        for u in self.units:
            e, s = self.nb(u, "E"), self.nb(u, "S")
            se = self.nb(e, "S") if e else None
            if not (e and s and se):
                continue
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
        units = [u for u in self.units if u[1] == s]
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
                    if v and v not in gid and self.party_kind(q, side) != "wall":
                        gid[v] = n
                        todo.append(v)
            n += 1
        return gid

    def stairs(self):
        doors = set(self.doors)
        top = max(u[1] for u in self.units)
        for s in range(top):
            gid = self.groups(s)
            done = set()
            for u in sorted(gid, key=lambda q: (q[0], q[2])):
                v = (u[0], s + 1, u[2])
                if v not in self.units or gid[u] in done:
                    continue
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
                    continue
                faces.sort()
                self.flight(u, faces[0][1])
                done.add(gid[u])
            if len(done) < len(set(gid.values())):
                self.notes.append(f"storey {s}: {len(set(gid.values())) - len(done)} group(s) "
                                  "with no stair up")

    def flight(self, u, side):
        """Seven steps up the inside of `side` (a 7 -> 1, one block in), then an eighth step
        set into the floor plane, turning into the room — no jump at the top."""
        self.flights.append((u, side))
        rise = "W" if side in ("N", "S") else "N"         # toward a = 1
        st = self.m["flight"]
        for i in range(1, 8):
            a = 8 - i
            self.b[self.inside(u, side, a, i)] = stair(st, rise)
            for h in (1, 2):
                q = self.inside(u, side, a, i + h)
                if i + h <= 9:
                    self.b.pop(q, None)
        self.b[self.inside(u, side, 1, 8, 2)] = stair(st, OPP[side])
        for a in (1, 2, 3):                                # the well through the floor above
            self.b.pop(self.inside(u, side, a, 8), None)
        for h in (9, 10):
            self.b.pop(self.inside(u, side, 1, h, 2), None)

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
                if p not in self.b:
                    self.b[p] = wall_light(light, OPP[side])
            elif base(light) == "minecraft:lantern":
                p = self.inside(u, side, 4, 7)
                if p not in self.b:
                    self.b[p] = LANTERN_HANG
            else:                                         # a light block set into the wall
                self.b[self.face(u, side, 4, 6)] = light
        if walled < 2 or self.t["lights"] == "centre":
            p = self.L(u, 4, 7, 4)
            if p not in self.b:
                h = self.m["hang"]
                self.b[p] = LANTERN_HANG if base(h) == "minecraft:lantern" else h

    # -- skin -----------------------------------------------------------------------------
    def rows(self):
        """The row: one block out on every intermediate storey plane of an exposed face."""
        for u in self.units:
            if (u[0], u[1] + 1, u[2]) not in self.units:
                continue
            up = (u[0], u[1] + 1, u[2])
            for side in SIDES:
                if self.face_kind(u, side) in ("inner", "blind", "roof"):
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
        tops = [u for u in self.units if (u[0], u[1] + 1, u[2]) not in self.units]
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
                if kind == "hip":
                    self.hip(reg, Y)
                elif kind in ("flat", "garden"):
                    self.flat(reg, Y, kind == "garden")

    @staticmethod
    def footprint(units):
        return {(u[0] * 8 + x, u[2] * 8 + z) for u in units for x in range(9) for z in range(9)}

    def blocked(self, F, Y):
        """Columns a roof at plane Y must not touch: our taller units, a neighbour building."""
        T = self.footprint([u for u in self.units if u[1] * 8 >= Y]) - F
        for (x, z) in {(x + dx, z + dz) for (x, z) in F for dx in (-1, 0, 1) for dz in (-1, 0, 1)}:
            if (x, z) in F or (x, z) in self.cols:
                continue
            for c in {((x - e) // 8, (z - f) // 8) for e in (0, 1) for f in (0, 1)}:
                if c in self.cells:
                    continue
                if self.ctx.kind(c) == "building" and self.ctx.storeys(c) * 8 >= Y:
                    T.add((x, z))
        return T

    @staticmethod
    def ring(F):
        """The edge of F, inside corners included (a diagonal gap counts as an edge)."""
        return {(x, z) for (x, z) in F if any((x + dx, z + dz) not in F
                                              for dx in (-1, 0, 1) for dz in (-1, 0, 1))}

    def hip(self, reg, Y):
        F = self.footprint(reg)
        T = self.blocked(F, Y)
        for (x, z) in self.ring(F) - T:              # coping in the wall plane
            lower = [s for s, (dx, dz) in DIRS.items() if (x + dx, z + dz) not in F]
            if not lower or any((x + DIRS[s][0], z + DIRS[s][1]) in T for s in lower):
                continue
            self.put((x, Y, z), stair(self.m["coping"], lower[0]))
        E = {(x + dx, z + dz) for (x, z) in F for dx in (-1, 0, 1) for dz in (-1, 0, 1)} - T
        # no eave against a taller unit's wall: it would stand there as a lone stub
        E = {(x, z) for (x, z) in E
             if (x, z) in F or not any((x + dx, z + dz) in T for dx, dz in DIRS.values())}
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
        cap = Y + max(1, self.t["roof_rise"])
        h = {c: min(Y + d[c], cap) for c in E}
        for (x, z), y in h.items():
            low = [s for s, (dx, dz) in DIRS.items() if h.get((x + dx, z + dz), Y) < y]
            if len(low) == 1:
                s = stair(self.m["roof"], OPP[low[0]])
            elif len(low) == 2 and DIRS[low[0]][0] != DIRS[low[1]][0] and \
                    DIRS[low[0]][1] != DIRS[low[1]][1]:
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

    def flat(self, reg, Y, garden):
        F = self.footprint(reg)
        T = self.blocked(F, Y)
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
