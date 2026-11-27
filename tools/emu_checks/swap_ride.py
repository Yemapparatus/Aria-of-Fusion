"""R2 batch 16, lane K: no swap during an elevator ride (the lead, 2026-11-27: "Major bug: I swapped characters mid
elevator ride and got stuck, so forbid that"; docs/design/m14-swap.md 11; src/fusion/menu_swap.c refusal,
src/soma/swapmenu.c soma_swap_refusal). Emulator only (mGBA 0.10.5, HLE BIOS, through the save-chip tracer); every frame
judged by adventure_play's rules.

Measured before the refusal (tools/spikes/batch16-k/elev_probe.py): Fusion's pause opens during a ride
(ProcessPauseButtonPress refuses the pads' poses, not SPOSE_USING_ELEVATOR), and the swap was offered and made: Samus's
L Swap riding down into 1/41 left Soma falling through the shaft (pose 4) and out of its top's crossing into the castle;
L and R held while Soma rode up left Samus standing in the shaft's middle (y 703 of the platform's 1023), off the
elevator, which no longer carries anyone: stuck.

swap-ride   The MARS demo image with the swap rule "anywhere" and Soma's New on the station (as swap-menu-station's).
            Each hero rides down (New: the ride-in to the platform of 1/41) and up (UP on that platform: through the
            shaft's top, a crossing into the castle in the demo's links), and asks for a swap in the middle of each ride,
            by turns from the menu and by L and R held:
  R1 SAMUS, down, menu: START, L mid-ride gives Fusion's (MARS's) own dialogue (no Swap); the ride goes on to the
     platform; there (no longer riding) L's dialogue is ours again (Swap offered; closed with B). Up, L and R held 70
     frames mid-ride: no hand-over, still riding; the ride ends in the castle with Samus (the crossing, not a swap).
  R2 SAMUS, down, L and R held: nothing; up, the menu: Fusion's own dialogue; each ride ends as R1's.
  R3 SOMA, down, menu: his SWAP dark, A does nothing; on the platform his SWAP is white again (B). Up, L and R: nothing;
     the castle with Soma.
  R4 SOMA, down, L and R: nothing; up, the menu: SWAP dark, A nothing; the castle with Soma.
Breakages (AOF_SWAP_RIDE_MUTATE=NAME): ride-fusion (FUSION_MUT_RIDE_SWAP: her dialogue offers Swap mid-ride) fails R1
and R2's menu steps; ride-soma (SOMA_MUT_RIDE_SWAP: his SWAP and L+R not refused mid-ride) fails R3 and R4, and the L+R
steps of R1 and R2.
"""
import os

from . import _common as C
from . import demo_world as W
from . import swap_menu as M
from .adventure_play import MARS_DEMO_BASE, Session, choose, launch, wait_screen
from .heroes_play import HOOK, SOMA_SWITCH

import sram_trace as T  # noqa: E402

POSE_RIDE = 0x17                     # SPOSE_USING_ELEVATOR
PLATFORM_Y = 1023                    # 1/41's platform (measured)
VISITOR_MAGIC = 0x56495331
MUTATIONS = {"ride-fusion": "FUSION_MUT_RIDE_SWAP", "ride-soma": "SOMA_MUT_RIDE_SWAP"}


