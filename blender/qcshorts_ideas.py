#!/usr/bin/env python3
"""qcshorts_ideas.py — 20 short demo clips, one per proposed change to the QC Shorts.

    python3 blender/qcshorts_ideas.py               # all 20 + reel.mp4 + sheet.png
    python3 blender/qcshorts_ideas.py 3 6 12        # just these

Each clip is a toy: an isometric block building (one cube = one QC unit) drawn with PIL, no
Blender, so the whole set renders in a couple of minutes on a CPU. Most clips play NOW (what the
Shorts do today) then PROPOSED. The proposals themselves are in blender/SHORTS_IDEAS.md.
Output: out/shorts_ideas/NN_slug.mp4, reel.mp4 (all of them back to back) and sheet.png.
"""
from __future__ import annotations

import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H, FPS, SR = 540, 960, 24, 44100
BAND = 150                                   # explanation band at the bottom
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "shorts_ideas")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_fonts = {}


def F(size, bold=True):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT if bold else FONT_R, size)
    return _fonts[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def mix(c1, c2, k):
    return tuple(int(a + (b - a) * k) for a, b in zip(c1, c2))


# ----------------------------------------------------------------------------- the toy building

class Cell:
    def __init__(self, x, y, z, kind, h=1.0, color=None, blocks=None):
        self.x, self.y, self.z, self.kind, self.h = x, y, z, kind, h
        self.color = color or {"road": (128, 128, 134), "stone": (196, 186, 164), "brick": (176, 96, 72),
                               "plaster": (234, 228, 212), "roof": (78, 92, 116), "gold": (250, 200, 40)}[kind]
        self.blocks = blocks or {"road": 81, "roof": 160}.get(kind, 420)


def model():
    cells = []
    for x in range(-1, 5):
        for z in range(-1, 4):
            if x in (-1, 4) or z in (-1, 3):
                cells.append(Cell(x, 0, z, "road", h=0.15))
    for x in range(4):
        for z in range(3):
            cells.append(Cell(x, 0, z, "stone"))
    for x in range(4):
        for z in range(2):
            cells.append(Cell(x, 1, z, "brick"))
        cells.append(Cell(x, 1, 2, "roof", h=0.4))
    for x in (1, 2):
        for z in (0, 1):
            cells.append(Cell(x, 2, z, "plaster"))
    for x in (0, 3):
        for z in (0, 1):
            cells.append(Cell(x, 2, z, "roof", h=0.4))
    cells.append(Cell(1, 3, 0, "plaster"))
    cells += [Cell(2, 3, 0, "roof", h=0.4), Cell(2, 3, 1, "roof", h=0.4), Cell(1, 3, 1, "roof", h=0.4)]
    cells.append(Cell(1, 4, 0, "roof", h=0.5))
    # builder's order: level by level, far (small x+z) first, a road just before what it serves
    cells.sort(key=lambda c: (c.y, c.x + c.z, c.kind != "road"))
    return cells


CELLS = model()
TOTAL = sum(c.blocks for c in CELLS)
ROADS = sum(c.kind == "road" for c in CELLS)
ROOMS = sum(c.kind in ("stone", "brick", "plaster") for c in CELLS)


class Cam:
    def __init__(self, cx=W / 2, cy=520, s=34):
        self.cx, self.cy, self.s = cx, cy, s

    def p(self, x, y, z):
        return (self.cx + (x - z) * self.s * 0.866, self.cy + (x + z) * self.s * 0.5 - y * self.s)


CAM = Cam()
SKY_DAY = ((255, 206, 150), (126, 176, 226))       # horizon, zenith (golden hour)
SKY_NIGHT = ((40, 46, 86), (10, 14, 34))


def sky(img, night=0.0, haze=0.0):
    d = ImageDraw.Draw(img)
    lo = mix(SKY_DAY[0], SKY_NIGHT[0], night)
    hi = mix(SKY_DAY[1], SKY_NIGHT[1], night)
    for y in range(0, H, 4):
        c = mix(hi, lo, y / H)
        if haze:
            c = mix(c, (190, 190, 190), haze)
        d.rectangle((0, y, W, y + 4), fill=c)


def shade(c, k, night=0.0, haze=0.0):
    c = tuple(v * k for v in c)
    if night:
        c = mix(c, (c[0] * 0.25, c[1] * 0.3, c[2] * 0.55), night)
    if haze:
        c = mix(c, (175, 175, 175), haze)
    return tuple(int(clamp(v, 0, 255)) for v in c)


def box(d, cam, x, y, z, sx, sy, sz, color, alpha=255, night=0.0, haze=0.0, outline=None):
    P = cam.p
    top = [P(x, y + sy, z), P(x + sx, y + sy, z), P(x + sx, y + sy, z + sz), P(x, y + sy, z + sz)]
    right = [P(x + sx, y, z), P(x + sx, y + sy, z), P(x + sx, y + sy, z + sz), P(x + sx, y, z + sz)]
    left = [P(x, y, z + sz), P(x + sx, y, z + sz), P(x + sx, y + sy, z + sz), P(x, y + sy, z + sz)]
    for poly, k in ((right, 0.80), (left, 0.64), (top, 1.0)):
        fill = shade(color, k, night, haze) + (int(alpha),)
        d.polygon(poly, fill=fill, outline=outline)
    return left, right


def quad(face, u0, u1, v0, v1):
    """A sub-rectangle of a face given as [p00, p10, p11, p01]-ish corners (left/right faces)."""
    a, b, c, e = face          # face corners: bottom-a, bottom-b, top-b, top-a
    def at(u, v):
        bx, by = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        tx, ty = e[0] + (c[0] - e[0]) * u, e[1] + (c[1] - e[1]) * u
        return (bx + (tx - bx) * v, by + (ty - by) * v)
    return [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]


def ground(d, cam, night=0.0, haze=0.0, snow=0.0):
    P = cam.p
    g = shade(mix((112, 158, 82), (236, 240, 246), snow), 1.0, night, haze)
    d.polygon([P(-4, 0, -4), P(9, 0, -4), P(9, 0, 8), P(-4, 0, 8)], fill=g)


def scene(img, state, cam=CAM, ghost=False, night=0.0, lights=None, haze=0.0, snow=0.0,
          hide=None, cut=None, extra=(), cells=CELLS, draw_sky=True):
    """state: {index: (y offset, alpha)} of the cells to draw. lights(cell) -> 0..1 glow."""
    if draw_sky:
        sky(img, night, haze)
    d = ImageDraw.Draw(img, "RGBA")
    ground(d, cam, night, haze, snow)
    items = []
    for i, c in enumerate(cells):
        if hide and hide(c):
            continue
        if i in state:
            off, a = state[i]
            items.append((c.x + c.z + c.y + (0.5 if c.kind == "road" else 1), i, c, off, a, False))
        elif ghost and c.kind != "road":
            items.append((c.x + c.z + c.y + 1, i, c, 0, 0, True))
    for e in extra:
        items.append(e)
    items.sort(key=lambda t: t[0])
    for it in items:
        if callable(it[1]):          # custom drawable: (key, fn)
            it[1](d)
            continue
        _, i, c, off, a, is_ghost = it
        if is_ghost:
            box(d, cam, c.x, c.y, c.z, 1, c.h, 1, (220, 240, 255), alpha=34, outline=(235, 248, 255, 120))
            continue
        if cut is not None and c.kind != "road" and c.x >= cut:
            interior(d, cam, c, night)
            continue
        color = c.color
        if snow and c.kind in ("roof", "road", "stone", "brick", "plaster"):
            color = mix(color, (240, 244, 250), snow * (0.75 if c.kind == "roof" else 0.25))
        left, right = box(d, cam, c.x, c.y + off, c.z, 1, c.h, 1, color, a, night, haze)
        if c.kind in ("stone", "brick", "plaster") and a > 200:
            glow = lights(c) if lights else 0.0
            win = mix(shade((70, 90, 112), 1, night, haze), (255, 214, 120), glow)
            for face in (left, right):
                fc = [face[0], face[3], face[2], face[1]] if face is right else face
                d.polygon(quad(fc, 0.32, 0.68, 0.28, 0.72), fill=win + (255,))
                if glow > 0.05:
                    d.polygon(quad(fc, 0.22, 0.78, 0.18, 0.82), fill=(255, 200, 110, int(60 * glow)))


def interior(d, cam, c, night):
    box(d, cam, c.x, c.y, c.z, 1, 0.08, 1, (164, 118, 74), night=night)
    rnd = random.Random(c.x * 31 + c.y * 7 + c.z)
    for _ in range(2):
        fx, fz = rnd.uniform(0.1, 0.6), rnd.uniform(0.1, 0.6)
        col = rnd.choice([(150, 60, 60), (60, 110, 160), (90, 140, 70), (210, 180, 90)])
        box(d, cam, c.x + fx, c.y + 0.08, c.z + fz, 0.28, rnd.uniform(0.15, 0.35), 0.28, col, night=night)


class Build:
    """One landing per cell. ramp maps build progress u in (0,1] to time share."""
    def __init__(self, t0, dur, cells=CELLS, ramp=None, fall=0.35, drop=0.8, jitter=0.0,
                 beat=None, prelaid=()):
        self.cells, self.fall, self.drop = cells, fall, drop
        n = len(cells)
        rnd = random.Random(7)
        land = []
        for i in range(n):
            u = (i + 1) / n
            t = t0 + dur * (ramp(u) if ramp else u)
            if jitter:
                t += rnd.uniform(-jitter, jitter) * dur / n
            land.append(t)
        if beat:
            land = [t0 + round((t - t0) / beat) * beat for t in land]
            for i in range(1, n):     # never two on one beat
                land[i] = max(land[i], land[i - 1] + beat)
        for i in prelaid:
            land[i] = -1e9
        self.land = land
        self.end = max(land)

    def state(self, t, reverse_from=None):
        st = {}
        for i, L in enumerate(self.land):
            if t >= L:
                st[i] = (0.0, 255)
            elif t >= L - self.fall:
                k = (t - (L - self.fall)) / self.fall
                st[i] = (self.drop * (1 - smooth(k)), int(255 * clamp(k * 2.2)))
        return st

    def blocks(self, t):
        return sum(c.blocks for c, L in zip(self.cells, self.land) if t >= L)

    def events(self):
        n = len(self.land)
        return [("tok", L, i / n, self.cells[i].kind) for i, L in enumerate(self.land) if L > -1]


def full():
    return {i: (0.0, 255) for i in range(len(CELLS))}


def dust(d, cam, b, t):
    """A little puff where each piece just landed (the settle placement's look)."""
    for i, L in enumerate(b.land):
        age = t - L
        if 0 <= age < 0.6 and L > -1:
            c = b.cells[i]
            x, y = cam.p(c.x + 0.5, c.y, c.z + 0.5)
            r = cam.s * (0.4 + age * 1.2)
            a = int(110 * (1 - age / 0.6))
            d.ellipse((x - r, y - r * 0.45, x + r, y + r * 0.45), outline=(255, 245, 225, a), width=2)


# ----------------------------------------------------------------------------- overlays

def text_c(d, y, s, f, fill=(255, 255, 255, 255), x=None, shadow=True):
    w = d.textlength(s, font=f)
    x = (W - w) / 2 if x is None else x
    if shadow:
        d.text((x + 2, y + 2), s, font=f, fill=(0, 0, 0, 110))
    d.text((x, y), s, font=f, fill=fill)


def wrap(d, s, f, width):
    words, lines, line = s.split(), [], ""
    for w in words:
        t = (line + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            line = t
        else:
            lines.append(line)
            line = w
    return lines + ([line] if line else [])


def counter(img, blocks, total=TOTAL, alpha=1.0, label=None):
    """The Shorts' one number: blocks placed, with a bar (layout of qcshorts, at half size)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    text_c(d, 112, f"{int(blocks):,}", F(62))
    text_c(d, 186, "blocks", F(24, False))
    x0, x1, y0 = 120, W - 120, 226
    d.rounded_rectangle((x0, y0, x1, y0 + 7), 3, fill=(255, 255, 255, 80))
    done = x0 + (x1 - x0) * min(1.0, blocks / total)
    if done > x0 + 7:
        d.rounded_rectangle((x0, y0, done, y0 + 7), 3, fill=(255, 255, 255, 240))
    if label:
        text_c(d, 246, label, F(19, False))
    _paste(img, lay, alpha)


def title(img, s, alpha=1.0, sub="watch it build", y=125, size=52):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for line in wrap(d, s, F(size), W - 80):
        text_c(d, y, line, F(size))
        y += size + 8
    if sub:
        text_c(d, y + 6, sub, F(20, False))
    _paste(img, lay, alpha)


def _paste(img, lay, alpha):
    if alpha <= 0.01:
        return
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.paste(lay, (0, 0), lay)


TAGS = {"NOW": (110, 110, 118), "PROPOSED": (46, 158, 92), "HOW": (64, 112, 196)}


def band(img, n, name, tag, note, prog):
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, H - BAND, W, H), fill=(14, 16, 22, 236))
    d.text((18, H - BAND + 12), f"{n:02d}/20", font=F(16), fill=(150, 156, 170))
    d.text((74, H - BAND + 10), name, font=F(19), fill=(255, 255, 255))
    if tag:
        col = TAGS[tag]
        tw = d.textlength(tag, font=F(14))
        d.rounded_rectangle((18, H - BAND + 44, 30 + tw, H - BAND + 66), 5, fill=col)
        d.text((24, H - BAND + 47), tag, font=F(14), fill=(255, 255, 255))
        nx = 42 + tw
    else:
        nx = 18
    y = H - BAND + 45
    for line in wrap(d, note, F(16, False), W - nx - 18)[:4]:
        d.text((nx, y), line, font=F(16, False), fill=(214, 218, 228))
        y += 22
    d.rectangle((0, H - 4, W * prog, H), fill=(46, 158, 92))


# ----------------------------------------------------------------------------- clips

class Seg:
    def __init__(self, dur, tag, note, draw, events=()):
        self.dur, self.tag, self.note, self.draw, self.events = dur, tag, note, draw, list(events)


def synth(events, dur):
    n = int(SR * (dur + 1.5))
    out = np.zeros(n)
    rng = np.random.default_rng(3)
    for ev in events:
        kind, t = ev[0], ev[1]
        i0 = int(t * SR)
        if i0 < 0 or i0 >= n:
            continue
        if kind == "tok":
            frac, mat = ev[2], ev[3]
            base = {"road": 260, "roof": 470, "stone": 390, "brick": 420, "plaster": 440, "gold": 880}.get(mat, 400)
            f = base * 2 ** (frac * 7 / 12)
            L = int(0.25 * SR)
            tt = np.arange(L) / SR
            env = np.exp(-tt * (34 if mat != "gold" else 9))
            sig = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(4 * np.pi * f * tt)) * env
            sig[:220] += rng.normal(0, 0.5, 220) * np.exp(-np.arange(220) / 40)
            amp = 0.16 if mat == "road" else 0.24
            seg = out[i0:i0 + L]
            seg += amp * sig[:len(seg)]
        elif kind == "chime":
            for k, f in enumerate((523.25, 659.25, 783.99, 1046.5)):
                j0 = i0 + int(k * 0.09 * SR)
                L = int(1.4 * SR)
                tt = np.arange(L) / SR
                sig = np.sin(2 * np.pi * f * tt) * np.exp(-tt * (3 if k == 3 else 9)) * 0.2
                seg = out[j0:j0 + L]
                seg += sig[:len(seg)]
        elif kind == "click":
            L = int(0.03 * SR)
            tt = np.arange(L) / SR
            seg = out[i0:i0 + L]
            seg += (0.10 * np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 200))[:len(seg)]
    out = out[:int(SR * dur)]
    return np.clip(out, -1, 1)


def render(n, slug, name, segs):
    os.makedirs(OUT, exist_ok=True)
    total = sum(s.dur for s in segs)
    events, t = [], 0.0
    for s in segs:
        events += [(e[0], e[1] + t) + tuple(e[2:]) for e in s.events if e[1] < s.dur + 0.01]
        t += s.dur
    wav = os.path.join(OUT, f"{n:02d}_{slug}.wav")
    pcm = (synth(events, total) * 32767).astype(np.int16)
    with wave.open(wav, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    mp4 = os.path.join(OUT, f"{n:02d}_{slug}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264",
                           "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-b:a", "128k",
                           "-ar", str(SR), "-ac", "2", "-shortest", mp4], stdin=subprocess.PIPE)
    nf = int(round(total * FPS))
    still = None
    for f in range(nf):
        tt = f / FPS
        acc = 0.0
        for s in segs:
            if tt < acc + s.dur or s is segs[-1]:
                break
            acc += s.dur
        img = Image.new("RGB", (W, H), (0, 0, 0))
        s.draw(img, tt - acc)
        band(img, n, name, s.tag, s.note, (f + 1) / nf)
        if s is segs[-1] and still is None and tt - acc >= s.dur * 0.6:
            still = img.copy()
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    os.remove(wav)
    still.save(os.path.join(OUT, f"{n:02d}_{slug}.png"))
    print(f"{n:02d} {slug}: {total:.1f} s -> {mp4}")
    return mp4


def plain_build(dur, t0=0.3, title_text="Market Row", ghost=False, ramp=None, beat=None, jitter=0.0,
                prelaid=(), after=None, hold_title=0.9, note_drop=False):
    b = Build(t0, dur - t0 - 1.2, ramp=ramp, beat=beat, jitter=jitter, prelaid=prelaid)

    def draw(img, t):
        scene(img, b.state(t), ghost=ghost)
        d = ImageDraw.Draw(img, "RGBA")
        dust(d, CAM, b, t)
        a = clamp(1 - (t - hold_title) / 0.4)
        title(img, title_text, alpha=a)
        counter(img, b.blocks(t), alpha=1 - a)
        if after:
            after(img, t, b)
    ev = b.events() + [("chime", b.end + 0.5)]
    return draw, ev, b


# --- 1. reverse-build cold open
def demo1():
    now_b = Build(2.2, 3.0, prelaid=())

    def now(img, t):
        if t < 1.6:
            scene(img, full())
            title(img, "Market Row")
        elif t < 2.0:
            k = (t - 1.6) / 0.4
            a = Image.new("RGB", (W, H)); scene(a, full())
            b = Image.new("RGB", (W, H)); scene(b, now_b.state(t))
            img.paste(Image.blend(a, b, k))
            title(img, "Market Row")
        else:
            scene(img, now_b.state(t))
            title(img, "Market Row", alpha=clamp(1 - (t - 3.0) / 0.4))
            counter(img, now_b.blocks(t), alpha=clamp((t - 3.0) / 0.4))
        if 2.0 <= t < 3.4:
            d = ImageDraw.Draw(img, "RGBA")
            text_c(d, 690, "seconds 2-3: nearly empty plot", F(22), fill=(255, 120, 110, 255))
            text_c(d, 720, "(where the analytics show viewers leave)", F(16, False), fill=(255, 200, 190, 255))

    rev_dur = 1.2
    pro_b = Build(rev_dur + 0.1, 3.4)
    n = len(CELLS)

    def pro(img, t):
        if t < rev_dur:
            st = {}
            for i in range(n):          # last piece leaves first, fast, lifting up and fading
                start = (n - 1 - i) / n * (rev_dur - 0.35)
                k = clamp((t - start) / 0.35)
                if k < 1:
                    st[i] = (k * 2.5, int(255 * (1 - k)))
            scene(img, st)
            title(img, "Market Row", sub="rewinding...")
        else:
            scene(img, pro_b.state(t))
            title(img, "Market Row", alpha=clamp(1 - (t - 2.0) / 0.4))
            counter(img, pro_b.blocks(t), alpha=clamp((t - 2.0) / 0.4))
        dust(ImageDraw.Draw(img, "RGBA"), CAM, pro_b, t)

    rev_ev = [("tok", (n - 1 - i) / n * (rev_dur - 0.35), 1 - i / n, "road") for i in range(0, n, 3)]
    return [Seg(5.2, "NOW", "Hero shot 1.6 s, dissolve, then an almost empty plot.", now,
                now_b.events()),
            Seg(4.8, "PROPOSED", "Open with the finished building un-building itself in 1 s: motion from frame 1, and the promise is shown.",
                pro, rev_ev + pro_b.events())]


# --- 2. ghost of the finished building
def demo2():
    a, ea, _ = plain_build(5.0)
    b, eb, _ = plain_build(5.0, ghost=True)
    return [Seg(5.0, "NOW", "You can't tell how big it will get, so there is no reason to wait.", a, ea),
            Seg(5.0, "PROPOSED", "A faint ghost of the finished build: every piece fills a visible hole. Viewers stay to see it complete.", b, eb)]


# --- 3. hook line in second 0
def demo3():
    bn = Build(1.8, 2.8)
    bp = Build(1.8, 2.8)

    def now(img, t):
        scene(img, full() if t < 1.4 else bn.state(t))
        title(img, "Market Row", alpha=clamp(1 - (t - 2.2) / 0.4))
        counter(img, bn.blocks(t), alpha=clamp((t - 2.2) / 0.4))

    def pro(img, t):
        scene(img, full() if t < 1.4 else bp.state(t))
        d = ImageDraw.Draw(img, "RGBA")
        k = smooth(t / 0.25)
        a = clamp(1 - (t - 2.2) / 0.4)
        if a > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            size = int(30 + 18 * k)
            text_c(dl, 110, f"{ROOMS} rooms.", F(size))
            text_c(dl, 110 + size + 8, "One at a time.", F(size), fill=(255, 226, 140, 255))
            text_c(dl, 230, "Market Row", F(22, False))
            _paste(img, lay, a)
        counter(img, bp.blocks(t), alpha=clamp((t - 2.2) / 0.4))
    return [Seg(5.0, "NOW", "The opening says only the name of the building.", now, bn.events()),
            Seg(5.0, "PROPOSED", "Frame 1 says what will happen, big, in under 6 words. The name moves under it.", pro,
                bp.events())]


# --- 4. speed ramp
def demo4():
    def ramp(u):                     # slow start, fast middle, slow last pieces (the landmark)
        return u + 0.7 * math.sin(2 * math.pi * u) / (2 * math.pi)

    def make(rp, dur):
        b = Build(0.3, dur, ramp=rp)

        def draw(img, t):
            scene(img, b.state(t))
            counter(img, b.blocks(t))
            d = ImageDraw.Draw(img, "RGBA")
            # pieces-per-second graph
            gx0, gx1, gy0, gy1 = 70, W - 70, 700, 790
            d.rectangle((gx0 - 8, gy0 - 30, gx1 + 8, gy1 + 10), fill=(0, 0, 0, 90))
            d.text((gx0, gy0 - 26), "pieces per second", font=F(14), fill=(255, 255, 255))
            pts = []
            for k in range(81):
                u = k / 80
                du = 1e-3
                rate = du * len(CELLS) / max(1e-6, ((rp(u + du) if rp else u + du) - (rp(u) if rp else u)) * dur) if u < 1 else None
                if rate is None:
                    rate = pts[-1][2] if pts else 0
                pts.append((u, 0, rate))
            mx = max(r for _, _, r in pts) * 1.15 if rp else 2 * pts[0][2]
            line = [(gx0 + (gx1 - gx0) * u, gy1 - (gy1 - gy0) * min(1, r / mx)) for u, _, r in pts]
            d.line(line, fill=(255, 226, 140), width=3)
            prog = clamp((t - 0.3) / dur)
            if rp:
                # time -> progress for the playhead: invert numerically
                us = np.linspace(0, 1, 400)
                ts = np.array([rp(u) for u in us])
                prog = float(np.interp(prog, ts, us))
            px = gx0 + (gx1 - gx0) * prog
            d.line((px, gy0, px, gy1), fill=(255, 255, 255, 200), width=2)
        return draw, b.events() + [("chime", b.end + 0.5)]
    a, ea = make(None, 4.6)
    b, eb = make(ramp, 3.4)
    return [Seg(6.0, "NOW", "An even pace: the middle of every Short feels the same as its start.", a, ea),
            Seg(5.0, "PROPOSED", "Ease in, rush the middle, slow down for the last landmark pieces. Same story in 25-30 s instead of 40+.",
                b, eb)]


# --- 5. landings on a beat
def demo5():
    a, ea, _ = plain_build(6.0, jitter=1.4)
    beat = 60 / 150 / 2              # eighth notes at 150 bpm
    bb = Build(0.3, 4.4, beat=beat)

    def b(img, t):
        scene(img, bb.state(t))
        dust(ImageDraw.Draw(img, "RGBA"), CAM, bb, t)
        counter(img, bb.blocks(t))
        d = ImageDraw.Draw(img, "RGBA")
        k = int(t / beat)
        for j in range(4):
            on = (k % 4) == j and t < bb.end + 0.1
            x = W / 2 - 60 + j * 40
            d.ellipse((x - 8, 740, x + 8, 756), fill=(255, 226, 140, 255) if on else (255, 255, 255, 70))
    eb = bb.events() + [("chime", bb.end + 0.5)]
    return [Seg(6.0, "NOW", "Pieces land at uneven gaps (roads are quicker, rooms slower). Listen: the toks stumble.", a, ea),
            Seg(6.0, "PROPOSED", "Snap every landing to a steady beat (here 150 bpm eighths). Same sounds, but it grooves: the ASMR channels do this.",
                b, eb)]


# --- 6. lights on at the end
def demo6():
    a, ea, ba = plain_build(6.5)
    bb = Build(0.3, 4.0)

    def b(img, t):
        night = smooth((t - 2.6) / 2.2) * 0.85
        def lights(c):
            return smooth((t - 4.6 - (c.x + c.z) * 0.12 - c.y * 0.05) / 0.25)
        scene(img, bb.state(t), night=night, lights=lights)
        dust(ImageDraw.Draw(img, "RGBA"), CAM, bb, t)
        counter(img, bb.blocks(t))
    eb = bb.events() + [("chime", 4.7)]
    return [Seg(6.5, "NOW", "It is golden hour from the first frame to the last: the end looks like the start.", a, ea),
            Seg(6.5, "PROPOSED", "Dusk falls while it builds; when the last piece lands the windows light up in a wave with the chime. A payoff to wait for.",
                b, eb)]


# --- 7. the finished build comes alive
def demo7():
    def make(alive):
        def draw(img, t):
            ex = []
            if alive:
                # windmill sails on the tower's front face
                def sails(d, t=t):
                    hx, hy = CAM.p(2.02, 3.55, 0.5)
                    for k in range(4):
                        ang = t * 1.6 + k * math.pi / 2
                        dx, dy = math.cos(ang), math.sin(ang)
                        L = 46
                        tip = (hx + dx * L, hy + dy * L)
                        side = (-dy * 7, dx * 7)
                        d.polygon([(hx, hy), tip, (tip[0] + side[0], tip[1] + side[1]),
                                   (hx + side[0] * 0.4, hy + side[1] * 0.4)], fill=(240, 236, 220, 255),
                                  outline=(110, 80, 60))
                    d.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=(90, 60, 40))
                ex.append((99, sails))

                def smoke(d, t=t):
                    bx, by = CAM.p(3.5, 2.4, 0.5)
                    for k in range(7):
                        age = (t * 0.6 + k / 7) % 1.0
                        r = 6 + age * 18
                        x = bx + math.sin(age * 5 + k) * 8 + age * 30
                        y = by - age * 150
                        d.ellipse((x - r, y - r, x + r, y + r), fill=(235, 235, 235, int(150 * (1 - age))))
                ex.append((99.5, smoke))

                def flag(d, t=t):
                    px, py = CAM.p(0.5, 2.4, 0.5)
                    d.line((px, py, px, py - 55), fill=(70, 50, 40), width=3)
                    pts = [(px + k * 6, py - 55 + 10 * (k / 6) * 0 + math.sin(t * 6 + k) * 3) for k in range(7)]
                    bot = [(x, y + 20) for x, y in pts[::-1]]
                    d.polygon(pts + bot, fill=(200, 60, 60))
                ex.append((99.2, flag))
            scene(img, full(), extra=ex)
            if alive:
                d = ImageDraw.Draw(img, "RGBA")
                for k in range(3):     # a cart on the road
                    pos = ((t * 0.5 + k / 3) % 1.0) * 6 - 1
                    box(d, CAM, pos, 0.15, 3.3, 0.35, 0.25, 0.3, (120, 80, 50))
            counter(img, TOTAL, label="Market Row")
        return draw
    return [Seg(5.0, "NOW", "The finale holds a still, finished building for 6 s.", make(False)),
            Seg(5.0, "PROPOSED", "Let the last seconds move: sails turn, chimney smoke, a flag, a cart on the road. It reads as a place, not a model.",
                make(True))]


# --- 8. scale reference
def demo8():
    def draw(img, t):
        scene(img, full())
        d = ImageDraw.Draw(img, "RGBA")
        k = smooth((t - 0.5) / 0.6)
        # a generic little person (2 blocks tall = 0.22 of a 9-block unit), not any game's character
        px, pz = 4.35, 1.5
        box(d, CAM, px, 0.15, pz, 0.05, 0.11, 0.05, (60, 70, 120))
        box(d, CAM, px, 0.26, pz, 0.05, 0.08, 0.05, (200, 80, 70))
        box(d, CAM, px, 0.34, pz, 0.05, 0.05, 0.05, (230, 190, 150))
        sx, sy = CAM.p(px + 0.03, 0.3, pz + 0.03)
        if k > 0:
            cx, cy, r = 400, 700, 62
            d.line((sx, sy, cx - r * 0.7, cy - r * 0.7), fill=(255, 255, 255, int(220 * k)), width=2)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(126, 176, 226, int(255 * k)),
                      outline=(255, 255, 255, int(255 * k)), width=3)
            if k > 0.9:
                big = Cam(cx, cy + 40, 300)
                box(d, big, 0, 0, 0, 0.05, 0.11, 0.05, (60, 70, 120))
                box(d, big, 0, 0.11, 0, 0.05, 0.08, 0.05, (200, 80, 70))
                box(d, big, 0, 0.19, 0, 0.05, 0.05, 0.05, (230, 190, 150))
            text_c(d, cy + r + 6, "you", F(18), x=cx - 16)
        k2 = smooth((t - 2.2) / 0.6)
        if k2 > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            text_c(dl, 640, "each piece = a 9x9x9 room", F(22))
            _paste(img, lay, k2)
        counter(img, TOTAL, label="Market Row")
    return [Seg(5.5, "PROPOSED", "Put a tiny person (2 blocks tall) on the road, ringed once. Size is what makes a build impressive, and a feed viewer can't tell it.",
                draw)]


# --- 9. before/after wipe
def demo9():
    def draw(img, t):
        a = Image.new("RGB", (W, H)); scene(a, {i: (0, 255) for i, c in enumerate(CELLS) if c.kind == "road" and i % 2})
        b = Image.new("RGB", (W, H)); scene(b, full())
        x = int(W * (0.5 + 0.42 * math.sin((t - 0.4) * 1.3))) if t > 0.4 else W
        img.paste(b)
        img.paste(a.crop((x, 0, W, H)), (x, 0))
        d = ImageDraw.Draw(img, "RGBA")
        d.line((x, 270, x, H - BAND), fill=(255, 255, 255), width=3)
        d.text((24, 640), "AFTER", font=F(22), fill=(255, 255, 255))
        d.text((W - 110, 640), "BEFORE", font=F(22), fill=(255, 255, 255))
        counter(img, TOTAL, label="Market Row")
    return [Seg(6.0, "PROPOSED", "Last 2-3 s: a before/after wipe across the frame, then the loop restarts. It is the most screenshotted, most shared frame type.",
                draw)]


# --- 10. one shared, growing town
def demo10():
    rnd = random.Random(4)
    lots = [(gx, gz) for gx in range(4) for gz in range(3)]
    town = {}
    for gx, gz in lots[:-1]:
        hgt = rnd.randint(1, 4)
        col = rnd.choice([(196, 186, 164), (176, 96, 72), (234, 228, 212), (150, 170, 140), (110, 120, 140)])
        town[(gx, gz)] = (hgt, col)

    def draw(img, t):
        z = smooth((t - 1.0) / 1.6)
        s = 34 * (1 - z) + 13 * z
        cam = Cam(W / 2 + 0 * z, 520 - 160 * z, s)
        sky(img)
        d = ImageDraw.Draw(img, "RGBA")
        P = cam.p
        d.polygon([P(-14, 0, -12), P(16, 0, -12), P(16, 0, 14), P(-14, 0, 14)], fill=(112, 158, 82))
        items = []
        for (gx, gz), (hgt, col) in town.items():
            ox, oz = gx * 7 - 18, gz * 6 - 12
            if (gx, gz) == (3, 2):
                continue
            items.append((ox + oz, ox, oz, hgt, col))
        items.sort()
        for _, ox, oz, hgt, col in items:
            if z > 0.02:
                a = int(255 * z)
                box(d, cam, ox - 1, 0, oz - 1, 6, 0.15, 5, (128, 128, 134), alpha=a)
                box(d, cam, ox, 0, oz, 4, hgt, 3, col, alpha=a)
        # the new build, in its lot (the front corner)
        d2 = ImageDraw.Draw(img, "RGBA")
        for c in sorted(CELLS, key=lambda c: c.x + c.y + c.z + (0.5 if c.kind == "road" else 1)):
            box(d2, cam, c.x, c.y, c.z, 1, c.h, 1, c.color)
        if z > 0.9:
            x0, y0 = cam.p(-1.2, 0, -1.2)
            x1, y1 = cam.p(5.2, 0, 4.2)
            pulse = 0.5 + 0.5 * math.sin(t * 6)
            d2.ellipse((x1 - 70, y0 - 40, x1 + 40, y1 + 10), outline=(255, 226, 140, int(120 + 120 * pulse)), width=3)
        counter(img, TOTAL, label="Market Row", alpha=1 - z)
        if z > 0.5:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            text_c(dl, 120, "Cape Haven", F(48))
            text_c(dl, 180, "building 12 of the town", F(22, False))
            _paste(img, lay, (z - 0.5) * 2)
    return [Seg(6.5, "PROPOSED", "Make every Short a new lot in ONE growing town. End by pulling back to the whole town. A series people follow, and a reason to subscribe.",
                draw)]


# --- 11. series branding
def tile(kind, seed, w=160, h=284):
    img = Image.new("RGB", (W, H))
    st = full() if kind != "empty" else {i: (0, 255) for i, c in enumerate(CELLS) if c.kind == "road" and i % 2}
    scene(img, st)
    return img.crop((0, 120, W, 120 + int(W * 16 / 9 * 0.85))).resize((w, h), Image.LANCZOS)


_tiles = {}


def tiles():
    if not _tiles:
        _tiles["full"] = tile("full", 0)
        _tiles["empty"] = tile("empty", 0)
    return _tiles


def demo11():
    names = ["Market Row", "Deepslate Foundry", "Cherry Gardens", "Canal Harbour", "Cathedral Close", "Copper Helix"]
    hues = [(40, 20), (10, 30), (0, 60), (20, 0), (50, 10), (0, 0)]

    def grid(img, t, branded):
        img.paste((22, 24, 30), (0, 0, W, H))
        d = ImageDraw.Draw(img, "RGBA")
        text_c(d, 30, "your channel, as a stranger sees it", F(20, False))
        T = tiles()
        for k in range(6):
            col, row = k % 3, k // 3
            x, y = 14 + col * 175, 80 + row * 330
            th = T["full"].copy()
            th = ImageEnhance.Color(th).enhance(0.7 + 0.15 * (k % 3))
            td = ImageDraw.Draw(th, "RGBA")
            if branded:
                td.rectangle((0, 0, 160, 34), fill=(46, 158, 92, 255))
                td.text((8, 7), f"QC TOWN #{k + 7}", font=F(16), fill=(255, 255, 255))
                for j, line in enumerate(wrap(td, names[k], F(17), 150)[:2]):
                    td.text((8, 228 + j * 20 - 20 * (len(wrap(td, names[k], F(17), 150)[:2]) - 1)), line,
                            font=F(17), fill=(255, 255, 255))
            else:
                f = [F(13, False), F(20), F(15)][k % 3]
                td.text((8, [10, 120, 240][k % 3]), names[k], font=f, fill=(255, 255, 255))
            img.paste(th, (x, y))
            d.text((x, y + 290), f"{[3.1, 1.2, 0.8, 5.4, 2.2, 1.0][k]}K views", font=F(13, False), fill=(170, 170, 180))
    return [Seg(4.0, "NOW", "Each Short looks like a one-off; nothing says 'this is a series you can binge'.",
                lambda img, t: grid(img, t, False)),
            Seg(4.0, "PROPOSED", "Same badge, colour, numbering and title spot on every Short (and in the video's own first frame). Shorts feed binge-viewers the series.",
                lambda img, t: grid(img, t, True))]


# --- 12. comment prompt
def demo12():
    def draw(img, t):
        def ghost_lot(d, ox, oz, hgt, lab, on):
            for y in range(hgt):
                for x in range(2):
                    for z in range(2):
                        box(d, CAM, ox + x, y, oz + z, 1, 1, 1, (220, 240, 255), alpha=60 if on else 25,
                            outline=(240, 250, 255, 200 if on else 80))
        k = int(t / 0.9) % 2
        scene(img, full())
        d = ImageDraw.Draw(img, "RGBA")
        if t > 0.6:
            ghost_lot(d, -1, 4.6, 3, "A", k == 0)
            ghost_lot(d, 5.2, -1.2, 1, "B", k == 1)
            ax, ay = CAM.p(0, 3.6, 5.6)
            bx, by = CAM.p(6.2, 1.6, -0.2)
            d.text((ax - 12, ay - 40), "A", font=F(36), fill=(255, 255, 255, 255 if k == 0 else 120))
            d.text((bx - 12, by - 40), "B", font=F(36), fill=(255, 255, 255, 255 if k == 1 else 120))
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            text_c(dl, 110, "What goes next door?", F(36))
            text_c(dl, 160, "A: a clock tower    B: a market hall", F(20, False))
            text_c(dl, 196, "comment A or B", F(24), fill=(255, 226, 140, 255))
            _paste(img, lay, smooth((t - 0.6) / 0.4))
        else:
            counter(img, TOTAL, label="Market Row")
    return [Seg(6.0, "PROPOSED", "The last 2 s ask a one-letter question about the NEXT build, and the next Short builds the winner. Comments are a strong signal; one letter is easy to type.",
                draw)]


# --- 13. hidden gold block
def demo13():
    cells = [Cell(c.x, c.y, c.z, c.kind, c.h, c.color, c.blocks) for c in CELLS]
    gi = [i for i, c in enumerate(cells) if c.kind == "plaster"][1]
    cells[gi] = Cell(cells[gi].x, cells[gi].y, cells[gi].z, "gold")
    b = Build(1.4, 4.0, cells=cells)

    def draw(img, t):
        scene(img, b.state(t), cells=cells)
        dust(ImageDraw.Draw(img, "RGBA"), CAM, b, t)
        if t < 1.6:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            text_c(dl, 120, "One gold block", F(42))
            text_c(dl, 172, "is hidden in this build.", F(28, False))
            text_c(dl, 214, "Spot it?", F(28), fill=(255, 226, 140, 255))
            _paste(img, lay, 1)
        else:
            counter(img, b.blocks(t))
        if t > 6.0:
            c = cells[gi]
            x, y = CAM.p(c.x + 0.6, c.y + 0.6, c.z + 0.6)
            r = 34 + 6 * math.sin(t * 8)
            ImageDraw.Draw(img, "RGBA").ellipse((x - r, y - r, x + r, y + r), outline=(255, 226, 140), width=4)
    ev = b.events() + [("chime", b.end + 0.5)]
    return [Seg(7.5, "PROPOSED", "A challenge in frame 1, the answer ringed at the very end. People rewatch to find it (the loop counts as views) and argue in the comments.",
                draw, ev)]


# --- 14. phone-first grade
def demo14():
    base = Image.new("RGB", (W, H))
    scene(base, full(), haze=0.22)
    graded = ImageEnhance.Contrast(base).enhance(1.35)
    graded = ImageEnhance.Color(graded).enhance(1.3)
    graded = graded.filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.35 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.7)) ** 2)
    g = (np.asarray(graded, float) * vig[..., None]).clip(0, 255).astype(np.uint8)
    graded = Image.fromarray(g)

    def draw(img, t):
        x = int(W * (0.5 + 0.38 * math.sin(t * 1.2)))
        img.paste(base)
        img.paste(graded.crop((x, 0, W, H)), (x, 0))
        d = ImageDraw.Draw(img, "RGBA")
        d.line((x, 0, x, H), fill=(255, 255, 255), width=3)
        d.text((20, 300), "as rendered", font=F(18), fill=(255, 255, 255))
        d.text((W - 150, 300), "phone grade", font=F(18), fill=(255, 255, 255))
        counter(img, TOTAL, label="Market Row")
        # a feed-size copy, which is how it is judged
        small = img.resize((W // 4, H // 4), Image.LANCZOS)
        img.paste(small, (W - W // 4 - 14, 330))
        d.rectangle((W - W // 4 - 14, 330, W - 14, 330 + H // 4), outline=(255, 255, 255), width=2)
    return [Seg(6.0, "PROPOSED", "A final grade for small screens: more contrast and colour, a little sharpening, a soft vignette. Hazy golden light goes grey at thumbnail size.",
                draw)]


# --- 15. cover frame
def demo15():
    T = tiles()

    def feed(img, t, good):
        img.paste((22, 24, 30), (0, 0, W, H))
        d = ImageDraw.Draw(img, "RGBA")
        text_c(d, 30, "Shorts shelf / search results", F(20, False))
        for k in range(4):
            col, row = k % 2, k // 2
            x, y = 40 + col * 250, 80 + row * 360
            if k == 1:
                th = (T["full"] if good else T["empty"]).copy().resize((210, 336))
                td = ImageDraw.Draw(th, "RGBA")
                if good:
                    td.rectangle((0, 0, 210, 74), fill=(0, 0, 0, 90))
                    td.text((10, 6), "Market Row", font=F(26), fill=(255, 255, 255))
                    td.text((10, 40), "builds itself", font=F(22), fill=(255, 226, 140))
                    td.text((10, 300), f"{TOTAL:,} blocks", font=F(16), fill=(255, 255, 255))
                img.paste(th, (x, y))
                pulse = 0.5 + 0.5 * math.sin(t * 5)
                d.rectangle((x - 3, y - 3, x + 213, y + 339), outline=(255, 226, 140, int(140 + 110 * pulse)), width=3)
            else:
                d.rounded_rectangle((x, y, x + 210, y + 336), 8, fill=(48, 50, 60))
                d.text((x + 14, y + 300), "other video", font=F(15, False), fill=(150, 150, 160))
    return [Seg(4.0, "NOW", "The cover (shelves, search, the channel page) is whatever frame is picked: often an early, bare one.",
                lambda img, t: feed(img, t, False)),
            Seg(4.0, "PROPOSED", "qcshorts writes a cover.png: the finished build, tight, with 2-4 big words. Set it as the cover on upload every time.",
                lambda img, t: feed(img, t, True))]


# --- 16. searchable title, description, hashtags
def demo16():
    def card(img, t, fields):
        img.paste((242, 242, 246), (0, 0, W, H))
        d = ImageDraw.Draw(img, "RGBA")
        d.text((24, 30), "Upload details", font=F(26), fill=(30, 30, 40))
        y = 90
        shown = t * 38
        for label, value in fields:
            d.text((24, y), label, font=F(15), fill=(110, 110, 120))
            y += 24
            n = int(clamp(shown, 0, len(value)))
            shown -= len(value)
            lines = wrap(d, value[:n] if n else " ", F(20, False), W - 70)
            box_h = max(1, len(wrap(d, value, F(20, False), W - 70))) * 28 + 20
            d.rounded_rectangle((20, y, W - 20, y + box_h), 8, fill=(255, 255, 255), outline=(200, 200, 210))
            for j, line in enumerate(lines):
                d.text((34, y + 10 + j * 28), line, font=F(20, False), fill=(20, 20, 30))
            y += box_h + 22
    now = [("Title", "Market Row"), ("Description", "")]
    pro = [("Title", "This Minecraft town builds itself, one room at a time"),
           ("Description", f"Market Row: {ROOMS} rooms, {ROADS} road pieces, {TOTAL:,} blocks, placed in build order. Built in Create: Above & Beyond (1.20.1). Which should I build next?"),
           ("Hashtags", "#minecraft #minecraftbuilding #satisfying #timelapse #create")]
    return [Seg(3.0, "NOW", "The title is the building's name: nobody searches for it, and it does not say what the video is.",
                lambda img, t: card(img, t, now)),
            Seg(7.5, "PROPOSED", "Title = what happens + the words people search ('Minecraft', 'builds itself'), name in the description, 3-5 hashtags. Generated per build from the plan.",
                lambda img, t: card(img, t, pro))]


# --- 17. one render, three platforms
def demo17():
    base = Image.new("RGB", (W, H))
    scene(base, full())
    counter(base, TOTAL, label="Market Row")
    zones = [("YouTube Shorts", [(0, 0, W, 60), (W - 70, 380, W, H), (0, H - 150, W, H)]),
             ("TikTok", [(0, 0, W, 80), (W - 75, 330, W, H), (0, H - 180, W, H)]),
             ("Instagram Reels", [(0, 0, W, 70), (W - 70, 420, W, H), (0, H - 200, W, H)])]

    def draw(img, t):
        k = min(2, int(t / 2.0))
        img.paste(base)
        d = ImageDraw.Draw(img, "RGBA")
        name, rects = zones[k]
        for r in rects:
            d.rectangle(r, fill=(220, 40, 40, 90), outline=(255, 90, 90, 200))
        d.rounded_rectangle((W / 2 - 120, 300, W / 2 + 120, 340), 8, fill=(0, 0, 0, 160))
        text_c(d, 306, name, F(22))
        for j, (lab, on) in enumerate((("45 s", True), ("30 s cut", k >= 1), ("15 s cut", k >= 2))):
            x = 70 + j * 140
            d.rounded_rectangle((x, 660, x + 120, 694), 8, fill=(46, 158, 92, 230) if on else (0, 0, 0, 90))
            d.text((x + 18, 666), lab, font=F(18), fill=(255, 255, 255))
    return [Seg(6.0, "PROPOSED", "Same frames, cut for TikTok and Reels too (their buttons cover different strips), plus 30 s and 15 s cuts. Three feeds and A/B lengths for the price of one render.",
                draw)]


# --- 18. weather / season in the finale
def demo18():
    flakes = [(random.Random(k).uniform(0, W), random.Random(k + 99).uniform(0, H), random.Random(k + 7).uniform(1.5, 3.5))
              for k in range(160)]

    def make(on):
        def draw(img, t):
            snow = smooth((t - 0.8) / 3.0) if on else 0
            scene(img, full(), snow=snow)
            if on:
                d = ImageDraw.Draw(img, "RGBA")
                for x, y, r in flakes:
                    yy = (y + t * 60 * r) % (H - BAND)
                    xx = x + math.sin(t + y) * 10
                    d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 255, 255, 220))
            counter(img, TOTAL, label="Alpine Village")
        return draw
    return [Seg(4.0, "NOW", "Same weather in every Short.", make(False)),
            Seg(5.0, "PROPOSED", "A weather/season beat matched to the build in the finale: snow on the alpine village, petals in the cherry gardens, rain on the canal. Gives each Short its own mood.",
                make(True))]


# --- 19. cutaway
def demo19():
    def draw(img, t):
        k = smooth((t - 0.8) / 1.6)
        cut = 4 - k * 2 if t > 0.8 else None
        scene(img, full(), cut=cut)
        counter(img, TOTAL, label="Market Row")
        if k > 0.95:
            d = ImageDraw.Draw(img, "RGBA")
            text_c(d, 650, "inside", F(22))
    return [Seg(5.5, "PROPOSED", "Before the loop: slice the front half away for 2 s to show the furnished rooms. 'What is inside' is the question every build Short gets.",
                draw)]


# --- 20. measure and iterate
def demo20():
    def draw(img, t):
        img.paste((22, 24, 30), (0, 0, W, H))
        d = ImageDraw.Draw(img, "RGBA")
        text_c(d, 30, "Retention: same build, two openings", F(20))
        text_c(d, 56, "(illustrative numbers)", F(14, False), fill=(160, 160, 170, 255))
        gx0, gx1, gy0, gy1 = 60, W - 30, 110, 430
        d.line((gx0, gy1, gx1, gy1), fill=(120, 120, 130), width=2)
        d.line((gx0, gy0, gx0, gy1), fill=(120, 120, 130), width=2)
        for v in (25, 50, 75, 100):
            y = gy1 - (gy1 - gy0) * v / 100
            d.text((18, y - 8), f"{v}%", font=F(12, False), fill=(150, 150, 160))
        d.text((gx1 - 40, gy1 + 6), "40 s", font=F(12, False), fill=(150, 150, 160))
        def curve(drop, tail):
            return [(gx0 + (gx1 - gx0) * u, gy1 - (gy1 - gy0) * (100 * (1 - drop * smooth(u * 6)) * (1 - tail * u)) / 100)
                    for u in np.linspace(0, 1, 120)]
        k = clamp(t / 3.0)
        n = max(2, int(120 * k))
        d.line(curve(0.42, 0.35)[:n], fill=(170, 170, 180), width=3)
        d.line(curve(0.22, 0.30)[:n], fill=(46, 200, 110), width=3)
        if k > 0.3:
            d.text((gx0 + 220, gy1 - 120), "A: hero + dissolve", font=F(15), fill=(190, 190, 200))
            d.text((gx0 + 220, gy0 + 40), "B: rewind open", font=F(15), fill=(46, 200, 110))
        rows = [("video", "open", "ghost", "length", "kept @3s"),
                ("market_row_a", "hero", "off", "44 s", "58%"),
                ("market_row_b", "rewind", "on", "28 s", "78%"),
                ("foundry", "rewind", "on", "30 s", "...")]
        y = 480
        for j, row in enumerate(rows):
            if t < 3.0 + j * 0.5:
                break
            for c, cell in enumerate(row):
                d.text((24 + c * 104, y), cell, font=F(14 if j else 14, j > 0 and False or j == 0),
                       fill=(255, 255, 255) if j == 0 else (210, 214, 224))
            y += 30
        if t > 5.2:
            text_c(d, 640, "one change per batch, keep the winner", F(20), fill=(255, 226, 140, 255))
    return [Seg(7.0, "PROPOSED", "Change one thing per batch and log it: qcshorts writes the settings to report.json; paste YouTube's 'viewed vs swiped away' and kept-at-3 s beside them.",
                draw)]


DEMOS = [
    (1, "rewind_open", "Rewind cold open", demo1),
    (2, "ghost_outline", "Ghost of the finished build", demo2),
    (3, "hook_line", "A hook line in second 0", demo3),
    (4, "speed_ramp", "Speed ramp, shorter cut", demo4),
    (5, "beat_grid", "Land on a beat", demo5),
    (6, "lights_on", "Dusk falls, lights come on", demo6),
    (7, "alive_finale", "The finished build comes alive", demo7),
    (8, "scale_figure", "Show the scale", demo8),
    (9, "before_after", "Before/after wipe", demo9),
    (10, "growing_town", "One growing town", demo10),
    (11, "series_badge", "Series branding", demo11),
    (12, "next_vote", "Vote on the next build", demo12),
    (13, "gold_block", "Hidden gold block", demo13),
    (14, "phone_grade", "Grade for phone screens", demo14),
    (15, "cover_frame", "A designed cover frame", demo15),
    (16, "search_title", "Searchable title and tags", demo16),
    (17, "three_platforms", "One render, three platforms", demo17),
    (18, "weather", "Weather in the finale", demo18),
    (19, "cutaway", "Cutaway: what's inside", demo19),
    (20, "measure", "Measure, change one thing", demo20),
]


def main():
    want = {int(a) for a in sys.argv[1:]} or {d[0] for d in DEMOS}
    made = []
    for n, slug, name, fn in DEMOS:
        if n in want:
            made.append(render(n, slug, name, fn()))
    if len(want) == len(DEMOS):
        lst = os.path.join(OUT, "list.txt")
        with open(lst, "w") as f:
            for m in made:
                f.write(f"file '{os.path.abspath(m)}'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c", "copy", os.path.join(OUT, "reel.mp4")], check=True)
        os.remove(lst)
        stills = [Image.open(os.path.join(OUT, f"{n:02d}_{s}.png")).resize((W // 3, H // 3)) for n, s, _, _ in DEMOS]
        sheet = Image.new("RGB", (5 * W // 3, 4 * H // 3))
        for k, im in enumerate(stills):
            sheet.paste(im, ((k % 5) * W // 3, (k // 5) * H // 3))
        sheet.save(os.path.join(OUT, "sheet.png"))
        print("reel ->", os.path.join(OUT, "reel.mp4"))


if __name__ == "__main__":
    main()
