"""qcfx.py — what a landing piece does besides land: the placement effects of a QC Short.

`--placement settle` (qcshorts.py) lowers each unit a short way and sets it down softly instead of
dropping it from high up, and marks the landing with three quiet things:

  dust    a puff of small cubes in the colour of what the unit is made of, rolling out from its
          foot and settling, like the game's block particles but slow;
  motes   a few warm specks of light drifting up off the new unit and fading;
  glow    the outline of the cell the unit goes into, a soft warm line that is there while the
          piece comes down and fades out after it lands (batches 1-3: a constant blue frame).

Everything is a function of (unit, frames since landing) with a seed from the unit, so a frame is
the same every time it is rendered, frames render in any order and finished frames are reused.
Blender coordinates throughout (x east, y north, z up), as qcfilm.to_blender.
"""
from __future__ import annotations

import math
import zlib

import numpy as np

VERSION = 2                  # raise when the look of an effect changes (new frames folder)
SETTLE_DROP = 3.0            # blocks a unit comes down from (the drop look: 9)
DUST_SECONDS = (0.7, 1.1)    # a dust cube's life
MOTE_SECONDS = (1.2, 1.8)
GLOW_FADE = 0.3              # seconds the outline takes to fade after the landing
GLOW = (1.0, 0.86, 0.62)     # warm white (the drop look's cage: (0.25, 0.75, 1.0))
MOTE = (1.0, 0.80, 0.50)
CREAM = np.array((0.93, 0.89, 0.80))

# dust by the unit's main material (qcsfx.FAMILIES), mixed toward cream: dust, not paint
FAMILY_COLOUR = dict(
    wood=(0.58, 0.42, 0.26), stone=(0.60, 0.59, 0.56), brick=(0.62, 0.36, 0.28),
    glass=(0.80, 0.86, 0.88), metal=(0.62, 0.55, 0.45), plant=(0.42, 0.56, 0.30),
    water=(0.62, 0.74, 0.82), earth=(0.55, 0.43, 0.30), cloth=(0.85, 0.82, 0.76),
    light=(0.92, 0.82, 0.58))


def settle(p):
    """Height share still to come down at progress p (0..1] of the fall: smoothstep, so the
    piece starts gently, glides, and sets down without a bump."""
    p = min(1.0, max(0.0, p))
    return 1.0 - p * p * (3 - 2 * p)


def dust_colour(shares):
    """shares: {family: share} of a unit (qcsemantic Tag.shares) -> RGB."""
    fams = {k: v for k, v in (shares or {}).items() if k in FAMILY_COLOUR}
    if not fams:
        return tuple(CREAM)
    # glass reads as the frame it sits in: the dust comes off the solid part when there is one
    solid = {k: v for k, v in fams.items() if k not in ("glass", "light")} or fams
    fam = max(sorted(solid), key=solid.get)
    return tuple(np.asarray(FAMILY_COLOUR[fam]) * 0.65 + CREAM * 0.35)


def _rng(unit, salt):
    return np.random.default_rng(zlib.crc32(f"{salt}:{unit}".encode()))


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


