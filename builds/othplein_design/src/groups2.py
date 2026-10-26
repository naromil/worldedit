"""Group the unfurnished cells into stacks and print them compactly, with content class."""
from __future__ import annotations

import collections
import json
import os

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
rows = json.load(open(os.path.join(SCRATCH, "unfurnished.json")))
cells = {(r["i"], r["j"], r["k"]): r for r in rows}


def coarse(f):
    for k, v in (("prismarine", "prismarine"), ("sandstone", "sandstone"),
                 ("deepslate", "deepslate"), ("granite", "granite"), ("diorite", "diorite"),
                 ("limestone", "limestone"), ("concrete", "concrete"), ("sheet_metal", "metal"),
                 ("plating", "metal"), ("industrial_iron", "metal"), ("stone_brick", "stone"),
                 ("smooth_stone", "stone"), ("obsidian", "obsidian"), ("basalt", "basalt"),
                 ("sandstone", "sandstone"), ("spruce", "wood"), ("dark_oak", "wood"),
                 ("plank", "wood"), ("log", "wood"), ("quartz", "quartz")):
        if k in f:
            return v
    if any(p in f for p in ("stone_path", "stone_crushed", "stone_squares", "connecting",
                            "small_tiles", "cobblestone", "asphalt", "tiles", "waves")):
        return "paving"
    return "other:" + f


def cls(r):
    if r["n_blocks"] == 0:
        return "bare"
    b = " ".join(r["blocks"])
    if any(k in b for k in ("track", "asphalt", "guard_rail", "catwalk")):
        return "infra"
    if r["n_blocks"] > 20:
        return "heavy-shell"
    return "shell"


unf = [r for r in rows if r["n_furn"] == 0 and not r["stairbay"]]
empty = {(r["i"], r["j"], r["k"]) for r in unf}
seen, groups = set(), []
for r in sorted(unf, key=lambda r: (r["j"], r["k"], r["i"])):
    key = (r["i"], r["j"], r["k"])
    if key in seen:
        continue
    comp, stack = [], [key]
    seen.add(key)
    while stack:
        cur = stack.pop()
        comp.append(cur)
        ci, cj, ck = cur
        for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for dj in (-2, -1, 0, 1, 2):
                nb = (ci + di, cj + dj, ck + dk)
                if nb in empty and nb not in seen and \
                        coarse(cells[nb]["fmat"]) == coarse(cells[cur]["fmat"]):
                    seen.add(nb)
                    stack.append(nb)
    groups.append(sorted(comp))

groups.sort(key=lambda comp: (-len(comp), cells[comp[0]]["walk"]))
print(f"# unfurnished cells {len(unf)} in {len(groups)} stacks\n")
for n, comp in enumerate(groups, 1):
    rs = [cells[t] for t in comp]
    isets = sorted({r["i"] for r in rs})
    ksets = sorted({r["k"] for r in rs})
    fm = collections.Counter(coarse(r["fmat"]) for r in rs)
    cl = collections.Counter(cls(r) for r in rs)
    print(f"### S{n}: {len(rs)} cells | x {8*min(isets)}..{8*max(isets)+8} "
          f"z {8*min(ksets)}..{8*max(ksets)+8} | families {dict(fm)} | classes {dict(cl)}")
    bywal = collections.defaultdict(list)
    for r in rs:
        bywal[r["walk"]].append(r)
    for w in sorted(bywal):
        line = []
        for r in sorted(bywal[w], key=lambda r: (r["k"], r["i"])):
            b = r["blocks"]
            inside = ",".join(f"{k.split(':')[-1]}x{v}" for k, v in list(b.items())[:2])
            line.append(f"[b{isets.index(r['i'])+1}r{ksets.index(r['k'])+1} "
                        f"x{r['x']},z{r['z']} w{r['walls']} {cls(r)}"
                        + (f" {inside}" if inside else "") + "]")
        print(f"   y{w}: " + " ".join(line))
    print()
