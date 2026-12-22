"""qcshapes.py — the puzzle order (`--order shapes`): a build raised as more than 15 geometric shapes.

From the essay "The Narrative of Building Order" (vault, Quarterchunk/Directions; rewritten
2026-12-06: "more than 15" shapes, the largest at most 20%): the
layer-by-layer middle of a Short is where viewers are lost, and the variety has to come from the
build itself, so the build is "reordered quite arbitrarily but yet still orderly to some extent":

  1. partition: each structure (qcsemantic's groups) is one shape, a large one is cut into
     several, at least `n_shapes` in all where the build is big enough, none over `max_share` of
     the build's units. A cut is a
     template over the structure's own bounding box, with no fixed dimensions: stripes, a grid,
     toothed stripes (lock and key), L-shells from a corner, a core with rings, diagonal bands.
     A piece left in bits is merged into the piece it touches most;
  2. the shapes go up one after another, the one farthest from where the camera is at that
     moment first (a shape filled in behind finished ones would be hidden), each in its own
     orderly local process, never the same one twice running: storeys snaked, full columns
     swept, storeys spiralled, a rising terrace wave, rings out from the centre, rings in from
     the edges;
  3. randomness: a unit on a shape's boundary is sometimes given to the neighbouring shape (and
     placed in that shape's order), and units are often swapped with one up to 5 steps later
     (only where the one going later is no farther from the camera and no lower). Batch 8's
     `SWAPS["capped"]` (essay: "randomly swap two units within 4 steps, and maximum 2 between
     two shapes"): reach 4, chance 0.3, at most 2 swaps between any pair of shapes;
  4. physics: no unit is ever disconnected from the ground. A last pass over the whole order holds
     back any unit that touches nothing placed yet (and is not standing on the ground), or whose
     cell below is not built yet, until it may stand, and counts how many it held.

qcshorts tries a few seeds of the build's name (`--shapes-tries`) and keeps the order with the
fewest placements hidden from its camera.

Everything else is qcsemantic's: bridges go up once both ends stand, roads/canals/gardens are
woven in just before the first unit they touch, labels and sound follow the tags. The seed is the
build's name, so a build always gets the same puzzle. A script's BUILD_ORDER is semantic's story
and is not used here.
"""
from __future__ import annotations

import collections
import math
import random
import zlib

import qcsemantic
import qcsplit

TEMPLATES = ("stripes", "grid", "teeth", "shells", "rings", "diagonal")
REPEATS = ("tetris", "chessboard", "boxes")     # batch 8 (#123), behind --cuts: copies of one shape
CUTS = {"six": TEMPLATES, "nine": TEMPLATES + REPEATS, "tetris": ("tetris",),
        "chessboard": ("chessboard",), "boxes": ("boxes",)}
TETROMINOES = {"I": ((0, 0), (1, 0), (2, 0), (3, 0)), "O": ((0, 0), (1, 0), (0, 1), (1, 1)),
               "T": ((0, 0), (1, 0), (2, 0), (1, 1)), "L": ((0, 0), (0, 1), (0, 2), (1, 2)),
               "S": ((1, 0), (2, 0), (0, 1), (1, 1))}
PROCESSES = ("storeys", "columns", "spiral", "wave", "centre_out", "edges_in")
N6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def _nbrs(c):
    return [(c[0] + d[0], c[1] + d[1], c[2] + d[2]) for d in N6]


# -- 1. partition -----------------------------------------------------------------------------

def _cut(cells, key, k):
    """Cells into k runs of `key` with about equal counts; equal keys stay together."""
    cells = sorted(cells, key=lambda c: (key(c), c))
    n = len(cells)
    by = collections.defaultdict(list)
    for c in cells:
        by[key(c)].append(c)
    out = [[] for _ in range(k)]
    before = 0
    for v in sorted(by):
        m = len(by[v])
        out[min(k - 1, int((before + m / 2) * k / n))] += by[v]
        before += m
    return [p for p in out if p]


def _box(cells):
    xs = [c[0] for c in cells]
    zs = [c[2] for c in cells]
    return min(xs), max(xs), min(zs), max(zs)


