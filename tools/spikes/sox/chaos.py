#!/usr/bin/env python3
"""Lane SX, round R2 (docs/design/m14-sox.md 2): Chaos's first phase in Aria, watched with Soma as the hero, to find
how Aria shows his souls being taken (the lead, 2026-11-21: "using the same animation that Chaos Phase 1 uses to steal
all his souls").

    python3 tools/spikes/sox/chaos.py TAG [FRAMES] [EVERY]

The demo's image (hero units, the front end), New as SOMA (the demo's Soma start: every soul), his red, blue and
yellow souls set, Aria's room request into 11-20 at (120, 120), then FRAMES frames (default 1500) with A tapped for the
first 300 (Chaos's scene, as samus-chaos-statues-mars-demo taps it). Every frame: each entity slot's update pointer
(slots 0x00-0xCF, translated to vanilla Aria addresses), his equipped souls (0x02013268-0x0201326D), his MP, his
state (slot 0 +0x0A/+0x0B), the music; every EVERY frames (default 6) a screenshot and the OAM and OBJ palette.
Writes build/sox/chaos-<TAG>/log.jsonl (a line per frame, slots only when they change) and PNGs.
Emulator only (mGBA through tools/sram_trace.py).
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_late as SL  # noqa: E402
from emu_checks.crossing_progress import aria_room_request  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402

P0, SLOT, NSLOT = 0x020004E4, 0x84, 0xD0
EQUIP = 0x02013268                      # weapon, red, blue, yellow, armour, accessory
MP = 0x0201327E


def main():
    tag = sys.argv[1]
    frames = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
    every = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    out = os.path.join(projconfig.BUILD, "sox", "chaos-" + tag)
    os.makedirs(out, exist_ok=True)
    logp = os.path.join(out, "log.jsonl")
    if os.path.exists(logp):
        os.remove(logp)
    C._STATE["out"] = out
    img = SL.image("sox-chaos", "vanilla", "", {})
    L = layout.load()
    P = []
    t, p = SL.castle(img, out, "S", P, hero=1)
    seen = {}
    try:
        t.write(EQUIP + 1, 8, int(os.environ.get("RED", "1")))
        t.write(EQUIP + 2, 8, int(os.environ.get("BLUE", "1")))
        t.write(EQUIP + 3, 8, int(os.environ.get("YELLOW", "1")))
        aria_room_request(t, 11, 20, 120, 120)
        p.run(40)
        last = None
        f = open(logp, "a")
        for i in range(frames):
            if i < 300:
                t.keys("A" if i % 8 < 2 else "none")
            else:
                t.keys("none")
            if i % 40 == 0:
                t.write(0x0201327A, 16, 300)
            p.run(1)
            tab = t.mem(P0, SLOT * NSLOT)
            slots = {}
            for s in range(NSLOT):
                u = struct.unpack_from("<I", tab, s * SLOT)[0]
                if u:
                    g, v = L.from_combined(u & ~1)
                    name = "%s:%08X" % (g or "new", v)
                    slots[s] = name
                    if name not in seen:
                        seen[name] = [i, s]
            eq = list(t.mem(EQUIP, 6))
            rec = {"f": i, "eq": eq, "mp": t.read(MP, 16), "st": [tab[0x0A], tab[0x0B]],
                   "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]}
            if slots != last:
                rec["slots"] = {"%02X" % k: v for k, v in slots.items()}
                last = slots
            if i % every == 0:
                t.shot(os.path.join(out, "f%04d.png" % i))
                oam = t.mem(0x07000000, 1024)
                ents = []
                for k in range(128):
                    a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * k)
                    if (a0 & 0x300) == 0x200:
                        continue
                    ents.append([k, a0 & 0xFF, a1 & 0x1FF, a2 & 0x3FF, a2 >> 12, a0 >> 14, a1 >> 14])
                rec["oam"] = ents
            f.write(json.dumps(rec) + "\n")
        f.close()
    finally:
        t.close()
    with open(os.path.join(out, "seen.json"), "w") as g:
        json.dump(seen, g, indent=1)
    print(json.dumps({"problems": P, "seen": seen}, indent=1))


if __name__ == "__main__":
    main()
