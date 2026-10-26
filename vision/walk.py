"""walk.py — can a player use the build: reachability, trap pockets, dark spots.

analyse(world, stack, entry=None) -> report dict, for the world *after* the paste
(the site with the design laid over it, `//paste -a` semantics).

A node is a cell a player can stand in: it and the cell above are passable, and
the cell below holds them up (or the node is a ladder/vine/water cell). Moves are
the game's own limits — step 0.6, jump 1.25 with headroom, fall at most 3 without
damage, climb ladders — so a doorway one block high, a fence across a hall, or a
two-block ledge with no stair shows up as a node the entrance cannot reach.

    unreachable  a covered node no route from the entrance reaches: a sealed room,
                 a doorless storey, a stair that needs a jump with no headroom
    trapped      a node you can reach but not leave (you fell or dropped in)
    dark         a covered node a monster can spawn on: block light 0 at the feet,
                 an opaque full block underneath

Everything here is an approximation of the game, and the report says so in
`assumptions`: collision comes from the block model (which is the collision box
for almost every block), doors/gates/trapdoors count as open, the ground under
and around the analysed box is taken as flat solid ground one level below its
lowest cell, the entrance is that ground's ring around the box, and light ignores
the sky and every source outside the box.
"""
from __future__ import annotations

import collections

import assets as assets_mod

# no collision box: a player walks through these (flowers, torches, signs, rails…)
OPEN_TAILS = ("air", "_sapling", "torch", "_sign", "_banner", "_button", "lever",
              "_pressure_plate", "rail", "redstone_wire", "tripwire",
              "tripwire_hook", "carpet", "grass", "fern", "dead_bush", "vine",
              "vines", "seagrass", "kelp", "kelp_plant", "sugar_cane", "cobweb",
              "fire", "light", "structure_void", "glow_lichen", "sculk_vein",
              "_coral", "_coral_fan", "wall_fan", "dandelion", "poppy",
              "blue_orchid", "allium", "azure_bluet", "_tulip", "oxeye_daisy",
              "cornflower", "lily_of_the_valley", "wither_rose", "torchflower",
              "sunflower", "lilac", "rose_bush", "peony", "pitcher_plant",
              "nether_portal", "wall_lantern", "water", "bubble_column", "rope",
              "buntings")
# openable: a player walks through them (doors open, trapdoors swing up)
OPENABLE_TAILS = ("_door", "_fence_gate", "_trapdoor")
CLIMB_TAILS = ("ladder", "vine", "vines", "scaffolding", "water", "bubble_column",
               "cave_vines", "cave_vines_plant", "_trapdoor", "rope")
# 1.5 blocks of collision: nobody steps or jumps over these
TALL_TAILS = ("_fence", "_wall")
HAZARD_TAILS = ("lava", "magma_block", "campfire", "sweet_berry_bush", "cactus",
                "powder_snow")
# blocks a monster never spawns inside (signal sources, rails)
NO_SPAWN_IN = ("_button", "lever", "_pressure_plate", "rail", "redstone_wire",
               "redstone_torch", "tripwire", "water", "bubble_column", "lava")
# see-through full cubes: light passes, mobs do not spawn on them
TRANSLUCENT = ("glass", "leaves", "ice", "slime_block", "honey_block", "barrier",
               "beacon", "spawner", "tinted_glass", "framed_glass")

# block light emitted, 1.20.1 vanilla; modded blocks fall to `_assumed_light`
LIGHT = {"torch": 14, "wall_torch": 14, "soul_torch": 10, "soul_wall_torch": 10,
         "redstone_torch": 7, "redstone_wall_torch": 7, "lantern": 15,
         "soul_lantern": 10, "glowstone": 15, "sea_lantern": 15, "shroomlight": 15,
         "jack_o_lantern": 15, "beacon": 15, "end_rod": 14, "conduit": 15,
         "ochre_froglight": 15, "verdant_froglight": 15,
         "pearlescent_froglight": 15, "lava": 15, "fire": 15, "soul_fire": 10,
         "glow_lichen": 7, "crying_obsidian": 10, "magma_block": 3,
         "amethyst_cluster": 5, "large_amethyst_bud": 4, "medium_amethyst_bud": 2,
         "small_amethyst_bud": 1, "enchanting_table": 7, "ender_chest": 7,
         "brewing_stand": 1, "respawn_anchor": 0, "sculk_catalyst": 6,
         "end_portal_frame": 1, "nether_portal": 11, "end_gateway": 15,
         "end_portal": 15}
