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
