"""Spike (lane G, batch 16, 2026-11-27): the lead's playtest of release 344b, "Pictures on the station": a bad canister
graphic in Arachnus's arena, under the lava in Sector 1 and above the lava in Sector 3's bottom right corner; the
yellow keycard in Zazabi Speedway drawn red; the Infant Metroid at the top of Crumble City in the wrong colours.

The lead's seed's SeedSpec (build/leadseed/seedspec.json, written by `python3 -m tools.rando patch --code ...`) built
the build's way with the probe (rando_build, test_hooks hero-probe; the patcher's image is the same but for the
probe). For each hero named (default Samus: New as Samus; Soma: New as Soma and the probe's hand-over to the station),
Fusion's own room load of each room named (default the five rooms), for each spot of the room the hero put DX
sub-pixels from it (default two blocks left) and the camera written onto it (or onto block CAMBLOCK=x,y), and after
FRAMES frames (default 150): MARS RoomTanks, struct Px (our BG pictures), struct Cn (the canister as sprites), the BG
palette row the alternate tank metatiles name (palette RAM and Fusion's gBackgroundPalette2), the spot's BG1 block,
the live sprites (id, graphics slot, palette row); a picture, scaled whole and around the spot.

    python3 tools/spikes/station-pictures/lead_rooms.py [samus|soma ...] [AREA/ROOM ...]
Outputs in build/station-pictures/lead-rooms/. The image is built once (delete its folder after changing src/).
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.dirname(__file__))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import soma_canisters as K  # noqa: E402
from emu_checks import soma_quarantine_bay as Q  # noqa: E402
from emu_checks.foreign_items import aria_in_play  # noqa: E402
import projconfig  # noqa: E402
from spikes_zoom import zoom  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "station-pictures", "lead-rooms")
os.makedirs(OUT, exist_ok=True)
C._STATE["out"] = OUT
CN, PX, ROOM_TANKS = 0x03006500, 0x03006660, 0x030053DC
TILEMAP = 0x03004DDC
SPRITES, SPR = 0x03000140, 0x38
PALRAM, BG_PAL2 = 0x05000000, 0x02035400
CAM = 0x03001228                                 # mf gBg1XPosition, gBg1YPosition (sub-pixels, 4 a pixel)
ROOMS = [(0, 38), (1, 17), (3, 19), (2, 55), (2, 54)]


def live(t):
    out = []
    for i in range(24):
        a = SPRITES + SPR * i
        if t.read(a, 16) & 1:
            out.append((i, "%02X" % t.read(a + 0x1D, 8), t.read(a + 0x1F, 8), t.read(a + 0x20, 8)))
    return out


def rdv_rooms():
    """{label: {area, room}} from Randovania's Fusion database (ref/randovania, read only): the major spots' rooms."""
    import glob
    out = {}
    for f in glob.glob(os.path.join(projconfig.ROOT, "ref", "randovania", "randovania", "games", "fusion",
                                    "logic_database", "*.json")):
        d = json.load(open(f))
        for an, a in d.get("areas", {}).items():
            for nn, n in a["nodes"].items():
                ex = n.get("extra", {})
                if n.get("node_type") == "pickup" and "room" in ex:
                    out["%s - %s" % (an, nn)] = {"area": ex["area"], "room": ex["room"]}
    return out


def image():
    import build_combined
    spec = json.load(open(os.path.join(projconfig.BUILD, "leadseed", "seedspec.json")))
    d = os.path.join(OUT, "image")
    if not os.path.exists(os.path.join(d, "combined.gba")):
        build_combined.rando_build(d, seedspec=spec, test_hooks="hero-probe")
    with open(os.path.join(d, "combined.json")) as f:
        info = json.load(f)
    return os.path.join(d, "combined.gba"), info, spec


def main():
    heroes = [a for a in sys.argv[1:] if a in ("samus", "soma")] or ["samus"]
    rooms = [tuple(int(v) for v in a.split("/")) for a in sys.argv[1:] if "/" in a] or ROOMS
    img, info, spec = image()
    rom = open(img, "rb").read()
    spots = {}
    rdv = rdv_rooms()
    for loc in spec["locations"]:
        ref = loc["ref"]
        if ref.get("engine") == "fusion":
            if "area" not in ref:
                ref = dict(ref, **rdv[loc["label"]])
            spots.setdefault((ref["area"], ref["room"]), []).append((loc["label"], ref, loc["item"]["name"],
                                                                     loc["item"]["kind"]))
    res = {}
    for hero in heroes:
        s = D.Session(img, info, OUT, "tmp-" + hero)
        t = s.t
        try:
            s.p.new(soma=(hero == "soma"))
            if hero == "soma":
                aria_in_play(t)
                arr = next(a for a in info["arrivals"]["fusion"]["arrivals"] if a["name"] == "s4-s5-tube-s4")
                s.p.exit_to(int(arr["id"], 16))
            s.p.fusion_lit()
            for area, room in rooms:
                for n, (label, ref, name, kind) in enumerate(spots.get((area, room), [])):
                    key = "%s %d/%d %s" % (hero, area, room, label)
                    r = res[key] = {"item": name, "kind": kind,
                                    "loaded": Q.load_room_from(t, area, K.door_into(rom, area, room))}
                    if "block_x" in ref:
                        t.write(Q.F_X, 16, ref["block_x"] * 64 + int(os.environ.get("DX", "-128")))
                        t.write(Q.F_Y, 16, ref["block_y"] * 64 + 63)
                        fx, fy = ref["block_x"], ref["block_y"]
                        if os.environ.get("CAMBLOCK"):
                            fx, fy = (int(v) for v in os.environ["CAMBLOCK"].split(","))
                        cx = max(0, fx * 64 + 32 - 120 * 4)
                        cy = max(0, fy * 64 + 32 - 80 * 4)
                        for a, v in ((0x03000124, cx), (0x03000126, cx), (0x03000128, cy), (CAM, cx), (CAM + 2, cy)):
                            t.write(a, 16, v)
                    t.run(int(os.environ.get("FRAMES", "150")))
                    tm = t.read(TILEMAP, 32)
                    alt = [t.read(tm + 8 * (0x53 + k), 16) for k in range(3)]
                    row = alt[0] >> 12
                    r.update({"tanks": [list(t.mem(ROOM_TANKS + 4 * k, 4)) for k in range(3)],
                              "px": list(t.mem(PX, 0x10)), "cn": list(t.mem(CN, 0x10)),
                              "alt_meta": ["%04X" % a for a in alt], "alt_row": row,
                              "pal_row": ["%04X" % t.read(PALRAM + 32 * row + 2 * i, 16) for i in range(16)],
                              "pal2_row": ["%04X" % t.read(BG_PAL2 + 32 * row + 2 * i, 16) for i in range(16)],
                              "live": live(t)})
                    shot = os.path.join(OUT, "%s-%d-%02d-%d.png" % (hero, area, room, n))
                    t.shot(shot)
                    cam = (t.read(CAM, 16), t.read(CAM + 2, 16))
                    r["camera"] = cam
                    if "block_x" in ref:
                        data, stride = t.read(0x03000084 + 8, 32), t.read(0x03000084 + 0xC, 16)
                        r["bg1"] = "%04X" % t.read(data + 2 * (ref["block_y"] * stride + ref["block_x"]), 16)
                    r["hero_block"] = (t.read(Q.F_X, 16) / 64, t.read(Q.F_Y, 16) / 64)
                    if "block_x" in ref:
                        sx, sy = ref["block_x"] * 16 - cam[0] // 4, ref["block_y"] * 16 - cam[1] // 4
                        r["screen"] = (sx, sy)
                        x0, y0 = max(0, sx - 24), max(0, sy - 32)
                        x1, y1 = min(240, sx + 40), min(160, sy + 24)
                        if x1 > x0 and y1 > y0:
                            zoom(shot, shot[:-4] + "-zoom.png", x0, y0, x1, y1)
                    zoom(shot, shot[:-4] + "-big.png", 0, 0, 240, 160, 3)
        finally:
            s.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    for k, v in res.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
