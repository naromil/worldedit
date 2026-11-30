"""assets.py — resolve every block state through the instance's real resource stack.

Sources, in precedence order (later wins within a namespace):

  1. vanilla client jar            (libraries/com/mojang/minecraft/<ver>/…-client.jar)
  2. every jar in minecraft/mods/  (this is what "mod_resources" means in-game)
  3. enabled resource packs        (options.txt `resourcePacks`, in order)
     — `file/<x>` entries resolve to resourcepacks/<x> (dir or zip)
     — `vanilla` and `mod_resources` are placeholders, skipped here
     — `Moonlight Mods Dynamic Assets` resolves to the moonlight jar's own assets

Read-only over the game tree. The only cache is in memory.
"""
from __future__ import annotations

import io
import json
import os
import re
import zipfile
from dataclasses import dataclass, field

# ------------------------------------------------------------------- geometry

FACES = ("down", "up", "north", "south", "west", "east")
# face name -> the axis it lies on + which sign of the neighbour cell it culls against
FACE_DIR = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
            "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}


@dataclass
class Face:
    texture: str | None = None          # resolved texture name ("minecraft:block/x")
    uv: tuple | None = None             # (u0, v0, u1, v1) in 0..16 texture units
    cullface: str | None = None
    rotation: int | None = None         # 0/90/180/270 of the UV rect
    tintindex: int | None = None
    shade: bool = True


@dataclass
class Cuboid:
    """Axis-aligned box in 1/16 block units (0..16). A zero-thickness axis makes
    it a two-sided plane (element where from == to on that axis, e.g. plant cross)."""
    from_: tuple
    to: tuple
    faces: dict = field(default_factory=dict)   # face name (or "N"/"S" side of a plane) -> Face

    def full_cube(self) -> bool:
        return (self.from_ == (0, 0, 0) and self.to == (16, 16, 16))


@dataclass
class Resolved:
    state: str
    name: str
    props: dict
    cuboids: list
    tint_face: dict = field(default_factory=dict)   # tintindex -> first face that carries it
    placeholder: str | None = None                  # not None => draw a labelled box with this label
    unsupported: str | None = None                  # why this cannot be drawn faithfully


# --------------------------------------------------------------- cull shapes

# face name -> the face on the other side of the cell
OPPOSITE = {"down": "up", "up": "down", "north": "south", "south": "north",
            "west": "east", "east": "west"}
# face name -> (the axis its normal lies on, whether it points along +axis)
FACE_AXIS = {"down": (1, False), "up": (1, True), "north": (2, False),
             "south": (2, True), "west": (0, False), "east": (0, True)}

_UNIT_EPS = 0.01


def _reaches_plane(lo, hi, axis, plane) -> bool:
    """Does the [lo, hi] box reach `plane` on `axis` and span 0..16 on the other two?

    A model element is in 1/16 units, and models do carry float noise (a rotated
    full cube lands on 8.9e-16, not 0), so the span test is `_UNIT_EPS`-tolerant.
    """
    if not (lo[axis] - _UNIT_EPS <= plane <= hi[axis] + _UNIT_EPS):
        return False
    return all(lo[i] <= _UNIT_EPS and hi[i] >= 16.0 - _UNIT_EPS
               for i in range(3) if i != axis)


def covers_own_face(cub: Cuboid, direction: str) -> bool:
    """Does `cub` fill the cell's own boundary face looking along `direction`?"""
    axis, positive = FACE_AXIS[direction]
    return _reaches_plane(cub.from_, cub.to, axis, 16.0 if positive else 0.0)


def covers_shared_face(cub: Cuboid, direction: str) -> bool:
    """Does `cub`, read as a cuboid of the cell `direction` away from ours, fill
    the face the two cells share?

    The mirror of `covers_own_face`: the shared plane is the neighbour's own near
    side, so a full cube and a slab resting against us both reach it, and only the
    full cube spans the other two axes.
    """
    axis, positive = FACE_AXIS[direction]
    return _reaches_plane(cub.from_, cub.to, axis, 0.0 if positive else 16.0)


def covering_cuboids(res: Resolved, direction: str) -> list:
    """-> the cuboids of `res` whose shape covers the whole face it shares with
    the cell on its `direction` side (see `covers_shared_face`)."""
    return [c for c in res.cuboids if covers_shared_face(c, direction)]


