"""qcpower.py — the battery guard for renders (user, 2026-12-07: "do not rerun when I am on battery").

A Shorts batch renders for hours, so qcshorts refuses to *start* a render on battery power and,
if the charger is pulled mid-render, stops Blender cleanly between frames: finished frames stay,
so a rerun on AC resumes where it stopped. `--on-battery` overrides both.

Power comes from `/sys/class/power_supply/*/{type,online,status}` (supplies with scope Device,
such as a wireless mouse's battery, are skipped):
  - a Mains/USB supply that is online      -> AC
  - else a Battery whose status is Discharging -> battery
  - else a Mains/USB supply exists, all offline -> battery
  - anything else, including no power-supply info at all (desktops, containers) -> AC

The guard talks to Blender through a stop file: `Watch` polls about every 30 s and, once on
battery, creates the file; `bl_render.py` looks for it (env QC_STOP_FILE) before each frame and
returns when it is there.
"""
from __future__ import annotations

import os
import threading

ROOT = "/sys/class/power_supply"
POLL_S = 30.0
STOP_ENV = "QC_STOP_FILE"
EXTERNAL = {"mains", "usb", "usb_c", "usb_pd", "usb_dcp", "usb_cdp", "usb_aca", "wireless"}


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def supplies(root=ROOT):
    """-> [(name, type, online, status)] for every supply under root (empty when there is none)."""
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return []
    out = []
    for n in names:
        d = os.path.join(root, n)
        if _read(os.path.join(d, "scope")).lower() == "device":      # a mouse's or pad's own battery
            continue
        out.append((n, _read(os.path.join(d, "type")).lower(), _read(os.path.join(d, "online")),
                    _read(os.path.join(d, "status")).lower()))
    return out


def on_battery(root=ROOT):
    """True only when the machine is known to run on its battery; unknown counts as AC."""
    found = supplies(root)
    external = [s for s in found if s[1] in EXTERNAL]
    if any(s[2] == "1" for s in external):
        return False
    if any(s[1] == "battery" and s[3] == "discharging" for s in found):
        return True
    return bool(external) and all(s[2] == "0" for s in external)


def describe(root=ROOT):
    found = supplies(root)
    if not found:
        return "no power-supply info (counted as AC)"
    return ", ".join(f"{n}: {t or '?'}" + (f" online={o}" if o else "") + (f" {s}" if s else "")
                     for n, t, o, s in found)


class Watch:
    """While running, check the power every `interval` seconds; on battery, create `stop_file`
    (once) so the renderer stops before its next frame. `.tripped` says whether it did."""

    def __init__(self, stop_file, root=ROOT, interval=None):
        self.stop_file, self.root = stop_file, root
        self.interval = POLL_S if interval is None else interval
        self.tripped = False
        self._done = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._done.wait(self.interval):
            if on_battery(self.root):
                with open(self.stop_file, "w") as f:
                    f.write("on battery\n")
                self.tripped = True
                return

    def __enter__(self):
        if os.path.exists(self.stop_file):
            os.remove(self.stop_file)
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._done.set()
        self._thread.join()
        if os.path.exists(self.stop_file):
            os.remove(self.stop_file)
        return False
