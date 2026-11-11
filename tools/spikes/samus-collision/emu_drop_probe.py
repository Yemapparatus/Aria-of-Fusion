"""emu_drop_probe.py - verifier probe: Soma dropped from chosen heights in rooms 243, 3 and 72 (vanilla Aria, one
runner session). Run from the repository root with ST=<space-free copy of build/soma-in-fusion/aria-control.state>."""
import os, sys
ROOT = os.getcwd(); sys.path.insert(0, ROOT + '/tools'); sys.path.insert(0, ROOT + '/tools/spikes/samus-collision')
import io, contextlib, emu
sys.argv = ['x']
with contextlib.redirect_stdout(io.StringIO()):
    import verify_grid as V
r = emu.Runner(V.glob.glob(ROOT + '/roms/aria-of-sorrow-usa/*.gba')[0], aos=True, timeout=55)
sg = lambda v: v - (1 << 32) if v >= 1 << 31 else v
try:
    r.cmd('loadstate "%s"' % os.environ['ST'])
    r.cmd('run 10')
    for ri, x, y in ((243, 300, 450), (243, 300, 520), (3, 396, 4), (3, 396, 60), (72, 396, 8)):
        hdr = V.w32(V.ROOMS + 4 * ri)
        for a, b, v in ((0x020003F8, 32, hdr), (0x020003FC, 32, 0), (0x02000400, 32, x | (y << 16)), (0x02000065, 8, 0), (0x02000064, 8, 8)):
            r.cmd('write 0x%X %d %d' % (a, b, v))
        r.cmd('until 600 0x02000088 32 == %d' % hdr)
        ys = []
        for k in range(8):
            r.cmd('run 15')
            ys.append((sg(r.read(0x020004E4 + 0x44)) + sg(r.read(0x0200A09C))) / 65536)
        print(ri, x, y, ys, 'x', (sg(r.read(0x020004E4 + 0x40)) + sg(r.read(0x0200A098))) / 65536)
        r.shot(ROOT + '/build/verify-samus-collision/probe-%d-%d.png' % (ri, y))
finally:
    r.close()
