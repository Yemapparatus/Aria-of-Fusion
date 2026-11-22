"""The combined randomizer's generator (tools/rando/gen/; docs/design/m14-seedspec.md 8). No ROM needed.

Each property has a mutation that fails it (AOF_RANDO_MUTATE=NAME; the doc's section 8 records the runs):
  one_start            the fill checks only the first start       -> test_beatable_from_both_starts
  ponr_ignored         the fill forgets the point of no return    -> test_point_of_no_return
  route_to_collector   an item goes to whoever picks it up        -> test_foreign_items_go_to_their_owner
  swap_anywhere        the search swaps outside save rooms        -> test_swap_only_in_save_rooms
  nondeterministic     the fill's random stream is not seeded     -> test_deterministic
"""
import ast
import copy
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

from rando.gen import core, data as D, fill as F, items as I, search, seedspec, settings as S  # noqa: E402
from rando.gen.world import World  # noqa: E402

MINI_POOL = {
    "samus": {"ability": ["Bridge", "Jump"], "keycard": [], "tank": {"Missile Tank": 2}, "metroid": "Infant Metroid"},
    "soma": {"red soul": ["Red One"], "blue soul": ["Blue One"], "yellow soul": ["Yellow One"],
             "ability soul": ["Swim Soul"], "special": [], "weapon": [], "armor": [],
             "item": ["Potion", "Mana Prism", "Ancient Book 1", "Ancient Book 2", "Ancient Book 3"]},
    "chaos_ring": {"name": "Chaos Ring", "kind": "armor", "replaces": ["item", "Mana Prism"], "chance": [1, 32]},
    "graham_vanilla": {"red": "Red One", "blue": "Blue One", "yellow": "Yellow One"},
    "books": {"red": "Ancient Book 1", "blue": "Ancient Book 2", "yellow": "Ancient Book 3"},
    "filler": {"hero": "soma", "kind": "item", "name": "Potion"},
}
MINI_SETTINGS = {"metroids": 1, "start_items": {"samus": [], "soma": []}}


def mini_graph():
    """Two starts that differ: Soma's castle side reaches the station only over Samus's Bridge. The finale needs
    Soma's Swim Soul (after the point of no return, where two locations are)."""
    R = {"f:ship": ("fusion", True, False), "f:deck": ("fusion", False, False), "f:ops": ("fusion", False, False),
         "a:start": ("aria", True, False), "a:hall": ("aria", False, False), "a:throne": ("aria", False, False),
         "f:escape": ("fusion", True, True), "a:realm": ("aria", True, True), "a:chaos": ("aria", False, True)}
    regions = {k: {"world": w, "save": s, "finale": f} for k, (w, s, f) in R.items()}
    edges = [{"from": "f:ship", "to": "f:deck"}, {"from": "f:deck", "to": "f:ship"},
             {"from": "f:deck", "to": "a:start"},
             {"from": "a:start", "to": "f:deck", "req": {"has": "Bridge", "of": "samus"}},
             {"from": "f:deck", "to": "f:ops"}, {"from": "f:ops", "to": "f:deck"},
             {"from": "a:start", "to": "a:hall"}, {"from": "a:hall", "to": "a:start"},
             {"from": "a:hall", "to": "a:throne"}, {"from": "a:throne", "to": "a:hall"},
             {"from": "f:escape", "to": "a:realm"},
             {"from": "a:realm", "to": "a:chaos", "req": {"soma": "Swim Soul", "samus": False}}]
    locs = {}
    for region, n in (("f:deck", 6), ("a:start", 3), ("a:hall", 4), ("a:realm", 2)):
        for k in range(n):
            locs["%s/%d" % (region, k)] = {"region": region, "name": "%s %d" % (region, k), "ref": {}}
    return {"format": "aof-logic/1", "source": "test mini graph", "defs": {}, "regions": regions, "edges": edges,
            "locations": locs, "events": {"graham": {"region": "a:throne", "req": {"soma": True, "samus": False}}},
            "ends": {}, "starts": {"samus": {"region": "f:ship", "arrival": "fusion/x"},
                                   "soma": {"region": "a:start", "arrival": "aria/x"}},
            "goal": {"graham": "graham", "mimic": {"region": "f:ops"}, "finale_entry": "f:escape",
                     "end": {"region": "a:chaos"}}}


