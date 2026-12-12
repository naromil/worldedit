"""qcplan.py: a qckit Plan as a `.qcplan.json`, the plan file QCCore (the in-game editor) reads.

Review #130 (user, 2026-12-06: "yes 1-3"): qckit and QCCore are two copies of the same QC
rules; one plan file lets a Short's lot be opened, changed and built in game, and lets a test
compare what the two copies build from the same plan.

The file is QCCore's own plan format (`PlanCodec`, the wire and template format) written as
JSON, plus three keys of its own:

    {"qcplan": 1,                                   format version; only qckit adds fields
     "source": {"tool": "qckit", "plan": name, "origin": [x, y, z],
                "buildings": {key: "A:hall", ...}},      QCCore key -> qckit map letter
     "unsupported": ["A:hall: finish=COLUMNS ...", ...],   what QCCore will not build
     "units": {"layers": [{"y": layer, "units": [{"x", "z", "w": wall bits, "g": gate bits}]}]},
     "unitBuildings": [{"x", "y", "z", "b": key}], "buildings": {key: {"template", "style",
     "options": {k: str}}}, "styles": {name: {"kind", "blocks": {role: id}}},
     "doors": [{"x", "y", "z", "d": here bits 0-3 | never bits 4-7}], "rooms": [{"x", "y", "z",
     "r": "floorless" | "hollow" | "hollow_roof"}], "roads": [{"x", "y", "z", "s": style}],
     "masks": [], "clears": [], "clearMargin": 2, "ground": "",
     "decorStyle": name, "decorDensity": 0..100, "decorSeed": int}

Building keys are QCCore's (a, b, c ... in the order the plan made them, see key_name).
Coordinates: a qckit cell (cx, cz) at storey s is QCCore's cell (x=cx, z=cz) on layer s + 1
(QCCore's layer 1 is the ground storey; its roads lie on layer 1).  A block at qckit's plan
(x, y, z) is at (x, y + 8, z) in QCCore's plan blocks.  Side bits: N 1, E 2, S 4, W 8.

What a plan file cannot carry is listed under "unsupported", one line per building or
feature, and QCCore builds the plan without it: a `finish=` callable (Python, run after the
template), `facade_at` (per-unit facade pieces), a `door_sides` order, decor `yards`,
`weights` and `kinds`, and any template keyword QCCore's Design does not know.
"""
from __future__ import annotations

import json
import re
import zlib

from . import building as B
from .blocks import DIRS, OPP

VERSION = 1
BITS = {"N": 1, "E": 2, "S": 4, "W": 8}

# the template keywords QCCore's Design takes as options (core/qc/Design.KEYS)
DESIGN_KEYS = ("partition", "facade_ground", "facade", "facade_top", "facade_end",
               "facade_blind", "roof", "roof_axis", "roof_rise", "roof_steep", "piers",
               "doors", "door_width", "lights", "stairs", "row", "sills", "plinth", "portal")
# keywords this module carries over some other way (rooms, partitions, doors) or drops
CARRIED = ("party", "floorless", "hollow", "hollow_top", "pieces")


def option(value) -> str:
    """A template keyword's value in QCCore's string form."""
    if value is None:
        return "none"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return "|".join(option(v) for v in value)
    return str(value)


def mix(value: dict) -> str:
    """{block: share} -> "id=share,id=share", sorted by id (QCCore Facades.shares)."""
    return ",".join(f"{k}={v}" for k, v in sorted(value.items()))


def style_blocks(blocks: dict) -> dict:
    """A build's blocks= dict as QCCore roles: lanes become floor1..4 / joint1..4 / over1..4 /
    post1..4 (a post's ids bottom-up, comma separated), a mix becomes id=share pairs, a list
    of choices (decor) a comma list.  None and empty values are left out: an unset role."""
    out = {}
    for role, v in (blocks or {}).items():
        if v is None:
            continue
        if role in ("floor", "joint", "over", "post") and isinstance(v, dict):
            for lane, id_ in sorted(v.items()):
                if id_:
                    out[f"{role}{lane}"] = (",".join(id_) if isinstance(id_, (list, tuple))
                                            else id_)
        elif isinstance(v, dict):
            if v:
                out[role] = mix(v)
        elif isinstance(v, (list, tuple)):
            if v:
                out[role] = ",".join(v)
        else:
            out[role] = v
    return out


