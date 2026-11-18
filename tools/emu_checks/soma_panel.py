"""The elevator's floor panel during his ride (docs/design/m8-soma-mode.md 43; the lead's report of 2026-11-12):
src/soma/soma_gfx.c (panel_on, sa_hero_transfer, sa_hero_draw).

soma-panel            vanilla base; the soma-elevator image kind (hero units, the test unit hero-probe). Two tracer
  sessions, each: New as the hero, the probe's hand-over to the elevator arrival 0x0018 (Main Deck to Sector 1, a ride
  down), 400 frames recorded.
  The yardstick is Samus herself in the same image and ride: Fusion draws the panel as her arm-cannon part of the
  pose SPOSE_USING_ELEVATOR (0x17): one 32 x 8 or 16 x 8 entry of palette row 3, tiles 0x40-0x45 / 0x60-0x65.
  Judged: Soma's ride lasts as many frames in that pose as hers; on every one of them his image has such an entry
  exactly when hers has (all but the room's first frames, 269 of 275 measured), one (palette 3, his tiles 0x90-0x95 / 0xB0-0xB5) with her entry's place, shape, size and tile (moved by 0x50) on
  the same frame of the ride; and the tiles hold her panel's pixels (VRAM compared once the ride has begun, on the
  same ride frame), with palette row 3 equal.
soma-panel-mars-demo  The same on the MARS demo base (skipped without the MARS patch).

Mutation (SOMA_PANEL_MUTATE=none, SOMA_MUT_NO_PANEL: no panel, as before) must make the check fail.
"""
import json
import os

from . import _common as C
from . import frontend_common as F

POSE = 0x03001245
RIDE = 0x17
ARR = 0x0018
SHIFT = 0x50
HER_TILES = set(range(0x40, 0x46)) | set(range(0x60, 0x66))


def oam(t):
    m = bytes(t.mem(0x07000000, 1024))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(m[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x0300) == 0x0200:
            continue
        out.append((a0, a1, a2))
    return out


def ride(img, out, hero):
    t = F.tracer(img, out, "tmp-" + hero)
    rows = []
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        if hero == "soma":
            F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        t.until(600, F.A_GS, 8, "==", 4)
        t.run(20)
        for i, a in enumerate((5, ARR & 0xFF, ARR >> 8)):
            t.write(F.BOX + 1 + i, 8, a)
        t.write(F.BOX + 15, 8, 0)
        t.write(F.BOX, 8, 11)
        entry = F.catch_entry(t, 60)
        n = 0
        for f in range(400):
            t.run(1)
            pose = t.read(POSE, 8)
            row = {"pose": pose, "p3": [(a0, a1, a2) for a0, a1, a2 in oam(t) if (a2 >> 12) == 3
                                         and ((a2 & 0x3FF) in HER_TILES or (a2 & 0x3FF) - SHIFT in HER_TILES)]}
            if pose == RIDE:
                n += 1
                if n == 60:
                    tiles = sorted(HER_TILES) if hero == "samus" else [x + SHIFT for x in sorted(HER_TILES)]
                    row["tiles"] = b"".join(bytes(t.mem(0x06010000 + x * 32, 32)) for x in tiles).hex()
                    row["pal3"] = bytes(t.mem(0x05000260, 32)).hex()
                    t.shot(os.path.join(out, "P-%s-ride60.png" % hero))
            rows.append(row)
    finally:
        t.close()
    return entry, rows


def soma_panel(check="soma-panel", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_PANEL_MUTATE", "")
    name = "soma-panel" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={"SOMA_MUT_NO_PANEL": 1} if mut == "none" else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    rides = {}
    for hero in ("samus", "soma"):
        entry, rows = ride(img, out, hero)
        want(entry == ARR, "%s: no hand-over to 0x%04X (%r)", hero, ARR, entry)
        rides[hero] = [r for r in rows if r["pose"] == RIDE]
    her, his = rides["samus"], rides["soma"]
    res["ride_frames"] = (len(her), len(his))
    want(len(her) > 100 and len(her) == len(his), "the rides differ in length (Samus %d, Soma %d frames in the pose)",
         len(her), len(his))
    shown = sum(1 for r in her if len(r["p3"]) == 1)
    res["her_panel_frames"] = shown
    want(shown > 200 and all(len(r["p3"]) <= 1 for r in her),
         "the yardstick: Samus's ride does not show her panel (%d frames)", shown)
    bad = []
    for i, (a, b) in enumerate(zip(her, his)):
        if len(b["p3"]) != len(a["p3"]):
            bad.append((i, a["p3"], b["p3"]))
        if len(b["p3"]) != 1 or len(a["p3"]) != 1:
            continue                            # the first frames of the room, before Fusion draws anything
        (a0, a1, a2), (b0, b1, b2) = a["p3"][0], b["p3"][0]
        if (a0, a1, a2 & 0xFC00, (a2 & 0x3FF) + SHIFT) != (b0, b1, b2 & 0xFC00, b2 & 0x3FF):
            bad.append((i, a["p3"], b["p3"]))
    res["mismatch_frames"] = len(bad)
    res["first_mismatches"] = bad[:5]
    want(not bad, "his panel is not hers on %d of %d ride frames, first %r", len(bad), len(his), bad[:3])
    ht = next((r for r in her if "tiles" in r), {})
    st = next((r for r in his if "tiles" in r), {})
    want(ht.get("tiles") and ht.get("tiles") == st.get("tiles"), "the panel's tiles are not her panel's pixels")
    want(ht.get("pal3") and ht.get("pal3") == st.get("pal3"), "palette row 3 differs during his ride")
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-panel": soma_panel,
          "soma-panel-mars-demo": lambda: soma_panel("soma-panel-mars-demo", "mars-demo")}
