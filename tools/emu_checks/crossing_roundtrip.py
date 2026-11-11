"""Integration checks (M1 crossing prototype, stage 3): real crossings between the two engines, both hook units applied.

Every image here is built with --units all (kernel, Fusion unit, Aria unit), exactly as the default build and the demo
image (`make demo`). Everything runs in the headless runner (mGBA 0.10.5, HLE BIOS); nothing here says anything about
hardware. Design, results and the meaning of every number: docs/design/m1-crossing-prototype.md, part A.

crossing-roundtrip-fusion  The demo image (power-on straight into fusion/s1-west-tube). One emulator session, five
                           cycles of: Samus walks LEFT into the Sector 1 west tube -> crossing -> Soma in Dance Hall
                           transition room 03-23 (LEFT still held) -> LEFT through the ordinary door 0 into 03-13 (the
                           Dance Hall) -> RIGHT back into 03-23 -> RIGHT through door 1 -> crossing -> Samus in the tube
                           room (RIGHT still held). Ten crossings.
crossing-roundtrip-aria    The same circuit starting on the Aria side (power-on straight into aria/dance-hall-03-23).
                           Both measure, for every crossing and every frame from the exit trigger to the first lit frame
                           of the arrival (each frame screenshotted, 100 % sampling): the fade-out, the black frames from
                           the last lit frame of the outgoing room to the first lit frame of the arrival, the frames until
                           the hero responds to the held direction; they assert that the first lit frame after the black
                           is the arrival room in game (no logo, title, file select, menu or prompt in between, game modes
                           sampled every frame), that the readable display and sound registers at the response frame
                           equal those of a power-on arrival into the same room (a separate reference session), and that
                           cycles 2-5 are identical: the same frame counts, and the same EWRAM, IWRAM, VRAM, palette and
                           OAM at each response frame (stack residue tolerated).
crossing-held-keys         The demo image. Crossings with L+R held together with the walking direction, both ways (and
                           the direction-only case is the round trips above): no game mode outside play (Fusion: no
                           erase-all-saves prompt, no pause; Aria: no front-end mode, no menu state that a plain crossing
                           does not show), and no stuck input: with every key released the hero stands still for 30
                           frames, and a fresh press of the direction moves him again.
"""
import hashlib
import json
import os
import zlib
import struct

from . import _common as C
from . import aria_crossing as A
from . import fusion_crossing as F

# ---------------------------------------------------------------- the lead's example, from crossings/

FUSION_TUBE = "s1-west-tube"           # fusion arrival and exit
ARIA_HALL = "dance-hall-03-23"         # aria arrival and exit
ROOM_0313 = 0x085147D0                 # Dance Hall 03-13 (vanilla), the room behind 03-23's ordinary door 0
DEMO_ARRIVAL = "fusion:" + FUSION_TUBE  # must match the Makefile's demo target
CYCLES = 5
MAX_CROSS = 200                        # frames from pressing towards the exit to the response (measured: under 80)
MAX_WALK = 600
STILL_FRAMES = 30
# The lead's budget: a crossing "may take about one second of fade" (00-lead-directives). A crossing whose black lasts longer than this
# fails, so a slow-down cannot pass just because it repeats identically every cycle (measured: 35 and 25 frames).
BLACK_BUDGET = 60

