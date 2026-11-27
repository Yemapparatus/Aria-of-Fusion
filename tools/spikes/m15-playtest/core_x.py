"""Spike (lane PC, batch 14, 2026-11-26): the lead's "Charge Core boss had a broken graphic".

An image with the hero units and the probe (default: seed 1's randomizer image as canister_rooms.py builds it, the
bare MARS base; BASE=vanilla: lane D's options on the vanilla base are refused, so a hero image of the demo's kind with
the probe), each hero: Fusion's own room load of Sector 1 room 40 (the Charge Core Arena) from a door, then every frame
for FRAMES frames: the live sprites (id, graphics slot), struct Cn, the Soma unit's sign and break, and every 30 frames
a picture and a hash of each sprite graphics slot's tiles (OBJ VRAM 0x06014000 + 0x800 s) and palette rows 8-15.

    python3 tools/spikes/m15-playtest/core_x.py [samus|soma ...]
Outputs in build/m15-playtest/core-x/.
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks.foreign_items import aria_in_play  # noqa: E402
import projconfig  # noqa: E402
sys.path.insert(0, os.path.dirname(__file__))
import canister_rooms as CR  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "core-x")
os.makedirs(OUT, exist_ok=True)
FRAMES = int(os.environ.get("FRAMES", "900"))


def slot_hashes(t):
    return [hashlib.sha1(bytes(t.mem(0x06014000 + 0x800 * s, 0x800))).hexdigest()[:6] for s in range(8)]


def pal_hashes(t):
    return [hashlib.sha1(bytes(t.mem(0x05000200 + 32 * r, 32))).hexdigest()[:6] for r in range(8, 16)]


def main():
    heroes = sys.argv[1:] or ["soma", "samus"]
    os.environ["NOSWAP"] = "1"
    img, info, _, _ = CR.seed_image(1, 40)
    rom = open(img, "rb").read()
    C._STATE["out"] = OUT
    res = {}
    for hero in heroes:
        s = D.Session(img, info, OUT, "tmp-" + hero)
        t = s.t
        rows = res[hero] = []
        try:
            s.p.new(soma=(hero == "soma"))
            if hero == "soma":
                aria_in_play(t)
                arr = next(a for a in info["arrivals"]["fusion"]["arrivals"] if a["name"] == "s4-s5-tube-s4")
                s.p.exit_to(int(arr["id"], 16))
            s.p.fusion_lit()
            got = Q.load_room_from(t, 1, K.door_into(rom, 1, 40))
            rows.append({"loaded": got})
            if os.environ.get("NEAR"):                 # beside the statue (block 5, 30), as if walked there
                bx, by = (int(v) for v in os.environ["NEAR"].split(","))
                t.write(Q.F_X, 16, bx * 64 + 32)
                t.write(Q.F_Y, 16, by * 64 + 63)
            for f in range(FRAMES):
                t.run(1)
                if f % 30 == 0:
                    rows.append({"f": f, "live": CR.live(t), "cn": CR.cn(t), "slots": slot_hashes(t),
                                 "pal": pal_hashes(t), "hp": t.read(0x0300125E, 16)})
                    t.shot(os.path.join(OUT, "%s-%03d.png" % (hero, f // 30)))
        finally:
            s.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for hero, rows in res.items():
        print(hero, rows[0])
        for r in rows[1:]:
            print("  ", r["f"], r["cn"]["on"], r["cn"]["slot"], r["slots"], r["pal"][:4], [x[1:3] for x in r["live"]][:8])


if __name__ == "__main__":
    main()
