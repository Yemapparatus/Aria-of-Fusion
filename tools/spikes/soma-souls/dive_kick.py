#!/usr/bin/env python3
"""soma-souls spike (research only, lane O2 of round 4): Aria's dive kick (Kicker Skeleton, ability soul 3) and its
rebound off an enemy, for the station (docs/design/m8-soma-souls.md 10). The soma-combat lab's image: New as Soma,
ability soul 3 owned (abilitySoulInventory, nibble 3) and switched on (0x13396 bit 3) in his player block, a hand-over
to a castle room, then a key plan; per frame his entity: state +0x0A, flags +0x10, place, velocity, accelerations,
animation, +0x70, his hit box (Aria's table 0x03001A58 + 8 x +0x73) and HP, and each other entity's place relative to
him and its +0x12 (enemies: HP in Aria's entity, read). Writes build/soma-combat/dive-<tag>/dive.json.

    python3 tools/spikes/soma-souls/dive_kick.py TAG --plan "RIGHT:300,RIGHT+A:8,RIGHT:4,RIGHT+DOWN+A:1,RIGHT:60"
                                                [--arrival 0x8002] [--off] [--log-from N]
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

HITBOXES = 0x03001A58
ABIL_INV, ABIL_ON = L.ARIA_PLAYER + 0x136, L.ARIA_PLAYER + 0x13A


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--arrival", type=lambda s: int(s, 0), default=0x8002)
    ap.add_argument("--off", action="store_true", help="owned but switched off")
    ap.add_argument("--log-from", type=int, default=0)
    ap.add_argument("--shots", default="")
    ap.add_argument("--also", default="", help="more ability souls owned and on (e.g. 2 for Malphas)")
    a = ap.parse_args()
    lab = L.Lab("dive-" + a.tag, None, variant="lab-spear")
    t = lab.t
    shots = {int(x) for x in a.shots.split(",") if x}
    out = {"plan": a.plan, "off": a.off, "rows": []}
    try:
        lab.new_soma()
        lab.aria_goto(a.arrival)
        t.write(ABIL_INV + 1, 8, t.read(ABIL_INV + 1, 8) | 0x10)          # soul 3: the high nibble of byte 1
        if not a.off:
            t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | 0x08)
        for n in [int(x) for x in a.also.split(",") if x]:
            t.write(ABIL_INV + n // 2, 8, t.read(ABIL_INV + n // 2, 8) | (1 << (4 * (n & 1))))
            t.write(ABIL_ON, 8, t.read(ABIL_ON, 8) | (1 << n))
        t.run(3)
        f = 0
        for step in a.plan.split(","):
            k, n = step.split(":")
            t.keys(k if k != "none" else None)
            for _ in range(int(n)):
                t.run(1)
                if f >= a.log_from:
                    e = bytes(t.mem(L.ENT, 0x84))
                    r = lab.aria_row()
                    hb = t.mem(HITBOXES + 8 * e[0x73], 8) if e[0x73] != 0xFF else b""
                    r.pop("e")
                    r.update(f=f, keys=k, flags="%08X" % int.from_bytes(e[0x10:0x14], "little"),
                             ax=int.from_bytes(e[0x50:0x54], "little", signed=True) / 65536.0,
                             ay=int.from_bytes(e[0x54:0x58], "little", signed=True) / 65536.0,
                             e70=e[0x70:0x80].hex(), slot73=e[0x73],
                             box=[int.from_bytes(hb[j:j + 1], "little", signed=(j < 2)) for j in range(4)] if hb else None,
                             others=[])
                    for i in range(1, 40):
                        b = bytes(t.mem(L.ENT + i * 0x84, 0x84))
                        if not int.from_bytes(b[0:4], "little"):
                            continue
                        x = int.from_bytes(b[0x40:0x44], "little", signed=True) / 65536.0
                        y = int.from_bytes(b[0x44:0x48], "little", signed=True) / 65536.0
                        if abs(x - r["x"]) < 64 and abs(y - r["y"]) < 64:
                            r["others"].append((i, "%08X" % int.from_bytes(b[0:4], "little"), round(x - r["x"], 2),
                                                round(y - r["y"], 2), int.from_bytes(b[0x12:0x14], "little",
                                                                                     signed=True), b[0x0A]))
                    r.pop("ents", None)
                    out["rows"].append(r)
                if f in shots:
                    t.shot(os.path.join(lab.out, "dive-%03d.png" % f))
                f += 1
        t.keys("none")
    finally:
        lab.close()
    lab.save("dive.json", out)


if __name__ == "__main__":
    main()
