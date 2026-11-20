"""The souls' sounds on the station (docs/design/m8-soma-mode.md 38, m8-soma-engine-r3.md 7): src/soma/sound.c
SOMA_SND_BAT and SOMA_SND_DASH, started from soma.c as the Giant Bat's change begins and as Black Panther's dash begins;
SOMA_SND_GHOST and SOMA_SND_MANDRAGORA, from combat.c as the Giant Ghost comes out and as a Mandragora is thrown.

soma-sounds           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session: New
  with SOMA; his record from Aria's own player block with the Giant Bat (blue 2) owned and equipped; a hand-over to
  Sector 1's west tube room, a step right. Each frame: the last Aria song id sound.c started (0x030062C0 + 0xA6), the
  Aria header it copied for Fusion's track group 2 (+0x88) and that group's own header pointer and status (from
  Fusion's sMusicTrackDataRom, read from the user's ROM).
  B: R: Aria's song 143 (0x8F) starts on Fusion's group 2 on the frame after the press, as Aria's header shows it
     (tools/spikes/soma-mode/sound_probe.py), once; R again (changing back): no other start of his.
  D: the blue soul in struct Guard set to Black Panther (3), R held, RIGHT held 16 frames from standing: song 154
     (0x9A) starts on the frame after the dash's first (Aria: the frame after the press), once while the dash goes on (Aria plays it once each time his dash state begins: SkillBlackPantherUse, read).
  G: (m8-soma-engine-r3.md 7) the blue soul set to the Giant Ghost (6), R: Aria's song 141 (0x8D) starts on Fusion's
     group 3 (Aria's player 2) on the frame after the press, once (Aria: the frame after the press, measured); R again
     (it leaves): no other start of his.
  M: the red soul in struct Cmb set to Mandragora (38), MP 120, UP+B: song 223 (0xDF) on group 3 on the frame after
     the press, once.
soma-sounds-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_SOUNDS_MUTATE), each must make the check fail:
  none  SOMA_SND_MUT_SOULS: none of the four souls' sounds is played (B, D, G and M fail).
  now   SOMA_SND_MUT_NOW: the ghost's and Mandragora's on the press frame, a frame before Aria's (G and M fail).
"""
import json
import os
import struct

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play

TUBE_ROOM = 0x0001
BAT, PANTHER = 2, 3
GUARD = 0x030061C4                 # combat.c struct Guard: +0 on, +1 the blue soul
C_SOUL = 0x03006205                # combat.c struct Cmb +5: the red soul
SOMA_MP = 0x03006032
GHOST, MANDRAGORA = 6, 38
MSND = 0x030062C0                  # sound.c: +0x20 group 2's header copy, +0x88 its Aria header, +0xA0 u16 started,
SND_STARTED, SND_LAST, SRC2 = MSND + 0xA0, MSND + 0xA6, MSND + 0x88   # +0xA6 u16 the last id
COPY2 = MSND + 0x20
SRC3, COPY3 = MSND + 0x8C, MSND + 0x30   # group 3 (Aria's player 2: his weapons and these two souls)
FUSION_GROUPS = 0x080A8CDC         # mf sMusicTrackDataRom (8 x 12 B: track RAM first)
ARIA_SONGS = 0x0827CD38            # cvaos gSongTable (8 B an id: header first)
SONG_BAT, SONG_DASH, SONG_GHOST, SONG_MANDRAGORA = 143, 154, 141, 223