def _options(name, overrides, pieces):
    """The overrides QCCore keeps for a building, and what it cannot keep."""
    o, lost = {}, []
    for k, v in overrides.items():
        if k in DESIGN_KEYS:
            if k == "doors" and isinstance(v, (list, tuple)):
                o[k] = "one"                    # the listed doors are "here" overrides
            else:
                o[k] = option(v)
        elif k == "facade_at":
            if v:
                lost.append(f"facade_at ({len(v)} unit face(s) with their own piece)")
        elif k == "door_sides":
            if tuple(v) != ("S", "E", "W", "N"):
                lost.append(f"door_sides={''.join(v)} (QCCore tries S, E, W, N)")
        elif k not in CARRIED:
            lost.append(f"{k}={v!r} (not a QCCore design option)")
    # pieces off (the builds made before 2026-12-09): QCCore adds the template's ground storey
    # and end bays unless the building sets its own facade, so set the template's own
    if not pieces and "facade" not in o and B.TEMPLATE_PIECES.get(name):
        o["facade"] = option(B.TEMPLATES[name]["facade"])
    return o, lost


def _party(b, u, side):
    """qckit's explicit partition for a shared side, or None (the template decides)."""
    p = b.t["party"]
    v = b.nb(u, side)
    cx, s, cz = u
    for key in ((cx, cz, s, side), (cx, cz, side),
                (v[0], v[2], s, OPP[side]), (v[0], v[2], OPP[side])):
        if key in p:
            return p[key]
    return None


