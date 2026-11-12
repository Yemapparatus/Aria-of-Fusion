#!/usr/bin/env python3
"""samus-weapons spike: what of Aria's OBJ tile slots and OBJ palette rows the castle itself uses, room by room, with
Soma as the native hero (an Aria-only cold-boot image, no hero units): the slot table (0x02012FF0, 16 x 8 bytes),
the OBJ palette rows that hold more than one colour, and the rows and tiles the hardware OAM uses, sampled in play,
after a hit taken or given where one happens, and under the pause menu. Rooms are reached with Aria's room-change
request. Output: build/samus-weapons/survey/survey.json and a printed table."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

ROOMS = [(0, 1), (0, 3), (0, 5), (1, 2), (1, 6), (2, 3), (3, 13), (3, 5), (4, 2), (5, 3), (6, 4), (7, 3), (8, 2),
         (9, 5), (10, 2)]


def sample(t):
    slots = t.mem(0x02012FF0, 0x80)
    pal = t.mem(0x05000200, 0x200)
    oam = t.mem(0x07000000, 0x400)
    used = [i for i in range(16) if slots[i * 8]]
    rows = [r for r in range(16) if len({pal[r * 32 + 2 * i] | pal[r * 32 + 2 * i + 1] << 8 for i in range(1, 16)}) > 1]
    orow, otile = set(), set()
    for i in range(128):
        a0 = oam[i * 8] | oam[i * 8 + 1] << 8
        a2 = oam[i * 8 + 4] | oam[i * 8 + 5] << 8
        if (a0 & 0x300) == 0x200 or (a0 & 0xFF) >= 160 and (a0 & 0xFF) < 192:
            continue
        orow.add(a2 >> 12)
        otile.add((a2 & 0x3FF) >> 6)          # 64-tile bands
    return {"slots": used, "pal_rows": rows, "oam_rows": sorted(orow), "oam_bands": sorted(otile)}


def merge(a, b):
    return {k: sorted(set(a[k]) | set(b[k])) for k in a}


def main():
    out = os.path.join(ROOT, "build", "samus-weapons", "survey")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    img, _ = C.build_variant("aria-plain", units="aria", cold_boot_arrival="aria:castle-corridor-00-00")
    res = {}
    for chunk in (ROOMS[:8], ROOMS[8:]):
        t = T.Tracer(img, os.path.join(out, "tmp"))
        try:
            t.cmd("reset")
            t.until(900, C.A_MENU, 8, "==", 1)
            t.run(60)
            for sec, room in chunk:
                try:
                    aria_room_request(t, sec, room, 120, 100)
                    t.run(20)
                    t.until(300, C.A_MENU, 8, "==", 1)
                    s = sample(t)
                    for k in ("RIGHT", "B", "LEFT", "B", "none"):
                        t.keys(k)
                        t.run(25)
                        s = merge(s, sample(t))
                    t.press("START", 4, 50)
                    m = sample(t)
                    t.shot(os.path.join(out, "room-%02d-%02d-menu.png" % (sec, room)))
                    t.press("B", 4, 50)
                    t.shot(os.path.join(out, "room-%02d-%02d.png" % (sec, room)))
                    res["%02d-%02d" % (sec, room)] = {"play": s, "menu": m, "hp": t.read(C.A_HP, 16)}
                    print("%02d-%02d play slots %s pal %s oam rows %s bands %s | menu slots %s pal %s oam rows %s bands %s"
                          % (sec, room, s["slots"], s["pal_rows"], s["oam_rows"], s["oam_bands"], m["slots"],
                             m["pal_rows"], m["oam_rows"], m["oam_bands"]), flush=True)
                except Exception as e:  # noqa: BLE001
                    print("%02d-%02d failed: %r" % (sec, room, e), flush=True)
                    break
        finally:
            t.close()
    json.dump(res, open(os.path.join(out, "survey.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
