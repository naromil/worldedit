"""probe.py — seam probes: data checks and close-up renders at a QC plan's error-prone joints.

A whole-district render shows the massing and hides the mistakes: they live in the joints
where two pieces of the system meet, a few blocks across.  This module finds those joints
from the plan itself, checks the blocks there, and renders a small crop of each from a
seeded-random camera angle aimed from the open side, so every run looks at the joints from
somewhere new while staying reproducible (`seed` is recorded).

    p = plan()                      # a built qckit Plan
    r = p.probe(n=16)               # or probe.run(p, n=16, seed=...)
    # -> vision/out/probes/<name>/sheet.png (labelled contact sheet), probe_NN.png, probes.json

Seam classes (each one a place the templates have broken before):

    joint      the edge between two units on one exterior face (the facade piece may change
               across it: hoods, sills, balconies and the pier must meet cleanly)
    eave       the top of an exterior face: the last storey's piece under the roof cornice
    party      the plane between two different buildings: where the lower roof meets the
               taller wall, and the street end of the plane at walk level
    step       a building's own lower roof against its taller part (setback junction)
    roof+ / roof-   convex / concave corners of a roof region (eave, cornice, coping turns)
    door       a door and its threshold on the road
    corner     a building corner at a street junction (the corner post, lane 1 and the piers)
    foot       a thick column standing in the road
    crown      a thick column head under the roof
    span       the landing and the soffit of a span over a road
    anomaly    a spot one of the data checks flagged — always probed first

Data checks (also returned, printed by `report`):

    floating   a connected group of < 6 blocks touching nothing else (6-connectivity)
    face-hole  an exterior wall-plane position (a 1..7, y 1..7) left empty that is not a door
    roof-hole  a missing block in the 7x7 roof plane of a top unit
    cornice-end  a cornice / eave stair run that ends with nothing beside or behind it

The probes are for *looking*: Read the sheet and judge each tile; the checks catch only
what can be stated as a rule.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

try:
    from .blocks import DIRS, base
except ImportError:
    from blocks import DIRS, base

TREE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# elevation range (degrees) a class is looked at from; negative = from below
ELEV = {"joint": (-5, 35), "eave": (-20, 30), "party": (12, 55), "step": (18, 55), "roof+": (22, 62), "roof-": (25, 65),
        "door": (4, 30), "corner": (8, 40), "foot": (3, 28), "crown": (10, 45),
        "span": (-30, 35), "anomaly": (10, 50)}


# --- data checks ---------------------------------------------------------------------------

def checks(p):
    """-> [(kind, plan pos, text)] for the whole plan."""
    blk = p.blocks
    out = []
    # floating fragments
    seen = set()
    for start in blk:
        if start in seen:
            continue
        comp, todo = [start], [start]
        seen.add(start)
        while todo:
            x, y, z = todo.pop()
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                q = (x + d[0], y + d[1], z + d[2])
                if q in blk and q not in seen:
                    seen.add(q)
                    comp.append(q)
                    todo.append(q)
        if len(comp) < 6:
            names = sorted({base(blk[q]).split(":")[-1] for q in comp})
            cs = set(comp)
            edge = any((x + i, y + j, z + k) in blk and (x + i, y + j, z + k) not in cs
                       for (x, y, z) in comp for i in (-1, 0, 1) for j in (-1, 0, 1)
                       for k in (-1, 0, 1) if abs(i) + abs(j) + abs(k) == 2)
            if edge:   # a hip apex on a hollow roof shell, or a diagonal-only quoin: look
                out.append(("edge-only", comp[0], f"{len(comp)} block(s) held only by an "
                                                  f"edge: {', '.join(names)}"))
            else:
                out.append(("floating", comp[0], f"{len(comp)} block(s) touching nothing: "
                                                 f"{', '.join(names)}"))
    faceset = set()                # every exterior wall-plane position (pieces put stairs there)
    for ch, b in p.made.items():
        door_cells = set()
        for (u, side) in b.doors:
            for a in (3, 4, 5):
                for y in (1, 2, 3):
                    door_cells.add(b.face(u, side, a, y))
        for u in b.units:
            for side in DIRS:
                if b.face_kind(u, side) == "inner":
                    continue
                for a in range(1, 8):
                    for y in range(1, 8):
                        q = b.face(u, side, a, y)
                        faceset.add(q)
                        if q not in blk and q not in door_cells:
                            out.append(("face-hole", q, f"{b.name} unit {u} {side} face a{a} "
                                                        f"y{y} is empty"))
            if (u[0], u[1] + 1, u[2]) not in b.units and b.t["roof"] != "none":
                for x in range(1, 8):
                    for z in range(1, 8):
                        q = b.L(u, x, 8, z)
                        if q not in blk:
                            out.append(("roof-hole", q, f"{b.name} unit {u} roof plane "
                                                        f"({x},{z}) is empty"))
    # cornice / eave stair runs ending in air
    bcols = set().union(*(b.cols for b in p.made.values())) if p.made else set()
    axis_of = {"north": (1, 0), "south": (1, 0), "east": (0, 1), "west": (0, 1)}
    back = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
    for (x, y, z), s in blk.items():
        if "_stairs[" not in s or "half=top" not in s or "shape=straight" not in s:
            continue
        if (x, z) in bcols or p.owner.get((x, y, z)) == "road" or (x, y, z) in faceset:
            continue                   # an arch shoulder in the wall plane is no cornice
        fac = s.split("facing=")[1].split(",")[0]
        ax, az = axis_of[fac]
        bx, bz = back[fac]
        for sgn in (1, -1):
            n = (x + sgn * ax, y, z + sgn * az)
            if n in blk:
                continue
            behind = (n[0] + bx, y, n[2] + bz)
            if behind not in blk and (n[0], y - 1, n[2]) not in blk:
                out.append(("cornice-end", (x, y, z), f"{base(s).split(':')[-1]} run ends in "
                                                      f"air toward {n}"))
    return out


# --- seam sites ----------------------------------------------------------------------------

def _dir_of(side):
    return DIRS[side]


def sites(p):
    """-> [(kind, plan pos (x, y, z), [(dx, dz) open directions], text)]."""
    S = []
    grid = p.grid

    def cell_kind(c):
        ch = grid.get(c)
        if ch in p.roads:
            return "road"
        if ch in p.buildings:
            return "building:" + ch
        return None

    for ch, b in p.made.items():
        h = lambda c: p.buildings[ch]["storeys"].get(c, 0)    # noqa: E731
        done = set()
        for u in sorted(b.units):
            cx, s, cz = u
            for side, (dx, dz) in DIRS.items():
                c2 = (cx + dx, cz + dz)
                k2 = cell_kind(c2)
                # party plane with another building
                if k2 and k2.startswith("building:") and k2[9:] != ch:
                    key = tuple(sorted(((cx, cz), c2)))
                    if key in done:
                        continue
                    done.add(key)
                    other = p.buildings[k2[9:]]["storeys"].get(c2, 0)
                    mine = h((cx, cz))
                    y = 8 * min(mine, other)
                    # the plane's ends: which end is open to a road / void?
                    ax = (0, 1) if dx else (1, 0)
                    for e in (0, 8):
                        X = cx * 8 + (8 if dx > 0 else 0) if dx else cx * 8 + e
                        Z = cz * 8 + (8 if dz > 0 else 0) if dz else cz * 8 + e
                        sgn = 1 if e == 8 else -1
                        beyond = [(cx + sgn * ax[0], cz + sgn * ax[1]),
                                  (c2[0] + sgn * ax[0], c2[1] + sgn * ax[1])]
                        if all(cell_kind(c) and cell_kind(c).startswith("building")
                               for c in beyond):
                            continue
                        od = [(sgn * ax[0], sgn * ax[1])]
                        S.append(("party", (X, y + 1, Z), od,
                                  f"{b.name} | {p.buildings[k2[9:]]['label']} roofline "
                                  f"({mine} vs {other} storeys)"))
                        S.append(("party", (X, 2, Z), od,
                                  f"{b.name} | {p.buildings[k2[9:]]['label']} street end"))
                # own setback
                if b.face_kind(u, side) == "roof" and (u, side) not in done:
                    done.add((u, side))
                    lower = h(c2)
                    if lower and lower == s:
                        x, yy, z = b.face(u, side, 4, 0)
                        S.append(("step", (x + dx, yy + 1, z + dz), [(dx, dz)],
                                  f"{b.name} setback over {c2} at storey {s}"))
        # unit / unit joints on one exterior face (the piece may change across them), and
        # the eave over the middle of each top face
        for u in sorted(b.units):
            for side, (dx, dz) in DIRS.items():
                k = b.face_kind(u, side)
                if k in ("inner", "blind"):
                    continue
                ax, az = (1, 0) if side in ("N", "S") else (0, 1)
                v = (u[0] + ax, u[1], u[2] + az)
                if v in b.units and b.face_kind(v, side) == k:
                    f1 = b.facade_name(u, side, k) if hasattr(b, "facade_name") else ""
                    f2 = b.facade_name(v, side, k) if hasattr(b, "facade_name") else ""
                    x, y, z = b.face(u, side, 8, 4)
                    S.append(("joint", (x + dx, y, z + dz), [(dx, dz)],
                              f"{b.name} {side} face joint {f1}|{f2} storey {u[1]}"))
                if (u[0], u[1] + 1, u[2]) not in b.units:
                    x, y, z = b.face(u, side, 4, 7)
                    S.append(("eave", (x + dx, y, z + dz), [(dx, dz)],
                              f"{b.name} {side} eave over storey {u[1]}"))
        # roof corners: count top-region cells round each vertex
        tops = {}
        for (cx, s, cz) in b.units:
            if (cx, s + 1, cz) not in b.units:
                tops.setdefault(s, set()).add((cx, cz))
        for s, cells in tops.items():
            verts = {(cx + i, cz + k) for (cx, cz) in cells for i in (0, 1) for k in (0, 1)}
            for (vx, vz) in verts:
                around = [(vx - 1 + i, vz - 1 + k) for i in (0, 1) for k in (0, 1)]
                mine = [c for c in around if c in cells]
                taller = [c for c in around if c not in cells and h(c) > s + 1]
                free = [c for c in around if c not in cells and c not in [t for t in taller]]
                if len(mine) == 1 and not taller:
                    kind = "roof+"
                elif len(mine) == 3 and not taller:
                    kind = "roof-"
                else:
                    continue
                od = [((c[0] - vx) * 2 + 1, (c[1] - vz) * 2 + 1) for c in free]
                od = [(max(-1, min(1, a)), max(-1, min(1, c))) for a, c in od]
                S.append((kind, (vx * 8, 8 * (s + 1) + 1, vz * 8), od,
                          f"{b.name} {'convex' if kind == 'roof+' else 'concave'} roof corner, "
                          f"storey {s + 1}"))
        for (u, side) in b.doors:
            S.append(("door", b.out(u, side, 4, 1), [_dir_of(side)], f"{b.name} door {side}"))
        for (x, z, y0, y1, kind, (ox, oz), depth) in getattr(b, "thick_runs", ()):
            if y0 == 0 and (x, z) in p.area and depth == 2:
                S.append(("foot", (x, 1, z), [(ox, oz)], f"{b.name} thick column foot in road"))
        for (x, z, y1) in sorted(b.crowned):
            S.append(("crown", (x, y1 + 2, z), [(0, 0)], f"{b.name} column crown"))
        for c, lo in b.base.items():
            cx, cz = c
            for side, (dx, dz) in DIRS.items():
                if (cx + dx, cz + dz) in b.cells and not b.base.get((cx + dx, cz + dz)):
                    x, y, z = cx * 8 + 4 + dx * 4, lo * 8, cz * 8 + 4 + dz * 4
                    perp = (dz, dx)
                    S.append(("span", (x, y, z), [perp, (-perp[0], -perp[1])],
                              f"{b.name} span landing {c} {side}"))
    # building corners at street junctions
    rc = set(p.road_cells)
    for (cx, cz) in rc:
        for i in (0, 1):
            for k in (0, 1):
                vx, vz = cx + i, cz + k
                around = [(vx - 1 + a, vz - 1 + c) for a in (0, 1) for c in (0, 1)]
                roads = [c for c in around if c in rc]
                blds = [c for c in around if (cell_kind(c) or "").startswith("building")]
                if len(roads) == 3 and len(blds) == 1:
                    od = [((c[0] - vx) * 2 + 1, (c[1] - vz) * 2 + 1) for c in roads]
                    S.append(("corner", (vx * 8, 1, vz * 8), od,
                              f"{p.grid[blds[0]]} corner at a street junction"))
    # dedupe on position
    uniq, seenp = [], set()
    for s in S:
        if s[1] not in seenp:
            seenp.add(s[1])
            uniq.append(s)
    return uniq


def pick(S, anomalies, n, rng):
    """Anomalies first (nearby ones merged), then round-robin over the classes, so every
    class present gets looked at before any is looked at twice."""
    chosen = []
    for (kind, pos, text) in anomalies:
        if len(chosen) >= max(1, n // 2):
            break
        if any(max(abs(pos[i] - c[1][i]) for i in range(3)) <= 4 for c in chosen):
            continue
        chosen.append(("anomaly", pos, [(0, 0)], f"{kind}: {text}"))
    by = {}
    for s in S:
        by.setdefault(s[0], []).append(s)
    for v in by.values():
        rng.shuffle(v)
    rank = ("roof-", "party", "joint", "step", "eave", "corner", "span", "roof+", "door",
            "foot", "crown")
    order = sorted(by, key=lambda k: rank.index(k) if k in rank else 99)
    while len(chosen) < n and any(by.values()):
        for k in order:
            if by[k] and len(chosen) < n:
                chosen.append(by[k].pop())
    return chosen


def camera(site, rng, dist=(11.0, 15.0)):
    kind, pos, dirs, _ = site
    dx, dz = rng.choice(dirs) if dirs else (0, 0)
    if (dx, dz) == (0, 0):
        az0 = rng.uniform(0, 360)
        spread = 0
    else:
        az0 = math.degrees(math.atan2(dz, dx))
        spread = 55
    az = az0 + rng.uniform(-spread, spread)
    lo, hi = ELEV.get(kind, (10, 50))
    el = rng.uniform(lo, hi)
    d = rng.uniform(*dist)
    look = (pos[0] + 0.5, pos[1] + 0.5, pos[2] + 0.5)
    eye = (look[0] + d * math.cos(math.radians(el)) * math.cos(math.radians(az)),
           look[1] + d * math.sin(math.radians(el)),
           look[2] + d * math.cos(math.radians(el)) * math.sin(math.radians(az)))
    return eye, look, round(az % 360), round(el)


def occluders(eye, look, blk, skip=1.6):
    """Blocks the sight line eye -> look passes through, ignoring the last `skip` blocks
    (the seam itself) — counted on the cropped blocks, which are all the render draws."""
    d = [l - e for e, l in zip(eye, look)]
    n = math.sqrt(sum(v * v for v in d))
    hit, k = set(), 0.0
    while k < n - skip:
        q = tuple(math.floor(e + v * k / n) for e, v in zip(eye, d))
        if q in blk:
            hit.add(q)
        k += 0.4
    return len(hit)


def clear_camera(site, rng, blk, tries=24):
    """Random cameras from the site's open side until one sees the seam unobstructed (the
    least obstructed of `tries` otherwise; anomalies and `at` probes with no known open
    side search all round).  -> eye, look, az, el, occluders"""
    best = None
    for _ in range(tries):
        cam = camera(site, rng)
        h = occluders(cam[0], cam[1], blk)
        if best is None or h < best[-1]:
            best = cam + (h,)
        if h == 0:
            break
    return best


# --- rendering -----------------------------------------------------------------------------

def run(p, n=12, seed=None, radius=6, out_dir=None, ppb=26, tile=360, render=True,
        kinds=None, at=None):
    """Probe plan `p`: checks + n close-ups.  -> dict (also written as probes.json)."""
    from .plan import RENDER_SUB
    seed = int(time.time() * 1000) % 1_000_000 if seed is None else seed
    rng = random.Random(seed)
    found = checks(p)
    S = sites(p)
    if kinds:                      # look at chosen classes only (anomalies still come first)
        S = [x for x in S if x[0] in kinds]
    chosen = pick(S, [(k, q, t) for (k, q, t) in found], n, rng)
    # at=[(plan pos, [(dx, dz) open directions], text)]: aim probes at chosen spots too
    chosen = [("at", tuple(q), list(d) or [(0, 0)], t) for (q, d, t) in (at or [])] + chosen
    ELEV.setdefault("at", (10, 55))
    out_dir = out_dir or os.path.join(TREE, "vision", "out", "probes", p.name)
    os.makedirs(out_dir, exist_ok=True)
    rec = dict(name=p.name, seed=seed, origin=p.origin, sites=len(S),
               classes=sorted({s[0] for s in S}),
               checks=[dict(kind=k, pos=list(p.world(q)), text=t) for (k, q, t) in found],
               probes=[])
    if render:
        sys.path.insert(0, os.path.join(TREE, "vision"))
        import raster
        import scene
        from PIL import Image, ImageDraw
        stack = scene.default_stack()
        tiles = []
        for i, site in enumerate(chosen):
            kind, pos, dirs, text = site
            blk = {q: RENDER_SUB.get(s, s) for q, s in p.blocks.items()
                   if abs(q[0] - pos[0]) <= radius and abs(q[2] - pos[2]) <= radius
                   and -radius + 1 <= q[1] - pos[1] <= radius}
            eye, look, az, el, hidden = clear_camera(site, rng, blk)
            label = f"#{i:02d} {kind}  {text}"
            wpos = p.world(pos)
            entry = dict(i=i, kind=kind, text=text, plan=list(pos), world=list(wpos),
                         az=az, el=el, blocks=len(blk), occluders=hidden)
            if not blk:
                entry["empty"] = True
                rec["probes"].append(entry)
                continue
            sc = scene.Scene(blk, stack)
            cam = raster.PerspectiveCamera(eye, look, fov=50, px_per_block=ppb)
            img, _meta = raster.render(sc, cam, edges=True)
            path = os.path.join(out_dir, f"probe_{i:02d}.png")
            img.save(path)
            entry["png"] = path
            rec["probes"].append(entry)
            t = Image.new("RGB", (tile, tile + 34), (24, 24, 28))
            im = img.convert("RGB")
            im.thumbnail((tile, tile))
            t.paste(im, ((tile - im.width) // 2, (tile - im.height) // 2))
            d = ImageDraw.Draw(t)
            d.text((4, tile + 2), label[:58], fill=(235, 235, 235))
            d.text((4, tile + 17), f"world {wpos}  az {az} el {el}"[:58], fill=(170, 170, 170))
            tiles.append(t)
        if tiles:
            cols = min(4, len(tiles))
            rows = (len(tiles) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * (tile + 4), rows * (tile + 38)), (10, 10, 12))
            for i, t in enumerate(tiles):
                sheet.paste(t, ((i % cols) * (tile + 4), (i // cols) * (tile + 38)))
            rec["sheet"] = os.path.join(out_dir, "sheet.png")
            sheet.save(rec["sheet"])
    with open(os.path.join(out_dir, "probes.json"), "w") as f:
        json.dump(rec, f, indent=1)
    return rec


def report(rec):
    from collections import Counter
    c = Counter(x["kind"] for x in rec["checks"])
    print(f"probe {rec['name']}: seed {rec['seed']}, {rec['sites']} seam sites "
          f"({', '.join(rec['classes'])}), {len(rec['probes'])} probed")
    print("  checks:", dict(c) if c else "clean")
    for x in rec["checks"][:12]:
        print(f"   ! {x['kind']:<12} world {tuple(x['pos'])}  {x['text']}")
    for x in rec["probes"]:
        print(f"   #{x['i']:02d} {x['kind']:<8} world {tuple(x['world'])} az {x['az']:>3} "
              f"el {x['el']:>3}  {x['text']}")
    if rec.get("sheet"):
        print("  sheet:", rec["sheet"], " <- Read it and judge every tile")
    return rec
