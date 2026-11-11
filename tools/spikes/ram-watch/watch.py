#!/usr/bin/env python3
"""SP-08A / SP-08F: which 256-byte pages of EWRAM and IWRAM does an engine ever write? (research only)

    python3 tools/spikes/ram-watch/watch.py SESSION [--fill boot|play]   # one session, < 60 s wall time
    python3 tools/spikes/ram-watch/watch.py merge                        # union of all sessions -> map
    sessions: fusion-a fusion-b mars-a aria-a aria-b aria-c (see SESSIONS)

Method (the tracer, tools/sram_trace.py, which has no work-RAM watchdog): at the fill moment (after the engine's
start-up clear: "boot" = 30 frames after power-on, "play" = once the hero is controllable) every page of
EWRAM 0x02000000-0x0203FFFF and IWRAM 0x03000000-0x03007FFF whose 256 bytes are all zero is filled with an
address-dependent word pattern that is never zero. The session then plays a script; after every step the whole of
both RAMs is dumped and each filled page that no longer equals its pattern is marked written, with the step that
first touched it. A page that was not zero at the fill moment is counted as in use (conservative).

What it can miss (said in docs/design/port-ram-watch.md): a store of exactly the pattern value (practically
impossible); a page used only by code paths the script never reaches; a page the game reads without writing it
first (it would then read our pattern, not zero: the session would behave differently, which we watch for by
checking that each step still reaches its goal).

Outputs: build/ram-watch/<session>.json. Images are the user's ROMs (vanilla) and the MARS base image built by the
mars-base spike (build/mars-base/fusion-mars.gba); nothing is written into any ROM.
"""
import json
import os
import sys
import time

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "ram-watch")
PAGE = 0x100
REGIONS = [("ewram", 0x02000000, 0x40000), ("iwram", 0x03000000, 0x8000)]

# Fusion (mf decomp): gMainGameMode, gSubGameMode1, area, room, gEquipment.currentEnergy
F_MODE, F_SUB1, F_AREA, F_ROOM, F_ENERGY = 0x03000BDE, 0x03000BE0, 0x0300002C, 0x0300002D, 0x03001310
# Aria (as tools/emu_checks/_common.py): game state, input lock, menu state, room, HP, player update pointer
A_GS, A_LOCK, A_MENU, A_ROOM, A_HP, A_PUPD = 0x02000010, 0x0200001B, 0x02000064, 0x02000088, 0x0201327A, 0x020004E4
A_SECTOR_TABLE_LIT = 0x08001990       # vanilla literal holding Aria's sector table address
A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)


def pat(a):
    return (0x5EED0000 ^ ((a >> 2) & 0xFFFF)) | 0x01000000


class Watch:
    def __init__(self, t, name, write=True, fill_from=None):
        self.t, self.name, self.write = t, name, write
        self.fill_from = fill_from or {}   # region -> lowest address filled with the pattern (others: zero-watched)
        self.patterned = set()
        self.filled = {}      # page addr -> None (intact) or step label that first changed it
        self.inuse = set()    # pages not zero at the fill moment
        self.changed_inuse = {}
        self.prev = None
        self.steps = []

    def dump(self):
        out = {}
        for reg, base, n in REGIONS:
            p = os.path.join(OUT, "tmp-%s-%s.bin" % (self.name, reg))
            self.t.cmd("mem 0x%X %d %s" % (base, n, p))
            with open(p, "rb") as f:
                out[reg] = f.read()
            os.remove(p)
        return out

    def _writes(self, lines):
        for i in range(0, len(lines), 512):
            chunk = lines[i:i + 512]
            self.t.p.stdin.write("".join(chunk))
            self.t.p.stdin.flush()
            for _ in chunk:
                self.t._line()

    def fill(self):
        d = self.dump()
        lines = []
        for reg, base, n in REGIONS:
            b = d[reg]
            for o in range(0, n, PAGE):
                a = base + o
                if any(b[o:o + PAGE]):
                    self.inuse.add(a)
                else:
                    self.filled[a] = None
                    if a < self.fill_from.get(reg, base):
                        continue
                    self.patterned.add(a)
                    lines += ["write 0x%X 32 %d\n" % (w, pat(w)) for w in range(a, a + PAGE, 4)]
        if self.write:
            self._writes(lines)
        self.prev = self.dump()
        self.step("fill")

    def step(self, label, ok=True):
        d = self.dump()
        newly = 0
        for reg, base, n in REGIONS:
            b, pb = d[reg], self.prev[reg]
            for o in range(0, n, PAGE):
                a = base + o
                if a in self.filled:
                    if self.filled[a] is None:
                        pg = b[o:o + PAGE]
                        exp = (b"".join(pat(w).to_bytes(4, "little") for w in range(a, a + PAGE, 4))
                               if self.write and a in self.patterned else bytes(PAGE))
                        if pg != exp:
                            self.filled[a] = label
                            newly += 1
                elif a not in self.changed_inuse and b[o:o + PAGE] != pb[o:o + PAGE]:
                    self.changed_inuse[a] = label
        self.prev = d
        try:
            os.makedirs(os.path.join(OUT, "shots"), exist_ok=True)
            self.t.shot(os.path.join(OUT, "shots", "%s-%02d-%s.png" % (self.name, len(self.steps), label)))
        except Exception:  # noqa: BLE001
            pass
        intact = sum(1 for v in self.filled.values() if v is None)
        self.steps.append({"step": label, "ok": bool(ok), "frame": self.t.frame(), "newly_written": newly,
                           "filled_intact": intact})
        print("%-28s ok=%-5s frame=%-6d new=%-4d intact=%d" % (label, ok, self.t.frame(), newly, intact), flush=True)

    def result(self, extra=None):
        r = {"session": self.name, "steps": self.steps,
             "pages": {"0x%08X" % a: ("inuse" if a in self.inuse else (self.filled[a] or "intact"))
                       for a in sorted(set(self.inuse) | set(self.filled))},
             "inuse_changed": {"0x%08X" % a: v for a, v in sorted(self.changed_inuse.items())}}
        if extra:
            r.update(extra)
        return r