class Burst:
    """The particles of one landing: fixed at birth, then evaluated at any age."""

    def __init__(self, unit, box, colour, kind, fps):
        lo, hi = (np.asarray(v, float) for v in box)
        self.fps = fps
        r = _rng(unit, "dust")
        road = kind == "road"
        top = hi[2]
        if not road:                                  # born just outside the walls and piers
            lo, hi = lo - (1, 1, 0), hi + (1, 1, 0)
        w, d = hi[0] - lo[0], hi[1] - lo[1]
        base = lo[2] + 1                              # on the floor plane's top, not inside it
        n = int(np.clip((w + d) * (0.4 if road else 0.6), 6, 22))
        # births round the foot of the unit, spread evenly round its rim with a jitter
        t = (np.arange(n) + r.uniform(0, 1, n)) / n * 2 * (w + d)
        x = np.where(t < w, lo[0] + t, np.where(t < w + d, hi[0], np.where(t < 2 * w + d, hi[0] - (t - w - d), lo[0])))
        y = np.where(t < w, lo[1], np.where(t < w + d, lo[1] + (t - w), np.where(t < 2 * w + d, hi[1], hi[1] - (t - 2 * w - d))))
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        out = np.stack([x - cx, y - cy], 1)
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
        ang = r.uniform(-0.5, 0.5, n)                 # not all straight out
        c, s = np.cos(ang), np.sin(ang)
        out = np.stack([out[:, 0] * c - out[:, 1] * s, out[:, 0] * s + out[:, 1] * c], 1)
        self.p0 = np.stack([x, y, np.full(n, base + 0.05)], 1)
        speed = r.uniform(1.2, 2.6, n) * (0.7 if road else 1.0)
        self.v = np.concatenate([out * speed[:, None], r.uniform(0.6, 1.6, (n, 1))], 1)
        self.size = r.uniform(0.28, 0.5, n)
        self.life = r.uniform(*DUST_SECONDS, n)
        self.spin = r.uniform(0, math.pi / 2, n)
        tint = r.uniform(0.88, 1.08, (n, 1))
        self.colour = np.clip(np.asarray(colour)[None, :] * tint, 0, 1)
        self.floor = base
        # motes: off the top of the new unit (roads: barely any)
        r2 = _rng(unit, "motes")
        m = 0 if road else int(r2.integers(3, 7))
        self.m0 = np.stack([r2.uniform(lo[0] + 1.5, hi[0] - 1.5, m), r2.uniform(lo[1] + 1.5, hi[1] - 1.5, m),
                            np.full(m, top) - r2.uniform(0, 1.5, m)], 1) if m else np.zeros((0, 3))
        self.m_rise = r2.uniform(1.4, 2.6, m)
        self.m_life = r2.uniform(*MOTE_SECONDS, m)
        self.m_delay = r2.uniform(0.0, 0.35, m)
        self.m_phase = r2.uniform(0, 2 * math.pi, m)
        self.m_size = r2.uniform(0.16, 0.26, m)

    def dust(self, age_frames):
        """-> rows [x, y, z, size, spin, r, g, b] of the cubes alive at this age."""
        t = age_frames / self.fps
        alive = t < self.life
        if t < 0 or not alive.any():
            return np.zeros((0, 8))
        k = 3.2                                       # drag: they roll out and stop
        reach = (1 - math.exp(-k * t)) / k
        pos = self.p0 + self.v * reach
        pos[:, 2] -= 0.9 * t * t                      # and sink back
        pos[:, 2] = np.maximum(pos[:, 2], self.floor + self.size / 2)
        size = self.size * (1 - _smooth(t / self.life)) * _smooth(t / 0.06 + 0.3)
        rows = np.concatenate([pos, size[:, None], (self.spin + 0.8 * t)[:, None], self.colour], 1)
        return rows[alive & (size > 0.01)]

    def motes(self, age_frames):
        """-> rows [x, y, z, size, strength] of the specks alive at this age."""
        t = age_frames / self.fps - self.m_delay
        alive = (t >= 0) & (t < self.m_life)
        if not alive.any():
            return np.zeros((0, 5))
        u = np.clip(t / self.m_life, 0, 1)
        pos = self.m0.copy()
        pos[:, 2] += self.m_rise * (1 - (1 - u) ** 2)
        pos[:, 0] += 0.25 * np.sin(self.m_phase + 2.2 * t)
        pos[:, 1] += 0.25 * np.cos(self.m_phase + 1.7 * t)
        strength = np.sin(math.pi * u) ** 1.5
        rows = np.concatenate([pos, self.m_size[:, None], strength[:, None]], 1)
        return rows[alive]

    def lifetime(self):
        """Frames after landing until the last particle is gone."""
        last = max(self.life.max(initial=0), (self.m_delay + self.m_life).max(initial=0))
        return math.ceil(last * self.fps) + 1


def effects(frames, boxes, colours, kinds, fps):
    """Per rendered frame -> dict(dust=rows, motes=rows, glow=[[unit, strength], ...]).

    frames: qcshorts.timeline's list; a build frame carries `moving` and `landed` (True on the
    frame the unit comes to rest). boxes: every unit's (lo, hi) cell box in Blender coordinates
    (qcfilm.unit_boxes); colours / kinds: per unit."""
    land = {}                                         # unit -> rendered frame of its landing
    fall = {}                                         # unit -> first frame it moves
    for i, f in enumerate(frames):
        m = f.get("moving")
        if m is None:
            continue
        fall.setdefault(m, i)
        if f.get("landed"):
            land[m] = i
    bursts = {u: Burst(u, boxes[u], colours[u], kinds[u], fps) for u in land}
    live = {u: b.lifetime() for u, b in bursts.items()}
    fade = max(1, round(GLOW_FADE * fps))
    out = []
    for i in range(len(frames)):
        dust, motes, glow = [], [], []
        for u, L in land.items():
            age = i - L
            if fall[u] <= i < L:                      # coming down: the outline, rising
                n = max(1, L - fall[u])
                glow.append([u, round(0.35 + 0.65 * (i - fall[u] + 1) / n, 3)])
            elif 0 <= age < fade:
                glow.append([u, round(float(1 - _smooth(age / fade)), 3)])
            if 0 <= age < live[u]:
                dust.append(bursts[u].dust(age))
                motes.append(bursts[u].motes(age))
        out.append(dict(
            dust=np.round(np.concatenate(dust), 4).tolist() if dust else [],
            motes=np.round(np.concatenate(motes), 4).tolist() if motes else [],
            glow=glow))
    return out
