"""The combined randomizer's generator (tools/rando/gen/; docs/design/m14-seedspec.md 8) on lane L's world and sweep
(rando.logic). No ROM needed.

Each property has a mutation that fails it (AOF_RANDO_MUTATE=NAME; the doc's section 8 records the runs):
  one_start            the fill checks only the first start         -> test_beatable_from_both_starts
  ponr_ignored         the fill forgets the point of no return      -> test_point_of_no_return
  route_to_collector   SeedSpec gives an item to the finder's hero  -> test_foreign_items_go_to_their_owner
  swap_anywhere        the fill's sweeps swap anywhere              -> test_swap_only_in_save_rooms
  nondeterministic     the fill's random stream is not seeded       -> test_deterministic
"""
import ast
import collections
import copy
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import unittest

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

from rando.gen import core, data as D, items as I, seedspec, settings as S  # noqa: E402
from rando.logic import sweep  # noqa: E402

DATA = D.load_dir()
SOMA_ALONE = {"swap": "never", "starts": ["soma"]}          # fast: one start, no swaps
FINALE = ("aria.loc.item_70", "aria.loc.item_71", "aria.loc.item_72")


def links_world():
    with open(os.path.join(ROOT, "crossings", "links-world.json"), encoding="utf-8") as f:
        return [{"exit": l["exit"], "arrival": l["arrival"]} for l in json.load(f)["links"]]


# The starts differ: no way back from the castle's start to the ship, so Soma's castle reaches the station only
# through the crossings of links-world.json, which ask for abilities.
TWO_STARTS = {"logic": {"castle_to_ship": False}, "crossings": {"mode": "links", "links": links_world()}}


@functools.lru_cache(maxsize=None)
def _gen(settings_json, seed):
    return core.generate(json.loads(settings_json), seed, DATA)


def gen(settings, seed):
    return _gen(json.dumps(settings, sort_keys=True), seed)


class TestBeatable(unittest.TestCase):
    def test_beatable_from_both_starts(self):
        """Seeds are beatable from Samus's start and from Soma's: by default, and where the starts differ (Soma's
        castle without its way back to the ship, the worlds joined by crossings)."""
        for settings, seed in ((TWO_STARTS, 0), (TWO_STARTS, 1), ({}, 1)):
            r = gen(settings, seed)                       # raises when a start's sweep fails
            self.assertEqual(sorted(r.report), ["samus", "soma"])
            for h, x in r.report.items():
                self.assertTrue(x["beatable"], (seed, h))
                self.assertEqual(x["missing"], [], (seed, h))

    def test_point_of_no_return(self):
        """No progression item lies behind the destruct sequence: the finale's locations (the Chaotic Realm's and
        Julius's) hold none, so the finale is reached with what was collected before it."""
        for settings, seed in ((SOMA_ALONE, 0), (SOMA_ALONE, 1), ({}, 1)):
            r = gen(settings, seed)
            for l in r.spec["locations"]:
                if l["id"] in FINALE:
                    self.assertNotIn(l["item"]["id"], r.progression, (seed, l["id"]))
            self.assertTrue(all(x["finale_progression"] == [] for x in r.report.values()))
        self.assertEqual(set(FINALE), {lid for lid, L in r.world.locations.items()
                                       if L["node"] in r.world.after_ponr})


class TestHeroes(unittest.TestCase):
    def test_foreign_items_go_to_their_owner(self):
        """SeedSpec gives every item to its owner (lane L's owner: Samus, Soma or the world), wherever it lies, and
        marks as foreign a hero's item in the other hero's world."""
        r = gen({}, 1)
        W = r.world
        n = collections.Counter()
        for l in r.spec["locations"]:
            it = l["item"]
            self.assertEqual(it["hero"], I.owner(W, it["id"]), l["id"])
            native = "samus" if l["world"] == "fusion" else "soma"
            self.assertEqual(l["foreign"], it["hero"] not in (native, "world"), l["id"])
            n[(l["world"], it["hero"])] += 1
        self.assertGreater(n[("aria", "samus")], 0)
        self.assertGreater(n[("fusion", "soma")], 0)

    def test_swap_only_in_save_rooms(self):
        """The fill and the self-test sweep with the seed's own swap rule: with rule 0 (never), seeds from Soma's
        start are beatable by him alone; Samus alone cannot win (Graham is Soma's), so the rule is what makes the
        seed. SeedSpec writes lane S's byte."""
        for seed in (0, 1, 2):
            r = gen(SOMA_ALONE, seed)
            self.assertEqual(r.spec["swap_rule"], 0)
            self.assertTrue(r.report["soma"]["beatable"])
        W = r.world
        self.assertFalse(sweep(W, {}, start_hero="samus", starting=list(W.items), swap="never").beatable)
        self.assertEqual(gen({}, 1).spec["swap_rule"], 1)
        self.assertEqual(S.SWAP_RULE, {"never": 0, "save_rooms": 1})


