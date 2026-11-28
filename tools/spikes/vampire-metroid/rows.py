#!/usr/bin/env python3
"""Lane V's spike (R2 batch 16; docs/design/m14-vampire-metroid.md 5.2): which OBJ palette rows 09-00 leaves free while
the vampire Metroid's canister shows. Evidence only; nothing of the game changes.

    python3 tools/spikes/vampire-metroid/rows.py samus|soma [canister]

Seed 1's own image, built with SM_PK_MUT_VAMPIRE_ROW2 (the vampire Metroid in its row-2 map: row 13 left to Aria, so
what is measured is everything else). With `canister`, the seed is changed first: the red soul canister of another
castle pickup swaps places with 09-00's other pickup (Fuse's item_65, x 64), so 09-00 holds an Aria soul canister too
(the patcher writes its entity a canister). The hero reaches 09-00 as vampire-metroid does (Graham beaten for real by
Samus, Soma by the swap: vampire_metroid.graham_then_09_00). Then, the vampire Metroid still there, frames of play:

  samus   120 still, 120 of B taps (her shots, to the left: with `canister` they break it), 120 of A, 120 of R+B
  soma    120 still; his red souls (UP+B taps, 120 frames each): Skeleton, Axe Armor, Killer Doll; his blue souls
          (R, then 160 frames): Imp, Death; with `canister`: put beside it (x 88), B taps until it breaks, its soul out
          (MP kept full; the souls equipped by Aria's equipped bytes)

Every frame: the OBJ palette row of every OAM entry that is drawn (attribute 0 not disabled, 16-colour mode, its y on
the screen or wrapping onto it), and whether Aria's graphics slot 5 (row 13's: 8 + slot) is in use in its OBJ slot
table (0x02012FF0). Every 20 frames: Aria's base copy (0x02011DDC), its made copy (0x020121DC) and the hardware rows,
each row's bytes. Output build/vampire-metroid/rows-<hero>[-canister].json and a summary.
"""
import copy
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)

from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import vampire_metroid as VM  # noqa: E402

import build_combined  # noqa: E402

OUT = os.path.join(C.projconfig.BUILD, "vampire-metroid")
OAM, PAL_HW, PAL_BUF, PAL_BASE = 0x07000000, 0x05000200, 0x020121DC, 0x02011DDC
OBJ_TAB = 0x02012FF0
EQ, MP = 0x02013269, 0x0201327C          # Aria's equipped red, blue, yellow bytes; Soma's MP
OTHER = "aria.loc.item_65"               # 09-00's other pickup (x 64)
RED = {"Skeleton": 2 + 1, "Axe Armor": 4 + 1, "Killer Doll": 50 + 1}    # equipped byte: red index + 1
BLUE = {"Imp": 22, "Death": 24}                                       # equipped byte: blue index


def oam_rows(t):
    m = bytes(t.mem(OAM, 1024))
    used = {}
    for k in range(128):
        a0, a1, a2 = (int.from_bytes(m[8 * k + o:8 * k + o + 2], "little") for o in (0, 2, 4))
        if a0 & 0x0300 == 0x0200 or a0 & 0x2000:
            continue
        y = a0 & 0xFF
        if 160 <= y < 192:
            continue
        used.setdefault(a2 >> 12, []).append(k)
    return used


def rows_bytes(t, base):
    m = bytes(t.mem(base, 512))
    return [hashlib.sha1(m[32 * r:32 * r + 32]).hexdigest()[:10] if any(m[32 * r:32 * r + 32]) else "zero"
            for r in range(16)]


def image(canister):
    from rando.gen import core, data as gdata
    spec = json.loads(core.generate({}, VM.SEED, gdata.load_dir()).spec_json())
    if canister:
        spec = copy.deepcopy(spec)
        locs = {l["id"]: l for l in spec["locations"]}
        src = next(l for l in spec["locations"] if l["id"].startswith("aria.loc.") and l["item"]["kind"] == "red soul"
                   and l["id"] not in (OTHER, "aria.loc.item_66"))
        locs[OTHER]["item"], src["item"] = src["item"], locs[OTHER]["item"]
        print("canister:", src["id"], "->", OTHER, locs[OTHER]["item"]["name"])
    d = os.path.join(OUT, "image-rows" + ("-canister" if canister else ""))
    info = build_combined.rando_build(d, seedspec=spec, test_hooks="hero-probe",
                                      defines={"SM_PK_MUT_VAMPIRE_ROW2": 1})
    return os.path.join(d, "combined.gba"), info, spec


