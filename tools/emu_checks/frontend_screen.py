"""The kernel's screen at power-on: the title, then the files (docs/design/m1-front-end.md, "The screen";
docs/design/m6-title-screen.md).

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
                 be black until the screen appears. The screen opens on the TITLE (m6): the display is BG0 and BG1
                 and the frame is, pixel for pixel, the title art the image carries in region front_art, drawn here
                 from that blob with PRESS START on -- and that blob must be the one tools/title_art.py makes from
                 art/title.json. The kernel must not have stored anything to the chip at power-on (no store traced).
                 START goes on to the FILES: their text (read from the map in VRAM) must say what the directory says,
                 the cursor (selected colour) must be on the right file, the layers are BG0, BG1 and BG2 with BG2
                 alpha-blended over BG1 (12/16 over 5/16), the art's palette is the blob's at 5/16, the backdrop is
                 black and the panels' map frames both files.
                 On the zero chip, more: the title is watched for 80 frames with no key: every frame is the art
                 with PRESS START on or off, it goes off once for 24 frames and comes back; at the files B goes back
                 to the title at full brightness, and START returns.
                 Keys held at power-on (A+B+START+SELECT, as after Aria's soft reset) must not act until released:
                 the screen stays on the title.
                 Then, on the zero chip: past the title, A (file 1), A (NEW): every frame from the press until
                 Samus's tube room is lit must be black (the screen, then black, then the room: nothing else; a
                 frame of the kernel's own after the choice must be black too), the hand-over must carry the start
                 arrival (0x0001), the directory must say "file 1, an adventure, no checkpoint", and Samus must be in
                 play in room 49. PNGs of each screen are kept beside the summary.
frontend-screen-mars  The same on the image built on MARS's base patch (what `make demo-mars` builds); skipped, not
                 failed, without the local MARS patch.
Mutations: FRONTEND_SCREEN_MUTATE=no-title (AOF_KFRONT_TEST_NO_TITLE: the screen opens on the files, as before
m6) fails every power-on; AOF_TEST_MUTATE=k-front-white (the backdrop white) fails the files' backdrop and the frame
after New.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import os
import struct

from . import _common as C
from . import frontend_common as F

import sram_trace as T  # noqa: E402
import title_art as TA  # noqa: E402

FIRST_FRAME_WHITE_ROWS_MAX = 130     # mGBA: the cartridge's first instruction runs at scanline 126-128 of frame 1
DISPCNT_TITLE, DISPCNT_FILES = 0x0300, 0x0700          # BG0+BG1; BG0+BG1+BG2
BLDCNT, BLDALPHA = 0x04000050, 0x04000052
BLEND = (0x0244, 0x050C)             # alpha, BG2 over BG1; EVA 12, EVB 5
DIM = 5                              # the art behind the files: each channel * 5 / 16
PANEL_MAP = 0x0600E800               # screen block 29
PANEL_TILE0, PANEL_BANK = 64, 3
BLINK_OFF = 24                       # frames PRESS START is off in every 64
PALRAM = 0x05000000


def image_art(img):
    """The title-art blob the image carries at the start of region front_art."""
    L = C.layout.load()
    r = next(r for r in L.regions if r["name"] == "front_art")
    with open(img, "rb") as f:
        f.seek(L.offset(r["start"]))
        head = f.read(r["end"] - r["start"])
    size = int.from_bytes(head[0x1C:0x20], "little")
    return head[:size] if 0 < size <= len(head) else head[:0x20]


def frame_bytes(rows):
    return b"".join(bytes(p) for r in rows for p in r)


def palette_at(t, first, n):
    return [t.read(PALRAM + 2 * (first + i), 16) for i in range(n)]


def dimmed(pal, k):
    return [((c & 31) * k >> 4) | ((c >> 5 & 31) * k >> 4) << 5 | ((c >> 10 & 31) * k >> 4) << 10 for c in pal]


def files_facts(t, art):
    """The files, as the screen has drawn them: layers, blend, the art's palette, the backdrop, the panels."""
    a = TA.parse(art)
    pm = t.mem(PANEL_MAP, 32 * 21 * 2)
    pe = lambda x, y: pm[(y * 32 + x) * 2] | pm[(y * 32 + x) * 2 + 1] << 8  # noqa: E731
    corners = [pe(2, 4), pe(28, 7), pe(2, 8), pe(28, 11)]
    want = [PANEL_TILE0 | PANEL_BANK << 12, (PANEL_TILE0 + 8) | PANEL_BANK << 12] * 2
    return {"dispcnt": t.read(F.DISPCNT, 16), "blend": [t.read(BLDCNT, 16), t.read(BLDALPHA, 16)],
            "art_palette_dimmed": palette_at(t, a["first"], a["colours"]) == dimmed(a["palette"], DIM),
            "backdrop": t.read(PALRAM, 16), "panel_corners": ["0x%04X" % c for c in corners],
            "panels_frame_both_files": corners == want, "no_choices_panel": pe(2, 13) == 0}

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


