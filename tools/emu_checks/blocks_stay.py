"""R2 batch 16, lane K: a block that stays broken in vanilla stays broken (the lead, 2026-11-27: "Softlock bug: Missile
block guarding min--fridge re-formed when I went to exit. Ensure blocks that are supposed to stay broken do so";
docs/design/m14-swap.md 11; src/fusion/blocks.c). Emulator only (mGBA 0.10.5, HLE BIOS, through the save-chip tracer);
every frame judged by adventure_play's rules, every swap as a crossing.

The block: Sector 5's Flooded Tower (5/45, Randovania's room 45), tile (3, 27), the mouth of the morph-ball tunnel to
the Mini-Fridge (5/14; doors 68 and 69). In the vanilla ROM and in every image it is ClipdataTile 0x54, Fusion's
missile block that never reforms (CLIPDATA_MISSILE_BLOCK_NEVER_REFORM; mf block_data.c: broken, it is stored in the
area's never-reform list, which every room load clears to air, and which the save keeps). Read from the ROM
(tools/spikes/batch16-k/nr_census.py) and measured: B1 below is vanilla's behaviour.

blocks-stay   The MARS demo image with the swap rule "anywhere" and Soma's New on the station (as swap-blocks'):
  B1 New as SAMUS, missiles given; 5/45 through its door; held beside the block, a missile: the block is air and
     Fusion's list of Sector 5 holds it; into 5/14 through its door, back through door 68: still air (no swap).
  B2 into 5/14 again; L's Swap (Soma); back through door 68: still air; his menu's Swap (Samus) there: still air.
  B3 the lead's case, a new game: 5/45 first, the crumble row (7-12, 12) made air as walked over, L's Swap and his
     Swap back (the swap's kept blocks: a marker and six entries); 5/0 through its door (an ordinary room load: the
     swap's entries taken out); 5/0's missile block (16, 14), never reforming too, shot (G0); 5/45, the Mini-Fridge's
     block shot (G1); into 5/14, L's Swap; back through door 68: G1 still air; 5/0 again: G0 still air. Fusion's own
     invariant at the end: the list holds exactly its count of entries (G0 and G1, no entry of the swap's crumble
     row), every byte after them 0xFF.
Breakage (AOF_BLOCKS_STAY_MUTATE=old-cleanup: FUSION_MUT_NR_OLD_CLEANUP, the cleanup of batch 14) fails B3 (G1 back:
the missile block 0x0054 at (3, 27); measured before the fix by the spike's "drift").
"""
import os

from . import _common as C
from . import demo_world as W
from . import swap_menu as M
from .adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen
from .heroes_play import EQ_FUSION, SOMA_SWITCH

import sram_trace as T  # noqa: E402

AREA = 5
TOWER, FRIDGE, TOWER_DOOR_68 = 45, 14, 68     # Randovania's Flooded Tower, Mini-Fridge; the tower's door to it
FIRST = 0                                     # 5/0, its own never-reforming missile block
G1, G0 = (3, 27), (16, 14)
CRUMBLE = [(x, 12) for x in range(7, 13)]    # 5/45's crumble row (ClipdataTile 0x5A)
NR = 0x02036000 + (AREA + 1) * 512           # gNeverReformBlocks[area + 1] (Main Deck's at 0 is twice as long)
NR_COUNT = 0x03000033 + AREA                 # gNumberOfNeverReformBlocks[area]
NR_MAX = 512 // 3
MISSILE_NEVER = 0x54
X_VEL, Y_VEL, F_DIR, INVINCIBLE = 0x0300125E, 0x03001260, 0x03001256, 0x03001249

MUTATIONS = {"old-cleanup": "FUSION_MUT_NR_OLD_CLEANUP"}


