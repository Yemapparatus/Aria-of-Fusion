"""Adversarial test of the hero-rec test unit (docs/design/port-hero-records.md).

    python3 tools/spikes/test-hero-rec/attack.py aria|fusion

Images: build/test-hero-rec/img-<engine>/combined.gba (built with --units all --test-hooks hero-rec and the same
cold-boot arrivals as the author's spike). Output: build/test-hero-rec/result-<engine>.json and screenshots.
One tracer session per run, under 60 s.
"""
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "test-hero-rec")
BOX, BUF = 0x03007FE0, 0x0203E800
CMD_TO, CMD_FROM, CMD_CHECK = 1, 2, 3
A_GS, A_PLAYER, A_N = 0x02000010, 0x0201325C, 0x190
F_MODE, F_EQUIP = 0x03000BDE, 0x03001310


def crc16(b):
    c = 0xFFFF
    for x in b:
        c ^= x << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def fix(rec):
    rec = bytearray(rec)
    n = rec[2] | rec[3] << 8
    c = crc16(rec[16:16 + n])
    rec[4], rec[5] = c & 0xFF, c >> 8
    return bytes(rec)


def wb(t, a, d):
    for i, x in enumerate(d):
        t.write(a + i, 8, x)


def cmd(t, c):
    wb(t, BOX + 4, struct.pack("<I", BUF))
    t.write(BOX + 15, 8, 0)
    t.write(BOX, 8, c)
    met, _ = t.until(10, BOX + 15, 8, "==", c | 0x80)
    b = t.mem(BOX, 16)
    return {"done": bool(met), "result": b[8]}


