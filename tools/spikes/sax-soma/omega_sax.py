#!/usr/bin/env python3
"""Lane S, round 6's third batch (docs/design/m12-sax-soma.md 16.7): the SA-X's picture in the Omega Metroid's cutscene
(the lead, 2026-11-21: "The SAX graphic is broken in the Omega cutscene").

    python3 tools/spikes/sax-soma/omega_sax.py TAG [soma|samus]

The soma-boss-omega check's image and start (tools/emu_checks/soma_boss.py omega: New as SOMA, the castle's start with
the Broadsword, Mina's Yes, the release; the story's event 0x68, Main Deck room 63 through door 145, the husk woken; his
swings until the Omega's swipe holds him), then every frame while the SA-X (omega) sprite (0xC9) exists: Fusion's
gSaXData (+0 screenFlag, +5 paletteRow, +0x14 pTopGfx, +0x18 pBottomGfx, +0x1C/+0x1E their lengths), whether OBJ tiles
0x200.. (row 16) and 0x220.. (row 17) hold the bytes those pointers name (Fusion's TransferSamusGraphics copies them
there, mf in_game.c, read), whether OBJ palette row 8 holds gSaXPalette (0x03004D90, 16 colours), the OAM entries that
name tiles 0x200-0x23F and their rows; screenshots every 8 frames. `samus` runs New as SAMUS instead, the same room and
event, she standing until the swipe (Fusion's own routine draws its SA-X: the yardstick).
Writes build/sax-soma/omega-<TAG>/log.jsonl and PNGs. Emulator only (mGBA through tools/sram_trace.py).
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

SAX_DATA, SAX_PAL = 0x03001458, 0x03004D90
VRAM_OBJ, PAL_OBJ, OAM = 0x06010000, 0x05000200, 0x07000000


def log(out, rec):
    with open(os.path.join(out, "log.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")


def look(t):
    d = bytes(t.mem(SAX_DATA, 0x24))
    flag, prow = d[0], d[5]
    ptop, pbot = struct.unpack_from("<II", d, 0x14)
    ltop, lbot = struct.unpack_from("<HH", d, 0x1C)
    r = {"flag": flag, "prow": prow, "ltop": ltop, "lbot": lbot, "ptop": ptop, "pbot": pbot,
         "vtop": bytes(t.mem(VRAM_OBJ + 0x200 * 32, 64)).hex()[:16], "fc": t.read(0x03000BE5, 8)}
    if ptop and ltop:
        r["top_ok"] = bytes(t.mem(VRAM_OBJ + 0x200 * 32, ltop)) == bytes(t.mem(ptop, ltop))
    if pbot and lbot:
        r["bot_ok"] = bytes(t.mem(VRAM_OBJ + 0x220 * 32, lbot)) == bytes(t.mem(pbot, lbot))
    r["pal_ok"] = bytes(t.mem(PAL_OBJ + 8 * 32 + 2, 30)) == bytes(t.mem(SAX_PAL + 2, 30))
    raw = bytes(t.mem(OAM, 1024))
    ents = []
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
        if (a0 & 0x300) == 0x200:
            continue
        if 0x200 <= (a2 & 0x3FF) < 0x240:
            ents.append([i, a2 & 0x3FF, a2 >> 12])
    r["oam"] = ents
    return r


def main():
    tag, hero = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "soma")
    out = os.path.join(projconfig.BUILD, "sax-soma", "omega-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("sax-omega", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=sm["links"], **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    try:
        if hero == "soma":
            B.to_station(t, p, P, lambda c, m, *a: None, weapon=B.BROADSWORD)
        else:
            t.sram_load(b"\xff" * T.SRAM_SIZE)
            t.cmd("reset")
            H.new_game(p, 0, P, "New as SAMUS")
            SM.release(t)
        t.write(B.EVENT, 8, 0x68)
        room = B.warp(t, 0, 145)
        log(out, {"room": room, "event": t.read(B.EVENT, 8)})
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
        log(out, {"omega": B.find(t, B.OMEGA)})
        if hero == "soma":
            B.omega_bot(t, lambda: None if t.read(B.POSE_LOCK, 8) & 0x80 else B.find(t, B.OMEGA), 1500)
        else:
            for i in range(1500):
                t.write(0x03001310, 16, 999)
                t.run(1)
                if t.read(B.POSE_LOCK, 8) & 0x80:
                    break
        log(out, {"held": bool(t.read(B.POSE_LOCK, 8) & 0x80), "hp": t.read(B.SOMA_HP, 16)})
        seen, n = None, 0
        for i in range(1400):
            t.run(1)
            s = B.find(t, B.SAX_OMEGA)
            if s is None:
                if seen is not None and i - seen > 60:
                    break
                continue
            if seen is None:
                seen = i
            r = look(t)
            r.update(f=i, pose=s["pose"], x=s["x"], y=s["y"], event=t.read(B.EVENT, 8))
            log(out, r)
            if n % 8 == 0 and r["flag"] == 2:
                t.shot(os.path.join(out, "sax-%04d.png" % i))
            n += 1
        log(out, {"sax_frames": n, "first": seen})
    finally:
        t.close()


if __name__ == "__main__":
    main()
