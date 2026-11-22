"""The final playtest notes (the lead, 2026-11-21, docs/design/00-lead-directives.md "final playtest notes"; the design
docs/design/m8-soma-souls.md 52): the Giant Bat's easter eggs on the station. While he flies as the Giant Bat, B throws
the red soul equipped, with no pose, when Aria's set is equipped: the Bat; Blue Crow with Red Crow; Flame Demon with
Succubus (src/soma/combat.c sc_bat_throw, soma.c's bat branch). Each measured in Aria first
(tools/spikes/soma-souls/bat_egg.py, the castle room of 0x8001): the soul as its UP+B throw, from his place after the
frame's move, at its cost and its limit at once, with its song; the bat flies on; any other set throws nothing.

soma-bat-egg           vanilla base; the soma-life image (hero units, the test unit hero-probe). One tracer session:
  New with SOMA; his record written from Aria's own player block with the Giant Bat (blue soul 2) and the Bat (red byte
  2) owned and equipped; a hand-over to Sector 1's west tube room (as soma-bat), a step right. Each part sets the red
  soul (struct Cmb +5) and the yellow (struct Water +0) in RAM, MP 300, R (the bat, phase 2 after its change), the
  presses, then R again and the landing.
  B  The Bat. Hovering, B: MP falls by its cost (5; with the upkeep's 1 at most), a slot is the Bat (kind 0x10) from
     the press frame to frame 16 at his whole pixel and 26 px up (Aria's measured: the same as UP+B's), 0xE2 started the
     frame after the press (as UP+B's on the station); the bat hovers on (phase 2, his place unchanged) and no attack
     state starts (struct Cmb +4 stays 0). B every other frame, five times: three Bats (its record's limit at once, as
     Aria's measured), MP 15. Flying RIGHT, RIGHT+B: the Bat at his whole pixel of that frame, after its 2 px move
     (Aria's measured), and the bat flies on 2 px a frame.
  C  Blue Crow with Red Crow. Hovering, B: MP 10, a slot is the crow (kind 0x17) from the press frame to frame 50, its
     place on every frame Aria's arithmetic about his place of the same frame (within 1/512 px; Aria's measured places
     are the same arithmetic), also while he flies RIGHT for frames 10-29 of it; 0xEE the frame after the press.
     Four presses: three crows (its limit). Without Red Crow: B throws nothing (Aria's measured).
  F  Flame Demon with Succubus. Hovering, B: MP 44, three (or five) fireballs (kind 0x35) whose first places are Aria's
     arithmetic from 8 px in front and 16 up (as soma-reds5e L); 0xD8 the frame after the press; B again while they fly
     throws nothing (its limit, 1). With Red Crow in Succubus's place: nothing (Aria's measured).
  N  The Skeleton (red byte 3) with Red Crow: B throws nothing while he flies (Aria's measured). The Bat again: R, and
     B while he changes back (phase 3): nothing (Aria's measured: his state 8 with +0x0B 2 tests no button).
soma-bat-egg-mars-demo The same on the MARS demo base (skipped without the MARS patch).

Mutations (SOMA_BAT_EGG_MUTATE), each must make the check fail:
  nobat   SC_MUT_EGG_BAT: the Bat's set throws nothing (B fails).
  nocrow  SC_MUT_EGG_CROW: Blue Crow's set throws nothing (C fails).
  nofd    SC_MUT_EGG_FD: Flame Demon's set throws nothing (F fails).
  any     SC_MUT_EGG_ANY: any red soul is thrown from the bat (C's, F's and N's sets without the yellow fail).
  pose    SC_MUT_EGG_POSE: the throw's pose and attack state as UP+B's (B fails: an attack state starts).
  lag     SOMA_MUT_EGG_LAG: the souls see his place of the frame before while he flies (B's and C's places in flight).
"""
import json
import os

from . import _common as C
from . import soma_visitor as V
from .soma_life import Play, INVINC
from .soma_reds import sine16, crow_place, SINE
from .soma_reds5 import slots, songs_started, SND_SRC, SND_STARTED, SND_LAST
from .soma_reds5e import fd_off
from .soma_reds5c import cost_of

