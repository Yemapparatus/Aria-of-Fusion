"""The generator's core: settings, a seed and the data in; SeedSpec and the spoiler out. No file, no process, no
package outside Python's standard library, so a web page can run it (Pyodide). The world and its sweep are lane L's
(rando.logic); this module rolls, fills, checks and writes."""
import hashlib
import json
import random

from ..logic import load_world
from . import counts
from . import crossing_ends as CE
from . import fill as F
from . import unheld as UH
from . import items as I
from . import seedspec, spoiler
from . import settings as S


CROSSING_ATTEMPTS = 8


class Result:
    def __init__(self, spec, spoiler_text, code, report, world, prog, needed_locs, counted):
        self.spec, self.spoiler, self.code, self.report, self.world = spec, spoiler_text, code, report, world
        self.progression, self.needed_locs, self.counted = prog, needed_locs, counted

    def spec_json(self):
        return json.dumps(self.spec, indent=1) + "\n"


def _stream(seed, settings, data, label):
    placing = {k: v for k, v in settings.items() if k not in S.COSMETIC}     # lane CP: the compass places nothing
    h = hashlib.sha256(("%d|%s|%s|%s" % (seed, S.canonical(placing), data.version, label)).encode()).digest()
    if F.MUTATION == "nondeterministic" and label == "fill":
        return random.Random()
    return random.Random(int.from_bytes(h[:16], "big"))


def crossings_for(s, seed, data, attempt):
    """The seed's link table: a fixed one, or lane X's generator on the crossing ends' data file (no ROM). Returns
    (links, facts): facts the resolved settings, the pairs and their kinds (station-castle, station-station,
    castle-castle). Every crossing is two-way (round R2: lane X2, the lead's two-way castle crossings)."""
    c = s["crossings"]
    if c.get("mode") == "links":
        return [dict(l) for l in c["links"]], {"crossings": None, "pairs": [], "kinds": None}
    WL = CE.wl()
    try:
        cfg = WL.resolve_settings(c)
        xseed = cfg["seed"]
        if xseed is None:
            xseed = _stream(seed, s, data, "crossings %d" % attempt).getrandbits(31)
        doc = WL.gen_options(CE.world(data.json("crossing_ends")), cfg, seed=xseed)
    except WL.WorldError as e:
        raise S.SettingsError("crossings: %s" % e)
    return doc["links"], {"crossings": doc["crossings"], "pairs": doc["pairs"], "kinds": doc["kinds"]}


def world_for(s, goal_souls, data, links):
    """Lane L's world for these settings: its own options, the swap rule, Graham's souls, the Metroids, the links
    (each one way, its exit's vanilla way cut: lane L's _link; lane X2's tables link both ends of every boundary, so
    no way is left one-way)."""
    ls = dict(s["logic"])
    vm = I.vampire_id(data.json("pool")) if S.vampire(s) else None      # lane V: the vampire Metroid counts
    ls.update({"goal": "combined", "swap": s["swap"], "metroids": s["metroids"], "drops": True,
               "vampire_metroid": vm, "graham_souls": [goal_souls[c].id for c in ("red", "blue", "yellow")]})
    W = load_world(settings=ls, links=links or None, docs=data.logic_docs())
    if F.MUTATION == "neighbour_doors_open" and links:      # a unit test's mutation: R1's one-way neighbours
        V = load_world(settings=ls, links=None, docs=data.logic_docs())
        cut = [e for e in V.edges if any(e["from"] == W.ends[l["exit"]]["node"] for l in links
                                         if l["exit"].startswith("aria/nbr-")) and e not in W.edges]
        W.edges.extend(dict(e) for e in cut)
        W._index()
    return W


