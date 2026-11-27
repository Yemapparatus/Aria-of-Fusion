"""Lane D2, batch 14: the Arena's top candle (08-06, aria.loc.item_75) in play. Seed 1's image as rando-candles builds
it (kept in build/spikes/arena-candle/build/, rebuilt with --rebuild), New as Soma, then a scenario; every step prints
the room, the camera (BG1 scroll), the hero's room position and the live room entities (slot, update, id, uid, HP,
state, room x, y), and takes a picture into build/spikes/arena-candle/.

    python3 tools/spikes/arena-candle/probe.py SCENARIO [--rebuild]

Scenarios (SCENARIOS below) and what each showed (2026-11-26, the probe's image built at lane D2's tree; the hero's x
is screen + camera):
  start   no request: New's opening scene runs (Soma state 0x11, EWRAM 0x02000427, the camera hold, at 1, flags
          0x0200042C 0x02000221); the keys do nothing until A is pressed through it
  door    the plain request into 08-02 during the scene: the camera stays where the request put it
  door2   08-02 by its door into 08-06, still during the scene: through the door, then the camera stays at x 0 while
          Soma walks off the screen to x 983 (0x02000427 still 1): lane D's "camera never leaves the first screen"
  cam     08-06 with the camera put on its last screen by the request (0x020003FC = 768): the pickup with flag 162
          (slot 0x4A, kind 3) is there at x 984, so the image's entity is right
  door3   the scene passed by A (2306 frames; 0x02000427 0), then door2: the camera follows him exactly as in vanilla
          (vanilla.py: camera 88, 178, ... 784 at the same steps); the flag-162 pickup comes into view and he takes
          it by walking into it
  plain   the scene passed, then the plain request into 08-06 at x 944: the camera catches up 8 px a frame (16 to
          784 in 120 frames) and the flag-162 pickup appears once it is near (frame 105)
  chain   the scene passed, then 03-28 at its candle (40, 184) and 07-25: 03-28's request leaves him below the room's
          floor bound (camera y 48 in a room one screen tall), so the game starts a door transition and the screen
          stays black; rooms: the same, per frame
Spike code: evidence, not the build (CLAUDE.md)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import rando_patch as RP  # noqa: E402
from emu_checks.adventure_play import Session  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402

OUT = os.path.join(ROOT, "build", "spikes", "arena-candle")
SCROLL = (0x0200A098, 0x0200A09C)      # BG1 scroll (aos-kb.md 2.1: entity X/Y are room pixel minus this)
ENT, STRIDE = 0x020004E4, 0x84


def s16(b, o):
    return int.from_bytes(b[o:o + 2], "little", signed=True)


def image(rebuild):
    d = os.path.join(OUT, "build")
    path = os.path.join(d, "combined.gba")
    info_path = os.path.join(d, "probe-info.json")
    if rebuild or not os.path.exists(info_path):
        info = build_combined.rando_build(d, seedspec=RP._seed())
        with open(info_path, "w") as f:
            json.dump(info, f)
    with open(info_path) as f:
        return path, json.load(f)


def state(t, tag=None):
    cx, cy = t.read(SCROLL[0], 32), t.read(SCROLL[1], 32)
    cam = (cx >> 16, cy >> 16) if cx > 0xFFFF or cy > 0xFFFF else (cx, cy)
    pl = t.mem(ENT, STRIDE)
    rows = []
    for k in range(0x1B, 0xE0):            # room entities; from 0x49 (particles, where pickups live) those with a var A
        b = t.mem(ENT + STRIDE * k, STRIDE)
        upd = int.from_bytes(b[0:4], "little")
        if upd and (k < 0x49 or b[0x30] | b[0x31]) and not (k < 0x49 and b[0x36] == 92 and not b[0x37]):
            rows.append(["%02X" % k, "%08X" % upd, b[0x36], b[0x37], s16(b, 0x34), b[0x0A], b[0x59],
                         s16(b, 0x42) + cam[0], s16(b, 0x46) + cam[1], b[0x30] | b[0x31] << 8])
    r = {"frame": t.frame(), "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)], "cam_raw": ["%X" % cx, "%X" % cy],
         "cam": cam, "hero": [s16(pl, 0x42) + cam[0], s16(pl, 0x46) + cam[1]], "hero_state": pl[0x0A],
         "cam_lock": t.read(0x02000427, 8), "flags_42c": "%08X" % t.read(0x0200042C, 32), "entities": rows}
    if tag:
        t.shot(os.path.join(OUT, tag + ".png"))
        r["shot"] = tag
    print(json.dumps(r))
    return r


def walk(t, keys, frames, every, tag):
    t.keys(keys)
    n = 0
    while n < frames:
        t.run(every)
        n += every
        state(t, "%s-%d" % (tag, n))
    t.keys("none")


def request(t, sector, room, cam, hero):
    """Aria's room request with a camera: 0x020003FC camera x | y << 16 (cvaos sub_08011B2C hands it to
    sub_0800ECA0, which clamps it to the room), 0x02000400 the hero's SCREEN x | y << 16 (copied to the hero's +0x42
    and +0x46). crossing_progress.aria_room_request writes camera (0, 0) and the hero's place as given."""
    aria_room_request(t, sector, room, hero[0] - cam[0], hero[1] - cam[1])
    t.write(0x020003FC, 32, cam[0] | cam[1] << 16)