def to_qcplan(plan) -> dict:
    """The plan file of a built qckit Plan (builds it first if it has not been)."""
    if not getattr(plan, "made", None):
        plan.build()
    walls, gates = {}, {}                 # (cx, layer, cz) -> bits
    unit_buildings, rooms, doors = [], [], []
    buildings, styles, lost = {}, {}, []
    style_names = {}                      # frozen blocks -> style name: one style per dict

    def style(kind, name, blocks):
        flat = style_blocks(blocks)
        key = (kind, tuple(sorted(flat.items())))
        if key not in style_names:
            style_names[key] = name
            styles[name] = {"kind": kind, "blocks": flat}
        return style_names[key]

    keys = {ch: key_name(i) for i, ch in enumerate(plan.buildings)}
    for ch, spec in plan.buildings.items():
        b = plan.made[ch]
        key = keys[ch]
        tname = spec["template_name"]
        overrides = dict(spec.get("overrides") or {})
        pieces = overrides.get("pieces", plan.pieces)
        options, missing = _options(tname, overrides, pieces)
        if spec.get("finish"):
            f = spec["finish"]
            n = getattr(f, "__name__", "")
            named = f" ({n})" if n and n not in ("finish", "<lambda>") else ""
            missing.insert(0, f"finish={named and named[2:-1] or 'hook'}: a Python touch-up after "
                              "the template (e.g. soften()'s column caps and bases)")
        for m in missing:
            lost.append(f"{spec['label']}: {m}")
        buildings[key] = {"template": tname,
                         "style": style("building", f"{ch}_{tname}", spec["blocks"]),
                         "options": options}
        everything = b.units | b.voids
        for u in sorted(everything):
            cell = (u[0], u[1] + 1, u[2])
            walls.setdefault(cell, 0)
            gates.setdefault(cell, 0)
            unit_buildings.append({"x": cell[0], "y": cell[1], "z": cell[2], "b": key})
            if u in b.voids:
                want = b.t.get("hollow_top") or "ceiling"
                if isinstance(want, dict):
                    want = want.get((u[0], u[2]), "ceiling")
                rooms.append({"x": cell[0], "y": cell[1], "z": cell[2],
                              "r": "hollow_roof" if want == "roof" else "hollow"})
            elif u in b.floorless:
                rooms.append({"x": cell[0], "y": cell[1], "z": cell[2], "r": "floorless"})
            for side in ("E", "S"):
                v = b.nb(u, side)
                kind = _party(b, u, side) if v else None
                if kind is None:
                    continue
                vcell = (v[0], v[1] + 1, v[2])
                walls.setdefault(vcell, 0)
                gates.setdefault(vcell, 0)
                for c, sd in ((cell, side), (vcell, OPP[side])):
                    if kind in ("wall", "gate"):
                        walls[c] |= BITS[sd]
                    if kind in ("gate", "open"):
                        gates[c] |= BITS[sd]
        if isinstance(b.t["doors"], (list, tuple)):
            here = {}
            for (cx, cz, side) in b.t["doors"]:
                ground = min(s for (x, s, z) in everything if (x, z) == (cx, cz)) \
                    if any((x, z) == (cx, cz) for (x, s, z) in everything) else 0
                c = (cx, ground + 1, cz)
                here[c] = here.get(c, 0) | BITS[side]
            doors += [{"x": c[0], "y": c[1], "z": c[2], "d": d} for c, d in sorted(here.items())]

    layers = {}
    for (x, y, z) in sorted(walls):
        layers.setdefault(y, []).append({"x": x, "z": z, "w": walls[(x, y, z)],
                                         "g": gates[(x, y, z)]})
    roads = []
    for (cx, cz) in sorted(plan.road_cells):
        ch = plan.grid[(cx, cz)]
        roads.append({"x": cx, "y": 1, "z": cz,
                      "s": style("road", f"road_{_safe(ch)}", plan.road_blocks[ch])})
    built = getattr(plan, "built", None)
    if built is not None:
        changed = sum(1 for q in set(built) | set(plan.blocks) if built.get(q) != plan.blocks.get(q))
        if changed:
            lost.append(f"{changed} blocks changed after build() (the script's own pass: a river, "
                        "rails, a dome ...)")
    out = {
        "qcplan": VERSION,
        "source": {"tool": "qckit", "plan": plan.name, "origin": list(plan.origin),
                   "buildings": {keys[ch]: spec["label"] for ch, spec in plan.buildings.items()}},
        "unsupported": lost,
        "units": {"layers": [{"y": y, "units": us} for y, us in sorted(layers.items())]},
        "unitBuildings": unit_buildings,
        "buildings": buildings,
        "styles": styles,
        "masks": [],
        "doors": doors,
        "rooms": rooms,
        "clears": [],
        "clearMargin": 2,
        "ground": "",
        "roads": roads,
        "decorStyle": "",
        "decorDensity": 60,
        "decorSeed": 0,
    }
    d = plan.decor_spec
    if d:
        out["decorStyle"] = style("decor", "decor", d["blocks"])
        out["decorDensity"] = max(0, min(100, round(d["density"] * 100)))
        seed = plan.name if d["seed"] is None else d["seed"]
        out["decorSeed"] = seed if isinstance(seed, int) else _int32(zlib.crc32(repr(seed).encode()))
        for k, why in (("yards", "road characters laid as open ground"),
                       ("weights", "per-building prop weights"), ("kinds", "a prop-kind filter")):
            if d.get(k):
                lost.append(f"decor: {k} ({why})")
        if d.get("variety", "street") != "street":
            lost.append(f"decor: variety={d['variety']!r} (QCCore never repeats a prop along a street)")
        lost.append("decor: QCCore seeds its props its own way, so they stand elsewhere")
    return out


def key_name(i):
    """QCCore's building keys a, b, ... z, za, zb, ...: they sort in the plan's order, and QCCore
    builds its buildings in key order, so a shared plane goes to the same building as in qckit
    (the first one built keeps it)."""
    return chr(97 + i) if i < 26 else "z" + key_name(i - 26)


def _safe(ch):
    return ch if ch.isalnum() else f"{ord(ch):x}"


def _int32(n):
    return n - (1 << 32) if n >= 1 << 31 else n


