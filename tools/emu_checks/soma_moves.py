"""Soma's back-dash, slide and Hippogryph on the station, against vanilla Aria's (the lead, 2026-11-12: "If you're
working on the station backdash, it might be efficient to focus on the slide and hippogryph as well";
docs/design/m3-heroes.md section 5).

soma-moves-mars-demo   MARS demo base. Two tracer sessions, each under a minute.
  A  Plain vanilla Aria of Sorrow (the user's ROM, title, New, the opening played), every ability soul given (owned
     once, switched on: a poke), Soma at x 200 of 00-00 facing right before each trial. The yardstick, measured in this
     run.
  S  The probe image with the demos' starts (his 100% record, seeds/soma-demo-100.json): New as SOMA, his block
     written as his record, the hand-over to s1-room0-ledge-test, RIGHT off the ledge to the bottom floor of Sector 1
     room 0 (flat from x 640 to 1535, open 18 blocks up at blocks 15-16), the room's sprites removed (a poke: nothing
     hits him), x 1020 facing right before each trial.
  Trials, the same keys in both: back-dash (L); back-dash, A on its 4th frame (let go 12 frames later); the same with
  A on its 15th frame; slide (DOWN, DOWN+A, DOWN held); slide
  with A on its 5th frame; Hippogryph from the ground (UP, UP+L); A, then L on the 7th frame (Hippogryph in the air).
Judged, each against A: the horizontal or vertical speed on every frame of the move (exact: both games' fixed points
are the same values); the animations and how long each lasts; the sound started on the press frame (an Aria song id:
A's music player, S's sound unit); the back-dash's jump: rising on the frame A is pressed, its vertical speed equal to the frame A is let go (Aria's
cut), its rising animation and the next one as A's, and
the back-dash's speed carried and running out as A's; the slide not cancelled by A; the afterimages: on each frame of
the back-dash and the Hippogryph rise (1-23) the number of copies of his body and their places relative to him
(within 2 px or a third of that frame's travel: the rule is fitted to Aria's copies, not Aria's code).
Mutations (SOMA_MOVES_MUTATE, build defines, never in a shipping build): old (SOMA_MUT_OLD_MOVES: the moves as they
were: constant slide, the walk stop for the back-dash, no Hippogryph, no sound, no jump cancel, no afterimages);
old-cut (SOMA_MUT_OLD_CUT: the jump cut at 1 px/frame and no change from 11 to 50 when his speed runs out);
old-fall (SOMA_MUT_OLD_FALL: one constant gravity, the study's double jump).
Jumps (2026-11-12): held, tapped, held 6 frames, a double jump: the vertical speed on every frame until either lands.
Unpause (2026-11-12): walking right, paused, LEFT held through and after: from the first frame back in play the speed
and animation on 10 frames (Aria reads no key on that frame: he slides a frame, then turns); mutation unpause-keys
(SOMA_MUT_UNPAUSE_KEYS: keys read at once; also the walk drawn in the stop pose).
Loudness (2026-11-12): session Y, Samus in the same image and room; his standing jump's loudness on the station
(channel volume x envelope / 255 x the RMS of the sample playing, read from the image) within 15 % of hers; mutation
loud (SOMA_SND_MUTATE=3: his sounds as recorded, 2.6 times hers).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import re

from . import _common as C
from . import demo_world as W
from . import frontend_common as F
from . import soma_visitor as V
from .soma_abilities import LEDGE_ARRIVAL, arrival_id
from .soma_life import ARIA_ANIMS, F_X, F_Y, SAVE_ROOM, Play

import layout  # noqa: E402
import sram_trace as T  # noqa: E402

MUTATIONS = {"old": {"SOMA_MUT_OLD_MOVES": 1}, "old-cut": {"SOMA_MUT_OLD_CUT": 1},
             "old-fall": {"SOMA_MUT_OLD_FALL": 1}, "unpause-keys": {"SOMA_MUT_UNPAUSE_KEYS": 1},
             "loud": {"SOMA_SND_MUTATE": 3}}
# Aria (vanilla addresses)
A_GS, A_MENU, A_LOCK, A_HP = 0x02000010, 0x02000064, 0x0200001B, 0x0201327A
P0, CAM = 0x020004E4, (0x0200A09A, 0x0200A09E)
INFO = [0x03005360, 0x030053E0, 0x03005420, 0x030054B0, 0x03005460, 0x030052E0, 0x03005320, 0x030053A0]
ABILITIES = ((0x02013392, 0x11), (0x02013393, 0x11), (0x02013394, 0x11), (0x02013396, 0x3F))
# the station (src/soma)
SOMA = 0x03006000
ANIM = 0x03006070
SND_LAST, SND_STARTED = 0x030062C0 + 0xA6, 0x030062C0 + 0xA0
SPRITES, SPR = 0x03000140, 0x38
F_SUB1 = 0x03000BE0               # Fusion's gSubGameMode1 (2 = in play)
PX = 1024.0
TRIALS = (
    ("backdash", ((0, "L"), (2, "none")), 40),
    ("backdash_a3", ((0, "L"), (2, "none"), (3, "A"), (15, "none")), 50),
    ("backdash_a14", ((0, "L"), (2, "none"), (14, "A"), (26, "none")), 50),
    ("slide", ((0, "DOWN"), (2, "DOWN+A"), (4, "DOWN")), 50),
    ("slide_a", ((0, "DOWN"), (2, "DOWN+A"), (4, "DOWN"), (6, "A"), (18, "none")), 50),
    ("hippo", ((0, "UP"), (2, "UP+L"), (4, "none")), 60),
    ("hippo_air", ((0, "A"), (6, "A+L"), (8, "A"), (30, "none")), 60),
    ("jump", ((0, "A"), (40, "none")), 60),
    ("jump_tap", ((0, "A"), (1, "none")), 40),
    ("jump_hold6", ((0, "A"), (6, "none")), 50),
    ("jump_double", ((0, "A"), (22, "none"), (24, "A"), (50, "none")), 80),
    # walking right, paused, LEFT held from inside the pause and on: Aria closes its menu with B, and so does his
    # menu on the station since m9 (START opens his Aria-style menu, which, as Aria's, does not close on START).
    # Fusion's pause fades out for about 12 frames while play goes on, so LEFT comes once both are paused.
    ("unpause", {"A": ((0, "RIGHT"), (20, "RIGHT+START"), (22, "RIGHT"), (40, "LEFT"), (112, "LEFT+B"), (114, "LEFT"),
                       (170, "none")),
                 "S": ((0, "RIGHT"), (20, "RIGHT+START"), (22, "RIGHT"), (40, "LEFT"), (112, "LEFT+B"),
                       (114, "LEFT"), (170, "none"))}, 180),
)
JUMPS = ("jump", "jump_tap", "jump_hold6", "jump_double")
# Where each trial starts on the station's floor (Fusion x, 4 per px): the back-dashes between the two platforms of
# row 17 (blocks 15-19), so a jump out of one does not meet them; slides and the Hippogryph in the column open 18
# blocks up (blocks 15-16).
S_START = {"unpause": 1024, "jump": 1024, "jump_tap": 1024, "jump_hold6": 1024, "jump_double": 1024,
           "backdash": 1240, "backdash_a3": 1240, "backdash_a14": 1240, "slide": 1024, "slide_a": 1024, "hippo": 1024, "hippo_air": 1024}
PRESS = {"unpause": 0, "jump": 0, "jump_tap": 0, "jump_hold6": 0, "jump_double": 0, "backdash": 0, "backdash_a3": 0, "backdash_a14": 0, "slide": 2, "slide_a": 2, "hippo": 2, "hippo_air": 6}
EXPECT_SONG = {"backdash": 169, "slide": 189, "hippo": 186, "hippo_air": 186}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def body_copies(oam, tile0):
    """(x, y) of each 64 x 32 entry on the body's first tile, hardware OAM order (the first is the body)."""
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[8 * i + k:8 * i + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) == 0x0200 or a0 >> 14 != 1 or a1 >> 14 != 3 or (a2 & 0x3FF) != tile0:
            continue
        out.append(((a1 & 0x1FF) - (512 if a1 & 0x100 else 0), (a0 & 0xFF) - (256 if a0 & 0x80 else 0)))
    return out


