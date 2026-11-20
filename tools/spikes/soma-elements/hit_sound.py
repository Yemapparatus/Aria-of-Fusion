#!/usr/bin/env python3
"""soma-elements spike (research only; the lead, 2026-11-20: "The sound effect of a sword (like the ice puff) should be
on hit, not on kill"; docs/design/m11-soma-elements.md 11).

Whether a hit's element song (sound.c soma_snd_hit: Aria's hit songs 160-168, Aria's player 3, put on Fusion's track
group 4) is heard when the hit does not kill, and when it kills. In Sector 2 (weak to Fire) a Hornoad is held in front
of him; Laevatain (Flame: index 2, song 161) hits it once with 400 health (it lives), then once with 1 health (it dies).
For 30 frames from the press, each frame: sound.c's counters (+0xA0 started, +0xA3 lost, +0xA6 the last id), struct
El's song asked (+0x14) and asks (+0x16), and Fusion's group 4 track (mf sMusicTrackDataRom[4]: its status byte +0,
its priority +3, its header pointer +0x10): his copy (sound.c COPY(4) = 0x03006300) playing, or another header and
which. Writes build/soma-elements/hit-sound.json (counters and addresses only, no ROM bytes).

    python3 tools/spikes/soma-elements/hit_sound.py [base]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import soma_elements as E  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.soma_life import Play, SAVE_ROOM  # noqa: E402

SND = 0x030062C0
TRACK4 = 0x030054F0          # mf sMusicTrackDataRom[4].pTrack (read from the Fusion ROM: 0x080A8CDC + 12 * 4)
COPY4 = SND + 16 * 4


def frames(r, keys, n, slot):
    t = r.t
    rows = []
    t.keys(keys)
    for f in range(n):
        if f == 3:
            t.keys("none")
        r.place()
        t.run(1)
        hdr = t.read(TRACK4 + 0x10, 32)
        rows.append({"f": f, "hp": t.read(E.SPRITES + slot * 0x38 + 0x14, 16),
                     "pose": t.read(E.SPRITES + slot * 0x38 + 0x24, 8),
                     "started": t.read(SND + 0xA0, 16), "lost": t.read(SND + 0xA3, 8), "last": t.read(SND + 0xA6, 16),
                     "asked": t.read(E.EL + 0x14, 16), "asks": t.read(E.EL + 0x16, 8), "n": t.read(E.EL, 8),
                     "elarea": t.read(E.EL + 7, 8), "area": t.read(E.AREA, 8), "w": t.read(E.W_WEAPON, 8),
                     "g4": {"status": t.read(TRACK4, 8), "prio": t.read(TRACK4 + 3, 8), "hdr": hex(hdr),
                            "mine": hdr == COPY4 and bool(t.read(TRACK4, 8) & 2)}})
    t.keys("none")
    return rows


CASES = ((3, E.W_RAHAB, (0x12, 0x3D, 0x6C, 0x64, 0x60)),      # Sector 3 (weak to Ice): Rahab's Sword, index 3
         (5, E.W_LAEVATAIN, (0x31, 0x3B, 0x72, 0x71)))         # Sector 5 (weak to Fire): Laevatain, index 2


def summary(rows):
    """The frames (from the press) his song was asked, then whether it played on group 4 each frame after."""
    ask = next((r["f"] for r in rows if r["asks"] != rows[0]["asks"]), None)
    if ask is None:
        return {"asked": None}
    after = rows[ask:]
    mine = [r["g4"]["mine"] for r in after]
    cut = next((i for i, m in enumerate(mine) if not m), None)
    return {"asked": ask, "song": after[0]["asked"], "lost": after[-1]["lost"] - rows[0]["lost"],
            "played_frames": cut if cut is not None else len(mine),
            "then": after[cut]["g4"] if cut is not None else None, "hp": (rows[0]["hp"], after[-1]["hp"])}


def main(base=None):
    out = os.path.join(ROOT, "build", "soma-elements")
    os.makedirs(out, exist_ok=True)
    img, _ = C.build_variant("soma-hit-sound" + C.base_suffix(base), units="all", front_end=True, hero_screen=True,
                             hero_units=True, test_hooks="hero-probe", defines={"SOMA_EL_TEST": 1},
                             **C.base_opts(base))
    p = Play(img, out, "tmp-hit-sound")
    t = p.t
    probs = []
    r = E.Rig(p, base, lambda c, m, *a: c or probs.append(m % a), out)
    res = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        for w in (E.W_LAEVATAIN, E.W_RAHAB):
            block[0x58 + w] = 1
        p.put_record(bytes(block), 300, 400)
        p.exit_to(SAVE_ROOM)
        p.fusion_lit()
        for area, w, sids in CASES:
            E.area(r, area, "s%d" % area)
            t.write(E.R_WINV + w, 8, 1)
            t.write(E.R_WEAPON, 8, w)
            t.write(E.W_WEAPON, 8, w)
            for sid in sids:
                E.fresh(r, sid, "x")
                for _ in range(30):
                    r.place(400)
                    r.figures()
                    t.run(1)
                rows = frames(r, "B", 30, r.slot)
                res["%d-%02x-lives" % (area, sid)] = {"rows": rows, "sum": summary(rows)}
                for _ in range(40):
                    r.place(1)
                    t.run(1)
                rows = frames(r, "B", 30, r.slot)
                res["%d-%02x-dies" % (area, sid)] = {"rows": rows, "sum": summary(rows)}
                r.drop()
    finally:
        t.close()
    res["problems"] = probs
    with open(os.path.join(out, "hit-sound%s.json" % C.base_suffix(base)), "w") as f:
        json.dump(res, f, indent=1)
    for k, v in res.items():
        if k != "problems":
            print(k, v["sum"])
    print(probs)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
