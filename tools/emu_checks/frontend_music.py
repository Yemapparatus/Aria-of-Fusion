"""The title's music: a 50% roll between each game's own title theme, played by that game's own sound driver from
the kernel's screen (the lead, 2026-11-15: "Let's add sound, are you able to roll a 50% chance for each game's main
menu theme to play?"; docs/design/m6-title-screen.md section 6).

Nobody listens here: the tracer has no audio output. Everything is read from the drivers' own RAM and the sound
hardware's registers.

frontend-music       The front-end image (`make demo`'s kind: no hero units needed, the screen is the kernel's).
frontend-music-mars-demo  The same on the MARS demo base (`make demo-mars`); skipped without MARS.
  R  The roll. Power-on over chips whose directory write counter is 0 (a blank chip), 3, 5, 6 and 7: the screen's
     state says which counter it read, the value it rolled and the theme, and each must be what this check's own
     model of the arithmetic gives (src/kernel/front.c theme_roll; the frame counters a game leaves are 0 at mGBA's
     power-on). Both themes must come up, and the model must give Aria for 49-51% of the counters 0-65535.
  F  Fusion's theme, on the chip whose counter rolls Fusion: from the frame MUSIC_TITLE's header is in a track group,
     every one of FRAMES frames of that group's sequencer (its TrackData's first 0x10 bytes and every track's 0x50
     bytes of variables) must be byte for byte what Fusion's own title screen has on the same frame after its own
     PlayMusic -- measured on a selector image of the same base, the intro skipped with START. And the driver
     plays: the master enable and the FIFO DMA on, the PCM buffer not silent and moving, and the DMA 2 interrupt's
     transfer count running through 0-87 (the kernel's handler calls Fusion's Dma2IntrCode).
  A  Aria's theme, on the chip whose counter rolls Aria: the same against Aria's own title (song 27 in music player
     0: its 0x40-byte info and its seven 0x50-byte tracks), the selector image booted into Aria with SELECT held.
     And the driver plays (master enable, DMA, PCM as above).
  K  It keeps playing past the title (START, then 30 frames on the files: the same header, still playing) and stops
     at the choice: Continue on a file with a castle checkpoint (the directory of frontend-screen's "saved" chip)
     copies the checkpoint's slots before the hand-over, which takes more than a frame. The choice turns the display
     off at once and stops the sound at the next VBlank, before any save work (src/kernel/front.c go_black, which
     says why it waits); so on the first dark frame the music may still play, and on every later one before the
     hand-over -- the save work's -- the sound master enable, both sound DMAs and IME must be off.
  L  (2026-11-16, the lead: "Music doesn't loop on title screen") Aria's theme, on its chip: 60 frames in, every
     track of player 0 is ended as its FINE ends it (song 27 has no GOTO back: read; Fusion's title song loops by
     its own GOTO): the player falls silent, and within 12 frames song 27 plays again from its start.
Mutations: FRONTEND_MUSIC_MUTATE=no-music (AOF_KFRONT_TEST_NO_MUSIC) fails F, A and K; fusion-always
(AOF_KFRONT_TEST_THEME=1) fails R and A; no-stop (AOF_KFRONT_TEST_NO_SOUND_STOP) fails K; no-loop
(AOF_KFRONT_TEST_NO_LOOP) fails L.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py). Nothing here was heard.
"""
import hashlib
import json
import os

from . import _common as C
from . import frontend_common as F

import sram_trace as T  # noqa: E402

FRAMES = 240
SEQS = (0, 3, 5, 6, 7)
K_THEME, K_PLAYING, K_ROLL, K_SEQ = F.KFRONT_RAM + 0x2E, F.KFRONT_RAM + 0x2F, F.KFRONT_RAM + 0x30, F.KFRONT_RAM + 0x34
THEMES = {1: "fusion", 2: "aria"}
# Fusion (mf linker.ld, include/structs/audio.h, src/data/audio.c)
F_MUSIC = 0x030019D0
F_TRACK_ROM, F_ENTRIES, F_TITLE = 0x080A8CDC, 0x080A8D3C, 0x4A
F_PCM, F_PCM_LEN = F_MUSIC + 0x24 + 768 * 4, 2 * 88 * 16
# Aria (cvaos linker.ld, sound tables; m4a SoundInfo)
A_MPLAY_TABLE, A_SONGS, A_TITLE = 0x0827CCD8, 0x0827CD38, 27
A_PCM, A_PCM_LEN = 0x030054F0 + 0x350, 2 * 1584
SOUNDCNT_X, DMA1CNT_H, DMA2CNT_H, IME = 0x04000084, 0x040000C6, 0x040000D2, 0x04000208


