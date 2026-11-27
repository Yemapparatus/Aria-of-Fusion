"""Spike (lane C, batch 16; m14-foreign-items.md 14.4): does Aria's own world stop, gEwramData+0xA074 bit 0 (cvaos
sub_08000B64: every entity's update is skipped while it is set, their draws still run; main.c toggles it with START
when bit 1 allows, the pause's way in), hold the whole room while the castle's two-line box is up, and does the box
still close with A (its frame runs from the HP display's draw)?

On IMG (default: castle-messages' image, build/test/images/castle-messages/combined.gba, after that check ran): New as
Soma, 00-05, the flag-17 pickup taken (the box up); the room's entities' positions (slots 1-0xCF: +0x42, +0x46, their
update pointer) over FRAMES frames as the box holds only the hero; then bit 0 set by the tracer (what fmsg.c would do)
and the same over FRAMES frames; then A; then bit 0 cleared and FRAMES more. Prints how many entities moved in each
stretch, whether the box closed, the hero's invulnerability counter; pictures build/c16-compass/hold-*.png.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks.foreign_items import aria_in_play, take_onto_him, to_room  # noqa: E402
from emu_checks.samus_pickups import _symbol  # noqa: E402
from emu_checks.soma_life import Play  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402

P0, SLOT, A074, FM = 0x020004E4, 0x84, 0x0200A074, 0x0203F200


def positions(t):
    b = bytes(t.mem(P0, SLOT * 0xD0))
    out = {}
    for i in range(1, 0xD0):
        e = b[SLOT * i:SLOT * (i + 1)]
        upd = int.from_bytes(e[0:4], "little")
        if upd:
            out[i] = (upd, int.from_bytes(e[0x40:0x44], "little"), int.from_bytes(e[0x44:0x48], "little"))
    return out


def moved(a, b):
    return sorted(i for i in a if i in b and a[i] != b[i])


def main():
    out = os.path.join(projconfig.BUILD, "c16-compass")
    C.set_out(os.path.join(out, "spike"))
    img = os.environ.get("IMG", os.path.join(projconfig.BUILD, "test", "images", "castle-messages", "combined.gba"))
    info = json.load(open(img[:-4] + ".json"))
    ours = _symbol(os.path.join(projconfig.ROOT, info["units"]["samus"]["elf"]), "sm_pk_update")
    frames = int(os.environ.get("FRAMES", "60"))
    p = Play(img, out, "tmp-hold")
    t = p.t
    res = {}
    try:
        p.new(soma=True)
        aria_in_play(t)
        to_room(t, 0, 5, 215, 300)
        t.run(10)
        take_onto_him(t, layout.load().aria_delta, ours, 17)
        t.run(6)
        res["box_up"] = t.read(FM, 8)
        a = positions(t)
        t.run(frames)
        b = positions(t)
        res["hero_only_moved"] = len(moved(a, b))
        t.shot(os.path.join(out, "hold-hero-only.png"))
        t.write(A074, 8, t.read(A074, 8) | 1)
        t.run(2)
        a = positions(t)
        t.run(frames)
        b = positions(t)
        res["world_held_moved"] = moved(a, b)
        res["a074_after"] = t.read(A074, 8)
        res["box_still_up"] = t.read(FM, 8)
        t.shot(os.path.join(out, "hold-world.png"))
        t.keys("A")
        t.run(2)
        t.keys("none")
        t.run(4)
        res["box_after_A"] = t.read(FM, 8)
        t.write(A074, 8, t.read(A074, 8) & ~1)
        a = positions(t)
        t.run(frames)
        b = positions(t)
        res["after_release_moved"] = len(moved(a, b))
        res["entities"] = len(b)
    finally:
        t.close()
    print(json.dumps(res))


if __name__ == "__main__":
    main()
