"""qcpresets.py: every QC Shorts build's block choices as QCCore presets (#130, step 3).

QCCore's block chooser offers the batches' styles as presets the player loads into a style and
then changes role by role.  They used to be typed in by hand (16, from 8 builds); this reads
them from the builds themselves: each `builds/qc_*.py` is planned (not saved), and every style
its buildings and roads use becomes one preset, named `<build>_<the dict's variable name>`
(`brickworks_house`, `castle_keep`), in the order the plan uses them.  Same dict twice in one
build: one preset.  A building preset also names the template its build first used it on,
which QCCore's preset screen shows it on.  The decor styles are left out (QCCore has no decor presets yet).

Ids: the builds' own, except Create's `create:framed_glass`, which is `minecraft:glass` in
QCCore (vanilla only); any other id outside `minecraft:` leaves its role unset (the player
picks it), never a stand-in.

    python3 quarterchunk/qcpresets.py      # -> QCCore common/src/main/resources/qccore/presets.json
    python3 quarterchunk/qcpresets.py --out FILE

Re-run after adding builds, then `./gradlew build` in QCCore (PresetsTest checks every preset).
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import importlib
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(TREE, "builds"), TREE]

from qckit import qcplan                                            # noqa: E402

DEFAULT_OUT = os.path.expanduser(
    "~/Projects/QCCore/common/src/main/resources/qccore/presets.json")
SWAP = {"create:framed_glass": "minecraft:glass"}


def vanilla(blocks: dict) -> tuple[dict, list]:
    """The roles with vanilla ids only (Create's framed glass swapped), and the roles left out."""
    out, dropped = {}, []
    for role, v in qcplan.style_blocks(blocks).items():
        ids = []
        for part in v.split(","):
            block, _, share = part.partition("=")
            block = SWAP.get(block, block)
            if not block.startswith("minecraft:"):
                break
            ids.append(f"{block}={share}" if share else block)
        else:
            out[role] = ",".join(ids)
            continue
        dropped.append(role)
    return out, dropped


def var_name(mod, blocks):
    """The module-level name the build gave this dict, or None."""
    for k, v in vars(mod).items():
        if v is blocks and k.isupper():
            return k.lower()
    return None


def presets_of(module_name):
    with contextlib.redirect_stdout(io.StringIO()):
        mod = importlib.import_module(module_name)
        if not hasattr(mod, "plan"):
            return []
        p = mod.plan()
    build = module_name[3:]                       # qc_castle -> castle
    out, seen = [], set()
    # a building's blocks carry its soften() column roles (#161); its name is the dict's it came from
    styles = [("building", spec["blocks"], spec["label"], spec["template_name"],
               spec.get("named_blocks", spec["blocks"])) for spec in p.buildings.values()]
    styles += [("road", blocks, f"road:{qcplan._safe(ch)}", None, blocks)
               for ch, blocks in p.road_blocks.items()]
    for kind, blocks, label, template, named in styles:
        flat, dropped = vanilla(blocks)
        key = (kind, tuple(sorted(flat.items())))
        if key in seen or not flat:
            continue
        seen.add(key)
        var = var_name(mod, named)
        # a dict made inline has no name: the map letter and template (copper_helix_a_tower)
        name = f"{build}_{var}" if var else f"{build}_{label.replace(':', '_').lower()}"
        source = f"{module_name}.py {var.upper() if var else label}"
        if dropped:
            source += f" (left unset: {', '.join(dropped)})"
        pr = {"name": name, "kind": kind, "source": source, "blocks": flat}
        if template:
            pr["template"] = template               # the template the build first used it on
        out.append(pr)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args(argv)
    presets, names = [], set()
    for f in sorted(glob.glob(os.path.join(TREE, "builds", "qc_*.py"))):
        for pr in presets_of(os.path.basename(f)[:-3]):
            base, n = pr["name"], 2
            while pr["name"] in names:           # two dicts, one name: number the second
                pr["name"] = f"{base}_{n}"
                n += 1
            names.add(pr["name"])
            presets.append(pr)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump({"presets": presets}, f, indent=1)
        f.write("\n")
    kinds = {k: sum(1 for p in presets if p["kind"] == k) for k in ("building", "road")}
    print(f"{len(presets)} presets ({kinds}) -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