def run_trials(t, row, goto, out, tag):
    res = {}
    for name, plan, n in TRIALS:
        goto(name)
        if isinstance(plan, dict):
            plan = plan[tag]
        rows, keys = [], dict(plan)
        for f in range(n):
            if f in keys:
                t.keys(keys[f])
            t.run(1)
            rows.append(row())
            if name == "backdash" and f in (3, 8):
                t.shot(os.path.join(out, "%s-%s-%02d.png" % (tag, name, f)))
        t.keys("none")
        t.run(50)
        res[name] = rows
    return res


def session_a(out, P):
    t = T.Tracer(C.rom("aria"), os.path.join(out, "tmp-a"), timeout=60)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")

        def press(k, hold=4, release=30):
            t.keys(k)
            t.run(hold)
            t.keys("none")
            t.run(release)

        def control():
            return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0 and t.read(P0) != 0
                    and t.read(A_HP, 16) > 0)
        t.until(3000, A_GS, 8, "==", 1)
        t.until(3000, A_LOCK, 8, "==", 0)
        t.run(120)
        for _ in range(40):
            if t.read(A_GS, 8) == 2:
                break
            press("A")
        press("A", 4, 40)
        press("A", 4, 40)
        for _ in range(6):
            press("START", 4, 40)
            if t.until(300, A_GS, 8, "==", 4)[0]:
                break
            press("A", 4, 40)
        for _ in range(1000):
            if control():
                t.run(60)
                if control():
                    break
                continue
            press("B", 4, 30) if t.read(A_MENU, 8) == 6 else press("A", 2, 10)
        if not control():
            P.append("A: vanilla Aria never gave Soma control")
            return res
        for a, v in ABILITIES:
            t.write(a, 8, v)
        lst = bytes(t.mem(ARIA_ANIMS, 4 * 64))
        ptrs = [int.from_bytes(lst[i:i + 4], "little") for i in range(0, len(lst), 4)]
        tab = int(re.search(r"sa_a_gSongTable\s+(0x[0-9A-Fa-f]+)", open(os.path.join(
            C.projconfig.ROOT, "src", "soma", "symbols.txt")).read()).group(1), 16)
        st = bytes(t.mem(tab, 495 * 8))
        hdr = {int.from_bytes(st[i * 8:i * 8 + 4], "little"): i for i in range(495)}
        tile0 = None
        prev = [None]

        def row():
            e = bytes(t.mem(P0 + 0x40, 0x30))
            cam = (t.read(CAM[0], 16), t.read(CAM[1], 16))
            ap = t.read(P0 + 0x68, 32)
            pl = [(t.read(a, 32), t.read(a + 4, 32) & 0xFFFF) for a in INFO]
            songs = []
            if prev[0]:
                songs = [hdr[h] for (h, s), (h0, s0) in zip(pl, prev[0]) if h in hdr and (h != h0 or s < s0)]
            prev[0] = pl
            oam = bytes(t.mem(0x07000000, 0x400))
            return {"menu": t.read(A_MENU, 8), "x": s32(int.from_bytes(e[0:4], "little")) / 65536.0 + cam[0],
                    "y": s32(int.from_bytes(e[4:8], "little")) / 65536.0 + cam[1],
                    "vx": s32(int.from_bytes(e[8:12], "little")) / 65536.0,
                    "vy": s32(int.from_bytes(e[12:16], "little")) / 65536.0,
                    "anim": ptrs.index(ap) if ap in ptrs else None, "songs": songs,
                    "copies": body_copies(oam, 912)}

        def x():
            return s32(t.read(P0 + 0x40, 32)) / 65536.0 + t.read(CAM[0], 16)

        def goto(name):
            if x() > 200:
                t.keys("LEFT")
                for _ in range(300):
                    t.run(1)
                    if x() <= 180:
                        break
            t.keys("RIGHT")
            for _ in range(300):
                t.run(1)
                if x() >= 200:
                    break
            t.keys("none")
            t.run(45)
            row()
        res = run_trials(t, row, goto, out, "A")
    finally:
        t.close()
    return res


