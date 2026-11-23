"""Unit tests for lane D's seed table `drops` (tools/rando/patch/drops.py; docs/design/m14-drops.md). No ROMs needed."""
import os
import struct
import sys
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, TOOLS)
from rando import patch as P  # noqa: E402
from rando.patch import drops as D  # noqa: E402

BASE = 0x08000000
SIZE = 0x400000                         # 4 MiB: MARS's StartingItems (0x0828D2AC) is inside


def layout():
    """layout.json's seed section moved into a 4 MiB image at 0x083F0000 (so MARS's StartingItems, 0x0828D2AC, is
    inside; the drops table at 0x083F8000), following the real tables as test_patch.py's small_layout does."""
    import json
    import layout as LY
    with open(LY.MANIFEST, encoding="utf-8") as f:
        seed = json.load(f)["seed"]
    move = lambda v: "0x%08X" % (int(v, 16) - 0x097E0000 + 0x083F0000)  # noqa: E731
    for kind in ("ranges", "tables"):
        for t in seed[kind]:
            t["start"], t["end"] = move(t["start"]), move(t["end"])
    return {"image": {"base": "0x08000000", "size": "0x%X" % SIZE, "fill": "0xFF"},
            "regions": [{"name": "rest", "start": "0x08000000", "end": "0x083F0000"},
                        {"name": "seed", "start": "0x083F0000", "end": "0x08400000"}],
            "seed": seed}


def drop(enemy, item, slot="soul"):
    """A drop location as lane L names it: the soul drop, or item slot 1 or 2."""
    lid = "aria.drop.0x%02X" % enemy + ("" if slot == "soul" else ".item%d" % slot)
    return {"id": lid, "world": "aria", "ref": {"engine": "aria", "enemy": "0x%02X" % enemy, "slot": slot},
            "item": item}


GK = {"hero": "soma", "kind": "ability soul", "name": "Grave Keeper", "id": "aria.801"}
KICKER = {"hero": "soma", "kind": "ability soul", "name": "Kicker Skeleton", "id": "aria.804"}
LEVEL0 = {"hero": "world", "kind": "keycard", "name": "Level 0", "id": "fusion.L0Locks", "mars": "LEVEL_0"}


def spec(locations=(), soma=(GK,), samus=()):
    s = {"format": "aof-seedspec", "version": 1, "seed": 1, "seed_code": "", "data_version": "", "swap_rule": 1,
         "locations": list(locations),
         "starts": {"samus": {"items": [LEVEL0] + list(samus)}, "soma": {"items": [LEVEL0] + list(soma)}}}
    return s


def image(starting=(99, 99, 0, 0, 0, 0, 0, 0, 0, 1, 0x7F)):
    img = bytearray(b"\xff" * SIZE)
    if starting:
        o = D.MARS_STARTING_ITEMS - BASE
        img[o:o + 15] = struct.pack("<HHHHBBBBBBB", *starting)
    return img


MISSILE_TANK = {"hero": "samus", "kind": "tank", "name": "Missile Tank", "mars": "MISSILE_TANK"}
EXCALIBUR = {"hero": "soma", "kind": "weapon", "name": "Excalibur", "id": "aria.324"}
OWN = {"hero": "soma", "kind": "own drop", "name": "Its own drop", "id": "aria.own_drop"}
NOTHING = {"hero": "soma", "kind": "nothing", "name": "Nothing", "id": "aria.no_soul"}


