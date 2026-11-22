#!/usr/bin/env python3
"""Lane GF's spike (round R2; docs/design/m14-goal-station.md): what the goal image does at go mode, the destruct
sequence and an area connection after it. Evidence only; the checks are tools/emu_checks/goal_station.py.

    python3 tools/spikes/goal-station/probe.py gomode     # the Operations Deck's room (13 or its go-mode state 85)
    python3 tools/spikes/goal-station/probe.py pad        # the Operations Room's pad: event 0x67, banner 0xB, bit 1
Outputs under build/goal-station/.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import goal_station as G  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(C.projconfig.BUILD, "goal-station")


def gomode():
    C.set_out(OUT)
    img, info = G.image("probe")
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=60)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        t.run(120)
        res["bytes"] = [t.read(G.REQUIRED, 8), t.read(G.SHOWN, 8)]
        for n in (5, 0):
            t.write(G.INFANTS, 8, n)
            res["room_%d" % n] = G.warp(t, 0, 27)
            res["sprites_%d" % n] = [(s["id"], s["pose"]) for s in G.sprites(t)]
            t.shot(os.path.join(OUT, "gomode-%d.png" % n))
        t.write(G.REQUIRED, 8, 5)
        for n in (5, 4):
            t.write(G.INFANTS, 8, n)
            res["poked_room_%d" % n] = G.warp(t, 0, 27)
            res["poked_sprites_%d" % n] = [(s["id"], s["pose"]) for s in G.sprites(t)]
            t.run(60)
            res["poked_sprites_later_%d" % n] = [(s["id"], s["pose"]) for s in G.sprites(t)]
            t.shot(os.path.join(OUT, "gomode-poked-%d.png" % n))
    finally:
        t.close()
    res["problems"] = P
    print(json.dumps(res, indent=1))


def pad():
    """Event 0x66 poked, the Operations Room (Main Deck room 82) by its door 194, then Samus walked onto the pad: the
    event, the message banners seen (their message: the banner's roomSlot) and the world flags, frame by frame."""
    C.set_out(OUT)
    img, info = G.image("probe")
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=60)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        t.run(120)
        t.write(G.EVENT, 8, 0x66)
        res["room"] = G.warp(t, 0, 194)
        res["sprites"] = [(hex(s["id"]), s["sec"], s["pose"], s["x"], s["y"]) for s in G.sprites(t)]
        res["samus"] = [t.read(0x0300125A, 16), t.read(0x0300125C, 16)]
        t.shot(os.path.join(OUT, "pad-0.png"))
        padx = next((s["x"] for s in G.sprites(t) if s["id"] == 0x69 and not s["sec"]), None)
        res["pad_x"] = padx
        seen, ev = [], []
        for i in range(600):
            x = t.read(0x0300125A, 16)
            if padx is not None and abs(x - padx) > 8 and i < 300:
                t.keys("RIGHT" if x < padx else "LEFT")
            else:
                t.keys("none")
            t.run(1)
            e = t.read(G.EVENT, 8)
            if not ev or ev[-1][1] != e:
                ev.append((i, e))
            for s in G.sprites(t):
                if s["id"] == 0x21 and not s["sec"]:
                    slot = t.read(G.SPRITES + 0x38 * s["i"] + 0x1E, 8)
                    if not seen or seen[-1][1] != slot:
                        seen.append((i, slot))
            if i in (100, 200, 300):
                t.shot(os.path.join(OUT, "pad-%d.png" % i))
        res["events"] = ev
        res["banners"] = seen
        res["world"] = G.world(t)
    finally:
        t.close()
    res["problems"] = P
    print(json.dumps(res, indent=1))


def links_file(out):
    """One link: the Main Deck end of the Sector 1 elevator to the castle's first room (its exit only)."""
    path = os.path.join(out, "goal-links.json")
    os.makedirs(out, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"comment": "lane GF's probe", "links": [{"exit": "fusion/md-s1-elev-md",
                                                           "arrival": "aria/castle-corridor-00-00"}]}, f)
    return path


def bounce():
    """After the destruct (event poked to 0x67), a hand-over poked to the Main Deck end of the Sector 1 elevator
    (arrival 0x17), then DOWN on its platform: the token of the ride's exit and where she arrives."""
    C.set_out(OUT)
    defines = {os.environ["MUT"]: 1} if os.environ.get("MUT") else None
    img, info = G.image("probe-bounce" + ("-" + os.environ["MUT"] if defines else ""), links=links_file(OUT),
                        defines=defines)
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=60)
    P = []
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        t.run(120)
        t.write(G.EVENT, 8, 0x67)
        t.write(G.XING_EXIT, 32, 0x10000 | 0x17)
        t.write(G.F_SUB, 16, G.SUB_LOADING_ROOM)
        toks = []
        for i in range(900):
            t.run(1)
            _, aid, ok = C.read_token(t)
            if ok and aid and (not toks or toks[-1][1] != aid):
                toks.append((i, aid))
            if t.read(G.F_MODE, 16) == 1 and t.read(G.F_SUB, 16) == 2 and t.read(0x03001245, 8) != 23 and i > 200:
                break
        res["arrived"] = [t.read(G.AREA, 8), t.read(G.ROOM, 8), t.read(0x03001245, 8), t.read(G.EVENT, 8)]
        t.run(30)
        t.shot(os.path.join(OUT, "bounce-0.png"))
        t.keys("RIGHT")
        t.run(2)
        t.keys("none")
        t.run(20)
        t.keys("DOWN")
        trace, xing = [], []
        for i in range(900):
            t.run(1)
            if i == 4:
                t.keys("none")
            row = (t.read(G.F_MODE, 16), t.read(G.F_SUB, 16), t.read(G.AREA, 8), t.read(G.ROOM, 8),
                   t.read(0x03001245, 8))
            if not trace or trace[-1][1:] != row:
                trace.append((i,) + row)
            xv = t.read(G.XING_EXIT, 32)
            if not xing or xing[-1][1] != hex(xv):
                xing.append((i, hex(xv)))
            if i > 400 and t.read(0x03001245, 8) != 23 and t.read(G.F_SUB, 16) == 2:
                break
        res["trace"] = trace[:40]
        res["xing"] = xing
        res["tokens"] = [(f, hex(a)) for f, a in toks]
        res["after"] = [t.read(G.AREA, 8), t.read(G.ROOM, 8), t.read(0x03001245, 8), t.read(G.EVENT, 8),
                        t.read(C.A_GS, 8)]
        t.shot(os.path.join(OUT, "bounce-1.png"))
    finally:
        t.close()
    res["problems"] = P
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"gomode": gomode, "pad": pad, "bounce": bounce}[sys.argv[1]]()
