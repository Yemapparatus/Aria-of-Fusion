#!/usr/bin/env python3
"""Lane B spike (docs/design/m8-soma-bosses.md): the Soma mode's image as `make samus-mode` builds it, New as SOMA on a
blank chip, Mina's question, Yes, the station; then a list of steps given on the command line, with a line of state
after each and pictures where asked. Writes build/soma-bosses/<tag>/.

    python3 tools/spikes/soma-bosses/drive.py TAG STEP [STEP ...]

Steps (keys are the tracer's names, joined by +):
    K:N          hold keys K for N frames, then release (e.g. LEFT:60, RIGHT+A:20, none:30)
    tap:K        K for 2 frames, 10 frames free
    to:X         walk LEFT or RIGHT until Fusion's x (sub-pixels) is within 8 of X (at most 400 frames)
    room:A/R:N   hold the last held keys until in room A/R (at most N frames)
    shot:NAME    a picture build/soma-bosses/<tag>/NAME.png
    poke:X,Y     put him at sub-pixel x, y (Fusion's gSamusData +0x16/+0x18)
    w:ADDR=V/B   write V to ADDR (B bits)
    watch:N      N frames with no key, a line whenever room, mode, pose or the event counter changes
    A:N          (as any key) ...
    mash:K:N     press K every 12 frames for N presses, a line when the mode changes
Environment: DEFINES=NAME[,NAME] builds the image with those C defines (mutations); BASE=mars (default) or vanilla.
Round 3: PICKUPS=soma (the playtest image, Soma's pickups too), IMAGE=NAME (reuse build/soma-bosses/images/NAME),
WEAPON=n (Aria's weapon n owned and equipped in the castle before the trip), REFILL=1 (kite keeps his MP up).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
import sram_trace as T  # noqa: E402

AREA, ROOM, DOOR = 0x0300002C, 0x0300002D, 0x0300002E
F_MODE, F_SUB = 0x03000BDE, 0x03000BE0
EVENT = 0x03000B87                     # mf gEventCounter
SOMA = 0x03006000
SOMA_HP = 0x03006030
ENERGY = 0x03001310


def _doors():
    import fusion_base
    import fusion_doors
    rom = fusion_base.rom("mars")
    return {a: fusion_doors.doors(rom, a) for a in range(7)}


class _Lazy(dict):
    def __missing__(self, a):
        self.update(_doors())
        return dict.__getitem__(self, a)


DOORS = _Lazy()


def build(tag, defines=None, base=None):
    """The mode's image. Round 3: PICKUPS=soma builds the playtest image as make samus-mode does (Soma's pickups too,
    so a Core-X gives the spot's soul or weapon); IMAGE=NAME reuses build/soma-bosses/images/NAME if it is there."""
    sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts(base or os.environ.get("BASE", "mars")))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    if os.environ.get("PICKUPS") == "soma":
        opts["soma_pickups"] = "seeds/soma-pickups.json"
    if defines:
        opts["defines"] = {d: 1 for d in defines}
    name = os.environ.get("IMAGE") or ("soma-bosses-" + tag)
    keep = os.path.join(C.out_root(), "images", name, "combined.gba")
    if os.environ.get("IMAGE") and os.path.exists(keep):
        return keep, None
    return C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                           links=sm["links"], **opts)


def state(t):
    return {"f": t.frame(), "ar": "%d/%d" % (t.read(AREA, 8), t.read(ROOM, 8)), "mode": t.read(F_MODE, 16),
            "sub": t.read(F_SUB, 16), "x": t.read(W.F_X, 16), "y": t.read(W.F_Y, 16),
            "pose": "%02X" % t.read(W.F_POSE, 8), "ev": t.read(EVENT, 8), "soma": t.read(SOMA, 8),
            "hp": t.read(SOMA_HP, 16), "en": t.read(ENERGY, 16)}


def sprites(t):
    """Fusion's live sprites (mf gSpriteData, 24 x 0x38): slot, id, pose, x, y, health, invincibility, properties."""
    d = t.mem(0x03000140, 24 * 0x38)
    out = []
    for i in range(24):
        s = d[i * 0x38:(i + 1) * 0x38]
        if not s[0] & 1:
            continue
        out.append({"i": i, "id": s[0x1D], "pose": s[0x24], "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8,
                    "hp": s[0x14] | s[0x15] << 8, "inv": s[0x2C], "pr": s[0x34], "prim": s[0x23]})
    return out


