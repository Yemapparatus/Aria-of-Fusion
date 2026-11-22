"""Spike (lane S, round R1; docs/design/m14-swap.md 5.4): does Fusion refuse a station save at the final escape's
events?

On the demo image (New as Samus: Sector 1's elevator room 1/41), Samus walks to the save room 1/1 and its pad, as the
`heroes` check does (demo_world.to_station_save), and presses A at "Save?". Run once as is and once with Fusion's
event counter (gEventCounter, IWRAM 0x03000B87) set to EVENT (default 103, EVENT_ORBIT_CHANGE_IMPLEMENTED) before she
leaves 1/41, so that the navigation room and the save room load at that event (mf room.c picks the sprite lists by
it; escape.c EscapeCheckReloadGraphics loads the escape digits into OBJ tiles 0x3C0-0x3FF and row 15 at every room
load while EventCheckOn_Escape says an escape). Prints the pose on the pad, whether the save was made (the
directory's save count) and the message banner's sprite slot state. The escape timer itself is not started (that is
EscapeStart's, from the navigation room's own banner); only the event's effects are.

    cd tools && python3 spikes/swap/escape_save.py [EVENT]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

EVENT_COUNTER = 0x03000B87
SPRITE_DATA, SPRITE_SIZE = 0x03000140, 0x38   # mf gSpriteData[24]
PSPRITE_MESSAGE_BANNER = 0x1C                 # read from ref/mf include/constants/sprite.h at run time below


def banner_id():
    import soma_logic as SL
    names = SL._enum(SL._ref("include", "constants", "sprite.h"), "PrimarySpriteId")
    return next(v for v, n in names.items() if n == "PSPRITE_MESSAGE_BANNER")


def run(event):
    P = []
    img, info = H.image()
    s = Session(C.out_dir("escape-save"), "E%s" % event, img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    bid = banner_id()
    out = {"event": event}
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        launch(p, "fusion", "new", P)
        W.ride_in(p, P, "ride")
        if event is not None:
            t.write(EVENT_COUNTER, 8, event)
        out["route"] = W.to_station_save(p, 0, P, "walk")
        out["event_now"] = t.read(EVENT_COUNTER, 8)
        d = F.S.parse_directory(t.sram())[0]
        out["saves"] = d and d["saves"][0]
        banners = []
        for i in range(24):
            e = SPRITE_DATA + SPRITE_SIZE * i
            if t.read(e, 16) & 1 and t.read(e + 0x1D, 8) == bid:
                banners.append(i)
        out["banners_left"] = banners
        t.shot(os.path.join(C.out_dir("escape-save"), "E%s.png" % event))
    finally:
        s.close()
    out["problems"] = P
    return out


def main():
    C.set_out(os.path.join(projconfig.BUILD, "swap", "spike"))
    ev = int(sys.argv[1], 0) if len(sys.argv) > 1 else 103
    for e in (None, ev):
        print(run(e))


if __name__ == "__main__":
    main()
