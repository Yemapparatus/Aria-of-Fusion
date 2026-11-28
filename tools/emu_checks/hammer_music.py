"""Hammer's music (lane H of batch 17; the lead, 2026-11-27: "The Garden Hammer works now, but my first time talking to
him killed the garden music and didn't start the Hammer music, the second time talking to him did work though";
docs/design/m14-ship-garden.md 10). His music is Aria's own (cvaos code_08060B98.s sub_08065DB8, scene 26): his
talk's start stops the room's sound (gEwramData+0x254C4's song 0x26) and the room's music (currentSong,
gEwramData+0x90) and starts song 0x1E on music player 1; his shop's end fades player 1 out and starts the room's own
sound again. Nobody listens: the drivers' RAM is read (music players 0 and 1, their song by header in Aria's
gSongTable, read from the user's ROM; a start is a player busy with a song it was not playing, or playing it again
from a lower clock: hero_sound.aria_starts' rule) and the mixer's output is recorded (the tracer's audio).

Each talk T (UP beside him, A through his boxes until his shop, B out of it) is judged by the rule vanilla's Hammer
keeps in 00-00 (hammer-music-00, measured there):
  M  within 2 frames of his talk's beginning (his scene leaving its waiting state: UP's frame) player 1 starts song
     0x1E and the room's song on player 0 is stopped; player 1 plays it from then until his shop has closed, never
     without it for more than 2 frames running; the mixer's output in the 90 frames from UP is not silent.
  A  within 2 frames of his shop's end (his scene back in its waiting state) player 0 plays the room's own song again,
     the one it played on entering (its start counted), with the room's bookkeeping as on entering (currentSong and
     gEwramData+0x254CC); no other song sounds on player 0 for more than 2 frames of the 200 after; player 1's
     song has stopped within 200 frames (vanilla: its fade, 25 a frame from 4080, about 160).
  S  the second talk is the first again: the same music on player 0 before it (song, currentSong, the room's own
     sound), its music events at the same frames from UP and from his shop's end, and its two recorded windows (his
     lines, the 200 frames after) within 10 % of the first's level.

hammer-music-00     vanilla's own Hammer, the yardstick: 00-00 in a fresh game as Soma (flag 0x2E poked, the room
                    entered again: hammer-hold-00's way); T1 (his first meeting, conversation 0x29) and T2 (0x2D);
                    M, A and S. The room's own sound there is song 0x26 (its wind), currentSong 0.
hammer-music-HERO   05-07, the lead's path in the ship-garden image: New at the landing (as the flight hands over to
                    it), Julius's door open (event flag 0x210) and the true ending's flag 0x3A set as in seed 1's
                    endgame save (so that, as there, his first talk is conversation 0x2C and the second 0x2D), the
                    landing's Save; T1 and T2 (M, A, S; the room's music is the Floating Garden's, song 9); then a soft
                    reset and Continue from the landing's save, and T3 there (M and A). Samus then (hero_sound's kit:
                    Screw Attack, bombs, morph ball) talks twice more over her own sounds on player 1, whose priority
                    is above his song's 50 (her two-track sounds go to player 1 at 55-100, src/samus/sound.c):
                      R from x 100 a spin jump left at him, UP on its 8th and 9th frames: his talk begins in the air
                        with her Screw Attack (Fusion 0x70, 56) busy on player 1 (judged: so it was on the frame before
                        his talk began), for which Aria's StartSong refuses his song; M and A.
                      X beside him DOWN, DOWN (the ball), B (his talk begins, the bomb set): its blast (Fusion 0xDE,
                        66) and her landing after it (0x75, 56) are started on player 1 during his lines (judged from
                        sound.c's record) and take it from his song; M (his song back within 2 frames) and A.
                    Soma has no such sound in 05-07 (spikes/hammer-music/p1_survey.py: every red soul cast, every
                    blue soul held, his swing and jumps, the landing and its Save: on player 1 only 148 at 50 and 351
                    at 40), so his check has no R or X.

Mutations (HAMMER_MUSIC_MUTATE): wind (ARIA_MUT_HAMMER_MUSIC: ship.c leaves his vanilla state 3 as it is, so after
him 00-00's wind plays in 05-07 instead of the Garden's music: the fault as measured on the lead's image) breaks A
of every talk, and S (the second talk begins over the wind, the first over the Garden's music); refused
(ARIA_MUT_HAMMER_REFUSED: his song not asked for again when player 1 holds another, as before) breaks M of R (his
talk silent: the lead's words) and of X (his song gone after the blast), Samus only. hammer-music-00 is not built
with either (ship.c acts only in 05-07).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py: the kernel's screen and Continue).
"""
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import hammer_garden as HG
from . import hero_sound as HS
from . import ship_garden as G

