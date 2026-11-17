"""The story's pads with Soma in the Soma mode (docs/design/m8-soma-bosses.md 3; src/soma/boss.c boss_pad_detect, the
patch "soma-pad-detect" on NavPadDetectSamus).

soma-pads   The Soma mode's image (make samus-mode: bare MARS base, both hero units, the mode's starts, links and
pickups). One tracer session, New as SOMA on a blank chip: the castle's start, Mina's question, Yes, the release under
the ship in the docking bay (0/0). From there the doors to the first navigation room are taken by putting him beside
each in turn (0/0, 0/3, 0/6, 0/7, 0/18 to 0/16; the walk itself, the climb of 0/6 included, is the spike's,
tools/spikes/soma-bosses/drive.py, m8-soma-bosses.md 2).
  across    In the navigation room 0/16 he walks LEFT from the door over the pad (its middle x 608 sub-pixels, mf
            NavPadDetectSamus's window 545-671) to x 480 or less: no frame in the navigation pose (0x36), Fusion stays
            in play (game mode 1), and boss.c counted refusals (a pad found him on it, moving).
  stop      He walks back and stops on the pad: within 60 frames the pad takes him (pose 0x36, his x put at its
            middle, as Samus's), and within 150 frames MARS's hint screen is up (game mode 3).
  ends      A, then RIGHT for 6 frames, every 18 frames: RIGHT moves him again (play, mode 1) within 60 presses; then
            30 frames of RIGHT move him at least 30 px.
  data      The doors on to the Main Deck data room 0/39 (0/18, 0/70, 0/33, 0/21, 0/9, 0/12, 0/61; the elevator to
            0/60 ridden by him, UP after a tap; 0/13, 0/32): LEFT over the data pad (middle x 480) to x 352 or less, not
            taken; back, stop on it: taken (pose 0x20), the download (0x37), and the data given (Fusion's
            EventCheckDownloadedDataItem: MARS's own message and item, Samus's Missiles today: gEquipment's maximum
            missiles above 0), then A and LEFT as above until LEFT moves him, and he walks off at least 30 px.
Mutation: SOMA_PADS_MUTATE=walk (SOMA_MUT_PAD_WALK: pads take him while he walks, as before the repair) fails across.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H
from . import samus_mode as SM

import fusion_base  # noqa: E402  (tools/ is on sys.path through _common)
import fusion_doors  # noqa: E402
import sram_trace as T  # noqa: E402

F_X, F_Y, F_POSE = 0x0300125A, 0x0300125C, 0x03001245
AREA, ROOM = 0x0300002C, 0x0300002D
F_MODE, F_SUB = 0x03000BDE, 0x03000BE0
SOMA_ON = 0x03006000
BOSS = 0x03006480                       # boss.c struct Boss: +0 u16 seen, +2 u16 refused
MAX_MISSILES = 0x03001310 + 6           # mf gEquipment.maxMissiles
SPOSE_ON_SAVE_PAD, SPOSE_ON_NAV_PAD, SPOSE_DOWNLOADING = 0x20, 0x36, 0x37
NAV_PAD_X, DATA_PAD_X = 608, 480        # the pads' middles (mf sprite data: block 9 and 7, + half a block)
TO_NAV = (1, 7, 17, 19, 39)             # door indices of area 0 (fusion_doors), 0/0 to 0/16
NAV_TO_ELEVATOR = (33, 38, 165, 73, 44, 18, 142)
ELEVATOR_TO_DATA = (139, 27, 66)


def doors():
    return fusion_doors.doors(fusion_base.rom("mars"), 0)


def through(t, d, maxf=400):
    """Put him beside door d inside its room, on the floor of its bottom, and walk into it, swinging every 12 frames
    (his swing opens a hatch), until the next room is in play. The room he reached."""
    left = d["x"][0] <= 2
    t.write(F_X, 16, (d["x"][0] + (2 if left else -1)) * 64 + 32)
    t.write(F_Y, 16, (d["y"][1] + 1) * 64 - 1)
    r0 = t.read(ROOM, 8)
    for i in range(maxf):
        k = "LEFT" if left else "RIGHT"
        if (i // 3) % 4 == 0 and i < 300:
            k += "+B"
        t.keys(k)
        t.run(1)
        if t.read(ROOM, 8) != r0 and t.read(F_SUB, 16) == 2:
            break
    t.keys("none")
    t.run(10)
    return t.read(ROOM, 8)


def walk(t, key, n, watch_pose=None):
    """key for n frames; (frames in watch_pose, frames out of play)."""
    seen, out = 0, 0
    t.keys(key)
    for _ in range(n):
        t.run(1)
        seen += watch_pose is not None and t.read(F_POSE, 8) == watch_pose
        out += t.read(F_MODE, 16) != 1
    t.keys("none")
    return seen, out


def to_x(t, x, maxf=300):
    for _ in range(maxf):
        cur = t.read(F_X, 16)
        if abs(cur - x) <= 8:
            break
        t.keys("RIGHT" if cur < x else "LEFT")
        t.run(1)
    t.keys("none")


def wait_pose(t, pose, maxf):
    for i in range(maxf):
        t.run(1)
        if t.read(F_POSE, 8) == pose:
            return i
    return None


def free_after(t, key, presses=60):
    """A, then key for 6 frames, every 18 frames, until key moves him (a conversation or a message ended, the pad let
    him go); the presses it took, or None."""
    for i in range(presses):
        t.keys("A")
        t.run(3)
        t.keys("none")
        t.run(9)
        x0 = t.read(F_X, 16)
        t.keys(key)
        t.run(6)
        t.keys("none")
        if t.read(F_MODE, 16) == 1 and abs(t.read(F_X, 16) - x0) >= 4:
            return i + 1
    return None


def pad_steps(t, r, want, tag, pad_x, take_pose, beyond):
    """Across (from the right, LEFT until x <= beyond), back, stop: the facts under r[tag]."""
    f = r[tag] = {}
    ref0 = t.read(BOSS + 2, 16)
    seen, out = 0, 0
    t.keys("LEFT")
    for _ in range(200):
        t.run(1)
        seen += t.read(F_POSE, 8) == take_pose
        out += t.read(F_MODE, 16) != 1
        if t.read(F_X, 16) <= beyond:
            break
    t.keys("none")
    t.run(10)
    f["across"] = {"x": t.read(F_X, 16), "taken_frames": seen, "out_of_play": out,
                   "refused": t.read(BOSS + 2, 16) - ref0}
    want(seen == 0 and out == 0 and f["across"]["x"] <= beyond and f["across"]["refused"] > 0,
         "%s: walking over the pad took him or stopped him: %r", tag, f["across"])
    to_x(t, pad_x)
    t.run(2)
    f["stopped_at"] = t.read(F_X, 16)
    f["taken_after"] = wait_pose(t, take_pose, 60)
    f["x_taken"] = t.read(F_X, 16)
    want(f["taken_after"] is not None and f["x_taken"] == pad_x, "%s: standing on the pad did not take him: %r",
         tag, f)
    return f


def session(img, out, want):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    P, r = [], {}
    p = AP.Play(t, P)
    ds = doors()
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        r["new"] = H.new_game(p, 1, P, "New as SOMA")
        for _ in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                break
        t.run(30)
        for _ in range(30):
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        r["question"] = SM.talk(p, SM.MINA_X)
        r["yes"] = SM.go_yes(p, P, "yes")
        r["release"] = SM.release(t)
        want(r["release"]["room"] == [0, 0] and t.read(SOMA_ON, 8), "not at the station as Soma: %r", r["release"])
        t.keys("LEFT")
        t.run(2)
        t.keys("none")
        t.run(10)
        r["rooms"] = [through(t, ds[i]) for i in TO_NAV]
        want(r["rooms"][-1] == 16, "the doors did not lead to the navigation room 0/16: %r", r["rooms"])
        t.run(20)
        # across, stop: the navigation pad
        pad_steps(t, r, want, "nav", NAV_PAD_X, SPOSE_ON_NAV_PAD, NAV_PAD_X - 128)
        f = r["nav"]
        hint = None
        for i in range(150):
            t.run(1)
            if t.read(F_MODE, 16) == 3:
                hint = i
                break
        f["hint_after"] = hint
        t.shot(os.path.join(out, "1-hint.png"))
        want(hint is not None, "MARS's hint screen did not open: mode %d", t.read(F_MODE, 16))
        f["presses"] = free_after(t, "RIGHT")
        t.run(20)
        x0 = t.read(F_X, 16)
        walk(t, "RIGHT", 30)
        f["walked_off"] = (t.read(F_X, 16) - x0) / 4
        want(f["presses"] is not None and f["walked_off"] >= 30, "the conversation did not end and free him: %r", f)
        # the data room
        rooms = [through(t, ds[i]) for i in NAV_TO_ELEVATOR]
        to_x(t, 608)
        t.run(10)
        walk(t, "LEFT", 2)
        t.run(10)
        walk(t, "UP", 6)
        for _ in range(400):
            t.run(1)
            if t.read(ROOM, 8) == 60 and t.read(F_POSE, 8) not in (0x17,) and t.read(F_SUB, 16) == 2:
                break
        t.run(30)
        rooms.append(t.read(ROOM, 8))
        rooms += [through(t, ds[i]) for i in ELEVATOR_TO_DATA]
        r["rooms_to_data"] = rooms
        want(rooms[-1] == 39, "the doors and the elevator did not lead to the data room 0/39: %r", rooms)
        t.run(20)
        miss0 = t.read(MAX_MISSILES, 16)
        g = pad_steps(t, r, want, "data", DATA_PAD_X, SPOSE_ON_SAVE_PAD, DATA_PAD_X - 128)
        g["download_after"] = wait_pose(t, SPOSE_DOWNLOADING, 120)
        for _ in range(200):
            t.run(1)
            if t.read(MAX_MISSILES, 16) != miss0:
                break
        t.run(30)
        t.shot(os.path.join(out, "2-data.png"))
        g["max_missiles"] = [miss0, t.read(MAX_MISSILES, 16)]
        want(g["download_after"] is not None and g["max_missiles"][1] > miss0,
             "the data pad's download did not run to its end: %r", g)
        g["presses"] = free_after(t, "LEFT")
        t.run(20)
        x0 = t.read(F_X, 16)
        walk(t, "LEFT", 30)
        g["walked_off"] = (x0 - t.read(F_X, 16)) / 4
        want(g["presses"] is not None and g["walked_off"] >= 30, "the download did not free him: %r", g)
        r["boss"] = {"seen": t.read(BOSS, 16), "refused": t.read(BOSS + 2, 16)}
        r["problems_play"] = P + p.violations
        want(not p.violations, "frames judged wrong: %r", p.violations[:3])
    finally:
        t.close()
    return r


def soma_pads(check="soma-pads"):
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PADS_MUTATE", "")
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("soma-pads" + ("-mut-" + mut if mut else ""), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=sm["links"],
                             defines={"SOMA_MUT_PAD_WALK": 1} if mut == "walk" else None, **opts)
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["S"] = session(img, out, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-pads": soma_pads}
