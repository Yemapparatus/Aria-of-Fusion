"""Lane R, round 5 (docs/design/m11-soma-elements.md): what can be checked of the station's element table without an
emulator. The table's effect on hits is the soma-elements checks' (tools/emu_checks/soma_elements.py)."""
import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ELEMENTS = os.path.join(ROOT, "src", "soma", "elements.c")
# the logic's records: the reachability logic, the placement, the gate facts and their generator
LOGIC = [os.path.join(ROOT, "tools", "soma_logic.py"), os.path.join(ROOT, "tools", "soma_pickups.py"),
         os.path.join(ROOT, "tools", "spikes", "bounds-facts", "make_facts.py"),
         os.path.join(ROOT, "crossings", "boundary-facts.json")]


def rows():
    src = open(ELEMENTS, encoding="utf-8").read()
    body = re.search(r"static const struct Row ROWS\[\] = \{(.*?)\n\};", src, re.S).group(1)
    return [tuple(x.strip() for x in m.groups())
            for m in re.finditer(r"\{(0x[0-9A-F]+), (\w+), (\d), 0, ([^,]+), ([^}]+)\}", body)]


class SomaElements(unittest.TestCase):
    def test_milican_not_in_the_logic(self):
        """The lead, 2026-11-19: Milican's Sword freezes as the Ice Missile does, but "We'll leave it out of the
        logic though because it can be tough to aim"."""
        for path in LOGIC:
            if os.path.exists(path):
                self.assertNotIn("milican", open(path, encoding="utf-8").read().lower(), path)

    def test_every_listed_boss_has_its_row(self):
        """Each boss the lead lists with its own rule has a row that replaces the area's (set 1) wherever it is."""
        want = {"0x3A", "0x62", "0x55", "0x51", "0x54", "0xCE", "0xCB", "0xC0", "0xC1", "0xC3"}
        got = {r[0] for r in rows() if r[1] == "ANY" and r[2] == "1"}
        self.assertTrue(want <= got, want - got)

    def test_same_as_sector_bosses_have_no_row(self):
        """Zazabi, Serris and Mega Core (the Varia Core-X) take their sector's rule: no row names them."""
        ids = {r[0] for r in rows()}
        self.assertFalse({"0x4B", "0xA6", "0x46"} & ids)

    def test_classes_everywhere(self):
        """The lead, 2026-11-19 (answering lane R): Space Pirates "Dark and Holy everywhere", zombies "Sword and Holy"
        wherever they are: their rows replace the area's rule in every area (CLASS_AREA is ANY unless the checks'
        breakage SOMA_EL_MUT_CLASS_MAIN_DECK is defined)."""
        src = open(ELEMENTS, encoding="utf-8").read()
        self.assertRegex(src, r"#ifndef SOMA_EL_MUT_CLASS_MAIN_DECK\n#define CLASS_AREA ANY\n")
        cls = {r[0]: r for r in rows() if r[1] == "CLASS_AREA"}
        self.assertEqual(set(cls), {"0x37", "0x14", "0x73", "0xA2", "0xB3", "0xB4", "0xC8"})
        self.assertTrue(all(r[2] == "1" for r in cls.values()))

    def test_curse_rows_add(self):
        """Curse is added to Space Pirates and Kihunters wherever they are, never put in place of their rule."""
        curse = [r for r in rows() if "EL_CURSE" in r[3]]
        self.assertEqual({r[0] for r in curse}, {"0x14", "0x73", "0xA2", "0xB3", "0xB4", "0xC8", "0x5B", "0x5C", "0x5D"})
        self.assertTrue(all(r[1] == "ANY" and r[2] == "0" for r in curse))


if __name__ == "__main__":
    unittest.main()