# Readable registers that must equal a power-on arrival's at the response frame (display and sound; DMA/timer/IRQ
# control as well, since a leftover DMA or timer would feed the sound FIFOs).
# Fusion's sound mixer (gMusicInfo 0x030019D0, mf linker.ld / include/structs/audio.h): from its frame counter at
# +0x10 to the end of the struct (gUnk_300343c follows it). Between arrivals the mixer runs one PCM mixing step earlier or later (stage-1
# finding 5.2: the phase of the sound FIFO and its DMA requests, state software cannot read), and once the room's
# music plays, the track's channel state and the mixed samples are shifted with it. Tolerated in the cycle
# comparison and counted ("ignored"); the counter word is reported per cycle. Everything else must be identical.
FUSION_MIXER_PHASE = (0x030019E0, 0x0300343C)
# Fusion's EWRAM mirror of its most-recent-file block (chip 0x7000-0x703F, mirrored at 0x02038000 + offset). With the
# kernel's save layer the chip is no longer wiped by Aria at each crossing, so the write counter Fusion keeps in that
# block (SramWrite_MostRecentSaveFile 0x08080068, called by RoomReset on a file's first room, which every arrival is)
# now goes up by one per arrival, as it does in vanilla per new-game start. Measured: words 0x0203F000 and 0x0203F004
# change by one step per cycle. Tolerated and counted; docs/design/m1-shared-save.md. Only those two words (chip
# 0x7000-0x7007) are tolerated: the rest of the block must stay identical (narrowed at integration, section 16).
FUSION_RECENT_FILE_MIRROR = (0x0203F000, 0x0203F008)
# Aria's play time (cvaos unk_60.inGameTimer, part of the save slot). Since the Aria track's live copy (stage 2 of
# "progress survives a crossing", docs/design/m1-aria-track.md section 11) Soma resumes at each arrival from the state
# he left with, so the play time carries over and is a little higher at every cycle; it is the only Aria word that
# differed between cycles when this was added. Tolerated in the comparison, and it must rise from cycle to cycle.
ARIA_PLAY_TIME = (0x020000AC, 0x020000B0)
# Fusion's in-game timer (gInGameTimer: hours, minutes, seconds, frames) and the parts of Fusion's EWRAM mirror of the
# chip that hold live copies. Since the Fusion track's live copy (m1-fusion-track.md section 14) Samus resumes at each
# arrival from the state she left with, so her timer carries over and rises; the mirror of file A's two slots holds
# the live copy (its timer and checksum words change), and the mirror of file C's slots is Fusion's view of Aria's and
# the kernel's rows (Aria's live copy, the directory's sequence number). Measured: these were the only Fusion words
# that differed between cycles when this was added. Tolerated; the timer must rise from cycle to cycle.
FUSION_IN_GAME_TIMER = (0x03000138, 0x0300013C)
FUSION_LIVE_MIRRORS = [(0x02038200, 0x0203A600), (0x0203CA00, 0x0203F000)]
COMPARED_IO = [n for n, _ in C.IO_REGS if n not in ("DISPSTAT",)]


def fast_black(path):
    """True if every pixel of the runner's screenshot (8-bit RGB PNG, stored deflate) is #000000.
    A PNG row whose filtered bytes are all zero decodes to all zero under every filter when the rows above are zero
    too, and an all-zero image filters to all-zero bytes; so the image is black iff every non-filter byte is 0."""
    with open(path, "rb") as f:
        data = f.read()
    pos, idat, w, h = 8, [], 0, 0
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        if typ == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", data[pos + 8:pos + 18])
            if depth != 8 or ctype != 2:
                raise ValueError("unexpected PNG format")
        elif typ == b"IDAT":
            idat.append(data[pos + 8:pos + 8 + n])
        pos += 12 + n
    raw = zlib.decompress(b"".join(idat))
    s = w * 3
    return all(not raw[y * (s + 1) + 1:(y + 1) * (s + 1)].strip(b"\0") for y in range(h))


def fusion_arrival(name):
    arr, _, _ = F.fusion_crossings()
    for local, a in arr.items():
        if a["name"] == name:
            return dict(a, local=local, id=local)
    raise RuntimeError("no Fusion arrival %r" % name)


def link_of(exit_ref):
    with open(os.path.join(C.projconfig.ROOT, "crossings", "links.json"), encoding="utf-8") as f:
        for ln in json.load(f)["links"]:
            if ln["exit"] == exit_ref:
                return ln["arrival"]
    return None


def lead_pair():
    """The two linked arrivals of the lead's example, read from crossings/ (fails loudly if links.json changed)."""
    fa = fusion_arrival(FUSION_TUBE)
    aa = A.arrival_record(ARIA_HALL)
    problems = []
    if link_of("fusion/" + FUSION_TUBE) != "aria/" + ARIA_HALL:
        problems.append("links.json: fusion/%s does not lead to aria/%s" % (FUSION_TUBE, ARIA_HALL))
    if link_of("aria/" + ARIA_HALL) != "fusion/" + FUSION_TUBE:
        problems.append("links.json: aria/%s does not lead to fusion/%s" % (ARIA_HALL, FUSION_TUBE))
    return fa, aa, problems