def session_s(img, out, P):
    p = Play(img, out, "tmp-s")
    t = p.t
    res = {}
    try:
        p.new()
        p.wait_aria()
        blk = bytes(t.mem(V.ARIA_PLAYER, 0x190))
        if p.put_record(blk, 320, 120) is None:
            P.append("S: the probe could not write his record")
            return res
        p.exit_to(arrival_id(LEDGE_ARRIVAL))
        if not p.fusion_lit():
            P.append("S: no lit Fusion frame")
            return res
        res_abil = t.read(SOMA + 0x22, 8)
        t.keys("RIGHT")
        t.run(150)
        t.keys("none")
        t.run(30)

        def clear():
            for i in range(24):
                t.write(SPRITES + i * SPR, 8, 0)
        clear()
        prev = [t.read(SND_STARTED, 16)]

        def row():
            m = bytes(t.mem(SOMA, 0x40))
            n = t.read(SND_STARTED, 16)
            songs = [t.read(SND_LAST, 16)] if n != prev[0] else []
            prev[0] = n
            # in play: Fusion's game mode 1 and sub-mode 2 (after a pause the screen fades back in first)
            play = t.read(F.F_MODE, 16) == 1 and t.read(F_SUB1, 16) == 2
            return {"menu": 1 if play else 0, "x": s32(int.from_bytes(m[4:8], "little")) / PX,
                    "y": s32(int.from_bytes(m[8:12], "little")) / PX,
                    "vx": s32(int.from_bytes(m[12:16], "little")) / PX,
                    "vy": s32(int.from_bytes(m[16:20], "little")) / PX, "anim": t.read(ANIM, 8), "songs": songs,
                    "copies": body_copies(bytes(t.mem(0x07000000, 0x400)), 0)}

        def x():
            return t.read(F_X, 16)

        def goto(name):
            clear()
            want = S_START[name]
            if x() > want:
                t.keys("LEFT")
                for _ in range(300):
                    t.run(1)
                    if x() <= want - 80:
                        break
            t.keys("RIGHT")
            for _ in range(300):
                t.run(1)
                if x() >= want:
                    break
            t.keys("none")
            t.run(45)
            clear()
            row()
        res = run_trials(t, row, goto, out, "S")
        goto("jump")
        res["jump_loudness"] = jump_loudness(t, img)
        res["abilities"] = res_abil
        res["room"] = t.read(F.F_ROOM, 8)
        res["floor_y"] = t.read(F_Y, 16)
    finally:
        t.close()
    return res


