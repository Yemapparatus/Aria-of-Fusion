"""The castle's speed while Samus plays it (the lead's play report of 2026-11-12: "Noticeable slowdown";
docs/design/m5-samus-speed.md; src/samus samus.c cell, swap, weapons via hook.s sm_hitsprite_gate, life.c
sm_hud_counts).

samus-speed-mars-demo   The demo image of `make demo-mars`. One tracer session, under a minute: New as SAMUS, the real
ride and crossing into 00-04, then 00-03 (three zombies) by Aria's room request.
  stand            120 frames, nothing pressed.
  beam every 15    RIGHT+B for 3 frames, then 12 without, 16 times (her MARS beam: three projectiles a shot).
  missiles         R held, R+B every 27 frames, 9 times.
  HUD              her missiles 123 and power bombs 7; the OAM entries of her two counts as the draw hook writes them,
                   then with test switch CTL+0xBB bit 6 (Aria's own digit routines, as before) for comparison.
  pattern          walking, a shot, a missile, a jump, about 200 frames, with test switch CTL+0xF5 bit 0: every swap
                   compares Aria's sprite list and shadow OAM as the swap leaves them with the pattern Aria's own frame
                   start leaves (cvaos sub_0803DB6C); slow, so after the speed phases.
  IWRAM            (m5-samus-speed.md 9) her drawing loops run from the unit's IWRAM range (the build report's
                   units.samus.iwram); each frame of the phases above records which copy ran (CTL+0x6D). Then the range
                   is disturbed as Aria could: its tail word overwritten (the stack reaching it), then put back; the
                   whole range cleared (a boot); cleared but for one word in the middle (someone else's data). Each for
                   a few frames of walking and firing: the cartridge copies must run while the range is not hers, and
                   nothing there may be written; her IWRAM copy is made again from a clear range only.
Speed is Aria's frame counter (0x02000000) against emulated frames; costs are the unit's own laps (scanlines of 228).
Judged: standing at full speed; firing at least 84 % (beam: 88 from 2026-11-13 to 2026-11-16, see the judgment) and
85 % (missiles) (2026-11-12, second pass: 80 to 83 %
and 99 to 100 %, depending on where the zombies are; the old path halves the frame rate, 50 %); with projectiles alive
Fusion's ProjectileUpdate costs at most 16 scanlines (12 with two or three shots of three projectiles alive; one shot
cost 26 before, its sprite test walking Fusion's empty sprite table); her two HUD counts at most 2 together (14
before); the swap into her update at most 11 and out of it at most 15 (17.5 and 17 before); the draw hook at most 11
standing and 21 firing beams (12.6 and 24 before); at most 12 lookups of Aria's cells an update while she stands (28
before the cache); every swap took the short path and left the pattern exact (0 halfwords differ); her count entries
the same as Aria's routines make (positions, tiles, palette row, priority).
Judged also (m5 48): running RIGHT with B every 4 frames in 00-00 (no enemy, so the costs are the same from run to
run), Aria at full speed and the hit pass at most 6.5 (8.7 before); her update's mean at most 78 scanlines and its
maximum at most 87 (m5 12, 2026-11-27: 74.8 and 84 measured, 82.1 and 91 with R2 lane F's swap undone; until then the
mean alone was judged, at most 84, and the maximum only written down).
Judged also: every frame of the speed phases ran the IWRAM copies (all but one after a disturbance is undone:
the frame the copy lands on need not draw her); the range was copied in once after the crossing
and never found disturbed in play; the three disturbances above give the cartridge copies (tail, stray word) or one new
copy (cleared), Aria's frame counter keeps going, and the range is left as the disturbance left it.
Mutations: SAMUS_SPEED_MUTATE=old (test switches CTL+0xBB bits 5, 6 and 7 and CTL+0x6C bit 0 set from the start, and
the build define SM_MUT_NO_CELL_CACHE): every cut back as before: the speed and the costs fail. SAMUS_SPEED_MUTATE=rom
(CTL+0x6C bit 0 only: the cartridge copies of the drawing loops): the beam's speed and the hook's cost fail.
SAMUS_SPEED_MUTATE=pattern (SM_MUT_PATTERN_NO_OAM, m5 48: the IWRAM refill of the swap leaves her drawn OAM entries
in Aria's shadow OAM): the pattern judgment fails. SAMUS_SPEED_MUTATE=swap (SM_MUT_SWAP_FULL, m5 11: the swap's
windows exchanged whole every frame, R2 lane F's narrowing undone): her update's mean and maximum fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H
from .crossing_progress import aria_room_request

import sram_trace as T  # noqa: E402

CTL = 0x0203B000
SPD = 0x0203F3E0                  # speed.c: +1 the ProjectileUpdate lap, +8 and +9 the HUD count laps
SB = 0x02035800
EQ = SB + 0x1310
A_FRAME = 0x02000000
SND_STARTED = 0x0203F314          # sound.c: her sounds started (Aria's MPlayStart), u32
SEGS = ("swap_in", "physics", "collision", "graphics", "swap_out", "camera", "hit", "proj", "draw")   # samus.c seg


def session(img, out, P, mut, iw):
    t = T.Tracer(img, os.path.join(out, "tmp-s"), timeout=60)
    p = AP.Play(t, P)
    res = {}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "S: New as SAMUS")
        W.ride_in(p, P, "S: New")
        W.step_off_and_board(p, 0, P, "S: board")
        W.elevator_to_castle(p, P, "S: elevator -> 00-04")
        if mut == "old":
            t.write(CTL + 0xBB, 8, t.read(CTL + 0xBB, 8) | 0xE0)
        if mut in ("old", "rom"):
            t.write(CTL + 0x6C, 8, 1)
        aria_room_request(t, 0, 3, 60, 159)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        p.run(200)

        def phase(name, seq, reps):
            f0, a0, u0, l0 = t.frame(), t.read(A_FRAME, 32), t.read(CTL + 4, 32), t.read(CTL + 0xF0, 32)
            rows = []
            for _ in range(reps):
                for k, n in seq:
                    t.keys(k)
                    for _ in range(n):
                        t.run(1)
                        alive = any(t.read(SB + 0x960 + i * 0x20, 8) & 1 for i in range(16))
                        rows.append({"proj": t.read(SPD + 1, 8) if alive else None, "hud": t.read(SPD + 8, 8) +
                                     t.read(SPD + 9, 8), "swap_in": t.read(CTL + 0x60, 8),
                                     "swap_out": t.read(CTL + 0x64, 8), "hook": t.read(CTL + 0xCC, 8),
                                     "iw": t.read(CTL + 0x6D, 8)})
            t.keys("none")
            f1, a1, u1, l1 = t.frame(), t.read(A_FRAME, 32), t.read(CTL + 4, 32), t.read(CTL + 0xF0, 32)
            pj = [r["proj"] for r in rows if r["proj"] is not None]
            res[name] = {"pct": round(100.0 * (a1 - a0) / max(1, f1 - f0), 1),
                         "proj_mean": round(sum(pj) / len(pj), 1) if pj else None,
                         "hud_mean": round(sum(r["hud"] for r in rows) / len(rows), 1),
                         "swap_in_mean": round(sum(r["swap_in"] for r in rows) / len(rows), 1),
                         "swap_out_mean": round(sum(r["swap_out"] for r in rows) / len(rows), 1),
                         "hook_mean": round(sum(r["hook"] for r in rows) / len(rows), 1),
                         "lookups_per_update": round((l1 - l0) / max(1, u1 - u0), 1),
                         "frames_iwram": sum(r["iw"] for r in rows), "frames": len(rows)}

        phase("stand", [("none", 30)], 4)
        phase("beam", [("RIGHT+B", 3), ("none", 12)], 16)
        t.shot(os.path.join(out, "S-beam.png"))
        phase("missiles", [("R", 6), ("R+B", 3), ("R", 18)], 9)
        # m5 48 (the lead, 2026-11-15: "decent slowdown at max fire rate of the full beam while running"): running
        # with B every 4 frames, her full beam's fastest, in 00-00, where no enemy is, so that her update's cost is
        # the same from run to run (among enemies it follows their own behaviour, which any change of timing changes).
        aria_room_request(t, 0, 0, 40, 150)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        p.run(120)
        f0, a0, ups, hits, rows = t.frame(), t.read(A_FRAME, 32), [], [], []
        snd0 = t.read(SND_STARTED, 32)
        for _ in range(50):
            for k, n in (("RIGHT+B", 2), ("RIGHT", 2)):
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    ups.append(t.read(CTL + 0x08, 16))
                    hits.append(t.read(CTL + 0x66, 8))
                    # (m5 12) what each pass held, for the pass that makes the maximum: her update's nine segments
                    # (samus.c seg), the sounds started after the swap (sound.c), her projectiles alive
                    sg, pj, snd = t.mem(CTL + 0x60, 9), t.mem(SB + 0x960, 0x200), t.read(SND_STARTED, 32)
                    rows.append({"seg": dict(zip(SEGS, sg)), "sounds": snd - snd0,
                                 "shots": sum(pj[i * 0x20] & 1 for i in range(16))})
                    snd0 = snd
        t.keys("none")
        top = max(range(len(ups)), key=lambda i: ups[i])
        res["run firing"] = {"pct": round(100.0 * (t.read(A_FRAME, 32) - a0) / max(1, t.frame() - f0), 1),
                             "update_mean": round(sum(ups) / len(ups), 1), "update_max": max(ups),
                             "hit_mean": round(sum(hits) / len(hits), 1),
                             "max_pass": dict(rows[top], index=top, cost=ups[top])}
        aria_room_request(t, 0, 3, 60, 159)              # back to 00-03 for the rest (her run ends at 00-00's door)
        p.run(30)
        for _ in range(300):
            p.run(2)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        p.run(200)
        # the pattern, compared in full on every swap (slow: about 100 scanlines a swap, so after the speed phases)
        t.write(CTL + 0xF5, 8, 1)
        for k, n in (("RIGHT", 40), ("RIGHT+B", 3), ("none", 30), ("R+B", 3), ("A", 20), ("LEFT", 60), ("none", 60)):
            t.keys(k)
            t.run(n)
        t.keys("none")
        t.write(CTL + 0xF5, 8, 0)
        res["pattern"] = {"compared": t.read(CTL + 0xFC, 32), "differ": t.read(CTL + 0xF6, 16),
                          "fallbacks": t.read(CTL + 0xF8, 32)}

        # the IWRAM range: as found in play, then disturbed three ways (m5-samus-speed.md 9); lo-hi is her image
        # there (the build report's __iwram_start to __iwram_end), its first and last words the sentinels
        lo, hi = int(iw["start"], 16), int(iw["end"], 16)
        res["iwram"] = {"range": [iw["start"], iw["end"]], "copies": t.read(CTL + 0x70, 32),
                        "disturbed": t.read(CTL + 0x6E, 16), "frames_run": t.read(CTL + 0x74, 32)}
        image = bytes(t.mem(lo, hi - lo))

        def disturbed(name, prepare):
            prepare()
            # (2026-11-16) the choice byte is written by her draw hook once a game frame and read here once an
            # emulator frame: at half speed the first read could still hold the scenario before's choice (measured:
            # "stray" 1 frame of 15 with the range untouched and all 7 of Aria's frames finding it disturbed). Cleared
            # here so that only this scenario's choices are counted.
            t.write(CTL + 0x6D, 8, 0)
            before = bytes(t.mem(lo, hi - lo))
            c0, d0, a0 = t.read(CTL + 0x70, 32), t.read(CTL + 0x6E, 16), t.read(A_FRAME, 32)
            seen = []
            for k, n in (("RIGHT", 6), ("RIGHT+B", 3), ("LEFT", 6)):
                t.keys(k)
                for _ in range(n):
                    t.run(1)
                    seen.append(t.read(CTL + 0x6D, 8))
            t.keys("none")
            after = bytes(t.mem(lo, hi - lo))
            res["iwram"][name] = {"iwram_frames": sum(seen), "frames": len(seen),
                                  "copies": t.read(CTL + 0x70, 32) - c0, "disturbed": t.read(CTL + 0x6E, 16) - d0,
                                  "aria_frames": t.read(A_FRAME, 32) - a0, "left_as_found": after == before,
                                  "is_image": after == image}

        def fill(a, b, v):
            for x in range(a, b, 4):
                t.write(x, 32, v)
        disturbed("tail", lambda: t.write(hi - 4, 32, 0x0300BEEF))          # the image's last word, its sentinel
        disturbed("restored", lambda: t.write(hi - 4, 32, int.from_bytes(image[-4:], "little")))
        disturbed("stray", lambda: (fill(lo, hi, 0), t.write(lo + 0x400, 32, 0x12345678)))
        disturbed("cleared", lambda: fill(lo, hi, 0))

        def counts():
            oam = t.mem(0x07000000, 0x400)
            out = []
            for i in range(128):
                a0 = oam[i * 8] | oam[i * 8 + 1] << 8
                a1 = oam[i * 8 + 2] | oam[i * 8 + 3] << 8
                a2 = oam[i * 8 + 4] | oam[i * 8 + 5] << 8
                if (a0 & 0x300) != 0x200 and (a0 & 0xFF) == 16 and (a2 >> 12) == 7 and (a1 & 0x1FF) < 120:
                    out.append((a0, a1, a2))
            return sorted(out)
        t.keys("none")
        p.run(60)
        t.write(EQ + 4, 16, 123)
        t.write(EQ + 8, 8, 7)
        p.run(4)
        mine = counts()
        t.shot(os.path.join(out, "S-hud.png"))
        t.write(CTL + 0xBB, 8, t.read(CTL + 0xBB, 8) | 0x40)
        p.run(4)
        arias = counts()
        if not mut:
            t.write(CTL + 0xBB, 8, t.read(CTL + 0xBB, 8) & ~0x40)
        res["hud"] = {"draw_hook": ["%04X %04X %04X" % e for e in mine], "aria": ["%04X %04X %04X" % e for e in arias]}
    finally:
        t.close()
    return res


def samus_speed(check="samus-speed-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_SPEED_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "old":
        opts["defines"] = {"SM_MUT_NO_CELL_CACHE": 1}
    elif mut == "pattern":
        opts["defines"] = {"SM_MUT_PATTERN_NO_OAM": 1}
    elif mut == "swap":
        opts["defines"] = {"SM_MUT_SWAP_FULL": 1}
    img, info = C.build_variant("speed-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    iw = info["units"]["samus"].get("iwram") or {}
    s = session(img, out, P, mut, iw)
    res.update(s)
    st, be, mi = s.get("stand") or {}, s.get("beam") or {}, s.get("missiles") or {}
    want(st.get("pct") == 100.0, "stand: Aria ran at %r %% of the frames, not all", st.get("pct"))
    # 84 since 2026-11-16 (88 from 2026-11-13, when the phase ran at 94 %): the phase's figure moves with the zombies'
    # paths, which any change to the image can shift. Measured that day: 89.6 % at commit ac35cb6 and 84.6 % with the
    # next change, whose cost is the same -- her update 85.66 and 85.62 scanlines a frame in this phase, and the
    # instruction profile of the phase 51.52 and 51.51 million cycles (tools/sram_trace.py prof); a driver that runs
    # the phase in one batch reads 86.6 % for both.
    want((be.get("pct") or 0) >= 84, "beam every 15: Aria at %r %% of the frames (at least 84 wanted)", be.get("pct"))
    want((mi.get("pct") or 0) >= 85, "missiles: Aria at %r %% of the frames (at least 85 wanted)", mi.get("pct"))
    rf = s.get("run firing") or {}
    want(rf.get("pct") == 100.0 and (rf.get("hit_mean") or 99) <= 6.5,
         "running and firing every 4 frames in 00-00: Aria at %r %%, the hit pass %r scanlines (all of the frames and "
         "at most 6.5 wanted; 8.7 before m5 48)", rf.get("pct"), rf.get("hit_mean"))
    # Her update's cost in that phase, its mean and its maximum (m5-samus-speed.md 12, 2026-11-27). From 2026-11-15
    # (m5 48) to 2026-11-27 only the mean was judged, at most 84 (measured 78.5 then, 86.3 before); the maximum was
    # written down beside it and never judged (93 while the mean stood at 84.0, 88 at batch 15's 79.1, 84 at batch
    # 16's 74.8), and was read against the mean's budget. Both are grounded again on batch 16's figures and set, as
    # this check's other budgets are, between her cost with the newest cut and without it: R2 lane F's narrowed swap
    # (SM_MUT_SWAP_FULL, mutation `swap`: mean 82.1, maximum 91; batch 15's image 79.1 and 88). The phase is the same
    # from run to run (no enemy; the figures repeat to the decimal). The maximum is the pass on which a new shot of her
    # beam starts (every 12th: three projectiles made, Fusion's beam sound asked once for each of them, so three or four
    # of Aria's MPlayStart after the swap, 6 to 7 scanlines); "max_pass" in the result shows that pass.
    want((rf.get("update_mean") or 999) <= 78, "running and firing in 00-00: her update's mean %r scanlines (at most "
         "78 wanted; 74.8 measured 2026-11-27, 82.1 with lane F's swap undone)", rf.get("update_mean"))
    mp = rf.get("max_pass") or {}
    want((rf.get("update_max") or 999) <= 87, "running and firing in 00-00: her update's maximum %r scanlines (at most "
         "87 wanted; 84 measured 2026-11-27, 91 with lane F's swap undone), on pass %r: segments %r, %r sounds started, "
         "%r projectiles alive", rf.get("update_max"), mp.get("index"), mp.get("seg"), mp.get("sounds"), mp.get("shots"))
    for name, ph in (("stand", st), ("beam", be), ("missiles", mi)):
        want(ph.get("frames") and ph.get("frames_iwram") == ph["frames"], "%s: %r of %r frames ran her drawing loops "
             "from IWRAM (all wanted)", name, ph.get("frames_iwram"), ph.get("frames"))
    iwr = s.get("iwram") or {}
    want(iwr.get("copies") == 1 and iwr.get("disturbed") == 0, "IWRAM in play: %r copies (1 wanted, after the "
         "crossing's boot) and %r frames found the range disturbed (0 wanted)", iwr.get("copies"), iwr.get("disturbed"))
    for name, iwf, cp, same in (("tail", 0, 0, "left_as_found"), ("restored", None, 0, "is_image"),
                                ("stray", 0, 0, "left_as_found"), ("cleared", None, 1, "is_image")):
        d = iwr.get(name) or {}
        n = d.get("frames") or 0
        # All but one frame when the IWRAM copies must run: the frame a disturbance is undone on may not draw her at
        # all (Aria holds the player during its own events, and at 30 fps the draw hook can miss a frame), and then
        # that frame's choice is still the previous phase's.
        ok = d.get("iwram_frames") == iwf if iwf is not None else (d.get("iwram_frames", 0) >= n - 1)
        want(n and ok and d.get("copies") == cp and d.get(same) and d.get("aria_frames", 0) >= n // 2,
             "IWRAM %s: %r (IWRAM frames %s, %d copies, the range %s, Aria running wanted)", name, d,
             "all but one" if iwf is None else iwf, cp, "as left" if same == "left_as_found" else "her image again")
    want(be.get("proj_mean") is not None and be["proj_mean"] <= 16, "beam: Fusion's ProjectileUpdate costs %r "
         "scanlines a frame with a projectile alive (at most 16)", be.get("proj_mean"))
    want((st.get("swap_out_mean") or 99) <= 15, "stand: the swap out of her update costs %r scanlines (at most 15)",
         st.get("swap_out_mean"))
    want((st.get("hook_mean") or 99) <= 8 and (be.get("hook_mean") or 99) <= 13, "the draw hook costs %r standing "
         "and %r firing beams (at most 8 and 13)", st.get("hook_mean"), be.get("hook_mean"))
    want((st.get("hud_mean") if st.get("hud_mean") is not None else 99) <= 2, "stand: her HUD counts cost %r "
         "scanlines (at most 2)", st.get("hud_mean"))
    want((st.get("swap_in_mean") or 99) <= 11, "stand: the swap into her update costs %r scanlines (at most 11)",
         st.get("swap_in_mean"))
    want((st.get("lookups_per_update") or 99) <= 12, "stand: %r lookups of Aria's cells an update (at most 12)",
         st.get("lookups_per_update"))
    pt = s.get("pattern") or {}
    want(pt.get("compared", 0) >= 100 and pt.get("differ") == 0 and pt.get("fallbacks") == 0, "the swap's short path: "
         "%r (every swap compared, none differing, none falling back wanted)", pt)
    hd = s.get("hud") or {}
    want(hd.get("draw_hook") and len(hd["draw_hook"]) == 4 and hd["draw_hook"] == hd.get("aria"), "HUD: her count "
         "entries %r, Aria's routines %r (the same four wanted: 1 2 3 and 7)", hd.get("draw_hook"), hd.get("aria"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-speed-mars-demo": samus_speed}
