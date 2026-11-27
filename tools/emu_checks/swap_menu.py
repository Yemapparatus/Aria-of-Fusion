"""R2 playtest, lane SW: "swap anywhere", asked for from the pause menu (docs/design/m15-swap-anywhere.md; the lead,
2026-11-22: "Pause menu entry"; src/aria/menu_swap.c, src/soma/swapmenu.c, src/fusion/menu_swap.c). Emulator only
(mGBA 0.10.5, HLE BIOS, through the save-chip tracer). Every frame is judged by adventure_play's rules; every swap is
judged as a crossing is (black from the first dark frame to the lit room, within the budget); every chip store must pass
the ownership rules.

swap-menu-castle   The demo image built with the swap rule "anywhere". The castle's 00-00, both heroes, Aria's menu:
  A  New as SOMA; a few steps left (he faces left); his HP set to a mark (55). START, UP: the hand on the eighth entry
     (cursor 7), SWAP's cells in row 19 white (palette 3, tiles 0x1F0-0x1F5). A: the menu closes, a re-entry into Aria
     (a resume entry) judged as a crossing; Samus stands where he stood (x within 4), facing left; the live block names
     Samus with his record at 55 (nobody healed); nothing saved (no checkpoint).
  B  Her energy set to a mark (30). START, UP, A: Soma where she stood, facing left, HP 55 from his record (not
     healed); the live block names Soma, her record at 30; nothing saved.
  C  The refusals: the menu open, Aria's boss-fight bit set (gEwramData+0x42C bit 1), UP onto SWAP: its cells dark
     (palette 10), A does nothing (still the menu, the cursor on SWAP, no hand-over); the same with the scene-hold bit
     (bit 0). B closes the menu.
swap-menu-station  The MARS demo image built with the swap rule "anywhere" and Soma's New on the station (Samus's start,
                   the Sector 1 elevator 1/41). Samus's pause (L's dialogue) and Soma's menu:
  A  New as SAMUS, her ride in, a step left. START, L: the dialogue is ours (its question and answers drawn: map cell
     (24, 8) empty, (7, 8) our first answer), the cursor on No (x 140); LEFT: 92 (Swap), LEFT: 44 (Warp), LEFT: 44;
     B closes it (the pause's map again). L, LEFT, A: the pause closes, a re-entry into Fusion (0x7FFD) judged as a
     crossing; Soma where she stood (x within 4), facing as she did; the live block names Soma; nothing saved.
  B  His menu, the room's hatches poked locked (gLockedHatches 1, gDoorUnlockTimer 0): START, UP: the hand on the fifth
     entry (4), SWAP dark; A: no hand-over. The hatches as they were; B, START, UP: SWAP white; A: Samus where he stood,
     standing (pose 0, not Fusion's loading pose 0x3D); the live block names Samus; nothing saved.
  C  Her pause with the hatches poked locked: L gives MARS's own dialogue (cell (24, 8) its No); B, B.
  D  Warp kept: the hatches as they were; START, L, LEFT, LEFT (Warp), A: (batch 14) the pause closes and the
     kernel's warp to start hands over to Fusion's KERNEL_LOCAL_WARP (warp-start has the rest).
  E  Main Deck room 0 (the docking bay; reached through its door 0, as goal_station.warp loads a room), a few steps left,
     away from the ship: L, Swap: Soma stands where she stood (x within 4, the same y), standing, not at the ship's
     spot (Fusion's room load puts a loaded file's hero there; the swap's resume keeps the saved position).
swap-menu-rules    The rule's other values, the images unchanged:
  R1 `make demo` (rule "save rooms"): New as SOMA in 00-00: SWAP is there and dark, A does nothing; his walk to the
     statue room 00-36 (demo_world.soma_start_to_statue): SWAP white, A swaps (Samus there).
  R2 The demo built with rule "never": START, UP: no SWAP; since batch 14 row 19 holds WARP alone (cursor 8, the
     word WARP), and LEFT does not reach a SWAP.
  R3 `make demo-mars` (rule "save rooms"): New as SAMUS in 1/41 (no save pad): L gives MARS's own dialogue.
swap-menu-window   goal-mimic's image (MARS, the one item pool, the station's goal, seed 1's tables, so the seed's swap
                   rule, "anywhere" by default) with the demo's starts and links (no opening scene in 00-00): the window
                   from the mimic's defeat to the Omega's.
  W1 New as SOMA (00-00): SWAP white; the live block's world flag bit 3 written as the station writes it: SWAP dark, A
     does nothing; bit 2 (the flight after the Omega) written too: SWAP white.
  W2 New as SAMUS (1/41): L's dialogue ours; MARS's SaxDefeated story flag set (the event counter below the Omega's):
     L gives MARS's own dialogue (and the station writes world bit 3, as gomode.c does).

Deliberate breakage (AOF_SWAP_MENU_MUTATE=NAME; results in m15-swap-anywhere.md 7):
  aria-no-entry     ARIA_MUT_MENU_NO_SWAP: no eighth entry                          -> castle A, rules R1
  aria-no-refusal   ARIA_MUT_MENU_NO_REFUSAL: the castle's SWAP never refused       -> castle C, rules R1, window W1
  aria-same-hero    ARIA_MUT_MENU_SAME_HERO: the swap re-enters with the same hero   -> castle A, B
  aria-no-restore   ARIA_MUT_MENU_NO_RESTORE: the spot read while the menu shows    -> castle A (x)
  fusion-no-entry   FUSION_MUT_MENU_NO_SWAP: Samus's dialogue never ours            -> station A
  fusion-no-refusal FUSION_MUT_MENU_NO_REFUSAL: hers never refused                  -> station C, rules R3, window W2
  loading-pose      FUSION_MUT_MENU_LOADING_POSE: the incoming hero in the loading pose -> station B
  soma-no-entry     SOMA_MUT_SWAP_NO_ENTRY: no fifth entry in his menu              -> station B
  soma-no-refusal   SOMA_MUT_SWAP_NO_REFUSAL: his SWAP never refused                -> station B
  soma-no-exit      SOMA_MUT_SWAP_NO_EXIT: his menu closes, no swap                 -> station B
  room0-ship        FUSION_MUT_ROOM0_SHIP: in Main Deck room 0 the resume puts the hero at the ship -> station E
  swap-keeps-motion FUSION_MUT_SWAP_KEEPS_MOTION: the incoming hero keeps the live copy's motion -> moving M2
swap-menu-moving   the lead's 2026-11-23 report: the hero walks, the pause opens mid-step, Swap; the hero stands still
                   from the choice to 60 frames in play, in each menu (swap_menu_moving's docstring).
"""
import hashlib
import os

from . import _common as C
from . import demo_world as W
from . import fusion_save as FS
from . import goal_station as G
from .adventure_play import MARS_DEMO_BASE, Session, choose, judge_window, launch, statue_save, wait_screen
from .heroes_play import A_HP_WORD, EQ_FUSION, EQ_SWAP, HOOK, SOMA_SWITCH, image as heroes_image
from .swap_statue import at, facts, image as statue_image

import sram_trace as T  # noqa: E402

MENU_MODE = 0x02000064                 # Aria: 1 in play, 6 the START menu
CURSOR = 0x02025553                    # Aria's main-page cursor (7: SWAP)
SCENE_FLAGS = 0x0200042C               # bit 0 a scene holds the hero, bit 1 a boss fight
BG0_MAP = 0x0600E000
SWAP_CELL_ARIA = BG0_MAP + (19 * 32 + 2) * 2
SWAP_CELL_SOMA = BG0_MAP + (16 * 32 + 2) * 2
SWAP_TILE = 0x1F0
NGR = 0x03001484                       # Fusion's gNonGameplayRam (the pause screen's data)
PAUSE_STATE, DIALOG_STAGE, CURSOR_X = NGR + 0x28, NGR + 7, NGR + 0x3A
F_MAP = 0x0600C000
MARK_CELL, FIRST_CELL = F_MAP + (8 * 32 + 24) * 2, F_MAP + (8 * 32 + 7) * 2
LOCKED_HATCHES, DOOR_UNLOCK_TIMER = 0x03004E3B, 0x03000046
F_MODE, F_DIR = 0x03000BDE, 0x03001256          # gMainGameMode, gSamusData.direction
SOMA_CUR = 0x0300678F                  # his menu's main cursor (struct Am +0xF)
SPOSE_LOADING_SAVE = 0x3D
SHIP_X = 1600                          # mf room.c RoomReset: a loaded file in Main Deck room 0 stands at block 25 (the ship)
POS_TOL = 4
HP_MARK, E_MARK = 55, 30

MUTATIONS = {"aria-no-entry": "ARIA_MUT_MENU_NO_SWAP", "aria-no-refusal": "ARIA_MUT_MENU_NO_REFUSAL",
             "aria-same-hero": "ARIA_MUT_MENU_SAME_HERO", "aria-no-restore": "ARIA_MUT_MENU_NO_RESTORE",
             "fusion-no-entry": "FUSION_MUT_MENU_NO_SWAP", "fusion-no-refusal": "FUSION_MUT_MENU_NO_REFUSAL",
             "loading-pose": "FUSION_MUT_MENU_LOADING_POSE", "soma-no-entry": "SOMA_MUT_SWAP_NO_ENTRY",
             "soma-no-refusal": "SOMA_MUT_SWAP_NO_REFUSAL", "soma-no-exit": "SOMA_MUT_SWAP_NO_EXIT",
             "room0-ship": "FUSION_MUT_ROOM0_SHIP", "swap-keeps-motion": "FUSION_MUT_SWAP_KEEPS_MOTION",
             "no-heal-other": "ARIA_MUT_NO_HEAL_OTHER",
             "soma-no-heal-other": "SOMA_MUT_NO_HEAL_OTHER", "lr-short-aria": "ARIA_MUT_LR_SHORT",
             "lr-short-soma": "SOMA_MUT_LR_SHORT", "swap-blocks-back": "FUSION_MUT_SWAP_BLOCKS_BACK",
             "wall-refusal-off": "ARIA_MUT_WALL_REFUSAL_OFF", "store-keeps-motion": "FUSION_MUT_STORE_KEEPS_MOTION",
             "warp-no-entry-aria": "ARIA_MUT_WARP_NO_ENTRY", "warp-in-place": "ARIA_MUT_WARP_IN_PLACE",
             "warp-no-entry-soma": "SOMA_MUT_WARP_NO_ENTRY", "warp-no-start": "FUSION_MUT_WARP_NO_START",
             "warp-no-restore": "KERNEL_MUT_WARP_NO_RESTORE", "warp-checkpoint-hero": "KERNEL_MUT_WARP_CHECKPOINT_HERO",
             "warp-mars": "FUSION_MUT_WARP_MARS"}


