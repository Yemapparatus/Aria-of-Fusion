#!/usr/bin/env python3
"""Lane S spike (docs/design/m12-sax-soma.md 3): the frame time with two Somas swinging on the MARS base.

The Soma mode's image (make samus-mode's options, Soma's pickups off) with the scanline probes: soma.c SOMA_PROF (his
update's scanlines at 0x030067F0: +0 last, +1 most) and mirror.c MIRROR_PROF (struct Mir +0x78: the mirror's step and
its drawing, last and most), and SOMA_PROF_BURN=n (n more scanlines burnt at the end of his update: the frame's
margin, as round 4 found it, m8-soma-engine-r4.md 8). His weapon is Claimh Solais (Aria's weapon 25, heavy: the
heaviest swing frame of m8-soma-mode.md 65.2), owned and equipped in the castle, so the mirror wears it too. The
fight is reached as the soma-sax check reaches it; his HP and the SA-X's health are kept at 9999, and the SA-X
sprite's stun timer is kept up so that his swings pass it (the mirror is not knocked out of its swings). He presses B
on the frame the mirror's swing begins (struct Mir +0x28 = 1) and every 48 frames otherwise. Counted over FRAMES
frames: Fusion's main-loop passes (its 8-bit counter) against the emulator's frames, the frames on which both swing
clocks run, and the probes' most.

    python3 tools/spikes/sax-soma/frametime.py TAG [BURN ...]
Environment: OLD=1 builds with SOMA_MUT_SAX_OLD (no mirror: Fusion's SA-X, as before) for the comparison; FRAMES=n
(default 1200). Writes build/sax-soma/frametime-<TAG>.json and prints a line per burn.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as S  # noqa: E402
import sram_trace as T  # noqa: E402

CLAIMH = 25
PROF = 0x030067F0
F_FRAME8 = 0x03000BE5


def one(burn, old, frames):
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    defines = {"SOMA_PROF": 1, "MIRROR_PROF": 1}
    if burn:
        defines["SOMA_PROF_BURN"] = burn
    if old:
        defines["SOMA_MUT_SAX_OLD"] = 1
    name = "ft-%s-%d" % ("old" if old else "mir", burn)
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True, links=sm["links"],
                             defines=defines, **opts)
    out = C.out_dir("frametime-" + name)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P, prob = [], []
    p = AP.Play(t, P)
    r = {"burn": burn, "old": old}
    try:
        S.to_fight(t, p, P, lambda c, m, *a: c or prob.append(m % a if a else m), r, weapon=CLAIMH)
        for i in range(300):                    # the SA-X comes (the mirror, or Fusion's own)
            t.run(1)
            s = S.sax(t)
            if s and s["pose"] >= 0x45 and not s["st"] & 0x2000:
                break
        t.write(PROF, 32, 0)
        t.write(PROF + 4, 32, 0)
        t.write(S.MIR + 0x78, 32, 0)
        missed = both = his_sw = mir_sw = 0
        per = []
        for i in range(frames):
            t.write(S.SOMA_HP, 16, 9999)
            s = S.sax(t)
            if s:
                base = B.SPRITES + 0x38 * s["i"]
                t.write(base + 0x14, 16, 9999)
                t.write(base + 0x2C, 8, 0x7F)
            mt = t.read(S.MIR + 0x28, 8) if not old else 0
            x = t.read(B.F_X, 16)
            dx = (s["x"] - x) if s else 0
            face = bool(t.read(B.F_DIR, 16) & 0x10)
            if s and face != (dx > 0):
                kk = "RIGHT" if dx > 0 else "LEFT"
            elif mt == 1 or i % 48 == 0:
                kk = "B"
            else:
                kk = "none"
            fc = t.read(F_FRAME8, 8)
            t.keys(kk)
            t.run(1)
            miss = ((t.read(F_FRAME8, 8) - fc) & 0xFF) != 1
            missed += miss
            hs, ms = t.read(S.S_ATTACK, 8), (t.read(S.MIR + 0x28, 8) if not old else 0)
            pr = bytes(t.mem(PROF, 8))
            mp = bytes(t.mem(S.MIR + 0x78, 4))
            per.append([i, int(miss), hs, ms, t.read(S.MIR + 0xB, 8) if not old else 0, pr[0], pr[2], pr[4],
                        mp[0], mp[1]])
            his_sw += bool(hs)
            mir_sw += bool(ms)
            both += bool(hs and ms)
        t.keys("none")
        pr = bytes(t.mem(PROF, 8))
        mp = bytes(t.mem(S.MIR + 0x78, 4))
        r.update(frames=frames, missed=missed, both_swinging=both, his_swing_frames=his_sw, mirror_swing_frames=mir_sw,
                 his_update_most=pr[1], his_swing_most=pr[3], mirror_step_most=mp[2], mirror_draw_most=mp[3],
                 mirror=S.mir(t) if not old else None, problems=prob + P,
                 per_frame_cols="frame missed his_clock mirror_t mirror_state his_update his_swing his_souls "
                                "mirror_step mirror_draw", per_frame=per)
        if r["mirror"]:
            r["mirror"].pop("pal", None)
    finally:
        t.close()
    return r


def main():
    tag = sys.argv[1]
    burns = [int(b) for b in sys.argv[2:]] or [0]
    old = os.environ.get("OLD") == "1"
    frames = int(os.environ.get("FRAMES", "1200"))
    C.set_out(os.path.join(TOOLS, "..", "build", "sax-soma"))
    C.set_images(os.path.join(TOOLS, "..", "build", "sax-soma", "images"))
    rows = []
    for b in burns:
        r = one(b, old, frames)
        rows.append(r)
        print(json.dumps({k: v for k, v in r.items() if k not in ("mirror", "per_frame", "his_jump_vy")}))
    with open(os.path.join(TOOLS, "..", "build", "sax-soma", "frametime-%s.json" % tag), "w") as f:
        json.dump(rows, f, indent=1, default=str)


if __name__ == "__main__":
    main()
