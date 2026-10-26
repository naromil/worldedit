"""qcmodel.py — an independent re-implementation of the Quarterchunk (QC) Unit block model.

This is a faithful Python port of the part-writing rules in QCSimple
(~/Projects/QCSimple, packages logic/ + data/).  It exists so a QC building can be
reasoned about (and generated) outside the Java app, and so the rules can be
checked against the app's own golden baseline by rebuilding it block for block.

Ports:
  logic/SpatialUtils.getBoundaryCount      -> boundary_count
  logic/SpatialUtils.isValidPlacement      -> Exporter.free  (isFree)
  logic/SpatialUtils.layersContains        -> Exporter.exists (unitExists)
  logic/UnitExporter.export                -> Exporter.export
  data/FrameworkBlock / RowBlock / ColumnBlock / WallBlock / FloorBlock
  data/InnerWall / Gate / OuterWall / InnerColumn  (built-in default structures)
  logic/BlockNBTConverter.putStructure     -> stamp
  logic/RotationUtils.getRotatedPos

The nine components, and the order they run in, are the export contract of the
Java app; changing the order here changes the output.

Coordinates: a unit (dx, dy, dz) owns the 9x9x9 lattice box whose origin voxel is
(8*dx, 8*dy, 8*dz); its local (x, y, z) lands at (8*dx + x, 8*dy + y, 8*dz + z).
Units are 8 apart on every axis, so local 8 of one unit is local 0 of the next --
neighbours share their boundary plane.  Local 0 and local 8 are the "boundary"
coordinates; boundary_count counts how many of x, y, z are on one (3 = corner
cube, 2 = the 12 edges of the box, <=1 = interior).
"""

from __future__ import annotations

# --- the built-in default structures (byte maps out of data/InnerWall.java etc.) ---
# byte[][][] indexed [i][j][k] = [x][y][z] relative to the structure's anchor.
# 0 = place the block, anything else = leave that cell alone.

_ROW = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1]]
_ONE = [[-1, 0, -1]] * 7

INNER_WALL = [_ROW, _ONE, _ONE, _ONE, _ONE, _ONE, _ROW]          # 7x7x3
GATE = [_ROW, _ONE,
        [[-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, 0, -1], [-1, 0, -1], [0, 0, 0]],
        [[-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, 0, -1], [-1, 0, -1], [0, 0, 0]],
        [[-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, 0, -1], [-1, 0, -1], [0, 0, 0]],
        _ONE, _ROW]                                              # 7x7x3
_OW_A = [[-1, 0, 0], [-1, 0, 0], [-1, 0, 0], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1]]
_OW_B = [[0, 0, -1], [0, 0, -1], [0, 0, -1], [0, 0, -1], [0, 0, -1], [-1, 0, -1], [-1, 0, -1]]
_OW_C = [[-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [0, 0, -1], [-1, 0, 0], [-1, 0, 0]]
OUTER_WALL = [_OW_A, _OW_B, _OW_C, _OW_C, _OW_C, _OW_B, _OW_A]   # 7x7x3
_IC_A = [[-1, 0, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, -1, -1], [-1, 0, -1]]
_IC_B = [[0, 0, 0], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1], [-1, 0, -1], [0, 0, 0]]
INNER_COLUMN = [_IC_A, _IC_B, _IC_A]                             # 3x7x3

# the QCSimple defaults (palette role -> block id)
DEFAULTS = {
    "framework": "minecraft:polished_deepslate",
    "row": "minecraft:chiseled_deepslate",
    "column": "minecraft:spruce_log",
    "wall": "minecraft:deepslate_tiles",
    "floor": "minecraft:spruce_planks",
    "innerWall": "minecraft:deepslate_bricks",
    "gate": "minecraft:deepslate_bricks",
    "outerWall": "minecraft:deepslate_bricks",
    "innerColumn": "minecraft:stripped_spruce_log",
}

# UnitSide: north = -z, east = +x
NORTH, EAST, SOUTH, WEST = "north", "east", "south", "west"


def boundary_count(x: int, y: int, z: int) -> int:
    return int(x in (0, 8)) + int(y in (0, 8)) + int(z in (0, 8))


def structure_cells(byte_map):
    """-> [(x, y, z), ...] the cells a generated default structure fills."""
    out = []
    for i, plane in enumerate(byte_map):
        for j, column in enumerate(plane):
            for k, v in enumerate(column):
                if v == 0:
                    out.append((i, j, k))
    return out