FUS_MUSIC_INFO = 0x030019D0         # Fusion's gMusicInfo (mf linker.ld): +6 master volume, +0x1824 11 channels
FUS_CH, FUS_CH_SIZE = 0x1824, 0x34   # mf struct SoundChannel: +0 status, +4/+5 volume, +0x10 envelope, +0x20 sample


def fusion_channels(t):
    m = bytes(t.mem(FUS_MUSIC_INFO + FUS_CH, 11 * FUS_CH_SIZE))
    return [(m[i * FUS_CH_SIZE + 4], m[i * FUS_CH_SIZE + 0x10],
             int.from_bytes(m[i * FUS_CH_SIZE + 0x20:i * FUS_CH_SIZE + 0x24], "little"))
            for i in range(11) if m[i * FUS_CH_SIZE]]


def jump_loudness(t, img_path):
    """A standing jump on the station: the loudest frame of the sound it starts, as channel volume x envelope / 255 x
    the RMS of the sample playing (read from the image file). Returns (loudness, volume, sample address, rms)."""
    before = {c[2] for c in fusion_channels(t)}
    seen = {}
    t.keys("A")
    for f in range(40):
        if f == 20:
            t.keys("none")
        t.run(1)
        for vol, env, smp in fusion_channels(t):
            if smp not in before and vol * env > seen.get(smp, (0, 0))[0] * seen.get(smp, (0, 0))[1]:
                seen[smp] = (vol, env)
    t.keys("none")
    t.run(60)
    if not seen:
        return None
    with open(img_path, "rb") as f:
        rom = f.read()
    best = None
    for smp, (vol, env) in seen.items():
        o = smp - 0x08000000
        if not 0 <= o < len(rom) - 16:
            continue
        size = int.from_bytes(rom[o + 12:o + 16], "little")
        data = rom[o + 16:o + 16 + min(size, 1 << 18)]
        rms = (sum((b - 256 if b > 127 else b) ** 2 for b in data) / max(1, len(data))) ** 0.5
        loud = vol * env / 255.0 * rms
        if best is None or loud > best[0]:
            best = (round(loud, 1), vol, hex(smp), round(rms, 1))
    return best