# ---------------------------------------------------------------- one emulator session

class Rig:
    """A runner session with per-frame sampling of both engines' state (only the running engine's values mean
    anything) and the token."""

    def __init__(self, img, out, tag):
        self.r = C.Runner(img, aos=False)
        self.out, self.tag = out, tag
        self.L = C.layout.load()

    def sample(self):
        r = self.r
        s = {"frame": r.frame()}
        _, aid, ok = C.read_token(r)
        s["token"] = aid if ok else None
        s["f_mode"], s["f_sub1"] = r.read(F.RAM["mode"][0], 16), r.read(F.RAM["sub1"][0], 16)
        s["f_area"], s["f_room"] = r.read(F.RAM["area"][0], 8), r.read(F.RAM["room"][0], 8)
        s["f_x"], s["f_exit"] = r.read(F.RAM["x"][0], 16), r.read(F.RAM["xing_exit"][0], 32)
        s["a_gs"], s["a_menu"], s["a_frame"] = r.read(C.A_GS, 8), r.read(C.A_MENU, 8), r.read(C.A_FRAME)
        s["a_room"] = r.read(C.A_ROOM)
        s["a_prio"], s["a_pupd"], s["a_hp"] = r.read(A.A_PRIO, 8) >> 2, r.read(C.A_PUPD), r.read(C.A_HP, 16)
        s["a_x"] = A.sx(r.read(A.P + 0x42, 16)) + r.read(A.A_CAM_X, 16)
        return s

    def step(self, shoot=False):
        self.r.run(1)
        s = self.sample()
        if shoot:
            p = os.path.join(self.out, "%s-%05d.png" % (self.tag, s["frame"]))
            self.r.shot(p)
            s["black"] = fast_black(p)
            s["shot"] = p
        return s

    def close(self):
        return self.r.close().get("result")


def a_controllable(s, room):
    return (s["a_gs"] == A.GS_IN_GAME and s["a_menu"] == 1 and s["a_prio"] == 0 and s["a_pupd"] != 0
            and s["a_hp"] > 0 and s["a_room"] == room)


