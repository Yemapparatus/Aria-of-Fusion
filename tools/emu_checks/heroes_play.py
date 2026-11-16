"""Either hero in either world, on exactly the images `make demo` and `make demo-mars` build, walking the demo world of
stage 4 with real key presses (docs/design/m4-demo-world.md; the hero units: docs/design/m3-heroes.md). Emulator only
(mGBA 0.10.5, HLE BIOS, through the save-chip tracer). Every frame of every session is judged by adventure_play's rules
(no title, logo, file select or GAME OVER of either game shown; black only inside crossings, at most 60 frames), and
every chip store of every session must pass the ownership rules (sram_trace.classify).

The world (crossings/links-demo.json, world rules on): Sector 1's elevator, ridden UP from room 1/41, is the castle's
transition room 00-04 (left edge); 00-04's left door rides down into 1/41. Samus begins riding into 1/41, Soma in the
castle's first room 00-00 (layout.json front_end demo_start_arrival_*). The routes are demo_world.py's.

heroes        The demo image (variant heroes-demo: units all, the front end with the hero question, both hero units,
              crossings/links-demo.json and the demo's starts; the image `make demo` builds byte for byte: compare
              image_sha1).
  S (Samus)   Power-on, FILE 1, NEW, SAMUS: she rides into Sector 1's elevator room. Her energy is set to a mark (41).
              RIGHT through the navigation room into the save room 1/1, onto the pad, A: **a station save** (the
              checkpoint names Samus, her record holds 41). Back to 1/41, onto the platform, UP: a crossing into
              00-04 with Samus still the hero (the Samus unit's visitor word) and the castle's Samus has exactly her
              station kit. Castle energy set to a second mark (23); LEFT out of 00-04's left door: a crossing back
              (the way back), and Fusion's Samus has 23. Fusion's own death on the station: the kernel's restore puts
              Samus on the save pad of 1/1 with 41. Back to the platform, UP, the castle again; RIGHT into 00-05
              (its wooden door opens as she comes in), through the pool, the save room 00-36, the statue: a save in
              the other world (the statue fills her energy, stage 4; the checkpoint names Samus with that filled
              figure, and it must be more than she walked in with). From where the save leaves her she walks back
              into 00-04 (the play guide's way back: a hop over the low wall, the pool, a jump out at its left wall,
              the wooden door). The castle world changes (energy 9); Aria's soft reset reaches the screen; Continue:
              Samus at the statue with the saved energy. Then her arsenal in the save room, her own death there and
              the restore at the statue, the same way back again from where the restore puts her (2 px from where
              the save did), and LEFT out of 00-04 onto the station.
  S2          A power cycle on S's chip: Continue puts Samus at the statue with the saved energy.
  M (Soma)    FILE 1, NEW, SOMA on a blank chip: he stands in 00-00. RIGHT through 00-03 and 00-05 (down to its lower
              floor) into 00-36, the statue: his save (the checkpoint holds his record with his healed HP). HP set to a
              mark (100); LEFT back through 00-05's wooden door into 00-04 and out of its left door: a crossing onto
              the station with Soma still the hero (the Soma unit's switch byte) and HP 100. RIGHT, over the
              navigation pad's middle with a jump (it seizes him otherwise), into 1/1, onto the pad, A: **a station
              save as Soma** (the checkpoint names Soma, his record holds 100). HP set to a second mark (60); back,
              a jump onto the platform, UP: the castle, his HP word 60. Aria's own death in the castle: the kernel's
              restore puts Soma on the save pad of 1/1 with 100.
  M2          A power cycle on M's chip: Continue puts Soma on the pad with 100.
heroes-mars   The same on the MARS demo image (variant heroes-demo-mars-demo; `make demo-mars`).

Also: Aria's HUD-digit palette row (OBJ row 7) with Samus in 00-04 must equal Aria's own row with Soma in 00-04 (the
vanilla game's value, not ours; verifier's repair of 2026-11-11).

Not covered here: FILE 2 with the other hero, a death of the visitor in the other world by an enemy (her death in
the castle is her energy written to 0, his on the station a room made cold by a poke), the screen's file text
(recorded in the summary, not judged). The independent verification of stage 4 ran those by hand on these images
(m4-demo-world.md section 10).

Deliberate breakage (AOF_HEROES_MUTATE=NAME, results in m4-demo-world.md section 6; ledge-route: section 10.5):
  no-records     the image built with AOF_NO_NATIVE_RECORD (each engine unit's native record store and apply compiled
                 out): the kit, energy and HP assertions across the crossings fail.
  proj-pal-7     her beam palette back in row 7 (SAMUS_PROJ_PAL=7): the HUD-row assertion fails.
  old-links      the image built with the links of before stage 4 (crossings/links-statue-loop.json): the elevator is
                 Fusion's own again, UP reaches no castle, and the walk fails.
  walk-over-pad  the check walks Soma over the navigation pad's middle instead of jumping it: the pad seizes him
                 and he does not reach the save room (the trap the play guide warns of).
  no-owned       SM_MUT_NO_OWNED: her record's owned upgrades (MARS's PermanentUpgrades) are not applied when she
                 comes back in the castle: S and S2 fail on what she owns (heroes-mars).
  ledge-route    Samus's way back from the statue by the keys of before the independent verification (full jumps
                 timed from the save room's door, the ledge above the wooden door): from where the statue's save
                 leaves her she does not reach 00-04 (demo_world.samus_statue_to_0004, ledges=True).
"""
import hashlib
import os