TUBE_ROOM = 0x0001
GIANT_BAT, BAT, SKELETON, CROW, FLAMED = 2, 2, 3, 8, 0x2C          # Aria's equipped bytes (blue, then red)
RED_CROW, SUCCUBUS = 0x1E, 7                                         # yellow bytes
K_BAT, K_CROW, K_FLAMED = 0x10, 0x17, 0x35                           # souls.c SO_BAT, reds.c K_CROW, K_FLAMED
COST = {BAT: 5, CROW: 10, FLAMED: 44}                                # Aria's records (read by the spike; measured)
SONG = {BAT: 0xE2, CROW: 0xEE, FLAMED: 0xD8}
GUARD = 0x030061C4                # combat.c struct Guard: +0 on, +1 blue
BATS = 0x03006380                 # soma.c struct Bat: +0 phase
SOMA_S = 0x03006000               # soma.c struct SomaState: +4 x, +8 y (1/1024 px), +0x30 HP
SOMA_MP = 0x03006032
CMB = 0x03006200                  # combat.c struct Cmb: +0 kind, +4 t, +5 the red soul, +9 thrown
YELLOW = 0x03006390               # soma.c struct Water +0: the yellow soul equipped (combat.c sc_resolve)
BAT_UP = 26 * 1024
CROW_LIFE = 51
BAT_LIFE = 17
MUTS = {"nobat": "SC_MUT_EGG_BAT", "nocrow": "SC_MUT_EGG_CROW", "nofd": "SC_MUT_EGG_FD", "any": "SC_MUT_EGG_ANY",
        "pose": "SC_MUT_EGG_POSE", "lag": "SOMA_MUT_EGG_LAG"}


def s32(v):
    return v - (1 << 32) if v & 0x80000000 else v


def place(t):
    return s32(t.read(SOMA_S + 4, 32)), s32(t.read(SOMA_S + 8, 32))


def hold(t):
    t.write(SOMA_S + 0x30, 16, 100)
    t.write(INVINC, 8, 60)


def step(t, keys):
    """One frame with `keys`; the row after it."""
    hold(t)
    t.keys(keys)
    t.run(1)
    x, y = place(t)
    return {"x": x, "y": y, "sl": slots(t), "mp": t.read(SOMA_MP, 16), "phase": t.read(BATS, 8),
            "ct": t.read(CMB + 4, 8), "ck": t.read(CMB, 8), "thrown": t.read(CMB + 9, 8),
            "snd": t.read(SND_LAST, 16), "started": t.read(SND_STARTED, 16),
            "src": [int.from_bytes(t.mem(SND_SRC, 32)[4 * g:4 * g + 4], "little") for g in range(8)]}


def run(t, script):
    """script: [(keys, frames)]; the rows, with "f" from 0."""
    rows = []
    for k, n in script:
        for _ in range(n):
            r = step(t, k)
            r["f"] = len(rows)
            r["k"] = k
            rows.append(r)
    t.keys("none")
    return rows


def kind_slots(row, kind):
    return [k for k, s in enumerate(row["sl"]) if s["on"] == kind]


def clear(t):
    for k in range(6):
        t.write(CMB + 0x28 + 0x18 * k, 8, 0)


def bat_on(t, want, tag, soul, yellow):
    """The set in RAM, MP 300, R: the bat in flight (phase 2). The rows of the change."""
    clear(t)
    t.write(CMB + 5, 8, soul)
    t.write(YELLOW, 8, yellow)
    t.write(SOMA_MP, 16, 300)
    rows = run(t, [("R", 3), ("none", 14)])
    want(rows[-1]["phase"] == 2 and t.read(GUARD, 8) == 1, "%s: R did not make the bat (phase, guard): %r", tag,
         (rows[-1]["phase"], t.read(GUARD, 8)))
    return rows


def bat_off(t):
    run(t, [("R", 3), ("none", 40)])
    clear(t)


def sound_row(t):
    return {"f": -1, "snd": t.read(SND_LAST, 16), "started": t.read(SND_STARTED, 16),
            "src": [int.from_bytes(t.mem(SND_SRC, 32)[4 * g:4 * g + 4], "little") for g in range(8)]}


