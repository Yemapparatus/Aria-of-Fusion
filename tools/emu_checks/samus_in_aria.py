"""Samus as the hero in the castle (docs/design/m3-samus-in-aria.md): the shipping Samus unit (src/samus, built with
--hero-units) behind the kernel's active-hero byte. One tracer session, emulator only (mGBA 0.10.5, HLE BIOS).

samus-in-aria       An Aria-only front-end image with the hero units and the question (start arrival of BOTH heroes
                    aria:dance-hall-03-23; a test define sends 03-23 door 1 to the 00-00 arrival, so leaving 03-23
                    is the kernel's real hand-over into a different boundary end). Blank chip.
                    A  New on FILE 1 with SAMUS: slot 0's update is the unit's sm_update from the first frame in play
                       (Soma's update never runs), her energy is Fusion's new game (99 of 99, no missiles), the Julius
                       byte 0x02013266 is 0, Soma's player block is Aria's fresh new-game block (level 1, gold 0).
                    B  Her energy 57 and missiles 7 of 10 are set; Soma's gold is set to 4242 (as a pickup would) and
                       one world bit (an event flag) is set; RIGHT through 03-23 door 1: a crossing into 00-00. The
                       live block holds a valid Samus record with exactly her equipment; she arrives in 00-00 as the
                       player with the whole record applied (energy 57, missiles 7/10, every byte of gEquipment
                       0x00-0x0C as left); Soma's player block in Aria is as at A except the four words that hold her
                       figures while she plays and the gold she collected, which stays (m4-samus-life.md; until m4
                       the whole block went back and the gold was lost); the world bit is kept; the Julius byte is 0.
                    C  A statue save as Samus (save room 0:14): one commit; the statue heals her (m4); the
                       checkpoint's block names Samus with her record (energy as at the save, her maximum).
                    D  Energy 1 and gold 999 after the save, then a zombie's hit: her own death (m4: slot 0 keeps her
                       update) and the kernel's restore, Continue at the statue with Samus the player, her energy as
                       at the save, Soma's block as at the save (gold 4242).
                    E  Soma's HP word is her energy one for one (m4): 40 off the word is 40 off her energy. The scale
                       of a real hit (k = 0.5) is inside Aria's DamagePlayer and is checked by samus-life.
                    Every store of the session passes the ownership rules.
samus-in-aria-mars  The same on the MARS Fusion base (the Fusion patches of the unit are guarded and applied per
                    base).
samus-native-soma   The same image with SOMA chosen: slot 0's update is Soma's own, the visitor hook word is zero,
                    and 300 frames of the same inputs leave the same player block, slot 0 position and frame counter
                    as an image without the hero units (vanilla behaviour as today's image has it).
"""
import os

from . import _common as C
from . import aria_save as AS
from . import frontend_common as F
from .aria_checkpoint import Run
from .crossing_progress import aria_room_request
from .save_survival import aria_statue_save

import sram_trace as T  # noqa: E402

START = "aria:dance-hall-03-23"
START_ID = 0x8001
LOOP_TARGET = 0x8002                    # 03-23 door 1 -> castle-corridor-00-00 (test define, as aria-checkpoint)
CONTINUE_ID = 0x8000 | F.LOCAL_CONTINUE
SB = 0x02035800                          # her swap buffer: Fusion IWRAM 0x03000000 + x lives at SB + x
EQ = SB + 0x1310                         # gEquipment in it
VIS = 0x0203F400
VIS_REC = VIS + 0x190
VISV = VIS + 0x1C0
HOOK = 0x0203F7F0
JULIUS = 0x02013266
PLAYER = (0x0201325C, 0x0201325C + 0x190)
HP, MAXHP, GOLD = 0x0201327A, 0x0201327E, AS.GOLD
P0 = 0x020004E4


def unit_symbol(info, unit, name):
    """The address of a global of a built unit (its ELF, through nm), with bit 0 set for Thumb code."""
    import subprocess
    import projconfig
    elf = os.path.join(projconfig.ROOT, info["units"][unit]["elf"])
    nm = projconfig.tool(projconfig.load(), "nm")
    for line in subprocess.run([nm, elf], capture_output=True, text=True, check=True).stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2] == name:
            return int(parts[0], 16) | (1 if parts[1] in "tT" else 0)
    raise KeyError(name)


