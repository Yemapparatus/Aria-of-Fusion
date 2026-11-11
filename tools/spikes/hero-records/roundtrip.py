"""SP-18a spike: the native hero records, serialized by the hero-rec test unit and round-tripped in mGBA.

    python3 tools/spikes/hero-records/roundtrip.py          # builds two images, runs three tracer sessions (<60 s each)

Outputs: build/hero-records/ (images, result.json, record .bin files). Document: docs/design/port-hero-records.md.
Sessions: (1) Aria: Soma round trip, export Soma's record; (2) Fusion: Samus round trip, export Samus's record, hold
Soma's record in Fusion RAM and check it there; (3) Aria: hold Samus's record and check it there.
"""
import json
import os
import struct
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "hero-records")
BOX = 0x03007FE0
BUF = 0x0203E800          # record buffer (EWRAM); checked free for 60 frames in each engine before use
CMD_TO, CMD_FROM, CMD_CHECK = 1, 2, 3
F_MODE, F_EQUIP, F_PERM, F_WHL, F_ABIL = 0x03000BDE, 0x03001310, 0x0300003B, 0x0300124C, 0x0300001B
A_GS, A_PLAYER, A_PLAYER_SIZE = 0x02000010, 0x0201325C, 0x190
A_WORLD = (0x02000094, 0x0200037F - 0x02000094 + 1)   # Aria slot pieces 2 and 3


def image(engine, arrival):
    d = os.path.join(OUT, "img-" + engine)
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_combined.py"), "--units", "all",
                    "--cold-boot-arrival", arrival, "--test-hooks", "hero-rec", "--out-dir", d],
                   check=True, stdout=subprocess.DEVNULL)
    return os.path.join(d, "combined.gba")


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def fix_crc(rec):
    rec = bytearray(rec)
    size = rec[2] | rec[3] << 8
    c = crc16(rec[16:16 + size])
    rec[4], rec[5] = c & 0xFF, c >> 8
    return bytes(rec)


def wbytes(t, addr, data):
    for i, x in enumerate(data):
        t.write(addr + i, 8, x)


def cmd(t, c, maxf=10):
    for i, x in enumerate(struct.pack("<I", BUF)):
        t.write(BOX + 4 + i, 8, x)
    t.write(BOX + 15, 8, 0)
    t.write(BOX, 8, c)
    met, _ = t.until(maxf, BOX + 15, 8, "==", c | 0x80)
    box = t.mem(BOX, 16)
    return {"done": bool(met), "result": box[8], "crc": box[9] | box[10] << 8, "engine": hex(box[14])}


