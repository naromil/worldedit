"""decor.py — street life: small props on the ground round the QC buildings, chosen per unit.

The templates give every unit of a kind the same skin, so a district reads as stamped out.
Decor breaks that up on the ground, where it does not touch the QC geometry at all: everything
it places stands on the road's floor (y 1 up, in the road's own columns), never in a building's
cell, never in a door's approach, and never in the middle of a street.

    p.decor(blocks=DECOR, density=0.6)          # after map / road / building, before build()

Where things go:

  frontage  each ground unit's face onto a road gets 0-2 props in the two lanes against it
            (lane 1-2): what kind depends on the building (a works yard stacks crates and
            logs, a house has planters and a bench, a hall benches and lamps, an arcade a
            market stall), on whether this face has the door (potted plants either side of
            it, on one side or both) and on the neighbours: never the same prop twice running
            along a building's street side (the vault's QC Shorts rule; door pots excepted,
            they follow the door).  `variety="order"` keeps the older, softer rule (the last
            two props placed are only less likely), which builds made before 2026-12-07 pin.
            They belong to the building (Plan.owner), so a Short places them with the unit
            they front.
  yards     road cells of the characters in `yards=` and any cell whose middle lane is soil
            (grass, dirt, moss…) are open ground: a tree, bushes, flowers and tufts over
            lanes 2-4 (and lane 1 where nothing stands there already).
  nodes     a bend, tee or crossing of a paved street may get a fountain or a tree on its
            medallion; the lanes round it stay free.
  edges     a street's lanes along the outside of the map are a frontage too, facing in:
            benches, lamps, planters, the odd stall (a little sparser than a building's).

Roles (blocks chosen per build — there are no defaults; a prop whose roles are not all
chosen is simply never placed).  A list is a choice, seeded per prop:

    pot      potted plants (minecraft:potted_*)                   pots
    planter  soil block of a raised bed (moss_block, rooted_dirt…) planter (+ flower)
    flower   small flowers / short grass: on beds and soil         planter, flowers, yards
    seat     a stairs id: a bench, back to the wall                 bench
    goods    full blocks to stack (barrel, hay_block, composter…) crates, stall
    logs     a log id: a woodpile along the wall                    woodpile
    bush     leaves                                                  bush, yards
    post     a fence id;  lamp  a lantern id                        lamp, stall
    awning   the stall's roof (wool, slab, carpet-free full blocks) stall
    trunk    a log id;  crown  leaves                               tree
    basin    the fountain's rim (a full block, slab or wall)        fountain

Seeded by the plan's name (or `seed=`): the same script builds the same street every time.
"""
from __future__ import annotations

import collections
import random
import zlib

from .blocks import DIRS, OPP, base, leaves, oriented, slab, stair
from .road import arms_of, is_node

YARD = ("grass_block", "moss_block", "podzol", "mycelium")    # a cell of this is open ground
SOIL = ("grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "rooted_dirt", "mud",
        "mycelium", "farmland")
LIQUID = ("water", "lava")

# what stands in front of which kind of building: weights, before the variety rule
CHARACTER = {
    "home": dict(planter=3, bench=2, pots=2, woodpile=2, bush=2, crates=1, lamp=1, flowers=2),
    "trade": dict(stall=4, crates=3, bench=1, pots=2, planter=1, lamp=1),
    "works": dict(crates=4, woodpile=3, lamp=2, bush=1, bench=1),
    "civic": dict(bench=3, planter=3, bush=2, lamp=2, pots=1, flowers=1),
    # the map's outer edge of a street, facing in
    "street": dict(bench=2, lamp=2, planter=2, bush=2, crates=1, stall=1, woodpile=1, flowers=1),
}
TEMPLATE_CHARACTER = dict(
    house="home", townhouse="home", cottage="home", loft="home", qc_raw="home",
    shop="trade", villa="trade",
    warehouse="works", workshop="works",
    hall="civic", chapel="civic", academy="civic", library="civic", manor="civic",
    tower="civic", office="civic")
NEEDS = dict(pots=("pot",), planter=("planter", "flower"), bench=("seat",), crates=("goods",),
             woodpile=("logs",), bush=("bush",), lamp=("post", "lamp"),
             stall=("post", "awning", "goods"), flowers=("flower",), tree=("trunk", "crown"),
             fountain=("basin",))


def _liquid(s):
    """water / lava (any level): nothing stands on it."""
    return base(s).split(":")[-1] in LIQUID


def _soil(s, kinds=SOIL):
    return bool(s) and base(s).split(":")[-1] in kinds


