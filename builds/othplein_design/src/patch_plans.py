"""Rewrite the plan tables + add the lift/middle-only recipes + sharpen the checks."""
from __future__ import annotations

p = '/home/naromil/Tools/worldedit/builds/othplein_design/src/design.py'
s = open(p).read()

PLANS = '''
# one recipe per furnishable cell of that level, in (k, i) order — see design.py --dry
PLANS = {
    ("STATE", 79): ["counter", "passage", "cell", "office", "lift"],
    ("STATE", 87): ["counter", "passage", "office", "office", "lift"],
    ("STATE", 95): ["counter", "passage", "office", "canteen", "lift"],
    ("STATE", 103): ["counter", "passage", "strong", "office", "lift"],
    ("STATE", 111): ["board", "passage", "office", "cell", "lift"],
    ("STATE", 119): ["board", "passage", "lib", "store", "lift"],
    ("TECH", 63): ["workshop", "machine"],
    ("TECH", 71): ["lab", "store"],
    ("TECH", 79): ["lab", "machine"],
    ("TECH", 87): ["machine", "store"],
    ("TECH", 95): ["office", "lib"],
    ("TECH", 103): ["pumps"],
    ("TECH", 111): ["machine", "store"],
    ("TECH", 119): ["store", "passage"],
    ("ARMY", 63): ["watch", "arm"],
    ("ARMY", 71): ["bunk", "office", "store", "bunk"],
    ("ARMY", 79): ["arm", "watch", "office", "store", "arm", "passage", "bunk", "arm", "canteen"],
    ("ARMY", 87): ["office", "bunk", "store", "passage", "arm", "board"],
    ("ARMY", 95): ["store", "passage", "arm", "office", "board"],
    ("ARMY", 103): ["office", "store", "passage", "arm"],
    ("ARMY", 111): ["office", "watch", "watch", "passage", "arm", "office", "store", "bunk", "store"],
    ("ARMY", 119): ["watch", "passage", "arm", "bunk", "store", "watch"],
    ("STATION", 71): ["office", "store"],
    ("STATION", 79): ["counter", "office", "office", "wait", "wait", "office", "store", "office", "wait"],
    ("STATION", 87): ["wait", "office", "store", "office", "lib", "counter", "office", "wait", "office"],
    ("STATION", 95): ["wait", "wait", "canteen", "office", "store", "counter", "office", "office", "store"],
    ("STATION", 103): ["passage", "counter", "office", "store", "wait", "store", "planter",
                       "office", "passage", "store"],
    ("STATION", 111): ["wait", "office", "store", "store", "office", "store"],
    ("STATION", 119): ["board", "wait"],
    ("GARDEN", 63): ["garden", "garden", "passage", "garden", "store"],
    ("GARDEN", 71): ["garden", "garden", "passage", "garden", "store"],
    ("GARDEN", 79): ["garden", "garden", "garden", "garden", "passage", "garden", "garden",
                     "passage", "office", "passage", "store", "garden", "garden"],
    ("GARDEN", 87): ["garden", "store", "passage", "garden", "garden", "garden", "passage",
                     "garden", "garden", "store"],
    ("GARDEN", 95): ["planter", "planter", "planter"],
    ("GARDEN", 103): ["store", "store", "passage", "store", "store", "store", "passage",
                      "store", "passage", "passage"],
    ("GARDEN", 111): ["passage", "garden", "garden"],
    ("STORE", 63): ["store", "store", "store", "store", "passage"],
    ("STORE", 71): ["workshop", "store", "board", "store", "store"],
    ("STORE", 79): ["store", "store", "store", "store", "store", "store", "store", "passage"],
    ("STORE", 95): ["passage", "store"],
    ("STORE", 103): ["store", "store", "store", "store", "office", "store", "store", "board"],
    ("STORE", 111): ["passage", "passage", "store", "store"],
    ("STORE", 119): ["store", "passage"],
    ("ACADEMY", 111): ["desks", "workshop", "lib", "store", "desks", "workshop"],
    ("UNDER", 103): ["store", "passage", "store", "passage", "store"],
}
'''
start = s.index('# per (building, walk): the recipe')
end = s.index('FURNISHABLE = {')
s = s[:start] + PLANS.strip() + "\n\n" + s[end:]

# --- extra recipe: a lift landing (kept clear, just a bench, a sign and a lamp)
s = s.replace('''RECIPES = dict(''', '''def r_lift(R):
    """The elevator landing: keep the shaft clear, dress only the walls."""
    n = R.lamps(R.walls[:2])
    if R.walls:
        n += R.line(R.walls[0], 1, "bench2", want=1)
        lx, lz = {"N": (4, 1), "S": (4, 6), "W": (1, 4), "E": (6, 4)}[R.walls[0]]
        if put(R.c, lx, 2, lz, R.F["sign"]):
            n += 1
    return n


def r_bench_wall(R):
    n = 0
    for s in R.walls[:2]:
        n += R.seat_line(s, 1, 3, stair_key=False)
    n += R.lamps(R.walls[:2])
    return n


def r_free_counter(R):
    for lz in (2, 3, 5):
        put(R.c, 2, 1, lz, R.F["counter"])
        put(R.c, 2, 2, lz, R.F["top"])
    put(R.c, 5, 1, 2, R.F["table"])
    put(R.c, 5, 2, 2, R.F["top"])
    return 1


RECIPES = dict(''')
s = s.replace('''               strong=r_strong, pumps=r_pumps)''',
              '''               strong=r_strong, pumps=r_pumps, lift=r_lift, bench2=r_bench_wall,
               freec=r_free_counter)''')