def cross(rig, key, src, want_id, arrival, keep_shots=False, after_trigger=None):
    """Hold `key` from a controllable hero in the room of the exit until the hero has crossed and responds to the held
    key in the arrival. src is 'fusion' or 'aria'; arrival is the arrival record (Fusion or Aria). Returns (facts,
    problems). Every frame from the first frame of this call up to the first lit frame after the black is
    screenshotted (only the last lit, first black, hand-over and first lit frames are kept, unless keep_shots).
    With after_trigger (keys without a direction, e.g. 'L+R'), those keys replace `key` from the exit trigger on, and
    the call ends at the first frame the hero is ready in the arrival room (no movement is expected)."""
    r = rig.r
    dst = "aria" if want_id & 0x8000 else "fusion"
    aria_room = A.image_room(arrival["room"]) if dst == "aria" else None
    res, problems = {"from": src, "to": dst, "key": key, "arrival_id": "0x%04X" % want_id}, []
    r.keys(key)
    first_frame = r.frame() + 1
    trig = black0 = ho = lit = resp = None
    last_lit = None
    base_x = None
    modes = []                       # target-engine modes seen after the hand-over, sampled every frame
    token_taken = None
    lit_state = None
    for _ in range(MAX_CROSS):
        shooting = lit is None
        s = rig.step(shoot=shooting)
        fr = s["frame"]
        # exit trigger: Fusion's unit flag; Aria's door-transition menu state
        if trig is None and ((src == "fusion" and s["f_exit"]) or (src == "aria" and s["a_menu"] == 3)):
            trig = fr
            if after_trigger:
                r.keys(after_trigger)
        # the hand-over: the token is sampled at the frame's end, so the hand-over ran during this frame (and the
        # target's start-up drew the rest of it)
        if ho is None and s["token"] is not None:
            ho = fr
            res["token_at_handover"] = "0x%04X" % s["token"]
            if s["token"] != want_id:
                problems.append("hand-over named 0x%04X, expected 0x%04X" % (s["token"], want_id))
        if shooting:
            if not s["black"]:
                if black0 is None:
                    last_lit = fr
                else:
                    lit, lit_state = fr, s
                    if ho is None:
                        problems.append("lit frame %d after the screen went black but before the hand-over" % fr)
            elif trig is not None and black0 is None:
                black0 = fr
        if ho is not None and fr > ho and token_taken is None and s["token"] is None:
            token_taken = fr
        if ho is not None and fr > ho:
            if dst == "fusion" and token_taken is not None:
                modes.append(s["f_mode"])
            if dst == "aria" and s["a_frame"] > 0:
                modes.append((s["a_gs"], s["a_menu"]))
        # response: the hero's position changes under the held key, in the arrival room, in play
        if lit is not None and resp is None:
            if dst == "fusion":
                inroom = (token_taken is not None and s["f_mode"] == F.IN_GAME and s["f_area"] == arrival["area"]
                          and s["f_room"] == arrival["room"] and s["f_sub1"] == F.SUB_PLAYING)
                if inroom and after_trigger:
                    resp = fr
                elif inroom and base_x is None:
                    base_x = s["f_x"]
                elif inroom and s["f_x"] != base_x:
                    resp = fr
                    res["moved_px"] = (s["f_x"] - base_x) / 4.0
            else:
                if a_controllable(s, aria_room) and base_x is None:
                    base_x = s["a_x"]
                    res["controllable_frame"] = fr
                    if after_trigger:
                        resp = fr
                elif base_x is not None and s["a_x"] != base_x and s["a_room"] == aria_room:
                    resp = fr
                    res["moved_px"] = s["a_x"] - base_x
        if resp is not None:
            break
    # tidy the screenshots: keep the last lit outgoing frame, the first black, the hand-over and the first lit frame
    keep = {last_lit, black0, ho, lit}
    for fn in os.listdir(rig.out):
        if fn.startswith(rig.tag + "-") and fn.endswith(".png"):
            try:
                n = int(fn[len(rig.tag) + 1:-4])
            except ValueError:
                continue
            if n >= first_frame and n not in keep and not keep_shots:
                os.remove(os.path.join(rig.out, fn))
    res.update({"trigger_frame": trig, "last_lit_frame": last_lit, "first_black_frame": black0, "handover_frame": ho,
                "first_lit_frame": lit, "response_frame": resp, "token_taken_frame": token_taken})
    if None in (trig, black0, ho, lit, resp) or last_lit is None:
        problems.append("crossing incomplete: %r" % {k: res[k] for k in ("trigger_frame", "first_black_frame",
                                                                           "handover_frame", "first_lit_frame",
                                                                           "response_frame")})
        res["problems"] = problems
        return res, problems
    # what the first lit frame shows: must already be the arrival room in game
    if dst == "fusion":
        ok = (token_taken is not None and lit_state["f_mode"] == F.IN_GAME and lit_state["f_area"] == arrival["area"]
              and lit_state["f_room"] == arrival["room"])
        res["modes_after_handover"] = sorted(set(modes))
        if set(modes) - {F.IN_GAME}:
            problems.append("Fusion left play during the arrival (game modes %s; 0 title, 3 pause, 6 erase prompt, "
                            "7 file select)" % sorted(set(modes)))
    else:
        ok = lit_state["a_gs"] == A.GS_IN_GAME and lit_state["a_frame"] > 0 and lit_state["a_room"] == aria_room
        seen = sorted(set(modes))
        res["modes_after_handover"] = [list(x) for x in seen]
        if any(g in A.GS_FRONT_END for g, _ in seen):
            problems.append("Aria ran a front-end game mode during the arrival: %s" % seen)
    if not ok:
        problems.append("the first lit frame after the black is not the arrival room in game")
    res["frames"] = {
        "fade_out": black0 - trig,                       # exit trigger to the first all-black frame
        "black": lit - black0,                           # all-black frames shown (last lit + 1 .. first lit - 1)
        "last_lit_to_first_lit": lit - last_lit,
        "trigger_to_handover": ho - trig,
        "handover_to_entry_hook": token_taken - ho,      # the target's start-up until its entry hook took the token
        "handover_to_first_lit": lit - ho,
        "first_lit_to_response": resp - lit,
        "handover_to_response": resp - ho,
        "trigger_to_response": resp - trig,
    }
    if res["frames"]["black"] > BLACK_BUDGET:
        problems.append("%d black frames, over the budget of %d" % (res["frames"]["black"], BLACK_BUDGET))
    if dst == "aria":
        res["frames"]["handover_to_controllable"] = res["controllable_frame"] - ho
    if after_trigger:
        res["key_after_trigger"] = after_trigger
        res["response_frame_note"] = "no direction held: response_frame is the first frame the hero is ready"
    elif res["moved_px"] * (-1 if key.startswith("LEFT") else 1) <= 0:
        problems.append("the hero moved the wrong way (%r px under %s)" % (res["moved_px"], key))
    io = C.io_snapshot(r)
    res["io_at_response"] = {k: "0x%04X" % io[k] for k in COMPARED_IO}
    res["music_at_response"] = music(r, dst)
    if dst == "fusion" and not res["music_at_response"]["fusion_music_track"]:
        problems.append("Fusion arrival: no music track started (src/fusion/crossing.c queues the room's track)")
    res["problems"] = problems
    return res, problems


