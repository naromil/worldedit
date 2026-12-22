"""plan.py — lay out a QC district as a map of cells, then generate it from the templates.

    import sys; sys.path.insert(0, "quarterchunk")            # from the repo root
    from qckit import Plan

    p = Plan("my_quarter", origin=(-200, 126, 248))     # world corner of cell (0,0), floor y
    p.map('''
        #########
        #AA#BB#C#
        #AA#BB#C#
        #########
    ''')
    p.road("#", blocks=STREET)                         # role -> block dicts, chosen per build
    p.building("A", "hall", blocks=HALL, storeys=2)
    p.building("B", "house", blocks=HOUSES, storeys=3, roof="garden")
    p.building("C", "tower", blocks=HOUSES, storeys={(7, 1): 4, (7, 2): 2})
    p.build().report()
    p.save()                                            # .schem (+ .nbt), checked

One character is one QC cell on the 8-pitch; " " and "." are empty.  A road character gives
those cells a road (road.py), a building character makes *all* its cells one building
(building.py) — so the map is the layout, and the template + the chosen blocks + a few
keywords are the design.  There are no preset palettes: `blocks=` names a block for every
role the template reaches (styles.py lists the roles).  Every keyword a template takes can
be passed to `building()`; `party={(cx, cz, side): "open"|"wall"|"gate"}` overrides single partitions.
"""
from __future__ import annotations

import os
import sys
import textwrap

from . import building as B
from . import decor as D
from . import road as R
from .blocks import DIRS, base, complete, connect
from .styles import building_style, road_style

TREE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# render-only stand-ins: the offline renderer cannot draw Rechiseled's connecting models
RENDER_SUB = {
    "rechiseled:stone_path_connecting": "minecraft:polished_andesite",
    "rechiseled:stone_squares_connecting": "minecraft:polished_diorite",
    "rechiseled:stone_waves_connecting": "minecraft:stone_bricks",
    "rechiseled:stone_small_bricks": "minecraft:stone_bricks",
    "rechiseled:glowstone_small_tiles_connecting": "minecraft:glowstone",
    "rechiseled:glowstone_small_tiles": "minecraft:glowstone",
    "rechiseled:obsidian_pillars_connecting": "minecraft:polished_blackstone",
}


# blocks a player walks over: a track laid through a doorway does not block it
WALK_THROUGH = ("rail", "powered_rail", "detector_rail", "activator_rail")


class _Ctx:
    def __init__(self, plan):
        self.p = plan

    def kind(self, cell):
        ch = self.p.grid.get(cell)
        if ch in self.p.roads:
            return "road"
        if ch in self.p.buildings:
            return "building"
        return None

    def storeys(self, cell):
        ch = self.p.grid.get(cell)
        spec = self.p.buildings.get(ch)
        return spec["storeys"].get(cell, 0) if spec else 0

    def spanned(self, cell, s):
        """Does some building's span stand on `cell` at storey s?"""
        return any(spec["base"].get(cell, s + 1) <= s < spec["storeys"][cell]
                   for spec in self.p.buildings.values() if cell in spec["base"])


