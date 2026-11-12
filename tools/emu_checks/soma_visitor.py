"""Soma as the visitor hero in Fusion (docs/design/m3-soma-in-fusion.md): the shipping Soma unit (src/soma) behind the
kernel's active hero, and the Fusion hooks that write his record (src/fusion/crossing.c, visitor_store).

soma-visitor  One tracer session on a front-end image with the hero question, the hero units (--hero-units) and the
              test unit hero-probe (src/kernel/testhooks/hero-probe: it writes a record or hands over on command, from
              either engine). Blank chip. In order (file 1):
                A  New with SOMA: Soma's start arrival in the castle (0x8003). His player block is read from Aria's
                   RAM and made into a record (port-hero-records.md) with HP 123 and MP 45; it is not written yet.
                B  A hand-over to Fusion's arrival s1-save-room (0x0003) with no Soma record in the block: the
                   visitor fresh. From the first in-game frame the switch is set (Soma is the player); HP 320, MP 120
                   (numbers.h); Samus's gEquipment is what a vanilla new game gives her on that base. Back to the
                   castle by hand-over: the unit wrote no Soma record (it cannot build an Aria player block).
                C  The record of A written in Aria (the probe), then a hand-over to 0x0003: HP 123, MP 45 from the
                   record, and the record the unit read equals the one written, byte for byte.
                D  A station save as Soma (HP poked to 111; he jumps onto the save pad and saves, the real
                   Sram_QuickSave path): the committed block holds his record with HP 111 and every other payload
                   byte as written; the active hero is Soma; Samus's record is still not valid; Fusion's committed
                   slot holds Samus's gEquipment exactly as she had it (the host's hero untouched, H2).
                E  A death as Soma (HP 1, a sprite moved onto him): Fusion's death, the kernel's restore, Continue in
                   Fusion: Soma again, HP 111 (the checkpoint's), in the save room.
                F  A hand-over to the tube room (0x0001), HP 88 and MP 33 poked, LEFT into the tube: the real exit
                   (fusion_leave) into the castle. The live block holds his record with HP 88 / MP 33 and every other
                   payload byte as written; Fusion's live slot holds Samus's gEquipment unchanged.
                G  A hand-over back to a different boundary end, s1-s2-tube-s1 (0x000A): Soma again, HP 88, MP 33,
                   and the record he read equals the live block's (the whole record); Samus's gEquipment as at B.
                H  Ownership: every chip store of the session from a known writer into its own rows.
soma-visitor-mars, soma-visitor-mars-demo  The same on the MARS bases (skipped, not failed, without the MARS patch).
Also a SKIP, with the build's message, if hero-probe cannot be built beside the Samus unit (both once patched Aria's
SoftResetCheck): the hand-overs need the probe.

Mutations (SOMA_VISITOR_MUTATE, applied to the built image under the check's own folder): "resolve-off" makes
soma_resolve return at once (the kernel is never asked: Samus plays); "store-off" makes soma_hero_store return at once
(no record written at a save or an exit); "host-energy" (no image change) lowers Samus's energy by 1 in RAM while Soma
is the hero, standing in for a port that touches the host's hero (H2). Each must make this check fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F

import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

HBUF = 0x0203E800                 # the probe's buffer, and the unit's record buffer (hero.c REC)
CMD_HERO_WRITE, CMD_HERO_EXIT = 9, 11
SAMUS, SOMA, NO_HERO = 0, 1, 5    # NO_HERO: the probe's exit then writes no record (kernel_hero_write refuses it)
GS_IN_GAME = 4
ARIA_PLAYER = 0x0201325C          # Soma's player block (cvaos ewram.h unk_1325C), 0x190 bytes
SOMA_ON, SOMA_HP, SOMA_MP = 0x03006000, 0x03006030, 0x03006032
SH = 0x03006120                   # hero.c struct SomaHero
G_EQUIPMENT = 0x03001310          # Fusion gEquipment, 0x10 bytes
SPRITE1 = 0x03000140 + 0x38       # sprite slot 1
F_X, F_Y = 0x03001244 + 0x16, 0x03001244 + 0x18
SAVE_ROOM, TUBE_ROOM = 0x0003, 0x0001
OTHER_END = 0x000A                # s1-s2-tube-s1
ARIA_START = 0x8003
FRESH_HP, FRESH_MP = 320, 120     # src/soma/numbers.h
PAYLOAD = 0x1A0


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def soma_record(block, hp, mp, engine=0xA0):
    """A Soma record (port-hero-records.md): header, the 0x190-byte player block with HP and MP set, 0x10 status."""
    p = bytearray(block[:0x190]) + bytes(0x10)
    p[0x1E:0x20] = hp.to_bytes(2, "little")
    p[0x20:0x22] = mp.to_bytes(2, "little")
    c = crc16(p)
    hdr = bytes([2, 1]) + PAYLOAD.to_bytes(2, "little") + c.to_bytes(2, "little") + bytes([engine]) + bytes(9)
    return hdr + bytes(p)


def payload_diff(a, b, skip=((0x1E, 0x22),)):
    """Payload byte offsets where records a and b differ, outside the skipped ranges (HP, MP)."""
    out = []
    for i in range(PAYLOAD):
        if any(lo <= i < hi for lo, hi in skip):
            continue
        if a[0x10 + i] != b[0x10 + i]:
            out.append(i)
    return out


MUTATIONS = {"resolve-off": "soma_resolve", "store-off": "soma_hero_store"}


def mutate(img, info, name):
    """Make the named unit routine return at once (bx lr at its entry), in the built image."""
    import subprocess
    elf = info["units"]["soma"]["elf"]
    nm = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                      ".tools", "arm-gnu-toolchain-14.3.rel1", "bin", "arm-none-eabi-nm")
    syms = dict((ln.split()[2], int(ln.split()[0], 16)) for ln in subprocess.check_output([nm, elf], text=True)
                .splitlines() if len(ln.split()) == 3)
    a = syms[MUTATIONS[name]] & ~1
    with open(img, "r+b") as f:
        f.seek(a - 0x08000000)
        f.write(bytes([0x70, 0x47]))     # Thumb bx lr
    return "0x%08X" % a


def soma_visitor(check="soma-visitor", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_VISITOR_MUTATE", "")
    name = "soma-visitor" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe", **C.base_opts(base))
    except Exception as e:      # noqa: BLE001 - the build's own error, reported
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            # The hand-overs of this check come from the test unit hero-probe, whose Aria hook is on the same
            # routine as the Samus unit's (SoftResetCheck). Reported as a skip, with the reason, not as a pass:
            # docs/design/m3-soma-in-fusion.md 8.
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems, steps = {"mutation": mut or None}, [], {}
    if mut in MUTATIONS:
        res["mutated_at"] = mutate(img, info, mut)
    S = savelayout.load()

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    def wait_aria(maxf=600):
        met, _ = t.until(maxf, F.A_GS, 8, "==", GS_IN_GAME)
        t.run(20)
        return met

    def first_fusion_frame(maxf=600):
        """From a hand-over: run frame by frame to the first lit frame of the Fusion arrival (anything not all
        black); (reached, the switch byte at that frame). Before it the screen is black, which is allowed."""
        for _ in range(maxf):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                return True, t.read(SOMA_ON, 8)
        return False, None

    def exit_to(to, hero=NO_HERO):
        for i, a in enumerate((hero, to & 0xFF, to >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, CMD_HERO_EXIT)      # the probe hands over and never answers
        return F.catch_entry(t, 60)

    def put_record(rec):
        for i in range(0, len(rec), 4):
            t.write(HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
        ok, box = F.probe(t, CMD_HERO_WRITE, SOMA)
        return ok and box[4] == 1

    def sh():
        b = t.mem(SH, 16)
        return {"resolved": b[0], "hero": b[1], "recValid": b[2], "stores": b[3],
                "store": int.from_bytes(b[4:8], "little"), "hp": t.read(SOMA_HP, 16), "mp": t.read(SOMA_MP, 16),
                "on": t.read(SOMA_ON, 8)}

    def shared(live):
        chip = bytes(t.sram())
        a = S.shared_row(0, live)
        return S.unpack_shared(chip[a:a + S.sb_used])

    def slot(live):
        chip = bytes(t.sram())
        lo, n = S.slot("fusion", 0, live)
        return chip[lo:lo + n]

    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        # A. New with SOMA
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        aid = F.catch_entry(t, 40)
        t.keys("none")
        want(aid == ARIA_START, "A: New with SOMA entered %r", aid)
        want(wait_aria(), "A: Aria never reached play")
        pblock = bytes(t.mem(ARIA_PLAYER, 0x190))
        rec0 = soma_record(pblock, 123, 45)
        steps["A"] = {"entry": aid, "aria_hp": int.from_bytes(pblock[0x1E:0x20], "little")}

        # B. fresh visitor
        aid = exit_to(SAVE_ROOM)
        met, on_first = first_fusion_frame()
        t.run(30)
        s = sh()
        e0 = bytes(t.mem(G_EQUIPMENT, 16))
        t.shot(os.path.join(out, "B-fresh.png"))
        steps["B"] = {"entry": aid, "in_game": met, "switch_first_frame": on_first, "sh": s, "equipment": e0.hex()}
        want(aid == SAVE_ROOM and met, "B: no Fusion arrival (%r)", aid)
        want(on_first == 1, "B: the switch is %r at the first in-game frame (Soma must be the player from the start)",
             on_first)
        want(s["on"] == 1 and s["hero"] == SOMA and s["recValid"] == 0, "B: unit state %r", s)
        want((s["hp"], s["mp"]) == (FRESH_HP, FRESH_MP), "B: fresh HP/MP %r", (s["hp"], s["mp"]))
        aid = exit_to(ARIA_START)
        want(wait_aria(), "B: back in Aria never reached play")
        v = shared(True)
        steps["B_block"] = {"valid": v and v["valid"], "active": v and v["active"]}
        want(v and v["active"] == SOMA and not v["valid"]["soma"], "B: a Soma record appeared from a fresh visit: %r",
             steps["B_block"])

        # C. with a record
        want(put_record(rec0), "C: the probe could not write the record")
        aid = exit_to(SAVE_ROOM)
        met, on_first = first_fusion_frame()
        t.run(30)
        s = sh()
        got = bytes(t.mem(HBUF, 0x1B0))
        steps["C"] = {"entry": aid, "switch_first_frame": on_first, "sh": s}
        want(on_first == 1 and s["recValid"] == 1 and (s["hp"], s["mp"]) == (123, 45), "C: arrival with a record %r",
             s)
        want(got == rec0, "C: the record read in Fusion differs from the one written")
        want(bytes(t.mem(G_EQUIPMENT, 16)) == e0, "C: Samus's gEquipment differs from B's")

        # D. a station save as Soma
        if mut == "host-energy":
            t.write(G_EQUIPMENT, 16, t.read(G_EQUIPMENT, 16) - 1)   # stands in for a port that spends Samus's energy
        t.write(SOMA_HP, 16, 111)
        seq = [("none", 40), ("RIGHT", 60), ("none", 20), ("A", 10), ("RIGHT+A", 3), ("A", 5), ("none", 10),
               ("A", 30), ("none", 120), ("A", 2), ("none", 300), ("A", 2), ("none", 200)]
        for k, n in seq:
            t.keys(k)
            t.run(n)
        t.keys("none")
        d = F.directory(t)
        cb = shared(False)
        crec = cb and bytes(cb["records"]["soma"])
        cslot = slot(False)
        steps["D"] = {"directory": d, "committed_active": cb and cb["active"], "valid": cb and cb["valid"],
                      "hp": crec and int.from_bytes(crec[0x2E:0x30], "little"), "sh": sh()}
        t.shot(os.path.join(out, "D-saved.png"))
        want(d and d["committed"][0] and d["shared_committed"][0], "D: no checkpoint with a block: %r", d)
        want(cb and cb["active"] == SOMA and cb["valid"]["soma"] and not cb["valid"]["samus"],
             "D: committed block %r", steps["D"])
        # stage 4 (m4-soma-combat.md): his MP comes back on the station as in Aria (1 every 64 frames), so the MP
        # saved is what he had by then: at least the record's 45, at most what he has now.
        d_mp = crec and int.from_bytes(crec[0x30:0x32], "little")
        steps["D"]["mp"] = d_mp
        want(crec and int.from_bytes(crec[0x2E:0x30], "little") == 111 and 45 <= d_mp <= steps["D"]["sh"]["mp"] <= 57
             and not payload_diff(crec, rec0) and crec[4:6] == crc16(crec[0x10:]).to_bytes(2, "little"),
             "D: the committed Soma record is not the visitor as saved")
        want(e0 in cslot, "D: Fusion's committed slot does not hold Samus's gEquipment as she had it")

        # E. a death as Soma. First a later live record (HP 55, as an exit would leave it) and a fresh entry into
        # the save room, so that the restore must bring back the checkpoint's HP (111), not the live one.
        want(put_record(soma_record(pblock, 55, 45)), "E: the probe could not write the HP 55 record")
        aid = exit_to(SAVE_ROOM)
        met, on_first = first_fusion_frame()
        t.run(30)
        hp_before = t.read(SOMA_HP, 16)
        want(hp_before == 55, "E: the live record's HP 55 was not used at the arrival (%r)", hp_before)
        # fix.py death's keys (tools/spikes/soma-all): swing open the left hatch, walk into the next room, HP 1, then
        # sprite slot 1 onto him.
        for k, n in (("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10)):
            t.keys(k)
            t.run(n)
        t.write(SOMA_HP, 16, 1)
        t.run(1)
        t.write(SPRITE1 + 4, 16, t.read(F_X, 16))
        t.write(SPRITE1 + 2, 16, t.read(F_Y, 16) + 1)
        modes = set()
        for _ in range(700):
            t.run(1)
            modes.add(t.read(F.F_MODE, 16))
            if 8 in modes and t.read(F.F_MODE, 16) == 1 and t.read(SH, 8) == 1:
                break
        t.run(30)
        s = sh()
        steps["E"] = {"modes": sorted(modes), "sh": s, "room": t.read(F.F_ROOM, 8)}
        t.shot(os.path.join(out, "E-after-death.png"))
        # Fusion's loading-save animation (pose 0x3D) runs about 5 s (measured: animation frame 27 of it after 75
        # frames, its last frame's timer still counting), then the facing-foreground pose waits for a direction.
        t.run(330)
        steps["E"]["pose_before_input"] = t.read(0x03001245, 8)
        t.keys("RIGHT")
        t.run(40)
        t.keys("none")
        t.run(20)
        steps["E"]["later"] = {"pose": t.read(0x03001245, 8), "hud_box": t.read(0x03006130, 8), "sh": sh()}
        t.shot(os.path.join(out, "E-later.png"))
        want(steps["E"]["later"]["hud_box"] == 1, "E: Soma's HUD is not back after the Continue and a step: %r",
             steps["E"]["later"])
        want(8 in modes, "E: Fusion's death state (game mode 8) never came: %r", sorted(modes))
        want(s["on"] == 1 and (s["hp"], s["mp"]) == (111, d_mp), "E: after the death %r (the checkpoint's MP is %r)",
             s, d_mp)
        want(bytes(t.mem(G_EQUIPMENT, 16)) == e0, "E: Samus's gEquipment after the restore differs from the save's")

        # F. the real exit as Soma
        aid = exit_to(TUBE_ROOM)
        met, on_first = first_fusion_frame()
        t.run(30)
        t.write(SOMA_HP, 16, 88)
        t.write(SOMA_MP, 16, 33)
        t.keys("LEFT")
        aid2 = F.catch_entry(t, 400)
        t.keys("none")
        lb = shared(True)
        lrec = lb and bytes(lb["records"]["soma"])
        lslot = slot(True)
        steps["F"] = {"entry_tube": aid, "exit_to": aid2, "valid": lb and lb["valid"],
                      "hp": lrec and int.from_bytes(lrec[0x2E:0x30], "little"),
                      "mp": lrec and int.from_bytes(lrec[0x30:0x32], "little"),
                      "live_bit": F.directory(t)}
        want(aid == TUBE_ROOM and on_first == 1, "F: tube arrival %r, switch %r", aid, on_first)
        want(aid2 is not None and aid2 & 0x8000, "F: LEFT into the tube made no crossing into Aria (%r)", aid2)
        want(lb and lb["active"] == SOMA and lb["valid"]["soma"] and not lb["valid"]["samus"], "F: live block %r",
             steps["F"])
        want(lrec and steps["F"]["hp"] == 88 and 33 <= steps["F"]["mp"] <= 35 and not payload_diff(lrec, rec0)
             and lrec[4:6] == crc16(lrec[0x10:]).to_bytes(2, "little"), "F: the live Soma record is not as he left")
        want(e0 in lslot, "F: Fusion's live slot does not hold Samus's gEquipment unchanged")
        want(wait_aria(), "F: the castle never reached play")

        # G. back through a different boundary end
        aid = exit_to(OTHER_END)
        met, on_first = first_fusion_frame()
        t.run(30)
        s = sh()
        got = bytes(t.mem(HBUF, 0x1B0))
        steps["G"] = {"entry": aid, "switch_first_frame": on_first, "sh": s, "room": t.read(F.F_ROOM, 8)}
        t.shot(os.path.join(out, "G-other-end.png"))
        want(aid == OTHER_END and on_first == 1 and (s["hp"], s["mp"]) == (88, steps["F"]["mp"]), "G: %r", steps["G"])
        want(lrec is not None and got == lrec, "G: the record read differs from the live block's")
        want(bytes(t.mem(G_EQUIPMENT, 16)) == e0, "G: Samus's gEquipment differs from B's")

        # H. ownership
        path = os.path.join(out, "trace.csv")
        t.save_trace(path)
        own = T.classify(T.read_trace(path), T.writers(info), S, reads=t.reads())
        res["save_chip"] = {k: own.get(k) for k in ("stores", "violations", "first_violations", "by_writer", "ok")}
        want(own.get("ok"), "H: save-chip ownership: %r", res["save_chip"])
    finally:
        t.close()
    res["steps"] = steps
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-visitor": soma_visitor,
          "soma-visitor-mars": lambda: soma_visitor("soma-visitor-mars", "mars"),
          "soma-visitor-mars-demo": lambda: soma_visitor("soma-visitor-mars-demo", "mars-demo")}
