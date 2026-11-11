"""Adversarial test of the samus-gfx test unit (docs/design/port-samus-gfx.md). One tracer session (< 55 s).

    python3 tools/spikes/test-samus-gfx/probe.py IMG_DIR TAG STEPS...

STEPS, run in order: run:N, key:K (hold K, 'none' to release), press:K, on (mailbox 'S'), off, pose:P,
snap:NAME (screenshot + OBJ palette, OAM, slot table, OBJ VRAM tiles 0x380-0x3FF, mailbox, player, game mode).
Output: build/test-samus-gfx/<TAG>/<NAME>.png and result.json. For each snap it lists the visible hardware OAM
entries that use OBJ palette rows 2/3 or touch OBJ tiles 0x380-0x3FF (2D mapping) and are not the probe's.
"""
import hashlib
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

BOX = 0x03007FE0
PLAYER = 0x020004E4
SIZES = {(0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8), (1, 0): (2, 1), (1, 1): (4, 1),
         (1, 2): (4, 2), (1, 3): (8, 4), (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8)}


def oam(t):
    d = t.mem(0x07000000, 1024)
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(d[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        y = a0 & 0xFF
        x = a1 & 0x1FF
        w, h = SIZES.get((a0 >> 14, a1 >> 14), (0, 0))
        if 160 <= y < 192 and not (a0 & 0x100):
            continue
        tile = a2 & 0x3FF
        tiles = {tile + r * 32 + c for r in range(h) for c in range(w)}
        out.append({"i": i, "x": x, "y": y, "w": w, "h": h, "tile": tile, "prio": (a2 >> 10) & 3, "pal": a2 >> 12,
                    "hi_tiles": any(0x380 <= q <= 0x3FF for q in tiles)})
    return out


def snap(t, out, name, res):
    t.shot(os.path.join(out, name + ".png"))
    b = t.mem(BOX, 16)
    o = oam(t)
    probe_first = b[5] if b[0] == 0x53 else 999
    clash = [e for e in o if (e["pal"] in (2, 3) or e["hi_tiles"]) and not (b[0] == 0x53 and e["i"] >= probe_first)]
    pal = t.mem(0x05000200, 512)
    vram = t.mem(0x06017000, 0x1000)
    res[name] = {
        "frame": t.frame(), "box": b.hex(), "vcount_in": b[6], "vcount_out": b[7], "written": b[4],
        "game_mode": t.read(0x02000010, 8), "menu": t.read(0x02000064, 8), "room": "0x%08X" % t.read(0x02000088),
        "p_update": "0x%08X" % t.read(PLAYER, 32), "flags58": t.read(PLAYER + 0x58, 8),
        "dispcnt": "0x%04X" % t.read(0x04000000, 16),
        "slot_table": " ".join("%X:%s" % (i, t.mem(0x02012FF0 + i * 8, 6).hex()) for i in range(16)),
        "oam_n": len(o), "probe_entries": [e for e in o if b[0] == 0x53 and e["i"] >= probe_first],
        "bg_prio": [t.read(0x04000008 + 2 * k, 16) & 3 for k in range(4)], "aria_entries_on_rows23_or_hitiles": clash,
        "pal_rows_used_by_oam": sorted({e["pal"] for e in o}),
        "pal_rows_hash": [hashlib.sha1(pal[r * 32:(r + 1) * 32]).hexdigest()[:8] for r in range(16)],
        "pal_rows_23": pal[64:128].hex(),
        "vram_hi_sha1": hashlib.sha1(vram).hexdigest()[:12],
        "vram_lo_sha1": hashlib.sha1(t.mem(0x06010000, 0x7000)).hexdigest()[:12],
    }


def main():
    img, tag, steps = sys.argv[1], sys.argv[2], sys.argv[3:]
    out = os.path.join(ROOT, "build", "test-samus-gfx", tag)
    os.makedirs(out, exist_ok=True)
    res = {"steps": steps}
    t = sram_trace.Tracer(os.path.join(ROOT, img, "combined.gba"), os.path.join(out, "tmp"), timeout=55)
    try:
        for s in steps:
            op, _, arg = s.partition(":")
            if op == "run":
                t.run(int(arg))
            elif op == "key":
                t.keys(arg)
            elif op == "press":
                t.press(arg, 4, 30)
            elif op == "on":
                t.write(BOX + 1, 8, 0)
                t.write(BOX, 8, 0x53)
            elif op == "off":
                t.write(BOX, 8, 0)
            elif op == "pose":
                t.write(BOX + 1, 8, int(arg))
            elif op == "soma":
                t.write(PLAYER + 0x58, 8, t.read(PLAYER + 0x58, 8) & ~0x20)
            elif op == "snap":
                snap(t, out, arg, res)
    finally:
        t.close()
        with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
    for k, v in res.items():
        if isinstance(v, dict):
            print(k, {q: v[q] for q in ("frame", "room", "game_mode", "menu", "written", "vcount_in", "vcount_out",
                                        "oam_n", "pal_rows_used_by_oam", "dispcnt", "vram_lo_sha1", "vram_hi_sha1")})
            print("   slots", v["slot_table"])
            print("   clash", [(e["i"], e["tile"], e["pal"], e["w"], e["h"]) for e in v["aria_entries_on_rows23_or_hitiles"]])
            print("   pal", v["pal_rows_hash"])


if __name__ == "__main__":
    main()
