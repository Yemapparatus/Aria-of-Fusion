"""The Soma mode's Power Bomb gate in the logic's records (no ROMs needed): the lead, 2026-11-19 (00-lead-directives.md,
"round 4's lane questions": Bomber Armor's blast breaks "any power bomb blocks on screen. Logic change included."),
docs/design/m8-soma-souls.md 7.10. The gate table (m8-soma-mode.md section 4), the requirement words
(port-hero-gates.md section 4, `pbomb_block`), the boundary facts' word for Power Bombs
(tools/spikes/bounds-facts/make_facts.py SOMA_OF) and every Soma need in crossings/boundary-facts.json that names it
must all count Bomber Armor besides Mandragora.

The mutation SOMA_GATES_MUTATE=nobomber reads the records with Bomber Armor's name taken out (as they were before):
the tests must fail then.
"""
import json
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOULS = ("Mandragora", "Bomber Armor")


def read(rel):
    text = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    if os.environ.get("SOMA_GATES_MUTATE") == "nobomber":
        text = text.replace("Bomber Armor", "")
    return text


class TestSomaPowerBombGate(unittest.TestCase):
    def test_gate_table(self):
        sec = read("docs/design/m8-soma-mode.md").split("## 4. The gates", 1)[1].split("\n## ", 1)[0]
        rows = [r for r in sec.splitlines() if r.startswith("| Power Bomb blocks")]
        names = " ".join(r.split("|")[3] for r in rows)
        for soul in SOULS:
            self.assertIn(soul, names, "the gate table's Power Bomb rows do not name %s" % soul)

    def test_requirement_words(self):
        row = [r for r in read("docs/design/port-hero-gates.md").splitlines() if r.startswith("| `pbomb_block`")]
        self.assertEqual(len(row), 1)
        for soul in SOULS:
            self.assertIn(soul, row[0].split("|")[3], "pbomb_block's Soma column does not name %s" % soul)

    def test_facts_word(self):
        m = re.search(r'"pbombs":\s*"([^"]*)"', read("tools/spikes/bounds-facts/make_facts.py"))
        self.assertTrue(m)
        for soul in SOULS:
            self.assertIn(soul, m.group(1), "the facts' Power Bomb word does not name %s" % soul)

    def test_facts_rows(self):
        doc = json.loads(read("crossings/boundary-facts.json"))

        def words(needs):
            if isinstance(needs, list):
                for n in needs:
                    yield from words(n)
            elif isinstance(needs, str):
                yield needs
        for name, end in doc["ends"].items():
            for way in ("arrive", "leave"):
                for w in words(end.get("soma", {}).get(way, {}).get("needs", [])):
                    if "power-bomb" in w:
                        for soul in SOULS:
                            self.assertIn(soul, w, "%s %s: %r does not name %s" % (name, way, w, soul))


if __name__ == "__main__":
    unittest.main()
