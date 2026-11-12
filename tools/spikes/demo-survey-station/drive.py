#!/usr/bin/env python3
"""Station survey, the emulator half (docs/design/m4-survey-station.md): cold-boot one hero into one Fusion arrival on
a hero-units image and play a scripted key sequence through the tracer, logging every room and taking a screenshot in
each. Evidence only, not a check.

    python3 tools/spikes/demo-survey-station/drive.py RUN BASE HERO ARRIVAL 'SEQ' [LINKS]

    RUN      a name: outputs go to build/demo-survey-station/<RUN>/ (walk.json, PNGs)
    BASE     vanilla | mars | mars-demo
    HERO     samus | soma
    ARRIVAL  a name of crossings/fusion.json, e.g. md-s1-elev-s1
    SEQ      JSON list of steps [KEYS, FRAMES] or [KEYS, FRAMES, "shot-name"]. KEYS as the tracer takes them
             ("RIGHT+A", "none"). A trailing "~" on KEYS adds B (shot or swing) for 3 frames of every 12: it opens
             hatches on the way. A step ["@", ADDR, BITS, VALUE] pokes RAM (said in the log: a poke is not play).
             A step ["?", KEYS, FIELD, OP, VALUE, MAX] holds KEYS until the RAM field (room, x, y, pose, ...)
             compares true while the game is in play, or MAX frames.
    LINKS    optional links file (default: the build's own, crossings/links.json)

A session ends by itself at the tracer's 60 s wall-clock limit. Samples every 10 frames; a screenshot 30 frames after
each room change and at the end of each named step.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
import sram_trace as T  # noqa: E402

RAM = {"mode": (0x03000BDE, 16), "sub1": (0x03000BE0, 16), "area": (0x0300002C, 8), "room": (0x0300002D, 8),
       "door": (0x0300002E, 8), "x": (0x0300125A, 16), "y": (0x0300125C, 16), "pose": (0x03001245, 8),
       "event": (0x03000B87, 8), "security": (0x0300001C, 8), "energy": (0x03001310, 16),
       "soma_on": (0x03006000, 8), "soma_hp": (0x03006030, 16), "aria_gs": (0x02000010, 8),
       "aria_room": (0x02000088, 16)}


def sample(t):
    return {k: t.read(a, b) for k, (a, b) in RAM.items()}


def main(argv):
    run, base, hero, arrival, seq = argv[0], argv[1], argv[2], argv[3], json.loads(argv[4])
    links = argv[5] if len(argv) > 5 else None
    out = os.path.join(ROOT, "build", "demo-survey-station", run)
    os.makedirs(out, exist_ok=True)
    C.set_out(os.path.join(ROOT, "build", "demo-survey-station"))
    opts = dict(units="all", hero_units=True, cold_boot_arrival="fusion:" + arrival, cold_boot_hero=hero)
    opts.update(C.base_opts(base))
    tag = "img-" + run                      # one image folder per run: two runs may build at the same time
    if links:
        opts["links"] = links
    img, info = C.build_variant(tag, **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=58)
    log, rooms, f, pending, last = [], [], 0, None, None
    try:
        for i, st in enumerate(seq):
            if st[0] == "@":
                t.write(int(str(st[1]), 0), int(st[2]), int(st[3]))
                log.append({"step": i, "poke": st[1:]})
                continue
            if st[0] == "?":
                # ["?", KEYS, FIELD, OP, VALUE, MAX]: hold KEYS until the sampled FIELD compares true (or MAX frames)
                keys, field, op, val, mx = st[1], st[2], st[3], int(st[4]), int(st[5])
                fire = keys.endswith("~")
                keys = keys.rstrip("~") or "none"
                ops = {"==": lambda a, b: a == b, "!=": lambda a, b: a != b, ">=": lambda a, b: a >= b,
                       "<=": lambda a, b: a <= b}
                n, met = 0, False
                while n < mx and not met:
                    k = keys
                    if fire and (n // 3) % 4 == 0:
                        k = "B" if keys == "none" else keys + "+B"
                    t.keys(k)
                    t.run(1)
                    n += 1
                    f += 1
                    a, b = RAM[field]
                    met = ops[op](t.read(a, b), val) and t.read(*RAM["sub1"]) == 2
                s = sample(t)
                here = (s["area"], s["room"])
                if here != last and not (s["aria_gs"] == 4 and s["mode"] != 1):
                    last = here
                    rooms.append({"frame": f, "at": list(here), "step": i})
                    t.shot(os.path.join(out, "room-%02d-%s-%s.png" % (len(rooms), last[0], last[1])))
                s.update({"step": i, "keys": "%s until %s %s %d" % (st[1], field, op, val), "frames": n, "frame": f,
                          "met": met})
                log.append(s)
                print({k: s[k] for k in ("step", "keys", "met", "frame", "area", "room", "x", "y", "pose", "mode",
                                         "sub1", "event", "security", "energy", "soma_hp")}, flush=True)
                continue
            keys, n = st[0], int(st[1])
            name = st[2] if len(st) > 2 else None
            fire = keys.endswith("~")
            keys = keys.rstrip("~") or "none"
            done = 0
            while done < n:
                m = min(10 if not fire else 3, n - done)
                k = keys
                if fire and (done // 3) % 4 == 0:
                    k = "B" if keys == "none" else keys + "+B"
                t.keys(k)
                t.run(m)
                done += m
                f += m
                if done % 10 and done < n:
                    continue
                s = sample(t)
                here = ("aria", s["aria_room"]) if s["aria_gs"] == 4 and s["mode"] != 1 else (s["area"], s["room"])
                if here != last:
                    last = here
                    rooms.append({"frame": f, "at": list(here), "step": i})
                    pending = f + 30
                if pending is not None and f >= pending:
                    t.shot(os.path.join(out, "room-%02d-%s-%s.png" % (len(rooms), last[0], last[1])))
                    pending = None
            s = sample(t)
            s.update({"step": i, "keys": st[0], "frames": n, "frame": f})
            log.append(s)
            print({k: s[k] for k in ("step", "keys", "frame", "area", "room", "x", "y", "pose", "mode", "sub1",
                                     "event", "security", "energy", "soma_hp")}, flush=True)
            if name:
                t.shot(os.path.join(out, "%s.png" % name))
        t.keys("none")
        t.shot(os.path.join(out, "final.png"))
    except RuntimeError as e:
        print("stopped:", e)
        log.append({"stopped": str(e), "frame": f})
    finally:
        t.close()
    with open(os.path.join(out, "walk.json"), "w") as fh:
        json.dump({"base": base, "hero": hero, "arrival": arrival, "links": links, "seq": seq, "rooms": rooms,
                   "log": log, "image_sha1": info.get("sha1")}, fh, indent=1)
    print("rooms", [(r["at"], r["frame"]) for r in rooms])


if __name__ == "__main__":
    main(sys.argv[1:])