class EntriesTest(unittest.TestCase):
    def test_kinds(self):
        """Souls at soul drops; Aria items, Samus items and the enemy's own at item slots; nothing at a soul drop."""
        e = D.entries(spec([
            drop(0x00, {"hero": "soma", "kind": "red soul", "name": "Ghost", "id": "aria.50a"}),
            drop(0x01, {"hero": "soma", "kind": "item", "name": "Mind Up", "id": "aria.205"}, 1),
            drop(0x02, EXCALIBUR, 2),
            drop(0x03, {"hero": "soma", "kind": "armor", "name": "Black Cloak", "id": "aria.41b"}, 1),
            drop(0x04, MISSILE_TANK, 1),
            drop(0x04, OWN, 2),
            drop(0x05, NOTHING),
            drop(0x6B, {"hero": "soma", "kind": "blue soul", "name": "Death", "id": "aria.618"}),
            {"id": "aria.loc.item_00", "ref": {"engine": "aria"}, "item": GK}]))
        self.assertEqual(e, {(0x00, 0): (D.K_SOUL, 0, 0x0A), (0x01, 1): (D.K_ITEM, 0, 1 + 5),
                             (0x02, 2): (D.K_ITEM, 0, 33 + 0x24), (0x03, 1): (D.K_ITEM, 0, 92 + 0x1B),
                             (0x04, 1): (D.K_SAMUS, 24, 2 * 0x04), (0x04, 2): (D.K_OWN, 0, 0),
                             (0x05, 0): (D.K_NONE, 0, 0), (0x6B, 0): (D.K_SOUL, 1, 0x18)})

    def test_once_index(self):
        """A Samus item's bit: 2 x enemy + the slot - 1, inside the 512 bits of the drops row."""
        e = D.entries(spec([drop(0x70, MISSILE_TANK, 1), drop(0x70, MISSILE_TANK, 2)]))
        self.assertEqual((e[(0x70, 1)][2], e[(0x70, 2)][2]), (0xE0, 0xE1))
        self.assertLess(D.once_index(D.ENEMIES - 1, 2), 512)

    def test_refused(self):
        """The lead (2026-11-22): a soul drop holds only a soul; an item slot never a soul."""
        for item in (LEVEL0, {"hero": "soma", "kind": "special", "name": "Charged Swing", "id": "aria.charged_swing"},
                     {"hero": "soma", "kind": "red soul", "name": "x", "id": "aria.605"},
                     {"hero": "samus", "kind": "ability", "name": "Grapple"}):
            for slot in ("soul", 1):
                with self.assertRaises(P.PatchError):
                    D.entries(spec([drop(0x10, item, slot)]))
        for item in (EXCALIBUR, MISSILE_TANK, OWN):                  # not at a soul drop
            with self.assertRaises(P.PatchError):
                D.entries(spec([drop(0x10, item)]))
        for item in (GK, NOTHING):                                   # not at an item slot
            with self.assertRaises(P.PatchError):
                D.entries(spec([drop(0x10, item, 2)]))
        with self.assertRaises(P.PatchError):
            D.entries(spec([drop(0x10, GK), drop(0x10, GK)]))

    def test_seed_1(self):
        """The generator's seed 1: 110 soul drops and 96 item slots, each of a kind its slot takes."""
        import rando.gen.core as core
        import rando.gen.data as gdata
        e = D.entries(core.generate({}, 1, gdata.load_dir()).spec)
        self.assertEqual(len([k for k in e if k[1] == 0]), 110)
        self.assertEqual(len([k for k in e if k[1] != 0]), 96)
        self.assertTrue(all(k in (D.K_SOUL, D.K_NONE) for (_, sl), (k, _, _) in e.items() if sl == 0))
        self.assertTrue(all(k in (D.K_ITEM, D.K_SAMUS, D.K_OWN) for (_, sl), (k, _, _) in e.items() if sl != 0))
        self.assertTrue(any(k == D.K_SAMUS for k, _, _ in e.values()))
        self.assertTrue(all(b == D.once_index(en, sl) for (en, sl), (k, _, b) in e.items() if k == D.K_SAMUS))


