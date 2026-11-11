"""Soma as the visitor arriving by elevator (docs/design/m3-soma-in-fusion.md 6): the arrivals the soma-visitor check does
not cover. Fusion's elevator boundary ends (m2-boundaries-elevators.md) ride the body in on Samus's code (a scripted
pose) and then wait in the facing pose for a direction; the Soma unit hands the body to her code meanwhile.

soma-elevator       vanilla, md-s1-elev-s1 (0x0018, rides down into Sector 1).
soma-elevator-mars  mars, md-s1-elev-md (0x0017, rides up into the Main Deck).
soma-elevator-mars-demo  mars-demo, md-s1-elev-s1.
One tracer session each, blank chip: New with SOMA (castle), the hero-probe test unit hands over to the elevator arrival.
  A  From the first lit frame to the end of the ride and the facing pose, the switch is set every sampled frame, the
     room is the arrival's, and the body reaches the facing pose (0x39) on the platform.
  B  His HUD during the ride and the facing pose: the OBJ tiles of the energy box label (0x50-0x52) and its digits
     (0x71-0x72) equal the ones the game shows after he walks off (his "HP" label and HP digits, drawn by hud.c;
     looked at in C-walked.png). A frame showing Fusion's ENERGY label or Samus's digits fails the comparison. Before the soma-ship-verify fix the ride showed Fusion's ENERGY box with Samus's 99 until a direction was pressed.
  C  After walking RIGHT then LEFT he is still in the arrival room, with y within 8 blocks of the platform's (a ride
     down ends on a platform 3 blocks above the floor he steps down to), not fallen out of the room (soma-all's known
     fault for a ride-in with the flag set).
Mutation (SOMA_ELEVATOR_MUTATE=hud-late): the image is built with the define SOMA_MUT_HUD_LATE, which leaves out the
mailbox stores that precede the ride branch in soma_update (src/soma/soma.c, the soma-ship-verify fix); B must then fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F

GS_IN_GAME = 4
SOMA_ON, BOX = 0x03006000, 0x03006130
POSE, F_X, F_Y, F_ROOMB = 0x03001245, 0x03001244 + 0x16, 0x03001244 + 0x18, 0x0300002D
VRAM_OBJ = 0x06010000
LABEL_TILES = (0x50, 0x51, 0x52, 0x71, 0x72)
POSE_FACING = 0x39
ARRIVALS = {None: (0x0018, 41), "mars": (0x0017, 28), "mars-demo": (0x0018, 41)}


def hud_tiles(t):
    return b"".join(bytes(t.mem(VRAM_OBJ + n * 32, 32)) for n in LABEL_TILES)


def soma_elevator(check="soma-elevator", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_ELEVATOR_MUTATE", "")
    name = "soma-elevator" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    try:
        img, info = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                                    test_hooks="hero-probe",
                                    defines={"SOMA_MUT_HUD_LATE": 1} if mut == "hud-late" else None,
                                    **C.base_opts(base))
    except Exception as e:      # noqa: BLE001
        if "hero-probe" in str(e) and "src/samus" in str(e) and "overlaps" in str(e):
            return None, {"skipped": "hero-probe cannot be built beside this src/samus: %s" % e}
        raise
    res, problems = {"mutation": mut or None}, []
    arr, room = ARRIVALS[base]

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t = F.tracer(img, out)
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(met, "Aria never reached play")
        t.run(20)
        for i, a in enumerate((5, arr & 0xFF, arr >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, 11)
        aid = F.catch_entry(t, 60)
        want(aid == arr, "no hand-over to 0x%04X (%r)", arr, aid)
        lit = None
        for f in range(300):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = f
                break
        want(lit is not None, "no lit Fusion frame")
        samples, poses = [], set()
        for f in range(700):
            t.run(1)
            poses.add(t.read(POSE, 8))
            if f % 50 == 25:
                samples.append({"f": f, "on": t.read(SOMA_ON, 8), "pose": t.read(POSE, 8), "room": t.read(F_ROOMB, 8),
                                "hud": hud_tiles(t).hex()})
        t.shot(os.path.join(out, "A-facing.png"))
        y0 = t.read(F_Y, 16)
        for k in ("RIGHT", "LEFT"):
            t.keys(k)
            t.run(90)
        t.keys("none")
        t.run(20)
        after = {"on": t.read(SOMA_ON, 8), "room": t.read(F_ROOMB, 8), "y": t.read(F_Y, 16), "y0": y0,
                 "x": t.read(F_X, 16), "hud": hud_tiles(t).hex()}
        t.shot(os.path.join(out, "C-walked.png"))
    finally:
        t.close()
    want(all(s["on"] == 1 for s in samples), "A: the switch was not set throughout: %r",
         [(s["f"], s["on"]) for s in samples])
    want(all(s["room"] == room for s in samples), "A: room changed during the ride: %r",
         [(s["f"], s["room"]) for s in samples])
    want(POSE_FACING in poses, "A: the facing pose never came (poses %r)", sorted(poses))
    bad = [s["f"] for s in samples if s["hud"] != after["hud"]]
    want(not bad, "B: his HUD tiles are not shown during the ride or the facing pose at frames %r", bad)
    want(after["on"] == 1 and after["room"] == room and abs(after["y"] - y0) < 0x200,
         "C: after the walk %r (he left the room or the floor)", after)
    res.update({"arrival": "0x%04X" % arr, "first_lit": lit, "samples": [{k: v for k, v in s.items() if k != "hud"}
                                                                         for s in samples],
                "hud_mismatch_frames": bad, "after": {k: v for k, v in after.items() if k != "hud"},
                "problems": problems})
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-elevator": soma_elevator,
          "soma-elevator-mars": lambda: soma_elevator("soma-elevator-mars", "mars"),
          "soma-elevator-mars-demo": lambda: soma_elevator("soma-elevator-mars-demo", "mars-demo")}
