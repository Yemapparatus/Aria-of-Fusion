"""Round R2, lane D (docs/design/m14-drops.md): what lane F's R1 left of the foreign items (m14-foreign-items.md 9).

Images as drops-castle's image S (the one item pool, the hero units, the probe, both tables, a SeedSpec).

foreign-boxes     Samus in the castle (New as SOMA, then Samus made the hero and handed into the castle by the probe,
                  as a swap is seen by the kernel). An Aria weapon made beside her (Aria's own item routine, through
                  the probe's CALL) and moved onto her: his block counts it, her kit is unchanged, and Aria's box is
                  asked for the id 0x7F40 whose text is "Soma: <the weapon's name>" (Aria's head and ending kept).
                  An Aria soul made beside her: it flies to her and is absorbed into his block; its banner's name is
                  "Soma: <the soul's name>". Pictures of both. Mutation DROPS_MUT_NO_SOMA_BOX (Aria's own texts):
                  fails.
foreign-canister  Soma in 00-05 (New as SOMA): the soul canister the castle table names (flag 1, the table's
                  Missiles) broken by his weapon: the table's Fusion item comes out (an entity of ours from the
                  canister), not Aria's soul; taken: the foreign record holds Samus's Missiles (MARS upgrade 2).
                  Mutation SM_PK_MUT_CAN_SOUL (Aria's own soul, as before R2): fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import samus_breakables as SB_
from . import samus_pickups as SPK
from . import soma_visitor as V
from .drops import Session, image, P0, SLOT
from .foreign_items import BASE, foreign, own_trace, aria_in_play, to_room

import layout  # noqa: E402
import savelayout  # noqa: E402
import soma_pickups as SP  # noqa: E402

ITEM_CREATE, SOUL_CREATE = 0x08044054, 0x0804459C
BOX_ID, BUF = 0x02000420, 0x0203F2B8
PKA = 0x0203DCC0
BLK = 0x0201325C
G_EQ = 0x03001310
WEAPON = 0x24                          # Excalibur (weapon index 0x24; Aria's global id 33 + 0x24)
RED_SOUL = 5                           # red soul index 5 (0-based, as Aria's soul routine takes it)
ARIA_CANISTER = 0x08044840
FR_MAJORS = 0x08


def mutation(names):
    m = os.environ.get("FOREIGN_R2_MUTATE", "")
    return m, ({names[m]: 1} if m in names else None)


def text(t, n=48):
    b = bytes(t.mem(BUF, n))
    return b[:b.find(b"\0", 2) + 1] if b.find(b"\0", 2) >= 0 else b


def foreign_boxes(check="foreign-boxes"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"no-box": "DROPS_MUT_NO_SOMA_BOX"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    names = SP.names(SP.aria_rom())
    s = Session(img, info, out, "tmp-boxes")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        ok, box = F.probe(t, 10, V.SAMUS)
        want(ok and box[4] == 1, "the probe could not make Samus active")
        aid = s.p.exit_to(int(info["heroes"]["start_arrival"]["soma"], 16))
        want(aid is not None and aria_in_play(t, 60), "no castle arrival as Samus (%r)", aid)
        elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
        want(t.read(P0, 32) & ~1 == SPK._symbol(elf, "sm_update"), "Samus is not the hero in the castle")
        x, y = t.read(P0 + 0x42, 16), t.read(P0 + 0x46, 16)
        # an Aria weapon beside her
        blk0, eq0 = bytes(t.mem(BLK, 0x190)), bytes(t.mem(G_EQ, 16))
        before = s.pool()
        s.call(s.code(ITEM_CREATE), (x + 24) & 0xFFFF, (y - 16) & 0xFFFF, 0xFF, 33 + WEAPON, 0)
        new = [k for k, v in s.pool().items() if k not in before and v[0] == "item"]
        want(len(new) == 1, "the weapon was not made: %r", s.pool())
        if new:
            want(s.onto_him(new[0], 60), "the weapon was not taken")
            t.run(3)
            t.shot(os.path.join(out, "box.png"))
            want_text = b"\x01\x00Soma: " + names["weapon"][WEAPON].encode("latin1") + b"\x06\x0a\x00"
            r["box"] = {"id": "0x%04X" % t.read(BOX_ID, 16), "text": text(t).hex(), "wanted": want_text.hex()}
            want(t.read(BOX_ID, 16) == 0x7F40 and text(t) == want_text, "the box: %r", r["box"])
            blk1, eq1 = bytes(t.mem(BLK, 0x190)), bytes(t.mem(G_EQ, 16))
            r["weapon_count"] = (blk0[0x58 + WEAPON], blk1[0x58 + WEAPON])
            want(blk1[0x58 + WEAPON] == blk0[0x58 + WEAPON] + 1, "his block's count of the weapon: %r",
                 r["weapon_count"])
        # an Aria soul beside her: it flies to her; its banner
        for i in range(48):
            t.write(BUF + i, 8, 0)
        before = s.pool()
        s.call(s.code(SOUL_CREATE), (x + 24) & 0xFFFF, (y - 16) & 0xFFFF, 0, RED_SOUL, 0)
        new = [k for k, v in s.pool().items() if k not in before and v[0] == "soul"]
        want(len(new) == 1, "the soul was not made: %r", s.pool())
        cnt0 = t.read(BLK + 0xC0 + RED_SOUL // 2, 8) >> (4 if RED_SOUL & 1 else 0) & 0xF
        shot = False
        for f in range(240):
            t.run(1)
            if not shot and new and new[0] not in s.pool():
                t.run(8)
                t.shot(os.path.join(out, "banner.png"))
                shot = True
            if shot and f > 60:
                break
        cnt1 = t.read(BLK + 0xC0 + RED_SOUL // 2, 8) >> (4 if RED_SOUL & 1 else 0) & 0xF
        want_text = b"\x01\x00Soma: " + names["red soul"][RED_SOUL].encode("latin1") + b"\x06\x0a\x00"
        r["soul"] = {"absorbed": shot, "count": (cnt0, cnt1), "text": text(t).hex(), "wanted": want_text.hex(),
                     "composed": t.read(PKA + 0x3F, 8)}
        want(shot and cnt1 == cnt0 + 1, "the soul was not absorbed into his block: %r", r["soul"])
        want(text(t) == want_text, "the soul's banner text: %r", r["soul"])
        own_trace(t, out, "boxes", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


def foreign_canister(check="foreign-canister"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defs = mutation({"aria-soul": "SM_PK_MUT_CAN_SOUL"})
    img, info = image(check + ("-mut-" + mut if defs else ""), out, defines=defs)
    res, problems = {"mutation": mut or None, "base": BASE}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    S = savelayout.load(one_pool=True)
    delta = layout.load().aria_delta
    s = Session(img, info, out, "tmp-can")
    t = s.t
    r = res
    try:
        aid = s.p.new(soma=True)
        want(aid is not None and aria_in_play(t), "New as Soma did not reach the castle (%r)", aid)
        want(to_room(t, 0, 5, 215, 300), "00-05 was not entered")
        t.run(10)
        pl = SPK.pool(t, delta, s.ours)
        can = next((e for e in pl if e["flag"] == 1 and e["upd"] == "0x%08X" % ARIA_CANISTER), None)
        r["canister"] = can and can["slot"]
        want(can is not None, "00-05's canister (flag 1) is not Aria's canister: %r", pl)
        if can:
            before = s.pool()
            k = SB_.hit_one(t, P0 + can["slot"] * SLOT, False, 160)
            t.keys("none")
            t.run(6)
            new = {k2: v for k2, v in s.pool().items() if k2 not in before}
            r["broken_after"] = k
            r["made"] = new
            ours = [k2 for k2, v in new.items() if v[0] == "ours" and v[3] & 0x80 and v[4] == 1]
            want(len(ours) == 1, "the broken canister gave %r, not the table's Fusion item", new)
            t.shot(os.path.join(out, "canister.png"))
            if ours:
                want(s.onto_him(ours[0], 60), "the canister's item was not taken")
                t.run(2)
                v, fr = foreign(S, t.sram())
                r["foreign"] = fr and fr.hex()
                want(v and fr[FR_MAJORS] & 0x04, "the foreign record lacks Samus's Missiles: %r", r["foreign"])
        own_trace(t, out, "can", info, S, want, r)
    finally:
        s.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"foreign-boxes": foreign_boxes, "foreign-canister": foreign_canister}