# Deliberate breakage (each check shown to fail under it; docs/design/m3-samus-in-aria.md 8). AOF_SAMUS_MUTATE=name
# patches a copy of the built image under the check's own output folder (never a source file):
#   visitor-off   the unit's visitor hook returns at once: no record written, Soma's block not put back
#   kernel-samus  the kernel's kernel_hero_active always answers Samus (the selector cannot see Soma)
#   gate-open     the Fusion collision gate always takes the Aria path (her magic word test removed)
MUTATIONS = ("visitor-off", "kernel-samus", "gate-open")
THUMB_RET = {"r0=0": b"\x00\x20\x70\x47", "r0=2": b"\x02\x20\x70\x47"}


def mutate(img, info, out):
    name = os.environ.get("AOF_SAMUS_MUTATE")
    if not name:
        return img, None
    if name not in MUTATIONS:
        raise ValueError("AOF_SAMUS_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    with open(img, "rb") as fh:
        data = bytearray(fh.read())

    def put(addr, b):
        off = (addr & ~1) - 0x08000000
        data[off:off + len(b)] = b
    if name == "visitor-off":
        put(unit_symbol(info, "samus", "sm_visitor_event"), THUMB_RET["r0=2"])
    elif name == "kernel-samus":
        put(int(info["kernel_symbols"]["kernel_hero_active"], 16), THUMB_RET["r0=0"])
    elif name == "gate-open":
        a = unit_symbol(info, "samus", "sm_checkcollision_gate") & ~1
        put(a + 12, b"\x00\xe0")             # the bne after the magic compare becomes a branch to the next line
    path = os.path.join(out, "mutated-%s.gba" % name)
    with open(path, "wb") as fh:
        fh.write(data)
    return path, name


def block(t):
    return AS.read_bytes(t, *PLAYER)


def equip(t):
    return bytes(t.read(EQ + i, 8) for i in range(0x10))


def her(t):
    return {"energy": t.read(EQ, 16), "max_energy": t.read(EQ + 2, 16), "missiles": t.read(EQ + 4, 16),
            "max_missiles": t.read(EQ + 6, 16), "upd": "0x%08X" % t.read(P0), "julius": t.read(JULIUS, 8),
            "asked": t.read(VISV, 8), "hero": t.read(VISV + 1, 8), "rec_valid": t.read(VISV + 2, 8),
            "applied": t.read(VISV + 4, 8), "records_written": t.read(VISV + 8), "hits": t.read(VISV + 0x10),
            "hook": "0x%08X" % t.read(HOOK), "gold": t.read(GOLD), "hp": t.read(HP, 16), "max_hp": t.read(MAXHP, 16)}


def wait_her(t, upd, maxf=900):
    """Run until slot 0 runs her update and she has been set up (VIS applied) and is in play; frame or None."""
    start = t.frame()
    while t.frame() - start < maxf:
        if t.read(P0) == upd and t.read(VISV + 4, 8) == 1 and t.read(C.A_MENU, 8) == 1 \
                and (t.read(C.A_LOCK, 8) >> 2) == 0:
            t.run(10)
            return t.frame()
        t.run(2)
    return None


def choose(t, hero):
    """On the screen: New on FILE 1, then the hero (0 SAMUS, 1 SOMA) and A."""
    F.wait_screen(t)
    F.key(t, "A")                       # FILE 1: the action list
    F.key(t, "A")                       # NEW: the question
    F.key(t, "UP" if hero == 0 else "DOWN")
    F.key(t, "A")


def _image(base, name, defines=None):
    opts = C.base_opts(base) if base else {}
    d = {"AOF_ARIA_TEST_EXIT_TARGET": LOOP_TARGET}
    d.update(defines or {})
    return C.build_variant(name + C.base_suffix(base) + ("-" + "-".join(sorted(defines)) if defines else ""),
                           units="aria", front_end=True, hero_screen=True, hero_units=True,
                           start_arrival=START, start_arrival_samus=START, defines=d, **opts)


def samus_in_aria(base=None):
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    tag = "samus-in-aria" + C.base_suffix(base)
    out = C.out_dir(tag)
    S = C.savelayout.load()
    owners, P = {}, []
    img, info = _image(base, "samus-aria")
    img, res_mut = mutate(img, info, out)
    upd = unit_symbol(info, "samus", "sm_update")
    res = {"base": base or "vanilla", "mutation": res_mut}

    def want(ok, msg, *a):
        if not ok:
            P.append(msg % a if a else msg)

    def body(t, ctx):
        f = {}
        # A
        choose(t, 0)
        fr = wait_her(t, upd)
        a = her(t)
        a["frame"] = fr
        a["facts"] = AS.facts(t)
        f["A"] = a
        blk_a = block(t)
        want(fr is not None, "A: Samus never became the player (update 0x%08X expected): %r", upd or 0, a)
        want(a["energy"] == 99 and a["max_energy"] == 99 and a["missiles"] == 0 and a["max_missiles"] == 0
             and equip(t)[4:0x0D] == bytes(9),
             "A: not Fusion's new game: %r", a)
        want(a["julius"] == 0 and a["hero"] == 0 and a["rec_valid"] == 0, "A: selector or record state wrong: %r", a)
        want(a["facts"]["level"] == 1 and a["facts"]["gold"] == 0, "A: Soma's block not fresh: %r", a["facts"])
        t.shot(os.path.join(out, "A-samus.png"))
        # B
        t.write(EQ, 16, 57)
        t.write(EQ + 4, 16, 7)
        t.write(EQ + 6, 16, 10)
        t.write(GOLD, 32, 4242)
        t.write(AS.EVENT_FLAGS + 8, 32, t.read(AS.EVENT_FLAGS + 8) | 0x00100400)
        eq_b = equip(t)
        wf = AS.walk_out(t, LOOP_TARGET)
        chip_b = t.sram()
        hv = S.hero_view(chip_b, 0)
        f["B_view"] = {k: (v.hex() if isinstance(v, (bytes, bytearray)) else v) for k, v in hv.items()
                       if k != "records"}
        rec = (hv.get("records") or {}).get("samus")
        want(wf is not None, "B: the crossing out of 03-23 did not happen")
        want(hv.get("active") in (0, "samus") and rec is not None and bytes(rec[0x10:0x1D]) == eq_b[:0x0D],
             "B: the live block has no Samus record with her equipment: %r / %r",
             f["B_view"], rec.hex() if rec else None)
        fr = wait_her(t, upd)
        b = her(t)
        b["frame"] = fr
        f["B"] = b
        eq_after = equip(t)
        want(fr is not None and eq_after[:0x0D] == eq_b[:0x0D],
             "B: she did not arrive as left: before %s after %s", eq_b.hex(), eq_after.hex())
        # m4 (docs/design/m4-samus-life.md): the HP and MP words and their maxima (block +0x1E..+0x25) hold her
        # figures while she plays, and Soma's values go back before every slot write; what she collected (the gold)
        # stays in his block. Nothing else of the block may change.
        gold_off = GOLD - PLAYER[0]
        diff = [i for i in range(len(blk_a)) if blk_a[i] != block(t)[i]
                and not 0x1E <= i < 0x26 and not gold_off <= i < gold_off + 4]
        want(not diff and t.read(GOLD) == 4242,
             "B: Soma's block changed beyond her four words and the gold she collected (offsets %r): gold %d",
             [hex(x) for x in diff[:8]], t.read(GOLD))
        want(t.read(AS.EVENT_FLAGS + 8) & 0x00100400 == 0x00100400, "B: the world bit was not kept")
        want(b["julius"] == 0, "B: Julius byte set")
        t.shot(os.path.join(out, "B-arrived.png"))
        # E (in 00-00, before the save): the HP word IS her energy (m4: one for one, no longer doubled), so 40 taken
        # off the word is 40 energy. The scale of a real hit is applied inside Aria's DamagePlayer, before the word is
        # touched, and is proved by samus-life (step C) with a real zombie against what the zombie takes off Soma.
        room_00 = t.read(C.A_ROOM)
        e0, h0 = t.read(EQ, 16), t.read(HP, 16)
        t.write(HP, 16, h0 - 40)
        t.run(2)
        e1 = t.read(EQ, 16)
        f["E"] = {"before": e0, "word_before": h0, "after": e1, "word_after": t.read(HP, 16)}
        want(h0 == e0 and e0 - e1 == 40 and t.read(HP, 16) == e1, "E: 40 off the HP word is not 40 off her energy: %r",
             f["E"])
        t.run(120)
        # C: statue save. m4: the statue heals whoever saves, so her energy at the save is her maximum.
        c0 = t.sram()
        sv = aria_statue_save(t)
        t.run(30)
        energy_c = t.read(EQ, 16)
        want(energy_c == t.read(EQ + 2, 16), "C: the statue did not heal her (%d of %d)", energy_c, t.read(EQ + 2, 16))
        c1 = t.sram()
        d1 = S.parse_directory(c1)[0]
        hv = S.hero_view(c1, 0)
        f["C"] = {"save": sv, "energy": energy_c, "directory": {k: d1.get(k) for k in ("flags", "committed", "saves")}
                  if d1 else None, "view_source": hv.get("source"), "active": hv.get("active")}
        ck = S.checkpoint(c1, 0)
        want(ck is not None and c0 != c1, "C: no checkpoint after the statue save (%r)", f["C"])
        crec = (hv.get("records") or {}).get("samus")
        want(crec is not None and int.from_bytes(crec[0x10:0x12], "little") == energy_c,
             "C: the checkpoint's Samus record does not hold her energy %d", energy_c)
        slot0 = bytes(c1[AS.slot_chip(S, 0)[0]:AS.slot_chip(S, 0)[0] + 0x190 + 0x10])
        f["C"]["slot0_has_soma_block"] = blk_a[0x10:0x100] in slot0 or blk_a[0x20:0x60] in slot0
        t.shot(os.path.join(out, "C-saved.png"))
        # D: changes after the save, then her death from a real enemy: back to corridor 00-00 (Aria's room-change
        # request), energy 1, walk right into the zombies (the verified route of port-samus-all.md).
        aria_room_request(t, 0, 0, 496, 620)       # by 00-00's right door (the arrival's place)
        t.until(600, C.A_ROOM, 32, "==", room_00)
        wait_her(t, upd, 600)
        t.write(EQ, 16, 1)
        t.write(GOLD, 32, 999)
        t.run(2)
        t.keys("RIGHT")
        hit = None
        for _ in range(260):
            t.run(6)
            if t.read(EQ, 16) == 0 or t.read(P0) != upd:
                hit = t.frame()
                break
        t.keys("none")
        f["D_hit_frame"] = hit
        t.shot(os.path.join(out, "D-hit.png"))
        died, _ = t.until(300, 0x0203F600, 8, "!=", 0)     # m4: her own death (life.c), slot 0 keeps her update
        want(t.read(P0) == upd, "D: slot 0 was handed to another update at her death (0x%08X)", t.read(P0))
        deaths = t.read(VISV + 0x18)
        booted, _ = t.until(1500, VISV + 4, 8, "==", 0)      # Aria started again (the kernel's restore)
        fr = wait_her(t, upd, 1500)
        d = her(t)
        d["frame"] = fr
        d["died"], d["deaths"], d["rebooted"] = died, deaths, booted
        want(died and deaths == 1 and booted, "D: no death and restore: %r", d)
        f["D"] = d
        want(hit is not None, "D: no enemy reached her in 00-00")
        want(fr is not None and d["energy"] == energy_c, "D: after the death she is not back as saved (%d): %r",
             energy_c, d)
        want(fr is not None and block(t)[:0x1E] == blk_a[:0x1E] and d["gold"] == 4242,
             "D: Soma's block is not as at the save (gold 4242, collected before it; 999 was after it): gold %d",
             d["gold"])
        t.shot(os.path.join(out, "D-restored.png"))
        res["steps"] = f
        return f

    run = Run(out, S, owners, P)
    try:
        run(tag, img, info, bytes([0xFF]) * S.chip_size, body)
    except Exception as e:  # noqa: BLE001
        P.append("session: %r" % e)
    res["ownership"] = owners
    res["problems"] = P
    C.write_json(os.path.join(out, "summary-detail.json"), res) if hasattr(C, "write_json") else None
    return not P, res


def samus_native_soma():
    out = C.out_dir("samus-native-soma")
    P = []
    res = {}
    imgs = {}
    for name, hu in (("native-units", True), ("native-plain", False)):
        imgs[name] = C.build_variant("samus-" + name, units="aria", front_end=True, hero_screen=True,
                                     hero_units=hu, start_arrival=START, start_arrival_samus=START,
                                     defines=dict({"AOF_ARIA_TEST_EXIT_TARGET": LOOP_TARGET},
                                                  **({"AOF_NO_NATIVE_RECORD": 1} if hu else {})))
    for name, (img, info) in imgs.items():
        if name == "native-units":
            img, res["mutation"] = mutate(img, info, out)
        t = T.Tracer(img, os.path.join(out, "tmp"))
        try:
            t.sram_load(bytes([0xFF]) * C.savelayout.load().chip_size)
            t.cmd("reset")
            choose(t, 1)
            AS.wait_control(t, 900)
            t0 = t.frame()
            seq = [("RIGHT", 40), ("none", 10), ("A", 12), ("none", 30), ("LEFT", 60), ("B", 4), ("none", 40)]
            for k, n in seq:
                t.keys(k)
                t.run(n)
            res[name] = {"upd": "0x%08X" % t.read(P0), "hook": "0x%08X" % t.read(HOOK), "block": block(t).hex(),
                         "pos": [t.read(P0 + 0x40), t.read(P0 + 0x44)], "aria_frame": t.read(C.A_FRAME),
                         "frames": t.frame() - t0, "julius": t.read(JULIUS, 8)}
            t.shot(os.path.join(out, name + ".png"))
        finally:
            t.close()
    u, p = res["native-units"], res["native-plain"]
    if u["upd"] != p["upd"] or u["hook"] != "0x00000000":
        P.append("Soma's update or the hook word differ: %r / %r" % (u["upd"], u["hook"]))
    for k in ("block", "pos", "aria_frame", "julius"):
        if u[k] != p[k]:
            P.append("with the hero units, %s differs from the image without them" % k)
    res["problems"] = P
    return not P, res


def samus_native_fusion(base=None):
    """Fusion's own Samus with the Samus unit's Fusion patches in the image (the gated collision and sound routines):
    from a cold-boot arrival in sector 1, 240 frames of the same inputs leave gSamusData (0x03001244, 0x30 bytes),
    gEquipment and Fusion's frame counter exactly as in an image without the hero units."""
    if base and C.base_missing(base):
        return C.base_unavailable(base)
    out = C.out_dir("samus-native-fusion" + C.base_suffix(base))
    P, res = [], {}
    opts = C.base_opts(base)
    for name, hu in (("units", True), ("plain", False)):
        img, info = C.build_variant("samus-fusion-" + name + C.base_suffix(base), units="all",
                                    cold_boot_arrival="fusion:s1-west-tube", hero_units=hu,
                                    defines={"AOF_NO_NATIVE_RECORD": 1} if hu else None, **opts)
        if hu:
            img, res["mutation"] = mutate(img, info, out)
        t = T.Tracer(img, os.path.join(out, "tmp"))
        try:
            t.cmd("reset")
            t.run(240)
            seq = [("RIGHT", 50), ("none", 10), ("A", 14), ("none", 40), ("LEFT", 50), ("B", 4), ("DOWN", 6),
                   ("none", 40)]
            for k, n in seq:
                t.keys(k)
                t.run(n)
            res[name] = {"samus": t.mem(0x03001244, 0x30).hex(), "equipment": t.mem(0x03001310, 0x10).hex(),
                         "frame_counter": t.read(0x03000002, 16), "magic": "0x%08X" % t.read(0x0203B0BC)}
            t.shot(os.path.join(out, name + ".png"))
        finally:
            t.close()
    for k in ("samus", "equipment", "frame_counter"):
        if res["units"][k] != res["plain"][k]:
            P.append("with the Samus unit's Fusion patches, %s differs: %r / %r" % (k, res["units"][k],
                                                                                   res["plain"][k]))
    res["problems"] = P
    return not P, res


CHECKS = {"samus-native-fusion": samus_native_fusion, "samus-native-fusion-mars": lambda: samus_native_fusion("mars"),
          "samus-in-aria": samus_in_aria, "samus-in-aria-mars": lambda: samus_in_aria("mars"),
          "samus-native-soma": samus_native_soma}