def music(r, engine):
    """Recorded only: Fusion's gMusicInfo.musicTrack (0x030019EC, mf include/structs/audio.h); Aria's m4a player 0
    song header and status (0x03005360/4, as aria_crossing.py records them)."""
    if engine == "fusion":
        return {"fusion_music_track": r.read(0x030019EC, 16)}
    return {"aria_song_header": "0x%08X" % r.read(0x03005360), "aria_status": "0x%08X" % r.read(0x03005364)}


def checkpoint(rig, out, cycle, name):
    d = os.path.join(out, "cycle%d" % cycle)
    os.makedirs(d, exist_ok=True)
    rig.r.checkpoint(d, name)


def walk_aria(rig, key, room, maxf=MAX_WALK):
    """Hold key until Soma is controllable in `room` (image address) after at least one door transition.
    Returns (frames in the door-transition menu state 3, as vanilla is measured; frames from the trigger until
    controllable) or (None, None)."""
    rig.r.keys(key)
    t0 = t1 = None
    for _ in range(maxf):
        s = rig.step()
        if t0 is None and s["a_menu"] == 3:
            t0 = s["frame"]
        if t0 is not None and t1 is None and s["a_menu"] != 3:
            t1 = s["frame"]
        if t1 is not None and a_controllable(s, room):
            return t1 - t0, s["frame"] - t0
    return None, None


def arrive_cold(rig, src_dst, arrival, key):
    """Power-on with a built-in arrival: hold `key` until the hero responds. Returns (facts, problems)."""
    r = rig.r
    r.keys(key)
    base = None
    for _ in range(300):
        s = rig.step()
        if src_dst == "fusion":
            if s["f_mode"] == F.IN_GAME and s["f_room"] == arrival["room"] and s["f_sub1"] == F.SUB_PLAYING:
                if base is None:
                    base = s["f_x"]
                elif s["f_x"] != base:
                    break
        else:
            room = A.image_room(arrival["room"])
            if base is None and a_controllable(s, room):
                base = s["a_x"]
            elif base is not None and s["a_x"] != base:
                break
    else:
        return {"response_frame": None}, ["power-on arrival: hero never responded"]
    io = C.io_snapshot(r)
    return {"response_frame": s["frame"], "io_at_response": {k: "0x%04X" % io[k] for k in COMPARED_IO}}, []


def reference_io(img_arrival, src_dst, arrival, key, out, base=None):
    """Readable registers at the response frame of a power-on arrival into `arrival` (a session of its own)."""
    img, _ = C.build_variant("xing-ref-" + src_dst + C.base_suffix(base), units="all", cold_boot_arrival=img_arrival,
                             **C.base_opts(base))
    rig = Rig(img, out, "ref-" + src_dst)
    try:
        res, problems = arrive_cold(rig, src_dst, arrival, key)
        res["fail"] = rig.r.fail
    finally:
        res["report"] = rig.close()
    return res, problems


def io_diff(a, b):
    return {k: [a[k], b[k]] for k in a if a[k] != b[k]}


# ---------------------------------------------------------------- the round trips

