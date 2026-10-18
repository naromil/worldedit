"""scene.py — the four scene inputs + design/site compositing.

A Scene is a thin value object: the sparse block map, the Stack everything
must resolve through, the ghost set (cells rendered as background), camera and
paint options. All constructors are read-only over the toolchain readers.
"""
from __future__ import annotations

import os
import sys
import importlib

import assets as assets_mod


class Scene:
    def __init__(self, blocks: dict, stack=None, *, ghost: set | None = None,
                 origin=(0, 0, 0), yaw="NE", label: str = "", box=None):
        self.blocks = dict(blocks)
        self.stack = stack or assets_mod.Stack.from_instance()
        self.ghost = set(ghost or ())
        self.origin = tuple(origin)
        self.yaw = yaw
        self.label = label
        # the volume the source declares, ((x0,y0,z0),(x1,y1,z1)) in design
        # coordinates — often larger than the extent the blocks occupy, which is
        # exactly the distinction a caption has to keep. None when the source
        # declares no volume.
        self.box = tuple(box) if box else None

    @property
    def palette(self):
        import collections
        return collections.Counter(self.blocks.values())

    def states(self):
        return sorted(set(self.blocks.values()))

    def bounds(self):
        xs = [c[0] for c in self.blocks]; ys = [c[1] for c in self.blocks]
        zs = [c[2] for c in self.blocks]
        if not xs:
            return (0, 0, 0), (0, 0, 0)
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def default_stack():
    return assets_mod.Stack.from_instance()


def from_build(b, stack=None, label="build") -> Scene:
    """schemgen.Build -> Scene (its blocks dict is already design-space)."""
    stack = stack or default_stack()
    return Scene(b.blocks, stack, label=label)


def from_schem(path: str, stack=None) -> Scene:
    """.schem (Sponge v2) -> Scene, with WorldEdit's Offset honoured."""
    _here = os.path.dirname(os.path.abspath(__file__))
    if _here not in sys.path:
        sys.path.insert(0, _here)
    parent = os.path.dirname(_here)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    import verify
    d = verify.decode(path)
    stack = stack or default_stack()
    off = d.get("offset") or (0, 0, 0)
    dims = d.get("dims")
    blocks = {(x + off[0], y + off[1], z + off[2]): s
              for (x, y, z), s in d["blocks"].items()}
    box = None
    if dims:
        box = (tuple(off), tuple(off[i] + int(dims[i]) - 1 for i in range(3)))
    return Scene(blocks, stack, label=os.path.basename(path), box=box)


def from_nbt(path: str, stack=None) -> Scene:
    """vanilla structure template (.nbt) -> Scene."""
    _here = os.path.dirname(os.path.abspath(__file__))
    if _here not in sys.path:
        sys.path.insert(0, _here)
    parent = os.path.dirname(_here)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    import verify
    d = verify.decode_structure(path)
    stack = stack or default_stack()
    dims = d.get("dims")
    box = None
    if dims:
        box = ((0, 0, 0), tuple(int(dims[i]) - 1 for i in range(3)))
    return Scene(d["blocks"], stack, label=os.path.basename(path), box=box)


def load_script(module_path: str, func: str = "build", stack=None):
    """-> (Scene, module) for a build script.

    The module is returned as well so callers can read its own site constants
    (REGION_DIR, X0/Y0/Z0, W/H/L, ORIGIN, FLOOR_Y) instead of being told them.
    """
    _here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(_here)
    script_dir = os.path.dirname(os.path.abspath(module_path))
    for p in (parent, script_dir):
        if p not in sys.path:
            sys.path.insert(0, p)
    name = os.path.basename(module_path)
    stem = name[:-3] if name.endswith(".py") else name
    mod = importlib.import_module(stem)
    fn = getattr(mod, func)
    b = fn()
    stack = stack or default_stack()
    dims = [getattr(mod, a, None) for a in ("W", "H", "L")]
    box = None
    if all(isinstance(v, int) and v > 0 for v in dims):
        box = ((0, 0, 0), (dims[0] - 1, dims[1] - 1, dims[2] - 1))
    return Scene(b.blocks, stack, label=stem, box=box), mod


def from_script(module_path: str, func: str = "build", stack=None) -> Scene:
    """A build script (e.g. builds/library_gallery_above_and_beyond.py) -> Scene."""
    sc, _mod = load_script(module_path, func, stack)
    return sc


from_world_worldscan = None


def from_world(region_dir: str, box, stack=None) -> Scene:
    """The site's real terrain: worldscan.read_box over (x0,x1,z0,z1,y0,y1)."""
    _here = os.path.dirname(os.path.abspath(__file__))
    parent = os.path.dirname(_here)
    for p in (parent, _here):
        if p not in sys.path:
            sys.path.insert(0, p)
    import worldscan
    x0, x1, z0, z1, y0, y1 = box
    blocks, _names = worldscan.read_box(region_dir, x0, x1, z0, z1, y0, y1)
    stack = stack or default_stack()
    # keep save coordinates (y0..y1 as-is); callers shift with origin
    shifted = {(x - x0, y, z - z0): s for (x, y, z), s in blocks.items()}
    return Scene(shifted, stack, label=region_dir)


def overlay(design: Scene, existing: Scene, base=(0, 0, 0)) -> Scene:
    """Design + existing site in one scene; may contain duplicate cells.

    `base` is the design origin in the existing scene's coordinate space.
    Cells the design occupies paint over the site; site cells the design does
    not touch stay as ghost background. The composite declares the *design's*
    volume: it is the design that is being read, and a free camera frames on it.
    """
    x0, y0, z0 = base
    out = dict(existing.blocks)
    for (x, y, z), s in design.blocks.items():
        out[(x + x0, y + y0, z + z0)] = s
    ghost = set(existing.blocks) - {(x + x0, y + y0, z + z0)
                                    for (x, y, z) in design.blocks}
    st = design.stack or existing.stack
    return Scene(out, st, ghost=ghost, label=design.label or existing.label,
                 box=design.box)


def to_world(scene: Scene, x0: int, y0: int, z0: int) -> Scene:
    """Rebase scene cells into world coordinates at the paste anchor."""
    blocks = {(x + x0, y + y0, z + z0): s for (x, y, z), s in scene.blocks.items()}
    return Scene(blocks, scene.stack, label=scene.label)