from . import _common as C
from . import aria_save as AS
from . import demo_world as W
from . import frontend_common as F
from . import fusion_save as FS
from .adventure_play import (A_GAME_OVER, F_GAME_OVER, MARS_DEMO_BASE, Session, choose, judge_window, launch,
                             samus_dies, screen_files, soft_reset, soma_dies, wait_screen)
from .samus_in_aria import unit_symbol

import sram_trace as T  # noqa: E402

EQ_FUSION = 0x03001310                 # gEquipment (Fusion IWRAM)
EQ_SWAP = 0x02035800 + 0x1310          # the same in the Samus unit's swap buffer while Aria runs (outside her swap)
PERM = 0x02035800 + 0x3B               # MARS's PermanentUpgrades (Fusion IWRAM 0x0300003B: beams, explosives, suits)
                                       # in her swap buffer: what she owns (m4-samus-life.md 5)
HOOK = 0x0203F7F0                      # aria_visitor_hook: {0x56495331, function} while Samus is Aria's hero
SOMA_SWITCH = 0x03006000               # the Soma unit's switch byte in Fusion
SOMA_HP_F = 0x03006030                 # his HP in Fusion (the Soma unit's state)
SOMA_HP_A = 0x0201327A                 # his HP in Aria's player block
STATUE_ROOM = [0, 36]                  # the Castle Corridor's save room 00-36
PAD_ROOM = [1, W.S1_SAVE]              # Sector 1's save room 1/1 (area, room)
OBJ_ROW7 = 0x05000200 + 7 * 32         # OBJ palette row 7: Aria's HUD draws the HP digits with it (OAM 0-2)
OLD_LINKS = "crossings/links-statue-loop.json"
# Stage 4, the heroes' repaired faults on the demo images themselves (sessions S and M, the steps marked "stage 4").
SB = 0x02035800                        # the Samus unit's swap buffer: Fusion IWRAM 0x03000000 + x while Aria runs
A_P0 = 0x020004E4                      # Aria: the player entity (its first word is its update routine)
A_HP_WORD, A_MP_WORD = 0x0201327A, 0x0201327C   # Aria's HP and MP words: her energy and missiles while she plays
S_WPN = 0x0203DD00                     # src/samus/weapons.c: +0 the blast's phase, +1 its axis
S_LIFE = 0x0203F600                    # src/samus/life.c: +0 1 while her death animation runs, 2 once Aria's has it
S_SND = 0x0203F300                     # src/samus/sound.c: +0x14 u32 sounds started
F_PROJ = 0x03000960                    # Fusion gProjectileData, 16 x 0x20 (her own: SB + 0x960 in the castle)
M_MP = 0x03006032                      # src/soma/soma.c: his MP on the station
M_BOX = 0x03006130                     # his HUD mailbox: +2 HP, +4 MP
M_CMB = 0x03006200                     # src/soma/combat.c: +5 the red soul of his record, +9 souls thrown, +0x28 spear 0
M_LIFE = 0x03006180                    # src/soma/life.c: +0x28 1 = his death began
M_SND = 0x030062C0                     # src/soma/sound.c: +0xA0 u16 sounds started
F_ROOM_EFFECT = 0x030000A4             # Fusion's current room entry: +1 and +0x14 poked to make the room cold
                                       # (tools/spikes/soma-life/death_ways.py: the room's own damage, a stand-in)


def record(chip, hero):
    """The hero's record as the kernel's hero calls would read it for file 1 (savelayout's model), or None."""
    v = F.S.hero_view(chip, 0)
    recs = v.get("records") or {}
    r = recs.get(hero, recs.get(("samus", "soma")[hero]))
    return v.get("source"), v.get("active"), r


MUTATIONS = {"no-records": {"AOF_NO_NATIVE_RECORD": 1},
             "proj-pal-7": {"SAMUS_PROJ_PAL": 7},     # her beam palette back in Aria's HUD-digit row (before 2026-11-11)
             "old-links": None,                        # the links of before stage 4 (no define: another links file)
             "no-owned": {"SM_MUT_NO_OWNED": 1},      # her record's owned upgrades (MARS) not applied in the castle
             "walk-over-pad": None,                    # the check's own walk: Soma over the navigation pad's middle
             "ledge-route": None}                      # the check's own walk: Samus's old way back from the statue


