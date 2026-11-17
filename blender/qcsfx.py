#!/usr/bin/env python3
"""qcsfx.py — the sound library of a build short: one soft voice per material family.

    python3 blender/qcsfx.py --audition out/sfx/library.wav     # every voice, family by family, then a phrase
    python3 blender/qcsfx.py --classify minecraft:calcite create:framed_glass

Each landing piece sounds ONE voice, never two at once (the user, 2026-11-14: "don't mix two
sound effects together"): the unit's most telling material. Telling for this build: what the
unit has more of than the build as a whole (in a deepslate quarter the timber-framed bays knock
like wood, the copper roofs chime, the gantries' glazing tinks), times how bright the material
is (`SALIENCE`). So the tone colour varies from piece to piece in step with what is being built,
not at random. A road sounds its material an octave down and softer. All voices are
synthesized here (no samples: Minecraft's sounds are Mojang's), all are tuned, so the build's
gentle pitch climb carries across them, and all start soft: the video is meant to be relaxing.

Families: wood, stone, brick (fired clay, terracotta, mud), glass, metal, plant, water,
earth (dirt, sand, gravel), cloth, light (lamps). `classify(block_id)` sorts a block into one.

Material alone is not enough where one material is most of a build (a cathedral: 470 of 538
notes the same stone clack). `allocate` gives a whole build its voices: it starts from the
material and divides any tone colour that would sound too often, by windows, building, storey
and wing, among the family's further voices (`VARIANTS`: stone, pebble, slab, marble, flint...).
"""
from __future__ import annotations

import argparse
import collections
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
FAMILIES = ("wood", "stone", "brick", "glass", "metal", "plant", "water", "earth", "cloth", "light")
# how bright a material is: with prominence (below), a few lamps are not heard, a glazed bay is
SALIENCE = dict(stone=1.0, wood=1.2, brick=1.2, earth=1.2, cloth=1.5, glass=3.0, metal=3.0,
                plant=3.0, water=4.0, light=2.0)

# first match wins; tested against the id's path (after the namespace)
_RULES = (
    ("water", ("water", "bubble_column")),
    ("glass", ("glass", "ice")),
    ("light", ("lantern", "froglight", "glowstone", "shroomlight", "lamp", "torch", "candle",
               "end_rod", "beacon")),
    ("metal", ("copper", "iron", "gold", "chain", "anvil", "bell", "netherite", "brass",
               "casing", "_bars", "cauldron", "hopper", "rail")),
    ("cloth", ("wool", "carpet", "_bed", "banner")),
    ("plant", ("leaves", "azalea", "moss_block", "moss_carpet", "grass", "fern", "flower",
               "sapling", "vine", "lily", "bush", "tulip", "rose", "poppy", "dandelion", "orchid",
               "allium", "bluet", "daisy", "lilac", "peony", "kelp", "hay_block",
               "melon", "pumpkin", "cactus", "sugar_cane", "wheat", "mushroom", "petals")),
    ("earth", ("dirt", "gravel", "podzol", "farmland", "soul_soil", "snow", "mycelium", "clay",
               "suspicious_sand", "coarse", "rooted", "dirt_path")),
    ("brick", ("terracotta", "brick", "packed_mud", "mud")),
    ("wood", ("planks", "_log", "_wood", "stripped_", "_stem", "hyphae", "bookshelf", "barrel",
              "chest", "crafting_table", "ladder", "scaffolding", "_fence", "_door", "trapdoor",
              "_sign", "lectern", "loom", "composter", "beehive")),
)
_WOOD_SPECIES = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry",
                 "bamboo", "crimson", "warped")
# fired-clay brick vs stone that only *calls* itself brick
_STONE_BRICKS = ("stone_brick", "deepslate_brick", "blackstone_brick", "quartz_brick",
                 "end_stone_brick", "prismarine_brick", "tuff_brick", "nether_brick")


def classify(block):
    """Block id (with or without namespace or state) -> its material family."""
    path = block.split("[")[0].split(":")[-1]
    if path in ("sand", "red_sand", "mud") or path.endswith("_concrete_powder"):
        return "earth"
    if path in ("bamboo", "bamboo_sapling"):
        return "plant"
    if path.startswith("mossy_"):
        return "stone"
    for family, keys in _RULES:
        if any(k in path for k in keys):
            if family == "brick" and any(s in path for s in _STONE_BRICKS):
                return "brick" if path.startswith("nether_brick") else "stone"
            if family == "earth" and "sandstone" in path:
                return "stone"
            return family
    if any(path.startswith(s + "_") for s in _WOOD_SPECIES):       # oak_stairs, cherry_slab
        return "wood"
    return "stone"