# emit only while lit=true
LIT_LIGHT = {"redstone_lamp": 15, "furnace": 13, "smoker": 13,
             "blast_furnace": 13, "campfire": 15, "soul_campfire": 10,
             "redstone_ore": 9, "deepslate_redstone_ore": 9}

STEP_UP, JUMP_UP, SAFE_FALL = 0.6, 1.25, 3

ASSUMPTIONS = [
    "the world after the paste is the site with the design laid over it "
    "(//paste -a); air the paste would write is not modelled",
    "collision is the block model's own geometry; doors, fence gates and "
    "trapdoors count as open; fences and walls are 1.5 blocks tall",
    "a Create elevator is its create:elevator_contact column: every standing spot "
    "within 2 blocks of one of its contacts reaches every other such spot",
    "the ground below and around the analysed box is flat solid ground one level "
    "below its lowest cell; the entrance is that ground's ring around the box",
    "light: block light only, from sources inside the box, stopped only by opaque "
    "full cubes (slabs and stairs pass it); sky light is ignored, so open-air "
    "cells are never reported dark",
    "a monster spawn needs light 0 at the feet, two passable cells and an opaque "
    "full block below (carpet is treated as spawnable)",
]


def _name(state: str) -> str:
    return state.split("[")[0]


def _tail(state: str) -> str:
    return _name(state).rsplit(":", 1)[-1]


def _props(state: str) -> dict:
    if "[" not in state:
        return {}
    out = {}
    for part in state.partition("[")[2].rstrip("]").split(","):
        if part:
            k, _, v = part.partition("=")
            out[k] = v
    return out


class Blocks:
    """Per-state collision, climbability, opacity and light, cached.

    `top` is the height (0..1.5) a player stands at on top of the block; None
    means the block has no collision and can be walked through.
    """

    def __init__(self, stack):
        self.stack = stack
        self._cache: dict = {}
        self.assumed_light: dict = {}

    def info(self, state: str):
        hit = self._cache.get(state)
        if hit is None:
            hit = self._cache[state] = self._info(state)
        return hit

    def _info(self, state: str):
        tail, props = _tail(state), _props(state)
        climb = tail.endswith(CLIMB_TAILS)
        hazard = tail.endswith(HAZARD_TAILS)
        light = self._light(state, tail, props)
        if hazard:
            return {"top": 1.0, "climb": False, "hazard": True, "opaque": False,
                    "spawn_floor": False, "light": light, "no_spawn": True}
        if tail.endswith(OPEN_TAILS) and not tail.endswith(TALL_TAILS):
            return {"top": None, "climb": climb, "hazard": False, "opaque": False,
                    "spawn_floor": False, "light": light,
                    "no_spawn": tail.endswith(NO_SPAWN_IN)}
        if tail.endswith(OPENABLE_TAILS):
            return {"top": None, "climb": climb, "hazard": False, "opaque": False,
                    "spawn_floor": False, "light": light, "no_spawn": True}
        if tail.endswith(TALL_TAILS):
            return {"top": 1.5, "climb": False, "hazard": False, "opaque": False,
                    "spawn_floor": False, "light": light, "no_spawn": True}
        res = self.stack.resolve(state) if self.stack is not None else None
        cubes = list(getattr(res, "cuboids", None) or [])
        # zero-thickness planes (a plant's cross, a pane's sheet) hold nobody up
        solid = [c for c in cubes if all(c.to[i] - c.from_[i] > 0.01 for i in range(3))]
        if res is None or not hasattr(res, "cuboids") or not solid:
            # unresolved, or a model we cannot read (a custom loader): a full
            # block is the conservative reading — it blocks, never invents a path
            top = 1.0
        else:
            top = max(c.to[1] for c in solid) / 16.0
        full = any(c.full_cube() for c in solid)
        see_through = any(k in tail for k in TRANSLUCENT)
        return {"top": top, "climb": climb, "hazard": False,
                "stair": tail.endswith("_stairs"),
                "opaque": full and not see_through,
                "spawn_floor": full and not see_through, "light": light,
                "no_spawn": True}

    def _light(self, state, tail, props) -> int:
        if props.get("lit") == "false":
            return 0
        if "light_level" in props:          # amendments:wall_lantern, ae2 cables
            try:
                return int(props["light_level"])
            except ValueError:
                pass
        if tail == "light" and "level" in props:
            return int(props.get("level", 0))
        if tail in LIGHT:
            return LIGHT[tail]
        if tail in LIT_LIGHT:
            return LIT_LIGHT[tail] if props.get("lit") == "true" else 0
        if tail.endswith("candle") and props.get("lit") == "true":
            return 3 * int(props.get("candles", 1))
        if tail == "sea_pickle" and props.get("waterlogged") == "true":
            return 6 * int(props.get("pickles", 1))
        # a modded block that reads as a light: say we guessed, in the report
        if _name(state).startswith("minecraft:"):
            return 0
        if props.get("lit") == "true" or any(k in tail for k in ("lantern", "lamp",
                                                                   "froglight")):
            self.assumed_light[_name(state)] = 15
            return 15
        if "torch" in tail:
            self.assumed_light[_name(state)] = 14
            return 14
        return 0


