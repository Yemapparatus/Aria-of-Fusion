"""Measure Soma's movement numbers from the savestate made by boot_aria.py.

Each test reloads the control savestate (first room, flat floor), optionally grants ability souls, then plays a
per-frame key schedule while sampling the player entity (+0x40..+0x4F) and the BG1 camera (0x0200A098..).
Room position = screen position + camera (both 16.16).  Prints one JSON summary per test.  ~10 s in total.

Ability souls: owned nibbles at 0x02013392 (soul i -> byte i/2, low nibble for even i), equipped bit i at
0x02013396 (layout from DS gym.asm; which i is which soul is tested here).
"""
import json
import struct
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from emu import Emu, AOS_ROM, OUT, PLAYER

STATE = OUT + "/aria-control.state"
e = Emu(AOS_ROM)


def grant(mask):
    owned = bytearray(3)
    for i in range(6):
        if mask >> i & 1:
            owned[i // 2] |= 1 << (4 * (i & 1))
    e.cmd("writebytes 0x02013392 %s" % owned.hex())
    e.wr(0x02013396, 8, mask)


def sample(keys):
    r = e.cmd("step %s 1 0x%X 16 0x0200A098 8 0x%X 4 0x%X 1 0x%X 1" % (keys, PLAYER + 0x40, PLAYER + 0x10, PLAYER + 0x0A, PLAYER + 0x73))
    reg = [bytes.fromhex(x["hex"] if isinstance(x, dict) else x) for x in r["regions"]]
    sx, sy, vx, vy = struct.unpack("<iiii", reg[0])
    cx, cy = struct.unpack("<ii", reg[1])
    return {"x": (sx + cx) / 65536, "y": (sy + cy) / 65536, "vx": vx / 65536, "vy": vy / 65536,
            "flags": reg[2].hex(), "state": reg[3][0], "hb": reg[4][0]}


def hurtbox():
    slot = e.rd(PLAYER + 0x73, 8)
    b = e.rb(0x03001A58 + 8 * slot, 8)
    return {"hitbox": list(struct.unpack("<bbbb", b[:4])), "hurtbox": list(struct.unpack("<bbbb", b[4:]))}


def test(name, schedule, mask=0, settle=2, extra=None):
    e.cmd("loadstate " + STATE)
    grant(mask)
    for _ in range(settle):
        sample("none")
    s0 = sample("none")
    trace = [s0]
    boxes = {}
    for i, k in enumerate(schedule):
        s = sample(k)
        trace.append(s)
        if extra and i in extra:
            boxes[i] = dict(hurtbox(), state=s["state"], flags=s["flags"])
    y0, x0 = s0["y"], s0["x"]
    apex = min(t["y"] for t in trace)
    out = {"test": name, "mask": mask, "start": [x0, y0], "apex_px": round(y0 - apex, 2),
           "apex_frame": [t["y"] for t in trace].index(apex),
           "dx_px": round(trace[-1]["x"] - x0, 2), "end_dy": round(trace[-1]["y"] - y0, 2),
           "max_vy_down": max(t["vy"] for t in trace), "min_vy": min(t["vy"] for t in trace),
           "max_abs_vx": max(abs(t["vx"]) for t in trace), "states": sorted(set(t["state"] for t in trace))}
    if boxes:
        out["boxes"] = boxes
    return out, trace


R = []
idle = [None]
out, tr = test("idle-box", ["none"] * 3, extra={1})
R.append(out)
out, tr = test("walk-right-60", ["RIGHT"] * 60)
out["vx_series_tail"] = [round(t["vx"], 3) for t in tr[-3:]]
R.append(out)
out, tr = test("jump-full", ["A"] * 70, extra={10})
out["vy0"] = [round(t["vy"], 4) for t in tr[1:4]]
out["gravity_seq"] = [round(tr[i + 1]["vy"] - tr[i]["vy"], 4) for i in range(2, 8)]
R.append(out)
out, tr = test("jump-tap-1f", ["A"] + ["none"] * 60)
R.append(out)
out, tr = test("jump-hold-6f", ["A"] * 6 + ["none"] * 60)
R.append(out)
out, tr = test("jump-run-right", ["A+RIGHT"] * 50 + ["RIGHT"] * 20)
R.append(out)
out, tr = test("crouch", ["DOWN"] * 10, extra={8})
R.append(out)
# backdash with default ability button L (0x200)
out, tr = test("backdash-L", ["L"] * 2 + ["none"] * 40)
R.append(out)
# double jump candidates: each single ability bit, second A press near apex
for bit in range(6):
    sched = ["A"] * 24 + ["none"] * 2 + ["A"] * 40 + ["none"] * 30
    out, tr = test("jump-twice-bit%d" % bit, sched, mask=1 << bit)
    R.append(out)
# slide: down + A on the ground, each bit
for bit in range(6):
    out, tr = test("down+A-bit%d" % bit, ["DOWN"] * 3 + ["DOWN+A"] * 2 + ["DOWN"] * 40, mask=1 << bit, extra={6, 12})
    R.append(out)
# high-jump candidates
for bit in (3, 4, 5):
    out, tr = test("air-L-bit%d" % bit, ["A"] * 10 + ["L"] * 3 + ["none"] * 80, mask=1 << bit)
    R.append(out)
    out, tr = test("up+A-bit%d" % bit, ["UP"] * 3 + ["UP+A"] * 40 + ["none"] * 60, mask=1 << bit)
    R.append(out)
    out, tr = test("air-down+A-bit%d" % bit, ["A"] * 20 + ["DOWN+A"] * 3 + ["DOWN"] * 60, mask=1 << bit)
    R.append(out)
for r in R:
    print(json.dumps(r))
print(json.dumps(e.close().get("result")))
