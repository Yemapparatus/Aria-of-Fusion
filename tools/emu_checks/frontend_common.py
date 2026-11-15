"""Helpers for the front-end and checkpoint checks (frontend_screen.py, frontend_menu.py, save_checkpoint.py).
No checks here. docs/design/m1-front-end.md.

The front end's state block (src/kernel/front.c struct kfront) sits at KFRONT_RAM while the screen runs; the screen's
text is read back from its BG0 map in VRAM (tile n is the character 32 + n, palette bank in bits 12-15). The probe
mailbox (src/kernel/testhooks/front-probe/probe.c) is at IWRAM 0x03007FE0.

Since m6 (docs/design/m6-title-screen.md) the screen opens on the title and START goes on to the files: wait_screen
passes the title unless asked not to, so the checks written before it read the files as they did.
"""
import os

from . import _common as C

import savelayout  # noqa: E402  (tools/ is on sys.path through _common)
import sram_trace as T  # noqa: E402

KFRONT_RAM = 0x0203F000
KFRONT_MAGIC = 0x4E52464B
MAP = 0x0600F800                      # screen block 31
DISPCNT, DISPCNT_BG0 = 0x04000000, 0x0100
BOX = 0x03007FE0
TOKEN = 0x03007FF4
LOCAL_CONTINUE = 0x7FFE
LOCAL_RESUME = 0x7FFD                 # m5 39: the entry that resumes a one-shot suspend
START = 0x0001                        # fusion:s1-west-tube, the demo's start arrival
F_MODE, F_ROOM = 0x03000BDE, 0x0300002D
A_GS = 0x02000010
LEVELS = {0: "files", 1: "actions", 2: "confirm", 3: "hero", 4: "title"}
ACTS = {1: "CONTINUE", 2: "NEW", 3: "ERASE"}
CMD_SAVE, CMD_DEATH, CMD_RESET, CMD_ACCEPT, CMD_HANDOVER, CMD_STATE = 1, 2, 3, 4, 5, 6

S = savelayout.load()


def image(name, probe=False, **opts):
    """A front-end image: both hook units, the screen at power-on, start arrival fusion:s1-west-tube (the demo's)."""
    return C.build_variant(name, units="all", front_end=True, test_hooks="front-probe" if probe else "", **opts)


def state(t):
    """The front end's state block as a dict (None before the screen is up)."""
    m = t.mem(KFRONT_RAM, 0x30)
    if int.from_bytes(m[0:4], "little") != KFRONT_MAGIC:
        return None
    files = []
    for f in range(2):
        b = m[0x20 + 6 * f:0x26 + 6 * f]
        files.append({"flags": b[0], "committed": b[1], "live": b[2], "saves": b[4] | b[5] << 8})
    return {"request": m[4], "level": LEVELS.get(m[5], m[5]), "file": m[6], "cursor": m[7], "confirm": m[8],
            "options": [ACTS.get(a, a) for a in m[10:10 + m[9]]], "note": m[13], "dirstate": m[14], "shown": m[15],
            "frames": int.from_bytes(m[0x18:0x1C], "little"), "entry": int.from_bytes(m[0x1C:0x20], "little"),
            "files": files, "drawn": m[0x2C], "box_on": m[0x2D]}


def screen(t):
    """The screen's 20 text rows (30 columns) and, per row, the columns drawn in the 'selected' colour."""
    raw = t.mem(MAP, 32 * 20 * 2)
    rows, hi = [], []
    for y in range(20):
        line, sel = "", []
        for x in range(30):
            e = raw[(y * 32 + x) * 2] | raw[(y * 32 + x) * 2 + 1] << 8
            line += chr((e & 0x3FF) + 32)
            if e >> 12 == 1 and (e & 0x3FF) != 0:
                sel.append(x)
        rows.append(line.rstrip())
        hi.append(sel)
    return rows, hi


def pass_title(t, maxf=60):
    """m6: on from the title to the files with START. Every key is released first: the screen acts on a key going
    down, and keys held from before it came up never count. True at the files (or when it was not on the title)."""
    st = state(t)
    if not st:
        return False
    if st["level"] != "title":
        return True
    t.keys("none")
    t.run(2)
    t.press("START", 2, 3)
    met, _ = t.until(maxf, KFRONT_RAM + 5, 8, "==", 0)
    t.run(2)
    return bool(met)


def wait_screen(t, maxf=120, title=False):
    """Run until the screen is up (state magic) and one more frame has been drawn, then (unless title) on past the
    title to the files, releasing every key. Returns the frames run, or None."""
    f0 = t.frame()
    met, _ = t.until(maxf, KFRONT_RAM, 32, "==", KFRONT_MAGIC)
    if not met:
        return None
    t.run(2)
    if not title and not pass_title(t):
        return None
    return t.frame() - f0


def key(t, k, hold=2, release=3):
    """One key press as the screen sees it (it samples once a frame and acts on a key going down)."""
    t.press(k, hold, release)


def probe(t, cmd, *args, maxf=120):
    """Run a probe command in the running engine; (done, mailbox bytes)."""
    for i, a in enumerate(args):
        t.write(BOX + 1 + i, 8, a)
    t.write(BOX + 15, 8, 0)
    t.write(BOX, 8, cmd)
    met, _ = t.until(maxf, BOX + 15, 8, "==", cmd | 0x80)
    return met, list(t.mem(BOX, 16))


def directory(t):
    return S.parse_directory(t.sram())[0]


def token(t):
    """(check byte, id, valid) of the pending-entry token."""
    return C.read_token(t)


def catch_entry(t, maxf=30):
    """Run frame by frame until a valid token is pending (the kernel has handed over); its id, or None. Leaves the
    emulator at that frame (the engine takes the token on its first main-loop pass, several frames later)."""
    for _ in range(maxf):
        c, aid, ok = token(t)
        if ok and aid != 0:
            return aid
        t.run(1)
    c, aid, ok = token(t)
    return aid if ok and aid != 0 else None


def frame_class(px):
    """'black' (every pixel #000000), 'white' (every pixel white), or 'lit'; and the first and last non-black row."""
    w, h, rgb = px
    rows = [any(rgb[(y * w) * 3:(y * w + w) * 3]) for y in range(h)]
    if not any(rows):
        return "black", None, None
    if all(b == 0xFF for b in rgb):
        return "white", 0, h - 1
    first = rows.index(True)
    last = h - 1 - rows[::-1].index(True)
    return "lit", first, last


def white_rows_then_black(px):
    """For mGBA's first power-on frame: the number of whole white rows at the top, if every row below is black;
    else None."""
    w, h, rgb = px
    n = 0
    while n < h and all(b == 0xFF for b in rgb[n * w * 3:(n + 1) * w * 3]):
        n += 1
    if any(rgb[n * w * 3:]):
        return None
    return n


def fusion_in_room(t, room=49):
    return t.read(F_MODE, 16) == 1 and t.read(F_ROOM, 8) == room


def tracer(img, out, sub="tmp"):
    return T.Tracer(img, os.path.join(out, sub))