def session_y(img, out, P):
    """Samus, the station's own hero, in the same image: New as SAMUS rides into Sector 1's room 1/41 (the demos'
    start); on its platform, her standing jump's loudness (the yardstick for his)."""
    from . import adventure_play as AP
    from . import heroes_play as H
    t = T.Tracer(img, os.path.join(out, "tmp-y"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "Y: New as SAMUS")
        if not W.ride_in(p, P, "Y: New"):
            return None
        p.press("RIGHT", 2, 10)             # out of the after-ride facing pose (demo_world.to_station_save)
        t.run(60)
        return jump_loudness(t, img)
    finally:
        t.close()


def runs(seq):
    out = []
    for a in seq:
        if out and out[-1][0] == a:
            out[-1][1] += 1
        else:
            out.append([a, 1])
    return out


def compare(a, s, P, res):
    for name, _, n in TRIALS:
        ar, sr = a.get(name), s.get(name)
        if not ar or not sr:
            P.append("%s: no rows (A %r, S %r)" % (name, bool(ar), bool(sr)))
            continue
        k0 = PRESS[name]
        r = {}
        if name == "unpause":
            # from the first frame back in play after the pause: the speed and animation for 10 frames
            ia = max(i for i in range(1, len(ar)) if ar[i - 1]["menu"] != 1 and ar[i]["menu"] == 1)
            isx = max(i for i in range(1, len(sr)) if sr[i - 1]["menu"] != 1 and sr[i]["menu"] == 1)
            qa = [(round(x["vx"], 4), x["anim"]) for x in ar[ia:ia + 10]]
            qs = [(round(x["vx"], 4), x["anim"]) for x in sr[isx:isx + 10]]
            r["after_pause"] = {"aria": qa, "station": qs}
            if qa != qs:
                P.append("unpause: speed and animation from the first frame back: Aria %r, station %r" % (qa, qs))
            res[name] = r
            continue
        if name in JUMPS:
            # the fall (2026-11-12): his vertical speed on every frame from the press until either lands
            n_a = next((i for i in range(1, len(ar)) if ar[i]["vy"] == 0 and ar[i - 1]["vy"] > 0), len(ar))
            n_s = next((i for i in range(1, len(sr)) if sr[i]["vy"] == 0 and sr[i - 1]["vy"] > 0), len(sr))
            m = min(n_a, n_s)
            va = [round(x["vy"], 5) for x in ar[:m]]
            vs = [round(x["vy"], 5) for x in sr[:m]]
            r["vy"] = {"aria": va, "station": vs, "landed": [n_a, n_s]}
            ra, rs = runs([x["anim"] for x in ar[:m]]), runs([x["anim"] for x in sr[:m]])
            r["anims"] = {"aria": ra, "station": rs}
            if [list(x) for x in ra[:2]] != [list(x) for x in rs[:2]]:
                P.append("%s: animations until landing: Aria %r, station %r" % (name, ra[:3], rs[:3]))
            bad = [i for i, (p, q) in enumerate(zip(va, vs)) if abs(p - q) > 1e-3]
            if m < 10 or bad:
                P.append("%s: vertical speed differs from frame %r (Aria %r, station %r; frames compared %d)" % (
                    name, bad[0] if bad else None, va[bad[0]:bad[0] + 4] if bad else None,
                    vs[bad[0]:bad[0] + 4] if bad else None, m))
            res[name] = r
            continue
        key = "vy" if name.startswith("hippo") else "vx"
        sign = 1
        av = [round(x[key], 5) for x in ar[k0:k0 + 40]]
        sv = [round(x[key] * sign, 5) for x in sr[k0:k0 + 40]]
        r["speed"] = {"aria": av, "station": sv}
        bad = [i for i, (p, q) in enumerate(zip(av, sv)) if abs(p - q) > 1e-3]
        if bad:
            P.append("%s: %s differs from frame %d of the press (Aria %r, station %r)" % (name, key, bad[0],
                     av[bad[0]:bad[0] + 4], sv[bad[0]:bad[0] + 4]))
        ra, rs = runs([x["anim"] for x in ar[k0:]]), runs([x["anim"] for x in sr[k0:]])
        r["anims"] = {"aria": ra[:4], "station": rs[:4]}
        if name in ("backdash_a3", "backdash_a14"):
            # the back-dash, the jump's rising animations and their lengths (11, then 50 once his speed runs out, held
            # until he falls at 0.25 px/frame), then the falling one's id
            ok = (len(ra) > 3 and len(rs) > 3 and [list(x) for x in ra[:3]] == [list(x) for x in rs[:3]]
                  and ra[3][0] == rs[3][0])
        else:
            ok = [list(x) for x in ra[:2]] == [list(x) for x in rs[:2]] and not (
                len(ra) > 2 and len(rs) > 2 and ra[2][0] != rs[2][0])
        if not ok:
            P.append("%s: animations from the press: Aria %r, station %r" % (name, ra[:3], rs[:3]))
        if name in EXPECT_SONG:
            sa = [x["songs"] for x in ar[k0:k0 + 2]]
            ss = [x["songs"] for x in sr[k0:k0 + 2]]
            r["songs"] = {"aria": sa, "station": ss}
            if EXPECT_SONG[name] not in sum(sa, []) or EXPECT_SONG[name] not in sum(ss, []) or sa != ss:
                P.append("%s: sounds on the press frame and the next: Aria %r, station %r" % (name, sa, ss))
        if name in ("backdash", "hippo", "hippo_air"):
            ca = [[(c[0] - x["copies"][0][0], c[1] - x["copies"][0][1]) for c in x["copies"][1:]] if x["copies"] else None
                  for x in ar[k0:k0 + 26]]
            # the station's hardware OAM shows its picture one frame later than its state (Fusion's order: soma_gfx.c,
            # SWING_AHEAD), Aria's on the frame: the station's frame k + 1 is compared with Aria's frame k
            cs = [[(c[0] - x["copies"][0][0], c[1] - x["copies"][0][1]) for c in x["copies"][1:]] if x["copies"] else None
                  for x in sr[k0 + 1:k0 + 27]]
            r["copies"] = {"aria": ca, "station": cs}
            # Judged over frames 1-23 of the move, each copy within 2 px or a third of that frame's travel (the rule in
            # soma_gfx.c is fitted to Aria's copies, not Aria's code; from frame 24 on Aria keeps one copy a frame or
            # two back, ours sits on him).
            off = []
            for i, (p, q) in enumerate(zip(ca, cs)):
                if p is None or q is None or not 1 <= i <= 23:
                    continue
                tol = max(2, abs(ar[k0 + i][key]) / 3)
                if len(p) != len(q) or any(abs(u[0] - v[0]) > tol or abs(u[1] - v[1]) > tol for u, v in zip(p, q)):
                    off.append(i)
            r["copies_off"] = off
            if len(off) > 2 or sum(1 for q in cs[1:24] if q) < 10:
                P.append("%s: afterimages differ from Aria's on %d frames (first %r: Aria %r, station %r)" % (
                    name, len(off), off[:3], ca[off[0]] if off else None, cs[off[0]] if off else None))
        if name in ("backdash_a3", "backdash_a14"):
            # the jump: its vertical speed from the A press to the frame A is let go, the cut included (Aria cuts the
            # rise to 0.25 px/frame, then the frame's gravity); after it Aria's fall differs (not this piece)
            a0 = 3 if name == "backdash_a3" else 14
            va = [round(x["vy"], 5) for x in ar[a0:a0 + 13]]
            vs = [round(x["vy"], 5) for x in sr[a0:a0 + 13]]
            r["jump_vy"] = {"aria": va, "station": vs}
            if any(abs(p - q) > 1e-3 for p, q in zip(va, vs)) or len(va) != len(vs):
                P.append("%s: the jump's vertical speed, A pressed to A let go: Aria %r, station %r" % (name, va, vs))
        if name == "backdash_a3":
            ra3 = next((i for i, x in enumerate(ar) if x["vy"] < 0), None)
            rs3 = next((i for i, x in enumerate(sr) if x["vy"] < 0), None)
            r["rise"] = [ra3, rs3]
            if ra3 != 3 or rs3 != 3:
                P.append("backdash_a3: A on the 4th frame rises from frame %r (Aria) and %r (station)" % (ra3, rs3))
        if name == "slide_a":
            if any(x["vy"] < 0 for x in sr[:40]) or any(x["vy"] < 0 for x in ar[:40]):
                P.append("slide_a: A jumped out of the slide (Aria %r, station %r)" % (
                    any(x["vy"] < 0 for x in ar[:40]), any(x["vy"] < 0 for x in sr[:40])))
        res[name] = r


def soma_moves(check="soma-moves-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_MOVES_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    tag = ""
    if mut in MUTATIONS:
        opts["defines"] = dict(MUTATIONS[mut])
        tag = "-mut-" + mut
    img, _ = C.build_variant("moves-probe" + C.base_suffix(base) + tag, units="all", front_end=True, hero_screen=True,
                             hero_units=True, test_hooks="hero-probe", **opts)
    res, P = {"mutation": mut or None, "base": base}, []
    a = session_a(out, P)
    s = session_s(img, out, P)
    y = session_y(img, out, P)
    # Loudness (2026-11-12, the lead: his moves "quite loud compared to Samus"): his jump against hers on the station
    sl = s.get("jump_loudness")
    res["jump_loudness"] = {"soma": sl, "samus": y}
    if not sl or not y or not 0.85 <= sl[0] / y[0] <= 1.15:
        P.append("loudness: his jump %r against hers %r (channel volume x envelope x the sample's RMS; within 15 %%)"
                 % (sl, y))
    res["S_setup"] = {"abilities": s.get("abilities"), "room": s.get("room"), "floor_y": s.get("floor_y")}
    if s.get("abilities") != 0x17 and s.get("abilities") != 0x1F:
        P.append("S: station abilities 0x%02X from his record (back-dash, slide, double jump, Hippogryph)" %
                 (s.get("abilities") or 0))
    compare(a, s, P, res)
    with open(os.path.join(out, "rows.json"), "w") as f:
        json.dump({"A": a, "S": s}, f)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"soma-moves-mars-demo": soma_moves}
