#!/usr/bin/env python3
"""doppelganger spike (research only, docs/design/m10-doppelganger.md): which BG0 tiles each page of Aria's own pause
menu names, and what the candidate tiles for the A/B mark hold, so the castle's mark takes tiles no page uses.

    python3 tools/spikes/doppelganger/castle_pages.py

Outputs under build/doppelganger/castle-pages/ (git-ignored). One tracer session (under 60 s). Vanilla addresses.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402

PB = L.ARIA_PLAYER


def tiles(t):
    m0 = t.mem(0x0600E000, 0x800)
    e0 = [int.from_bytes(m0[i:i + 2], "little") for i in range(0, 0x800, 2)]
    used = sorted(set(e & 0x3FF for e in e0))
    return used, ["%04X" % e for e in e0[:64]]


def press(t, k, n):
    t.keys(k)
    t.run(2)
    t.keys("none")
    t.run(n)


def main():
    lab = L.Lab("castle-pages", None, variant="lab-spear")
    lab.out = os.path.join(L.OUT, "..", "doppelganger", "castle-pages")
    os.makedirs(lab.out, exist_ok=True)
    t, res = lab.t, {}
    try:
        lab.new_soma()
        lab.aria_goto(0x8001)
        for r in (1, 5, 12, 38):
            t.write(PB + 0xC0 + r - 1, 8, 1)
        for w in (1, 5, 10):
            t.write(PB + 0x58 + w, 8, 1)
        t.run(20)
        res["room_vram_bg0_350_3ff"] = t.mem(0x06004000 + 0x350 * 32, 0xB0 * 32).hex()
        press(t, "START", 80)
        steps = [("main", None), ("soulset", "A"), ("soul-list", "A"), ("soul-back", "B"), ("main2", "B"),
                 ("equip", "DOWN+A"), ("main3", "B"), ("item", "DOWN+DOWN"), ]
        u, r0 = tiles(t)
        res["main"] = {"used": u, "row01": r0}
        t.shot(os.path.join(lab.out, "main.png"))
        art = t.mem(0x06004000 + 0x300 * 32, 0x100 * 32)
        res["art_nonzero_main"] = [0x300 + i for i in range(0x100) if any(art[32 * i:32 * i + 32])]
        press(t, "A", 70)
        u, r0 = tiles(t)
        res["soulset"] = {"used": u, "row01": r0}
        art = t.mem(0x06004000 + 0x300 * 32, 0x100 * 32)
        res["art_nonzero_soulset"] = [0x300 + i for i in range(0x100) if any(art[32 * i:32 * i + 32])]
        t.shot(os.path.join(lab.out, "soulset.png"))
        press(t, "A", 30)
        u, r0 = tiles(t)
        res["soul_list"] = {"used": u}
        press(t, "DOWN", 20)
        press(t, "DOWN", 20)
        u, r0 = tiles(t)
        res["soul_list2"] = {"used": u}
        t.shot(os.path.join(lab.out, "soul-list.png"))
        press(t, "B", 30)
        press(t, "B", 70)
        press(t, "DOWN", 20)
        press(t, "A", 70)
        u, r0 = tiles(t)
        res["equip"] = {"used": u, "row01": r0}
        art = t.mem(0x06004000 + 0x300 * 32, 0x100 * 32)
        res["art_nonzero_equip"] = [0x300 + i for i in range(0x100) if any(art[32 * i:32 * i + 32])]
        t.shot(os.path.join(lab.out, "equip.png"))
        press(t, "A", 30)
        u, r0 = tiles(t)
        res["equip_list"] = {"used": u}
        press(t, "B", 30)
        press(t, "B", 70)
        press(t, "DOWN", 20)
        press(t, "A", 70)
        u, r0 = tiles(t)
        res["item"] = {"used": u, "row01": r0}
        t.shot(os.path.join(lab.out, "item.png"))
        press(t, "B", 70)
        press(t, "DOWN", 20)
        press(t, "A", 70)
        u, r0 = tiles(t)
        res["ability"] = {"used": u, "row01": r0}
        t.shot(os.path.join(lab.out, "ability.png"))
        press(t, "B", 70)
        press(t, "B", 90)
        t.shot(os.path.join(lab.out, "closed.png"))
        res["room_vram_bg0_350_3ff_after"] = t.mem(0x06004000 + 0x350 * 32, 0xB0 * 32).hex()
    finally:
        lab.close()
    with open(os.path.join(lab.out, "result.json"), "w") as f:
        json.dump(res, f, indent=0)
    for k, v in res.items():
        if isinstance(v, dict):
            print(k, [hex(x) for x in v["used"] if x >= 0x300])
        elif k.startswith("art"):
            print(k, len(v), [hex(x) for x in v if x >= 0x350])
    print("room 350-3ff same after:", res["room_vram_bg0_350_3ff"] == res["room_vram_bg0_350_3ff_after"])


if __name__ == "__main__":
    main()
