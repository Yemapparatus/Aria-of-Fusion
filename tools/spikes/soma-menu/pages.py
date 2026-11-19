#!/usr/bin/env python3
"""soma-menu spike (research only): his Aria-style menu's pages on the station (docs/design/m9-soma-menu.md). The
playtest image (soma-fixes-1118's build), New as SOMA, the station, Main Deck room 8; souls, items and equipment
written into his record (REC 0x0203E800 + 0x10, Aria's player block) and committed, then a key script (SCRIPT,
"name:KEYS:frames,..."; each key pressed 2 frames, then nothing), a screenshot and struct Am after each step under
build/soma-menu/pages/.

    python3 tools/spikes/soma-menu/pages.py ["name:KEYS:frames,..."]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_walker as SW  # noqa: E402
from emu_checks.soma_quarantine_bay import build_image  # noqa: E402
from emu_checks.soma_fixes_1119b import door_to  # noqa: E402
import sram_trace as T  # noqa: E402

PB = 0x0203E800 + 0x10
AM = 0x03006780
DEFAULT = ("main:START:30,down:DOWN:8,up:UP:8,soul:A:30,list:A:12,right:RIGHT:8,down:DOWN:8,equip:A:12,blue:DOWN:12,"
           "bluelist:A:12,back:B:8,tomain:B:30,eq:DOWN:8,eqpage:A:30,eqlist:A:12,eqdown:DOWN:8,eqb:B:8,eqmain:B:30,"
           "it:DOWN:8,itpage:A:30,use:A:12,itmain:B:30,ab:DOWN:8,abpage:A:30,abA:A:12,abmain:B:30,close:B:40")


def give(t):
    for b in (1, 3, 4, 7, 12, 30, 38):                 # red soul bytes: nibble b - 1 at +0xC0
        i = b - 1
        t.write(PB + 0xC0 + i // 2, 8, t.read(PB + 0xC0 + i // 2, 8) | (1 << (4 * (i & 1))))
    for b in (2, 3, 4, 13):                            # blue: nibble b - 1 at +0xF8 (Aria's)
        i = b - 1
        t.write(PB + 0xF8 + i // 2, 8, t.read(PB + 0xF8 + i // 2, 8) | (1 << (4 * (i & 1))))
    for b in (1, 4):                                   # yellow: nibble b - 1 at +0x112
        i = b - 1
        t.write(PB + 0x112 + i // 2, 8, t.read(PB + 0x112 + i // 2, 8) | (1 << (4 * (i & 1))))
    for w in (1, 3, 10, 11):
        t.write(PB + 0x58 + w, 8, 1)
    for a in (1, 2):
        t.write(PB + 0x93 + a, 8, 1)
    t.write(PB + 0x38 + 0, 8, 3)                       # Potions
    t.write(PB + 0x38 + 1, 8, 1)
    t.write(PB + 0x136, 8, 0x11)                       # ability souls 0 and 1
    t.write(0x03006030, 16, 150)                       # HP under the maximum, for the Potion


def main():
    script = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    img, _ = build_image("menu-pages", "", {}, "mars")
    out = "build/soma-menu/pages"
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(40)
        print("record valid", t.read(0x03006122, 8))
        give(t)
        for i, step in enumerate(script.split(",")):
            name, k, n = step.split(":")
            if k != "none":
                t.keys(k)
                t.run(2)
            t.keys("none")
            t.run(int(n))
            b = t.mem(AM, 16)
            print("%02d %-8s page %d main %d slot %d list %d cur %d bldy %d changed %d used %d HP %d red %d blue %d"
                  % (i, name, b[7], b[15], b[13], b[14], b[12], b[6], b[10], b[11], t.read(0x03006030, 16),
                     t.read(PB + 0x0D, 8), t.read(PB + 0x0E, 8)))
            t.shot(os.path.join(out, "%02d-%s.png" % (i, name)))
    finally:
        t.close()


if __name__ == "__main__":
    main()