def analyse(world: dict, stack, entry=None, anchor=None, design=None) -> dict:
    """-> the walk report for `world` ({cell: state}, design coordinates).

    design: the cells the design itself places. A pocket or dark patch whose
    standing spots, head room or floor include one of them carries
    `design_cells` > 0 and is listed first — the site's own sealed rooms are
    reported too, but they are not the design's finding.

    entry: a design cell to start from instead of the ground ring (where the
    player comes in — a door, a portal, the top of a stair).
    anchor: the site anchor, so every reported cell also carries its world xyz.
    """
    info = Blocks(stack)
    if not world:
        return {"assumptions": ASSUMPTIONS, "counts": {}, "pockets": [], "dark": []}
    xs = [c[0] for c in world]
    ys = [c[1] for c in world]
    zs = [c[2] for c in world]
    x0, x1, z0, z1 = min(xs) - 1, max(xs) + 1, min(zs) - 1, max(zs) + 1
    y0, y1 = min(ys), max(ys) + 2
    ground = y0 - 1

    def at(c):
        if c[1] <= ground:
            return {"top": 1.0, "climb": False, "hazard": False, "opaque": True,
                    "spawn_floor": True, "light": 0, "no_spawn": True}
        s = world.get(c)
        return None if s is None else info.info(s)

    def passable(c):
        i = at(c)
        return i is None or i["top"] is None

    def climbable(c):
        i = at(c)
        return i is not None and i["climb"]

    def standable(c):
        if not (passable(c) and passable((c[0], c[1] + 1, c[2]))):
            return None
        if climbable(c):
            return float(c[1])
        b = at((c[0], c[1] - 1, c[2]))
        if b is None or b["top"] is None:
            return None
        if b["hazard"] or b["top"] > 1.0:
            return None
        return c[1] - 1 + b["top"]

    feet: dict = {}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(y0, y1 + 1):
                f = standable((x, y, z))
                if f is not None:
                    feet[(x, y, z)] = f

    def moves(n):
        x, y, z = n
        f = feet[n]
        head = passable((x, y + 2, z))
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            for y2 in (y + 1, y):
                m = (nx, y2, nz)
                if m in feet:
                    rise = feet[m] - f
                    # a stair is two half steps: walked, never jumped
                    on_stair = (at((nx, y2 - 1, nz)) or {}).get("stair") and rise <= 1.0
                    if rise <= STEP_UP or on_stair or (rise <= JUMP_UP and head):
                        yield m
            # step off an edge: the body passes the neighbour at y and y+1, then
            # falls to the first floor below — at most SAFE_FALL blocks down
            if passable((nx, y, nz)) and passable((nx, y + 1, nz)):
                for y2 in range(y - 1, y - SAFE_FALL - 1, -1):
                    m = (nx, y2, nz)
                    if m in feet:
                        yield m
                        break
                    if not passable(m):
                        break
        if climbable(n) or climbable((x, y - 1, z)):
            for m in ((x, y + 1, z), (x, y - 1, z)):
                if m in feet:
                    yield m
        # dropping straight down a hole you stand over is the same fall
        for y2 in range(y - 1, y - SAFE_FALL - 1, -1):
            m = (x, y2, z)
            if m in feet and m != n:
                if f - feet[m] > 0.01:
                    yield m
                break

    edges = {n: list(moves(n)) for n in feet}
    # a Create elevator: one contact per served floor, all in one column, and
    # the cabin carries a player between any two of them
    lifts = collections.defaultdict(list)
    for c, s in world.items():
        if _name(s) == "create:elevator_contact":
            lifts[(c[0], c[2])].append(c)
    lift_count = 0
    for contacts in lifts.values():
        if len(contacts) < 2:
            continue
        stops = {(c[0] + dx, c[1] + dy, c[2] + dz) for c in contacts
                 for dx in range(-2, 3) for dz in range(-2, 3) for dy in range(-2, 2)}
        stops = [n for n in stops if n in feet]
        if len({n[1] for n in stops}) < 2:
            continue
        lift_count += 1
        for n in stops:
            edges[n].extend(m for m in stops if m != n)
    back = collections.defaultdict(list)
    for n, ms in edges.items():
        for m in ms:
            back[m].append(n)

    if entry is not None:
        e = tuple(int(v) for v in entry)
        starts = [e] if e in feet else []
    else:
        starts = [n for n in feet
                  if (n[0] in (x0, x1) or n[2] in (z0, z1)) and n[1] <= y0 + 1]

    def flood(seeds, graph):
        seen = set(seeds)
        todo = collections.deque(seeds)
        while todo:
            n = todo.popleft()
            for m in graph.get(n, ()):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        return seen

    reach = flood(starts, edges)
    leave = flood(starts, back)

    # covered: something with collision above the head, inside the box — the
    # difference between a sealed room and the open top of a wall
    roof: dict = {}
    for (x, y, z), s in world.items():
        i = info.info(s)
        if i["top"] is not None and y > roof.get((x, z), -10**9):
            roof[(x, z)] = y

    def covered(n):
        return roof.get((n[0], n[2]), -10**9) > n[1] + 1

    light = _light_map(world, info, (x0, y0, z0, x1, y1, z1))

    def spawnable(n):
        here = world.get(n)
        if here is not None and info.info(here)["no_spawn"]:
            return False
        b = at((n[0], n[1] - 1, n[2]))
        return b is not None and b["spawn_floor"] and n[1] - 1 > ground

    unreachable = {n for n in feet if n not in reach and covered(n)}
    # open-air spots out of reach are mostly roofs and wall tops — counted, not
    # listed, so a terrace with no stair is still visible in the numbers
    open_unreachable = sum(1 for n in feet if n not in reach and not covered(n))
    trapped = {n for n in reach if n not in leave}
    dark = {n for n in feet if covered(n) and light.get(n, 0) == 0 and spawnable(n)}

    def cell_row(c):
        row = {"x": c[0], "y": c[1], "z": c[2]}
        if anchor:
            row["world"] = [c[0] + anchor[0], c[1] + anchor[1], c[2] + anchor[2]]
        return row

    mine = set(design or ())

    def touches(comp):
        return sum(1 for n in comp for dy in (-1, 0, 1)
                   if (n[0], n[1] + dy, n[2]) in mine)

    def groups(nodes, kind):
        out = []
        for comp in _components(nodes):
            comp = sorted(comp)
            bx = [min(c[i] for c in comp) for i in range(3)] + \
                 [max(c[i] for c in comp) for i in range(3)]
            out.append({"kind": kind, "size": len(comp), "design_cells": touches(comp),
                        "first": cell_row(comp[0]),
                        "box": bx, "cells": [cell_row(c) for c in comp[:40]]})
        out.sort(key=lambda g: (g["design_cells"] == 0, -g["size"]))
        return out

    pockets = groups(unreachable, "unreachable") + groups(trapped, "trapped")
    dark_groups = groups(dark, "dark")
    def on_design(found):
        return sum(g["size"] for g in found if g["design_cells"])

    counts = {"nodes": len(feet), "entries": len(starts), "reachable": len(reach),
              "unreachable_design": on_design(g for g in pockets
                                              if g["kind"] == "unreachable"),
              "trapped_design": on_design(g for g in pockets
                                          if g["kind"] == "trapped"),
              "dark_design": on_design(dark_groups),
              "unreachable": len(unreachable),
              "unreachable_open": open_unreachable, "trapped": len(trapped),
              "dark": len(dark),
              "unreachable_pockets": sum(1 for p in pockets
                                         if p["kind"] == "unreachable"),
              "trapped_pockets": sum(1 for p in pockets if p["kind"] == "trapped"),
              "dark_patches": len(dark_groups), "lifts": lift_count,
              "light_sources": sum(1 for s in world.values()
                                   if info.info(s)["light"] > 0)}
    return {"assumptions": list(ASSUMPTIONS),
            "box": [x0, y0, z0, x1, y1, z1], "ground_y": ground,
            "entry": list(entry) if entry is not None else "ground ring",
            "counts": counts, "pockets": pockets, "dark": dark_groups,
            "assumed_light": dict(sorted(info.assumed_light.items())),
            "_nodes": {"reach": reach, "unreachable": unreachable,
                       "trapped": trapped, "dark": dark}}


