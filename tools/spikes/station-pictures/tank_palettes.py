"""Spike (lane G, batch 16): where MARS's TankPalettes is in an image. MARS's tank-majors.s puts `bl RevealTank` at the
fixed address 0x0806AEC4; RevealTank loads RoomTanks and @TankPalettes by pc-relative literals. In a combined image
one of our hooks (a longjump: its literal points into our code region) comes first. This decodes the BL, lists
RevealTank's literals and prints the first one that points into the ROM at 36 bytes of 0 and 1 (src/soma/pickups.c
tank_alt and tools/emu_checks/station_pictures.py tank_palettes read it the same way).

    python3 tools/spikes/station-pictures/tank_palettes.py IMAGE.gba
"""
import struct
import sys

img = open(sys.argv[1], 'rb').read()


def h(a):
    return struct.unpack_from('<H', img, a - 0x08000000)[0]


def w(a):
    return struct.unpack_from('<I', img, a - 0x08000000)[0]


BL = 0x0806AEC4
b0, b1 = h(BL), h(BL + 2)
print(hex(b0), hex(b1))
off = ((b0 & 0x7FF) << 12) | ((b1 & 0x7FF) << 1)
if off & 0x400000:
    off -= 0x800000
f = BL + 4 + off
print('RevealTank at', hex(f))
for i in range(32):
    ins = h(f + 2 * i)
    if ins & 0xF800 == 0x4800:
        lit = w(((f + 2 * i + 4) & ~3) + ((ins & 0xFF) << 2))
        print(i, hex(ins), hex(lit))
        if 0x08000000 <= lit < 0x0A000000 and all(img[lit - 0x08000000 + j] <= 1 for j in range(36)):
            print('table', [img[lit - 0x08000000 + j] for j in range(36)])
            break
