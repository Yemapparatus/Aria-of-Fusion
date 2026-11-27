"""Lane GF of round R2: the goal on the station side (docs/design/m14-goal-station.md; src/fusion/gomode.c, crossing.c
fusion_mode_depart_frame, src/aria/mode.c). Emulator only (mGBA 0.10.5 with its HLE BIOS, through the save-chip
tracer, tools/sram_trace.py). Every check builds the goal image: the randomizer's composition as far as R2 has it
(bare MARS base, both hero units, both pickup tables, --one-pool, --ship-depart, the new/continue screen with the hero
question, New as SAMUS under her ship and New as SOMA at the castle's start) made from seed 1's SeedSpec (the
generator's, at check time), whose goal asks for Graham and six Metroids (five scattered and, lane V 2026-11-27, the
vampire one behind Graham). No --samus-mode: AOF_SAMUS_MODE is 0.

goal-gomode    One session, New as SAMUS. Go mode is observed as MARS shows it: the SA-X boss (PSPRITE_SA_X_BOSS 0xC0)
               in the Operations Deck (Main Deck room 13, loaded through its door 27) only in go mode (MARS's spriteset
               of event 0x63; without go mode the room holds the missile hatch; measured, tools/spikes/goal-station/
               probe.py gomode).
  A  at the start-up the two counts (gomode.c): go mode's 0xFF (Graham not defeated), the shown count the seed's (6).
  G1 every Metroid held (MARS's PermanentUpgrades +3), Graham not defeated: no SA-X boss.
  R  Graham's defeat written into the live block's world flags as lane GA's kernel_world_set writes it (bit 0, the
     block resealed), then a Fusion entry (a crossing's exit poked: Fusion hands over to its own docking hall's
     arrival, as any crossing into Fusion does): the counts are now 6 and 6.
  G3 one Metroid short, Graham defeated: no SA-X boss.
  G2 every Metroid, Graham defeated: the SA-X boss is there.
  Mutations: nograham (FUSION_MUT_GOAL_NO_GRAHAM: MARS's rule, the Metroids alone) fails G1; nometroids
  (FUSION_MUT_GOAL_NO_METROIDS: Graham alone) fails G3.

goal-destruct  One session, New as SAMUS.
  B  another banner first: the Operations Deck's save station (Main Deck room 44, by its door 192) asks (message
     0xC, the station's prompt), Cancel: world bit 1 stays clear.
  D  event 0x66 (the SA-X defeated), the Operations Room (Main Deck room 82, by its door 194), she walks onto the
     pad: OperationsRoomPadStartEscape sets event 0x67 and shows banner 0xB ("Orbit change implemented. Escape the
     station."); world flag bit 1 is then set in the live block (read as kernel_world_flags reads it), not in the
     committed one (a death would take it back with the event); the chip's trace shows bit 1 stored into the world
     byte exactly once, from 0 to 2.
  C  the closure: a crossing exit poked to the Main Deck end of the Sector 1 elevator (an arrival there rides in),
     then RIGHT, DOWN: the ride's exit (linked in this check's links file to the castle's first room) is sent back to
     its own end's arrival (0x10000 | that arrival in fusion_xing_exit), Fusion hands over and she rides into the same
     room, in the Main Deck, the event still 0x67.
  Mutations: noflag (FUSION_MUT_NO_DESTRUCT_FLAG) fails D; anybanner (FUSION_MUT_DESTRUCT_ANY_BANNER: at any banner)
  fails B; again (FUSION_MUT_DESTRUCT_EVERY_STAGE: at every stage of the banner, not once) fails D's once; open
  (FUSION_MUT_PONR_OPEN) fails C (the exit crosses to the castle).

goal-flight    One session: New as SOMA, Mina's "Go to the station?" (the way back, in an image without the playtest
               mode), the mimic's defeat (MARS's story flag SaxDefeated set, as goal-mimic), then soma-boss-omega's
               story (soma_boss.omega: event 0x68, the Omega, to 0x6C, the ship after the Omega, Fusion's ending).
  F  the flight shows the station falling: in the ending's first scene the station's sprites (types 1-3 of its OAM
     table, live) are drawn while it falls (sub-stage 1), the scene reaches its impact (sub-stage 2) and the ship's
     front view (sub-stage 6 or later), and only then the hand-over to the landing's arrival (ship.landing_arrival),
     judged as a crossing; the world flags in the live block are 14 (bits 1 and 2: the destruct sequence, the flight;
     bit 3: the mimic, written at the flight's write of the live copy).
  L  the landing's question (the ship after the Omega) offers Swap again: it opens, with Save and Swap (lane S).
  K  Save at the landing's question: the save (the kernel's commit) keeps them: the committed flags are 14.
  Mutations: nostation (FUSION_MUT_FLIGHT_NO_STATION: the departure's cut, the station ended) fails F; noflown
  (FUSION_MUT_NO_FLOWN_FLAG) fails F and K.

goal-mimic     No swap from the mimic's defeat to the Omega's (the lead, 2026-11-22: "You shouldn't be able to swap
               characters between the SA-X/SO-X and Omega fights"). The mimic's defeat is MARS's story flag
               SaxDefeated (MiscProgress +0x0C bit 8), which Fusion's own core X sets when it flees (BeamCoreXFlee, MARS
               @SetSaxDefeatedFlag); the check sets that flag where the fight would end. Two sessions:
  Station, New as SAMUS:
  S0 before the mimic, the Operations Deck's save station (Main Deck room 44) asks with Swap (swap.c's kind 1, three
     places); B, Cancel.
  S1 the flag set: the same station asks Fusion's own "Save?" (kind 0, two places: no Swap); world flag bit 3 is in
     the live block. No (RIGHT, A).
  S2 the ship before the Omega (the docking bay) asks "Save, or go to the castle?" (kind 4, two places: no Swap).
  Castle, New as SOMA, at the statue of 00-36 (demo_world.soma_start_to_statue's walk):
  A1 world flag bit 3 written as the station writes it: the statue asks its own Save prompt (no Swap); B.
  A2 bit 2 too (the flight after the Omega): the statue's dialogue offers Swap again (ours); B, Cancel.
  The ship after the Omega offering Swap again is goal-flight's L (its landing's question, with bit 3 set there).
  Mutations: station (FUSION_MUT_MIMIC_SWAP: the station's lock off) fails S1 and S2; noflag3
  (FUSION_MUT_NO_MIMIC_FLAG) fails S1; statue (ARIA_MUT_MIMIC_SWAP) fails A1.

goal-way-back  One session, New as SOMA at the castle's start.
  W  Mina's talk ends with the question (mode.c's phase 1) in this image without the playtest mode; No (B).
  X  world flag bit 1 written into the live block (the destruct sequence, as gomode.c writes it on the station): her
     talk again ends without the question (phase 0 for 120 frames after the talk's end).
  Mutation always (ARIA_MUT_WAY_BACK_ALWAYS: the question regardless) fails X.

goal-metroid-text  The Metroid message (m14-goal-station.md 2.1). The goal image made from seed 1's SeedSpec with its
               goal changed to three Metroids (count 3, required 3; MARS's own total in the bare base is 5), and with a
               station table without the spot of Main Deck room 46's Metroid (its things moved to the Quarantine
               Bay's spot), so that this Metroid is MARS's own for Samus. One session, New as SAMUS. Each take: MARS's
               count set, the spot's collected bit cleared, room 46 loaded by its door 106, the tank of the room's slot
               0 (which MARS's room load gives this location; the bare base's room data has air at the block, so the
               tank a seed would place is written into the clip layer, value 0x62) at block (9, 8), the frozen Ridley
               before it removed, Samus put in the block; MARS's touch, its message (LastAbility) and the box's lines
               (EWRAM 0x02000000 and 0x02000800, the extent of their drawn pixels; pictures P1-3-box.png).
  A  the start-up's counts: 0xFF (Graham not defeated) and 3.
  P1 one held: the second gives MARS's "1 more remains." (message 0x19: the total is the seed's 3).
  P2 two held: the third gives "Found the last Infant Metroid." (0x1B), and its second line is "Defeat Graham."
     centred (the drawn extent at (224 - width) / 2 of Fusion's glyph widths, within 2 px).
  R  Graham's bit written, a Fusion entry: the count 3.
  P3 two held again: "Found the last Infant Metroid." with MARS's own second line "Return to Operations Deck." (drawn
     from x 14), line 1 the same pixels as P2's, line 2 not.
  Mutations: total (the literal of patch fusion-mars-total-metroids-message put back to MARS's TotalMetroidCount in
  the built image) fails P1 and P2 ("more needed", "Enough Infant Metroids found."); graham
  (FUSION_MUT_GOAL_NO_GRAHAM_TEXT: MARS's line always) fails P2.
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import heroes_play as H

import savelayout  # noqa: E402
import sram_trace as T  # noqa: E402

AREA, ROOM, DOOR = 0x0300002C, 0x0300002D, 0x0300002E
F_MODE, F_SUB = 0x03000BDE, 0x03000BE0
F_X, F_Y, F_POSE = 0x0300125A, 0x0300125C, 0x03001245
DOOR_POS, DOOR_OFFSET = 0x03004E0C, 0x03004E38          # mf gDoorPositionStart, gSamusDoorPositionOffset
SPRITES = 0x03000140                                     # mf gSpriteData[24], 0x38 each
EVENT = 0x03000B87                                       # mf gEventCounter (MARS's CurrEvent)
INFANTS = 0x0300003B + 3                                 # MARS PermanentUpgrades +3: the infant Metroids held
REQUIRED, SHOWN = 0x020334F9, 0x020334FA                 # src/fusion/symbols.txt fusion_goal_required, _shown
XING_EXIT = 0x020334F0                                   # fusion_xing_exit: 0x10000 | arrival = an exit fading out
SUB_LOADING_ROOM, SUB_PLAYING = 3, 2
SPOSE_USING_ELEVATOR = 23
OPS_DECK, DOOR_INTO_OPS_DECK = 13, 27                    # Main Deck room 13, its door 27
OPS_ROOM, DOOR_INTO_OPS_ROOM = 82, 194                   # Main Deck room 82 (the Operations Room), its door 194
SAVE_ROOM, DOOR_INTO_SAVE_ROOM = 44, 192                 # Main Deck room 44 (the Operations Deck's save room), door 192
SAVE_PAD = 0x1F                                          # mf PSPRITE_SAVE_PAD
SA_X_BOSS, MISSILE_HATCH, OPS_PAD, BANNER = 0xC0, 0x75, 0x69, 0x21   # mf PrimarySprite ids
MSG_DESTRUCT = 0x0B
CS_STAGE, CS_SUBSTAGE = 0x03001484 + 0x008, 0x03001484 + 0x214       # mf gNonGameplayRam.cutscene.stage, subStage
CS_OAM = 0x03001484 + 0x21C                                          # .oam[20], 0x24 bytes each: +0x10 type,
#                                                                       +0x18 bit 0 live
SEED = 1
MODEL = savelayout.load(one_pool=True)                   # the one-pool block's model (its world row)
WORLD_GRAHAM, WORLD_DESTRUCT, WORLD_FLOWN, WORLD_MIMIC = 0x01, 0x02, 0x04, 0x08   # kernel.h KERNEL_WORLD_*
WORLD_LANDED = 0x10                    # kernel.h KERNEL_WORLD_LANDED: the ship has landed (lane X2, ship.c, 2026-11-26)
STORY_FLAGS, SAX_DEFEATED = 0x030006AC + 0x0C, 0x100     # MARS MiscProgress_StoryFlags, StoryFlag_SaxDefeated
PROMPT_KIND = 0x03006FDC + 1                             # src/fusion/swap.c STATE +1: 0 Fusion's own, 1 a station's,
#                                                          2 the ship's, 4 the ship's without Swap


def fusion_arrival(name):
    """A Fusion arrival's id by its name (crossings/fusion.json: positional)."""
    with open(os.path.join(C.projconfig.ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        return [a["name"] for a in json.load(f)["arrivals"]].index(name) + 1


def seedspec():
    """Seed 1's SeedSpec, made by the generator now (pure Python, about 2 s)."""
    from rando.gen import core, data as D
    return core.generate({}, SEED, D.load_dir()).spec


def links_file(out):
    """This check's links: the Main Deck end of the Sector 1 elevator leads to the castle's first room."""
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "goal-links.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"comment": "tools/emu_checks/goal_station.py: one crossing exit on the Main Deck",
                   "links": [{"exit": "fusion/md-s1-elev-md", "arrival": "aria/castle-corridor-00-00"}]}, f, indent=1)
    return path


