"""Requirement expressions of the logic graph (the interface in docs/design/m14-seedspec.md section 7).

An expression is JSON:
  true / false / null          always / never / always
  "Name"                       the evaluating hero holds at least one Name
  {"has": "Name", "count": N, "of": HERO}
                               HERO's inventory (default: the evaluating hero) holds N (default 1) of Name; N may be a
                               setting's name ("metroids") instead of a number
  {"def": "name"}              the evaluating hero's named definition (the graph's "defs"; each hero has its own)
  {"event": "name"}            the world event has happened (whoever did it)
  {"hero": HERO}               the evaluating hero is HERO
  {"goal_soul": COLOUR}        Graham's rolled soul of that colour (red, blue, yellow), held by Soma
  {"all": [...]} / {"any": [...]}
There is no negation: every requirement grows with the inventory, which the fill and the sweep rely on.
"""

HEROES = ("samus", "soma")
COLOURS = ("red", "blue", "yellow")


class ExprError(ValueError):
    pass


def _true(state):
    return True


def _false(state):
    return False


class Compiler:
    """Compiles expressions into functions of a search state (state.inv[hero][name] -> count, state.events)."""

    def __init__(self, defs, settings_values, goal_souls):
        self.defs = defs                      # {hero: {name: expr}}
        self.values = settings_values         # {name: int} for counts named by a setting
        self.goal_souls = goal_souls          # {colour: soul name}
        self.cache = {}

    def compile(self, expr, hero, _stack=()):
        if hero not in HEROES:
            raise ExprError("unknown hero %r" % (hero,))
        if expr is None or expr is True:
            return _true
        if expr is False:
            return _false
        if isinstance(expr, str):
            return self._has(expr, 1, hero)
        if not isinstance(expr, dict) or len(expr) == 0:
            raise ExprError("not an expression: %r" % (expr,))
        if "all" in expr or "any" in expr:
            if len(expr) != 1:
                raise ExprError("all/any takes no other key: %r" % (expr,))
            op = "all" if "all" in expr else "any"
            subs = [self.compile(e, hero, _stack) for e in expr[op]]
            if op == "all":
                subs = [f for f in subs if f is not _true]
                if any(f is _false for f in subs):
                    return _false
                if not subs:
                    return _true
                if len(subs) == 1:
                    return subs[0]
                return lambda s, subs=tuple(subs): all(f(s) for f in subs)
            subs = [f for f in subs if f is not _false]
            if any(f is _true for f in subs):
                return _true
            if not subs:
                return _false
            if len(subs) == 1:
                return subs[0]
            return lambda s, subs=tuple(subs): any(f(s) for f in subs)
        if "has" in expr:
            extra = set(expr) - {"has", "count", "of"}
            if extra:
                raise ExprError("unknown keys %s in %r" % (sorted(extra), expr))
            count = expr.get("count", 1)
            if isinstance(count, str):
                if count not in self.values:
                    raise ExprError("count names no setting: %r" % (expr,))
                count = self.values[count]
            if not isinstance(count, int) or count < 0:
                raise ExprError("bad count in %r" % (expr,))
            of = expr.get("of", hero)
            if of not in HEROES:
                raise ExprError("unknown hero in %r" % (expr,))
            return self._has(expr["has"], count, of)
        if len(expr) != 1:
            raise ExprError("one key expected: %r" % (expr,))
        (key, val), = expr.items()
        if key == "def":
            if val in _stack:
                raise ExprError("definition loop through %r for %s" % (val, hero))
            ck = (hero, val)
            if ck not in self.cache:
                d = self.defs.get(hero, {})
                if val not in d:
                    raise ExprError("%s has no definition %r" % (hero, val))
                self.cache[ck] = self.compile(d[val], hero, _stack + (val,))
            return self.cache[ck]
        if key == "event":
            return lambda s, e=val: e in s.events
        if key == "hero":
            if val not in HEROES:
                raise ExprError("unknown hero in %r" % (expr,))
            return _true if val == hero else _false
        if key == "goal_soul":
            if val not in self.goal_souls:
                raise ExprError("no rolled %r soul" % (val,))
            return self._has(self.goal_souls[val], 1, "soma")
        raise ExprError("unknown expression key %r" % (key,))

    @staticmethod
    def _has(name, count, hero):
        if count == 0:
            return _true
        if count == 1:
            return lambda s, n=name, h=hero: s.inv[h].get(n, 0) > 0
        return lambda s, n=name, c=count, h=hero: s.inv[h].get(n, 0) >= c


def items_named(expr, defs, hero, goal_souls, seen=None):
    """(hero, name) pairs an expression can ask for, following definitions: the items that are progression."""
    out = set()
    seen = set() if seen is None else seen

    def walk(e, h):
        if e is None or isinstance(e, bool):
            return
        if isinstance(e, str):
            out.add((h, e))
            return
        if "all" in e or "any" in e:
            for x in e.get("all", e.get("any")):
                walk(x, h)
            return
        if "has" in e:
            out.add((e.get("of", h), e["has"]))
            return
        if "def" in e:
            k = (h, e["def"])
            if k not in seen:
                seen.add(k)
                walk(defs.get(h, {}).get(e["def"]), h)
            return
        if "goal_soul" in e and e["goal_soul"] in goal_souls:
            out.add(("soma", goal_souls[e["goal_soul"]]))

    walk(expr, hero)
    return out


def per_hero(req):
    """A graph requirement is one expression for both heroes, or {"samus": expr, "soma": expr} (a missing hero: never)."""
    if isinstance(req, dict) and req and set(req) <= set(HEROES):
        return {h: req.get(h, False) for h in HEROES}
    return {h: req for h in HEROES}
