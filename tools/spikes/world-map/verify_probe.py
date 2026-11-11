#!/usr/bin/env python3
"""Independent verification of docs/design/port-world-map.md (world-map spike).

    python3 tools/spikes/world-map/verify_probe.py [aria|fusion|both]

Aria: from build/soma-in-fusion/aria-control.state opens the map (SELECT), samples BG palette RAM and the map
framebuffer (tiles 0..639 at 0x06000000, screen block 0x0600E000) every 4 frames for 64 frames (one cycle of the
position blink), presses L and R and checks nothing changes, closes the map, sets every visited/explored bit
(0x020000B4..0x02000333 to 0xFF), reopens the map and samples again. Reports the pixel colour indices actually drawn
and the palette rows in use. Fusion: from build/soma-in-fusion/fusion-try.state opens the pause map, samples
palette and VRAM over 64 frames, presses SELECT and checks nothing changes, and checks which tiles the BG
tilemaps reference. Outputs go to build/verify-world-map/ (never committed). One short session per game.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import emu  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-world-map")


def dump(r, name, addr, size):
    p = os.path.join(OUT, name + ".bin")
    r.cmd('dump 0x%X 0x%X "%s"' % (addr, size, p))
    with open(p, "rb") as f:
        return f.read()


def h(b):
    return hashlib.sha1(b).hexdigest()[:12]


def pix_hist(vram, first_tile, count):
    hist = {}
    for b in vram[first_tile * 32:(first_tile + count) * 32]:
        for v in (b & 15, b >> 4):
            hist[v] = hist.get(v, 0) + 1
    return {k: hist[k] for k in sorted(hist)}


def rows_nonempty(pal):
    return [row for row in range(16) if any(pal[row * 32 + 2:row * 32 + 32])]


def sample(r, tag, n=16, step=4, vram_len=0x10000):
    pal_hashes, vram_hashes, rows_union, hist_union = set(), set(), set(), {}
    pal0 = None
    changed = set()
    for i in range(n):
        pal = dump(r, "%s-pal" % tag, 0x05000000, 0x400)
        vram = dump(r, "%s-vram" % tag, 0x06000000, vram_len)
        pal_hashes.add(h(pal))
        vram_hashes.add(h(vram))
        rows_union.update(rows_nonempty(pal))
        if pal0 is not None:
            changed.update(("bg" if row < 16 else "obj") + str(row % 16) for row in range(32)
                           if pal[row * 32:row * 32 + 32] != pal0[row * 32:row * 32 + 32])
        pal0 = pal if pal0 is None else pal0
        r.run(step)
    return {"palette_rows_changing": sorted(changed), "palette_versions": len(pal_hashes), "vram_versions": len(vram_hashes), "bg_rows_nonempty_union": sorted(rows_union)}, pal, vram


def aria(cfg):
    r = emu.Runner(projconfig.path(cfg, "ARIA_ROM"), aos=True, timeout=60)
    res = {}
    try:
        r.cmd('loadstate "%s"' % os.path.join(ROOT, "build", "soma-in-fusion", "aria-control.state"))
        r.run(30)
        r.press("SELECT", 4, 10)
        met, _ = r.until(240, 0x02000065, 8, "==", 2)
        r.run(20)
        s, pal, vram = sample(r, "aria-sparse")
        s["reached"] = met
        s["map_pixel_hist"] = pix_hist(vram, 0, 640)
        s["pal_row0"] = ["0x%04X" % int.from_bytes(pal[i * 2:i * 2 + 2], "little") for i in range(16)]
        sb = vram[0xE000:0xE000 + 0x800]
        s["screenblock_pal_rows"] = sorted({int.from_bytes(sb[i:i + 2], "little") >> 12 for i in range(0, 0x500, 2)})
        r.shot(os.path.join(OUT, "aria-sparse.png"))
        res["sparse"] = s
        # L and R in substate 2.
        keytest = {}
        for k in ("L", "R"):
            before = (h(dump(r, "k", 0x06000000, 0x10000)), r.read(0x02000064, 8), r.read(0x02000065, 8))
            r.press(k, 4, 20)
            after = (h(dump(r, "k", 0x06000000, 0x10000)), r.read(0x02000064, 8), r.read(0x02000065, 8))
            keytest[k] = {"menu_sub_before": before[1:], "menu_sub_after": after[1:], "vram_same": before[0] == after[0]}
        res["keys_on_map"] = keytest
        # Close, fill explored bits, reopen.
        r.press("SELECT", 4, 10)
        met_c, _ = r.until(240, 0x02000064, 8, "==", 1)
        r.run(20)
        for a in range(0x020000B4, 0x02000334, 4):
            r.cmd("write 0x%X 32 %d" % (a, 0xFFFFFFFF))
        r.press("SELECT", 4, 10)
        met2, _ = r.until(240, 0x02000065, 8, "==", 2)
        r.run(20)
        s2, pal2, vram2 = sample(r, "aria-full")
        s2["closed"] = met_c
        s2["reached"] = met2
        s2["map_pixel_hist"] = pix_hist(vram2, 0, 640)
        s2["pal_row0"] = ["0x%04X" % int.from_bytes(pal2[i * 2:i * 2 + 2], "little") for i in range(16)]
        s2["zero_2k_blocks_0_to_0x10000"] = ["0x%05X" % (b * 0x800) for b in range(32) if not any(vram2[b * 0x800:(b + 1) * 0x800])]
        s2["dispcnt"] = "0x%04X" % r.read(0x04000000, 16)
        s2["pal_rows8_11_zero"] = not any(pal2[8 * 32:12 * 32])
        r.shot(os.path.join(OUT, "aria-full.png"))
        res["full"] = s2
    finally:
        res["runner"] = r.close()
    return res


def tilemap_refs(vram, sb_addr, n_entries, char_base):
    refs = set()
    rows = set()
    for i in range(n_entries):
        e = int.from_bytes(vram[sb_addr + 2 * i:sb_addr + 2 * i + 2], "little")
        refs.add(char_base + (e & 0x3FF) * 32)
        rows.add(e >> 12)
    return refs, rows


def fusion(cfg):
    r = emu.Runner(projconfig.path(cfg, "FUSION_ROM"), aos=False, timeout=60)
    res = {}
    try:
        r.cmd('loadstate "%s"' % os.path.join(ROOT, "build", "soma-in-fusion", "fusion-try.state"))
        r.run(30)
        r.press("START", 4, 90)
        r.run(60)
        s, pal, vram = sample(r, "fus-map", vram_len=0x18000)
        free = vram[0x6000:0x7000]
        s["0x06006000_0x06006FFF_zero"] = not any(free)
        s["0x0600B800_0x0600BFFF_zero"] = not any(vram[0xB800:0xC000])
        disp = r.read(0x04000000, 16)
        s["dispcnt"] = "0x%04X" % disp
        bgcnt = [r.read(0x04000008 + 2 * i, 16) for i in range(4)]
        refs_free = {}
        rows_used = set()
        for i, c in enumerate(bgcnt):
            if not disp & (0x100 << i):
                continue
            cb = ((c >> 2) & 3) * 0x4000
            sb = ((c >> 8) & 31) * 0x800
            size = (c >> 14) & 3
            n = 1024 * (1, 2, 2, 4)[size]
            refs, rows = tilemap_refs(vram, sb, n, cb)
            rows_used |= rows
            refs_free["bg%d" % i] = sum(1 for a in refs if 0x6000 <= a < 0x7000 or 0xB800 <= a < 0xC000)
        s["tilemap_refs_into_free_ranges"] = refs_free
        s["bg_rows_referenced_by_tilemaps"] = sorted(rows_used)
        s["pal_rows7_10_zero"] = [not any(pal[row * 32:row * 32 + 32]) for row in (7, 8, 9, 10)]
        # OBJ tiles free for the cursor: zero 1 KiB blocks in OBJ VRAM.
        obj = vram[0x10000:0x18000]
        s["obj_zero_1k_blocks"] = len([b for b in range(32) if not any(obj[b * 0x400:(b + 1) * 0x400])])
        s["obj_zero_256b_blocks"] = len([b for b in range(128) if not any(obj[b * 0x100:(b + 1) * 0x100])])
        s["winin_winout"] = ["0x%04X" % r.read(0x04000048, 16), "0x%04X" % r.read(0x0400004A, 16)]
        s["obj_pal_rows_nonempty"] = rows_nonempty(pal[0x200:0x400])
        r.shot(os.path.join(OUT, "fus-map.png"))
        before = (h(dump(r, "k", 0x06000000, 0x18000)), r.read(0x0203FF00, 8))
        r.press("SELECT", 4, 30)
        after = h(dump(r, "k", 0x06000000, 0x18000))
        s["select_changes_vram"] = before[0] != after
        res["pause_map"] = s
    finally:
        res["runner"] = r.close()
    return res


def main(argv):
    which = argv[0] if argv else "both"
    os.makedirs(OUT, exist_ok=True)
    cfg = projconfig.load()
    res = {}
    if which in ("aria", "both"):
        res["aria"] = aria(cfg)
    if which in ("fusion", "both"):
        res["fusion"] = fusion(cfg)
    with open(os.path.join(OUT, "verify_probe.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
