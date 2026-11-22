"""Lane S of round R1: the swap at Fusion's save station (docs/design/m14-swap.md 5; src/fusion/swap.c, swap_hooks.s,
crossing.c fusion_resume_swap and fusion_leave). Emulator only (mGBA 0.10.5, HLE BIOS, through the save-chip tracer).
Every frame is judged by adventure_play's rules; every swap, death and New is judged as a crossing is (black from the
first dark frame to the lit room, within the budget); every chip store must pass the ownership rules.

The station's question is the prompt with three answers (lane S2, docs/design/m14-swap.md 10; the lead, 2026-11-21:
"One prompt with 3 answers"): "Save, or swap characters?" over Save, Swap and Cancel, answered with the real keys
(the cursor starts on Save; RIGHT to Swap, RIGHT again to Cancel; A answers; B is Cancel).

swap-station   Exactly the demo image (`make demo`; image_sha1 in the summary). One session on a blank chip, Sector 1's
               save room 1/1:
  A  FILE 1, NEW, SAMUS; she rides in; her energy set to a mark (41); her walk onto the pad; A on Save: save 1
     (Samus, 41).
  P  The prompt (back onto the pad): the station's kind (swap.c STATE +1 = 1), three cursor places from left to right,
     the first on Save, no wrap at either end (a fourth RIGHT and a third LEFT leave the cursor where it is).
     Cancel (RIGHT, RIGHT, A): the banner closes, no chip store, the same hero on the pad, the save count 1. Back onto
     the pad, B: the same. A picture of the prompt: P-prompt.png.
  B  Samus to Soma: back onto the pad, RIGHT to Swap, A: the darkening, then a re-entry into Fusion (the
     resume entry, 0x7FFD) judged as a crossing. Soma stands where she stood (the same x, on the pad, room 1/1), his
     switch byte set; the live block names Soma; the checkpoint is as before (save count 1, its block naming Samus).
  C  His death on the station: the restore brings back save 1, the last save before the swap: Samus on the pad with
     41.
  D  Samus to Soma again, then his save (back onto the pad, Yes): save 2 names Soma and keeps Samus's record with 41
     (he has no record of his own yet: he has never been in the castle in this adventure, m3-soma-in-fusion.md 4).
  E  Soma to Samus. Her missiles in Fusion's globals are changed and the Soma unit kept from rewriting her record: after
     the swap she has her record's figures (not the slot's), where he stood; the live block names Samus; save 2 unchanged.
  F  Her death: the restore brings back save 2, the last save before the swap: Soma on the pad.
  G  Soma to Samus, then her save: save 3 names Samus with 41.

Deliberate breakage (AOF_SWAP_MUTATE=NAME; each must fail swap-station; results in m14-swap.md 9.6 and 10):
  same-hero     FUSION_MUT_SWAP_SAME_HERO: the swap re-enters with the same hero.
  no-apply      FUSION_MUT_SWAP_NO_APPLY: Samus's record is not applied when the swap re-enters Fusion.
  vanilla-prompt  FUSION_MUT_PROMPT_VANILLA: Fusion's own Yes/No (two places).
  swap-cancels  FUSION_MUT_PROMPT_SWAP_IS_CANCEL: the Swap answer is read as Cancel.
"""
import hashlib
import os

from . import _common as C
from . import demo_world as W
from . import frontend_common as F
from . import fusion_save as FS
from .adventure_play import MARS_DEMO_BASE, Session, choose, judge_window, launch, samus_dies, wait_screen
from .heroes_play import EQ_FUSION, SOMA_HP_F, SOMA_SWITCH, image as heroes_image, soma_dies_on_station
from .swap_statue import facts

import sram_trace as T  # noqa: E402

STATE = 0x03006FDC                     # swap.c STATE: +0 a swap's fade, +1 the prompt's kind, +2 swaps begun
K_STATION = 1                          # swap.c K_STATION
SPRITES, SPRITE_SIZE = 0x03000140, 0x38
BANNER_ID = None                       # PSPRITE_MESSAGE_BANNER, read from ref/mf at run time
PAD_X = 608                            # the pad's middle in 1/1 (demo_world.to_station_save)
ROOM_1_1 = [1, 1]
E_MARK = 41
SOMA_LIFE = 0x03006180                 # src/soma/life.c struct Life (+0x14 her kit at his arrival, +0x25 its "record valid")

MUTATIONS = {"same-hero": {"FUSION_MUT_SWAP_SAME_HERO": 1}, "no-apply": {"FUSION_MUT_SWAP_NO_APPLY": 1},
             "vanilla-prompt": {"FUSION_MUT_PROMPT_VANILLA": 1},
             "swap-cancels": {"FUSION_MUT_PROMPT_SWAP_IS_CANCEL": 1}}