def power_on(t, out, tag, chip, art, held=None):
    """Power on over `chip`; screenshot every frame until the screen is up; judge the title; then (keys not held)
    on to the files. Returns a result dict."""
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
    if final:                                     # the frame that switched the layers on is drawn on the next one
        t.run(2)
        final = t.pixels(os.path.join(out, "title-%s.png" % tag))
    st = F.state(t)
    r["title"] = {"level": st and st["level"], "dispcnt": t.read(F.DISPCNT, 16),
                  "is_the_art": final is not None and final[2] == frame_bytes(TA.render(art, True))}
    r["stores_at_power_on"] = t.save_trace(os.path.join(out, "trace-%s.csv" % tag))
    os.remove(os.path.join(out, "trace-%s.csv" % tag))
    r["chip_unchanged"] = t.sram() == chip
    if held:
        t.run(10)
        st = F.state(t)
        r["level_with_keys_held"] = st["level"] if st else None
        t.keys("none")
        t.run(2)
        return r
    r["past_title"] = F.pass_title(t)
    r["state"] = F.state(t)
    r["rows"], hi = F.screen(t)
    r["selected_columns"] = {y: c for y, c in enumerate(hi) if c}
    r["files"] = files_facts(t, art)
    t.pixels(os.path.join(out, "files-%s.png" % tag))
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
    ti = r["title"]
    if ti["level"] != "title" or ti["dispcnt"] != DISPCNT_TITLE or not ti["is_the_art"]:
        problems.append("%s: the screen did not open on the title art (%r)" % (tag, ti))
    if r["stores_at_power_on"] != 0 or not r["chip_unchanged"]:
        problems.append("%s: the power-on stored to the chip (%d stores)" % (tag, r["stores_at_power_on"]))
    if "files" not in r:
        return
    fi = r["files"]
    if not r.get("past_title") or fi["dispcnt"] != DISPCNT_FILES or fi["blend"] != list(BLEND):
        problems.append("%s: past the title the layers are not the files' (%r)" % (tag, fi))
    if not fi["art_palette_dimmed"] or fi["backdrop"] != 0 or not fi["panels_frame_both_files"] \
            or not fi["no_choices_panel"]:
        problems.append("%s: the files are not drawn over the dimmed art in their panels (%r)" % (tag, fi))


EMPTY_ROWS = {1: "ARIA OF FUSION", 4: "> FILE 1", 5: "EMPTY", 8: "FILE 2", 9: "EMPTY", 19: "A: CHOOSE    B: TITLE"}
SAVED_ROWS = {1: "ARIA OF FUSION", 4: "FILE 1", 5: "SAVED IN THE CASTLE", 6: "SAVES 12", 8: "> FILE 2",
              9: "NOT SAVED YET", 10: "CONTINUE STARTS AGAIN", 19: "A: CHOOSE    B: TITLE"}


