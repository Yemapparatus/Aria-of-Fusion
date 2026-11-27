"""Spike (lane G, batch 16): a text map of a station room's blocks, to place the lead's "under lava" and "above lava".
The lead's seed's image (lead_rooms.py), New as Samus, Fusion's own room load of AREA/ROOM; then each block as a
character: '.' air (clip value 0), '#' a clip value whose behaviour (the room's behaviour table, MARS
TilemapAndClipdataPtrs +8) is 0, else the behaviour's high hex digit ('?' a revealed-tank tilemap value); the room's
tank spots (MARS RoomTanks, MARS's minor table) as their slot number. The clipdata is MARS LevelLayers (mf
gBackgroundsData) +0x18, its width +0x1C, its height +0x1E.

    python3 tools/spikes/station-pictures/room_map.py AREA/ROOM [X0 X1 Y0 Y1]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
import lead_rooms as L  # noqa: E402


def main():
    area, room = (int(v) for v in sys.argv[1].split("/"))
    box = [int(v) for v in sys.argv[2:6]] if len(sys.argv) > 5 else None
    img, info, spec = L.image()
    rom = open(img, "rb").read()
    s = D.Session(img, info, L.OUT, "tmp-map")
    t = s.t
    try:
        s.p.new(soma=False)
        s.p.fusion_lit()
        Q.load_room_from(t, area, K.door_into(rom, area, room))
        t.run(4)
        clip, w = t.read(0x03000084 + 0x18, 32), t.read(0x03000084 + 0x1C, 16)
        h = t.read(0x03000084 + 0x1E, 16)
        beh = t.read(0x03004DDC + 8, 32)
        spots = {}
        for k in range(3):
            idx = t.read(L.ROOM_TANKS + 4 * k + 2, 8)
            if idx != 0xFF:
                mp = t.read(0x087FF004, 32) + 16 * idx
                spots[(t.read(mp + 3, 8), t.read(mp + 4, 8))] = str(k)
        x0, x1, y0, y1 = box or (0, w, 0, h)
        kinds = {}
        print("room %d/%d: %d x %d blocks" % (area, room, w, h))
        for y in range(y0, min(y1, h)):
            row = ""
            for x in range(x0, min(x1, w)):
                c = t.read(clip + 2 * (y * w + x), 16)
                if (x, y) in spots:
                    row += spots[(x, y)]
                    continue
                if c == 0:
                    row += "."
                    continue
                b = t.read(beh + 2 * (c & 0x7FFF), 16) if not c & 0x8000 else 0xFFFF
                kinds.setdefault(b, 0)
                kinds[b] += 1
                row += "#" if b == 0 else "%X" % (b >> 4 & 15) if b < 0x100 else "?"
            print("%3d %s" % (y, row))
        print("behaviours:", {"0x%X" % k: v for k, v in sorted(kinds.items())})
    finally:
        s.close()


if __name__ == "__main__":
    main()
