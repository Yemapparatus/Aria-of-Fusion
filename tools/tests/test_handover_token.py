"""The checks' reading of the pending-arrival token (tools/emu_checks/_common.py handover_row; used by x_crossings and
aria_bounds). The kernel stores the token a byte at a time, so a frame can end with the id in place and the check byte
not yet (measured 2026-11-26 in x-tubes-samus-mars-demo: 0x801400, then 0x8014CE). Such a word is recorded and never
taken as the hand-over: the complete word must follow, so a wrong check byte still fails. No ROM needed (the token's
salt is read from layout.json)."""
import os
import sys
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402

ARRIVAL = 0x8014


def word(arrival, check):
    return check | (arrival & 0xFF) << 8 | (arrival >> 8) << 16


class HandoverRowTest(unittest.TestCase):
    def setUp(self):
        self.good = C.token_check(ARRIVAL)
        self.full = word(ARRIVAL, self.good)

    def test_complete_word(self):
        self.assertEqual(C.handover_row([0, 0, self.full], ARRIVAL), (2, []))

    def test_mid_store_then_complete(self):
        """The race of 2026-11-26: the id without the check byte, the complete word a frame later."""
        i, mid = C.handover_row([0, word(ARRIVAL, 0), self.full, self.full], ARRIVAL)
        self.assertEqual(i, 2)
        self.assertEqual(mid, ["0x%06X" % word(ARRIVAL, 0)])

    def test_wrong_check_byte_fails(self):
        """The negative case: the id in place with a wrong check byte, and never the right one: no hand-over."""
        bad = (self.good + 1) & 0xFF
        i, mid = C.handover_row([0, word(ARRIVAL, 0), word(ARRIVAL, bad), word(ARRIVAL, bad)], ARRIVAL)
        self.assertIsNone(i)
        self.assertEqual(len(mid), 3)

    def test_mid_store_alone_fails(self):
        self.assertIsNone(C.handover_row([0, word(ARRIVAL, 0)], ARRIVAL)[0])

    def test_other_arrival(self):
        other = 0x8015
        self.assertEqual(C.handover_row([word(other, C.token_check(other))], ARRIVAL), (None, []))

    def test_start(self):
        self.assertEqual(C.handover_row([self.full, 0, self.full], ARRIVAL, start=1), (2, []))


if __name__ == "__main__":
    unittest.main()
