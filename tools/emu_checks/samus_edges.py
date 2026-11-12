"""Samus as the hero in the castle: the states the first checks did not try (verifier of m3-samus-in-aria.md,
section 9). Same image as samus-in-aria (Aria-only front-end image with the hero units and the question, start
arrival of both heroes aria:dance-hall-03-23, a test define sends 03-23 door 1 to the 00-00 arrival). Emulator only
(mGBA 0.10.5, HLE BIOS), two tracer sessions with the chip carried over.

samus-in-aria-edges
  Session 1 (blank chip), FILE 1, New, SAMUS:
    P  the pause menu (START) and back: her update stops while the menu is up and runs again after it; her energy and
       Soma's block are as before; she is still the player.
    H  a hit (Soma's HP word lowered by 40, the stand-in of samus-in-aria E) and at once RIGHT held through 03-23 door
       1 (a crossing) and on for 60 frames after the arrival: the live block's record has her energy after the hit;
       Aria's live slot holds Soma's own HP (not the word that showed her energy) and the gold she picked up (m4:
       what she collects stays his); she arrives as the player with that energy and moves while RIGHT is held.
    S  a statue save, then Aria's soft reset (A+B+SELECT, START): the kernel's screen; Continue on FILE 1: Samus at
       the statue with her energy at the save, Soma's block as in the committed slot.
  Session 2 (the chip of session 1), power on:
    F2 FILE 2, New, SOMA: Soma is the player (his own update, the visitor hook word 0, the unit asked once and was told
       Soma); FILE 1's checkpoint is untouched by it.
    F1 soft reset, FILE 1, Continue: Samus again, energy as at the save.
  Every store of both sessions passes the ownership rules.
samus-in-aria-edges-mars, samus-in-aria-edges-mars-demo  The same on the MARS and seeded MARS Fusion bases.
samus-in-aria-mars-demo, samus-native-fusion-mars-demo  samus_in_aria.py's checks on the seeded MARS base (H5).
samus-soma-flag     The Soma unit's switch byte (IWRAM 0x03006000) is, in Aria, a sample of m4a's mixing buffer. With
                    that byte forced to 0x40 before every frame, 60 frames of LEFT move Samus exactly as with the byte
                    left alone (her own physics, not Soma's), and the byte is Aria's again after her update.
                    AOF_SAMUS_MUTATE=soma-flag sets the unit's test switch (CTL+0xBB bit4) that leaves the byte alone:
                    the check must then fail.
"""
import os

from . import _common as C
from . import aria_save as AS
from . import frontend_common as F
from .aria_checkpoint import Run, chord_reset, slot_bytes
from .save_survival import aria_statue_save
from .crossing_progress import aria_room_request
from .samus_in_aria import (MUTATIONS, mutate, VIS, EQ, GOLD, HOOK, HP, JULIUS, LOOP_TARGET, P0, PLAYER, VISV, _image, block, choose, her,
                            unit_symbol, wait_her)

CTL_UPDATES = 0x0203B004


def _in_play(t):
    return t.read(C.A_MENU, 8) == 1