def omitted_faces(res: Resolved) -> list:
    """-> the outward directions whose whole boundary face this model never draws.

    A model can fill its cell and still omit a face. `minecraft:chiseled_bookshelf`
    is the shipped case: its five-face body has no front, and the blockstate draws
    that face with six `_slot_*` parts, one per slot, each conditioned on the facing
    and on that slot's own state. The omitted face is therefore a *state-driven*
    one: when the parts that supply it apply, the cell is closed like any other;
    when none does — a resolver that ignores `multipart` conditions — this renderer
    sees straight through it. A direction is a hole when a cuboid covers that
    boundary face and no cuboid draws it. A merely inset model (a chain, a potted
    plant) is not one: nothing covers that face in the first place, so there is
    nothing to see through.
    """
    out = []
    for d in FACES:
        if any(covers_own_face(c, d) for c in res.cuboids) and \
                not any(d in c.faces for c in res.cuboids):
            out.append(d)
    return out


# -------------------------------------------------------- default states

# What the game fills in for a property a state string leaves out (the block's
# default state). Build scripts often write a bare id ("minecraft:end_rod",
# "minecraft:redstone_lamp"); WorldEdit and /setblock place the default state,
# so the renderer draws that instead of finding no variant.
_DEFAULT_PROPS = {
    "lit": "false", "hanging": "false", "waterlogged": "false", "powered": "false",
    "open": "false", "snowy": "false", "attached": "false", "occupied": "false",
    "in_wall": "false", "triggered": "false", "enabled": "true", "unstable": "false",
    "axis": "y", "half": "bottom", "type": "bottom", "shape": "straight",
    "facing": "north", "face": "wall", "hinge": "left", "part": "foot",
    "age": "0", "level": "0", "rotation": "0", "power": "0", "moisture": "0",
    "vertical_direction": "up", "thickness": "tip",
}
_FACING_UP = ("end_rod", "lightning_rod", "amethyst_cluster", "_amethyst_bud")


def default_prop(name: str, prop: str):
    """-> the default value of `prop` for block `name`, or None if not known."""
    tail = name.split(":")[-1]
    if prop == "facing":
        if tail == "hopper":
            return "down"
        if tail.endswith(_FACING_UP):
            return "up"
    return _DEFAULT_PROPS.get(prop)


# ------------------------------------------------------------------- sources

class _Source:
    """One jar or directory that contains assets/<ns>/…."""

    def name(self) -> str: ...

    def read(self, relpath: str) -> bytes | None:
        """relpath is like 'assets/minecraft/blockstates/oak_stairs.json'."""

    def entries(self, prefix: str) -> list: ...


class _JarSource(_Source):
    def __init__(self, label: str, path: str):
        self._label, self._path = label, path
        self._z = zipfile.ZipFile(path)
        self._names = set(self._z.namelist())
        # some old jars nest under mods/<ns>/
        self._roots = [""]
        for n in list(self._names)[:4000]:
            if n.endswith("pack.mcmeta") and n.count("/") == 1:
                self._roots = [n[:-len("pack.mcmeta")]]
                break
        self._hosts = None

    def name(self):
        return f"{self._label} ({os.path.basename(self._path)})"

    def _candidates(self, relpath):
        for root in self._roots:
            old = relpath.replace(f"assets/{_ns_of(relpath)}/",
                                  f"mods/{_ns_of(relpath)}/assets/{_ns_of(relpath)}/", 1) \
                if relpath.startswith("assets/") else relpath
            yield root + relpath, root + old

    def read(self, relpath: str):
        base = relpath
        yielded = []
        for root in self._roots:
            if root + base in self._names:
                return self._z.read(root + base)
        # legacy layout: mods/<ns>/assets/<ns>/…
        if relpath.startswith("assets/"):
            parts = relpath.split("/")
            ns = parts[1]
            legacy = f"mods/{ns}/" + relpath
            if legacy in self._names:
                return self._z.read(legacy)
        return None

    def entries(self, prefix: str):
        return [n for n in self._names if n.startswith(prefix + "/") if n != prefix]


def _ns_of(relpath: str) -> str:
    return relpath.split("/")[1] if relpath.startswith("assets/") else ""


class _DirSource(_Source):
    def __init__(self, label: str, root: str):
        self._label, self._root = label, root

    def name(self):
        return f"{self._label} ({self._root})"

    def read(self, relpath: str):
        p = os.path.join(self._root, relpath)
        try:
            with open(p, "rb") as fh:
                return fh.read()
        except FileNotFoundError:
            return None

    def entries(self, prefix: str):
        out = []
        base = os.path.join(self._root, prefix)
        if os.path.isdir(base):
            for dirpath, _dirs, files in os.walk(base):
                for f in files:
                    p = os.path.join(dirpath, f)
                    out.append(os.path.relpath(p, self._root))
        return out


