"""Hand-over checks: the kernel's engine hand-over, the pending-arrival token, and the cold-boot arrival option.

handover-quiesce    Test variants with AOF_TEST_HANDOVER_STOP (the kernel spins after resetting the machine instead of
                    entering the target), one leaving Fusion and one leaving Aria while each plays its boot sound.
                    Right after the hand-over: the screen is all black, sound master, all DMA, all timers, IE and IME
                    are off, palette, VRAM and OAM are zero, the token holds the expected arrival, and the routine's
                    duration in scanlines is recorded (mGBA timing).
handover-f2a        Fusion runs ~2 s of its boot (sound playing), its test hook calls kernel_handover(Aria normal boot).
                    Aria must then reach its title and input unlock exactly as long after the hand-over as vanilla Aria
                    after power-on, and at the same point of Aria's own frame counter its EWRAM, IWRAM, VRAM, palette,
                    OAM and readable I/O registers must equal vanilla Aria's (moved ROM pointers, stack residue and
                    the token word excepted). The token must hold 0x8000 from the hand-over to the end, unchanged.
handover-a2f        The reverse, from an image cold-booted into Aria with --cold-boot-arrival aria:0 (which also checks
                    that option): Aria hands over to Fusion's normal boot; Fusion is compared with vanilla Fusion at the
                    same value of its frame counter. A second run holds L+R through the hand-over: Fusion must never
                    enter its erase-all-saves mode (6). Controls: vanilla Fusion and the no-hook image cold-booted with
                    L+R held do enter mode 6, so the check can see the prompt when it is there.
handover-roundtrip  Both test hooks: Fusion -> Aria -> Fusion -> Aria -> Fusion (four hand-overs, no reset in
                    between), then the final Fusion is compared with vanilla Fusion as in handover-a2f.
Every image here is built with --no-save-layer (2026-11-11): these checks prove the hand-over against vanilla frame
for frame, and the kernel's save layer changes the targets' start-up (what they write to the save chip and how long
it takes). The hand-over with the save layer is covered by save-handover (save_baseline.py).
Only the emulator (mGBA 0.10.5 with its HLE BIOS, through the runner) was used. See
docs/design/m1-crossing-prototype.md for what this does and does not prove for hardware.
"""
import os
import struct
import zlib

from . import _common as C

TRIGGER = 120               # the test hooks' default AOF_TEST_HANDOVER_FRAME
STOP_AT = 0x0203FFF0        # EWRAM slot for the AOF_TEST_HANDOVER_STOP VCOUNT record
TOKEN_WORD = (0x03007FF4, 0x03007FF8)
ARIA, FUSION = 0x8000, 0x0000
CYCLES_PER_LINE, LINES_PER_FRAME = 1232, 228
SYNC_LINE = int(C.layout.load().raw["handover"]["sync_line"])


# ---------------------------------------------------------------- small helpers

