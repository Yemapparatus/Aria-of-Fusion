"""Spike (lane PA, batch 14; m15-playtest-castle.md 12): the Inner Quarters' stormy towers' sky (the lead, 2026-11-26:
"In the Stormy Towers section of Quarters, there's a few broken graphics in the background sky").

On IMG (default: the demo image; a seed's with IMG and IMG_INFO): New as Soma, 00-14's statue; HERO=samus swaps there.
Then for each room of ROOMS (sector-room:x:y) Aria's room request with the camera on the spot, 90 frames, a screenshot,
and VRAM's BG half (0x06000000-0x0600FFFF), the BG palette and the BG registers saved to
build/pa-castle/sky-<TAG>/<room>.bin, so two runs (Soma, Samus; one palette, another) can be compared byte for byte.

    HERO=samus TAG=samus python3 tools/spikes/pa-castle/sky.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import statue_twice as ST  # noqa: E402
from emu_checks import swap_statue as S  # noqa: E402
from emu_checks.adventure_play import Session, choose, launch, wait_screen  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402


def main():
    hero, tag = os.environ.get("HERO", "soma"), os.environ.get("TAG", "x")
    out = os.path.join(projconfig.BUILD, "pa-castle", "sky-" + tag)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(projconfig.BUILD, "pa-castle", "spike"))
    P = []
    if os.environ.get("IMG"):
        img, info = os.environ["IMG"], json.load(open(os.environ["IMG_INFO"]))
    else:
        img, info = S.image()
    s = Session(C.out_dir("sky-" + tag), "X", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        launch(p, "aria", "New as Soma", P)
        p.aria_ctl(300)
        if hero == "samus":
            ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
            p.until(lambda r: r["a_room"] == ptr, 600)
            p.aria_ctl(1200)
            p.run(30)
            ST.walk_to_statue(p)
            S.open_dialogue(p)
            S.swap(p, "swap", P)
            p.run(30)
        for spec in os.environ.get("ROOMS", "4-0:170:120,4-1:300:640").split(","):
            rm, x, y = spec.split(":")
            sec, r = (int(v) for v in rm.split("-"))
            x, y = int(x), int(y)
            cy = max(0, y - 100)
            aria_room_request(t, sec, r, x, y - cy)
            t.write(0x020003FC, 32, cy << 16)
            p.run(30)
            p.aria_ctl(600)
            p.run(90)
            t.shot(os.path.join(out, rm + ".png"))
            with open(os.path.join(out, rm + ".bin"), "wb") as fh:
                fh.write(t.mem(0x06000000, 0x10000) + t.mem(0x05000000, 0x200) + t.mem(0x04000000, 0x60))
            print(rm, list(ST.W.a_room(t)), "camera", t.read(0x0200A09A, 16), t.read(0x0200A09E, 16), flush=True)
    finally:
        s.close()


if __name__ == "__main__":
    main()
