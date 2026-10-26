"""Building-by-building fit-out brief: every cell of each named building, with its status.

Emits ~/Tools/worldedit/builds/OTHPLEIN_FITOUT_BRIEF.md
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from buildings import Cell, base  # noqa

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
OUT = os.path.expanduser("~/Tools/worldedit/builds/OTHPLEIN_FITOUT_BRIEF.md")
SIDES = ("N", "E", "S", "W")
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves", "tiles", "smooth_stone", "plating")

FITTING = ("chest", "barrel", "bench", "table", "chair", "stool", "seat", "desk", "lectern",
           "bookshelf", "shelf", "cabinet", "drawer", "crate", "bed", "flower_pot",
           "flower", "sapling", "bush", "berry", "leaves", "vine", "crop", "sign", "frame",
           "painting", "anvil", "cauldron", "furnace", "smoker", "nixie", "gauge", "valve",
           "fan", "pump", "mixer", "mechanical", "saw", "drill", "belt", "chute", "funnel",
           "tank", "basin", "deployer", "harvester", "plough", "sail", "bearing", "piston",
           "clutch", "gearbox", "shaft", "cog", "cable", "bus", "terminal", "storage",
           "drive", "inscriber", "charger", "import", "export", "interface", "pattern",
           "wire", "pipe", "spout", "lamp", "torch", "candle", "lantern", "propeller",
           "conveyor", "silo", "hopper", "crafting", "stonecutter", "loom", "smithing",
           "grindstone", "composter", "beehive", "campfire", "bell", "armor_stand", "banner",
           "head", "skull", "seed", "bucket", "bottle", "basket", "sofa", "counter", "wardrobe",
           "scaffolding", "filter", "fluid", "farm", "bee_", "net", "rope", "bunting",
           "statue", "clock")



PLAN = {
 "STATE": [
   (79, "**Ground floor — police station.** Reception desk and duty office in the two bays "
        "that face the street, two holding cells with barred fronts and a bed each, an "
        "evidence store with a chiseled-brick shelf wall; the elevator bay keeps only its "
        "call plate and a sign."),
   (87, "**Government offices.** Ministry reception and waiting benches, a clerks' room of "
        "desks with lecterns, a records office of filing shelves; doors off the elevator "
        "lobby."),
   (95, "**State railway administration** (this is the transport level): stationmaster's "
        "office, timetabling room with a map wall, staff canteen benches, a lost-property "
        "store."),
   (103, "**Treasury and tax office.** Pay counters with brass trim, a strongroom behind "
         "iron bars, archive of ledgers on shelves, a queue hall with rope barriers."),
   (111, "**Justice floor.** Courtroom — judge's bench on a raised brick dais, dock, public "
         "gallery of seats — plus a notary office and a small cells' waiting room."),
   (119, "**Council chamber / state museum.** Assembly hall with a horseshoe of seats around "
         "a central table, state archive cabinets on the walls, and the ceiling light well."),
 ],
 "TECH": [
   (63, "**Prototype workshop** — workbenches, a mechanical press, crates of parts."),
   (71, "**Chemistry lab** — basins, tanks, a fume bench, bottle racks."),
   (79, "**Physics / optics lab** — benches with gauges, a coil table, glass display cases."),
   (87, "**Computing hall** — a row of terminals on desks, cable runs in the ceiling, a "
        "server rack wall."),
   (95, "**Research offices and library** — desks, bookcases, a reading table."),
   (103, "**Gas station** — the stone-path cells: two pump islands on a plinth, a canopy on "
         "girders with a light under it, a kiosk with a counter, a service bay with a press "
         "and an oil tank."),
   (111, "**Roof plant** — antenna mast, vents, water tank behind railings."),
 ],
 "ARMY": [
   (63, "**Guardhouse and gate** — checkpoint desk, weapon racks, a duty bed, an alarm bell."),
   (71, "**Barracks** — stacked bunks along the walls, footlockers, a kit bench."),
   (79, "**Armoury** — weapon and armour racks behind a barred counter, anvil and "
         "grindstone, a locked store."),
   (87, "**Command post** — map tables, radio desks with cables, a plotting board."),
   (95, "**Drill hall / depot** (transport level) — an open hall with kit crates, a target "
         "range at one end, a vehicle bay."),
   (103, "**Motor pool and quartermaster** — parts shelves, fuel drums, sandbags."),
   (111, "**Brig and offices** — cells with iron doors, an interview room, an officer's "
         "office."),
   (119, "**Watch floor** — observation bays with a clear line along the street, a signal "
         "lamp, a lookout post."),
 ],
 "STATION": [
   (79, "**Booking hall** — ticket counter with brass trim, benches around the pool court, "
         "timetable boards, a parcels counter."),
   (87, "**Concourse gallery** — the glass hall: benches, planters, a news kiosk, refreshment "
         "counter, station offices behind glass."),
   (95, "**Platform level** — waiting rooms on the platforms, a staff room, a lost-luggage "
         "office, seats and lamps along the platform edge."),
   (103, "**Upper concourse / footbridge** — stairs railings, signage, a barrow store."),
   (111, "**Service level** — baggage handling, a parcels store, staff lockers."),
 ],
 "GARDEN": [
   (63, "**Ground floor — garden pavilions**: gates onto the lawns, a gardener's room, a pond "
         "deck with lily beds, a bench room."),
   (71, "**Orangerie and plant rooms** — raised beds, pots, water taps, a potting bench."),
   (79, "**Tea room and garden store** — tables and seats with a view over the berry patch, "
         "seed store, tool shed; the cell at the lava window becomes a forge for the garden's "
         "ironwork."),
   (87, "**Upper garden rooms** — a small library/reading room, a workshop for the "
         "gardeners, storage."),
 ],
 "STORE": [
   (63, "**Loading floor** — crates and barrels on a paved deck, a hoist over the door, "
         "a weighing scale."),
   (71, "**Log store and workshop** — the spruce-log pile, a saw bench, plank stacks, "
         "workbenches."),
   (79, "**Warehouse offices** — foreman's office, a records corner, staff lockers."),
 ],
 "ACADEMY": [
   (111, "**Classrooms** — the academy's own four-seat desk motif per bay, lecterns, "
         "bookcases, a pool court with benches and changing rooms on the water side; the "
         "industrial bay becomes the academy's workshop."),
   (119, "**Lecture rooms and library** — tiered seating, a long reading table, sign boards, "
         "the study rooms on the pool side."),
 ],
 "ACADEMY_UNDER": [
   (103, "**Undercroft below the academy** — store rooms and archives off a spine passage, "
         "plant rooms with machinery, a workshop bay; fit it as circulation plus stores "
         "rather than as furnished rooms."),
 ],
}

def is_fitting(n):
    b = base(n)
    if b in ("glass", "water", "snow"):
        return False
    return any(k in b for k in FITTING)


def classify(c, inside=True):
    st = sum(v for n, v in c.ic.items() if "_stairs" in base(n))
    rails = any(x in base(n) for n in c.ic for x in ("guard_rail", "railing", "catwalk"))
    track = any("track" in base(n) for n in c.ic)
    walls = sum(1 for s in SIDES if c.band[s][0] >= 8)
    paved = any(p in base(c.fmat or "") for p in PAVING)
    if st >= 16:
        return "stair"
    if track:
        return "rail"
    if paved and walls <= 1 and not inside:
        return "terrace" if rails else "street/platform"
    if walls >= 3:
        return "room"
    if walls == 2:
        return "bay of a hall"
    if walls == 1:
        return "passage"
    return "hall floor"


def side_txt(sd):
    if not sd or sd[0] == 0:
        return "open"
    run, mat = sd[1], (sd[2] or "?")
    if run >= 7:
        return "open"
    if run == 0:
        return f"wall {mat}"
    return f"{mat} door {run}"


# building predicates: (tag, label, purpose, predicate, box)
def pred_state(c, i, k):
    return (base(c.fmat or ""). startswith("stone_crushed") or
            (c.wmat("N") and "stone_small_bricks" in base(c.wmat("N")))) and \
        -15 <= i <= -13 and 36 <= k <= 37


def pred_tech(c, i, k):
    m = " ".join(filter(None, [base(c.fmat or ""), base(c.cmat or "")] +
                       [base(c.wmat(s) or "") for s in SIDES]))
    return "concrete" in m and -16 <= i <= -13 and 32 <= k <= 34


def pred_army(c, i, k):
    m = " ".join(filter(None, [base(c.fmat or ""), base(c.cmat or ""), base(c.cmat or "")] +
                       [base(c.wmat(s) or "") for s in SIDES]))
    return "deepslate" in m and -25 <= i <= -18 and 41 <= k <= 46


def pred_station(c, i, k):
    m = " ".join(filter(None, [base(c.fmat or "")] + [base(c.wmat(s) or "") for s in SIDES]))
    return "prismarine" in m and -20 <= i <= -15 and 38 <= k <= 45


def pred_garden(c, i, k):
    m = " ".join(filter(None, [base(c.wmat(s) or "") for s in SIDES]))
    f = base(c.fmat or "")
    return ("granite" in m or "diorite" in m or "limestone" in m or "stone_tiles" in m) and \
        -17 <= i <= -12 and 38 <= k <= 45


def pred_store(c, i, k):
    f = base(c.fmat or "")
    return ("spruce" in f or "deepslate" in f) and -25 <= i <= -20 and 35 <= k <= 39


def pred_academy(c, i, k):
    m = " ".join(filter(None, [base(c.fmat or "")] + [base(c.wmat(s) or "") for s in SIDES]))
    f = base(c.fmat or "")
    return ("sandstone" in m or (f.startswith("stone_path") and 40 <= k <= 43)) and \
        -18 <= i <= -11 and 41 <= k <= 47


BUILDINGS = [
    ("STATE", "State building — Elevator of Sovereignty", (-15, -13), (36, 37),
     "per your note: governments, police stations, all state-owned things"),
    ("TECH", "Tech building — white concrete", (-16, -13), (33, 34),
     "per your note: labs and research centres; the stone_path floor cells are a gas station"),
    ("ARMY", "Military / army building — deepslate", (-24, -20), (41, 45),
     "per your note: the military and army building (Elevator of Army at x-176, z336)"),
    ("STATION", "Prismarine Station and its annex", (-19, -16), (39, 44),
     "the station: concourse, waiting rooms, offices, platform level"),
    ("GARDEN", "Garden block — granite and diorite piers", (-16, -13), (39, 44),
     "the garden district's indoor rooms"),
    ("STORE", "Spruce-and-deepslate warehouse", (-24, -21), (36, 38),
     "workshop / warehouse"),
    ("ACADEMY", "Academy — sandstone", (-17, -11), (43, 46),
     "the academy: classrooms, lecture rooms, the pool court and the industrial bay"),
    ("ACADEMY_UNDER", "The space under the academy (paving floors, walk 103)",
     (-15, -13), (40, 43),
     "per your note: what I called the roof terrace is actually under the academy"),
]


def main():
    cells = {}
    for j in range(7, 16):
        for i in range(-26, -9):
            for k in range(30, 48):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    cells[(i, j, k)] = c
    doc = ["# Othplein above ground — fit-out brief, building by building\n",
           "Second pass, after your corrections. Two changes from the first identification:\n",
           "- the scan is now **the whole building**, not just the cells with nothing in them: "
           "a cell counts as needing a fit-out when it holds no *fitting* (no furniture, no "
           "machinery cluster, no planting). Structure is not a fitting: walls, floors, glass, "
           "stairs, railings, girders, catwalks, tracks, roads and concrete/stone mass leave a "
           "cell empty.\n",
           "- **passages and open bays are included**: a cell walled on two sides is a bay of "
           "a hall, walled on one side it is a passage, walled on none it is hall floor. "
           "Streets, rail beds and stair flights are listed too, but marked as circulation so "
           "you can see I did not mistake them for rooms.\n",
           "Classes: **room** = walls on 3-4 sides · **bay of a hall** = 2 sides · **passage** "
           "= 1 side · **hall floor** = none · **street/platform**, **rail**, **stair** = "
           "circulation.\n"]
    for tag, label, (i0, i1), (k0, k1), purpose in BUILDINGS:
        sel = {(i, j, k): c for (i, j, k), c in cells.items()
               if i0 <= i <= i1 and k0 <= k <= k1 and c.fb >= 40 and c.cb >= 40}
        need = {t: c for t, c in sel.items() if not any(is_fitting(n) for n in c.ic)}
        if tag == "ACADEMY_UNDER":
            need = {(i, j, k): c for (i, j, k), c in need.items() if j == 12}
            sel = {(i, j, k): c for (i, j, k), c in sel.items() if j == 12}
        fits = len(sel) - len(need)
        isets = sorted({t[0] for t in sel})
        ksets = sorted({t[2] for t in sel})
        jjs = sorted({t[1] for t in sel})
        cl = collections.Counter(classify(c) for c in need.values())
        doc.append(f"\n## {label}\n")
        doc.append(f"**Purpose (yours):** {purpose}\n")
        doc.append(f"**Extent:** cells x {8*min(isets)}..{8*max(isets)+8}, "
                   f"z {8*min(ksets)}..{8*max(ksets)+8}, "
                   f"walk levels {', '.join('y'+str(6+8*j+1) for j in jjs)} — "
                   f"{len(sel)} cells in the building, {fits} already fitted, "
                   f"**{len(need)} needing a fit-out**: "
                   + ", ".join(f"{k} {v}" for k, v in cl.most_common()) + "\n")
        if tag in PLAN:
            doc.append("**Plan by level**\n")
            for w, txt in PLAN[tag]:
                doc.append(f"- *walk {w}* — {txt}")
            doc.append("")
        doc.append("| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking "
                   "height N·E·S·W | inside it now | class |")
        doc.append("|---|---|---|---|---|---|")
        for (i, j, k), c in sorted(need.items(), key=lambda t: (t[0][1], t[0][2], t[0][0])):
            bay = isets.index(i) + 1
            row = ksets.index(k) + 1
            ins = ", ".join(f"{n.split(':')[-1]}×{v}"
                            for n, v in sorted(c.ic.items(), key=lambda t: -t[1])[:4]) or "—"
            doc.append(f"| b{bay}.r{row} @{c.y+1} | {8*i}, {8*k} | {base(c.fmat or '—')} / "
                       f"{base(c.cmat or '—')} | "
                       + " · ".join(side_txt((c.band[s][0], c.band[s][1],
                                              base(c.wmat(s)) if c.wmat(s) else None))
                                     for s in SIDES)
                       + f" | {ins} | {classify(c)} |")
        doc.append("")
    open(OUT, "w").write("\n".join(doc))
    print(OUT, os.path.getsize(OUT))
    for tag, label, (i0, i1), (k0, k1), purpose in BUILDINGS:
        sel = [c for (i, j, k), c in cells.items()
               if i0 <= i <= i1 and k0 <= k <= k1 and c.fb >= 40 and c.cb >= 40]
        need = [c for c in sel if not any(is_fitting(n) for n in c.ic)]
        print(f"{tag:9s} {len(sel):4d} cells, {len(need):4d} need a fit-out  "
              + ", ".join(f"{k}:{v}" for k, v in collections.Counter(
                  classify(c) for c in need).most_common()))


if __name__ == "__main__":
    main()