def edges(base=None):
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    tag = "samus-in-aria-edges" + C.base_suffix(base)
    out = C.out_dir(tag)
    S = C.savelayout.load()
    owners, P = {}, []
    img, info = _image(base, "samus-edges")
    if os.environ.get("AOF_SAMUS_MUTATE") in MUTATIONS:      # the samus-in-aria breakages (visitor-off etc.)
        img, _m = mutate(img, info, out)
    upd = unit_symbol(info, "samus", "sm_update")
    res = {"base": base or "vanilla", "mutation": os.environ.get("AOF_SAMUS_MUTATE")}
    hp_off, gold_off = HP - PLAYER[0], GOLD - PLAYER[0]

    def want(ok, msg, *a):
        if not ok:
            P.append(msg % a if a else msg)

    shared = {}

    def s1(t, ctx):
        f = {}
        choose(t, 0)
        fr = wait_her(t, upd)
        want(fr is not None, "start: Samus never became the player")
        blk0 = block(t)
        soma_hp, soma_gold = t.read(VIS + hp_off, 16), t.read(GOLD)   # his real HP: the block she found
        f["start"] = her(t)
        # P: the pause menu
        e0, n0 = t.read(EQ, 16), t.read(CTL_UPDATES)
        t.press("START", 4, 60)
        menu = t.read(C.A_MENU, 8)
        n1 = t.read(CTL_UPDATES)
        t.shot(os.path.join(out, "P-menu.png"))
        for k in ("B", "START", "B", "START"):
            if _in_play(t):
                break
            t.press(k, 4, 60)
        t.keys("LEFT")                      # away from door 1 (RIGHT would cross)
        t.run(30)
        t.keys("none")
        t.run(10)
        n2 = t.read(CTL_UPDATES)
        f["P"] = {"menu_byte": menu, "updates": [n0, n1, n2], "energy": [e0, t.read(EQ, 16)], "upd": t.read(P0),
                  "in_play": _in_play(t)}
        t.shot(os.path.join(out, "P-after.png"))
        want(menu != 1 and n1 - n0 <= 2, "P: the menu did not open or her update ran under it: %r", f["P"])
        want(_in_play(t) and n2 > n1 + 20 and t.read(P0) == upd and t.read(EQ, 16) == e0,
             "P: after the menu she is not the player as before: %r", f["P"])
        want(block(t)[:hp_off] == blk0[:hp_off] and block(t)[hp_off + 2:] == blk0[hp_off + 2:],
             "P: Soma's block changed over the menu")
        # H: a hit, then at once a crossing with RIGHT held through the arrival
        h0 = t.read(HP, 16)
        t.write(GOLD, 32, 4242)
        t.write(HP, 16, h0 - 40)
        t.run(1)
        e_hit = t.read(EQ, 16)
        t.keys("RIGHT")
        met, _ = t.until(200, F.TOKEN, 8, "==", C.token_check(LOOP_TARGET))
        chip = t.sram()
        hv = S.hero_view(chip, 0)
        rec = (hv.get("records") or {}).get("samus")
        live = slot_bytes(chip, S, 1)
        x0 = None
        fr = None
        for _ in range(300):
            t.run(2)
            if t.read(P0) == upd and t.read(VISV + 4, 8) == 1 and _in_play(t):
                fr = t.frame()
                x0 = t.read(P0 + 0x40)
                break
        t.run(60)
        x1 = t.read(P0 + 0x40)
        t.keys("none")
        f["H"] = {"energy_after_hit": e_hit, "crossed": met, "rec_energy": int.from_bytes(rec[0x10:0x12], "little")
                  if rec else None, "live_slot_hp": int.from_bytes(live[hp_off:hp_off + 2], "little"),
                  "live_slot_gold": int.from_bytes(live[gold_off:gold_off + 4], "little"),
                  "soma_hp": soma_hp, "soma_gold": soma_gold, "arrived": fr, "x": [x0, x1],
                  "energy_arrived": t.read(EQ, 16), "upd": "0x%08X" % t.read(P0)}
        t.shot(os.path.join(out, "H-arrived.png"))
        # m4 (m4-samus-life.md): the word is her energy one for one, so the stand-in takes 40; and the gold she
        # picked up stays in Soma's block and so in Aria's live slot (until m4 it was thrown away).
        want(met and e_hit == f["start"]["energy"] - 40, "H: the hit or the crossing did not happen: %r", f["H"])
        want(f["H"]["rec_energy"] == e_hit, "H: the live record does not hold her energy after the hit: %r", f["H"])
        want((f["H"]["live_slot_hp"], f["H"]["live_slot_gold"]) == (soma_hp, 4242),
             "H: Aria's live slot does not hold Soma's own HP and the gold she collected: %r", f["H"])
        want(fr is not None and f["H"]["energy_arrived"] == e_hit and x0 is not None and x1 != x0,
             "H: she did not arrive as the player with her energy, moving under the held key: %r", f["H"])
        # S: statue save, soft reset, Continue
        sv = aria_statue_save(t)
        t.run(30)
        e_save = t.read(EQ, 16)
        blk_save = block(t)
        chord_reset(t)
        t.run(4)
        t.keys("none")
        up = F.wait_screen(t, 600)
        t.shot(os.path.join(out, "S-screen.png"))
        F.key(t, "A")                       # FILE 1: the action list (CONTINUE first)
        F.key(t, "A")
        fr = wait_her(t, upd, 1500)
        f["S"] = {"save": sv, "energy_save": e_save, "screen": up, "continued": fr, "after": her(t)}
        t.shot(os.path.join(out, "S-continued.png"))
        want(up is not None and fr is not None and t.read(EQ, 16) == e_save,
             "S: soft reset and Continue did not bring Samus back as saved: %r", f["S"])
        want(block(t)[:hp_off] == blk_save[:hp_off] and block(t)[hp_off + 2:] == blk_save[hp_off + 2:],
             "S: Soma's block after Continue differs from the block at the save")
        shared["energy_save"] = e_save
        return f

    def s2(t, ctx):
        f = {}
        F.wait_screen(t, 300)
        ck0 = S.checkpoint(t.sram(), 0)
        F.key(t, "DOWN")                    # FILE 2
        F.key(t, "A")
        F.key(t, "A")                       # NEW
        F.key(t, "DOWN")                    # SOMA
        F.key(t, "A")
        AS.wait_control(t, 900)
        t.run(60)
        f["F2"] = her(t)
        t.shot(os.path.join(out, "F2-soma.png"))
        want(t.read(P0) != upd and f["F2"]["hook"] == "0x00000000" and f["F2"]["hero"] == 1
             and f["F2"]["julius"] == 0, "F2: Soma is not the player of FILE 2: %r", f["F2"])
        want(S.checkpoint(t.sram(), 0) == ck0, "F2: FILE 1's checkpoint changed")
        chord_reset(t)
        t.run(4)
        t.keys("none")
        F.wait_screen(t, 600)
        F.key(t, "UP")                      # FILE 1
        F.key(t, "A")
        F.key(t, "A")                       # CONTINUE
        fr = wait_her(t, upd, 1500)
        f["F1"] = her(t)
        f["F1"]["frame"] = fr
        t.shot(os.path.join(out, "F1-samus.png"))
        want(fr is not None and f["F1"]["energy"] == shared.get("energy_save"),
             "F1: FILE 1 did not continue as Samus with her saved energy: %r", f["F1"])
        return f

    run = Run(out, S, owners, P)
    chip = bytes([0xFF]) * S.chip_size
    try:
        res["s1"], chip = run(tag + "-1", img, info, chip, s1)
        res["s2"], chip = run(tag + "-2", img, info, chip, s2)
    except Exception as e:  # noqa: BLE001
        P.append("session: %r" % e)
    res["ownership"] = owners
    res["problems"] = P
    return not P, res


