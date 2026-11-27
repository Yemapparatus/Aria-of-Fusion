"""Spike (lane PC, batch 14, 2026-11-26): the lead's "broken charged swing canister pre-Mega X E-tank check in sector
6" (Sector 6 room 26, Catacombs, the Energy Tank spot on the way to the Varia Core-X; tools/spikes/m15-playtest/
slot_census.py lists its sprite set).

Seed 1's randomizer image (rando_build, with the probe) with its SeedSpec changed: the Charged Swing swapped with the
item of the first minor spot of the first room named (default Sector 6 room 26). For each hero (Soma: New as Soma and
the probe's hand-over to the station; Samus: New as Samus) Fusion's own room load of each room named; after 90 frames
and every 30 frames after: struct Cn (the canister), the live sprites (id, graphics slot, palette row), a picture.

    python3 tools/spikes/m15-playtest/canister_rooms.py [AREA/ROOM ...]
NOSWAP=1: seed 1 as it is. YAKUZA=1: MARS's MiscProgress major-location bit of Yakuza set (0x030006B4 bit 14) before
the rooms load, so MARS's event 0x47 (ReactorOutage) holds: Sector 2's second sprite sets.
Outputs in build/m15-playtest/canister-rooms/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks import soma_visitor as V  # noqa: E402
from emu_checks.foreign_items import aria_in_play  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "canister-rooms")
os.makedirs(OUT, exist_ok=True)
C._STATE["out"] = OUT
CN = 0x03006500
SPRITES, SPR = 0x03000140, 0x38


def live(t):
    out = []
    for i in range(24):
        a = SPRITES + SPR * i
        st = t.read(a, 16)
        if st & 1:
            out.append((i, "%02X" % t.read(a + 0x1D, 8), t.read(a + 0x1F, 8), t.read(a + 0x20, 8),
                        t.read(a + 4, 16) // 64, t.read(a + 2, 16) // 64))
    return out


def cn(t):
    b = bytes(t.mem(CN, 0x10))
    return {"on": b[0], "slot": b[1], "k": b[2], "bx": b[4], "by": b[5], "held": b[0xD], "entries": b[0xC]}


def seed_image(area, room):
    import build_combined
    from rando.gen import core, data
    spec = json.loads(core.generate({}, 1, data.load_dir()).spec_json())
    there = next(x for x in spec["locations"] if x["ref"].get("engine") == "fusion" and x["ref"].get("mars") == "minor"
                 and (x["ref"]["area"], x["ref"]["room"]) == (area, room))
    swing = next(x for x in spec["locations"] if x["item"]["id"] == "aria.charged_swing")
    if os.environ.get("NOSWAP"):
        swing = there
    if swing is not there:
        there["item"], swing["item"] = swing["item"], there["item"]
        there["foreign"], swing["foreign"] = swing["foreign"], there["foreign"]
    d = os.path.join(OUT, "image-%d-%d" % (area, room) if swing is not there else "image-seed1")
    if not os.path.exists(os.path.join(d, "combined.gba")):
        build_combined.rando_build(d, seedspec=spec, test_hooks="hero-probe")
    with open(os.path.join(d, "combined.json")) as f:
        info = json.load(f)
    return os.path.join(d, "combined.gba"), info, there["ref"], swing["id"]


def main():
    rooms = [tuple(int(v) for v in a.split("/")) for a in sys.argv[1:]] or [(6, 26)]
    img, info, ref, moved = seed_image(*rooms[0])
    print("the Charged Swing at", ref, "(its item went to", moved, ")")
    rom = open(img, "rb").read()
    spots = {(ref["area"], ref["room"]): (ref["block_x"], ref["block_y"])}
    res = {}
    for hero in ("soma", "samus"):
        s = D.Session(img, info, OUT, "tmp-" + hero)
        t = s.t
        try:
            s.p.new(soma=(hero == "soma"))
            if hero == "soma":
                aria_in_play(t)
                arr = next(a for a in info["arrivals"]["fusion"]["arrivals"] if a["name"] == "s4-s5-tube-s4")
                s.p.exit_to(int(arr["id"], 16))
            s.p.fusion_lit()
            if os.environ.get("YAKUZA"):
                t.write(0x030006B4, 32, t.read(0x030006B4, 32) | 1 << 14)
            for area, room in rooms:
                key = "%s %d/%d" % (hero, area, room)
                r = res[key] = {"loaded": Q.load_room_from(t, area, K.door_into(rom, area, room))}
                bx, by = spots.get((area, room), (None, None))
                if bx is not None:
                    t.write(Q.F_X, 16, bx * 64 - 2 * 64)
                    t.write(Q.F_Y, 16, by * 64 + 63)
                for f in range(4):
                    t.run(90 if f == 0 else 30)
                    r.setdefault("frames", []).append({"cn": cn(t), "live": live(t)})
                    t.shot(os.path.join(OUT, "%s-%d-%02d-%d.png" % (hero, area, room, f)))
        finally:
            s.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for k, v in res.items():
        print(k, v["loaded"], v["frames"][0]["cn"], v["frames"][0]["live"])


if __name__ == "__main__":
    main()
