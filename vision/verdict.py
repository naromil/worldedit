"""verdict.py — the four machine verdicts + mirror-diff highlight + JSON sidecar.

verdicts(design, existing, mirror_axis=None) -> {(x,y,z): (kind, reason)}

  collide      cell in both design and existing (Create resolves it; //paste -a
               keeps the existing block) — count must equal the build's own
               self_check() skipped list (A2).
  unsupported  no block below and not a chain/hanging/lantern-above case.
  unresolved   id or state the stack cannot find — the offline twin of
               WorldEdit's `Unknown block <id>` chat line.
  inferred     state the build script authored from a guess (opt-in; scripts
               mark these — none yet: reserved).
  mirror       cells where the declared axis's mirrored counterpart differs.

Kind precedence: unresolved > collide > unsupported > mirror.
"""
from __future__ import annotations

import json

HANGING_PREFIXES = ("minecraft:chain", "create:",)   # refined below


def _name(state: str) -> str:
    return state.split("[")[0]


def _props(state: str) -> dict:
    if "[" not in state:
        return {}
    body = state.partition("[")[2].rstrip("]")
    out = {}
    for part in body.split(","):
        if part:
            k, _, v = part.partition("=")
            out[k] = v
    return out


def _hangs(state: str) -> bool:
    n, p = _name(state), _props(state)
    if n.endswith("_chain") or n == "minecraft:chain":
        return True
    if n.endswith("lantern") and p.get("hanging") == "true":
        return True
    if p.get("hanging") == "true":
        return True
    return False


def _needs_support(state: str) -> bool:
    """Blocks the game pops when the block below breaks."""
    n = _name(state)
    tail = n.rsplit(":", 1)[-1]
    if tail.endswith(("_carpet", "_pressure_plate", "_sign", "_banner",
                      "torch", "redstone_wire", "rail", "sugar_cane",
                      "kelp", "seagrass", "flower", "sapling", "_door",
                      "_trapdoor", "lever", "button", "tripwire")):
        return True
    if _hangs(state):
        return False
    return True


def _prop_diff(design_state: str, world_state: str):
    """-> [(key, design_value, world_value)] for every property that differs."""
    d, w = _props(design_state), _props(world_state)
    return [(k, d.get(k), w.get(k)) for k in sorted(set(d) | set(w))
            if d.get(k) != w.get(k)]


def _mismatch_reason(design_state: str, world_state: str) -> str:
    """Human reason for a cell whose state differs from the world's."""
    if _name(design_state) != _name(world_state):
        return (f"state mismatch: world has {world_state}, "
                f"design wants {design_state}")
    diffs = _prop_diff(design_state, world_state)
    body = ", ".join(f"{k} {a} -> {b}" for k, a, b in diffs) or "properties differ"
    return (f"state mismatch: {_name(design_state).rsplit(':', 1)[-1]} {body} "
            f"(a paste does not carry the block entity)")