def _mutation():
    m = os.environ.get("AOF_HEROES_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_HEROES_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(base=None):
    m = _mutation()
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    tag = ""
    if m and MUTATIONS[m]:
        opts["defines"] = dict(MUTATIONS[m])
        tag = "-mut-" + m
    elif m == "old-links":
        tag = "-mut-" + m
    return C.build_variant("heroes-demo" + C.base_suffix(base) + tag, units="all", front_end=True, hero_screen=True,
                           hero_units=True, links=OLD_LINKS if m == "old-links" else W.LINKS, **opts)


def kit(t, addr):
    return [t.read(addr + i, 8) for i in range(0x0D)]


def new_game(p, hero, P, what):
    """FILE 1, NEW, the hero (UP SAMUS, DOWN SOMA), A: run to the hero's lit start room."""
    wait_screen(p)
    choose(p, "A", "A", "UP" if hero == 0 else "DOWN")
    return launch(p, "fusion" if hero == 0 else "aria", what, P)




def _hp_of(rec):
    return rec and int.from_bytes(rec[0x10 + 0x1E:0x10 + 0x20], "little")


def _energy_of(rec):
    return rec and int.from_bytes(rec[0x10:0x12], "little")


def _station(t):
    return {"area_room": [t.read(FS.AREA, 8), t.read(FS.ROOM, 8)], "x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16),
            "pose": t.read(W.F_POSE, 8), "energy": t.read(EQ_FUSION, 16), "soma": t.read(SOMA_SWITCH, 8),
            "soma_hp": t.read(SOMA_HP_F, 16)}


# ---------------------------------------------------------------- stage 4: the lead's reported faults, on the demo

def _her_shots(t):
    d = t.mem(SB + 0x960, 16 * 0x20)
    return [d[k * 0x20 + 0x0F] for k in range(16) if d[k * 0x20] & 1]


def samus_arsenal(p, P, out, seeded):
    """Samus in the castle's save room 00-36 (after her Continue at the statue): each weapon the lead reported, used
    with real keys on the demo image. A missile (R, B): a missile-type shot, her count down by one, Aria's MP word
    (her HUD's bar and count) following it. A bomb (in the ball, B) and a power bomb (R, B in the ball): laid, the
    power-bomb count down by one, the unit's blast started and over again. The Screw Attack (a running jump): the
    pose. Her sounds: the unit's counter of sounds started through Aria's driver moved. On the vanilla demo New gives
    her only the beam, so a kit is written into her equipment first (a stand-in for a seed, as samus-weapons does)."""
    t = p.t
    f = {}

    def shot(tag):
        t.shot(os.path.join(out, tag + ".png"))

    def play(seq, seen=None):
        for k, n in seq:
            p.keys(k)
            for _ in range(n):
                p.run(1)
                if seen is not None:
                    seen.update(_her_shots(t))
        p.keys("none")

    f["moved_off_the_statue"] = W.castle_to_x(p, 190)
    p.press("LEFT", 3, 12)
    if not seeded:
        for a, bits, v in ((0x1314, 16, 10), (0x1316, 16, 10), (0x1318, 8, 10), (0x1319, 8, 10), (0x131B, 8, 0x31),
                           (0x131C, 8, 0x58)):
            t.write(SB + a, bits, v)
        p.run(4)
    f["kit"] = bytes(t.mem(SB + 0x1310, 0x10)).hex()
    f["buttons"] = bytes(t.mem(SB + 0x1450, 4)).hex()
    snd0 = t.read(S_SND + 0x14, 32)
    # the missile
    m0, seen = t.read(SB + 0x1314, 16), set()
    play([("R", 6), ("R+B", 4), ("R", 5)], seen)
    shot("S-10-missile")
    play([("none", 40)], seen)
    m1 = t.read(SB + 0x1314, 16)
    f["missile"] = {"count": [m0, m1], "types": sorted(seen), "aria_mp_word": t.read(A_MP_WORD, 16)}
    if not (any(10 <= x <= 14 for x in seen) and m1 == m0 - 1 and f["missile"]["aria_mp_word"] == m1):
        P.append("S stage 4: R and B fired no missile in the castle, or her count or her HUD's word did not follow: %r"
                 % f["missile"])
    # the bomb
    play([("DOWN", 6), ("none", 6), ("DOWN", 6), ("none", 16)])
    seen = set()
    play([("B", 3), ("none", 9)], seen)
    shot("S-11-bomb")
    play([("none", 71)], seen)
    shot("S-12-bomb-explosion")
    play([("none", 40)], seen)
    f["bomb"] = {"types": sorted(seen), "pose": t.read(SB + 0x1245, 8), "alive_after": sorted(_her_shots(t))}
    if 16 not in seen or 16 in f["bomb"]["alive_after"]:
        P.append("S stage 4: no bomb was laid in the castle, or it never went off: %r" % f["bomb"])
    # the power bomb
    pb0, seen = t.read(SB + 0x1318, 8), set()
    play([("R", 8), ("R+B", 4), ("none", 8)], seen)
    shot("S-13-power-bomb")
    pb1, blast, over = t.read(SB + 0x1318, 8), None, None
    for i in range(200):
        p.run(1)
        if t.read(S_WPN, 8):
            blast = i
            break
    for i in range(260):
        p.run(1)
        if blast is not None and i == 40:
            shot("S-14-blast")
        if not t.read(S_WPN, 8):
            over = i
            break
    f["power_bomb"] = {"count": [pb0, pb1], "types": sorted(seen), "blast_after": blast, "blast_frames": over}
    if not (17 in seen and pb1 == pb0 - 1 and blast is not None and over is not None):
        P.append("S stage 4: no power bomb was laid in the castle, or its blast did not start and end: %r"
                 % f["power_bomb"])
    # the Screw Attack
    play([("UP", 6), ("none", 6), ("UP", 6), ("none", 20)])
    poses = set()
    p.keys("LEFT")
    p.run(4)
    p.keys("LEFT+A")
    for i in range(26):
        p.run(1)
        poses.add(t.read(SB + 0x1245, 8))
        if i == 14:
            shot("S-15-screw-attack")
    p.keys("none")
    p.run(50)
    f["screw"] = {"poses": sorted(poses)}
    if 30 not in poses:
        P.append("S stage 4: a running jump gave no Screw Attack pose in the castle: %r" % f["screw"])
    f["sounds_started"] = t.read(S_SND + 0x14, 32) - snd0
    f["hud_words"] = {"aria_hp": t.read(A_HP_WORD, 16), "energy": t.read(EQ_SWAP, 16),
                      "aria_mp": t.read(A_MP_WORD, 16), "missiles": t.read(SB + 0x1314, 16)}
    if f["sounds_started"] <= 0:
        P.append("S stage 4: none of her sounds was started through Aria's driver (the unit's counter stood still)")
    if f["hud_words"]["aria_hp"] != f["hud_words"]["energy"] or f["hud_words"]["aria_mp"] != f["hud_words"]["missiles"]:
        P.append("S stage 4: Aria's HP and MP words are not her energy and missiles: %r" % f["hud_words"])
    return f


def samus_dies_in_castle(p, P, out, upd, what):
    """Her energy written to 0 in the castle (no enemy is near the statue): her own death (Fusion's dying pose inside
    her update, slot 0 still hers), Aria's end of a death, the kernel's restore; black until the room is lit."""
    t = p.t
    f = {}
    t.write(EQ_SWAP, 16, 0)
    p.run(6)
    f["dying"], f["slot0_hers"] = t.read(S_LIFE, 8), t.read(A_P0, 32) == upd
    rows = p.run(54)
    t.shot(os.path.join(out, "S-16-her-death-dark.png"))
    for i in range(200):
        rows += p.run(1)
        if t.read(SB + 0x18, 8) == 2:                 # Fusion's gMonochromeFading: the white half of its death
            break
    rows += p.run(12)
    t.shot(os.path.join(out, "S-17-her-death-white.png"))
    f["pose_seen"] = t.read(SB + 0x1245, 8)
    more, _ = p.until(lambda r: r["engine"] == "aria" and r["a_gs"] == A_GAME_OVER, 600)
    rows += more
    go = len(rows)
    more, _ = p.until(lambda r: r["token"] is not None, 60)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == AS.GS_IN_GAME, 900)
    rows += more
    f.update(judge_window(rows[go - 1:], None, "aria", what, P))
    f["death_sequence_frames"] = go
    if f["dying"] != 1 or not f["slot0_hers"]:
        P.append("%s: her death in the castle is not her own (life state %r, slot 0 hers %r)" % (
            what, f["dying"], f["slot0_hers"]))
    return f


