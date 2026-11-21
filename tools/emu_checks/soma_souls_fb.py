"""Round 6's playtest batch, lane O2 (docs/design/m8-soma-souls.md 51.1): a blue companion where no sprite graphics slot
is free. The lead, 2026-11-21: "Creaking Skull wouldn't appear when I tried to use it in the BOX fight. This happened
with Creaking Skull and other familiar souls in multiple rooms", "Big Golem soul did not appear", "Blue souls not coming
out during XBOX". src/soma/blues.c (cd_draw, cd_transfer, cd_row2), combat.c (sc_red_tiles_free, soul_palette),
soma_gfx.c (row 2's colours).

soma-souls-fb  the Samus playtest mode's image on the vanilla base (as soma-boss's set-up, without the pickups): New as
  SOMA with Creaking Skull (blue soul 14) owned and equipped in his player block, Mina's question, the station; the
  warp into Sector 6 room 16 through door 31 (B.O.X. 2's, the lead's X-B.O.X. fight), B.O.X. 2 there.
  N  R: Creaking Skull out, and **no free slot** (struct Cd +2 = 0: the room's set takes all eight of Fusion's sprite
     graphics slots; the cause).
  F  30 frames: it is drawn in the red souls' tiles (OAM entries with tiles 0x80-0xBC in OBJ row 2 every frame from
     the third), blues.c's CD_FB set, OBJ row 2 holding its colours (Aria's 0x0820B670 + 4) and its entries' tiles the
     sheet's cells.
  T  UP+B (the opening's red soul): while it is out the companion stands aside (CD_FB 0, no entry in row 2 with its
     tiles' cells); after it, drawn there again with its cells copied again.
soma-souls-fb-mars  The same on the MARS base (skipped without the MARS patch).

Mutation (SOMA_FB_MUTATE): none  BLUES_MUT_NO_FALLBACK: with no free slot it is not drawn, as before (F fails).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as SM
from . import soma_boss as SB
from .soma_souls_sk import oam
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

SKULL = 14
ARIA_PLAYER = 0x0201325C
BLUE_INV, BLUE = 0xF8, 0x0E
CD, CD_FB = 0x03006C00, 0x03006EE3
G_BLUE = 0x030061C5                           # combat.c struct Guard +1: the blue soul he wears
A_SHEET, A_PAL = 0x081E1974, 0x0820B674       # vanilla Aria: Creaking Skull's tiles and colours (after headers)
MUT_DEFINES = {"none": "BLUES_MUT_NO_FALLBACK"}


def to_station(t, p, P, want):
    """soma_boss.to_station, Creaking Skull owned and equipped in the castle before Mina's question."""
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    H.new_game(p, 1, P, "New as SOMA")
    for _ in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
            break
    t.run(30)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    inv = ARIA_PLAYER + BLUE_INV + (SKULL - 1) // 2
    t.write(inv, 8, t.read(inv, 8) | (1 << (4 * ((SKULL - 1) & 1))))
    t.write(ARIA_PLAYER + BLUE, 8, SKULL)
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    rel = SM.release(t)
    want(rel["room"] == [0, 0] and t.read(SB.SOMA_ON, 8), "not at the station as Soma: %r", rel)


def session(img_path, out, want, delta):
    img = open(img_path, "rb").read()
    t = T.Tracer(img_path, os.path.join(out, "tmp"), timeout=150)
    P = []
    p = AP.Play(t, P)
    r = {}
    try:
        to_station(t, p, P, want)
        r["room"] = SB.warp(t, 6, 31)
        want(r["room"] == [6, 16], "the warp did not reach Sector 6 room 16: %r", r["room"])
        t.write(SB.SOMA_HP, 16, 9999)
        t.keys("LEFT")                                  # (out of Fusion's facing-the-screen pose 0x39: his update runs)
        t.run(3)
        t.keys("none")
        t.run(40)
        r["g_blue"] = t.read(G_BLUE, 8)
        if r["g_blue"] != SKULL:
            t.write(G_BLUE, 8, SKULL)                   # (combat.c struct Guard +1, as soma-souls-dv sets it)
        t.write(SB.SOMA_MP, 16, 80)
        pal = img[A_PAL + delta - 0x08000000:A_PAL + delta - 0x08000000 + 32]

        def frame(key):
            t.write(SB.SOMA_HP, 16, 9999)
            t.keys(key)
            t.run(1)
            ents, _ = oam(t)
            return {"kind": t.read(CD, 8), "slot": t.read(CD + 2, 8), "fb": t.read(CD_FB, 8),
                    "mine": [e for e in ents if e["row"] == 2 and 0x80 <= e["tile"] < 0xC0],
                    "row2": bytes(t.mem(0x05000240, 32))}
        # N, F
        rows = [frame("R")] + [frame(None) for _ in range(29)]
        r["n"] = (rows[0]["kind"], rows[0]["slot"])
        want(rows[0]["kind"] == 6 and rows[0]["slot"] == 0, "N: Creaking Skull %r (out, no free slot expected)", r["n"])
        r["f_fb"] = [x["fb"] for x in rows]
        r["f_drawn"] = [len(x["mine"]) for x in rows]
        want(all(x["fb"] == 1 and x["mine"] for x in rows[2:]), "F: not drawn in the red souls' tiles: fb %r, entries %r",
             r["f_fb"], r["f_drawn"])
        want(rows[-1]["row2"] == pal, "F: OBJ row 2 does not hold its colours")
        bad, n = 0, 0
        for e in rows[-1]["mine"]:
            n += 1
            got = bytes(t.mem(0x06010000 + e["tile"] * 32, 32))
            ok = any(got == img[A_SHEET + delta - 0x08000000 + ((cy * 16 + cx) * 32):][:32]
                     for cy in range(4) for cx in range(16))
            bad += 0 if ok else 1
        r["f_tiles"] = (n, bad)
        want(n and not bad, "F: %d of its %d entries' first tiles are not the sheet's", bad, n)
        t.shot(os.path.join(out, "F.png"))
        # T: a red soul thrown
        t_rows = [frame("UP+B")] + [frame(None) for _ in range(89)]
        out_at = [i for i, x in enumerate(t_rows) if not x["fb"]]
        r["t_aside"] = (out_at[:1], out_at[-1:] if out_at else None)
        want(out_at, "T: the companion never stood aside for the red soul")
        if out_at:
            back = t_rows[out_at[-1] + 1:]
            r["t_back"] = len(back)
            want(back and all(x["fb"] == 1 and x["mine"] for x in back[2:]) and back[-1]["row2"] == pal,
                 "T: not drawn there again after the red soul (%d frames after)", len(back))
    finally:
        t.close()
    r["play"] = P + p.violations
    return r


def soma_souls_fb(check="soma-souls-fb", base="vanilla"):
    if base != "vanilla" and C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_FB_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True))
    img, _ = C.build_variant("soma-souls-fb-" + base + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"],
                             defines={MUT_DEFINES[mut]: 1} if mut else None, **opts)
    res, problems = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["run"] = session(img, out, want, layout.load().aria_delta)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-souls-fb": soma_souls_fb,
          "soma-souls-fb-mars": lambda: soma_souls_fb("soma-souls-fb-mars", "mars")}
