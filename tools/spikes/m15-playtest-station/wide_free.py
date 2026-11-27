"""Lane PB (m15-playtest-station.md 10.3; batch 14's suite: soma-boss-wide "after the box he does not move"). The
soma-boss-wide check's own run, with its last step (free_after) replaced by a log: after MARS's message, 120 frames of
his state with no key, then RIGHT 30 frames and LEFT 30 frames, each frame: Fusion's mode, Samus's place and pose,
gPreventMovementTimer, Soma's place, grounded, knock, move, his vertical speed and the Core-X's sprites.

    SOMA_BOSS_MUTATE=corereach python3 tools/spikes/m15-playtest-station/wide_free.py   # without CORE_REACH

Run 2026-11-26 three ways: batch 14 (b14), its corereach mutation, and with src/soma's three files put back to the
commit before batch 14 while the image was built (SOMA_BOSS_MUTATE=pre14, a name with no define). Each time the boiler's
control pad took him (Fusion's pose 0x36) and showed its message, which waits for A; once the check's boiler_pad step
existed it recorded the frame: 29 after the box with batch 14, 31 before it. Output build/m15-wide/wide-free-<tag>.json
and a summary line.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import projconfig  # noqa: E402

PMT = 0x03000B9C                    # mf gPreventMovementTimer (u16): read from symbols below when listed
LOG = {}


def state(t):
    s = bytes(t.mem(0x03006000, 0x40))
    return {"mode": t.read(B.F_MODE, 16), "sub": t.read(B.F_SUB, 16), "fx": t.read(B.F_X, 16), "fy": t.read(B.F_Y, 16),
            "pose": t.read(B.F_POSE, 8), "on": s[0], "gr": s[2], "knock": s[3], "move": s[0x23],
            "sx": int.from_bytes(s[4:8], "little", signed=True) / 1024.0,
            "sy": int.from_bytes(s[8:12], "little", signed=True) / 1024.0,
            "vy": int.from_bytes(s[0x10:0x14], "little", signed=True) / 1024.0,
            "drop": t.read(B.SOMA_DROPPED, 8), "ride": s[0x24] if len(s) > 0x24 else None}


def free_log(t):
    rows = []
    for f in range(120):
        t.run(1)
        rows.append(dict(state(t), f=f, k="none"))
    for kk in ("RIGHT", "LEFT"):
        t.keys(kk)
        for f in range(30):
            t.run(1)
            rows.append(dict(state(t), f=f, k=kk))
        t.keys("none")
    LOG["rows"] = rows
    LOG["sprites"] = B.sprites(t)
    t.shot(os.path.join(projconfig.BUILD, "m15-wide", "wide-free-%s.png" % (os.environ.get("SOMA_BOSS_MUTATE") or "b14")))
    x0, x1 = rows[119]["fx"], rows[-31]["fx"]
    return ["RIGHT", x1 - x0] if abs(x1 - x0) >= 4 else None


def main():
    out = os.path.join(projconfig.BUILD, "m15-wide")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    B.free_after = free_log
    ok, res = B.run("soma-boss-wide", B.wide, B.MUT, pickups=True)
    res["log"] = LOG
    tag = os.environ.get("SOMA_BOSS_MUTATE") or "b14"
    with open(os.path.join(out, "wide-free-%s.json" % tag), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(tag, ok, res.get("problems"), res.get("absorb"), res.get("free"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