DEFAULT_STRUCTURES = {
    "innerWall": structure_cells(INNER_WALL),
    "gate": structure_cells(GATE),
    "outerWall": structure_cells(OUTER_WALL),
    "innerColumn": structure_cells(INNER_COLUMN),
}


def rotated_pos(rotation: str, i: int, j: int, k: int):
    return {
        "0": (i, j, k),
        "90": (-k, j, i),
        "180": (-i, j, -k),
        "270": (k, j, -i),
    }[rotation]


def walls_flag(unit: dict, side: str) -> bool:
    return bool(unit.get("wall_" + side, False))


def gate_flag(unit: dict, side: str) -> bool:
    return bool(unit.get("gate_" + side, False))


def any_flag(unit: dict, side: str) -> bool:
    return walls_flag(unit, side) or gate_flag(unit, side)


class QCUnit:
    """The eight per-unit flags (QCUnit.java): a wall/gate on each horizontal side."""

    def __init__(self, walls=(), gates=()):
        self.wall = {s: (s in walls) for s in (NORTH, EAST, SOUTH, WEST)}
        self.gate = {s: (s in gates) for s in (NORTH, EAST, SOUTH, WEST)}

    def has_wall(self, side):
        return self.wall[side]

    def is_gate(self, side):
        return self.gate[side]

    def has_any(self, side):
        return self.wall[side] or self.gate[side]


class Layout:
    """The layer model: layer key (>= 1) -> {(dx, dz): QCUnit}.  Order is preserved."""

    def __init__(self, layers=None):
        self.layers = layers if layers is not None else {}

    def layer(self, dy, create=False):
        if create and dy not in self.layers:
            self.layers[dy] = {}
        return self.layers.get(dy, {})

    def add(self, dx, dy, dz, unit=None):
        self.layer(dy, create=True)[(dx, dz)] = unit or QCUnit()
        return self

    def exists(self, dx, dy, dz):
        return (dx, dz) in self.layer(dy)

    def unit(self, dx, dy, dz):
        return self.layer(dy).get((dx, dz))