import sram_trace as T  # noqa: E402

MENU = 0x02000064
CUR_SONG, ROOM_SOUND = 0x02000090, 0x020254CC      # gEwramData+0x90 currentSong, +0x254CC a room's own sound
EVENTS_20_3F = 0x02000340                           # event flags 0x20-0x3F (gEwramData+0x33C, word 1)
DOOR_FLAGS = 0x0200037E                             # bit 0: event flag 0x210, Julius's door open
HAMMER_SONG = 0x1E                                  # cvaos MUS_30, "Hammer Company", on music player 1
HIS_PRIO = 50                                       # its header's priority (Aria's gSongTable, read from the ROM)
M_SHOP = 9
TOL = 2
FADE_MAX = 200
QUIET = 1000                                        # RMS of the mixer's output below which a window counts as silent
MUTATIONS = {"wind": "ARIA_MUT_HAMMER_MUSIC", "refused": "ARIA_MUT_HAMMER_REFUSED"}


def _mutation():
    m = os.environ.get("HAMMER_MUSIC_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("HAMMER_MUSIC_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


class Talks:
    """One tracer session's talks with him: the rows, the audio windows, the judgments."""

    def __init__(self, R, tb):
        self.R, self.t, self.p, self.tb = R, R.t, R.p, tb
        self.slot = None

    def players(self):
        out = []
        for p in (0, 1):
            info = self.tb.a_info[p]
            hdr, st, clock = self.t.read(info), self.t.read(info + 4), self.t.read(info + 0xC)
            out.append((self.tb.aria_id(hdr), bool(st & 0xFFFF) and not st >> 31, clock))
        return out

    def p1_sound(self):
        """Player 1's sound by name (an Aria song id, or the Fusion id of Samus's copy) and its header's priority."""
        hdr = self.t.read(self.tb.a_info[1])
        src = self.t.read(HS.SSND + 0x20 + 4) if HS.SSND + 0x40 <= hdr < HS.SSND + 0xC0 else 0
        return ("fusion 0x%02X" % self.tb.f_hdr.get(src, -1)) if src else ("aria %s" % self.tb.aria_id(hdr)), \
            self.t.read(hdr + 2, 8) if hdr else None

    def row(self):
        t = self.t
        return {"f": t.frame(), "pl": self.players(), "cur": t.read(CUR_SONG, 16), "room": t.read(ROOM_SOUND, 16),
                "ham": t.read(0x020004E4 + self.slot * 0x84 + 0xA, 8), "menu": t.read(MENU, 8), "p1x": self.p1_sound(),
                # src/samus/sound.c's own record: sounds started, the last one's Fusion id, its player, the priority of
                # its header copy on player 1 (only Samus's; the bytes mean nothing with Soma in play)
                "her": (t.read(HS.SSND + 0x14), t.read(HS.SSND + 0x1C, 16), t.read(HS.SSND + 0x1E, 8),
                        t.read(HS.SSND + 0x42, 8))}

    def entry(self):
        """The room's music as Aria chose it on entering: player 0's song, currentSong, the room's own sound."""
        hs = HG.hammers(self.t)
        self.slot = hs[0][0] if hs else None
        r = self.row() if hs else None
        return r and {"song": r["pl"][0][0], "busy": r["pl"][0][1], "cur": r["cur"], "room": r["room"],
                      "conv_before": self.t.read(0x020004E4 + self.slot * 0x84 + 0x14)}

    def frames(self, n, keys, rows, wave=None):
        if wave:
            raw = os.path.abspath(os.path.join(self.R.out, "audio-%s.raw" % wave))
            self.t.audio_start(raw)
        for i in range(n):
            self.t.keys(keys if i < 2 else "none")
            self.p.run(1)
            rows.append(self.row())
        self.t.keys("none")
        if wave:
            self.t.audio_stop()
            with open(raw, "rb") as f:
                d = f.read()
            os.remove(raw)
            v = struct.unpack("<%dh" % (len(d) // 2), d)
            return round((sum(x * x for x in v) / max(1, len(v))) ** 0.5, 1)
        return None

    def keys(self, seq, rows):
        """One frame for each key of seq, then on (no key) until his talk has begun, at most 30 frames."""
        for k in seq:
            self.t.keys(k)
            self.p.run(1)
            rows.append(self.row())
        self.t.keys("none")
        for _ in range(30):
            if any(r["ham"] == 2 for r in rows):
                break
            self.p.run(1)
            rows.append(self.row())

    def talk(self, tag, opener=None):
        """UP (or the keys of opener); A every 40 frames until his shop opens; B until it has closed and his scene
        waits again; 200 frames."""
        t = self.t
        rows, res = [], {"tag": tag}
        b = self.row()
        res["before"] = {"song": b["pl"][0][0], "busy": b["pl"][0][1], "cur": b["cur"], "room": b["room"]}
        if opener:
            self.keys(opener, rows)
            res["opener"] = len(rows)
            res["lines_rms"] = self.frames(90, "none", rows, tag + "-lines")
        else:
            res["lines_rms"] = self.frames(90, "UP", rows, tag + "-lines")
        res["conv"] = t.read(0x020004E4 + self.slot * 0x84 + 0x14)
        for _ in range(30):
            if t.read(MENU, 8) == M_SHOP:
                break
            self.frames(40, "A", rows)
        self.frames(30, "none", rows)
        for _ in range(12):
            if t.read(MENU, 8) == 1 and rows[-1]["ham"] == 1:
                break
            self.frames(30, "B", rows)
        res["after_rms"] = self.frames(FADE_MAX, "none", rows, tag + "-after")
        res["rows"] = rows
        return res

    @staticmethod
    def starts(rows, p):
        out, prev = [], None
        for i, r in enumerate(rows):
            s, busy, clock = r["pl"][p]
            if busy and (prev is None or not prev[1] or prev[0] != s or clock < prev[2]):
                out.append((i, s))
            prev = r["pl"][p]
        return out

    def judge(self, res, entry):
        """M and A for one talk (rows from its first key's frame); returns the facts and the problems."""
        rows, tag, P = res["rows"], res["tag"], []
        st0, st1 = self.starts(rows, 0), self.starts(rows, 1)
        t0 = next((i for i, r in enumerate(rows) if r["ham"] == 2), None)     # his talk begun (his scene's state 2)
        shop = next((i for i, r in enumerate(rows) if r["menu"] == M_SHOP), None)
        end = None
        if shop is not None:                        # his shop's end: his scene back to its waiting state after it
            end = next((i for i in range(shop, len(rows)) if rows[i]["ham"] == 1 and rows[i - 1]["ham"] != 1), None)
        h_start = next((i for i, s in st1 if s == HAMMER_SONG and t0 is not None and i >= t0), None)
        f = {"conv": res["conv"], "shop": shop, "end": end, "p1_starts": st1, "p0_starts": st0, "talk_at": t0,
             "lines_rms": res["lines_rms"], "after_rms": res["after_rms"], "entry": entry, "before": res["before"],
             "p1_at_talk": rows[t0 - 1]["p1x"] + (rows[t0 - 1]["pl"][1][1],) if t0 else None,
             "p1_others": sorted(set(r["p1x"] for r in rows[t0 or 0:end] if r["p1x"][0] != "aria %d" % HAMMER_SONG)),
             "her_on_p1": sorted(set(("0x%02X" % b["her"][1], b["her"][3]) for a, b in zip(rows[t0 or 0:end],
                                                                                    rows[(t0 or 0) + 1:end])
                                     if b["her"][0] != a["her"][0] and b["her"][2] == 1))}
        # M (from his talk's beginning: the UP's frame for a plain talk)
        stopped0 = h_start is not None and not rows[min(h_start + TOL, len(rows) - 1)]["pl"][0][1]
        gap = run = 0                               # the longest run of frames without his song on player 1
        for r in rows[h_start or 0:end or 0]:
            run = 0 if (r["pl"][1][0] == HAMMER_SONG and r["pl"][1][1]) else run + 1
            gap = max(gap, run)
        held = h_start is not None and end is not None and gap <= TOL
        f["M"] = {"his_start": None if h_start is None else h_start - t0, "room_stopped": stopped0,
                  "his_throughout": held, "longest_gap": gap}
        if (h_start is None or h_start - t0 > TOL or not stopped0 or not held
                or (res["lines_rms"] or 0) < QUIET):
            P.append("%s M: his talk did not start his music, or lost it (song 0x1E on player 1 within %d frames of "
                     "his talk's beginning, the room's stopped, his playing until his shop closed but for %d frames "
                     "at a time, the mixer not silent): %r lines_rms %r p1 when his talk began %r"
                     % (tag, TOL, TOL, f["M"], res["lines_rms"], f["p1_at_talk"]))
        # A
        if end is None:
            P.append("%s A: his shop never closed back to his waiting state" % tag)
            return f, P
        after = rows[end:]
        back = next((i - 1 for i, s in self.starts(rows[end - 1:], 0) if i >= 1 and s == entry["song"]), None)
        others = {}
        for r in after:
            s = r["pl"][0][0]
            if r["pl"][0][1] and s != entry["song"]:
                others[s] = others.get(s, 0) + 1
        last = after[-1]
        p1_stop = next((i for i, r in enumerate(after) if not r["pl"][1][1]), None)
        f["A"] = {"room_back": back, "others_on_p0": others, "p1_stopped_at": p1_stop,
                  "cur": last["cur"], "room": last["room"], "p0_at_end": last["pl"][0][:2]}
        if (back is None or back > TOL or any(n > TOL for n in others.values()) or p1_stop is None
                or last["cur"] != entry["cur"] or last["room"] != entry["room"]
                or last["pl"][0][:2] != (entry["song"], True)):
            P.append("%s A: after his shop the room's own music did not come back as on entering (%r): %r"
                     % (tag, entry, f["A"]))
        return f, P

    @staticmethod
    def same(a, b, ta, tb_):
        """S: talk b is talk a again: the music events at the same frames from UP and from his shop's end, and
        the recorded levels within 10 %."""
        def ev(f):
            e = f.get("end") or 0
            return ([(i, s) for i, s in f["p1_starts"] if i < (f.get("end") or 1 << 30)],
                    [(i - e, s) for i, s in f["p1_starts"] + f["p0_starts"] if i >= e] if f.get("end") else None,
                    f.get("M"), (f.get("A") or {}).get("p1_stopped_at"))
        P = []
        ea, eb = ev(a), ev(b)
        lv = all(x and y and abs(x - y) <= 0.1 * max(x, y) for x, y in
                 ((a["lines_rms"], b["lines_rms"]), (a["after_rms"], b["after_rms"])))
        if ea[0] != eb[0] or ea[1] != eb[1] or ea[3] != eb[3] or not lv or a["before"] != b["before"]:
            P.append("S: %s was not %s again: %r against %r" % (
                tb_, ta, (eb, b["lines_rms"], b["after_rms"], b["before"]),
                (ea, a["lines_rms"], a["after_rms"], a["before"])))
        return P


def _record(R, name, f):
    R.res[name] = dict((k, v) for k, v in f.items() if k != "rows")


def room_00():
    if G._base_skip():
        return G._base_skip()
    from . import hammer_text as HT
    R = G.Run("hammer-music-00", "soma")
    R.mut = None
    img, _ = HT.image(None, start="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(R.out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    p = R.p
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "DOWN")
        R.res["new"] = AP.launch(p, "aria", "New at 00-00's right door", [])
        p.run(30)
        t.write(HG.FLAGS_20_3F, 32, t.read(HG.FLAGS_20_3F) | 1 | 1 << 14)   # the start's flag, "Hammer met" (0x2E)
        room0 = t.read(0x02000088)
        p.keys("RIGHT")                         # through 00-00's door into 00-03 and back: 00-00 made again
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) != room0:
                break
        p.keys("none")
        p.run(60)
        p.keys("LEFT")
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) == room0 and t.read(MENU, 8) == 1:
                break
        p.run(40)
        if not HG.hammers(t):
            R.want(False, "00: no Hammer in 00-00")
            return R.finish()
        p.keys("LEFT")
        for _ in range(400):
            p.run(1)
            now = HG.hammers(t)
            if now and abs(G.sx(t.read(G.PX, 16)) - now[0][2]) <= 20:
                break
        p.keys("none")
        p.run(10)
        _talks(R, HS.Tables(), ("T1", "T2"), lambda: None)
    finally:
        t.close()
    return R.finish()


def _talks(R, tb, tags, between):
    """The talks named by tags, each judged; S between the first two; between() runs before each talk after the
    first (the walk back to him)."""
    K = Talks(R, tb)
    entry = K.entry()
    R.res["entry"] = entry
    if not entry or not entry["busy"]:
        R.want(False, "entry: no Hammer, or no music on player 0 on entering: %r" % (entry,))
        return
    facts = []
    for k, tag in enumerate(tags):
        if k:
            between()
        res = K.talk(tag)
        f, P = K.judge(res, entry)
        R.P.extend(P)
        _record(R, tag, f)
        facts.append(f)
        R.t.shot(os.path.join(R.out, "%s-after.png" % tag))
    if len(facts) > 1:
        R.P.extend(K.same(facts[0], facts[1], tags[0], tags[1]))
    return K


def garden(hero):
    if G._base_skip():
        return G._base_skip()
    mut = _mutation()
    R = G.Run("hammer-music-" + hero, hero, extra=(MUTATIONS[mut],) if mut else ())
    R.mut = None                                 # ship_garden's own mutations are not this check's
    R.res["mutation"] = mut or None
    tb = HS.Tables()
    t = R.start()
    p = R.p
    try:
        R.landing()
        t.write(DOOR_FLAGS, 16, t.read(DOOR_FLAGS, 16) | 1)             # Julius's door open (a seed after Graham)
        t.write(EVENTS_20_3F, 32, t.read(EVENTS_20_3F) | 1 << (0x3A - 0x20))   # as seed 1's endgame save has it
        R.answer("save")
        p.run(90)
        HG.to_him(R, HG.HAMMER_X)
        _talks(R, tb, ("T1", "T2"), lambda: (p.run(20), HG.to_him(R, HG.HAMMER_X)))
        # C: a soft reset and Continue from the landing's save (the lead's other case), and his first talk there
        R.res["C_reset"] = AP.soft_reset(p, "aria", "C the soft reset", R.P)
        AP.screen_files(p)
        AP.choose(p, "A")
        R.res["C_continue"] = AP.launch(p, "aria", "C Continue", R.P)
        p.run(90)
        HG.to_him(R, HG.HAMMER_X)
        K = Talks(R, tb)
        entry = K.entry()
        R.res["C_entry"] = entry
        if not entry or not entry["busy"]:
            R.want(False, "C: no Hammer, or no music on player 0 after the Continue: %r" % (entry,))
        else:
            f, P = K.judge(K.talk("T3"), entry)
            R.P.extend(P)
            _record(R, "T3", f)
            t.shot(os.path.join(R.out, "T3-after.png"))
            if hero == "samus":
                _samus_sounds(R, K, entry)
    finally:
        t.close()
    return R.finish()


def _to_x(R, x):
    t, p = R.t, R.p
    for _ in range(300):
        now = G.sx(t.read(G.PX, 16))
        if abs(now - x) <= 2:
            break
        p.keys("LEFT" if now > x else "RIGHT")
        p.run(1)
    p.keys("none")
    p.run(20)


def _samus_sounds(R, K, entry):
    """Her own sounds on player 1 above his priority (hero_sound's kit given: Screw Attack, bombs, morph ball).
    R: from x 100, a spin jump left at him (LEFT+A), UP on its 8th and 9th frames: his talk begins in the air while her
    Screw Attack (Fusion 0x70, 56 on Aria's scale) holds player 1, which refuses his song. X: beside him, DOWN, DOWN
    (the ball), B (his talk begins and the bomb is set): its blast (Fusion 0xDE, 66) takes player 1 during his lines."""
    t = R.t
    for i, v in enumerate(HS.KIT):
        t.write(HS.SB + (HS.F_EQUIP - 0x03000000) + i, 8, v)
    _to_x(R, HG.HAMMER_X + 36)
    f, P = K.judge(K.talk("R", ["LEFT+A"] * 8 + ["UP+LEFT+A"] * 2 + ["LEFT+A"] * 10), entry)
    held = f["p1_at_talk"]
    if not (held and held[0].startswith("fusion") and (held[1] or 0) > HIS_PRIO and held[2]):
        P.append("R: when his talk began player 1 was not busy with a sound of hers above his priority %d: %r"
                 % (HIS_PRIO, held))
    R.P.extend(P)
    _record(R, "R", f)
    HG.to_him(R, HG.HAMMER_X)
    f, P = K.judge(K.talk("X", ["DOWN"] * 4 + ["none"] * 4 + ["DOWN"] * 4 + ["none"] * 30 + ["B"] * 4), entry)
    if not any(pr > HIS_PRIO for _, pr in f["her_on_p1"]):
        P.append("X: no sound of hers above his priority was started on player 1 during his talk: %r"
                 % (f["her_on_p1"],))
    R.P.extend(P)
    _record(R, "X", f)


CHECKS = {"hammer-music-00": room_00, "hammer-music-samus": lambda: garden("samus"),
          "hammer-music-soma": lambda: garden("soma")}