def _mutation():
    m = os.environ.get("AOF_SWAP_MENU_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SWAP_MENU_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def _defines():
    m = _mutation()
    return ({MUTATIONS[m]: 1}, "-mut-" + m) if m else (None, "")


def image(rule, base=None, soma_on_station=False):
    """The demo image (base's) with the swap rule `rule`; soma_on_station: his New starts where hers does."""
    d, tag = _defines()
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    if soma_on_station:
        opts["start_arrival_soma"] = opts["start_arrival_samus"]
    if d:
        opts["defines"] = d
    return C.build_variant("swap-menu" + C.base_suffix(base) + "-" + rule + ("-somafusion" if soma_on_station else "")
                           + tag, units="all", front_end=True, hero_screen=True, hero_units=True, links=W.LINKS,
                           swap_rule=rule, **opts)


def demo_image(base=None):
    """`make demo` (`make demo-mars`), or that image with the mutation's define."""
    d, tag = _defines()
    if not d:
        return heroes_image(base)
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    opts["defines"] = d
    return C.build_variant("swap-menu-demo" + C.base_suffix(base) + tag, units="all", front_end=True,
                           hero_screen=True, hero_units=True, links=W.LINKS, **opts)


def _sha(img):
    with open(img, "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()


# ---------------------------------------------------------------- the castle (Aria's menu)

def aria_menu_onto_swap(p):
    """START, then UP from SOULSET: the menu and where the hand went."""
    t = p.t
    p.press("START", 3, 50)
    p.press("UP", 3, 12)
    cell = t.read(SWAP_CELL_ARIA, 16)
    return {"mode": t.read(MENU_MODE, 8), "cursor": t.read(CURSOR, 8), "cell": "0x%04X" % cell,
            "white": cell == (3 << 12 | SWAP_TILE), "grey_or_white": (cell & 0xFFF) == SWAP_TILE and cell >> 12 in (3, 7),
            "dark": cell == (10 << 12 | SWAP_TILE)}


def reentry(p, P, what, engine):
    """A was pressed on Swap: run to the lit room after the re-entry; judged as a crossing."""
    t = p.t
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 200)
    rows += more
    if engine == "aria":
        more, _ = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 400)
    else:
        more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 400)
    rows += more
    f = judge_window(rows, engine, engine, what, P)
    ok = f.get("entry") in (("0xFFFD", "0xFFFC") if engine == "aria" else ("0x7FFD",))
    f["entry_is_resume"] = ok
    if not ok:
        P.append("%s: the re-entry is not %s's resume entry (%r)" % (what, engine, f.get("entry")))
    if engine == "aria":
        p.aria_ctl(300)
    else:
        p.fusion_playing(300)
    p.run(30)
    return f


def press_a_swap(p, P, what, engine):
    p.keys("A")
    return reentry(p, P, what, engine)


def refused_a(p, frames=60):
    """A on a refused entry: nothing happens (no token, the same screen). Returns whether anything moved."""
    t = p.t
    p.keys("A")
    rows = p.run(2)
    p.keys("none")
    rows += p.run(frames)
    return any(r["token"] is not None for r in rows)


def swap_menu_castle():
    name = "swap-menu-castle"
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    img, info = image("anywhere")
    res["image_sha1"] = _sha(img)

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def body():
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["new"] = launch(p, "aria", "A New as Soma", P)
        p.aria_ctl(300)
        p.run(200)                                         # the area's name card
        p.keys("LEFT")
        p.run(60)
        p.keys("none")
        p.run(20)
        # ---------------- A: Soma -> Samus from the menu
        a0 = at(t)
        t.write(A_HP_WORD, 16, HP_MARK)
        res["A_menu"] = m = aria_menu_onto_swap(p)
        t.shot(os.path.join(out, "A-menu.png"))
        want(m["mode"] == 6 and m["cursor"] == 7 and m["white"],
             "A: the menu's eighth entry is not SWAP under the hand: %r", m)
        res["A_swap"] = press_a_swap(p, P, "A Soma -> Samus", "aria")
        res["A_at"] = a1 = at(t)
        res["A"] = f = facts(t.sram())
        t.shot(os.path.join(out, "A-samus.png"))
        want(a0["left"] and a1["samus"] and a1["room"] == a0["room"] and abs(a1["x"] - a0["x"]) <= POS_TOL
             and a1["left"], "A: Samus does not stand where Soma stood (%r), facing left: %r", a0, a1)
        want(f["live"] and f["live"]["active"] == "samus" and f["live"]["soma_hp"] == HP_MARK and not f["saves"],
             "A: the live block does not name Samus with Soma's record at %d, or something was saved: %r", HP_MARK, f)
        # ---------------- B: Samus -> Soma from the menu, nobody healed
        t.write(EQ_SWAP, 16, E_MARK)
        p.run(4)
        res["B_menu"] = m = aria_menu_onto_swap(p)
        want(m["mode"] == 6 and m["cursor"] == 7 and m["white"], "B: Samus's menu has no SWAP under the hand: %r", m)
        res["B_swap"] = press_a_swap(p, P, "B Samus -> Soma", "aria")
        res["B_at"] = b1 = at(t)
        res["B"] = f = facts(t.sram())
        t.shot(os.path.join(out, "B-soma.png"))
        want(not b1["samus"] and b1["room"] == a1["room"] and abs(b1["x"] - a1["x"]) <= POS_TOL and b1["left"]
             and b1["hp_word"] == HP_MARK, "B: Soma not where she stood, facing left, with HP %d: %r", HP_MARK, b1)
        want(f["live"] and f["live"]["active"] == "soma" and f["live"]["samus_energy"]
             and f["live"]["samus_energy"][0] == E_MARK and not f["saves"],
             "B: the live block does not name Soma with her record at %d, or something was saved: %r", E_MARK, f)
        # ---------------- C: the refusals (a boss fight, a scene)
        for bit, tag in ((2, "fight"), (1, "scene")):
            p.press("START", 3, 50)
            v = t.read(SCENE_FLAGS, 32)
            t.write(SCENE_FLAGS, 32, v | bit)
            p.press("UP", 3, 12)
            cell = t.read(SWAP_CELL_ARIA, 16)
            moved = refused_a(p)
            c = res["C_" + tag] = {"cursor": t.read(CURSOR, 8), "mode": t.read(MENU_MODE, 8), "cell": "0x%04X" % cell,
                                   "handed_over": moved, "samus": t.read(HOOK, 32) == 0x56495331}
            t.shot(os.path.join(out, "C-%s.png" % tag))
            t.write(SCENE_FLAGS, 32, v)
            want(c["cursor"] == 7 and c["mode"] == 6 and cell == (10 << 12 | SWAP_TILE) and not moved
                 and not c["samus"], "C: SWAP not refused (dark, A doing nothing) in a %s: %r", tag, c)
            p.press("B", 3, 40)

    try:
        body()
    finally:
        res["session"] = s.close()
        res["session"].pop("final", None)
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- the station (Fusion's pause, Soma's menu)

def warp(p, area, door):
    """goal_station.warp (a room loaded through its door, as Fusion's door code does), its frames run through Play so
    that every one is judged."""
    t = p.t
    t.write(G.AREA, 8, area)
    t.write(G.DOOR, 8, door)
    t.write(G.DOOR_POS, 16, 0)
    t.write(G.DOOR_OFFSET, 16, 0)
    t.write(G.F_SUB, 16, G.SUB_LOADING_ROOM)
    p.until(lambda r: t.read(G.F_SUB, 16) == G.SUB_PLAYING and t.read(G.AREA, 8) == area, 400)
    p.run(10)
    return [t.read(G.AREA, 8), t.read(G.ROOM, 8)]


def f_where(t):
    return {"room": [t.read(FS.AREA, 8), t.read(FS.ROOM, 8)], "x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16),
            "pose": t.read(W.F_POSE, 8), "soma": bool(t.read(SOMA_SWITCH, 8)), "dir": t.read(F_DIR, 16)}


def l_dialog(t):
    m, first = t.read(MARK_CELL, 16), t.read(FIRST_CELL, 16)
    return {"pause": t.read(PAUSE_STATE, 8), "stage": t.read(DIALOG_STAGE, 8), "cx": t.read(CURSOR_X, 16),
            "mark": "0x%04X" % m, "ours": m == 0 and first == 0xF319, "fusions": m != 0}


def open_l(p):
    p.press("START", 3, 90)
    p.press("L", 3, 60)
    return l_dialog(p.t)


def close_pause(p):
    p.press("B", 3, 60)
    p.press("B", 3, 90)
    p.fusion_playing(200)
    p.run(10)


def soma_menu_onto_swap(p):
    t = p.t
    p.press("START", 3, 60)
    p.press("UP", 3, 12)
    cell = t.read(SWAP_CELL_SOMA, 16)
    return {"main": t.read(F_MODE, 16), "cur": t.read(SOMA_CUR, 8), "cell": "0x%04X" % cell,
            "white": cell == (3 << 12 | SWAP_TILE), "dark": cell == (10 << 12 | SWAP_TILE)}