class TestOutput(unittest.TestCase):
    def test_deterministic(self):
        """The same (settings, seed, data) gives the same SeedSpec and spoiler, whatever Python's hash seed; another
        seed gives another; the seed code gives back the seed and the settings."""
        a, b = core.generate(SOMA_ALONE, 3, DATA), core.generate(SOMA_ALONE, 3, DATA)
        self.assertEqual(a.spec_json(), b.spec_json())
        self.assertEqual(a.spoiler, b.spoiler)
        self.assertNotEqual(a.spec_json(), gen(SOMA_ALONE, 4).spec_json())
        prog = ("import sys, hashlib; sys.path.insert(0, %r); from rando.gen import core, data; "
                "print(hashlib.sha256(core.generate(%r, 3, data.load_dir()).spec_json().encode()).hexdigest())"
                % (TOOLS, SOMA_ALONE))
        out = set()
        for hs in ("0", "4242"):
            env = dict(os.environ, PYTHONHASHSEED=hs)
            out.add(subprocess.run([sys.executable, "-c", prog], env=env, capture_output=True, text=True,
                                   check=True).stdout.strip())
        self.assertEqual(out, {hashlib.sha256(a.spec_json().encode()).hexdigest()})
        seed, s, tag = S.decode(a.code)
        self.assertEqual((seed, s, tag), (3, S.resolve(SOMA_ALONE), DATA.tag))
        self.assertLess(len(S.encode(1, {}, DATA.tag)), 40)
        mine = {"metroids": 3, "swap": "never", "crossings": {"mode": "links", "links": [
            {"exit": "fusion/s1-west-tube", "arrival": "aria/dance-hall-03-23"}]}}
        self.assertEqual(S.decode(S.encode(7, mine, "abcd"))[1], S.resolve(mine))
        bad = a.code[:-2] + ("A" if a.code[-2] != "A" else "B") + a.code[-1]
        with self.assertRaises(S.SettingsError):
            S.decode(bad)

    def test_seedspec_schema(self):
        """SeedSpec matches its schema, which is the one docs/design/m14-seedspec.md prints; the header, the swap
        rule byte, MARS's naming of the station's locations and the books' text are filled in."""
        r = gen({}, 1)
        seedspec.validate(r.spec)
        self.assertEqual(r.spec["header"], {"title": "AOF RANDO", "game_code": "AOFE"})
        for b in r.spec["goal"]["graham"]["books"]:
            soul = r.spec["goal"]["graham"]["souls"][b["colour"]]
            self.assertEqual(b["text"], "%s (%s)" % (soul["soul"], soul["holder"]))
        mars = collections.Counter(l["ref"].get("mars") for l in r.spec["locations"] if l["world"] == "fusion")
        self.assertEqual(mars, {"major": 23, "minor": 103})
        broken = copy.deepcopy(r.spec)
        del broken["locations"][0]["item"]["hero"]
        with self.assertRaises(seedspec.SpecError):
            seedspec.validate(broken)
        with open(os.path.join(ROOT, "docs", "design", "m14-seedspec.md"), encoding="utf-8") as f:
            doc = f.read()
        m = re.search(r"<!-- schema -->\s*```json\n(.*?)\n```", doc, re.S)
        self.assertIsNotNone(m, "the doc's schema block")
        self.assertEqual(json.loads(m.group(1)), json.loads(json.dumps(seedspec.SCHEMA)))

    def test_pool_and_placement(self):
        """Every item of the pool is placed once, left with its enemy (a soul no requirement names) or left out (a
        restorative, when the pool outnumbers the locations); the rest is the filler. Graham's souls are one of each
        colour and placed."""
        cat = I.Catalogue(DATA.json("pool"))
        pool, _ = I.build_pool(cat, S.resolve({}), 0.5)
        self.assertEqual(len(pool), 128 + 202)            # Samus 18 + 4 + 101 + 5 Metroids; Soma's round-6 pool
        r = gen({}, 1)
        got = collections.Counter(l["item"]["id"] for l in r.spec["locations"])
        got.update(d["id"] for d in r.spec["souls_at_enemies"] + r.spec["left_out"])
        want = collections.Counter(it.id for it in pool)
        extra = got - want
        self.assertEqual(want - got, collections.Counter())
        self.assertEqual(set(extra), {cat.filler.id} if extra else set())
        for d in r.spec["left_out"]:
            self.assertEqual(d["kind"], "item")
        for colour, soul in r.spec["goal"]["graham"]["souls"].items():
            self.assertEqual(cat.get("soma", soul["soul"]).kind, colour + " soul")
            self.assertTrue(soul["location"].startswith(("fusion.loc.", "aria.loc.")))

    def test_browser_safe(self):
        """The generator imports only Python's standard library and lane L's logic (Pyodide), never subprocess; only
        the loader opens files."""
        allowed = {"base64", "binascii", "collections", "copy", "hashlib", "json", "os", "random", "re", "zlib"}
        rdir = os.path.join(TOOLS, "rando", "gen")
        for name in sorted(os.listdir(rdir)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(rdir, name), encoding="utf-8") as f:
                src = f.read()
            for node in ast.walk(ast.parse(src)):
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    mods = [node.module]
                else:
                    continue
                for m in mods:
                    self.assertIn(m.split(".")[0], allowed, (name, m))
            if name != "data.py":
                self.assertNotIn("open(", src, name)


if __name__ == "__main__":
    unittest.main()
