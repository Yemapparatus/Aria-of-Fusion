"""The generator's core: settings, a seed and the data in; SeedSpec and the spoiler out. No file, no process, no
package outside Python's standard library, so a web page can run it (Pyodide)."""
import hashlib
import json
import random

from . import fill as F
from . import items as I
from . import seedspec, spoiler, stub
from . import settings as S
from .search import MUTATION
from .world import GraphError, World


class Result:
    def __init__(self, spec, spoiler_text, code, report):
        self.spec, self.spoiler, self.code, self.report = spec, spoiler_text, code, report

    def spec_json(self):
        return json.dumps(self.spec, indent=1, sort_keys=False) + "\n"


def _stream(seed, settings, data, label):
    h = hashlib.sha256(("%d|%s|%s|%s" % (seed, S.canonical(settings), data.version, label)).encode()).digest()
    if MUTATION == "nondeterministic" and label == "fill":
        return random.Random()
    return random.Random(int.from_bytes(h[:16], "big"))


def graph_of(data):
    return data.json("graph") if data.has("graph") else stub.build(data)


def generate(settings, seed, data):
    """settings: a dict (only what differs from the defaults is needed); seed: a whole number; data: tools/rando/data
    Data. Returns a Result (spec: the SeedSpec dict; spoiler: text; code: the seed code). Raises on any failure."""
    s = S.resolve(settings)
    S.check_seed(seed)
    code = S.encode(seed, s, data.tag)
    cat = I.Catalogue(data.json("pool"))
    pool, facts = I.build_pool(cat, s, _stream(seed, s, data, "chaos ring").random())
    goal_souls = F.roll_goal_souls(cat, _stream(seed, s, data, "graham"), s)
    world = World(graph_of(data), s, goal_souls, cat)
    unknown = sorted(k for k in world.progression if k not in cat.by_key)
    if unknown:
        raise GraphError("the graph asks for items the pool does not have: %s" % ", ".join(
            "%s's %s" % k for k in unknown[:8]))
    placement = F.fill(world, cat, pool, _stream(seed, s, data, "fill"), s["starts"])
    report = F.verify(world, cat, placement, s["starts"])
    for sh, r in report.items():
        if r["goal"] is None or r["missing"] or r["finale_progression"]:
            raise F.FillError("seed %d fails its sweep from %s's start: goal %s, %d progression items not collected, "
                              "%d after the point of no return" % (seed, sh, r["goal"], len(r["missing"]),
                                                                   len(r["finale_progression"])))
    spec = seedspec.build(world, cat, placement, s, seed, code, data.version, facts)
    seedspec.validate(spec)
    return Result(spec, spoiler.text(spec, world, placement, report), code, report)


def generate_json(settings_json, seed, texts):
    """The same for a web page: settings as JSON text, the data files' texts by logical name (tools/rando/data.py
    FILES). Returns (SeedSpec JSON text, spoiler text)."""
    from .data import load_texts
    r = generate(json.loads(settings_json or "{}"), seed, load_texts(texts))
    return r.spec_json(), r.spoiler