def dumps(plan) -> str:
    return json.dumps(to_qcplan(plan), indent=1, sort_keys=False) + "\n"


def save(plan, path) -> str:
    """Write the plan file to `path` (a `.qcplan.json`)."""
    with open(path, "w") as f:
        f.write(dumps(plan))
    return path


# -- reading a plan file back (#162 / #130 step 5) ----------------------------------------
#
# The other way round: a `.qcplan.json` (written here or by QCCore's *Export plan file*) as a
# qckit Plan, so qcshorts can film a lot designed by hand in game.  What the file never held
# (finish= hooks, facade_at, decor yards ...) is not there to come back; everything else
# builds as the plan that wrote it.

# optional building roles qckit reads with m[...] / m.get (None = left out); the others
# (gable, shutter, finial, the mixes, column_*) are read only when present
NONE_ROLES = ("row", "sill", "door", "plinth", "rail")
ROAD_NONE = ("joint", "over", "post", "medallion", "centre")
LANES = ("floor", "joint", "over", "post")


def parse_option(text: str):
    """QCCore's string form of a template keyword back to qckit's value (inverse of option)."""
    if "|" in text:
        return [parse_option(t) for t in text.split("|")]
    if text == "none":
        return None
    if text in ("true", "false"):
        return text == "true"
    for kind in (int, float):
        try:
            return kind(text)
        except ValueError:
            pass
    return text


def _split(v: str) -> list:
    """Split on the commas outside a block state's [...]."""
    parts, depth, cur = [], 0, ""
    for c in v:
        depth += (c == "[") - (c == "]")
        if c == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += c
    return parts + [cur]


def _value(v: str):
    """A role's value: "id=share,..." is a mix, "a,b" a list of choices, else one id."""
    parts = _split(v)
    if all(re.fullmatch(r"[^\[\]=]+(\[[^\]]*\])?=[0-9.eE-]+", p) for p in parts):
        return {k: float(s) for k, _, s in (p.rpartition("=") for p in parts)}
    return parts if len(parts) > 1 else v


def building_blocks(flat: dict) -> dict:
    out = {role: _value(v) for role, v in flat.items()}
    for role in NONE_ROLES:
        out.setdefault(role, None)
    return out


def road_blocks(flat: dict) -> dict:
    out = {}
    for role, v in flat.items():
        lane = role[-1]
        if role[:-1] in LANES and lane in "1234":
            ids = _split(v)
            out.setdefault(role[:-1], {})[int(lane)] = ids if role[:-1] == "post" else ids[0]
        else:
            out[role] = v
    for role in ROAD_NONE:
        out.setdefault(role, None)
    return out


def decor_blocks(flat: dict) -> dict:
    return {role: (_split(v) if len(_split(v)) > 1 else v) for role, v in flat.items()}