class Dresser:
    def __init__(self, plan, out, owner, openings, spec):
        self.p, self.out, self.owner = plan, out, owner
        self.openings = openings
        self.blocks = {k: v for k, v in spec["blocks"].items() if v}
        self.density = spec["density"]
        self.yards = set(spec.get("yards") or ())
        self.weights = spec.get("weights") or {}
        self.only = set(spec["kinds"]) if spec.get("kinds") else None
        self.variety = spec.get("variety") or "street"
        if self.variety not in ("street", "order"):
            raise ValueError(f"decor variety={self.variety!r}: 'street' or 'order'")
        self.lines = collections.defaultdict(dict)   # (who, side, line) -> {a0: kinds placed}
        seed = spec.get("seed")
        self.seed = plan.name if seed is None else seed
        self.used = set()               # columns (x, z) a prop took, or keeps clear round it
        self.count = collections.Counter()
        self.placed = 0

    # -- helpers ----------------------------------------------------------------------------
    def rng(self, *key):
        return random.Random(zlib.crc32(repr((self.seed,) + key).encode()))

    def can(self, kind):
        if self.only is not None and kind not in self.only:
            return False
        return all(r in self.blocks for r in NEEDS[kind])

    def pick(self, r, role):
        v = self.blocks[role]
        return r.choice(list(v)) if isinstance(v, (list, tuple)) else v

    def floor(self, x, z):
        return self.out.get((x, 0, z)) if self.owner.get((x, 0, z)) == "road" else None

    def ground_ok(self, x, z):
        """A road column with a solid floor laid (not a water channel or a lava medallion),
        not a door's approach, not taken."""
        f = self.floor(x, z)
        return ((x, z) in self.p.area and f is not None and not _liquid(f)
                and (x, z) not in self.openings and (x, z) not in self.used)

    def fits(self, cells):
        cols = {(x, z) for (x, y, z) in cells}
        return all(self.ground_ok(x, z) for (x, z) in cols) and all(p not in self.out for p in cells)

    def commit(self, cells, who, kind, margin=1):
        for p, s in cells.items():
            self.out[p] = s
            self.owner[p] = who
        cols = {(x, z) for (x, y, z) in cells}
        for (x, z) in cols:
            for dx in range(-margin, margin + 1):
                for dz in range(-margin, margin + 1):
                    self.used.add((x + dx, z + dz))
        self.count[kind] += 1
        self.placed += len(cells)

    # -- props: a dict {(x, y, z): state} at a frontage position ---------------------------
    # A frontage is a straight 7 along a line the road meets: a building's face, or the edge of
    # the map.  fr = (x0, z0, side): (x0, z0) its a = 0 point on the line, `side` the way out
    # into the street; a 1..7 runs east (on an N/S line) or south (on a W/E line).
    @staticmethod
    def frame(x0, z0, side):
        return (x0, z0, side)

    @staticmethod
    def at(fr, a, d, y):
        x0, z0, side = fr
        ax, az = (1, 0) if side in ("N", "S") else (0, 1)
        dx, dz = DIRS[side]
        return (x0 + a * ax + d * dx, y, z0 + a * az + d * dz)

    def prop(self, kind, fr, a, r, d0=1):
        """d0: the lane the prop's back row stands in (2 when lane 1 holds the road's own
        furniture: a hedge or a yard fence)."""
        side = fr[2]
        along = "x" if side in ("N", "S") else "z"
        P = lambda a_, d, y: self.at(fr, a_, d + d0 - 1, y)      # noqa: E731
        c = {}
        if kind == "pots":
            c[P(a, 1, 1)] = self.pick(r, "pot")
        elif kind == "planter":
            for i in range(r.choice((2, 3))):
                c[P(a + i, 1, 1)] = self.pick(r, "planter")
                if r.random() < 0.85:
                    c[P(a + i, 1, 2)] = self.pick(r, "flower")
        elif kind == "bench":
            seat = self.pick(r, "seat")
            for i in range(2):
                c[P(a + i, 1, 1)] = stair(seat, OPP[side])
            if "pot" in self.blocks and r.random() < 0.5:
                c[P(a + 2, 1, 1)] = self.pick(r, "pot")
        elif kind == "crates":
            n = r.choice((2, 3))
            for i in range(n):
                c[P(a + i, 1, 1)] = self.goods(r)
            if r.random() < 0.6:
                c[P(a + r.randrange(n), 1, 2)] = self.goods(r)
            if r.random() < 0.4:
                c[P(a + r.randrange(n), 2, 1)] = self.goods(r)
        elif kind == "woodpile":
            log = self.pick(r, "logs")
            n = r.choice((2, 3))
            for i in range(n):
                c[P(a + i, 1, 1)] = oriented(log, along)
            for i in range(n - 1):
                c[P(a + i + (r.random() < 0.5), 1, 2)] = oriented(log, along)
        elif kind == "bush":
            for i in range(r.choice((1, 2))):
                c[P(a + i, 1, 1)] = leaves(self.pick(r, "bush"))
            if r.random() < 0.4:
                c[P(a, 1, 2)] = leaves(self.pick(r, "bush"))
        elif kind == "lamp":
            post = self.pick(r, "post")
            c[P(a, 1, 1)] = post
            c[P(a, 1, 2)] = post
            c[P(a, 1, 3)] = self.lantern(r)
        elif kind == "stall":
            # back stock against the wall, a counter between two posts, a roof over both lanes
            post, roof = self.pick(r, "post"), self.pick(r, "awning")
            w = r.choice((2, 3))
            for i in range(w):
                for d in (1, 2):
                    c[P(a + i, d, 3)] = slab(roof, "bottom") if base(roof).endswith("_slab") else roof
            for i in (0, w - 1):
                c[P(a + i, 1, 1)] = self.goods(r)
                c[P(a + i, 2, 1)] = post
                c[P(a + i, 2, 2)] = post
            if w == 3:
                c[P(a + 1, 2, 1)] = self.goods(r)
        elif kind == "flowers":
            for i in range(r.choice((2, 3))):
                for d in (1, 2):
                    if r.random() < 0.6 and _soil(self.floor(*self.col(P(a + i, d, 0)))):
                        c[P(a + i, d, 1)] = self.pick(r, "flower")
        return c

    @staticmethod
    def col(p):
        return (p[0], p[2])

    def goods(self, r):
        g = self.pick(r, "goods")
        b = base(g)
        if b == "minecraft:barrel" and "[" not in g:
            return f"{g}[facing=up,open=false]"
        if b == "minecraft:hay_block" and "[" not in g:
            return f"{g}[axis=y]"
        return g

    def lantern(self, r):
        lamp = self.pick(r, "lamp")
        if base(lamp).endswith("lantern") and "[" not in lamp:
            return f"{lamp}[hanging=false,waterlogged=false]"
        return lamp

    # -- frontage ---------------------------------------------------------------------------
    def frontages(self):
        """Every ground unit's face onto a road, then the map's outer edges of the streets."""
        for ch in sorted(self.p.made):
            b = self.p.made[ch]
            tpl = self.p.buildings[ch]["label"].split(":", 1)[1]
            weights = dict(CHARACTER[TEMPLATE_CHARACTER.get(tpl, "home")])
            if (b.t.get("facade_ground") or b.t.get("facade")) in ("arcade", "shopfront"):
                weights["stall"] = weights.get("stall", 0) + 3
            weights.update(self.weights.get(ch, {}))
            doors = set(b.doors)
            recent = collections.deque(maxlen=2)
            ground = sorted(u for u in b.units if u[1] == 0 and not b.base.get((u[0], u[2])))
            for u in ground:
                for side in ("N", "E", "S", "W"):
                    if b.face_kind(u, side) != "road":
                        continue
                    x0, _, z0 = b.face(u, side, 0, 0)
                    self.front((x0, z0, side), ch, weights, (u, side) in doors, recent,
                               self.density, ("front", ch, u, side))
        # the outer edge: a road cell's side with nothing on the map beyond it
        recent = collections.deque(maxlen=2)
        weights = dict(CHARACTER["street"], **self.weights.get("edge", {}))
        for c in sorted(self.p.road_cells):
            if self.is_yard(c):
                continue
            for s, (dx, dz) in DIRS.items():
                if (c[0] + dx, c[1] + dz) in self.p.grid:
                    continue
                ox, oz = c[0] * 8, c[1] * 8
                x0, z0 = {"N": (ox, oz), "S": (ox, oz + 8), "W": (ox, oz), "E": (ox + 8, oz)}[s]
                self.front((x0, z0, OPP[s]), "road", weights, False, recent,
                           self.density * 0.7, ("edge", c, s))

    @staticmethod
    def line(fr, who):
        """The street line a frontage lies on and its place along it: frontages 8 apart on
        one line are neighbours."""
        x0, z0, side = fr
        return ((who, side, x0), z0) if side in ("E", "W") else ((who, side, z0), x0)

    def front(self, fr, who, weights, door, recent, density, key):
        r = self.rng(*key)
        done = []
        ln, at = self.line(fr, who)
        beside = set()
        if self.variety == "street":
            beside = self.lines[ln].get(at - 8, set()) | self.lines[ln].get(at + 8, set())
        here = self.lines[ln].setdefault(at, set())
        if door and self.can("pots") and r.random() < min(1.0, density + 0.35):
            for a in (2, 6):
                if r.random() > 0.7:
                    continue
                for d0 in (1, 2):
                    c = self.prop("pots", fr, a, self.rng("pot", *key, a), d0)
                    if self.fits(c):
                        self.commit(c, who, "pots", margin=0)
                        break
            done.append("pots")
        n = sum(r.random() < density for _ in range(1 if door else 2))
        for _ in range(n):
            kinds = [k for k, w in weights.items()
                     if w and self.can(k) and k not in done and k not in beside]
            if not kinds:
                break
            w = [weights[k] * (0.2 if k in recent else 1.0) for k in kinds]
            kind = r.choices(kinds, w)[0]
            for a, d0 in [(a, d0) for d0 in (1, 2) for a in r.sample(range(1, 8), 7)]:
                c = self.prop(kind, fr, a, self.rng("prop", *key, kind, a), d0)
                if c and self.fits(c) and all(1 <= self.along(fr, p) <= 7 for p in c):
                    self.commit(c, who, kind)
                    done.append(kind)
                    recent.append(kind)
                    here.add(kind)
                    break

    @staticmethod
    def along(fr, p):
        x0, z0, side = fr
        return p[0] - x0 if side in ("N", "S") else p[2] - z0

    # -- open ground ------------------------------------------------------------------------
    def cell_cols(self, c):
        return [(x, z) for (x, z), cc in self.p.area.items() if cc == c]

    def is_yard(self, c):
        if self.p.grid.get(c) in self.yards:
            return True
        return _soil(self.floor(c[0] * 8 + 4, c[1] * 8 + 4), YARD)

    def tree(self, cx, cz, r, who="road"):
        trunk, crown = self.pick(r, "trunk"), self.pick(r, "crown")
        h = r.choice((3, 3, 4))
        c = {(cx, y, cz): oriented(trunk, "y") for y in range(1, h + 1)}
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if (dx, dz) != (0, 0):
                    c[(cx + dx, h, cz + dz)] = leaves(crown)
                c[(cx + dx, h + 1, cz + dz)] = leaves(crown)
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            c[(cx + dx, h + 2, cz + dz)] = leaves(crown)
        # the crown overhangs; only the trunk's column needs the ground
        cols = {(cx, cz)}
        if not all(self.ground_ok(x, z) for (x, z) in cols):
            return None
        if any(p in self.out for p in c):
            return None
        if any((x, z) not in self.p.area or (x, z) in self.openings for (x, y, z) in c):
            return None                             # no crown over a door's approach
        return c

    def yards_and_nodes(self):
        lane = self.p.lane
        for c in sorted(self.p.road_cells):
            r = self.rng("cell", c)
            ox, oz = c[0] * 8, c[1] * 8
            if self.is_yard(c):
                if self.can("tree") and r.random() < self.density * 0.5:
                    for _ in range(6):
                        x, z = ox + r.randint(2, 6), oz + r.randint(2, 6)
                        if lane.get((x, z), 0) >= 3:
                            t = self.tree(x, z, r)
                            if t:
                                self.commit(t, "road", "tree")
                                break
                for (x, z) in sorted(self.cell_cols(c)):
                    if not self.ground_ok(x, z) or (x, 1, z) in self.out:
                        continue
                    if lane[(x, z)] == 1 and self.floor_neighbour_building(x, z):
                        continue                 # the frontage's
                    q = r.random()
                    soil = _soil(self.floor(x, z))
                    if soil and self.can("flowers") and q < self.density * 0.22:
                        self.out[(x, 1, z)] = self.pick(r, "flower")
                        self.owner[(x, 1, z)] = "road"
                        self.count["flowers"] += 1
                        self.placed += 1
                    elif self.can("bush") and q > 1 - self.density * 0.05:
                        cc = {(x, 1, z): leaves(self.pick(r, "bush"))}
                        if self.fits(cc):
                            self.commit(cc, "road", "bush", margin=0)
                continue
            if is_node(arms_of(c, self.p.road_cells)) and r.random() < self.density * 0.45:
                cx, cz = ox + 4, oz + 4
                opts = [k for k in ("fountain", "tree") if self.can(k)]
                if not opts or not self.ground_ok(cx, cz):
                    continue
                kind = r.choice(opts)
                if kind == "tree":
                    t = self.tree(cx, cz, r)
                    if t:
                        self.commit(t, "road", "tree", margin=0)
                else:
                    rim = self.pick(r, "basin")
                    cells = {(cx + dx, 1, cz + dz): rim for dx in (-1, 0, 1) for dz in (-1, 0, 1)
                             if (dx, dz) != (0, 0)}
                    cells[(cx, 1, cz)] = "minecraft:water[level=0]"
                    if self.fits(cells):
                        self.commit(cells, "road", "fountain", margin=0)

    def floor_neighbour_building(self, x, z):
        for (dx, dz) in DIRS.values():
            if any((x + dx, z + dz) in b.allcols for b in self.p.made.values()):
                return True
        return False

    def run(self):
        self.frontages()
        self.yards_and_nodes()
        return self


def dress(plan, out, owner, openings, spec):
    """Place the decor into `out` / `owner` (in place, before the connection pass).
    -> Dresser (its .count is {kind: props}, .placed the blocks)."""
    return Dresser(plan, out, owner, openings, spec).run()