def mix(blocks):
    """Iterable of block ids -> {family: share}, the shares summing to 1."""
    c = collections.Counter(classify(b) for b in blocks)
    n = sum(c.values()) or 1
    return {f: v / n for f, v in c.most_common()}


PAVING = (-12, 0.7)          # a road, canal or garden cell: its main voice an octave down, softer
PICK_MIN = 0.08              # a family under this share of a unit is never its voice


def pick(shares, kind="enclosed", build=None):
    """A unit's family shares -> (voice, gain, semitones): the one voice it sounds, the family
    scoring highest on share x salience x prominence (its share over the build's, `build`: the
    whole build's shares; without it every family counts as average). A road (kind "road")
    sounds an octave lower and softer, a bed under the buildings' notes."""
    if not shares:
        return ("wood", 1.0, 0)
    build = build or {}

    def score(f):
        v = shares[f]
        prominence = v / max(build.get(f, v), 1e-3)
        return (v * SALIENCE.get(f, 1.0) * prominence, f)
    usable = [f for f in shares if shares[f] >= PICK_MIN] or list(shares)
    name = max(usable, key=score)
    if kind == "road":
        return (name, PAVING[1], PAVING[0])
    return (name, 1.0, 0)


# -- one build's voices: no tone colour most of the time -------------------------------------

CAP = 0.15                   # a tone colour on more than this share of a build's notes is split
RUN = 0.04                   # ... and so is one that sounds this share of the notes in a row (12 at least)
FEATURE_MIN = 0.03           # a bright second material from this share of a unit on is a feature
FEATURES = ("glass", "light", "metal", "plant", "water")     # windows, lamps, trim, planting, a basin


def _level(role):
    if role.startswith("floor"):
        return "upper"
    return role


def _halves(values):
    """value -> 0 or 1, the cut that comes nearest to half and half."""
    order = sorted(values)
    cuts = sorted(set(order))[1:]
    if not cuts:
        return lambda v: 0
    cut = min(cuts, key=lambda c: abs(sum(1 for v in order if v < c) - len(order) / 2))
    return lambda v: int(v >= cut)


