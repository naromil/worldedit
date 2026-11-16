#!/usr/bin/env python3
"""qcterrain.py — the land around a build site: stepped hills (or dunes), the site itself flat.

    python3 blender/qcterrain.py            # a text picture of a sample terrain and its checks

A build stands on a flat plot; until round 3 that plot was an endless plain. This gives the plain
somewhere to go: block-stepped hills that start beyond the site and grow with distance. Numpy
only, so qcshorts can check a terrain against its camera plan without Blender; bl_render.py only
turns the quads into a mesh.

What the shape guarantees (Blender coordinates, z = blocks above the ground plane):

  * 0 inside the site's rectangle and FLAT blocks around it: the building site stays completely
    flat (user, 2026-11-16);
  * never above `slope` x the distance from that flat edge, `slope` at most SLOPE and under the
    sun's own slope, so no hill hides the site from a camera looking down at 16 degrees or more,
    and no hill's shadow reaches the plot;
  * back to 0 before the mesh ends (REACH x the camera radius), where the ground plane and the
    horizon haze take over.

Heights are whole blocks. Three rings of cells (1, 4 and 16 blocks) keep it to a few hundred
thousand quads; all three sample the same function, and each ring's edge has a skirt to the
ground so a one-block disagreement between rings shows no gap.
"""
from __future__ import annotations

import math
import zlib

import numpy as np

VERSION = 1            # raise when the shape changes: finished frames then render anew
FLAT = 12.0            # blocks of flat ground kept around the site's rectangle
SLOPE = 0.18           # the steepest the land may rise away from the site (about 10 degrees)
REACH = 10.0           # the terrain's extent, in camera radii from the site
RINGS = ((1, 0.8), (4, 3.0), (16, REACH))     # (cell size, half-extent in camera radii beyond the site)
KINDS = {
    # amp: highest hill, in camera radii; wave: the hills' size, in camera radii; floor: the noise
    # level that stays plain; stretch: x/y anisotropy (dunes run in long low ridges)
    "hills": dict(amp=0.30, wave=0.85, floor=0.40, stretch=1.0),
    "dunes": dict(amp=0.12, wave=0.50, floor=0.44, stretch=0.35),
}
SUN_ELEV = {"golden": 22.0, "noon": 58.0, "dusk": 7.0}               # bl_render.SUN's elevations
DEFAULT = {"grass": "hills", "paving": "hills", "sand": "dunes"}     # --terrain auto, by --ground
SURROUND = {"grass": "grass", "paving": "grass", "sand": "sand"}     # what the land beyond the plot is


