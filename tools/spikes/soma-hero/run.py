"""Spike (soma-hero): drive the soma-hero test unit in mGBA and screenshot each of Soma's animations in Fusion.

    python3 tools/spikes/soma-hero/run.py IMAGE OUTDIR SCRIPT
SCRIPT: moves (stand, walk, turn, stop, jump, swing, crouch), door (walk through the docking hall's door), hurt
(a sprite moved onto him; needs an arrival with enemies), budget (OAM, tiles, palette census per step).
Writes OUTDIR/<script>.json and OUTDIR/<script>-<n>-<label>.png. One session, under 60 s.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import sram_trace as T  # noqa: E402

F_MODE, F_ROOM = 0x03000BDE, 0x0300002D
SD = 0x03001244
X, Y = SD + 0x16, SD + 0x18
FLAG = 0x03006000
ANIM = 0x03006040

SCRIPTS = {
    "moves": [("stand", None, 40), ("start", "LEFT", 4), ("walk", "LEFT", 24), ("turn", "RIGHT", 6),
              ("walkR", "RIGHT", 24), ("stop", None, 4), ("stand2", None, 40), ("takeoff", "A", 6), ("rise", "A", 12),
              ("fall", "A", 16), ("landed", None, 40), ("swing02", "B", 2), ("swing06", None, 4), ("swing12", None, 6),
              ("swing18", None, 6), ("swing23", None, 5), ("after", None, 30), ("crouchdn", "DOWN", 3),
              ("crouch", "DOWN", 30), ("standup", None, 4), ("end", None, 30)],
    "door": [("stand", None, 20), ("walk", "RIGHT", 30)] + [("d%02d" % i, "RIGHT", 3) for i in range(20)],
    "door2": [("stand", None, 20), ("walk", "RIGHT", 75)] + [("e%02d" % i, "RIGHT", 40) for i in range(6)],
    "s1": [("stand", None, 40), ("faceL", "LEFT", 3), ("wait", None, 10), ("swingH", "B", 4), ("hatch", None, 30),
           ("walkL", "LEFT", 120), ("room21", None, 10), ("spr", None, 0), ("hurt02", None, 2), ("hurt06", None, 4),
           ("hurt12", None, 6), ("hurt20", None, 8), ("hurt40", None, 20), ("hurt80", None, 40),
           ("spr", None, 0), ("die03", None, 3), ("die10", None, 7), ("die30", None, 20), ("die60", None, 30),
           ("die100", None, 40), ("die160", None, 60)],
    "doorL": [("stand", None, 20)] + [("d%02d" % i, "LEFT", 15) for i in range(16)],
}


def oam_used(t):
    raw = t.mem(0x07000000, 1024)
    out = []
    for i in range(128):
        a0, a1, a2 = (raw[i * 8 + k] | raw[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200 or (a0 | a1 | a2) == 0 or (a0 & 0xFF) in (160, 255) and (a1 & 0x1FF) in (0, 255, 511):
            continue
        out.append({"i": i, "tile": a2 & 0x3FF, "pal": a2 >> 12, "shape": a0 >> 14, "size": a1 >> 14,
                    "x": a1 & 0x1FF, "y": a0 & 0xFF})
    return out


def main(img, out, script):
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
    rec = []
    try:
        t.cmd("reset")
        t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
        t.run(30)
        t.write(FLAG, 8, 1)
        for n, (label, k, frames) in enumerate(SCRIPTS[script]):
            if label.startswith("spr"):          # test: move sprite slot 1 onto the hero (as soma-proto's run.py "spr 1 40")
                t.write(0x03000140 + 0x38 + 4, 16, t.read(X, 16) + 40)
                t.write(0x03000140 + 0x38 + 2, 16, t.read(Y, 16) + 1)
                frames = 1
            t.keys(k)
            rows, _ = t.frames(frames, [(X, 16), (Y, 16), (ANIM, 8), (ANIM + 3, 8), (F_ROOM, 8), (F_MODE, 16),
                                         (FLAG + 0x1A, 8), (FLAG + 2, 8)])
            oam = oam_used(t)
            last = rows[-1]["v"]
            r = {"n": n, "label": label, "keys": k, "x": last[0], "y": last[1], "anim": last[2], "frame": last[3],
                 "room": last[4], "mode": last[5], "attack": last[6], "grounded": last[7],
                 "energy": t.read(0x03001310, 16), "inv": t.read(SD + 5, 8), "anims_seen": sorted(set(x["v"][2] for x in rows)), "modes_seen": sorted(set(x["v"][5] for x in rows)),
                 "oam_n": len(oam), "oam_low": [o for o in oam if o["tile"] < 0x80],
                 "pal_obj_rows_nonzero": [i for i in range(16) if any(t.mem(0x05000200 + 32 * i + 2, 30))]}
            rec.append(r)
            t.shot(os.path.join(out, "%s-%02d-%s.png" % (script, n, label)))
            print(n, label, "E", r["energy"], "inv", r["inv"], "anim", r["anim"], "frame", r["frame"],
                  "seen", r["anims_seen"], "room", r["room"], "oam", r["oam_n"],
                  "low", sorted(set((hex(o["tile"]), o["pal"]) for o in r["oam_low"] if o["y"] < 160)))
    finally:
        t.close()
    json.dump(rec, open(os.path.join(out, script + ".json"), "w"), indent=0)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