def door(t):
    """The first try: 08-02 by the plain request (camera 0, 0) at room x 470: the hero is off the screen."""
    aria_room_request(t, 8, 2, 470, 150)
    t.run(40)
    state(t, "door-0")
    walk(t, "RIGHT", 600, 60, "door")


def control(t, maxf=3000):
    """Press A through New's opening scene (Soma wakes, Genya Arikado talks) until Soma is in control, as a player
    does (save_survival.aria_wait_control's test). Returns the frames spent."""
    from emu_checks.save_survival import aria_in_control
    spent = 0
    while spent < maxf:
        if aria_in_control(t):
            t.run(30)
            if aria_in_control(t):
                break
            continue
        t.press("A", 2, 10)
        spent += 12
    state(t, "control")
    return spent


def door3(t):
    """door2 after the opening scene is over (Soma in control)."""
    control(t)
    door2(t)


def plain(t):
    """After the opening scene: the plain request (camera 0, 0) into 08-06, the hero at room x 944: does the camera
    catch up?"""
    control(t)
    aria_room_request(t, 8, 6, 944, 140)
    for n in range(8):
        t.run(15)
        state(t, "plain-%d" % (n * 15 + 15))


def door2(t):
    """The real way in: 08-02 with the camera where 08-06's door sets it (272, 0), the hero by its right door of the
    top row; then the keys only (RIGHT), through the door and along 08-06's hallway. Soma is kept unhurt (his
    invulnerability timer, +0x1E, rewritten every 20 frames: a test-only means past the hallway's enemies)."""
    request(t, 8, 2, (272, 0), (272 + 216, 90))
    t.run(40)
    state(t, "door2-0")
    t.keys("RIGHT")
    for n in range(1, 46):
        t.write(ENT + 0x1E, 16, 60)
        t.run(20)
        if n % 3 == 0:
            state(t, "door2-%d" % (n * 20))
    t.keys("none")


def cam(t):
    """08-06 by the request with the camera on its last screen (768, 0) and the hero 40 px left of the candle."""
    request(t, 8, 6, (768, 0), (944, 140))
    for n in range(6):
        t.run(20)
        state(t, "cam-%d" % (n * 20 + 20))


def start(t):
    """No request: the castle's first room after New as Soma; RIGHT held (does the camera follow?)."""
    for n in range(10):
        state(t, "start-wait-%d" % n)
        t.run(60)
    walk(t, "RIGHT", 300, 60, "start")
    walk(t, "LEFT", 300, 60, "start-left")


def chain(t):
    """After the opening scene: the plain request into 03-28 (by its candle), then 07-25 (by its candle): Aria's game
    and menu state and a picture every 20 frames."""
    control(t)
    for (sec, room, x, y) in ((3, 28, 40, 184), (7, 25, 24, 88)):
        aria_room_request(t, sec, room, x, y)
        seq = []
        for n in range(40):
            t.run(1)
            seq.append((t.read(0x02000064, 8), t.read(0x02000065, 8), t.read(0x02000526, 16),
                        t.read(0x0200052A, 16)))
        print(json.dumps({"per_frame_menu_sub_hero": seq}))
        for n in range(8):
            t.run(20)
            r = state(t, "chain-%02d-%02d-%d" % (sec, room, n * 20 + 20))
            print(json.dumps({"gs": t.read(0x02000010, 8), "menu": t.read(0x02000064, 8),
                              "sub": t.read(0x02000065, 8), "lock": t.read(0x0200001B, 8),
                              "room_ptr": "0x%08X" % t.read(0x02000088, 32), "cam": r["cam"]}))


def one(t, sec, room, x, y, tag, frames=60):
    """The plain request, then per frame: menu, sub-state, the hero's screen x, y, the camera; pictures at 1, 10, 30
    and the last frame."""
    aria_room_request(t, sec, room, x, y)
    seq = []
    for n in range(1, frames + 1):
        t.run(1)
        seq.append((t.read(0x02000064, 8), t.read(0x02000065, 8), t.read(0x02000526, 16), t.read(0x0200052A, 16),
                    t.read(0x0200A098, 32) >> 16, t.read(0x0200A09C, 32) >> 16))
        if n in (1, 10, 30, frames):
            t.shot(os.path.join(OUT, "%s-%d.png" % (tag, n)))
    print(json.dumps({"tag": tag, "menu_sub_hero_cam": seq}))


def rooms(t):
    """After the opening scene: 03-28 at two places, each from 00-00 (a reset of the scene is not needed: the request
    from 03-28 to 03-28 again)."""
    control(t)
    one(t, 3, 28, 40, 184, "r0328a")
    one(t, 0, 0, 120, 600, "r0000")
    one(t, 3, 28, 100, 150, "r0328b")


SCENARIOS = {"door": door, "door2": door2, "cam": cam, "start": start, "door3": door3, "plain": plain,
             "chain": chain, "rooms": rooms}


def main(argv):
    name = argv[0]
    os.makedirs(OUT, exist_ok=True)
    img, info = image("--rebuild" in argv)
    P = []
    s = Session(OUT, "probe-" + name, img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    try:
        H.new_game(p, 1, P, "New as Soma")
        p.run(60)
        SCENARIOS[name](p.t)
    finally:
        s.close()
    print(json.dumps({"problems": P[:5]}))


if __name__ == "__main__":
    main(sys.argv[1:])