def roundtrip(check, start, base=None):
    """base: the Fusion base of every image (None = the default, vanilla; m1-mars-base.md runs it on mars)."""
    out = C.out_dir(check)
    fa, aa, problems = lead_pair()
    res = {"start": start, "cycles": CYCLES}
    if problems:
        return False, {"problems": problems}
    a_room, room_0313 = A.image_room(aa["room"]), A.image_room(ROOM_0313)
    refs = {}
    refs["fusion"], p = reference_io(DEMO_ARRIVAL, "fusion", fa, "RIGHT", out, base)
    problems += ["reference fusion: " + x for x in p]
    refs["aria"], p = reference_io("aria:" + ARIA_HALL, "aria", aa, "LEFT", out, base)
    problems += ["reference aria: " + x for x in p]
    res["reference_power_on_arrivals"] = refs
    if problems:
        res["problems"] = problems
        return False, res
    img, _ = C.build_variant("xing-start-" + start + C.base_suffix(base), units="all",
                             cold_boot_arrival=DEMO_ARRIVAL if start == "fusion" else "aria:" + ARIA_HALL,
                             **C.base_opts(base))
    rig = Rig(img, out, "x")
    with open(img, "rb") as f:
        res["image_sha1"] = hashlib.sha1(f.read()).hexdigest()
    cycles = []
    try:
        first, p = arrive_cold(rig, start, fa if start == "fusion" else aa, "RIGHT" if start == "fusion" else "LEFT")
        res["power_on_arrival"] = {"response_frame": first["response_frame"]}
        problems += ["power-on arrival: " + x for x in p]
        for c in range(1, CYCLES + 1):
            if problems:
                break
            cy = {}
            order = ("fusion", "aria") if start == "fusion" else ("aria", "fusion")
            for leg in order:
                if leg == "fusion":
                    # Samus walks LEFT into the tube; Soma arrives in 03-23 with LEFT still held.
                    x, p = cross(rig, "LEFT", "fusion", aa["id"], aa)
                    cy["fusion_to_aria"] = x
                    problems += ["cycle %d F->A: %s" % (c, m) for m in p]
                    if p:
                        break
                    checkpoint(rig, out, c, "in-aria")
                else:
                    # The ordinary door: LEFT through 03-23 door 0 into 03-13, then RIGHT back into 03-23.
                    t, tc = walk_aria(rig, "LEFT", room_0313)
                    cy["ordinary_door_0323_to_0313"] = {"door_state_frames": t, "trigger_to_controllable": tc}
                    t2, tc2 = walk_aria(rig, "RIGHT", a_room)
                    cy["ordinary_door_0313_to_0323"] = {"door_state_frames": t2, "trigger_to_controllable": tc2}
                    if t is None or t2 is None:
                        problems.append("cycle %d: the ordinary door 03-23 <-> 03-13 did not work (%r, %r)"
                                        % (c, t, t2))
                        break
                    for k, v in (("0323->0313", t), ("0313->0323", t2)):
                        if not 11 <= v <= 15:
                            problems.append("cycle %d: door %s took %d frames (vanilla 11-15)" % (c, k, v))
                    # Soma walks RIGHT through door 1; Samus arrives in the tube room with RIGHT still held.
                    x, p = cross(rig, "RIGHT", "aria", fa["id"], fa)
                    cy["aria_to_fusion"] = x
                    problems += ["cycle %d A->F: %s" % (c, m) for m in p]
                    if p:
                        break
                    checkpoint(rig, out, c, "in-fusion")
            cycles.append(cy)
        res["fail"] = rig.r.fail
        if rig.r.fail:
            problems.append("runner watchdog: %s" % rig.r.fail)
    finally:
        res["report"] = rig.close()
    res["cycle_results"] = cycles
    # registers left over? compare with the power-on arrivals into the same rooms
    for i, cy in enumerate(cycles, 1):
        for leg, ref in (("fusion_to_aria", "aria"), ("aria_to_fusion", "fusion")):
            if leg in cy and "io_at_response" in cy[leg]:
                d = io_diff(refs[ref]["io_at_response"], cy[leg]["io_at_response"])
                cy[leg]["io_differs_from_power_on_arrival"] = d
                if d:
                    problems.append("cycle %d %s: registers differ from a power-on arrival: %r" % (i, leg, d))
    # no divergence between cycles: frame counts, and RAM and video memory at the checkpoints of cycles 2-5
    if len(cycles) == CYCLES and not problems:
        legs = ("fusion_to_aria", "aria_to_fusion")
        res["frame_counts_by_cycle"] = {leg: [cy[leg]["frames"] for cy in cycles] for leg in legs}
        for leg in legs:
            fc = res["frame_counts_by_cycle"][leg]
            if any(f != fc[1] for f in fc[1:]):
                problems.append("%s: frame counts differ between cycles 2-%d: %r" % (leg, CYCLES, fc))
        res["memory_vs_cycle2"] = {}
        for c in range(1, CYCLES + 1):
            for cp in ("in-aria", "in-fusion"):
                ign = [C.STACK_RESIDUE] + ([FUSION_MIXER_PHASE, FUSION_RECENT_FILE_MIRROR, FUSION_IN_GAME_TIMER]
                                           + FUSION_LIVE_MIRRORS if cp == "in-fusion" else [ARIA_PLAY_TIME])
                d = C.diff_checkpoint(os.path.join(out, "cycle2"), os.path.join(out, "cycle%d" % c), cp, 0,
                                      ignore=ign)
                res["memory_vs_cycle2"]["cycle%d %s" % (c, cp)] = d
                if c >= 2 and not C.diff_clean(d):
                    problems.append("cycle %d %s: RAM or video memory differs from cycle 2" % (c, cp))
        res["fusion_mixer_phase_word_by_cycle"] = [
            "0x%08X" % struct.unpack_from("<I", open(os.path.join(out, "cycle%d" % c, "in-fusion-iwram.bin"), "rb")
                                         .read(), FUSION_MIXER_PHASE[0] - 0x03000000)[0]
            for c in range(1, CYCLES + 1)]
        res["aria_play_time_by_cycle"] = [
            struct.unpack_from("<I", open(os.path.join(out, "cycle%d" % c, "in-aria-ewram.bin"), "rb").read(),
                               ARIA_PLAY_TIME[0] - 0x02000000)[0] for c in range(1, CYCLES + 1)]
        pt = res["aria_play_time_by_cycle"]
        if any(b <= a for a, b in zip(pt, pt[1:])):
            problems.append("Aria's play time does not carry over and rise from cycle to cycle: %r" % pt)
        res["fusion_in_game_timer_by_cycle"] = [
            int.from_bytes(open(os.path.join(out, "cycle%d" % c, "in-fusion-iwram.bin"), "rb").read()[
                FUSION_IN_GAME_TIMER[0] - 0x03000000:FUSION_IN_GAME_TIMER[1] - 0x03000000], "big")
            for c in range(1, CYCLES + 1)]
        ft = res["fusion_in_game_timer_by_cycle"]
        if any(b <= a for a, b in zip(ft, ft[1:])):
            problems.append("Fusion's in-game timer does not carry over and rise from cycle to cycle: %r" % ft)
        res["summary"] = summarise(cycles)
    res["problems"] = problems
    return not problems, res


