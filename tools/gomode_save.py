#!/usr/bin/env python3
"""A go-mode save for an image of the Soma playtest mode (docs/design/m12-sax-soma.md 15; the lead, 2026-11-21: "can you
provide me a save file that's set to Go-mode so I can test the final sequence?").

    python3 tools/gomode_save.py [IMAGE] [--seed SEED] [--out SAV] [--no-check]
    python3 tools/gomode_save.py --probe [IMAGE]      # the Main Deck rooms next to the Operations Deck: their save pads

IMAGE defaults to build/samus-mode/aria-of-fusion-samus-mode.gba (make samus-mode); SEED to seeds/soma-pickups.json,
the seed the image was built with; SAV to build/gomode-save/<the image's SHA-1, 12 digits>.sav. The .sav is the 32 KiB
save chip (as mGBA keeps it beside a ROM of the same name); it is never committed.

Session M (one tracer session from a blank chip, mGBA through tools/sram_trace.py):
  1. FILE 1, NEW, SOMA: the castle's start (00-00).
  2. Everything the seed places, given into Aria's player block as the Soma unit's pickups give it (src/soma/pickups.c
     give: items, weapons and armour counted up to 9, a soul's owned nibble up to 9 with its second set's, an ability
     soul switched on; the seed's `start` souls are the new game's own already), and the seed's "special" thing (the
     charged swing) into the castle's copy of his record's status byte (src/aria/doppel.c struct Dg +0xF); then
     Mina's question, Yes, the station: his record is built from both (as the round-3 checks give a weapon).
  3. Fusion's side as the seed's spots leave it once taken (pickups.c: MARS's own call runs at each spot, and what it
     gave Samus is put back): every MARS major location's bit (MiscProgress +8: the bosses and their Core-X, the data
     rooms, the security rooms, the three consoles, whose story flags +0xC go with them), every minor location the
     seed names collected (TanksCollected), and every security level (gEquipment +0xD, MARS's bits). Go mode is the
     image's own (m12 15: the playtest images need no infant Metroid); no infant Metroid is given.
  4. His HP and MP at their maxima, the Operations Deck's save room (Main Deck room 44) by its door, onto the pad, standing still until
     the pad takes him, A at "Save data?": the station's own save (the kernel's commit, src/kernel).
  5. The chip is read and written to SAV.
Session C (unless --no-check): a fresh session with SAV, Continue on the new/continue screen: he arrives in that save
room (Fusion's loading pose, then play), as Soma, with his record (the charged swing); he walks RIGHT through its door,
the recharge room (81) and into the Operations Deck (13) by its bottom-left door: the SA-X boss waits there; put on the
top-left ledge (where the elevator brings him and the SA-X's own test wakes it; from the floor he would climb), it shows
itself and the SA-X's Soma (src/soma/mirror.c) takes it. Results in build/gomode-save/result.json; exit 0 when both hold.
"""
import argparse
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fusion_base  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SP  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402

ROOT = projconfig.ROOT
IMAGE = os.path.join("build", "samus-mode", "aria-of-fusion-samus-mode.gba")
OUT = os.path.join("build", "gomode-save")
ARIA_PLAYER = 0x0201325C                # Aria's player block (cvaos unk_1325C), his record's +0x10
OWN = {1: 0x38, 2: 0x58, 3: 0x93, 4: 0xC0, 5: 0xF8, 6: 0x112, 7: 0x136}     # pickups.c OWN, by the unit's kind
OWN2 = {4: 0xDC, 5: 0x105, 6: 0x124}
ABIL_ON = 0x13A
REC = 0x0203E800                        # hero.c: his record buffer (Aria's player block from +0x10)
R_CHG = 0x10 + 0x190 + 8                # his record's status byte +8: bit 0 the charged swing (charge.c)
DG_ST8 = 0x0203F2F0 + 0xF               # src/aria/doppel.c struct Dg +0xF: the castle's copy of it, which the castle's
                                        # exit writes into his record (aria_dg_status)