def mini_data(graph=None, pool=None):
    texts = {k: "{}" for k in D.FILES}
    texts["pool"] = json.dumps(pool or MINI_POOL)
    texts["graph"] = json.dumps(graph or mini_graph())
    return D.load_texts(texts)


def bare_world(regions, edges, locations, settings, start=("soma", "a:c")):
    """A world for search tests: the given regions with a goal block that is never reached."""
    g = mini_graph()
    g["regions"].update(regions)
    g["edges"] = edges
    g["locations"] = locations
    g["starts"][start[0]]["region"] = start[1]
    s = S.resolve(dict(MINI_SETTINGS, **settings))
    cat = I.Catalogue(MINI_POOL)
    return World(g, s, {"red": "Red One", "blue": "Blue One", "yellow": "Yellow One"}, cat), cat, s


def reached(world, cat, placement, start_hero):
    st, starts = search.start_state(world, cat, start_hero)
    st, seen, taken = search.sweep(world, placement, starts, st)
    return st, {world.region_name(r) for r, h in seen}, taken


class TestBeatable(unittest.TestCase):
    def test_beatable_from_both_starts(self):
        """Every seed is beatable from Samus's start and from Soma's (the mini world, where the starts differ, and
        the stub graph)."""
        data = mini_data()
        for seed in range(12):
            r = core.generate(MINI_SETTINGS, seed, data)           # raises when a start's sweep fails
            for h in ("samus", "soma"):
                self.assertIsNotNone(r.report[h]["goal"], (seed, h))
                self.assertEqual(r.report[h]["missing"], [], (seed, h))
        stub = D.load_dir()
        for seed in range(3):
            r = core.generate({}, seed, stub)
            self.assertEqual(sorted(r.report), ["samus", "soma"])
            self.assertTrue(all(x["goal"] for x in r.report.values()))

    def test_point_of_no_return(self):
        """No progression item behind the destruct sequence; the finale is reached with what was collected before it
        (an item it needs left in a finale location makes the seed unbeatable)."""
        data = mini_data()
        for seed in range(12):
            r = core.generate(MINI_SETTINGS, seed, data)
            finale = {l["id"] for l in r.spec["locations"] if l["id"].startswith("a:realm/")}
            for l in r.spec["locations"]:
                if l["id"] in finale:
                    self.assertIn(l["item"]["name"], ("Potion", "Mana Prism", "Jump", "Missile Tank"), seed)
        # the search is strict: Swim Soul in the Chaotic Realm itself cannot be used to reach Chaos
        g = mini_graph()
        s = S.resolve(MINI_SETTINGS)
        cat = I.Catalogue(MINI_POOL)
        w = World(g, s, {"red": "Red One", "blue": "Blue One", "yellow": "Yellow One"}, cat)
        idx = {l.id: l.i for l in w.locs}
        need = ["Bridge", "Infant Metroid", "Red One", "Blue One", "Yellow One", "Ancient Book 1", "Ancient Book 2",
                "Ancient Book 3"]
        spots = ["a:hall/0", "a:hall/1", "a:hall/2", "a:hall/3", "a:start/0", "a:start/1", "a:start/2", "f:deck/1"]
        place = {idx[spots[k]]: cat.get("samus" if n in ("Bridge", "Infant Metroid") else "soma", n)
                 for k, n in enumerate(need)}
        place[idx["a:realm/0"]] = cat.get("soma", "Swim Soul")
        st, seen, _ = search.sweep(w, place, *reversed(search.start_state(w, cat, "soma")))
        self.assertIsNone(search.goal(w, st, seen))
        place[idx["a:realm/0"]] = cat.get("soma", "Potion")
        place[idx["f:deck/0"]] = cat.get("soma", "Swim Soul")
        st, seen, _ = search.sweep(w, place, *reversed(search.start_state(w, cat, "samus")))
        self.assertIsNotNone(search.goal(w, st, seen))