def allocate(items, build=None, cap=CAP):
    """One voice per landing piece -> [(voice, gain, semitones)], as `pick`, but no tone colour
    is left on most of the build (the user, 2026-11-16, of a cathedral that was 470 stone clacks
    of 538: "too repetitive ... if similar types take over the majority, try to still divide
    them into more types, such as ones that have window and ones that don't, or simply divide
    spatially ... different sounds for each building in a complex").

    items: per piece, anything with .shares, .kind (the unit's), .group, .role (qcsemantic.Tag's)
    and .cell. Every piece starts in the class of its `pick` family. A class holding more than
    `cap` of the notes, or `RUN` of them in a row, is divided, by the first of these that really
    divides it:
      feature    the pieces with windows, lamps, metal trim or planting (`FEATURES`) from the
                 plain ones; where they are the fewer, they sound that material instead
      structure  each building of the complex its own
      level      ground floor, upper floors, roof, bridge
      amount     among featured pieces, the more glazed from the less
      storey     each floor
      wing       one half of the plan from the other, then across
    and so on until every class is under both or nothing divides it. A timber village stays
    wooden and a stone one stone: only a feature changes a piece's family. Classes of one family
    then share out that family's voices (`VARIANTS`): the biggest keeps the family's own, the
    rest take the voice their neighbours in the build order use least, so what changes from one
    note to the next is heard. All of it follows what is being built, nothing is random."""
    n = len(items)
    base = [pick(it.shares, it.kind, build) for it in items]
    if not n:
        return []
    limit, run_limit = max(cap * n, 6), max(RUN * n, 12)

    def too_long(c):
        m = c["members"]
        run = best = 1
        for a, b in zip(m, m[1:]):
            run = run + 1 if b == a + 1 else 1
            best = max(best, run)
        return len(m) > limit or best > run_limit

    def feature(c):
        def f(i):
            sh = items[i].shares
            own = c["family"]
            rest = [g for g in FEATURES if g != own and sh.get(g, 0) >= FEATURE_MIN]
            return max(rest, key=lambda g: (sh[g] * SALIENCE.get(g, 1.0), g)) if rest else None
        return f

    def amount(c):
        if not c["featured"]:
            return lambda i: 0
        vals = sorted(items[i].shares.get(c["family"], 0) for i in c["members"])
        mid = vals[len(vals) // 2]
        return lambda i: int(items[i].shares.get(c["family"], 0) >= 1.4 * mid)

    def wing(axis):
        def make(c):
            h = _halves([items[i].cell[axis] for i in c["members"]])
            return lambda i: h(items[i].cell[axis])
        return make

    criteria = (("feature", feature), ("structure", lambda c: lambda i: items[i].group),
                ("level", lambda c: lambda i: _level(items[i].role)), ("amount", amount),
                ("storey", lambda c: lambda i: items[i].cell[1]), ("wing", wing(0)), ("wing", wing(2)))

    classes = []
    first = {}
    for i, (fam, gain, semis) in enumerate(base):
        key = (fam, items[i].kind == "road")
        if key not in first:
            first[key] = dict(family=fam, members=[], step=0, featured=False, path=())
            classes.append(first[key])
        first[key]["members"].append(i)
    while True:
        big = [c for c in classes if c["step"] < len(criteria) and too_long(c)]
        if not big:
            break
        c = max(big, key=lambda c: len(c["members"]))
        name, make = criteria[c["step"]]
        c["step"] += 1
        label = make(c)
        parts = {}
        for i in c["members"]:
            parts.setdefault(label(i), []).append(i)
        if len(parts) < 2 or max(map(len, parts.values())) > 0.92 * len(c["members"]):
            continue
        classes.remove(c)
        # windows on a few pieces are worth a tink; on most of them the build would turn to glass
        flip = name == "feature" and len(parts.get(None, ())) >= 0.5 * len(c["members"])
        for lab, members in parts.items():
            sub = dict(c, members=members, path=c["path"] + ((name, lab),))
            if flip and lab is not None:
                sub.update(family=lab, featured=True)
            classes.append(sub)

    of = {i: k for k, c in enumerate(classes) for i in c["members"]}
    beside = collections.Counter()
    for i in range(n - 1):
        a, b = of[i], of[i + 1]
        if a != b:
            beside[(a, b)] += 1
            beside[(b, a)] += 1
    used = collections.Counter()
    order = sorted(range(len(classes)), key=lambda k: (-len(classes[k]["members"]), classes[k]["members"][0]))
    for k in order:
        c = classes[k]
        names = VARIANTS[c["family"]]

        def cost(v):
            clash = sum(m for (a, b), m in beside.items() if a == k and classes[b].get("voice") == v)
            return (clash, used[v], names.index(v))
        c["voice"] = min(names, key=cost)
        used[c["voice"]] += len(c["members"])
    return [(classes[of[i]]["voice"], base[i][1], base[i][2]) for i in range(n)]


def variety(voices):
    """What a listener would call repetitive, in numbers: dict(counts, top share, longest run
    of one voice, share of notes that change voice)."""
    names = [v[0] for v in voices]
    counts = collections.Counter(names)
    run = best = 0
    for a, b in zip([None] + names, names):
        run = run + 1 if a == b else 1
        best = max(best, run)
    n = max(len(names), 1)
    return dict(counts=dict(counts.most_common()), top=max(counts.values(), default=0) / n,
                longest_run=best, changes=sum(a != b for a, b in zip(names, names[1:])) / max(n - 1, 1))


# -- voices ---------------------------------------------------------------------------------

def hz(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12)


def _t(seconds):
    return np.arange(int(seconds * SR)) / SR


def _noise(n, seed):
    return np.random.default_rng(seed).normal(size=n)


def _band(x, lo, hi):
    return sosfilt(butter(2, (lo, hi), "bandpass", fs=SR, output="sos"), x)


def _low(x, f):
    return sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)


def _attack(x, t, seconds):
    return x * np.minimum(1.0, t / seconds)


def wood(midi, ring=1.0):
    """The marimba-like tok the shorts always had: a damped tone, its bright partial, a soft knock."""
    t = _t(0.5 * ring)
    f = hz(midi)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 11 / ring)
         + 0.2 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 34)
         + 0.3 * np.sin(2 * np.pi * 92 * t) * np.exp(-t * 26))
    return _attack(x, t, 0.003)