class Exporter:
    """Port of logic/UnitExporter + the nine components."""

    def __init__(self, layout: Layout, palette=None):
        # palette: {"framework"/"row"/...: block id} or a structure byte map for the four
        # structure roles (None / [] = "not configured", which suppresses that component).
        self.layout = layout
        self.pal = dict(DEFAULTS)
        if palette:
            self.pal.update(palette)
        self.blocks = {}          # (x, y, z) -> block id  (gaps are absent keys)
        self.dx = self.dy = self.dz = 0
        self.layer_map = {}
        self.structures = {}      # role -> [(x,y,z)] or None
        for role in ("innerWall", "gate", "outerWall", "innerColumn"):
            if role not in (palette or {}):
                self.structures[role] = list(DEFAULT_STRUCTURES[role])
            else:
                v = palette[role]
                if v is None:
                    self.structures[role] = None
                elif isinstance(v, str):
                    self.structures[role] = list(DEFAULT_STRUCTURES[role])  # id only
                else:
                    self.structures[role] = structure_cells(v)

    # --- context ---------------------------------------------------------------
    def abs(self, x, y, z):
        return (self.dx * 8 + x, self.dy * 8 + y, self.dz * 8 + z)

    def abs_x(self, x):
        return self.dx * 8 + x

    def abs_y(self, y):
        return self.dy * 8 + y

    def abs_z(self, z):
        return self.dz * 8 + z

    def put(self, pos, role):
        self.blocks[pos] = self.pal[role]

    def put_if_absent(self, pos, role):
        if pos not in self.blocks:
            self.blocks[pos] = self.pal[role]

    def free(self, x, y, z):
        """isFree: true when a relative position reaches into empty space, i.e. no unit
        sits at the lattice cell that position falls in (nor across an open boundary)."""
        dx, dy, dz = self.dx, self.dy, self.dz
        if x < 0:
            dx -= 1
        elif x > 8:
            dx += 1
        if y < 0:
            dy -= 1
        elif y > 8:
            dy += 1
        if z < 0:
            dz -= 1
        elif z > 8:
            dz += 1

        res = self.layout.exists(dx, dy, dz)
        if x == 0:
            res = res or self.layout.exists(dx - 1, dy, dz)
        if x == 8:
            res = res or self.layout.exists(dx + 1, dy, dz)
        if y == 0:
            res = res or self.layout.exists(dx, dy - 1, dz)
        if y == 8:
            res = res or self.layout.exists(dx, dy + 1, dz)
        if z == 0:
            res = res or self.layout.exists(dx, dy, dz - 1)
        if z == 8:
            res = res or self.layout.exists(dx, dy, dz + 1)
        return not res

    def unit_exists(self, dx, dy, dz):
        return self.layout.exists(dx, dy, dz)

    def stamp(self, anchor, role, rotation, preserve):
        cells = self.structures.get(role)
        if not cells:
            return
        ax, ay, az = anchor
        for (i, j, k) in cells:
            rx, ry, rz = rotated_pos(rotation, i, j, k)
            pos = (ax + rx, ay + ry, az + rz)
            if not preserve or pos not in self.blocks:
                self.blocks[pos] = self.pal[role]

    # --- the five single-block components -------------------------------------
    def framework(self, x, y, z, bc):
        if bc == 3:
            self._corner(x, y, z)
        elif bc == 2:
            self.put_if_absent(self.abs(x, y, z), "framework")

    def _corner(self, x, y, z):
        px, py, pz = self.abs(x, y, z)
        self.put((px, py, pz), "framework")
        for i in range(-2, 3):
            self.put_if_absent((px + i, py, pz), "framework")
        for j in range(-2, 3):
            self.put_if_absent((px, py + j, pz), "framework")
        for k in range(-2, 3):
            self.put_if_absent((px, py, pz + k), "framework")

        # transitions one voxel outside the boundary, only where the diagonal unit is missing
        xx = -1 if x == 0 else 9
        yy = -1 if y == 0 else 9
        zz = -1 if z == 0 else 9
        if self.free(x, yy, zz):
            self.put_if_absent((px, self.abs_y(yy), self.abs_z(zz)), "framework")
        if self.free(xx, y, zz):
            self.put_if_absent((self.abs_x(xx), py, self.abs_z(zz)), "framework")
        if self.free(xx, yy, z):
            self.put_if_absent((self.abs_x(xx), self.abs_y(yy), pz), "framework")

    def row(self, x, y, z, bc):
        if bc != 2 or y not in (0, 8):
            return
        if x in (0, 8):
            nx = x - 1 if x == 0 else x + 1
            if self.free(nx, y, z):
                self.put((self.abs_x(nx), self.abs_y(y), self.abs_z(z)), "row")
        if z in (0, 8):
            nz = z - 1 if z == 0 else z + 1
            if self.free(x, y, nz):
                self.put((self.abs_x(x), self.abs_y(y), self.abs_z(nz)), "row")

    def column(self, x, y, z, bc):
        if bc != 2 or y in (0, 8):
            return
        if x in (0, 8):
            for bs in (2, 1):
                nx = x - bs if x == 0 else x + bs
                if self.free(nx, y, z):
                    self.put((self.abs_x(nx), self.abs_y(y), self.abs_z(z)), "column")
        if z in (0, 8):
            for bs in (2, 1):
                nz = z - bs if z == 0 else z + bs
                if self.free(x, y, nz):
                    self.put((self.abs_x(x), self.abs_y(y), self.abs_z(nz)), "column")

        xbs = -1 if x == 0 else 1
        zbs = -1 if z == 0 else 1
        if (not self.unit_exists(self.dx + xbs, self.dy, self.dz + zbs)
                and not self.unit_exists(self.dx, self.dy, self.dz + zbs)
                and not self.unit_exists(self.dx + xbs, self.dy, self.dz)):
            self.put((self.abs_x(x + xbs), self.abs_y(y), self.abs_z(z + zbs)), "column")

    def wall(self, x, y, z, bc):
        if bc != 2 or y not in (0, 8):
            return
        ny = y - 1 if y == 0 else y + 1
        if self.free(x, ny, z):
            self.put((self.abs_x(x), self.abs_y(ny), self.abs_z(z)), "wall")

    def floor(self, x, y, z, bc):
        if y in (0, 8) and 0 < x < 8 and 0 < z < 8:
            self.put(self.abs(x, y, z), "floor")

    # --- the four structures ---------------------------------------------------
    def inner_column(self):
        if self.structures["innerColumn"] is None:
            return
        is_wall_empty = (self.structures["innerWall"] is None
                         and self.structures["gate"] is None)
        if not self._inner_column_placeable(is_wall_empty):
            return
        self.stamp((self.dx * 8 + 7, self.dy * 8 + 1, self.dz * 8 + 7),
                   "innerColumn", "0", False)

    def _inner_column_placeable(self, is_wall_empty):
        u_nw = self.layout.unit(self.dx, self.dy, self.dz)
        u_ne = self.layout.unit(self.dx + 1, self.dy, self.dz)
        u_sw = self.layout.unit(self.dx, self.dy, self.dz + 1)
        u_se = self.layout.unit(self.dx + 1, self.dy, self.dz + 1)
        if None in (u_nw, u_ne, u_sw, u_se):
            return False
        conflicting = (u_nw.has_any(EAST) or u_nw.has_any(SOUTH)
                       or u_ne.has_any(WEST) or u_ne.has_any(SOUTH)
                       or u_sw.has_any(EAST) or u_sw.has_any(NORTH)
                       or u_se.has_any(WEST) or u_se.has_any(NORTH))
        return (not conflicting) or is_wall_empty

    def _inner_side_placeable(self, side, accepts_gates):
        """canBePlaced for InnerStructure: both units must carry the matching wall flag,
        and the gate flag pair must match what the component accepts."""
        unit = self.layout.unit(self.dx, self.dy, self.dz)
        nb = self.layout.unit(self.dx + (1 if side == EAST else 0),
                              self.dy,
                              self.dz + (1 if side == SOUTH else 0))
        if unit is None or nb is None:
            return False
        if side == SOUTH:
            walls = nb.has_wall(NORTH) and unit.has_wall(SOUTH)
            gates = nb.is_gate(NORTH) and unit.is_gate(SOUTH)
        else:
            walls = nb.has_wall(WEST) and unit.has_wall(EAST)
            gates = nb.is_gate(WEST) and unit.is_gate(EAST)
        if not walls:
            return False
        return gates == accepts_gates

    def _out_shift(self, role):
        """3 deep structures shift one layer outward, 1 deep ones sit on the border."""
        return 1 if len(DEFAULT_STRUCTURES[role]) and self._depth(role) == 3 else 0

    def _depth(self, role):
        cells = self.structures[role]
        if role == "innerColumn":
            return 3
        xs = [i for (i, j, k) in cells]
        zs = [k for (i, j, k) in cells]
        # the anchor runs one axis; depth is the extent along the structure's own z for
        # the walls, always 3 for the generated defaults
        return 3

    def inner_structures(self):
        for role, accepts_gates in (("innerWall", False), ("gate", True)):
            if self.structures[role] is None:
                continue
            for side in (SOUTH, EAST):
                if not self._inner_side_placeable(side, accepts_gates):
                    continue
                depth3 = True
                out = 1 if depth3 else 0
                if side == SOUTH:
                    anchor = (self.abs_x(0) + 1, self.abs_y(0) + 1,
                              self.abs_z(0) + 8 - out)
                    rot = "0"
                else:
                    anchor = (self.abs_x(0) + 8 + out, self.abs_y(0) + 1,
                              self.abs_z(0) + 1)
                    rot = "90"
                self.stamp(anchor, role, rot, role == "gate")

    def outer_wall(self):
        if self.structures["outerWall"] is None:
            return
        out = 1
        if not self.unit_exists(self.dx, self.dy, self.dz - 1):
            self.stamp((self.abs_x(1), self.abs_y(1), self.abs_z(0) - out),
                       "outerWall", "0", False)
        if not self.unit_exists(self.dx, self.dy, self.dz + 1):
            self.stamp((self.abs_x(7), self.abs_y(1), self.abs_z(8) + out),
                       "outerWall", "180", False)
        if not self.unit_exists(self.dx + 1, self.dy, self.dz):
            self.stamp((self.abs_x(8) + out, self.abs_y(1), self.abs_z(1)),
                       "outerWall", "90", False)
        if not self.unit_exists(self.dx - 1, self.dy, self.dz):
            self.stamp((self.abs_x(0) - out, self.abs_y(1), self.abs_z(7)),
                       "outerWall", "270", False)

    # --- the walk --------------------------------------------------------------
    def export(self):
        for dy, layer in self.layout.layers.items():
            for (dx, dz) in layer:
                self.dx, self.dy, self.dz = dx, dy, dz
                self.layer_map = layer
                for x in range(9):
                    for y in range(9):
                        for z in range(9):
                            bc = boundary_count(x, y, z)
                            self.framework(x, y, z, bc)
                            self.row(x, y, z, bc)
                            self.column(x, y, z, bc)
                            self.wall(x, y, z, bc)
                            self.floor(x, y, z, bc)
                self.inner_column()
                self.inner_structures()
                self.outer_wall()
        return self.blocks


def export(layout: Layout, palette=None):
    return Exporter(layout, palette).export()
