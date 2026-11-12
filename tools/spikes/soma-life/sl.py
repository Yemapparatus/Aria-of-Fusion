#!/usr/bin/env python3
"""Soma's life on the station (docs/design/m4-soma-life.md): shared helpers of the scratch scripts in this folder.

Builds a front-end image with the hero question, the hero units and the test unit hero-probe (as the soma-visitor
check does), starts New as SOMA, optionally writes his record, and hands over to a Fusion arrival. Everything runs in
the tracer (tools/sram_trace.py); each session is under a minute. Outputs go under build/soma-life/.
"""
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "soma-life")
C.set_out(OUT)

SOMA = 0x03006000
SOMA_ON, SOMA_HP, SOMA_MP = SOMA, SOMA + 0x30, SOMA + 0x32
SAMUS = 0x03001244
POSE, INVINC, DIR, F_X, F_Y = SAMUS + 1, SAMUS + 5, SAMUS + 0x12, SAMUS + 0x16, SAMUS + 0x18
G_EQUIPMENT = 0x03001310
SPRITES = 0x03000140
OAM_BUF = 0x03000DE8
F_MODE = F.F_MODE


def image(name, base=None, defines=None):
    return C.build_variant(name + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                           hero_units=True, test_hooks="hero-probe", defines=defines, **C.base_opts(base))


def sheet(frames, path, cols=6, scale=1):
    """A contact sheet PNG of (w, h, rgb) frames, row by row."""
    if not frames:
        return None
    w, h, _ = frames[0]
    rows = (len(frames) + cols - 1) // cols
    W, H = cols * (w + 2), rows * (h + 2)
    buf = bytearray(b"\x40" * (W * H * 3))
    for i, (_, _, rgb) in enumerate(frames):
        ox, oy = (i % cols) * (w + 2), (i // cols) * (h + 2)
        for y in range(h):
            buf[((oy + y) * W + ox) * 3:((oy + y) * W + ox + w) * 3] = rgb[y * w * 3:(y + 1) * w * 3]
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return path


def crop(px, x0, y0, w, h, k=4):
    """A (w, h) region of a frame enlarged k times, as a frame for sheet()."""
    W, H, rgb = px
    out = bytearray()
    for y in range(h * k):
        sy = min(max(y0 + y // k, 0), H - 1)
        for x in range(w * k):
            sx = min(max(x0 + x // k, 0), W - 1)
            out += rgb[(sy * W + sx) * 3:(sy * W + sx) * 3 + 3]
    return w * k, h * k, bytes(out)


def oam_on_screen(t):
    """OAM entries (hardware OAM) that are not hidden and touch the screen: (index, y, x, tile, pal, prio, w, h)."""
    SZ = (((8, 8), (16, 16), (32, 32), (64, 64)), ((16, 8), (32, 8), (32, 16), (64, 32)),
          ((8, 16), (8, 32), (16, 32), (32, 64)), ((8, 8),) * 4)
    oam = bytes(t.mem(0x07000000, 128 * 8))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 >> 8) & 3 == 2:
            continue
        w, h = SZ[a0 >> 14][a1 >> 14]
        y, x = a0 & 0xFF, a1 & 0x1FF
        if y >= 160:
            y -= 256
        if x >= 240:
            x -= 512
        if y + h <= 0 or x + w <= 0:
            continue
        out.append((i, y, x, a2 & 0x3FF, a2 >> 12, (a2 >> 10) & 3, w, h))
    return out


class Session:
    def __init__(self, img, out):
        os.makedirs(out, exist_ok=True)
        self.out = out
        self.t = F.tracer(img, out)
        self.pblock = None

    def close(self):
        self.t.close()

    def new_soma(self):
        t = self.t
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        aid = F.catch_entry(t, 40)
        t.keys("none")
        t.until(600, F.A_GS, 8, "==", 4)
        t.run(20)
        self.pblock = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        return aid

    def put_record(self, hp, mp, maxhp=None, maxmp=None):
        t = self.t
        blk = bytearray(self.pblock)
        if maxhp is not None:
            blk[0x22:0x24] = maxhp.to_bytes(2, "little")
        if maxmp is not None:
            blk[0x24:0x26] = maxmp.to_bytes(2, "little")
        rec = V.soma_record(bytes(blk), hp, mp)
        for i in range(0, len(rec), 4):
            t.write(V.HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, V.CMD_HERO_WRITE, V.SOMA)
        return ok and box[4] == 1

    def exit_to(self, to, hero=V.NO_HERO):
        t = self.t
        for i, a in enumerate((hero, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, V.CMD_HERO_EXIT)
        return F.catch_entry(t, 60)

    def first_fusion_frame(self, maxf=600):
        t = self.t
        for _ in range(maxf):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                return True
        return False

    def to_fusion(self, arrival, hp=None, mp=None, maxhp=None, maxmp=None):
        self.new_soma()
        if hp is not None:
            assert self.put_record(hp, mp, maxhp, maxmp)
        self.exit_to(arrival)
        ok = self.first_fusion_frame()
        self.t.run(30)
        return ok

    def play(self, seq):
        for k, n in seq:
            self.t.keys(k)
            self.t.run(n)
        self.t.keys("none")

    def sprites(self):
        """Live sprite slots: (slot, id, x, y, health, properties, status)."""
        t, out = self.t, []
        m = bytes(t.mem(SPRITES, 24 * 0x38))
        for i in range(24):
            s = m[i * 0x38:(i + 1) * 0x38]
            st = s[0] | s[1] << 8
            if st & 1:
                out.append({"slot": i, "status": st, "y": s[2] | s[3] << 8, "x": s[4] | s[5] << 8,
                            "health": s[0x14] | s[0x15] << 8, "id": s[0x1D], "props": s[0x34], "pose": s[0x24],
                            "samusCollision": s[0x25]})
        return out


def aria_addr(vanilla):
    """A vanilla Aria address translated to the combined image (tools/layout.py)."""
    import re
    import subprocess
    out = subprocess.check_output([sys.executable, os.path.join(TOOLS, "layout.py"), "aria", "0x%08X" % vanilla],
                                  text=True)
    return int(re.findall(r"0x[0-9A-Fa-f]{8}", out)[-1], 16)


def cell_diff(t, pages=None):
    """His 64 x 64 cell in Fusion's OBJ VRAM against Aria's page for the frame the unit says is drawn (Anim.frame,
    0x03006073): a list of (row, column) tiles that differ, and of tiles that hold data in VRAM."""
    pages = pages or aria_addr(0x081604A8)
    n = t.read(0x03006073, 8)
    pg = bytes(t.mem(pages + (n >> 2) * 0x2004 + 4, 0x2000))
    base = (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
    diff, data = [], []
    for r in range(8):
        tile = 32 * r if r < 4 else 8 + 32 * (r - 4)
        src = pg[base + r * 0x200: base + r * 0x200 + 0x100]
        got = bytes(t.mem(0x06010000 + tile * 32, 0x100))
        diff += [(r, c) for c in range(8) if src[c * 32:c * 32 + 32] != got[c * 32:c * 32 + 32]]
        data += [(r, c) for c in range(8) if any(got[c * 32:c * 32 + 32])]
    return n, diff, data
