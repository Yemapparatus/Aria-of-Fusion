#!/usr/bin/env python3
"""samus-weapons spike: each of Samus's weapons fired on the station and then in the castle, in one image.

Default image: the MARS demo as it was before this work (--image PATH, or AOF_BASELINE_DIR/aria-of-fusion-demo-mars.gba;
"--image built" builds today's tree as `make demo-mars` does). One tracer session: New as Samus (the station's tube
room), the probes below, LEFT through the tube (a crossing into castle room 03-23), the same probes. For each probe:
her projectile table (Fusion gProjectileData, 16 x 0x20 at 0x03000960: on the station in IWRAM, in the castle in her
swap buffer), missile and power bomb counts, her pose and the highlighted weapon, frame by frame, and a screenshot
at the frame named. Output: build/samus-weapons/<tag>/ (JSON and PNG). Nothing is judged here.

  python3 tools/spikes/samus-weapons/repro.py --tag baseline
  python3 tools/spikes/samus-weapons/repro.py --image built --tag repaired
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import frontend_common as F  # noqa: E402
import sram_trace as T  # noqa: E402

SB = 0x02035800
P0 = 0x020004E4


def baseline_image():
    """The MARS demo as it was before this work: AOF_BASELINE_DIR, else build/stage4-baseline of this copy or of
    the repository this working copy was cut from (two folders up)."""
    name = "aria-of-fusion-demo-mars.gba"
    for d in (os.environ.get("AOF_BASELINE_DIR"), os.path.join(ROOT, "build", "stage4-baseline"),
              os.path.join(ROOT, "..", "..", "stage4-baseline")):
        if d and os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    raise SystemExit("baseline image not found: set AOF_BASELINE_DIR")


class World:
    """Her Fusion RAM: on the station at its own address, in the castle inside the swap buffer."""

    def __init__(self, t, castle):
        self.t, self.castle = t, castle

    def a(self, addr):
        return SB + (addr - 0x03000000) if self.castle else addr

    def r(self, addr, bits=8):
        return self.t.read(self.a(addr), bits)

    def projectiles(self):
        d = self.t.mem(self.a(0x03000960), 16 * 0x20)
        out = []
        for i in range(16):
            p = d[i * 0x20:(i + 1) * 0x20]
            if p[0] & 1:
                out.append({"slot": i, "status": p[0], "y": p[8] | p[9] << 8, "x": p[10] | p[11] << 8, "type": p[15],
                            "dir": p[16], "stage": p[18], "timer": p[0x1E]})
        return out

    def state(self):
        t = self.t
        return {"frame": t.frame(), "pose": self.r(0x03001245), "hl": self.r(0x0300124C),
                "new": self.r(0x0300124D), "charge": self.r(0x03001250), "x": self.r(0x0300125A, 16),
                "y": self.r(0x0300125C, 16), "yv": self.r(0x03001260, 16), "energy": self.r(0x03001310, 16),
                "missiles": self.r(0x03001314, 16), "pb": self.r(0x03001318), "proj": self.projectiles(),
                "pbomb": self.t.mem(self.a(0x03000110), 0x14).hex()}

    def watch(self, n, keys=None, every=1):
        rows = []
        if keys is not None:
            self.t.keys(keys)
        for _ in range(n // every):
            self.t.run(every)
            rows.append(self.state())
        return rows


def equipment(w):
    return {"equip": w.t.mem(w.a(0x03001310), 0x10).hex(), "buttons": w.t.mem(w.a(0x03001450), 8).hex(),
            "permanent": w.t.mem(w.a(0x0300003B), 3).hex()}


def summary(rows):
    """What a probe saw: the projectile types alive, first frame of each, the count changes, the poses."""
    types, first = {}, {}
    f0 = rows[0]["frame"] - 1 if rows else 0
    for r in rows:
        for p in r["proj"]:
            types.setdefault(p["type"], []).append((r["frame"] - f0, p["x"], p["y"], p["stage"], p["status"]))
            first.setdefault(p["type"], r["frame"] - f0)
    return {"first_frame_of_type": first, "poses": sorted({r["pose"] for r in rows}),
            "missiles": [rows[0]["missiles"], rows[-1]["missiles"]], "pb": [rows[0]["pb"], rows[-1]["pb"]],
            "hl": sorted({r["hl"] for r in rows}), "energy": [rows[0]["energy"], rows[-1]["energy"]],
            "track": {k: v[:6] + v[-2:] for k, v in types.items()}}


def probes(w, out, tag, face):
    """face: the key that faces away from the room's exit ("RIGHT" on the station's tube room, "LEFT" in 03-23)."""
    t = w.t
    res = {"equipment": equipment(w)}
    t.keys(face)
    t.run(40)
    t.keys("none")
    t.run(20)
    t.shot(os.path.join(out, tag + "-stand.png"))
    # beam
    rows = w.watch(4, "B") + w.watch(26, "none")
    res["beam"] = summary(rows)
    t.keys("B")
    t.run(4)
    t.keys("none")
    t.run(4)
    t.shot(os.path.join(out, tag + "-beam.png"))
    t.run(40)
    # missile: R held, then B
    rows = w.watch(10, "R") + w.watch(4, "R+B") + w.watch(8, "R")
    t.shot(os.path.join(out, tag + "-missile.png"))
    rows += w.watch(40, "R")
    res["missile"] = summary(rows)
    t.keys("none")
    t.run(30)
    # charge beam: hold B 90 frames, release
    rows = w.watch(90, "B")
    t.shot(os.path.join(out, tag + "-charging.png"))
    rows += w.watch(6, "none")
    t.shot(os.path.join(out, tag + "-charged-shot.png"))
    rows += w.watch(30, "none")
    res["charge"] = summary(rows)
    t.run(20)
    # morph, bomb
    rows = w.watch(6, "DOWN") + w.watch(6, "none") + w.watch(6, "DOWN") + w.watch(20, "none")
    res["morph"] = summary(rows)
    rows = w.watch(4, "B") + w.watch(30, "none")
    t.shot(os.path.join(out, tag + "-bomb-laid.png"))
    rows += w.watch(50, "none")
    t.shot(os.path.join(out, tag + "-bomb-explode.png"))
    rows += w.watch(40, "none")
    res["bomb"] = summary(rows)
    res["bomb"]["y_min"] = min(r["y"] for r in rows)
    res["bomb"]["y_start"] = rows[0]["y"]
    # power bomb: R held + B
    rows = w.watch(10, "R") + w.watch(4, "R+B") + w.watch(40, "R")
    t.shot(os.path.join(out, tag + "-pb-laid.png"))
    rows += w.watch(110, "none")
    t.shot(os.path.join(out, tag + "-pb-blast-1.png"))
    rows += w.watch(30, "none")
    t.shot(os.path.join(out, tag + "-pb-blast-2.png"))
    rows += w.watch(60, "none")
    res["power_bomb"] = summary(rows)
    res["power_bomb"]["pbomb_states"] = sorted({r["pbomb"] for r in rows})[:12]
    # unmorph, screw attack: run + jump
    w.watch(6, "UP")
    w.watch(10, "none")
    w.watch(6, "UP")
    w.watch(20, "none")
    rows = w.watch(20, face) + w.watch(12, face + "+A")
    t.shot(os.path.join(out, tag + "-screw.png"))
    rows += w.watch(8, face + "+A")
    t.shot(os.path.join(out, tag + "-screw-2.png"))
    rows += w.watch(60, "none")
    res["screw"] = summary(rows)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=None)
    ap.add_argument("--tag", default="baseline")
    a = ap.parse_args()
    out = os.path.join(ROOT, "build", "samus-weapons", a.tag)
    os.makedirs(out, exist_ok=True)
    if a.image == "built":
        C.set_out(out)
        img, _info = C.build_variant("demo-mars", units="all", front_end=True, hero_screen=True, hero_units=True,
                                     links="crossings/links-demo.json", **C.base_opts("mars-demo"))
    else:
        img = a.image or baseline_image()
    S = C.savelayout.load()
    t = T.Tracer(img, os.path.join(out, "tmp"))
    res = {"image": os.path.basename(img)}
    try:
        t.sram_load(bytes([0xFF]) * S.chip_size)
        t.cmd("reset")
        F.wait_screen(t)
        for k in ("A", "A", "UP", "A"):
            F.key(t, k)
        t.until(900, 0x03000BDE, 16, "==", 1)          # Fusion in game
        t.run(200)
        res["station"] = probes(World(t, False), out, "station", "RIGHT")
        with open(os.path.join(out, "result.json"), "w") as fh:
            json.dump(res, fh, indent=1)
        # walk left into the tube: the crossing
        t.keys("LEFT")
        met = False
        for _ in range(400):
            t.run(2)
            if t.read(0x0203F7F0) == 0x56495331 and t.read(0x02000064, 8) == 1 and t.read(0x0203F5C4, 8) == 1:
                met = True
                break
        t.keys("none")
        res["crossed"] = met
        t.run(40)
        res["castle"] = probes(World(t, True), out, "castle", "LEFT")
    finally:
        with open(os.path.join(out, "result.json"), "w") as fh:
            json.dump(res, fh, indent=1)
        t.close()
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
