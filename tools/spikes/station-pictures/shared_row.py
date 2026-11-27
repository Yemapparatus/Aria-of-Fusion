"""Spike (lane G, batch 16): a picture of ours sharing the spare BG row with one of MARS's items of that row (the lead's
Crumble City: the Rune Ring beside an Infant Metroid). The station-pictures-lead check's image (build it first:
python3 tools/test_emu.py station-pictures-lead), New as Samus, Crumble City (Sector 2 room 54); the two tank slots'
16 x 16 pictures as drawn (BG VRAM, palette RAM: the row their metatile names) beside what each game draws (MARS's
frame in its tileset's colours; Aria's icon in Aria's row 6), 8 times, as build/station-pictures/shared-row.png.

    python3 tools/spikes/station-pictures/shared_row.py [OUT_DIR_OF_THE_CHECK]
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "m15-playtest"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks import station_pictures as S  # noqa: E402
from emu_checks.soma_pickup_pictures import pic_px  # noqa: E402
from zoom import write_png  # noqa: E402
import projconfig  # noqa: E402

ROOM = (2, 54)


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(projconfig.BUILD, "test", "station-pictures-lead")
    img_path = os.path.join(d, "image-lead", "combined.gba")
    info = json.load(open(os.path.join(d, "image-lead", "combined.json")))
    img = open(img_path, "rb").read()
    I = S.Image(img, info)
    out = os.path.join(projconfig.BUILD, "station-pictures")
    os.makedirs(out, exist_ok=True)
    C._STATE["out"] = out
    s = D.Session(img_path, info, out, "tmp-shared")
    t = s.t
    pics = []
    try:
        s.p.new(soma=False)
        s.p.fusion_lit()
        Q.load_room_from(t, ROOM[0], K.door_into(img, *ROOM))
        t.run(20)
        tm = t.read(S.TILEMAP_PTR, 32)
        pal = bytes(t.mem(0x05000000, 512))
        tileset = t.read(S.ROOM_TILESET, 8)
        for k in range(3):
            idx, spr = t.read(S.ROOM_TANKS + 4 * k + 2, 8), t.read(S.ROOM_TANKS + 4 * k + 3, 8)
            if idx == 0xFF:
                continue
            row = t.read(tm + 8 * (S.ALT_META + k), 16) >> 12
            got = pic_px(bytes(t.mem(S.SLOT_VRAM + 0x80 * k, 0x80)))
            colour = lambda r, c: pal[32 * r + 2 * c] | pal[32 * r + 2 * c + 1] << 8  # noqa: E731
            drawn = [[colour(row, v) if v else None for v in line] for line in got]
            if I.pic(idx):
                kind, n = I.things(idx)[0]
                _, want = I.icon(kind, n)
                ref = [[I.rows[6][v] if v else None for v in line] for line in want]
            else:
                trow = I.tileset_row(tileset, row)
                want = pic_px(bytes(t.mem(S.SLOT_VRAM + 0x80 * k, 0x80)))
                ref = [[trow[v] if v else None for v in line] for line in want]
            pics.append((drawn, ref))
            print("slot", k, "idx", idx, "sprite", spr, "row", row, "ours" if I.pic(idx) else "MARS's")
    finally:
        s.close()
    k_ = 8
    w, h = 16 * 2 * k_ + k_, 16 * len(pics) * k_ + k_ * (len(pics) - 1)
    rgb = bytearray([40, 40, 40] * w * h)
    for n, (a, b) in enumerate(pics):
        for side, p in enumerate((a, b)):
            for y in range(16):
                for x in range(16):
                    c = p[y][x]
                    if c is None:
                        continue
                    v = ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)
                    for yy in range(k_):
                        for xx in range(k_):
                            o = 3 * ((n * (16 * k_ + k_) + y * k_ + yy) * w + side * (16 * k_ + k_) + x * k_ + xx)
                            rgb[o:o + 3] = bytes(v)
    write_png(os.path.join(out, "shared-row.png"), w, h, rgb)


if __name__ == "__main__":
    main()