def _mutation():
    m = os.environ.get("AOF_BLOCKS_STAY_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_BLOCKS_STAY_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image():
    m = _mutation()
    opts = dict(C.base_opts(MARS_DEMO_BASE))
    opts.update(W.starts())
    opts["start_arrival_soma"] = opts["start_arrival_samus"]
    if m:
        opts["defines"] = {MUTATIONS[m]: 1}
    return C.build_variant("blocks-stay" + C.base_suffix(MARS_DEMO_BASE) + ("-mut-" + m if m else ""), units="all",
                           front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, swap_rule="anywhere",
                           **opts)


def nr_list(t):
    """Sector 5's never-reform list: (count, the entries before the first 0xFF, whether every byte after the count's
    entries is 0xFF)."""
    d = t.mem(NR, 3 * NR_MAX)
    n = t.read(NR_COUNT, 8)
    ents = []
    for i in range(NR_MAX):
        if d[3 * i] == 0xFF:
            break
        ents.append(tuple(d[3 * i:3 * i + 3]))
    return {"count": n, "entries": ["%d.%d.%d" % e for e in ents], "tail_ff": all(b == 0xFF for b in d[3 * n:])}


def give_missiles(t):
    t.write(EQ_FUSION + 4, 16, 50)
    t.write(EQ_FUSION + 6, 16, 50)
    t.write(EQ_FUSION + 0xB, 8, t.read(EQ_FUSION + 0xB, 8) | 1)          # MBF_MISSILES


def into(p, room, door=None):
    t = p.t
    got = M.warp(p, AREA, M.door_into(t, AREA, room) if door is None else door)
    p.fusion_playing(300)
    p.run(20)
    return got


def shoot(p, block):
    """Samus held level with the block two blocks from it on its open side, facing it, R held (missiles armed), B
    tapped; her height scanned until it breaks (Fusion's own break: the missile's clipdata action). True if it broke."""
    t = p.t
    bx, by = block
    if M.f_clip_at(t, bx + 1, by) == 0 and M.f_clip_at(t, bx + 2, by) == 0:
        x, face, turn = (bx + 2) * 64 + 8, 0x20, "LEFT"
    else:
        x, face, turn = (bx - 1) * 64 - 8, 0x10, "RIGHT"
    for dy in range(0, 72, 6):
        y = (by + 1) * 64 + dy
        for k in range(40):
            t.write(W.F_X, 16, x)
            t.write(W.F_Y, 16, y)
            t.write(X_VEL, 16, 0)
            t.write(Y_VEL, 16, 0)
            t.write(F_DIR, 16, face)
            t.write(INVINCIBLE, 8, 60)
            t.keys(turn if k < 3 else "R+B" if k in (10, 11, 12) else "R")
            p.run(1)
            if M.f_clip_at(t, bx, by) == 0:
                t.keys("none")
                p.run(20)
                return True
    t.keys("none")
    return False


def l_swap(p, P, what):
    p.t.write(INVINCIBLE, 8, 60)
    M.open_l(p)
    p.press("LEFT", 2, 8)
    return M.press_a_swap(p, P, what, "fusion")


def menu_swap(p, P, what):
    p.t.write(INVINCIBLE, 8, 60)
    M.soma_menu_onto_swap(p)
    return M.press_a_swap(p, P, what, "fusion")


def blocks_stay():
    name = "blocks-stay"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    def tile(t, b):
        return "0x%04X" % M.f_clip_at(t, *b)

    img, info = image()
    s = Session(out, "B1", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["B1_new"] = launch(p, "fusion", "B1 New as Samus", P)
        W.ride_in(p, P, "B1")
        p.run(10)
        give_missiles(t)
        res["B1_room"] = into(p, TOWER)
        res["B1_before"] = tile(t, G1)
        res["B1_broke"] = shoot(p, G1)
        res["B1_list"] = l1 = nr_list(t)
        want(res["B1_before"] == "0x%04X" % MISSILE_NEVER and res["B1_broke"] and "45.3.27" in l1["entries"],
             "B1: the tower's missile block was not there, did not break, or is not in Fusion's list: %r", res)
        res["B1_fridge"] = into(p, FRIDGE)
        res["B1_back"] = into(p, TOWER, TOWER_DOOR_68)
        res["B1_after"] = tile(t, G1)
        t.shot(os.path.join(out, "B1-back.png"))
        want(res["B1_fridge"] == [AREA, FRIDGE] and res["B1_back"] == [AREA, TOWER] and res["B1_after"] == "0x0000",
             "B1: the block came back without a swap: %r", res)
        # B2: a swap in the Mini-Fridge
        res["B2_fridge"] = into(p, FRIDGE)
        l_swap(p, P, "B2 Samus -> Soma in 5/14")
        res["B2_soma"] = bool(t.read(SOMA_SWITCH, 8))
        res["B2_back"] = into(p, TOWER, TOWER_DOOR_68)
        res["B2_after"] = tile(t, G1)
        menu_swap(p, P, "B2 Soma -> Samus in 5/45")
        res["B2_after_swap"] = tile(t, G1)
        res["B2_list"] = nr_list(t)
        t.shot(os.path.join(out, "B2-back.png"))
        want(res["B2_soma"] and res["B2_after"] == "0x0000" and res["B2_after_swap"] == "0x0000",
             "B2: the block came back after a swap in the Mini-Fridge: %r", res)
    finally:
        r = s.close()
        res["B1_session"] = {k: r.get(k) for k in ("frames", "violations")}
        res["B1_session"]["ownership_ok"] = (r.get("ownership") or {}).get("ok")

    s = Session(out, "B3", img, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        wait_screen(p)
        choose(p, "A", "A", "UP")
        res["B3_new"] = launch(p, "fusion", "B3 New as Samus", P)
        W.ride_in(p, P, "B3")
        p.run(10)
        res["B3_tower0"] = into(p, TOWER)
        for x, y in CRUMBLE:                              # walked over: air, as Fusion's crumble leaves it
            t.write(t.read(0x0300009C, 32) + 2 * (y * t.read(0x030000A0, 16) + x), 16, 0)
        l_swap(p, P, "B3 Samus -> Soma in 5/45")
        res["B3_kept"] = nr_list(t)
        menu_swap(p, P, "B3 Soma -> Samus in 5/45")
        give_missiles(t)
        res["B3_first"] = into(p, FIRST)
        res["B3_after_door"] = nr_list(t)
        res["B3_g0_before"] = tile(t, G0)
        res["B3_g0"] = shoot(p, G0)
        res["B3_tower"] = into(p, TOWER)
        res["B3_g1"] = shoot(p, G1)
        res["B3_both"] = nr_list(t)
        res["B3_fridge"] = into(p, FRIDGE)
        l_swap(p, P, "B3 Samus -> Soma in 5/14")
        res["B3_back"] = into(p, TOWER, TOWER_DOOR_68)
        res["B3_g1_after"] = tile(t, G1)
        t.shot(os.path.join(out, "B3-back.png"))
        res["B3_first_again"] = into(p, FIRST)
        res["B3_g0_after"] = tile(t, G0)
        res["B3_end"] = e = nr_list(t)
        want(res["B3_kept"]["entries"][:1] == ["254.6.165"] and res["B3_g0_before"] == "0x%04X" % MISSILE_NEVER
             and res["B3_g0"] and res["B3_g1"],
             "B3: the setting up did not happen (the swap's kept blocks, both blocks shot): %r", res)
        want(res["B3_g1_after"] == "0x0000",
             "B3: after a swap with broken blocks and a door, the Mini-Fridge's missile block came back (%s): %r",
             res["B3_g1_after"], res)
        want(res["B3_g0_after"] == "0x0000", "B3: 5/0's missile block came back (%s): %r", res["B3_g0_after"], res)
        want(e["count"] == len(e["entries"]) and e["tail_ff"] and sorted(e["entries"]) == ["0.16.14", "45.3.27"],
             "B3: Sector 5's never-reform list is not Fusion's own (its count, its entries, 0xFF after): %r", e)
    finally:
        r = s.close()
        res["B3_session"] = {k: r.get(k) for k in ("frames", "violations")}
        res["B3_session"]["ownership_ok"] = (r.get("ownership") or {}).get("ok")
    res["problems"] = P
    return not P, res


CHECKS = {"blocks-stay": blocks_stay}