MISC = 0x030006AC                       # MARS MiscProgress: +8 MajorLocations (u32), +0xC StoryFlags (u16)
TANKS = 0x02037200                      # MARS TanksCollected: a bit by minor location index
EQUIP = 0x03001310                      # gEquipment: +0xD MARS's security level bits
STORY_CONSOLES = (1 << 4) | (1 << 5) | (1 << 6)    # MARS StoryFlag_BoilerCooling, _AnimalsFreed, _AuxiliaryPower
MAJORS = 24                             # MARS MajorLocation_MainDeckData .. _AuxiliaryPower
SECURITY_ALL = 0x1F                     # MARS's split security levels (security-unlock.s: the last event's 11111b)
SOMA_ON, SOMA_HP, SOMA_MP = 0x03006000, 0x03006030, 0x03006032
SH_MAXHP, SH_MAXMP = 0x03006128, 0x0300612A
MH_ON = 0x03006C41                      # mirror.c struct Mh +1: the mirror runs the SA-X sprite
SAVE_PAD, SAX_BOSS = 0x1F, 0xC0         # mf PSPRITE_SAVE_PAD, PSPRITE_SA_X_BOSS
OPS_DECK = 13                           # Main Deck room 13, the Operations Deck (m12 2)
# The Main Deck rooms whose doors lead into the Operations Deck (tools/fusion_doors.py on the MARS base): room 82 by
# door 194 (to room 13's top-left door 193), 35 by 79, 32 by 20, 81 by 99, 60 by 139. None holds a save pad (--probe).
NEXT_ROOMS = {82: 194, 35: 79, 32: 20, 81: 99, 60: 139}
# The Operations Deck's save room: Main Deck room 44 (0x2C; MARS's name, nonlinear/music.s; its save pad, the room's
# sprite data read by tools/spikes/soma-bosses/rooms.py), by its one door 192, then the recharge room 81 (doors 191 and
# 99) and the Operations Deck's bottom-left door 65 (its floor, x 288, y 1855).
SAVE_ROOM, SAVE_DOOR = 44, 192
PATH = (81, OPS_DECK)                   # the rooms he walks through, RIGHT, from the save room
# mf SaXBossWaitingToAppear (read): the SA-X wakes once Samus's y is more than 5.5 blocks above it (y < 736) and x is
# 20 to 23 blocks left of it (224 < x < 416): room 13's top-left ledge, where its elevator's door 193 brings him.
LEDGE = (288, 703)