def run(hero, canister=False):
    C.set_out(OUT)
    os.makedirs(OUT, exist_ok=True)
    img, info, spec = image(canister)
    tag = hero + ("-canister" if canister else "")
    s = VM.Session(img, info, OUT, "tmp-rows-" + tag)
    t = s.t
    P = []
    out = {"hero": hero, "canister": canister}
    drawn, hw, buf, base, slot5, frame = {}, [], [], [], 0, [0]

    def step(keys, n, every=8, hold=2, each=None):
        for i in range(n):
            t.keys(keys if keys in ("none", "LEFT", "RIGHT") or i % every < hold else "none")
            if each:
                each(i)
            t.run(1)
            for r, ks in oam_rows(t).items():
                d = drawn.setdefault(r, {"frames": 0, "max_entries": 0})
                d["frames"] += 1
                d["max_entries"] = max(d["max_entries"], len(ks))
            if t.read(OBJ_TAB + 5 * 8, 8):
                out["slot5_in_use_frames"] = out.get("slot5_in_use_frames", 0) + 1
            if frame[0] % 20 == 0:
                hw.append(rows_bytes(t, PAL_HW))
                buf.append(rows_bytes(t, PAL_BUF))
                base.append(rows_bytes(t, PAL_BASE))
            frame[0] += 1
        t.keys("none")

    def mp(i):
        t.write(MP, 16, 300)

    try:
        VM.as_samus(s, info, lambda c, m, *a: c or P.append(m % a), tag)
        out["walk"] = VM.graham_then_09_00(s, spec, hero, lambda c, m, *a: None, "rows-" + tag, OUT)
        out["item"] = VM.ours_with(s, VM.FLAG)
        out["pool_in"] = {k: list(v) for k, v in s.pool().items()}
        step("none", 120)
        if hero == "samus":
            for keys in ("B", "A", "R+B"):
                step(keys, 120)
                t.shot(os.path.join(OUT, "rows-%s-%s.png" % (tag, keys.replace("+", ""))))
        else:
            for name, v in RED.items():
                t.write(EQ, 8, v)
                step("UP+B", 120, every=16, hold=3, each=mp)
                t.shot(os.path.join(OUT, "rows-%s-%s.png" % (tag, name.replace(" ", ""))))
            for name, v in BLUE.items():
                t.write(EQ + 1, 8, v)
                step("R", 4, each=mp)
                step("none", 160, each=mp)
                t.shot(os.path.join(OUT, "rows-%s-%s.png" % (tag, name)))
                step("R", 4, each=mp)
                step("none", 30, each=mp)
            if canister:
                t.write(D.P0 + 0x42, 16, 88)
                step("LEFT", 3)
                step("B", 120)
                t.shot(os.path.join(OUT, "rows-%s-canister.png" % tag))
        out["pool_out"] = {k: list(v) for k, v in s.pool().items()}
        out["item_after"] = VM.ours_with(s, VM.FLAG)
        out["frames"] = frame[0]
        out["drawn_with"] = {str(r): v for r, v in sorted(drawn.items())}
        for name, rows in (("hw", hw), ("buf", buf), ("base", base)):
            out[name + "_changed"] = [r for r in range(16) if len({h[r] for h in rows}) > 1]
            out[name + "_zero"] = [r for r in range(16) if all(h[r] == "zero" for h in rows)]
        out["problems"] = P
    finally:
        s.close()
    with open(os.path.join(OUT, "rows-%s.json" % tag), "w") as f:
        json.dump(out, f, indent=1, default=str)
    print(tag, "in 09-00:", out["walk"].get("in_0900"), "vampire there:", out["item"], "->", out["item_after"],
          "pickups", sorted(out["pool_in"]), "->", sorted(out.get("pool_out", {})))
    print(" drawn with rows", sorted(int(r) for r in out["drawn_with"]), "slot 5 in use frames",
          out.get("slot5_in_use_frames", 0))
    print(" changed: base", out["base_changed"], "made", out["buf_changed"], "hardware", out["hw_changed"],
          "; zero throughout (base)", out["base_zero"])


if __name__ == "__main__":
    a = sys.argv[1:] or ["samus"]
    run(a[0], "canister" in a[1:])