def soma_fights_on_station(p, P, out):
    """Soma in Sector 1's elevator room 1/41, on the flat floor between the platform's slope and the right hatch
    (about 25 px of it): each fault the lead reported, with real keys on the demo image. B while walking LEFT: he is
    held (Aria's slide to rest, 5.25 px) and walks again when the swing is over. UP+B: the red soul of his record
    (the Winged Skeleton's spear), no projectile of Fusion's, Samus's missiles untouched, Aria's 12 MP off his own
    MP, his HUD's MP following. His sounds: the unit's counter of sounds started through Fusion's driver moved."""
    t = p.t
    f = {}
    p.press("RIGHT", 2, 10)
    W.hold(p, "RIGHT", W.f_x(p, ">=", 925), 200)
    p.run(30)
    f["room"], f["x_start"] = t.read(FS.ROOM, 8), t.read(W.F_X, 16)
    snd0 = t.read(M_SND + 0xA0, 16)
    # the swing on the ground, LEFT held throughout
    p.keys("LEFT")
    p.run(8)
    x0, xs = t.read(W.F_X, 16), []
    p.keys("LEFT+B")
    for i in range(29):
        if i == 4:
            p.keys("LEFT")
        p.run(1)
        xs.append(t.read(W.F_X, 16))
        if i == 9:
            t.shot(os.path.join(out, "M-4b-swing-while-walking.png"))
    p.run(8)
    x2 = t.read(W.F_X, 16)
    p.keys("none")
    p.run(30)
    f["swing"] = {"x_at_press": x0, "x_29_frames_later": xs[-1], "px_during_swing": (x0 - xs[-1]) / 4,
                  "px_in_the_8_frames_after": (xs[-1] - x2) / 4, "room_after": t.read(FS.ROOM, 8)}
    if not (0 < x0 - xs[-1] <= 36 and xs[-1] - x2 >= 24):
        P.append("M stage 4: his swing on the ground did not hold him as in the castle (Aria: 5.25 px, then he walks "
                 "again): %r" % f["swing"])
    # the red soul and his MP
    mp0, mis0, thrown0 = t.read(M_MP, 16), t.read(EQ_FUSION + 4, 16), t.read(M_CMB + 9, 8)
    fusion_shot = spear = False
    drawn, shot_done = 0, False
    p.keys("UP+B")
    for i in range(40):
        if i == 4:
            p.keys("none")
        p.run(1)
        d = t.mem(F_PROJ, 16 * 0x20)
        fusion_shot = fusion_shot or any(d[k * 0x20] & 1 for k in range(16))
        spear = spear or t.read(M_CMB + 0x28, 8) != 0
        # the spear on the screen: a rotated 32 x 16 entry on OBJ tile 0x80 in palette row 2 (combat.c sc_draw)
        oam = t.mem(0x07000000, 0x400)
        on = any((oam[k * 8 + 1] & 3) == 3 and (oam[k * 8 + 4] | oam[k * 8 + 5] << 8) & 0xF3FF == 0x2080
                 for k in range(128))
        drawn += on
        if on and drawn == 3 and not shot_done:
            t.shot(os.path.join(out, "M-4c-red-soul.png"))
            shot_done = True
    mp1 = t.read(M_MP, 16)
    f["soul"] = {"soul_of_his_record": t.read(M_CMB + 5, 8), "mp": [mp0, mp1], "hud_mp": t.read(M_BOX + 4, 16),
                 "samus_missiles": [mis0, t.read(EQ_FUSION + 4, 16)], "fusion_projectile": fusion_shot,
                 "spear": spear, "frames_spear_on_screen": drawn, "thrown": t.read(M_CMB + 9, 8) - thrown0,
                 "room": t.read(FS.ROOM, 8)}
    if not (spear and drawn >= 3 and not fusion_shot and f["soul"]["samus_missiles"][1] == mis0
            and mp0 - 12 <= mp1 <= mp0 - 11 and abs(f["soul"]["hud_mp"] - mp1) <= 1):
        P.append("M stage 4: UP+B on the station is not his red soul for his own MP (a spear, no projectile of "
                 "Fusion's, Samus's missiles untouched, 12 MP): %r" % f["soul"])
    p.run(40)
    f["sounds_started"] = t.read(M_SND + 0xA0, 16) - snd0
    if f["sounds_started"] <= 0:
        P.append("M stage 4: none of his sounds was started through Fusion's driver (the unit's counter stood still)")
    return f