def png_pixels(path):
    """RGB pixels of an 8-bit truecolour, non-interlaced PNG (what the runner writes). Returns (w, h, bytes)."""
    with open(path, "rb") as f:
        data = f.read()
    pos, idat, w, h, bpp = 8, b"", 0, 0, 3
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            if depth != 8 or ctype not in (2, 6):
                raise ValueError("unsupported PNG")
            bpp = 3 if ctype == 2 else 4
        elif typ == b"IDAT":
            idat += body
        pos += 12 + n
    raw, out, prev = zlib.decompress(idat), bytearray(), bytearray(w * bpp)
    stride = w * bpp
    for y in range(h):
        ft, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b, c = prev[i], prev[i - bpp] if i >= bpp else 0
            if ft == 1:
                line[i] = (line[i] + a) & 0xFF
            elif ft == 2:
                line[i] = (line[i] + b) & 0xFF
            elif ft == 3:
                line[i] = (line[i] + (a + b) // 2) & 0xFF
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 0xFF
        prev = line
        for x in range(w):
            out += line[x * bpp:x * bpp + 3]
    return w, h, bytes(out)


def screen_colours(path):
    """{(r,g,b): count} of a screenshot."""
    _, _, px = png_pixels(path)
    cols = {}
    for i in range(0, len(px), 3):
        k = px[i:i + 3]
        cols[k] = cols.get(k, 0) + 1
    return {"#%02x%02x%02x" % tuple(k): n for k, n in cols.items()}


class Trace:
    """Per-frame samples through the runner's trace facility (one record per frame per item)."""
    ITEMS = [("tok", 0x03007FF4, 4), ("dispcnt", 0x04000000, 2), ("sndx", 0x04000084, 2), ("dma1", 0x040000C6, 2),
             ("dma2", 0x040000D2, 2), ("fmode", C.F_MODE, 2), ("fctr", C.F_FRAME16, 2), ("actr", C.A_FRAME, 4)]

    def __init__(self, r, path):
        self.r, self.path = r, path
        r.cmd('trace file "%s"' % path)
        for name, addr, n in self.ITEMS:
            r.cmd("trace add %s 0x%08X %d every 1" % (name, addr, n))

    def read(self):
        """{frame: {name: value}}."""
        self.r.cmd("trace flush")
        names = [n for n, _, _ in self.ITEMS]
        with open(self.path, "rb") as f:
            d = f.read()
        out, pos = {}, 0
        while pos + 12 <= len(d):
            fr, tid, _, n = struct.unpack_from("<IHHI", d, pos)
            v = int.from_bytes(d[pos + 12:pos + 12 + n], "little")
            out.setdefault(fr, {})[names[tid]] = v
            pos += 12 + n
        return out


def tok_word(arrival):
    return C.token_check(arrival) | (arrival & 0xFF) << 8 | (arrival >> 8) << 16


def first_frame(tr, pred, start=0):
    for fr in sorted(tr):
        if fr >= start and pred(tr[fr]):
            return fr
    return None


def token_history(tr, start):
    """Distinct token words from frame `start` on, with the first frame of each."""
    hist, last = [], None
    for fr in sorted(tr):
        if fr < start:
            continue
        w = tr[fr]["tok"] & 0xFFFFFF
        if w != last:
            hist.append({"frame": fr, "word": "0x%06X" % w})
            last = w
    return hist


def white_frames(tr, start, end):
    """Frames in [start, end) whose DISPCNT has forced blank set (white on hardware)."""
    return sum(1 for fr in sorted(tr) if start <= fr < end and tr[fr]["dispcnt"] & 0x80)


# ---------------------------------------------------------------- vanilla references

def vanilla_reference(engine, outdir, counter_target=None):
    """Vanilla run of `engine`, no keys. Aria: title and unlock frames, then checkpoint at unlock + 120 frames.
    Fusion: checkpoint at frame 600. Returns facts including the engine frame-counter value at the checkpoint."""
    os.makedirs(outdir, exist_ok=True)
    r = C.Runner(C.rom(engine), aos=(engine == "aria"))
    f = {}
    try:
        tr = Trace(r, os.path.join(outdir, "trace.bin"))
        if engine == "aria":
            f["title_frame"], f["unlock_frame"] = C.until_title_aria(r)
            r.run(120)
            f["counter"] = r.read(C.A_FRAME)
        else:
            r.run(600)
            f["counter"] = r.read(C.F_FRAME16, 16)
            f["mode"] = r.read(C.F_MODE, 16)
        f["checkpoint_frame"] = r.frame()
        f["io"] = C.io_snapshot(r)
        r.checkpoint(outdir, "cp")
        t = tr.read()
        ctr = "actr" if engine == "aria" else "fctr"
        f["first_main_loop_frame"] = first_frame(t, lambda s: s[ctr] >= 1)
        f["forced_blank_frames_at_boot"] = white_frames(t, 0, f["first_main_loop_frame"] or 0)
        f["fail"] = r.fail
    finally:
        f["report"] = r.close().get("result")
    return f


# ---------------------------------------------------------------- one hand-over, observed

def observe_target(r, tr, engine, handover_frame, ref, outdir, tag):
    """After a hand-over into `engine`: run to the reference counter value, checkpoint, and measure.

    handover_frame is the first frame whose end shows the new token: the hand-over ran inside that frame, so the
    target's equivalent of power-on is the frame boundary before it (start = handover_frame - 1). All "after
    hand-over" counts are from that boundary, which makes them directly comparable with vanilla frame numbers
    (vanilla power-on is frame 0)."""
    res = {}
    handover_frame -= 1
    if engine == "aria":
        t, u = C.until_title_aria(r)
        res["title_after_handover"] = None if t is None else t - handover_frame
        res["unlock_after_handover"] = None if u is None else u - handover_frame
        met, fr = r.until(600, C.A_FRAME, 32, ">=", ref["counter"])
    else:
        met, fr = r.until(1200, C.F_FRAME16, 16, ">=", ref["counter"])
        res["mode"] = r.read(C.F_MODE, 16)
    res["counter_reached"], res["checkpoint_frame"] = met, fr
    res["frames_after_handover"] = None if fr is None else fr - handover_frame
    res["cost_vs_vanilla_frames"] = None if fr is None else (fr - handover_frame) - ref["checkpoint_frame"]
    res["io"] = C.io_snapshot(r)
    res["io_differs_from_vanilla"] = {k: ["0x%04X" % ref["io"][k], "0x%04X" % v] for k, v in res["io"].items()
                                      if v != ref["io"][k]}
    c, aid, ok = C.read_token(r)
    res["token_at_checkpoint"] = {"id": "0x%04X" % aid, "valid": ok}
    r.checkpoint(outdir, "cp")
    t = tr.read()
    ctr = "actr" if engine == "aria" else "fctr"
    first = first_frame(t, lambda s: s[ctr] >= 1, handover_frame)
    res["main_loop_after_handover"] = None if first is None else first - handover_frame
    res["forced_blank_frames_after_handover"] = white_frames(t, handover_frame, first or handover_frame)
    return res


def wait_handover(r, arrival, maxf=200):
    """Run until the token check byte for `arrival` appears. Returns the frame or None."""
    met, fr = r.until(maxf, 0x03007FF4, 8, "==", C.token_check(arrival))
    return fr if met else None


def sound_active(io):
    return bool(io["SOUNDCNT_X"] & 0x80) and bool(io["DMA1CNT_H"] & 0x8000) and bool(io["TM0CNT_H"] & 0x80)


# ---------------------------------------------------------------- checks

def handover_quiesce():
    out = C.out_dir("handover-quiesce")
    res, ok = {}, True
    for tag, hook, opts, target in (("from-fusion", "fusion-to-aria", {}, ARIA),
                                    ("from-aria", "aria-to-fusion", {"cold_boot_arrival": "aria:0"}, FUSION)):
        img, _ = C.build_variant("quiesce-" + tag, units="none", test_hooks=hook, save_layer=False,
                                 defines={"AOF_TEST_HANDOVER_STOP": STOP_AT}, **opts)
        d = os.path.join(out, tag)
        os.makedirs(d, exist_ok=True)
        r = C.Runner(img, aos=False)
        f = {}
        try:
            r.run(TRIGGER - 5)
            f["before"] = C.io_snapshot(r)
            f["sound_active_before"] = sound_active(f["before"])
            r.shot(os.path.join(d, "before.png"))
            # The routine never enters the target; give it frames to finish, then a fresh frame for the screenshot.
            hf = wait_handover(r, target, 120)
            f["handover_frame"] = hf
            r.run(2)
            f["after"] = C.io_snapshot(r)
            shot = os.path.join(d, "after.png")
            r.shot(shot)
            f["screen_colours_after"] = screen_colours(shot)
            vram = bytes.fromhex(r.cmd("readbytes 0x06000000 0x18000").get("hex", ""))
            pal = bytes.fromhex(r.cmd("readbytes 0x05000000 0x400").get("hex", ""))
            oam = bytes.fromhex(r.cmd("readbytes 0x07000000 0x400").get("hex", ""))
            top = bytes.fromhex(r.cmd("readbytes 0x03007E00 0x200").get("hex", ""))
            f["nonzero_bytes"] = {"vram": sum(1 for b in vram if b), "palette": sum(1 for b in pal if b),
                                  "oam": sum(1 for b in oam if b),
                                  "iwram_top_outside_token_vector_and_bios_stacks": sum(
                                      1 for i, b in enumerate(top) if b and not (
                                          0x1F4 <= i < 0x1F8 or i >= 0x1FC or 0x1C0 <= i < 0x1E0 or 0xE0 <= i < 0x100))}
            # What the BIOS Halt call pushes: below SP_svc 0x03007FE0 and below SP_sys 0x03007F00.
            f["bios_stack_bytes_nonzero"] = sum(1 for b in top[0x1C0:0x1E0] + top[0xE0:0x100] if b)
            f["lengths_read"] = [len(vram), len(pal), len(oam), len(top)]
            c, aid, valid = C.read_token(r)
            f["token"] = {"id": "0x%04X" % aid, "valid": valid}
            v0, v1, v2 = (r.read(STOP_AT + 2 * i, 16) for i in range(3))
            lines = (v1 - v0) % LINES_PER_FRAME
            f["vcount_entry_reset_sync"] = [v0, v1, v2]
            f["reset_scanlines_mgba"] = lines
            f["reset_ms_mgba"] = round(lines * CYCLES_PER_LINE / 16.777216e3, 2)
            f["sync_wait_scanlines_mgba"] = (v2 - v1) % LINES_PER_FRAME
            f["fail"] = r.fail
        finally:
            f["report"] = r.close().get("result")
        a = f.get("after", {})
        quiet = all(a.get(k) == 0 for k in ("SOUNDCNT_X", "SOUNDCNT_L", "SOUNDCNT_H", "DMA0CNT_H", "DMA1CNT_H",
                                             "DMA2CNT_H", "TM0CNT_H", "TM1CNT_H", "TM2CNT_H", "TM3CNT_H", "IE", "IME",
                                             "DISPCNT", "BLDCNT"))
        f["quiet"] = quiet
        good = (f.get("sound_active_before") and f.get("handover_frame") is not None and quiet
                and f.get("screen_colours_after") == {"#000000": 240 * 160}
                and f.get("lengths_read") == [0x18000, 0x400, 0x400, 0x200]
                and not any(f["nonzero_bytes"].values())
                and f["token"] == {"id": "0x%04X" % target, "valid": True}
                and f.get("vcount_entry_reset_sync", [0, 0, -1])[2] == SYNC_LINE
                and f.get("report") in ("ok", "hang"))
        f["pass"] = bool(good)
        ok = ok and good
        res[tag] = f
    return ok, res


def handover_f2a():
    out = C.out_dir("handover-f2a")
    ref = vanilla_reference("aria", os.path.join(out, "vanilla"))
    img, _ = C.build_variant("f2a", units="none", test_hooks="fusion-to-aria", save_layer=False)
    d = os.path.join(out, "handover")
    os.makedirs(d, exist_ok=True)
    r = C.Runner(img, aos=False)
    res = {"vanilla": ref}
    try:
        tr = Trace(r, os.path.join(d, "trace.bin"))
        r.until(400, C.F_FRAME16, 16, ">=", TRIGGER - 2)
        res["before"] = C.io_snapshot(r)
        res["sound_active_before"] = sound_active(res["before"])
        r.shot(os.path.join(d, "before.png"))
        hf = wait_handover(r, ARIA)
        res["handover_frame"] = hf
        if hf is not None:
            r.shot(os.path.join(d, "handover-frame.png"))
            res["target"] = observe_target(r, tr, "aria", hf, ref, d, "handover")
            res["token_history"] = token_history(tr.read(), hf)
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    L = C.layout.load()
    res["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "vanilla"), d, "cp", L.aria_delta,
                                               ignore=[C.STACK_RESIDUE, TOKEN_WORD])
    t = res.get("target", {})
    ok = (res["sound_active_before"] and res.get("handover_frame") is not None and not res["fail"]
          and t.get("title_after_handover") == ref["title_frame"]
          and t.get("unlock_after_handover") == ref["unlock_frame"]
          and t.get("counter_reached") and t.get("cost_vs_vanilla_frames") == 0
          and not t.get("io_differs_from_vanilla")
          and t.get("token_at_checkpoint") == {"id": "0x8000", "valid": True}
          and res.get("token_history") == [{"frame": res["handover_frame"], "word": "0x%06X" % tok_word(ARIA)}]
          and C.diff_clean(res["diff_vs_vanilla"]))
    return ok, res


def fusion_lr_mode_seen(rom, outdir, hold_from, hold_to, frames, cold_keys=False):
    """Run `rom` holding L+R over [hold_from, hold_to) (frame numbers; cold_keys: from power-on). Returns the set of
    gMainGameMode values seen at frame ends and the trace."""
    os.makedirs(outdir, exist_ok=True)
    r = C.Runner(rom, aos=False)
    try:
        tr = Trace(r, os.path.join(outdir, "trace.bin"))
        if cold_keys:
            r.keys("L+R")
            r.run(hold_to)
            r.keys("0x0")
            r.run(frames - hold_to)
        else:
            r.run(hold_from)
            r.keys("L+R")
            r.run(hold_to - hold_from)
            r.keys("0x0")
            r.run(frames - hold_to)
        t = tr.read()
        fail = r.fail
    finally:
        rep = r.close().get("result")
    return sorted({s["fmode"] for s in t.values()}), t, fail, rep


def handover_a2f():
    out = C.out_dir("handover-a2f")
    ref = vanilla_reference("fusion", os.path.join(out, "vanilla"))
    img, _ = C.build_variant("a2f", units="none", test_hooks="aria-to-fusion", cold_boot_arrival="aria:0",
                             save_layer=False)
    d = os.path.join(out, "handover")
    os.makedirs(d, exist_ok=True)
    r = C.Runner(img, aos=False)
    res = {"vanilla": ref}
    try:
        tr = Trace(r, os.path.join(d, "trace.bin"))
        r.run(1)
        c, aid, valid = C.read_token(r)
        res["cold_boot_token"] = {"id": "0x%04X" % aid, "valid": valid, "aria_game_state": r.read(C.A_GS, 8)}
        r.until(400, C.A_FRAME, 32, ">=", TRIGGER - 2)
        res["before"] = C.io_snapshot(r)
        res["sound_active_before"] = sound_active(res["before"])
        r.shot(os.path.join(d, "before.png"))
        hf = wait_handover(r, FUSION)
        res["handover_frame"] = hf
        if hf is not None:
            res["target"] = observe_target(r, tr, "fusion", hf, ref, d, "handover")
            res["token_history"] = token_history(tr.read(), hf)
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    res["diff_vs_vanilla"] = C.diff_checkpoint(os.path.join(out, "vanilla"), d, "cp", 0,
                                               ignore=[C.STACK_RESIDUE, TOKEN_WORD])
    # L+R held through the hand-over, and the two controls.
    hf = res.get("handover_frame") or 0
    lr = {}
    _, t, fail, rep = fusion_lr_mode_seen(img, os.path.join(out, "lr-handover"), hf - 10, hf + 40, hf + 200)
    # Only frames once Fusion's main loop runs: before that, 0x03000BDE is still Aria's RAM (Fusion's start-up clears
    # IWRAM and sets the game mode at its end, and the erase prompt would stay in mode 6 while it is shown).
    lr["handover_modes"] = sorted({s["fmode"] for fr, s in t.items() if fr >= hf and s["fctr"] >= 1})
    lr["handover_fail"] = fail
    lr["handover_reached_main_loop"] = any(s["fctr"] >= 1 and fr > hf for fr, s in t.items())
    base, _ = C.build_variant("base-nosave", units="none", save_layer=False)
    lr["vanilla_cold_modes"] = fusion_lr_mode_seen(C.rom("fusion"), os.path.join(out, "lr-vanilla"), 0, 60, 120,
                                                   cold_keys=True)[0]
    lr["base_cold_modes"] = fusion_lr_mode_seen(base, os.path.join(out, "lr-base"), 0, 60, 120, cold_keys=True)[0]
    res["lr"] = lr
    t = res.get("target", {})
    ok = (res["cold_boot_token"] == {"id": "0x8000", "valid": True, "aria_game_state": 0}
          and res["sound_active_before"] and res.get("handover_frame") is not None and not res["fail"]
          and t.get("counter_reached") and t.get("mode") == ref["mode"]
          and t.get("cost_vs_vanilla_frames") == 0 and not t.get("io_differs_from_vanilla")
          and t.get("token_at_checkpoint") == {"id": "0x0000", "valid": True}
          and res.get("token_history") == [{"frame": res["handover_frame"], "word": "0x%06X" % tok_word(FUSION)}]
          and C.diff_clean(res["diff_vs_vanilla"])
          and C.F_ERASE_SRAM not in lr["handover_modes"] and lr["handover_reached_main_loop"]
          and not lr["handover_fail"]
          and C.F_ERASE_SRAM in lr["vanilla_cold_modes"] and C.F_ERASE_SRAM in lr["base_cold_modes"])
    return ok, res


# Fusion's PCM mixing state (mf include/structs/audio.h, gMusicInfo at 0x030019D0): the frame counter at +0x10/+0x11
# and the mixing buffers at the end of musicRawData and in soundRawData. Their contents at a given frame depend on the
# exact cycle at which the engine started relative to the frame (its first VBlank interrupt races its first main-loop
# pass), not on anything left by the other engine: the samples are the same, shifted by one mixing step.
# Since 2026-11-28 (the bug desk; m1-crossing-prototype.md 11) the hand-over empties both sound FIFOs' latches, which
# moves the FIFO B DMA interrupts that drive Fusion's mixer: a crossing then lands one mixing step behind vanilla
# (the counter 0x1F against 0x20) and the step's sums in musicRawData differ too. Its first 0xB00 bytes are the mixer's
# two work halves of 0x580 (176 samples a step); the difference measured starts exactly at the second half
# (0x03001F74). Both halves are tolerated, the 0x100 bytes after them are not; and of each of the 11 sound channels
# (gMusicInfo.soundChannels, 0x34 bytes each from 0x030031F4) only +0x18, its playback position, which a step behind
# holds one step's advance less (measured: 0x08AFB480 against vanilla's 0x08ADD140 on channel 0).
FUSION_SOUND_PHASE = ([(0x030019E0, 0x030019E4), (0x030019F4, 0x030024F4), (0x030025F4, 0x03003178)]
                      + [(0x030031F4 + 0x34 * i + 0x18, 0x030031F4 + 0x34 * i + 0x1C) for i in range(11)])
# Fusion's sound code as copied to IWRAM (mf linker.ld: gSoundCodeAPointer 0x03003654 to gTrack0Variables
# 0x03003E10). Its mixing runs from the FIFO B DMA interrupt, so where an interrupt meets it decides which of its
# addresses are left on the stack below the live frames.
FUSION_SOUND_CODE = (0x03003654, 0x03003E10)


def sound_code_residue(dir_a, dir_b, name="cp"):
    """Stack words (C.STACK_RESIDUE) that differ between two checkpoints only by which address in Fusion's IWRAM
    sound code each holds: the residue of the mixing interrupt landing on another instruction. As ignore ranges."""
    with open(os.path.join(dir_a, "%s-iwram.bin" % name), "rb") as f:
        A = f.read()
    with open(os.path.join(dir_b, "%s-iwram.bin" % name), "rb") as f:
        B = f.read()
    lo, hi = FUSION_SOUND_CODE
    out = []
    for a in range(C.STACK_RESIDUE[0], C.STACK_RESIDUE[1], 4):
        x = struct.unpack_from("<I", A, a - 0x03000000)[0]
        y = struct.unpack_from("<I", B, a - 0x03000000)[0]
        if x != y and lo <= x < hi and lo <= y < hi:
            out.append((a, a + 4))
    return out
# Two Aria IWRAM words that likewise differ between an Aria started by power-on and one started by a crossing, at the
# same value of its frame counter (as its timer-0 count does), and are identical across repeated crossings. Not
# identified: no literal in Aria's code points at them (it reaches them through a base pointer).
ARIA_START_PHASE = [(0x03004524, 0x0300452C)]


def engine_checkpoint(r, engine, counter, outdir):
    """Run the current engine to its own frame-counter value `counter` and checkpoint 'cp' in outdir."""
    os.makedirs(outdir, exist_ok=True)
    if engine == "fusion":
        met, fr = r.until(600, C.F_FRAME16, 16, ">=", counter)
    else:
        met, fr = r.until(600, C.A_FRAME, 32, ">=", counter)
    io = C.io_snapshot(r)
    r.checkpoint(outdir, "cp")
    return {"counter_reached": met, "frame": fr, "io": io}


def handover_roundtrip():
    out = C.out_dir("handover-roundtrip")
    count = TRIGGER - 10      # each test hook hands over again at its engine's frame counter 120
    L = C.layout.load()
    rt, _ = C.build_variant("roundtrip", units="none", test_hooks="fusion-to-aria,aria-to-fusion",
                            save_layer=False)
    chain = (("aria", ARIA), ("fusion", FUSION), ("aria", ARIA), ("fusion", FUSION))
    res = {"handovers": [], "checkpoints": {}}
    r = C.Runner(rt, aos=False)
    try:
        tr = Trace(r, os.path.join(out, "trace.bin"))
        for i, (eng, target) in enumerate(chain, 1):
            hf = wait_handover(r, target, 600)
            res["handovers"].append({"to": "0x%04X" % target, "frame": hf})
            if hf is None:
                break
            r.shot(os.path.join(out, "after-%d.png" % i))
            res["checkpoints"]["%d-%s" % (i, eng)] = engine_checkpoint(r, eng, count, os.path.join(out, "c%d" % i))
        if res["handovers"][0]["frame"] is not None:
            res["token_history"] = token_history(tr.read(), res["handovers"][0]["frame"])
        res["fail"] = r.fail
    finally:
        res["report"] = r.close().get("result")
    for eng in ("fusion", "aria"):
        r = C.Runner(C.rom(eng), aos=(eng == "aria"))
        try:
            res["vanilla_" + eng] = engine_checkpoint(r, eng, count, os.path.join(out, "vanilla-" + eng))
        finally:
            r.close()
    hs = res["handovers"]
    res["frames_between_handovers"] = [b["frame"] - a["frame"] for a, b in zip(hs, hs[1:])
                                       if a["frame"] is not None and b["frame"] is not None]
    cp = lambda n: os.path.join(out, n)  # noqa: E731
    # 1. Repeatability: the second crossing into each engine is byte-identical to the first one that came from an
    #    engine which was itself entered by a crossing (into Fusion: #2 and #4; into Aria: #1 and #3).
    res["diff_fusion_4_vs_2"] = C.diff_checkpoint(cp("c2"), cp("c4"), "cp", 0)
    res["diff_aria_3_vs_1"] = C.diff_checkpoint(cp("c1"), cp("c3"), "cp", 0)
    # 2. Against vanilla at the same engine frame-counter value: only the token, stack residue and (Fusion) the
    #    sound-mixing phase may differ (FUSION_SOUND_PHASE, counted in "ignored").
    res["diff_fusion_4_vs_vanilla"] = C.diff_checkpoint(cp("vanilla-fusion"), cp("c4"), "cp", 0,
                                                        ignore=[C.STACK_RESIDUE, TOKEN_WORD] + FUSION_SOUND_PHASE)
    res["diff_aria_3_vs_vanilla"] = C.diff_checkpoint(cp("vanilla-aria"), cp("c3"), "cp", L.aria_delta,
                                                      ignore=[C.STACK_RESIDUE, TOKEN_WORD] + ARIA_START_PHASE)
    c = res["checkpoints"]
    ok = (len(hs) == 4 and all(h["frame"] is not None for h in hs) and not res["fail"] and len(c) == 4
          and all(v["counter_reached"] for v in c.values())
          and res.get("token_history") == [{"frame": h["frame"], "word": "0x%06X" % tok_word(int(h["to"], 16))}
                                          for h in hs]
          and C.diff_clean(res["diff_fusion_4_vs_2"]) and C.diff_clean(res["diff_aria_3_vs_1"])
          and c["4-fusion"]["io"] == c["2-fusion"]["io"] and c["3-aria"]["io"] == c["1-aria"]["io"]
          and C.diff_clean(res["diff_fusion_4_vs_vanilla"]) and C.diff_clean(res["diff_aria_3_vs_vanilla"])
          and c["4-fusion"]["io"] == res["vanilla_fusion"]["io"]
          and c["3-aria"]["io"] == res["vanilla_aria"]["io"])
    return ok, res


CHECKS = {"handover-quiesce": handover_quiesce, "handover-f2a": handover_f2a, "handover-a2f": handover_a2f,
          "handover-roundtrip": handover_roundtrip}
