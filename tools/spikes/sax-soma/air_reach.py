#!/usr/bin/env python3
"""Lane S, the final playtest batch (docs/design/m12-sax-soma.md 17): the mirror's air moves against the screen (the
lead, 2026-11-21: "Mimic Soma has a habit of flying up really high offscreen and then dropping directly on the player
with an attack without warning, doing pretty unavoidable damage. Curb this behavior please").

    python3 tools/spikes/sax-soma/air_reach.py TAG [WEAPON] [FRAMES] [MUT]

The soma-sax checks' image and start (tools/emu_checks/soma_sax.py to_fight: New as SOMA, go mode, the Operations Deck,
the ledge, the floor), his ability souls all on (the lead's full save: back-dash, slide, Malphas, Kicker Skeleton, the
Hippogryph), WEAPON his weapon (Aria's index, default 39 Death's Sickle, the full save's best), his HP and the SA-X's
health kept up, FRAMES frames (default 1500); MUT a SOMA_MUT_* define built in (a mutation), or "-". The scenario is
AIR_SCEN (each run its own image folder, sax-air-<TAG>):
  floor     (default) a player on the arena's floor (row 29, y 1855): keeps 90-130 px from the mirror, and when it comes
            within 70 px (or every AIR_PERIOD frames) jumps over it, takes Malphas's second jump and every other time the
            Hippogryph.
  hippo     the same, his invincibility held, always the Hippogryph, and he walks to within 60 px first: the mirror
            chases him up (its Hippogryph after its double jump).
  kick      soma-sax-kick's rig: he stands on the floor and is put 100 px from it whenever it stands within 48 px (its kick
            plan: a jump toward him, its double jump at the top, the dive kick).
  platform  he stands on the left platform (row 18, 176 px over the floor), put back when knocked off.
  bat       his blue soul the Giant Bat: once it has landed he stands in the arena's column (blocks 23-26, open to the
            ceiling), R, UP AIR_BAT_UP frames (default 70, 2 px a frame), then hovers (the camera still): the mirror
            below jumps, double-jumps and takes its Hippogryph.
  hiskick   his own dive kick, the mirror frozen: jump, double jump, DOWN+A at its top; the frames to his landing.
AIR_SHOTS=N a screenshot every N frames; AIR_PICS=1 the top row of the mirror's picture in OBJ 0x200-0x23F every frame.
Every frame: the camera (gBg1X/YPosition), his place, the mirror's place, speed, state, attack clock and counters,
mirror.c struct Ma, life.c's hit count and cost. Writes build/sax-soma/air-<TAG>/log.jsonl, clip.txt (the room's
clipdata) and summary.json: the heights reached against the screen's top, every stretch its feet were over the top,
every hit on him, every kick and air swing it began (its place against the screen and him, the frames its whole body had
been on the screen before, the frames it held still first, the frames to a hit). Emulator only.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import soma_boss as B  # noqa: E402
from emu_checks import soma_sax as X  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

BG1 = 0x03001228                        # mf gBg1XPosition, gBg1YPosition (sub-pixels)
SAMUS = 0x03001244                      # mf gSamusData: +0x16 x, +0x18 y, +0x24.. draw distances
ABIL_ALL = 0x1F                         # soma.c +0x22: back-dash 1, slide 2, Malphas 4, Kicker Skeleton 8, Hippogryph 0x10
STATES = {0: "ground", 1: "air", 2: "attack", 3: "backdash", 4: "hurt", 5: "frozen", 6: "kick", 7: "breath", 8: "tell"}


class Bot:
    """His keys, a player fighting on the arena's floor (row 29, y 1855): he keeps 90-130 px from the mirror, walking;
    when it comes within 70 px (or every PERIOD frames) on the ground he jumps over it (A held 16 frames, toward it),
    takes Malphas's second jump at the top (A again, 8 frames) and, every other time, the Hippogryph after it (L).
    PERIOD from the environment AIR_PERIOD (default 150)."""
    PERIOD = int(os.environ.get("AIR_PERIOD", "150"))

    def __init__(self):
        self.k, self.n, self.d, self.last = 0, 0, "", 0
        self.always_hippo = os.environ.get("AIR_SCEN") == "hippo"

    def keys(self, i, hx, mx, grounded):
        d = mx - hx
        if self.k:
            self.k += 1
            k = self.k
            if k <= 16:
                return "A" + self.d
            if k <= 20:
                return "none"
            if k <= 28:
                return "A" + self.d
            if k == 34 and (self.n & 1 or self.always_hippo):
                return "L"
            if k > 40 and grounded:
                self.k = 0
                self.last = i
            return "none"
        if grounded and i - self.last > 20 and (abs(d) < 70 * 4 or i - self.last > self.PERIOD):
            self.k, self.n, self.d = 1, self.n + 1, ("+RIGHT" if d > 0 else "+LEFT")
            return "A" + self.d
        if abs(d) > (60 if self.always_hippo else 130) * 4:
            return "RIGHT" if d > 0 else "LEFT"
        if abs(d) < 90 * 4 and not self.always_hippo:
            return "LEFT" if d > 0 else "RIGHT"
        return "none"


GIANT_BAT = 2                           # the blue soul's byte (combat.c struct Guard +1)
COLUMN = (1600, 1855)                   # the arena's column (blocks 23-26: open from the floor to the ceiling)
BAT_UP = int(os.environ.get("AIR_BAT_UP", "70"))    # frames of UP as the bat (2 px a frame)
PLATFORM = (944, 1151)                  # the arena's left platform (row 18, blocks 11-14): his feet on it, at its right end


PICS = int(os.environ.get("AIR_PICS", "0"))    # record the picture's top row every frame


SHOTS = int(os.environ.get("AIR_SHOTS", "0"))   # a screenshot every SHOTS frames (0 none)


def his_kicks(t):
    """His own dive kick (souls.c, Aria's), the mirror frozen (its freeze timer): on the floor he jumps (A held 16 frames),
    takes the double jump (A again) and, when its rise ends (his vertical speed 0 or more), presses DOWN+A toward the
    middle: the frames from the kick's first frame to his landing, and the height it began at. Twice: the double jump
    with A held 8 and 14 frames."""
    out = []
    s = X.sax(t)
    for hold in (8, 14):
        t.write(B.F_X, 16, X.FLOOR[0])
        t.write(B.F_Y, 16, X.FLOOR[1])
        for i in range(90):
            if s:
                t.write(B.SPRITES + 0x38 * s["i"] + 0x32, 8, 0xF0)
            t.write(X.HERO_INV, 8, 30)
            t.run(1)
        seq = ["A"] * 16 + ["none"] * 4 + ["A"] * hold
        rec, k0 = None, t.read(0x030065DF, 8)
        for i in range(160):
            if s:
                t.write(B.SPRITES + 0x38 * s["i"] + 0x32, 8, 0xF0)
            t.write(X.HERO_INV, 8, 30)
            vy = struct.unpack("<i", bytes(t.mem(0x03006010, 4)))[0]
            if i < len(seq):
                k = seq[i]
            elif rec is None and vy >= 0:
                k = "DOWN+A+RIGHT"
            else:
                k = "none"
            t.keys(k)
            t.run(1)
            if rec is None and t.read(0x030065DF, 8) != k0:
                rec = {"frame": i, "y": t.read(B.F_Y, 16), "above_floor_px": (X.FLOOR[1] - t.read(B.F_Y, 16)) / 4}
            if rec is not None and t.read(0x03006002, 8):
                rec["land_after"] = i - rec["frame"]
                break
        out.append({"dj_hold": hold, "kick": rec})
    t.keys("none")
    return out


def pic_top(t):
    """The topmost picture row (0-63) of the mirror's frame in OBJ 0x200-0x23F that has a pixel (mirror.c's layout: row
    r of the 64 x 64 picture, 8 px, in tile row 16 + (r & 1), columns 8 (r >> 1) on); 64 none."""
    v = bytes(t.mem(0x06010000 + 0x200 * 32, 64 * 32))
    for r in range(8):
        base = 32 * (r & 1) + 8 * (r >> 1)
        for py in range(8):
            if any(v[(base + c) * 32 + 4 * py:(base + c) * 32 + 4 * py + 4] != b"\0\0\0\0" for c in range(8)):
                return 8 * r + py
    return 64


def clip_dump(t, out):
    """The room's clipdata (as probe.py reads it): '.' air, '#' solid, '+' other behaviour; row r is y 64 r."""
    bg = bytes(t.mem(0x03000084, 0x20))
    ptr = struct.unpack_from("<I", bg, 0x18)[0]
    w, h = struct.unpack_from("<HH", bg, 0x1C)
    beh = struct.unpack_from("<I", bytes(t.mem(0x03004DDC, 12)), 8)[0]
    clip = struct.unpack("<%dH" % (w * h), bytes(t.mem(ptr, 2 * w * h)))
    bmap = {c: t.read(beh + 2 * c, 16) for c in sorted(set(clip))}
    rows = ["".join("." if clip[y * w + x] == 0 else ("#" if bmap[clip[y * w + x]] == 0 else "+")
                    for x in range(w)) for y in range(h)]
    with open(os.path.join(out, "clip.txt"), "w") as f:
        f.write("\n".join("%2d %s" % (i, r) for i, r in enumerate(rows)))


