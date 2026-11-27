"""Spike (lane G, batch 16): where the station's BG rows 0-2 come from. mf room.c loads sCommonTilesPal (3 rows) into
BG palette rows 0-2 at every room load, after the tileset's 14 rows (2-15); MARS's tanks of its first palette
(TankPalettes 0) are drawn in one of them. This loads a station room in the lead's seed's image (lead_rooms.py), reads
palette RAM rows 0-2 and finds them in the vanilla Fusion ROM and in the image (the address the station-pictures checks
read the reference from).

    python3 tools/spikes/station-pictures/common_rows.py
"""
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
import lead_rooms as L  # noqa: E402


def main():
    img_path, info, spec = L.image()
    img = open(img_path, "rb").read()
    van = open(C.rom("fusion"), "rb").read()
    s = D.Session(img_path, info, L.OUT, "tmp-rows")
    t = s.t
    try:
        s.p.new(soma=False)
        s.p.fusion_lit()
        for area, room in ((1, 17), (2, 54), (5, 3)):
            Q.load_room_from(t, area, K.door_into(img, area, room))
            t.run(4)
            rows = bytes(t.mem(0x05000000, 96))
            # index 0 of row 0 is written 0 after the copy (room.c); search from index 1
            key = rows[4:32]
            for name, rom in (("vanilla", van), ("image", img)):
                at = rom.find(key)
                print(area, room, name, "rows 0-2 (row 0 from index 2) at", hex(0x08000000 + at - 4) if at >= 0 else None)
            print("   row 0", [hex(v) for v in struct.unpack("<16H", rows[:32])])
    finally:
        s.close()


if __name__ == "__main__":
    main()
