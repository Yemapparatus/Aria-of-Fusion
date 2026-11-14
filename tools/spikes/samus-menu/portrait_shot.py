#!/usr/bin/env python3
"""samus-menu spike: her portrait as the hardware draws it, taken out of a screenshot of the status page.

The picture itself is her own sprite, composed from the Fusion ROM (tools/fusion_sprite.py, which needs no
emulator). This one puts the built image in the castle, opens the page and keeps four pictures under
build/samus-menu/:
  portrait-page.png   the whole page
  portrait-zoom.png   the picture alone (BG1 rows 1-6, columns 1-6: 48 x 48 px), enlarged
  portrait-back.png   the page again after a visit to EQUIP, which loads the menu's own portrait over our tiles
  portrait-enemy.png  the ENEMY page, whose whole background names palette row 0, with our row 14 written
It also prints the portrait region's cells and the sixteen colours of the palette row the drawing names.

    python3 tools/spikes/samus-menu/portrait_shot.py [zoom] [vanilla|mars]

On a MARS base her suit is whatever the seed gave her, and the portrait wears it, because it is drawn with her
own live palette; on the vanilla base she is in the Fusion suit she starts the game in.
"""
import importlib.util
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-speed"))
import slib as S  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-menu")
POR_PAL = 14                                          # life.c POR_PAL


def crop(src, dst, x0, y0, w, h, scale):
    """A rectangle of one of the tracer's screenshots, enlarged, as its own PNG (no library needed)."""
    spec = importlib.util.spec_from_file_location(
        "montage", os.path.join(ROOT, "tools", "spikes", "samus-weapons", "montage.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    _, _, rows = m.load(src)
    data = b""
    for y in range(y0, y0 + h):
        line = b""
        for x in range(x0, x0 + w):
            line += bytes(rows[y][x * 3:x * 3 + 3]) * scale
        data += (b"\x00" + line) * scale

    def chunk(tag, d):
        return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(data, 6)) + chunk(b"IEND", b"")
    open(dst, "wb").write(png)
    return dst


def main():
    zoom = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    base = sys.argv[2] if len(sys.argv) > 2 else "mars"
    tag = "" if base == "mars" else "-" + base
    os.makedirs(OUT, exist_ok=True)
    s = S.Sess(S.image(base), OUT, "POR", timeout=58)
    t = s.t

    def press(keys, hold=4, after=40):
        t.keys(keys)
        t.run(hold)
        t.keys("none")
        t.run(after)
    try:
        S.new_samus_to_castle(s)
        S.goto_room(s, 0, 3, 60, 159)
        press("START", 4, 60)
        page = s.shot("page")
        bg1 = 0x06000000 + ((t.read(0x0400000A, 16) >> 8) & 0x1F) * 0x800
        cells = [["%04X" % t.read(bg1 + (r * 32 + c) * 2, 16) for c in range(1, 7)] for r in range(1, 8)]
        pal = ["%04X" % t.read(0x05000000 + POR_PAL * 32 + i * 2, 16) for i in range(16)]
        press("DOWN", 3, 9)                            # EQUIP, which loads the menu's own graphics again
        press("A", 4, 70)
        press("B", 4, 60)
        back = s.shot("back")
        for _ in range(5):                             # ENEMY, the page that draws with palette row 0
            press("DOWN", 3, 9)
        press("A", 4, 80)
        enemy = s.shot("enemy")
    finally:
        s.close()
    os.rename(page, os.path.join(OUT, "portrait-page%s.png" % tag))
    os.rename(back, os.path.join(OUT, "portrait-back%s.png" % tag))
    os.rename(enemy, os.path.join(OUT, "portrait-enemy%s.png" % tag))
    crop(os.path.join(OUT, "portrait-page%s.png" % tag), os.path.join(OUT, "portrait-zoom%s.png" % tag),
         8, 8, 48, 48, zoom)
    for row in cells:
        print(" ".join(row))
    print("palette row %d: %s" % (POR_PAL, " ".join(pal)))
    print("pictures:", ", ".join(sorted(f for f in os.listdir(OUT) if f.startswith("portrait-"))))


if __name__ == "__main__":
    main()