def model_roll(seq, aria_frame=0, fusion_frame=0):
    """src/kernel/front.c theme_roll, in Python: (value, theme)."""
    m = 0xFFFFFFFF
    x = (seq * 0x9E3779B1) & m
    x ^= aria_frame
    x ^= (fusion_frame & 0xFFFF) << 8
    x ^= x >> 15
    x = (x * 0x2C1B3C6D) & m
    x ^= x >> 12
    x = (x * 0x297A2D39) & m
    x ^= x >> 15
    return x, (2 if x >> 31 else 1)


def chip_with_seq(seq):
    chip = bytearray(b"\x00" * T.SRAM_SIZE)
    if seq:
        rec = F.S.pack_directory(seq)
        chip[F.S.dir_primary:F.S.dir_primary + 32] = rec
        chip[F.S.dir_backup:F.S.dir_backup + 32] = rec
    return bytes(chip)


def song_state(t, L, game):
    """(the sequencer's bytes, where) once the theme's header is in its player, else (None, None)."""
    if game == "fusion":
        want = t.read(F_ENTRIES + 8 * F_TITLE)
        for g in range(8):
            trk = t.read(F_TRACK_ROM + 12 * g)
            if t.read(trk + 0x10) == want and t.read(trk, 8) & 2:
                return bytes(t.mem(trk, 0x10)) + bytes(t.mem(t.read(trk + 0x18), 0x50 * t.read(trk + 1, 8))), g
        return None, None
    tab = L.to_combined("aria", A_MPLAY_TABLE)
    info, trk, n = t.read(tab), t.read(tab + 4), t.read(tab + 8, 8)
    if t.read(info) != t.read(L.to_combined("aria", A_SONGS) + 8 * A_TITLE) or not t.read(info + 4) & 0xFFFF:
        return None, None
    return bytes(t.mem(info, 0x40)) + bytes(t.mem(trk, 0x50 * n)), 0


def driver(t, game):
    pcm = bytes(t.mem(F_PCM, F_PCM_LEN) if game == "fusion" else t.mem(A_PCM, A_PCM_LEN))
    r = {"soundcnt_x": t.read(SOUNDCNT_X, 16), "dma1": t.read(DMA1CNT_H, 16),
         "pcm": hashlib.sha1(pcm).hexdigest()[:12], "pcm_loud": sum(1 for b in pcm if b not in (0, 0x80))}
    if game == "fusion":
        r["dma_count"] = t.read(F_MUSIC + 0x10, 8)
    return r


def record(img, out, tag, game, chip, keys=None, skip=False, maxf=3000):
    """Power on; frame by frame until the theme's header is in its player; then FRAMES frames of its sequencer, and
    a look at the driver every 3 frames (not 8: Fusion's PCM buffer is 8 frames long, and every 8th frame would find
    its DMA at the same place)."""
    L = C.layout.load()
    t = T.Tracer(img, os.path.join(out, "tmp-" + tag), timeout=58)
    res = {"start": None, "rows": [], "driver": []}
    try:
        t.sram_load(chip)
        if keys:
            t.keys(keys)
        t.cmd("reset")
        for i in range(maxf):
            t.run(1)
            if keys and i == 40:
                t.keys("none")
            if skip and i % 90 in (60, 63):                 # Fusion's intro, skipped with START to its title
                t.keys("START" if i % 90 == 60 else "none")
            s, where = song_state(t, L, game)
            if s is not None:
                res["start"], res["where"] = i, where
                res["rows"].append(s)
                break
        for k in range(FRAMES - 1):
            t.run(1)
            res["rows"].append(song_state(t, L, game)[0])
            if k % 3 == 0:
                res["driver"].append(driver(t, game))
        if not skip and not keys:
            st = F.state(t)
            res["theme"] = st and t.read(K_THEME, 8)
    finally:
        t.close()
    return res


