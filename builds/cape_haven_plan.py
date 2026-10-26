"""cape_haven_plan.py — complete the Cape Haven town plan and build it.

Reads the world read-only, completes the plan the player started at y71, and writes

    /tmp/cape_haven_plan.png     preview of the finished plan over the terrain
    <schematic dir>/cape_haven_town.schem   WorldEdit
    <structure dir>/cape_haven_town.nbt     vanilla structure block

containing the terrain shaping, the street paving + kerbs, the quays, the piers and
the stairs -- no buildings.

The player's language, confirmed with them:
  * smooth_stone at y71        = building block (a full 9x9 QC space = one 8-pitch cell)
  * chiseled_stone_bricks y71  = street / passage: kerbs on the cell's local 1 and
    local 7 planes, leaving a 5-wide carriageway.
  * lattice: x % 8 == 0, z % 8 == 0.
  * terraces: lower town floor y63, upper town floor y71 -- one QC storey (8) apart,
    the same lattice residue (y % 8 == 7).  Walk levels are +1.
"""
from __future__ import annotations

import collections
import statistics
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/.hermes/cache/scratch/capehaven")
from worldscan import read_box  # noqa: E402
from island import is_natural  # noqa: E402
import schemgen  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

INSTANCE = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/CABIN- Create Above & Beyond In Newer"
            "/minecraft")
REGION = INSTANCE + "/saves/Above and Beyond/region"
NAME = "cape_haven_town"

LO, UP = 63, 71            # floor/paving plane of each terrace (walk = +1)
SUB = {LO: 62, UP: 70}     # solid grade plane one below the paving

# ---- the lattice the player used (cell origin = x%8==0, z%8==0) -------------
STREET_NS = [648, 672, 696, 720, 744]
STREET_EW = [4032, 4048, 4064, 4080]
PLAZA = [(cx, cz) for cx in range(680, 728 + 1, 8) for cz in range(4024, 4072, 8)]

# ---- districts: (name, tier, cx0, cx1, cz0, cz1) inclusive, step 8 ----------
DISTRICTS = [
    ("Market Flat",    LO, 672, 720, 4024, 4056),   # the y62 flat, holds the plaza
    ("Quayside",       LO, 672, 696, 4064, 4096),   # south edge of the flat, at the water
    ("South Ridge",    UP, 704, 744, 4064, 4088),   # the y70 ridge over the harbour
    ("Eastgate",       UP, 728, 744, 4048, 4112),
    ("Eastgate Quay",  UP, 752, 760, 4064, 4104),
    ("Westgate",       UP, 624, 664, 4040, 4072),
    # Deliberately NOT districts, and left exactly as nature:
    #   the northern headland  cz 3988..4024   (the player asked to preserve the north capes)
    #   the southern landmass  cz 4128..4167   (a rocky islet, kept wild)
]

# a 5-wide notch cut into the upper tier, descending to the lower tier.
# (name, cx, cz, side)   side = which edge of the cell the flight is cut into
STAIRS = []


def read_site(X0, X1, Z0, Z1):
    blocks, _ = read_box(REGION, X0, X1, Z0, Z1, 40, 140)
    land, water, drawn_sm, drawn_ch, pave = {}, collections.Counter(), set(), set(), set()
    for (x, y, z), n in blocks.items():
        nm = n.split("[")[0]
        if nm == "minecraft:water":
            water[(x, z)] = max(water.get((x, z), -999), y)
        elif is_natural(n):
            land[(x, z)] = max(land.get((x, z), -999), y)
        elif y == 71:
            (drawn_sm if nm == "minecraft:smooth_stone"
             else drawn_ch if nm == "minecraft:chiseled_stone_bricks" else set()).add((x, z))
        elif y == 63:
            pave.add((x, z))
    return blocks, land, water, drawn_sm, drawn_ch, pave


