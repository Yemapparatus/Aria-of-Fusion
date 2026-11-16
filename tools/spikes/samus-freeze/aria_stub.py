#!/usr/bin/env python3
"""samus-freeze spike 1: what Aria does with an enemy whose update does not run (docs/design/m7-samus-freeze.md 2).

The freeze is built by putting a stub in a frozen enemy's update pointer (entity +0), which cvaos sub_08000B64 calls
for every live slot; its draw (+4) is called from the same loop's second pass and is left alone. Before building on
that, this spike measures, with Aria's own do-nothing update (vanilla 0x08000F38, EntityUpdateNothing) in the
pointer of one live enemy:

  * whether it still moves (its room position), keeps its hitbox-table index (+0x73) and its entry;
  * whether its contact still hurts her (her energy while she stands in it), against the same contact unstubbed;
  * whether her beam still hurts it, and what a hit leaves in its flash counter (+0x2D) and +0x72 (Aria's
    "the player's attack cannot reach me" bit 2) when nothing of its own runs afterwards;
  * its enemy id (+0x36), var A (+0x30), own palette row (+0x2C) and drawn palette field (+0x5A bits 3-6),
    against the rows its OAM entries are drawn with.

    python3 tools/spikes/samus-freeze/aria_stub.py [sector-room ...]     (default 00-06 00-10)

Output: build/samus-freeze/stub/*.json and screenshots. Spikes are evidence, not the build.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-castle"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-freeze", "stub")
TABLE = 0x03001A58


def aria(addr):
    return int(subprocess.check_output([sys.executable, os.path.join(ROOT, "tools", "layout.py"), "aria",
                                        "0x%08X" % addr]).decode().strip(), 16)


def s8(v):
    return v - 0x100 if v & 0x80 else v


def ent_of(slot):
    return L.P0 + slot * 0x84


def snap(t, slot):
    ent = ent_of(slot)
    d = t.mem(ent, 0x84)
    cam = (t.read(L.CAM_X, 16), t.read(L.CAM_Y, 16))
    idx = d[0x73]
    box = t.mem(TABLE + 8 * idx, 8)
    return {"upd": "0x%08X" % int.from_bytes(d[0:4], "little"), "hp": int.from_bytes(d[0x34:0x36], "little",
                                                                                    signed=True),
            "x": int.from_bytes(d[0x42:0x44], "little", signed=True) + cam[0],
            "y": int.from_bytes(d[0x46:0x48], "little", signed=True) + cam[1],
            "id36": d[0x36], "varA": d[0x30] | d[0x31] << 8, "pal2C": d[0x2C], "f5A": d[0x5A],
            "row5A": (d[0x5A] >> 3) & 15, "f2D": d[0x2D], "f72": d[0x72], "i73": idx, "entry": list(box),
            "state": d[0x0A], "f58": d[0x58], "f59": d[0x59], "parent1C": "0x%08X" % int.from_bytes(d[0x1C:0x20],
                                                                                                 "little")}


def rows_drawn(t):
    return sorted({o["pal"] for o in L.oam(t)})


def contact(t, slot, frames=60):
    """Stand her in the enemy's box (its middle) for `frames` and count the frames her energy fell."""
    ent = ent_of(slot)
    t.write(L.EQ, 16, 900)
    falls = 0
    e0 = t.read(L.EQ, 16)
    for f in range(frames):
        b = snap(t, slot)
        t.write(L.SD + 0x16, 16, (b["x"] + 64) * 4)
        t.write(L.SD + 0x18, 16, (b["y"]) * 4)
        t.write(L.SD + 0x1A, 16, 0)
        t.write(L.SD + 0x1C, 16, 0)
        t.run(1)
        e = t.read(L.EQ, 16)
        if e < e0:
            falls += 1
        e0 = e
        t.write(ent + 0x34, 16, max(t.read(ent + 0x34, 16), 1))
    return {"frames her energy fell": falls, "energy now": t.read(L.EQ, 16)}


