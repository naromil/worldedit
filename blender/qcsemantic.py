"""qcsemantic.py — what each QC unit of a build *is*, and the order a builder would raise them in.

Every unit gets a Tag: the structure it belongs to (the casting hall, the works street, the grand
canal), its role there (ground floor, floor 3, roof, bridge, street, canal, garden) and what it is
made of (qcsfx families). The structure comes from the build script when there is one: a qckit
`Plan` records the owner of every block, and a script's `NAMES = {"F": "Casting hall", ...}` names
them (else the template does: "Warehouse", "Tower"). A bare .schem falls back to geometry: each
connected group of rooms is a structure, unnamed.

The order (`--order semantic`, qcshorts' default):

  * one structure at a time, raised bottom-up, each storey walked as one continuous path, far row
    first as seen from where the camera will be at that moment, starting at the end nearest the
    last piece, so the placement site moves along the building instead of jumping;
  * the next structure is the nearest one still on the far side from the camera, so a new piece
    is not hidden behind finished ones and the camera's glide to it is short;
  * a bridge, gantry or gatehouse (a span over cells that are not its building's) goes up only
    once what it stands on and lands on is built;
  * each road, canal and garden cell goes down just before the first unit it touches (the
    confirmed `weave`), and is shown as part of the structure it serves.
"""
from __future__ import annotations

import collections
import importlib.util
import math
import os
from dataclasses import dataclass, field

import qcsfx
import qcsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_NAMES = {"warehouse": "Warehouse", "tower": "Tower", "house": "Houses", "hall": "Hall",
                  "shop": "Shops", "academy": "Academy", "office": "Office tower"}
KIND_WEIGHT = {"road": 0.45, "misc": 0.7}      # as qcshorts.step_frames: the order's clock


@dataclass
class Tag:
    group: str                  # structure key: a map character, or "s1".. without a plan
    name: str                   # what the audience reads ("" when nothing names it)
    kind: str                   # building | street | canal | garden
    role: str                   # ground floor | floor N | roof | bridge | street | canal | garden
    family: str                 # main material (qcsfx)
    shares: dict = field(default_factory=dict)

    def label(self):
        if not self.name:
            return ""
        if self.kind != "building" or not self.role:
            return self.name
        return f"{self.name} · {self.role}"


# -- where the meaning comes from -------------------------------------------------------------

def find_script(source):
    """A build script for this source: the .py itself, or builds/<stem>.py beside a schematic."""
    if source.endswith(".py") and os.path.exists(source):
        return source
    stem = os.path.splitext(os.path.basename(source))[0]
    path = os.path.join(ROOT, "builds", stem + ".py")
    return path if os.path.exists(path) else None