class Plan:
    def __init__(self, name, origin=(0, 0, 0), pieces=True):
        """pieces=False: the plain templates keep one facade all over, as before 2026-12-09
        (building.TEMPLATE_PIECES, #150); the builds made before then pin it."""
        self.name = name
        self.pieces = pieces
        self.origin = tuple(origin)
        self.grid = {}            # (cx, cz) -> char
        self.roads = {}           # char -> road Palette
        self.road_blocks = {}     # char -> the road's blocks= as given (the plan file's style)
        self.buildings = {}       # char -> spec
        self.blocks = None
        self.decor_spec = None
        self.decorated = None
        self.problems, self.notes = [], []

    # -- the layout -------------------------------------------------------------------------
    @staticmethod
    def _rows(text):
        return [r.rstrip() for r in textwrap.dedent(text).strip("\n").splitlines()]

    def map(self, text):
        self.grid = {}
        for cz, row in enumerate(self._rows(text)):
            for cx, ch in enumerate(row):
                if ch not in " .":
                    self.grid[(cx, cz)] = ch
        return self

    def cells_of(self, ch):
        return sorted(c for c, v in self.grid.items() if v == ch)

    def road(self, ch, blocks):
        self.roads[ch] = road_style(blocks)
        self.road_blocks[ch] = blocks
        return self

    def building(self, ch, template="house", *, blocks, storeys=1, finish=None, span=None,
                 **overrides):
        """finish: optional callable(Building), run after the template has placed everything
        and before the plan merges it — the place for piece-by-piece touches (e.g. shaping
        the ends of thick columns from `b.thick_runs`).  Write with b.put / b.b.

        span: {(cx, cz): (lo, hi)} — units of this building over cells that are *not* its
        own on the map (a road, or empty), storeys lo..hi-1 (lo >= 1): a bridge over a street
        or a canal, a gateway arch, a cantilever.  The cell keeps its road below; the span
        stands on this building's frames on either side, so give it a neighbour cell of the
        same building at every storey it has."""
        cells = self.cells_of(ch)
        if not cells:
            raise ValueError(f"no cell carries {ch!r} on the map")
        if isinstance(storeys, int):
            n = {c: storeys for c in cells}
        elif isinstance(storeys, str):                    # a digit map, same shape as map()
            n = {}
            for cz, row in enumerate(self._rows(storeys)):
                for cx, d in enumerate(row):
                    if (cx, cz) in cells and d.isdigit():
                        n[(cx, cz)] = int(d)
            n = {c: n.get(c, 1) for c in cells}
        else:
            n = {c: storeys.get(c, 1) for c in cells}
        base = {}
        for c, (lo, hi) in (span or {}).items():
            if c in cells or lo < 1 or hi <= lo:
                raise ValueError(f"span {c} {(lo, hi)}: must be off the building's own cells, "
                                 "1 <= lo < hi")
            n[c], base[c] = hi, lo
        named = blocks                                  # the build's own dict (qcpresets names it)
        if isinstance(finish, B.soften):                  # the column-end roles, not a hook
            blocks = {**finish.roles(), **blocks}
            finish = None
        self.buildings[ch] = dict(template=B.template(template, {"pieces": self.pieces, **overrides}),
                                  style=building_style(blocks), storeys=n, base=base,
                                  label=f"{ch}:{template}", finish=finish,
                                  template_name=template, overrides=dict(overrides),
                                  blocks=blocks, named_blocks=named)
        return self

    def decor(self, blocks, density=0.6, yards=(), seed=None, weights=None, kinds=None,
              variety="street"):
        """Street life on the ground round the buildings (decor.py): props in front of every
        ground unit, trees and flowers in yards, a fountain or a tree at some crossings.
        blocks: decor roles -> block id (or a list to pick from), chosen for this build.
        density 0..1: how much of it.  yards: road characters that are open ground.
        weights: {building char: {prop kind: weight}} overrides; kinds: only these kinds.
        variety: "street" = never the same prop twice running along a street side; "order" =
        the pre-2026-12-07 rule, pinned by the builds made before it."""
        self.decor_spec = dict(blocks=dict(blocks), density=density, yards=tuple(yards),
                               seed=seed, weights=weights or {}, kinds=kinds, variety=variety)
        return self

    # -- generation -------------------------------------------------------------------------
    def build(self):
        ctx = _Ctx(self)
        unknown = sorted({v for v in self.grid.values()} - set(self.roads) - set(self.buildings))
        if unknown:
            raise ValueError(f"map characters with no road() / building(): {unknown}")
        self.made = {}
        for ch, spec in self.buildings.items():
            self.made[ch] = B.Building(spec["label"], spec["storeys"], spec["template"],
                                       spec["style"], ctx, base=spec["base"]).build()
            if spec.get("finish"):
                spec["finish"](self.made[ch])
        openings = set().union(*(b.openings for b in self.made.values())) if self.made else set()
        road_cells = {c: self.roads[v] for c, v in self.grid.items() if v in self.roads}
        # thick columns (piers="thick") stand on the road: the road leaves those columns out
        self.columns = set()
        for ch, b in self.made.items():
            others = set().union(*(o.cols for k, o in self.made.items() if k != ch))
            # only a column that reaches the ground displaces the road: one standing on a
            # span's roof is above the street, not in it
            ground = {(r[0], r[1]) for r in getattr(b, "thick_runs", ()) if r[2] == 0}
            self.columns |= {c for c in b.thick if c not in others and c in ground}
        rblocks, self.area, self.lane = R.build(road_cells, openings, self.columns)
        self.road_cells = road_cells

        out, owner, dropped = {}, {}, 0
        # how high each building stands in each of its own columns: outward decoration
        # yields to a neighbour only up to there — above it (a sky bridge's wall over a
        # four-storey obelisk, a tower's columns and cornices above a lower hall) there is
        # nothing to yield to, and the decoration stands on the neighbour's roof
        tops = {}
        for ch, b in self.made.items():
            t = {}
            for (x, y, z) in b.b:
                if (x, z) in b.cols and y > t.get((x, z), -99):
                    t[(x, z)] = y
            tops[ch] = t
        for ch, b in self.made.items():
            others = set().union(*(o.cols for k, o in self.made.items() if k != ch))

            def yields(p):
                col = (p[0], p[2])
                if col in others and p[1] <= max(
                        tops[k].get(col, -99) for k in self.made if k != ch):
                    return True
                return col in self.area and p[1] < 4 and not (col in b.thick and p in b.pier)
            # a facade piece's relief goes whole or not at all: no half pilaster, no
            # balcony railing without its floor (facades.py)
            doomed = set().union(*(g for g in getattr(b, "relief", ()) if any(
                q in b.b and q in b.outward and yields(q) for q in g)), set())
            for p, s in b.b.items():
                col = (p[0], p[2])
                if p in doomed:
                    dropped += 1
                    continue
                if p in b.outward:
                    if col in others and p[1] <= max(
                            tops[k].get(col, -99) for k in self.made if k != ch):
                        dropped += 1
                        continue
                    if col in b.thick and p in b.pier:
                        pass                      # a thick column: the road gives way
                    elif col in self.area and p[1] < 4:
                        dropped += 1
                        continue
                    elif col in self.area and p in b.pier:
                        dropped += 1              # the pier goes, what it stood in front of stays
                        s = b.pier[p]
                        if s is None:
                            continue
                if p in out and owner[p] != ch:
                    continue                      # a shared plane: the first building keeps it
                out[p] = s
                owner[p] = ch
        for p, s in rblocks.items():
            if p in out:
                self.problems.append(f"road block {p} collides with {owner[p]}'s {out[p]}")
                continue
            out[p] = s
            owner[p] = "road"
        if self.decor_spec:
            self.decorated = D.dress(self, out, owner, openings, self.decor_spec)
        self.fixed = connect(out)
        for p, s in out.items():
            out[p] = complete(s)
        self.dropped = dropped
        self.owner = owner
        self.blocks = out
        self.built = dict(out)        # as build() left them: a plan file can't carry later passes
        self.rblocks = rblocks
        self.check()
        return self

    # -- checks -----------------------------------------------------------------------------
    def check(self):
        bad = self.problems
        bcols = set().union(*(b.cols for b in self.made.values())) if self.made else set()
        bad += R.check(self.road_cells, self.rblocks, self.area, bcols | self.columns)
        blk = self.blocks
        for ch, b in self.made.items():
            for (u, side) in b.doors:
                p = b.out(u, side, 4, 1)
                under = (p[0], p[1] - 1, p[2])
                if under not in blk:
                    bad.append(f"{b.name}: door {u} {side} opens onto nothing at {p}")
                for q in (p, (p[0], p[1] + 1, p[2])):
                    if q in blk and base(blk[q]).split(":")[-1] not in WALK_THROUGH:
                        bad.append(f"{b.name}: door {u} {side} blocked at {q} by {blk[q]}")
            lost = self.unreachable(b)
            if lost:
                bad.append(f"{b.name}: {len(lost)} unit(s) not reachable from a door: {lost[:4]}")
            self.notes += [f"{b.name}: {n}" for n in b.notes]
        for s in set(blk.values()):
            if ":" not in base(s):
                bad.append(f"bare id {s}")
        cells = set(self.road_cells)
        for (cx, cz) in cells:
            if {(cx + 1, cz), (cx, cz + 1), (cx + 1, cz + 1)} <= cells:
                self.notes.append(f"road cells {(cx, cz)}..{(cx + 1, cz + 1)} form a 2x2 plaza "
                                  "(a QC road is 7 wide; wider is a plaza)")
        # build() already checks; a build script's own p.check() must not list it all twice
        bad[:] = list(dict.fromkeys(bad))
        self.notes[:] = list(dict.fromkeys(self.notes))
        return bad

    def unreachable(self, b):
        """Units no walk reaches from a door: through open sides / gates, up the flights."""
        seen = set()
        todo = [u for (u, side) in b.doors]
        seen.update(todo)
        flights = {u: (u[0], u[1] + 1, u[2]) for (u, side) in b.flights}
        while todo:
            u = todo.pop()
            # a floorless unit is reached with the room under it; a hollow only on its floor
            if not b.walkable(u):
                continue
            nxt = [b.nb(u, s) for s in DIRS if b.nb(u, s) and b.party_kind(u, s) != "wall"
                   and b.walkable(b.nb(u, s))]
            nxt += b.joined_above(u)
            if u in flights:
                nxt.append(flights[u])
            for (f, up) in flights.items():          # walking down a flight
                if up == u:
                    nxt.append(f)
            for v in nxt:
                if v not in seen:
                    seen.add(v)
                    todo.append(v)
        return sorted(b.units - seen)

    # -- output -----------------------------------------------------------------------------
    def world(self, p):
        return (p[0] + self.origin[0], p[1] + self.origin[1], p[2] + self.origin[2])

    def anchor(self):
        """A standable road column at walk level, as near the map's NW as possible."""
        blk = self.blocks
        for c in sorted(self.road_cells, key=lambda c: (c[1], c[0])):
            for (x, z) in ((4, 4), (4, 2), (2, 4), (4, 6), (6, 4)):
                p = (c[0] * 8 + x, 1, c[1] * 8 + z)
                if (p[0], 0, p[2]) in blk and p not in blk and (p[0], 2, p[2]) not in blk:
                    return p
        b = next(iter(self.made.values()))
        u, side = b.doors[0]
        return b.out(u, side, 4, 1)

    def schem_build(self, render=False):
        sys.path.insert(0, TREE)
        import schemgen
        sb = schemgen.Build()
        for p, s in self.blocks.items():
            sb.set(*self.world(p), RENDER_SUB.get(s, s) if render else s)
        return sb

    def save(self, name=None, nbt=True, directory=None):
        """Write the .schem (and .nbt), decode it back and compare.  -> path."""
        if self.problems:
            raise SystemExit(f"{len(self.problems)} problem(s); fix them before saving:\n  "
                             + "\n  ".join(self.problems[:12]))
        sys.path.insert(0, TREE)
        import schemgen
        import verify
        name = name or self.name
        sb = self.schem_build()
        anchor = self.world(self.anchor())
        kw = dict(directory=directory) if directory else {}
        path = schemgen.save(sb, name, origin_at=anchor, **kw)
        dec = verify.decode(path)
        mn, _, _ = sb.bounds()
        got = {p: s for p, s in dec["blocks"].items() if s != "minecraft:air"}
        want = {(x - mn[0], y - mn[1], z - mn[2]): s for (x, y, z), s in sb.blocks.items()}
        self.decode_ok = got == want
        print("decode", "OK" if self.decode_ok else "MISMATCH", f"{len(got)}/{len(want)}")
        if nbt and not directory:
            n = schemgen.save_structure(sb, name, origin_at=anchor)
            d = verify.decode_structure(n)
            k = len([s for s in d["blocks"].values() if s != "minecraft:air"])
            print("nbt   ", "OK" if k == len(sb.blocks) else "MISMATCH", f"{k}/{len(sb.blocks)}")
        # the plan file QCCore opens in game (#130): next to the .schem, same name
        from . import qcplan
        self.qcplan_path = qcplan.save(self, os.path.splitext(path)[0] + ".qcplan.json")
        lost = qcplan.to_qcplan(self)["unsupported"]
        print("qcplan", os.path.basename(self.qcplan_path),
              f"({len(lost)} thing(s) QCCore leaves out)" if lost else "(complete)")
        print(f"handover: /tp @s {anchor[0]} {anchor[1]} {anchor[2]}   //schem load {name}   "
              "//paste -a")
        self.anchor_world = anchor
        return path

    def qcplan(self):
        """The plan as QCCore's plan file, a dict (qcplan.py; save() writes it as JSON)."""
        from . import qcplan
        return qcplan.to_qcplan(self)

    def render_twin(self, name=None):
        """A render-only .schem in vision/out/ with the Rechiseled ids swapped (declared)."""
        sys.path.insert(0, TREE)
        import schemgen
        name = (name or self.name) + "_RENDERONLY"
        out = os.path.join(TREE, "vision", "out")
        return schemgen.save(self.schem_build(render=True), name, directory=out,
                             origin_at=self.world(self.anchor()))

    # -- reading ----------------------------------------------------------------------------
    def report(self):
        n_units = sum(len(b.units) for b in self.made.values())
        print(f"{self.name}: {len(self.grid)} cells — {len(self.road_cells)} road, "
              f"{len(self.made)} buildings ({n_units} units); {len(self.blocks)} blocks, "
              f"{len(set(self.blocks.values()))} states; origin {self.origin}")
        for ch, b in self.made.items():
            mine = sum(1 for o in self.owner.values() if o == ch)
            hs = sorted(set(self.buildings[ch]["storeys"].values()))
            print(f"  {b.name:<28} {len(b.cells):>3} cells  storeys {hs}  {mine:>6} blocks  "
                  f"doors {[(u[0], u[2], s) for u, s in b.doors]}  flights {len(b.flights)}")
        from collections import Counter
        pieces = Counter(R.piece(R.arms_of(c, self.road_cells)) for c in self.road_cells)
        print(f"  roads: {sum(1 for o in self.owner.values() if o == 'road')} blocks, "
              f"{dict(pieces)}")
        if self.columns:
            n = len(self.columns & set(self.area))
            print(f"  thick columns: {len(self.columns)} plan columns, {n} of them taken out "
                  "of the road (paving and lamps there removed)")
        if self.decorated:
            print(f"  decor: {self.decorated.placed} blocks, "
                  f"{dict(sorted(self.decorated.count.items()))}")
        print(f"  outward decoration dropped over roads/neighbours: {self.dropped};  "
              f"connections spelled out: {self.fixed}")
        for n in self.notes:
            print("  note:", n)
        for p in self.problems[:20]:
            print("  !", p)
        print("  checks:", "OK" if not self.problems else f"FAIL ({len(self.problems)})")
        return self

    def probe(self, n=12, seed=None, **kw):
        """Seam probes: data checks + n close-up renders of the error-prone joints, from
        seeded-random angles (probe.py).  -> the record; prints a report."""
        from . import probe
        return probe.report(probe.run(self, n=n, seed=seed, **kw))

    def ascii(self, y=1):
        """A plan slice at plan-local y: road '=', building blocks by owner letter."""
        xs = [p[0] for p in self.blocks]
        zs = [p[2] for p in self.blocks]
        lines = []
        for z in range(min(zs), max(zs) + 1):
            row = []
            for x in range(min(xs), max(xs) + 1):
                o = self.owner.get((x, y, z))
                row.append("." if o is None else ("=" if o == "road" else o))
            lines.append("".join(row))
        return "\n".join(lines)