def summarise(cycles):
    out = {}
    for leg in ("fusion_to_aria", "aria_to_fusion"):
        fr = [cy[leg]["frames"] for cy in cycles if leg in cy]
        out[leg] = {k: sorted({f[k] for f in fr}) for k in fr[0]}
    return out


def roundtrip_fusion():
    return roundtrip("crossing-roundtrip-fusion", "fusion")


def roundtrip_aria():
    return roundtrip("crossing-roundtrip-aria", "aria")


# ---------------------------------------------------------------- held keys

def stand_still_then_respond(rig, engine, key):
    """Release every key; the hero must not move for STILL_FRAMES frames; then a fresh press of `key` must move him.
    Returns (facts, problems)."""
    r = rig.r
    r.keys("0x0")
    for _ in range(10):         # let a running stop (Fusion decelerates over a few frames)
        rig.step()
    s0 = rig.step()
    xs = [s0["f_x"] if engine == "fusion" else s0["a_x"]]
    states = set()
    for _ in range(STILL_FRAMES):
        s = rig.step()
        xs.append(s["f_x"] if engine == "fusion" else s["a_x"])
        states.add(s["f_mode"] if engine == "fusion" else (s["a_gs"], s["a_menu"]))
    res = {"x_while_released": [min(xs), max(xs)], "states_while_released": sorted(states, key=str)}
    problems = []
    if min(xs) != max(xs):
        problems.append("%s: the hero moves with no key held (stuck input?)" % engine)
    r.keys(key)
    moved = None
    for i in range(30):
        s = rig.step()
        x = s["f_x"] if engine == "fusion" else s["a_x"]
        if x != xs[-1]:
            moved = i + 1
            break
    r.keys("0x0")
    res["fresh_press_moved_after_frames"] = moved
    if moved is None:
        problems.append("%s: a fresh press of %s does not move the hero" % (engine, key))
    return res, problems