def _template_cut(cells, template, k, rng):
    """-> pieces (lists of cells) of one structure, cut by a template over its plan box."""
    x0, x1, z0, z1 = _box(cells)
    sx, sz = max(1, x1 - x0), max(1, z1 - z0)
    long_ax = 0 if sx >= sz else 2
    short_ax = 2 - long_ax
    if len({(c[0], c[2]) for c in cells}) < 2 * k:      # a tower: too slim to cut in plan
        return _cut(cells, lambda c: c[1], k)
    if template == "stripes":
        return _cut(cells, lambda c: c[long_ax], k)
    if template == "grid":
        a = max(1, min(k, round(math.sqrt(k * (sx if long_ax == 0 else sz) /
                                          (sz if long_ax == 0 else sx)))))
        b = max(1, round(k / a))
        return [p for band in _cut(cells, lambda c: c[long_ax], a)
                for p in _cut(band, lambda c: c[short_ax], b)]
    if template == "teeth":                       # stripes whose borders interlock
        span = sx if long_ax == 0 else sz
        amp = max(1, round(span / (2 * k)))
        w = rng.choice((1, 2))
        return _cut(cells, lambda c: c[long_ax] + amp * ((c[short_ax] // w) % 2), k)
    if template == "shells":                      # L-shells growing out of one corner
        cx = x0 if rng.random() < 0.5 else x1
        cz = z0 if rng.random() < 0.5 else z1
        return _cut(cells, lambda c: round(4 * max(abs(c[0] - cx) / sx, abs(c[2] - cz) / sz), 3), k)
    if template == "rings":                       # a core and rings around it
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        return _cut(cells, lambda c: round(max(abs(c[0] - mx) / sx, abs(c[2] - mz) / sz), 3), k)
    if template == "diagonal":
        s = rng.choice((1, -1))
        return _cut(cells, lambda c: round((c[0] - x0) / sx + s * (c[2] - z0) / sz, 3), k)
    raise ValueError(f"unknown template {template!r}")


def _extent(cells):
    xs, ys, zs = zip(*cells)
    return min(xs), min(ys), min(zs), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, max(zs) - min(zs) + 1


def _orients(shape):
    """Every rotation and mirror image of a tetromino, as offsets from its first cell in (z, x)."""
    out = set()
    cells = list(shape)
    for mirror in (False, True):
        cs = [(-x, z) for x, z in cells] if mirror else cells
        for _ in range(4):
            cs = [(-z, x) for x, z in cs]
            first = min(cs, key=lambda c: (c[1], c[0]))
            out.add(tuple(sorted((x - first[0], z - first[1]) for x, z in cs)))
    return sorted(out)


def _tile(minos, kinds, rng, budget=1000, restarts=10):
    """Cover a set of plan squares with tetrominoes of the given kinds (short randomized
    searches, the fewest squares left over). -> ({square: tile}, {tile: kind}, squares left)."""
    order = sorted(minos, key=lambda c: (c[1], c[0]))
    options = [(k, o) for k in kinds for o in _orients(TETROMINOES[k])]
    best = [None, None, len(order) + 1]
    for _ in range(restarts):
        if _tile_search(order, set(minos), options, rng, budget, best):
            break
    return _tile_finish(best)


def _tile_search(order, minos, options, rng, budget, best):
    assign, kind_of = {}, {}
    nodes = 0

    def dfs(i, left):
        nonlocal nodes
        while i < len(order) and order[i] in assign:
            i += 1
        if left >= best[2]:
            return False
        if i == len(order):
            best[:] = [dict(assign), dict(kind_of), left]
            return left == 0
        nodes += 1
        if nodes > budget:
            return False
        m = order[i]
        opts = options[:]
        rng.shuffle(opts)
        for k, offs in opts:
            cs = [(m[0] + dx, m[1] + dz) for dx, dz in offs]
            if all(c in minos and c not in assign for c in cs):
                t = len(kind_of)
                kind_of[t] = k
                for c in cs:
                    assign[c] = t
                if dfs(i + 1, left):
                    return True
                for c in cs:
                    del assign[c]
                del kind_of[t]
        assign[m] = None
        done = dfs(i + 1, left + 1)
        del assign[m]
        return done

    return dfs(0, 0)


def _tile_finish(best):
    tiles, kinds_of, left = best
    if tiles is None:
        return {}, {}, left
    loose = [c for c, t in tiles.items() if t is None]
    for _ in range(len(loose)):                   # a square left over joins the tile it touches most
        for c in list(loose):
            votes = collections.Counter(tiles[(c[0] + dx, c[1] + dz)]
                                        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                                        if tiles.get((c[0] + dx, c[1] + dz)) is not None)
            if votes:
                tiles[c] = votes.most_common(1)[0][0]
                loose.remove(c)
    for c in loose:                               # an island of leftovers: a tile of its own
        tiles[c] = len(kinds_of)
        kinds_of[len(kinds_of)] = "?"
    return tiles, kinds_of, left


def _repeat_cut(cells, template, k, cap, rng, tall=False):
    """tall (the spread order): copies as high as the cap allows, so a copy rises from the ground
    as a shape of its own and is not a layer on the last one.
    -> (pieces, metas) of one structure cut into copies of one shape, or None when the
    structure does not take the cut. Each meta: the copy's class (its tetromino, its colour on
    the chessboard, 'box'), tier (a band of storeys, bottom first), phase (chessboard: dark
    squares 0 then light 1) and its plan position on the cut's grid (rows of crates)."""
    x0, y0, z0, X, Y, Z = _extent(cells)
    best = None

    def tiers(plan):                              # storeys per copy of `plan` cells
        if not tall:
            return range(1, Y + 1)
        return sorted({math.ceil(Y / n) for n in range(1, Y + 1) if math.ceil(Y / n) * plan <= cap})
    if template == "tetris":
        kinds = ["L"] + rng.sample(sorted(set(TETROMINOES) - {"L"}), rng.choice((1, 2)))   # L tiles 2x4
        for f in (1, 2, 3):
            minos = {((x - x0) // f, (z - z0) // f) for x, _, z in cells}
            if len(minos) < 8:
                continue
            tiles, kind_of, left = _tile(minos, kinds, rng)
            if not tiles or left > 0.25 * len(minos):
                continue
            for t in tiers(4 * f * f):
                key = lambda c, f=f, t=t, tiles=tiles: (tiles[((c[0] - x0) // f, (c[2] - z0) // f)],
                                                        (c[1] - y0) // t)
                cand = (key, 4 * f * f * t, dict(f=f, t=t, kind_of=kind_of, left=left / len(minos),
                                                 layers=math.ceil(Y / t) - 1 if tall else 0))
                best = _better(best, cand, cells, k, cap, (f, f, f if tall else t))
    else:
        for a in range(1, (X if template == "boxes" else max(X, Z)) + 1):
            for b in (range(1, Z + 1) if template == "boxes" else (a,)):
                for t in tiers(a * b):
                    key = lambda c, a=a, b=b, t=t: ((c[0] - x0) // a, (c[2] - z0) // b, (c[1] - y0) // t)
                    best = _better(best, (key, a * b * t, dict(a=a, b=b, t=t, layers=math.ceil(Y / t) - 1 if tall else 0)), cells, k, cap,
                                   (a, b, min(a, b) if tall else t))
    if best is None:
        return None
    key, groups = best[1], best[2]
    info = best[3]
    if template == "chessboard" and len({(g[0] + g[1]) % 2 for g in groups}) < 2:
        return None
    pieces, metas = [], []
    for g in sorted(groups, key=lambda g: (g[-1], g)):
        if template == "tetris":
            cls, tier, phase, at = info["kind_of"][g[0]], g[1], 0, None
        elif template == "chessboard":
            cls, tier, phase, at = "dark" if (g[0] + g[1]) % 2 == 0 else "light", g[2], (g[0] + g[1]) % 2, (g[0], g[1])
        else:
            cls, tier, phase, at = "box", g[2], 0, (g[0], g[1])
        pieces.append(sorted(groups[g]))
        metas.append(dict(cut=template, cls=cls, tier=tier, phase=phase, at=at))
    return _mend_repeat(pieces, metas)


def _better(best, cand, cells, k, cap, dims):
    """Keep the copy size whose count is nearest the quota, copies mostly whole, no copy over
    the cap or under 3 units, and copies not too long and thin."""
    key, vol, info = cand
    if vol < 3 or vol > cap:
        return best
    groups = collections.defaultdict(list)
    for c in cells:
        groups[key(c)].append(c)
    n = sum(1 for g in groups.values() if len(g) >= 3)      # crumbs will join a neighbour
    if n < 2:
        return best
    whole = sum(1 for g in groups.values() if len(g) == vol) / n
    crumbs = sum(1 for g in groups.values() if len(g) < 3) / len(groups)
    aspect = max(dims) / min(dims)
    short = 100 + (k - n) / k if n < k else (n - k) / k     # under the quota breaks "more than 15"
    score = short + (1 - whole) + 2 * crumbs + 0.15 * aspect + info.get("left", 0.0) + 0.5 * info.get("layers", 0)
    if best is None or score < best[0] - 1e-9:
        return (score, key, dict(groups), info)
    return best


def _mend_repeat(pieces, metas):
    """A copy cut in two by the structure's outline becomes two copies; a bit under 3 units
    joins the copy it touches most."""
    out, out_m = [], []
    for p, m in zip(pieces, metas):
        for comp in sorted(qcsplit._components(p), key=lambda c: (-len(c), min(c))):
            out.append(sorted(comp))
            out_m.append(m)
    while True:
        label = {c: n for n, p in enumerate(out) for c in p}
        small = [n for n, p in enumerate(out) if len(p) < 3]
        if not small:
            return out, out_m
        n = small[0]
        votes = collections.Counter(label[m] for c in out[n] for m in _nbrs(c) if m in label and label[m] != n)
        if not votes:
            return out, out_m
        to = votes.most_common(1)[0][0]
        out[to] = sorted(out[to] + out[n])
        del out[n], out_m[n]


def suite_order(pieces, metas, v):
    """The copies of one repeat cut in build order, as the cut says: tetris pieces one after
    another, far first; chessboard dark squares, then light; boxes in rows like crates. Lower
    tiers first in every cut. -> indices into pieces. The order asks again after each copy, with
    the camera's direction at that moment, so far-first holds while the orbit turns."""
    depth_axis = 0 if abs(v[0]) >= abs(v[1]) else 2
    sign = v[0] if depth_axis == 0 else v[1]

    def key(n):
        m, p = metas[n], pieces[n]
        cx, cz = _centre(p)
        depth = cx * v[0] + cz * v[1]                 # small: far from the camera
        if m["cut"] == "boxes":
            at = m["at"]
            row, run = (at[0], at[1]) if depth_axis == 0 else (at[1], at[0])
            return (m["tier"], sign * row, run, n)
        return (m["tier"], m["phase"], round(depth, 3), n)
    return sorted(range(len(pieces)), key=key)


def _mend(pieces, cap):
    """Merge stray bits of a piece into the piece they touch most, fold in crumbs (< 3 units)
    and cut any piece over `cap` units in two along its long side, until none needs it."""
    label = {c: n for n, p in enumerate(pieces) for c in p}

    def contacts(bit, own):
        votes = collections.Counter(label[n] for c in bit for n in _nbrs(c)
                                    if n in label and label[n] != own)
        return votes.most_common(1)[0][0] if votes else None

    for n in range(len(pieces)):
        comps = sorted(qcsplit._components([c for c in label if label[c] == n]), key=len, reverse=True)
        for bit in comps[1:]:
            to = contacts(bit, n)
            for c in bit:
                label[c] = to if to is not None else n
    for n in range(len(pieces)):
        bit = [c for c in label if label[c] == n]
        if 0 < len(bit) < 3:
            to = contacts(bit, n)
            if to is not None:
                for c in bit:
                    label[c] = to
    out = collections.defaultdict(list)
    for c, n in label.items():
        out[n].append(c)
    pieces = [sorted(p) for p in out.values() if p]
    while True:
        big = [p for p in pieces if len(p) > cap]
        if not big:
            return pieces
        p = big[0]
        pieces.remove(p)
        x0, x1, z0, z1 = _box(p)
        ax = 0 if x1 - x0 >= z1 - z0 else 2
        halves = _cut(p, (lambda c: c[ax]) if (x1 - x0 or z1 - z0) else (lambda c: c[1]), 2)
        if len(halves) < 2:                       # one column of equal keys: cut by height
            halves = _cut(p, lambda c: c[1], 2)
        if len(halves) < 2:
            pieces.append(p)
            return pieces
        pieces += halves


def partition(groups, rng, n_shapes=16, max_share=0.20, templates=TEMPLATES, metas=None, tall=False):
    """groups: {structure: cells} -> (pieces, templates used). At least n_shapes pieces in all,
    each structure cut in proportion to its size, none over max_share of every unit.
    templates: the cuts a structure may get (CUTS); a repeat cut (REPEATS) that does not fit a
    structure falls back to one of the six. metas: a list that gets, per piece, None or the
    repeat cut's meta (with `suite`, one number per structure cut that way)."""
    metas = [] if metas is None else metas
    total = sum(len(cs) for cs in groups.values()) or 1
    cap = max(3, int(max_share * total))
    names = sorted(groups, key=lambda g: (-len(groups[g]), str(g)))
    quota = {g: n_shapes * len(groups[g]) / total for g in names}
    most = {g: max(1, len(groups[g]) // 3) for g in names}          # a piece is >= 3 units
    ks = {g: min(most[g], max(1, int(quota[g]), math.ceil(len(groups[g]) / cap))) for g in names}
    for g in sorted(names, key=lambda g: (int(quota[g]) - quota[g], str(g))):     # largest remainder
        if sum(ks.values()) >= n_shapes:
            break
        if ks[g] < most[g]:
            ks[g] += 1
    pieces, used = [], []
    prev = None
    for g in names:
        cells = sorted(groups[g])
        k = ks[g]
        if k == 1:
            parts = [cells]
        else:
            choice = [t for t in templates if t != prev and (t != "grid" or k >= 4)]
            prev = rng.choice(choice or [t for t in templates if t != "grid" or k >= 4] or ["stripes"])
            used.append(prev)
            if prev in REPEATS:
                rep = _repeat_cut(cells, prev, k, cap, rng, tall)
                if rep is not None:
                    suite = len({m["suite"] for m in metas if m})
                    pieces += [(g, p) for p in rep[0]]
                    metas += [dict(m, suite=suite) for m in rep[1]]
                    continue
                prev = rng.choice([t for t in TEMPLATES if t != "grid" or k >= 4])
                used[-1] = f"{used[-1]} (no fit: {prev})"
            parts = _template_cut(cells, prev, k, rng)
        parts = _mend(parts, cap)
        while len(parts) < k:                     # ties ran bins together: halve the largest
            p = max(parts, key=len)
            x0, x1, z0, z1 = _box(p)
            ax = 0 if x1 - x0 >= z1 - z0 else 2
            halves = _cut(p, lambda c: c[ax], 2) if x1 - x0 or z1 - z0 else []
            if len(halves) < 2 or min(map(len, halves)) < 3:
                break
            parts.remove(p)
            parts += _mend(halves, cap)
        pieces += [(g, p) for p in parts]
        metas += [None] * len(parts)
    return pieces, used


def _stays_whole(c, own, label):
    """True when piece `own` stays in one part without unit c (its units 6-connected)."""
    near = [n for n in _nbrs(c) if label.get(n) == own]
    if len(near) <= 1:
        return True
    seen, todo = {near[0]}, [near[0]]
    while todo:
        for n in _nbrs(todo.pop()):
            if n != c and n not in seen and label.get(n) == own:
                seen.add(n)
                todo.append(n)
    return all(n in seen for n in near)


def jitter(pieces, rng, share=0.08, cap=None, fixed=(), whole=False):
    """Give about `share` of the units on a piece's boundary to a neighbouring piece, never to
    one that already has `cap` units (so jitter keeps the largest-share limit). Pieces numbered
    in `fixed` (a repeat cut's copies) neither give nor take, so the copies stay alike.
    whole (batch 8, T72): never give a unit whose loss would split its piece in two, so every
    shape stays one clear part (a unit taken always touches its new piece, so it stays whole)."""
    label = {c: n for n, (_, p) in enumerate(pieces) for c in p}
    size = collections.Counter(label.values())
    moved = 0
    for c in sorted(label):
        if fixed and label[c] in fixed:
            continue
        others = sorted({label[n] for n in _nbrs(c) if n in label and label[n] != label[c]
                         and label[n] not in fixed})
        if others and rng.random() < share:
            own = label[c]
            if cap is not None:
                others = [n for n in others if size[n] < cap]
            if others and size[own] > 3 and (not whole or _stays_whole(c, own, label)):
                label[c] = rng.choice(others)                       # never empty a piece
                size[own] -= 1
                size[label[c]] += 1
                moved += 1
    out = [(g, []) for g, _ in pieces]
    for c, n in label.items():
        out[n][1].append(c)
    return [(g, sorted(p)) for g, p in out if p], moved     # never empty: a piece keeps 3


# -- 2. local processes -----------------------------------------------------------------------

def _centre(cells):
    return (sum(c[0] for c in cells) / len(cells), sum(c[2] for c in cells) / len(cells))


def _angle(c, m, start=0.0):
    return (math.atan2(c[2] - m[1], c[0] - m[0]) - start) % (2 * math.pi)


def _start_angle(m, last):
    return 0.0 if last is None else math.atan2(last[2] - m[1], last[0] - m[0])


def raise_piece(cells, process, v, last):
    """One shape in its own orderly way. Every process puts a unit after the one under it."""
    cells = list(cells)
    m = _centre(cells)
    if process == "storeys":
        out = []
        for j in sorted({c[1] for c in cells}):
            out += qcsemantic._walk([c for c in cells if c[1] == j], v, out[-1] if out else last)
        return out
    if process == "columns":
        cols = collections.defaultdict(list)
        for c in cells:
            cols[(c[0], c[2])].append(c)
        foot = qcsemantic._walk([(x, 0, z) for x, z in cols], v, last)
        return [c for f in foot for c in sorted(cols[(f[0], f[2])], key=lambda c: c[1])]
    if process == "spiral":
        a0 = _start_angle(m, last)
        return sorted(cells, key=lambda c: (c[1], _angle(c, m, a0), c))
    depth_axis = 0 if abs(v[0]) >= abs(v[1]) else 2
    sign = v[0] if depth_axis == 0 else v[1]
    if process == "wave":                         # a terrace rising across the shape, far side first
        far = min(sign * c[depth_axis] for c in cells)
        return sorted(cells, key=lambda c: (sign * c[depth_axis] - far + c[1], c[1],
                                            c[2 - depth_axis], c))
    d = {c: round(max(abs(c[0] - m[0]), abs(c[2] - m[1]))) for c in cells}
    if process == "centre_out":
        return sorted(cells, key=lambda c: (d[c] + c[1], c[1], _angle(c, m), c))
    if process == "edges_in":
        top = max(d.values())
        return sorted(cells, key=lambda c: (top - d[c] + c[1], c[1], _angle(c, m), c))
    raise ValueError(f"unknown process {process!r}")


# -- 3. swaps, 4. physics ---------------------------------------------------------------------

def swap_near(seq, rng, p=0.3, reach=5, view=None, shape_of=None, pair_cap=None, pairs=None):
    """Often swap a unit with one up to `reach` steps later; each unit moves at most once. With
    `view` (progress -> (x, z) toward the camera), only when the unit that goes later is no
    farther from the camera and no lower than the one that goes earlier, so it is not hidden.
    With `shape_of` (unit -> its shape) and `pair_cap`, at most `pair_cap` swaps trade a unit of
    one shape with a unit of another, per pair of shapes (essay: "maximum 2 between two
    shapes"); swaps inside one shape are not limited. `pairs` (a Counter) gets the count per
    pair of shapes."""
    seq = list(seq)
    moved = set()
    swaps = 0
    pairs = collections.Counter() if pairs is None else pairs
    for i in range(len(seq) - 1):
        if i in moved or rng.random() >= p:
            continue
        j = i + rng.randint(1, reach)
        if j < len(seq) and view is not None:
            v = view(i / len(seq))
            a, b = seq[i], seq[j]                 # a would go later, b earlier
            if a[1] < b[1] or (a[0] - b[0]) * v[0] + (a[2] - b[2]) * v[1] < -0.5:
                continue
        if j < len(seq) and j not in moved:
            key = None
            if shape_of is not None:
                sa, sb = shape_of.get(seq[i]), shape_of.get(seq[j])
                if sa != sb:
                    key = tuple(sorted((sa, sb), key=str))
                    if pair_cap is not None and pairs[key] >= pair_cap:
                        continue
            seq[i], seq[j] = seq[j], seq[i]
            moved |= {i, j}
            swaps += 1
            if key is not None:
                pairs[key] += 1
    return seq, swaps


def ground_cells(cells):
    """The cells a unit may stand on without support: each piece of the finished build's lowest
    storey (the whole build is one piece on a flat site)."""
    out = set()
    for comp in qcsplit._components(cells):
        j = min(c[1] for c in comp)
        out |= {c for c in comp if c[1] == j}
    return out


def grounded(seq, ground):
    """-> (seq, held): every unit placed only once it is on the ground or touches a placed unit,
    and never under one: the cell below it, when the build has one, goes first. Held units follow
    as soon as they may; held = how many were held back."""
    placed, out, waiting = set(), [], []
    held = 0
    cells = set(seq)

    def ok(c):
        below = (c[0], c[1] - 1, c[2])
        if below in cells and below not in placed:
            return False
        return c in ground or any(n in placed for n in _nbrs(c))

    for c in seq:
        if not ok(c):
            waiting.append(c)
            held += 1
            continue
        out.append(c)
        placed.add(c)
        again = True
        while again and waiting:
            again = False
            for w in waiting:
                if ok(w):
                    waiting.remove(w)
                    out.append(w)
                    placed.add(w)
                    again = True
                    break
    return out + waiting, held


def connected_prefixes(seq, ground):
    """True when, at every step, each placed unit is joined to a placed ground unit."""
    placed = set()
    for c in seq:
        if c not in ground and not any(n in placed for n in _nbrs(c)):
            return False
        placed.add(c)
    return True


# -- the order --------------------------------------------------------------------------------

SWAPS = {   # batch 7 (user-confirmed 2026-11-28) and batch 8's (#122, 2026-12-07, behind --swaps capped)
    "wide": dict(swap_p=0.6, reach=5, pair_cap=None),
    "capped": dict(swap_p=0.3, reach=4, pair_cap=2),
}


# the spread order's choice of the next shape, low is next: units that could not stand yet, side
# faces against standing shapes, touching the one just finished, a short way from it, near the camera
SPREAD = dict(blocked=60.0, touch=40.0, next=12.0, hop=4.0, depth=5.0, chance=3.0)


def shapes_order(tags, view, seed, first=(), n_shapes=16, max_share=0.20, jitter_share=0.08,
                 swap_p=0.6, reach=5, depth_weight=20.0, pair_cap=None, cuts="six", stages="puzzle",
                 whole=False, spread=False):
    """-> an `order` for qcsplit.split, like qcsemantic.semantic_order. seed: the build's name.
    depth_weight: how strongly the next shape is the farthest from the camera (in cells, against
    the hop from the last shape and a little noise). pair_cap: at most this many swaps between
    any two shapes (None: no limit, batch 7). cuts: a key of CUTS, the templates a structure
    may be cut by ("six": batch 7; "nine" adds the repeat cuts; one repeat cut's name forces it
    wherever it fits, for review clips). The copies of a repeat cut are one item of the order:
    they go up together (suite_order), all in the same process, and `.repeat_cells` holds their
    units (the camera may look down on them). stages: "puzzle" (batch 7) or "real" (batch 8,
    #124): the ground storey and foundations of every structure, then the frames of the units
    above, then their walls, floors and roofs, each stage shape by shape; `.stage3` holds the
    third stage's cells in order, and restage() turns the split into those steps. whole: jitter
    never splits a shape in two (batch 8, T72; qcshorts turns it on with any batch 8 flag).
    spread (T143; user, 2026-12-21: "the shapes need to be more independent. viewers have to see
    existing shapes and distinguish them clearly from the unfinished parts"): the next shape is
    the one that stands clearest of what is already up, away from the one just finished, and only
    then the farthest from the camera, so shapes rise as islands all over the site and the later
    ones lock in between; every copy of a repeat cut is placed on its own, as tall as the cut
    allows; a shape is finished before the next starts (no boundary jitter, swaps only inside a
    shape), because both blur its outline. The callable
    keeps what it did in `.stats`
    (pieces, largest share, templates, processes, boundary units moved, swaps, the most swaps
    between one pair of shapes, units held back by the physics pass) and the shapes in build
    order in `.pieces`."""
    rank = {g: n for n, g in enumerate(first)}

    def order(enclosed, roads, misc, yaw):
        rng = random.Random(zlib.crc32(seed.encode()))
        enclosed, roads, misc = set(enclosed), set(roads), set(misc)
        everything = enclosed | roads | misc
        body = enclosed | misc
        flat = roads | {c for c in body if tags.get(c) and tags[c].kind != "building"}
        body -= flat
        weight = {c: 1.0 if c in enclosed else qcsemantic.KIND_WEIGHT["misc"] for c in body}
        total = sum(weight.values()) or 1.0
        groups = collections.defaultdict(set)
        for c in body:
            groups[tags[c].group if c in tags else "?"].add(c)
        spans = {c for c in body if tags.get(c) and tags[c].role == "bridge"}
        chains = [set(ch) for ch in qcsplit._components(spans)]
        solid = {g: cs - spans for g, cs in groups.items() if cs - spans}

        metas = []
        pieces, used = partition(solid, rng, n_shapes, max_share, CUTS[cuts], metas, tall=spread)
        fixed = {n for n, m in enumerate(metas) if m}
        pieces, moved = jitter(pieces, rng, 0.0 if spread else jitter_share,
                               cap=max(3, int(max_share * sum(len(p) for _, p in pieces))), fixed=fixed,
                               whole=whole)
        assert len(pieces) == len(metas)
        order.repeat_cells = {c for n in fixed for c in pieces[n][1]}
        order.metas = metas
        order.metas_by_cell = {c: metas[n] for n in fixed for c in pieces[n][1]}
        order.shapes = [(g, p, m) for (g, p), m in zip(pieces, metas)]
        items = []                                # one per shape; a repeat cut's copies are one
        suite_at = {}
        for n, m in enumerate(metas):
            if m is None or spread:
                items.append([n])
            elif m["suite"] in suite_at:
                items[suite_at[m["suite"]]].append(n)
            else:
                suite_at[m["suite"]] = len(items)
                items.append([n])
        order.pieces = []                         # (structure, cells, process) in build order
        largest = max((len(p) for _, p in pieces), default=0) / max(1, len(body - spans))

        ground = ground_cells(everything)
        site = _centre(list(body or flat))
        reach_of = max((math.hypot(c[0] - site[0], c[2] - site[1]) for c in body), default=0) or 1.0
        seq, placed = [], set()
        done = 0.0
        procs = []
        stage3 = []
        if stages == "real":                      # the fills are steps too: the view's clock counts them
            total += sum(weight[c] for c in body if c in enclosed)

        def add(cells, into=None):
            nonlocal done
            for c in cells:
                (seq if into is None else into).append(c)
                placed.add(c)
                if into is not None:
                    placed_late.add(c)
                done += weight[c]

        def raise_items(cells_of, with_chains=True, into=None):
            """The shapes one after another, farthest first (each item: a shape, or a repeat
            cut's copies); cells_of(n): what of piece n goes up in this pass."""
            nonlocal prev_at, prev_proc, prev_cells
            live = [it for it in items if any(cells_of(n) for n in it)]
            todo = list(range(len(live)))

            def last():
                return into[-1] if into else seq[-1] if seq else None
            while todo:
                v = view(done / total)

                def score(i):
                    n = live[i][0]
                    g = pieces[n][0]
                    p = [c for m in live[i] for c in cells_of(m)]
                    cx, cz = _centre(p)
                    depth = (cx - site[0]) * v[0] + (cz - site[1]) * v[1]      # + = toward the camera
                    hop = 0.0 if prev_at is None else math.hypot(cx - prev_at[0], cz - prev_at[1])
                    if spread:
                        up = placed if into is None else placed_late
                        return (rank.get(g, len(rank)),
                                SPREAD["blocked"] * blocked(p, placed | flat, ground, everything)
                                + SPREAD["touch"] * touching(p, up)
                                + SPREAD["next"] * (touching(p, prev_cells) > 0)
                                - SPREAD["hop"] * min(1.0, hop / reach_of)
                                + SPREAD["depth"] * depth / reach_of
                                + SPREAD["chance"] * rng.random(), n)
                    anchored = any(c in ground or any(m in placed for m in _nbrs(c)) for c in p)
                    return (rank.get(g, len(rank)), not anchored,
                            depth_weight * depth + hop + 2.0 * rng.random(), n)
                i = min(todo, key=score)
                todo.remove(i)
                prev_proc = rng.choice([q for q in PROCESSES if q != prev_proc])
                procs.append(prev_proc)
                if metas[live[i][0]] is None:
                    n = live[i][0]
                    p = cells_of(n)
                    prev_at, prev_cells = _centre(p), set(p)
                    order.pieces.append((pieces[n][0], p, prev_proc))
                    add(raise_piece(p, prev_proc, v, last()), into)
                else:                             # copies of one shape, each built the same way
                    ns = [n for n in live[i] if cells_of(n)]
                    while ns:                     # the camera turns: the next copy by where it is now
                        k = suite_order([cells_of(n) for n in ns], [metas[n] for n in ns],
                                        view(done / total))[0]
                        n = ns.pop(k)
                        p = cells_of(n)
                        prev_at, prev_cells = _centre(p), set(p)
                        order.pieces.append((pieces[n][0], p, prev_proc))
                        add(raise_piece(p, prev_proc, v, None), into)
                if not with_chains:
                    continue
                for ch in list(chains):
                    if qcsemantic.span_ready(ch, enclosed, placed, tags):
                        chains.remove(ch)
                        for j in sorted({c[1] for c in ch}):
                            add(qcsemantic._walk([c for c in ch if c[1] == j], view(done / total),
                                                 seq[-1] if seq else None))

        prev_at, prev_proc, prev_cells, placed_late = None, None, set(), set()
        bridges = set().union(*chains) if chains else set()
        if stages == "real":
            # 1. the ground storey and foundations of every structure, 2. the frames of the rest,
            # 3. their walls, floors and roofs; each stage shape by shape (restage() makes the
            # frame and fill steps of a unit out of the split)
            low = ground_cells(body - spans)
            raise_items(lambda n: [c for c in pieces[n][1] if c in low], with_chains=False)
            raise_items(lambda n: [c for c in pieces[n][1] if c not in low and c in enclosed])
            for ch in chains:
                for j in sorted({c[1] for c in ch}):
                    add(qcsemantic._walk([c for c in ch if c[1] == j], view(done / total),
                                         seq[-1] if seq else None))
            raise_items(lambda n: [c for c in pieces[n][1] if c not in low], with_chains=False, into=stage3)
            stage3 += [c for c in sorted(bridges, key=lambda c: (c[1], c)) if c not in stage3]
        else:
            raise_items(lambda n: pieces[n][1])
            for ch in chains:
                for j in sorted({c[1] for c in ch}):
                    add(qcsemantic._walk([c for c in ch if c[1] == j], view(done / total),
                                         seq[-1] if seq else None))

        shape_of = {c: n for n, (_, p) in enumerate(pieces) for c in p}
        shape_of.update({c: ("bridge", n) for n, ch in enumerate(qcsplit._components(spans)) for c in ch})
        pairs = collections.Counter()
        cap_ = 0 if spread else pair_cap          # spread: a shape is finished before the next starts
        seq, swaps = swap_near(seq, rng, swap_p, reach, view, shape_of, cap_, pairs)
        out = qcsemantic.weave(seq, flat, view, yaw)
        out, held = grounded(out, ground)
        order.stage3, order.shape_of = [], shape_of
        if stages == "real":
            stage3, more = swap_near(stage3, rng, swap_p, reach, view, shape_of, cap_, pairs)
            swaps += more
            stage3, h3 = grounded(stage3, ground | set(out))
            held += h3
            order.stage3 = stage3
            # roofs and yards: whole steps; a span's roof already went up with its span's chain
            # in stage 2 (it was in the order twice: coaching inn, steelworks)
            placed = set(out)
            out += [c for c in stage3 if c not in enclosed and c not in placed]
        order.stats = dict(pieces=len(pieces), largest=round(largest, 3),
                           templates=used, processes=procs, jittered=moved, swaps=swaps,
                           pair_swaps=max(pairs.values(), default=0), cross_swaps=sum(pairs.values()),
                           held=held, repeats=[(metas[it[0]]["cut"], len(it)) for it in items
                                              if metas[it[0]]], stages=stages,
                           apart=apart([p for _, p, _ in order.pieces]))
        return out

    order.stats, order.pieces, order.repeat_cells, order.metas, order.metas_by_cell = {}, [], set(), [], {}
    order.stage3, order.shape_of, order.shapes = [], None, []
    return order


SIDES = ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))


def touching(cells, standing):
    """The share of a shape's side faces that lean on units already standing (0: it stands clear)."""
    own = set(cells)
    faces = [n for c in own for d in SIDES if (n := (c[0] + d[0], c[1], c[2] + d[2])) not in own]
    return sum(1 for n in faces if n in standing) / max(1, len(faces))


def blocked(cells, placed, ground, build):
    """The share of a shape's units that could not go up now: the unit of `build` (every cell)
    under them is not there yet, or no way to the ground through the shape itself and what
    stands. The rules of `grounded`, asked before the shape is chosen."""
    left, up = set(cells), set()
    again = True
    while again and left:
        again = False
        for c in sorted(left, key=lambda c: c[1]):
            under = (c[0], c[1] - 1, c[2])
            if under in build and under not in placed and under not in up:
                continue
            if c in ground or any(n in placed or n in up for n in _nbrs(c)):
                left.discard(c)
                up.add(c)
                again = True
    return len(left) / max(1, len(cells))


def apart(built):
    """How independent the shapes of an order are. built: [cells of each shape] in build order.
    -> dict(clear: the share of the first half of the shapes that stand clear of each other when
    half are up; touch: the mean share of side faces a new shape puts against standing ones;
    next: how often a shape starts against the one just finished; sweep: 0..1, how well one
    direction across the site predicts the order, 1 = a plain sweep)."""
    built = [list(p) for p in built if p]
    if len(built) < 3:
        return dict(clear=1.0, touch=0.0, next=0.0, sweep=0.0)
    standing, touch = set(), []
    for p in built:
        touch.append(touching(p, standing))
        standing |= set(p)
    half = built[:len(built) // 2]
    clear = [touching(p, set().union(*(q for q in half if q is not p))) == 0 for p in half]
    nxt = [touching(b, set(a)) > 0 for a, b in zip(built, built[1:])]
    at = [_centre(p) for p in built]
    n = len(at)
    mid = (n - 1) / 2
    var = sum((i - mid) ** 2 for i in range(n))
    sweep = 0.0
    for k in range(24):
        a = math.pi * k / 24
        x = [c[0] * math.cos(a) + c[1] * math.sin(a) for c in at]
        rank = {i: r for r, i in enumerate(sorted(range(n), key=lambda i: (x[i], i)))}
        sweep = max(sweep, abs(sum((i - mid) * (rank[i] - mid) for i in range(n))) / var)
    return dict(clear=sum(clear) / len(clear), touch=sum(touch) / n, next=sum(nxt) / len(nxt), sweep=sweep)


def apart_score(a):
    """One number for apart(): higher is more independent. A sweep under 0.35 is what a random
    order of 16 shapes gives, so it is not held against a seed."""
    return a["clear"] - a["touch"] - a["next"] - max(0.0, a["sweep"] - 0.35)


def shape_ends(units, shape_of, least=3):
    """The steps on which a shape is finished: the last step of each shape's longest run of
    steps (roads woven in do not break a run; a straggler held back by the physics does not
    count as the end). Runs under `least` steps get none."""
    best, run = {}, None                          # shape -> (length, last step)
    for n, u in enumerate(units):
        s = shape_of.get(u.cell)
        if s is None:
            continue
        run = (s, run[1] + 1, n) if run and run[0] == s else (s, 1, n)
        if s not in best or run[1] > best[s][0]:
            best[s] = (run[1], n)
    return {n for k, n in best.values() if k >= least}


def pair_steps(split, pre, most, key):
    """Let neighbouring units of one shape land together until the build has at most `most`
    steps (the one-minute limit), spread evenly over the build so its rhythm stays even. Only
    two units that follow each other, touch, and are the same kind of the same shape (key(unit))
    pair up; the first `pre` units (prelay) are not steps. Changes the split; -> pairs made."""
    head, units = split.units[:pre], split.units[pre:]
    if len(units) <= most:
        return 0

    def fits(a, b):
        return a.kind == b.kind and key(a) == key(b) and b.cell in _nbrs(a.cell)
    can = [n for n in range(len(units) - 1) if fits(units[n], units[n + 1])]
    free, last = [], -2                           # pairs that do not share a unit
    for n in can:
        if n > last + 1:
            free.append(n)
            last = n
    want = min(len(units) - most, len(free))
    chosen = {free[(2 * k + 1) * len(free) // (2 * want)] for k in range(want)}
    out, n = [], 0
    while n < len(units):
        if n in chosen:
            a, b = units[n], units[n + 1]
            out.append(qcsplit.Unit(a.cell, a.kind, a.blocks + b.blocks, a.storey, cells=(a.cell, b.cell)))
            n += 2
        else:
            out.append(units[n])
            n += 1
    split.units = head + out
    for n, u in enumerate(split.units):
        u.index = n
    if getattr(split, "stage_steps", None):       # --stages real counts its stages in units
        a, b, c = split.stage_steps
        cut = [sum(1 for n in chosen if lo <= n + pre < hi) for lo, hi in ((0, a), (a, a + b), (a + b, 1 << 30))]
        split.stage_steps = (a - cut[0], b - cut[1], c - cut[2])
    return len(chosen)


def on_frame(p, cell, lattice):
    """True when block p lies on one of its cell's 12 framework edges (the posts and beams)."""
    local = [p[i] - lattice[i] - cell[i] * qcsplit.PITCH for i in range(3)]
    return sum(1 for v in local if v in (0, qcsplit.PITCH)) >= 2


def restage(split, stage3, shape_of=None):
    """The real-life order's steps (stages="real"): every unit of `stage3` that is enclosed goes
    up as its frame (its blocks on the cell's 12 edges) where the split has it, and its walls,
    floors and roof later, in `stage3`'s order, after every frame; misc units of `stage3` (roofs,
    yards) and the floors and ceilings of hollows above the ground go there whole. With
    `shape_of` (cell -> its shape), the frames of one shape are one step, where the last of them
    was (so each stands on what is under it): a shape's framework rises at once, and the film is
    not a third longer. -> a Split with those units, renumbered."""
    if not stage3:
        return split
    s3 = set(stage3)
    j0 = min(u.cell[1] for u in split.units)
    early, late, rooms = [], {}, []
    for u in split.units:
        if u.cell in s3 and u.kind == "enclosed":
            frame = [p for p in u.blocks if on_frame(p, u.cell, split.lattice)]
            fill = [p for p in u.blocks if not on_frame(p, u.cell, split.lattice)]
            early.append(qcsplit.Unit(u.cell, u.kind, frame, u.storey))
            late[u.cell] = qcsplit.Unit(u.cell, u.kind, fill, u.storey)
        elif u.cell in s3:
            late[u.cell] = u
        elif u.cell in split.rooms and u.cell[1] > j0:
            rooms.append(u)
        else:
            early.append(u)
    if shape_of is not None:
        key = lambda u: shape_of.get(u.cell, u.cell)
        frames = [u for u in early if u.cell in late and u.kind == "enclosed"]
        groups = collections.defaultdict(list)
        for u in frames:
            groups[key(u)].append(u)
        merged = []
        for u in early:
            if u.cell in late and u.kind == "enclosed":
                g = groups[key(u)]
                if u is g[-1]:
                    merged.append(qcsplit.Unit(g[0].cell, u.kind, [p for m in g for p in m.blocks], u.storey))
            else:
                merged.append(u)
        early = merged
    tail = [late[c] for c in stage3 if c in late]
    for r in rooms:                               # a hollow's floor or ceiling: with the walls round it
        at = next((n + 1 for n, u in enumerate(tail)
                   if max(abs(u.cell[i] - r.cell[i]) for i in range(3)) <= 1), 0)
        tail.insert(at, r)
    units = [u for u in early + tail if u.blocks]
    for n, u in enumerate(units):
        u.index = n
    out = qcsplit.Split(split.lattice, split.plane_share, units, split.rooms)
    out.stage_steps = (sum(1 for u in early if u.blocks and not (u.cell in late and u.kind == "enclosed")),
                       sum(1 for u in early if u.blocks and u.cell in late and u.kind == "enclosed"),
                       sum(1 for u in tail if u.blocks))
    return out
