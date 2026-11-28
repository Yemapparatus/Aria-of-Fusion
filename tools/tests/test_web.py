"""The web page's side of the randomizer (round R3, lane W1; docs/design/m16-web-page.md): the settings schema the page
builds its form from (`python3 -m tools.rando schema`, tools/rando/schema.py), and facts the page's files must keep
equal to the tools' (the ROM hashes, the image's file name, the credits, no outside host). No ROM needed.

Mutations (VERIFIED, run in memory, m16-web-page.md 8): a setting added to gen/settings.py DEFAULTS without a schema
line fails test_every_setting_described; a hash changed in web/app.js test_rom_hashes_match_layout; fusecv dropped from
web/about.html test_credits_on_the_page; a CDN script test_nothing_loaded_from_another_host; a preset written
{"preset": "sectors", "pairing": "any"} test_presets_resolve_and_are_canonical; max_seed back as a number
test_numbers_exact_in_a_browser."""
import contextlib
import io
import json
import os
import re
import sys
import unittest

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
WEB = os.path.join(ROOT, "web")
PUBLIC_REPO = "https://github.com/Yemapparatus/Aria-of-Fusion"   # the public source repository (the lead, 2026-11-28)
sys.path.insert(0, TOOLS)

import world_links as WL  # noqa: E402
from rando import __main__ as CLI  # noqa: E402
from rando import schema as SC  # noqa: E402
from rando import patch_cli  # noqa: E402
from rando.gen import items as I, settings as S  # noqa: E402


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class Schema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = SC.settings_schema()
        cls.fields = {f["key"]: f for f in cls.schema["fields"]}

    def test_cli_prints_it(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(CLI.main(["schema"]), 0)
        self.assertEqual(json.loads(out.getvalue()), json.loads(json.dumps(self.schema)))

    def test_every_setting_described(self):
        """A new setting needs a schema line and no page code: every default is some field's, or inside one."""
        tops = {f["path"][0] for f in self.schema["fields"]}
        self.assertEqual(tops, set(S.DEFAULTS))
        for top, v in S.DEFAULTS.items():
            if isinstance(v, dict) and top in self.schema["objects"]:
                described = {f["path"][1] for f in self.schema["fields"] if f["path"][0] == top and len(f["path"]) == 2}
                self.assertLessEqual(set(v), described, top)
        self.assertEqual(self.schema["defaults"], S.DEFAULTS)
        sections = {s["id"] for s in self.schema["sections"]}
        kinds = {"choice", "multi", "int", "bool", "names", "json", "const"}
        for f in self.schema["fields"]:
            self.assertIn(f["section"], sections, f["key"])
            self.assertIn(f["kind"], kinds, f["key"])
            self.assertEqual(f["key"], ".".join(f["path"]))
            self.assertTrue(f["label"])
            self.assertTrue(("default" in f) != ("default_by" in f), f["key"])

    def test_defaults_are_the_generators(self):
        for f in self.schema["fields"]:
            v, there = SC._get(S.DEFAULTS, f["path"])
            if there:
                self.assertEqual(SC.effective(self.schema, S.DEFAULTS, f["key"]), v, f["key"])
            if "default" in f and there:
                self.assertEqual(f["default"], v, f["key"])
        resolved = WL.resolve_settings(S.DEFAULTS["crossings"])
        for k in ("preset", "pairing", "groups", "keep_vanilla", "seed"):
            self.assertEqual(SC.effective(self.schema, S.DEFAULTS, "crossings." + k), resolved[k], k)

    def test_choices_are_the_generators(self):
        vals = {k: [c["value"] for c in f.get("choices", [])] for k, f in self.fields.items()}
        self.assertEqual(set(vals["swap"]), set(S.SWAP_RULE))
        self.assertEqual(set(vals["chaos_ring"]), set(I.CHAOS_CHANCES))
        self.assertEqual(set(vals["crossings.preset"]), set(WL.PRESETS))
        self.assertEqual(vals["crossings.pairing"], list(WL.PAIRINGS))
        self.assertEqual(vals["crossings.groups"], list(WL.GROUPS))
        self.assertEqual(set(vals["starts"]), {"samus", "soma"})
        for p, v in WL.PRESETS.items():
            self.assertEqual(self.fields["crossings.pairing"]["default_by"]["values"][p], v["pairing"])
            self.assertEqual(self.fields["crossings.groups"]["default_by"]["values"][p],
                             WL.resolve_settings({"preset": p})["groups"])
        self.assertEqual(self.fields["metroids"]["max"], S.MAX_METROIDS)

    def test_metroids_in_all(self):
        """Lane V (2026-11-27): the form says how many Metroids are needed in all, the vampire Metroid behind Graham
        included: the field's total is the generator's (settings.metroids_needed) for every value, and the page shows
        it (app.js reads the field's total)."""
        f = self.fields["metroids"]
        t = f["total"]
        for n in range(f["min"], f["max"] + 1):
            self.assertEqual(t["add_at_zero"] if n == 0 else n + t["add"], S.metroids_needed(S.resolve({"metroids": n})))
        self.assertIn("{n}", t["text"])
        self.assertIn("vampire Metroid", f["help"])
        self.assertIn("f.total.text", read("web", "app.js"))

    def test_starting_heroes_hidden(self):
        """The lead (2026-11-23): the game keeps its choice of hero at New; the page offers no setting for it and keeps
        the generator's default (both heroes). The page skips hidden fields."""
        self.assertTrue(self.fields["starts"].get("hidden"))
        self.assertEqual(self.fields["starts"]["default"], ["samus", "soma"])
        for p in self.schema["presets"]:
            self.assertNotIn("starts", p["settings"], p["id"])
        self.assertIn("!f.hidden", read("web", "app.js"))

    def test_numbers_exact_in_a_browser(self):
        """JSON.parse keeps integers exact only below 2^53: max_seed (2^63 - 1) travels as a string, every number
        below that limit."""
        self.assertEqual(self.schema["max_seed"], str(S.MAX_SEED))
        self.assertEqual(int(json.loads(SC.schema_json())["max_seed"]), S.MAX_SEED)
        big = []

        def walk(v, where):
            if isinstance(v, bool):
                return
            if isinstance(v, (int, float)) and abs(v) > 2 ** 53 - 1:
                big.append(where)
            elif isinstance(v, dict):
                for k, x in v.items():
                    walk(x, where + "." + str(k))
            elif isinstance(v, list):
                for i, x in enumerate(v):
                    walk(x, "%s[%d]" % (where, i))
        walk(json.loads(SC.schema_json()), "schema")
        self.assertEqual(big, [])
        self.assertIn("BigInt(state.schema.max_seed)", read("web", "app.js"))

    def test_presets_resolve_and_are_canonical(self):
        ids = [p["id"] for p in self.schema["presets"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(self.schema["presets"][0]["settings"], {}, "the first preset is the defaults")
        for p in self.schema["presets"]:
            full = S.resolve(p["settings"])
            self.assertEqual(SC.normalise(self.schema, full), full, p["id"])

    def test_normalise(self):
        sc, d = self.schema, S.DEFAULTS
        self.assertEqual(SC.normalise(sc, d), d)
        # the default preset chosen again by hand: the default object as it is (the same seed code and placements)
        s = dict(d, crossings={"version": 1, "preset": "default"})
        self.assertEqual(SC.normalise(sc, s)["crossings"], d["crossings"])
        s = dict(d, crossings={"version": 1, "preset": "sectors", "pairing": "any", "groups": [
            "tube", "elevator", "transition", "forbidden", "cemetery"]})
        self.assertEqual(SC.normalise(sc, s)["crossings"], {"version": 1, "preset": "sectors"})
        s = dict(d, crossings={"version": 1, "preset": "sectors", "pairing": "cross-first"})
        self.assertEqual(SC.normalise(sc, s)["crossings"],
                         {"version": 1, "preset": "sectors", "pairing": "cross-first"})
        s = dict(d, start_items={"samus": ["Morph Ball"], "soma": ["Grave Keeper"]})
        self.assertEqual(SC.normalise(sc, s)["start_items"], {"samus": ["Morph Ball"], "soma": ["Grave Keeper"]})
        links = {"mode": "links", "links": [{"exit": "a", "arrival": "b"}]}
        self.assertEqual(SC.normalise(sc, dict(d, crossings=links))["crossings"], links)
        for s in (dict(d, crossings={"version": 1, "preset": "all", "seed": 7}), dict(d, metroids=0)):
            n = SC.normalise(sc, s)
            self.assertEqual(S.resolve(n), n)


class PageFiles(unittest.TestCase):
    """The page's files against the tools (skipped until web/ exists in this tree)."""

    def setUp(self):
        if not os.path.isdir(WEB):
            self.skipTest("no web/")

    def test_rom_hashes_match_layout(self):
        layout = json.loads(read("layout.json"))
        js = read("web", "app.js")
        for game in ("fusion", "aria"):
            g = layout["games"][game]
            m = re.search(r"%s:\s*\{[^}]*sha1:\s*\"([0-9a-f]{40})\"[^}]*size:\s*(\d+)" % game, js)
            self.assertIsNotNone(m, game)
            self.assertEqual((m.group(1), int(m.group(2))), (g["rom_sha1"], g["rom_size"]), game)

    def test_image_name_is_the_patchers(self):
        prefix = patch_cli.NAME.split("%s")[0]
        self.assertIn(json.dumps(prefix), read("web", "app.js"))

    def test_credits_on_the_page(self):
        about = read("web", "about.html")
        for must in ("fusecv", "MARS Team", "CC-BY-SA-4.0", "Pyodide", "Randovania", "GPL-3.0",
                     "not affiliated", "Nintendo", "Konami", "MPL-2.0", "frozendict", "LGPL-3.0",
                     "typing-extensions", "PSF-2.0"):
            self.assertIn(must, about, must)

    def test_nothing_loaded_from_another_host(self):
        for dp, _, fns in os.walk(WEB):
            for fn in fns:
                if not fn.endswith((".html", ".js", ".css")):
                    continue
                t = read(os.path.relpath(os.path.join(dp, fn), ROOT))
                bad = re.findall(r"(?:<script[^>]*\ssrc|<link[^>]*\shref|<img[^>]*\ssrc)=\"(?:https?:)?//[^\"]*\"|"
                                 r"(?:importScripts|fetch|import)\(\s*[\"'](?:https?:)?//[^\"']*|"
                                 r"url\(\s*[\"']?(?:https?:)?//", t)
                self.assertEqual(bad, [], fn)


class OfflineUse(unittest.TestCase):
    """web/sw.js (m16-web-page.md 12): registered by the page, one cache per scope and data version (the pack's), the
    older caches of its own scope removed, never a ROM: no request for a ROM-like file is answered from or put in it,
    and the page never fetches a ROM (it reads the player's files)."""

    def setUp(self):
        if not os.path.exists(os.path.join(WEB, "sw.js")):
            self.skipTest("no web/sw.js")
        self.sw = read("web", "sw.js")

    def test_registered_versioned_no_roms(self):
        app = read("web", "app.js")
        self.assertIn('navigator.serviceWorker.register("sw.js")', app)
        self.assertIn("dataVersion", self.sw)
        self.assertIn("registration.scope", self.sw)
        self.assertIn("key.startsWith(PREFIX) && key !== name", self.sw)
        self.assertRegex(self.sw, r"gba\|agb")
        self.assertNotRegex(app, r"fetch\([^)]*\.gba")
        for f in ("index.html", "app.js", "worker/rando-worker.js", "py/pack.json", "pyodide.asm.wasm"):
            self.assertIn(f, self.sw)

    def test_pages_redirects(self):
        """Version 2 (2026-11-24): Cloudflare Pages' 308s from x.html to x. A page goes to the network first, nothing
        marked redirected is stored or served, the cache name carries the worker's own version (so version 1's cache
        is dropped), and make web-firefox follows every link under a Pages-like server (tools/web_firefox.py)."""
        self.assertIn('SW_VERSION = "v2"', self.sw)
        self.assertIn("PREFIX + SW_VERSION", self.sw)
        self.assertIn("if (!r || !r.redirected) return r;", self.sw)
        self.assertIn('if (!nav && !name.endsWith(":dev"))', self.sw)
        self.assertIn("self.skipWaiting()", self.sw)
        self.assertIn("self.clients.claim()", self.sw)
        ff = read("tools", "web_firefox.py")
        self.assertIn("def links_check(", ff)
        self.assertIn('b"if (!r || !r.redirected) return r;"', ff)     # the breakage edits these very lines


class HowToPlay(unittest.TestCase):
    """The lead (2026-11-26): How to play explains the compass, travelling between the station and the castle (the
    ship, Mina or Arikado), and the warps to start."""

    def setUp(self):
        if not os.path.isdir(WEB):
            self.skipTest("no web/")
        t = read("web", "index.html")
        self.how = t[t.index('id="how"'):]
        self.how = self.how[:self.how.index("</section>")]

    def test_parts(self):
        for anchor, words in (("how-compass", ("Cemetery", "progression item", "soul in a canister")),
                              ("how-travel", ("To castle", "Return to the station?", "Mina", "Arikado")),
                              ("how-warp", ("beside SWAP", "castle's first room", "without swapping",
                                            "loses everything since your last save", "saves nothing",
                                            "stays the hero"))):
            self.assertIn('id="%s"' % anchor, self.how)
            for w in words:
                self.assertIn(w, self.how, (anchor, w))


class CreditsSection(unittest.TestCase):
    """The lead (2026-11-23, bc5a4dd): a credits section at the bottom of the page (index.html and heroes.html) for the
    MARS Team, Randovania, fusecv and JonataGuitar, with the line on Claude Opus 5.5, each credit linked to about.html's
    fuller one; the statement that the project is not affiliated stays."""

    def setUp(self):
        if not os.path.isdir(WEB):
            self.skipTest("no web/")

    def test_section_and_names(self):
        about = read("web", "about.html")
        for page in ("index.html", "heroes.html"):
            t = read("web", page)
            self.assertIn('id="credits"', t, page)
            sec = t[t.index('id="credits"'):]
            sec = sec[:sec.index("</section>")]
            self.assertLess(t.index('id="credits"'), t.index("</main>"), page)
            for anchor, name in (("credit-mars", "The MARS Team"), ("credit-randovania", "Randovania"),
                                 ("credit-fusecv", "fusecv"), ("credit-jonataguitar", "JonataGuitar")):
                self.assertIn('href="about.html#%s"' % anchor, sec, (page, name))
                self.assertIn(name, sec, (page, name))
                self.assertIn('id="%s"' % anchor, about, anchor)
            self.assertIn("CC-BY-SA-4.0", sec, page)
            self.assertIn("Made with coding assistance from Claude Opus 5.5, and human tested.", sec, page)
            self.assertIn("Not affiliated with Nintendo, Konami or the MARS Team", sec, page)

    def test_source_code_link(self):
        """The lead (2026-11-28, "Yes, add the link"): every page's footer links the public source repository, and
        about.html's licence section gives its address."""
        for page in ("index.html", "heroes.html", "about.html"):
            t = read("web", page)
            foot = t[t.index("<footer>"):t.index("</footer>")]
            self.assertIn('<a href="%s">Source code</a>' % PUBLIC_REPO, foot, page)
        about = read("web", "about.html")
        sec = about[about.index('id="licence-h"'):]
        self.assertIn('href="%s"' % PUBLIC_REPO, sec[:sec.index("</section>")])


class HeroesPage(unittest.TestCase):
    """The page on each hero's equivalents in the other world (web/heroes.html; the lead, 2026-11-23;
    docs/design/m16-web-page.md 11): it exists, "How to play" links it, and every soul list in its station table is
    the logic's own (tools/rando/logic/data/capabilities.json, made from tools/soma_logic.py)."""

    def setUp(self):
        if not os.path.exists(os.path.join(WEB, "heroes.html")):
            self.skipTest("no web/heroes.html")
        self.page = read("web", "heroes.html")

    def test_exists_and_is_linked(self):
        for anchor in ('id="soma"', 'id="samus"', 'id="also"', "Soma on the station", "Samus in the castle",
                       "Switching her abilities off",      # the lead, 2026-11-24 (src/samus/life.c, the kit page)
                       "Also good to know", 'href="index.html"'):
            self.assertIn(anchor, self.page)
        index = read("web", "index.html")
        how = index[index.index('id="how"'):]
        self.assertIn('<a href="heroes.html">Read before playing</a>', how[:how.index("</section>")])
        # the lead (2026-11-23): "make the \"The two heroes\" link say \"Read before playing\" and make it bigger and
        # more prominent": a call-out before the steps
        m = re.search(r'<a class="callout"[^>]*href="heroes.html"[^>]*>\s*Read before playing', index)
        self.assertIsNotNone(m)
        self.assertLess(m.start(), index.index('id="roms"'))
        self.assertIn(".callout {", read("web", "style.css"))

    def test_station_table_is_the_logics(self):
        caps = json.loads(read("tools", "rando", "logic", "data", "capabilities.json"))["tables"]["soma@fusion"]
        pool = json.loads(read("tools", "rando", "gen", "data", "pool.json"))["soma"]
        base = {"red soul": 0x501, "blue soul": 0x600, "yellow soul": 0x701, "ability soul": 0x801}
        names = {"aria.%x" % (b + i): n for kind, b in base.items() for i, n in pool[kind]}
        names["aria.charged_swing"] = "Charged Swing"

        def refs(e):
            if isinstance(e, dict) and "r" in e:
                return {names[e["r"]]}
            if isinstance(e, dict):
                return set().union(*(refs(x) for x in e.get("or", []) + e.get("and", [])))
            return set()
        cells = re.findall(r'data-logic="([^"]+)">(.*?)</td>', self.page, re.S)
        self.assertGreaterEqual(len(cells), 13)
        for key, text in cells:
            self.assertEqual(self.names(text), refs(caps[key]), key)

    @staticmethod
    def names(html):
        text = re.sub(r"\([^)]*\)", "", re.sub(r"<[^>]+>", "", html))
        return {" ".join(n.split()) for n in text.split(",") if n.strip()}

    def play(self, key):
        m = re.search(r'data-play="%s">(.*?)</span>' % key, self.page, re.S)
        self.assertIsNotNone(m, key)
        return self.names(m.group(1))

    def test_missile_blocks_in_play(self):
        """Every red soul that breaks a missile block in play (a hit, not a power bomb), beyond the logic's five
        (tools/soma_logic.py HIT_SOULS, POWER_BOMB_SOULS, MISSILE_SOULS; the lead: "why isn't Skeleton mentioned")."""
        import soma_logic as SL
        reds = dict(json.loads(read("tools", "rando", "gen", "data", "pool.json"))["soma"]["red soul"])
        want = {reds[i] for k, i in SL.HIT_SOULS
                if (k, i) not in SL.POWER_BOMB_SOULS and (k, i) not in SL.MISSILE_SOULS}
        self.assertEqual(self.play("missile-blocks"), want)
        self.assertIn("Skeleton", want)

    def test_freeze_in_play(self):
        """Milican's Sword's stone freezes in play (src/soma/soma.c), beside the logic's Catoblepas and Cockatrice."""
        self.assertEqual(self.play("freeze"), {"Milican's Sword"})
        self.assertIn("Milican's Sword (the petrify element", read("src", "soma", "soma.c"))

    def test_killer_mantle_list(self):
        """The enemies Killer Mantle kills at once: src/soma/sight.c MANTLE_IDS and the names its comment gives."""
        src = read("src", "soma", "sight.c")
        ids = re.search(r"MANTLE_IDS\[\]\s*=\s*\{([^}]*)\}", src).group(1).split(",")
        shown = self.play("mantle")
        self.assertEqual(len(shown), len([i for i in ids if i.strip()]))
        comment = " ".join(src[src.index("/* Killer Mantle's list"):src.index("MANTLE_IDS[]")].split())
        for name in shown:
            self.assertIn(name, comment)

    def test_no_mimic_on_the_site(self):
        """The lead (2026-11-23): no mention of the mimic or the SO-X; the fight is the SA-X."""
        texts = [read("web", fn) for fn in os.listdir(WEB) if fn.endswith((".html", ".js"))]
        texts.append(SC.schema_json())
        for t in texts:
            self.assertIsNone(re.search(r"mimic|SO-X", t, re.I))
            # the lead (2026-11-23): no note that Soma's souls are taken after the SA-X ("this spoils the surprise")
            self.assertIsNone(re.search(r"Soma after the SA-X|cannot use his red, blue and yellow", t, re.I))
        self.assertIn("Made with coding assistance from Claude Opus 5.5, and human tested.", read("web", "about.html"))



class ReleaseRule(unittest.TestCase):
    """A version folder may be rebuilt when its pack is byte-identical (the data version, the code bundle, the packed
    Python py/aof-py.zip) and only the page's own files differ; anything else is refused (tools/web_release.py
    pack_differs; the coordinating session, R2 batch 12)."""

    def setUp(self):
        import web_release as WR
        self.WR = WR
        self.prev = {"dataVersion": "7139e93512246d36", "bundle_sha256": "b" * 64,
                     "files": {"py/aof-py.zip": "p" * 64, "sw.js": "1" * 64, "index.html": "2" * 64}}

    def doc(self, **kw):
        d = json.loads(json.dumps(self.prev))
        for k, v in kw.items():
            if k in ("sw.js", "index.html", "py/aof-py.zip"):
                d["files"][k] = v
            else:
                d[k] = v
        return d

    def test_page_files_only(self):
        self.assertEqual(self.WR.pack_differs(self.prev, self.doc(**{"sw.js": "3" * 64, "index.html": "4" * 64})), [])

    def test_pack_refused(self):
        self.assertEqual(self.WR.pack_differs(self.prev, self.doc(dataVersion="0" * 16)), ["dataVersion"])
        self.assertEqual(self.WR.pack_differs(self.prev, self.doc(bundle_sha256="c" * 64)), ["bundle_sha256"])
        self.assertEqual(self.WR.pack_differs(self.prev, self.doc(**{"py/aof-py.zip": "q" * 64})), ["py/aof-py.zip"])


if __name__ == "__main__":
    unittest.main()
