"""Block-resolution ASCII slice of a horizontal plane, with an auto legend."""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short, is_light, is_glass  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
X0, X1, Z0, Z1 = -204, -76, 244, 372


def main():
    y = int(sys.argv[1])
    x0, x1 = int(sys.argv[2]), int(sys.argv[3])
    blocks = read_box(REGION, x0, x1, Z0, Z1, y, y)
    census = collections.Counter(short(n) for n in blocks.values())
    print(f"# y={y}  x {x0}..{x1}  z {Z0}..{Z1}   {len(blocks)} blocks")
    print("# census:", dict(census.most_common(30)))
    # legend: most common 40 blocks, each mapped to a distinct printable char
    pool = list("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789@#$%&*+=<>?!~")
    chars = {}
    for i, (nm, _n) in enumerate(census.most_common(60)):
        chars[nm] = pool[i]
    print("# legend:")
    for nm, ch in chars.items():
        print(f"#   {ch} = {nm}")
    print("#    . = air")
    head = "".join(str(abs(x) // 8 % 10) if x % 8 == 0 else " " for x in range(x0, x1 + 1))
    print("        " + head)
    for z in range(Z0, Z1 + 1):
        row = ""
        for x in range(x0, x1 + 1):
            nm = blocks.get((x, y, z))
            row += "." if not nm else chars.get(short(nm), "?")
        print(f"  z{z:5d} {row}")


if __name__ == "__main__":
    main()