class TestHeroes(unittest.TestCase):
    def test_foreign_items_go_to_their_owner(self):
        """Soma picks up Samus's Jump: it goes into Samus's inventory, so he cannot use it; after a swap in a save room
        she can. SeedSpec names every placement by its owner and marks the foreign ones."""
        regions = {"a:c": {"world": "aria"}, "a:e": {"world": "aria", "save": True}, "f:far": {"world": "fusion"}}
        edges = [{"from": "a:c", "to": "f:far", "req": "Jump"}, {"from": "a:c", "to": "a:e"},
                 {"from": "a:e", "to": "a:c"}]
        locs = {"jump": {"region": "a:c"}, "far": {"region": "f:far"}}
        for rule, far in (("never", False), ("save_rooms", True)):
            w, cat, s = bare_world(regions, edges, locs, {"swap": rule})
            st, seen, taken = reached(w, cat, {0: cat.get("samus", "Jump"), 1: cat.get("soma", "Potion")}, "soma")
            self.assertEqual(st.inv["samus"].get("Jump"), 1, rule)
            self.assertNotIn("Jump", st.inv["soma"], rule)
            self.assertEqual("f:far" in seen, far, rule)
        r = core.generate({}, 5, D.load_dir())
        cat = I.Catalogue(json.loads(D.load_dir().text("pool")))
        native = {"fusion": "samus", "aria": "soma"}
        foreign = 0
        for l in r.spec["locations"]:
            it = l["item"]
            if it["hero"] is not None:
                self.assertEqual(cat.get(it["hero"], it["name"]).kind, it["kind"])
                self.assertEqual(l["foreign"], it["hero"] != native[l["world"]], l["id"])
                foreign += l["foreign"]
        self.assertGreater(foreign, 0)

    def test_swap_only_in_save_rooms(self):
        """Soma stands where only Samus can go on: no swap there (not a save room); with a save room next door he
        swaps there; with the rule "never", not even there."""
        regions = {"a:c": {"world": "aria"}, "a:e": {"world": "aria", "save": True}, "a:d": {"world": "aria"}}
        gate = {"from": "a:c", "to": "a:d", "req": {"samus": "Jump", "soma": False}}
        side = [{"from": "a:c", "to": "a:e"}, {"from": "a:e", "to": "a:c"}]
        start = {"samus": ["Jump"], "soma": []}
        for edges, rule, ok in (([gate], "save_rooms", False), ([gate] + side, "save_rooms", True),
                                ([gate] + side, "never", False)):
            w, cat, s = bare_world(regions, edges, {}, {"swap": rule, "start_items": start})
            st, seen, _ = reached(w, cat, {}, "soma")
            self.assertEqual("a:d" in seen, ok, (len(edges), rule))
        bad = mini_graph()
        bad["edges"][3]["req"] = {"has": "Brigde", "of": "samus"}
        with self.assertRaises(ValueError):          # a name the pool does not have is refused, not left unreachable
            core.generate(MINI_SETTINGS, 1, mini_data(bad))
        r = core.generate(dict(MINI_SETTINGS, swap="never", starts=["soma"]), 1, mini_data())
        self.assertEqual(r.spec["swap_rule"], 0)
        self.assertEqual(core.generate(MINI_SETTINGS, 1, mini_data()).spec["swap_rule"], 1)


