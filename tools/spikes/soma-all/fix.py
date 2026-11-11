#!/usr/bin/env python3
"""soma-fix checks (TEST ONLY): measurements for the soma-all repairs that run.py's per-frame log cannot show.

    SOMA_BASE=mars python3 tools/spikes/soma-all/fix.py fade      # door fade: OBJ palette row 0 vs BG palette, per frame
    python3 tools/spikes/soma-all/fix.py copies                    # tile copies vs frames drawn and frame changes
    SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/fix.py flash    # hurt flash in the palette RAM
    SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/fix.py death    # killing hit: pose, game mode, restore
    SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/fix.py freeze   # a freeze request poked through the table
    SOMA_ARRIVAL=md-s1-elev-md python3 tools/spikes/soma-all/fix.py fall    # Soma put below the room's bottom edge
    python3 tools/spikes/soma-all/fix.py stalebox                  # mailbox left over after Fusion clears IWRAM

fade, copies, hud, death, fall, savepad and stalebox end with a verdict ("pass", and the exit status is 1 on a fail);
flash, freeze and survey are measurements to read. Every check also requires a clean save-chip trace.

Uses run.py's images (build it first with run.py build). Each session is under 60 s. Writes build/<SOMA_OUT>/fix-*.json
and screenshots. Only reads and writes RAM through tools/sram_trace.py; no ROM bytes are written anywhere.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R  # noqa: E402

T = R.T
PAL_BG, PAL_OBJ = 0x05000000, 0x05000200
A_COPIES, A_FRAME, A_DRAWN = 0x0300607E, 0x03006073, 0x03006078


def lum(words):
    """Sum of the 5-bit channels of BGR555 colours 1..15 (a brightness figure)."""
    return sum((c & 31) + (c >> 5 & 31) + (c >> 10 & 31) for c in words[1:16])


def pal(t, base):
    m = t.mem(base, 32)
    return [m[i] | m[i + 1] << 8 for i in range(0, 32, 2)]


def boot(t, soma=True):
    t.cmd("reset")
    t.frames(900, [(R.F_MODE, 16)], (R.F_MODE, 16, "==", 1))
    t.run(30)
    if soma:
        t.write(R.FLAG, 8, 1)
        t.write(R.FLAG + 0x22, 8, 7)


def out(name):
    return os.path.join(R.OUT, "fix-%s-%s" % (name, R.TAG))


def fade(t):
    """Walk out through the left exit; per frame the OBJ row 0 and BG row 0 brightness, the room and mode."""
    boot(t)
    rows = []
    t.keys("LEFT")
    for f in range(420):
        t.run(1)
        rows.append({"f": f, "obj": lum(pal(t, PAL_OBJ)), "bg": lum(pal(t, PAL_BG)), "room": t.read(R.F_ROOM, 8),
                     "mode": t.read(R.F_MODE, 16), "x": t.read(R.X, 16)})
        if f % 6 == 0 and 250 <= f <= 400:
            t.shot(out("fade") + "-%03d.png" % f)
    return {"rows": rows}


def copies(t):
    """Tile copies against frames drawn and against changes of the drawn frame."""
    boot(t)
    seen, changes, last = [], 0, None
    c0, d0 = t.read(A_COPIES, 16), t.read(A_DRAWN, 16)
    for keys, n in [("none", 60), ("LEFT", 60), ("none", 40), ("A", 30), ("none", 40), ("B", 2), ("none", 40)]:
        t.keys(keys)
        for _ in range(n):
            t.run(1)
            fr = t.read(A_FRAME, 8)
            if fr != last:
                changes += 1
                last = fr
            seen.append(fr)
    return {"copies": t.read(A_COPIES, 16) - c0, "drawn": t.read(A_DRAWN, 16) - d0, "frame_changes": changes,
            "frames": len(seen)}


def flash(t):
    """Move sprite 1 onto him (as run.py's hit), then log OBJ row 0 brightness and the invincibility timer."""
    boot(t)
    R.run_keys(t, [("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10), ("spr 1 0", 1)], [])
    rows = []
    for f in range(40):
        t.run(1)
        rows.append({"f": f, "obj": lum(pal(t, PAL_OBJ)), "inv": t.read(R.INV, 8), "hp": t.read(0x03006030, 16),
                     "fc": t.read(0x03000BE5, 8)})
        if f in (2, 3, 4, 5):
            t.shot(out("flash") + "-%d.png" % f)
    return {"rows": rows, "ref": lum([0] + [0] * 15)}


def death(t):
    """HP to 1, sprite 1 onto him; log pose, flag, mode, room, energy, HP, OBJ brightness until the restore."""
    boot(t)
    R.run_keys(t, [("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10), ("hp1", 1),
                   ("spr 1 0", 1)], [])
    rows = []
    for f in range(700):
        t.run(1)
        rows.append({"f": f, "pose": t.read(R.POSE, 8), "on": t.read(R.FLAG, 8), "mode": t.read(R.F_MODE, 16),
                     "room": t.read(R.F_ROOM, 8), "energy": t.read(R.ENERGY, 16), "hp": t.read(0x03006030, 16),
                     "dying": t.read(R.FLAG + 0x39, 8), "ride": t.read(R.FLAG + 0x26, 8),
                     "obj": lum(pal(t, PAL_OBJ)), "x": t.read(R.X, 16), "y": t.read(R.Y, 16)})
        if f in (5, 30, 60, 90, 120, 150, 200, 260, 400, 650):
            t.shot(out("death") + "-%03d.png" % f)
    return {"rows": rows}


def freeze(t):
    """A freeze request: write Fusion energy down by 10 and call nothing; instead the test sets the request the way
    Fusion's sprite code leaves it: energy lowered, then SamusSetPose(FROZEN_REQUEST) through the patched word is not
    reachable from the tracer, so the test pokes Soma's own frozen counter and pose as soma_set_pose would."""
    boot(t)
    t.run(20)
    t.write(R.FLAG + 0x38, 8, 80)
    rows = []
    t.keys("LEFT")
    for f in range(100):
        t.run(1)
        rows.append({"f": f, "pose": t.read(R.POSE, 8), "x": t.read(R.X, 16), "frozen": t.read(R.FLAG + 0x38, 8),
                     "obj": lum(pal(t, PAL_OBJ))})
        if f in (10, 90):
            t.shot(out("freeze") + "-%d.png" % f)
    return {"rows": rows}


def fall(t):
    """Wait for the ride-in to end, walk off, then put him 2 blocks below the room's bottom edge."""
    boot(t)
    t.run(250)
    t.keys("RIGHT")
    t.run(3)
    t.keys("none")
    t.run(20)
    h = t.read(0x030000A2, 16)
    t.write(R.X, 16, t.read(R.X, 16) + 200)
    t.write(R.Y, 16, h * 64 + 128)
    rows = []
    for f in range(120):
        t.run(1)
        rows.append({"f": f, "y": t.read(R.Y, 16), "x": t.read(R.X, 16), "room": t.read(R.F_ROOM, 8),
                     "grounded": t.read(R.FLAG + 2, 8), "pose": t.read(R.POSE, 8)})
    return {"room_height_blocks": h, "rows": rows}


def hud(t):
    """HUD label tiles (0x50-0x52 ENERGY, 0x58-0x59 missile icon): as Samus, as Soma, as Soma with Fusion's weapon
    highlight byte set to missiles (gSamusData +8 = 1, what holding R sets for Samus), and after the flag is cleared."""
    def tiles():
        return [t.mem(0x06010000 + n * 32, 32).hex() for n in (0x50, 0x51, 0x52, 0x58, 0x59)]
    boot(t, soma=False)
    t.run(10)
    samus = tiles()
    t.write(R.FLAG, 8, 1)
    t.run(10)
    soma = tiles()
    t.write(R.SD + 8, 8, 1)
    t.run(10)
    soma_hl = tiles()
    t.shot(out("hud") + "-highlight.png")
    t.write(R.SD + 8, 8, 0)
    t.write(R.FLAG, 8, 0)
    t.run(10)
    back = tiles()
    t.shot(out("hud") + "-back.png")
    return {"labels_replaced": soma != samus, "highlight_ignored": soma_hl == soma,
            "restored": back == samus, "samus": samus, "soma": soma, "soma_highlight": soma_hl, "back": back}


def stalebox(t):
    """soma-fix-verify: Samus is the hero (flag clear) and Fusion has cleared its IWRAM (the unit's state and the
    saved label tiles read 0), but the HUD mailbox at 0x03007FE0 still holds what Soma's HUD left: seen after a
    Fusion-level soft reset (A+B+START+SELECT) in a cold-boot test image, where the mailbox kept 01 01 .. 2E. Fusion's
    ENERGY label and missile icon must stay as they are."""
    def tiles():
        return [t.mem(0x06010000 + n * 32, 32).hex() for n in (0x50, 0x51, 0x52, 0x58, 0x59)]
    boot(t, soma=False)
    t.run(5)
    before = tiles()
    for a, v in ((0, 1), (1, 1), (2, 0x40), (3, 1), (4, 0x78), (6, 0x2E)):
        t.write(0x03007FE0 + a, 8, v)
    t.run(10)
    after = tiles()
    return {"labels_kept": after == before, "before": before, "after": after}


def verdict(name, res):
    """True or False for the checks with a pass rule, None for the measurements."""
    if name == "fade":
        dark = [r for r in res["rows"] if r["bg"] == 0]
        return bool(dark) and all(r["obj"] == 0 for r in dark)
    if name == "copies":
        return res["copies"] <= res["frame_changes"] + 2 and res["copies"] < res["frames"] // 2
    if name == "hud":
        # ENERGY's three tiles must come back exactly. The missile icon (0x58, 0x59) is redrawn by Fusion's own
        # HudUpdateGfx after the test's highlight poke, so it is reported (icon_restored) but not required.
        res["icon_restored"] = res["back"][3:] == res["samus"][3:]
        return res["labels_replaced"] and res["highlight_ignored"] and res["back"][:3] == res["samus"][:3]
    if name == "death":
        rows = res["rows"]
        m8 = [r["f"] for r in rows if r["mode"] == 8]
        return bool(m8) and any(r["f"] > m8[0] and r["mode"] == 1 and r["on"] == 0 for r in rows)
    if name == "fall":
        return res["rows"][-1]["y"] < res["room_height_blocks"] * 64
    if name == "savepad":
        return 0x35 in res["poses"] and 0xFD in res["lastreq"]
    if name == "stalebox":
        return res["labels_kept"]
    return None


def png_read(path):
    """8-bit RGB PNG (the tracer's screenshots) -> (w, h, rows of bytes)."""
    import struct
    import zlib
    data = open(path, "rb").read()
    pos, idat, w, h = 8, b"", 0, 0
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            w, h = struct.unpack(">II", body[:8])
        elif typ == b"IDAT":
            idat += body
        pos += 12 + n
    raw, bpp, stride, rows, prev = zlib.decompress(idat), 3, w * 3, [], bytearray(w * 3)
    for y in range(h):
        f, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b, c = prev[i], prev[i - bpp] if i >= bpp else 0
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    return w, h, rows


def png_write(path, w, h, rows):
    import struct
    import zlib
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + r for r in rows)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def survey(t):
    """Draw Aria animations FIRST..FIRST+31 (env SURVEY_FIRST) one after another through the test-only override
    (SomaState +0x3C), a screenshot of each after 8 frames, then one contact sheet (8 x 4 cells of 72 x 72 px) with
    each cell cut around his OAM position. For finding animations by eye, as port-soma-hero.md found the others."""
    first = int(os.environ.get("SURVEY_FIRST", "0"))
    boot(t)
    t.run(10)
    cells = []
    for a in range(first, first + 32):
        t.write(R.FLAG + 0x3C, 8, a + 1)
        t.run(8)
        path = out("survey") + "-%03d.png" % a
        t.shot(path)
        o = t.mem(0x07000000, 8 * 16)
        pos = None
        for i in range(16):
            a0, a1 = o[i * 8] | o[i * 8 + 1] << 8, o[i * 8 + 2] | o[i * 8 + 3] << 8
            if (a0 >> 14) == 1 and (a1 >> 14) == 3 and not a0 & 0x200:
                pos = ((a1 & 0x1FF), a0 & 0xFF)
                break
        cells.append((path, pos))
    t.write(R.FLAG + 0x3C, 8, 0)
    W_, H_ = 72, 72
    sheet = [bytearray(8 * W_ * 3) for _ in range(4 * H_)]
    for k, (path, pos) in enumerate(cells):
        w, h, rows = png_read(path)
        x0, y0 = pos if pos else (84, 44)
        x0, y0 = max(0, min(w - W_, x0 - 4)), max(0, min(h - H_, y0 - 4))
        cx, cy = (k % 8) * W_, (k // 8) * H_
        for y in range(H_):
            line = rows[y0 + y][x0 * 3:(x0 + W_) * 3]
            if y < 2 or y >= H_ - 1:
                line = bytes([255, 0, 0]) * W_
            sheet[cy + y][cx * 3:(cx + W_) * 3] = line
    png_write(out("survey") + "-sheet-%03d.png" % first, 8 * W_, 4 * H_, [bytes(r) for r in sheet])
    return {"first": first, "found": [p is not None for _, p in cells]}


def savepad(t):
    """Soma jumps onto the Sector 1 save pad (Fusion's landing request), saves, walks off (run.py savedo's keys)."""
    boot(t)
    log = []
    R.run_keys(t, [("none", 40), ("RIGHT", 60), ("none", 20), ("A", 10), ("RIGHT+A", 3), ("A", 5), ("none", 10), ("A", 30),
                   ("none", 120), ("A", 2), ("none", 300), ("A", 2), ("none", 200), ("LEFT", 40)], log)
    return {"poses": sorted(set(r["pose"] for r in log)), "lastreq": sorted(set(r["lastreq"] for r in log))}


def ownership(t, path):
    """Every save-chip store of the session classified with the project's own rules (tools/sram_trace.py classify,
    tools/savelayout.py): a store by Fusion's code outside Fusion's rows, or by an unknown writer, is a violation."""
    import savelayout
    t.save_trace(path)
    reads = t.reads()
    info = json.load(open(os.path.join(os.path.dirname(R.IMG), "combined.json")))
    own = T.classify(T.read_trace(path), T.writers(info), savelayout.load(), None, None, reads)
    return {k: own.get(k) for k in ("stores", "violations", "first_violations", "by_writer", "ok")}


def main(argv):
    name = argv[1]
    t = T.Tracer(R.IMG, os.path.join(R.OUT, "tmp"), timeout=58)
    try:
        res = globals()[name](t)
        t.shot(out(name) + "-end.png")
        res["save_chip"] = ownership(t, out(name) + "-trace.csv")
        v = verdict(name, res)
        if v is not None:
            res["pass"] = bool(v and res["save_chip"].get("ok"))
    finally:
        t.close()
    with open(out(name) + ".json", "w") as f:
        json.dump(res, f)
    return res


if __name__ == "__main__":
    r = main(sys.argv)
    print(json.dumps({k: v for k, v in r.items() if k != "rows"}))
    sys.exit(1 if r.get("pass") is False else 0)