def plan_owners(source, blocks, min_agree=0.98):
    """-> dict(owner={pos: key}, names={key: name}, templates={key: template}, grid, offset) from
    the build script's qckit Plan, aligned onto these blocks; None if there is no plan or it does
    not match the schematic (an older script, a different build)."""
    if source.endswith(".qcplan.json") and os.path.exists(source):    # a plan file (#162)
        import qcfilm
        path, mod, p = source, None, qcfilm.load_qcplan(source)
    else:
        path = find_script(source)
        if not path:
            return None
        import sys
        for p in (os.path.join(ROOT, "quarterchunk"), os.path.join(ROOT, "builds"), ROOT):
            if p not in sys.path:
                sys.path.insert(0, p)
        spec = importlib.util.spec_from_file_location("_qcsemantic_build", path)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
            if not hasattr(mod, "plan"):
                return None
            p = mod.plan()
            if getattr(p, "blocks", None) is None:
                p = p.build()
        except Exception as e:                    # a script that no longer runs: fall back
            print(f"  semantic: {os.path.basename(path)} did not give a plan ({e}); using geometry")
            return None
    lo_b = [min(q[i] for q in blocks) for i in range(3)]
    lo_p = [min(q[i] for q in p.blocks) for i in range(3)]
    off = tuple(lo_b[i] - lo_p[i] for i in range(3))
    same = sum(1 for q, s in p.blocks.items()
               if blocks.get((q[0] + off[0], q[1] + off[1], q[2] + off[2]), "").split("[")[0]
               == s.split("[")[0])
    if same < min_agree * max(len(blocks), len(p.blocks)):
        print(f"  semantic: the plan matches {same}/{len(blocks)} blocks; using geometry")
        return None
    owner = {}
    for q, o in p.owner.items():
        pos = (q[0] + off[0], q[1] + off[1], q[2] + off[2])
        if o == "road":                       # which road: the map character of its cell
            o = p.grid.get((q[0] // qcsplit.PITCH, q[2] // qcsplit.PITCH), "#")
        owner[pos] = o
    templates = {ch: spec_["label"].split(":", 1)[1] for ch, spec_ in p.buildings.items()}
    names = dict(getattr(mod, "NAMES", {}))
    # a qckit hollow's floor and ceiling: one point in each plane cell, for qcsplit's rooms=
    rooms = []
    for b in getattr(p, "made", {}).values():
        for v, role in getattr(b, "room_plane", ()):
            q = b.L(v, 4, 0 if role == "floor" else 8, 4)
            rooms.append(((q[0] + off[0], q[1] + off[1], q[2] + off[2]), role))
    return dict(owner=owner, names=names, templates=templates, grid=dict(p.grid), offset=off,
                buildings=set(p.buildings), script=path, rooms=rooms,
                first=list(getattr(mod, "BUILD_ORDER", [])))


# -- tagging ----------------------------------------------------------------------------------

def _plan_cell(cell, lattice, offset):
    x = lattice[0] + cell[0] * qcsplit.PITCH + 4 - offset[0]
    z = lattice[2] + cell[2] * qcsplit.PITCH + 4 - offset[2]
    return (x // qcsplit.PITCH, z // qcsplit.PITCH)


def _road_kind(shares):
    if shares.get("water", 0) >= 0.08:
        return "canal"
    if shares.get("plant", 0) >= 0.15:
        return "garden"
    return "street"


def tag_units(split, blocks, meaning=None):
    """-> {cell: Tag} for every unit of the split."""
    tags = {}
    units = split.units
    if meaning:
        owner = meaning["owner"]
        group_of = {}
        for u in units:
            votes = collections.Counter(owner.get(p) for p in u.blocks)
            votes.pop(None, None)
            if u.kind != "road":                  # a room is its building's, whatever paves it
                built = {k: v for k, v in votes.items() if k in meaning["buildings"]}
                votes = collections.Counter(built) or votes
            group_of[u.cell] = votes.most_common(1)[0][0] if votes else "?"
    else:
        comps = qcsplit._components({u.cell for u in units if u.kind != "road"})
        comps.sort(key=lambda c: (-len(c), min(c)))
        group_of = {c: f"s{n + 1}" for n, comp in enumerate(comps) for c in comp}
        for u in units:
            group_of.setdefault(u.cell, "#")
    buildings = meaning["buildings"] if meaning else {g for g in group_of.values() if g != "#"}

    # storeys counted per structure, over its own (not spanning) rooms
    lowest, top = {}, collections.defaultdict(lambda: -10 ** 6)
    for u in units:
        g = group_of[u.cell]
        if g in buildings and u.kind == "enclosed":
            lowest[g] = min(lowest.get(g, u.cell[1]), u.cell[1])
            col = (g, u.cell[0], u.cell[2])
            top[col] = max(top[col], u.cell[1])
    kinds = {u.cell: u.kind for u in units}

    def off_map(c):
        return bool(meaning) and meaning["grid"].get(_plan_cell(c, split.lattice, meaning["offset"])) != group_of[c]

    def span_of(u):
        """A room standing over a cell its building does not own (a bridge, a gantry, a
        gatehouse), or what stands on such a room; not eaves that merely overhang a garden."""
        c = u.cell
        while c in kinds and off_map(c) and group_of.get(c) == group_of[u.cell]:
            if kinds[c] == "enclosed":
                return True
            c = (c[0], c[1] - 1, c[2])
        return False

    for u in units:
        g = group_of[u.cell]
        shares = qcsfx.mix(blocks[p] for p in u.blocks)
        family = max(shares, key=lambda f: (shares[f], f)) if shares else "wood"
        if g in buildings:
            if u.cell in split.rooms:            # a hollow's floor or ceiling (qcsplit rooms=)
                role = split.rooms[u.cell]
            elif span_of(u):
                role = "bridge"
            elif u.kind == "misc" and u.cell[1] > top[(g, u.cell[0], u.cell[2])]:
                role = "roof"
            else:
                n = u.cell[1] - lowest.get(g, u.cell[1]) + 1
                role = "ground floor" if n <= 1 else f"floor {n}"
            name = (meaning["names"].get(g) or TEMPLATE_NAMES.get(meaning["templates"].get(g), "")
                    if meaning else "")
            tags[u.cell] = Tag(g, name, "building", role, family, shares)
        else:
            kind = _road_kind(shares)
            name = meaning["names"].get(g, "") if meaning else ""
            tags[u.cell] = Tag(g, name or kind.capitalize(), kind, kind, family, shares)
    return tags


# -- order ------------------------------------------------------------------------------------

def view_dir(azimuth_deg):
    """Blender azimuth (from +x toward -y) -> unit (x, z) in Minecraft plan pointing at the camera."""
    a = math.radians(azimuth_deg)
    return (math.cos(a), math.sin(a))


def _walk(cells, v, last):
    """One storey of one structure as a continuous path: rows across the view, far row first,
    the first row entered from the end nearest the last piece, then a snake."""
    depth_axis = 0 if abs(v[0]) >= abs(v[1]) else 2
    run_axis = 2 if depth_axis == 0 else 0
    sign = v[0] if depth_axis == 0 else v[1]
    rows = collections.defaultdict(list)
    for c in cells:
        rows[c[depth_axis]].append(c)
    out = []
    flip = None
    for d in sorted(rows, key=lambda r: sign * r):
        row = sorted(rows[d], key=lambda c: c[run_axis])
        if flip is None:
            if last is not None and len(row) > 1:
                flip = abs(row[-1][run_axis] - last[run_axis]) < abs(row[0][run_axis] - last[run_axis])
            else:
                flip = False
        out += row[::-1] if flip else row
        flip = not flip
    return out


def semantic_order(tags, view, first=()):
    """-> an `order` for qcsplit.split: callable(enclosed, roads, misc, yaw) -> cells in build order.
    view(progress) -> (x, z) toward the camera when that share of the build is done.
    first: map characters to raise in this order before any other structure (a script's
    BUILD_ORDER, when the order is the story: the helix's towers lowest to tallest)."""
    rank = {g: n for n, g in enumerate(first)}

    def order(enclosed, roads, misc, yaw):
        enclosed, roads, misc = set(enclosed), set(roads), set(misc)
        body = enclosed | misc
        flat = roads | {c for c in body if tags.get(c) and tags[c].kind != "building"}
        body -= flat
        weight = {c: 1.0 if c in enclosed else KIND_WEIGHT["misc"] for c in body}
        weight.update({c: KIND_WEIGHT["road"] for c in flat})
        total = sum(weight[c] for c in body) or 1.0     # the clock runs on rooms; roads interleave
        groups = collections.defaultdict(set)
        for c in body:
            groups[tags[c].group if c in tags else "?"].add(c)
        spans = {g: {c for c in cs if tags.get(c) and tags[c].role == "bridge"} for g, cs in groups.items()}
        chains = [(g, set(ch)) for g, s in spans.items() for ch in qcsplit._components(s)]

        def centre(cs):
            return (sum(c[0] for c in cs) / len(cs), sum(c[2] for c in cs) / len(cs))

        site = centre(list(body or flat))
        done, seq = 0.0, []
        placed = set()
        last = None

        def add(cells_in_order):
            nonlocal done, last
            for c in cells_in_order:
                seq.append(c)
                placed.add(c)
                done += weight[c]
                last = c

        def ready(chain):
            return span_ready(chain, enclosed, placed, tags)

        def raise_cells(cells):
            for j in sorted({c[1] for c in cells}):
                v = view(done / total)
                add(_walk([c for c in cells if c[1] == j], v, last))

        todo = {g: cs - spans[g] for g, cs in groups.items() if cs - spans[g]}
        pending = list(chains)
        prev = None
        while todo:
            v = view(done / total)

            def score(g):
                cx, cz = centre(list(todo[g]))
                depth = (cx - site[0]) * v[0] + (cz - site[1]) * v[1]     # + = toward the camera
                low = min(c[1] for c in todo[g])
                hop = 0.0 if prev is None else math.hypot(cx - prev[0], cz - prev[1])
                return (rank.get(g, len(rank)), low,
                        hop + depth if prev is not None else depth, g)
            g = min(todo, key=score)
            prev = centre(list(todo[g]))
            raise_cells(todo.pop(g))
            for item in list(pending):
                if ready(item[1]):
                    pending.remove(item)
                    raise_cells(item[1])
        for _, ch in pending:
            raise_cells(ch)

        return weave(seq, flat, view, yaw)

    return order


def span_ready(chain, enclosed, placed, tags):
    """A bridge chain may go up once every room beside it (not itself a span) is placed."""
    for c in chain:
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + d[0], c[1], c[2] + d[1])
            if n in enclosed and n not in chain and n not in placed and \
                    not (tags.get(n) and tags[n].role == "bridge"):
                return False
    return True


def weave(seq, flat, view, yaw="SE"):
    """Each flat cell (road, canal, garden) just before the first body unit of `seq` it touches in
    plan (the nearest, if it touches none): the confirmed `weave`, shared by every order here."""
    if not seq:
        return qcsplit._by_storey(list(flat), yaw)
    served = collections.defaultdict(list)
    for r in flat:
        n = min(range(len(seq)), key=lambda b: (
            max(1, max(abs(r[0] - seq[b][0]), abs(r[2] - seq[b][2]))), b))
        served[n].append(r)
    out = []
    for n, c in enumerate(seq):
        if served[n]:
            v = view(n / max(1, len(seq)))
            out += _walk(served[n], v, out[-1] if out else c)
        out.append(c)
    return out


def serving(units, tags):
    """-> per unit, the Tag the audience is shown: a road, canal or garden cell is shown as part
    of the structure it is laid for (the next building unit after it)."""
    out = [None] * len(units)
    nxt = None
    for n in range(len(units) - 1, -1, -1):
        t = tags.get(units[n].cell)
        if t and t.kind == "building":
            nxt = t
        out[n] = t if (t and t.kind == "building") else (nxt or t)
    return out