def stone(midi):
    """A low, dry clack: the tone an octave down, damped fast, under a short dull knock."""
    t = _t(0.4)
    f = hz(midi) / 2
    knock = _low(_noise(len(t), 11), 1100) * np.exp(-t * 70)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 16)
         + 0.25 * np.sin(2 * np.pi * f * 2.02 * t) * np.exp(-t * 30)
         + 0.5 * knock / np.abs(knock).max())
    return _attack(x, t, 0.004)


def brick(midi):
    """Fired clay: a hollow, drier knock between wood and stone."""
    t = _t(0.35)
    f = hz(midi)
    body = _band(_noise(len(t), 12), 700, 1800) * np.exp(-t * 55)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 17)
         + 0.3 * np.sin(2 * np.pi * f * 2.41 * t) * np.exp(-t * 42)
         + 0.45 * body / np.abs(body).max())
    return _attack(x, t, 0.003)


def glass(midi):
    """A soft tink an octave up, glass-bell partials, a little longer ring."""
    t = _t(0.9)
    f = hz(midi) * 2
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 6)
         + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 14)
         + 0.12 * np.sin(2 * np.pi * f * 5.40 * t) * np.exp(-t * 26))
    return _attack(x, t, 0.004)


def metal(midi):
    """A small chime: near-harmonic partials that decay slowly."""
    t = _t(1.1)
    f = hz(midi)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 4)
         + 0.5 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 6)
         + 0.3 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 9)
         + 0.15 * np.sin(2 * np.pi * f * 4.17 * t) * np.exp(-t * 13))
    return _attack(x, t, 0.006)


def plant(midi, band=(2200, 6500), grains=((0.02, 0.018, 1.0), (0.075, 0.025, 0.6)), octave=1, tone=0.35):
    """A leafy brush: two soft grains of high noise and a faint tone, so the pitch still climbs."""
    t = _t(0.35)
    n = _band(_noise(len(t), 13), *band)
    env = sum(a * np.exp(-((t - c) / w) ** 2) for c, w, a in grains)
    x = n / np.abs(n).max() * env + tone * np.sin(2 * np.pi * hz(midi) * 2.0 ** octave * t) * np.exp(-t * 14)
    return _attack(x, t, 0.008)


def water(midi, octave=0, seconds=0.3, decay=20, second=True):
    """A bloop: a tone gliding up as it fades, and a smaller second one."""
    def bloop(f0, seconds):
        t = _t(seconds)
        f = f0 * (0.8 + 0.7 * (1 - np.exp(-t / 0.03)))
        phase = 2 * np.pi * np.cumsum(f) / SR
        return _attack(np.sin(phase) * np.exp(-t * decay), t, 0.004)
    f = hz(midi) * 2.0 ** octave
    a = bloop(f, seconds)
    if not second:
        return a
    b = bloop(f * 1.5, 0.2) * 0.45
    out = np.zeros(len(a) + int(0.06 * SR))
    out[:len(a)] += a
    out[int(0.06 * SR):int(0.06 * SR) + len(b)] += b
    return out


def earth(midi, centres=(0.004, 0.02, 0.038, 0.06), width=0.006, band=(None, 2400), tone=0.5):
    """A soft crunch: a few grains of muffled noise over a low tone."""
    t = _t(0.3)
    grains = np.zeros(len(t))
    rng = np.random.default_rng(14)
    for c in centres:
        grains += np.exp(-((t - c - rng.uniform(0, 0.004)) / width) ** 2) * rng.uniform(0.6, 1.0)
    n = _noise(len(t), 15)
    n = (_low(n, band[1]) if band[0] is None else _band(n, *band)) * grains
    x = n / np.abs(n).max() + tone * np.sin(2 * np.pi * hz(midi) / 2 * t) * np.exp(-t * 22)
    return _attack(x, t, 0.004)


def cloth(midi, octave=-1, decay=22, cut=450, seconds=0.3):
    """A muffled thump."""
    t = _t(seconds)
    n = _low(_noise(len(t), 16), cut) * np.exp(-t * 40)
    x = np.sin(2 * np.pi * hz(midi) * 2.0 ** octave * t) * np.exp(-t * decay) + 0.6 * n / np.abs(n).max()
    return _attack(x, t, 0.006)


def light(midi, octave=1, detune=1.006, third=1.5, decay=4.5, attack=0.012, seconds=1.0):
    """A shimmer for lamps: two slightly detuned high tones that beat as they fade."""
    t = _t(seconds)
    f = hz(midi) * 2.0 ** octave
    x = (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * detune * t)
         + 0.4 * np.sin(2 * np.pi * f * third * t)) * np.exp(-t * decay)
    return _attack(x, t, attack)