def soma_dies_on_station(p, P, out, what):
    """His death on the station: the room is made cold (its effect bytes poked: no enemy stands near the save pad) and
    his HP set to 7, so the room's own damage kills him in a few ticks. Then Fusion's sequence with Aria's own death
    frames, game mode 8, the kernel's restore; black until the room is lit."""
    t = p.t
    f = {}
    p.until(lambda r: t.read(W.F_POSE, 8) != 0x3D, 400)   # Fusion's loading-save pose after the restore
    p.run(10)
    p.press("LEFT", 2, 10)                             # out of the facing pose, and off the pad: he moves himself
    W.hold(p, "LEFT", W.f_x(p, "<=", 520), 80)
    p.run(20)
    f["x"], f["hp_before"] = t.read(W.F_X, 16), t.read(SOMA_HP_F, 16)
    t.write(F_ROOM_EFFECT + 1, 8, 0x40)
    t.write(F_ROOM_EFFECT + 0x14, 8, 6)
    t.write(SOMA_HP_F, 16, 7)
    rows, r = p.until(lambda r: t.read(M_LIFE + 0x28, 8) != 0, 300)
    f["began_after"] = len(rows) if r else None
    rows = p.run(60)
    t.shot(os.path.join(out, "M-9-his-death-lying.png"))
    f["pose"], f["anim"] = t.read(W.F_POSE, 8), t.read(0x03006070, 8)
    more, _ = p.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == F_GAME_OVER, 600)
    rows += more
    go = len(rows)
    more, _ = p.until(lambda r: r["token"] is not None, 60)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 900)
    rows += more
    f.update(judge_window(rows[go:], None, "fusion", what, P))
    f["death_sequence_frames"] = go
    if f["began_after"] is None or f["anim"] != 51:
        P.append("%s: the cold room did not kill him with Aria's own death frames (began %r, animation %r)" % (
            what, f["began_after"], f["anim"]))
    return f


