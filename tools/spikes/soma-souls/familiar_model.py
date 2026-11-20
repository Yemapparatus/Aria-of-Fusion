#!/usr/bin/env python3
"""soma-souls spike (lane O2d of round 5, docs/design/m8-soma-souls.md 32-34): the familiars' model
(tools/emu_checks/_familiar.py, which the station's checks use) against Aria's measured runs of blue_soul.py.
Aria's chance is not the station's: where Aria's next state shows its draw (a seek begun, a point's height), the model
takes it from the run; everything else (every place, move, angle, count, frame and box) the model computes and the run
must equal.

    python3 tools/spikes/soma-souls/familiar_model.py imp build/soma-combat/blue-22Z/blue.json [more runs]
    python3 tools/spikes/soma-souls/familiar_model.py al  build/soma-combat/blue-23Z/blue.json
    python3 tools/spikes/soma-souls/familiar_model.py de  build/soma-combat/blue-24Z/blue.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import _familiar as M  # noqa: E402

ENT0, ENT_SIZE = 0x020004E4, 0x84
UPD = {"imp": "8310AD", "al": "8314AD", "de": "830239"}
OAMS = [0, 0, 0, 0]                # full-size entries compared, growing ones, full-size differing, growing differing


def ents_of(row):
    """The dumped entities of a row (--mem ADDR:84), by address: (x16, y16, hp)."""
    out = {}
    for k, v in row.get("mem", {}).items():
        b = bytes.fromhex(v)
        if len(b) >= 0x48:
            out[int(k, 16)] = (int.from_bytes(b[0x40:0x44], "little", signed=True),
                               int.from_bytes(b[0x44:0x48], "little", signed=True),
                               int.from_bytes(b[0x34:0x36], "little", signed=True))
    return out


def player16(r):
    return round(r["x"] * 65536), round(r["y"] * 65536)


def imp(ar, d):
    tr = d["track"]
    rows = [(r, [e for e in r["full"] if e["upd"].endswith(UPD["imp"])]) for r in tr]
    bad, n = [], 0
    for i in range(1, len(rows)):
        (r0, e0), (r1, e1) = rows[i - 1], rows[i]
        if not e0 or not e1 or e0[0]["st"] == 6 or e1[0]["st"] == 6:
            continue
        a, b = e0[0], e1[0]
        s = {"state": a["st"], "d": a["d"], "x": a["x16"], "y": a["y16"],
             "vx": round(a["vx"] * 65536), "vy": round(a["vy"] * 65536), "right": 1 if a["flip"] & 0x40 else 0,
             "t": 0, "tgt": a["e30"], "off": b["e34"] >> 16}
        px, py = player16(r1)
        ents = ents_of(r0)

        def rnd(salt, nxt=b["st"], cur=a["st"], off=b["e34"] >> 16):
            if salt == 23:
                return -off - 16
            return 0 if nxt == 4 and cur in (2, 3) else 0xFF

        def target(t, s_):
            if t == "choose":
                return b["e30"]
            if t not in ents:
                return 0, 0, False
            x, y, hp = ents[t]
            return x, y, hp > 0
        s2 = M.imp_step(ar, s, (px, py - (40 << 16)), rnd, target)
        got = (b["st"], b["d"], b["x16"], b["y16"], 1 if b["flip"] & 0x40 else 0)
        exp = (s2["state"], s2["d"], s2["x"], s2["y"], s2["right"])
        n += 1
        if got != exp:
            bad.append((r1["f"], got, exp))
    return n, bad


def al(ar, d):
    tr = d["track"]
    rows = [(r, [e for e in r["full"] if e["upd"].endswith(UPD["al"])]) for r in tr]
    bad, n = [], 0
    for i in range(1, len(rows)):
        (r0, e0), (r1, e1) = rows[i - 1], rows[i]
        if not e0 or not e1:
            continue
        a, b = e0[0], e1[0]
        rot, spin = a["e2c"] & 0xFFFF, M.s16(a["e2c"] >> 16)
        s = {"state": a["st"], "d": a["d"], "x": a["x16"], "y": a["y16"], "vx": round(a["vx"] * 65536),
             "vy": round(a["vy"] * 65536), "rot": rot, "spin": spin, "scale": a["e28"],
             "right": 1 if a["flip"] & 0x40 else 0, "tgt": a["e30"], "off": b["e34"] >> 16, "boxon": 0,
             "bx": 0, "by": 0}
        px, py = player16(r1)
        ents = ents_of(r0)

        def rnd(salt, nxt=b["st"], cur=a["st"], off=b["e34"] >> 16):
            if salt == 23:
                return -off
            return 0 if nxt == 4 and cur in (2, 3) else 0x7F

        def target(t, s_):
            if t == "choose":
                return b["e30"]
            if t not in ents:
                return 0, 0, False
            x, y, hp = ents[t]
            return x, y, hp > 0
        if b["st"] == 6 and a["st"] < 6:
            s["state"] = 6                     # the upkeep (R again): state 6 before the switch
        s2 = M.al_step(ar, s, (px, py - (40 << 16)), rnd, target)
        got = (b["st"], b["d"], b["x16"], b["y16"], b["e2c"] & 0xFFFF, b["e28"])
        exp = (s2["state"], s2["d"], s2["x"], s2["y"], s2["rot"], s2["scale"])
        if b["st"] == 5:
            bx = b["box"]
            # Aria's box (its flip negates x; sub_080415A8 mirrors it back): its middle about it
            mid = (-(bx[0] + 10) if b["flip"] & 0x40 else bx[0] + 10, bx[1] + 10)
            got += (mid, not (b["f72"] & 2))
            exp += ((s2["bx"], s2["by"]), True)
        # its OAM matrix (Aria's own, +0x58 & 31) as the hardware holds it this frame: the frame before's angle and scale
        m = str(a["flip"] & 0x1F)
        if m in r1.get("mtx", {}):
            got += (r1["mtx"][m],)
            exp += (M.matrix(ar, rot, a["e28"], a["flip"] & 0x40),)
        # its two 32 x 32 parts (sprite 0x08237AFC frame 0: (-16, -31), (-16, -1)), affine, not double size: each
        # entry's middle the model's (the frame before's place, angle and scale); counted apart (Aria's drawing routine
        # through 0x03004560 is not read: lane O2c found growing frames 1 px off)
        ents = sorted((o["x"] - 512 if o["x"] >= 256 else o["x"], o["y"] - 256 if o["y"] >= 160 else o["y"])
                      for o in r1["oam"] if (o["a0"] & 0x300) == 0x100 and o["shape"] == 0 and o["size"] == 2)
        if ents and a["st"]:
            want = sorted((mx - 16, my - 16) for mx, my in (
                M.mid_of(ar, a["x16"], a["y16"], rot, a["e28"], a["flip"] & 0x40, 0, -15),
                M.mid_of(ar, a["x16"], a["y16"], rot, a["e28"], a["flip"] & 0x40, 0, 15)))
            OAMS[0 if a["e28"] == 0x10000 else 1] += 1
            if ents != want:
                OAMS[2 if a["e28"] == 0x10000 else 3] += 1
                if a["e28"] == 0x10000:
                    bad.append((r1["f"], ents, want))
        n += 1
        if got != exp:
            bad.append((r1["f"], got, exp))
    return n, bad


def de(ar, d):
    """Death's sickles, slot by slot: each new one's first frame (scale 0x2000, its angle its heading + its spin, at a
    whole pixel 32 px about the main's), then every step the model's; the main's count (a sickle every 56 frames from
    the 8th)."""
    tr = d["track"]
    bad, n, made, age = [], 0, [], {}
    for i in range(1, len(tr)):
        r0, r1 = tr[i - 1], tr[i]
        prev = {e["slot"]: e for e in r0["full"] if e["upd"].endswith(UPD["de"])}
        main = [e for e in r1["full"] if e["upd"].endswith("830519")]
        ents = ents_of(r0)
        for b in (e for e in r1["full"] if e["upd"].endswith(UPD["de"])):
            k = b["slot"]
            a = prev.get(k)
            right = 1 if b["flip"] & 0x40 else 0
            spin = 0x900 if right else -0x900
            if b["st"] == 1 and b["e28"] == 0x2000 and (not a or a["e28"] != 0x2000 or a["st"] != 1):
                made.append(r1["f"])
                age[k] = 0
                mx = main[0]["x16"] >> 16 if main else None
                my = main[0]["y16"] >> 16 if main else None
                got = (b["e2c"] & 0xFFFF, b["x16"] & 0xFFFF, b["y16"] & 0xFFFF,
                       -32 <= (b["x16"] >> 16) - mx < 32, -32 <= (b["y16"] >> 16) - my < 32, M.s16(b["e2c"] >> 16))
                exp = ((b["e34"] + spin) & 0xFFFF, 0, 0, True, True, spin)
                n += 1
                if got != exp:
                    bad.append((r1["f"], got, exp))
                continue
            if not a or a["st"] not in (1, 2, 3):
                continue
            s = {"st": a["st"], "age": age.get(k, 0), "x": a["x16"], "y": a["y16"], "rot": a["e2c"] & 0xFFFF,
                 "head": a["e34"] & 0xFFFF, "right": right, "sc": a["e28"] // 0x2000, "spd": a["e1c"] // 0x2000,
                 "d": a["d"], "tgt": a["e30"]}

            def target(t, ents=ents):
                if t not in ents:
                    return 0, 0, False
                x, y, hp = ents[t]
                return x, y, hp > 0
            s2 = M.de_sickle_step(ar, s, target, lambda s_, b=b: b["e30"])
            age[k] = s2["age"]
            got = (b["st"], b["x16"], b["y16"], b["e2c"] & 0xFFFF, b["e34"] & 0xFFFF, b["e28"], b["e1c"], b["d"],
                   b["fr65"])
            exp = (4 if M.de_off(s2["x"] >> 16, s2["y"] >> 16) else s2["st"], s2["x"], s2["y"], s2["rot"], s2["head"],
                   s2["sc"] * 0x2000, s2["spd"] * 0x2000, s2["d"], M_DE_FRAMES[min(s2["age"], M.DE_ANIM_END)])
            OFF[0] += b["st"] == 4
            if b["st"] in (2, 3):
                got += (b["box"], not (b["f72"] & 2))
                exp += ([-8, -8, 16, 16], True)
            n += 1
            if got != exp:
                bad.append((r1["f"], got, exp))
    print("  sickles made on frames %r, %d left the screen" % (made, OFF[0]))
    OFF[0] = 0
    return n, bad


OFF = [0]
# Death's sickle sprite 0x08237770, animation 0 (read): frames 0 (2 counts), 1-6 (4 each): its frame by count
M_DE_FRAMES = [0] * 2 + [f for f in range(1, 7) for _ in range(4)]


def main():
    kind = sys.argv[1]
    rom = open(C.rom("aria"), "rb").read()
    ar = M.Arith(rom, M.SINE_ARIA)
    for p in sys.argv[2:]:
        d = json.load(open(p))
        n, bad = {"imp": imp, "al": al, "de": de}[kind](ar, d)
        print("%s: %d steps compared, %d differ" % (p, n, len(bad)))
        for b in bad[:12]:
            print("  frame %d: Aria %r, model %r" % b)
        if kind == "al":
            print("  OAM entries: %d full-size frames (%d differ), %d growing or shrinking (%d differ)" % (OAMS[0], OAMS[2], OAMS[1], OAMS[3]))
            OAMS[:] = [0, 0, 0, 0]


if __name__ == "__main__":
    main()
