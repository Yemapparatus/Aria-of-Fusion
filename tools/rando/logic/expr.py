"""Requirement expressions of the combined logic graph (docs/design/m14-logic.md 3). Pure standard library.

An expression is JSON:
    true | false
    {"and": [e, ...]}          all of them
    {"or": [e, ...]}           any of them
    {"r": ID, "n": N}          the count of resource ID is at least N (n defaults to 1); with "not": true, below N;
                               with "of": HERO, that hero's own count whoever is in play (no capability: Graham's
                               souls, which Samus equips from Soma's menu)
    {"dmg": ID, "n": N}        N points of damage of kind ID taken (Randovania's damage requirements)
    {"t": ID}                  the named template ID (a shared sub-expression)

`cost(e, ctx)` is the damage an expression asks for at least (0 when it asks for none) or None when it cannot be met;
`holds(e, ctx)` is `cost(...) is not None`. The context gives:
    ctx.count(rid) -> int          how many of resource rid the state holds
    ctx.capability(rid) -> expr    what stands for rid for the hero in play, or None to count rid itself
    ctx.template(tid) -> expr      the template's expression (a capability may replace it first)
    ctx.damage(did, n) -> number   the damage n points of kind did come to after reductions (0: not counted)
"""


def cost(e, ctx):
    if e is True:
        return 0
    if e is False:
        return None
    if "and" in e:
        total = 0
        for c in e["and"]:
            x = cost(c, ctx)
            if x is None:
                return None
            total += x
        return total
    if "or" in e:
        best = None
        for c in e["or"]:
            x = cost(c, ctx)
            if x is not None and (best is None or x < best):
                best = x
                if best == 0:
                    break
        return best
    if "r" in e:
        rid = e["r"]
        sub = None if "of" in e else ctx.capability(rid)  # "of": its owner's count, whoever is in play
        if sub is not None:                      # the hero's own way of doing it (its count is not asked)
            x = cost(sub, ctx)
            if e.get("not"):
                return 0 if x is None else None
            return x
        have = ctx.count(rid) >= e.get("n", 1)
        if e.get("not"):
            have = not have
        return 0 if have else None
    if "dmg" in e:
        return ctx.damage(e["dmg"], e.get("n", 1))
    if "t" in e:
        return cost(ctx.template(e["t"]), ctx)
    raise ValueError("not an expression: %r" % (e,))


def holds(e, ctx):
    return cost(e, ctx) is not None


def terms(e, out=None, templates=None, seen=None):
    """Every resource, damage kind and template id an expression names: {("r"|"dmg"|"t", id)}. With `templates`
    ({id: expr}) the templates are followed too."""
    out = set() if out is None else out
    seen = set() if seen is None else seen
    if e is True or e is False:
        return out
    for k in ("and", "or"):
        if k in e:
            for c in e[k]:
                terms(c, out, templates, seen)
            return out
    for k in ("r", "dmg", "t"):
        if k in e:
            out.add((k, e[k]))
            if k == "t" and templates is not None and e[k] not in seen:
                seen.add(e[k])
                terms(templates[e[k]], out, templates, seen)
            return out
    raise ValueError("not an expression: %r" % (e,))


def simplify(e):
    """The same expression with constant parts folded and single-child and/or lifted (the converters' tidy step)."""
    if e is True or e is False:
        return e
    for k, unit, zero in (("and", True, False), ("or", False, True)):
        if k in e:
            kids = []
            for c in e[k]:
                c = simplify(c)
                if c is zero:
                    return zero
                if c is unit:
                    continue
                if isinstance(c, dict) and k in c:
                    kids.extend(c[k])
                elif c not in kids:
                    kids.append(c)
            if not kids:
                return unit
            if len(kids) == 1:
                return kids[0]
            return {k: kids}
    return e


def fold(e, values):
    """The expression with every resource of `values` ({id: count}, constants such as settings) decided and the
    result simplified: what is left never names them (so no "not" of a setting stays)."""
    if e is True or e is False:
        return e
    for k in ("and", "or"):
        if k in e:
            return simplify({k: [fold(c, values) for c in e[k]]})
    if "r" in e and e["r"] in values:
        have = values[e["r"]] >= e.get("n", 1)
        return (not have) if e.get("not") else have
    return e


def all_of(*es):
    return simplify({"and": list(es)})


def any_of(*es):
    return simplify({"or": list(es)})


def res(rid, n=1, negate=False):
    e = {"r": rid}
    if n != 1:
        e["n"] = n
    if negate:
        e["not"] = True
    return e


def to_text(e):
    """A short human form for spoilers and debugging: & | ! and the ids."""
    if e is True:
        return "true"
    if e is False:
        return "false"
    for k, op in (("and", " & "), ("or", " | ")):
        if k in e:
            return "(" + op.join(to_text(c) for c in e[k]) + ")"
    if "r" in e:
        n = e.get("n", 1)
        return ("!" if e.get("not") else "") + e["r"] + (">=%d" % n if n != 1 else "")
    if "dmg" in e:
        return "dmg:%s=%s" % (e["dmg"], e.get("n", 1))
    if "t" in e:
        return "[%s]" % e["t"]
    return repr(e)