class Unresolved:
    """A state the stack could not resolve. Truthfully unrenderable."""

    def __init__(self, reason: str):
        self.reason = reason

    def __repr__(self):
        return f"Unresolved({self.reason!r})"


def _is_unresolved(x) -> bool:
    return isinstance(x, Unresolved)


# ------------------------------------------------------------------- instance

def find_mc_dir() -> str:
    """Default instance dir on this machine (the CABIN one this toolchain targets)."""
    d = ("/ntfs/_naromil/Minecraft/PrismLauncher/instances/"
         "CABIN- Create Above & Beyond In Newer/minecraft")
    return d if os.path.isdir(d) else os.path.expanduser("~/.minecraft")


def find_vanilla_jar(mc_dir: str) -> str | None:
    """Vanilla client jar from the Prism library tree (no asset index needed).

    The instance's own target version (from mmc-pack.json / instance.cfg) is
    preferred — JSON shapes shift between majors — then the newest release-parse
    in the library tree.
    """
    candidates = [
        # prism layout: <root>/instances/<inst>/minecraft -> libraries live beside instances/
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(mc_dir))),
                     "libraries", "com", "mojang", "minecraft"),
        os.path.join(os.path.dirname(mc_dir), ".minecraft", "libraries"),
        os.path.expanduser("~/.local/share/PrismLauncher/libraries/com/mojang/minecraft"),
    ]

    def preferred_versions():
        vers = []
        pack = os.path.join(os.path.dirname(mc_dir), "mmc-pack.json")
        try:
            with open(pack, "r", errors="replace") as fh:
                doc = json.load(fh)
            for c in doc.get("components", []):
                if c.get("uid") == "net.minecraft" and c.get("version"):
                    vers.append(c["version"])
        except (OSError, json.JSONDecodeError):
            pass
        return vers

    for root in candidates:
        if not os.path.isdir(root):
            continue

        def ver_key(v):
            try:
                return tuple(int(x) for x in v.split("."))
            except ValueError:
                return (0,)

        wanted = preferred_versions()
        vers = sorted(os.listdir(root), key=ver_key, reverse=True)
        ordered = [v for v in wanted if v in vers] + [v for v in vers if v not in wanted]
        for v in ordered:                              # instance version, else newest
            if v.startswith("2") or v.startswith("26"):
                continue                               # snapshots/newer-parsing formats
            jdir = os.path.join(root, v)
            if not os.path.isdir(jdir):
                continue
            for j in sorted(os.listdir(jdir)):
                if j == f"minecraft-{v}-client.jar":
                    return os.path.join(jdir, j)
    return None


def pack_sources(mc_dir: str) -> tuple:
    """-> ([(label, Source)… for mods], [(label, Source)… for resource packs, in-game order])"""
    packs = []
    signature = {"vanilla", "mod_resources"}
    mods_dir = os.path.join(mc_dir, "mods")
    moonlight = None
    mods = []
    if os.path.isdir(mods_dir):
        for f in sorted(os.listdir(mods_dir)):
            p = os.path.join(mods_dir, f)
            if not f.endswith(".jar"):
                continue
            if f.startswith("moonlight"):
                moonlight = p
            mods.append((f, _JarSource("mod jar", p)))
    opt = os.path.join(mc_dir, "options.txt")
    if os.path.exists(opt):
        with open(opt, "r", errors="replace") as fh:
            text = fh.read()
        m = re.search(r'^resourcePacks:(.+)$', text, re.M)
        if m:
            try:
                names = json.loads(m.group(1))
            except json.JSONDecodeError:
                names = re.findall(r'"([^"]+)"', m.group(1))
            rp_dir = os.path.join(mc_dir, "resourcepacks")
            for n in names:
                if n in signature:
                    continue
                if n == "Moonlight Mods Dynamic Assets" and moonlight:
                    packs.append(("pack " + n, _JarSource("pack " + n, moonlight)))
                    continue
                if n.startswith("file/"):
                    n = n[len("file/"):]
                p = os.path.join(rp_dir, n)
                if os.path.isdir(p):
                    packs.append(("pack " + n, _DirSource("pack " + n, p)))
                elif os.path.exists(p) and p.endswith(".zip"):
                    packs.append(("pack " + n, _JarSource("pack " + n, p)))
    return mods, packs


