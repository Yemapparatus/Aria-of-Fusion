#!/usr/bin/env python3
"""samus-castle spike: what OAM priority Aria gives Soma's WEAPON (and the effects around it) against his body, in the
rooms whose foreground hides her shots (00-04, 03-23) and two others (00-00, 03-20). The railing fault
(m3-heroes.md 5, item 4): her placement gives every entry of hers his body's priority; this measures what his weapon
gets, so her shots, bombs and effects can be given that instead.

Soma arrives cold in each room, stands, then attacks (B) every 20 frames for 120 frames. Every frame the OAM is read:
his body is the entries on tiles >= 0x380 with bit 4 (slot F, samus.c soma_entry); everything else that appears only
while he attacks, against a frame of standing, is his weapon or its effects.
    python3 tools/spikes/samus-castle/weapon_prio.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib as L  # noqa: E402

ROOMS = (("00-04", "aria:bound-00-04-left"), ("03-23", "aria:dance-hall-03-23"),
         ("00-00", "aria:castle-corridor-00-00"), ("03-20", "aria:dance-hall-03-20"))
BGCNT = 0x04000008


def body(e):
    return e["tile"] >= 0x380 and e["tile"] & 0x10


def main():
    for name, arr in ROOMS:
        img, _ = L.build("wprio-" + name, "soma", arrival=arr)
        s = L.Sess(img, os.path.join(L.OUT, "weapon-prio"), name, timeout=55)
        t = s.t
        try:
            L.wait_play(t, False)
            t.run(30)
            still = {(e["tile"], e["pal"]) for e in L.oam(t)}
            bg = [t.read(BGCNT + 2 * k, 16) & 3 for k in range(4)]
            bodyp, weap = set(), {}
            for f in range(120):
                if f % 20 == 0:
                    t.keys("B")
                elif f % 20 == 3:
                    t.keys("none")
                t.run(1)
                for e in L.oam(t):
                    if body(e):
                        bodyp.add(e["prio"])
                    elif (e["tile"], e["pal"]) not in still:
                        k = (e["tile"] & 0x3F0, e["pal"])
                        weap.setdefault(k, set()).add(e["prio"])
            print("%s: BG priorities %r; body priority %r; new entries while attacking (tile block, palette): "
                  "priorities %r" % (name, bg, sorted(bodyp),
                                     {("0x%03X" % k[0], k[1]): sorted(v) for k, v in sorted(weap.items())}))
        finally:
            t.close()


if __name__ == "__main__":
    main()