class RecordsTest(unittest.TestCase):
    def test_crc(self):
        self.assertEqual(D.crc16(b"123456789"), 0x29B1)              # CRC-16/CCITT-FALSE's check value

    def test_soma(self):
        r = D.soma_record(spec(soma=(GK, KICKER)))
        self.assertEqual(len(r), 0x1B0)
        self.assertEqual(r[:4], bytes([2, 1, 0xA0, 0x01]))
        self.assertEqual(struct.unpack_from("<H", r, 4)[0], D.crc16(r[0x10:]))
        b = r[0x10:0x1A0]
        self.assertEqual((b[0x1D], struct.unpack_from("<4H", b, 0x1E)), (1, (320, 80, 320, 80)))
        self.assertEqual((b[0x136], b[0x137], b[0x13A]), (0x01, 0x10, 0x09))   # the start writes, as measured
        self.assertEqual(b[0x174:0x18C], b"\xff" * 24)
        self.assertEqual(r[0x1A0:], bytes(0x10))
        w = bytearray(D.soma_block([{"hero": "soma", "kind": "weapon", "name": "x", "id": "aria.324"},
                                    {"hero": "soma", "kind": "red soul", "name": "y", "id": "aria.502"}]))
        self.assertEqual((w[0x58 + 0x24], w[0xC0]), (1, 0x10))   # red soul 2 (index 1): the high nibble; soul 0's
        # low one empty (lane PB: no opening soul)

    def test_soma_no_red_soul_from_new(self):
        # lane PB (the lead, 2026-11-22: "Soma shouldn't have a starting red soul anymore"; m15-playtest-station.md 2):
        # his first record owns no red soul and wears none (the opening's soul 0 at +0xC0, worn at +0x0D, is gone)
        b = D.soma_record(spec(soma=(GK, KICKER)))[0x10:0x1A0]
        self.assertEqual(b[0x0D], 0)
        self.assertEqual(b[0xC0:0xC0 + 28], bytes(28))           # Aria's 56 red souls, a nibble each

    def test_samus(self):
        r = D.samus_record(image(), layout())
        self.assertEqual(r[:4], bytes([1, 1, 0x20, 0]))
        self.assertEqual(struct.unpack_from("<H", r, 4)[0], D.crc16(r[0x10:]))
        self.assertEqual(r[0x10:0x20], bytes([99, 0, 99, 0]) + bytes(12))
        r = D.samus_record(image((150, 199, 20, 0, 4, 4, 1, 2, 3, 0, 0)), layout())
        self.assertEqual(struct.unpack_from("<4H", r, 0x10), (150, 199, 20, 20))
        self.assertEqual((r[0x18], r[0x19], r[0x1A], r[0x1B], r[0x1C], r[0x20], r[0x21], r[0x22]),
                         (4, 4, 1, 2, 3, 1, 2, 3))
        self.assertIsNone(D.samus_record(image(None), layout()))     # the fill: no MARS base


class WriteTest(unittest.TestCase):
    def table(self, img):
        a, b = P.table(layout(), "drops")
        return img[a - BASE:b - BASE]

    def test_only_one_pool(self):
        img = image()
        P.write_all(img, P.make_spec(spec([drop(0, GK)]), {"one_pool": False}), layout())
        self.assertEqual(self.table(img), b"\xff" * 0x2000)

    def test_no_seed(self):
        img = image()
        P.write_all(img, P.make_spec(None, {"one_pool": True}), layout())
        t = self.table(img)
        self.assertEqual((t[0], t[1], struct.unpack_from("<H", t, 2)[0]), (2, 0, 113))
        self.assertEqual(D.decode(t)["entries"][(0, 0)], (0, 0, 0))

    def test_seed(self):
        img = image()
        P.write_all(img, P.make_spec(spec([drop(0x05, {"hero": "samus", "name": "Energy Tank"}, 2),
                                           drop(0x05, NOTHING)]), {"one_pool": True}), layout())
        t = self.table(img)
        d = D.decode(t)
        self.assertEqual(d["have"], D.HAVE_DROPS | D.HAVE_SAMUS_REC | D.HAVE_SOMA_REC)
        self.assertEqual(d["entries"][(5, 2)], (D.K_SAMUS, 25, 2 * 5 + 1))
        self.assertEqual(d["entries"][(5, 0)], (D.K_NONE, 0, 0))
        self.assertEqual(d["entries"][(5, 1)], (0, 0, 0))
        self.assertEqual(d["entries"][(6, 0)], (0, 0, 0))
        self.assertEqual(t[D.ENTRIES_AT + 4 * (3 * 5 + 2)], D.K_SAMUS)     # 12 bytes an enemy, 4 a slot
        self.assertEqual(t[D.SOMA_REC_AT:D.SOMA_REC_AT + D.SOMA_REC_SIZE], D.soma_record(spec()))
        self.assertEqual(t[D.SAMUS_REC_AT:D.SAMUS_REC_AT + D.SAMUS_REC_SIZE], D.samus_record(image(), layout()))

    def test_fields(self):
        d = P.defines(layout())
        self.assertEqual(d["AOF_SEED_DROPS_ENTRIES"], 0x083F8000 + D.ENTRIES_AT)
        self.assertEqual(d["AOF_SEED_DROPS_HAVE"], 0x083F8001)
        self.assertEqual((d["AOF_SEED_DROPS_HAVE_DROPS"], d["AOF_SEED_DROPS_ENEMIES"]), (1, 113))
        self.assertEqual(d["AOF_SEED_DROPS_VERSION"], 2)


if __name__ == "__main__":
    unittest.main()
