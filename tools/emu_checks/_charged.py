"""His charged swing for the checks' bots (lane C, docs/design/m13-charged-swing.md; not a check itself).

Since 2026-11-21 (the lead: "No heavy weapon weakness rule for charge beam. Only the charged shot should act as charge
damage for charge weak enemies"; "Yes, charged swing only" for Mega-X and the SA-X's monster) a charge-weak sprite
(Mega-X and its shields, most bosses, Space Pirates, the stabilizers' parasites, the SA-X's monster) takes only his
charged swing, so a bot that fought one with a heavy weapon's swings now charges.

charged(t): while it is on, his record holds the charged swing (src/soma/charge.c, status byte +8 bit 0, as the
Charge Core-X gives it) and every key the bot sends goes through a filter: B is held on every frame, and on a frame
the bot asks for B (a swing) with his charge full (struct Chg +0 at 64 or more, Fusion's) B is let go for that frame,
so the swing starts then, charged. A frame that asks for B while the charge is filling holds it. Nothing else of the
bot's keys changes. UP+B is no throw inside it (B is never pressed afresh): spear phases stay outside it.
"""
CH = 0x03006E60                         # charge.c struct Chg: +0 the count, +2 the charged swing runs, +6 swings
REC_CHG = 0x0203E800 + 0x10 + 0x190 + 8     # his record's status byte +8: bit 0 the charged swing (charge.c R_CHG)
FULL = 64                               # mf CHARGE_BEAM_THRESHOLD (measured on Samus, soma-charge's session Y)
LEAD_MULT = 3                           # the lead, 2026-11-20: "Let's go with 3x on all" (Fusion's own, measured: 5)


class charged:
    def __init__(self, t):
        self.t = t
        self.lets = 0

    def __enter__(self):
        t = self.t
        self.orig = t.keys
        t.write(REC_CHG, 8, t.read(REC_CHG, 8) | 1)

        def keys(k):
            parts = [] if k in ("none", "") else [p for p in k.split("+") if p]
            want = "B" in parts
            parts = [p for p in parts if p != "B"]
            if want and t.read(CH, 8) >= FULL:
                self.lets += 1
            else:
                parts.append("B")
            self.orig("+".join(parts) if parts else "none")
        t.keys = keys
        return self

    def __exit__(self, *a):
        self.t.keys = self.orig
        self.orig("none")
        return False


def charged_swings(t):
    """charge.c's count of charged swings started (struct Chg +6, mod 256)."""
    return t.read(CH + 6, 8)