def shoot(t, slot, frames=60):
    """Fire her plain beam at it from 60 px away, level with its middle; HP and flash over the frames."""
    ent = ent_of(slot)
    b = snap(t, slot)
    left = b["x"] > 110
    hx, face = (b["x"] - 60, 0x10) if left else (b["x"] + 60, 0x20)
    ent_box = b["entry"][4:8]
    mid = b["y"] + s8(ent_box[1]) + ent_box[3] // 2
    trace = []
    for f in range(frames):
        t.write(L.SD + 0x16, 16, (hx + 64) * 4)
        t.write(L.SD + 0x18, 16, (mid + 21) * 4)
        t.write(L.SD + 0x1A, 16, 0)
        t.write(L.SD + 0x1C, 16, 0)
        t.write(L.SD + 0x12, 16, face)
        t.write(L.EQ, 16, 900)
        t.write(L.EQ + 0x0A, 8, 0)
        t.cmd("keys B" if f % 8 == 0 else "keys none")
        t.run(1)
        s = snap(t, slot)
        trace.append((f, s["hp"], s["f2D"], s["f72"], s["row5A"]))
    t.cmd("keys none")
    return trace


def probe(t, sec, rm):
    res = {"room": "%02d-%02d" % (sec, rm)}
    live = [e for e in L.entities(t, alive_only=True)]
    res["live"] = [dict(snap(t, e["slot"]), slot=e["slot"]) for e in live]
    res["rows drawn"] = rows_drawn(t)
    if not live:
        return res
    slot = live[0]["slot"]
    res["slot"] = slot
    ent = ent_of(slot)
    # its own motion and contact, unstubbed
    p = []
    for f in range(30):
        t.run(1)
        s = snap(t, slot)
        p.append((s["x"], s["y"], s["i73"]))
    res["moving, its own update"] = p
    res["contact, its own update"] = contact(t, slot)
    # stubbed
    nothing = aria(0x08000F38) | 1
    orig = t.read(ent, 32)
    res["orig update"] = "0x%08X" % orig
    t.write(ent, 32, nothing)
    p = []
    for f in range(60):
        t.run(1)
        s = snap(t, slot)
        p.append((s["x"], s["y"], s["i73"], s["entry"]))
    res["stubbed: position, +0x73, entry over 60 frames"] = p
    # move her away for the contact test baseline
    res["contact, stubbed"] = contact(t, slot)
    res["shot, stubbed (frame, hp, +0x2D, +0x72, row)"] = shoot(t, slot)
    # the frozen row in its palette field
    s = snap(t, slot)
    t.write(ent + 0x5A, 8, (s["f5A"] & ~0x78) | (14 << 3))
    t.run(2)
    res["rows drawn with +0x5A row 14"] = rows_drawn(t)
    res["after"] = snap(t, slot)
    t.shot(os.path.join(OUT, "%02d-%02d-row14.png" % (sec, rm)))
    t.write(ent, 32, orig)
    t.run(30)
    res["after restoring its update"] = snap(t, slot)
    return res


def main():
    os.makedirs(OUT, exist_ok=True)
    rooms = [tuple(int(v) for v in a.split("-")) for a in sys.argv[1:]] or [(0, 6), (0, 10)]
    img, _ = L.build("freeze-stub", "samus")
    s = L.Sess(img, OUT, "stub", timeout=120)
    res = {}
    try:
        if not L.wait_play(s.t, True):
            raise SystemExit("never reached play")
        for sec, rm in rooms:
            if not L.goto(s, True, sec, rm, 120, 120):
                res["%02d-%02d" % (sec, rm)] = "not reached"
                continue
            s.t.write(0x0201327A, 16, 900)
            s.t.write(L.SD + 5, 8, 0xFF)
            L.give_kit(s.t)
            s.t.run(40)
            r = probe(s.t, sec, rm)
            res[r["room"]] = r
            print(json.dumps({k: v for k, v in r.items() if k != "live"}, default=str)[:3000])
    finally:
        s.close()
    L.dump(os.path.join(OUT, "stub.json"), res)


if __name__ == "__main__":
    main()
