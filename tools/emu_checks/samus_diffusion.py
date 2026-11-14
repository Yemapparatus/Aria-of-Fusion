"""Her diffusion missile's charge, in the castle against the same Samus on the station (the lead's play report of
2026-11-13: "Diffusion missile charge does not function"; src/samus/weapons.c F_MISSILE_CHARGE;
docs/design/m4-samus-weapons.md 6).

Fusion charges the diffusion missile while missiles are armed (R) in gSamusEnvironmentalEffects[1].externalTimer,
which is the struct's byte +3; the unit read +7, the struct's padding, which is always zero. Nothing of the charge
was lost -- Fusion's own code counts it and fires the charged missile -- but the unit runs Fusion's projectile step
only while something of hers is alive, asked for or charging, and the charging test was that zero byte. Fusion
creates the charging effect on the single frame the counter equals 16 (mf projectile.c), so the step never ran on
that frame and the glow and its sound never appeared: a charge with nothing to show for it.

samus-diffusion-mars-demo   The demo image of `make demo-mars`, one tracer session under a minute. The same script
of keys is run twice: on the station, where Fusion itself is the engine and is the yardstick, and in castle room
00-04 after the elevator. R is held for 40 frames, then R and B together.
Judged, against what Fusion did on the station in the same session and never against a figure of ours:
  - the charge counter rises by one a frame in both places, from the same frame and to the same value;
  - the charging effect (mf PE_CHARGING_MISSILE, 69) is live in both, and first appears on the same frame;
  - firing makes a projectile of the same type in both (Fusion's charged diffusion missile, 14).
Mutation (SAMUS_DIFFUSION_MUTATE=padding, the build defines SM_MUT_CHARGE_AT_7): the unit reads the padding byte
again; the castle keeps its counter (Fusion's own code) but shows no charging effect, and the judgment fails.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import adventure_play as AP
from . import demo_world as W
from . import heroes_play as H

import sram_trace as T  # noqa: E402

SB = 0x02035800                    # her swap buffer: Fusion RAM while Aria runs
ENV1 = 0x03001300                  # gSamusEnvironmentalEffects[1]; +3 externalTimer (the charge counter)
PARTICLES = 0x030007F8             # gParticleEffects, 16 x 12 bytes: +0 status (bit 0 live), +2 effect
PROJECTILES = 0x03000960           # gProjectileData, 16 x 0x20: +0 status (bit 0 live), +0x0F type
EQUIPMENT = 0x03001310             # +4 current missiles, +0x0B weaponsStatus (bit 3 diffusion missiles)
PE_CHARGING_MISSILE = 69
PROJ_CHARGED_DIFFUSION = 14
HOLD = 40                          # frames of R sampled one by one: past Fusion's START threshold of 16
FULL = 100                         # and then enough to pass its CHARGE_MISSILE_THRESHOLD of 128


def probe(t, buffered, out, tag):
    """Hold R, then fire; what Fusion's own charge counter and particles did."""
    def f8(a, off=0):
        return t.read((SB + (a - 0x03000000) if buffered else a) + off, 8)

    def f16(a, off=0):
        return t.read((SB + (a - 0x03000000) if buffered else a) + off, 16)

    res = {"weaponsStatus": "0x%02X" % f8(EQUIPMENT, 0x0B), "missiles": f16(EQUIPMENT, 4)}
    t.keys("none")
    t.run(8)
    t.keys("R")
    counter, charging = [], []
    for f in range(HOLD):
        t.run(1)
        counter.append(f8(ENV1, 3))
        live = [f8(PARTICLES, k * 12 + 2) for k in range(16) if f8(PARTICLES, k * 12) & 1]
        if PE_CHARGING_MISSILE in live and not charging:
            charging.append(f)
    t.run(FULL)
    res["counter"] = counter
    res["counter when full"] = f8(ENV1, 3)
    res["charging effect first seen on frame"] = charging[0] if charging else None
    res["effects while charging"] = sorted({f8(PARTICLES, k * 12 + 2) for k in range(16)
                                            if f8(PARTICLES, k * 12) & 1})
    t.keys("R+B")
    t.run(4)
    t.keys("R")
    t.run(10)
    res["fired"] = sorted({f8(PROJECTILES, k * 0x20 + 0x0F) for k in range(16)
                           if f8(PROJECTILES, k * 0x20) & 1})
    t.keys("none")
    t.run(10)
    return res


def samus_diffusion(check="samus-diffusion-mars-demo", base="mars-demo"):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SAMUS_DIFFUSION_MUTATE", "")
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    if mut == "padding":
        opts["defines"] = {"SM_MUT_CHARGE_AT_7": 1}
    img, _ = C.build_variant("diffusion-demo" + C.base_suffix(base) + ("-mut-" + mut if mut else ""), units="all",
                             front_end=True, hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    res, P = {"mutation": mut or None, "base": base}, []

    def want(cond, msg, *a):
        if not cond:
            P.append(msg % a if a else msg)

    t = T.Tracer(img, os.path.join(out, "tmp-W"), timeout=60)
    p = AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "W: New as SAMUS")
        W.ride_in(p, P, "W: New")
        W.step_off_and_board(p, 0, P, "W: board")
        res["station"] = probe(t, False, out, "station")
        t.shot(os.path.join(out, "station.png"))
        W.elevator_to_castle(p, P, "W: elevator -> 00-04")
        res["castle"] = probe(t, True, out, "castle")
        t.shot(os.path.join(out, "castle.png"))
    finally:
        t.close()
    st, ca = res.get("station") or {}, res.get("castle") or {}
    want(int(st.get("weaponsStatus", "0x0"), 16) & 8,
         "the station's Samus does not own the diffusion missile (weaponsStatus %r), so there is nothing to "
         "charge and the run proves nothing", st.get("weaponsStatus"))
    want(st.get("counter when full", 0) >= 128,
         "station: Fusion's own charge counter reached %r in %d frames of R, short of its own threshold of 128; "
         "the yardstick is broken", st.get("counter when full"), HOLD + FULL)
    want(st.get("counter when full") == ca.get("counter when full"),
         "the charge ends at %r in the castle and %r on the station",
         ca.get("counter when full"), st.get("counter when full"))
    want(st.get("counter") == ca.get("counter"),
         "the charge counter runs differently in the castle (%r) from the station (%r)",
         ca.get("counter"), st.get("counter"))
    want(st.get("charging effect first seen on frame") is not None,
         "station: Fusion drew no charging effect, so the yardstick is broken: %r", st.get("effects while charging"))
    want(ca.get("charging effect first seen on frame") is not None,
         "castle: no charging effect while she charges; the station showed one on frame %r and the castle's live "
         "effects were %r", st.get("charging effect first seen on frame"), ca.get("effects while charging"))
    want(st.get("charging effect first seen on frame") == ca.get("charging effect first seen on frame"),
         "the charging effect appears on frame %r in the castle and frame %r on the station",
         ca.get("charging effect first seen on frame"), st.get("charging effect first seen on frame"))
    want(PROJ_CHARGED_DIFFUSION in (st.get("fired") or []),
         "station: firing after the charge made %r, not Fusion's charged diffusion missile (%d); the yardstick is "
         "broken", st.get("fired"), PROJ_CHARGED_DIFFUSION)
    want(st.get("fired") == ca.get("fired"),
         "firing after the charge made %r in the castle and %r on the station", ca.get("fired"), st.get("fired"))
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"samus-diffusion-mars-demo": samus_diffusion}
