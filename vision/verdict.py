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


def verdicts(design: dict, existing: dict, mirror_axis: int | None = None,
             stack=None, base_y: int | None = None,
             exempt_levels: tuple = ()) -> dict:
    """-> {(x,y,z): (kind, reason)} for every flagged design cell.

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
            out[cell] = ("collide",
                         f"world already has {existing[cell]}")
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


def render_json(design: dict, existing: dict, flagged: dict, meta: dict,
                stack=None) -> dict:
    """The render.json payload: per-cell verdicts + scene stats + every skip."""
    cells = []
    for cell in sorted(design):
        kind, reason = flagged.get(cell, ("ok", None))
        state = design[cell]
        entry = {"cell": list(cell), "state": state, "kind": kind}
        if reason:
            entry["reason"] = reason
        if stack is not None:
            res = stack.resolve(state)
            if hasattr(res, "cuboids"):
                entry["cuboids"] = len(res.cuboids)
                if getattr(res, "unsupported", None):
                    entry["unsupported"] = res.unsupported
                if getattr(res, "placeholder", None):
                    entry["placeholder"] = res.placeholder
            else:
                entry["error"] = getattr(res, "reason", "unknown")
        cells.append(entry)
    kinds = {}
    for kind, _ in flagged.values():
        kinds[kind] = kinds.get(kind, 0) + 1
    return {
        "meta": meta,
        "counts": {"cells": len(design), "skipped": len(cells) - len(design),
                   "existing_drawn": 0, **kinds},
        "cells": cells,
        "reasons": sorted({c["reason"] for c in cells if c.get("reason")}),
    }