class TestOutput(unittest.TestCase):
    def test_deterministic(self):
        """The same (settings, seed, data) gives the same SeedSpec and spoiler, whatever Python's hash seed; another
        seed gives another; the seed code gives back the seed and the settings."""
        data = D.load_dir()
        a, b = core.generate({}, 11, data), core.generate({}, 11, data)
        self.assertEqual(a.spec_json(), b.spec_json())
        self.assertEqual(a.spoiler, b.spoiler)
        self.assertNotEqual(a.spec_json(), core.generate({}, 12, data).spec_json())
        prog = ("import sys, hashlib; sys.path.insert(0, %r); from rando.gen import core, data; "
                "print(hashlib.sha256(core.generate({}, 11, data.load_dir()).spec_json().encode()).hexdigest())" % TOOLS)
        out = set()
        for hs in ("0", "4242"):
            env = dict(os.environ, PYTHONHASHSEED=hs)
            out.add(subprocess.run([sys.executable, "-c", prog], env=env, capture_output=True, text=True,
                                   check=True).stdout.strip())
        self.assertEqual(out, {hashlib.sha256(a.spec_json().encode()).hexdigest()})
        seed, s, tag = S.decode(a.code)
        self.assertEqual((seed, s, tag), (11, S.resolve({}), data.tag))
        self.assertLess(len(a.code), 40)
        mine = {"metroids": 3, "swap": "never", "crossings": {"mode": "links", "links": [
            {"exit": "fusion/s1-west-tube", "arrival": "aria/dance-hall-03-23"}]}}
        self.assertEqual(S.decode(S.encode(7, mine, "abcd"))[1], S.resolve(mine))
        bad = a.code[:-2] + ("A" if a.code[-2] != "A" else "B") + a.code[-1]
        with self.assertRaises(S.SettingsError):
            S.decode(bad)

    def test_seedspec_schema(self):
        """SeedSpec matches its schema, which is the one docs/design/m14-seedspec.md prints; the header, the swap
        rule byte and the goal's books are filled in."""
        r = core.generate({}, 3, D.load_dir())
        seedspec.validate(r.spec)
        self.assertEqual(r.spec["header"], {"title": "AOF RANDO", "game_code": "AOFE"})
        self.assertEqual(r.spec["swap_rule"], 1)
        for b in r.spec["goal"]["graham"]["books"]:
            soul = r.spec["goal"]["graham"]["souls"][b["colour"]]
            self.assertEqual(b["text"], "%s (%s)" % (soul["soul"], soul["holder"]))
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
        """Every item of the pool is placed exactly once; the rest are the filler or nothing (a drop without a
        soul); drops hold only souls (the default); Graham's souls are one of each colour."""
        data = D.load_dir()
        s = S.resolve({})
        cat = I.Catalogue(data.json("pool"))
        pool, _ = I.build_pool(cat, s, 0.5)
        r = core.generate({}, 4, data)
        got = sorted((l["item"]["hero"] or "", l["item"]["name"]) for l in r.spec["locations"]
                     if l["item"]["name"] not in ("Nothing",))
        want = sorted((it.hero, it.name) for it in pool)
        extra = [x for x in got if x not in want or got.count(x) > want.count(x)]
        self.assertTrue(all(x == ("soma", "Potion") for x in extra), extra[:5])
        for l in r.spec["locations"]:
            if l["id"].startswith("aria/drop/"):
                self.assertIn(l["item"]["kind"], I.SOUL_KINDS + ("nothing",), l["id"])
        souls = r.spec["goal"]["graham"]["souls"]
        for colour in ("red", "blue", "yellow"):
            self.assertEqual(cat.get("soma", souls[colour]["soul"]).kind, colour + " soul")
        self.assertEqual(len(pool), 128 + 202)        # Samus 18 + 4 + 101 + 5 Metroids; Soma's round-6 pool

    def test_browser_safe(self):
        """The generator imports only Python's standard library (Pyodide), never subprocess; only the loader and
        the command line open files."""
        allowed = {"argparse", "base64", "binascii", "collections", "copy", "hashlib", "json", "os", "random", "re",
                   "sys", "zlib"}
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