def verdicts(design: dict, existing: dict, mirror_axis: int | None = None,
             stack=None, base_y: int | None = None,
             exempt_levels: tuple = (), compare: bool = False) -> dict:
    """-> {(x,y,z): (kind, reason)} for every flagged design cell.

    compare: `existing` carries the site's *states*, so a cell that is already
    there is split into `already_in_world` (identical state) and `state_mismatch`
    (same cell, different state — the two classes that only exist against the
    world). Without it, any overlap is `collide`, which is what the build's own
    self_check() reports and what check_vision's A2 pins against.

    base_y: the lowest level expected to sit on the site (the paste target's
    floor). Cells at base_y are supported by the world even when the design
    itself has nothing under them — a sparse design only stores its own blocks.
    Cells NOT at base_y with nothing below are legitimately unsupported.

    exempt_levels: design levels whose support comes from context the sparse
    design cannot see (a slab resting on beams the site has, etc.). Build
    scripts already encode this in their own self_check(); pass the same
    levels here to keep the two tools honest against each other.

    mirror_axis: 0 (x) | 1 (y) | 2 (z) — exact set difference against the
    mirrored design; only drawn after computing it, never guessed.
    """
    out: dict = {}

    for cell, state in design.items():
        if stack is not None:
            res = stack.resolve(state)
            if not hasattr(res, "cuboids"):
                out[cell] = ("unresolved", state)
                continue
        if cell in existing:
            world_state = existing[cell]
            if not compare:
                out[cell] = ("collide", f"world already has {world_state}")
            elif world_state == state:
                out[cell] = ("already_in_world", f"already in the world: {state}")
            else:
                out[cell] = ("state_mismatch", _mismatch_reason(state, world_state))
            continue
        # support: solid below, or hanging from above; the base level counts as
        # world-supported (sparse designs assume the paste surface)
        x, y, z = cell
        below = (x, y - 1, z)
        above = (x, y + 1, z)
        supported = (below in design) or (below in existing)
        hangs_from = (above in design) or (above in existing)
        if not supported:
            if _hangs(state):
                if not hangs_from:
                    out[cell] = ("unsupported", "hangs from nothing")
                continue
            if y == base_y or y in exempt_levels:
                continue
            if _needs_support(state):
                out[cell] = ("unsupported", "no block below")

    if mirror_axis is not None:
        dims = [max(c[a] for c in design) if design else 0 for a in range(3)]
        for (x, y, z), state in design.items():
            mcell = list((x, y, z))
            mcell[mirror_axis] = dims[mirror_axis] - (x, y, z)[mirror_axis]
            mcell = tuple(mcell)
            other = design.get(mcell)
            if other == state:
                continue
            kind = out.get((x, y, z), (None, None))[0]
            reason = (f"mirror about axis {mirror_axis}: counterpart is "
                      f"{other!r}" if other else
                      f"mirror about axis {mirror_axis}: counterpart missing")
            if kind == "unresolved":
                continue          # unresolved already paints
            out[(x, y, z)] = (kind or "mirror", reason)
    return out


RESOLUTION_KINDS = ("unresolved", "unrenderable", "faceless", "placeholder")
REPORT_KINDS = RESOLUTION_KINDS + ("state_mismatch",)
# every kind worth a row in the verdict table: not drawn as its real model, or
# in conflict with the site. `ok` and `already_in_world` are the quiet ones.
NOTABLE_KINDS = REPORT_KINDS + ("collide", "unsupported", "mirror")


def classify(cell, state, flagged, stack):
    """-> (kind, reason) for one design cell.

    Resolution decides how the cell is *drawn* (unresolved / unrenderable /
    faceless / placeholder) and outranks the verdicts, because a placeholder is
    what the picture actually shows; a `state_mismatch` outranks a placeholder
    so a cell the world already owns keeps its seeing-the-world reason.
    """
    kind, reason = flagged.get(cell, (None, None))
    if stack is not None:
        res = stack.resolve(state)
        if not hasattr(res, "cuboids"):
            return "unresolved", getattr(res, "reason", "unknown")
        if not res.cuboids:
            if res.unsupported and "loader" in res.unsupported:
                return "unrenderable", res.unsupported
            return "faceless", (res.unsupported or f"no drawable geometry ({res.placeholder})")
        if res.unsupported:
            return "unrenderable", f"{res.unsupported} (drawn from the remaining model)"
        if kind == "state_mismatch":
            return kind, reason
        if res.placeholder:
            return "placeholder", f"drawn as a placeholder box: {res.unsupported or res.placeholder}"
    return (kind or "ok"), reason


def render_json(design: dict, existing: dict, flagged: dict, meta: dict,
                stack=None, compare: bool = False, existing_drawn: int = 0) -> dict:
    """The render.json payload: per-cell verdicts + scene stats + every skip.

    counts["cells"]          design cells; ["existing_cells"] site cells compared
    counts["existing_drawn"] site cells drawn as ghosts behind the design
    counts["skipped"]        cells not drawn as their real model (see classify)
    counts[<kind>]           one key per kind, over every design cell
    """
    cells = []
    kinds: dict = {}
    for cell in sorted(design):
        state = design[cell]
        kind, reason = classify(cell, state, flagged, stack)
        entry = {"x": cell[0], "y": cell[1], "z": cell[2], "state": state,
                 "kind": kind}
        if kind == "unresolved":
            entry["error"] = reason
        if reason:
            entry["reason"] = reason
        cells.append(entry)
        kinds[kind] = kinds.get(kind, 0) + 1
    return {
        "meta": meta,
        "counts": {"cells": len(design), "existing_cells": len(existing),
                   "existing_drawn": existing_drawn,
                   "skipped": sum(kinds.get(k, 0) for k in RESOLUTION_KINDS),
                   **kinds},
        "cells": cells,
        "reasons": sorted({c["reason"] for c in cells if c.get("reason")}),
    }
