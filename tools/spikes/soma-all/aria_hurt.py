#!/usr/bin/env python3
"""soma-fix: which Aria animation Soma plays when he is hit, measured in Aria: the player entity's animation pointer
(vanilla entity 0x020004E4 + 0x68, as tools/spikes/soma-hero/aria_anims.py reads it) mapped to the animation list
(vanilla 0x08639660), logged with his HP (0x0201327A, port-hero-state.md) every frame while he walks along the first
corridor of the castle, where enemies come at him.
    python3 tools/spikes/soma-all/aria_hurt.py IMAGE OUTDIR    # IMAGE: build_combined --cold-boot-arrival aria:castle-corridor-00-00
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

ENT, LIST, HP = 0x020004E4, 0x08639660, 0x0201327A
SEQ = [("stand", None, 30), ("walkR", "RIGHT", 600), ("wait", None, 100), ("walkL", "LEFT", 200)]


def main(img, out):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
    rows = []
    try:
        t.until(3000, 0x02000010, 8, "==", 1)
        t.run(120)
        lst = t.mem(LIST + layout.load().aria_delta, 4 * 128)
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        last = None
        for name, k, n in SEQ:
            t.keys(k)
            for f in range(n):
                t.run(1)
                a = int.from_bytes(t.mem(ENT + 0x68, 4), "little")
                idx = ptrs.index(a) if a in ptrs else None
                hp = t.read(HP, 16)
                rows.append({"seq": name, "f": f, "anim": idx, "hp": hp})
                if idx != last:
                    t.shot(os.path.join(out, "aria_%s_%03d_anim%s.png" % (name, f, idx)))
                    last = idx
    finally:
        t.close()
    json.dump(rows, open(os.path.join(out, "hurt.json"), "w"))
    prev = None
    for r in rows:
        if (r["anim"], r["hp"]) != prev:
            print(r)
            prev = (r["anim"], r["hp"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
