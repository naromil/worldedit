#!/usr/bin/env python3
"""qcsfx.py — the sound library of a build short: one soft voice per material family.

    python3 blender/qcsfx.py --audition out/sfx/library.wav     # every voice, low-mid-high, then a phrase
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


def plant(midi):
    """A leafy brush: two soft grains of high noise and a faint tone, so the pitch still climbs."""
    t = _t(0.35)
    n = _band(_noise(len(t), 13), 2200, 6500)
    env = (np.exp(-((t - 0.02) / 0.018) ** 2) + 0.6 * np.exp(-((t - 0.075) / 0.025) ** 2))
    x = n / np.abs(n).max() * env + 0.35 * np.sin(2 * np.pi * hz(midi) * 2 * t) * np.exp(-t * 14)
    return _attack(x, t, 0.008)


def water(midi):
    """A bloop: a tone gliding up as it fades, and a smaller second one."""
    def bloop(f0, seconds):
        t = _t(seconds)
        f = f0 * (0.8 + 0.7 * (1 - np.exp(-t / 0.03)))
        phase = 2 * np.pi * np.cumsum(f) / SR
        return _attack(np.sin(phase) * np.exp(-t * 20), t, 0.004)
    f = hz(midi)
    a = bloop(f, 0.3)
    b = bloop(f * 1.5, 0.2) * 0.45
    out = np.zeros(len(a) + int(0.06 * SR))
    out[:len(a)] += a
    out[int(0.06 * SR):int(0.06 * SR) + len(b)] += b
    return out


def earth(midi):
    """A soft crunch: a few grains of muffled noise over a low tone."""
    t = _t(0.3)
    grains = np.zeros(len(t))
    rng = np.random.default_rng(14)
    for c in (0.004, 0.02, 0.038, 0.06):
        grains += np.exp(-((t - c - rng.uniform(0, 0.004)) / 0.006) ** 2) * rng.uniform(0.6, 1.0)
    n = _low(_noise(len(t), 15), 2400) * grains
    x = n / np.abs(n).max() + 0.5 * np.sin(2 * np.pi * hz(midi) / 2 * t) * np.exp(-t * 22)
    return _attack(x, t, 0.004)


def cloth(midi):
    """A muffled thump."""
    t = _t(0.3)
    n = _low(_noise(len(t), 16), 450) * np.exp(-t * 40)
    x = np.sin(2 * np.pi * hz(midi) / 2 * t) * np.exp(-t * 22) + 0.6 * n / np.abs(n).max()
    return _attack(x, t, 0.006)


def light(midi):
    """A shimmer for lamps: two slightly detuned high tones that beat as they fade."""
    t = _t(1.0)
    f = hz(midi) * 2
    x = (np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * f * 1.006 * t)
         + 0.4 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t * 4.5)
    return _attack(x, t, 0.012)


VOICES = dict(wood=wood, stone=stone, brick=brick, glass=glass, metal=metal, plant=plant,
              water=water, earth=earth, cloth=cloth, light=light)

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
    for name in VOICES:
        for _ in range(3):
            times.append(t)
            voices.append((name, 1.0, 0))
            t += gap
        t += 0.5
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
        order = ", ".join(VOICES)
        print(f"{args.audition}: {order} (three notes each), then a short build in a stone quarter "
              "(rooms, timbered and glazed bays, a road, a copper roof) and the completion chime")
    if not (args.classify or args.audition):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