def main() -> int:
    X0, X1, Z0, Z1 = 608, 784, 3984, 4152          # the whole town window, one block of margin
    blocks, land, water, sm, ch, pave = read_site(X0, X1, Z0, Z1)

    # what the plaza is actually made of, so the streets match it
    pal = collections.Counter()
    for (x, y, z), n in blocks.items():
        if y == 63 and 680 <= x <= 728 and 4024 <= z <= 4072:
            pal[n.split("[")[0]] += 1
    print("existing plaza @y63:", pal.most_common(4))

    # ---- the plan -----------------------------------------------------------
    plan = {}          # (cx, cz) -> (district, tier, role)
    for name, tier, cx0, cx1, cz0, cz1 in DISTRICTS:
        for cx in range(cx0, cx1 + 1, 8):
            for cz in range(cz0, cz1 + 1, 8):
                plan[(cx, cz)] = [name, tier, "plot"]
    for cx, cz in PLAZA:                                   # the market square
        if (cx, cz) in plan:
            plan[(cx, cz)][2] = "square"
    for cx in STREET_NS:                                   # streets, where they land on town
        for cz in range(Z0, Z1 + 1, 8):
            if (cx, cz) in plan:
                plan[(cx, cz)][2] = "street"
    for cz in STREET_EW:
        for cx in range(X0, X1 + 1, 8):
            if (cx, cz) in plan:
                plan[(cx, cz)][2] = "street"
    for cx in range(672, 696 + 1, 8):                      # the quay edge row
        for cz in (4088, 4096):
            if (cx, cz) in plan:
                plan[(cx, cz)][2] = "quay"

    # ---- terrain grading ----------------------------------------------------
    b = schemgen.Build()
    D, G, W, K = "minecraft:dirt", "minecraft:grass_block", "minecraft:stone_brick_wall", \
                 "minecraft:stone_bricks"
    stats = collections.Counter()
    dstats = {}
    for (cx, cz), (name, tier, role) in plan.items():
        sub, pav = SUB[tier], tier
        for x in range(cx, cx + 8):
            for z in range(cz, cz + 8):
                nat = land.get((x, z))
                if nat is None:                            # water under a town cell -> fill
                    nat = min(water.get((x, z), pav), pav)
                tally = dstats.setdefault(name, [0, 0])
                if nat > pav:                              # cut down to the grade
                    b.fill((x, pav + 1, z), (x, nat + 1, z), "minecraft:air")
                    stats["cut"] += nat - pav
                    tally[0] += nat - pav
                elif nat < sub:                            # fill up to the grade
                    b.fill((x, nat + 1, z), (x, sub, z), D)
                    stats["fill"] += sub - nat
                    tally[1] += sub - nat
                if role in ("street", "square", "quay"):
                    b.set(x, pav, z, K)                    # paving
                else:
                    b.set(x, sub, z, G)                    # plot surface
        stats["cells"] += 1

    # ---- stairs ------------------------------------------------------------
    # Every street cell that stands on the upper terrace and touches a lower
    # street/square gets ONE 5-wide flight, cut along that edge.  Exactly one per
    # cell: two flights from the same 8x8 cell would carve through each other.
    STAIR = "minecraft:stone_brick_stairs"
    WELL = set()                                # columns the flights occupy
    prio = {"quay": 3, "street": 2, "square": 1, "plot": 0}
    for (cx, cz), (name, tier, role) in sorted(plan.items()):
        if role != "street":
            continue
        cand = []
        for side, (dx, dz) in (("N", (0, -8)), ("S", (0, 8)), ("W", (-8, 0)), ("E", (8, 0))):
            nb = plan.get((cx + dx, cz + dz))
            if nb is None or nb[1] >= tier:
                continue
            if nb[2] != "street" and nb[2] != "quay":
                continue
            cand.append((prio.get(nb[2], 0), side, dx, dz))
        if not cand:
            continue
        cand.sort(key=lambda t: -t[0])
        _p, side, dx, dz = cand[0]
        STAIRS.append(((cx, cz), side, tier, plan[(cx + dx, cz + dz)][1],
                       len(cand) - 1))
        for i in range(1, 8):                   # i=1 is the step just below the landing
            y = tier - i                        # i=7 is the one on the boundary column
            if dz:
                z = cz + i if dz > 0 else cz + 7 - i
                for x in range(cx + 2, cx + 7):
                    b.set(x, y, z, STAIR)
                    b.fill((x, y + 1, z), (x, tier, z), "minecraft:air")
                    WELL.add((x, z))
            else:
                x = cx + i if dx > 0 else cx + 7 - i
                for z in range(cz + 2, cz + 7):
                    b.set(x, y, z, STAIR)
                    b.fill((x, y + 1, z), (x, tier, z), "minecraft:air")
                    WELL.add((x, z))
    print(f"stairs placed: {len(STAIRS)}")

    # ---- kerbs along the streets (the player's local 1 and local 7 planes) ---
    def is_street(cx, cz):
        e = plan.get((cx, cz))
        return e is not None and e[2] in ("street", "quay")

    for (cx, cz), (name, tier, role) in list(plan.items()):
        if role not in ("street", "quay"):
            continue
        pav = tier
        def put(x, z):
            if (x, z) not in WELL:
                b.set(x, pav + 1, z, W)

        ns = is_street(cx, cz - 8) or is_street(cx, cz + 8)      # continues north/south
        ew = is_street(cx - 8, cz) or is_street(cx + 8, cz)      # continues east/west
        if ns and not ew:                                        # a N-S carriageway
            for z in range(cz, cz + 8):
                for xx in (cx + 1, cx + 7):
                    put(xx, z)
        elif ew and not ns:                                      # an E-W carriageway
            for x in range(cx, cx + 8):
                for zz in (cz + 1, cz + 7):
                    put(x, zz)
        elif not ns and not ew:                                  # an isolated paved cell
            for x in range(cx, cx + 8):
                for zz in (cz + 1, cz + 7):
                    put(x, zz)
            for z in range(cz, cz + 8):
                for xx in (cx + 1, cx + 7):
                    put(xx, z)
        # a crossroads (ns and ew) is left open, with no kerbs
        stats["kerb cells"] += 1

    # ---- stairs: every tier change along a street gets a 5-wide flight ------
    def tier_at(cx, cz):
        e = plan.get((cx, cz))
        return e[1] if e else None

    print(f"stairs placed: {len(STAIRS)}")
    for s in STAIRS[:24]:
        print("   ", s)

    # ---- harbour: quay wall, basin dredge, two finger piers ----------------
    for cx in (680, 696):                      # finger piers, 5 wide, running south
        for z in range(4105, 4136):
            for x in range(cx - 2, cx + 3):
                b.set(x, LO, z, "minecraft:oak_planks")
                if z % 8 == 0:                 # pile every 8 blocks
                    for y in range(LO - 6, LO):
                        b.set(x, y, z, "minecraft:oak_log")
        for z in range(4105, 4136):            # a bollard at the pier head
            b.set(cx - 2, LO + 1, z, K)
            b.set(cx + 2, LO + 1, z, K)
    for cx in range(664, 704, 8):              # dredge the basin into a uniform berth
        for cz in range(4104, 4136, 8):
            for x in range(cx, cx + 8):
                for z in range(cz, cz + 8):
                    wl = water.get((x, z))
                    if wl is not None and wl > 56:
                        b.set(x, 58, z, "minecraft:gravel")
                        b.fill((x, 59, z), (x, wl, z), "minecraft:water")
    for x in range(664, 704):                  # quay wall, after the dredge
        b.set(x, LO, 4104, K)
        b.set(x, LO + 1, 4104, W)
        for y in range(LO - 7, LO):
            b.set(x, y, 4104, K)

    lo_b, hi_b, _ = b.bounds()
    print("schematic bounds (local):", lo_b, hi_b, "blocks:", len(b.blocks))
    print("stats:", dict(stats))
    print("per district [cut, fill]:")
    for k, v in dstats.items():
        print(f"   {k:16s} cut {v[0]:6d}  fill {v[1]:6d}")

    # ---- preview: the finished plan over the terrain -----------------------
    S = 3
    W0, W1 = 608, 784
    D0, D1 = 3984, 4168
    img = Image.new("RGB", ((W1 - W0) * S, (D1 - D0) * S), (12, 14, 20))
    px = img.load()
    col = {"minecraft:water": (34, 74, 140), "minecraft:gravel": (74, 74, 82),
           "minecraft:stone_bricks": (176, 172, 165), "minecraft:stone_brick_wall": (150, 146, 140),
           "minecraft:grass_block": (92, 142, 68), "minecraft:dirt": (120, 88, 58),
           "minecraft:oak_planks": (172, 134, 86), "minecraft:oak_log": (110, 84, 50),
           "minecraft:stone_brick_stairs": (232, 132, 40), "minecraft:air": (10, 12, 16)}
    top = {}
    for x in range(W0, W1):
        for z in range(D0, D1):
            lv = land.get((x, z))
            wv = water.get((x, z))
            if lv is not None:
                top[(x, z)] = (lv, "minecraft:grass_block")
            elif wv is not None:
                top[(x, z)] = (wv, "minecraft:water")
    for (cx, cz), (name, tier, role) in plan.items():      # the graded surface
        for x in range(cx, cx + 8):
            for z in range(cz, cz + 8):
                if role in ("street", "square", "quay"):
                    top[(x, z)] = (tier, "minecraft:stone_bricks")
                else:
                    top[(x, z)] = (SUB[tier], "minecraft:grass_block")
    for (x, y, z), n in b.blocks.items():                  # only real blocks, air is a cut
        nm = n.split("[")[0]
        if nm == "minecraft:air":
            continue
        if W0 <= x < W1 and D0 <= z < D1 and y > top.get((x, z), (-99, ""))[0]:
            top[(x, z)] = (y, nm)
    for (x, z), (y, nm) in top.items():
        c = col.get(nm, (128, 128, 128))
        shade = 1.0 + 0.05 * (y - 62)
        c = tuple(min(255, max(0, int(v * shade))) for v in c)
        for i in range(S):
            for j in range(S):
                px[(x - W0) * S + i, (z - D0) * S + j] = c
    dr = ImageDraw.Draw(img)
    for (cx, cz), (name, tier, role) in plan.items():
        x1, z1 = (cx - W0) * S, (cz - D0) * S
        x2, z2 = (cx + 8 - W0) * S, (cz + 8 - D0) * S
        col_d = (255, 96, 96) if tier == UP else (96, 168, 255)
        dr.rectangle([x1, z1, x2, z2], outline=col_d, width=1)
    for st in STAIRS:
        (cx, cz) = st[0]
        dr.rectangle([(cx + 2 - W0) * S, (cz - D0) * S, (cx + 7 - W0) * S, (cz + 8 - D0) * S],
                     outline=(255, 220, 40), width=2)
    for x in (678, 694):
        dr.rectangle([(x - W0) * S, (4105 - D0) * S, (x + 5 - W0) * S, (4136 - D0) * S],
                     outline=(255, 255, 255), width=2)
    img.save("/tmp/cape_haven_plan.png")
    print("wrote /tmp/cape_haven_plan.png", img.size)

    # ---- save --------------------------------------------------------------
    import inspect
    print("save signature:", inspect.signature(schemgen.save))
    r1 = schemgen.save(b, NAME, origin_at=(lo_b[0], lo_b[1], lo_b[2]))
    r2 = schemgen.save_structure(b, NAME, origin_at=(lo_b[0], lo_b[1], lo_b[2]))
    print("schem:", r1)
    print("nbt  :", r2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
