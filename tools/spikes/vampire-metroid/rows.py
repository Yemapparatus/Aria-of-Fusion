#!/usr/bin/env python3
"""Lane V's spike (R2 batch 16; docs/design/m14-vampire-metroid.md 5): which OBJ palette rows 09-00 leaves free while
the vampire Metroid's canister shows. Evidence only; nothing of the game changes.

    python3 tools/spikes/vampire-metroid/rows.py samus|soma

Seed 1's own image; the hero reaches 09-00 as vampire-metroid does (Graham beaten for real by Samus, Soma by the
swap: vampire_metroid.graham_then_09_00). Then, the item still there, 480 frames of play where she or he stands: 120
still, 120 of B taps (her shots, his swings), 120 of A taps (jumps), 120 of R+B taps (her missiles; his red
soul). Every frame: the OBJ palette row of every OAM entry that is drawn (attribute 0 not disabled, 16-colour mode,
its y on the screen or wrapping onto it). Every 20 frames: Aria's OBJ palette buffer (0x020121DC, 16 rows) and the
hardware rows (0x05000200), each row's bytes. Output build/vampire-metroid/rows-<hero>.json and a summary printed:
rows drawn with, rows whose colours changed, rows all zero.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import vampire_metroid as VM  # noqa: E402

OUT = os.path.join(C.projconfig.BUILD, "vampire-metroid")
OAM, PAL_HW, PAL_BUF = 0x07000000, 0x05000200, 0x020121DC
STEPS = (("none", 120), ("B", 120), ("A", 120), ("R+B", 120))


def oam_rows(t):
    m = bytes(t.mem(OAM, 1024))
    used = {}
    for k in range(128):
        a0, a1, a2 = (int.from_bytes(m[8 * k + o:8 * k + o + 2], "little") for o in (0, 2, 4))
        if a0 & 0x0300 == 0x0200 or a0 & 0x2000:
            continue                                   # disabled, or 256 colours (no row)
        y = a0 & 0xFF
        if 160 <= y < 192:
            continue                                   # below the screen and not wrapping onto it
        used.setdefault(a2 >> 12, []).append(k)
    return used


def rows_bytes(t, base):
    m = bytes(t.mem(base, 512))
    return [hashlib.sha1(m[32 * r:32 * r + 32]).hexdigest()[:10] if any(m[32 * r:32 * r + 32]) else "zero"
            for r in range(16)]


def run(hero):
    C.set_out(OUT)
    os.makedirs(OUT, exist_ok=True)
    img, info, spec = VM.seed_image(OUT)
    s = VM.Session(img, info, OUT, "tmp-rows-" + hero)
    t = s.t
    P = []
    out = {"hero": hero}
    try:
        VM.as_samus(s, info, lambda c, m, *a: c or P.append(m % a), hero)
        out["walk"] = VM.graham_then_09_00(s, spec, hero, lambda c, m, *a: None, "rows-" + hero, OUT)
        out["item"] = VM.ours_with(s, VM.FLAG)
        drawn, hw, buf, frame = {}, [], [], 0
        for keys, n in STEPS:
            for i in range(n):
                t.keys(keys if keys in ("none", "LEFT") or i % 8 < 2 else "none")
                t.run(1)
                for r, ks in oam_rows(t).items():
                    d = drawn.setdefault(r, {"frames": 0, "max_entries": 0})
                    d["frames"] += 1
                    d["max_entries"] = max(d["max_entries"], len(ks))
                if frame % 20 == 0:
                    hw.append(rows_bytes(t, PAL_HW))
                    buf.append(rows_bytes(t, PAL_BUF))
                frame += 1
            t.keys("none")
            t.shot(os.path.join(OUT, "rows-%s-%s.png" % (hero, keys.replace("+", ""))))
        out["item_after"] = VM.ours_with(s, VM.FLAG)
        out["frames"] = frame
        out["drawn_with"] = {str(r): v for r, v in sorted(drawn.items())}
        out["hw_changed"] = [r for r in range(16) if len({h[r] for h in hw}) > 1]
        out["buf_changed"] = [r for r in range(16) if len({b[r] for b in buf}) > 1]
        out["hw_zero"] = [r for r in range(16) if all(h[r] == "zero" for h in hw)]
        out["hw_first"] = hw[0]
        out["problems"] = P
    finally:
        s.close()
    with open(os.path.join(OUT, "rows-%s.json" % hero), "w") as f:
        json.dump(out, f, indent=1, default=str)
    free = [r for r in range(16) if str(r) not in out["drawn_with"] and r not in out["hw_changed"]]
    print(hero, "in 09-00:", out["walk"].get("in_0900"), "item there:", out["item"], "->", out["item_after"])
    print(" drawn with rows", sorted(int(r) for r in out["drawn_with"]), "changed (hardware)", out["hw_changed"],
          "zero throughout", out["hw_zero"])
    print(" neither drawn with nor changed:", free)


if __name__ == "__main__":
    run((sys.argv[1:] or ["samus"])[0])
