"""Unit tests for lane D's seed table `drops` (tools/rando/patch/drops.py; docs/design/m14-drops.md). No ROMs needed."""
import json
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
    """layout.json's seed section moved to 0x083F0000 in a 4 MiB image, as test_patch.small_layout() moves it (the
    integration, R2 batch 1: write_all runs every writer of TABLES, so the layout must hold every writer's tables)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "layout.json"),
              encoding="utf-8") as f:
        seed = json.load(f)["seed"]
    move = lambda v: "0x%08X" % (int(v, 16) - 0x097E0000 + 0x083F0000)  # noqa: E731
    for kind in ("ranges", "tables"):
        for t in seed[kind]:
            t["start"], t["end"] = move(t["start"]), move(t["end"])
    return {"image": {"base": "0x08000000", "size": "0x%X" % SIZE, "fill": "0xFF"},
            "regions": [{"name": "rest", "start": "0x08000000", "end": "0x083F0000"},
                        {"name": "seed", "start": "0x083F0000", "end": "0x08400000"}],
            "seed": seed}


def drop(enemy, item):
    return {"id": "aria.drop.0x%02X" % enemy, "world": "aria", "ref": {"engine": "aria", "enemy": "0x%02X" % enemy},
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


class EntriesTest(unittest.TestCase):
    def test_kinds(self):
        e = D.entries(spec([
            drop(0x00, {"hero": "soma", "kind": "red soul", "name": "Ghost", "id": "aria.50a"}),
            drop(0x01, {"hero": "soma", "kind": "item", "name": "Mind Up", "id": "aria.205"}),
            drop(0x02, {"hero": "soma", "kind": "weapon", "name": "Excalibur", "id": "aria.324"}),
            drop(0x03, {"hero": "soma", "kind": "armor", "name": "Black Cloak", "id": "aria.41b"}),
            drop(0x04, {"hero": "samus", "kind": "tank", "name": "Missile Tank", "mars": "MISSILE_TANK"}),
            drop(0x6B, {"hero": "soma", "kind": "blue soul", "name": "Death", "id": "aria.618"}),
            {"id": "aria.loc.item_00", "ref": {"engine": "aria"}, "item": GK}]))
        self.assertEqual(e, {0x00: (D.K_SOUL, 0, 0x0A), 0x01: (D.K_ITEM, 0, 1 + 5), 0x02: (D.K_ITEM, 0, 33 + 0x24),
                             0x03: (D.K_ITEM, 0, 92 + 0x1B), 0x04: (D.K_SAMUS, 24, 0x04),
                             0x6B: (D.K_SOUL, 1, 0x18)})

    def test_refused(self):
        for item in (LEVEL0, {"hero": "soma", "kind": "special", "name": "Charged Swing", "id": "aria.charged_swing"},
                     {"hero": "soma", "kind": "red soul", "name": "x", "id": "aria.605"},
                     {"hero": "samus", "kind": "ability", "name": "Grapple"}):
            with self.assertRaises(P.PatchError):
                D.entries(spec([drop(0x10, item)]))
        with self.assertRaises(P.PatchError):
            D.entries(spec([drop(0x10, GK), drop(0x10, GK)]))

    def test_seed_1(self):
        """The generator's seed 1: 110 drops, each one of the four kinds the code reads."""
        import rando.gen.core as core
        import rando.gen.data as gdata
        e = D.entries(core.generate({}, 1, gdata.load_dir()).spec)
        self.assertEqual(len(e), 110)
        self.assertTrue(all(k in (D.K_SOUL, D.K_ITEM, D.K_SAMUS) for k, _, _ in e.values()))
        self.assertTrue(all(b == en for en, (k, _, b) in e.items() if k == D.K_SAMUS))   # the once index: the enemy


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
        self.assertEqual((w[0x58 + 0x24], w[0xC0]), (1, 0x11))   # red soul 2 (index 1): the high nibble, beside the
        # opening's soul 0 in the low one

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
        self.assertEqual((t[0], t[1], struct.unpack_from("<H", t, 2)[0]), (1, 0, 113))
        self.assertEqual(D.decode(t)["entries"][0], (0, 0, 0))

    def test_seed(self):
        img = image()
        P.write_all(img, P.make_spec(spec([drop(0x05, {"hero": "samus", "name": "Energy Tank"})]),
                                     {"one_pool": True}), layout())
        t = self.table(img)
        d = D.decode(t)
        self.assertEqual(d["have"], D.HAVE_DROPS | D.HAVE_SAMUS_REC | D.HAVE_SOMA_REC)
        self.assertEqual(d["entries"][5], (D.K_SAMUS, 25, 5))
        self.assertEqual(d["entries"][6], (0, 0, 0))
        self.assertEqual(t[D.SOMA_REC_AT:D.SOMA_REC_AT + D.SOMA_REC_SIZE], D.soma_record(spec()))
        self.assertEqual(t[D.SAMUS_REC_AT:D.SAMUS_REC_AT + D.SAMUS_REC_SIZE], D.samus_record(image(), layout()))

    def test_fields(self):
        d = P.defines(layout())
        self.assertEqual(d["AOF_SEED_DROPS_ENTRIES"], 0x083F8000 + D.ENTRIES_AT)
        self.assertEqual(d["AOF_SEED_DROPS_HAVE"], 0x083F8001)
        self.assertEqual((d["AOF_SEED_DROPS_HAVE_DROPS"], d["AOF_SEED_DROPS_ENEMIES"]), (1, 113))


if __name__ == "__main__":
    unittest.main()
