"""Tile the checkpoint screenshots of one swap_run.py output dir into montage.png (4 per row). Stdlib only.
Usage: python3 -I montage.py <dir>"""
import glob
import os
import struct
import sys
import zlib


def rd(p):
    d = open(p, 'rb').read(); i = 8; idat = b''
    while i < len(d):
        n, t = struct.unpack('>I4s', d[i:i + 8]); c = d[i + 8:i + 8 + n]; i += 12 + n
        if t == b'IHDR': w, h, bd, ct = struct.unpack('>IIBB', c[:10])
        elif t == b'IDAT': idat += c
    raw = zlib.decompress(idat); bpp = 3 if ct == 2 else 4; st = w * bpp; out = []; prev = bytearray(st); o = 0
    for y in range(h):
        f = raw[o]; o += 1; line = bytearray(raw[o:o + st]); o += st
        for x in range(st):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        out.append(bytes(line) if bpp == 3 else bytes(v for k in range(w) for v in line[k * 4:k * 4 + 3])); prev = line
    return w, h, out


def wr(p, w, h, rows):
    raw = b''.join(b'\0' + r for r in rows)
    def ch(t, c): return struct.pack('>I', len(c)) + t + c + struct.pack('>I', zlib.crc32(t + c) & 0xffffffff)
    open(p, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))


d = sys.argv[1]
names = sorted((n for n in glob.glob(os.path.join(d, 'r*.png'))), key=lambda s: (os.path.basename(s)[:2], int(os.path.basename(s).split('-')[1])))
cols = 4; W, H = 240, 160; rowsN = (len(names) + cols - 1) // cols
canvas = [bytearray(W * cols * 3) for _ in range(H * rowsN)]
for k, nm in enumerate(names):
    w, h, px = rd(nm); cx, cy = (k % cols) * W, (k // cols) * H
    for y in range(h): canvas[cy + y][cx * 3:(cx + w) * 3] = px[y]
wr(os.path.join(d, 'montage.png'), W * cols, H * rowsN, [bytes(r) for r in canvas])
print('\n'.join(os.path.basename(n) for n in names))
