"""Checks of the combined image built on MARS's base patch (Fusion base "mars", docs/design/m1-mars-base.md).

Every image here is built with --fusion-base mars: MARS 0.14.1's base patch (m4rs.bps) applied to the verified Fusion
ROM at build time, without per-seed data. Without the local patch file (config key MARS_BASE_PATCH) every check here
is reported as SKIP with the reason. Emulator only (mGBA 0.10.5 with its HLE BIOS); nothing here says anything about
hardware. Most checks are the vanilla-based checks run with a base parameter; what they prove is in their own modules.

mars-build       No emulator. The MARS demo image (both units, power-on into fusion/s1-west-tube): its Fusion region
                 equals the MARS base ROM (whose SHA-1 layout.json records) except at the patch sites the build reports
                 and the header word; the MARS-only patches fusion-mars-exit-pos, fusion-mars-tank-index and
                 fusion-mars-reveal-slot are applied and the vanilla-only fusion-roomreset-keep-door is not (MARS's own bytes stay at 0x08064B80); every guarded Fusion site of
                 the vanilla image is also patched in the MARS image except that one; crossings/fusion.json holds
                 against MARS's door tables (tools/fusion_doors.py check on the MARS ROM).
mars-arrival     The MARS demo image at power-on: every frame black until the tube room fades in; Samus in area 1 room
                 49 at door 107's exit, standing, facing right, in game, with MARS's fresh state (energy 99/99,
                 missiles 0, security bits 1, maps 0x7F, event 0) instead of the record's vanilla story fields; no game
                 mode outside play, no movement lock (a message box or navigation would set one); she responds to
                 RIGHT; the unit's RAM slice is back to zero. Then LEFT into the tube: the hand-over names 0x8001 and
                 the last Fusion frame is black.
mars-roundtrip   crossing_roundtrip.roundtrip on the MARS images: five cycles tube -> 03-23 -> 03-13 -> 03-23 -> tube,
                 every crossing black only and within the budget, cycles 2-5 identical in frame counts and memory.
mars-held-keys   crossing_roundtrip.held_keys on the MARS demo image (L+R held through crossings both ways).
mars-progress    crossing_progress.crossing_progress on the MARS images: committed saves by both games' own code
                 (Fusion's on MARS's new game), five cycles with progress kept on both sides, every store owned, every
                 chip load from RAM, committed copies untouched, a power cycle forgets the copies (D3), both games'
                 file selects load their committed saves.
mars-ownership   save_ownership.save_ownership on the MARS images: three chips, six crossings each, F1 drops nothing,
                 F3's file C mirror, and four hand-overs through normal boots.
mars-station     How far Samus gets from the tube room on MARS with the base patch's defaults, through ordinary doors,
                 and back; then the same walk with Morph Ball and Bombs given (poked into RAM, as a seed's starting
                 items would give them): see station_walk().
"""
import hashlib
import json
import os

from . import _common as C
from . import crossing_progress as CP
from . import crossing_roundtrip as R
from . import fusion_crossing as F
from . import save_ownership as SO

BASE = "mars"
DEMO = "xing-start-fusion" + C.base_suffix(BASE)   # the image crossing_roundtrip builds: `make demo-mars` equals it
# MARS's fresh game with the base patch's defaults (ref/mars-fusion-asm src/nonlinear/common.s StartingItems, read
# at 32a9896; measured in mars-arrival): 99 energy, no missiles, security bit 0 only (blue hatches), every map.
MARS_FRESH = {"energy": 99, "max_energy": 99, "missiles": 0, "security_bits": 0x01, "maps": 0x7F, "event": 0}
EQUIP = 0x03001310                  # gEquipment (mf include/structs/samus.h; MARS SamusUpgrades)
PREVENT_MOVEMENT = 0x03001348       # gPreventMovementTimer (a message box or item banner holds Samus with it)