def press_rows(t, script):
    """MP 300, then the script; (MP before, his place before, the rows). rows[0]["pre"] is the sound state before."""
    t.write(SOMA_MP, 16, 300)
    mp0 = t.read(SOMA_MP, 16)
    x0, y0 = place(t)
    pre = sound_row(t)
    rows = run(t, script)
    rows[0]["pre"] = pre
    return mp0, x0, y0, rows


def songs(img, delta, rows):
    """{frame: [song ids]} started on each frame of the rows (soma_reds5.songs_started, from the state before)."""
    return songs_started(img, delta, [rows[0]["pre"]] + rows)


def nothing(want, tag, mp0, rows):
    want(all(not any(s["on"] for s in r["sl"]) for r in rows), "%s: B threw something: %r", tag,
         [kind_slots(r, r["sl"][0]["on"]) for r in rows][:3])
    want(mp0 - rows[-1]["mp"] <= len(rows) // 2 + 1, "%s: MP fell by more than the upkeep: %d -> %d in %d frames", tag,
         mp0, rows[-1]["mp"], len(rows))


def flies_on(want, tag, rows):
    want(all(r["phase"] == 2 for r in rows), "%s: the bat did not fly on (phase): %r", tag, [r["phase"] for r in rows])
    want(all(r["ct"] == 0 and r["ck"] == 0 for r in rows), "%s: an attack state started (struct Cmb kind, t): %r", tag,
         [(r["ck"], r["ct"]) for r in rows if r["ct"] or r["ck"]][:3])


def part_b(p, img, want):
    t = p.t
    r = {}
    bat_on(t, want, "B", BAT, 0)
    mp0, x0, y0, rows = press_rows(t, [("B", 1), ("none", 19)])
    bats = [q["f"] for q in rows if kind_slots(q, K_BAT)]
    k = kind_slots(rows[0], K_BAT)
    s0 = rows[0]["sl"][k[0]] if k else None
    r["hover"] = {"mp": (mp0, rows[0]["mp"]), "frames": bats, "at": (s0["x"], s0["y"]) if s0 else None,
                  "him": (x0, y0), "songs": songs(img, p.delta, rows)}
    want(COST[BAT] <= mp0 - rows[0]["mp"] <= COST[BAT] + 1, "B: B did not throw the Bat for its cost (5): MP %d -> %d",
         mp0, rows[0]["mp"])
    want(bats == list(range(BAT_LIFE)), "B: the Bat is not out from the press frame to frame 16: %r", bats)
    want(s0 is not None and (s0["x"], s0["y"]) == ((x0 >> 10) << 10, ((y0 >> 10) << 10) - BAT_UP),
         "B: the Bat not at his whole pixel, 26 px up: %r (him %r)", r["hover"]["at"], (x0, y0))
    want(SONG[BAT] in r["hover"]["songs"].get(1, []), "B: 0xE2 not started the frame after the press: %r",
         r["hover"]["songs"])
    want(all((q["x"], q["y"]) == (x0, y0) for q in rows), "B: the bat moved while it hovered")
    flies_on(want, "B", rows)
    # its limit at once: three
    mp0, _, _, rows = press_rows(t, [("B", 1), ("none", 1)] * 5 + [("none", 2)])
    r["rapid"] = {"out": [len(kind_slots(q, K_BAT)) for q in rows], "mp": (mp0, rows[-1]["mp"])}
    want(max(r["rapid"]["out"]) == 3 and 3 * COST[BAT] <= mp0 - rows[-1]["mp"] <= 3 * COST[BAT] + 7,
         "B: five presses did not throw three Bats (its limit) for 15 MP: %r", r["rapid"])
    flies_on(want, "B rapid", rows)
    run(t, [("none", 20)])
    # in flight: from his place after the frame's move
    _, _, _, rows = press_rows(t, [("RIGHT", 6), ("RIGHT+B", 1), ("RIGHT", 3)])
    q = rows[6]
    k = kind_slots(q, K_BAT)
    s0 = q["sl"][k[0]] if k else None
    dxs = [(rows[i + 1]["x"] - rows[i]["x"]) / 1024 for i in range(2, 9)]
    r["flight"] = {"at": (s0["x"], s0["y"]) if s0 else None, "him": (q["x"], q["y"]), "dx": dxs}
    want(s0 is not None and (s0["x"], s0["y"]) == ((q["x"] >> 10) << 10, ((q["y"] >> 10) << 10) - BAT_UP),
         "B: the Bat thrown in flight not at his whole pixel of that frame (after its move): %r", r["flight"])
    want(dxs == [2.0] * len(dxs), "B: the bat did not fly on 2 px a frame through the throw: %r", dxs)
    flies_on(want, "B flight", rows)
    t.shot(os.path.join(p.out, "B-bat.png"))
    run(t, [("none", 20)])
    bat_off(t)
    return r


