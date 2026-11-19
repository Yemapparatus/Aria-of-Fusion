"""Soma's damage in on the station, as src/soma/life.c soma_damage_in computes it (docs/design/m8-soma-mode.md 58):
a sprite's Fusion figure read as an Aria ATK by the area he is in (numbers.h SOMA_DMG_IN_KNOTS, read from the source
so there is one copy), then Aria's 2 x ATK - DEF, at least 1. For the checks that compare a hit's cost with the rule.
Not a check itself (no CHECKS)."""
import os
import re

from . import _common as C

AREA = 0x0300002C               # mf gCurrentArea


def knots():
    text = open(os.path.join(C.projconfig.ROOT, "src", "soma", "numbers.h")).read()
    i = text.index("#define SOMA_DMG_IN_KNOTS")
    body = []
    for line in text[i:].splitlines():
        body.append(line)
        if not line.rstrip().endswith("\\"):
            break
    n = [int(v) for v in re.findall(r"\b\d+\b", " ".join(body))]
    return [n[6 * a:6 * a + 6] for a in range(7)]


def atk16(f, k):
    """life.c aria_atk16 (C's unsigned arithmetic, left to right)."""
    if f <= k[0]:
        return f * k[3] * 16 // k[0]
    if f <= k[1]:
        return k[3] * 16 + (f - k[0]) * (k[4] - k[3]) * 16 // (k[1] - k[0])
    if f <= k[2]:
        return k[4] * 16 + (f - k[1]) * (k[5] - k[4]) * 16 // (k[2] - k[1])
    return f * k[5] * 16 // k[2]


def cost(raw, dfn, area):
    """What a hit of Fusion figure raw costs him in area (0-6) with DEF dfn."""
    if not raw:
        return 0
    k = knots()[area if 0 <= area < 7 else 0]
    return max(1, (2 * atk16(raw, k) + 8) // 16 - dfn)


def cost_here(t, raw, dfn):
    """cost() in the area the tracer's game is in now."""
    return cost(raw, dfn, t.read(AREA, 8))