# ------------------------------------------------------------------ Fusion

def f_in_play(t):
    return t.read(F_MODE, 16) == 1 and t.read(F_SUB1, 16) == 2


def f_new_game(t, limit=40000):
    t.run(240)
    for k in ["START"] + ["A"] * 5:
        t.press(k, 4, 60)
    while t.frame() < limit and not f_in_play(t):
        t.press("A", 2, 8)
    t.run(60)
    return f_in_play(t)


def f_where(t):
    return (t.read(F_AREA, 8), t.read(F_ROOM, 8))


def f_walk(t, key, frames, jump=True):
    """Hold a direction for `frames`, jumping now and then. Returns the rooms seen."""
    seen = []
    end = t.frame() + frames
    while t.frame() < end:
        t.keys(key + ("+A" if jump and (t.frame() // 40) % 3 == 0 else ""))
        t.run(10)
        w = f_where(t)
        if not seen or seen[-1] != w:
            seen.append(w)
    t.keys("none")
    return seen


def fusion_session(t, w, fill_at, which):
    rooms = []
    if which == "demo":
        # title attract demos: each loads a room of another area with its sprites (no input)
        t.run(900)                  # title screen up (a fill at frame 30 freezes Fusion's start-up: see the doc)
        w.fill()
        for i in range(8):
            t.run(3000)
            rooms.append(f_where(t))
            w.step("title-idle-%d" % i, True)
        return {"rooms": sorted(set("%d-%d" % r for r in rooms))}
    if fill_at == "boot":
        t.run(30)
        w.fill()
    ok = f_new_game(t)
    rooms.append(f_where(t))
    if fill_at == "play":
        w.fill()
    w.step("new-game-in-play", ok)
    for key, n in (("LEFT", 500), ("RIGHT", 900), ("LEFT", 900), ("RIGHT", 600)):
        rooms += f_walk(t, key, n)
        w.step("walk-%s" % key.lower(), f_in_play(t))
    t.press("START", 4, 90)                         # pause: Fusion's pause screen is the map
    w.step("pause-map", t.read(F_MODE, 16) != 1 or not f_in_play(t))
    for _ in range(3):
        t.press("R", 4, 40)                         # status screen / other pages
    w.step("pause-pages")
    for i in range(30):
        if f_in_play(t):
            break
        t.press("START" if i % 2 == 0 else "B", 4, 60)
    t.run(60)
    w.step("unpause", f_in_play(t))
    if which == "b":
        # death: energy to 1, then walk into whatever is there; then poke 0 if still alive
        t.write(F_ENERGY, 16, 1)
        rooms += f_walk(t, "RIGHT", 300)
        if f_in_play(t):
            t.write(F_ENERGY, 16, 0)
            t.run(120)
        t.run(600)
        for _ in range(20):
            t.press("A", 2, 30)
        w.step("death", not f_in_play(t) or t.read(F_ENERGY, 16) > 1)
    return {"rooms": sorted(set("%d-%d" % r for r in rooms))}


# ------------------------------------------------------------------ Aria

def a_in_control(t):
    return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0
            and t.read(A_PUPD) != 0 and t.read(A_HP, 16) > 0)


def a_wait_control(t, maxf=12000):
    spent = 0
    while spent < maxf:
        if a_in_control(t):
            t.run(60)
            if a_in_control(t):
                return True
            continue
        t.press("B", 4, 30) if t.read(A_MENU, 8) == 6 else t.press("A", 2, 10)
        spent += 34
    return False


def a_new_game(t):
    t.until(3000, A_GS, 8, "==", 1)
    t.until(3000, A_LOCK, 8, "==", 0)
    t.run(120)
    for _ in range(40):
        if t.read(A_GS, 8) == 2:
            break
        t.press("A", 4, 30)
    t.press("A", 4, 40)
    t.press("A", 4, 40)
    for _ in range(6):
        t.press("START", 4, 40)
        if t.until(300, A_GS, 8, "==", 4)[0]:
            break
        t.press("A", 4, 40)
    return a_wait_control(t)


def a_goto(t, sector, room):
    """Enter a room through Aria's room-change request (the save spike's method)."""
    sect = t.read(A_SECTOR_TABLE_LIT)
    ptr = t.read(t.read(sect + sector * 4) + room * 4)
    t.write(A_ROOM_REQ[0], 32, ptr)
    t.write(A_ROOM_REQ[1], 32, 0)
    t.write(A_ROOM_REQ[2], 32, 0x60 | (0x80 << 16))
    t.write(A_MENU + 1, 8, 0)
    t.write(A_MENU, 8, 8)
    entered, _ = t.until(600, A_ROOM, 32, "==", ptr)
    return entered and a_wait_control(t, 1200)


def a_walk(t, key, frames):
    rooms = set()
    end = t.frame() + frames
    while t.frame() < end:
        t.keys(key + ("+A" if (t.frame() // 30) % 3 == 0 else "") + ("+B" if (t.frame() // 20) % 4 == 0 else ""))
        t.run(10)
        rooms.add(t.read(A_ROOM))
    t.keys("none")
    return rooms


def a_statue_save(t):
    ok = a_goto(t, 0, 14)
    t.keys("RIGHT")
    t.run(16)
    t.keys("none")
    t.run(30)
    t.press("UP", 4, 20)
    for _ in range(12):
        t.run(30)
        if t.read(A_LOCK, 8) != 0:
            t.press("A", 4, 20)
    return ok and a_wait_control(t, 1200)


def aria_session(t, w, fill_at, which):
    rooms = set()
    if fill_at == "boot":
        t.run(30)
        w.fill()
    ok = a_new_game(t)
    if fill_at == "play":
        w.fill()
    w.step("new-game-in-control", ok)
    rooms |= a_walk(t, "RIGHT", 900)
    w.step("walk-right", a_in_control(t))
    rooms |= a_walk(t, "LEFT", 600)
    w.step("walk-left", a_in_control(t))
    t.press("START", 4, 90)                          # pause menu
    for k in ("DOWN", "A", "B", "DOWN", "A", "B", "B"):
        t.press(k, 4, 40)
    t.press("START", 4, 60)
    w.step("pause-menu", a_wait_control(t, 600))
    t.press("SELECT", 4, 90)                         # full map
    t.press("SELECT", 4, 60)
    t.press("B", 4, 60)
    w.step("map", a_wait_control(t, 600))
    if which == "a":
        w.step("statue-save", a_statue_save(t))
        for sec, rm in ((1, 0), (2, 0), (3, 0)):
            w.step("area-load-%d-%d" % (sec, rm), a_goto(t, sec, rm))
            rooms |= a_walk(t, "RIGHT", 300)
    elif which == "b":
        for sec, rm in ((4, 0), (5, 0)):
            w.step("area-load-%d-%d" % (sec, rm), a_goto(t, sec, rm))
            rooms |= a_walk(t, "LEFT", 300)
        t.write(A_HP, 16, 1)
        rooms |= a_walk(t, "RIGHT", 400)
        if a_in_control(t):
            t.write(A_HP, 16, 0)
            t.run(60)
        t.run(600)
        w.step("death", t.read(A_HP, 16) == 0 or not a_in_control(t))
        for _ in range(15):
            t.press("A", 4, 40)
        w.step("after-death")
    elif which == "boss":
        # boss rooms (sector:room from the lead's Aria knowledge base, section 6.1): the biggest sprite loads
        for sec, rm in ((0, 10), (1, 6), (2, 15), (3, 19), (4, 11)):
            w.step("boss-%d-%d" % (sec, rm), a_goto(t, sec, rm))
            rooms |= a_walk(t, "RIGHT", 500)
            w.step("boss-%d-%d-fight" % (sec, rm), True)
    elif which == "c":
        for sec, rm in ((9, 0), (10, 0), (0, 1), (0, 5), (1, 5), (2, 5)):
            w.step("area-load-%d-%d" % (sec, rm), a_goto(t, sec, rm))
            rooms |= a_walk(t, "RIGHT", 250)
    return {"rooms": sorted("0x%08X" % r for r in rooms)}


SESSIONS = {
    "fusion-a": ("fusion", "a"), "fusion-b": ("fusion", "b"), "mars-a": ("mars", "a"), "mars-b": ("mars", "b"),
    "fusion-demo": ("fusion", "demo"), "mars-demo": ("mars", "demo"),
    "aria-a": ("aria", "a"), "aria-b": ("aria", "b"), "aria-c": ("aria", "c"), "aria-boss": ("aria", "boss"),
}


def rom_for(kind):
    cfg = projconfig.load()
    if kind == "fusion":
        return projconfig.path(cfg, "FUSION_ROM")
    if kind == "aria":
        return projconfig.path(cfg, "ARIA_ROM")
    return os.path.join(ROOT, "build", "mars-base", "fusion-mars.gba")


def run(name, fill_at, nofill=False, fill_from="", suffix=""):
    kind, which = SESSIONS[name]
    tag = "%s-%s%s" % (name, fill_at, "-control" if nofill else "") + suffix
    os.makedirs(OUT, exist_ok=True)
    t = T.Tracer(rom_for(kind), os.path.join(OUT, "scratch-" + tag), timeout=58)
    ff = {k: int(v, 16) for k, v in (x.split("=") for x in fill_from.split(",") if x)} if fill_from else {}
    w = Watch(t, tag, write=not nofill, fill_from=ff)
    t0 = time.time()
    extra, err = {}, None
    try:
        t.cmd("sram fill 255 0 32768")
        extra = (aria_session if kind == "aria" else fusion_session)(t, w, fill_at, which)
    except Exception as e:  # noqa: BLE001 - a session cut short still reports what it saw
        err = repr(e)
    finally:
        try:
            if w.prev is not None and not err:
                pass
            t.close()
        except Exception:  # noqa: BLE001
            pass
    res = w.result(extra)
    res.update({"fill_from": fill_from, "patterned_pages": len(w.patterned), "control": nofill, "engine": kind, "fill_at": fill_at, "error": err, "wall_s": round(time.time() - t0, 1)})
    with open(os.path.join(OUT, tag + ".json"), "w") as f:
        json.dump(res, f, indent=1)
    print("wrote", tag, "error:", err)


def holes(pages, base, n, free):
    out, cur = [], None
    for o in range(0, n, PAGE):
        a = base + o
        if free(a):
            if cur and cur[1] == a:
                cur[1] = a + PAGE
            else:
                cur = [a, a + PAGE]
                out.append(cur)
    return out


def merge():
    runs = {}
    for fn in sorted(os.listdir(OUT)):
        if fn.endswith(".json") and not fn.startswith("map-"):
            with open(os.path.join(OUT, fn)) as f:
                r = json.load(f)
            if r.get("invalid"):
                continue
            runs.setdefault("fusion" if r["engine"] in ("fusion", "mars") else "aria", []).append(r)
            if r["engine"] == "mars":
                runs.setdefault("mars", []).append(r)
    for eng, rs in runs.items():
        if eng == "fusion":
            rs_all = rs
        else:
            rs_all = rs
        written = set()
        for r in rs_all:
            for a, v in r["pages"].items():
                if v != "intact":
                    written.add(int(a, 16))
        rep = {"engine": eng, "sessions": [r["session"] for r in rs_all], "regions": {}}
        for reg, base, n in REGIONS:
            hs = holes(None, base, n, lambda a: a not in written)
            hs = [{"lo": "0x%08X" % lo, "hi": "0x%08X" % (hi - 1), "bytes": hi - lo} for lo, hi in hs]
            rep["regions"][reg] = {"free_bytes": sum(h["bytes"] for h in hs),
                                   "holes_by_size": sorted(hs, key=lambda h: -h["bytes"])}
        with open(os.path.join(OUT, "map-%s.json" % eng), "w") as f:
            json.dump(rep, f, indent=1)
        print("==", eng, rep["sessions"])
        for reg in ("ewram", "iwram"):
            g = rep["regions"][reg]
            print(" ", reg, "free", g["free_bytes"], "holes >= 1 KiB:",
                  [(h["lo"], h["hi"], h["bytes"]) for h in g["holes_by_size"] if h["bytes"] >= 0x400][:12])


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        merge()
    else:
        fa = sys.argv[sys.argv.index("--fill") + 1] if "--fill" in sys.argv else "play"
        ffr = sys.argv[sys.argv.index("--fill-from") + 1] if "--fill-from" in sys.argv else ""
        sfx = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else ""
        run(sys.argv[1], fa, "--control" in sys.argv, ffr, sfx)