def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 362437) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise(x, y, seed):
    """Value noise in 0..1, smooth, the same everywhere it is sampled."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    ix, iy = x0.astype(np.int64), y0.astype(np.int64)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(x, y, seed, octaves=4):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * noise(x * 2 ** o, y * 2 ** o, seed + o * 101)
        norm += amp
        amp *= 0.5
    return total / norm


def _smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


class Terrain:
    def __init__(self, site_lo, site_hi, radius, kind="hills", seed="", sun_elev=22.0):
        """site_lo, site_hi: the build's footprint (x, y) in Blender coordinates; radius: the
        camera's whole-build distance, the scale everything here is measured in."""
        if kind not in KINDS:
            raise ValueError(f"unknown terrain {kind!r}: use one of {sorted(KINDS)}")
        self.kind = kind
        self.lo = np.asarray(site_lo, float)[:2]
        self.hi = np.asarray(site_hi, float)[:2]
        self.radius = float(radius)
        self.seed = zlib.crc32(seed.encode()) % 100000 if isinstance(seed, str) else int(seed)
        self.slope = min(SLOPE, 0.75 * math.tan(math.radians(max(sun_elev, 1.0))))

    def distance(self, x, y):
        """Blocks beyond the flat edge (0 on the site and its flat margin)."""
        dx = np.maximum(np.maximum(self.lo[0] - x, x - self.hi[0]), 0.0)
        dy = np.maximum(np.maximum(self.lo[1] - y, y - self.hi[1]), 0.0)
        return np.maximum(np.hypot(dx, dy) - FLAT, 0.0)

    def height(self, x, y):
        """The land's height in blocks, before it is stepped."""
        k = KINDS[self.kind]
        x, y = np.asarray(x, float), np.asarray(y, float)
        d = self.distance(x, y)
        u = d / self.radius
        amp = np.minimum(self.slope * d, k["amp"] * self.radius) * (1 - _smooth((u - 0.55 * REACH) / (0.4 * REACH)))
        w = k["wave"] * self.radius
        n = fbm(x / w * k["stretch"], y / w, self.seed)
        return amp * _smooth((n - k["floor"]) / (1 - k["floor"]) * 1.35)

    def steps(self, x, y):
        return np.floor(self.height(x, y) + 0.5)

    # -- checks -------------------------------------------------------------------------------
    def clearance(self, eyes):
        """The least height of these camera positions over the land under them."""
        e = np.asarray(eyes, float)
        return float((e[:, 2] - self.steps(e[:, 0], e[:, 1])).min())

    def blocked(self, eye, points, samples=96):
        """How many of these points the land hides from this eye."""
        eye = np.asarray(eye, float)
        pts = np.asarray(points, float)
        t = np.linspace(0.0, 1.0, samples, endpoint=False)[1:]
        seg = eye[None, None, :] + (pts[:, None, :] - eye[None, None, :]) * t[None, :, None]
        return int((self.steps(seg[..., 0], seg[..., 1]) > seg[..., 2]).any(axis=1).sum())

    # -- mesh ---------------------------------------------------------------------------------
    def quads(self):
        """-> (verts (Q, 4, 3) float32, side (Q,) bool): tops and the walls between steps.
        z is blocks above the ground plane; a cell at height 0 has no quad (the plane shows)."""
        verts, side = [], []
        hole = None
        centre = (self.lo + self.hi) / 2
        half = (self.hi - self.lo) / 2
        for cell, reach in RINGS:
            ext = half + reach * self.radius
            n = np.ceil(ext / cell).astype(int)                       # cells each way from the centre
            ox, oy = centre[0] - n[0] * cell, centre[1] - n[1] * cell
            xs = ox + (np.arange(2 * n[0]) + 0.5) * cell
            ys = oy + (np.arange(2 * n[1]) + 0.5) * cell
            gx, gy = np.meshgrid(xs, ys, indexing="ij")
            h = self.steps(gx, gy)
            if hole is not None:                                       # the finer ring covers this part
                inside = ((gx > hole[0]) & (gx < hole[2]) & (gy > hole[1]) & (gy < hole[3]))
                h[inside] = 0
            # this ring's own hole edge, snapped to the next ring's cells so the two meet
            nxt = RINGS[RINGS.index((cell, reach)) + 1][0] if (cell, reach) != RINGS[-1] else cell
            m = np.floor(n * cell / nxt).astype(int) * nxt
            keep = (np.abs(gx - centre[0]) < m[0]) & (np.abs(gy - centre[1]) < m[1])
            h[~keep] = 0
            hole = (centre[0] - m[0], centre[1] - m[1], centre[0] + m[0], centre[1] + m[1])
            i, j = np.nonzero(h > 0)
            x0, y0, z = ox + i * cell, oy + j * cell, h[i, j]
            x1, y1 = x0 + cell, y0 + cell
            verts.append(np.stack([np.stack([x0, y0, z], 1), np.stack([x1, y0, z], 1),
                                   np.stack([x1, y1, z], 1), np.stack([x0, y1, z], 1)], 1))
            side.append(np.zeros(len(i), bool))
            p = np.pad(h, 1)                                           # beyond the ring: the ground
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = p[1 + di:p.shape[0] - 1 + di, 1 + dj:p.shape[1] - 1 + dj]
                i, j = np.nonzero(h > nb)
                x0, y0 = ox + i * cell, oy + j * cell
                x1, y1 = x0 + cell, y0 + cell
                top, bot = h[i, j], nb[i, j]
                if di:
                    x = x1 if di > 0 else x0
                    a, b = (y0, y1) if di > 0 else (y1, y0)
                    q = [np.stack([x, a, bot], 1), np.stack([x, b, bot], 1),
                         np.stack([x, b, top], 1), np.stack([x, a, top], 1)]
                else:
                    y = y1 if dj > 0 else y0
                    a, b = (x1, x0) if dj > 0 else (x0, x1)
                    q = [np.stack([a, y, bot], 1), np.stack([b, y, bot], 1),
                         np.stack([b, y, top], 1), np.stack([a, y, top], 1)]
                verts.append(np.stack(q, 1))
                side.append(np.ones(len(i), bool))
        return np.concatenate(verts).astype(np.float32), np.concatenate(side)

    def info(self):
        """What bl_render needs beside the quads."""
        return dict(kind=self.kind, lo=self.lo.tolist(), hi=self.hi.tolist(), flat=FLAT, radius=self.radius)

    def report(self, eyes, sites, ground_z=0.0):
        """Checked against a camera plan: eyes (N, 3) and, per eye, the points (M, 3) it must see,
        in Blender coordinates. -> dict(clearance, blocked, lines, highest)."""
        eyes = np.asarray(eyes, float) - (0, 0, ground_z)
        blocked = lines = 0
        for eye, pts in zip(eyes, sites):
            pts = np.asarray(pts, float) - (0, 0, ground_z)
            blocked += self.blocked(eye, pts)
            lines += len(pts)
        return dict(clearance=self.clearance(eyes), blocked=blocked, lines=lines)


def main():
    t = Terrain((-40, -40), (40, 40), 260.0, "hills", "sample")
    verts, side = t.quads()
    xs = np.linspace(-700, 700, 71)
    ys = np.linspace(-700, 700, 36)
    h = t.steps(*np.meshgrid(xs, ys, indexing="ij"))
    ramp = " .:-=+*#%@"
    for j in range(len(ys)):
        print("".join("S" if abs(xs[i]) < 40 and abs(ys[j]) < 40 else
                      ramp[min(9, int(h[i, j] / max(1.0, h.max()) * 9.99))] for i in range(len(xs))))
    print(f"{len(verts):,} quads ({int(side.sum()):,} walls), highest {verts[..., 2].max():.0f} blocks, "
          f"slope cap {t.slope:.2f}")


if __name__ == "__main__":
    main()