def _mutation():
    m = os.environ.get("AOF_SWAP_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SWAP_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(base=None):
    m = _mutation()
    if not m:
        return heroes_image(base)                   # what `make demo` (`make demo-mars`) builds, as heroes uses it
    opts = dict(C.base_opts(base)) if base else {}
    opts.update(W.starts())
    return C.build_variant("swap-station" + C.base_suffix(base) + "-mut-" + m, units="all", front_end=True,
                           hero_screen=True, hero_units=True, links=W.LINKS, defines=dict(MUTATIONS[m]), **opts)


def banner_id():
    global BANNER_ID
    if BANNER_ID is None:
        import soma_logic as SL
        names = SL._enum(SL._ref("include", "constants", "sprite.h"), "PrimarySpriteId")
        BANNER_ID = next(v for v, n in names.items() if n == "PSPRITE_MESSAGE_BANNER")
    return BANNER_ID


def banner_up(t):
    """The "Save?" banner (type 0xC) standing still, waiting for the answer."""
    bid = banner_id()
    for i in range(24):
        e = SPRITES + SPRITE_SIZE * i
        if t.read(e, 16) & 1 and t.read(e + 0x1D, 8) == bid and t.read(e + 0x1E, 8) == 0x0C \
                and t.read(e + 0x24, 8) == 0x18:
            return True
    return False


def hero(t):
    return 1 if t.read(SOMA_SWITCH, 8) else 0


def where(t):
    return {"room": [t.read(FS.AREA, 8), t.read(FS.ROOM, 8)], "x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16),
            "pose": t.read(W.F_POSE, 8), "hero": ("samus", "soma")[hero(t)], "energy": t.read(EQ_FUSION, 16),
            "soma_hp": t.read(SOMA_HP_F, 16), "banner": banner_up(t)}


def remount(p, h):
    """From on or near the pad, off it to the left (the platform rises once nobody stands over it for 120 frames),
    then back onto it as demo_world.to_station_save does, until the "Save?" banner is up. Returns the frames it took,
    or None."""
    t = p.t
    f0 = p.frame()
    p.until(lambda r: t.read(W.F_POSE, 8) != 0x3D, 400)   # Fusion's loading-save pose (a Continue, a resume)
    p.run(30)
    p.press("LEFT", 2, 6)
    W.hold(p, "LEFT", W.f_x(p, "<=", 470 if h == 0 else 360), 160)
    p.run(150)
    if h == 1:
        W.hold(p, "RIGHT", W.f_x(p, ">=", 372), 60)
        W.hold(p, "RIGHT+A", lambda r: False, 20)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 604), 80)
    else:
        W.hold(p, "RIGHT", W.f_x(p, ">=", 604), 120)
        p.run(8)
        W.hold(p, "A", lambda r: False, 12)
    for attempt in range(4):
        rows, r = p.until(lambda r: cursor_x(t) is not None, 200)
        if r is not None:
            p.run(10)
            return p.frame() - f0
        W.station_to_x(p, PAD_X, 24)
        p.run(8)
        W.hold(p, "A", lambda r: False, 12)
    return None


def cursor_x(t):
    """The banner's cursor (a secondary sprite of the "Save?" banner, y 63): its x, or None. Fusion's own prompt: 54
    Yes, 150 No; ours (swap.c): one place an answer, from left to right, the first on Save."""
    bid = banner_id()
    for i in range(24):
        e = SPRITES + SPRITE_SIZE * i
        if t.read(e, 16) & 1 and t.read(e + 0x1D, 8) == bid and t.read(e + 0x1E, 8) == 0x0C \
                and t.read(e + 0x24, 8) == 0x18:
            for j in range(24):
                c = SPRITES + SPRITE_SIZE * j
                if j != i and t.read(c, 16) & 1 and t.read(c + 0x23, 8) == i and t.read(c + 2, 16) == 63 \
                        and t.read(c + 0x24, 8) == 2:
                    return t.read(c + 4, 16)
    return None


def to_answer(p, k):
    """The prompt is up: the cursor to its k-th place (0 Save, 1 Swap, 2 Cancel), LEFT to the first, then RIGHT k times.
    Returns the cursor's x there."""
    t = p.t
    for _ in range(3):
        x = cursor_x(t)
        p.press("LEFT", 2, 6)
        if cursor_x(t) == x:
            break
    for _ in range(k):
        p.press("RIGHT", 2, 6)
    return cursor_x(t)