class Stack:
    """Block-state resolver over the instance's resource stack."""

    @classmethod
    def from_instance(cls, mc_dir: str | None = None, world: str | None = None) -> "Stack":
        return cls(mc_dir or find_mc_dir(), world=world)

    def __init__(self, mc_dir: str, world: str | None = None, version: str | None = None):
        self.mc_dir = mc_dir
        self.world = world
        vanilla = find_vanilla_jar(mc_dir)
        if not vanilla:
            raise FileNotFoundError(
                "vanilla client jar not found under "
                + os.path.dirname(os.path.dirname(mc_dir)) + "/libraries")
        jar = _JarSource("vanilla jar", vanilla)
        mods, packs = pack_sources(mc_dir)
        # in-game order: vanilla, mod_resources (implemented directly), then packs
        self.sources = [jar]
        self.sources += [s for _l, s in mods]
        self.sources += [s for _l, s in packs]
        self.source_names = [jar.name()] + [l for l, _ in mods] + [l for l, _ in packs]

        self._blockstates: dict = {}
        self._models: dict = {}
        self._tex_bytes: dict = {}
        self._resolved: dict = {}

    # -- lookups --------------------------------------------------------
    def _asset_paths(self, ns: str, kind: str, name: str):
        p = f"assets/{ns}/{kind}/{name}"
        return p

    def _json(self, kind: str, ref: str, ns_default: str = "minecraft"):
        """`kind` is 'blockstates' or 'models'; `ref` is 'block/oak_stairs'
        (optionally 'minecraft:block/oak_stairs') — the file is
        assets/<ns>/<kind>/<ref>.json."""
        ns, sep, path = ref.partition(":")
        if not sep:
            ns, path = ns_default or "minecraft", ref
        p = f"assets/{ns}/{kind}/{path}.json"
        cached = self._blockstates.get(p) if kind == "blockstates" else self._models.get(p)
        if cached is not None:
            return cached
        for src in reversed(self.sources):
            raw = src.read(p)
            if raw is not None:
                try:
                    doc = json.loads(raw)
                except json.JSONDecodeError as e:
                    return Unresolved(f"unparsable {kind} JSON in {p}: {e}")
                if kind == "blockstates":
                    self._blockstates[p] = doc
                else:
                    self._models[p] = doc
                return doc
        return Unresolved(f"no source has {p} (looked in {len(self.sources)} sources)")

    def _tex_raw(self, ref: str):
        """`ref` is 'minecraft:block/smooth_stone' — the file is
        assets/<ns>/textures/block/smooth_stone.png. A ref that already starts
        with 'textures/' (some pack configs) is also accepted."""
        ns, sep, path = ref.partition(":")
        if not sep:
            ns, path = "minecraft", ref
        if path.startswith("textures/"):
            path = path[len("textures/"):]
        p = f"assets/{ns}/textures/{path}.png"
        if p in self._tex_bytes:
            return self._tex_bytes[p]
        for src in reversed(self.sources):
            raw = src.read(p)
            if raw is not None:
                self._tex_bytes[p] = raw
                return raw
        self._tex_bytes[p] = None
        return None

    # -- blockstate -> model refs ---------------------------------------
    @staticmethod
    def _state_string(name: str, props: dict) -> str:
        if not props:
            return name
        return f"{name}[{','.join(f'{k}={props[k]}' for k in sorted(props))}]"

    def _pick_variant(self, variants: dict, props: dict, name: str = ""):
        """-> [(model, x, y, uvlock)…] or Unresolved.

        With the block `name`, properties the state leaves out take the game's
        default (see `default_prop`), as a paste of the bare id does in game."""
        if isinstance(variants, list):        # plain "variants" list form (rare)
            return variants, []
        key = ",".join(f"{k}={props[k]}" for k in sorted(props) if props[k] != "")
        if key in variants:                    # exact
            e = variants[key]
            return e, []
        # candidates whose every pair matches the state (key may omit some props)
        best, best_score = None, -1
        for k in variants:
            pairs = [p for p in k.split(",") if p]
            ok = all(("=" in p and props.get(p.split("=", 1)[0]) == p.split("=", 1)[1]) for p in pairs)
            if not ok:
                # tolerate a key containing a property the state lacks — unusable
                continue
            if len(pairs) > best_score:
                best, best_score = variants[k], len(pairs)
        if best is None and name:
            # a state that leaves properties out ("minecraft:end_rod") is the
            # block's default state in game; fill the missing ones with it
            filled = dict(props)
            for k in variants:
                for p in k.split(","):
                    key_name = p.split("=", 1)[0]
                    if p and key_name not in filled:
                        filled[key_name] = default_prop(name, key_name)
            filled = {k: v for k, v in filled.items() if v is not None}
            if filled != props:
                best, _ = self._pick_variant(variants, filled)
            if best is None:                   # a default we don't know: the first
                for k in variants:             # variant that agrees with what is given
                    pairs = [p.split("=", 1) for p in k.split(",") if "=" in p]
                    if all(props.get(a, b) == b for a, b in pairs):
                        best = variants[k]
                        break
        if best is None:
            return None, []
        return best, []

    def _when_matches(self, when, props: dict) -> bool:
        """-> does one `multipart` part's `when` hold for `props`?

        The forms the blockstate format carries: absent (no condition), a bare
        string ("facing=east"; "," joins conditions, "|" picks a value), a map of
        property -> value (a conjunction: a JSON `true`/`false` IS the value, ""
        is the wildcard), a list (OR of any of those), and a map whose "AND"/"OR"
        key holds any of those as a conjunction/disjunction. Keys may carry the
        `state|` prefix. Every part whose condition holds applies, and the parts'
        geometry merges — that is how a chiseled bookshelf gets its front.

        `props` holds the state string's properties; a condition naming a property
        the state does not carry cannot be true.
        """
        if when is None or when is True:
            return True
        if isinstance(when, str):
            cond = {}
            for pair in when.split(","):
                if not pair:
                    continue
                k, eq, v = pair.partition("=")
                if not eq:                    # not a condition the game accepts
                    return False
                cond[k.strip()] = v.strip()
            return self._when_matches(cond, props)
        if isinstance(when, list):            # OR of groups
            return any(self._when_matches(w, props) for w in when)
        if not isinstance(when, dict):
            return False
        for k, v in when.items():
            key = k.replace("state|", "")
            if key in ("AND", "OR"):          # conjunction / disjunction of groups
                subs = v if isinstance(v, list) else [v]
                hits = [self._when_matches(s, props) for s in subs]
                if not (all(hits) if key == "AND" else any(hits)):
                    return False
                continue
            val = props.get(key)
            if val is None:
                return False
            if v == "":
                continue                      # "" is the wildcard; the rest still has to hold
            if isinstance(v, bool):           # a JSON true/false is the property's value
                if val != ("true" if v else "false"):
                    return False
            elif isinstance(v, dict):
                if not self._when_matches(v, props):
                    return False
            elif isinstance(v, list):
                if val not in [str(x) for x in v]:
                    return False
            else:
                s = str(v)
                alts = s.split("|")
                if val not in alts:
                    return False
        return True

    # -- model chain ----------------------------------------------------
    def _chain(self, model_ref: str):
        """-> (merged textures dict, elements list|None, unsupported string|None, path list)"""
        textures = {}
        elements = None
        unsupported = None
        chain = []
        ref = model_ref
        seen = set()
        while True:
            if ref in seen:
                unsupported = f"model parent cycle at {ref}"
                break
            seen.add(ref)
            doc = self._json("models", ref, ns_default=None)
            if isinstance(doc, Unresolved):
                if unsupported is None:
                    unsupported = doc.reason
                break
            chain.append(ref)
            for k in ("top", "bottom", "side", "particle", "cross", "wall", "texture",
                      "plant", "north", "south", "west", "east", "front", "ladder"):
                if k in doc.get("textures", {}) and k not in textures:
                    textures[k] = doc["textures"][k]
            for k, v in doc.get("textures", {}).items():
                if k not in textures:
                    textures[k] = v
            if elements is None and "elements" in doc:
                elements = doc["elements"]
            loader = doc.get("loader")
            if loader and loader not in ("minecraft:model", None):
                # A model we cannot evaluate (Forge OBJ, Create kinetics, Fusion
                # connectables). Name the loader — and the model's own `type`,
                # which is why it exists — so the report says what this is.
                mtype = doc.get("type")
                unsupported = (f"custom model loader {loader!r}"
                               + (f" (type {mtype!r})" if mtype else ""))
                break
            p = doc.get("parent")
            if not p:
                break
            ns, _, path = p.partition(":")
            if not path:
                ns, path = "minecraft", p
            ref = f"{ns}:{path}"
        return textures, elements, unsupported, chain

    def _resolve_tex_var(self, textures: dict, var: str, seen: set | None = None) -> str | None:
        """'#side' -> '#texture' -> 'minecraft:block/texture'; None when unresolvable."""
        if seen is None:
            seen = set()
        if var is None:
            return None
        if not var.startswith("#"):
            return var
        if var.startswith("#"):
            key = var[1:]
            if key in seen:
                return None
            seen.add(key)
            return self._resolve_tex_var(textures, textures.get(key), seen)
        return var

    def _build_cuboids(self, elements, textures) -> list:
        cuboids = []
        for el in elements:
            f3 = [float(v) for v in el["from"]]
            t3 = [float(v) for v in el["to"]]
            faces = {}
            shade = el.get("shade", True)
            for fname, fd in (el.get("faces") or {}).items():
                f = Face(shade=shade)
                texvar = fd.get("texture")
                if texvar:
                    f.texture = self._resolve_tex_var(textures, texvar)
                f.uv = fd.get("uv")
                f.cullface = fd.get("cullface")
                f.rotation = fd.get("rotation")
                f.tintindex = fd.get("tintindex")
                faces[fname] = f
            c = Cuboid(tuple(f3), tuple(t3), faces)
            cuboids.append(c)
        return cuboids

    def _fallback_cuboids(self, name: str, props: dict, textures: dict):
        """Shape families drawn from blockstate geometry when a model has no elements."""
        n = name.split(":")[1] if ":" in name else name
        side = textures.get("side") or textures.get("wall")
        top = textures.get("top") or textures.get("wall")
        planks = textures.get("plank") or side
        tex_all = side or top

        def box(a, b, face_tex, cull=None):
            fc = {}
            for fn in FACES:
                fc[fn] = Face(texture=face_tex, cullface=cull if cull == fn else None)
            return Cuboid(a, b, fc)

        if "_fence" in n or "_wall" in n:
            ns = [box((7, 0, 7), (9, 16, 9), tex_all)]
            for d, name in (("north", "north"), ("south", "south"),
                            ("west", "west"), ("east", "east")):
                if props.get(name) == "true" if isinstance(props.get(name), str) else False:
                    pass
            for d in ("north", "south", "west", "east"):
                if str(props.get(d)) == "true":
                    if d == "north":
                        ns.append(box((5.8, 12, 0), (10.2, 15, 7.8), tex_all))
                        ns.append(box((5.8, 6, 0), (10.2, 9, 7.8), tex_all)) if "_wall" in n else None
                    if d == "south":
                        ns.append(box((5.8, 12, 8.2), (10.2, 15, 16), tex_all))
                        ns.append(box((5.8, 6, 8.2), (10.2, 9, 16), tex_all)) if "_wall" in n else None
                    if d == "west":
                        ns.append(box((0, 12, 5.8), (7.8, 15, 10.2), tex_all))
                        ns.append(box((0, 6, 5.8), (7.8, 9, 10.2), tex_all)) if "_wall" in n else None
                    if d == "east":
                        ns.append(box((8.2, 12, 5.8), (16, 15, 10.2), tex_all))
                        ns.append(box((8.2, 6, 5.8), (16, 9, 10.2), tex_all)) if "_wall" in n else None
            return ns
        if "_pane" in n or "pane" == n:
            axis_ns = str(props.get("north")) == "true" or str(props.get("south")) == "true"
            axis_ew = str(props.get("east")) == "true" or str(props.get("west")) == "true"
            tex = tex_all
            if not axis_ns and not axis_ew:
                return [box((7, 0, 7), (9, 16, 9), tex)]
            out = []
            if axis_ns:
                out.append(box((7, 0, 0), (9, 16, 16), tex))
            if axis_ew:
                out.append(box((0, 0, 7), (16, 16, 9), tex))
            return out
        if "_chain" in n or n.startswith("chain"):
            if props.get("axis", "y") in ("x", "z"):
                a, b = ((0, 8, 7.2), (16, 9, 8.8)) if props["axis"] == "x" \
                    else ((7.2, 8, 0), (8.8, 9, 16))
            else:
                a, b = (7.2, 0, 7.2), (8.8, 16, 8.8)
            return [box(a, b, tex_all or "minecraft:block/chain")]
        return None

    # -- the main entry point -------------------------------------------
    def resolve(self, state: str) -> Resolved | Unresolved:
        if state in self._resolved:
            return self._resolved[state]
        out = self._resolve_slow(state)
        self._resolved[state] = out
        return out

    def _resolve_slow(self, state: str) -> Resolved | Unresolved:
        name = state.split("[")[0]
        props = {}
        if "[" in state:
            body = state.partition("[")[2].rstrip("]")
            for part in body.split(","):
                if part:
                    k, _, v = part.partition("=")
                    props[k.strip()] = v.strip()
        if name in ("minecraft:air", "minecraft:cave_air", "minecraft:void_air"):
            return Unresolved("air")
        doc = self._json("blockstates", name, ns_default=None)
        if isinstance(doc, Unresolved):
            return Unresolved(f"no blockstate: {doc.reason}")
        refs = []
        def apply_list(value):
            return value if isinstance(value, list) else [value]

        if "variants" in doc:
            entry, _ = self._pick_variant(doc["variants"], props, name)
            if entry is None:
                return Unresolved(
                    f"no variant matches state {self._state_string(name, props)}")
            aps = apply_list(entry)
        elif "multipart" in doc:
            aps = []
            for p in doc["multipart"]:
                if self._when_matches(p.get("when"), props):
                    aps += apply_list(p["apply"])
        else:
            return Unresolved(f"unsupported blockstate form in {name} (neither variants nor multipart)")

        cuboids, tint_face, unsupported = [], {}, None
        refs = []
        for e in aps:
            model_ref = e.get("model")
            if not model_ref:
                continue
            refs.append(model_ref)
            x = int(e.get("x") or 0) % 360
            y = int(e.get("y") or 0) % 360
            uvlock = e.get("uvlock", False)
            textures, elements, unsup, _chain_path = self._chain(model_ref)
            if unsup and "loader" in unsup:
                unsupported = unsupported or unsup
                continue
            if elements is None:
                fb = self._fallback_cuboids(name, props, textures)
                if fb is None:
                    unsupported = unsupported or f"model {e['model']} has no elements"
                    continue
                elements = [  # rebuild minimal element dicts from the fallback Cuboids
                    {"from": list(c.from_), "to": list(c.to),
                     "faces": {fn: {"texture": fc.texture} for fn, fc in c.faces.items()}}
                    for c in fb]
            cs = self._build_cuboids(elements, textures)
            if x:
                cs = [_rot_x(c, x) for c in cs]
            if y:
                cs = [_rot_y(c, y, uvlock) for c in cs]
            cuboids += cs
            for c in cs:
                for fn, fc in c.faces.items():
                    fc.texture = fc.texture and _ensure_ns(fc.texture)
                    if fc.tintindex is not None:
                        tint_face.setdefault(fc.tintindex, fn)
        if not cuboids:
            # Nothing to draw. A model that resolved to zero elements is a block
            # entity — the game renders it from a block entity renderer, we cannot
            # — but a model we failed to evaluate (custom loader, missing file, no
            # model for this state) is not a block entity and is not labelled one.
            if not refs:
                unsupported = unsupported or "no model applies to this state"
            label = name.split(":")[-1].replace("_", " ")
            return Resolved(
                state=state, name=name, props=props, cuboids=[], tint_face=tint_face,
                placeholder=label if unsupported else "block entity",
                unsupported=unsupported or "no drawable element")
        return Resolved(state=state, name=name, props=props, cuboids=cuboids,
                        tint_face=tint_face, unsupported=unsupported)


