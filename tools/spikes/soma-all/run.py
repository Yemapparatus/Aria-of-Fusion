#!/usr/bin/env python3
"""soma-all spike (copy of the SP-07 driver): drive the soma-all test unit in mGBA (tools/sram_trace.py tracer) and log what Soma does.

    python3 tools/spikes/soma-all/run.py build      # image under build/soma-all/img (test unit soma-all)
    python3 tools/spikes/soma-all/run.py SCRIPT     # one session (< 60 s); SCRIPT is one of SCRIPTS below

Writes build/soma-all/<script>.json (per-frame rows) and screenshots. Positions are Samus's sub-pixels (4 per px).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", os.environ.get("SOMA_OUT", "soma-fix"))   # output folder under build/
ARRIVAL = os.environ.get("SOMA_ARRIVAL", "md-docking-hall")   # a crossings/fusion.json arrival name
BASE = os.environ.get("SOMA_BASE", "vanilla")                 # Fusion base: vanilla, mars, mars-demo
MUTATE = os.environ.get("SA_MUTATE", "")                      # deliberate breakage (soma_all_gfx.c, soma.c)
TAG = (ARRIVAL if BASE == "vanilla" else BASE + "-" + ARRIVAL) + ("-mut" + MUTATE if MUTATE else "")
IMG = os.path.join(OUT, "img-" + TAG, "combined.gba")
F_MODE, F_AREA, F_ROOM = 0x03000BDE, 0x0300002C, 0x0300002D
SD = 0x03001244            # gSamusData
X, Y, POSE, INV, DIR = SD + 0x16, SD + 0x18, SD + 1, SD + 5, SD + 0x12
ENERGY = 0x03001310        # gEquipment.currentEnergy
FLAG = 0x03006000          # soma-all switch and state (soma.c struct SomaState)
WATCH = [(0x03006030, 16), (0x03006032, 16), (0x03006041, 8), (0x03006043, 8), (0x03006073, 8), (0x03006070, 8),
         (FLAG + 0x20, 8), (0x03006060, 8), (X, 16), (Y, 16), (POSE, 8), (INV, 8), (ENERGY, 16), (F_ROOM, 8), (F_MODE, 16),
         (FLAG + 2, 8), (FLAG + 0x19, 8), (FLAG + 0x1B, 8), (FLAG + 0x18, 8), (SD + 0x26, 16),
         (FLAG + 0x23, 8), (FLAG + 0x26, 8), (FLAG + 0x27, 8), (FLAG + 0x28, 8),
         (SD + 0x14, 16), (F_AREA, 8), (SD + 0x10, 16), (FLAG + 0x29, 8), (SD + 0x1C, 16), (0x03000BE0, 8)]
NAMES = ["hp", "mp", "cls", "wt", "frame", "anim", "hatchesS", "souls", "x", "y", "pose", "inv", "energy", "room", "mode", "grounded", "hurts", "hits", "lastreq", "ddtop",
         "move", "ride", "rides", "ceil", "ecd", "area", "dir", "ridepose", "yvel", "submode"]


def build(arrival=ARRIVAL):
    tag = (arrival if BASE == "vanilla" else BASE + "-" + arrival) + ("-mut" + MUTATE if MUTATE else "")
    subprocess.check_call([sys.executable, os.path.join(ROOT, "tools", "build_combined.py"), "--out-dir",
                           os.path.join(OUT, "img-" + tag), "--test-hooks", "soma-all", "--fusion-base", BASE,
                           *(["--define", "SA_MUTATE=" + MUTATE] if MUTATE else []),
                           "--cold-boot-arrival", "fusion:" + arrival], stdout=subprocess.DEVNULL)


def weapon_index(cls):
    """First Aria weapon index of a class, read from the built image's copy of Aria's weapon table (vanilla
    0x08505D3C; record +8 = class)."""
    out = subprocess.check_output([sys.executable, os.path.join(ROOT, "tools", "layout.py"), "aria", "0x08505D3C"])
    off = int(out.split()[-1], 16) - 0x08000000
    with open(IMG, "rb") as f:
        f.seek(off)
        tab = f.read(59 * 28)
    return next(i for i in range(59) if tab[i * 28 + 8] == cls)


def run_keys(t, plan, log):
    """plan: list of (keys, frames)."""
    for keys, n in plan:
        if keys.startswith("tps "):         # test teleport onto sprite slot N, offset dx sub-pixels
            _, slot, dx = keys.split()
            b = 0x03000140 + int(slot) * 0x38
            t.write(X, 16, t.read(b + 4, 16) + int(dx))
            t.write(Y, 16, t.read(b + 2, 16) - 1)
            keys = "none"
        if keys.startswith("spr "):         # test: move sprite slot N to the hero's position + dx (sprite comes to him)
            _, slot, dx = keys.split()
            b = 0x03000140 + int(slot) * 0x38
            t.write(b + 4, 16, t.read(X, 16) + int(dx))
            t.write(b + 2, 16, t.read(Y, 16) + 1)
            keys = "none"
        if keys.startswith("hp "):          # test: set sprite slot N's health
            _, slot, v = keys.split()
            t.write(0x03000140 + int(slot) * 0x38 + 0x14, 16, int(v))
            keys = "none"
        if keys.startswith("w "):           # test: select Aria weapon index N (soma-all WeapState +0)
            t.write(0x03006040, 8, int(keys.split()[1]))
            keys = "none"
        if keys == "hp1":                   # test: Soma's HP to 1 (soma-all SomaState +0x30)
            t.write(0x03006030, 16, 1)
            keys = "none"
        if keys.startswith("dir "):         # face a direction without moving: one frame of the key while crouched
            keys = "none"
        if keys.startswith("tp "):          # test teleport: write Samus's position (Soma re-seeds from it)
            _, x, y = keys.split()
            t.write(X, 16, int(x))
            t.write(Y, 16, int(y))
            keys = "none"
        t.keys(keys)
        rows, _ = t.frames(n, WATCH)
        for r in rows:
            log.append(dict(zip(NAMES, r["v"]), f=r["frame"], k=keys))


def summary(log, frm=0, to=None):
    seg = log[frm:to]
    xs = [r["x"] for r in seg]
    ys = [r["y"] for r in seg]
    return {"frames": len(seg), "x": [xs[0], xs[-1], min(xs), max(xs)], "y": [ys[0], ys[-1], min(ys), max(ys)],
            "rooms": sorted(set(r["room"] for r in seg)), "energy": [seg[0]["energy"], seg[-1]["energy"]],
            "hurts": seg[-1]["hurts"], "hits": seg[-1]["hits"]}


def census(t):
    """Live sprites: slot, id, pose, y, x, health, hitbox (top, bottom, left, right), properties."""
    import struct
    m = t.mem(0x03000140, 24 * 0x38)
    out = []
    for i in range(24):
        b = m[i * 0x38:(i + 1) * 0x38]
        st, y, x = struct.unpack_from("<HHH", b, 0)
        if st & 1:
            out.append({"slot": i, "id": b[0x1D], "pose": b[0x24], "y": y, "x": x,
                        "hp": struct.unpack_from("<H", b, 0x14)[0], "box": struct.unpack_from("<hhhh", b, 0x0A),
                        "props": b[0x34]})
    return out


def session(name, plan, soma=True, shots=()):
    t = T.Tracer(IMG, os.path.join(OUT, "tmp"), timeout=58)
    log = []
    try:
        t.cmd("reset")
        if soma and os.environ.get("SOMA_EARLY"):   # flag on from the reset: the hero is Soma before the room loads
            t.write(FLAG, 8, 1)
        rows, met = t.frames(900, [(F_MODE, 16)], (F_MODE, 16, "==", 1))
        t.run(int(os.environ.get("SOMA_WAIT", "30")))   # let the door fade finish
        start = {"frame": t.frame(), "area": t.read(F_AREA, 8), "room": t.read(F_ROOM, 8),
                 "mode": t.read(F_MODE, 16), "x": t.read(X, 16), "y": t.read(Y, 16)}
        start["sprites"] = census(t)
        pre = t.mem(0x03006000, 0x80)   # the unit's state before the flag is set: must be untouched (all zero)
        start["state_nonzero_before_flag"] = [hex(0x03006000 + i) for i, b in enumerate(pre) if b]
        if soma:
            t.write(FLAG, 8, 1)
            t.write(FLAG + 0x22, 8, int(os.environ.get("SOMA_ABIL", "7")))
        for i, (keys, n) in enumerate(plan):
            run_keys(t, [(keys, n)], log)
            if i in shots:
                t.shot(os.path.join(OUT, "%s-%s-%d.png" % (name, TAG, i)))
        t.shot(os.path.join(OUT, "%s-%s-end.png" % (name, TAG)))
        end_sprites = census(t)
        end_sprites.append({"hatches": list(t.mem(0x03004DEC, 24))})
    finally:
        t.close()
    res = {"end_sprites": end_sprites, "start": start, "summary": summary(log), "log": log}
    tag = "-off" if not soma else ""
    with open(os.path.join(OUT, "%s-%s%s.json" % (name, TAG, tag)), "w") as f:
        json.dump(res, f)
    return res


SCRIPTS = {
    # Walk left (the Docking Hall entry faces left), stand, jump in place, walk right, jump while walking.
    "walk": [("none", 60), ("LEFT", 120), ("none", 30), ("A", 40), ("none", 30), ("RIGHT", 90), ("RIGHT+A", 40),
             ("RIGHT", 60), ("LEFT", 60), ("LEFT+A", 50), ("none", 20)],
    "wall": [("none", 40), ("LEFT", 400), ("LEFT+A", 3), ("LEFT", 60), ("LEFT+A", 3), ("LEFT", 60), ("none", 30)],
    "hatch": [("none", 40), ("LEFT", 400), ("none", 10), ("B", 4), ("none", 40), ("LEFT", 100), ("none", 6)],
    "hatchback": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 200), ("none", 6)],
    "hatchctl": [("none", 40), ("LEFT", 3), ("none", 10), ("none", 4), ("none", 60), ("LEFT", 200), ("none", 6)],
    "enemy": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 140), ("tp 300 575", 1),
              ("none", 30), ("RIGHT", 40), ("none", 100), ("B", 2), ("none", 30), ("B", 2), ("none", 30), ("B", 2),
              ("none", 30), ("B", 2), ("none", 30), ("B", 2), ("none", 30)],
    "enemy2": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 140), ("tps 1 0", 1),
               ("none", 120), ("tps 1 -60", 1), ("RIGHT", 2), ("B", 2), ("none", 20), ("tps 1 -60", 1), ("RIGHT", 2),
               ("B", 2), ("none", 20), ("tps 1 -60", 1), ("RIGHT", 2), ("B", 2), ("none", 20), ("tps 1 -60", 1),
               ("RIGHT", 2), ("B", 2), ("none", 40)],
    "enemy3": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10),
               ("spr 1 40", 1), ("none", 150), ("spr 1 -100", 1), ("LEFT", 2), ("B", 2), ("none", 20),
               ("spr 1 -100", 1), ("B", 2), ("none", 20), ("spr 1 -100", 1), ("B", 2), ("none", 40)],
    "melee": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10)]
             + [("spr 1 -100", 1), ("B", 2), ("none", 20)] * 3 + [("hp 1 2", 1), ("spr 1 -100", 1), ("B", 2),
                                                                 ("none", 60)],
    "ceiling": [("none", 40), ("A", 50), ("none", 10), ("RIGHT", 20), ("RIGHT+A", 50), ("RIGHT", 60), ("RIGHT+A", 50),
                ("RIGHT", 60), ("RIGHT+A", 50), ("none", 10)],
    "savepad": [("none", 40), ("RIGHT", 40), ("none", 40), ("RIGHT", 30), ("none", 40), ("RIGHT", 30), ("none", 300)],
    "look": [("none", 40), ("RIGHT", 200), ("none", 20)],
    # soma-all scripts. Docking Hall entry faces left.
    "crouch": [("none", 40), ("DOWN", 30), ("DOWN+LEFT", 30), ("none", 30)],
    "slide": [("none", 40), ("DOWN", 4), ("DOWN+A", 2), ("DOWN", 30), ("none", 30)],
    "backdash": [("none", 40), ("LEFT", 60), ("RIGHT", 1), ("none", 5), ("L", 2), ("none", 40)],
    "jump1": [("none", 40), ("LEFT", 120), ("none", 10), ("A", 70), ("none", 20)],
    "djump": [("none", 40), ("LEFT", 120), ("none", 10), ("A", 20), ("none", 1), ("A", 60), ("none", 30)],
    "djapex": [("none", 40), ("LEFT", 120), ("none", 10), ("A", 1), ("A", 27), ("none", 1), ("A", 60), ("none", 30)],
    "noabil": [("none", 40), ("L", 2), ("none", 20), ("DOWN", 4), ("DOWN+A", 2), ("DOWN", 20), ("none", 10),
               ("A", 20), ("none", 1), ("A", 60), ("none", 20)],
    # A one-block passage arrival: walk in, then slide-chain (DOWN+A presses) along it.
    "passage": [("none", 20), ("DOWN", 2)] + [("DOWN+A", 2), ("DOWN", 16)] * 14 + [("none", 20)],
    "passwalk": [("none", 20), ("RIGHT", 200), ("LEFT", 200)],
    "savejump": [("none", 40), ("RIGHT", 60), ("none", 20), ("A", 10), ("RIGHT+A", 3), ("A", 5), ("none", 10), ("A", 30), ("none", 500)],
    "savedo": [("none", 40), ("RIGHT", 60), ("none", 20), ("A", 10), ("RIGHT+A", 3), ("A", 5), ("none", 10), ("A", 30),
               ("none", 120), ("A", 2), ("none", 300), ("A", 2), ("none", 200), ("LEFT", 40)],
    "djelev": [("none", 260), ("RIGHT", 2), ("none", 30), ("RIGHT", int(os.environ.get("SOMA_WALK", "80"))), ("none", 10), ("A", 70), ("none", 30), ("A", 28), ("none", 1), ("A", 70),
               ("none", 30)],
    "elevup": [("none", 260), ("RIGHT", 2), ("none", 30), ("RIGHT", 10), ("LEFT", 10), ("none", 20), ("UP", 2), ("none", 1000)],
    "elevdown": [("none", 60), ("DOWN", 2), ("none", 400)],
    # The soma-all tour (Docking Hall, hatch on the left): walk, jump, slide, back-dash, three classes, soul, hatch, hit.
    "tour": [("none", 40), ("LEFT", 60), ("A", 30), ("none", 30), ("DOWN", 4), ("DOWN+A", 2), ("DOWN", 8),
             ("DOWN", 20), ("none", 20), ("L", 2), ("none", 8), ("none", 30),
             ("w 0", 1), ("B", 2), ("none", 14), ("none", 30), ("w HEAVY", 1), ("B", 2), ("none", 14), ("none", 30),
             ("w THRUST", 1), ("B", 2), ("none", 14), ("none", 30), ("UP+B", 2), ("none", 30),
             ("LEFT", 400), ("w 0", 1), ("B", 4), ("none", 40), ("LEFT", 100), ("none", 6)],
    "hit": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10),
            ("spr 1 0", 1), ("none", 4), ("none", 20), ("none", 40)],
    "death": [("none", 40), ("LEFT", 3), ("none", 10), ("B", 4), ("none", 60), ("LEFT", 120), ("none", 10),
              ("hp1", 1), ("spr 1 0", 1), ("none", 10), ("none", 30), ("none", 60), ("none", 120), ("none", 200)],
    # soma-fix: an elevator arrival riding in with the flag set (tester finding b), then a ride back down.
    "elevarrive": [("none", 400)],
    "elevround": [("none", 300), ("DOWN", 2), ("none", 600)],
    "elevsoma": [("none", 300), ("RIGHT", 2), ("none", 20), ("LEFT", 2), ("none", 20), ("DOWN", 2), ("none", 600)],
    # soma-fix: walk out through the Docking Hall's left exit, a screenshot every 3 frames across the door fade.
    "door": [("none", 40), ("LEFT", 290)] + [("LEFT", 3)] * 24 + [("none", 20)],
    "samus": [
("none", 60), ("LEFT", 120), ("none", 30), ("A", 40), ("none", 30), ("RIGHT", 90)],
}


def main(argv):
    if argv[1:2] == ["build"]:
        build(*argv[2:3])
        return 0
    name = argv[1]
    plan = [(k.replace("HEAVY", str(weapon_index(1))).replace("THRUST", str(weapon_index(2))), n)
            for k, n in SCRIPTS[name]]
    res = session(name, plan, soma=(name != "samus" and not os.environ.get("SOMA_OFF")), shots=range(len(plan)))
    print(json.dumps({"start": res["start"], "summary": res["summary"], "end_sprites": res["end_sprites"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