def session(img, out, want, track2, hdr, track3):
    p = Play(img, out, "tmp-snd")
    t = p.t
    r = {}
    watch = [(SND_LAST, 16), (SND_STARTED, 16), (SRC2, 32), (track2 + 0x10, 32), (track2, 8),
             (SRC3, 32), (track3 + 0x10, 32), (track3, 8)]

    def log(keys, n):
        t.keys(keys)
        got, _ = t.frames(n, watch)
        return [{"last": g["v"][0], "started": g["v"][1], "src": g["v"][2], "fhdr": g["v"][3], "fst": g["v"][4],
                 "src3": g["v"][5], "fhdr3": g["v"][6], "fst3": g["v"][7]} for g in got]

    def starts(rows, n0):
        """Frames at which `started` rose, with the id, whether its Aria header was the one copied for group 2 (3)
        and whether group 2 (3) then played that copy."""
        out_, prev = [], n0
        for i, x in enumerate(rows):
            if x["started"] != prev:
                out_.append({"f": i, "id": x["last"], "src_ok": x["src"] == hdr.get(x["last"]),
                             "group2": x["fhdr"] == COPY2 and bool(x["fst"] & 2),
                             "src3_ok": x["src3"] == hdr.get(x["last"]),
                             "group3": x["fhdr3"] == COPY3 and bool(x["fst3"] & 2)})
            prev = x["started"]
        return out_

    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = BAT
        block[0xF8 + BAT // 2] |= 1 << (4 * (BAT & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(30)
        n0 = t.read(SND_STARTED, 16)
        rows = log("R", 3) + log("none", 40)
        r["bat_on"] = starts(rows, n0)
        n0 = rows[-1]["started"]
        rows = log("R", 3) + log("none", 40)
        r["bat_off"] = starts(rows, n0)
        mine = [s for s in r["bat_on"] if s["id"] == SONG_BAT]
        want(len(mine) == 1 and mine[0]["f"] == 1 and mine[0]["src_ok"] and mine[0]["group2"],
             "B: the bat's song 143 did not start once on group 2 on the frame after R: %r", r["bat_on"])
        want(not [s for s in r["bat_off"] if s["id"] == SONG_BAT], "B: song 143 again as he changed back: %r",
             r["bat_off"])
        t.write(GUARD + 1, 8, PANTHER)
        t.run(30)
        n0 = t.read(SND_STARTED, 16)
        rows = log("R", 10) + log("R+RIGHT", 16) + log("none", 20)
        r["dash"] = starts(rows, n0)
        dash = [s for s in r["dash"] if s["id"] == SONG_DASH]
        want(len(dash) == 1 and dash[0]["f"] == 11 and dash[0]["src_ok"] and dash[0]["group2"],
             "D: the dash's song 154 did not start once on group 2 on the frame after the dash began: %r", r["dash"])
        t.shot(os.path.join(out, "D-after.png"))

        # G: the Giant Ghost (m8-soma-engine-r3.md 7)
        t.write(GUARD + 1, 8, GHOST)
        t.write(SOMA_MP, 16, 80)
        t.run(30)
        n0 = t.read(SND_STARTED, 16)
        rows = log("R", 3) + log("none", 40)
        r["ghost_on"] = starts(rows, n0)
        n0 = rows[-1]["started"]
        rows = log("R", 3) + log("none", 40)
        r["ghost_off"] = starts(rows, n0)
        g = [s for s in r["ghost_on"] if s["id"] == SONG_GHOST]
        want(len(g) == 1 and g[0]["f"] == 1 and g[0]["src3_ok"] and g[0]["group3"],
             "G: the ghost's song 141 did not start once on group 3 on the frame after R: %r", r["ghost_on"])
        want(not r["ghost_off"], "G: a sound of his as the ghost left: %r", r["ghost_off"])
        t.write(GUARD + 1, 8, 0)
        t.run(20)

        # M: Mandragora
        t.write(C_SOUL, 8, MANDRAGORA)
        t.write(SOMA_MP, 16, 120)
        t.run(10)
        n0 = t.read(SND_STARTED, 16)
        rows = log("UP+B", 3) + log("none", 80)
        r["mandragora"] = starts(rows, n0)
        m = [s for s in r["mandragora"] if s["id"] == SONG_MANDRAGORA]
        want(len(m) == 1 and m[0]["f"] == 1 and m[0]["src3_ok"] and m[0]["group3"],
             "M: Mandragora's song 223 did not start once on group 3 on the frame after UP+B: %r", r["mandragora"])
        r["mp_after"] = t.read(SOMA_MP, 16)
        want(r["mp_after"] < 120 - 40, "M: no Mandragora was thrown (MP %d; its cost 50, Lane O3)", r["mp_after"])
    finally:
        t.close()
    return r


def soma_sounds(check="soma-sounds", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SOUNDS_MUTATE", "")
    name = "soma-sounds" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe",
                             defines={{"none": "SOMA_SND_MUT_SOULS", "now": "SOMA_SND_MUT_NOW"}[mut]: 1}
                             if mut in ("none", "now") else None, **C.base_opts(base))
    with open(C.rom("fusion"), "rb") as fh:
        fr = fh.read()
    track2 = struct.unpack_from("<I", fr, FUSION_GROUPS - 0x08000000 + 12 * 2)[0]
    track3 = struct.unpack_from("<I", fr, FUSION_GROUPS - 0x08000000 + 12 * 3)[0]
    with open(img, "rb") as fh:
        im = fh.read()
    o = ARIA_SONGS + C.layout.load().aria_delta - 0x08000000
    hdr = {i: struct.unpack_from("<I", im, o + 8 * i)[0] for i in (SONG_BAT, SONG_DASH, SONG_GHOST, SONG_MANDRAGORA)}
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["S"] = session(img, out, want, track2, hdr, track3)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-sounds": soma_sounds,
          "soma-sounds-mars-demo": lambda: soma_sounds("soma-sounds-mars-demo", "mars-demo")}