def main():
    tag = sys.argv[1]
    scen = os.environ.get("AIR_SCEN", "floor")
    weapon = int(sys.argv[2]) if len(sys.argv) > 2 else 39
    frames = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
    mut = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "-" else None
    out = os.path.join(projconfig.BUILD, "sax-soma", "air-" + tag)
    os.makedirs(out, exist_ok=True)
    if os.path.exists(os.path.join(out, "log.jsonl")):
        os.remove(os.path.join(out, "log.jsonl"))
    sm = json.load(open(os.path.join(TOOLS, "..", "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json"))
    img, _ = C.build_variant("sax-air-" + tag, units="all", front_end=True, hero_screen=True,
                             hero_units=True, links=sm["links"], defines={mut: 1} if mut else None, **opts)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=170)
    P = []
    p = AP.Play(t, P)
    rows, summ = [], {"weapon": weapon, "frames": frames, "mut": mut}
    try:
        r = {}
        X.to_fight(t, p, P, lambda c, m, *a: None, r, weapon=weapon, abil=ABIL_ALL,
                   blue=GIANT_BAT if scen == "bat" else None)
        for i in range(300):
            t.run(1)
            if X.mh(t)["on"] == 1:
                break
        s = X.sax(t)
        summ["sax_slot"] = s and s["i"]
        clip_dump(t, out)
        summ["reach_px"] = struct.unpack("<h", bytes(t.mem(X.MIR + 0x48, 2)))[0] / 4
        summ["scenario"] = scen
        if scen == "hiskick":
            summ["his_kicks"] = his_kicks(t)
            print(json.dumps(summ, indent=1))
            return
        if scen == "bat":
            for i in range(300):                    # (until it has landed)
                t.write(X.HERO_INV, 8, 30)
                t.run(1)
                if t.read(X.MIR + 0x1E, 8):
                    break
        at = PLATFORM if scen == "platform" else COLUMN if scen == "bat" else X.FLOOR
        t.write(B.F_X, 16, at[0])
        t.write(B.F_Y, 16, at[1])
        bot, kk = Bot(), "none"
        f8 = t.read(X.F_FRAME8, 8)
        for i in range(frames):
            t.write(X.SOMA_HP, 16, 9999)
            if s:
                t.write(B.SPRITES + 0x38 * s["i"] + 0x14, 16, 350)
            if scen in ("floor", "hippo"):
                if scen == "hippo":
                    t.write(X.HERO_INV, 8, 30)                  # (his own moves never cut by its hits)
                    bot.PERIOD = 10 ** 6
                kk = bot.keys(i, t.read(B.F_X, 16), t.read(X.MIR + 0xC, 32) >> 8, t.read(0x03006002, 8))
            elif scen == "bat":
                # he stands 60 frames, R (the Giant Bat: Aria's 10 changing frames), UP held 70 frames (2 px a frame),
                # then he hovers; his MP and invincibility kept up (a hit ends the flight)
                t.write(X.HERO_INV, 8, 30)
                t.write(B.SOMA_MP, 16, 80)
                kk = "R" if i == 60 else "UP" if 75 <= i < 75 + BAT_UP else "none"
            else:
                kk = "none"
                if scen == "platform" and t.read(B.F_Y, 16) > PLATFORM[1] + 64 and t.read(0x03006002, 8):
                    t.write(B.F_X, 16, PLATFORM[0])         # (knocked off it: put back)
                    t.write(B.F_Y, 16, PLATFORM[1])
                if scen == "kick":
                    mxx = t.read(X.MIR + 0xC, 32) >> 8
                    if t.read(X.MIR + 0x1E, 8) and abs(mxx - t.read(B.F_X, 16)) < 48 * 4:
                        t.write(B.F_X, 16, mxx + 100 * 4 if mxx < X.MIDDLE else mxx - 100 * 4)
                        t.write(B.F_Y, 16, X.FLOOR[1])
            t.keys(kk)
            t.run(1)
            if SHOTS and i % SHOTS == 0:
                t.shot(os.path.join(out, "f%04d.png" % i))
            m = bytes(t.mem(X.MIR, 0x200))
            g = bytes(t.mem(BG1, 4))
            sd = bytes(t.mem(SAMUS, 0x2C))
            lf = bytes(t.mem(X.LIFE, 8))
            fc = t.read(X.F_FRAME8, 8)
            u16 = lambda b, o: b[o] | b[o + 1] << 8
            s16 = lambda b, o: struct.unpack_from("<h", b, o)[0]
            s32 = lambda o: struct.unpack_from("<i", m, o)[0]
            rows.append({
                "i": i, "ran": fc != f8, "keys": kk, "bgx": u16(g, 0), "bgy": u16(g, 2),
                "hx": u16(sd, 0x16), "hy": u16(sd, 0x18), "hdt": s16(sd, 0x26), "hdb": s16(sd, 0x2A),
                "mx": s32(0xC) >> 8, "my": s32(0x10) >> 8, "vx": s32(0x14), "vy": s32(0x18), "st": m[0xB],
                "gr": m[0x1E], "anim": m[0x20], "dj": m[0x25], "aHeld": m[0x26], "t": m[0x28], "kind": m[0x2A],
                "hippoUsed": m[0xAE], "hippoT": m[0xAF], "hippos": u16(m, 0xB0), "dbl": u16(m, 0x7C),
                "airSwings": u16(m, 0x7E), "swings": u16(m, 0x50), "swingHits": u16(m, 0x52), "kicks": m[0x1FE],
                "kickHits": m[0x1FF], "kickPlan": m[0xBD], "dkMay": m[0x1FC], "boxOn": m[0x70],
                "hits": lf[6], "cost": u16(lf, 4), "pic_top": pic_top(t) if PICS else None,
                "ma": list(bytes(t.mem(0x03006D34, 12)))})
            f8 = fc
        with open(os.path.join(out, "log.jsonl"), "w") as f:
            for q in rows:
                f.write(json.dumps(q) + "\n")
    finally:
        t.close()
    # ---- the summary ----
    floor = X.FLOOR[1]
    for q in rows:
        q["feet_sy"] = (q["my"] - q["bgy"]) // 4          # its feet on the screen, px from the top
        q["his_sy"] = (q["hy"] - q["bgy"]) // 4
        q["above_floor"] = (floor - q["my"]) // 4
    summ["camera_bgy"] = sorted({q["bgy"] for q in rows})[:3] + ["..."] + sorted({q["bgy"] for q in rows})[-3:]
    summ["his_feet_sy_on_floor"] = sorted({q["his_sy"] for q in rows if q["hy"] == floor})
    summ["highest_above_floor"] = max(q["above_floor"] for q in rows)
    summ["min_feet_sy"] = min(q["feet_sy"] for q in rows)
    off = [q for q in rows if q["feet_sy"] < 40]         # its head (about 40 px over its feet) above the screen's top
    summ["frames_head_off_top"] = len(off)
    summ["frames_all_off_top"] = len([q for q in rows if q["feet_sy"] < 0])
    summ["counts"] = {k: rows[-1][k] for k in ("hippos", "dbl", "airSwings", "swings", "swingHits", "kicks",
                                                  "kickHits")}
    # episodes off the top: from the frame its feet leave the screen's top to the frame they come back
    eps, cur = [], None
    for q in rows:
        if q["feet_sy"] < 0 and cur is None:
            cur = {"from": q["i"], "min_feet_sy": q["feet_sy"], "how": STATES.get(q["st"]), "hippo": q["hippoUsed"],
                   "dbl": q["dj"]}
        elif cur is not None:
            cur["min_feet_sy"] = min(cur["min_feet_sy"], q["feet_sy"])
            if q["feet_sy"] >= 0:
                cur["to"] = q["i"]
                eps.append(cur)
                cur = None
    summ["off_top_episodes"] = eps[:30]
    # every hit on him: what, from where, and how many frames its feet had been on the screen before the attack began
    hits = []
    for j in range(1, len(rows)):
        a, b = rows[j - 1], rows[j]
        if b["hits"] != a["hits"]:
            k = j
            while k > 0 and rows[k]["st"] == b["st"] and rows[k]["st"] in (2, 6):
                k -= 1
            begin = k + 1
            seen = 0
            k = begin - 1
            while k >= 0 and rows[k]["feet_sy"] >= 40:
                seen += 1
                k -= 1
            hits.append({"i": j, "what": STATES.get(b["st"]), "kind": b["kind"], "cost": b["cost"],
                         "above_him_px": (b["hy"] - b["my"]) // 4, "attack_began": begin,
                         "frames_attack": j - begin, "head_seen_before": seen,
                         "feet_sy_at_begin": rows[begin]["feet_sy"]})
    summ["hits"] = hits
    # every kick and air swing it began: where it was against the screen and him, how long its whole body (36 px over
    # its feet: BODY_TOP) had been on the screen before, the frames it held still first (a tell), the frames to a hit
    starts = []
    for j in range(1, len(rows)):
        a, b = rows[j - 1], rows[j]
        what = "kick" if b["kicks"] != a["kicks"] else "air_swing" if b["airSwings"] != a["airSwings"] else None
        if not what:
            continue
        seen, k = 0, j - 1
        while k >= 0 and rows[k]["feet_sy"] >= 36 and rows[k]["feet_sy"] <= 160:
            seen += 1
            k -= 1
        held, k = 0, j - 1
        while k >= 0 and rows[k]["st"] == 8:
            held += 1
            k -= 1
        hit = next((q["i"] - b["i"] for q in rows[j:j + 60] if q["hits"] != b["hits"]), None)
        starts.append({"i": b["i"], "what": what, "feet_sy": b["feet_sy"], "head_sy": b["feet_sy"] - 36,
                       "above_his_feet_px": (b["hy"] - b["my"]) // 4, "seen_before": seen, "tell": held,
                       "hit_after": hit})
    summ["attack_starts"] = starts
    with open(os.path.join(out, "summary.json"), "w") as f:
        json.dump(summ, f, indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