def diff(a, b, base):
    return ["0x%08X: %02X->%02X" % (base + i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]


def ram(t):
    return t.mem(0x02000000, 0x40000) + t.mem(0x03000000, 0x7F00)


def frame_changes(t, c, skip):
    """Bytes of EWRAM and IWRAM (below the stacks) the command's frame changed that a plain frame just before did not,
    outside the `skip` ranges [(addr, n)]. INFERRED evidence that the command wrote nothing else."""
    s0 = ram(t)
    t.run(1)
    s1 = ram(t)
    out = cmd(t, c, maxf=1)
    s2 = ram(t)

    def addr(i):
        return 0x02000000 + i if i < 0x40000 else 0x03000000 + i - 0x40000
    plain = {i for i in range(len(s0)) if s0[i] != s1[i]}
    got = []
    for i in range(len(s1)):
        if s1[i] != s2[i] and i not in plain:
            a = addr(i)
            if not any(b <= a < b + n for b, n in skip):
                got.append("0x%08X" % a)
    return out, got


def buffer_free(t, n):
    pat = bytes((i * 37 + 11) & 0xFF for i in range(n))
    wbytes(t, BUF, pat)
    t.run(60)
    return t.mem(BUF, n) == pat


def samus_state(t):
    return t.mem(F_EQUIP, 16) + t.mem(F_PERM, 4) + t.mem(F_WHL, 1) + t.mem(F_ABIL, 1)


SAMUS_NAMES = (["equip+%X" % i for i in range(16)] + ["perm%d" % i for i in range(4)] + ["weaponHighlighted",
               "abilityCount"])


def named_diff(a, b):
    return ["%s: %02X->%02X" % (SAMUS_NAMES[i], x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]


def poke_samus(t, energy, maxe, mis, maxm, pb, maxpb, beam, weap, suit, perm, whl, abil):
    t.write(F_EQUIP + 0, 16, energy)
    t.write(F_EQUIP + 2, 16, maxe)
    t.write(F_EQUIP + 4, 16, mis)
    t.write(F_EQUIP + 6, 16, maxm)
    for o, v in ((8, pb), (9, maxpb), (10, beam), (11, weap), (12, suit)):
        t.write(F_EQUIP + o, 8, v)
    wbytes(t, F_PERM, perm)
    t.write(F_WHL, 8, whl)
    t.write(F_ABIL, 8, abil)


def poke_soma(t, level, hp, mp, maxhp, maxmp, exp, gold, items):
    t.write(A_PLAYER + 0x1D, 8, level)
    t.write(A_PLAYER + 0x1E, 16, hp)
    t.write(A_PLAYER + 0x20, 16, mp)
    t.write(A_PLAYER + 0x22, 16, maxhp)
    t.write(A_PLAYER + 0x24, 16, maxmp)
    t.write(A_PLAYER + 0x30, 32, exp)
    t.write(A_PLAYER + 0x34, 32, gold)
    wbytes(t, A_PLAYER + 0x38, items)


def session_aria(img, res, samus_rec=None):
    r = {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        met, fr = t.until(1500, A_GS, 8, "==", 4)
        t.run(30)
        r["in_game"] = {"met": met, "frame": t.frame(), "gs": t.read(A_GS, 8)}
        r["buffer_free_60_frames"] = buffer_free(t, 0x1B0)
        if samus_rec is not None:
            wbytes(t, BUF, samus_rec)
            r["samus_check_now"] = cmd(t, CMD_CHECK)
            t.run(120)
            held = t.mem(BUF, len(samus_rec))
            r["samus_held_120_frames_unchanged"] = held == samus_rec
            r["samus_check_after"] = cmd(t, CMD_CHECK)
            t.shot(os.path.join(OUT, "aria-holding-samus.png"))
            return r
        poke_soma(t, 33, 444, 222, 500, 300, 123456, 98765, bytes([1, 2, 3, 4, 5, 6, 7, 9]))
        t.run(2)
        poked = t.mem(A_PLAYER, A_PLAYER_SIZE)
        world0 = t.mem(*A_WORLD)
        r["to"] = cmd(t, CMD_TO)
        rec = t.mem(BUF, 0x1B0)
        live1 = t.mem(A_PLAYER, A_PLAYER_SIZE)
        r["record_vs_live_at_serialize"] = diff(rec[16:16 + A_PLAYER_SIZE], live1, A_PLAYER)
        r["poked_vs_record (game frame between)"] = diff(poked, rec[16:16 + A_PLAYER_SIZE], A_PLAYER)
        r["header"] = rec[:16].hex()
        with open(os.path.join(OUT, "soma.rec"), "wb") as f:
            f.write(rec)
        # change the hero
        poke_soma(t, 2, 100, 50, 120, 60, 10, 5, bytes(8))
        t.run(2)
        changed = t.mem(A_PLAYER, A_PLAYER_SIZE)
        r["changed_bytes"] = len(diff(live1, changed, A_PLAYER))
        # the record carries a different currentCharacter (CRC fixed): the loader must leave the live one alone
        cc_live = t.read(A_PLAYER + 0x0A, 8)
        rec2 = bytearray(rec)
        rec2[16 + 0x0A] = cc_live ^ 0x01
        wbytes(t, BUF, fix_crc(rec2))
        r["from"], r["from_frame_other_writes"] = frame_changes(
            t, CMD_FROM, [(A_PLAYER, A_PLAYER_SIZE), (BOX, 16), (BUF, 0x1B0)])
        live2 = t.mem(A_PLAYER, A_PLAYER_SIZE)
        r["roundtrip_diff (live at serialize vs live after load)"] = diff(live1, live2, A_PLAYER)
        r["currentCharacter_kept"] = t.read(A_PLAYER + 0x0A, 8) == cc_live
        t.run(60)
        live3 = t.mem(A_PLAYER, A_PLAYER_SIZE)
        r["after_60_frames_diff"] = diff(live1, live3, A_PLAYER)
        r["world_pieces_2_3_diff"] = diff(world0, t.mem(*A_WORLD), A_WORLD[0])
        # a damaged record is refused and writes nothing
        bad = bytearray(rec)
        bad[16 + 0x1E] ^= 0xFF
        wbytes(t, BUF, bytes(bad))
        before = t.mem(A_PLAYER, A_PLAYER_SIZE)
        r["damaged_from"] = cmd(t, CMD_FROM)
        r["damaged_wrote"] = diff(before, t.mem(A_PLAYER, A_PLAYER_SIZE), A_PLAYER)
        t.shot(os.path.join(OUT, "aria-after-roundtrip.png"))
        r["tracer_ok"] = True
        return r
    finally:
        t.close()


def session_fusion(img, soma_rec):
    r = {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        met, _ = t.until(1500, F_MODE, 16, "==", 1)
        t.run(60)
        r["in_game"] = {"met": met, "frame": t.frame(), "mode": t.read(F_MODE, 16)}
        r["buffer_free_60_frames"] = buffer_free(t, 0x1B0)
        r["vanilla_state"] = samus_state(t).hex()
        poke_samus(t, 0x0123, 0x0456, 0x0078, 0x0099, 7, 9, 0x1F, 0x7F, 0x3B, bytes([0xA1, 0xB2, 0xC3]), 2, 5)
        t.run(2)
        poked = samus_state(t)
        r["to"] = cmd(t, CMD_TO)
        rec = t.mem(BUF, 0x30)
        live1 = samus_state(t)
        r["header"] = rec[:16].hex()
        r["payload"] = rec[16:].hex()
        recfields = rec[16:32] + rec[32:35] + bytes([live1[19]]) + rec[35:37]
        r["record_vs_live_at_serialize"] = named_diff(recfields, live1)
        r["poked_vs_live_at_serialize"] = named_diff(poked, live1)
        with open(os.path.join(OUT, "samus.rec"), "wb") as f:
            f.write(rec)
        poke_samus(t, 0x0063, 0x0063, 0x000A, 0x000A, 0, 0, 0, 0, 0, bytes(3), 0, 0)
        t.run(2)
        r["changed"] = named_diff(live1, samus_state(t))
        # world bytes in the record (+0xD security, +0xE maps) differ from live: the loader must keep the live ones
        sec, maps = t.read(F_EQUIP + 0xD, 8), t.read(F_EQUIP + 0xE, 8)
        rec2 = bytearray(rec)
        rec2[16 + 0xD], rec2[16 + 0xE] = sec ^ 0x0F, maps ^ 0x0F
        wbytes(t, BUF, fix_crc(rec2))
        r["from"], r["from_frame_other_writes"] = frame_changes(
            t, CMD_FROM, [(F_EQUIP, 16), (F_PERM, 3), (F_WHL, 1), (F_ABIL, 1), (BOX, 16), (BUF, 0x30)])
        live2 = samus_state(t)
        r["roundtrip_diff (live at serialize vs live after load)"] = named_diff(live1, live2)
        r["world_bytes_kept"] = (t.read(F_EQUIP + 0xD, 8), t.read(F_EQUIP + 0xE, 8)) == (sec, maps)
        t.run(60)
        r["after_60_frames_diff"] = named_diff(live1, samus_state(t))
        bad = bytearray(rec)
        bad[16] ^= 0xFF
        wbytes(t, BUF, bytes(bad))
        before = samus_state(t)
        r["damaged_from"] = cmd(t, CMD_FROM)
        r["damaged_wrote"] = named_diff(before, samus_state(t))
        t.shot(os.path.join(OUT, "fusion-after-roundtrip.png"))
        # weaponHighlighted: poke and serialize in the same frame (the game rewrites it each frame)
        t.write(F_WHL, 8, 1)
        r["whl_poked_1_record_has"] = cmd(t, CMD_TO) and t.read(BUF + 16 + 0x13, 8)
        r["whl_live_after"] = t.read(F_WHL, 8)
        # cross test: Soma's record held in Fusion RAM
        if soma_rec:
            wbytes(t, BUF, soma_rec)
            r["soma_check_now"] = cmd(t, CMD_CHECK)
            t.run(120)
            r["soma_held_120_frames_unchanged"] = t.mem(BUF, len(soma_rec)) == soma_rec
            r["soma_check_after"] = cmd(t, CMD_CHECK)
        r["tracer_ok"] = True
        return r, rec
    finally:
        t.close()


def main():
    os.makedirs(OUT, exist_ok=True)
    ia = image("aria", "aria:dance-hall-03-23")
    fi = image("fusion", "fusion:s1-west-tube")
    res = {"buffer": "0x%08X" % BUF}
    which = sys.argv[1:] or ["aria", "fusion", "aria-samus"]
    soma = samus = None
    if os.path.exists(os.path.join(OUT, "soma.rec")):
        soma = open(os.path.join(OUT, "soma.rec"), "rb").read()
    if "aria" in which:
        try:
            res["aria"] = session_aria(ia, res)
            soma = open(os.path.join(OUT, "soma.rec"), "rb").read()
        except Exception as e:  # noqa: BLE001
            res["aria"] = {"error": repr(e)}
    if "fusion" in which:
        try:
            res["fusion"], samus = session_fusion(fi, soma)
        except Exception as e:  # noqa: BLE001
            res["fusion"] = {"error": repr(e)}
    if "aria-samus" in which:
        if samus is None and os.path.exists(os.path.join(OUT, "samus.rec")):
            samus = open(os.path.join(OUT, "samus.rec"), "rb").read()
        try:
            res["aria_holding_samus"] = session_aria(ia, res, samus_rec=samus)
        except Exception as e:  # noqa: BLE001
            res["aria_holding_samus"] = {"error": repr(e)}
    with open(os.path.join(OUT, "result-%s.json" % "-".join(which)), "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