def skipped():
    """None if the MARS base can be built here. Otherwise (None, why) when the patch file is absent (a SKIP: the
    download is optional), or (False, why) when a file is there but is not the recorded one or does not give the
    recorded ROM (a FAIL: a wrong download or release must not make the MARS checks vanish from `make test`)."""
    why = C.base_missing(BASE)
    if not why:
        return None
    import fusion_base
    p = fusion_base.patch_path(BASE)
    if p and os.path.isfile(p):
        return False, {"problems": ["Fusion base %s is configured but unusable: %s" % (BASE, why)]}
    return None, {"skipped": "Fusion base %s is not available: %s" % (BASE, why)}


def demo_image():
    return C.build_variant(DEMO, units="all", cold_boot_arrival=R.DEMO_ARRIVAL, **C.base_opts(BASE))


# ---------------------------------------------------------------- mars-build (no emulator)

def mars_build():
    s = skipped()
    if s:
        return s
    import fusion_base
    res, problems = {}, []
    img_path, info = demo_image()
    van_path, vinfo = C.build_variant("xing-start-fusion", units="all", cold_boot_arrival=R.DEMO_ARRIVAL)
    with open(img_path, "rb") as f:
        img = f.read()
    rom = fusion_base.rom(BASE)
    want = fusion_base.info(BASE)["patch"]["result_sha1"]
    res["image_sha1"] = hashlib.sha1(img).hexdigest()
    res["fusion_base"] = info.get("fusion_base")
    if (info.get("fusion_base") or {}).get("rom_sha1") != want:
        problems.append("the image does not say it was built on the recorded MARS base (%r)" % info.get("fusion_base"))
    fus = [p for p in info["patches"] if p["engine"] == "fusion"]
    names = {p["name"] for p in fus}
    vnames = {p["name"] for p in vinfo["patches"] if p["engine"] == "fusion"}
    res["fusion_sites_mars"] = sorted(names)
    res["vanilla_only"] = sorted(vnames - names)
    res["mars_only"] = sorted(names - vnames)
    if res["vanilla_only"] != ["fusion-roomreset-keep-door"] or res["mars_only"] != ["fusion-mars-exit-pos", "fusion-mars-reveal-slot",
                                                                                      "fusion-mars-tank-index"]:
        # fusion-mars-tank-index: lane P3 of the Soma mode, a tank's own spot on MARS bases (m8-soma-pickups.md 12.5);
        # fusion-mars-reveal-slot: lane P, round 4, a revealed hidden tank drawn from its own spot's slot (21)
        problems.append("site sets differ from the design: vanilla only %r, MARS only %r"
                        % (res["vanilla_only"], res["mars_only"]))
    # every byte of the Fusion region equals the MARS ROM except the reported sites and the header
    allowed = bytearray(len(rom))
    for p in fus:
        o = int(p["image_at"], 16) - 0x08000000
        allowed[o:o + p["bytes"]] = b"\x01" * p["bytes"]
    allowed[0:4] = b"\x01" * 4
    allowed[0xBD] = 1
    bad = [o for o in range(len(rom)) if img[o] != rom[o] and not allowed[o]]
    res["fusion_bytes_outside_sites_differing_from_mars"] = len(bad)
    if bad:
        problems.append("%d Fusion bytes differ from the MARS base outside the patch sites (first 0x%08X)"
                        % (len(bad), 0x08000000 + bad[0]))
    site = lambda a, n: img[a - 0x08000000:a - 0x08000000 + n]  # noqa: E731
    res["keep_door_site_is_mars_bytes"] = site(0x08064B80, 8) == rom[0x64B80:0x64B88]
    exitpos = [p for p in fus if p["name"] == "fusion-mars-exit-pos"]
    res["exit_pos_site_is_a_longjump"] = bool(exitpos) and site(0x08064E38, 2) == bytes.fromhex("0048") \
        and site(0x08064E3A, 2) == bytes.fromhex("0047")
    if not res["keep_door_site_is_mars_bytes"] or not res["exit_pos_site_is_a_longjump"]:
        problems.append("site contents: %r" % {k: res[k] for k in ("keep_door_site_is_mars_bytes",
                                                                   "exit_pos_site_is_a_longjump")})
    # the crossing records against MARS's door tables (the base patch moves no door of the tube room)
    res["crossing_data_against_mars_doors"] = F.fusion_doors.check(rom)
    problems += ["crossings/fusion.json on MARS: " + m for m in res["crossing_data_against_mars_doors"]]
    res["problems"] = problems
    return not problems, res