def held_keys(check="crossing-held-keys", base=None):
    out = C.out_dir(check)
    fa, aa, problems = lead_pair()
    if problems:
        return False, {"problems": problems}
    img, _ = C.build_variant("xing-start-fusion" + C.base_suffix(base), units="all", cold_boot_arrival=DEMO_ARRIVAL,
                             **C.base_opts(base))
    rig = Rig(img, out, "k")
    res = {}
    try:
        first, p = arrive_cold(rig, "fusion", fa, "RIGHT")
        problems += p
        if not problems:
            x, p = cross(rig, "LEFT+L+R", "fusion", aa["id"], aa)
            res["fusion_to_aria_LEFT_L_R"] = x
            problems += ["F->A with L+R: " + m for m in p]
        if not problems:
            x, p = stand_still_then_respond(rig, "aria", "LEFT")
            res["aria_after_L_R"] = x
            problems += p
            # back to the right edge of 03-23, then through door 1 with RIGHT+L+R
            x, p = cross(rig, "RIGHT+L+R", "aria", fa["id"], fa)
            res["aria_to_fusion_RIGHT_L_R"] = x
            problems += ["A->F with L+R: " + m for m in p]
        if not problems:
            x, p = stand_still_then_respond(rig, "fusion", "RIGHT")
            res["fusion_after_L_R"] = x
            problems += p
        # The same with only L+R held from the exit trigger on (the player lets go of the direction in the black):
        # into Fusion this is exactly the case of its erase-all-saves prompt (newly pressed keys == L+R).
        if not problems:
            x, p = cross(rig, "LEFT+L+R", "fusion", aa["id"], aa, after_trigger="L+R")
            res["fusion_to_aria_L_R_only"] = x
            problems += ["F->A with only L+R in the black: " + m for m in p]
        if not problems:
            x, p = stand_still_then_respond(rig, "aria", "LEFT")
            res["aria_after_L_R_only"] = x
            problems += p
        if not problems:
            x, p = cross(rig, "RIGHT+L+R", "aria", fa["id"], fa, after_trigger="L+R")
            res["aria_to_fusion_L_R_only"] = x
            problems += ["A->F with only L+R in the black: " + m for m in p]
        if not problems:
            x, p = stand_still_then_respond(rig, "fusion", "RIGHT")
            res["fusion_after_L_R_only"] = x
            problems += p
        res["fail"] = rig.r.fail
        if rig.r.fail:
            problems.append("runner watchdog: %s" % rig.r.fail)
    finally:
        res["report"] = rig.close()
    # Aria: the (game mode, menu state) pairs seen with L+R held must be among those of a plain crossing
    # (game mode, menu state) pairs a plain crossing into 03-23 shows after Aria's first main-loop pass (measured in
    # crossing-roundtrip-*: 4/0 while the room loads and fades in, 4/1 in play)
    plain = {(A.GS_IN_GAME, 0), (A.GS_IN_GAME, 1)}
    seen = set()
    for leg in ("fusion_to_aria_LEFT_L_R", "fusion_to_aria_L_R_only"):
        seen |= {tuple(m) for m in res.get(leg, {}).get("modes_after_handover", [])}
    res["aria_modes_outside_a_plain_crossing"] = sorted(seen - plain)
    if seen - plain:
        problems.append("Aria showed modes a plain crossing does not: %s" % sorted(seen - plain))
    res["problems"] = problems
    return not problems, res


CHECKS = {
    "crossing-roundtrip-fusion": roundtrip_fusion,
    "crossing-roundtrip-aria": roundtrip_aria,
    "crossing-held-keys": held_keys,
}