def to_station(t, p, P):
    """New as SOMA, the opening, Mina's question, Yes, the release under the ship. Returns the facts."""
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    if os.environ.get("HERO") == "samus":
        res = {"new": H.new_game(p, 0, P, "New as SAMUS")}
        res["release"] = SM.release(t)
        return res
    res = {"new": H.new_game(p, 1, P, "New as SOMA")}
    for i in range(400):
        t.run(1)
        if t.read(C.A_GS, 8) == 4 and t.read(0x02000064, 8) == 1 and t.read(C.A_LOCK, 8):
            break
    t.run(30)
    for _ in range(30):
        p.press("A", 4, 12)
    p.press("START", 4, 20)
    if os.environ.get("WEAPON"):
        # round 3: a weapon of Aria's table (its index) owned and equipped in his player block before the trip (cvaos
        # ewram unk_1325C: +0x0C the equipped weapon, +0x58 + n the count; m8-soma-mode.md 47): his record takes it
        n = int(os.environ["WEAPON"], 0)
        t.write(0x0201325C + 0x58 + n, 8, 1)
        t.write(0x0201325C + 0x0C, 8, n)
    res["question"] = SM.talk(p, SM.MINA_X)
    res["yes"] = SM.go_yes(p, P, "yes")
    res["release"] = SM.release(t)
    return res