def nib(t, off, i):
    return (t.read(ARIA_PLAYER + off + i // 2, 8) >> (4 if i & 1 else 0)) & 0xF


def give(t, kind, i, rec):
    """pickups.c give() on Aria's player block (castle, before the trip)."""
    if kind == 8:
        rec["special"].append(i)
        return
    if kind < 4:
        a = ARIA_PLAYER + OWN[kind] + i
        c = t.read(a, 8)
        if c < 9:
            t.write(a, 8, c + 1)
        return
    if kind == 5 and i:
        i -= 1
    if nib(t, OWN[kind], i) + (nib(t, OWN2[kind], i) if kind in OWN2 else 0) < 9:
        a = ARIA_PLAYER + OWN[kind] + i // 2
        t.write(a, 8, (t.read(a, 8) + (0x10 if i & 1 else 0x01)) & 0xFF)
    if kind == 7:
        a = ARIA_PLAYER + ABIL_ON + (i >> 3)
        t.write(a, 8, t.read(a, 8) | (1 << (i & 7)))


def seed_things(seed, rom):
    """Every (unit kind, index) the seed's spots give, in the seed's order."""
    out = []
    for got in SP.resolve_gets(seed, rom):
        for kind, ix in got:
            out.append((SP.KINDS[kind][3], ix))
    return out


def soma_new(t, p, P):
    """As soma_boss.to_station up to Mina: FILE 1, NEW, SOMA, the opening's text passed, in play at 00-00."""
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


def to_station(t, p, P):
    SM.talk(p, SM.MINA_X)
    SM.go_yes(p, P, "yes")
    return SM.release(t)


def owned(t, base):
    """What his record (or Aria's player block, base - 0x10) holds: kinds of items, weapons, armour with a count, souls
    with an owned nibble (both sets), ability souls switched on."""
    b = bytes(t.mem(base, 0x190))
    nibs = lambda o, n: sum(1 for i in range(n) if (b[o + i // 2] >> (4 if i & 1 else 0)) & 0xF)
    return {"items": sum(1 for x in b[0x38:0x38 + 32] if x), "weapons": sum(1 for x in b[0x58:0x58 + 59] if x),
            "armour": sum(1 for x in b[0x93:0x93 + 45] if x), "red": nibs(0xC0, 56) + nibs(0xDC, 56),
            "blue": nibs(0xF8, 26) + nibs(0x105, 26), "yellow": nibs(0x112, 36) + nibs(0x124, 36),
            "ability": nibs(0x136, 8), "ability_on": b[0x13A]}


def room_of(t):
    return [t.read(B.AREA, 8), t.read(B.ROOM, 8)]


def probe(img):
    P, res = [], {}
    os.makedirs(os.path.join(ROOT, OUT), exist_ok=True)
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-probe"), timeout=170)
    p = AP.Play(t, P)
    try:
        soma_new(t, p, P)
        to_station(t, p, P)
        for room, door in NEXT_ROOMS.items():
            got = B.warp(t, 0, door)
            res[room] = {"door": door, "room": got, "sprites": [(s["id"], s["sec"], s["x"], s["y"])
                                                                  for s in B.sprites(t)]}
            res[room]["save_pad"] = any(s["id"] == SAVE_PAD and not s["sec"] for s in B.sprites(t))
    finally:
        t.close()
    print(json.dumps(res, indent=1))
    return res


def onto_pad(t, p, r, maxf=900):
    """In the save room: onto the save pad's platform, standing still until the pad takes him (Fusion's pose 32 on the
    pad), then A at the question; True once the save's text has run."""
    pad = next((s for s in B.sprites(t) if s["id"] == SAVE_PAD and not s["sec"]), None)
    r["pad"] = pad and [pad["x"], pad["y"]]
    if pad is None:
        return False
    B.to_x(t, pad["x"] - 120, 600, hop=True)
    taken = None
    for i in range(maxf):
        x = t.read(B.F_X, 16)
        if abs(x - pad["x"]) > 6 and i < 400:
            kk = ("RIGHT" if x < pad["x"] else "LEFT") + ("+A" if i % 40 < 14 else "")
        else:
            kk = "none"
        t.keys(kk)
        t.run(1)
        if t.read(B.F_POSE, 8) == 32:          # SPOSE_ON_SAVE_PAD
            taken = i
            break
    t.keys("none")
    r["taken_after"] = taken
    if taken is None:
        return False
    t.run(120)
    p.press("A", 2, 0)
    t.run(300)
    return True


def make(img, seed_path, sav):
    P, r = [], {"image": img, "image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "seed": seed_path}
    seed = SP.load(seed_path)
    arom = SP.aria_rom()
    frm = fusion_base.rom("mars")
    things = seed_things(seed, arom)
    entries, _ = SP.minor_table(frm, seed, arom)
    minors = [i for i, _, k in entries if k is not None]
    os.makedirs(os.path.dirname(sav), exist_ok=True)
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-make"), timeout=170)
    p = AP.Play(t, P)
    rec = {"special": []}
    try:
        soma_new(t, p, P)
        for kind, ix in things:
            give(t, kind, ix, rec)
        if 0 in rec["special"]:
            t.write(DG_ST8, 8, t.read(DG_ST8, 8) | 1)  # the charged swing: in the castle's copy, carried by the trip
        r["given"] = len(things)
        r["release"] = to_station(t, p, P)
        if r["release"]["room"] != [0, 0] or not t.read(SOMA_ON, 8):
            raise SystemExit("gomode_save: not at the station as Soma: %r" % r["release"])
        r["charged_swing_at_station"] = t.read(REC + R_CHG, 8) & 1
        r["record"] = owned(t, REC + 0x10)
        t.write(MISC + 8, 32, t.read(MISC + 8, 32) | ((1 << MAJORS) - 1))
        t.write(MISC + 0xC, 16, t.read(MISC + 0xC, 16) | STORY_CONSOLES)
        for i in minors:
            a = TANKS + (i >> 3)
            t.write(a, 8, t.read(a, 8) | (1 << (i & 7)))
        t.write(EQUIP + 0xD, 8, t.read(EQUIP + 0xD, 8) | SECURITY_ALL)
        r["world"] = {"majors": "0x%08X" % t.read(MISC + 8, 32), "story": "0x%04X" % t.read(MISC + 0xC, 16),
                      "minors": len(minors), "security": t.read(EQUIP + 0xD, 8)}
        r["room"] = B.warp(t, 0, SAVE_DOOR)
        if r["room"] != [0, SAVE_ROOM]:
            raise SystemExit("gomode_save: the warp did not reach Main Deck room %d: %r" % (SAVE_ROOM, r["room"]))
        t.write(SOMA_HP, 16, t.read(SH_MAXHP, 16))
        t.write(SOMA_MP, 16, t.read(SH_MAXMP, 16))
        chip0 = t.sram()
        ok = onto_pad(t, p, r)
        chip = t.sram()
        r["saved"] = ok and chip != chip0
        r["hp_mp"] = [t.read(SOMA_HP, 16), t.read(SOMA_MP, 16)]
        r["charged_swing"] = t.read(REC + R_CHG, 8) & 1
        r["problems_play"] = P + p.violations
    finally:
        t.close()
    if not r.get("saved"):
        raise SystemExit("gomode_save: the station's save did not change the chip: %r" % r)
    with open(sav, "wb") as f:
        f.write(chip)
    r["sav"] = sav
    r["sav_sha1"] = hashlib.sha1(chip).hexdigest()
    return r


def check(img, sav, r):
    """Session C: Continue from SAV; the save room, Soma; then the Operations Deck and the SA-X's coming."""
    P, c = [], {}
    t = T.Tracer(img, os.path.join(ROOT, OUT, "tmp-check"), timeout=170)
    p = AP.Play(t, P)
    try:
        t.sram_load(open(sav, "rb").read())
        t.cmd("reset")
        AP.wait_screen(p)
        AP.choose(p, "A")
        c["continue"] = AP.launch(p, "fusion", "Continue", P)
        for _ in range(240):
            t.run(1)
            if t.read(B.F_MODE, 16) == 1 and t.read(B.F_SUB, 16) == 2 and t.read(B.F_POSE, 8) != 61:
                break
        c["room"] = room_of(t)
        c["soma"] = t.read(SOMA_ON, 8)
        c["charged_swing"] = t.read(REC + R_CHG, 8) & 1
        c["record"] = owned(t, REC + 0x10)
        c["infants"] = t.read(0x0300003B + 3, 8)
        # RIGHT through the save room's door, the recharge room, into the Operations Deck (its bottom-left door)
        entered, rooms = None, [room_of(t)]
        for i in range(1500):
            t.keys("RIGHT+B" if i % 12 < 2 else "RIGHT")      # (his swing opens the hatches on the way)
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
            if room_of(t) != rooms[-1]:
                rooms.append(room_of(t))
            if room_of(t) == [0, OPS_DECK]:
                entered = i
                break
        t.keys("none")
        c["rooms"] = rooms
        c["entered_ops_deck"] = entered
        sax = None
        for i in range(60):
            t.run(1)
            sax = B.find(t, SAX_BOSS)
            if sax:
                break
        c["sax_waiting"] = sax
        # (from the floor he would climb to the top-left ledge, where the SA-X's own test wakes it: he is put there)
        t.run(30)
        t.write(B.F_X, 16, LEDGE[0])
        t.write(B.F_Y, 16, LEDGE[1])
        woke = None
        for i in range(600):
            t.keys("RIGHT" if i < 8 else "none")
            t.write(SOMA_HP, 16, 9999)
            t.run(1)
            if t.read(MH_ON, 8) == 1:
                woke = i
                break
        t.keys("none")
        c["mirror_after"] = woke
        t.shot(os.path.join(ROOT, OUT, "check-fight.png"))
        c["problems_play"] = P + p.violations
    finally:
        t.close()
    c["ok"] = (c["room"] == [0, SAVE_ROOM] and c["soma"] and c["charged_swing"] == r.get("charged_swing")
               and c["record"] == r.get("record")
               and c["rooms"] == [[0, SAVE_ROOM], [0, PATH[0]], [0, PATH[1]]] and sax is not None
               and woke is not None)
    return c


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?", default=os.path.join(ROOT, IMAGE))
    ap.add_argument("--seed", default=os.path.join(ROOT, SP.SEED))
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args(argv)
    img = os.path.abspath(a.image)
    if a.probe:
        probe(img)
        return 0
    sha = hashlib.sha1(open(img, "rb").read()).hexdigest()
    sav = os.path.abspath(a.out or os.path.join(ROOT, OUT, sha[:12] + ".sav"))
    r = make(img, a.seed, sav)
    if not a.no_check:
        r["check"] = check(img, sav, r)
    with open(os.path.join(ROOT, OUT, "result.json"), "w") as f:
        json.dump(r, f, indent=1, default=str)
    ok = a.no_check or r["check"]["ok"]
    print("%s %s for image %s (sav SHA-1 %s)" % ("OK" if ok else "FAILED", os.path.relpath(sav, ROOT), sha,
                                                  r["sav_sha1"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
