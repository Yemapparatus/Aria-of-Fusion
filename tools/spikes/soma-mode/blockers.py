#!/usr/bin/env python3
"""soma-mode spike (research only): the walk's blockers 3 and 4 of m8-soma-pickups.md 13.3 against the present figures
(docs/design/m8-soma-engine-r3.md 9). The image of soma-exp (hero units, hero-probe): New as Soma, his record from
Aria's own player block, a hand-over to Sector 1's tube room; then for each target (TARGETS, default the Missile Geron
0x43 and the stabilizer's parasite 0x2B) the sprite is put on the floor DIST blocks in front of him (kept there, its
touch kept off him) and the Winged Skeleton's spear thrown (UP+B) every 40 frames until it is gone or THROWS throws;
then the same with swings (B) of his record's weapon (WEAPON, Aria's index; default the Knife). Per throw or swing: the
sprite's health, his MP, the station's damage counters. Writes build/soma-mode/blockers/blockers.json.

    python3 tools/spikes/soma-mode/blockers.py
    TARGETS=0x2B WEAPON=34 python3 tools/spikes/soma-mode/blockers.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import Play, SPRITES, SOMA_HP, SOMA_MP, F_X, F_Y  # noqa: E402
from emu_checks.soma_exp import C_spawn, TUBE_ROOM  # noqa: E402

OUT = os.path.join(ROOT, "build", "soma-mode", "blockers")
C_SOUL_DEALT = 0x0300620E           # combat.c struct Cmb +0xE: Fusion damage dealt by souls
W_DEALT = 0x03006066                # soma.c WeapState +0x26: Fusion damage dealt by swings


def main():
    os.makedirs(OUT, exist_ok=True)
    C.set_out(os.path.join(ROOT, "build", "soma-mode"))
    targets = [int(v, 0) for v in os.environ.get("TARGETS", "0x43,0x2B").split(",")]
    dist = int(os.environ.get("DIST", "3"))
    throws = int(os.environ.get("THROWS", "8"))
    weapon = int(os.environ.get("WEAPON", "0"), 0)
    img, _ = C.build_variant("soma-blockers", units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe")
    p = Play(img, OUT, "tmp")
    t = p.t
    res = {"dist": dist, "weapon": weapon, "targets": {}}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0C] = weapon
        block[0x58 + weapon] = 1
        rec = p.put_record(bytes(block), 320, 80)
        res["record"] = rec is not None
        aid = p.exit_to(TUBE_ROOM)
        res["arrival"] = aid
        p.fusion_lit()
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        x, y = t.read(F_X, 16), t.read(F_Y, 16)
        for sid in targets:
            r = {}
            for how, keys in (("spear", "UP+B"), ("swing", "B")):
                slot = C_spawn(t, sid, y, x + dist * 64)
                if slot is None:
                    r[how] = "no slot"
                    continue
                a = SPRITES + slot * 0x38
                t.run(4)
                hp0 = t.read(a + 0x14, 16)
                log = []
                for k in range(throws):
                    t.write(SOMA_MP, 16, max(t.read(SOMA_MP, 16), 0))
                    d0, w0 = t.read(C_SOUL_DEALT, 16), t.read(W_DEALT, 16)
                    t.keys(keys)
                    for i in range(40):
                        if i == 2:
                            t.keys("none")
                        if t.read(a, 16) & 1 and t.read(a + 0x1D, 8) == sid:
                            t.write(a + 4, 16, x + dist * 64)
                            t.write(a + 2, 16, y)
                            t.write(a + 0x26, 8, 8)
                        t.write(SOMA_HP, 16, 320)
                        t.run(1)
                    alive = bool(t.read(a, 16) & 1) and t.read(a + 0x1D, 8) == sid
                    log.append({"k": k + 1, "hp": t.read(a + 0x14, 16) if alive else 0, "mp": t.read(SOMA_MP, 16),
                                "souls": t.read(C_SOUL_DEALT, 16) - d0, "swings": t.read(W_DEALT, 16) - w0})
                    if not alive:
                        break
                r[how] = {"health": hp0, "log": log}
                t.shot(os.path.join(OUT, "%02x-%s.png" % (sid, how)))
                if t.read(a, 16) & 1 and t.read(a + 0x1D, 8) == sid:
                    t.write(a, 16, 0)       # gone, for the next
                t.run(60)
                t.write(SOMA_MP, 16, 80)
            res["targets"]["0x%02X" % sid] = r
    finally:
        t.close()
    with open(os.path.join(OUT, "blockers.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1)[:4000])


if __name__ == "__main__":
    main()