def part_c(p, img, want):
    t = p.t
    r = {}
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    bat_on(t, want, "C", CROW, RED_CROW)
    mp0, x0, y0, rows = press_rows(t, [("B", 1), ("none", 9), ("RIGHT", 20), ("none", 25)])
    life = [q for q in rows if kind_slots(q, K_CROW)]
    bad = []
    for q in life:
        s = q["sl"][kind_slots(q, K_CROW)[0]]
        ex, ey = crow_place(sine, q["f"], bool(s["right"]))
        dx, dy = (s["x"] - q["x"]) / 1024, (s["y"] - q["y"]) / 1024
        if abs(dx - ex) > 1 / 512 or abs(dy - ey) > 1 / 512:
            bad.append((q["f"], round(dx, 4), round(dy, 4), round(ex, 4), round(ey, 4)))
    sg = songs(img, p.delta, rows)
    moved = (rows[29]["x"] - rows[9]["x"]) / 1024
    r["crow"] = {"mp": (mp0, rows[0]["mp"]), "frames": [q["f"] for q in life][-1:], "n": len(life), "bad": bad[:3],
                 "moved": moved, "songs": sg}
    want(COST[CROW] <= mp0 - rows[0]["mp"] <= COST[CROW] + 1, "C: B did not throw the crow for its cost (10): MP %d -> "
         "%d", mp0, rows[0]["mp"])
    want([q["f"] for q in life] == list(range(CROW_LIFE)), "C: the crow is not out from the press frame to frame 50: "
         "%r", r["crow"]["frames"])
    want(moved >= 30 and not bad, "C: the crow's place is not Aria's about his place of the same frame (he flew %r px): "
         "%r", moved, bad[:2])
    want(SONG[CROW] in sg.get(1, []), "C: 0xEE not started the frame after the press: %r", sg)
    flies_on(want, "C", rows)
    t.shot(os.path.join(p.out, "C-crow.png"))
    mp0, _, _, rows = press_rows(t, [("B", 1), ("none", 1)] * 4 + [("none", 2)])
    r["rapid"] = {"out": [len(kind_slots(q, K_CROW)) for q in rows], "mp": (mp0, rows[-1]["mp"])}
    want(max(r["rapid"]["out"]) == 3 and 3 * COST[CROW] <= mp0 - rows[-1]["mp"] <= 3 * COST[CROW] + 6,
         "C: four presses did not throw three crows (its limit) for 30 MP: %r", r["rapid"])
    run(t, [("none", CROW_LIFE + 2)])
    clear(t)
    t.write(YELLOW, 8, 0)
    mp0, _, _, rows = press_rows(t, [("B", 1), ("none", 5)])
    nothing(want, "C without Red Crow", mp0, rows)
    bat_off(t)
    return r