def judge_driver(tag, game, d, P):
    on = [x for x in d if x["soundcnt_x"] & 0x80 and x["dma1"] & 0x8000]
    moving = len({x["pcm"] for x in d})
    loud = [x["pcm_loud"] for x in d]
    if len(on) != len(d) or moving < len(d) * 3 // 4 or not d or min(loud) < 100:
        P.append("%s: the driver does not play (enable+DMA on %d of %d looks, %d different PCM buffers, loud bytes "
                 "%r)" % (tag, len(on), len(d), moving, loud[:6]))
    if game == "fusion":
        counts = {x["dma_count"] for x in d}
        if not counts or max(counts) > 87 or len(counts) < 8:
            P.append("%s: Fusion's DMA 2 count does not run through its buffer (%r)" % (tag, sorted(counts)))


def frontend_music(base=None):
    name = "frontend-music" + C.base_suffix(base)
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(name)
    mut = os.environ.get("FRONTEND_MUSIC_MUTATE", "")
    defines = {"no-music": {"AOF_KFRONT_TEST_NO_MUSIC": 1}, "fusion-always": {"AOF_KFRONT_TEST_THEME": 1},
               "no-stop": {"AOF_KFRONT_TEST_NO_SOUND_STOP": 1}, "no-loop": {"AOF_KFRONT_TEST_NO_LOOP": 1}}.get(mut)
    opts = dict(C.base_opts(base))
    if defines:
        opts["defines"] = defines
    img, info = F.image("front-music" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), **opts)
    van, _ = C.build_variant("title-vanilla" + C.base_suffix(base), units="all", **C.base_opts(base))
    res, P = {"mutation": mut or None, "base": base or "vanilla"}, []

    # R: the roll
    share = sum(model_roll(s)[1] == 2 for s in range(65536)) / 65536.0
    res["model_aria_share"] = round(share, 4)
    if not 0.49 <= share <= 0.51:
        P.append("R: the roll gives Aria for %.2f%% of the counters" % (100 * share))
    rolls = []
    t = F.tracer(img, out, "tmp-roll")
    try:
        for seq in SEQS:
            t.sram_load(chip_with_seq(seq))
            t.cmd("reset")
            F.wait_screen(t, 200, title=True)
            got = {"seq": seq, "read": t.read(K_SEQ), "roll": t.read(K_ROLL), "theme": t.read(K_THEME, 8),
                   "playing": t.read(K_PLAYING, 8)}
            v, th = model_roll(seq)
            got.update({"model_roll": v, "model_theme": th})
            rolls.append(got)
    finally:
        t.close()
    res["R"] = [dict(r, roll="0x%08X" % r["roll"], model_roll="0x%08X" % r["model_roll"]) for r in rolls]
    for r in rolls:
        if r["read"] != r["seq"] or r["roll"] != r["model_roll"] or r["theme"] != r["model_theme"]:
            P.append("R: counter %d: the screen read %r, rolled 0x%08X for theme %r; the model says 0x%08X, %r"
                     % (r["seq"], r["read"], r["roll"], r["theme"], r["model_roll"], r["model_theme"]))
    if {r["model_theme"] for r in rolls} != {1, 2}:
        P.append("R: the counters chosen do not give both themes in the model (%r)" % rolls)
    seq_for = {th: next(r["seq"] for r in rolls if r["model_theme"] == th) for th in (1, 2)}

    # F and A: each theme against its game's own title
    for th, game, tag in ((1, "fusion", "F"), (2, "aria", "A")):
        chip = chip_with_seq(seq_for[th])
        mine = record(img, out, tag + "-ours", game, chip)
        own = record(van, out, tag + "-own-title", game, b"\x00" * T.SRAM_SIZE,
                     keys="SELECT" if game == "aria" else None, skip=game == "fusion")
        a, b = own["rows"], mine["rows"]
        n = min(len(a), len(b))
        diff = [k for k in range(n) if a[k] is None or a[k] != b[k]]
        res[tag] = {"counter": seq_for[th], "theme_rolled": mine.get("theme"), "start_ours": mine["start"],
                    "start_own_title": own["start"], "where": [mine.get("where"), own.get("where")],
                    "frames_compared": n, "frames_differing": len(diff), "first_differing": diff[:3],
                    "driver": mine["driver"][:4] + mine["driver"][-2:]}
        if mine["start"] is None or own["start"] is None or n < FRAMES or diff:
            P.append("%s: %s's theme is not its own title's, frame for frame (%r)"
                     % (tag, game, {k: res[tag][k] for k in ("start_ours", "start_own_title", "frames_compared",
                                                              "frames_differing", "first_differing")}))
        judge_driver(tag, game, mine["driver"], P)

    # L (2026-11-16, the lead: "Music doesn't loop on title screen"): Aria's song 27 ends (FINE, no GOTO: read), and
    # the screen starts it again. Its end is made here as FINE makes it: every track of player 0 ended (+0 flags 0).
    L_ = C.layout.load()
    t = F.tracer(img, out, "tmp-loop")
    lp = {}
    try:
        t.sram_load(chip_with_seq(seq_for[2]))
        t.cmd("reset")
        F.wait_screen(t, 200, title=True)
        t.run(60)
        tab = L_.to_combined("aria", A_MPLAY_TABLE)
        info, trk, n = t.read(tab), t.read(tab + 4), t.read(tab + 8, 8)
        lp["before"] = {"status": "%08X" % t.read(info + 4), "clock": t.read(info + 0x0C)}
        for i in range(n):
            t.write(trk + 0x50 * i, 8, 0)
        rows = []
        for i in range(12):
            t.run(1)
            rows.append((t.read(info + 4) & 0xFFFF, t.read(info + 0x0C),
                         t.read(info) == t.read(L_.to_combined("aria", A_SONGS) + 8 * A_TITLE)))
        lp["after"] = rows
    finally:
        t.close()
    res["L"] = lp
    silent = any(r[0] == 0 for r in rows[:3])
    again = rows[-1][0] and rows[-1][2] and rows[-1][1] < 12
    if not (silent and again):
        P.append("L: Aria's title song, ended, did not start again (%r)" % lp)

    # K: kept past the title, stopped at the choice
    L = C.layout.load()
    game = THEMES[model_roll(0)[1]]
    t = F.tracer(img, out, "tmp-keep")
    k = {"game": game}
    try:
        t.sram_load(b"\x00" * T.SRAM_SIZE)
        t.cmd("reset")
        F.wait_screen(t, 200, title=True)
        t.run(10)
        before = song_state(t, L, game)[0]
        F.pass_title(t)
        t.run(30)
        k["playing_on_the_files"] = song_state(t, L, game)[0] is not None and before is not None
        # Continue on file 1, which holds a castle checkpoint: its slot copies come before the hand-over
        rec = F.S.pack_directory(40, active=0, live=(0, 0), flags=(7, 0), committed=(3, 0), saves=(1, 0))
        chip = bytearray(b"\x00" * T.SRAM_SIZE)
        chip[F.S.dir_primary:F.S.dir_primary + 32] = rec
        chip[F.S.dir_backup:F.S.dir_backup + 32] = rec
        t.sram_load(bytes(chip))
        t.cmd("reset")
        F.wait_screen(t, 200)
        k["continue_game"] = THEMES[t.read(K_THEME, 8)]
        F.key(t, "A")
        k["options"] = (F.state(t) or {}).get("options")
        t.keys("A")
        dark = []
        for i in range(60):
            t.run(1)
            if i == 2:
                t.keys("none")
            if t.read(F.KFRONT_RAM) != F.KFRONT_MAGIC:
                break
            if t.read(F.DISPCNT, 16) == 0:
                dark.append({"frame": i, "soundcnt_x": t.read(SOUNDCNT_X, 16), "dma1": t.read(DMA1CNT_H, 16),
                             "dma2": t.read(DMA2CNT_H, 16), "ime": t.read(IME, 16)})
        k["dark_frames_before_the_hand_over"] = dark
    finally:
        t.close()
    res["K"] = k
    if not k["playing_on_the_files"]:
        P.append("K: the theme did not keep playing on the files (%r)" % k)
    loud = [d for d in dark[1:] if d["soundcnt_x"] & 0x80 or d["dma1"] & 0x8000 or d["dma2"] & 0x8000 or d["ime"]]
    if k.get("options", [None])[0] != "CONTINUE" or len(dark) < 2 or loud:
        P.append("K: the sound is not off while Continue's save work runs with the screen off (%r)" % k)

    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"frontend-music": frontend_music, "frontend-music-mars-demo": lambda: frontend_music("mars-demo")}
