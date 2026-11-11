"""Independent run-time check of docs/design/port-hero-state.md (Fusion side). One tracer session (< 60 s).

1. Build a Fusion-only image whose tube exit comes back into Fusion (as the fusion-save-resume check does) under
   build/verify-hero-state/img.
2. Power on into the tube arrival, poke marker values into gEquipment, gNumberOfCollectedTanks and gAbilityCount,
   take the LEFT exit: the exit writes Fusion's live copy (file A backup, chip 0x1400) through Fusion's own save
   builder. Compare every RAM-backed entry of build/hero-state/summary.json "fusion_save_map" with the RAM read at
   the exit frame.
3. After the return, pre-fill the proposed mirror 0x02033000-0x020333FF with a pattern, play (room 20 and back, the
   pause screen), then count bytes that changed.
Output: build/verify-hero-state/fusion_runtime[-BASE].json (argument: a fusion base name, default the layout's). Nothing here is ROM data.
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import fusion_save as F  # noqa: E402

OUT = os.path.join(ROOT, "build", "verify-hero-state")
MIRROR, MLEN = 0x02033000, 0x400


def canary(i):
    return (0xA5 ^ (i * 7)) & 0xFF


def main():
    os.makedirs(OUT, exist_ok=True)
    base = sys.argv[1] if len(sys.argv) > 1 else None
    d = os.path.join(OUT, "img" + ("-" + base if base else ""))
    build_combined.build(units="fusion", out_dir=d, cold_boot_arrival="fusion:1", front_end=False,
                         defines={"AOF_FUSION_TEST_EXIT_TARGET": 1}, fusion_base=base)
    img = os.path.join(d, "combined.gba")
    smap = json.load(open(os.path.join(ROOT, "build", "hero-state", "summary.json")))["fusion_save_map"]
    res = {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"))
    try:
        t.sram_load(T.pattern(7))
        t.cmd("reset")
        res["arrival"] = F.wait_arrival(t, F.TUBE[0], F.TUBE[1])
        t.run(20)
        # markers
        marks = {0x03001310: (16, 0x0123), 0x03001312: (16, 0x0456), 0x03001314: (16, 0x0078),
                 0x03001316: (16, 0x009A), 0x03001318: (8, 0x0B), 0x03001319: (8, 0x0C),
                 0x0300003B: (8, 0x03), 0x0300003C: (8, 0x05), 0x0300003D: (8, 0x07), 0x0300001B: (8, 0x09)}
        for a, (b, v) in marks.items():
            t.write(a, b, v)
        t.run(2)
        # exit; read RAM for every map entry at the exit frame
        t.keys("LEFT")
        fr = None
        for _ in range(300):
            t.run(1)
            if t.read(F.XING_EXIT, 32) >> 16 == 1:
                t.run(1)
                t.keys("none")
                fr = t.frame()
                break
        t.keys("none")
        res["exit_frame"] = fr
        ram = {}
        for e in smap:
            if e.get("ram"):
                a, n = int(e["ram"], 16), int(e["size"], 16)
                ram[e["offset"]] = bytes(t.read(a + i, 8) for i in range(n))
        res["arrival2"] = F.wait_arrival(t, F.TUBE[0], F.TUBE[1])
        chip = t.sram()
        live = chip[F.FILE_A_LIVE:F.FILE_A_LIVE + F.FILE_LEN]
        rows = []
        for e in smap:
            if not e.get("ram"):
                continue
            o, n = int(e["offset"], 16), int(e["size"], 16)
            rows.append({"offset": e["offset"], "size": e["size"], "ram": e["ram"], "name": e["name"],
                         "owner": e["owner"], "equal": live[o:o + n] == ram[e["offset"]],
                         "differing_bytes": sum(1 for i in range(n) if live[o + i] != ram[e["offset"]][i])})
        res["map_check"] = rows
        res["map_equal"] = sum(r["equal"] for r in rows)
        res["map_total"] = len(rows)
        res["hero_entries_unequal"] = [r for r in rows if r["owner"] == "hero" and not r["equal"]]
        res["live_checksum_ok"] = F.fusion_sum_ok(live)
        # canary
        t.run(30)
        for i in range(0, MLEN, 4):
            w = canary(i) | canary(i + 1) << 8 | canary(i + 2) << 16 | canary(i + 3) << 24
            t.write(MIRROR + i, 32, w)
        f0 = t.frame()
        res["room20"] = F.walk_room(t, "RIGHT", 1, 20)
        res["back49"] = F.walk_room(t, "LEFT", 1, 49) if res["room20"] else False
        t.press("START", 4, 90)
        t.run(60)
        t.press("START", 4, 90)
        t.run(60)
        res["in_play_end"] = F.in_play(t)
        changed = [i for i in range(0, MLEN, 4)
                   if t.read(MIRROR + i, 32) != (canary(i) | canary(i + 1) << 8 | canary(i + 2) << 16 |
                                                 canary(i + 3) << 24)]
        res["canary_frames"] = t.frame() - f0
        res["canary_words_changed"] = len(changed)
        res["canary_first_changed"] = ["0x%08X" % (MIRROR + i) for i in changed[:16]]
        t.shot(os.path.join(OUT, "fusion_end.png"))
    finally:
        t.close()
    res["fusion_base"] = base or "default"
    with open(os.path.join(OUT, "fusion_runtime%s.json" % ("-" + base if base else "")), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k != "map_check"}, indent=1, default=str))


if __name__ == "__main__":
    main()
