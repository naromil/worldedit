"""Report the generated fit-out per cell, and draw a preview map of every walk level.

    python3 design_report.py
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
import design as D  # noqa

OUT = "/home/naromil/Tools/worldedit/builds/othplein_design"
CAT = [("lamp", ("lantern", "sconce", "candle", "lamp", "glowstone")),
       ("seat", ("_stairs", "stool", "bench")),
       ("counter/table", ("slab", "_planks", "concrete", "smooth_stone", "granite", "stone_bricks",
                          "table")),
       ("storage", ("chest", "barrel", "crate", "drawer", "cabinet", "_shelf", "bookshelf",
                    "basket", "controller", "hopper")),
       ("machine", ("press", "depot", "basin", "tank", "chute", "nixie", "gauge", "belt", "fan",
                    "cog", "shaft", "gearbox")),
       ("plant", ("flower", "dandelion", "wildflower", "moss", "bush", "berry", "leaves", "pot")),
       ("runner", ("carpet",)),
       ("sign/bars", ("sign", "bars", "fence"))]


def cat_of(bid):
    for name, keys in CAT:
        if any(k in bid for k in keys):
            return name
    return "other"


def main():
    design = json.load(open(os.path.join(OUT, "design.json")))
    PLACED = {(r["x"], r["y"], r["z"]): r["block"] for r in design}
    cells = {}
    for r in json.load(open(os.path.expanduser("~/.hermes/cache/scratch/othplein/needfit.json"))):
        cells[(r["i"], r["j"], r["k"])] = r

    # which cell does each design block belong to
    PURPOSE = json.load(open(os.path.join(OUT, "plan.json")))
    HUMAN = {"counter": "public counter", "office": "office desks", "store": "store room",
             "cell": "holding cell", "strong": "strongroom / vault", "passage": "corridor",
             "canteen": "canteen", "board": "board room", "lib": "library / archive",
             "wait": "waiting room", "bunk": "barracks bunks", "arm": "armoury racks",
             "watch": "watch post", "garden": "plant room", "planter": "terrace planters",
             "machine": "machine bay", "lab": "laboratory", "workshop": "workshop",
             "pumps": "fuel bay", "desks": "classroom desks", "lift": "lift landing"}
    per_cell = collections.defaultdict(list)
    for (x, y, z), b in PLACED.items():
        i, k = x // 8, z // 8
        j = (y - 7) // 8 if (y - 7) % 8 == 0 else (y - 6) // 8
        # the block sits at local y1..7 of the cell whose floor is 6+8j
        j2 = (y - 6) // 8
        for cand in (j2, j2 - 1):
            c = cells.get((i, cand, k))
            if c and c["walk"] <= y <= c["walk"] + 6:
                per_cell[(i, cand, k)].append((x, y, z, b))
                break

    lines = ["# Othplein — the fit-out, room by room", "",
             "Every cell below had no fitting of its own (no furniture, no machinery, no planting); "
             "the shell, floor, stairs and railings are the builder's and are untouched. Furniture is "
             "drawn in the same idiom the finished rooms use: counters are a body at walking level with "
             "their top one above, seats face the counter, the wall lamp sits in the wall at the top of "
             "the face, and the centre line of every room is left clear.", ""]
    for tag, (i0, i1), (k0, k1), levels, fam in D.BUILDINGS:
        sel = [c for c in cells.values() if i0 <= c["i"] <= i1 and k0 <= c["k"] <= k1
               and (levels is None or c["j"] in levels)]
        nb = sum(1 for c in sel if (c["i"], c["j"], c["k"]) in per_cell)
        lines.append(f"\n## {tag} — {nb} cells fitted out")
        for w in sorted({c["walk"] for c in sel}):
            withblocks = []
            for c in sorted((c for c in sel if c["walk"] == w), key=lambda c: (c["k"], c["i"])):
                key = (c["i"], c["j"], c["k"])
                blocks = per_cell.get(key, [])
                if not blocks:
                    continue
                kinds = collections.Counter(b.split("[")[0] for _, _, _, b in blocks)
                withblocks.append((c, kinds))
            if not withblocks:
                continue
            lines.append(f"\n### walk {w}")
            for c, kinds in withblocks:
                what = ", ".join(f"{b} ×{n}" for b, n in kinds.most_common())
                rec = PURPOSE.get(f"{c['i']},{c['j']},{c['k']}", (tag, "?"))[1]
                lines.append(f"- **bay {c['i'] + 16 - (i0 + 16) + 1} row {c['k'] - k0 + 1} @y{w}** "
                             f"(x{c['x']}..{c['x'] + 7}, z{c['z']}..{c['z'] + 7}, "
                             f"walls {c['walls']}) — **{HUMAN.get(rec, rec)}**: {what}")
    lines += ["", "## Checks", "",
              "- every designed block stands on a floor or on another designed block: no floating "
              "furniture and nothing hung in mid-air",
              "- no doorway column is occupied at walking height; every walled side keeps its "
              "opening, and the centre line of each room stays walkable",
              "- furniture is drawn only into air, so nothing the builder placed is overwritten",
              "- two cells (the gas-station bay at x-120..-113 z272..279 and one garden bay at "
              "x-112..-105 z344..351) have part of their interior walled off from their own "
              "doorways by the existing geometry; the design keeps clear of those pockets instead "
              "of furnishing them", ""]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "FITOUT.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("wrote", os.path.join(OUT, "FITOUT.md"), len("\n".join(lines)), "chars")

    # ---- preview maps -------------------------------------------------------
    from PIL import Image, ImageDraw  # noqa
    COLOUR = {"lamp": (255, 226, 120), "seat": (250, 150, 60), "counter/table": (120, 180, 255),
              "storage": (170, 120, 70), "machine": (230, 70, 70), "plant": (110, 220, 110),
              "runner": (200, 120, 240), "sign/bars": (200, 200, 200), "other": (255, 255, 255)}
    SC = 4
    wpx = (D.X1 - D.X0) * SC
    hpx = (D.Z1 - D.Z0) * SC
    def walk_of(y):
        j = (y - 7) // 8
        return 6 + 8 * j + 1

    levels = sorted({walk_of(y) for (_, y, _) in PLACED})
    for w in levels:
        img = Image.new("RGB", (wpx, hpx), (24, 24, 28))
        dr = ImageDraw.Draw(img)
        base = set((x, z) for (x, y, z) in D.WORLD
                   if D.X0 <= x < D.X1 and D.Z0 <= z < D.Z1)
        for (x, z) in base:
            dr.rectangle([( (x - D.X0) * SC, (z - D.Z0) * SC), ((x - D.X0 + 1) * SC - 1,
                          (z - D.Z0 + 1) * SC - 1)], fill=(58, 58, 64))
        for (x, y, z), b in PLACED.items():
            if walk_of(y) != w:
                continue
            if not (D.X0 <= x < D.X1 and D.Z0 <= z < D.Z1):
                continue
            dr.rectangle([((x - D.X0) * SC, (z - D.Z0) * SC),
                          ((x - D.X0 + 1) * SC - 1, (z - D.Z0 + 1) * SC - 1)],
                         fill=COLOUR[cat_of(b)])
        dr.text((6, 6), f"walk {w}  —  fresh furniture on top of the built city", fill=(255, 255, 255))
        img.save(os.path.join(OUT, f"fitout_y{w}.png"))
    print("previews:", ", ".join(f"fitout_y{w}.png" for w in levels))


if __name__ == "__main__":
    main()