CHECKS = {"samus-in-aria-edges": edges, "samus-in-aria-edges-mars": lambda: edges("mars")}


def soma_flag():
    out = C.out_dir("samus-soma-flag")
    img, info = _image(None, "samus-edges")
    upd = unit_symbol(info, "samus", "sm_update")
    mut = os.environ.get("AOF_SAMUS_MUTATE") == "soma-flag"
    res, P = {"mutation": "soma-flag" if mut else None}, []
    import sram_trace as T
    for force in (0, 1):
        t = T.Tracer(img, os.path.join(out, "tmp"))
        try:
            t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
            t.cmd("reset")
            choose(t, 0)
            fr = wait_her(t, upd)
            if mut:
                t.write(0x0203B0BB, 8, t.read(0x0203B0BB, 8) | 0x10)
            t.keys("LEFT")
            for _ in range(60):
                if force:
                    t.write(0x03006000, 8, 0x40)
                t.run(1)
            t.keys("none")
            res[force] = {"ready": fr, "x": t.read(EQ - 0x1310 + 0x1244 + 0x16, 16),
                          "y": t.read(EQ - 0x1310 + 0x1244 + 0x18, 16), "byte": t.read(0x03006000, 8),
                          "upd": t.read(P0) == upd}
            t.shot(os.path.join(out, "force%d.png" % force))
        finally:
            t.close()
    a, b = res[0], res[1]
    if not (a["ready"] and b["ready"] and a["upd"] and b["upd"]):
        P.append("Samus was not the player: %r" % res)
    if (a["x"], a["y"]) != (b["x"], b["y"]):
        P.append("with the Soma switch byte non-zero she moved differently: %r" % res)
    if b["byte"] != 0x40:
        P.append("Aria's byte at 0x03006000 was not given back: %r" % res)
    res["problems"] = P
    return not P, res


CHECKS["samus-soma-flag"] = soma_flag


# samus-in-aria on the seeded MARS base too (decision H5 names vanilla, mars and mars-demo).
from .samus_in_aria import samus_in_aria as _sia  # noqa: E402
CHECKS["samus-in-aria-mars-demo"] = lambda: _sia("mars-demo")
CHECKS["samus-in-aria-edges-mars-demo"] = lambda: edges("mars-demo")
from .samus_in_aria import samus_native_fusion as _snf  # noqa: E402
CHECKS["samus-native-fusion-mars-demo"] = lambda: _snf("mars-demo")
