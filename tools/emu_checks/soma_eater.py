"""He jumps out of a Samus Eater's pit as Samus does (docs/design/m8-soma-engine-r5.md 1; m8-soma-bosses.md 9.4: the
pits of Nettori's hall held him).

A Samus Eater (mf SamusEaterEatingSamus, read) pulls the body one pixel a frame (Fusion's PIXEL_SIZE, 4 units) towards
its middle while she is within its range, and writes nothing of her velocities. The Soma unit took any move of the body
it had not made as a room load and re-seeded him at rest, every frame: his walk moved half its speed, his jump one
frame's rise, and he never left the pit. Round 5: a move of at most a pixel across and none down, in the same room,
moves his place and keeps his speed and state (soma.c, before the re-seed).

Two tracer sessions on the hero checks' image (front end, hero question, both hero units, hero-probe), Sector 2 room 22
loaded through door 51 (as soma-boss warps); the body put on the pillar left of the middle pit (blocks 5-6, feet y 1279),
its health held high:
  The reference, New as SAMUS (her suit's extras cleared, as at New on the vanilla base): RIGHT 30 frames off the pillar into the pit, nothing 60 (the eater in slot 6, at x 544,
     eats: its pose 0x2A, and her x moves by 4 units a frame towards 544 with no key held, now and then not at
     all on a frame), then LEFT+A 30, LEFT 40:
     she must leave the pit and stand on the left pillar (feet 1279, x under 472) within 70 frames of the jump's press
     (measured: 42) and the eater go back to idle once she walks off.
  Soma, New as SOMA, the same keys: the same pull on him (4 a frame towards the middle while he stands), his jump to
     rise at least 40 px above the pit's floor (feet 1407), and he must stand on the left pillar within 70 frames of the
     press, then walk away from the eater (idle again).

soma-eater (vanilla Fusion base), soma-eater-mars-demo (the MARS demo base; skipped without it).
Mutation (SOMA_EATER_MUTATE): pin (SOMA_MUT_EATER_PIN: the re-seed stops him at every pull, as before round 5) fails
Soma's rise and his way out.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from .soma_life import Play, SAVE_ROOM, F_X, F_Y
from .soma_boss import warp, sprites, SOMA_HP

EQUIP = 0x03001310                 # mf gEquipment: +0 currentEnergy, +0xC suitMiscStatus
ROOM = 0x0300002D
EATER, EATING, IDLE_POSES = 0x27, 0x2A, (1, 2)   # mf PSPRITE_SAMUS_EATER; SAMUS_EATER_POSE_EATING_SAMUS
PILLAR = (400, 1279)               # room 2/22: blocks 5-6, row 20's top
FLOOR, MIDDLE, PIT_LEFT = 1407, 544, 472   # the middle pit's floor (row 21's bottom), its eater's x, its left wall
OUT_WITHIN = 70                    # frames from the jump's press to standing on the pillar (Samus measured: 42)
MUTATIONS = {"pin": "SOMA_MUT_EATER_PIN"}


def eater(t):
    for s in sprites(t):
        if s["id"] == EATER and not s["sec"] and s["x"] == MIDDLE:
            return s
    return None


def session(img, out, want, soma):
    tag = "soma" if soma else "samus"
    p = Play(img, out, "tmp-e" + tag[1])
    t = p.t
    res = {}
    try:
        p.new(soma=soma)
        p.wait_aria() if soma else t.run(200)
        want(p.exit_to(SAVE_ROOM) == SAVE_ROOM and p.fusion_lit(), "%s: no arrival in the save room", tag)
        res["warp"] = warp(t, 2, 51)
        want(res["warp"] == [2, 22], "%s: not in Sector 2 room 22 (%r)", tag, res["warp"])
        t.run(30)
        if soma:
            t.write(SOMA_HP, 16, 9999)
        else:
            t.write(EQUIP, 16, 999)
            t.write(EQUIP + 0xC, 8, 0)      # suitMiscStatus: her New kit (the MARS demo's high jump overshoots)
        t.write(F_X, 16, PILLAR[0])
        t.write(F_Y, 16, PILLAR[1])
        rows = []

        def step(keys, n):
            t.keys(keys)
            for _ in range(n):
                t.run(1)
                e = eater(t)
                rows.append((len(rows), keys, t.read(ROOM, 8), t.read(F_X, 16), t.read(F_Y, 16),
                             e["pose"] if e else None))
        step("RIGHT", 30)
        step("none", 60)
        press = len(rows)
        step("LEFT+A", 30)
        step("LEFT", 40)
        t.keys("none")
        t.shot(os.path.join(out, "%s-out.png" % tag))
        res["rows"] = rows
        res["press"] = press
    finally:
        t.close()
    return res


def judge(res, want):
    for tag in ("samus", "soma"):
        r = res.get(tag) or {}
        rows, press = r.get("rows") or [], r.get("press")
        if not rows:
            continue
        stood = rows[30:press]
        eaten = [i for i, row in enumerate(stood) if row[5] == EATING]
        want(eaten, "%s: the middle pit's eater never ate (poses %r)", tag, sorted({row[5] for row in stood}))
        # The pull: with no key held, on the floor, x moves 4 a frame towards the eater's middle.
        pulls = [(a[3], b[3]) for a, b in zip(stood, stood[1:])
                 if a[4] == b[4] == FLOOR and b[5] == EATING and abs(a[3] - MIDDLE) > 4]
        good = [ab for ab in pulls if ab[1] - ab[0] == (4 if ab[0] < MIDDLE else -4)]
        still = [ab for ab in pulls if ab[1] == ab[0]]          # a frame the eater did not move her (seen once)
        r["pulls"] = pulls
        want(len(good) >= 3 and len(good) + len(still) == len(pulls) and len(still) <= len(good) // 2,
             "%s: on the floor the eater's pull was not 4 a frame towards x %d (%r)", tag, MIDDLE, pulls[:12])
        after = rows[press:]
        top = min(row[4] for row in after)
        r["top"] = top
        want(top <= FLOOR - 40 * 4, "%s: the jump rose only to %d (the pit's floor %d)", tag, top, FLOOR)
        on = [row for row in after if row[4] == PILLAR[1] and row[3] < PIT_LEFT]
        r["out_at"] = on[0][0] - press if on else None
        want(on and on[0][0] - press <= OUT_WITHIN,
             "%s: not on the left pillar within %d frames of the jump (%s)%s", tag, OUT_WITHIN,
             "at frame %d" % (on[0][0] - press) if on else "last at (%d, %d)" % after[-1][3:5],
             "" if tag == "soma" else ": the reference is not what the check was written for")
        want(after[-1][5] in IDLE_POSES, "%s: the eater still eats at the end (pose %r, body at %r)", tag,
             after[-1][5], after[-1][3:5])


def soma_eater(check="soma-eater", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_EATER_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_EATER_MUTATE %r" % mut]}
    name = "soma-eater" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res["samus"] = session(img, out, want, False)
    res["soma"] = session(img, out, want, True)
    judge(res, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-eater": soma_eater,
          "soma-eater-mars-demo": lambda: soma_eater("soma-eater-mars-demo", "mars-demo")}