def part_f(p, img, want):
    t = p.t
    r = {}
    tab = SINE + p.delta - 0x08000000
    sine = lambda a: sine16(lambda i: int.from_bytes(img[tab + 2 * i:tab + 2 * i + 2], "little"), a)  # noqa: E731
    bat_on(t, want, "F", FLAMED, SUCCUBUS)
    mp0, x0, y0, rows = press_rows(t, [("B", 1), ("none", 3), ("B", 1), ("none", 5)])
    k = kind_slots(rows[0], K_FLAMED)
    n = len(k)
    right = bool(rows[0]["sl"][k[0]]["right"]) if k else False
    h0 = -(0x1000 // n) * (n >> 1) if n else 0
    hx, hy = (x0 >> 10) << 10, (y0 >> 10) << 10
    ox, oy = hx + (8 * 1024 if right else -8 * 1024), hy - 16 * 1024
    want_at = set()
    for i in range(n):
        h = h0 + i * (0x1000 // n)
        vx, vy = (sine(h + 0x4000) * 2) >> 6, (sine(h) * 2) >> 6
        vx = vx if right else -vx
        want_at.add((ox + fd_off(vx, 0), oy + fd_off(vy, 0)))
    got = {(rows[0]["sl"][j]["x"], rows[0]["sl"][j]["y"]) for j in k}
    sg = songs(img, p.delta, rows)
    r["fd"] = {"mp": (mp0, rows[0]["mp"], rows[-1]["mp"]), "n": n, "got": sorted(got), "want": sorted(want_at),
               "later": [len(kind_slots(q, K_FLAMED)) for q in rows], "songs": sg}
    want(COST[FLAMED] <= mp0 - rows[0]["mp"] <= COST[FLAMED] + 1, "F: B did not throw Flame Demon for its cost (44): MP "
         "%d -> %d", mp0, rows[0]["mp"])
    want(n in (3, 5) and got == want_at, "F: not three (or five) fireballs at Aria's first places: %r", r["fd"])
    want(rows[0]["mp"] - rows[-1]["mp"] <= 5 and max(r["fd"]["later"]) == n,
         "F: B again while they flew threw more (its limit is 1): %r", r["fd"])
    want(SONG[FLAMED] in sg.get(1, []), "F: 0xD8 not started the frame after the press: %r", sg)
    flies_on(want, "F", rows)
    t.shot(os.path.join(p.out, "F-flame.png"))
    run(t, [("none", 60)])
    clear(t)
    t.write(YELLOW, 8, RED_CROW)
    mp0, _, _, rows = press_rows(t, [("B", 1), ("none", 5)])
    nothing(want, "F with Red Crow", mp0, rows)
    bat_off(t)
    return r


def part_n(p, img, want):
    t = p.t
    r = {}
    bat_on(t, want, "N", SKELETON, RED_CROW)
    mp0, _, _, rows = press_rows(t, [("B", 1), ("none", 5)])
    nothing(want, "N the Skeleton", mp0, rows)
    flies_on(want, "N", rows)
    bat_off(t)
    bat_on(t, want, "N2", BAT, 0)
    rows = run(t, [("R", 1), ("none", 1), ("B", 1), ("none", 1), ("B", 1), ("none", 3)])
    r["back"] = [(q["phase"], len(kind_slots(q, K_BAT))) for q in rows]
    want(any(q["phase"] == 3 for q in rows[2:5]) and not any(kind_slots(q, K_BAT) for q in rows),
         "N: B while he changed back threw the Bat: %r", r["back"])
    run(t, [("none", 40)])
    return r


def session(img, out, want):
    p = Play(img, out, "tmp-egg")
    t = p.t
    r = {}
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(V.ARIA_PLAYER, 0x190))
        block[0x0E] = GIANT_BAT
        block[0xF8 + GIANT_BAT // 2] |= 1 << (4 * (GIANT_BAT & 1))
        block[0x0D] = BAT
        block[0xC0 + (BAT - 1) // 2] |= 1 << (4 * ((BAT - 1) & 1))
        want(p.put_record(bytes(block), 100, 80) is not None, "the probe could not write his record")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "no arrival in the tube room (%r)", aid)
        t.keys("RIGHT")
        t.run(8)
        t.keys("none")
        t.run(20)
        p.out = out
        data = open(img, "rb").read()
        r["costs"] = {s: cost_of(data, p.delta, s) for s in COST}
        want(r["costs"] == COST, "the records' costs are not Aria's measured (5, 10, 44): %r", r["costs"])
        parts = os.environ.get("SOMA_BAT_EGG_PARTS", "B,C,F,N").split(",")
        for name, fn in (("B", part_b), ("C", part_c), ("F", part_f), ("N", part_n)):
            if name in parts:
                r[name] = fn(p, data, want)
    finally:
        t.close()
    return r


def soma_bat_egg(check="soma-bat-egg", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_BAT_EGG_MUTATE", "")
    name = "soma-bat-egg" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    defines = {MUTS[mut]: 1} if mut in MUTS else None
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines=defines, **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    res.update(session(img, out, want))
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"soma-bat-egg": soma_bat_egg,
          "soma-bat-egg-mars-demo": lambda: soma_bat_egg("soma-bat-egg-mars-demo", "mars-demo")}