def from_qcplan(d: dict, name: str | None = None):
    """A qckit Plan (not built) from a plan file's dict."""
    from .plan import Plan
    if d.get("qcplan", VERSION) > VERSION:
        raise ValueError(f"plan file version {d['qcplan']} is newer than this reader ({VERSION})")
    src = d.get("source") or {}
    plan_name = name or src.get("plan") or "qcplan"
    p = Plan(plan_name, origin=tuple(src.get("origin") or (0, 62, 0)))
    styles = d.get("styles") or {}
    labels = src.get("buildings") or {}

    # where each building stands: (x, z) -> [layers], and the walls / gates bits of each unit
    cols, owner = {}, {}
    for e in d.get("unitBuildings", []):
        cols.setdefault(e["b"], {}).setdefault((e["x"], e["z"]), []).append(e["y"])
        owner[(e["x"], e["y"], e["z"])] = e["b"]
    bits = {(u["x"], layer["y"], u["z"]): (u.get("w", 0), u.get("g", 0))
            for layer in d.get("units", {}).get("layers", []) for u in layer["units"]}
    road_at = {(r["x"], r["z"]): r["s"] for r in d.get("roads", [])}

    # one map character per building (its qckit letter when the file names it) and per road style
    used, chars = set(), {}

    def char(want, fallback):
        for c in [want] + list(fallback):
            if c and len(c) == 1 and c not in " .#" + "".join(used) or c == "#" and "#" not in used:
                used.add(c)
                return c
        raise ValueError("ran out of map characters")
    pool = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    keys = sorted(d.get("buildings", {}), key=lambda k: (len(k), k))
    for k in keys:
        chars[k] = char(str(labels.get(k, "")).split(":")[0], pool)
    road_char = {}
    for s in dict.fromkeys(road_at.values()):
        tail = s[len("road_"):] if s.startswith("road_") else ""
        want = tail if len(tail) == 1 else (chr(int(tail, 16)) if tail and all(
            c in "0123456789abcdef" for c in tail) else "#")
        road_char[s] = char(want, "#~=+-*%&@!$^" + pool)

    grid = {c: road_char[s] for c, s in road_at.items()}
    specs = {}
    for k in keys:
        own, span = {}, {}
        for (x, z), layers in cols.get(k, {}).items():
            lo, hi = min(layers), max(layers)
            if lo == 1:
                own[(x, z)] = hi
            else:
                span[(x, z)] = (lo - 1, hi)
        for c in own:
            grid[c] = chars[k]
        specs[k] = own, span
    p.grid = grid

    for s in dict.fromkeys(road_at.values()):
        p.road(road_char[s], road_blocks(styles[s]["blocks"]))

    rooms = {(r["x"], r["y"], r["z"]): r["r"] for r in d.get("rooms", [])}
    doors = {(e["x"], e["y"], e["z"]): e["d"] for e in d.get("doors", [])}
    for k in keys:
        bd = d["buildings"][k]
        own, span = specs[k]
        opts = {o: parse_option(v) for o, v in (bd.get("options") or {}).items()}
        hollow, hollow_top, floorless, party, listed = {}, {}, [], {}, []
        for (x, y, z), r in sorted(rooms.items()):
            if owner.get((x, y, z)) != k:
                continue
            s = y - 1
            if r in ("hollow", "hollow_roof"):
                lo, hi = hollow.get((x, z), (s, s + 1))
                hollow[(x, z)] = (min(lo, s), max(hi, s + 1))
                if r == "hollow_roof":
                    hollow_top[(x, z)] = "roof"
            elif r == "floorless":
                floorless.append((x, z, s))
        for (x, y, z), (w, g) in sorted(bits.items()):
            if owner.get((x, y, z)) != k:
                continue
            for side, (dx, dz) in (("E", (1, 0)), ("S", (0, 1))):
                if owner.get((x + dx, y, z + dz)) != k:
                    continue
                b = BITS[side]
                kind = ("gate" if w & b and g & b else "wall" if w & b else
                        "open" if g & b else None)
                if kind:
                    party[(x, z, y - 1, side)] = kind
        for (x, y, z), bitset in sorted(doors.items()):
            if owner.get((x, y, z)) != k:
                continue
            listed += [(x, z, side) for side in ("N", "E", "S", "W") if bitset & BITS[side]]
        if hollow:
            opts["hollow"] = hollow
            if hollow_top:
                opts["hollow_top"] = {c: hollow_top.get(c, "ceiling") for c in hollow}
        if floorless:
            opts["floorless"] = floorless
        if party:
            opts["party"] = party
        if listed:
            opts["doors"] = listed
        p.building(chars[k], bd["template"], storeys=own, span=span or None,
                   blocks=building_blocks(styles[bd["style"]]["blocks"]), **opts)

    ds = d.get("decorStyle")
    if ds and ds in styles:
        seed = d.get("decorSeed", 0)
        if src.get("plan") and seed == _int32(zlib.crc32(repr(src["plan"]).encode())):
            seed = None                                 # qckit's own seed: the plan's name
        p.decor(decor_blocks(styles[ds]["blocks"]), density=d.get("decorDensity", 60) / 100,
                seed=seed)
    return p


def load(path, name=None):
    """A qckit Plan (not built) from a `.qcplan.json` file."""
    with open(path) as f:
        return from_qcplan(json.load(f), name=name)
