"""Complete the block states in the design, from the pack's own blockstate JSON.

The design wrote bare ids (`minecraft:smooth_stone_slab`), and a blockstate file has no variant
key for a bare id — so the renderer could not resolve 415 of the 1466 cells and the palette would
paste a default the game may not pick. This reads each block's own `assets/<ns>/blockstates/*.json`
through the renderer's asset stack, works out which properties that file needs, fills them from
the geometry (which way the piece faces open space) and the pack's own allowed values, and only
keeps a state the resolver accepts.

    python3 statefix.py            # report only
    python3 statefix.py --write    # rewrite design.json (keeps design_prestates.json)
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/vision")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assets  # noqa
import design as D  # noqa  (gives WORLD = the region read, and the palette)

OUT = "/home/naromil/Tools/worldedit/builds/othplein_design"
DESIGN = os.path.join(OUT, "design.json")

PREF = {"type": "bottom", "waterlogged": "false", "hanging": "false", "open": "false",
        "powered": "false", "occupied": "false", "north": "false", "east": "false",
        "south": "false", "west": "false", "up": "false", "down": "false", "axis": "y",
        "half": "bottom", "shape": "straight", "level": "0", "distance": "7", "rotation": "0",
        "stage": "0", "age": "0", "bites": "0", "power": "0", "lit": "false",
        "snowy": "false", "signal_fire": "false", "conditional": "false", "extended": "false",
        "eye": "false", "attached": "false", "disarmed": "false", "triggered": "false",
        "in_wall": "false", "rail_shape": "north_south", "mode": "compare", "tilt": "none",
        "attachment": "wall", "double_face": "floor", "horizontal": "single",
        "flower_amount": "1", "bottom": "true", "top": "false", "shape": "plain",
        "facing": "north",
        "instrument": "harp", "note": "0", "has_book": "false", "has_record": "false",
        "crafting": "false", "slot_0_occupied": "false", "slot_1_occupied": "false",
        "slot_2_occupied": "false", "slot_3_occupied": "false", "slot_4_occupied": "false",
        "slot_5_occupied": "false", "sculk_sensor_phase": "inactive", "bloom": "false",
        "can_summon": "false", "natural": "false", "persistent": "false", "drag": "false",
        "trial_spawner_state": "inactive", "vault_state": "inactive", "ominous": "false",
        "axis": "y"}
FACING_ENUM = ("north", "south", "east", "west", "up", "down")


def params(state: str) -> dict:
    m = re.match(r"^(.*?)\[(.*)\]$", state)
    if not m:
        return {}
    return {k: v for k, v in (p.split("=", 1) for p in m.group(2).split(","))}


def when_props(when, out):
    """every property name a multipart `when` can name"""
    if when is None or when is True:
        return
    if isinstance(when, str):
        for pair in when.split(","):
            if "=" in pair:
                out.add(pair.split("=", 1)[0].strip())
        return
    if isinstance(when, list):
        for w in when:
            when_props(w, out)
        return
    if isinstance(when, dict):
        for k, v in when.items():
            key = k.replace("state|", "")
            if key in ("AND", "OR"):
                when_props(v, out)
            else:
                out.add(key)


def needed_props(stack, base: str):
    """-> (property names the blockstate needs, allowed values per name) or (None, reason)"""
    doc = stack._json("blockstates", base)
    if isinstance(doc, assets.Unresolved):
        return None, str(doc)
    names, values = set(), collections.defaultdict(set)
    variants = doc.get("variants")
    if variants is not None:
        if isinstance(variants, dict):
            for key in variants:
                for pair in filter(None, key.split(",")):
                    k, _, v = pair.partition("=")
                    names.add(k)
                    values[k].add(v)
        return names, values
    for part in doc.get("multipart", []):
        when_props(part.get("when"), names)
    return names, values


def face_into_open(x, y, z, need="facing"):
    """which way a piece standing here should look.

    A piece in the cell's own wall plane (local x or z at 0 or 7) faces into the room — that is
    the only answer the geometry supports, and it is the one the pack's own lamps use. Anything
    free-standing looks at the first open neighbour.
    """
    lx, lz = x % 8, z % 8
    if lx == 0:
        return "east"
    if lx == 7:
        return "west"
    if lz == 7:
        return "north"
    if lz == 0:
        return "south"
    order = (("north", (0, 0, -1)), ("east", (1, 0, 0)),
             ("south", (0, 0, 1)), ("west", (-1, 0, 0)))
    free = [name for name, (dx, dy, dz) in order if D.WORLD.get((x + dx, y + dy, z + dz)) is None]
    return free[0] if (need == "facing" and free) else None


def _ns(bid: str) -> str:
    return bid if ":" in bid else "minecraft:" + bid


def complete(stack, state: str, x, y, z):
    raw = state
    orig = params(state)
    state = _ns(state)
    base, _, _rest = state.partition("[")
    have = params(state)
    if _ns(base) == "minecraft:lantern" and (y - 6) % 8 == 7:
        have["hanging"] = "true"          # it sits in the ceiling layer: hang it, don't stand it
    names, values = needed_props(stack, base)
    if names is None:
        return None, f"no blockstate: {values}"
    props = dict(have)
    for n in sorted(names):
        if n in props:
            continue
        if n == "facing":
            f = face_into_open(x, y, z)
            props[n] = f or ("north" if not values else sorted(values[n] or ["north"])[0])
            continue
        allowed = sorted(values.get(n) or [])
        pref = PREF.get(n)
        if allowed and pref in allowed:
            props[n] = pref
        elif allowed:
            props[n] = allowed[0]
        else:
            props[n] = PREF.get(n, "false")
    # aimed properties are recomputed from the geometry, never inherited from a first pass —
    # but a facing the design set on purpose (a seat looking at its counter) is kept
    if "facing" in props and "facing" not in orig:
        props["facing"] = face_into_open(x, y, z) or props["facing"]
    if "attachment" in props:
        props["attachment"] = "wall"
    if "double_face" in props:
        props["double_face"] = "floor"
    if "hanging" in props:
        props["hanging"] = "true" if (y - 6) % 8 == 7 else "false"
    out = base if not props else f"{base}[{','.join(f'{k}={props[k]}' for k in sorted(props))}]"
    if ":" not in raw.split("[")[0]:        # keep the id as the design wrote it
        out = out.split(":", 1)[1]
    res = stack.resolve(out)
    if isinstance(res, assets.Unresolved):
        # last resort: take the first variant key the file itself lists
        doc = stack._json("blockstates", base)
        variants = doc.get("variants") if isinstance(doc, dict) else None
        if isinstance(variants, dict) and variants:
            key = sorted(variants)[0]
            out2 = f"{base}[{key}]" if key else base
            if not isinstance(stack.resolve(out2), assets.Unresolved):
                return out2, "state taken from the file's own first variant"
        return None, str(res)
    return out, ("filled " + ",".join(sorted(set(props) - set(have)))) if set(props) - set(have) else ""


def main():
    stack = assets.Stack.from_instance()
    rows = json.load(open(DESIGN))
    out, changes, fails = [], collections.Counter(), collections.Counter()
    notes = []
    for r in rows:
        st, why = complete(stack, r["block"], r["x"], r["y"], r["z"])
        if st is None:
            fails[r["block"].split("[")[0]] += 1
            notes.append((r["block"], why))
            st = r["block"]
        else:
            if st != r["block"]:
                changes[r["block"].split("[")[0]] += 1
        out.append(dict(r, block=st))
    print(f"# {len(rows)} cells; {sum(changes.values())} states completed; "
          f"{sum(fails.values())} still unresolved")
    for base, n in changes.most_common(40):
        print(f"  completed  {base:44s} x{n}")
    for base, n in fails.most_common(20):
        print(f"  FAILED     {base:44s} x{n}")
    for a, b in notes[:6]:
        print(f"    - {a}: {b[:150]}")
    if "--write" in sys.argv:
        keep = os.path.join(OUT, "design_prestates.json")
        if not os.path.exists(keep):
            json.dump(rows, open(keep, "w"))
        json.dump(out, open(DESIGN, "w"))
        print("wrote", DESIGN, "(backup:", keep + ")")


if __name__ == "__main__":
    main()
