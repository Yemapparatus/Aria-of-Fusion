"""The generator's core: settings, a seed and the data in; SeedSpec and the spoiler out. No file, no process, no
package outside Python's standard library, so a web page can run it (Pyodide). The world and its sweep are lane L's
(rando.logic); this module rolls, fills, checks and writes."""
import hashlib
import json
import random

from ..logic import load_world
from . import fill as F
from . import items as I
from . import seedspec, spoiler
from . import settings as S


class Result:
    def __init__(self, spec, spoiler_text, code, report, world, prog):
        self.spec, self.spoiler, self.code, self.report, self.world = spec, spoiler_text, code, report, world
        self.progression = prog

    def spec_json(self):
        return json.dumps(self.spec, indent=1) + "\n"


def _stream(seed, settings, data, label):
    h = hashlib.sha256(("%d|%s|%s|%s" % (seed, S.canonical(settings), data.version, label)).encode()).digest()
    if F.MUTATION == "nondeterministic" and label == "fill":
        return random.Random()
    return random.Random(int.from_bytes(h[:16], "big"))


def world_for(s, goal_souls, data):
    """Lane L's world for these settings: its own options, the swap rule, Graham's souls, the Metroids, the links."""
    ls = dict(s["logic"])
    ls.update({"goal": "combined", "swap": s["swap"], "metroids": s["metroids"], "drops": True,
               "graham_souls": [goal_souls[c].id for c in ("red", "blue", "yellow")]})
    links = s["crossings"].get("links") if s["crossings"]["mode"] == "links" else None
    return load_world(settings=ls, links=links, docs=data.logic_docs())


def generate(settings, seed, data):
    """settings: a dict (only what differs from the defaults is needed); seed: a whole number; data: gen.data.Data.
    Returns a Result (spec: the SeedSpec dict; spoiler: text; code: the seed code). Raises on any failure."""
    s = S.resolve(settings)
    S.check_seed(seed)
    code = S.encode(seed, s, data.tag)
    cat = I.Catalogue(data.json("pool"))
    pool, facts = I.build_pool(cat, s, _stream(seed, s, data, "chaos ring").random())
    goal_souls = F.roll_goal_souls(cat, _stream(seed, s, data, "graham"), s)
    W = world_for(s, goal_souls, data)
    unknown = sorted({it.id for it in pool + cat.start_items(s)} - set(W.items) -
                     {i for i in (it.id for it in pool) if i.startswith("aria.")})
    if unknown:
        raise F.FillError("pool items lane L's world does not know: %s" % ", ".join(unknown[:8]))
    prog = F.progression(W, {it.id for it in pool}, goal_souls, cat)
    # the lead (2026-11-21): each of Graham's souls also in a canister, unhinted, besides the copy at the enemy its book
    # names: the pool holds it twice (the fill puts the logic's copy in a canister, the other at a drop)
    hints = {} if F.MUTATION == "book_soul_once" else dict(goal_souls)
    filler = F.Filler(W, cat, s)
    placement = filler.fill(pool, prog, _stream(seed, s, data, "fill"), s["starts"], hints)
    report = filler.verify(placement, prog, s["starts"])
    for sh, r in report.items():
        if not r["beatable"] or r["missing"] or r["finale_progression"] or r["drop_progression"]:
            raise F.FillError("seed %d fails its sweep from %s's start: beatable %s, %d progression items not "
                              "collected, %d after the point of no return, %d at an enemy's drop" % (
                                  seed, sh, r["beatable"], len(r["missing"]), len(r["finale_progression"]),
                                  len(r["drop_progression"])))
    facts.update({"left_out": filler.left_out, "hint_at": filler.hint_at})
    spec = seedspec.build(W, cat, placement, s, seed, code, data.version, facts, goal_souls)
    seedspec.validate(spec)
    return Result(spec, spoiler.text(spec, W, placement, report, prog, filler.start), code, report, W, prog)


def generate_json(settings_json, seed, texts):
    """The same for a web page: settings as JSON text, the data files' texts by logical name (gen/data.py FILES).
    Returns (SeedSpec JSON text, spoiler text)."""
    from .data import load_texts
    r = generate(json.loads(settings_json or "{}"), seed, load_texts(texts))
    return r.spec_json(), r.spoiler