# --- no-wall fallbacks so an open bay still gets a sensible fitting
s = s.replace('''def r_counter(R):
    n = 0
    if R.walls:
        s = R.walls[0]
        n += R.counter(s, 1)
        n += R.seat_line(s, 2, 2, stair_key=False)
    n += R.lamps()
    n += R.corner_plant()
    return n''',
'''def r_counter(R):
    n = 0
    if R.walls:
        s = R.walls[0]
        n += R.counter(s, 1)
        n += R.seat_line(s, 2, 2, stair_key=False)
    else:
        n += R.free_counter()
    n += R.lamps()
    n += R.corner_plant()
    return n''')
s = s.replace('''def r_wait(R):
    n = 0
    for s in R.walls[:2]:
        n += R.seat_line(s, 1, 3)''',
'''def r_wait(R):
    n = 0
    if not R.walls:
        for lz in (2, 5):
            for lx in (2, 3, 5):
                if R.free(lx, lz) and put(R.c, lx, 1, lz, stair(R.F["seat"],
                                                                "south" if lz == 2 else "north")):
                    R.reserved.add((lx, lz))
                    n += 1
        n += R.lamps()
        return n
    for s in R.walls[:2]:
        n += R.seat_line(s, 1, 3)''')
s = s.replace('''def r_watch(R):
    n = 0
    if R.walls:
        n += R.line(R.walls[0], 1, "fence", want=3)''',
'''def r_watch(R):
    n = 0
    if not R.walls:
        for lx in (2, 3, 5):
            if put(R.c, lx, 1, 2, R.F["fence"]):
                n += 1
        return n
    if R.walls:
        n += R.line(R.walls[0], 1, "fence", want=3)''')
s = s.replace('''def r_garden(R):
    n = 0
    for s in R.walls[:3]:''',
'''def r_garden(R):
    n = 0
    if not R.walls:
        for (lx, lz) in ((2, 2), (3, 2), (5, 2), (2, 5), (3, 5), (5, 5)):
            if R.free(lx, lz) and put(R.c, lx, 1, lz, R.F["counter"]):
                put(R.c, lx, 2, lz, R.F["pot"])
                n += 1
        return n + R.corner_plant()
    for s in R.walls[:3]:''')
s = s.replace('''def r_office(R, desk=True):
    n = 0
    if R.walls:''',
'''def r_office(R, desk=True):
    n = 0
    if not R.walls:
        for lx in (2, 5):
            for lz in (2, 3, 5):
                put(R.c, lx, 1, lz, R.F["counter"])
                put(R.c, lx, 2, lz, R.F["top"])
        n += R.lamps()
        return n
    if R.walls:''')
s = s.replace('''def r_store(R):
    n = 0
    keys = ("barrel", "chest", "crate", "drawers")''',
'''def r_store(R):
    n = 0
    if not R.walls:
        for (lx, lz) in ((1, 1), (2, 1), (5, 1), (6, 1), (1, 2), (6, 2), (1, 5), (6, 5),
                         (1, 6), (2, 6), (5, 6), (6, 6)):
            if put(R.c, lx, 1, lz, R.F["crate"]):
                n += 1
        return n
    keys = ("barrel", "chest", "crate", "drawers")''')
s = s.replace('''def r_machine(R):
    n = 0
    s = R.walls[0] if R.walls else None''',
'''def r_machine(R):
    n = 0
    s = R.walls[0] if R.walls else None
    if not R.walls:
        for (lx, lz) in ((2, 2), (5, 2), (2, 5), (5, 5)):
            if put(R.c, lx, 1, lz, R.F["crate"]):
                n += 1''')

# --- validate: open sides count as entrances, and check the centre line stays walkable
s = s.replace('''        doors = set()
        for s in c.walls:
            for t in c.door_cols(s):
                doors.add({"N": (t, 1), "S": (t, 6), "W": (1, t), "E": (6, t)}[s])''',
'''        doors = set()
        for s in c.walls:
            for t in c.door_cols(s):
                doors.add({"N": (t, 1), "S": (t, 6), "W": (1, t), "E": (6, t)}[s])
        for s in "NESW":
            if s not in c.walls:
                doors.add({"N": (4, 1), "S": (4, 6), "W": (1, 4), "E": (6, 4)}[s])''')
open(p, 'w').write(s)
print('patched')
