"""Spike (lane PC, batch 15, 2026-11-26): the Charged Swing's canister broken open (the lead: "Yes", a break as a soul
canister's, with no soul flying out). Seed 1's randomizer image with the probe and the swing swapped into the first
minor spot of ROOM (default Sector 6 room 26; 2/31 with YAKUZA=1 for a room whose set leaves no slot). For each hero
(Soma: New as Soma and the probe's hand-over to the station; Samus: New as Samus): Fusion's own room load, the
canister struck (tools/emu_checks/soma_pickups.py strike), then every frame for 120 frames: struct Cb (+0 on, +4 t,
+8 held, +9 puffs, +0x20 starts, +0x24 entries, +0xBC slots), struct Cn, MARS's box sprite (pose, graphics slot,
workY), struct Px's broken bits; pictures every 6 frames.

    [YAKUZA=1] python3 tools/spikes/m15-playtest/swing_break.py [AREA/ROOM] [soma|samus ...]
Outputs in build/m15-playtest/swing-break/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import playtest_seed as PS  # noqa: E402
from emu_checks import soma_pickups as SOP  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks.foreign_items import aria_in_play  # noqa: E402
import build_combined  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "swing-break")
os.makedirs(OUT, exist_ok=True)
CB, PX = 0x0201A000, 0x03006660
SPRITES = 0x03000140


def banner(t):
    for i in range(24):
        a = SPRITES + 0x38 * i
        if t.read(a, 16) & 1 and t.read(a + 0x1D, 8) == 0x21:
            return {"slot": i, "pose": t.read(a + 0x24, 8), "gfx": t.read(a + 0x1F, 8), "workY": t.read(a + 6, 16)}
    return None


def main():
    args = sys.argv[1:]
    room = tuple(int(v) for v in args[0].split("/")) if args and "/" in args[0] else (6, 26)
    heroes = [a for a in args if a in ("soma", "samus")] or ["soma", "samus"]
    spec, _ = PS.seed_spec()
    locs = spec["locations"]
    there = next(x for x in locs if x["ref"].get("mars") == "minor" and (x["ref"]["area"], x["ref"]["room"]) == room)
    swing = next(x for x in locs if x["item"]["id"] == "aria.charged_swing")
    if swing is not there:
        there["item"], swing["item"] = swing["item"], there["item"]
        there["foreign"], swing["foreign"] = swing["foreign"], there["foreign"]
    d = os.path.join(OUT, "image-%d-%d" % room)
    if not os.path.exists(os.path.join(d, "combined.gba")):
        build_combined.rando_build(d, seedspec=spec, test_hooks="hero-probe")
    with open(os.path.join(d, "combined.json")) as f:
        info = json.load(f)
    img = os.path.join(d, "combined.gba")
    b = open(img, "rb").read()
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
            if os.environ.get("YAKUZA"):
                t.write(PS.MISC_MAJORS, 32, t.read(PS.MISC_MAJORS, 32) | PS.YAKUZA_BIT)
            got = Q.load_room_from(t, room[0], PS.room_door(b, *room))
            t.run(30)
            rows.append({"loaded": got, "cn": PS.cn(t)})
            st = SOP.strike(t, there["ref"]["block_x"], there["ref"]["block_y"])
            rows.append({"strike": st})
            for f in range(160):
                cb = bytes(t.mem(CB, 0x100))
                rows.append({"f": f, "on": cb[0], "n": cb[1], "t": cb[4] | cb[5] << 8, "held": cb[8], "puffs": cb[9],
                             "starts": cb[0x20] | cb[0x21] << 8, "entries": cb[0x24] | cb[0x25] << 8,
                             "slots": "%02X" % cb[0xBC], "prep": cb[0x2B], "cn": PS.cn(t), "box": banner(t),
                             "broken": t.read(PX + 0x10, 8) if False else bytes(t.mem(PX, 8)).hex()})
                if f % 6 == 0:
                    t.shot(os.path.join(OUT, "%s-%d-%d-%03d.png" % (hero, room[0], room[1], f)))
                if f > 20 and not cb[0] and rows[-1]["box"] is None:
                    break
                t.run(1)
                if f % 20 == 19:
                    t.press("A", 2, 2)
        finally:
            s.close()
    with open(os.path.join(OUT, "result-%d-%d.json" % room), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for hero, rows in res.items():
        print(hero, rows[0], rows[1])
        for r in rows[2:]:
            print("  ", r["f"], "on", r["on"], "n", r["n"], "t", r["t"], "held", r["held"], "puffs", r["puffs"],
                  "starts", r["starts"], "entries", r["entries"], "slots", r["slots"], "prep", r["prep"],
                  "cn", r["cn"]["on"], r["cn"]["slot"], r["cn"]["entries"], "box", r["box"], "px", r["broken"])


if __name__ == "__main__":
    main()