def _struck(midi, octave, seconds, partials, knock=None, thump=None, attack=0.003, glide=0.0):
    """The shape every struck voice here has: damped partials (ratio, level, decay per second)
    over the note, a short knock of filtered noise (lo Hz or None, hi Hz, level, decay, seed), a
    fixed low thump (Hz, level, decay). glide: the tone starts this much sharp and settles in
    25 ms (a clay pot)."""
    t = _t(seconds)
    f = hz(midi + 12 * octave)
    bend = 1 + glide * np.exp(-t / 0.025)
    phase = 2 * np.pi * np.cumsum(f * bend) / SR
    x = sum(a * np.sin(r * phase) * np.exp(-t * d) for r, a, d in partials)
    if knock:
        lo, hi, level, decay, seed = knock
        n = _noise(len(t), seed)
        n = (_low(n, hi) if lo is None else _band(n, lo, hi)) * np.exp(-t * decay)
        x = x + level * n / np.abs(n).max()
    if thump:
        x = x + thump[1] * np.sin(2 * np.pi * thump[0] * t) * np.exp(-t * thump[2])
    return _attack(x, t, attack)


def _v(fn, *a, **k):
    return lambda midi: fn(midi, *a, **k)


# More tone colours of each family, for when one family is most of a build (`allocate`). The
# first of each is the family's own voice above; the rest keep its character (hard and dry for
# stone, hollow for wood, ringing for glass and metal) with another body, register or ring.
_MORE = dict(
    stone=dict(
        pebble=_v(_struck, 0, 0.25, ((1, 1, 24), (2.76, 0.3, 50)), (1500, 3800, 0.4, 90, 21)),
        slab=_v(_struck, -1, 0.6, ((1, 1, 9), (1.5, 0.25, 14)), (None, 500, 0.25, 50, 22)),
        marble=_v(_struck, 0, 0.7, ((1, 1, 8), (4.0, 0.18, 16), (6.3, 0.06, 30)), (None, 1100, 0.2, 80, 23)),
        flint=_v(_struck, 1, 0.25, ((1, 1, 24), (1.59, 0.4, 50)), (3000, 7000, 0.3, 140, 24))),
    wood=dict(
        block=_v(_struck, 0, 0.25, ((1, 1, 26), (2.6, 0.5, 44)), (900, 2200, 0.35, 70, 25)),
        log=_v(_struck, -1, 0.6, ((1, 1, 9), (2.0, 0.3, 14), (3.93, 0.1, 30)), thump=(70, 0.3, 22)),
        bamboo=_v(_struck, 0, 0.3, ((1, 1, 18), (2.0, 0.12, 25), (5.4, 0.25, 60)), (2500, 4500, 0.3, 110, 26))),
    brick=dict(
        pot=_v(_struck, 0, 0.45, ((1, 1, 13), (2.0, 0.15, 25)), glide=0.25),
        tile=_v(_struck, 1, 0.25, ((1, 1, 24), (2.41, 0.35, 50)), (2000, 4200, 0.35, 110, 27)),
        adobe=_v(_struck, -1, 0.35, ((1, 1, 20), (2.41, 0.15, 40)), (300, 800, 0.6, 45, 28))),
    glass=dict(
        pane=_v(_struck, 0, 0.5, ((1, 1, 12), (2.76, 0.5, 20), (5.4, 0.2, 34)), attack=0.004),
        crystal=_v(_struck, 1, 0.9, ((1, 1, 7), (2.0, 0.3, 10), (3.0, 0.15, 14)), attack=0.004),
        bead=_v(_struck, 1, 0.3, ((1, 1, 20), (3.9, 0.25, 45)), attack=0.003)),
    metal=dict(
        bell=_v(_struck, 0, 1.1, ((1, 1, 4.5), (2.0, 0.4, 6), (2.4, 0.3, 8), (3.0, 0.15, 11)), attack=0.006),
        tine=_v(_struck, 0, 0.8, ((1, 1, 7), (2.0, 0.1, 10), (6.27, 0.15, 40)), attack=0.004),
        clank=_v(_struck, 1, 0.5, ((1, 1, 14), (1.47, 0.5, 18), (2.09, 0.3, 24)), attack=0.004)),
    plant=dict(
        reed=_v(plant, band=(1200, 3000), grains=((0.015, 0.012, 1.0), (0.05, 0.015, 0.7), (0.09, 0.02, 0.5)),
                octave=0, tone=0.45),
        petal=_v(plant, band=(4500, 9000), grains=((0.025, 0.03, 1.0),), tone=0.4)),
    water=dict(
        drip=_v(water, octave=1, seconds=0.15, decay=30, second=False),
        pool=_v(water, octave=-1, seconds=0.4, decay=12, second=False)),
    earth=dict(
        sand=_v(earth, centres=(0.004, 0.016, 0.03, 0.045, 0.065), width=0.008, band=(3000, 8000), tone=0.5),
        gravel=_v(earth, centres=(0.004, 0.015, 0.03, 0.05, 0.075, 0.1), width=0.008, band=(None, 1200))),
    cloth=dict(
        felt=_v(cloth, octave=0, decay=26, cut=700),
        rug=_v(cloth, decay=14, cut=250, seconds=0.4)),
    light=dict(
        glow=_v(light, detune=1.004, third=2.0, decay=3.5, attack=0.03),
        spark=_v(light, detune=1.012, third=2.5, decay=10, seconds=0.5)),
)