def blink_and_back(t, out, art, problems):
    """On the title (zero chip, no key): 80 frames, each the art with PRESS START on or off; then the files, B back
    to the title at full brightness, START on again."""
    on, off = frame_bytes(TA.render(art, True)), frame_bytes(TA.render(art, False))
    seen, odd = [], []
    for i in range(80):
        t.run(1)
        px = t.pixels()[2]
        seen.append("on" if px == on else "off" if px == off else "other")
        if seen[-1] == "off" and "off" not in seen[:-1]:
            t.pixels(os.path.join(out, "title-off.png"))
    runs, prev = [], None
    for c in seen:
        if c != prev:
            runs.append([c, 0])
            prev = c
        runs[-1][1] += 1
    r = {"runs": runs}
    offs = [n for c, n in runs if c == "off"]
    if "other" in seen or len(offs) != 1 or offs[0] != BLINK_OFF or seen[-1] != "on":
        problems.append("the title does not blink PRESS START off for %d frames and back: %r" % (BLINK_OFF, runs))
    a = TA.parse(art)
    F.pass_title(t)
    F.key(t, "B")
    t.run(2)
    st = F.state(t)
    r["after_B"] = {"level": st and st["level"], "dispcnt": t.read(F.DISPCNT, 16),
                    "art_palette_full": palette_at(t, a["first"], a["colours"]) == a["palette"]}
    F.key(t, "START")
    st = F.state(t)
    r["after_START"] = st and st["level"]
    if r["after_B"] != {"level": "title", "dispcnt": DISPCNT_TITLE, "art_palette_full": True} \
            or r["after_START"] != "files":
        problems.append("B at the files and START on the title do not go back and forth: %r" % r)
    return r


def frontend_screen(base=None):
    missing = C.base_missing(base)
    if missing:
        return None, {"skipped": missing}
    out = C.out_dir("frontend-screen" + C.base_suffix(base))
    mut = os.environ.get("FRONTEND_SCREEN_MUTATE", "")
    opts = dict(C.base_opts(base))
    if mut == "no-title":
        opts["defines"] = {"AOF_KFRONT_TEST_NO_TITLE": 1}
    img, info = F.image("front-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), **opts)
    res, problems = {"image_sha1": hashlib.sha1(open(img, "rb").read()).hexdigest(), "boot": info["boot"],
                     "start_arrival": info["start_arrival"], "mutation": mut or None}, []
    if info["boot"] != "front-end" or info["start_arrival"] != "0x0001":
        problems.append("the image is not a front-end image with start arrival 0x0001")
    art = image_art(img)
    made, facts = TA.blob()
    res["art"] = {"bytes": len(art), "sha1": hashlib.sha1(art).hexdigest(), "made": facts}
    if art != made:
        problems.append("the image's title art is not the blob tools/title_art.py makes from art/title.json")
    W = T.writers(info)
    pattern = T.pattern(11)
    chips = [("zero", b"\x00" * 0x8000, EMPTY_ROWS, 0), ("ff", b"\xff" * 0x8000, EMPTY_ROWS, 0),
             ("pattern", pattern, EMPTY_ROWS, 0), ("v1", v1_directory(pattern), EMPTY_ROWS, 0),
             ("saved", saved_directory(b"\x00" * 0x8000), SAVED_ROWS, 1)]
    t = F.tracer(img, out)
    try:
        for tag, chip, want, cursor_file in chips:
            r = power_on(t, out, tag, chip, art)
            res[tag] = r
            judge_power_on(tag, r, problems)
            if "rows" not in r:
                continue
            bad = expect_rows(r["rows"], want)
            if bad:
                problems.append("%s: screen text differs: %r" % (tag, bad))
            st = r["state"] or {}
            if st.get("file") != cursor_file or st.get("level") != "files":
                problems.append("%s: cursor on file %r at level %r" % (tag, st.get("file"), st.get("level")))
            if 2 + 4 * cursor_file not in r["selected_columns"].get(4 + 4 * cursor_file, []):
                problems.append("%s: the cursor is not drawn in the selected colour" % tag)
        # keys held through the power-on (an Aria soft reset with the chord still held) do nothing until released
        r = power_on(t, out, "keys-held", b"\x00" * 0x8000, art, held="A+B+START+SELECT")
        res["keys_held"] = {k: r[k] for k in ("level_with_keys_held", "screen_up")}
        if r.get("level_with_keys_held") != "title":
            problems.append("keys held at power-on acted on the screen (level %r)" % r.get("level_with_keys_held"))
        # the title blinks; B and START go between it and the files
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        t.clear_trace()
        F.wait_screen(t, title=True)
        res["blink"] = blink_and_back(t, out, art, problems)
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
                    # the kernel's own frames: the screen, until the choice blacks it out (DISPCNT 0)
                    launch.append("screen" if t.read(F.DISPCNT, 16) else "lit-after-the-choice")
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