def generate(settings, seed, data):
    """settings: a dict (only what differs from the defaults is needed); seed: a whole number; data: gen.data.Data.
    Returns a Result (spec: the SeedSpec dict; spoiler: text; code: the seed code). Raises on any failure."""
    s = S.resolve(settings)
    S.check_seed(seed)
    code = S.encode(seed, s, data.tag)
    cat = I.Catalogue(data.json("pool"))
    pool, facts = I.build_pool(cat, s, _stream(seed, s, data, "chaos ring").random())
    goal_souls = F.roll_goal_souls(cat, _stream(seed, s, data, "graham"), s)
    for attempt in range(CROSSING_ATTEMPTS):     # a link table whose world cannot be won even with everything: next
        links, xfacts = crossings_for(s, seed, data, attempt)
        W = world_for(s, goal_souls, data, links)
        if all(F.Filler(W, cat, s).run(h, {}, [it.id for it in pool]).beatable for h in s["starts"]):
            break
    W_fill = world_for(s, goal_souls, data, None) if F.MUTATION == "crossings_ignored" else W
    # lane D, 2026-11-23 (the lead: "Items that are given only as drops should still exist in the item pool like any
    # other"; "Shuffle Aria's drops in"): each item slot's own item joins the pool, placed like any other item
    pool = pool + F.drop_items(W)
    unknown = sorted({it.id for it in pool + cat.start_items(s)} - set(W.items) -
                     {i for i in (it.id for it in pool) if i.startswith("aria.")})
    if unknown:
        raise F.FillError("pool items lane L's world does not know: %s" % ", ".join(unknown[:8]))
    prog = F.progression(W, {it.id for it in pool}, goal_souls, cat)
    # only the copies the logic can need are needed (the largest count a requirement asks for); the rest are surplus
    need, need_by_hero = counts.needed(W, [it.id for it in pool])
    needed, junk, taken = [], [], {}
    for it in pool:
        k = need.get(it.id, 1) if it.id in prog else 0
        if taken.get(it.id, 0) < k:
            taken[it.id] = taken.get(it.id, 0) + 1
            needed.append(it)
        else:
            junk.append(it)
    # the lead (2026-11-21): each of Graham's souls also in a canister, unhinted, besides the copy at the enemy its book
    # names: the pool holds it twice (the fill puts the logic's copy in a canister, the other at a drop)
    hints = {} if F.MUTATION == "book_soul_once" else dict(goal_souls)
    rules = UH.Rules(data.json("patcher"))       # R2 lane P: the patcher's unheld locations (gen/unheld.py)
    filler = F.Filler(W_fill, cat, s, rules)
    placement = filler.fill(needed, junk, _stream(seed, s, data, "fill"), s["starts"], hints)
    if W_fill is not W:                          # the mutation: the fill saw no crossings; the check sees them
        checker = F.Filler(W, cat, s, rules)
        checker.prog_locs, checker.hint_at = filler.prog_locs, filler.hint_at
        filler = checker
    report = filler.verify(placement, s["starts"])
    for sh, r in report.items():
        if not r["beatable"] or not r["beatable_without_drops"] or r["missing"] or r["finale_progression"] or \
                r["drop_progression"]:
            raise F.FillError("seed %d fails its sweep from %s's start: beatable %s, without drops %s, %d needed items "
                              "not collected, %d after the point of no return, %d at an enemy's drop" % (
                                  seed, sh, r["beatable"], r["beatable_without_drops"], len(r["missing"]),
                                  len(r["finale_progression"]), len(r["drop_progression"])))
    counted = {i: n for i, n in sorted(need.items()) if i in prog and sum(x.id == i for x in pool) > 1}
    facts.update({"left_out": getattr(filler, "left_out", []), "hint_at": filler.hint_at, "counted": counted,
                  "links": links, "crossings": xfacts})
    spec = seedspec.build(W, cat, placement, s, seed, code, data.version, facts, goal_souls)
    seedspec.validate(spec)
    return Result(spec, spoiler.text(spec, W, placement, report, prog, filler.start, counted),
                  code, report, W, prog, list(filler.prog_locs), counted)


def generate_json(settings_json, seed, texts):
    """The same for a web page: settings as JSON text, the data files' texts by logical name (gen/data.py FILES).
    Returns (SeedSpec JSON text, spoiler text)."""
    from .data import load_texts
    r = generate(json.loads(settings_json or "{}"), seed, load_texts(texts))
    return r.spec_json(), r.spoiler
