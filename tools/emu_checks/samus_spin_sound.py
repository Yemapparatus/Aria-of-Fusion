"""Her Space Jump's sound as Fusion plays it (the lead, 2026-11-16: "It's just sorta a constant highish pitched
scratch behind the normal space jump sound"; src/samus/sound.c sm_snd_mixer, noise_pitch, play; m7-sixth-report.md
20).

samus-spin-sound-mars-demo   The demo image of `make demo-mars`. Two tracer sessions, each under a minute, each New
  as SAMUS with her Space Jump and without her Screw Attack (her suitMiscStatus written), then RIGHT held and A
  pressed for 4 frames of every 14 (her Space Jump: Fusion's sound 0x6F, whose second track is a noise note on the
  PSG noise channel, LFO on it), then the keys let go until she lands. Every frame: NR42 (envelope), NR43 (the noise's
  clock) and her pose.
  S  in the station (1/41, after the ride in): Fusion's own engine. The yardstick.
  C  in the castle (07-33, x 80, y 1150, where she spins without landing): Aria's driver playing her Fusion sound.
  Judged, C against S, from the first frame NR42 leaves 0x08 (the noise's first note):
  pitch   the NR43 of the first 15 frames: the same sequence (Aria's own driver held it on 0x00, the highest noise).
  end     the frames until NR42 is 0x08 again: the same.
  volume  the noise's start volume (NR42 >> 4): S's over 4, the factor Aria's mixer puts her sample channels at
          against Fusion's (measured 3.9).
  landing the frames from her first landing with the noise sounding (her pose leaving 0x1D) until NR42 is 0x08: the
          same, within one frame (her landing sound replaces the spin's sound in Fusion's track group; here they
          lie on two players).
Mutations (SAMUS_SPIN_MUTATE): pitch (SM_MUT_NOISE_PITCH) fails pitch, psg (SM_MUT_PSG_FULL) volume, group
(SM_MUT_GROUP_SPLIT) landing.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

SB = 0x02035800 - 0x03000000          # her Fusion IWRAM as kept in the castle (samus.c's swap buffer)
SUIT_MISC = 0x0300131C                 # mf gEquipment.suitMiscStatus
POSE = 0x03001245                      # mf gSamusData.pose
SPACE_JUMP, SCREW_ATTACK = 0x04, 0x08  # mf SMF_SPACE_JUMP, SMF_SCREW_ATTACK
SPOSE_SPACE_JUMPING = 0x1D
NR42, NR43 = 0x04000079, 0x0400007C
SPIN, FALL, TAP = 50, 40, 14
MUTATIONS = {"pitch": "SM_MUT_NOISE_PITCH", "psg": "SM_MUT_PSG_FULL", "group": "SM_MUT_GROUP_SPLIT"}


def session(img, out, tag, castle):
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=90)
    p = AP.Play(t, [])
    rows = []
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, [], tag)
        W.ride_in(p, [], tag)
        off = 0
        if castle:
            W.step_off_and_board(p, 0, [], tag)
            W.elevator_to_castle(p, [], tag)
            p.run(100)
            aria_room_request(t, 7, 33, 80, 1150)
            p.run(60)
            off = SB
        else:
            p.run(30)
        suit = SUIT_MISC + off
        t.write(suit, 8, (t.read(suit, 8) | SPACE_JUMP) & ~SCREW_ATTACK)
        p.run(20)
        for f in range(SPIN + FALL):
            t.keys(("RIGHT+A" if f % TAP < 4 else "RIGHT") if f < SPIN else "none")
            t.run(1)
            rows.append([f, t.read(NR42, 8), t.read(NR43, 8), t.read(POSE + off, 8)])
        t.keys("none")
        t.shot(os.path.join(out, tag + "-end.png"))
    finally:
        t.close()
    return judge_rows(rows)


def judge_rows(rows):
    res = {"rows": rows}
    start = next((r[0] for r in rows if r[1] != 0x08), None)
    res["start"] = start
    if start is None:
        return res
    res["pitch"] = [r[2] for r in rows[start:start + 15]]
    res["end"] = next((r[0] - start for r in rows[start:] if r[1] == 0x08), None)
    res["volume"] = rows[start][1] >> 4
    land = next((rows[i][0] for i in range(start + 1, len(rows))
                 if rows[i][3] != SPOSE_SPACE_JUMPING and rows[i - 1][3] == SPOSE_SPACE_JUMPING
                 and rows[i - 1][1] != 0x08), None)
    res["land"] = land
    if land is not None:
        quiet = next((r[0] for r in rows[land:] if r[1] == 0x08), None)
        res["landing"] = None if quiet is None else quiet - land
    return res


def samus_spin_sound(check="samus-spin-sound-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SPIN_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut:
        opts["defines"] = {MUTATIONS[mut]: 1}
    img, _ = C.build_variant("spin-sound-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    s = res["S"] = session(img, out, "S", False)
    c = res["C"] = session(img, out, "C", True)
    if s.get("start") is None or c.get("start") is None:
        P.append("no noise note: station %r, castle %r" % (s.get("start"), c.get("start")))
    else:
        if c["pitch"] != s["pitch"] or len(set(s["pitch"])) < 2:
            P.append("pitch: the castle's NR43 %s, the station's %s" % (c["pitch"], s["pitch"]))
        if c["end"] != s["end"]:
            P.append("end: the castle's noise ended %r frames after its start, the station's %r" % (c["end"], s["end"]))
        if c["volume"] != s["volume"] >> 2:
            P.append("volume: the castle's noise started at %d, the station's at %d" % (c["volume"], s["volume"]))
        if c.get("landing") is None or s.get("landing") is None or abs(c["landing"] - s["landing"]) > 1:
            P.append("landing: the castle's noise ended %r frames after her landing, the station's %r"
                     % (c.get("landing"), s.get("landing")))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    return not P, res


CHECKS = {"samus-spin-sound-mars-demo": samus_spin_sound}
