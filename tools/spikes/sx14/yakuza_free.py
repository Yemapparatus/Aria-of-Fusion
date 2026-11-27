#!/usr/bin/env python3
"""Lane SX, batch 15 (the lead, 2026-11-26: Yakuza "stays weak to fire ... and its fire hit effect is drawn"; m14-sox.md
14.2): which OBJ tiles and palette rows nobody draws from in Yakuza's room during its fight, with Soma.

    python3 tools/spikes/sx14/yakuza_free.py [TAG]

soma_boss.py's soma-boss-yakuza session as it is (the playtest image with his pickups, Main Deck room 86: the grab, the
wiggle, the slam, phase 1 with his charged swings into its mouth, phase 2, its Space Jump Core-X broken by his spears
and absorbed). Every frame Fusion runs: the OBJ tiles (0x000-0x3FF, 2D mapping) and palette rows of every shown OAM
entry; every 30 frames OBJ VRAM and the OBJ palette, to see what is written. Written to build/sx14/yakuza-free-TAG/:
the tiles drawn from (by 32-tile row), the rows drawn with, and the free blocks: two tile rows of at least 12 columns
that no entry drew from (elemfx.c's effect: 12 columns of two rows), and the rows no entry drew with, with whether
anything wrote them.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402

SIZES = {(0, 0): (1, 1), (0, 1): (2, 2), (0, 2): (4, 4), (0, 3): (8, 8), (1, 0): (2, 1), (1, 1): (4, 1),
         (1, 2): (4, 2), (1, 3): (8, 4), (2, 0): (1, 2), (2, 1): (1, 4), (2, 2): (2, 4), (2, 3): (4, 8)}
VRAM_OBJ, PAL_OBJ = 0x06010000, 0x05000200


def main(argv):
    tag = argv[0] if argv else "now"
    out = os.path.join(ROOT, "build", "sx14", "yakuza-free-" + tag)
    os.makedirs(out, exist_ok=True)
    st = {"tiles": set(), "rows": set(), "frames": 0, "vram_changed": set(), "pal_changed": set(), "in_room": 0,
          "vram0": None, "pal0": None, "by_phase": {}}
    orig = T.Tracer.run

    def run(self, n):
        r = orig(self, n)
        if self.read(B.AREA, 8) != 0 or self.read(B.ROOM, 8) != 86:
            return r
        st["frames"] += 1
        raw = bytes(self.mem(0x07000000, 1024))
        for i in range(128):
            a0, a1, a2 = struct.unpack_from("<HHH", raw, 8 * i)
            if (a0 & 0x300) == 0x200:
                continue
            w, h = SIZES.get((a0 >> 14, a1 >> 14), (1, 1))
            t0 = a2 & 0x3FF
            st["tiles"].update(t0 + rr * 32 + c for rr in range(h) for c in range(w))
            st["rows"].add(a2 >> 12)
        if st["frames"] % 30 == 1:
            v, p = bytes(self.mem(VRAM_OBJ, 0x400 * 32)), bytes(self.mem(PAL_OBJ, 512))
            if st["vram0"] is None:
                st["vram0"], st["pal0"] = v, p
            else:
                st["vram_changed"].update(k for k in range(0x400) if v[32 * k:32 * k + 32]
                                          != st["vram0"][32 * k:32 * k + 32])
                st["pal_changed"].update(rw for rw in range(16) if p[32 * rw:32 * rw + 32] != st["pal0"][32 * rw:32 * rw + 32])
                st["vram0"], st["pal0"] = v, p
        return r
    T.Tracer.run = run

    CAND = (0x140, 0x40)                    # the candidate block: OBJ tiles 0x140-0x17F (tile rows 10-11)

    def block(t):
        return bytes(t.mem(VRAM_OBJ + 32 * CAND[0], 32 * CAND[1]))

    def fight(t, want, r, out_):
        orig_warp = B.warp

        def warp_spy(t_, a, d):
            got = orig_warp(t_, a, d)
            st.setdefault("content", {})["arrival"] = block(t_)
            return got
        B.warp = warp_spy
        try:
            B.yakuza(t, want, r, out_)
        finally:
            B.warp = orig_warp
        st["content"]["fight_end"] = block(t)
        # a room load after: does Fusion write the block again? (written over first, then a door into room 44)
        t.write(VRAM_OBJ + 32 * CAND[0], 32, 0x5A5A5A5A)
        st["room_after"] = orig_warp(t, 0, 192)
        st["content"]["next_room"] = block(t)
        st["content"]["next_room_kept_mark"] = t.read(VRAM_OBJ + 32 * CAND[0], 32) == 0x5A5A5A5A
    fight.weapon = B.BROADSWORD
    ok, res = B.run("sx14-yakuza-free-" + tag, fight, B.MUT, pickups=True)
    T.Tracer.run = orig
    used = st["tiles"]
    rows_free = sorted(set(range(16)) - st["rows"])
    # free blocks: in each pair of tile rows (2D: 32 columns a row), runs of columns where both rows are undrawn
    blocks = []
    for tr in range(0, 32, 1):
        if tr + 1 >= 32:
            break
        run_start = None
        for c in range(33):
            free = c < 32 and (tr * 32 + c) not in used and ((tr + 1) * 32 + c) not in used
            if free and run_start is None:
                run_start = c
            if not free and run_start is not None:
                if c - run_start >= 12:
                    blocks.append({"tile_rows": [tr, tr + 1], "first_tile": "0x%03X" % (tr * 32 + run_start),
                                   "columns": [run_start, c - 1], "n": c - run_start,
                                   "written": sorted("0x%03X" % k for k in st["vram_changed"]
                                                     if k // 32 in (tr, tr + 1) and run_start <= k % 32 < c)[:6]})
                run_start = None
    by_row = {}
    for k in sorted(used):
        by_row.setdefault(k // 32, []).append(k % 32)
    ct = st.get("content", {})
    nz = lambda b: sum(1 for k in range(len(b) // 32) if any(b[32 * k:32 * k + 32])) if isinstance(b, bytes) else b
    rep_content = {"tiles_nonzero_on_arrival": nz(ct.get("arrival")), "tiles_nonzero_at_fight_end": nz(ct.get("fight_end")),
                   "same_arrival_and_end": ct.get("arrival") == ct.get("fight_end"),
                   "room_after": st.get("room_after"), "tiles_nonzero_next_room": nz(ct.get("next_room")),
                   "next_room_kept_our_mark": ct.get("next_room_kept_mark")}
    print("block 0x140-0x17F:", rep_content)
    rep = {"block_0x140": rep_content, "frames_in_room": st["frames"], "problems": res.get("problems"),
           "phase1": (res.get("phase1") or {}).get("frames"), "rows_drawn": sorted(st["rows"]),
           "rows_free": [{"row": rw, "written": rw in st["pal_changed"]} for rw in rows_free],
           "tile_rows_drawn": {"%02d (0x%03X)" % (k, k * 32): "%d of 32: %s" % (len(v), v) for k, v in by_row.items()},
           "free_blocks": blocks}
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print("frames in room 86:", st["frames"], "problems:", res.get("problems"))
    print("palette rows drawn with:", sorted(st["rows"]), "free:", rep["rows_free"])
    print("free blocks (two tile rows, 12+ columns):")
    for b in blocks:
        print("  ", b)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
