#!/usr/bin/env python3
"""What Aria itself does when Soma is hurt and when he dies (docs/design/m4-soma-life.md 2 and 3): the yardstick.

    python3 tools/spikes/soma-life/aria_measure.py

A check image that cold-boots into the castle corridor 00-00 (Soma native, no hero units). He walks RIGHT into the
enemies there. Logged every frame: his HP, the player entity's animation (index in Aria's list, vanilla 0x08639660),
the frame number in his OBJ block (found by comparing VRAM with the page data), the entity's x and y, and whether his
two OAM parts are drawn and in which OBJ mode. After the first hit the keys are released and 150 frames are logged
(hurt frames, knockback distance, the blink). Then his HP is set to 1 and he walks on: the death, with a screenshot
every 4 frames. Output: build/soma-life/aria-measure/.
"""
import json
import os

import sl

ENT, HP = 0x020004E4, 0x0201327A


def main():
    img, info = sl.C.build_variant("aria-corridor", units="all", cold_boot_arrival="aria:castle-corridor-00-00")
    out = os.path.join(sl.OUT, "aria-measure")
    os.makedirs(out, exist_ok=True)
    t = sl.F.tracer(img, out)
    lst_a = sl.aria_addr(0x08639660)
    pages = sl.aria_addr(0x081604A8)
    rows, shots = [], []
    cache = {}

    def frame_no():
        got = bytes(t.mem(0x06017600, 0x100)) + bytes(t.mem(0x06017A00, 0x100)) + bytes(t.mem(0x06017300, 0x100))
        for n in range(148):
            if n >> 2 not in cache:
                cache[n >> 2] = bytes(t.mem(pages + (n >> 2) * 0x2004 + 4, 0x2000))
            pg = cache[n >> 2]
            b = (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000
            if got == pg[b + 0x200:b + 0x300] + pg[b + 0x400:b + 0x500] + pg[b + 0x800:b + 0x900]:
                return n
        return None

    def log(tag, f):
        a = int.from_bytes(t.mem(ENT + 0x68, 4), "little")
        e = bytes(t.mem(ENT, 0x80))
        parts = [x for x in sl.oam_on_screen(t) if x[3] in (0x390, 0x398)]
        oam = bytes(t.mem(0x07000000, 128 * 8))
        mode = None
        for i in range(128):
            if int.from_bytes(oam[i * 8 + 4:i * 8 + 6], "little") & 0x3FF == 0x390:
                mode = (oam[i * 8 + 1] >> 2) & 3
                break
        row = {"tag": tag, "f": f, "hp": t.read(HP, 16), "anim": ptrs.index(a) if a in ptrs else None,
               "frame": frame_no(), "x": int.from_bytes(e[0x40:0x44], "little", signed=True) / 65536.0,
               "y": int.from_bytes(e[0x44:0x48], "little", signed=True) / 65536.0, "parts": len(parts),
               "objmode": mode, "gs": t.read(0x02000010, 8), "sub": t.read(0x02000011, 8)}
        rows.append(row)
        return row

    try:
        t.until(3000, 0x02000010, 8, "==", 4)
        t.run(60)
        lst = t.mem(lst_a, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        hp0 = t.read(HP, 16)
        t.keys("RIGHT")
        for f in range(900):
            t.run(1)
            if t.read(HP, 16) < hp0:
                break
        t.keys("none")
        print("first hit after", f, "frames; HP", hp0, "->", t.read(HP, 16))
        for f in range(150):
            log("hurt", f)
            if f < 60 and f % 3 == 0:
                shots.append(t.pixels())
            t.run(1)
        sl.sheet(shots, os.path.join(out, "hurt-sheet.png"), cols=5)
        shots = []
        t.write(HP, 16, 1)
        t.keys("RIGHT")
        for f in range(900):
            t.run(1)
            if t.read(HP, 16) == 0 or t.read(HP, 16) > 0x7FFF:
                break
        print("killing hit after", f, "more frames")
        t.keys("none")
        for f in range(420):
            r = log("death", f)
            if f % 6 == 0 and len(shots) < 60:
                shots.append(t.pixels())
            t.run(1)
            if r["gs"] != 4 and f > 30:
                break
        for i in range(0, len(shots), 30):
            sl.sheet(shots[i:i + 30], os.path.join(out, "death-sheet-%d.png" % (i // 30)), cols=6)
    finally:
        t.close()
    with open(os.path.join(out, "rows.json"), "w") as fh:
        json.dump(rows, fh)
    prev = None
    for r in rows:
        key = (r["tag"], r["anim"], r["frame"], r["hp"], r["parts"], r["objmode"], r["gs"], r["sub"])
        if key != prev:
            print(r)
            prev = key


if __name__ == "__main__":
    main()