def swap_menu_station():
    name = "swap-menu-station"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    res["image_sha1"] = _sha(img)

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def body():
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["new"] = launch(p, "fusion", "A New as Samus", P)
        res["ride"] = W.ride_in(p, P, "A")
        p.run(30)
        p.press("LEFT", 2, 30)
        # ---------------- A: her dialogue, its places, B, then Swap
        res["A_dialog"] = d = open_l(p)
        t.shot(os.path.join(out, "A-dialog.png"))
        xs = [d["cx"]]
        for _ in range(3):
            p.press("LEFT", 2, 8)
            xs.append(t.read(CURSOR_X, 16))
        res["A_places"] = xs
        want(d["ours"] and d["pause"] == 5 and xs == [140, 92, 44, 44],
             "A: L's dialogue is not ours with No, Swap, Warp at 140, 92, 44: %r %r", d, xs)
        p.press("B", 3, 60)
        res["A_closed"] = c = {"pause": t.read(PAUSE_STATE, 8)}
        want(c["pause"] == 0, "A: B did not close the dialogue back to the map: %r", c)
        p.press("L", 3, 60)
        w0 = f_where(t)
        p.press("LEFT", 2, 8)
        res["A_swap"] = press_a_swap(p, P, "A Samus -> Soma", "fusion")
        res["A_at"] = w1 = f_where(t)
        res["A"] = f = facts(t.sram())
        t.shot(os.path.join(out, "A-soma.png"))
        want(w1["soma"] and w1["room"] == w0["room"] and abs(w1["x"] - w0["x"]) <= POS_TOL and w1["dir"] == w0["dir"],
             "A: Soma does not stand where Samus stood, facing as she did (%r): %r", w0, w1)
        want(f["live"] and f["live"]["active"] == "soma" and not f["saves"],
             "A: the live block does not name Soma, or something was saved: %r", f)
        # ---------------- B: his menu: refused in a locked room, then Swap
        t.write(LOCKED_HATCHES, 8, 1)
        t.write(DOOR_UNLOCK_TIMER, 8, 0)
        res["B_locked"] = m = soma_menu_onto_swap(p)
        moved = refused_a(p)
        t.shot(os.path.join(out, "B-locked.png"))
        want(m["main"] == 3 and m["cur"] == 4 and m["dark"] and not moved,
             "B: his SWAP not refused (dark, A doing nothing) with the hatches locked: %r %r", m, moved)
        t.write(LOCKED_HATCHES, 8, 0)
        p.press("B", 3, 60)
        p.fusion_playing(200)
        p.run(10)
        w0 = f_where(t)
        res["B_menu"] = m = soma_menu_onto_swap(p)
        t.shot(os.path.join(out, "B-menu.png"))
        want(m["cur"] == 4 and m["white"], "B: his menu's fifth entry is not SWAP under the hand: %r", m)
        res["B_swap"] = press_a_swap(p, P, "B Soma -> Samus", "fusion")
        res["B_at"] = w1 = f_where(t)
        res["B"] = f = facts(t.sram())
        t.shot(os.path.join(out, "B-samus.png"))
        want(not w1["soma"] and w1["room"] == w0["room"] and abs(w1["x"] - w0["x"]) <= POS_TOL
             and w1["pose"] != SPOSE_LOADING_SAVE and w1["dir"] == w0["dir"],
             "B: Samus does not stand where Soma stood, as he faced, out of the loading pose (%r): %r", w0, w1)
        want(f["live"] and f["live"]["active"] == "samus" and not f["saves"],
             "B: the live block does not name Samus, or something was saved: %r", f)
        # ---------------- C: hers refused in a locked room: Fusion's own dialogue
        t.write(LOCKED_HATCHES, 8, 1)
        t.write(DOOR_UNLOCK_TIMER, 8, 0)
        res["C_dialog"] = d = open_l(p)
        t.shot(os.path.join(out, "C-dialog.png"))
        want(d["fusions"] and not d["ours"], "C: L's dialogue is ours with the hatches locked: %r", d)
        t.write(LOCKED_HATCHES, 8, 0)
        close_pause(p)
        # ---------------- D: Warp (batch 14: the kernel's warp to start, no longer MARS's reload)
        res["D_dialog"] = d = open_l(p)
        p.press("LEFT", 2, 8)
        p.press("LEFT", 2, 8)
        p.keys("A")
        res["D_go"] = warp_go(p, P, "D Samus's warp", "fusion", int(info["defines"]["AOF_LOCAL_WARP"], 0))
        want(d["ours"], "D: L's dialogue is not ours: %r", d)
        p.run(300)
        # ---------------- E: Main Deck room 0 (the docking bay), away from the ship: the swap is in place there too
        p.fusion_playing(600)
        p.run(30)
        res["E_room"] = warp(p, 0, 0)
        p.fusion_playing(300)
        p.run(60)
        p.keys("LEFT")
        p.run(40)
        p.keys("none")
        p.run(30)
        w0 = f_where(t)
        res["E_dialog"] = d = open_l(p)
        p.press("LEFT", 2, 8)
        res["E_swap"] = press_a_swap(p, P, "E Samus -> Soma in room 0", "fusion")
        res["E_at"] = w1 = f_where(t)
        t.shot(os.path.join(out, "E-room0.png"))
        want(w0["room"] == [0, 0] and abs(w0["x"] - SHIP_X) > 64 and d["ours"],
             "E: Samus is not in Main Deck room 0 away from the ship with our dialogue: %r %r", w0, d)
        want(w1["soma"] and w1["room"] == [0, 0] and abs(w1["x"] - w0["x"]) <= POS_TOL and w1["y"] == w0["y"]
             and w1["pose"] == 0, "E: Soma does not stand where Samus stood in room 0 (%r), standing: %r", w0, w1)

    try:
        body()
    finally:
        res["session"] = s.close()
        res["session"].pop("final", None)
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- the rule's other values