def image(name, defines=None, links=None, spec=None, soma_pickups=None, samus_pickups=None):
    """The goal image (module docstring), with breakage defines; spec: another SeedSpec, soma_pickups: another station
    table, samus_pickups: another castle table. Returns (path, build info)."""
    sm = json.load(open(os.path.join(C.projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(units="all", front_end=True, hero_screen=True, hero_units=True, fusion_base="mars",
                start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                samus_pickups=samus_pickups or "seeds/samus-pickups.json",
                soma_pickups=soma_pickups or "seeds/soma-pickups.json",
                one_pool=True, ship_depart=True, seed_tables=spec or seedspec(), links=links or sm["links"])
    if defines:
        opts["defines"] = dict(defines)
    return C.build_variant(name, **opts)


def warp(t, area, door):
    """Load area's room through its door, as Fusion's door code does; the room reached (soma_boss.warp's way)."""
    t.write(AREA, 8, area)
    t.write(DOOR, 8, door)
    t.write(DOOR_POS, 16, 0)
    t.write(DOOR_OFFSET, 16, 0)
    t.write(F_SUB, 16, SUB_LOADING_ROOM)
    for _ in range(400):
        t.run(1)
        if t.read(F_SUB, 16) == SUB_PLAYING and t.read(AREA, 8) == area:
            break
    t.run(10)
    return [t.read(AREA, 8), t.read(ROOM, 8)]


def enter_by_exit(t, arrival, maxf=900):
    """A crossing exit poked (fusion_xing_exit, the room load begun): Fusion hands over to its own arrival `arrival`, as
    an exit into Fusion does. Returns (the tokens seen, in play) once she is in play there again."""
    t.write(XING_EXIT, 32, 0x10000 | arrival)
    t.write(F_SUB, 16, SUB_LOADING_ROOM)
    return follow(t, maxf)


def follow(t, maxf, after=60):
    """Run until Fusion plays again after a hand-over: (tokens seen, in play)."""
    toks, handed = [], False
    for i in range(maxf):
        t.run(1)
        _, aid, ok = C.read_token(t)
        if ok and aid and (not toks or toks[-1] != aid):
            toks.append(aid)
        if t.read(F_MODE, 16) != 1:
            handed = True
        if handed and i > after and t.read(F_MODE, 16) == 1 and t.read(F_SUB, 16) == SUB_PLAYING \
                and t.read(F_POSE, 8) != SPOSE_USING_ELEVATOR:
            t.run(20)
            return toks, True
    return toks, False


def sprites(t):
    d = t.mem(SPRITES, 24 * 0x38)
    out = []
    for i in range(24):
        s = d[i * 0x38:(i + 1) * 0x38]
        if s[0] & 1:
            out.append({"i": i, "id": s[0x1D], "sec": bool(s[0x34] & 0x80), "pose": s[0x24], "slot": s[0x1E],
                        "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8})
    return out


def primaries(t):
    return sorted({s["id"] for s in sprites(t) if not s["sec"]})


def world(t):
    """The world flags as kernel_world_flags reads them (savelayout's model of the chip), the live and the committed
    copies' own."""
    chip = t.sram()
    S = MODEL
    d = S.parse_directory(chip)[0]
    f = d["active"] if d else 0
    out = {"read": S.world_flags(chip, f)}
    for k, live in (("live", True), ("committed", False)):
        a = S.shared_row(f, live)
        b = S.unpack_shared(chip[a:a + S.sb_used])
        out[k] = b["world"][0] if b else None
    return out


def set_world(t, bits):
    """Stand in for another engine's kernel_world_set: OR bits into the live block's world byte, the block resealed."""
    chip = t.sram()
    d = MODEL.parse_directory(chip)[0]
    t.sram_load(MODEL.set_world_flags(chip, d["active"] if d else 0, bits))


def _session(img, out, timeout=90):
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=timeout)
    P = []
    return t, P, AP.Play(t, P)


def _mutation(env, table):
    m = os.environ.get(env, "")
    if m and m not in table:
        raise ValueError("%s must be one of %s" % (env, ", ".join(table)))
    return m


# ------------------------------------------------------------------------------------------------- goal-gomode

GOMODE_MUTATIONS = {"nograham": "FUSION_MUT_GOAL_NO_GRAHAM", "nometroids": "FUSION_MUT_GOAL_NO_METROIDS"}


def goal_gomode():
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("goal-gomode")
    mut = _mutation("GOAL_GOMODE_MUTATE", GOMODE_MUTATIONS)
    spec = seedspec()
    need = spec["goal"]["metroids"]["required"]   # lane V (2026-11-27): seed 1's 5 scattered and the vampire one, 6
    img, info = image("goal-gomode" + ("-mut-" + mut if mut else ""), {GOMODE_MUTATIONS[mut]: 1} if mut else None,
                      spec=spec)
    res, problems = {"mutation": mut or None, "metroids": need, "defines": {k: info["defines"].get(k) for k in
                     ("AOF_GOAL_FUSION", "AOF_SAMUS_MODE", "AOF_WAY_BACK", "AOF_ONE_POOL")}}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    want(res["defines"] == {"AOF_GOAL_FUSION": "0x1", "AOF_SAMUS_MODE": "0x0", "AOF_WAY_BACK": "0x1",
                            "AOF_ONE_POOL": "0x1"}, "the image is not the goal image: %r", res["defines"])
    t, P, p = _session(img, out)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        t.run(120)
        a = res["A"] = {"required": t.read(REQUIRED, 8), "shown": t.read(SHOWN, 8), "world": world(t)}
        want(a["required"] == 0xFF and a["shown"] == need and a["world"]["read"] == 0,
             "A: the start-up's counts are not 0xFF and the seed's %d with no world flag: %r", need, a)

        def go(tag, n):
            t.write(INFANTS, 8, n)
            room = warp(t, 0, DOOR_INTO_OPS_DECK)
            t.run(30)
            ids = primaries(t)
            t.shot(os.path.join(out, "%s.png" % tag))
            return {"metroids": n, "room": room, "sprites": ["0x%02X" % i for i in ids], "sa_x": SA_X_BOSS in ids,
                    "required": t.read(REQUIRED, 8)}

        g1 = res["G1"] = go("G1", need)
        want(g1["room"] == [0, OPS_DECK] and not g1["sa_x"],
             "G1: every Metroid without Graham's defeat brought go mode (the SA-X boss in the Operations Deck): %r", g1)
        set_world(t, WORLD_GRAHAM)
        toks, ok = enter_by_exit(t, fusion_arrival("md-docking-hall"))
        r = res["R"] = {"tokens": ["0x%04X" % x for x in toks], "in_play": ok, "required": t.read(REQUIRED, 8),
                        "shown": t.read(SHOWN, 8), "world": world(t), "room": [t.read(AREA, 8), t.read(ROOM, 8)]}
        want(ok and r["required"] == need and r["shown"] == need and r["world"]["read"] == WORLD_GRAHAM,
             "R: after Graham's defeat a Fusion entry did not make go mode's count the seed's %d: %r", need, r)
        g3 = res["G3"] = go("G3", need - 1)
        want(g3["room"] == [0, OPS_DECK] and not g3["sa_x"],
             "G3: one Metroid short with Graham defeated brought go mode: %r", g3)
        g2 = res["G2"] = go("G2", need)
        want(g2["room"] == [0, OPS_DECK] and g2["sa_x"],
             "G2: every Metroid and Graham defeated did not bring go mode (no SA-X boss): %r", g2)
    finally:
        t.close()
    res["problems"] = problems + P + p.violations
    return not res["problems"], res


# ------------------------------------------------------------------------------------------------- goal-destruct

DESTRUCT_MUTATIONS = {"noflag": "FUSION_MUT_NO_DESTRUCT_FLAG", "anybanner": "FUSION_MUT_DESTRUCT_ANY_BANNER",
                      "again": "FUSION_MUT_DESTRUCT_EVERY_STAGE", "open": "FUSION_MUT_PONR_OPEN"}


def banners(t):
    return [s["slot"] for s in sprites(t) if s["id"] == BANNER and not s["sec"]]


def goal_destruct():
    from . import samus_mode as SM
    from . import ship_swap as SS
    from . import swap_station as SW
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("goal-destruct")
    mut = _mutation("GOAL_DESTRUCT_MUTATE", DESTRUCT_MUTATIONS)
    img, info = image("goal-destruct" + ("-mut-" + mut if mut else ""),
                      {DESTRUCT_MUTATIONS[mut]: 1} if mut else None, links=links_file(out))
    elev = fusion_arrival("md-s1-elev-md")
    res, problems = {"mutation": mut or None, "elevator_arrival": "0x%04X" % elev}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t, P, p = _session(img, out)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        SM.release(t)
        t.run(30)
        # ---------------- B: another banner first (the Operations Deck's save station asks), Cancel
        room = warp(t, 0, DOOR_INTO_SAVE_ROOM)
        spad = next((s for s in sprites(t) if s["id"] == SAVE_PAD and not s["sec"]), None)
        n, seen, hops = None, [], 0
        for _ in range(4):                                # under the pad's middle, then a hop: the pad takes the
            for _ in range(300):                          # hero who lands on its top (demo_world.to_station_save)
                x = t.read(F_X, 16)
                if spad is None or abs(x - spad["x"]) <= 8:
                    break
                t.keys("RIGHT" if x < spad["x"] else "LEFT")
                t.run(1)
            t.keys("none")
            t.run(8)
            t.keys("A")
            t.run(12)
            t.keys("none")
            hops += 1
            for i in range(200):
                t.run(1)
                for m in banners(t):
                    if m not in seen:
                        seen.append(m)
                if SW.cursor_x(t) is not None:
                    n = i
                    break
            if n is not None:
                break
        t.keys("none")
        t.run(12)
        t.shot(os.path.join(out, "B-prompt.png"))
        p.press("B", 2, 120)                             # Cancel
        b = res["B"] = {"room": room, "pad": spad is not None, "hops": hops, "asked_after": n, "banners": seen,
                        "saves": SS.saves(t), "world": world(t)}
        want(room == [0, SAVE_ROOM] and n is not None and 0x0C in seen and b["world"]["read"] == 0,
             "B: the save station's prompt did not come, or a world flag was set by it: %r", b)
        # ---------------- D: the destruct sequence
        t.write(EVENT, 8, 0x66)
        room = warp(t, 0, DOOR_INTO_OPS_ROOM)
        pad = next((s for s in sprites(t) if s["id"] == OPS_PAD and not s["sec"]), None)
        t.clear_trace()
        ev, msgs, f67 = [], [], None
        for i in range(700):
            x = t.read(F_X, 16)
            t.keys(("RIGHT" if x < pad["x"] else "LEFT") if pad and abs(x - pad["x"]) > 8 and f67 is None
                   else "none")
            t.run(1)
            e = t.read(EVENT, 8)
            if not ev or ev[-1] != e:
                ev.append(e)
            if e == 0x67 and f67 is None:
                f67 = i
            for m in banners(t):
                if m not in msgs:
                    msgs.append(m)
            if f67 is not None and i >= f67 + 120:
                break
        t.keys("none")
        t.shot(os.path.join(out, "D-banner.png"))
        trace = os.path.join(out, "D-trace.csv")
        t.save_trace(trace)
        row = MODEL.shared_row(0, True) + MODEL.sb_world[0]
        # every store into the live block's world byte: the block made whole from the committed copy may store it
        # (its old value back); the flag's own stores are those that write bit 1
        stores = [(e["frame"], e["old"], e["value"]) for e in T.read_trace(trace) if e["offset"] == row]
        sets = [x for x in stores if x[2] & WORLD_DESTRUCT]
        d = res["D"] = {"room": room, "pad": bool(pad), "events": ev, "banners": msgs, "world": world(t),
                        "world_stores": stores, "flag_stores": sets}
        want(room == [0, OPS_ROOM] and 0x67 in ev and MSG_DESTRUCT in msgs,
             "D: the pad did not start the destruct sequence with its banner: %r", d)
        want(d["world"]["read"] == WORLD_DESTRUCT and d["world"]["live"] == WORLD_DESTRUCT
             and not d["world"]["committed"],
             "D: world flag bit 1 is not set in the live block alone after the destruct banner: %r", d["world"])
        want(len(sets) == 1 and sets[0][1:] == (0, WORLD_DESTRUCT),
             "D: world flag bit 1 was not stored exactly once, from 0 to 2: %r", stores)
        # ---------------- C: the closure
        toks, ok = enter_by_exit(t, elev)
        c = res["C"] = {"arrival_tokens": ["0x%04X" % x for x in toks], "in_play": ok,
                        "room": [t.read(AREA, 8), t.read(ROOM, 8)], "event": t.read(EVENT, 8)}
        p.press("RIGHT", 2, 20)
        t.keys("DOWN")
        exits = []
        for i in range(400):
            t.run(1)
            if i == 4:
                t.keys("none")
            x = t.read(XING_EXIT, 32)
            if x and (not exits or exits[-1] != x):
                exits.append(x)
            if t.read(F_MODE, 16) != 1 or (exits and i > 200):
                break
        toks, ok = follow(t, 900)
        c.update({"exits": ["0x%05X" % x for x in exits], "tokens": ["0x%04X" % x for x in toks], "back": ok,
                  "after": [t.read(AREA, 8), t.read(ROOM, 8)], "event_after": t.read(EVENT, 8),
                  "aria_mode": t.read(C.A_GS, 8)})
        t.shot(os.path.join(out, "C-back.png"))
        want(c["in_play"] and c["room"] == [0, 28] and c["event"] == 0x67,
             "C: the poked exit did not bring her to the elevator's Main Deck end: %r", c)
        want(c["exits"] == ["0x%05X" % (0x10000 | elev)] and c["tokens"] == ["0x%04X" % elev] and ok
             and c["after"] == [0, 28] and c["event_after"] == 0x67,
             "C: after the destruct sequence the elevator's exit did not lead back to its own end: %r", c)
    finally:
        t.close()
    res["problems"] = problems + P + p.violations
    return not res["problems"], res


# ------------------------------------------------------------------------------------------------- goal-flight

FLIGHT_MUTATIONS = {"nostation": "FUSION_MUT_FLIGHT_NO_STATION", "noflown": "FUSION_MUT_NO_FLOWN_FLAG"}


def goal_flight():
    from . import soma_boss as B
    from . import ship_swap as SS
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("goal-flight")
    mut = _mutation("GOAL_FLIGHT_MUTATE", FLIGHT_MUTATIONS)
    img, info = image("goal-flight" + ("-mut-" + mut if mut else ""), {FLIGHT_MUTATIONS[mut]: 1} if mut else None)
    landing = int(info["ship"]["landing_arrival"], 16)
    res, problems = {"mutation": mut or None, "base": "mars", "landing": "0x%04X" % landing}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t, P, p = _session(img, out, timeout=150)
    try:
        B.to_station(t, p, P, want, weapon=B.omega.weapon)
        t.write(STORY_FLAGS, 16, t.read(STORY_FLAGS, 16) | SAX_DEFEATED)     # the mimic beaten (goal-mimic)
        B.omega(t, want, res, out)
        # ---------------- F: the flight
        sub_max, station, tok, shots, n = -1, 0, None, 0, 0
        for n in range(1500):
            t.run(1)
            if t.read(F_MODE, 16) == 9 and t.read(CS_STAGE, 16) == 2:
                sub = t.read(CS_SUBSTAGE, 8)
                sub_max = max(sub_max, sub)
                if sub == 1:
                    oam = t.mem(CS_OAM, 20 * 0x24)
                    if any(oam[k * 0x24 + 0x10] in (1, 2, 3) and oam[k * 0x24 + 0x18] & 1 for k in range(20)):
                        station += 1
                        if station in (30, 120):
                            t.shot(os.path.join(out, "F-falling-%d.png" % station))
                if sub == 7 and shots == 0:
                    t.run(60)
                    t.shot(os.path.join(out, "F-front-view.png"))
                    shots = 1
            _, aid, ok = C.read_token(t)
            if ok and aid:
                tok = aid
                break
        fl = res["F"] = {"ending_frames": n, "station_frames": station, "substage_max": sub_max,
                         "token": None if tok is None else "0x%04X" % tok, "world_at_handover": world(t)}
        rows, r = [], None
        if tok is not None:
            rows, r = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
        if r is not None:
            fl.update(AP.judge_window(rows, None, "aria", "F the flight", P))
        want(station >= 60 and sub_max >= 6, "F: the flight did not show the station falling and the ship's front "
             "view: %r", fl)
        ALL = WORLD_DESTRUCT | WORLD_FLOWN | WORLD_MIMIC
        want(tok == landing and r is not None and fl["world_at_handover"]["live"] == ALL
             and fl["world_at_handover"]["read"] == ALL,
             "F: the flight did not hand over to the landing with world flags 14 in the live block: %r", fl)
        # ---------------- L: the ship after the Omega offers Swap again
        rows, r = p.until(lambda r: t.read(SS.A_SWAP_STATE + 5, 8) == SS.L_UP, 400)    # ship.c lowers him first
        p.run(12)
        t.shot(os.path.join(out, "L-question.png"))
        p.press("RIGHT", 2, 6)                           # onto Swap, then back onto Save (lane S of batch 16: Save
        on_swap = t.read(SS.A_SWAP_STATE + 6, 8)         # first, then Swap)
        p.press("LEFT", 2, 6)
        res["L"] = lq = {"asked": r is not None, "cursor_right": on_swap, "cursor_back": t.read(SS.A_SWAP_STATE + 6, 8)}
        want(r is not None and on_swap == 1 and lq["cursor_back"] == SS.L_SAVE,
             "L: the landing's question after the Omega did not offer Swap: %r", lq)
        # ---------------- K: Save
        p.press("A", 4, 30)
        p.run(300)
        k = res["K"] = {"saves": SS.saves(t), "world": world(t)}
        # 2026-11-26 (lane X2, with the coordinating session's OK): the ship landed in 05-07 before the question, so
        # the save holds bit 4 as well (KERNEL_WORLD_LANDED): 14 | 16 = 30
        want(k["saves"] == 1 and k["world"]["committed"] == ALL | WORLD_LANDED,
             "K: Save at the landing did not commit world flags 30 (14 and the ship landed): %r", k)
    finally:
        t.close()
    res["problems"] = problems + P + p.violations
    return not res["problems"], res


# ------------------------------------------------------------------------------------------------- goal-mimic

MIMIC_MUTATIONS = {"station": "FUSION_MUT_MIMIC_SWAP", "noflag3": "FUSION_MUT_NO_MIMIC_FLAG",
                   "statue": "ARIA_MUT_MIMIC_SWAP"}


def station_prompt(t, out, tag):
    """Into the Operations Deck's save room (Main Deck room 44) and onto its pad, hops until the prompt is up: its facts
    (swap.c's kind, the cursor's places), or None."""
    from . import swap_station as SW
    room = warp(t, 0, DOOR_INTO_SAVE_ROOM)
    spad = next((s for s in sprites(t) if s["id"] == SAVE_PAD and not s["sec"]), None)
    n = None
    for _ in range(4):
        for _ in range(300):
            x = t.read(F_X, 16)
            if spad is None or abs(x - spad["x"]) <= 8:
                break
            t.keys("RIGHT" if x < spad["x"] else "LEFT")
            t.run(1)
        t.keys("none")
        t.run(8)
        t.keys("A")
        t.run(12)
        t.keys("none")
        for i in range(200):
            t.run(1)
            if SW.cursor_x(t) is not None:
                n = i
                break
        if n is not None:
            break
    t.run(12)
    t.shot(os.path.join(out, "%s.png" % tag))
    return {"room": room, "asked": n is not None, "kind": t.read(PROMPT_KIND, 8), "places": places(t)}


def places(t):
    """The prompt's cursor places from left to right (RIGHT until it stops), back on the first after."""
    from . import swap_station as SW
    xs = [SW.cursor_x(t)]
    for _ in range(4):
        t.keys("RIGHT")
        t.run(2)
        t.keys("none")
        t.run(6)
        x = SW.cursor_x(t)
        if x == xs[-1]:
            break
        xs.append(x)
    for _ in range(len(xs)):
        t.keys("LEFT")
        t.run(2)
        t.keys("none")
        t.run(6)
    return xs


def goal_mimic():
    from . import samus_mode as SM
    from . import ship_swap as SS
    from . import swap_statue as ST
    from . import demo_world as DW
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("goal-mimic")
    mut = _mutation("GOAL_MIMIC_MUTATE", MIMIC_MUTATIONS)
    # the castle table with nothing of hers on the statue walk (the integration, R2 batch 10: lane D's castle canisters)
    img, info = image("goal-mimic" + ("-mut-" + mut if mut else ""), {MIMIC_MUTATIONS[mut]: 1} if mut else None,
                      samus_pickups=DW.castle_table_off_walk(out))
    res, problems = {"mutation": mut or None}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    t, P, p = _session(img, out)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        SM.release(t)
        t.run(30)
        s0 = res["S0"] = station_prompt(t, out, "S0-station")
        want(s0["asked"] and s0["kind"] == 1 and len(s0["places"]) == 3,
             "S0: before the mimic the save station did not offer Save / Swap / Cancel: %r", s0)
        p.press("B", 2, 120)
        t.write(STORY_FLAGS, 16, t.read(STORY_FLAGS, 16) | SAX_DEFEATED)
        s1 = res["S1"] = station_prompt(t, out, "S1-station")
        s1["world"] = world(t)
        want(s1["asked"] and s1["kind"] == 0 and len(s1["places"]) == 2,
             "S1: after the mimic the save station still offered Swap: %r", s1)
        want(s1["world"]["live"] == WORLD_MIMIC, "S1: world flag bit 3 is not in the live block: %r", s1["world"])
        p.press("RIGHT", 2, 6)                           # No
        p.press("A", 2, 120)
        room = warp(t, 0, 0)                             # the docking bay, by its ship door
        SS.walk_under(t)
        n, poses = SS.asked(t)
        t.shot(os.path.join(out, "S2-ship.png"))
        s2 = res["S2"] = {"room": room, "asked_after": n, "kind": t.read(PROMPT_KIND, 8),
                          "places": places(t) if n is not None else None}
        want(n is not None and s2["kind"] == 4 and len(s2["places"]) == 2,
             "S2: after the mimic the ship before the Omega still offered Swap: %r", s2)
    finally:
        t.close()
    t, P2, p = _session(img, out)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P2, "New as SOMA")
        for _ in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                break
        t.run(30)
        for _ in range(30):                              # the first conversation, line by line
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        res["walk"] = DW.soma_start_to_statue(p, P2, "statue walk")
        set_world(t, WORLD_MIMIC)
        a1 = res["A1"] = ST.open_dialogue(p)
        t.shot(os.path.join(out, "A1-statue.png"))
        p.press("B", 3, 60)
        want(a1["vanilla"] and not a1["ours"], "A1: after the mimic (bit 3) the statue still offered Swap: %r", a1)
        set_world(t, WORLD_FLOWN)
        a2 = res["A2"] = ST.open_dialogue(p)
        t.shot(os.path.join(out, "A2-statue.png"))
        p.press("B", 3, 60)
        a2["world"] = world(t)
        want(a2["ours"] and a2["world"]["read"] == WORLD_MIMIC | WORLD_FLOWN,
             "A2: after the Omega (bit 2) the statue did not offer Swap again: %r", a2)
    finally:
        t.close()
    res["problems"] = problems + P + P2 + p.violations
    return not res["problems"], res


# ------------------------------------------------------------------------------------------------- goal-way-back

WAYBACK_MUTATIONS = {"always": "ARIA_MUT_WAY_BACK_ALWAYS"}


def goal_way_back():
    from . import samus_mode as SM
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("goal-way-back")
    mut = _mutation("GOAL_WAYBACK_MUTATE", WAYBACK_MUTATIONS)
    img, info = image("goal-way-back" + ("-mut-" + mut if mut else ""), {WAYBACK_MUTATIONS[mut]: 1} if mut else None)
    res, problems = {"mutation": mut or None, "samus_mode": info["defines"].get("AOF_SAMUS_MODE")}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    want(res["samus_mode"] == "0x0", "the image is the playtest mode's: %r", res)
    t, P, p = _session(img, out)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 1, P, "New as SOMA")
        for _ in range(400):
            t.run(1)
            if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
                break
        t.run(30)
        for _ in range(30):                              # the first conversation, line by line
            p.press("A", 4, 12)
        p.press("START", 4, 20)
        q = res["W"] = SM.talk(p, SM.MINA_X)
        t.shot(os.path.join(out, "W-question.png"))
        want(q["presses"] is not None and q["open"]["phase"] == 1,
             "W: Mina's talk did not end with the question in the goal image: %r", q)
        p.press("B", 4, 60)                              # No
        res["W"]["after_no"] = SM.way(t)
        set_world(t, WORLD_DESTRUCT)
        x = res["X"] = SM.talk(p, SM.MINA_X, presses=40)
        quiet = 0
        for _ in range(120):
            p.run(1)
            quiet += t.read(SM.WAY, 8) == 0
        x.update({"quiet_frames": quiet, "world": world(t)})
        t.shot(os.path.join(out, "X-no-question.png"))
        want(x["presses"] is None and quiet == 120 and x["world"]["read"] == WORLD_DESTRUCT,
             "X: after the destruct sequence (world flag bit 1) Mina's talk still offered the station: %r", x)
    finally:
        t.close()
    res["problems"] = problems + P + p.violations
    return not res["problems"], res


# ------------------------------------------------------------------------------------------------- goal-metroid-text

TEXT_MUTATIONS = {"total": None, "graham": "FUSION_MUT_GOAL_NO_GRAHAM_TEXT"}
TEXT_COUNT = 3                                           # the check's seed: three Metroids (the bare base's total is 5)
SPOT = (0, 46, 9, 8)                                     # Main Deck room 46, block (9, 8): an Infant Metroid, a minor
#                                                          location of the bare MARS base (item-check.s); MARS's room
#                                                          load gives it the room's tank slot 0 (RoomTanks), but the
#                                                          bare base's room data has air at the block (measured)
DOOR_INTO_SPOT_ROOM = 106                                # a door of room 46 (tools/fusion_doors.py room 0 46)
SPOT_GETS_TO = (0, 71, 6, 9)                             # the station-table spot that takes its things instead
FROZEN_RIDLEY = 0xC6                                     # mf PSPRITE_FROZEN_RIDLEY: stands before that block
CLIP_LAYER = 0x03000084 + 0x18                           # MARS LevelLayers: the clip layer's u32 data, u16 stride
TANK_CLIP = 0x62                                         # the clip value of a room's tank slot 0 (as the station
#                                                          table's room adds write it: soma_quarantine_bay)
ROOM_TANKS = 0x030053DC                                  # MARS RoomTanks: 3 x {delay, frame, location index, sprite}
MINORS_PTR = 0x087FF004                                  # MARS's reserved pointer to MinorLocations (16 B each)
TANKS_COLLECTED = 0x02037200                             # MARS TanksCollected: a bit per minor location
LAST_TANK = 0x03004FA4                                   # MARS LastTankCollected: non-zero while a tank's box is up
LAST_ABILITY = 0x0300001B                                # MARS LastAbility: the item box's message
MSG = {0x17: "remain", 0x18: "needed", 0x19: "second last", 0x1A: "sufficient", 0x1B: "last"}  # MARS enums.inc
LINES = ((0x02000000, 0x02000400), (0x02000800, 0x02000C00))   # the banner's two lines in EWRAM: top and bottom tile
#                                                                rows of 28 tiles (mf text.c TextDisplayMessage)
TOTAL_LITERAL = 0x08083DCC                               # patch fusion-mars-total-metroids-message (MARS address)
BOX_W = 224


def station_table(out):
    """seeds/soma-pickups.json without the spot at SPOT, so that its Metroid is MARS's own for Samus too (in a
    --one-pool image a station-table spot gives its Aria thing, not MARS's item); its things go to SPOT_GETS_TO's
    (every soul must be given once)."""
    with open(os.path.join(C.projconfig.ROOT, "seeds", "soma-pickups.json"), encoding="utf-8") as f:
        s = json.load(f)
    at = lambda p: (p["area"], p["room"], p.get("x"), p.get("y"))  # noqa: E731
    gone = [p for p in s["spots"] if at(p) == SPOT]
    to = [p for p in s["spots"] if at(p) == SPOT_GETS_TO]
    if len(gone) != 1 or len(to) != 1:
        raise RuntimeError("seeds/soma-pickups.json has no single spot at %r or %r" % (SPOT, SPOT_GETS_TO))
    to[0]["gets"] += gone[0]["gets"]
    s["spots"], s["name"] = [p for p in s["spots"] if at(p) != SPOT], "goal-metroid-text"
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "station-table.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    return path


def minor_index(rom, area, room, x, y):
    tab = int.from_bytes(rom[MINORS_PTR - 0x08000000:MINORS_PTR - 0x08000000 + 4], "little") - 0x08000000
    for i in range(256):
        e = rom[tab + 16 * i:tab + 16 * i + 16]
        if (e[0], e[1], e[3], e[4]) == (area, room, x, y):
            return i
    return None


def line_ink(t, line):
    """(first x, last x) of the pixels of a banner line that are not the fill (4 bits a pixel, 0xF the fill), and the
    line's bytes."""
    xs, raw = [], b""
    for row in LINES[line]:
        d = bytes(t.mem(row, 28 * 32))
        raw += d
        for k in range(28):
            for y in range(8):
                for b in range(4):
                    v = d[32 * k + 4 * y + b]
                    for h in (0, 1):
                        if (v >> (4 * h)) & 0xF != 0xF:
                            xs.append(8 * k + 2 * b + h)
    return (min(xs), max(xs)) if xs else None, raw


def centred(widths, s):
    """(x, width) of a line centred on the banner as gomode.c lays it out (Fusion's glyph widths)."""
    import soma_pickups as SP
    w = SP.text_width(widths, s)
    return (BOX_W - w) // 2, w


def goal_metroid_text():
    import soma_pickups as SP
    if C.base_unavailable("mars"):
        return C.base_unavailable("mars")
    out = C.out_dir("goal-metroid-text")
    mut = _mutation("GOAL_TEXT_MUTATE", TEXT_MUTATIONS)
    spec = seedspec()
    spec["goal"]["metroids"] = {"count": TEXT_COUNT, "required": TEXT_COUNT}
    img, info = image("goal-metroid-text" + ("-mut-" + mut if mut else ""),
                      {TEXT_MUTATIONS[mut]: 1} if TEXT_MUTATIONS.get(mut) else None, spec=spec,
                      soma_pickups=station_table(out))
    if mut == "total":                                   # the literal put back: MARS's own TotalMetroidCount
        import fusion_base
        base = fusion_base.rom("mars")
        o = TOTAL_LITERAL - 0x08000000
        with open(img, "r+b") as f:
            f.seek(o)
            f.write(base[o:o + 4])
    rom = open(img, "rb").read()
    idx = minor_index(rom, *SPOT)
    widths = SP.char_widths(rom)
    graham, mars_line = centred(widths, "Defeat Graham."), (14, None)
    res = {"mutation": mut or None, "spot_index": idx,
           "defines": {k: info["defines"].get(k) for k in ("AOF_GOAL_FUSION", "AOF_GOAL_SEED", "AOF_ONE_POOL")},
           "total_literal": "0x%08X" % int.from_bytes(rom[TOTAL_LITERAL - 0x08000000:TOTAL_LITERAL - 0x08000000 + 4],
                                                       "little"),
           "graham_line_expected": graham}
    problems = []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    want(idx is not None and res["defines"] == {"AOF_GOAL_FUSION": "0x1", "AOF_GOAL_SEED": "0x1",
                                                 "AOF_ONE_POOL": "0x1"},
         "not the goal image from a seed, or no minor location at %r: %r", SPOT, res)
    if problems:
        res["problems"] = problems
        return False, res
    t, P, p = _session(img, out)

    def take(tag, held):
        """Samus holding `held` Metroids takes the spot's Metroid: its collected bit cleared, the room loaded, the
        tank of the room's slot 0 (which MARS's room load gives this location) written into the clip layer at its
        block as a seed's room data would hold it, the frozen Ridley before it taken away (its sprite's status 0), she
        stands in the block. Returns MARS's message and the box's two lines."""
        t.write(INFANTS, 8, held)
        o = TANKS_COLLECTED + idx // 8
        t.write(o, 8, t.read(o, 8) & ~(1 << (idx % 8)))
        room = warp(t, 0, DOOR_INTO_SPOT_ROOM)
        t.run(20)
        slot0 = t.read(ROOM_TANKS + 2, 8)
        data, stride = t.read(CLIP_LAYER, 32), t.read(CLIP_LAYER + 4, 16)
        t.write(data + 2 * (SPOT[3] * stride + SPOT[2]), 16, TANK_CLIP)
        for s in sprites(t):
            if s["id"] == FROZEN_RIDLEY and not s["sec"]:
                t.write(SPRITES + 0x38 * s["i"], 16, 0)
        t.run(2)
        for _ in range(3):
            t.write(F_X, 16, SPOT[2] * 64 + 32)
            t.write(F_Y, 16, (SPOT[3] + 1) * 64 - 1)
            t.run(1)
        r = {"held": held, "room": room, "tank_slot0": slot0, "touched": None, "closed": None}
        for f in range(900):
            lt = t.read(LAST_TANK, 16)
            if r["touched"] is None and lt:
                r["touched"] = f
            if r["touched"] is not None and f == r["touched"] + 60:
                m = t.read(LAST_ABILITY, 8)
                r["message"] = MSG.get(m, "0x%02X" % m)
                r["metroids"] = t.read(INFANTS, 8)
                r["line1"], r["_raw1"] = line_ink(t, 0)
                r["line2"], r["_raw2"] = line_ink(t, 1)
                t.shot(os.path.join(out, "%s-box.png" % tag))
            if r["touched"] is not None and not lt and f > r["touched"] + 60:
                r["closed"] = f
                break
            t.keys("A" if r["touched"] is not None and f > r["touched"] + 60 and f % 40 == 20 else "none")
            t.run(1)
        t.keys("none")
        t.run(10)
        return r

    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        t.run(120)
        a = res["A"] = {"required": t.read(REQUIRED, 8), "shown": t.read(SHOWN, 8), "world": world(t)}
        want(a["required"] == 0xFF and a["shown"] == TEXT_COUNT and a["world"]["read"] == 0,
             "A: the start-up's counts are not 0xFF and %d: %r", TEXT_COUNT, a)
        p1 = res["P1"] = take("P1", 1)
        want(p1.get("message") == "second last" and p1.get("metroids") == 2,
             "P1: the second of %d Metroids did not give MARS's \"1 more remains.\": %r", TEXT_COUNT,
             {k: v for k, v in p1.items() if not k.startswith("_")})
        p2 = res["P2"] = take("P2", 2)
        l2 = p2.get("line2")
        want(p2.get("message") == "last" and p2.get("metroids") == TEXT_COUNT,
             "P2: the last of %d Metroids did not give MARS's \"Found the last Infant Metroid.\": %r", TEXT_COUNT,
             {k: v for k, v in p2.items() if not k.startswith("_")})
        want(l2 is not None and abs(l2[0] - graham[0]) <= 2 and graham[0] + graham[1] - 6 <= l2[1] < graham[0] + graham[1],
             "P2: with Graham still to be beaten the second line is not \"Defeat Graham.\" centred at %d, %d px wide "
             "(ink %r)", graham[0], graham[1], l2)
        set_world(t, WORLD_GRAHAM)
        toks, ok = enter_by_exit(t, fusion_arrival("md-docking-hall"))
        r = res["R"] = {"in_play": ok, "required": t.read(REQUIRED, 8), "shown": t.read(SHOWN, 8),
                        "world": world(t)}
        want(ok and r["required"] == TEXT_COUNT and r["world"]["read"] == WORLD_GRAHAM,
             "R: after Graham's defeat a Fusion entry did not make go mode's count the seed's %d: %r", TEXT_COUNT, r)
        p3 = res["P3"] = take("P3", 2)
        l3 = p3.get("line2")
        want(p3.get("message") == "last" and l3 is not None and abs(l3[0] - mars_line[0]) <= 2
             and p3.get("_raw2") != p2.get("_raw2") and p3.get("_raw1") == p2.get("_raw1"),
             "P3: with Graham defeated the box is not MARS's own (line 1 as P2's, line 2 \"Return to Operations "
             "Deck.\" at x 14): %r", {k: v for k, v in p3.items() if not k.startswith("_")})
    finally:
        t.close()
    for k in ("P1", "P2", "P3"):
        for raw in ("_raw1", "_raw2"):
            res.get(k, {}).pop(raw, None)
    res["problems"] = problems + P + p.violations
    return not res["problems"], res


CHECKS = {"goal-gomode": goal_gomode, "goal-destruct": goal_destruct, "goal-flight": goal_flight,
          "goal-mimic": goal_mimic, "goal-way-back": goal_way_back, "goal-metroid-text": goal_metroid_text}