# ---------------------------------------------------------------- mars-arrival

def mars_arrival():
    s = skipped()
    if s:
        return s
    out = C.out_dir("mars-arrival")
    arr, _, links = F.fusion_crossings()
    a = arr[1]
    img, info = demo_image()
    res, problems = {"arrival": a["name"], "fusion_base": info.get("fusion_base")}, []
    r = C.Runner(img, aos=False)
    try:
        expect = {"event": MARS_FRESH["event"], "security": MARS_FRESH["security_bits"],
                  "energy": MARS_FRESH["energy"]}
        res["arrival_run"], p = F.observe_arrival(r, out, "arrive", 0, a, "RIGHT", cold_boot=True, base=BASE,
                                                  expect=expect)
        problems += p
        st = {"max_energy": r.read(EQUIP + 2, 16), "missiles": r.read(EQUIP + 4, 16),
              "security_bits": r.read(EQUIP + 0x0D, 8), "maps": r.read(EQUIP + 0x0E, 8),
              "prevent_movement_timer": r.read(PREVENT_MOVEMENT, 16)}
        res["mars_state"] = st
        for k in ("max_energy", "missiles", "security_bits", "maps"):
            if st[k] != MARS_FRESH[k]:
                problems.append("%s is %r, MARS's fresh game has %r" % (k, st[k], MARS_FRESH[k]))
        r.keys("none")
        r.run(30)
        res["unit_ram_clear_30_frames_later"] = F.unit_ram_untouched(r)
        if not res["unit_ram_clear_30_frames_later"]:
            problems.append("the unit's RAM slice is not back to zero after the arrival (one-shot flags)")
        mt = [r.read(PREVENT_MOVEMENT, 16)]
        res["prevent_movement_timer_after"] = mt
        if st["prevent_movement_timer"] or any(mt):
            problems.append("a movement lock (message box, banner) is active after the arrival")
        target = F.link_target("s1-west-tube", links)
        x, p, ho = F.walk_to_exit(r, out, "tube", "LEFT", F.resolve_id(target))
        res["exit_run"] = x
        problems += ["exit: " + m for m in p]
        res["fail"] = r.fail
        if r.fail:
            problems.append("runner watchdog: %s" % r.fail)
    finally:
        res["report"] = r.close().get("result")
    res["problems"] = problems
    return not problems, res


# ---------------------------------------------------------------- mars-station

ROOM_TUBE, ROOM_20 = 49, 20
CLIP = (0x0300009C, 0x030000A0)     # gBackgroundsData.pClipDecomp, .clipdataWidth (mf include/structs/bg_clip.h)
# Room 20's way on (block coordinates; clipdata read from RAM, docs/design/m1-mars-base.md section 9): two columns of
# Screw Attack blocks (clip value 0x59; missiles and the beam do not break them, bombs only reveal them, a spin jump
# with Screw Attack breaks them: docs/design/m1-mars-base.md 19.3; the names below date from when they were taken for
# bomb blocks) at x 7-8, rows 6-7, and behind them a passage one block high (rows 6-7 solid, row 8 open) at x 14-18.
BOMB_BLOCKS = [(7, 6), (8, 6), (7, 7), (8, 7)]
BOMB_BLOCK = 0x59
MORPH_PASSAGE = [(x, y) for x in range(14, 19) for y in (6, 7)]


def clip(r, x, y):
    return r.read(r.read(CLIP[0]) + 2 * (y * r.read(CLIP[1], 16) + x), 16)


