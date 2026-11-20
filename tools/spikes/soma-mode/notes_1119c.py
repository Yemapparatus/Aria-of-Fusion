#!/usr/bin/env python3
"""soma-mode spike (research only): the lead's playtest notes of 2026-11-19 during the menu work
(docs/design/m8-soma-mode.md 58). Static reads of the user's ROMs (counts and figures printed, no ROM bytes written)
and tracer probes on the image the soma-fixes-1118 check builds (MARS base, the playtest options).

    python3 tools/spikes/soma-mode/notes_1119c.py rooms     # rooms whose sprite lists hold B.O.X., B.O.X. 2, the blue
                                                            # X and the Varia Core-X (Mega-X), each list and spriteset
    python3 tools/spikes/soma-mode/notes_1119c.py damage    # the contact damage of every enemy placed on the station,
                                                            # by area, against Aria's enemies' ATK by castle area, and
                                                            # what each rule costs him
"""
import os
import re
import statistics
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)

BASE = 0x08000000
ROOM_PTRS = 0x0879B8BC          # sAreaRoomEntryPointers
ROOMS = [87, 54, 61, 39, 48, 52, 41]
AREA = ["Main Deck", "Sector 1", "Sector 2", "Sector 3", "Sector 4", "Sector 5", "Sector 6"]
SPRITESETS = 0x0879ADD8         # sSpritesetPointers
P_STATS = 0x082E4D4C            # sPrimarySpriteStats, 7 u16 a sprite: health, damage, ...
S_STATS = 0x082E589E            # sSecondarySpriteStats, 4 u16: health, damage, ...
ARIA_ENEMIES = 0x080E9644       # Aria's enemy table, 0x24 B a record: +0x13 ATK (enemy_scale.py)
ARIA_BOSS = set(range(0x6A, 0x71)) | {0x0F, 0x21, 0x36, 0x3C, 0x45}
F_BOSS = ("ARACHNUS", "ZAZABI", "SERRIS", "YAKUZA", "NETTORI", "NIGHTMARE", "RIDLEY", "BOX", "SA_X", "CORE_X",
          "MEGA_X", "OMEGA", "NEO_RIDLEY", "BOILER", "ABILITY", "BEAM_CORE")