VOICES = dict(wood=wood, stone=stone, brick=brick, glass=glass, metal=metal, plant=plant,
              water=water, earth=earth, cloth=cloth, light=light)
VARIANTS = {f: (f,) + tuple(_MORE.get(f, ())) for f in VOICES}      # family -> its voices, its own first
FAMILY_OF = {name: f for f, names in VARIANTS.items() for name in names}
for _f in _MORE.values():
    VOICES.update(_f)

_REF_RMS = None
_cache = {}


def _rms(x):
    head = x[:int(0.15 * SR)]
    return float(np.sqrt((head ** 2).mean()))


def voice(name, midi):
    """One note of a voice, peak-normalised for wood and loudness-matched to it for the rest
    (equal RMS over the first 0.15 s, peak at most 1.25), so no material jumps out."""
    global _REF_RMS
    key = (name, round(float(midi), 4))
    if key in _cache:
        return _cache[key]
    x = VOICES[name](midi)
    x = x / np.abs(x).max()
    if name != "wood":
        if _REF_RMS is None:
            w = wood(60.0)
            _REF_RMS = _rms(w / np.abs(w).max())
        x = x * min(_REF_RMS / max(_rms(x), 1e-9), 1.25)
    _cache[key] = x
    return x


# -- audition -------------------------------------------------------------------------------

def audition(path):
    """Every voice at three pitches, then a short build as a short would play it (three floors of
    stone, glazed bays and a road, then a timber house); writes a wav."""
    from qcaudio import DONE_DELAY, score, write_wav
    gap, times, voices = 0.32, [], []
    t = 0.3
    for family in FAMILIES:                   # a family's own voice, then its other colours
        for name in VARIANTS[family]:
            for _ in range(3):
                times.append(t)
                voices.append((name, 1.0, 0))
                t += gap
            t += 0.3
        t += 0.6
    # a short build in a stone quarter: rooms, timbered bays, glazed bays, a road, a copper roof
    build = {"stone": 0.8, "wood": 0.1, "glass": 0.05, "metal": 0.05}
    units = ([({"stone": 0.9, "wood": 0.1}, "enclosed"), ({"stone": 1.0}, "road"),
              ({"stone": 0.6, "wood": 0.4}, "enclosed"), ({"stone": 0.8, "glass": 0.2}, "enclosed")] * 4
             + [({"stone": 0.5, "metal": 0.5}, "misc")] * 3)
    for shares, kind in units:
        times.append(t)
        voices.append(pick(shares, kind, build))
        t += 0.18
    out = score(t + 2.0, times, done=t - 0.18 + DONE_DELAY, voices=voices)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    write_wav(path, out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audition", metavar="WAV", help="write every voice and a few mixes to this wav")
    ap.add_argument("--classify", nargs="+", metavar="ID")
    args = ap.parse_args(argv)
    if args.classify:
        for b in args.classify:
            print(f"{b}: {classify(b)}")
    if args.audition:
        audition(args.audition)
        order = "; ".join(", ".join(VARIANTS[f]) for f in FAMILIES)
        print(f"{args.audition}: {order} (three notes each), then a short build in a stone quarter "
              "(rooms, timbered and glazed bays, a road, a copper roof) and the completion chime")
    if not (args.classify or args.audition):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
