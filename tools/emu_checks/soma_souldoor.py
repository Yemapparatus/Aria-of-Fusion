"""His souls at a door, as Aria's souls at its doors (docs/design/m8-soma-engine-r3.md 2; the lead, 2026-11-18: "Slime
persists in the same place after a door transition").

The reference is the game: the same Soma does the same trials (four, six since round 5) in the castle (Aria's own code, through the left
door of the Dance Hall's transition room 03-23 into 03-13, an ordinary door in this image's links) and on the station
(the Soma unit, through Sector 1's save room's left hatch into room 21), in one tracer session on one image (front end
with the hero question, both hero units, the test unit hero-probe for the hand-overs). The castle is held to what the
station was built from (tools/spikes/soma-mode/soul_door.py): if Aria did not do it, the check fails as well.

Trials (in each world: a hand-over to the room, the soul given and equipped in his player block, MP 400):
  slime       the Slime thrown (in the castle facing the door, held 20 px ahead of him by writing its x while he walks,
              so that it meets the door with him; on the station facing away from the hatch, so that it bounces about
              the save room behind him), then LEFT through the door.
              Castle: the Slime's entity is alive on the last frame of play in 03-23; its trail's entity is gone from
              the transition's second frame; the Slime is not drawn (its +0x59 bit 2) from then on; it is gone on the
              first frame of play in 03-13.
              Station: the Slime out on the last frame of play in the save room; nothing of a soul in OAM (OBJ tiles
              0x80-0xBF, the souls' and the numbers') from the transition's third frame to the end; on the first frame
              of play in room 21 and the 30 after: no Slime in combat.c's table, no trail.
  spear       the Winged Skeleton's spear thrown facing the door and held 20 px ahead of him on the floor (stopped) by
              writing its place while he walks; LEFT through.
              Castle: its entities live on into 03-13 and keep their offset from him across the room change (Aria
              shifts them with the screen). Station: on the first frame after the room change the spear is still out and
              its offset from him is the same, to the 1/1024 px, as on the last frame of play in the save room.
  mandragora  Mandragora thrown facing the door; LEFT through at once.
              Castle: alive on the last frame of play in 03-23, gone on the first in 03-13. Station: the same.
  buer        Buer switched on (R), 30 frames, then LEFT through. (Until round 4 a damage number was also kept alive
              on the station while he walked to the hatch; the station has no numbers since: m8-soma-engine-r4.md 3.)
              Castle: Buer's entity and its two wheels live on into 03-13; the flames (entities of slot 0x49 on, made
              while Buer was out) are gone on the first frame of play there. Station: Buer still out on the first
              frame of play in room 21 and its wheels drawn on the frames after; on the first frame after the room change
              no flame but the wheels' new ones (within 48 px of him).

  bone        (round 5, m8-soma-engine-r5.md 3.1) the Skeleton's bone (the shared thrower, red soul byte 3) thrown
              facing the door; LEFT through at once. Castle: the thrower's entity alive on the last frame of play in
              03-23 and gone on the first in 03-13 (measured: every variant of the thrower, and the Skull Archer, ends
              so). Station: the bone (struct Spear +0 = 0x11) out before the hatch, none on the first frame his souls
              were moved into room 21.
  axe         (round 5) the Axe Armor's axe (byte 5) thrown facing the door; in the castle held 20 px ahead of him as the
              spear (else it flies off the room's edge and ends 48 px off the screen before he gets there). Castle: its
              entity lives on into 03-13 (measured: the Killer Fish and Siren too). Station: the axe (0x14) out on both
              sides.

soma-souldoor (vanilla Fusion base), soma-souldoor-mars-demo (the MARS demo base; skipped without it).
Mutations (SOMA_SOULDOOR_MUTATE, a build define of the unit; the check must fail):
  none   SOMA_MUT_SOULS_DOOR: the station as before (the souls drawn through the door and going on in the new room)
  on     SOMA_MUT_SOULS_DOOR_ON: every red soul but the Slime and Mandragora goes on, as before round 5 (bone fails)
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os

from . import _common as C
from . import frontend_common as F
from . import soma_visitor as V
import layout

GS_IN_GAME = 4
ENT, SLOT, NSLOT = 0x020004E4, 0x84, 0xE0      # Aria's entities (slot 0 the player)
A_ROOM, A_MODE = 0x02000088, 0x02000064         # Aria: the room's pointer; the game's sub-mode (1 in play)
PB = V.ARIA_PLAYER
A_MP = PB + 0x20
CASTLE, SAVE_ROOM = 0x8001, 0x0003
F_SUB, F_AREA, F_ROOM = 0x03000BE0, 0x0300002C, 0x0300002D
SAVE_ROOM_NO, ROOM21 = 19, 21
SOMA_S = 0x03006000
S_X, S_Y = SOMA_S + 4, SOMA_S + 8
CMB = 0x03006200                  # combat.c struct Cmb: +0x28 the six thrown souls (0x18 each)
TRAIL, GUARD, FLAMES, NUMS = 0x03006398, 0x030061C4, 0x03006490, 0x030064E0
DOOR = 0x030067C4                 # combat.c struct Door (m8-soma-engine-r3 2)
SL_ON, MD_ON = 3, 4
RED = {"spear": 1, "slime": 32, "mandragora": 38, "bone": 3, "axe": 5}     # Aria's equipped bytes (bone: the Skeleton)
BONE_ON, AXE_ON = 0x11, 0x14      # struct Spear +0 of the Skeleton's bone (souls.c SO_BONE), the axe (reds.c K_AXE)
BUER = 4
BU_TILE = 0x86
PX = 1024
# Aria routines (vanilla; cvaos asm code_080211F0.s, read): the Slime, its trail, Buer, its wheels, Mandragora.
FNS = {"slime": 0x0802CFC4, "trail": 0x0802CD6C, "buer": 0x0802FF40, "wheel": 0x0802FDE4, "mandragora": 0x0802AD78,
       "thrower": 0x08025784, "axe": 0x08024274}     # round 5: the shared thrower, SkillAxeArmorUse (m8-soma-souls.md 1, 7)
MUTATIONS = {"none": "SOMA_MUT_SOULS_DOOR", "on": "SOMA_MUT_SOULS_DOOR_ON"}
TRIALS = ("slime", "spear", "mandragora", "buer", "bone", "axe")


def s32(b, o):
    return int.from_bytes(b[o:o + 4], "little", signed=True)


def aria_ents(t):
    m = bytes(t.mem(ENT, NSLOT * SLOT))
    out = {}
    for i in range(1, NSLOT):
        b = m[i * SLOT:(i + 1) * SLOT]
        u = int.from_bytes(b[0:4], "little")
        if u:
            out[i] = {"upd": u, "x": s32(b, 0x40), "y": s32(b, 0x44), "drawn": bool(b[0x59] & 4)}
    return out


def soul_oam(t):
    """Visible OAM entries using the souls' and the numbers' OBJ tiles (0x80-0xBF): (tile, x, y)."""
    oam = bytes(t.mem(0x07000000, 128 * 8))
    out = []
    for i in range(128):
        a0, a1, a2 = (int.from_bytes(oam[i * 8 + k:i * 8 + k + 2], "little") for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200:
            continue
        if 0x80 <= (a2 & 0x3FF) < 0xC0:
            out.append((a2 & 0x3FF, a1 & 0x1FF, a0 & 0xFF))
    return out


def station_row(t):
    c = bytes(t.mem(CMB + 0x28, 6 * 0x18))
    sp = [{"on": c[k * 0x18], "x": s32(c, k * 0x18 + 4), "y": s32(c, k * 0x18 + 8)} for k in range(6)]
    fl = bytes(t.mem(FLAMES + 0x14, 32))       # struct Flames f[4]: s16 x, y (world px), age, on
    nm = bytes(t.mem(NUMS, 24))
    return {"sub": t.read(F_SUB, 16), "area": t.read(F_AREA, 8), "room": t.read(F_ROOM, 8),
            "sx": t.read(S_X, 32) - (1 << 32) * (t.read(S_X, 32) >> 31), "sy": t.read(S_Y, 32) - (1 << 32) * (
                t.read(S_Y, 32) >> 31), "sp": sp, "trail": list(t.mem(TRAIL, 2)), "flames": [fl[8 * i + 5] for i in
                                                                                         range(4)],
            "flame_at": [(int.from_bytes(fl[8 * i:8 * i + 2], "little", signed=True),
                          int.from_bytes(fl[8 * i + 2:8 * i + 4], "little", signed=True)) for i in range(4)],
            "nums": [nm[8 * i + 6] for i in range(3)], "guard": t.read(GUARD, 8), "door": list(t.mem(DOOR, 4)),
            "oam": soul_oam(t), "svx": s32(bytes(t.mem(S_X + 8, 4)), 0)}


def run_check(img, out, want):
    lay = layout.load()
    fn = {k: lay.to_combined("aria", v) | 1 for k, v in FNS.items()}
    t = F.tracer(img, out)
    castle, station = {}, {}
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        F.key(t, "DOWN")
        t.keys("A")
        F.catch_entry(t, 40)
        t.keys("none")
        met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
        want(met, "Aria never reached play")
        t.run(20)
        block = bytearray(t.mem(PB, 0x190))

        def exit_to(to):
            for i, a in enumerate((V.NO_HERO, to & 0xFF, to >> 8)):
                t.write(F.BOX + 1 + i, 8, a)
            t.write(F.BOX + 15, 8, 0)
            t.write(F.BOX, 8, V.CMD_HERO_EXIT)
            return F.catch_entry(t, 60)

        def ax():
            return s32(bytes(t.mem(ENT + 0x40, 4)), 0)

        # ---------------- the castle (the reference)
        for name in TRIALS:
            aid = exit_to(CASTLE)
            t.run(5)
            met, _ = t.until(600, F.A_GS, 8, "==", GS_IN_GAME)
            want(aid == CASTLE and met, "castle %s: no hand-over to 03-23", name)
            t.run(60)
            if name in RED:
                t.write(PB + 0xC0 + RED[name] - 1, 8, 1)
                t.write(PB + 0x0D, 8, RED[name])
            else:
                t.write(PB + 0xF8 + BUER // 2, 8, t.read(PB + 0xF8 + BUER // 2, 8) | (1 << (4 * (BUER & 1))))
                t.write(PB + 0x0E, 8, BUER)
            t.write(A_MP + 4, 16, 400)
            t.write(A_MP, 16, 400)
            t.keys("LEFT")
            for _ in range(300):
                t.run(1)
                if ax() < (40 << 16):
                    break
            t.keys("none")
            t.run(20)
            room0 = t.read(A_ROOM)
            before = set(aria_ents(t))
            seq = ([("throw", "UP+B", 3), ("wait", "none", 2), ("walk", "LEFT", 300)] if name in RED else
                   [("on", "R", 2), ("wait", "none", 30), ("walk", "LEFT", 300)])
            rows, made, f = [], set(), 0
            for step, k, n in seq:
                t.keys(k)
                for _ in range(n):
                    if name in ("slime", "spear", "axe") and step == "walk" and t.read(A_MODE, 8) == 1 \
                            and t.read(A_ROOM) == room0:
                        px = ax()
                        for s in made:
                            if s < 0x49:
                                t.write(ENT + s * SLOT + 0x40, 32, (px - (20 << 16)) & 0xFFFFFFFF)
                    t.run(1)
                    f += 1
                    es = aria_ents(t)
                    if step != "walk":
                        made |= set(es) - before
                    rows.append({"f": f, "room": t.read(A_ROOM), "mode": t.read(A_MODE, 8), "px": ax(),
                                 "ents": {s: es[s] for s in made if s in es},
                                 "hi": {s: e["upd"] for s, e in es.items() if s >= 0x49}})
                    back = [r for r in rows if r["room"] != room0 and r["mode"] == 1]
                    if len(back) >= 10:
                        break
                if any(r["room"] != room0 and r["mode"] == 1 for r in rows) and len(
                        [r for r in rows if r["room"] != room0 and r["mode"] == 1]) >= 10:
                    break
            t.keys("none")
            castle[name] = {"room0": room0, "made": sorted(made), "rows": rows,
                            "fns": {s: es0["upd"] for r in rows[:5] for s, es0 in r["ents"].items()}}
        t.shot(os.path.join(out, "A-castle-end.png"))

        # ---------------- the station
        def to_save_room(soul):
            b = bytearray(block)
            if soul in RED:
                b[0x0D] = RED[soul]
                b[0xC0 + RED[soul] - 1] = 1
            else:
                b[0x0E] = BUER
                b[0xF8 + BUER // 2] |= 1 << (4 * (BUER & 1))
            rec = V.soma_record(bytes(b), 320, 400)
            for i in range(0, len(rec), 4):
                t.write(V.HBUF + i, 32, int.from_bytes(rec[i:i + 4], "little"))
            ok, box = F.probe(t, V.CMD_HERO_WRITE, V.SOMA)
            aid = exit_to(SAVE_ROOM)
            lit = None
            for f in range(600):
                t.run(1)
                if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                    lit = f
                    break
            t.run(30)
            return ok and box[4] == 1 and aid == SAVE_ROOM and lit is not None and t.read(SOMA_S, 8) == 1

        for name in TRIALS:
            want(to_save_room(name), "station %s: no arrival as Soma in the save room", name)
            want(t.read(F_ROOM, 8) == SAVE_ROOM_NO, "station %s: not in room %d", name, SAVE_ROOM_NO)
            t.write(SOMA_S + 0x32, 16, 400)
            for k, n in (("LEFT", 3), ("none", 10), ("B", 4), ("none", 60)):      # the hatch shot open
                t.keys(k)
                t.run(n)
            if name == "slime":
                seq = [("turn", "RIGHT", 2), ("stand", "none", 6), ("throw", "UP+B", 3), ("wait", "none", 30)]
            elif name in RED:
                seq = [("throw", "UP+B", 3), ("wait", "none", 2)]
            else:
                seq = [("on", "R", 2), ("wait", "none", 30)]
            seq.append(("walk", "LEFT", 400))
            rows, f, tail = [], 0, 0
            for step, k, n in seq:
                t.keys(k)
                for _ in range(n):
                    play_old = t.read(F_SUB, 16) == 2 and t.read(F_ROOM, 8) == SAVE_ROOM_NO
                    if step == "walk" and play_old and name == "spear":
                        sx, sy = t.read(S_X, 32), t.read(S_Y, 32)
                        for kk in range(6):
                            o = CMB + 0x28 + 0x18 * kk
                            if t.read(o, 8) in (1, 2):
                                t.write(o + 4, 32, (sx - 20 * PX) & 0xFFFFFFFF)
                                t.write(o + 8, 32, (sy - 2 * PX) & 0xFFFFFFFF)
                                t.write(o + 0x10, 32, (sx - 20 * PX) & 0xFFFFFFFF)
                                t.write(o + 0x14, 32, (sy - 2 * PX) & 0xFFFFFFFF)
                                t.write(o + 2, 8, 0)
                    t.run(1)
                    f += 1
                    r = station_row(t)
                    r.update(f=f, step=step)
                    rows.append(r)
                    if r["room"] == ROOM21 and r["sub"] == 2:
                        if tail == 0:
                            t.keys("none")      # (MARS's room 21 has a pit to the left: he stops once there)
                        tail += 1
                        if tail > 30:
                            break
                if tail > 30:
                    break
            t.keys("none")
            station[name] = rows
            t.shot(os.path.join(out, "B-station-%s.png" % name))
    finally:
        t.close()
    return castle, station, fn


def judge(castle, station, fn, want):
    res = {}
    # ---------------- the castle, held to the measurement
    for name, c in castle.items():
        rows, room0 = c["rows"], c["room0"]
        last_old = max((i for i, r in enumerate(rows) if r["room"] == room0 and r["mode"] == 1), default=None)
        first_new = next((i for i, r in enumerate(rows) if r["room"] != room0 and r["mode"] == 1), None)
        tr0 = next((i for i, r in enumerate(rows) if r["mode"] != 1), None)
        jump = next((i for i, r in enumerate(rows) if r["mode"] != 1 and abs(r["px"] - rows[tr0]["px"]) > (100 << 16)),
                    None) if tr0 is not None else None
        res["castle-" + name] = {"last_old": last_old, "first_new": first_new, "transition": tr0, "shifted": jump}
        if last_old is None or first_new is None or tr0 is None or jump is None:
            want(False, "castle %s: no room change through 03-23's left door (%r)", name, res["castle-" + name])
            continue
        a, b = rows[last_old]["ents"], rows[first_new]["ents"]
        fns = {s: e["upd"] for s, e in a.items()}
        if name == "slime":
            sl = [s for s, u in fns.items() if u == fn["slime"]]
            trl = [s for s, u in fns.items() if u == fn["trail"]]
            want(sl and trl, "castle slime: no Slime and trail out before the door (%r)", fns)
            want(not any(s in rows[tr0 + 1]["ents"] and rows[tr0 + 1]["ents"][s]["upd"] == fn["trail"] for s in trl),
                 "castle slime: the trail outlived the transition's second frame")
            want(not any(rows[i]["ents"].get(s, {}).get("drawn") and rows[i]["ents"][s]["upd"] == fn["slime"]
                         for i in range(tr0 + 1, first_new) for s in sl),
                 "castle slime: the Slime was drawn during the transition")
            want(not any(b.get(s, {}).get("upd") == fn["slime"] for s in sl),
                 "castle slime: the Slime lived on into 03-13 (the reference is not what the check was written for)")
        elif name == "spear":
            low = [s for s in a if s < 0x49]
            want(low, "castle spear: no spear out before the door")
            want(all(s in b and b[s]["upd"] == a[s]["upd"] for s in low),
                 "castle spear: the spear did not live on into 03-13 (the reference is not what the check was written "
                 "for)")
            pre, post = rows[jump - 1], rows[jump]
            for s in low:
                if s in pre["ents"] and s in post["ents"]:
                    want(pre["ents"][s]["x"] - pre["px"] == post["ents"][s]["x"] - post["px"],
                         "castle spear: slot %d's offset from him changed across the door", s)
        elif name == "mandragora":
            md = [s for s, u in fns.items() if u == fn["mandragora"]]
            want(md, "castle mandragora: no Mandragora out before the door")
            want(not any(b.get(s, {}).get("upd") == fn["mandragora"] for s in md),
                 "castle mandragora: Mandragora lived on into 03-13 (the reference is not what the check was written "
                 "for)")
        elif name in ("bone", "axe"):     # round 5 (m8-soma-engine-r5.md 3.1): the bone ends, the axe goes on
            k = fn["thrower" if name == "bone" else "axe"]
            ss = [s for s, u in fns.items() if u == k]
            want(ss, "castle %s: none out before the door (%r)", name, fns)
            on = any(b.get(s, {}).get("upd") == k for s in ss)
            want(ss and on == (name == "axe"), "castle %s: %s into 03-13 (the reference is not what the check was "
                 "written for)", name, "lived on" if on else "did not live on")
        elif name == "buer":
            bu = [s for s, u in fns.items() if u in (fn["buer"], fn["wheel"])]
            want(len(bu) == 3, "castle buer: not Buer and two wheels before the door (%r)", fns)
            want(all(b.get(s, {}).get("upd") == fns[s] for s in bu),
                 "castle buer: Buer or its wheels did not live on into 03-13")
            flame_fns = {r["ents"][s]["upd"] for r in rows[:last_old + 1] for s in r["ents"] if s >= 0x49}
            want(flame_fns, "castle buer: no flames seen before the door")
            want(not any(u in flame_fns for u in rows[first_new]["hi"].values()),
                 "castle buer: a flame lived on into 03-13")
    # ---------------- the station
    for name, rows in station.items():
        last_old = max((i for i, r in enumerate(rows) if r["room"] == SAVE_ROOM_NO and r["sub"] == 2), default=None)
        first_new = next((i for i, r in enumerate(rows) if r["room"] == ROOM21 and r["sub"] == 2), None)
        tr0 = next((i for i, r in enumerate(rows) if r["sub"] != 2), None)
        info = {"last_old": last_old, "first_new": first_new, "transition": tr0}
        res["station-" + name] = info
        if last_old is None or first_new is None or tr0 is None:
            want(False, "station %s: no room change through the save room's hatch into room 21 (%r)", name, info)
            continue
        a, b = rows[last_old], rows[first_new]
        drawn = [(r["f"], r["oam"]) for r in rows[tr0 + 2:first_new] if r["oam"]]
        info["drawn_in_transition"] = drawn[:4]
        want(not drawn, "station %s: a soul or number drawn during the door's transition: %r", name, drawn[:3])
        if name == "slime":
            want(any(s["on"] == SL_ON for s in a["sp"]), "station slime: no Slime out before the hatch")
            bad = [r["f"] for r in rows[first_new:] if any(s["on"] == SL_ON for s in r["sp"]) or any(r["trail"])]
            want(not bad, "station slime: a Slime or its trail in room 21 on frames %r", bad[:5])
            drawn_after = [(r["f"], r["oam"]) for r in rows[first_new:] if r["oam"]]
            want(not drawn_after, "station slime: soul tiles drawn in room 21: %r", drawn_after[:3])
            info["door"] = b["door"]
        elif name == "spear":
            # the first frame his souls were moved into room 21 (combat.c struct Door +1, set by the room change)
            b = next((r for r in rows[first_new:] if r["door"][1] == ROOM21), b)
            ks = [k for k in range(6) if a["sp"][k]["on"] in (1, 2)]
            want(ks, "station spear: no spear out before the hatch")
            for k in ks:
                want(b["sp"][k]["on"] in (1, 2), "station spear: spear %d did not live on into room 21", k)
                o0 = (a["sp"][k]["x"] - a["sx"], a["sp"][k]["y"] - a["sy"])
                # round 4 (m8-soma-engine-r4.md 4): his speed goes on through a door, so on that frame he also moves by
                # the speed he had (struct SomaState +0xC, kept); his place at the room change is his place less it
                o1 = (b["sp"][k]["x"] - (b["sx"] - a["svx"]), b["sp"][k]["y"] - b["sy"])
                info["offsets"] = [o0, o1]
                want(o0 == o1, "station spear: spear %d's offset from him %r before the hatch, %r after", k, o0, o1)
        elif name == "mandragora":
            want(any(s["on"] == MD_ON for s in a["sp"]), "station mandragora: no Mandragora out before the hatch")
            want(not any(s["on"] == MD_ON for r in rows[first_new:] for s in r["sp"]),
                 "station mandragora: Mandragora lived on into room 21")
        elif name in ("bone", "axe"):
            kind = BONE_ON if name == "bone" else AXE_ON
            c = next((r for r in rows[first_new:] if r["door"][1] == ROOM21), b)
            want(any(s["on"] == kind for s in a["sp"]), "station %s: none out before the hatch", name)
            on = any(s["on"] == kind for s in c["sp"])
            info["after"] = [s["on"] for s in c["sp"]]
            want(on == (name == "axe"), "station %s: %s into room 21, where Aria's %s", name,
                 "lived on" if on else "did not live on", "goes on" if name == "axe" else "ends")
        elif name == "buer":
            want(a["guard"] == 1 and b["guard"] == 1, "station buer: Buer not out on both sides of the hatch (%r, %r)",
                 a["guard"], b["guard"])
            want(any(a["flames"]) or any(any(r["flames"]) for r in rows[:last_old + 1]),
                 "station buer: no flames before the hatch")
            # the first frame his souls were moved into room 21: no number, and any flame one the wheels made there
            c = next((r for r in rows[tr0:] if r["door"][1] == ROOM21), b)
            far = [xy for on, xy in zip(c["flames"], c["flame_at"]) if on and (
                abs(xy[0] - (c["sx"] >> 10)) > 48 or abs(xy[1] - (c["sy"] >> 10)) > 64)]
            info["flames_first_step"] = [c["flames"], c["flame_at"], (c["sx"] >> 10, c["sy"] >> 10)]
            want(not far, "station buer: a flame of the save room in room 21 (%r)", far)
            wheels = [r["f"] for r in rows[first_new + 1:] if any(o[0] == BU_TILE for o in r["oam"])]
            want(len(wheels) >= 20, "station buer: its wheels not drawn in room 21 (%d frames)", len(wheels))
    return res


def soma_souldoor(check="soma-souldoor", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    mut = os.environ.get("SOMA_SOULDOOR_MUTATE", "")
    if mut and mut not in MUTATIONS:
        return False, {"problems": ["unknown SOMA_SOULDOOR_MUTATE %r" % mut]}
    name = "soma-souldoor" + C.base_suffix(base) + ("-mut-" + mut if mut else "")
    img, _ = C.build_variant(name, units="all", front_end=True, hero_screen=True, hero_units=True,
                             test_hooks="hero-probe", defines={MUTATIONS[mut]: 1} if mut else None,
                             **C.base_opts(base))
    res, problems = {"mutation": mut or None, "base": base or "vanilla"}, []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    castle, station, fn = run_check(img, out, want)
    res["judged"] = judge(castle, station, fn, want)
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    with open(os.path.join(out, "frames.json"), "w") as f:
        json.dump({"castle": {k: {kk: v for kk, v in c.items() if kk != "rows"} | {
            "rows": [{**r, "ents": {str(s): e for s, e in r["ents"].items()}} for r in c["rows"]]}
            for k, c in castle.items()}, "station": station}, f, default=str)
    return not problems, res


CHECKS = {"soma-souldoor": soma_souldoor,
          "soma-souldoor-mars-demo": lambda: soma_souldoor("soma-souldoor-mars-demo", "mars-demo")}