def enum(name):
    t = open(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h")).read()
    i = t.index("enum " + name)
    body = t[t.index("{", i) + 1:t.index("};", i)]
    out, v = {}, 0
    for line in body.splitlines():
        line = line.split("//")[0].strip().rstrip(",")
        m = re.match(r"(\w+)\s*(?:=\s*(\S+))?$", line)
        if not line or line.startswith("#") or not m:
            continue
        if m.group(2):
            v = int(m.group(2), 0)
        out[v] = m.group(1)
        v += 1
    return out


def fusion_rom():
    import fusion_base
    return fusion_base.rom("vanilla")


def lists(rom):
    """(area, room, which list, sprite ids) for every room's default and event sprite lists."""
    for a in range(7):
        for r in range(ROOMS[a]):
            e = struct.unpack_from("<I", rom, ROOM_PTRS - BASE + 4 * a)[0] - BASE + 0x3C * r
            for which, po, so in (("default", 0x20, 0x24), ("first", 0x28, 0x2C), ("second", 0x30, 0x34)):
                p = struct.unpack_from("<I", rom, e + po)[0]
                if not p:
                    continue
                data = p - BASE
                ss = struct.unpack_from("<I", rom, SPRITESETS - BASE + 4 * rom[e + so])[0] - BASE
                ids = []
                for i in range(24):
                    y, x, slot = rom[data + 3 * i: data + 3 * i + 3]
                    if y == 0xFF:
                        break
                    slot &= 0x7F
                    ids.append((rom[ss + 2 * ((slot - 1) % 16)] if slot > 0x10 else slot - 1, x, y))
                yield a, r, which, rom[e + so], ids


def rooms():
    rom = fusion_rom()
    names = enum("PrimarySpriteId")
    want = {k for k, v in names.items() if v in ("PSPRITE_BOX", "PSPRITE_BOX_2", "PSPRITE_BLUE_X",
                                                 "PSPRITE_VARIA_SUIT_ABILITY")}
    for a, r, which, ss, ids in lists(rom):
        hit = [(names.get(s, hex(s)), x, y) for s, x, y in ids if s in want]
        if hit:
            print("%-9s room %2d %-7s spriteset %3d: %s" % (AREA[a], r, which, ss, hit))


def aria_atk():
    """Aria's placed non-boss enemies' ATK by castle area (unique enemy kinds), by aria_doors' room walk."""
    sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
    import aria_doors
    A = aria_doors.Aria()
    per = {}
    for (sec, rm), hdr in sorted(A.rooms().items()):
        p, k = A.w(hdr + 0x14), 0
        while p and A.h(p) != 0x7FFF and k < 300:
            ty, sub = A.b[p - BASE + 5], A.b[p - BASE + 6]
            if ty == 1 and sub not in ARIA_BOSS:
                atk = A.b[ARIA_ENEMIES - BASE + 0x24 * sub + 0x13]
                if atk:
                    per.setdefault(sec, {})[sub] = atk
            p += 12
            k += 1
    return per


# The castle areas a station area stands for (exp_scale.py's groups: Fusion's vanilla order against Aria's areas).
GROUPS = {0: [0], 1: [1, 2], 2: [3, 4], 4: [5, 6], 3: [7], 6: [8, 9], 5: [10, 11]}


def fusion_damage(rom):
    """{area: {name: figure}}: each enemy kind placed in the area (any of a room's lists), bosses and figures of 1 or
    less left out, names that differ only by a trailing number (geron_missile_1, _2) counted once."""
    names = enum("PrimarySpriteId")
    per_area = {}
    for a, r, which, ss, ids in lists(rom):
        for s, x, y in ids:
            n = names.get(s, hex(s))
            if any(b in n for b in F_BOSS):
                continue
            hp, dmg = struct.unpack_from("<HH", rom, P_STATS - BASE + 14 * s)
            if hp == 0 or dmg <= 1:
                continue
            per_area.setdefault(a, {}).setdefault(re.sub(r"_\d+$", "", n.replace("PSPRITE_", "").lower()), dmg)
    return per_area


def rule_old(f, dfn):
    return max(1, 2 * f - dfn)


def rule_new(f, dfn, per16):
    return max(1, 2 * f * per16 // 16 - dfn)


def knot_atk16(f, k):
    """life.c aria_atk16: ATK x 16 for a Fusion figure f by an area's knots (F low, median, high; ATK low, median,
    high): proportional below the lowest and above the highest, straight lines between."""
    if f <= k[0]:
        return f * k[3] * 16 // k[0]
    if f <= k[1]:
        return k[3] * 16 + (f - k[0]) * (k[4] - k[3]) * 16 // max(1, k[1] - k[0])
    if f <= k[2]:
        return k[4] * 16 + (f - k[1]) * (k[5] - k[4]) * 16 // max(1, k[2] - k[1])
    return f * k[5] * 16 // k[2]


def rule_knots(f, dfn, k):
    return max(1, (2 * knot_atk16(f, k) + 8) // 16 - dfn)


def damage():
    rom = fusion_rom()
    per_area = fusion_damage(rom)
    aria = aria_atk()
    per16 = [0] * 7
    print("Fusion contact damage of the enemies placed, per area (unique kinds); the castle's ATK (its areas):")
    for a in (0, 1, 2, 4, 3, 6, 5):
        d = sorted(per_area[a].values())
        ca = sorted(v for g in GROUPS[a] for v in aria.get(g, {}).values())
        per16[a] = round(16 * statistics.median(ca) / statistics.median(d))
        print("  %-9s F n=%2d min %3d med %5.1f max %3d | castle ATK n=%2d min %3d med %5.1f max %3d | per16 %d" % (
            AREA[a], len(d), d[0], statistics.median(d), d[-1], len(ca), ca[0], statistics.median(ca), ca[-1],
            per16[a]))
        print("      ", ", ".join("%s %d" % kv for kv in sorted(per_area[a].items(), key=lambda kv: kv[1])))
    print("SOMA_DMG_IN_PER16 (by Fusion area):", per16)
    knots = []
    for a in range(7):
        d = sorted(per_area[a].values())
        ca = sorted(v for g in GROUPS[a] for v in aria.get(g, {}).values())
        knots.append((d[0], round(statistics.median(d)), d[-1], ca[0], round(statistics.median(ca)), ca[-1]))
    print("SOMA_DMG_IN_KNOTS (by Fusion area: F low, median, high, ATK low, median, high):", knots)
    for dfn in (11, 30, 60):
        print("DEF %d, the knots' rule: each kind's hit, per area" % dfn)
        for a in (0, 1, 2, 4, 3, 6, 5):
            print("  %-9s" % AREA[a], ", ".join("%s %d" % (n, rule_knots(f, dfn, knots[a])) for n, f in
                                                 sorted(per_area[a].items(), key=lambda kv: kv[1])))
        print("  blue X's whole drain (69): " + ", ".join("%s %d" % (AREA[a], rule_knots(69, dfn, knots[a]))
                                                           for a in (5, 6)))
    for dfn in (11, 30, 60):
        print("DEF %d: an area's lowest / median / highest kind: before (2F - DEF) | now (the knots) | the castle's own"
              " (2 ATK - DEF)" % dfn)
        for a in (0, 1, 2, 4, 3, 6, 5):
            d = sorted(per_area[a].values())
            ca = sorted(v for g in GROUPS[a] for v in aria.get(g, {}).values())
            m = d[len(d) // 2]
            print("  %-9s %4d %4d %4d | %4d %4d %4d | %4d %4d %4d" % (
                AREA[a], rule_old(d[0], dfn), rule_old(m, dfn), rule_old(d[-1], dfn),
                rule_knots(d[0], dfn, knots[a]), rule_knots(m, dfn, knots[a]), rule_knots(d[-1], dfn, knots[a]),
                rule_old(ca[0], dfn), rule_old(ca[len(ca) // 2], dfn), rule_old(ca[-1], dfn)))

# ---- tracer probes (the playtest image) ----

SPR = 0x03000140


def sprites(t, ids=None):
    out = []
    for i in range(24):
        s = bytes(t.mem(SPR + 0x38 * i, 0x38))
        if not s[0] & 1 or (ids and s[0x1D] not in ids):
            continue
        hb = [int.from_bytes(s[k:k + 2], "little", signed=True) for k in (0xA, 0xC, 0xE, 0x10)]
        out.append({"slot": i, "id": s[0x1D], "sec": bool(s[0x34] & 0x80), "rs": s[0x1E], "prim": s[0x23],
                     "x": s[4] | s[5] << 8, "y": s[2] | s[3] << 8, "hb": hb, "st": s[0] | s[1] << 8,
                     "props": s[0x34], "do": s[0x22], "hp": s[0x14] | s[0x15] << 8, "pose": s[0x24],
                     "isft": s[0x2C]})
    return out


def session(name, mut=""):
    from emu_checks import adventure_play as AP
    from emu_checks import soma_walker as SW
    from emu_checks.soma_quarantine_bay import build_image
    import sram_trace as T
    img, _ = build_image("p1119c-" + name + ("-" + mut if mut else ""), mut, {mut: mut} if mut else {}, "mars")
    out = os.path.join(ROOT, "build", "probe-1119c-" + name)
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp" + mut), timeout=110)
    P = []
    p = AP.Play(t, P)
    SW.to_station(t, p, P)
    return t, out, SW


def door_to(area, room):
    import fusion_base
    import fusion_doors
    rom = fusion_base.rom("mars")
    return next(d for d in fusion_doors.doors(rom, area) if d["room"] == room)["index"]


def box():
    """Sector 3 room 23 with gEventCounter at EVENT_TRIGGERED_BOX_RUMBLE (39): B.O.X.'s parts frame by frame."""
    ev = int(os.environ.get("EV", "39"))
    t, out, SW = session("box", os.environ.get("MUT", ""))
    try:
        t.write(0x03000B87, 8, ev)
        SW.warp(t, 3, door_to(3, 23))
        print("room", t.read(SW.AREA, 8), t.read(SW.ROOM, 8), "him", t.read(SW.F_X, 16), t.read(SW.F_Y, 16))
        last = None
        for f in range(int(os.environ.get("FRAMES", "600"))):
            t.run(1)
            ss = {s["rs"]: s for s in sprites(t, {0x62, 0x31})}
            c, br = ss.get(6), ss.get(7)
            row = (br and br["pose"], c and c["props"], c and c["hp"], br and bytes(t.mem(SPR + 0x38 * br["slot"] + 0x2D, 1))[0])
            if row != last:
                print(f, "brain pose %r centre props %r hp %r brain work0 %r" % row,
                      "centre", c and (c["x"], c["y"]), "covers", [(ss[k]["x"], ss[k]["y"]) for k in (0, 2) if k in ss])
                last = row
        t.shot(os.path.join(out, "box.png"))
    finally:
        t.close()


def swingblock():
    """Main Deck room 8, block 8: a shot block put at each spot ahead of him (cells dx, dy from his feet's cell), one
    swing (standing, crouched, in the air) each; frame by frame Aria's live box (weapons.c struct Ws), the stage-4 clip
    window (W.t) and the block's clip. WEAPON=n equips Aria's weapon n first (as soma-swing pokes it)."""
    from emu_checks.soma_fixes_1118 import clip_addr, walk_to, CLIP, REC
    t, out, SW = session("swingblock" + os.environ.get("WEAPON", ""), os.environ.get("MUT", ""))
    try:
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        walk_to(t, 8)
        t.keys("RIGHT"); t.run(1); t.keys("none"); t.run(10)
        w = int(os.environ.get("WEAPON", "-1"))
        if w >= 0:
            t.write(REC + 0x10 + 0x58 + w, 8, 1)
            t.write(REC + 0x10 + 0x0C, 8, w)
            t.write(0x03006040, 8, w)
            t.run(5)
        x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16)
        fx, fy = x // 64, (y - 4) // 64
        print("him", x, y, "cell", fx, fy, "weapon", t.read(0x03006040, 8))
        cases = []
        for stance in ("stand", "crouch", "air"):
            for dx in (1, 2):
                for dy in (0, -1, -2):
                    if not os.environ.get("ONLY") or os.environ["ONLY"] == "%s,%d,%d" % (stance, dx, dy):
                        cases.append((stance, dx, dy))
        for stance, dx, dy in cases:
            cell = (fx + dx, fy + dy)
            if stance != "air":
                t.write(clip_addr(t, *cell), 16, 0x50)
            if stance == "crouch":
                t.keys("DOWN"); t.run(12); t.keys("DOWN+B"); t.run(1); t.keys("DOWN")
            elif stance == "air":
                t.keys("A"); t.run(8)
                cell = (t.read(SW.F_X, 16) // 64 + dx, (t.read(SW.F_Y, 16) - 4) // 64 + dy)
                t.write(clip_addr(t, *cell), 16, 0x50)
                t.keys("A+B"); t.run(1); t.keys("A")
            else:
                t.keys("B"); t.run(1); t.keys("none")
            rows, broke = [], None
            for f in range(40):
                ws = bytes(t.mem(0x03006588, 12))
                act = ws[0]
                l, r, tp, b = [int.from_bytes(ws[4 + 2 * k:6 + 2 * k], "little", signed=True) for k in range(4)]
                over = act and l <= cell[0] * 64 + 63 and r >= cell[0] * 64 and tp <= cell[1] * 64 + 63 and b >= cell[1] * 64
                clip = t.read(clip_addr(t, *cell), 16)
                wt = t.read(0x03006040 + 0, 8)
                rows.append((f, act, over, t.read(0x03006043, 8), clip, t.read(0x03006068, 8), (l, r, tp, b)))
                if broke is None and clip != 0x50:
                    broke = f
                t.run(1)
                if f == 10 and stance == "air":
                    t.keys("none")
            t.keys("none"); t.run(40)
            first_over = next((r[0] for r in rows if r[2]), None)
            if os.environ.get("ONLY"):
                for r in rows[:30]:
                    print("   ", r, "cell", cell[0] * 64, cell[1] * 64)
            print("%-6s dx %d dy %2d  first overlap %s  broke %s  overlaps %d" % (
                stance, dx, dy, first_over, broke, sum(1 for r in rows if r[2])))
            t.write(clip_addr(t, *cell), 16, 0)
            walk_to(t, 8)
            t.keys("RIGHT"); t.run(1); t.keys("none"); t.run(10)
    finally:
        t.close()


def bluex():
    """A blue X spawned beside the hero in Main Deck room 8 (HERO=samus: New as SAMUS, no Varia; else Soma), RIGHT
    held: frame by frame his or her pose, x, Fusion's energy and lowHealth, his HP, the X's pose and the low-health
    sound's plays (Fusion's sound 0x8D through sound.c's counters are Soma's own; Fusion's are not counted here)."""
    from emu_checks import adventure_play as AP
    from emu_checks import heroes_play as H
    from emu_checks import soma_walker as SW
    from emu_checks.soma_quarantine_bay import build_image
    from emu_checks.samus_freeze import spawn
    import sram_trace as T
    hero = os.environ.get("HERO", "soma")
    mut = os.environ.get("MUT", "")
    img, _ = build_image("p1119c-bluex" + ("-" + mut if mut else ""), mut, {mut: mut} if mut else {}, "mars")
    out = os.path.join(ROOT, "build", "probe-1119c-bluex-" + hero)
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp" + mut), timeout=110)
    P = []
    pl = AP.Play(t, P)
    try:
        if hero == "samus":
            t.sram_load(b"\xff" * T.SRAM_SIZE)
            t.cmd("reset")
            H.new_game(pl, 0, P, "New as SAMUS")
            t.run(300)
        else:
            SW.to_station(t, pl, P)
        SW.warp(t, 0, door_to(0, 8))
        t.run(30)
        from emu_checks.soma_fixes_1118 import walk_to
        walk_to(t, 8)
        x, y = t.read(SW.F_X, 16), t.read(SW.F_Y, 16)
        print("hero", hero, "at", x, y, "energy", t.read(0x03001310, 16), "soma hp", t.read(0x03006030, 16),
              "low", t.read(0x0300131F, 8))
        if os.environ.get("EN0"):
            t.write(0x03001310, 16, int(os.environ["EN0"]))
        if os.environ.get("GAL"):
            t.write(0x03006391, 8, 1)               # struct Water +1: Galamoth on (combat.c sc_resolve's)
            t.write(0x03006030, 16, 200)
        slot = spawn(t, 0x74, y - 80, x + 120)
        t.keys(os.environ.get("KEYS", "RIGHT"))
        last = None
        for f in range(int(os.environ.get("FRAMES", "160"))):
            t.run(1)
            sp = bytes(t.mem(SPR + 0x38 * slot, 0x38))
            row = (t.read(0x03001245, 8), t.read(SW.F_X, 16), t.read(0x03001310, 16), t.read(0x0300131F, 8),
                   t.read(0x03006030, 16), sp[0x24], sp[0] & 1, t.read(0x03001249, 8), t.read(0x03006038, 8),
                   t.read(0x03006003, 8))
            if os.environ.get("GAL"):
                row = row + (sp[2] | sp[3] << 8, sp[4] | sp[5] << 8, t.read(0x0300131C, 8))
            if os.environ.get("EN0"):
                row = row + (t.read(0x03006360, 16), t.read(0x03006366, 16))
            if row != last:
                print(f, "pose %02x x %d energy %d low %d somaHP %d Xpose %02x Xon %d inv %d frozen %d knock %d" % row[:10],
                      row[10:])
                last = row
        t.keys("none")
        t.run(60)
        print("after: energy", t.read(0x03001310, 16), "low", t.read(0x0300131F, 8), "soma hp", t.read(0x03006030, 16))
    finally:
        t.close()


def lag():
    """MARS demo base (BASE=...), Main Deck room 8 (ROOM=area,room), DEFINE=name builds the unit with that define:
    Claimh Solais (Aria's weapon 25, WEAPON=...) swung standing and crouched; per
    emulator frame Fusion's frame counter (a main loop that missed a VBlank does not count it), the swing clock and the
    weapon's turned picture state (weapons.c struct Wd +8 frames drawn)."""
    from emu_checks import adventure_play as AP
    from emu_checks import soma_walker as SW
    from emu_checks.soma_quarantine_bay import build_image
    from emu_checks.soma_fixes_1118 import walk_to, REC
    import sram_trace as T
    base = os.environ.get("BASE", "mars-demo")
    tag = os.environ.get("TAG", "")
    define = os.environ.get("DEFINE", "")       # a unit define (m8-soma-weapons.md 18: SW_ROM, the loops as before)
    img, _ = build_image("p1119c-lag" + tag, "d" if define else "", {"d": define} if define else {}, base)
    out = os.path.join(ROOT, "build", "probe-1119c-lag" + tag)
    os.makedirs(out, exist_ok=True)
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=110)
    P = []
    p = AP.Play(t, P)
    try:
        SW.to_station(t, p, P)
        area, room = (int(v) for v in os.environ.get("ROOM", "0,8").split(","))
        SW.warp(t, area, door_to(area, room))
        t.run(30)
        if (area, room) == (0, 8):
            walk_to(t, 8)
        w = int(os.environ.get("WEAPON", "25"))
        t.write(REC + 0x10 + 0x58 + w, 8, 1)
        t.write(REC + 0x10 + 0x0C, 8, w)
        t.write(0x03006040, 8, w)
        t.run(5)
        for crouch in (False, True):
            if crouch:
                t.keys("DOWN"); t.run(12)
            t.keys("DOWN+B" if crouch else "B")
            fc0 = t.read(0x03000BE5, 8)
            rows = []
            for f in range(30):
                t.run(1)
                if f == 1:
                    t.keys("DOWN" if crouch else "none")
                fc = t.read(0x03000BE5, 8)
                rows.append(((fc - fc0) & 0xFF, t.read(0x0300601A, 8)))
            t.keys("none")
            t.run(40)
            lags = [i for i in range(1, len(rows)) if rows[i][0] == rows[i - 1][0]]
            print("crouch" if crouch else "stand", "lag frames at", lags, "rows", rows[:14])
    finally:
        t.close()


if __name__ == "__main__":
    {"rooms": rooms, "damage": damage, "box": box, "swingblock": swingblock, "bluex": bluex, "lag": lag}[sys.argv[1]]()
