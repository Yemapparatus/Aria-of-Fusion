#!/usr/bin/env python3
"""Scratch probe for docs/design/m4-samus-life.md: Samus as the hero in the castle, one tracer session per scenario,
screenshots under build/samus-life/<scenario>/. Not a check (those are tools/emu_checks/samus_life.py).

    python3 tools/spikes/samus-life/probe.py SCENARIO [--base mars-demo] [--image PATH]

Scenarios: hud, death, hitdeath, menu, statue. --image runs a ready image (the baseline demo) instead of building
the test image (Aria-only, front end, hero units, both heroes start in aria:dance-hall-03-23).
"""
import argparse
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import aria_save as AS  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks.samus_in_aria import EQ, HP, P0, VISV, _image, choose, unit_symbol, wait_her  # noqa: E402
from emu_checks.save_survival import aria_statue_save  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import sram_trace as T  # noqa: E402

LIFE = 0x0203F600
MP, MAXHP, MAXMP = 0x0201327C, 0x0201327E, 0x02013280


def zoom(src, dst, k=3, box=None):
    """A PNG enlarged k times (optionally a box x0, y0, x1, y1 of it), stdlib only."""
    with open(src, "rb") as fh:
        b = fh.read()
    pos, w, h, idat = 8, 0, 0, b""
    while pos < len(b):
        n, t = struct.unpack(">I4s", b[pos:pos + 8])
        d = b[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            w, h = struct.unpack(">II", d[:8])
        elif t == b"IDAT":
            idat += d
        pos += 12 + n
    raw = zlib.decompress(idat)
    rows = [raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h)]
    x0, y0, x1, y1 = box or (0, 0, w, h)
    out = bytearray()
    for y in range(y0, y1):
        line = bytearray()
        for x in range(x0, x1):
            line += rows[y][x * 3:x * 3 + 3] * k
        for _ in range(k):
            out.append(0)
            out += line

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", (x1 - x0) * k, (y1 - y0) * k, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(out), 9)) + chunk(b"IEND", b"")
    with open(dst, "wb") as fh:
        fh.write(png)


def state(t):
    return {"frame": t.frame(), "energy": t.read(EQ, 16), "max": t.read(EQ + 2, 16), "mis": t.read(EQ + 4, 16),
            "maxmis": t.read(EQ + 6, 16), "pb": t.read(EQ + 8, 8), "maxpb": t.read(EQ + 9, 8),
            "hp": t.read(HP, 16), "mp": t.read(MP, 16), "maxhp": t.read(MAXHP, 16), "maxmp": t.read(MAXMP, 16),
            "menu": t.read(C.A_MENU, 8), "gs": t.read(C.A_GS, 8), "upd": "%08X" % t.read(P0),
            "dying": t.read(LIFE, 8), "dframes": t.read(LIFE + 2, 16), "deaths": t.read(VISV + 0x18),
            "pose": t.read(0x02035800 + 0x1244, 8)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario")
    ap.add_argument("--base")
    ap.add_argument("--image")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    out = os.path.join(ROOT, "build", "samus-life", a.scenario + a.tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(ROOT, "build", "samus-life", "work" + a.tag))
    if a.image:
        img = a.image
        with open(os.path.join(os.path.dirname(img), "combined.json")) as fh:
            info = json.load(fh)
    else:
        img, info = _image(a.base, "samus-life-probe")
    upd = unit_symbol(info, "samus", "sm_update")
    log = []
    n = [0]

    def shot(t, name, box=None):
        n[0] += 1
        p = os.path.join(out, "%02d-%s.png" % (n[0], name))
        t.shot(p)
        zoom(p, p[:-4] + "-x3.png", 3, box)
        log.append({"shot": os.path.basename(p), **state(t)})
        return p

    t = T.Tracer(img, os.path.join(out, "tmp"))
    try:
        t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
        t.cmd("reset")
        choose(t, 0)
        fr = wait_her(t, upd)
        log.append({"ready": fr, **state(t)})
        t.run(120)
        shot(t, "start")
        if a.scenario == "hud":
            t.write(EQ, 16, 57)
            t.run(150)
            shot(t, "energy57", (0, 0, 120, 48))
            t.write(EQ + 4, 16, 7)
            t.write(EQ + 6, 16, 10)
            t.run(60)
            shot(t, "missiles7of10", (0, 0, 120, 48))
            t.write(EQ + 8, 8, 3)
            t.write(EQ + 9, 8, 10)
            t.run(60)
            shot(t, "pb3of10", (0, 0, 120, 48))
            t.write(EQ, 16, 1257)
            t.write(EQ + 2, 16, 1299)
            t.write(EQ + 4, 16, 123)
            t.write(EQ + 6, 16, 255)
            t.run(400)
            shot(t, "big", (0, 0, 120, 48))
        elif a.scenario == "death":
            t.write(EQ, 16, 0)                     # energy 0 with no Aria hit pending
            for i in range(40):
                t.run(12)
                s = state(t)
                log.append(s)
                if i < 30:
                    shot(t, "death-%02d" % i)
                if s["menu"] != 1 and s["dying"] == 0 and i > 3:
                    break
            met, fr2 = t.until(900, VISV + 4, 8, "==", 0)
            log.append({"rebooted": met, "frame": fr2})
            fr3 = wait_her(t, upd, 900)
            log.append({"back": fr3, **state(t)})
            shot(t, "restored")
        elif a.scenario == "menu":
            t.write(EQ, 16, 57)
            t.write(EQ + 4, 16, 7)
            t.write(EQ + 6, 16, 10)
            t.write(EQ + 8, 8, 3)
            t.write(EQ + 9, 8, 10)
            t.run(90)
            t.keys("START")
            for i in range(6):
                t.run(1)
                shot(t, "open-%d" % i)
            t.keys("none")
            for i in range(8):
                t.run(8)
                shot(t, "menu-%d" % i)
            t.press("B", 4, 2)
            for i in range(10):
                t.run(6)
                shot(t, "close-%d" % i)
    finally:
        t.close()
    with open(os.path.join(out, "log.json"), "w") as fh:
        json.dump(log, fh, indent=1)
    for r in log:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