def heroes(base=None):
    name = "heroes" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    img, info = image(base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()
    res["links"] = info.get("links")
    res["starts"] = W.starts()
    over_pad = _mutation() == "walk-over-pad"
    ledges = _mutation() == "ledge-route"

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def shot(t, tag):
        t.shot(os.path.join(out, tag + ".png"))

    perm_save = None                            # what she owns at the statue save (S), for S2
    # ---------------- S: Samus. Station save, castle and back, death, castle statue, soft reset, Continue
    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["S"] = {}
    e_save = None
    try:
        r["new"] = new_game(p, 0, P, "S New as Samus")
        r["rode_in"] = W.ride_in(p, P, "S New")
        r["start"] = _station(t)
        t.write(EQ_FUSION, 16, 41)
        p.run(2)
        r["kit_station"] = kit(t, EQ_FUSION)
        shot(t, "S-1-start-1-41")
        r["to_save"] = W.to_station_save(p, 0, P, "S")
        shot(t, "S-2-station-save")
        chip = t.sram()
        src, act, rec = record(chip, 0)
        d = F.S.parse_directory(chip)[0]
        r["station_save"] = {"at": _station(t), "source": src, "active": act, "saves": d and d.get("saves"),
                             "record_energy": _energy_of(rec)}
        want(rec is not None and _energy_of(rec) == 41 and act in (0, "samus") and d and d["saves"][0] == 1
             and r["station_save"]["at"]["area_room"] == PAD_ROOM,
             "S: the station save in 1/1 does not hold Samus with energy 41: %r", r["station_save"])
        W.after_station_save(p)
        r["boarded"] = W.save_room_to_elevator(p, 0, P, "S back to the elevator")
        shot(t, "S-3-on-platform")
        r["x1"] = W.elevator_to_castle(p, P, "S elevator -> 00-04")
        r["hook"] = "0x%08X" % t.read(HOOK, 32)
        r["kit_castle"] = kit(t, EQ_SWAP)
        r["hud_row7"] = t.mem(OBJ_ROW7, 32).hex()     # Aria's HUD-digit row while Samus plays (judged in M below)
        shot(t, "S-4-castle-00-04")
        want(t.read(HOOK, 32) == 0x56495331, "S: Samus is not the castle's hero after the crossing (hook %s)",
             r["hook"])
        want(r["kit_castle"] == r["kit_station"], "S: her castle kit %r is not her station kit %r",
             r["kit_castle"], r["kit_station"])
        t.write(EQ_SWAP, 16, 23)
        p.run(2)
        r["x2"] = W.door_to_station(p, P, "S 00-04 -> elevator")
        r["energy_back"] = t.read(EQ_FUSION, 16)
        r["back"] = _station(t)
        shot(t, "S-5-back-1-41")
        want(r["energy_back"] == 23 and r["back"]["soma"] == 0,
             "S: back on the station she is not Samus with energy 23 (as she left the castle): %r", r["back"])
        # Fusion's own death on the station: the kernel's restore puts her on the pad, as saved.
        r["death"] = samus_dies(p, "S death on the station", P, dst="fusion")
        p.fusion_playing()
        p.run(30)
        r["after_death"] = _station(t)
        shot(t, "S-6-after-death")
        want(r["after_death"]["area_room"] == PAD_ROOM and r["after_death"]["energy"] == 41
             and r["after_death"]["soma"] == 0,
             "S: after her death she is not Samus on the pad of 1/1 with energy 41: %r", r["after_death"])
        # Back to the elevator, the castle again, the statue: a save in the other world.
        r["boarded2"] = W.save_room_to_elevator(p, 0, P, "S back to the elevator (2)")
        r["x3"] = W.elevator_to_castle(p, P, "S elevator -> 00-04 (2)")
        r["to_statue"] = W.samus_0004_to_statue(p, P, "S")
        shot(t, "S-7-statue-00-36")
        # Stage 4 (m4-samus-life.md 6): a statue fills her energy as it fills Soma's HP, so the figure saved is the
        # one she has after the save (her maximum), not the one she walked in with.
        e_before = t.read(EQ_SWAP, 16)
        W.statue(p)
        e_save, e_max = t.read(EQ_SWAP, 16), t.read(EQ_SWAP + 2, 16)
        m_save = t.read(EQ_SWAP + 4, 16)
        chip = t.sram()
        src, act, rec = record(chip, 0)
        d = F.S.parse_directory(chip)[0]
        r["save"] = {"energy_before": e_before, "energy": e_save, "max": e_max, "source": src, "active": act,
                     "saves": d and d.get("saves"), "record_energy": _energy_of(rec)}
        perm_save = list(t.mem(PERM, 3))
        r["owned"] = {"at the statue save": perm_save}
        shot(t, "S-8-saved")
        want(0 < e_before < e_save == e_max,
             "S: the statue did not fill her energy (before %d, after %d, maximum %d)", e_before, e_save, e_max)
        want(rec is not None and r["save"]["record_energy"] == e_save and act in (0, "samus")
             and d and d["saves"][0] == 2,
             "S: the statue save does not hold Samus with energy %d as the second save: %r", e_save, r["save"])
        # The play guide's way back, from where the statue's own save leaves her (x 116; the restore further down
        # puts her at 114, and the route of before the independent verification arrived from there only).
        r["way_back_after_save"] = W.samus_statue_to_0004(p, P, "S back from the statue (after the save)",
                                                          ledges=ledges)
        t.write(EQ_SWAP, 16, 9)                     # the castle world changed after the save
        p.run(2)
        r["reset"] = soft_reset(p, "aria", "S soft reset", P)
        r["screen"], _ = screen_files(p)
        choose(p, "A")
        r["continue"] = launch(p, "aria", "S Continue", P)
        p.run(60)
        r["after_continue"] = {"hook": "0x%08X" % t.read(HOOK, 32), "energy": t.read(EQ_SWAP, 16),
                               "room": AS.facts(t)["cur_sector_room"]}
        r["owned"]["after the soft reset's Continue"] = list(t.mem(PERM, 3))
        shot(t, "S-9-after-continue")
        want(t.read(HOOK, 32) == 0x56495331 and r["after_continue"]["energy"] == e_save
             and r["after_continue"]["room"] == STATUE_ROOM,
             "S: Continue did not give Samus at the statue with energy %d: %r", e_save, r["after_continue"])
        # ---- stage 4, on the demo image itself: her arsenal in the castle, her own death there, her way back
        r["arsenal"] = samus_arsenal(p, P, out, base == MARS_DEMO_BASE)
        r["castle_death"] = samus_dies_in_castle(p, P, out, unit_symbol(info, "samus", "sm_update"),
                                                 "S her death in the castle")
        p.run(60)
        r["after_castle_death"] = {"hook": "0x%08X" % t.read(HOOK, 32), "energy": t.read(EQ_SWAP, 16),
                                   "missiles": t.read(EQ_SWAP + 4, 16), "room": AS.facts(t)["cur_sector_room"]}
        r["owned"]["after her death in the castle"] = list(t.mem(PERM, 3))
        # What she owns (MARS's PermanentUpgrades, which her pause page shows and switches) must come back with her
        # from the record: after the soft reset's Continue and after her death, as at the statue save; on the MARS
        # demo that is her whole kit, not nothing (2026-11-15; the page fell back to all twelve when it was zero).
        want(all(v == perm_save for v in r["owned"].values()) and (any(perm_save) or base != MARS_DEMO_BASE),
             "S: what she owns did not come back with her: %r", r["owned"])
        shot(t, "S-18-after-her-castle-death")
        want(t.read(HOOK, 32) == 0x56495331 and r["after_castle_death"]["energy"] == e_save
             and r["after_castle_death"]["missiles"] == m_save and r["after_castle_death"]["room"] == STATUE_ROOM,
             "S: after her death in the castle she is not Samus at the statue with energy %d and missiles %d (the "
             "save's; what she fired after it must come back): %r", e_save, m_save, r["after_castle_death"])
        r["way_back"] = W.samus_statue_to_0004(p, P, "S back from the statue", ledges=ledges)
        shot(t, "S-19-back-in-00-04")
        e_out = t.read(EQ_SWAP, 16)
        r["x4"] = W.door_to_station(p, P, "S 00-04 -> elevator (from the statue)")
        r["back_from_statue"] = _station(t)
        shot(t, "S-20-station-after-the-statue")
        want(r["back_from_statue"]["energy"] == e_out and r["back_from_statue"]["soma"] == 0
             and r["back_from_statue"]["area_room"] == [1, W.S1_ELEV],
             "S: back on the station from the statue she is not Samus in 1/41 with energy %d: %r", e_out,
             r["back_from_statue"])
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    chip = r["session"].pop("final", None)

    # ---------------- S2: a power cycle on Samus's chip, Continue
    s = Session(out, "S2", img, info, chip, P)
    p = s.open()
    t = p.t
    r2 = res["S2"] = {}
    try:
        wait_screen(p)
        r2["screen"], _ = screen_files(p)
        choose(p, "A")
        r2["continue"] = launch(p, "aria", "S2 Continue", P)
        p.run(60)
        r2["after"] = {"hook": "0x%08X" % t.read(HOOK, 32), "energy": t.read(EQ_SWAP, 16),
                       "room": AS.facts(t)["cur_sector_room"]}
        r2["owned after a power cycle's Continue"] = list(t.mem(PERM, 3))
        want(r2["owned after a power cycle's Continue"] == perm_save, "S2: what she owns after a power cycle's "
             "Continue is %r, at the statue save %r", r2["owned after a power cycle's Continue"], perm_save)
        shot(t, "S2-continue")
        want(t.read(HOOK, 32) == 0x56495331 and r2["after"]["energy"] == e_save and r2["after"]["room"] == STATUE_ROOM,
             "S2: Continue after a power cycle did not give Samus at the statue with energy %r: %r", e_save,
             r2["after"])
    finally:
        r2["session"] = s.close()
    r2["session"].pop("events", None)
    r2["session"].pop("final", None)

    # ---------------- M: Soma. Castle statue, station and its save, back, death
    s = Session(out, "M", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    r = res["M"] = {}
    try:
        r["new"] = new_game(p, 1, P, "M New as Soma")
        r["ctl"] = p.aria_ctl()
        r["room0"] = AS.facts(t)["cur_sector_room"]
        want(r["room0"] == [0, 0], "M: Soma does not begin in 00-00 (%r)", r["room0"])
        shot(t, "M-1-start-00-00")
        r["to_statue"] = W.soma_start_to_statue(p, P, "M")
        W.statue(p)                                 # his save (the statue heals him)
        r["hp_saved"] = t.read(SOMA_HP_A, 16)
        chip = t.sram()
        src, act, rec = record(chip, 1)
        d = F.S.parse_directory(chip)[0]
        r["save"] = {"source": src, "active": act, "record_hp": _hp_of(rec), "saves": d and d.get("saves")}
        shot(t, "M-2-statue-00-36")
        want(rec is not None and r["save"]["record_hp"] == r["hp_saved"] and d and d["saves"][0] == 1,
             "M: the statue save does not hold Soma's record with HP %d: %r", r["hp_saved"], r["save"])
        t.write(SOMA_HP_A, 16, 100)                 # the mark that must cross (not his fresh or healed HP)
        p.run(2)
        r["to_0004"] = W.soma_statue_to_0004(p, P, "M")
        hud_row_soma = t.mem(OBJ_ROW7, 32)          # Aria's own HUD-digit row with its own hero in 00-04
        r["hud_row7"] = {"soma": hud_row_soma.hex(), "samus": res["S"].get("hud_row7")}
        want(any(hud_row_soma) and res["S"].get("hud_row7") == hud_row_soma.hex(),
             "M: Aria's HUD-digit palette row with Samus in 00-04 %s is not Aria's own %s", res["S"].get("hud_row7"),
             hud_row_soma.hex())
        shot(t, "M-3-castle-00-04")
        r["x1"] = W.door_to_station(p, P, "M 00-04 -> elevator")
        r["on_station"] = _station(t)
        shot(t, "M-4-station-1-41")
        want(r["on_station"]["soma"] != 0, "M: Soma is not the station's hero after the crossing")
        want(r["on_station"]["soma_hp"] == 100, "M: his HP on the station is %d, not 100 (as he left the castle)",
             r["on_station"]["soma_hp"])
        r["fight"] = soma_fights_on_station(p, P, out)     # stage 4, on the demo image itself
        r["to_save"] = W.to_station_save(p, 1, P, "M", over_pad=over_pad)
        shot(t, "M-5-station-save")
        chip = t.sram()
        src, act, rec = record(chip, 1)
        d = F.S.parse_directory(chip)[0]
        r["station_save"] = {"at": _station(t), "source": src, "active": act, "saves": d and d.get("saves"),
                             "record_hp": _hp_of(rec)}
        want(rec is not None and _hp_of(rec) == 100 and act in (1, "soma") and d and d["saves"][0] == 2
             and r["station_save"]["at"]["area_room"] == PAD_ROOM,
             "M: the station save in 1/1 does not hold Soma with HP 100 as the second save: %r", r["station_save"])
        W.after_station_save(p)
        t.write(SOMA_HP_F, 16, 60)
        p.run(2)
        r["boarded"] = W.save_room_to_elevator(p, 1, P, "M back to the elevator")
        shot(t, "M-6-on-platform")
        r["x2"] = W.elevator_to_castle(p, P, "M elevator -> 00-04")
        p.aria_ctl()
        r["hp_castle"] = t.read(SOMA_HP_A, 16)
        r["hook"] = "0x%08X" % t.read(HOOK, 32)
        shot(t, "M-7-castle-00-04")
        want(t.read(HOOK, 32) != 0x56495331, "M: Samus became the castle's hero")
        want(r["hp_castle"] == 60, "M: back in the castle his HP is %d, not 60 (as he left the station)",
             r["hp_castle"])
        r["death"] = soma_dies(p, "M death in the castle", P, dst="fusion")
        p.fusion_playing()
        p.run(30)
        r["after_death"] = _station(t)
        shot(t, "M-8-after-death")
        want(r["after_death"]["area_room"] == PAD_ROOM and r["after_death"]["soma"] != 0
             and r["after_death"]["soma_hp"] == 100,
             "M: after his death he is not Soma on the pad of 1/1 with HP 100: %r", r["after_death"])
        # ---- stage 4: his death on the station (the other world), on the demo image itself
        r["station_death"] = soma_dies_on_station(p, P, out, "M his death on the station")
        p.fusion_playing()
        p.run(30)
        r["after_station_death"] = _station(t)
        shot(t, "M-10-after-his-station-death")
        want(r["after_station_death"]["area_room"] == PAD_ROOM and r["after_station_death"]["soma"] != 0
             and r["after_station_death"]["soma_hp"] == 100,
             "M: after his death on the station he is not Soma on the pad of 1/1 with HP 100: %r",
             r["after_station_death"])
    finally:
        r["session"] = s.close()
    r["session"].pop("events", None)
    chip = r["session"].pop("final", None)

    # ---------------- M2: a power cycle on Soma's chip, Continue
    s = Session(out, "M2", img, info, chip, P)
    p = s.open()
    t = p.t
    r2 = res["M2"] = {}
    try:
        wait_screen(p)
        r2["screen"], _ = screen_files(p)
        choose(p, "A")
        r2["continue"] = launch(p, "fusion", "M2 Continue", P)
        p.fusion_playing()
        p.run(30)
        r2["after"] = _station(t)
        shot(t, "M2-continue")
        want(r2["after"]["area_room"] == PAD_ROOM and r2["after"]["soma"] != 0 and r2["after"]["soma_hp"] == 100,
             "M2: Continue after a power cycle did not give Soma on the pad of 1/1 with HP 100: %r", r2["after"])
    finally:
        r2["session"] = s.close()
    r2["session"].pop("events", None)
    r2["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"heroes": heroes, "heroes-mars": lambda: heroes(MARS_DEMO_BASE)}