def run_steps(t, p, out, steps, log):
    last = "none"
    for s in steps:
        k, _, v = s.partition(":")
        if k == "shot":
            t.shot(os.path.join(out, v + ".png"))
            continue
        if k == "tap":
            t.keys(v)
            t.run(2)
            t.keys("none")
            t.run(10)
        elif k == "to":
            want = int(v, 0)
            for _ in range(400):
                x = t.read(W.F_X, 16)
                if abs(x - want) <= 8:
                    break
                t.keys("RIGHT" if x < want else "LEFT")
                t.run(1)
            t.keys("none")
        elif k == "room":
            ar, _, n = v.partition(":")
            a, r = (int(z) for z in ar.split("/"))
            t.keys(last)
            for _ in range(int(n or 300)):
                t.run(1)
                if t.read(AREA, 8) == a and t.read(ROOM, 8) == r and t.read(F_SUB, 16) == 2:
                    break
            t.keys("none")
        elif k == "jt":
            # jt:X0,X1,ROW[,W]  wait W frames, then jump (A held 24 frames) steering toward the middle of blocks X0-X1;
            # stop once he stands again
            parts = [int(z) for z in v.split(",")]
            x0, x1, row = parts[:3]
            late = parts[3] if len(parts) > 3 else 0
            lo, hi = x0 * 64 + 12, (x1 + 1) * 64 - 12
            air, still, py = 0, 0, t.read(W.F_Y, 16)
            for i in range(160):
                x = t.read(W.F_X, 16)
                d = "RIGHT" if x < lo else ("LEFT" if x > hi else None)
                if i < late:
                    d = None
                ks = ([d] if d else []) + (["A"] if i < 24 else [])
                t.keys("+".join(ks) if ks else "none")
                t.run(1)
                y = t.read(W.F_Y, 16)
                if os.environ.get("JDEBUG"):
                    print("   j", i, t.read(W.F_X, 16), y, "%02X" % t.read(W.F_POSE, 8), flush=True)
                air += y != py
                still = still + 1 if y == py else 0
                py = y
                if air and still >= 3:
                    break
            t.keys("none")
            t.run(4)
        elif k == "door":
            # door:N  put him beside door N of the current area (inside its room, on the floor at its bottom) and walk
            # into it, swinging every 12 frames (a hatch opens to his swing), until the room changes
            d = DOORS[t.read(AREA, 8)][int(v)]
            left = d["x"][0] <= 2
            x = (d["x"][0] + (2 if left else -1)) * 64 + 32
            y = (d["y"][1] + 1) * 64 - 1
            if d["x"][1] > d["x"][0]:                     # a door in a floor or ceiling: into its box
                x = (d["x"][0] + d["x"][1] + 1) * 32
                y = d["y"][0] * 64 + (60 if d["y"][0] <= 2 else 4)
            t.write(W.F_X, 16, x)
            t.write(W.F_Y, 16, y)
            r0 = t.read(ROOM, 8)
            for i in range(400):
                kk = "LEFT" if left else "RIGHT"
                if (i // 3) % 4 == 0 and i < 300:
                    kk += "+B"
                t.keys(kk)
                t.run(1)
                if t.read(ROOM, 8) != r0 and t.read(F_SUB, 16) == 2:
                    break
            t.keys("none")
            t.run(10)
        elif k == "clip":
            # clip:X0,X1,Y0,Y1  the room's clip values in RAM (gBackgroundsData.pClipDecomp, width)
            x0, x1, y0, y1 = (int(z) for z in v.split(","))
            base, wid = t.read(0x0300009C, 32), t.read(0x030000A0, 16)
            for y in range(y0, y1 + 1):
                print("  clip %2d" % y, " ".join("%02X" % t.read(base + 2 * (y * wid + x), 16) for x in range(x0, x1 + 1)))
            continue
        elif k == "sprites":
            print("  sprites", sprites(t), flush=True)
            log.append(("sprites", sprites(t)))
            continue
        elif k == "fight":
            # fight:N[:K]  N frames: B (or K) 3 frames in every 12, facing the nearest live sprite with health, a line
            # every 60
            n, _, atk = v.partition(":")
            atk = atk or "B"
            for i in range(int(n)):
                sp = [z for z in sprites(t) if z["hp"]]
                kk = "none"
                if sp:
                    x = t.read(W.F_X, 16)
                    near = min(sp, key=lambda z: abs(z["x"] - x))
                    want = "RIGHT" if near["x"] > x else "LEFT"
                    face = t.read(0x03001256, 16)          # gSamusData.direction (+0x12)
                    if (want == "RIGHT") != bool(face & 0x10):
                        kk = want
                if (i // 3) % 4 == 0:
                    kk = atk if kk == "none" else kk + "+" + atk
                t.keys(kk)
                t.run(1)
                if i % 60 == 59:
                    st = state(t)
                    st["sprites"] = sprites(t)
                    log.append(("fight %d" % i, st))
                    print("  fight", i, st, flush=True)
            t.keys("none")
        elif k == "kite":
            # kite:N:ID[:LO,HI]  N frames against the live sprite of id ID (a secondary's id when it is one): face it;
            # while it is nearer than LO back-dash away from it (L, facing it); throw the red soul (UP+B) when it is
            # between LO and HI in front of him. A line every 60 frames.
            parts = v.split(":")
            n, sid = int(parts[0]), int(parts[1], 0)
            lo, hi = (int(z) for z in (parts[2] if len(parts) > 2 else "100,260").split(","))
            for i in range(n):
                tg = [z for z in sprites(t) if z["id"] == sid and z["hp"]]
                kk = "none"
                if os.environ.get("REFILL") and t.read(0x03006032, 16) < 12:     # round 3: his MP kept up
                    t.write(0x03006032, 16, 80)
                if tg and i % 2 == 0:
                    x = t.read(W.F_X, 16)
                    dx = tg[0]["x"] - x
                    face_r = bool(t.read(0x03001256, 16) & 0x10)
                    want_r = dx > 0
                    if face_r != want_r:
                        kk = "RIGHT" if want_r else "LEFT"
                    elif abs(dx) < lo:
                        kk = "L"
                    elif abs(dx) <= hi and (i // 2) % 6 == 0:
                        kk = "UP+B"
                t.keys(kk)
                t.run(1)
                if i % 60 == 59:
                    st = state(t)
                    st["sprites"] = [z for z in sprites(t) if z["hp"]]
                    st["mp"] = t.read(0x03006032, 16)
                    log.append(("kite %d" % i, st))
                    print("  kite", i, st, flush=True)
            t.keys("none")
        elif k == "ztrace":
            # ztrace:N[:K]  N frames holding K (default none): a line for every frame Zazabi (0x4B) is in a jump, fall or
            # landing pose: its pose, work3, y; the mouth-front part's (roomSlot 0) y, hitbox, contact kind; his y
            parts = v.split(":")
            t.keys(parts[1] if len(parts) > 1 else "none")
            for i in range(int(parts[0])):
                t.run(1)
                d = t.mem(0x03000140, 24 * 0x38)
                zs = [d[j * 0x38:(j + 1) * 0x38] for j in range(24) if d[j * 0x38] & 1 and d[j * 0x38 + 0x1D] == 0x4B
                      and not d[j * 0x38 + 0x34] & 0x80]
                if not zs:
                    continue
                z = zs[0]
                if z[0x24] not in (0x19, 0x1A, 0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x20):
                    continue
                ms = [d[j * 0x38:(j + 1) * 0x38] for j in range(24) if d[j * 0x38] & 1 and d[j * 0x38 + 0x1D] == 0x5A
                      and d[j * 0x38 + 0x34] & 0x80 and d[j * 0x38 + 0x1E] == 0]
                m = ms[0] if ms else bytes(0x38)
                s16 = lambda b, o: int.from_bytes(b[o:o + 2], "little", signed=True)
                print("  z f%d pose %02X w3 %d y %d x %d hp %d | mouth y %d x %d box %d..%d %d..%d ssc %d | him x %d y %d hp %d" % (
                    i, z[0x24], z[0x30], s16(z, 2), s16(z, 4), s16(z, 0x14), s16(m, 2), s16(m, 4), s16(m, 0xA),
                    s16(m, 0xC), s16(m, 0xE), s16(m, 0x10), m[0x25], t.read(W.F_X, 16), t.read(W.F_Y, 16),
                    t.read(SOMA_HP, 16)), flush=True)
            t.keys("none")
        elif k == "zfight":
            # zfight:N  N frames against Zazabi: while it falls with its mouth to be hit (pose 0x1B/0x1C, work3 0) get
            # under it and swing (B) once its mouth is within 60 px above his feet; otherwise keep 3 blocks from it.
            # Stops when Zazabi is gone. A line every 120 frames.
            for i in range(int(v)):
                d = t.mem(0x03000140, 24 * 0x38)
                zs = [d[j * 0x38:(j + 1) * 0x38] for j in range(24) if d[j * 0x38] & 1 and d[j * 0x38 + 0x1D] == 0x4B
                      and not d[j * 0x38 + 0x34] & 0x80]
                ms = [d[j * 0x38:(j + 1) * 0x38] for j in range(24) if d[j * 0x38] & 1 and d[j * 0x38 + 0x1D] == 0x5A
                      and d[j * 0x38 + 0x34] & 0x80 and d[j * 0x38 + 0x1E] == 0]
                if not zs:
                    print("  zfight: Zazabi gone at", i, state(t), flush=True)
                    break
                z = zs[0]
                zx = int.from_bytes(z[4:6], "little")
                x, y = t.read(W.F_X, 16), t.read(W.F_Y, 16)
                kk = "none"
                if z[0x24] in (0x1B, 0x1C) and z[0x30] == 0:
                    if abs(zx - x) > 24:
                        kk = "RIGHT" if zx > x else "LEFT"
                    my = int.from_bytes(ms[0][2:4], "little") if ms else 0
                    if ms and my >= y - 240 and i % 4 == 0:
                        kk = "B" if kk == "none" else kk + "+B"
                elif abs(zx - x) < 192:
                    kk = "LEFT" if zx > x else "RIGHT"
                    if x < 600 or x > 1700:
                        kk = "RIGHT" if x < 600 else "LEFT"
                t.keys(kk)
                t.run(1)
                if i % 120 == 119:
                    st = state(t)
                    st["z"] = [z[0x24], z[0x30], int.from_bytes(z[0x14:0x16], "little"), zx]
                    st["boss"] = [t.read(0x03006484, 16), t.read(0x03006486, 16)]
                    log.append(("zfight %d" % i, st))
                    print("  zfight", i, st, flush=True)
            t.keys("none")
        elif k == "until58":
            for _ in range(int(v)):
                t.run(1)
                if any(z["id"] == 58 and z["hp"] for z in sprites(t)):
                    break
        elif k == "sethp":
            # sethp:ID=HP  the health of each live sprite of id ID
            sid, _, hp = v.partition("=")
            for z in sprites(t):
                if z["id"] == int(sid):
                    t.write(0x03000140 + z["i"] * 0x38 + 0x14, 16, int(hp))
        elif k == "weap":
            d = t.mem(0x03006040, 0x2C)
            print("  weap", {"atk": d[2], "blocked": d[0x22 - 0x0] if False else d[34 - 0], "dealt": d[38] | d[39] << 8,
                             "lastDmg": d[35], "lastWeak": d[37], "kills": d[41]}, flush=True)
            continue
        elif k == "hold":
            # hold:X,Y,N  keep him at x, y for N frames (a poke every frame)
            x, y, n = (int(z, 0) for z in v.split(","))
            for _ in range(n):
                t.write(W.F_X, 16, x)
                t.write(W.F_Y, 16, y)
                t.run(1)
        elif k == "rd":
            # rd:ADDR/B  print a B-bit value
            a, _, bits = v.partition("/")
            print("  rd", v, hex(t.read(int(a, 0), int(bits or 8))), flush=True)
            continue
        elif k == "cmb":
            d = t.mem(0x03006200, 0x10)
            print("  cmb", {"soul": d[5], "thrown": d[9], "refused": d[10], "cost": d[12] | d[13] << 8,
                            "soulDealt": d[14] | d[15] << 8, "mp": t.read(0x03006032, 16),
                            "swingDealt": t.read(0x03006066, 16), "blocked": t.read(0x03006062, 8)}, flush=True)
            continue
        elif k == "equip":
            print("  equip", t.mem(0x03001310, 16).hex(), flush=True)
            continue
        elif k == "canary":
            # canary:set|check  lane B's IWRAM 0x03006480-0x030064FF (boss.c's state at its start excepted when check)
            if v == "set":
                for a in range(0x03006480, 0x03006500, 4):
                    t.write(a, 32, 0xC0DE0000 | (a & 0xFFFF))
            else:
                bad = [hex(a) for a in range(0x03006480, 0x03006500, 4) if t.read(a, 32) != 0xC0DE0000 | (a & 0xFFFF)]
                print("  canary changed:", bad, flush=True)
                log.append(("canary", bad))
            continue
        elif k == "boss":
            print("  boss", {"seen": t.read(0x03006480, 16), "refused": t.read(0x03006482, 16), "zHits": t.read(0x03006484, 16), "zMissed": t.read(0x03006486, 16), "bossHits": t.read(0x03006488, 16)}, flush=True)
            continue
        elif k == "warp":
            # warp:A/D  load area A's room through its door D (as a door does: gCurrentArea, gLastDoorUsed, then
            # gSubGameMode1 = SUB_GAME_MODE_LOADING_ROOM); waits until play resumes
            a, d = (int(z) for z in v.split("/"))
            t.write(AREA, 8, a)
            t.write(DOOR, 8, d)
            t.write(0x03004E0C, 16, 0)          # gDoorPositionStart
            t.write(0x03004E38, 16, 0)          # gSamusDoorPositionOffset
            t.write(F_SUB, 16, 3)
            for _ in range(400):
                t.run(1)
                if t.read(F_SUB, 16) == 2 and t.read(AREA, 8) == a:
                    break
            t.run(10)
        elif k == "poke":
            x, y = (int(z, 0) for z in v.split(","))
            t.write(W.F_X, 16, x)
            t.write(W.F_Y, 16, y)
            t.run(1)
        elif k == "w":
            a, _, rest = v.partition("=")
            val, _, bits = rest.partition("/")
            t.write(int(a, 0), int(bits or 8), int(val, 0))
        elif k == "watch":
            prev = None
            for _ in range(int(v)):
                t.run(1)
                st = state(t)
                key = (st["ar"], st["mode"], st["sub"], st["pose"], st["ev"])
                if key != prev:
                    log.append(("watch", st))
                    print("  watch", st, flush=True)
                    prev = key
            continue
        elif k == "mash":
            kk, _, n = v.partition(":")
            prev = None
            for i in range(int(n)):
                t.keys(kk)
                t.run(3)
                t.keys("none")
                t.run(9)
                st = state(t)
                key = (st["ar"], st["mode"], st["sub"], st["pose"], st["ev"])
                if key != prev:
                    log.append(("mash %d" % i, st))
                    print("  mash", i, st, flush=True)
                    prev = key
            continue
        else:
            last = k
            t.keys(k)
            t.run(int(v))
            t.keys("none")
        st = state(t)
        log.append((s, st))
        print(s, st, flush=True)


def main():
    tag, steps = sys.argv[1], sys.argv[2:]
    defines = [d for d in os.environ.get("DEFINES", "").split(",") if d]
    C.set_out(os.path.join(TOOLS, "..", "build", "soma-bosses"))      # round 3: not build/test, where a suite may run
    img, _ = build(tag, defines)
    out = os.path.join(TOOLS, "..", "build", "soma-bosses", tag)
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=int(os.environ.get("TIMEOUT", "150")))
    P, log = [], []
    p = AP.Play(t, P)
    try:
        res = to_station(t, p, P)
        print("station", json.dumps(res["release"]), state(t), flush=True)
        run_steps(t, p, out, steps, log)
    finally:
        t.close()
    json.dump(log, open(os.path.join(out, "log.json"), "w"), indent=1)
    print("problems", P)


if __name__ == "__main__":
    main()
