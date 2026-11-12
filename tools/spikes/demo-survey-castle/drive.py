#!/usr/bin/env python3
"""Walk a hero through real castle rooms with key presses (docs/design/m4-survey-castle.md). One tracer session.

    python3 tools/spikes/demo-survey-castle/drive.py RUN --hero soma|samus --base mars-demo|vanilla \
        --arrival aria:bound-00-29-left [--kit mars] STEP [STEP ...]

Builds (or reuses) a cold-boot image with the hero units under build/demo-survey-castle/images/, all doors vanilla
(a links file with no links), powers on with a blank chip into the arrival as that hero, then plays the steps.
Outputs: build/demo-survey-castle/RUN/log.json and a screenshot per room entered and per step asked for.

STEP is one of
    KEYS:N          hold KEYS (A+RIGHT, none, ...) for N frames
    KEYS:N!         the same, but stop when the room changes (then keys are released and 50 frames run)
    KEYS~TAP:N[!]   hold KEYS and tap TAP over and over (held 18 frames, released 6): RIGHT~A jumps along
    KEYS~TAP/H/R:N  the same with the tap held H frames and released R frames
    shot            a screenshot now (also taken at every room change)
    save            UP at a statue, then A at each prompt (tools/emu_checks/save_survival.py's sequence)
    x=N             walk LEFT or RIGHT until the hero's room x is within 2 px of N (at most 400 frames)
    kit             Samus only: write the mars-demo seed's status bytes (beams 31, weapons 63, suit/misc 127) and
                    299 energy, 50 missiles, 10 power bombs into her gEquipment (her swap buffer)
    hp=N            write the hero's energy (Samus) or HP (Soma)
`--kit mars` runs `kit` once she is in play. A cold-boot Samus arrives with Fusion's new-game kit whatever the base
(the seed's items become hers on the station), so the kit a mars-demo Samus carries is put in place by hand here.
Emulator only (mGBA 0.10.5, HLE BIOS, through tools/sram_trace.py), at most 58 s of wall time.
"""
import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "demo-survey-castle")
A_GS, A_LOCK, A_MENU, A_SECTOR, A_ROOMB = 0x02000010, 0x0200001B, 0x02000064, 0x0200009E, 0x0200009F
P0, A_CAM_X, A_CAM_Y, A_HP, A_MP = 0x020004E4, 0x0200A09A, 0x0200A09E, 0x0201327A, 0x0201327C
EQ = 0x02035800 + 0x1310            # Samus's gEquipment in her swap buffer (tools/emu_checks/samus_in_aria.py)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


