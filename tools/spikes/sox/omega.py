#!/usr/bin/env python3
"""Lane SX, round R2 (docs/design/m14-sox.md 4): the Omega fight's SA-X entry on the MARS base, measured with Soma as
the hero before the SO-X is built there (the lead, 2026-11-21: "Instead of the SA-X, have the SO-X run in, attack the
Omega with Lightning Doll, and then get swiped").

    python3 tools/spikes/sox/omega.py TAG [soma|samus]

The soma-boss-omega check's image and start (make samus-mode's options; New as SOMA, the castle's start with the
Broadsword, the station; event 0x68, MARS's music sub-event 0x9B, Main Deck room 4 walked RIGHT into room 63; the husk
woken; his swings until the Omega's swipe holds him). `samus` runs New as SAMUS (her energy kept at 999 until the swipe).
From the swipe on, every frame: each sprite (id, secondary, pose, place, gfx slot, palette row), Fusion's gSaXData
(+0 screenFlag), the event, the pose lock; every 4 frames the OAM (tile, row, x, y, shape, size) and a screenshot
every 8; at the SA-X's first frame and every 32 after, OBJ palette rows 8-15 and which of OBJ tiles 0x200-0x3FF changed
since the swipe. It ends when the X is absorbed (he is walked under it and jumps, soma_boss.absorb_jump) or after
2,400 frames. Writes build/sox/omega-<TAG>/log.jsonl and PNGs. Emulator only (mGBA through tools/sram_trace.py).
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
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

SAX_DATA = 0x03001458
VRAM_OBJ, PAL_OBJ, OAM = 0x06010000, 0x05000200, 0x07000000


def oam(t):
    raw = bytes(t.mem(OAM, 1024))
    ents = []
    for k in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * k)
        if (a0 & 0x300) == 0x200:
            continue
        ents.append([k, a2 & 0x3FF, a2 >> 12, a1 & 0x1FF, a0 & 0xFF, a0 >> 14, a1 >> 14])
    return ents


def main():
    tag, hero = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "soma")
    out = os.path.join(projconfig.BUILD, "sox", "omega-" + tag)
    os.makedirs(out, exist_ok=True)
    logp = os.path.join(out, "log.jsonl")
    if os.path.exists(logp):
        os.remove(logp)
    C._STATE["out"] = out
    sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("sox-omega", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=sm["links"], **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    f = open(logp, "a")

    def log(rec):
        f.write(json.dumps(rec) + "\n")
    try:
        if hero == "soma":
            B.to_station(t, p, P, lambda c, m, *a: None, weapon=B.BROADSWORD)
        else:
            t.sram_load(b"\xff" * T.SRAM_SIZE)
            t.cmd("reset")
            H.new_game(p, 0, P, "New as SAMUS")
            SM.release(t)
        t.write(B.EVENT, 8, 0x68)
        t.write(B.SUBEVENT, 16, 0x9B)
        B.warp(t, 0, 4)
        for i in range(600):
            if t.read(B.ROOM, 8) == 63 and t.read(B.F_SUB, 16) == B.SUB_PLAYING:
                break
            B.hold(t, "RIGHT", 1)
        t.run(30)
        log({"room": [t.read(B.AREA, 8), t.read(B.ROOM, 8)], "event": t.read(B.EVENT, 8), "sprites": B.sprites(t),
             "oam": oam(t)})
        t.shot(os.path.join(out, "room.png"))
        for i in range(600):
            husk = B.find(t, B.OMEGA_HUSK)
            if husk is None or husk["pose"] != 1 or husk["x"] - B.pos(t)[0] <= 200:
                break
            B.hold(t, "RIGHT", 1)
        for i in range(600):
            om = B.find(t, B.OMEGA)
            if om and om["pose"] != 0x37:
                break
            B.hold(t, "LEFT", 1)
        log({"omega": B.find(t, B.OMEGA), "sprites": B.sprites(t), "oam": oam(t)})
        if hero == "soma":
            B.omega_bot(t, lambda: None if t.read(B.POSE_LOCK, 8) & 0x80 else B.find(t, B.OMEGA), 1500)
        else:
            for i in range(1500):
                t.write(0x03001310, 16, 999)
                t.run(1)
                if t.read(B.POSE_LOCK, 8) & 0x80:
                    break
        t.keys("none")
        v0 = bytes(t.mem(VRAM_OBJ + 0x200 * 32, 0x200 * 32))
        log({"swipe": True, "lock": t.read(B.POSE_LOCK, 8), "sprites": B.sprites(t), "oam": oam(t),
             "pal": bytes(t.mem(PAL_OBJ, 512)).hex()})
        sax0 = None
        x_rest = None
        for i in range(2400):
            t.run(1)
            sp = B.sprites(t)
            rec = {"f": i, "ev": t.read(B.EVENT, 8), "lock": t.read(B.POSE_LOCK, 8),
                   "flag": t.read(SAX_DATA, 8), "hero": list(B.pos(t)),
                   "sp": [[s["i"], s["id"], int(s["sec"]), s["pose"], s["x"], s["y"], s["slot0"], s["pr"], s["st"]]
                          for s in sp]}
            sx = B.find(t, B.SAX_OMEGA)
            if sx and sax0 is None:
                sax0 = i
            if i % 4 == 0:
                rec["oam"] = oam(t)
            if i % 8 == 0:
                t.shot(os.path.join(out, "f%04d.png" % i))
            if (sax0 is not None and (i - sax0) % 32 == 0) or i % 200 == 0:
                v = bytes(t.mem(VRAM_OBJ + 0x200 * 32, 0x200 * 32))
                rec["changed"] = [0x200 + k for k in range(0x200) if v[32 * k:32 * k + 32] != v0[32 * k:32 * k + 32]]
                rec["pal"] = bytes(t.mem(PAL_OBJ + 8 * 32, 8 * 32)).hex()
            log(rec)
            ix = B.find(t, B.ICE_X)
            if ix and ix["pose"] == B.POSE_RESTING and x_rest is None:
                x_rest = ix
                break
        if x_rest:
            B.walk_under(t, x_rest["x"])
            ab = B.absorb_jump(t, x_rest["x"], None)
            for i in range(300):
                t.run(1)
                if t.read(B.EVENT, 8) >= 0x6B:
                    break
            log({"absorb": ab, "ev": t.read(B.EVENT, 8), "sprites": B.sprites(t)})
    finally:
        f.close()
        t.close()
    print(json.dumps({"problems": P, "sax_first": sax0, "x_rest": x_rest}))


if __name__ == "__main__":
    main()