def swap_menu_rules():
    name = "swap-menu-rules"
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    # R1: make demo (save rooms)
    img, info = demo_image()
    res["R1_image_sha1"] = _sha(img)
    s = Session(out, "R1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["R1_new"] = launch(p, "aria", "R1 New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        res["R1_menu"] = m = aria_menu_onto_swap(p)
        moved = refused_a(p)
        t.shot(os.path.join(out, "R1-outside.png"))
        want(m["cursor"] == 7 and m["dark"] and not moved and t.read(MENU_MODE, 8) == 6,
             "R1: SWAP not refused outside a save room under the rule save rooms: %r %r", m, moved)
        p.press("B", 3, 40)
        p.aria_ctl(200)
        res["R1_walk"] = W.soma_start_to_statue(p, P, "R1")
        res["R1_room"] = list(W.a_room(t))
        res["R1_menu2"] = m = aria_menu_onto_swap(p)
        want(m["cursor"] == 7 and m["white"], "R1: SWAP not offered in the save room: %r", m)
        res["R1_swap"] = press_a_swap(p, P, "R1 Soma -> Samus", "aria")
        res["R1_at"] = a = at(t)
        want(a["samus"], "R1: no swap in the save room: %r", a)
    finally:
        res["R1_session"] = s.close()
        res["R1_session"].pop("final", None)
    # R2: never
    img, info = statue_image("never")
    s = Session(out, "R2", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["R2_new"] = launch(p, "aria", "R2 New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        res["R2_menu"] = m = aria_menu_onto_swap(p)
        m["word"] = label_word(t)
        p.press("LEFT", 3, 12)
        m["after_left"] = t.read(CURSOR, 8)
        # batch 14: row 19 holds WARP alone (warp to start is not a swap: no rule removes it)
        want(m["cursor"] == 8 and (int(m["cell"], 16) & 0x3FF) == SWAP_TILE and m["word"] == "WARP"
             and m["after_left"] == 8,
             "R2: the rule never shows SWAP, or not WARP alone on row 19 (UP from SOULSET, LEFT no SWAP): %r", m)
        p.press("B", 3, 40)
    finally:
        res["R2_session"] = s.close()
        res["R2_session"].pop("final", None)
    # R3: make demo-mars (save rooms), Samus in 1/41
    na = C.base_unavailable(MARS_DEMO_BASE)
    if not na:
        img, info = demo_image(MARS_DEMO_BASE)
        s = Session(out, "R3", img, info, b"\xff" * T.SRAM_SIZE, P)
        p = s.open()
        t = p.t
        try:
            wait_screen(p)
            choose(p, "A", "A", "UP")
            res["R3_new"] = launch(p, "fusion", "R3 New as Samus", P)
            W.ride_in(p, P, "R3")
            p.run(30)
            res["R3_dialog"] = d = open_l(p)
            t.shot(os.path.join(out, "R3-dialog.png"))
            want(d["fusions"] and not d["ours"], "R3: L's dialogue is ours outside a save room (rule save rooms): %r",
                 d)
            close_pause(p)
        finally:
            res["R3_session"] = s.close()
            res["R3_session"].pop("final", None)
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- the window from the mimic to the Omega

def swap_menu_window():
    name = "swap-menu-window"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    d, tag = _defines()
    opts = dict(units="all", front_end=True, hero_screen=True, hero_units=True, fusion_base="mars",
                samus_pickups="seeds/samus-pickups.json", soma_pickups="seeds/soma-pickups.json", one_pool=True,
                ship_depart=True, seed_tables=G.seedspec(), links=W.LINKS)
    opts.update(W.starts())
    if d:
        opts["defines"] = d
    img, info = C.build_variant("swap-menu-goal" + tag, **opts)
    res["image_sha1"] = _sha(img)
    res["swap_rule"] = info.get("swap_rule")

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    # W1: the castle. The chip is written by the check (the world flag, as another engine writes it), so this session
    # is not judged for ownership (goal_station's sessions are not either); its frames are.
    t, P1, p = G._session(img, out)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["W1_new"] = launch(p, "aria", "W1 New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        res["W1_menu0"] = m = aria_menu_onto_swap(p)
        want(m["cursor"] == 7 and m["white"], "W1: SWAP not offered before the mimic: %r", m)
        p.press("B", 3, 40)
        p.aria_ctl(200)
        G.set_world(t, G.WORLD_MIMIC)
        res["W1_world"] = G.world(t)
        res["W1_menu"] = m = aria_menu_onto_swap(p)
        moved = refused_a(p)
        t.shot(os.path.join(out, "W1-mimic.png"))
        want(m["cursor"] == 7 and m["dark"] and not moved, "W1: SWAP not refused after the mimic: %r %r", m, moved)
        p.press("B", 3, 40)
        p.aria_ctl(200)
        G.set_world(t, G.WORLD_FLOWN)
        res["W1_menu2"] = m = aria_menu_onto_swap(p)
        want(m["cursor"] == 7 and m["white"], "W1: SWAP refused after the flight after the Omega: %r", m)
        p.press("B", 3, 40)
        t.shot(os.path.join(out, "W1-end.png"))
    finally:
        t.close()
        P.extend(P1)
        if p.violations:
            P.append("W1: %d frames broke the rules, first %r" % (len(p.violations), p.violations[:3]))
    # W2: the station
    s = Session(out, "W2", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["W2_new"] = launch(p, "fusion", "W2 New as Samus", P)
        W.ride_in(p, P, "W2")
        p.run(30)
        res["W2_dialog0"] = d = open_l(p)
        t.shot(os.path.join(out, "W2-before.png"))
        want(d["ours"], "W2: L's dialogue is not ours before the mimic: %r", d)
        close_pause(p)
        t.write(G.STORY_FLAGS, 16, t.read(G.STORY_FLAGS, 16) | G.SAX_DEFEATED)
        res["W2_event"] = t.read(0x03000B87, 8)
        res["W2_dialog"] = d = open_l(p)
        t.shot(os.path.join(out, "W2-mimic.png"))
        want(d["fusions"] and not d["ours"] and res["W2_event"] < 0x6C, "W2: L's dialogue is ours after the mimic: %r",
             d)
        close_pause(p)
    finally:
        res["W2_session"] = s.close()
        res["W2_session"].pop("final", None)
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- the lead, 2026-11-23: still through the swap

def _still(p, P, what, engine, read, stand, x0=None):
    """A was just pressed (keys none from here): every frame to the incoming hero in play and 60 frames more, the place
    read (x, y); judged: through the fade and the re-entry no place but the one at the choice (frames whose read is
    the black screen's zero excepted; in the castle none is judged there: Aria's menu shows its art at camera 0 and the
    room is not loaded yet, so x0 is read in play as the pause opens), and in play the same x and y for 60 frames with
    no key held (the hero stands in open space: nothing moves him, he does not fall)."""
    t = p.t
    x0 = x0 or read(t)
    seen, rows = [], []
    rows += p.run(2)
    p.keys("none")
    ok_play = (lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4) if engine == "aria" else \
        (lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1 and t.read(G.F_SUB, 16) == G.SUB_PLAYING)
    for _ in range(500):
        r = p.run(1)[0]
        rows.append(r)
        if engine == "fusion":
            seen.append(read(t))
        if r["token"] is None and ok_play(r) and len(rows) > 20:
            break
    if engine == "aria":
        p.aria_ctl(300)
    after = []
    for _ in range(60):
        p.run(1)
        after.append(read(t))
    moved = sorted({tuple(v) for v in seen if v != x0 and v != [0, 0] and v[0] != 0})
    res = {"choice": x0, "places_during": [list(v) for v in moved][:8], "in_play": after[0], "after_60": after[-1],
           "still_in_play": all(v == after[0] for v in after), "who": stand(t)}
    if moved or after[0] != x0 or not res["still_in_play"]:
        P.append("%s: the hero moved after Swap (at the choice %r; during the fade %r; in play %r to %r)" % (
            what, x0, res["places_during"], after[0], after[-1]))
    return res


MARS_START_PTR = 0x087FF014           # MARS address: StartingLocationPointer (its ReservedPatcherAddrs + 0x14)
F_LIVE0 = 0x1400                       # file 1's Fusion live copy on the chip (m1-front-end.md 1); SamusState at +0x60


def mars_start(t):
    """MARS's StartingLocation, read in the image: area, room, door, x, y."""
    a = t.read(MARS_START_PTR, 32)
    return [t.read(a, 8), t.read(a + 1, 8), t.read(a + 2, 8), t.read(a + 4, 16), t.read(a + 6, 16)]


def _warp_still(p, P, out):
    """Samus in play: START, L, LEFT, LEFT (Warp), A: MARS's warp to start; judged in play at its StartingLocation and
    still for 60 frames with no key held."""
    t = p.t
    p.run(30)
    p.press("START", 3, 90)
    p.press("L", 3, 60)
    p.press("LEFT", 3, 8)
    p.press("LEFT", 3, 8)
    res = {"dialog": l_dialog(t), "start": mars_start(t)}
    p.keys("A")
    p.run(2)
    p.keys("none")
    p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1
            and t.read(G.F_SUB, 16) == G.SUB_PLAYING, 400)
    after = []
    for _ in range(60):
        p.run(1)
        after.append([t.read(FS.AREA, 8), t.read(FS.ROOM, 8), t.read(W.F_X, 16), t.read(W.F_Y, 16)])
    t.shot(os.path.join(out, "M4-end.png"))
    st = res["start"]
    res.update({"in_play": after[0], "after_60": after[-1], "still": all(v == after[0] for v in after)})
    if after[0] != [st[0], st[1], st[3], st[4]] or not res["still"]:
        P.append("M4: after Samus's warp to start she is not still at MARS's start %r (in play %r, 60 frames on %r)"
                 % (st, after[0], after[-1]))
    return res


def swap_menu_moving():
    """swap-menu-moving: the lead's 2026-11-23 report ("If I pause when actively walking, and then use the swap feature,
    the character continues moving during the loading animation, phasing through walls"). In each menu the hero walks,
    the pause opens with the direction still held (mid-step), the keys are let go, Swap is chosen; from the choice to 60
    frames after the incoming hero is in play the place may not change:
      M1 the castle's START menu: Soma walking left in 00-00 -> Samus;
      M2 Soma's menu on the station: Soma walking left at 1/41 -> Samus (measured before the fix: she slid on at -48 a
         frame from the first frame of play, off the platform and down the shaft);
      M3 Samus's L dialogue on the station: Samus walking left at 1/41 -> Soma;
      M4 (the lead, 2026-11-26: "I had the same momentum bug occur when I warped to start") after M2: the live copy
         M2's swap stored while Soma walked holds no motion (its SamusState velocities 0, read on the chip: MARS's warp
         reloaded such a copy, and a statue save makes it the committed one a warp restores; measured before the fix:
         -48, and she slid left from the first frame of play out of the room); then Samus's L dialogue, Warp: she
         arrives at MARS's StartingLocation (read from the image through MARS's pointer) and stands still there for 60
         frames.
    Breakages: swap-keeps-motion (FUSION_MUT_SWAP_KEEPS_MOTION, the live copy's motion kept on a swap's re-entry) fails
    M2; store-keeps-motion (FUSION_MUT_STORE_KEEPS_MOTION, the copy stored with the motion) fails M4."""
    name = "swap-menu-moving"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def aread(t):
        return [W.a_x(t), t.read(0x020004E4 + 0x46, 16)]

    def fread(t):
        return [t.read(W.F_X, 16), t.read(W.F_Y, 16)]

    def walk_and_pause(p, d="LEFT", n=20, read=None):
        """Walk n frames, then START with the direction still held, frame by frame until the pause takes over; the
        place read on the last frame in play."""
        t = p.t
        p.keys(d)
        p.run(n)
        last = read(t) if read else None
        p.keys(d + "+START")
        for i in range(6):
            p.run(1)
            if read and t.read(MENU_MODE, 8) == 1:
                last = read(t)
        p.keys("none")
        return last

    # M1: the castle
    img, info = image("anywhere")
    s = Session(out, "M1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["M1_new"] = launch(p, "aria", "M1 New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        x0 = walk_and_pause(p, read=aread)
        p.run(50)
        p.press("UP", 3, 12)
        p.keys("A")
        res["M1"] = _still(p, P, "M1 castle Soma -> Samus", "aria", aread, lambda t: at(t)["samus"], x0)
        t.shot(os.path.join(out, "M1-end.png"))
        if not res["M1"]["who"]:
            P.append("M1: no swap")
    finally:
        res["M1_session"] = s.close()
        res["M1_session"].pop("final", None)
    # M2, M3: the station
    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    for tag, down, what in (("M2", "DOWN", "Soma's menu"), ("M3", "UP", "Samus's L dialogue")):
        s = Session(out, tag, img, info, b"\xff" * T.SRAM_SIZE, P)
        p = s.open()
        t = p.t
        try:
            wait_screen(p)
            choose(p, "A", "A", down)
            res[tag + "_new"] = launch(p, "fusion", tag + " New", P)
            W.ride_in(p, P, tag)
            p.run(30)
            soma0 = bool(t.read(SOMA_SWITCH, 8))
            walk_and_pause(p)
            p.run(60)
            if tag == "M2":
                p.press("UP", 3, 12)
            else:
                p.press("L", 3, 60)
                p.press("LEFT", 2, 8)
            p.keys("A")
            res[tag] = _still(p, P, "%s %s" % (tag, what), "fusion", fread, lambda t: bool(t.read(SOMA_SWITCH, 8)))
            t.shot(os.path.join(out, tag + "-end.png"))
            if res[tag]["who"] == soma0:
                P.append("%s: no swap" % tag)
            if tag == "M2":
                chip = t.sram()
                res["M4_stored"] = v = [int.from_bytes(chip[F_LIVE0 + o:F_LIVE0 + o + 2], "little", signed=True)
                                        for o in (0x7A, 0x7C)]
                if v != [0, 0]:
                    P.append("M4: the live copy M2's swap stored keeps Soma's walk (velocity %r)" % v)
                res["M4"] = _warp_still(p, P, out)
        finally:
            res[tag + "_session"] = s.close()
            res[tag + "_session"].pop("final", None)
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- the lead, 2026-11-24: save rooms heal both heroes

DOOR_TABLE_LIT = 0x080693F0            # the literal holding sAreaDoorPointers (Fusion; MARS may move the table)
DOOR_STRIDE = 12
RECHARGE_PADS = (0x28, 0x29, 0x2A)     # PSPRITE_ENERGY_RECHARGE_PAD, _AMMO_, _ENERGY_AMMO_ (mf constants/sprite.h)
S1_RECHARGE = (1, 11)                  # Sector 1's Entrance Recharge Room (Randovania's room 11)


def door_into(t, area, room):
    """The index of the first door of `area` that lies in `room` (Fusion's door list, read in the image)."""
    d = t.read(t.read(DOOR_TABLE_LIT) + 4 * area)
    for i in range(255):
        b = t.mem(d + i * DOOR_STRIDE, 2)
        if b[0] == 0:
            return None
        if b[1] == room:
            return i
    return None


def pad_x(t):
    for i in range(24):
        e = 0x03000140 + 0x38 * i
        if t.read(e, 16) & 1 and t.read(e + 0x1D, 8) in RECHARGE_PADS and not t.read(e + 0x34, 8) & 0x80:
            return t.read(e + 4, 16)
    return None


def swap_heal_check():
    """swap-heal: the lead, 2026-11-24: "Recharge rooms and Aria save rooms should heal both Soma and Samus".
      H1 the castle (the demo with rule anywhere): New as SOMA, his HP set to 55, the menu's Swap: Samus, his record at
         55. Aria's room request into the save room 00-14, her walk to the statue, UP: the statue's touch: his record's
         HP is his maximum again (the other hero healed); B.
      H2 the station (the MARS demo with rule anywhere): New as SAMUS, her energy set to 30 and her missiles to 1, L's
         Swap: Soma. Sector 1's recharge room (1/11) loaded through its door, his walk onto the pad, its fill: her
         figures (Fusion's gEquipment while he is the hero) at their maxima.
    Breakages: no-heal-other (ARIA_MUT_NO_HEAL_OTHER) fails H1; soma-no-heal-other (SOMA_MUT_NO_HEAL_OTHER) fails H2."""
    from . import statue_twice as ST
    from .crossing_progress import aria_room_request
    name = "swap-heal"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    img, info = image("anywhere")
    s = Session(out, "H1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["H1_new"] = launch(p, "aria", "H1 New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        full = t.read(A_HP_WORD, 16)
        t.write(A_HP_WORD, 16, HP_MARK)
        aria_menu_onto_swap(p)
        press_a_swap(p, P, "H1 Soma -> Samus", "aria")
        res["H1_before"] = f = facts(t.sram())
        want(f["live"] and f["live"]["active"] == "samus" and f["live"]["soma_hp"] == HP_MARK,
             "H1: his record is not at %d after the swap: %r", HP_MARK, f)
        ptr = aria_room_request(t, 0, 14, 0x60, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(30)
        ST.walk_to_statue(p)
        res["H1_open"] = d = SS_open(p)
        res["H1_after"] = f = facts(t.sram())
        t.shot(os.path.join(out, "H1-statue.png"))
        want(f["live"] and f["live"]["soma_hp"] == full,
             "H1: the statue's touch did not fill his record (HP %d expected): %r %r", full, f, d)
        p.press("B", 3, 30)
    finally:
        res["H1_session"] = s.close()
        res["H1_session"].pop("final", None)

    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    s = Session(out, "H2", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["H2_new"] = launch(p, "fusion", "H2 New as Samus", P)
        W.ride_in(p, P, "H2")
        p.run(30)
        t.write(EQ_FUSION, 16, 30)
        t.write(EQ_FUSION + 4, 16, 1)
        p.run(4)
        open_l(p)
        p.press("LEFT", 2, 8)
        press_a_swap(p, P, "H2 Samus -> Soma", "fusion")
        res["H2_before"] = b = {"energy": t.read(EQ_FUSION, 16), "missiles": t.read(EQ_FUSION + 4, 16),
                                "soma": bool(t.read(SOMA_SWITCH, 8))}
        want(b["soma"] and b["energy"] == 30, "H2: not Soma with her energy at 30: %r", b)
        door = door_into(t, *S1_RECHARGE)
        res["H2_room"] = warp(p, S1_RECHARGE[0], door)
        p.fusion_playing(300)
        p.run(30)
        px = pad_x(t)
        res["H2_pad_x"] = px
        if px is not None:
            for _ in range(300):
                x = t.read(W.F_X, 16)
                if abs(x - px) <= 8:
                    break
                p.keys("RIGHT" if x < px else "LEFT")
                p.run(1)
            p.keys("none")
        p.run(600)
        res["H2_after"] = a = {"energy": [t.read(EQ_FUSION, 16), t.read(EQ_FUSION + 2, 16)],
                               "missiles": [t.read(EQ_FUSION + 4, 16), t.read(EQ_FUSION + 6, 16)],
                               "pb": [t.read(EQ_FUSION + 8, 8), t.read(EQ_FUSION + 9, 8)], "x": t.read(W.F_X, 16)}
        t.shot(os.path.join(out, "H2-recharge.png"))
        want(res["H2_room"] == list(S1_RECHARGE) and px is not None, "H2: not in the recharge room with a pad: %r", res)
        want(a["energy"][0] == a["energy"][1] and a["energy"][1] > 30,
             "H2: his recharge did not fill her energy: %r", a)
    finally:
        res["H2_session"] = s.close()
        res["H2_session"].pop("final", None)
    res["problems"] = P
    return not P, res


def SS_open(p):
    from . import swap_statue as SWS
    return SWS.open_dialogue(p)


# ---------------------------------------------------------------- the lead, 2026-11-24: L and R held ask for a swap

def lr_hold(p, keys, n, after=60):
    """Hold keys n frames, let go, run `after` frames: whether a hand-over began (a token)."""
    p.keys(keys)
    rows = p.run(n)
    p.keys("none")
    rows += p.run(after)
    return any(r["token"] is not None for r in rows)


def lr_swap(p, P, what, engine):
    """L and R held until the hand-over (at most 200 frames), then the re-entry judged as a crossing."""
    p.keys("L+R")
    rows = []
    for _ in range(200):
        r = p.run(1)[0]
        rows.append(r)
        if r["token"] is not None:
            break
    p.keys("none")
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == engine and (
        r["a_gs"] == 4 if engine == "aria" else r["f_mode"] == 1), 400)
    rows += more
    f = judge_window(rows, engine, engine, what, P)
    f["held_frames"] = next((i for i, r in enumerate(rows) if r["token"] is not None), None)
    if engine == "aria":
        p.aria_ctl(300)
    else:
        p.fusion_playing(300)
    p.run(30)
    return f


def swap_lr():
    """swap-lr: the lead, 2026-11-24: "Add a feature to swap characters by holding the two triggers".
      L1 the castle (the demo with rule anywhere), New as SOMA in 00-00: no swap from R held with L tapped four times
         (his back dash under a held R), from L+R+LEFT held 90 frames, from L+R held 30 frames, nor from L+R held 90
         frames in a boss fight (the fight bit poked); L+R held: Samus, judged as a crossing; L+R held again: Soma.
      L2 the station (the MARS demo with rule anywhere), New as SAMUS at 1/41: no swap from L+R+B held 90 frames (her
         diagonal shots with missiles armed), from L+R+LEFT 90 frames, from L+R 30 frames, nor from L+R 90 frames with
         the room's hatches locked (poked); L+R held: Soma; L+R held again: Samus.
    Breakages: lr-short-aria (ARIA_MUT_LR_SHORT, 4 frames enough) fails L1; lr-short-soma (SOMA_MUT_LR_SHORT) fails
    L2."""
    name = "swap-lr"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    img, info = image("anywhere")
    s = Session(out, "L1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["L1_new"] = launch(p, "aria", "L1 New as Soma", P)
        p.aria_ctl(300)
        p.run(200)
        p.keys("R")
        rows = p.run(20)
        for _ in range(4):
            p.keys("R+L")
            rows += p.run(4)
            p.keys("R")
            rows += p.run(10)
        p.keys("none")
        rows += p.run(60)
        no = {"dash": any(r["token"] is not None for r in rows)}
        no["direction"] = lr_hold(p, "L+R+LEFT", 90)
        no["short"] = lr_hold(p, "L+R", 30)
        v = t.read(SCENE_FLAGS, 32)
        t.write(SCENE_FLAGS, 32, v | 2)
        no["fight"] = lr_hold(p, "L+R", 90)
        t.write(SCENE_FLAGS, 32, v)
        p.run(20)
        res["L1_no"] = no
        want(not any(no.values()) and not at(t)["samus"], "L1: a swap where none may be: %r", no)
        res["L1_swap"] = lr_swap(p, P, "L1 Soma -> Samus", "aria")
        res["L1_samus"] = a = at(t)
        want(a["samus"], "L1: L+R held did not swap to Samus: %r", a)
        res["L1_swap2"] = lr_swap(p, P, "L1 Samus -> Soma", "aria")
        res["L1_soma"] = a = at(t)
        want(not a["samus"], "L1: L+R held did not swap back to Soma: %r", a)
    finally:
        res["L1_session"] = s.close()
        res["L1_session"].pop("final", None)

    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    s = Session(out, "L2", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["L2_new"] = launch(p, "fusion", "L2 New as Samus", P)
        W.ride_in(p, P, "L2")
        p.run(30)
        no = {"fire": lr_hold(p, "L+R+B", 90), "direction": lr_hold(p, "L+R+LEFT", 90), "short": lr_hold(p, "L+R", 30)}
        t.write(LOCKED_HATCHES, 8, 1)
        t.write(DOOR_UNLOCK_TIMER, 8, 0)
        no["locked"] = lr_hold(p, "L+R", 90)
        t.write(LOCKED_HATCHES, 8, 0)
        p.run(20)
        res["L2_no"] = no
        want(not any(no.values()) and not t.read(SOMA_SWITCH, 8), "L2: a swap where none may be: %r", no)
        res["L2_swap"] = lr_swap(p, P, "L2 Samus -> Soma", "fusion")
        res["L2_soma"] = w = f_where(t)
        want(w["soma"], "L2: L+R held did not swap to Soma: %r", w)
        res["L2_swap2"] = lr_swap(p, P, "L2 Soma -> Samus", "fusion")
        res["L2_samus"] = w = f_where(t)
        want(not w["soma"], "L2: L+R held did not swap back to Samus: %r", w)
    finally:
        res["L2_session"] = s.close()
        res["L2_session"].pop("final", None)
    res["problems"] = P
    return not P, res


# ---------------------------------------------------------------- the lead, 2026-11-26: a swap keeps broken blocks

S1_BLOCK_ROOM = (1, 5)                 # a Sector 1 room of the MARS demo with one breakable block on Samus's path
S1_BLOCK = (19, 10)                    # its block (MARS's ClipdataTile 0x5B: a shot block that does not reform)


def f_clip_at(t, bx, by):
    p, w = t.read(0x0300009C, 32), t.read(0x030000A0, 16)
    return t.read(p + 2 * (by * w + bx), 16)


def f_solid_under(t):
    """The clip tile at the hero's feet (her x, the block above her y) if it is not air, else []. The block is one tall
    in a morph-ball passage, so the feet's tile is the hero's whole body there."""
    x, y = t.read(W.F_X, 16), t.read(W.F_Y, 16)
    c = f_clip_at(t, x // 64, (y - 1) // 64)
    return [(x // 64, (y - 1) // 64, c)] if c else []


def swap_blocks():
    """swap-blocks: the lead, 2026-11-26: "If the player stands where a breakable block was and then swaps characters,
    that character will swap and clip inside the new blocks". The station (the MARS demo with rule anywhere): New as
    SAMUS; Sector 1's room 1/5 loaded through its door; her walk right until the shot block (19, 10), the mouth of a
    one-block morph-ball passage, stops her; crouched shots until it breaks (its clip tile air); the ball, rolled into
    its place; L's Swap: Soma. Judged: the block is still air after the swap, Soma is where she was, and the tile at his
    feet is air; then his swap back from his menu: the same for Samus. The castle (the demo with rule anywhere), New as SOMA: B2 00-35's breakable wall
    broken as Aria records it (its flag), the room loaded: no wall; the menu's Swap: still no wall, the flag kept. B3
    05-14, whose two walls carry no flag: one wall's entity removed (broken): SWAP is dark and A does nothing.
    B4 the station's other kinds (MARS's ClipdataTile): power bomb, reforming and non-reforming shot blocks, speed
    blocks of both kinds, crumble, never-reforming bomb blocks and both bomb chains, in Main Deck 0/7, 0/47, 0/17 and
    Sector 1 1/37 (BLOCK_KINDS): each room loaded through its door, its blocks made air (as broken), a swap (by turns
    her L dialogue and his menu): every broken one still air, the room's control block of the same kind untouched.
    Breakages: swap-blocks-back (FUSION_MUT_SWAP_BLOCKS_BACK, nothing kept) fails B1 and B4; wall-refusal-off
    (ARIA_MUT_WALL_REFUSAL_OFF) fails B3."""
    name = "swap-blocks"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    s = Session(out, "B1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    bx, by = S1_BLOCK
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["new"] = launch(p, "fusion", "B1 New as Samus", P)
        W.ride_in(p, P, "B1")
        p.run(30)
        res["room"] = warp(p, S1_BLOCK_ROOM[0], M_door(t))
        p.fusion_playing(300)
        p.run(30)
        res["block_before"] = "0x%04X" % f_clip_at(t, bx, by)
        last, still = None, 0
        for _ in range(600):                                 # right until the block stops her (20 frames still)
            p.keys("RIGHT")
            p.run(1)
            x = t.read(W.F_X, 16)
            still = still + 1 if x == last else 0
            last = x
            if still >= 20:
                break
        p.keys("none")
        p.run(10)
        res["stopped_x"] = t.read(W.F_X, 16)
        p.press("DOWN", 2, 10)                               # crouched (one DOWN: two would morph her)
        for _ in range(20):                                  # crouched shots
            p.press("B", 2, 10)
            if f_clip_at(t, bx, by) == 0:
                break
        p.run(40)
        res["block_broken"] = "0x%04X" % f_clip_at(t, bx, by)
        want(res["block_before"] == "0x005B" and f_clip_at(t, bx, by) == 0,
             "B1: the block (%d, %d) was not there to break, or did not break: %r", bx, by, res)
        target = bx * 64 + 32
        p.press("DOWN", 2, 20)                               # the ball (from the crouch)
        for _ in range(200):                                 # into its place (the room's Hornoads kept off her:
            t.write(0x03001249, 8, 60)                       # gSamusData.invincibilityTimer, as after a hit)
            x = t.read(W.F_X, 16)
            if abs(x - target) <= 4:
                break
            p.keys("RIGHT" if x < target else "LEFT")
            p.run(1)
        p.keys("none")
        p.run(30)
        w0 = f_where(t)
        res["stand"] = w0
        want(w0["x"] // 64 == bx, "B1: Samus is not standing in the block's place: %r", w0)
        open_l(p)
        p.press("LEFT", 2, 8)
        res["swap"] = press_a_swap(p, P, "B1 Samus -> Soma", "fusion")
        res["after"] = w1 = f_where(t)
        res["block_after"] = "0x%04X" % f_clip_at(t, bx, by)
        res["solid_under"] = su = f_solid_under(t)
        t.shot(os.path.join(out, "B1-soma.png"))
        want(w1["soma"] and f_clip_at(t, bx, by) == 0 and not su and abs(w1["x"] - w0["x"]) <= POS_TOL,
             "B1: after the swap the block is back or Soma is in solid ground: block %s, under him %r, %r",
             res["block_after"], su, w1)
        p.run(30)
        aria_like = soma_menu_onto_swap(p)
        res["swap2"] = press_a_swap(p, P, "B1 Soma -> Samus", "fusion")
        res["after2"] = w2 = f_where(t)
        res["block_after2"] = "0x%04X" % f_clip_at(t, bx, by)
        res["solid_under2"] = su = f_solid_under(t)
        want(not w2["soma"] and f_clip_at(t, bx, by) == 0 and not su,
             "B1: after the swap back the block is back or Samus is in solid ground: block %s, under her %r, %r",
             res["block_after2"], su, w2)
        p.press("DOWN", 2, 20)                               # free to leave: the ball, rolled left out of the passage
        p.keys("LEFT")
        p.run(60)
        p.keys("none")
        p.run(10)
        res["left_out"] = w3 = f_where(t)
        want(w3["x"] < w2["x"] - 32, "B1: Samus could not roll out of the passage after the swap back: %r %r", w2, w3)
        res["menu2"] = aria_like
    finally:
        res["B1_session"] = s.close()
        res["B1_session"].pop("final", None)

    # B2, B3: the castle (the demo with rule anywhere)
    from .crossing_progress import aria_room_request
    img, info = image("anywhere")
    s = Session(out, "B2", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "DOWN")
        res["B2_new"] = launch(p, "aria", "B2 New as Soma", P)
        p.aria_ctl(300)
        # B2: 00-35's breakable wall (var B 32: its flag bit 0 of gEwramData+0x348) broken as Aria records it
        t.write(WALL_FLAGS, 32, t.read(WALL_FLAGS, 32) | 1)
        ptr = aria_room_request(t, 0, 35, 0x40, 0x180)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(60)
        res["B2_walls"] = w0 = castle_walls(t)
        aria_menu_onto_swap(p)
        press_a_swap(p, P, "B2 Soma -> Samus", "aria")
        res["B2_after"] = w1 = castle_walls(t)
        res["B2_at"] = a = at(t)
        want(not w0 and not w1 and a["samus"] and t.read(WALL_FLAGS, 32) & 1,
             "B2: 00-35's broken wall is back after the swap (or was there): %r %r %r", w0, w1, a)
        # B3: 05-14 (its two walls have no flag): one wall's entity gone (broken): the swap is refused there
        ptr = aria_room_request(t, 5, 14, 0x40, 0x80)
        p.until(lambda r: r["a_room"] == ptr, 600)
        p.aria_ctl(1200)
        p.run(60)
        res["B3_walls"] = w = castle_walls(t)
        if w:
            t.write(A_ENT_BASE + A_ENT_SZ * w[0]["slot"], 32, 0)     # the wall's entity removed, as broken
        p.run(4)
        res["B3_menu"] = m = aria_menu_onto_swap(p)
        moved = refused_a(p)
        t.shot(os.path.join(out, "B3-refused.png"))
        want(len(w) == 2 and m["cursor"] == 7 and m["dark"] and not moved,
             "B3: with an unflagged wall broken in 05-14 the swap is not refused: %r %r %r", w, m, moved)
        p.press("B", 3, 40)
    finally:
        res["B2_session"] = s.close()
        res["B2_session"].pop("final", None)

    # B4: the station's other kinds of breakable block (MARS's ClipdataTile values), each broken as its clip tile
    # becomes air, in four rooms, then a swap (her L dialogue and his menu by turns); a block of the same kind left
    # standing in each room is the control (a swap must not clear what was not broken)
    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    s = Session(out, "B4", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["B4_new"] = launch(p, "fusion", "B4 New as Samus", P)
        W.ride_in(p, P, "B4")
        p.run(30)
        for k, (room, broken, control) in enumerate(BLOCK_KINDS):
            res["B4_room_%d_%d" % room] = warp(p, room[0], door_into(t, *room))
            p.fusion_playing(300)
            p.run(20)
            seen = {(x, y): f_clip_at(t, x, y) for x, y, _ in broken + [control]}
            want(all(seen[(x, y)] == v for x, y, v in broken + [control]),
                 "B4: room %d/%d does not hold the blocks expected: %r", room[0], room[1], seen)
            for x, y, _ in broken:
                t.write(t.read(0x0300009C, 32) + 2 * (y * t.read(0x030000A0, 16) + x), 16, 0)
            t.write(LOCKED_HATCHES, 8, 0)               # an ambush's locked hatches would refuse the swap
            t.write(0x03001249, 8, 60)                   # and the room's enemies kept off her
            p.run(2)
            soma = bool(t.read(SOMA_SWITCH, 8))
            if soma:
                soma_menu_onto_swap(p)
            else:
                open_l(p)
                p.press("LEFT", 2, 8)
            press_a_swap(p, P, "B4 %d/%d swap" % room, "fusion")
            after = {"%d,%d" % (x, y): f_clip_at(t, x, y) for x, y, _ in broken + [control]}
            res["B4_%d_%d" % room] = {"before": {"%d,%d" % xy: "0x%04X" % v for xy, v in seen.items()},
                                     "after": after, "hero_soma": bool(t.read(SOMA_SWITCH, 8))}
            want(all(after["%d,%d" % (x, y)] == 0 for x, y, _ in broken)
                 and after["%d,%d" % control[:2]] == control[2] and bool(t.read(SOMA_SWITCH, 8)) != soma,
                 "B4: in %d/%d the swap did not keep the broken blocks (or cleared the control): %r", room[0], room[1],
                 res["B4_%d_%d" % room])
    finally:
        res["B4_session"] = s.close()
        res["B4_session"].pop("final", None)
    res["problems"] = P
    return not P, res


# B4's rooms (MARS demo; found by tools/spikes/swap-anywhere/block_rooms.py): (area, room), the blocks broken (x, y,
# ClipdataTile), the control left standing
BLOCK_KINDS = (
    ((0, 7), [(14, 13, 0x57), (20, 10, 0x53), (12, 17, 0x58), (12, 13, 0x5B)], (15, 13, 0x57)),  # power bomb, shot
    ((0, 47), [(26, 6, 0x5A), (4, 4, 0x70), (21, 8, 0x74)], (24, 8, 0x57)),                      # crumble, bomb chains
    ((1, 37), [(10, 17, 0x55)], (11, 17, 0x55)),                                                  # bomb, never reform
    ((0, 17), [(8, 9, 0x6B)], (9, 9, 0x6B)),                                                      # speed, reforming
)


WALL_FLAGS = 0x02000348                # gEwramData+0x344 + 4: the breakable walls' flag bits 32-63
A_ENT_BASE, A_ENT_SZ = 0x020004E4, 0x84


def castle_walls(t):
    """The live breakable walls (Object08Update 0x0805008C): their slots and var A, var B."""
    up = C.layout.load().to_combined("aria", 0x0805008C) | 1
    out = []
    for i in range(0x80):
        e = A_ENT_BASE + A_ENT_SZ * i
        if (t.read(e, 32) | 1) == up:
            out.append({"slot": i, "varA": t.read(e + 0x30, 16), "varB": t.read(e + 0x32, 16)})
    return out


def M_door(t):
    return door_into(t, *S1_BLOCK_ROOM)


# ---------------------------------------------------------------- the lead, 2026-11-26: warp to start (batch 14)

IGT = 0x03000138                       # Fusion's gInGameTimer: hours, minutes, seconds, frames
F_MAX_ENERGY = 0x03001310 + 2         # gEquipment.maxEnergy (mf structs/samus.h: currentEnergy +0, maxEnergy +2)
S1_TANK = (27, 10)                     # MARS's minor location in 1/5 (its locations.json): an Energy Tank in the demo
TANK_CLIP = 0x0062                     # its clip tile while it lies there (measured, tank_probe.py); air once taken


def f_items(t):
    """Her maximum energy and, in 1/5, the tank's clip tile (None elsewhere)."""
    here = t.read(FS.AREA, 8) == 1 and t.read(FS.ROOM, 8) == 5
    return {"max_energy": t.read(F_MAX_ENERGY, 16), "tank_clip": f_clip_at(t, *S1_TANK) if here else None}


def s1_tank(p, P, what):
    """Samus from anywhere: room 1/5 through its door, the shot block (19, 10) broken by crouched shots, the ball
    rolled right along the passage to the Energy Tank at (27, 10) (her invincibility timer kept up against the room's
    Hornoads), A for its message. Returns the facts before and after."""
    t = p.t
    bx, by = S1_BLOCK
    warp(p, S1_BLOCK_ROOM[0], M_door(t))
    p.fusion_playing(300)
    p.run(30)
    out = {"before": f_items(t)}
    last, still = None, 0
    for _ in range(600):
        t.write(0x03001249, 8, 60)                   # gSamusData.invincibilityTimer: the room's Hornoads kept off
        p.keys("RIGHT")
        p.run(1)
        x = t.read(W.F_X, 16)
        still = still + 1 if x == last else 0
        last = x
        if still >= 20:
            break
    p.keys("none")
    p.run(10)
    out["stopped"] = f_where(t)
    p.press("DOWN", 2, 10)
    for _ in range(20):
        t.write(0x03001249, 8, 60)
        p.press("B", 2, 10)
        if f_clip_at(t, bx, by) == 0:
            break
    p.run(40)
    out["block"] = f_clip_at(t, bx, by)
    p.press("DOWN", 2, 20)
    for i in range(600):
        t.write(0x03001249, 8, 60)
        p.keys("RIGHT")
        p.run(1)
        if t.read(F_MAX_ENERGY, 16) > out["before"]["max_energy"]:
            break
    p.keys("none")
    for _ in range(6):
        p.run(40)
        p.press("A", 2, 10)
    p.fusion_playing(300)
    p.run(30)
    out["after"] = f_items(t)
    if not (out["before"]["tank_clip"] == TANK_CLIP and out["after"]["tank_clip"] == 0
            and out["after"]["max_energy"] > out["before"]["max_energy"]):
        P.append("%s: Samus did not take 1/5's Energy Tank: %r" % (what, out))
    return out


def s1_tank_spot(p):
    """1/5 loaded through its door again: the tank's clip tile (TANK_CLIP while it lies there)."""
    t = p.t
    warp(p, S1_BLOCK_ROOM[0], M_door(t))
    p.fusion_playing(300)
    p.run(10)
    return f_items(t)


def label_word(t):
    """The word composed in the row's tiles 0x1F0-: WARP's W has its top-left pixel set, SWAP's S does not."""
    return "WARP" if t.read(0x06004000 + SWAP_TILE * 32, 8) & 0x0F else "SWAP"


def igt(t):
    return [t.read(IGT + i, 8) for i in range(4)]


def prep_swap(p, engine):
    """A on SWAP (the menu open on it): a swap that only prepares a step (it writes the live copy), not judged as a
    crossing: after a castle pickup its fade can end on a frame with a few pixels still lit (12-14, measured three
    times; swap-menu-castle judges the swap itself)."""
    p.keys("A")
    p.run(2)
    p.keys("none")
    p.until(lambda r: r["token"] is not None, 300)
    if engine == "aria":
        p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
        p.aria_ctl(300)
    else:
        p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 600)
        p.fusion_playing(300)
    p.run(30)


def warp_go(p, P, what, engine, entry):
    """The second A was just pressed: to the lit room after the hand-over, judged as a death's restore is (black from
    the first dark frame to the lit room, no frame lit inside; the restore's copies take longer than a crossing's
    budget, as a death's do); the entry must be `entry` (the warp's)."""
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 300)
    rows += more
    if engine == "aria":
        more, _ = p.until(lambda r: r["lit"] and r["engine"] == "aria" and r["a_gs"] == 4, 600)
    else:
        more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 600)
    rows += more
    f = judge_window(rows, None, engine, what, P)
    if f.get("entry") != "0x%04X" % entry:
        P.append("%s: the hand-over is not the warp's entry 0x%04X (%r)" % (what, entry, f.get("entry")))
    return f


def warp_start():
    """warp-start: the lead, 2026-11-26: "Add an option to warp to the start of the castle from inside the castle", "Add
    an option for Soma in the Station to warp to start without swapping to Samus first", "I had the same momentum bug
    occur when I warped to start", and "Warp to start loses anything not done since the last save" (Readings recorded:
    WARP beside SWAP for either hero, to the castle's first room; Soma's goes where Samus's goes; the hero who warps
    stays the hero; no refusals but the menus' own). Every warp is judged as a crossing (adventure_play's rules, the
    chip's ownership), its hand-over the warp's entry; after it the hero stands still for 60 frames with no key held.
      V1 the castle (the demo with rule anywhere), New as SOMA: his walk to the statue of 00-36 and a save there (one
         save); Aria's room request onto one of 00-05's room pickups (flags 17, 64: the first not yet taken), which he
         takes (bits of Aria's pickup flags, EWRAM 0x02000360-0x0200039F, set); the menu's Swap to Samus; START, UP:
         SWAP (cursor 7, the row's word SWAP); RIGHT: WARP (cursor 8, the word WARP, white) also in a boss fight (the
         fight bit set: no refusal); A: the question (cursor 9); B: back to WARP, the menu still open; A, A: a hand-over
         to the castle's start arrival (AOF_WARP_ARRIVAL_CASTLE): Samus (the hero kept, though the save was Soma's) in
         00-00, the pickup's bits clear again (the item lies in its spot again), still one save, the live block naming
         Samus.
      V2 the castle, New as SOMA, never saved: the room request onto the pickup, taken; the menu's Swap to Samus and
         back (the live copy written with it); START, UP, RIGHT, A, A: Soma in 00-00, the pickup's bits clear (New's
         state), no save.
      V3 the station (the MARS demo with rule anywhere and his New there), New as SAMUS: her ride in, the walk to the
         save pad of 1/1 and a save; 1/5's Energy Tank taken (the shot block broken, the ball rolled to it: her maximum
         energy up by a tank, its clip tile gone); 1/5 again through its door, L's Swap to Soma and his menu's Swap
         back (the live copy, and the EWRAM copy MARS's own warp reloaded, written with the tank); START, L, LEFT, LEFT
         (Warp), A: a hand-over to Fusion's
         KERNEL_LOCAL_WARP; Samus at MARS's StartingLocation (read through MARS's pointer), her maximum energy as saved;
         1/5 loaded again: the tank lies there again (its clip tile 0x62); still one save.
      V4 then the tank again, L's Swap to Soma (the save was Samus's); his menu: UP, RIGHT (WARP), A, A: a hand-over to
         KERNEL_LOCAL_WARP; Soma (kept) at MARS's StartingLocation, her maximum energy as saved, the tank there again.
    Breakages: warp-no-restore (KERNEL_MUT_WARP_NO_RESTORE: the checkpoint is not restored) fails V1-V4;
    warp-checkpoint-hero (KERNEL_MUT_WARP_CHECKPOINT_HERO: the checkpoint's hero comes back) fails V1 and V4;
    warp-in-place (ARIA_MUT_WARP_IN_PLACE) and warp-no-entry-aria (ARIA_MUT_WARP_NO_ENTRY) fail V1; warp-no-start
    (FUSION_MUT_WARP_NO_START) fails V3 and V4; warp-mars (FUSION_MUT_WARP_MARS: Samus's L warp MARS's own) fails V3;
    warp-no-entry-soma (SOMA_MUT_WARP_NO_ENTRY) fails V4. The momentum's breakage (store-keeps-motion) is
    swap-menu-moving's M4."""
    name = "warp-start"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    from .crossing_progress import aria_room_request
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def row(t):
        cell = t.read(SWAP_CELL_ARIA, 16)
        return {"cursor": t.read(CURSOR, 8), "mode": t.read(MENU_MODE, 8), "word": label_word(t),
                "cell": "0x%04X" % cell, "white": cell == (3 << 12 | SWAP_TILE), "dark": cell == (10 << 12 | SWAP_TILE)}

    def take_pickup(p, tag):
        """Aria's room request onto the first of 00-05's two room pickups not yet taken; the flag bits it set."""
        t = p.t
        f0 = flags(t)
        for flag, x, y in CASTLE_PICKUPS:
            if not f0[flag >> 3] >> (flag & 7) & 1:
                break
        ptr = aria_room_request(t, 0, 5, x, y)
        p.until(lambda r: r["a_room"] == ptr, 600)
        for _ in range(8):
            p.run(30)
            p.press("A", 2, 10)
        p.aria_ctl(1200)
        p.run(300)                                   # the item's name box gone
        f1 = flags(t)
        bits = [i * 8 + b for i in range(len(f0)) for b in range(8) if (f1[i] >> b & 1) and not (f0[i] >> b & 1)]
        res[tag + "_pickup"] = {"flag": flag, "bits": bits}
        want(flag in bits, "%s: the hero did not take 00-05's pickup %d (bits set %r)", tag, flag, bits)
        return bits

    def still_after(p, read):
        after = []
        for _ in range(60):
            p.run(1)
            after.append(read(p.t))
        return after[0], all(v == after[0] for v in after)

    # V1, V2: the castle
    img, info = image("anywhere")
    castle = int(info["defines"]["AOF_WARP_ARRIVAL_CASTLE"], 0)
    for tag in ("V1", "V2"):
        s = Session(out, tag, img, info, b"\xff" * T.SRAM_SIZE, P)
        p = s.open()
        t = p.t
        try:
            wait_screen(p)
            choose(p, "A", "A", "DOWN")
            res[tag + "_new"] = launch(p, "aria", tag + " New as Soma", P)
            p.aria_ctl(300)
            p.run(60)
            if tag == "V1":
                res["V1_walk"] = W.soma_start_to_statue(p, P, "V1")
                statue_save(p)
                p.run(60)
                res["V1_saved"] = f = facts(t.sram())
                want(f["saves"] == 1, "V1: the statue save was not made: %r", f)
            bits = take_pickup(p, tag)
            aria_menu_onto_swap(p)                       # the live copy written with the pickup in it
            prep_swap(p, "aria")
            if tag == "V2":
                aria_menu_onto_swap(p)
                prep_swap(p, "aria")
            hero_before = at(t)["samus"]
            aria_menu_onto_swap(p)
            res[tag + "_swap"] = r0 = row(t)
            p.press("RIGHT", 3, 12)
            res[tag + "_warp"] = r1 = row(t)
            t.shot(os.path.join(out, tag + "-warp.png"))
            want(r0["cursor"] == 7 and r0["word"] == "SWAP" and r1["cursor"] == 8 and r1["word"] == "WARP"
                 and r1["white"], "%s: RIGHT on SWAP does not show WARP: %r %r", tag, r0, r1)
            if tag == "V1":
                v = t.read(SCENE_FLAGS, 32)
                t.write(SCENE_FLAGS, 32, v | 2)
                p.press("UP", 3, 12)
                p.press("DOWN", 3, 12)
                p.press("RIGHT", 3, 12)
                res["V1_fight"] = r2 = row(t)
                t.write(SCENE_FLAGS, 32, v)
                want(r2["cursor"] == 8 and r2["white"], "V1: WARP refused in a boss fight: %r", r2)
                p.press("A", 3, 12)
                res["V1_ask"] = r3 = row(t)
                t.shot(os.path.join(out, "V1-ask.png"))
                p.press("B", 3, 12)
                res["V1_back"] = r4 = row(t)
                want(r3["cursor"] == 9 and r4["cursor"] == 8 and r4["mode"] == 6,
                     "V1: A on WARP does not ask, or B does not take the question back: %r %r", r3, r4)
            p.press("A", 3, 12)
            p.keys("A")
            res[tag + "_go"] = warp_go(p, P, tag + " warp", "aria", castle)
            p.aria_ctl(300)
            p.run(30)
            res[tag + "_after"] = a = at(t)
            x0, ok = still_after(p, lambda t: [W.a_x(t), t.read(0x020004E4 + 0x46, 16)])
            res[tag + "_still"] = [x0, ok]
            f1 = flags(t)
            res[tag + "_facts"] = f = facts(t.sram())
            t.shot(os.path.join(out, tag + "-after.png"))
            kept = [b for b in bits if f1[b >> 3] >> (b & 7) & 1]
            want(a["room"] == [0, 0] and a["samus"] == hero_before and ok,
                 "%s: after the warp the hero is not the one who warped, still in 00-00: %r (before: samus %r, still "
                 "%r)", tag, a, hero_before, ok)
            want(not kept, "%s: the pickup taken after the save is still taken after the warp (bits %r)", tag, kept)
            want(f["saves"] == (1 if tag == "V1" else 0) and f["live"]
                 and f["live"]["active"] == ("samus" if hero_before else "soma"),
                 "%s: the warp saved, or the live block does not name the hero: %r", tag, f)
        finally:
            res[tag + "_session"] = s.close()
            res[tag + "_session"].pop("final", None)

    # V3, V4: the station
    img, info = image("anywhere", MARS_DEMO_BASE, soma_on_station=True)
    fwarp = int(info["defines"]["AOF_LOCAL_WARP"], 0)
    s = Session(out, "V3", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def at_start(tag, st, who_soma, e_saved):
        p.until(lambda r: t.read(G.F_SUB, 16) == G.SUB_PLAYING, 400)
        here, ok = still_after(p, lambda t: [t.read(FS.AREA, 8), t.read(FS.ROOM, 8), t.read(W.F_X, 16),
                                             t.read(W.F_Y, 16)])
        w = f_where(t)
        e = t.read(F_MAX_ENERGY, 16)
        t.shot(os.path.join(out, tag + "-after.png"))
        res[tag + "_after"] = {"here": here, "still": ok, "where": w, "max_energy": e}
        want(here == [st[0], st[1], st[3], st[4]] and ok and w["soma"] == who_soma,
             "%s: after the warp the hero is not %s, still at MARS's start %r: %r", tag,
             "Soma" if who_soma else "Samus", st, res[tag + "_after"])
        want(e == e_saved, "%s: her maximum energy is %d after the warp, %d at the save: the tank kept", tag, e,
             e_saved)
        # Fusion's "loading a save" animation (about 280 frames, as after MARS's own warp: warp_saved_probe.py), then
        # the hero can move
        rows, r = p.until(lambda r: t.read(W.F_POSE, 8) != SPOSE_LOADING_SAVE, 600)
        p.run(20)
        p.keys("LEFT")
        p.run(30)
        p.keys("none")
        res[tag + "_moves"] = m = {"loading_frames": len(rows), "x": t.read(W.F_X, 16)}
        want(m["x"] < st[3], "%s: after the warp the hero does not walk (LEFT held): %r", tag, m)
        spot = res[tag + "_spot"] = s1_tank_spot(p)
        want(spot["tank_clip"] == TANK_CLIP, "%s: 1/5's tank does not lie in its spot again: %r", tag, spot)
        f = res[tag + "_facts"] = facts(t.sram())
        want(f["saves"] == 1 and f["live"] and f["live"]["active"] == ("soma" if who_soma else "samus"),
             "%s: the warp saved, or the live block does not name the hero: %r", tag, f)

    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["V3_new"] = launch(p, "fusion", "V3 New as Samus", P)
        W.ride_in(p, P, "V3")
        p.run(30)
        res["V3_save"] = W.to_station_save(p, 0, P, "V3")
        W.after_station_save(p)
        p.fusion_playing(300)
        res["V3_saved"] = f = facts(t.sram())
        e_saved = t.read(F_MAX_ENERGY, 16)
        want(f["saves"] == 1, "V3: the station save was not made: %r", f)
        res["V3_tank"] = s1_tank(p, P, "V3")
        res["V3_start"] = st = mars_start(t)
        res["V3_door"] = s1_tank_spot(p)                 # out of the passage: 1/5 through its door, standing
        open_l(p)                                        # the live copy (and MARS's EWRAM copy) written with the tank
        p.press("LEFT", 3, 8)
        press_a_swap(p, P, "V3 Samus -> Soma", "fusion")
        soma_menu_onto_swap(p)
        press_a_swap(p, P, "V3 Soma -> Samus", "fusion")
        res["V3_dialog"] = open_l(p)
        p.press("LEFT", 3, 8)
        p.press("LEFT", 3, 8)
        p.keys("A")
        res["V3_go"] = warp_go(p, P, "V3 Samus's warp", "fusion", fwarp)
        at_start("V3", st, False, e_saved)
        # V4: Soma's warp
        res["V4_tank"] = s1_tank(p, P, "V4")
        res["V4_door"] = s1_tank_spot(p)
        open_l(p)
        p.press("LEFT", 3, 8)
        res["V4_swap"] = press_a_swap(p, P, "V4 Samus -> Soma", "fusion")
        soma_menu_onto_swap(p)
        p.press("RIGHT", 3, 12)
        res["V4_row"] = {"cur": t.read(SOMA_CUR, 8), "word": label_word(t)}
        want(res["V4_row"]["word"] == "WARP", "V4: RIGHT on his SWAP does not show WARP: %r", res["V4_row"])
        p.press("A", 3, 12)
        t.shot(os.path.join(out, "V4-ask.png"))
        p.keys("A")
        res["V4_go"] = warp_go(p, P, "V4 Soma's warp", "fusion", fwarp)
        at_start("V4", st, True, e_saved)
    finally:
        res["V3_session"] = s.close()
        res["V3_session"].pop("final", None)
    res["problems"] = P
    return not P, res


A_PICKUP_FLAGS = 0x02000360            # Aria's pickup flags (samus_pickups.py: flags 1, 17, 64 there)
CASTLE_PICKUPS = ((17, 208, 248), (64, 256, 88))   # 00-05's two room pickups: flag (var A), x, y (its entity list)


def flags(t):
    return [t.read(A_PICKUP_FLAGS + i, 8) for i in range(0x40)]


CHECKS = {"warp-start": warp_start, "swap-blocks": swap_blocks, "swap-lr": swap_lr, "swap-heal": swap_heal_check, "swap-menu-castle": swap_menu_castle, "swap-menu-station": swap_menu_station,
          "swap-menu-rules": swap_menu_rules, "swap-menu-window": swap_menu_window, "swap-menu-moving": swap_menu_moving}
