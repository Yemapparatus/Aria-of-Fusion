"""Lane C, round 6 (docs/design/m13-charged-swing.md 2): Fusion's own charge beam, measured on Samus in the station.

The demo image of `make demo` (vanilla) or `make demo-mars` (BASE=mars-demo), New as SAMUS, the ride in, the floor
right of the elevator's platform (as tools/emu_checks/samus_freeze.py's session S). Her beams are set to the Charge
Beam alone (gEquipment.beamStatus = BF_CHARGE_BEAM) or to none, a Hornoad (Fusion's sprite 0x12) is put 24 px to her
left at her crouched shot's height and held there with its health at 400. Per frame: her chargeBeamCounter, her pose,
gSamusPalette's first 16 colours and OBJ palette row 0 (her body's), Fusion's track group 3 (her weapons' sounds):
its flags and the header it plays, named by Fusion's sound table; the Hornoad's health.

Steps (each crouched, facing it, B pressed on the first frame):
  tap0     no beam: B for 1 frame. The plain beam's damage.
  tap1     the Charge Beam: B for 1 frame. Its uncharged shot's damage.
  hold40   the Charge Beam: B held 40 frames, let go (Fusion fires a second uncharged shot past 0.4 of the charge).
  hold100  the Charge Beam: B held 100 frames, let go. The frame the counter reaches 64, the glow's palettes, the
           charging and charged sounds, the charged shot's damage and sound.
Output: build/charged-swing/samus-<base>.json. Run: python3 tools/spikes/charged-swing/samus_charge.py [mars-demo]
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks.samus_freeze import spawn, spr  # noqa: E402
import sram_trace as T  # noqa: E402
import verify_roms  # noqa: E402

SD, EQ = 0x03001244, 0x03001310
CHARGE, POSE = SD + 0x0C, SD + 1
F_X, F_Y, INVINC = 0x0300125A, 0x0300125C, SD + 5
PAL, PAL_OBJ = 0x03004D28, 0x05000200
SPRITES = 0x03000140
PROJ = 0x03000960                       # mf gProjectileData, 16 x 0x20: +0 status, +8 y, +A x, +F type, +13 part
GROUP3 = 0x03005430                     # mf sMusicTrackDataRom[3].pTrack (read from the ROM below)
SOUNDS = 0x080A8D3C                     # mf sSoundDataEntries: 745 x 8 B (header, u16 group, u16)
HORNOAD = 0x12


def sound_names():
    r = verify_roms.verified_rom("fusion")
    out = {}
    for i in range(745):
        h, g, _ = struct.unpack_from("<IHH", r, SOUNDS - 0x08000000 + 8 * i)
        if g == 3:
            out.setdefault(h, i)
    return out


def main(base):
    out = os.path.join(C.out_root(), "charged-swing")
    os.makedirs(out, exist_ok=True)
    opts = dict(C.base_opts(base))
    opts.update(W.starts())
    img, _ = C.build_variant("charged-swing-samus" + C.base_suffix(base), units="all", front_end=True,
                             hero_screen=True, hero_units=True, links=W.LINKS, **opts)
    names = sound_names()
    P = []
    t = T.Tracer(img, os.path.join(out, "tmp-samus"), timeout=90)
    p = AP.Play(t, P)
    res = {"base": base or "vanilla"}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        t.clear_trace()
        H.new_game(p, 0, P, "New as SAMUS")
        W.ride_in(p, P, "New")
        p.press("RIGHT", 2, 10)
        W.hold(p, "RIGHT", W.f_x(p, ">=", 900), 120)
        p.run(20)
        p.press("LEFT", 2, 10)
        res["kit"] = {"beams": t.read(EQ + 0x0A, 8), "weapons": t.read(EQ + 0x0B, 8)}
        y, x = t.read(F_Y, 16), t.read(F_X, 16)
        slot = spawn(t, HORNOAD, y, x - 24 * 4)
        t.run(20)
        home = (spr(t, slot, 2, 16), spr(t, slot, 4, 16))
        res["slot"] = slot

        def hold_it():
            t.write(SPRITES + slot * 0x38 + 2, 16, home[0])
            t.write(SPRITES + slot * 0x38 + 4, 16, home[1])

        def step(tag, beams, held, after=40):
            t.write(EQ + 0x0A, 8, beams)
            t.write(EQ + 0x0B, 8, 0)            # no missiles (B must be the beam)
            for _ in range(30):
                hold_it()
                t.write(SPRITES + slot * 0x38 + 0x14, 16, 400)
                t.keys("DOWN")
                t.run(1)
            rows = []
            h_prev = 400
            for f in range(held + after):
                hold_it()
                t.keys("DOWN+B" if f < held else "DOWN")
                t.run(1)
                h = spr(t, slot, 0x14, 16)
                hdr = t.read(GROUP3 + 0x10, 32)
                rows.append({"f": f, "b": f < held, "counter": t.read(CHARGE, 8), "pose": t.read(POSE, 8),
                             "pal": [t.read(PAL + 2 * i, 16) for i in range(16)],
                             "obj0": [t.read(PAL_OBJ + 2 * i, 16) for i in range(16)],
                             "g3": t.read(GROUP3, 8), "snd": names.get(hdr, hex(hdr)),
                             "hp": h, "took": h_prev - h,
                             "proj": [(k, t.read(PROJ + 0x20 * k + 0x0F, 8), t.read(PROJ + 0x20 * k + 0x13, 8),
                                       t.read(PROJ + 0x20 * k + 0x08, 16), t.read(PROJ + 0x20 * k + 0x0A, 16))
                                      for k in range(16) if t.read(PROJ + 0x20 * k, 8) & 1]})
                h_prev = h
            res[tag] = rows
            return rows

        step("tap0", 0, 1)
        step("tap1", 1, 1)
        step("hold40", 1, 40)
        step("hold100", 1, 100)
        t.shot(os.path.join(out, "samus-end.png"))
    finally:
        t.close()
    res["problems"] = P
    path = os.path.join(out, "samus-%s.json" % (base or "vanilla"))
    with open(path, "w") as f:
        json.dump(res, f, indent=0, default=str)
    summarize(res)
    print(path)


def summarize(res):
    for tag in ("tap0", "tap1", "hold40", "hold100"):
        rows = res.get(tag, [])
        hits = [(r["f"], r["took"]) for r in rows if r["took"]]
        cnt = [(r["f"], r["counter"]) for r in rows if r["b"]][:3]
        full = next((r["f"] for r in rows if r["counter"] >= 64), None)
        snds = []
        for r in rows:
            s = (r["snd"], r["g3"] & 2)
            if not snds or snds[-1][1:] != s:
                snds.append((r["f"],) + s)
        print(tag, "hits", hits, "counter", cnt, "full at", full)
        for r in rows:
            if r["took"] or (rows.index(r) and rows[rows.index(r) - 1]["took"]):
                print("     f", r["f"], "took", r["took"], "proj before", rows[rows.index(r) - 1]["proj"], "after", r["proj"])
        print("   sounds", snds)
        pals = []
        for r in rows:
            if not pals or pals[-1][1] != r["pal"][2]:
                pals.append((r["f"], r["pal"][2]))
        print("   pal[2]", pals[:20])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