def places(p):
    """The prompt is up, its cursor on its first place: the places RIGHT reaches, then a RIGHT more and back with LEFT
    to the first and one LEFT more. Returns (places, x after the extra RIGHT, x after the extra LEFT)."""
    t = p.t
    xs = [cursor_x(t)]
    for _ in range(4):
        p.press("RIGHT", 2, 6)
        x = cursor_x(t)
        if x == xs[-1]:
            break
        xs.append(x)
    beyond_right = cursor_x(t)
    for _ in range(len(xs)):
        p.press("LEFT", 2, 6)
    beyond_left = cursor_x(t)
    return xs, beyond_right, beyond_left


def answer(p, yes):
    """The banner is up: Save (the first place, A) or Cancel (the last place, A)."""
    to_answer(p, 0 if yes else 2)
    p.press("A", 2, 4)


def answer_swap(p, P, what):
    """The banner is up: RIGHT to Swap, A; run to the lit room after the re-entry; judged."""
    t = p.t
    to_answer(p, 1)
    p.keys("A")
    rows = p.run(2)
    p.keys("none")
    more, _ = p.until(lambda r: r["token"] is not None, 120)
    rows += more
    more, _ = p.until(lambda r: r["lit"] and r["engine"] == "fusion" and r["f_mode"] == 1, 400)
    rows += more
    f = judge_window(rows, "fusion", "fusion", what, P)
    f["entry_is_resume"] = f.get("entry") == "0x7FFD"
    if not f["entry_is_resume"]:
        P.append("%s: the re-entry is not Fusion's resume entry (%r)" % (what, f.get("entry")))
    p.fusion_playing(300)
    p.run(40)
    return f


def save_yes(p):
    answer(p, True)
    p.run(300)
    W.after_station_save(p)