def _ensure_ns(tex: str | None):
    if tex is None or ":" in tex:
        return tex
    return f"minecraft:{tex}"


def _snap(v: float, tol: float = 1e-9) -> float:
    """-> `v` with a rotation's floating-point dust removed.

    cos/sin of a quarter turn are not exact in binary, so a rotation that should
    put a face exactly on a cell boundary lands 2e-15 outside it — enough to fail
    an exact `<= 8` and to make `omitted_faces`' covered-boundary test coin-flip.
    Only a value *within `tol` of an integer* is snapped, so a model's own
    fractions (0.8 for a vine, 14.98 for a sculk shrieker's inner wall) survive.
    """
    r = round(v)
    return float(r) if abs(v - r) <= tol else v


def _rot_y(c: Cuboid, deg: int, uvlock: bool) -> Cuboid:
    """Rotate a model around Y the way Minecraft variant 'y' does.

    y=90 maps north(-z)->east(+x); y=270 maps it to west. Coordinates are (x, y, z),
    y stays. Both the points *and* the face names below follow that one sense — the
    two anchor cases in the vanilla data are `carved_pumpkin` (`front` = the model's
    north face via block/orientable_with_bottom, `facing=east` -> y=90, and in game
    the carved face looks along `facing`) and `oak_stairs` (`facing=east` -> y=0 with
    the tall half at +x, `facing=south` -> y=90). A sign slip in the point rotation
    puts every offset element (a stair's half, a chest's latch, this shelf's six
    slot planes) one block from where the game draws it, while the faces are still
    named for the angle asked for.
    """
    import math
    a = math.radians(-deg)
    cosv, sinv = math.cos(a), math.sin(a)
    def rot(p):
        x, yy, z = p
        nx = x * cosv + z * sinv
        nz = -x * sinv + z * cosv
        return (nx, yy, nz)

    def rotpt(p):
        x, yy, z = p
        nx, ny, nz = rot((x - 8, yy, z - 8))
        return (_snap(nx + 8), _snap(ny), _snap(nz + 8))

    f3 = rotpt(c.from_)
    t3 = rotpt(c.to)
    lo = tuple(min(f3[i], t3[i]) for i in range(3))
    hi = tuple(max(f3[i], t3[i]) for i in range(3))
    remap = {"down": "down", "up": "up"}
    degm = deg % 360
    if degm == 0:
        rm = {"north": "north", "south": "south", "west": "west", "east": "east", **remap}
    elif degm == 90:
        rm = {"north": "east", "east": "south", "south": "west", "west": "north",
              **remap}
    elif degm == 180:
        rm = {"north": "south", "south": "north", "west": "east", "east": "west", **remap}
    elif degm == 270:
        rm = {"north": "west", "west": "south", "south": "east", "east": "north", **remap}
    else:
        rm = dict((a, a) for a in FACES)
    faces = {rm.get(fn, fn): fc for fn, fc in c.faces.items()}
    # the side faces carry their texture round with them; the top and bottom texture turns
    # too, unless uvlock holds it to the world (FaceBakery rotates the vertices with their
    # uvs).  y turns clockwise seen from above: the up face's texture turns clockwise, the
    # down face's, seen from below, the other way.  Anchor: rail[shape=east_west] is the
    # flat rail model at y=90 — without this its rails lie across the track.
    if degm and not uvlock:
        import dataclasses
        for fn, sign in (("up", 1), ("down", -1)):
            fc = faces.get(fn)
            if fc is not None:
                faces[fn] = dataclasses.replace(
                    fc, rotation=((fc.rotation or 0) + sign * degm) % 360)
    return Cuboid(lo, hi, faces)


