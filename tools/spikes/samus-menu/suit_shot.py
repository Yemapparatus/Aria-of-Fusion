#!/usr/bin/env python3
"""samus-menu spike: her portrait in each of her three suits, as the hardware draws it.

The portrait is drawn with her live palette (mf gSamusPalette), which Fusion sets from gEquipment.suitMiscStatus
every frame, so the picture wears the suit she wears (the lead, 2026-11-13: "If it's possible to have the Samus
picture correspond with the suit she's wearing, that would be ideal"). This puts the built image in the castle,
sets her suit byte to each of the three in turn and keeps a picture of the panel for each, under build/samus-menu/:

  suit-fusion.png  suit-varia.png  suit-gravity.png

    python3 tools/spikes/samus-menu/suit_shot.py [zoom] [vanilla|mars]

The same three are judged, against Fusion's own palette rows read from the ROM, by samus-life B.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import slib as S  # noqa: E402
import fusion_sprite as FS  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-menu")
POR_PAL = 14                                          # life.c POR_PAL
SUIT = 0x02035800 + (0x0300131C - 0x03000000)         # mf gEquipment.suitMiscStatus, in her swap buffer
SUITS = (("fusion", 0x00, FS.SAMUS_PAL), ("varia", 0x10, FS.SAMUS_PAL + 0x20),
         ("gravity", 0x20, FS.SAMUS_PAL + 0x40))      # mf sSamusPal_Default_Row0_Fusion / _Varia / _Gravity


def main():
    zoom = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    base = sys.argv[2] if len(sys.argv) > 2 else "vanilla"
    spec = importlib.util.spec_from_file_location("portrait_shot", os.path.join(HERE, "portrait_shot.py"))
    ps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ps)
    os.makedirs(OUT, exist_ok=True)
    rom = FS.load_rom()
    s = S.Sess(S.image(base), OUT, "SUIT", timeout=58)
    t, seen = s.t, {}
    try:
        S.new_samus_to_castle(s)
        S.goto_room(s, 0, 3, 60, 159)
        t.run(30)
        was = t.read(SUIT, 8)
        for name, bits, _ in SUITS:
            t.write(SUIT, 8, (was & ~0x30) | bits)
            t.run(20)
            t.keys("START")
            t.run(4)
            t.keys("none")
            t.run(60)
            seen[name] = ([t.read(0x05000000 + POR_PAL * 32 + i * 2, 16) for i in range(16)], s.shot("suit-" + name))
            t.keys("B")
            t.run(4)
            t.keys("none")
            t.run(50)
        t.write(SUIT, 8, was)
    finally:
        s.close()
    for name, bits, pal in SUITS:
        row, shot = seen[name]
        hers = FS.palette(rom, pal)
        ps.crop(shot, os.path.join(OUT, "suit-%s.png" % name), 8, 8, 48, 48, zoom)
        print("%-8s suit 0x%02X  %s  %s" % (name, bits, " ".join("%04X" % c for c in row[2:8]),
                                            "= Fusion's own" if row[2:] == hers[2:] else "DIFFERS from the ROM"))
    print("pictures:", ", ".join("suit-%s.png" % n for n, _, _ in SUITS))


if __name__ == "__main__":
    main()