def swap_station(base=None):
    name = "swap-station" + C.base_suffix(base)
    na = C.base_unavailable(base)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation(), "base": base}
    img, info = image(base)
    with open(img, "rb") as fh:
        res["image_sha1"] = hashlib.sha1(fh.read()).hexdigest()

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def shot(t, tag):
        t.shot(os.path.join(out, tag + ".png"))

    s = Session(out, "S", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t

    def swap(tag, frm):
        x0 = t.read(W.F_X, 16)
        res[tag + "_remount_swap"] = rm = remount(p, frm)
        want(rm is not None, "%s: the pad did not take the hero again (%r)", tag, where(t))
        x0 = t.read(W.F_X, 16)
        res[tag + "_swap"] = answer_swap(p, P, tag + " swap")
        res[tag + "_at"] = w = where(t)
        want(w["hero"] == ("soma", "samus")[frm] and w["room"] == ROOM_1_1 and abs(w["x"] - x0) <= 8,
             "%s: the other hero does not stand where the first stood (x %d): %r", tag, x0, w)
        shot(t, tag + "-swapped")
        return w

    def body():
        # ---------------- A: New as Samus, her save on the pad
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["new"] = launch(p, "fusion", "A New as Samus", P)
        res["ride"] = W.ride_in(p, P, "A")
        t.write(EQ_FUSION, 16, E_MARK)
        p.run(2)
        res["A_walk"] = W.to_station_save(p, 0, P, "A")
        W.after_station_save(p)
        res["A"] = f = facts(t.sram())
        want(f["saves"] == 1 and f["committed"] and f["committed"]["active"] == "samus"
             and (f["committed"]["samus_energy"] or [0])[0] == E_MARK, "A: save 1 does not name Samus with %d: %r",
             E_MARK, f)
        # ---------------- P: the prompt's three places; Cancel by its answer and by B
        res["P_remount"] = rm = remount(p, 0)
        want(rm is not None, "P: the pad did not take her again (%r)", where(t))
        t.shot(os.path.join(out, "P-prompt.png"))
        xs, beyond_r, beyond_l = places(p)
        res["P"] = pr = {"kind": t.read(STATE + 1, 8), "places": xs, "after_right": beyond_r, "after_left": beyond_l}
        want(pr["kind"] == K_STATION and len(xs) == 3 and None not in xs and xs == sorted(set(xs))
             and beyond_r == xs[-1] and beyond_l == xs[0],
             "P: not the station's prompt with three places from left to right and no wrap: %r", pr)
        for tag, keys in (("P_cancel", ["RIGHT", "RIGHT", "A"]), ("P_b", ["B"])):
            if tag == "P_b":
                res[tag + "_remount"] = remount(p, 0)
            chip0 = t.sram()
            for k in keys:
                p.press(k, 2, 6)
            p.run(120)
            w, f = where(t), facts(t.sram())
            res[tag] = {"at": w, "facts": f, "chip_same": t.sram() == chip0, "cursor": cursor_x(t)}
            want(w["hero"] == "samus" and w["room"] == ROOM_1_1 and not w["banner"] and cursor_x(t) is None
                 and f["saves"] == 1 and res[tag]["chip_same"],
                 "%s: Cancel did not close the prompt and leave everything as it was: %r", tag, res[tag])
        # ---------------- B: Samus -> Soma, nothing saved
        swap("B", 0)
        res["B"] = f = facts(t.sram())
        want(f["live"] and f["live"]["active"] == "soma" and f["saves"] == 1 and f["committed"]["active"] == "samus",
             "B: the live block or the checkpoint is wrong after the swap: %r", f)
        # ---------------- C: his death -> save 1
        res["C_death"] = soma_dies_on_station(p, P, out, "C his death")
        p.fusion_playing(300)
        p.run(30)
        res["C_at"] = w = where(t)
        res["C"] = f = facts(t.sram())
        want(w["hero"] == "samus" and w["room"] == ROOM_1_1 and w["energy"] == E_MARK and f["live"]
             and f["live"]["active"] == "samus" and f["saves"] == 1,
             "C: his death did not return to save 1 (Samus with %d): %r %r", E_MARK, w, f)
        # ---------------- D: Samus -> Soma, his save: both heroes in save 2
        swap("D", 0)
        res["D_remount"] = remount(p, 1)
        save_yes(p)
        res["D_at"] = d = where(t)
        res["D"] = f = facts(t.sram())
        cm = f["committed"] or {}
        # Soma has never been in the castle in this adventure, so he has no record yet (the Soma unit cannot build an
        # Aria player block on the station: src/soma/hero.c soma_hero_store, m3-soma-in-fusion.md 4): the save names
        # him as the hero and keeps Samus's record; his own record appears at his first castle exit or save.
        want(f["saves"] == 2 and cm.get("active") == "soma" and (cm.get("samus_energy") or [0])[0] == E_MARK
             and cm.get("soma_hp") is None,
             "D: save 2 does not name Soma and keep Samus's record (%d): %r", E_MARK, f)
        # ---------------- E: Soma -> Samus, her record wins over Fusion's slot
        # A stand-in for a Samus whose record is newer than Fusion's slot (her kit changed in the castle): her
        # missiles in Fusion's globals, which the swap's live copy is built from, changed, and the Soma unit kept from
        # rewriting her record from those globals (src/soma/life.c struct Life: its copy of her kit at his arrival,
        # +0x14, given the same missiles, so it sees nothing collected; +0x25, "her record was valid", cleared).
        # (Her energy word cannot serve: while he plays it is rewritten.) Her record keeps her missiles; the live copy
        # gets the changed figure.
        m_rec = t.read(EQ_FUSION + 4, 16)
        m_poke = m_rec + 3
        t.write(EQ_FUSION + 4, 16, m_poke)
        t.write(SOMA_LIFE + 0x14 + 4, 16, m_poke)
        t.write(SOMA_LIFE + 0x25, 8, 0)
        swap("E", 1)
        res["E_at"] = w = where(t)
        res["E"] = f = facts(t.sram())
        res["E_missiles"] = {"record": m_rec, "slot": m_poke, "after": t.read(EQ_FUSION + 4, 16)}
        want(w["energy"] == E_MARK and res["E_missiles"]["after"] == m_rec,
             "E: Samus does not have her record's figures (energy %d, missiles %d): %r %r", E_MARK, m_rec, w,
             res["E_missiles"])
        want(f["live"] and f["live"]["active"] == "samus" and f["saves"] == 2,
             "E: the live block or the checkpoint is wrong after the swap: %r", f)
        # ---------------- F: her death -> save 2
        res["F_death"] = samus_dies(p, "F her death", P, dst="fusion")
        p.fusion_playing(300)
        p.run(30)
        res["F_at"] = w = where(t)
        res["F"] = f = facts(t.sram())
        want(w["hero"] == "soma" and w["room"] == ROOM_1_1 and f["live"] and f["live"]["active"] == "soma"
             and f["saves"] == 2, "F: her death did not return to save 2 (Soma on the pad): %r %r", w, f)
        # ---------------- G: Soma -> Samus, her save: both heroes in save 3
        swap("G", 1)
        res["G_remount"] = remount(p, 0)
        save_yes(p)
        res["G_at"] = g = where(t)
        res["G"] = f = facts(t.sram())
        cm = f["committed"] or {}
        want(f["saves"] == 3 and cm.get("active") == "samus" and (cm.get("samus_energy") or [0])[0] == g["energy"]
             == E_MARK, "G: save 3 does not name Samus with her %d: %r %r", E_MARK, g, f)

    try:
        body()
    finally:
        res["session"] = s.close()
        res["session"].pop("final", None)
    res["problems"] = P
    return not P, res


CHECKS = {"swap-station": swap_station, "swap-station-mars": lambda: swap_station(MARS_DEMO_BASE)}