def _mutation():
    m = os.environ.get("AOF_SWAP_RIDE_MUTATE")
    if m and m not in MUTATIONS:
        raise ValueError("AOF_SWAP_RIDE_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image():
    m = _mutation()
    opts = dict(C.base_opts(MARS_DEMO_BASE))
    opts.update(W.starts())
    opts["start_arrival_soma"] = opts["start_arrival_samus"]
    if m:
        opts["defines"] = {MUTATIONS[m]: 1}
    return C.build_variant("swap-ride" + C.base_suffix(MARS_DEMO_BASE) + ("-mut-" + m if m else ""), units="all",
                           front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, swap_rule="anywhere",
                           **opts)


def riding(t):
    return t.read(W.F_POSE, 8) == POSE_RIDE


def where(t):
    return {"soma": bool(t.read(SOMA_SWITCH, 8)), "room": [t.read(0x0300002C, 8), t.read(0x0300002D, 8)],
            "y": t.read(W.F_Y, 16), "pose": t.read(W.F_POSE, 8)}


def ask_mid_ride(p, soma, how, res, tag):
    """In the middle of a ride: the menu's Swap (hers: L's dialogue; his: SWAP and A) or L and R held 70 frames.
    Returns whether the swap was refused (and the ride goes on)."""
    t = p.t
    p.run(8)
    res[tag + "_at"] = w = where(t)
    if not riding(t):
        return False
    if how == "lr":
        tok = M.lr_hold(p, "L+R", 70, after=4)
        res[tag + "_lr_handover"] = tok
        return not tok
    if soma:
        m = M.soma_menu_onto_swap(p)
        moved = M.refused_a(p)
        res[tag + "_menu"] = m
        res[tag + "_menu_moved"] = moved
        p.press("B", 3, 60)
        p.fusion_playing(200)
        return m["dark"] and m["cur"] == 4 and not moved
    d = M.open_l(p)
    res[tag + "_dialog"] = d
    M.close_pause(p)
    return d["fusions"] and not d["ours"]


def ride(p, soma, down_how, up_how, res, tag, P):
    t = p.t

    def want(c, msg, *a):
        if not c:
            P.append(msg % a if a else msg)

    p.until(lambda r: riding(t), 200)
    ok = ask_mid_ride(p, soma, down_how, res, tag + "_down")
    want(ok, "%s: a swap was not refused riding down by %s: %r", tag, down_how, res)
    _, r = p.until(lambda r: r["engine"] == "fusion" and r["f_mode"] == 1 and r["f_sub"] == 2 and not riding(t), 600)
    p.run(20)
    res[tag + "_landed"] = w = where(t)
    want(r is not None and w["soma"] == soma and w["room"] == [1, 41] and abs(w["y"] - PLATFORM_Y) <= 4,
         "%s: the ride down did not end on 1/41's platform with the same hero: %r", tag, w)
    if down_how == "menu":                              # no longer riding: the swap is offered again
        if soma:
            m = M.soma_menu_onto_swap(p)
            res[tag + "_platform_menu"] = m
            p.press("B", 3, 60)
            p.fusion_playing(200)
            want(m["white"], "%s: on the platform after the ride his SWAP is not offered: %r", tag, m)
        else:
            d = M.open_l(p)
            res[tag + "_platform_dialog"] = d
            M.close_pause(p)
            want(d["ours"], "%s: on the platform after the ride her dialogue does not offer Swap: %r", tag, d)
    p.run(20)
    p.press("LEFT", 1, 20)                               # out of the facing pose, still over the platform
    p.press("UP", 2, 0)
    _, r = p.until(lambda r: riding(t), 60)
    want(r is not None, "%s: the ride up did not start: %r", tag, where(t))
    ok = ask_mid_ride(p, soma, up_how, res, tag + "_up")
    want(ok, "%s: a swap was not refused riding up by %s: %r", tag, up_how, res)
    _, r = p.until(lambda r: r["engine"] == "aria" and r["lit"], 900)
    p.aria_ctl(600)
    p.run(10)
    res[tag + "_castle"] = c = {"engine": p.log[-1]["engine"], "samus": t.read(HOOK, 32) == VISITOR_MAGIC}
    want(r is not None and c["samus"] == (not soma),
         "%s: the ride up did not end in the castle with the same hero (the crossing): %r", tag, c)


def swap_ride():
    name = "swap-ride"
    na = C.base_unavailable(MARS_DEMO_BASE)
    if na:
        return na
    out = C.out_dir(name)
    P, res = [], {"mutation": _mutation()}
    img, info = image()
    for tag, soma, down_how, up_how in (("R1", False, "menu", "lr"), ("R2", False, "lr", "menu"),
                                         ("R3", True, "menu", "lr"), ("R4", True, "lr", "menu")):
        s = Session(out, tag, img, info, b"\xff" * T.SRAM_SIZE, P)
        p = s.open()
        try:
            wait_screen(p)
            choose(p, "A", "A", "DOWN" if soma else "UP")
            res[tag + "_new"] = launch(p, "fusion", tag + " New", P)
            ride(p, soma, down_how, up_how, res, tag, P)
            p.t.shot(os.path.join(out, tag + "-end.png"))
        finally:
            r = s.close()
            res[tag + "_session"] = {k: r.get(k) for k in ("frames", "violations")}
    res["problems"] = P
    return not P, res


CHECKS = {"swap-ride": swap_ride}
