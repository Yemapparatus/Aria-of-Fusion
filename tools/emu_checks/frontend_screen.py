"""The kernel's new/continue screen at power-on (docs/design/m1-front-end.md, "The screen").

frontend-screen  One tracer session on the front-end image without test hooks (exactly what `make demo` builds:
                 both hook units, no cold-boot arrival, start arrival fusion:s1-west-tube). Power-on over five chips,
                 each loaded before a power cycle:
                   zero       all 0x00 (a blank cartridge)            -> two EMPTY files
                   ff         all 0xFF (a blank flash/FRAM)           -> two EMPTY files
                   pattern    a pattern without 0x00 or 0xFF (foreign data)  -> two EMPTY files
                   v1         a directory written by yesterday's images (format 1, active file 1, live flags set)
                              over a pattern -> two EMPTY files (a version-1 record is not valid any more)
                   saved      a format-2 directory made here: file 1 checkpoint in the castle, 12 saves; file 2 an
                              adventure never saved, active -> the cursor starts on FILE 2
                 For each: every frame from power-on until the screen is up is screenshotted; frame 1 may hold whole
                 white rows at the top only (mGBA's power-on forced blank before the cartridge's first instruction,
                 which on this emulator starts at scanline 126-128), every row below it and every later frame must
                 be black until the screen appears, and from then on the frame must not change. The screen's text
                 (read from its map in VRAM) must say what the directory says, the display must be BG0 only, the
                 cursor (yellow) must be on the right file, and the kernel must not have stored anything to the
                 chip at power-on (no store traced). Keys held at power-on (A+B+START+SELECT, as after Aria's soft
                 reset) must not act until released.
                 Then, on the zero chip: A (file 1), A (NEW): every frame from the press until Samus's tube room is
                 lit must be black (the screen, then black, then the room: nothing else), the hand-over must carry
                 the start arrival (0x0001), the directory must say "file 1, an adventure, no checkpoint", and
                 Samus must be in play in room 49. PNGs of each screen are kept beside the summary.
frontend-screen-mars  The same on the image built on MARS's base patch (what `make demo-mars` builds); skipped, not
                 failed, without the local MARS patch.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import os
import struct

from . import _common as C
from . import frontend_common as F

import sram_trace as T  # noqa: E402

FIRST_FRAME_WHITE_ROWS_MAX = 130     # mGBA: the cartridge's first instruction runs at scanline 126-128 of frame 1
# The screen's colours as BGR555 (docs/design/m1-front-end.md): backdrop black; text white, yellow (selected), grey.
SCREEN_COLOURS = {"black": 0x0000, "white": 0x7FFF, "yellow": 0x03FF, "grey": 0x4A52}
MAX_INK = 0.25                       # at most a quarter of the pixels are text


def rgb888(c):
    f = lambda v: (v << 3) | (v >> 2)  # noqa: E731 (mGBA's 5-to-8-bit expansion)
    return f(c & 31), f((c >> 5) & 31), f((c >> 10) & 31)


def colour_census(px):
    """{colour name or 'other': pixel count} of a frame."""
    w, h, rgb = px
    names = {rgb888(v): k for k, v in SCREEN_COLOURS.items()}
    out = {}
    for i in range(0, len(rgb), 3):
        k = names.get(tuple(rgb[i:i + 3]), "other")
        out[k] = out.get(k, 0) + 1
    return out


def v1_directory(chip):
    """A version-1 record as yesterday's images wrote it (docs/design/m1-shared-save.md section 3): active file 1,
    both live flags of file 1 set."""
    S = F.S
    body = struct.pack("<IHHIBBHBB10sI", S.dir_magic, 1, 32, 9, 1, 2, 0, 0, 3, bytes(10), 0)
    s = (sum(struct.unpack_from("<7I", body)) ^ 0x5AA5C33C) & 0xFFFFFFFF
    rec = body[:-4] + struct.pack("<I", s)
    c = bytearray(chip)
    c[S.dir_primary:S.dir_primary + 32] = rec
    c[S.dir_backup:S.dir_backup + 32] = rec
    return bytes(c)


def saved_directory(chip):
    S = F.S
    rec = S.pack_directory(40, active=1, live=(0, 0), flags=(7, 1), committed=(3, 0), saves=(12, 0))
    c = bytearray(chip)
    c[S.dir_primary:S.dir_primary + 32] = rec
    c[S.dir_backup:S.dir_backup + 32] = rec
    return bytes(c)


def expect_rows(rows, want):
    """want: {row: text}. Returns the rows that differ."""
    return {y: {"want": w, "got": rows[y].strip()} for y, w in want.items() if rows[y].strip() != w}


def power_on(t, out, tag, chip, held=None):
    """Power on over `chip`; screenshot every frame until the screen is up. Returns a result dict."""
    r = {"frames": []}
    t.sram_load(chip)
    if held:
        t.keys(held)
    t.cmd("reset")
    t.clear_trace()
    final = None
    for i in range(1, 16):
        t.run(1)
        px = t.pixels()
        cls, first, last = F.frame_class(px)
        rec = {"frame": i, "class": cls, "first_lit_row": first, "last_lit_row": last}
        if i == 1 and cls == "lit":
            rec["white_rows_at_top"] = F.white_rows_then_black(px)
        r["frames"].append(rec)
        if t.read(F.KFRONT_RAM + 0x0F, 8):       # shown
            final = px
            t.pixels(os.path.join(out, "power-on-%s.png" % tag))
            r["shown_at_frame"] = i
            break
    r["screen_up"] = final is not None
    if final:
        t.run(10)
        later = t.pixels()
        r["stable"] = later == final
        r["colours"] = colour_census(final)
    r["state"] = F.state(t)
    r["rows"], hi = F.screen(t)
    r["selected_columns"] = {y: c for y, c in enumerate(hi) if c}
    r["dispcnt"] = t.read(F.DISPCNT, 16)
    r["stores_at_power_on"] = t.save_trace(os.path.join(out, "trace-%s.csv" % tag))
    os.remove(os.path.join(out, "trace-%s.csv" % tag))
    r["chip_unchanged"] = t.sram() == chip
    if held:
        r["level_with_keys_held"] = r["state"]["level"] if r["state"] else None
        t.keys("none")
        t.run(2)
    return r


def judge_power_on(tag, r, problems):
    fr = r["frames"]
    if not r["screen_up"]:
        problems.append("%s: the screen did not come up within 15 frames" % tag)
        return
    for rec in fr[:-1]:
        if rec["frame"] == 1 and rec["class"] == "lit":
            n = rec.get("white_rows_at_top")
            if n is None or n > FIRST_FRAME_WHITE_ROWS_MAX:
                problems.append("%s: frame 1 is not white rows at the top over black (%r)" % (tag, rec))
        elif rec["class"] != "black":
            problems.append("%s: frame %d before the screen is %s" % (tag, rec["frame"], rec["class"]))
    if not r.get("stable"):
        problems.append("%s: the screen changed with no key pressed" % tag)
    cc = r.get("colours", {})
    total = sum(cc.values()) or 1
    if cc.get("other") or cc.get("black", 0) < total * (1 - MAX_INK):
        problems.append("%s: the screen is not black with text in its own colours: %r" % (tag, cc))
    if r["dispcnt"] != F.DISPCNT_BG0:
        problems.append("%s: DISPCNT 0x%04X, expected BG0 only" % (tag, r["dispcnt"]))
    if r["stores_at_power_on"] != 0 or not r["chip_unchanged"]:
        problems.append("%s: the power-on stored to the chip (%d stores)" % (tag, r["stores_at_power_on"]))


EMPTY_ROWS = {1: "ARIA OF FUSION", 4: "> FILE 1", 5: "EMPTY", 8: "FILE 2", 9: "EMPTY", 19: "A: CHOOSE"}
SAVED_ROWS = {1: "ARIA OF FUSION", 4: "FILE 1", 5: "SAVED IN THE CASTLE", 6: "SAVES 12", 8: "> FILE 2",
              9: "NOT SAVED YET", 10: "CONTINUE STARTS AGAIN", 19: "A: CHOOSE"}


def frontend_screen(base=None):
    missing = C.base_missing(base)
    if missing:
        return None, {"skipped": missing}
    out = C.out_dir("frontend-screen" + C.base_suffix(base))
    img, info = F.image("front-demo" + C.base_suffix(base), **C.base_opts(base))
    res, problems = {"image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "boot": info["boot"],
                     "start_arrival": info["start_arrival"]}, []
    if info["boot"] != "front-end" or info["start_arrival"] != "0x0001":
        problems.append("the image is not a front-end image with start arrival 0x0001")
    W = T.writers(info)
    pattern = T.pattern(11)
    chips = [("zero", b"\x00" * 0x8000, EMPTY_ROWS, 0), ("ff", b"\xff" * 0x8000, EMPTY_ROWS, 0),
             ("pattern", pattern, EMPTY_ROWS, 0), ("v1", v1_directory(pattern), EMPTY_ROWS, 0),
             ("saved", saved_directory(b"\x00" * 0x8000), SAVED_ROWS, 1)]
    t = F.tracer(img, out)
    try:
        for tag, chip, want, cursor_file in chips:
            r = power_on(t, out, tag, chip)
            res[tag] = r
            judge_power_on(tag, r, problems)
            bad = expect_rows(r["rows"], want)
            if bad:
                problems.append("%s: screen text differs: %r" % (tag, bad))
            st = r["state"] or {}
            if st.get("file") != cursor_file or st.get("level") != "files":
                problems.append("%s: cursor on file %r at level %r" % (tag, st.get("file"), st.get("level")))
            if 2 + 4 * cursor_file not in r["selected_columns"].get(4 + 4 * cursor_file, []):
                problems.append("%s: the cursor is not drawn in the selected colour" % tag)
        # keys held through the power-on (an Aria soft reset with the chord still held) do nothing until released
        r = power_on(t, out, "keys-held", b"\x00" * 0x8000, held="A+B+START+SELECT")
        res["keys_held"] = {k: r[k] for k in ("level_with_keys_held", "screen_up")}
        if r.get("level_with_keys_held") != "files":
            problems.append("keys held at power-on acted on the screen")
        # New on file 1, from the zero chip: black only from the press to the tube room
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t)
        F.key(t, "A")
        st = F.state(t)
        res["file_1_options"] = st["options"]
        if st["options"] != ["NEW"] or st["level"] != "actions":
            problems.append("an empty file offers %r" % st["options"])
        t.pixels(os.path.join(out, "file-1-actions.png"))
        t.keys("A")
        launch, entry, lit_room = [], None, None
        for i in range(120):
            t.run(1)
            if i == 2:
                t.keys("none")
            px = t.pixels()
            cls = F.frame_class(px)[0]
            if entry is None:
                c, aid, ok = F.token(t)
                if ok and aid:
                    entry = aid
            if cls != "black" and i > 0:
                if t.read(F.KFRONT_RAM, 32) == F.KFRONT_MAGIC:
                    launch.append("screen")
                    continue
                lit_room = {"frame": i, "fusion_mode": t.read(F.F_MODE, 16), "room": t.read(F.F_ROOM, 8)}
                t.pixels(os.path.join(out, "new-first-lit.png"))
                break
            launch.append(cls)
        res["launch"] = {"frames": launch, "entry": None if entry is None else "0x%04X" % entry,
                         "first_lit": lit_room}
        if any(c not in ("black", "screen") for c in launch):
            problems.append("a frame between New and the tube room was neither black nor the screen")
        if "screen" in launch and "black" in launch and launch.index("black") < max(
                i for i, c in enumerate(launch) if c == "screen"):
            problems.append("the screen came back after going black")
        if entry != F.START:
            problems.append("New handed over to %r, expected the start arrival 0x0001" % entry)
        if not lit_room or lit_room["fusion_mode"] != 1 or lit_room["room"] != 49:
            problems.append("the first lit frame after New is not Samus's tube room: %r" % lit_room)
        t.run(60)
        d = F.directory(t)
        res["directory_after_new"] = d
        if not (d and d["active"] == 0 and d["flags"][0] == 1 and d["committed"] == [0, 0] and d["live"] == [0, 0]
                and d["saves"][0] == 0):
            problems.append("the directory after New is %r" % d)
        trace = os.path.join(out, "trace-new.csv")
        t.save_trace(trace)
        reads = t.reads()
        events = T.read_trace(trace)
        own = T.classify(events, W, F.S, reads=reads)
        res["ownership_new"] = {k: own[k] for k in ("stores", "violations", "by_writer", "ok")}
        if not own["ok"]:
            problems.append("ownership after New: %r" % own["first_violations"][:3])
    finally:
        t.close()
    res["problems"] = problems
    return not problems, res


CHECKS = {"frontend-screen": frontend_screen, "frontend-screen-mars": lambda: frontend_screen("mars")}
