"""Spike: draw Samus in Aria from the Fusion half of the image (docs/design/port-samus-gfx.md).

    python3 tools/spikes/samus-gfx/run.py [--no-build]

Builds build/samus-gfx/img (cold boot into aria/dance-hall-03-23, test unit samus-gfx), then one tracer session
(under 60 s): waits until Soma stands in the room, screenshots Soma, dumps OAM / the OBJ slot table / OBJ palette
rows, turns the probe on (mailbox 0x03007FE0 = 'S'), screenshots Samus standing (facing right, then left), then
running while LEFT is held, and writes build/samus-gfx/result.json plus PNGs. Everything is mGBA 0.10.5 (HLE BIOS).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-gfx")
IMG = os.path.join(OUT, "img")
BOX = 0x03007FE0
PLAYER = 0x020004E4


def build():
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_combined.py"), "--out-dir", IMG, "--units", "aria",
                    "--cold-boot-arrival", "aria:dance-hall-03-23", "--test-hooks", "samus-gfx"], check=True,
                    cwd=ROOT)


def oam_list(t):
    d = t.mem(0x07000000, 1024)
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(d[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200 or (a1 & 0x1FF) == 0x1E0:
            continue
        out.append({"i": i, "y": a0 & 0xFF, "x": a1 & 0x1FF, "shape": a0 >> 14, "size": a1 >> 14,
                    "tile": a2 & 0x3FF, "prio": (a2 >> 10) & 3, "pal": a2 >> 12})
    return out


def write_png(path, w, h, rgb):
    import struct
    import zlib
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw += rgb[y * w * 3:(y + 1) * w * 3]

    def chunk(tag, d):
        c = struct.pack(">I", len(d)) + tag + d
        return c + struct.pack(">I", zlib.crc32(tag + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def zoom_sheet(t, crops, path, cx, cy, half=32, k=4):
    """Append a k-times zoom of the 2*half square around (cx, cy) of the current frame to crops; write the sheet."""
    w, h, px = t.pixels()
    side = 2 * half
    tile = bytearray()
    for y in range(cy - half, cy + half):
        for yy in range(k):
            for x in range(cx - half, cx + half):
                c = px[(y * w + x) * 3:(y * w + x) * 3 + 3] if 0 <= x < w and 0 <= y < h else b"\0\0\0"
                tile += bytes(c) * k
    crops.append(tile)
    sw, sh = side * k * len(crops), side * k
    sheet = bytearray()
    for y in range(sh):
        for c in crops:
            sheet += c[y * side * k * 3:(y + 1) * side * k * 3]
    write_png(path, sw, sh, sheet)


def box(t):
    b = t.mem(BOX, 16)
    s16 = lambda lo: int.from_bytes(b[lo:lo + 2], "little", signed=True)  # noqa: E731
    return {"written": b[4], "first_index": b[5], "vcount_in": b[6], "vcount_out": b[7], "frame": b[8],
            "left": b[9], "x": s16(10), "y": s16(12)}


def main():
    if "--no-build" not in sys.argv:
        build()
    rom = os.path.join(IMG, "combined.gba")
    res = {}
    t = sram_trace.Tracer(rom, os.path.join(OUT, "tmp"), timeout=55)
    try:
        t.run(420)
        res["soma"] = {"frame": t.frame(), "player_px": [t.read(PLAYER + 0x42, 16), t.read(PLAYER + 0x46, 16)],
                       "flags58": t.read(PLAYER + 0x58, 8), "oam": oam_list(t),
                       "slot_table": t.mem(0x02012FF0, 128).hex(),
                       "obj_pal_rows_nonblank": [r for r in range(16)
                                                 if len(set(t.mem(0x05000200 + r * 32 + 2, 30))) > 1]}
        t.shot(os.path.join(OUT, "01-soma.png"))
        t.write(BOX + 1, 8, 0)
        t.write(BOX, 8, 0x53)
        t.run(20)
        t.shot(os.path.join(OUT, "02-samus-stand-right.png"))
        res["stand_right"] = {"box": box(t), "oam": oam_list(t)}
        t.keys("LEFT")
        t.run(3)
        t.keys("none")
        t.run(20)
        t.shot(os.path.join(OUT, "03-samus-stand-left.png"))
        b = box(t)
        zoom_sheet(t, [], os.path.join(OUT, "03-stand-left-zoom.png"), b["x"], b["y"] - 24)
        res["stand_left"] = {"box": box(t), "player_px": [t.read(PLAYER + 0x42, 16), t.read(PLAYER + 0x46, 16)]}
        t.write(BOX + 1, 8, 1)
        t.keys("LEFT")
        shots, crops = [], []
        for k in range(6):
            t.run(3)
            p = os.path.join(OUT, "04-samus-run-%d.png" % k)
            t.shot(p)
            b = box(t)
            shots.append(b)
            zoom_sheet(t, crops, os.path.join(OUT, "05-run-zoom.png"), b["x"], b["y"] - 24)
        t.keys("none")
        res["run"] = shots
        t.write(BOX + 1, 8, 0)
        t.run(10)
        res["vcount_samples"] = []
        for k in range(8):
            t.run(1)
            res["vcount_samples"].append(box(t))
        res["slot_table_on"] = t.mem(0x02012FF0, 128).hex()
        # Door fade: walk left through 03-23's door 0 (an ordinary Aria door to 03-13). Per frame: lit pixels and the
        # room pointer; a shot every 4 frames while the room changes.
        room0 = t.read(0x02000088)
        t.write(BOX + 1, 8, 1)
        t.keys("LEFT")
        rows, _ = t.frames(240, watch=((0x02000088, 32),), stop=(0x02000088, 32, "!=", room0))
        res["door_walk_frames"] = len(rows)
        res["door_walk_lit_tail"] = [(r["frame"], r["lit"]) for r in rows[-40:]]
        fade = []
        for k in range(12):
            t.run(2)
            p = os.path.join(OUT, "06-door-%02d.png" % k)
            w, h, px = t.pixels(p)
            fade.append({"frame": t.frame(), "lit": sum(1 for i in range(0, len(px), 3) if px[i] | px[i + 1] | px[i + 2]),
                         "box": box(t)})
        res["door_fade"] = fade
        t.keys("none")
        t.write(BOX + 1, 8, 0)
        t.run(60)
        t.shot(os.path.join(OUT, "07-next-room.png"))
        res["next_room"] = {"box": box(t), "slot_table": t.mem(0x02012FF0, 128).hex(), "oam": oam_list(t),
                            "room": "0x%08X" % t.read(0x02000088)}
        # Pause menu with the probe on (after the area banner has gone): is Samus drawn over it?
        t.run(120)
        t.press("START", 4, 50)
        t.shot(os.path.join(OUT, "08-pause.png"))
        res["pause"] = {"box": box(t), "game_mode": t.read(0x02000010, 8), "menu": t.read(0x02000064, 8)}
    finally:
        t.close()
    with open(os.path.join(OUT, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "soma"}, indent=1)[:3000])
    print("soma oam", res["soma"]["oam"][:12], res["soma"]["player_px"], res["soma"]["obj_pal_rows_nonblank"])
    print("slots", res["soma"]["slot_table"])


if __name__ == "__main__":
    main()
