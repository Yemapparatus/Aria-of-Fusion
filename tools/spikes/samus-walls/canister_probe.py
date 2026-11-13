#!/usr/bin/env python3
"""samus-walls spike (research only): Aria's own Soma breaking a soul canister and a large candle, the yardstick.

The lead's third play report ("Samus still can't break canisters", and the large candle-like objects of the Top
Floor) with the room they named: "a grey soul canister for Gravekeeper ... in the merman room with the water". That
room is 00-05; its canister is a room entity of type 4 (a pickup), whose update is cvaos 0x08044840, so it lives in
Aria's pickup pool (slots 0x49-0xCF: the range its own allocator call names) and not in the room-entity slots
0x1B-0x48 that the unit's breakable pass walks. The Top Floor's large candles are special object 14 (update
0x08050CC0) and its wall torches object 15 (0x08050E3C); both ask the candle drop routine 0x08045F9C.

New as SOMA in the MARS demo image, then the room by Aria's room request; the matching entities are listed with
their hitbox entry (Aria's table 0x03001A58 by +0x73) and their kind and value bytes, then Soma swings until each one
is gone, with its state (+0x0A), its hidden bit (+0x58) and the pool entities that appear recorded per frame. < 60 s.

    python3 tools/spikes/samus-walls/canister_probe.py [canister|candles]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

P0, SLOT = 0x020004E4, 0x84
POOL_FIRST, POOL_LAST = 0x49, 0xCF
HITBOXES = 0x03001A58
CANISTER, BIGCANDLE, TORCH = 0x08044840, 0x08050CC0, 0x08050E3C
OUT = os.path.join(ROOT, "build", "samus-walls")


def ent(t, e, delta, hb_base):
    a = P0 + e * SLOT
    fn = t.read(a, 32)
    if not fn:
        return None
    idx = t.read(a + 0x73, 8)
    hb = [t.read(hb_base + idx * 8 + 4 + i, 8) for i in range(4)]
    return {"slot": "0x%02X" % e, "update": "0x%08X" % ((fn & ~1) - delta), "x": t.read(a + 0x42, 16),
            "y": t.read(a + 0x46, 16), "state": t.read(a + 0x0A, 8), "hide": t.read(a + 0x58, 8),
            "hb_index": idx, "hb": hb, "v30": t.read(a + 0x30, 16), "v32": t.read(a + 0x32, 16),
            "v36": t.read(a + 0x36, 8), "link": "0x%08X" % t.read(a + 0x18, 32)}


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "canister"
    room, at, want = ((0, 5), (215, 300), [CANISTER]) if which == "canister" else ((9, 10), (160, 170),
                                                                                  [BIGCANDLE, TORCH])
    os.makedirs(OUT, exist_ok=True)
    delta = layout.load().aria_delta
    hb_base = layout.load().to_combined("aria", HITBOXES) if HITBOXES >= 0x08000000 else HITBOXES
    t = T.Tracer(os.path.join(ROOT, "build", "demo-mars", "combined.gba"), os.path.join(OUT, "tmp-c"), timeout=58)
    P = []
    p = AP.Play(t, P)
    res = {"room": room, "want": ["0x%08X" % w for w in want]}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 1, P, "New as SOMA")
        p.run(90)
        aria_room_request(t, room[0], room[1], at[0], at[1])
        p.run(30)
        for _ in range(150):
            p.run(2)
            if t.read(0x02000064, 8) == 1:
                break
        p.run(60)
        res["soma"] = {"x": t.read(P0 + 0x42, 16), "y": t.read(P0 + 0x46, 16)}
        found = []
        for e in range(0x1B, POOL_LAST + 1):
            d = ent(t, e, delta, hb_base)
            if d and int(d["update"], 16) in want:
                found.append(d)
        res["found"] = found
        res["all"] = [ent(t, e, delta, hb_base) for e in range(0x1B, POOL_LAST + 1)
                      if t.read(P0 + e * SLOT, 32)]
        if found:
            tgt = int(found[0]["slot"], 16)
            a = P0 + tgt * SLOT
            steps, pool0 = [], {e for e in range(POOL_FIRST, POOL_LAST + 1) if t.read(P0 + e * SLOT, 32)}
            for k in range(240):
                t.keys("RIGHT+B" if k % 10 < 2 else ("RIGHT" if k % 10 < 6 else "none"))
                t.run(1)
                st, hide = t.read(a + 0x0A, 8), t.read(a + 0x58, 8)
                if not steps or steps[-1][1:] != [st, hide]:
                    steps.append([k, st, hide])
                if st and k > 4:
                    t.keys("none")
                    t.run(8)
                    break
            res["steps"] = steps
            res["new_pool"] = [ent(t, e, delta, hb_base) for e in range(POOL_FIRST, POOL_LAST + 1)
                               if e not in pool0 and t.read(P0 + e * SLOT, 32)]
            res["after"] = ent(t, tgt, delta, hb_base)
        t.shot(os.path.join(OUT, "canister-%s.png" % which))
    finally:
        t.close()
    print(json.dumps(res, indent=1))
    print("problems", P)


if __name__ == "__main__":
    main()
