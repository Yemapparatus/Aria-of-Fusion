"""Convert 24/32-bit BMP screenshots to PNG with the standard library. Usage: bmp2png.py FILE.bmp..."""
import struct, sys, zlib
for f in sys.argv[1:]:
    d = open(f, 'rb').read(); off = struct.unpack_from('<I', d, 10)[0]
    w, h = struct.unpack_from('<ii', d, 18); bpp = struct.unpack_from('<H', d, 28)[0] // 8
    stride = (w * bpp + 3) & ~3; rows = []
    for y in range(abs(h)):
        sy = abs(h) - 1 - y if h > 0 else y; r = d[off + sy * stride: off + sy * stride + w * bpp]
        rows.append(b'\0' + b''.join(bytes((r[i+2], r[i+1], r[i])) for i in range(0, w * bpp, bpp)))
    def ch(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    open(f[:-4] + '.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, abs(h), 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(b''.join(rows))) + ch(b'IEND', b''))