def _light_map(world: dict, info: Blocks, box) -> dict:
    """-> {cell: block light} inside `box`: a flood from every source, one level
    lost per step, stopped by opaque blocks (the game's own propagation rule)."""
    x0, y0, z0, x1, y1, z1 = box
    level: dict = {}
    todo = collections.deque()
    for c, s in world.items():
        lv = info.info(s)["light"]
        if lv > 0:
            level[c] = lv
            todo.append(c)
    while todo:
        c = todo.popleft()
        lv = level[c] - 1
        if lv <= 0:
            continue
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            m = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if not (x0 <= m[0] <= x1 and y0 <= m[1] <= y1 and z0 <= m[2] <= z1):
                continue
            s = world.get(m)
            if s is not None and info.info(s)["opaque"]:
                continue
            if level.get(m, 0) < lv:
                level[m] = lv
                todo.append(m)
    return level


def _components(nodes: set):
    """Connected groups of node cells (face- or step-adjacent)."""
    left = set(nodes)
    while left:
        seed = left.pop()
        comp, todo = [seed], [seed]
        while todo:
            x, y, z = todo.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        if abs(dx) + abs(dz) > 1:
                            continue
                        m = (x + dx, y + dy, z + dz)
                        if m in left:
                            left.discard(m)
                            comp.append(m)
                            todo.append(m)
        yield comp


WALK_KINDS = ("unreachable", "trapped", "dark", "reachable", "other")


def floor_kinds(report: dict, world: dict) -> dict:
    """-> {cell: (kind, reason)} for `--paint walk`: each node's floor block
    painted by what the node is, every other cell `other`.

    Precedence unreachable > trapped > dark > reachable: a dark spot in a room no
    one can enter is first of all a room no one can enter.
    """
    nodes = report.get("_nodes") or {}
    out = {c: ("other", None) for c in world}
    order = (("reachable", "a player can walk here from the entrance"),
             ("dark", "covered, block light 0: a monster can spawn here"),
             ("trapped", "reachable, but there is no way back out"),
             ("unreachable", "covered floor no route from the entrance reaches"))
    for kind, reason in order:
        key = "reach" if kind == "reachable" else kind
        for n in nodes.get(key, ()):
            floor = (n[0], n[1] - 1, n[2])
            if floor in world:
                out[floor] = (kind, reason)
    return out


def public(report: dict) -> dict:
    """The report without its private node sets (what goes in render.json)."""
    return {k: v for k, v in report.items() if not k.startswith("_")}