class Drive:
    def __init__(self, t, out, hero):
        self.t, self.out, self.hero, self.log, self.n = t, out, hero, [], 0
        self.t0 = t.frame()

    def room(self):
        v = self.t.read(A_SECTOR, 16)
        return "%02d-%02d" % (v & 0xFF, v >> 8)

    def state(self):
        t = self.t
        st = {"frame": t.frame() - self.t0, "room": self.room(),
              "x": s16(t.read(P0 + 0x42, 16)) + t.read(A_CAM_X, 16), "y": s16(t.read(P0 + 0x46, 16)) + t.read(A_CAM_Y, 16),
              "sx": s16(t.read(P0 + 0x42, 16)), "sy": s16(t.read(P0 + 0x46, 16)),
              "gs": t.read(A_GS, 8), "menu": t.read(A_MENU, 8), "lock": t.read(A_LOCK, 8), "hp": t.read(A_HP, 16)}
        if self.hero == "samus":
            st["energy"] = t.read(EQ, 16)
        return st

    def shot(self, tag):
        self.n += 1
        name = "%02d-%s-%s.png" % (self.n, self.room(), tag)
        self.t.shot(os.path.join(self.out, name))
        return name

    def note(self, step, extra=None):
        st = self.state()
        st["step"] = step
        if extra:
            st.update(extra)
        self.log.append(st)
        print(json.dumps(st))

    def hold(self, keys, n, tap=None, th=18, tr=6, stop=False):
        t, r0, done = self.t, self.room(), 0
        changed = False
        while done < n:
            if tap:
                for k, m in ((keys + "+" + tap if keys != "none" else tap, th), (keys, tr)):
                    t.keys(k)
                    m = min(m, n - done)
                    if m <= 0:
                        break
                    if stop:
                        met, _ = t.until(m, A_SECTOR, 16, "!=", self._rv(r0))
                        done += m
                        if met:
                            changed = True
                            break
                    else:
                        t.run(m)
                        done += m
                if changed:
                    break
            else:
                t.keys(keys)
                if stop:
                    met, fr = t.until(n, A_SECTOR, 16, "!=", self._rv(r0))
                    changed = met
                else:
                    t.run(n)
                done = n
        if changed:
            t.keys("none")
            t.run(50)
            return True
        return False

    @staticmethod
    def _rv(name):
        s, r = name.split("-")
        return int(s) | (int(r) << 8)

    def step(self, s):
        t = self.t
        if s == "shot":
            self.note(s, {"shot": self.shot("shot")})
        elif s == "kit":
            for off, bits, v in ((0, 16, 299), (2, 16, 299), (4, 16, 50), (6, 16, 50), (8, 8, 10), (9, 8, 10),
                                 (0xA, 8, 31), (0xB, 8, 63), (0xC, 8, 127)):
                t.write(EQ + off, bits, v)
            t.run(2)
            self.note(s, {"status": [t.read(EQ + 0xA + i, 8) for i in range(3)]})
        elif s.startswith("x="):
            want, f0 = int(s[2:]), t.frame()
            for _ in range(400):
                x = s16(t.read(P0 + 0x42, 16)) + t.read(A_CAM_X, 16)
                if abs(x - want) <= 2:
                    break
                t.keys("RIGHT" if x < want else "LEFT")
                t.run(1)
            t.keys("none")
            t.run(20)
            self.note(s, {"frames": t.frame() - f0})
        elif s.startswith("hp="):
            v = int(s[3:])
            t.write(EQ if self.hero == "samus" else A_HP, 16, v)
            self.note(s)
        elif s == "save":
            f0 = t.frame()
            t.keys("none")
            t.run(10)
            t.press("UP", 4, 20)
            locks = []
            for _ in range(12):
                t.run(30)
                locks.append(t.read(A_LOCK, 8))
                if locks[-1] != 0:
                    t.press("A", 4, 20)
            self.note(s, {"shot": self.shot("save"), "locks": locks, "frames": t.frame() - f0,
                          "chip_nonzero": sum(1 for b in t.sram() if b)})
        else:
            spec, n = s.rsplit(":", 1)
            stop = n.endswith("!")
            n = int(n.rstrip("!"))
            tap, th, tr = None, 18, 6
            if "~" in spec:
                spec, tp = spec.split("~")
                parts = tp.split("/")
                tap = parts[0]
                if len(parts) == 3:
                    th, tr = int(parts[1]), int(parts[2])
            r0 = self.room()
            ch = self.hold(spec, n, tap, th, tr, stop)
            extra = {"from": r0, "changed": ch or self.room() != r0}
            if self.room() != r0:
                extra["shot"] = self.shot("in")
            self.note(s, extra)


def image(base, hero, arrival):
    d = os.path.join(OUT, "images", "%s-%s-%s" % (base, hero, arrival.replace(":", "-")))
    links = os.path.join(OUT, "no-links.json")
    os.makedirs(OUT, exist_ok=True)
    if not os.path.isfile(links):
        with open(links, "w", encoding="utf-8") as f:
            json.dump({"comment": "generated by tools/spikes/demo-survey-castle/drive.py: no links", "links": []}, f)
    img = os.path.join(d, "combined.gba")
    if not os.path.isfile(img):
        build_combined.build(units="all", out_dir=d, cold_boot_arrival=arrival, cold_boot_hero=hero, hero_units=True,
                             fusion_base=None if base == "vanilla" else base, links=links)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--hero", default="soma")
    ap.add_argument("--base", default="mars-demo")
    ap.add_argument("--arrival", required=True)
    ap.add_argument("--kit", default="")
    ap.add_argument("steps", nargs="*")
    a = ap.parse_intermixed_args()
    out = os.path.join(OUT, a.run)
    os.makedirs(out, exist_ok=True)
    img = image(a.base, a.hero, a.arrival)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
    w0 = time.time()
    d = None
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        ok = False
        for _ in range(120):
            t.run(10)
            if t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0 and t.read(P0) != 0:
                ok = True
                break
        t.run(30)
        d = Drive(t, out, a.hero)
        d.note("arrived", {"in_play": ok, "shot": d.shot("arrived"), "updater": "0x%08X" % t.read(P0)})
        if a.kit == "mars":
            d.step("kit")
        for s in a.steps:
            try:
                d.step(s)
            except RuntimeError as e:
                d.log.append({"step": s, "error": str(e)})
                print("ERROR", s, e)
                break
        try:
            d.note("end", {"shot": d.shot("end")})
        except RuntimeError:
            pass
    finally:
        t.close()
        if d:
            with open(os.path.join(out, "log.json"), "w") as f:
                json.dump({"run": a.run, "hero": a.hero, "base": a.base, "arrival": a.arrival, "kit": a.kit,
                           "steps": a.steps, "wall_seconds": round(time.time() - w0, 1), "log": d.log}, f, indent=1)


if __name__ == "__main__":
    main()
