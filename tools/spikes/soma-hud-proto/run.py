#!/usr/bin/env python3
"""Soma HUD prototype: drive the soma-hud test unit in mGBA (tools/sram_trace.py tracer).

    python3 tools/spikes/soma-hud-proto/run.py build   # image under build/soma-hud-proto/img (test unit soma-hud)
    python3 tools/spikes/soma-hud-proto/run.py run     # one session (< 60 s): screenshots + OAM read-back

Arrives in a Fusion room by cold-boot arrival, takes a screenshot of Fusion's own HUD, sets the flag and several
(HP, MP) pairs, takes a screenshot of each and reads back OAM 0-5 and the HUD's digit tiles, then clears the flag
and checks that Fusion's HUD comes back. Writes build/soma-hud-proto/run.json and PNGs (full frame and a 4x crop
of the HUD). No ROM bytes are written anywhere under version control; the PNGs live under build/.
"""
import hashlib
import json
import os
import struct
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "soma-hud-proto")
ARRIVAL = os.environ.get("SOMA_HUD_ARRIVAL", "s1-west-tube")
VARIANT = os.environ.get("SOMA_HUD_VARIANT", "")      # "", "missiles" (Samus owns missiles and power bombs,
                                                      # energy 25) or "plain" (image without the test unit)
IMG = os.path.join(OUT, "img-plain" if VARIANT == "plain" else "img", "combined.gba")
F_MODE = 0x03000BDE
BOX = 0x03007FE0
OAM, OAMBUF, NEXT = 0x07000000, 0x03000DE8, 0x030011EE
ENERGY, MAXEN, WEAPONS, LOWHP = 0x03001310, 0x03001312, 0x0300131B, 0x0300131F
PAIRS = [(1, 0), (99, 80), (320, 250), (1234, 80), (1234, 0), (9999, 999)]


def build():
    hooks = [] if VARIANT == "plain" else ["--test-hooks", "soma-hud"]
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "build_combined.py"), "--out-dir",
                           os.path.dirname(IMG)] + hooks + ["--cold-boot-arrival", "fusion:" + ARRIVAL],
                          stdout=subprocess.DEVNULL)


def oam_rows(b, n=6):
    rows = []
    for i in range(n):
        a0, a1, a2 = struct.unpack_from("<HHH", b, i * 8)
        rows.append({"slot": i, "y": a0 & 0xFF, "shape": a0 >> 14, "x": a1 & 0x1FF, "size": a1 >> 14,
                     "tile": a2 & 0x3FF, "pal": a2 >> 12, "hidden": bool(a0 & 0x200) and not (a0 & 0x100)})
    return rows


def crop(png, out, w=112, h=24, k=6):
    """Top-left w x h of a tracer PNG (8-bit RGB, filter 0, as sram_trace.bmp_to_png writes it), scaled k times."""
    import zlib
    with open(png, "rb") as f:
        b = f.read()
    pw = struct.unpack(">I", b[16:20])[0]
    idat, p = b"", 8
    while p < len(b):
        n, typ = struct.unpack(">I", b[p:p + 4])[0], b[p + 4:p + 8]
        if typ == b"IDAT":
            idat += b[p + 8:p + 8 + n]
        p += 12 + n
    raw = zlib.decompress(idat)
    stride = 1 + pw * 3
    rows = bytearray()
    for y in range(h):
        line = raw[y * stride + 1: y * stride + 1 + w * 3]
        big = b"".join(line[x * 3:x * 3 + 3] * k for x in range(w))
        for _ in range(k):
            rows += b"\0" + big

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(out, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w * k, h * k, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(rows))) + chunk(b"IEND", b""))
    return out


def crops():
    """Re-make the HUD crops from the PNGs of the last run (no emulator)."""
    for f in sorted(os.listdir(OUT)):
        if f.endswith(".png") and not f.endswith("-hud4x.png"):
            crop(os.path.join(OUT, f), os.path.join(OUT, f[:-4] + "-hud4x.png"))


def snap(t, tag):
    tag = (VARIANT + "-" if VARIANT else "") + tag
    png = os.path.join(OUT, "%s.png" % tag)
    t.shot(png)
    crop(png, os.path.join(OUT, "%s-hud4x.png" % tag))
    tiles = t.mem(0x06010000 + 0x50 * 32, 0x30 * 32)   # OBJ tiles 0x50-0x7F, hashed only
    cells = {"0x%02X" % (0x50 + i): hashlib.sha1(tiles[i * 32:(i + 1) * 32]).hexdigest()[:8]
             for i in list(range(0, 0x0C)) + list(range(0x20, 0x2C))}
    return {"tag": tag, "png": os.path.relpath(png, ROOT), "oam": oam_rows(t.mem(OAM, 48)),
            "next_oam_slot": t.read(NEXT, 8), "box": list(t.mem(BOX, 6)), "energy": t.read(ENERGY, 16),
            "max_energy": t.read(MAXEN, 16), "low_health": t.read(LOWHP, 8), "tile_sha1_8": cells}


def run():
    res = {"arrival": ARRIVAL, "shots": []}
    t = T.Tracer(IMG, os.path.join(OUT, "tmp"), timeout=58)
    try:
        t.cmd("reset")
        _, met = t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
        t.run(60)
        res["in_game"] = bool(met)
        if VARIANT == "missiles":         # test: give Samus missiles and power bombs, and low energy
            t.write(WEAPONS, 8, t.read(WEAPONS, 8) | 0x21)
            t.write(ENERGY + 4, 16, 37)
            t.write(ENERGY + 6, 16, 50)
            t.write(ENERGY + 8, 8, 5)
            t.write(ENERGY + 9, 8, 10)
            t.write(ENERGY, 16, 25)
            t.run(4)
        res["frame"] = t.frame()
        res["shots"].append(snap(t, "0-fusion"))
        if VARIANT == "plain":
            raise StopIteration
        t.write(BOX + 1, 8, 0)
        for hp, mp in PAIRS:
            t.write(BOX + 2, 16, hp)
            t.write(BOX + 4, 16, mp)
            t.write(BOX, 8, 1)
            t.run(4)
            s = snap(t, "hp%d-mp%d" % (hp, mp))
            s["hp"], s["mp"] = hp, mp
            res["shots"].append(s)
        t.write(BOX, 8, 0)
        t.run(4)
        res["shots"].append(snap(t, "9-fusion-again"))
        res["end_mode"] = t.read(F_MODE, 16)
    except StopIteration:
        pass
    finally:
        t.close()
    with open(os.path.join(OUT, "run%s.json" % ("-" + VARIANT if VARIANT else "")), "w") as f:
        json.dump(res, f, indent=1)
    for s in res["shots"]:
        print(s["tag"], "box", s["box"], "next", s["next_oam_slot"], "energy", s["energy"], "low", s["low_health"])
        for r in s["oam"][:5]:
            print("   ", r)
    return res


if __name__ == "__main__":
    {"build": build, "run": run, "crops": crops}[sys.argv[1]]()
