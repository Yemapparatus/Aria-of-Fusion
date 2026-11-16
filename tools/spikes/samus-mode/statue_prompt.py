#!/usr/bin/env python3
"""samus-mode spike (m7, the way back): Aria's own yes/no prompt, the save statue's (00-14, special objects 28 and 29;
cvaos Object1CUpdate 0x0805474C, its prompt drawn by sub_08054280). On the mode's image, New as SOMA straight into
the castle (opening seen), the room request into 00-14, to the statue, UP: the statue entity's state (+0xA) and cursor
(+0x16) frame by frame, screenshots of the prompt, LEFT and RIGHT, then B. Writes build/samus-mode/statue/.

    python3 tools/spikes/samus-mode/statue_prompt.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.save_survival import A_SECTOR_TABLE_LIT, A_ROOM_REQ  # noqa: E402
import sram_trace as T  # noqa: E402

opts = dict(C.base_opts("mars"))
opts.update(dict(start_arrival_samus="aria:castle-corridor-00-00", start_arrival_soma="aria:castle-corridor-00-00",
                 samus_mode=True))
img, info = C.build_variant("statue-prompt", units="all", front_end=True, hero_screen=True, hero_units=True,
                            links="crossings/links-samus-mode.json", **opts)
L = C.layout.load()
upd1c = L.to_combined("aria", 0x0805474C)
out = os.path.join(TOOLS, "..", "build", "samus-mode", "statue")
os.makedirs(out, exist_ok=True)
hero = 0 if os.environ.get("HERO") == "samus" else 1
t = T.Tracer(img, os.path.join(out, "tmp"), timeout=120)
P = []
p = AP.Play(t, P)


def statue():
    for e in range(0x1B, 0x49):
        a = 0x020004E4 + e * 0x84
        if t.read(a, 32) & ~1 == upd1c:
            return e, a
    return None, None


def regs():
    """gDisplayRegisters (IWRAM 0x03002C60, the shadow Aria copies to the hardware; +0x48 = BLDCNT) and DISPCNT's
    shadow (0x03002CB0)."""
    return {"dispcnt": hex(t.read(0x03002CB0, 16)),
            "shadow": " ".join("%04X" % t.read(0x03002C60 + o, 16) for o in range(0, 0x50, 2))}


def oam():
    """OAM entries the hardware shows: (x, y, tile, palette row)."""
    rows = []
    for i in range(128):
        a0, a1, a2 = (t.read(0x07000000 + i * 8 + k, 16) for k in (0, 2, 4))
        if a0 & 0x300 == 0x200:
            continue
        rows.append((a1 & 0x1FF, a0 & 0xFF, a2 & 0x3FF, a2 >> 12))
    return rows


def st():
    e, a = statue()
    if a is None:
        return None
    return {"slot": e, "state": t.read(a + 0xA, 8), "sub": t.read(a + 0xB, 8), "cursor": t.read(a + 0x16, 8),
            "lock": t.read(C.A_LOCK, 8), "flags42c": hex(t.read(0x0200042C, 32))}


try:
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    t.clear_trace()
    H.new_game(p, hero, P, "New")
    t.run(120)
    sect = t.read(L.to_combined("aria", A_SECTOR_TABLE_LIT))
    ptr = t.read(t.read(sect) + 14 * 4)
    t.write(A_ROOM_REQ[0], 32, ptr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, 0x60 | (0x80 << 16))
    t.write(C.A_MENU + 1, 8, 0)
    t.write(C.A_MENU, 8, 8)
    t.until(600, C.A_ROOM, 32, "==", ptr)
    t.run(120)
    t.keys("RIGHT")
    t.run(16)
    t.keys("none")
    t.run(30)
    print("before UP", st(), flush=True)
    t.press("UP", 4, 0)
    for i in range(90):
        t.run(1)
        if i % 10 == 0:
            print(i, st(), flush=True)
    t.shot(os.path.join(out, "1-prompt.png"))
    print("regs", regs(), flush=True)
    print("oam (palette rows)", sorted({o[3] for o in oam()}), flush=True)
    for row in (12, 13, 14, 15):
        cs = [t.read(0x05000000 + row * 32 + 2 * i, 16) for i in range(16)]
        print("BG row %d" % row, " ".join("%d,%d,%d" % (c & 31, (c >> 5) & 31, c >> 10) for c in cs), flush=True)
    for cy in range(4, 11):
        print("BG0 map row %d" % cy, " ".join("%04X" % t.read(0x0600E000 + (cy * 32 + cx) * 2, 16)
                                              for cx in range(6, 26)), flush=True)
    yes = 0x06000000 + (0x2AC + 0x20) * 32         # the "Yes" text's second tile row, first tile
    print("Yes tile nibbles", sorted({(t.read(yes + i, 8) >> s) & 15 for i in range(32) for s in (0, 4)}),
          "text fg", t.read(0x020115C4, 16), "bg", t.read(0x020115C6, 16), flush=True)
    for k in ("RIGHT", "LEFT", "RIGHT"):
        t.press(k, 4, 20)
        print(k, st(), flush=True)
        t.shot(os.path.join(out, "2-%s.png" % k))
    t.press("LEFT", 4, 20)
    t.shot(os.path.join(out, "3-left-again.png"))
    print("dispcnt", hex(t.read(0x03002CB0, 16)), "bg0cnt", hex(t.read(0x04000008, 16)),
          "bg1cnt", hex(t.read(0x0400000A, 16)), flush=True)
    t.press("B", 4, 30)
    print("after B", st(), flush=True)
    t.shot(os.path.join(out, "4-after-B.png"))
    print("problems", P)
finally:
    t.close()