def walk_shooting(r, key, area, room, maxf):
    """Hold key, shooting every 30 frames, until Fusion is in play in (area, room). Returns the frame or None."""
    for i in range(maxf // 5):
        r.keys(key + ("+B" if i % 6 == 0 else ""))
        r.run(5)
        s = F.sample(r)
        if s["mode"] == F.IN_GAME and s["sub1"] == F.SUB_PLAYING and (s["area"], s["room"]) == (area, room):
            r.keys("none")
            return s["frame"]
    r.keys("none")
    return None


def mars_station():
    """How far the base patch's defaults let Samus go from the tube room, through ordinary doors, and back.
    Pins what was measured (it fails when it changes, so a new base or start state is noticed):
      open:   the tube room's hatch d105 (security level 0, which MARS's default start has: bit 0) into room 20, and
              back through d106; the tube (the crossing, mars-arrival / mars-roundtrip);
      closed: room 20's way on to rooms 0 and 17 (Screw Attack blocks, then a morph-ball passage): with the defaults
              (no Screw Attack, no Morph Ball) a scripted run of running jumps for 300 frames gets no further than the
              blocks.
    Mutation check:mars-station-no-security pokes the security bits to 0 at the arrival: the hatch must stay shut."""
    s = skipped()
    if s:
        return s
    out = C.out_dir("mars-station")
    img, info = demo_image()
    res, problems = {"fusion_base": info.get("fusion_base")}, []
    r = C.Runner(img, aos=False)
    try:
        r.keys("none")
        met, _ = r.until(200, F.RAM["sub1"][0], 16, "==", F.SUB_PLAYING)
        if C.check_mutation("mars-station-no-security"):
            for a in (EQUIP + 0x0D, 0x0300001C):   # gEquipment's security bits and the room's copy of them
                r.cmd("write 0x%X 8 0" % a)
            res["mutation"] = "security bits poked to 0"
        res["start"] = {k: F.sample(r)[k] for k in ("area", "room", "x", "security")}
        fr = walk_shooting(r, "RIGHT", 1, ROOM_20, 900)
        res["tube_room_to_room_20_frame"] = fr
        r.shot(os.path.join(out, "room20.png"))
        if fr is None:
            problems.append("the hatch from the tube room into room 20 did not open (defaults: security bit 0)")
        else:
            res["room_20_door"] = F.sample(r)["door"]
            res["room_20_clip"] = {"bomb_blocks": ["0x%X" % clip(r, x, y) for x, y in BOMB_BLOCKS],
                                   "morph_passage_solid": all(clip(r, x, y) for x, y in MORPH_PASSAGE)}
            far = 0
            for i in range(60):           # running jumps against the way on
                r.keys("RIGHT+A" if i % 4 < 2 else "RIGHT")
                r.run(5)
                far = max(far, F.sample(r)["x"])
            r.keys("none")
            res["furthest_x_in_room_20"] = far
            res["furthest_block"] = far // 64
            res["way_on_closed_with_the_defaults"] = far < BOMB_BLOCKS[0][0] * 64 and \
                all(clip(r, x, y) == BOMB_BLOCK for x, y in BOMB_BLOCKS)
            if not res["way_on_closed_with_the_defaults"]:
                problems.append("room 20's way on is not as pinned (the blocks %r, furthest x %d): the defaults "
                                "changed; update docs/design/m1-mars-base.md section 9" % (res["room_20_clip"], far))
            back = walk_shooting(r, "LEFT", 1, ROOM_TUBE, 900)
            res["room_20_to_tube_room_frame"] = back
            r.shot(os.path.join(out, "back-in-tube-room.png"))
            if back is None:
                problems.append("the way back from room 20 into the tube room did not work")
            else:
                res["back_in_tube_room"] = {k: F.sample(r)[k] for k in ("area", "room", "door", "x", "y")}
        res["fail"] = r.fail
        if r.fail:
            problems.append("runner watchdog: %s" % r.fail)
    finally:
        res["report"] = r.close().get("result")
    res["problems"] = problems
    return not problems, res


# ---------------------------------------------------------------- the reused checks, on MARS

def mars_roundtrip():
    return skipped() or R.roundtrip("mars-roundtrip", "fusion", BASE)


def mars_held_keys():
    return skipped() or R.held_keys("mars-held-keys", BASE)


def mars_progress():
    return skipped() or CP.crossing_progress("mars-progress", BASE)


def mars_ownership():
    return skipped() or SO.save_ownership("mars-ownership", BASE)


CHECKS = {
    "mars-build": mars_build,
    "mars-arrival": mars_arrival,
    "mars-roundtrip": mars_roundtrip,
    "mars-held-keys": mars_held_keys,
    "mars-progress": mars_progress,
    "mars-ownership": mars_ownership,
    "mars-station": mars_station,
}
