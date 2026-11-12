#!/usr/bin/env python3
"""Soma's back-dash: plain vanilla Aria against the MARS demo, Soma native (docs/design/m3-heroes.md section 5).

    python3 tools/spikes/backdash/bd_run.py vanilla|demo        (from the repository root)

POKE=1 gives him ability soul 0 (owned and switched on: Aria's ground back-dash) before the trials. Needs
build/demo/aria-of-fusion-demo-mars.gba (make demo-mars). Trials from x 200 facing right in 00-00: L alone; L then
A at frames 3, 8, 14; a 20-frame walk then L. Per frame: position, speeds, animation, facing, the 12 m4a channels,
the live entity slots; screenshots. Output: build/backdash/<kind>.json. bd_walk.py watches his ability bytes and
tries L along the route; bd_keys.py tries L, R and L with a direction from a full stand."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bd_lib as B
kind = sys.argv[1]
out = os.path.join(B.ROOT, "build", "backdash")
os.makedirs(out, exist_ok=True)
t, d = B.boot(kind, out, "run-" + kind)
res = {"kind": kind}

def norm(p):
    return p - d if d and 0x08000000 + d <= p < 0x0A000000 else p

def snd():
    m = bytes(t.mem(B.SND + 0x50, 12 * 0x40))
    return [(i, m[i * 0x40], hex(norm(int.from_bytes(m[i * 0x40 + 0x24:i * 0x40 + 0x28], "little"))))
            for i in range(12) if m[i * 0x40]]

def ents():
    m = bytes(t.mem(B.P0, 0x4A * 0x84))
    return sorted({hex(norm(int.from_bytes(m[i * 0x84:i * 0x84 + 4], "little"))) for i in range(1, 0x4A)
                   if int.from_bytes(m[i * 0x84:i * 0x84 + 4], "little")})

def x():
    return B.state(t, d, lst)["x"]

def goto(xt):
    if x() > xt:
        t.keys("LEFT")
        for _ in range(400):
            t.run(1)
            if x() <= xt - 20: break
    t.keys("RIGHT")
    for _ in range(400):
        t.run(1)
        if x() >= xt: break
    t.keys("none"); t.run(40)

def trial(tag, plan, n=50, shots=()):
    """plan: {frame: keys} from the press frame 0 on."""
    rows = []
    k = None
    for f in range(n):
        if f in plan:
            k = plan[f]; t.keys(k)
        t.run(1)
        s = B.state(t, d, lst)
        s.update({"f": f, "k": k, "snd": snd(), "ents": ents()})
        rows.append(s)
        if f in shots:
            t.shot(os.path.join(out, "%s-%s-%02d.png" % (kind, tag, f)))
    t.keys("none"); t.run(30)
    res[tag] = rows

try:
    lst = B.anim_list(t, d)
    if os.environ.get("POKE"):
        t.write(0x02013392, 8, 0x01)        # ability soul 0 owned (count 1, low nibble)
        t.write(0x02013396, 8, 0x01)        # and switched on (bit 0: the ground back-dash)
        t.run(2)
        kind += "-bd"
    res["ident"] = hex(t.read(B.SND, 32))
    goto(200)
    res["start"] = {k: v for k, v in B.state(t, d, lst).items() if k != "e"}
    trial("stand", {0: "L", 2: "none"}, 50, shots=(1, 3, 6, 10, 16))
    for a in (3, 8, 14):
        goto(200)
        trial("a%d" % a, {0: "L", 2: "none", a: "A", a + 12: "none"}, 60, shots=(a + 2,))
    goto(160)
    trial("walk", {0: "RIGHT", 20: "L", 22: "none"}, 70, shots=(23, 26))
finally:
    t.close()
json.dump(res, open(os.path.join(out, kind + ".json"), "w"))
print(kind, "ident", res["ident"], "start", res["start"], "trials", [k for k in res if k not in ("kind", "ident", "start")])