def diff(a, b, base, limit=40):
    d = ["0x%08X:%02X->%02X" % (base + i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    return d if len(d) <= limit else d[:limit] + ["... %d total" % len(d)]


def corrupt_header(t, rec, live_addr, live_n, r):
    """Each header byte xored with 0x5A in turn (CRC left as written): does FROM refuse, and does it write?"""
    out = {}
    for i in range(16):
        bad = bytearray(rec)
        bad[i] ^= 0x5A
        wb(t, BUF, bad)
        before = t.mem(live_addr, live_n)
        res = cmd(t, CMD_FROM)
        after = t.mem(live_addr, live_n)
        out["hdr+%X" % i] = {"result": res["result"], "wrote": len(diff(before, after, live_addr, 9999))}
    # payload corruption at first, middle, last byte
    n = rec[2] | rec[3] << 8
    for o in (0, n // 2, n - 1):
        bad = bytearray(rec)
        bad[16 + o] ^= 0x01
        wb(t, BUF, bad)
        out["payload+%X" % o] = cmd(t, CMD_FROM)["result"]
    # record truncated: size field says less, CRC recomputed over the shorter payload
    bad = bytearray(rec)
    bad[2] = (n - 1) & 0xFF
    bad[3] = (n - 1) >> 8
    out["size-1 crc-fixed"] = cmd_with(t, fix(bad))
    r["corruption"] = out


def cmd_with(t, rec):
    wb(t, BUF, rec)
    return cmd(t, CMD_FROM)["result"]


def aria(t, r):
    met, _ = t.until(1500, A_GS, 8, "==", 4)
    t.run(30)
    r["in_game"] = met
    fresh_live = t.mem(A_PLAYER, A_N)
    r["to_fresh"] = cmd(t, CMD_TO)
    fresh = t.mem(BUF, 0x1B0)
    r["fresh_header"] = fresh[:16].hex()
    r["fresh_record_equals_live"] = fresh[16:16 + A_N] == fresh_live
    corrupt_header(t, fresh, A_PLAYER, A_N, r)

    # mid-jump: press A, serialize a few frames into the jump, restore at once, keep playing
    t.keys("A")
    t.run(6)
    r["to_midjump"] = cmd(t, CMD_TO)
    mid = t.mem(BUF, 0x1B0)
    t.keys(None)
    r["midjump_vs_fresh_payload"] = diff(fresh[16:16 + A_N], mid[16:16 + A_N], A_PLAYER)

    # inconsistent record accepted? HP > maxHP, MP > maxMP, a red soul equipped but not owned, level 0
    bad = bytearray(fresh)
    p = 16
    struct.pack_into("<hhHH", bad, p + 0x1E, 900, 900, 100, 50)     # HP 900 / max 100, MP 900 / max 50
    bad[p + 0x0D] = 0x05                                           # equippedRedSoul = 5
    for o in range(0xC0, 0xC0 + 2 * 0x1C):                         # red soul inventory all zero (not owned)
        bad[p + o] = 0
    bad[p + 0x1D] = 0                                              # level 0
    t.run(30)
    world0 = t.mem(0x02000000, 0x13250) + t.mem(0x02013400, 0x40000 - 0x13400)
    r["inconsistent_from"] = cmd_with(t, fix(bad))
    world1 = t.mem(0x02000000, 0x13250) + t.mem(0x02013400, 0x40000 - 0x13400)
    r["world_bytes_changed_in_load_frame (EWRAM outside block, includes a game frame)"] = sum(
        1 for x, y in zip(world0, world1) if x != y)
    rows, _ = t.frames(600, watch=[(A_PLAYER + 0x1E, 16), (A_PLAYER + 0x20, 16), (A_PLAYER + 0x22, 16),
                                   (A_PLAYER + 0x24, 16), (A_PLAYER + 0x0D, 8), (A_PLAYER + 0x1D, 8)])
    r["inconsistent_after_600"] = {"first": rows[0]["v"], "f300": rows[299]["v"], "last": rows[-1]["v"]}
    t.shot(os.path.join(OUT, "aria-inconsistent-600.png"))

    # unknown tail 0x020133A0..0x020133EB: watch all of it frame by frame for 300 frames while walking right
    tail0 = t.mem(0x020133A0, 0x4C)
    t.keys("RIGHT")
    changes = {}
    for k in range(5):
        t.run(60)
        tail = t.mem(0x020133A0, 0x4C)
        for i, (x, y) in enumerate(zip(tail0, tail)):
            if x != y:
                changes.setdefault("0x%08X" % (0x020133A0 + i), []).append((k, x, y))
        tail0 = tail
    t.keys(None)
    r["tail_changes_while_walking (5x60 frames)"] = changes
    r["tail_now"] = t.mem(0x020133A0, 0x4C).hex()


def fusion(t, r):
    met, _ = t.until(1500, F_MODE, 16, "==", 1)
    t.run(60)
    r["in_game"] = met
    r["to_fresh"] = cmd(t, CMD_TO)
    fresh = t.mem(BUF, 0x30)
    r["fresh_record"] = fresh.hex()
    corrupt_header(t, fresh, F_EQUIP, 16, r)

    # inconsistent: energy 999 with max 99, missiles 250 with max 10, all beams/suits bits
    bad = bytearray(fresh)
    struct.pack_into("<HHHH", bad, 16, 999, 99, 250, 10)
    t.run(10)
    r["inconsistent_from"] = cmd_with(t, fix(bad))
    rows, _ = t.frames(600, watch=[(F_EQUIP, 16), (F_EQUIP + 2, 16), (F_EQUIP + 4, 16), (F_EQUIP + 6, 16),
                                   (F_EQUIP + 0xF, 8)])
    r["inconsistent_after_600"] = {"first": rows[0]["v"], "f300": rows[299]["v"], "last": rows[-1]["v"]}
    t.shot(os.path.join(OUT, "fusion-inconsistent-600.png"))

    # a Soma record (hero id 2) loaded by Fusion's FROM: must be refused with result 1
    soma = bytearray(0x1B0)
    soma[0], soma[1], soma[2], soma[3] = 2, 1, 0xA0, 0x01
    r["soma_record_into_fusion_from"] = cmd_with(t, fix(soma))


def ram(t):
    return t.mem(0x02000000, 0x40000) + t.mem(0x03000000, 0x7F00)


def aria2(t, r):
    """Cross record (another session's Soma, build/hero-records/soma.rec) loaded into this fresh game, with the
    pause menu open; world RAM diff of the load frame against a plain frame; then the tail watched for 600 frames
    while walking and attacking."""
    met, _ = t.until(1500, A_GS, 8, "==", 4)
    t.run(30)
    r["in_game"] = met
    other = open(os.path.join(ROOT, "build", "hero-records", "soma.rec"), "rb").read()
    live0 = t.mem(A_PLAYER, A_N)
    r["other_vs_live_payload_bytes_differ"] = sum(1 for x, y in zip(other[16:16 + A_N], live0) if x != y)
    t.press("START", 4, 40)
    r["gs_after_start"] = t.read(A_GS, 8)
    t.shot(os.path.join(OUT, "aria2-menu-before.png"))
    s0 = ram(t)
    t.run(1)
    s1 = ram(t)
    wb(t, BUF, other)
    s1b = ram(t)
    r["from_other_in_menu"] = cmd(t, CMD_FROM)
    s2 = ram(t)
    plain = {i for i in range(len(s0)) if s0[i] != s1[i]}
    skip = [(A_PLAYER - 0x02000000, A_N), (BUF - 0x02000000, 0x1B0), (0x40000 + 0x7FE0, 16)]
    other_w = []
    for i in range(len(s1b)):
        if s1b[i] != s2[i] and i not in plain and not any(b <= i < b + n for b, n in skip):
            other_w.append("0x%08X" % (0x02000000 + i if i < 0x40000 else 0x03000000 + i - 0x40000))
    r["load_frame_other_writes"] = other_w[:60] + (["... %d" % len(other_w)] if len(other_w) > 60 else [])
    t.run(30)
    t.shot(os.path.join(OUT, "aria2-menu-after-load.png"))
    t.press("START", 4, 60)
    t.run(60)
    live = t.mem(A_PLAYER, A_N)
    r["after_menu_close_vs_record"] = diff(other[16:16 + A_N], live, A_PLAYER)
    t.shot(os.path.join(OUT, "aria2-after-close.png"))
    tail0 = t.mem(0x020133A0, 0x4C)
    ch = {}
    for k in range(10):
        t.keys("RIGHT+B" if k % 2 else "LEFT")
        t.run(30)
        t.keys(None)
        t.run(30)
        tail = t.mem(0x020133A0, 0x4C)
        for i, (x, y) in enumerate(zip(tail0, tail)):
            if x != y:
                ch.setdefault("0x%08X" % (0x020133A0 + i), []).append((k, x, y))
        tail0 = tail
    r["tail_changes (10x60 frames walking/attacking)"] = ch
    r["tail_now"] = tail0.hex()
    t.shot(os.path.join(OUT, "aria2-end.png"))


def aria3(t, r):
    """Other session's record loaded during play: derived stats, HUD and menu afterwards; tail rewrite test."""
    met, _ = t.until(1500, A_GS, 8, "==", 4)
    t.run(30)
    r["in_game"] = met
    other = open(os.path.join(ROOT, "build", "hero-records", "soma.rec"), "rb").read()
    derived0 = t.mem(0x020131EE, 0x10)
    wb(t, BUF, other)
    r["from_other"] = cmd(t, CMD_FROM)
    t.run(2)
    r["derived_0x020131EE_before"] = derived0.hex()
    r["derived_after_2"] = t.mem(0x020131EE, 0x10).hex()
    t.shot(os.path.join(OUT, "aria3-play-after-load.png"))
    t.run(120)
    r["derived_after_120"] = t.mem(0x020131EE, 0x10).hex()
    t.press("START", 4, 40)
    t.shot(os.path.join(OUT, "aria3-menu.png"))
    r["derived_in_menu"] = t.mem(0x020131EE, 0x10).hex()
    t.press("B", 4, 40)
    t.press("START", 4, 40)
    t.run(30)
    t.shot(os.path.join(OUT, "aria3-after-menu.png"))
    r["derived_after_menu"] = t.mem(0x020131EE, 0x10).hex()
    # tail rewrite: invert 0x020133D0..E7 and see whether the game rewrites it
    tail = t.mem(0x020133D0, 0x18)
    wb(t, 0x020133D0, bytes(x ^ 0xFF for x in tail))
    t.run(2)
    r["tail_before"] = tail.hex()
    r["tail_2_frames_after_invert"] = t.mem(0x020133D0, 0x18).hex()
    t.keys("LEFT")
    t.run(20)
    t.keys(None)
    r["tail_after_left"] = t.mem(0x020133D0, 0x18).hex()
    r["facing_hint_player_block_unchanged"] = t.mem(A_PLAYER, 0x144) == other[16:16 + 0x144]


def main():
    eng = sys.argv[1]
    img = os.path.join(OUT, "img-" + ("aria" if eng.startswith("aria") else "fusion"), "combined.gba")
    r = {"engine": eng}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        {"aria": aria, "aria2": aria2, "aria3": aria3, "fusion": fusion}[eng](t, r)
        r["final_frame"] = t.frame()
    except Exception as e:  # keep partial results
        r["error"] = repr(e)
    finally:
        t.close()
    with open(os.path.join(OUT, "result-%s.json" % eng), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r, indent=1)[:6000])


if __name__ == "__main__":
    pass


def worlddiff(eng):
    """Identity load: serialize, then load the same record. A stray store would show as a byte that changes in the
    load frame but not in the plain frame before it; repeated 3 times, then 3 plain-vs-plain control pairs."""
    img = os.path.join(OUT, "img-" + eng, "combined.gba")
    r = {"engine": eng}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        if eng == "aria":
            t.until(1500, A_GS, 8, "==", 4)
            t.run(30)
        else:
            t.until(1500, F_MODE, 16, "==", 1)
            t.run(60)
        cmd(t, CMD_TO)
        skip = [(BUF - 0x02000000, 0x1B0), (0x40000 + 0x7FE0, 16)]

        def extra(load):
            s0 = ram(t)
            t.run(1)
            s1 = ram(t)
            if load:
                cmd(t, CMD_FROM)
            else:
                t.write(BOX + 15, 8, 0)
                t.run(1)
            s2 = ram(t)
            plain = {i for i in range(len(s0)) if s0[i] != s1[i]}
            return ["0x%08X" % (0x02000000 + i if i < 0x40000 else 0x03000000 + i - 0x40000)
                    for i in range(len(s1)) if s1[i] != s2[i] and i not in plain
                    and not any(b <= i < b + n for b, n in skip)]
        r["load"] = [extra(True)[:40] for _ in range(3)]
        r["control"] = [extra(False)[:40] for _ in range(3)]
    finally:
        t.close()
    with open(os.path.join(OUT, "worlddiff-%s.json" % eng), "w") as f:
        json.dump(r, f, indent=1)
    print(json.dumps(r))


if __name__ == "__main__":
    worlddiff(sys.argv[2]) if sys.argv[1] == "worlddiff" else main()