def _rot_x(c: Cuboid, deg: int) -> Cuboid:
    """Rotate a model around X the way Minecraft variant 'x' does.

    x=90 tips the model's top towards the *north* (-z), x=270 towards the south —
    the mirror of `_rot_y`'s sense, and the same sign slip that function had
    before the y fix. A horizontal rod is the anchor, three times over in the
    vanilla data, where `facing` is the direction the block points:

      * `end_rod[facing=north]` is x=90, y=0. Its 4x4x1 mount plate is the
        element with `cullface: "down"` — the face it is set down on — so after
        the rotation the plate is at z 15..16, against the block it was placed
        on, and the rod points north.
      * `lightning_rod[facing=north,powered=false]` is x=90: its 4x4x4 tip, the
        top element of the upright model, lands at z 0..4, the end it points at.
      * `oak_button[face=wall,facing=north]` is x=90. Its model lies flat on the
        floor (y 0..2, `cullface: "down"`), and tipping it by 90 puts the floor
        face on the cell's *south* side, where the wall it is attached to is.

    All three fix the sign the other way round from the code this replaces,
    which was anchored on nothing but its own docstring. x=180 is its own
    inverse and unaffected.

    Measured blast radius (the gallery design plus the world box around it — 22 +
    22 distinct states, union 31): no state there applies a non-zero x at all, and
    of the 19 block names involved only `chain` and `red_sandstone_stairs` ask for
    one in any variant — chain on its axis=x/z variants (x=90; symmetric under the
    180-degree flip, its boxes identical either way) and the stairs on half=top
    (x=180, its own inverse). Every state this change does move — `end_rod`,
    `lightning_rod`, wall-mounted buttons — lives outside that set, so nothing the
    gallery or its room draws moves.
    """
    import math
    a = math.radians(-deg)
    cosv, sinv = math.cos(a), math.sin(a)

    def rotpt(p):
        x, yv, z = p
        y, z = yv - 8, z - 8
        ny = y * cosv - z * sinv
        nz = y * sinv + z * cosv
        return (x, _snap(ny + 8), _snap(nz + 8))

    f3 = rotpt(c.from_)
    t3 = rotpt(c.to)
    lo = tuple(min(f3[i], t3[i]) for i in range(3))
    hi = tuple(max(f3[i], t3[i]) for i in range(3))
    degm = deg % 360
    if degm == 0:
        rm = dict((a, a) for a in FACES)
    elif degm == 90:
        rm = {"up": "north", "north": "down", "down": "south", "south": "up"}
    elif degm == 180:
        rm = {"up": "down", "down": "up", "north": "south", "south": "north"}
    elif degm == 270:
        rm = {"up": "south", "south": "down", "down": "north", "north": "up"}
    else:
        rm = dict((a, a) for a in FACES)
    faces = {rm.get(fn, fn): fc for fn, fc in c.faces.items()}
    return Cuboid(lo, hi, faces)
