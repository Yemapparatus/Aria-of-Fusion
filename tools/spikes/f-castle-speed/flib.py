"""f-castle-speed spike (round R2, batch 16, lane F; docs/design/m5-samus-speed.md 11): lag frames in the castle for
Samus, for Soma in the same image, and for vanilla Aria's Soma. Scratch evidence, not a check; outputs in
build/f-castle-speed/ (git-ignored).

A lag frame is an emulated frame in which Aria's main loop (cvaos AgbMain) did not finish: the loop adds one to
gEwramData->frameCounter (0x02000000) per pass and waits for the next VBlank at the top, so emulated frames less the
counter's rise over a window are the frames the game lost.

Heroes:
  samus    the image of `make demo-mars`'s options (as the samus-speed check builds it), New as SAMUS, the ride and the
           elevator into 00-04, then Aria's room request.
  soma     the same image, New as SOMA (the demo's 100 % record), Aria's room request.
  vanilla  the user's Aria ROM: title, NEW, the opening played (soma_moves session A's way), Aria's room request
           through the vanilla sector table literal.
Images: IMG=<path> overrides the combined image (for a before/after comparison)."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
import layout as LAYOUT  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "f-castle-speed")
CTL = 0x0203B000
VISV = 0x0203F400 + 0x1C0
HOOK = 0x0203F7F0
P0, SLOT = 0x020004E4, 0x84
A_FRAME, A_GS, A_MENU, A_LOCK, A_HP = 0x02000000, 0x02000010, 0x02000064, 0x0200001B, 0x0201327A
A_MP = 0x0201327C
A_SECTOR_ROOM = 0x0200009E
A_SECTOR_TABLE_LIT = 0x08001990            # vanilla: the literal holding the sector table's address
A_ROOM_REQ = (0x020003F8, 0x020003FC, 0x02000400)
GRAHAM = 0x6F
G_FORM1, G_HAND, G_CORE, G_BODY = 0x080D4C98, 0x080D5E6C, 0x080D5E44, 0x080D5DF4   # vanilla (hit handlers; body update)
SEG = ["swap_in", "physics", "collision", "graphics", "swap_out", "aria", "hit", "proj", "draw"]   # samus.c seg()
LINE = 1232                                # cycles in a scanline


def image():
    if os.environ.get("IMG"):
        return os.environ["IMG"]
    C.set_out(os.path.join(OUT, "test"))
    opts = dict(C.base_opts("mars-demo"))
    opts.update(W.starts())
    img, _ = C.build_variant("f-speed-mars-demo", units="all", front_end=True, hero_screen=True, hero_units=True,
                             links=W.LINKS, **opts)
    return img


class Sess:
    def __init__(self, hero, tag, timeout=110):
        self.hero = hero
        self.vanilla = hero == "vanilla"
        self.out = os.path.join(OUT, tag)
        os.makedirs(self.out, exist_ok=True)
        self.P = []
        self.t0 = time.time()
        rom = C.rom("aria") if self.vanilla else image()
        self.rom = rom
        self.t = T.Tracer(rom, os.path.join(self.out, "tmp"), timeout=timeout)
        self.t.sram_load(b"\xff" * T.SRAM_SIZE)
        self.t.cmd("reset")
        self.p = AP.Play(self.t, self.P) if not self.vanilla else None
        L = LAYOUT.load()
        self.A = (lambda a: a) if self.vanilla else (lambda a: L.to_combined("aria", a))

    def run(self, n):
        if self.p:
            self.p.run(n)
        else:
            self.t.run(n)

    def start(self):
        t = self.t
        if self.hero == "samus":
            H.new_game(self.p, 0, self.P, "New as SAMUS")
            W.ride_in(self.p, self.P, "ride")
            W.step_off_and_board(self.p, 0, self.P, "board")
            W.elevator_to_castle(self.p, self.P, "elevator")
            self.run(100)
        elif self.hero == "soma":
            H.new_game(self.p, 1, self.P, "New as SOMA")
            self.run(100)
        else:
            vanilla_new(t, self.P)

    def room(self, sector, rm, x, y):
        t = self.t
        sect = t.read(self.A(A_SECTOR_TABLE_LIT))
        ptr = t.read(t.read(sect + sector * 4) + rm * 4)
        t.write(A_ROOM_REQ[0], 32, ptr)
        t.write(A_ROOM_REQ[1], 32, 0)
        t.write(A_ROOM_REQ[2], 32, x | (y << 16))
        t.write(A_MENU + 1, 8, 0)
        t.write(A_MENU, 8, 8)
        self.run(30)
        for _ in range(300):
            self.run(2)
            if t.read(A_MENU, 8) == 1 and (self.hero != "samus" or t.read(VISV + 4, 8) == 1):
                break
        self.run(20)
        v = t.read(A_SECTOR_ROOM, 16)
        return (v & 0xFF, v >> 8) == (sector, rm)

    def keep_hp(self):
        t = self.t
        t.write(A_HP, 16, 99 if self.hero == "samus" else 300)
        if self.hero == "samus":
            t.write(A_MP, 16, 99)                      # her missiles (life.c)
        else:
            t.write(A_MP, 16, 200)

    def window(self, keyfn, n, every=None):
        """n frames with keys keyfn(i); returns emulated, Aria frames, lag, and (Samus) her update's cost a frame.
        every(i), if given, runs after each run of frames with the same keys (at most 30)."""
        t = self.t
        f0, a0 = t.frame(), t.read(A_FRAME, 32)
        wpath = os.path.join(self.out, "watch-tmp.txt")
        t.cmd("watch 0x%X 0x%X %s" % (A_FRAME, A_FRAME + 4, wpath))
        ups = []
        watch = [(A_FRAME, 32)]
        if self.hero == "samus":
            watch += [(CTL + 0x08, 16), (CTL + 0xCC, 8)] + [(CTL + 0x60 + k, 8) for k in range(9)]
            watch += [(CTL + 0x10, 32), (0x0203DC29, 8), (CTL + 0xF0, 32), (CTL + 0x40, 8), (CTL + 0x5C, 16), (CTL + 0x04, 32)]
        detail = []
        i = 0
        while i < n:
            k = keyfn(i)
            j = i + 1
            while j < n and keyfn(j) == k and j - i < 30:
                j += 1
            self.keep_hp()
            t.keys(k)
            rows, _ = t.frames(j - i, watch)
            if self.hero == "samus":
                ups.extend(r["v"][1:] for r in rows)
            detail.extend([r["frame"]] + r["v"] for r in rows)
            if every:
                every(i)
            i = j
        t.keys("none")
        t.cmd("watch off")
        f1, a1 = t.frame(), t.read(A_FRAME, 32)
        r = {"emulated": f1 - f0, "aria": a1 - a0, "lag": (f1 - f0) - (a1 - a0),
             "pct": round(100.0 * (a1 - a0) / max(1, f1 - f0), 1)}
        r.update(loads(wpath, self.A(MAIN_LO), self.A(MAIN_HI)))
        if os.environ.get("DETAIL"):
            self.n_detail = getattr(self, "n_detail", 0) + 1
            import shutil
            shutil.copy(wpath, os.path.join(self.out, "stamps-%d.txt" % self.n_detail))
            dump(os.path.join(self.out, "detail-%d.json" % self.n_detail), detail)
        if ups:
            m = len(ups)
            r["update_mean"] = round(sum(u[0] for u in ups) / m, 1)
            r["update_max"] = max(u[0] for u in ups)
            r["hook_mean"] = round(sum(u[1] for u in ups) / m, 1)
            r["seg_mean"] = {SEG[k]: round(sum(u[2 + k] for u in ups) / m, 1) for k in range(9)}
        return r

    def prof_window(self, keyfn, n, name):
        """The tracer's instruction profile over n frames of keyfn's keys (in runs of the same keys): busy cycles per
        Aria frame in scanlines (228 a video frame), and the summed profile (funcmap.py's format)."""
        t = self.t
        tot = {}
        cyc = 0
        a0 = t.read(A_FRAME, 32)
        i = 0
        tmp = os.path.join(self.out, "prof-tmp.txt")
        while i < n:
            k = keyfn(i)
            j = i + 1
            while j < n and keyfn(j) == k:
                j += 1
            self.keep_hp()
            t.keys(k)
            r = t.cmd("prof %d %s" % (j - i, tmp))
            cyc += r["cycles"]
            for line in open(tmp):
                a, c = line.split()
                tot[a] = tot.get(a, 0) + int(c)
            i = j
        t.keys("none")
        a1 = t.read(A_FRAME, 32)
        path = os.path.join(self.out, "prof-%s.txt" % name)
        with open(path, "w") as f:
            for a, c in sorted(tot.items(), key=lambda x: -x[1]):
                f.write("%s %d\n" % (a, c))
        return {"frames": n, "aria": a1 - a0, "busy_lines_per_game_frame": round(cyc / max(1, a1 - a0) / LINE, 1),
                "busy_pct": round(100.0 * cyc / (n * 280896), 1), "file": os.path.relpath(path, ROOT)}

    def shot(self, name):
        p = os.path.join(self.out, name + ".png")
        self.t.shot(p)
        return p

    def slots(self, pred):
        t = self.t
        return [e for e in range(0x1B, 0xD0) if t.read(P0 + e * SLOT, 32) and pred(P0 + e * SLOT)]

    def enemies(self):
        """Entity slots in use (0x1B-0xCF) and those with HP above 0 in 0x1B-0x48."""
        d = self.t.mem(P0, 0xD0 * SLOT)
        used = sum(1 for e in range(0x1B, 0xD0) if int.from_bytes(d[e * SLOT:e * SLOT + 4], "little"))
        live = sum(1 for e in range(0x1B, 0x49) if int.from_bytes(d[e * SLOT:e * SLOT + 4], "little") and
                   int.from_bytes(d[e * SLOT + 0x34:e * SLOT + 0x36], "little", signed=True) > 0)
        return used, live

    def close(self):
        self.t.close()


MAIN_LO, MAIN_HI = 0x080001F4, 0x08000384          # vanilla: AgbMain (cvaos main.c), whose pass adds 1 to 0x02000000


TAIL = 5      # scanlines from the frame counter's store to the wait (sub_08000424, sub_0803CDDC): in Graham's fight with
#               Samus (836 passes) every store at 222 lines or less into its frame made the next VBlank, and of those at
#               223 or more some did and some did not: the tail is 2 to 6 lines


def pass_work(st):
    """[(frame, vcount)] of the frame counter's stores -> each pass's work in scanlines, from the VBlank it woke at to
    its store plus TAIL. The tracer's frame number rises at the start of VBlank (line 160), so a store in frame F at
    line v lies (v + 68) % 228 lines into F; its pass reaches the wait TAIL lines later, and the next pass wakes at the
    first VBlank after that: the start of F + 1, or of F + 2 when the wait came after F + 1 had begun (a store within
    TAIL of the VBlank whose next store is not in F + 1)."""
    work = []
    for (f0, v0), (f1, v1) in zip(st, st[1:]):
        wake = f0 + 1 + ((v0 + 68) % 228 + TAIL >= 228 and f1 - f0 >= 2)
        work.append((f1 - wake) * 228 + (v1 + 68) % 228 + TAIL)
    return work


def loads(path, lo, hi):
    """Each pass of Aria's main loop (pass_work) from the tracer's watch of 0x02000000, the store AgbMain makes once a
    pass. A pass whose work runs past 228 lines misses the next VBlank: a lag frame."""
    st = []
    for ln in open(path):
        f = ln.split()
        if len(f) >= 7 and lo <= int(f[1], 16) < hi:
            st.append((int(f[0]), int(f[6])))
    work = pass_work(st)
    if not work:
        return {"passes": 0}
    w = sorted(work)
    return {"passes": len(work), "work_mean": round(sum(work) / len(work), 1), "work_p90": w[int(0.9 * (len(w) - 1))],
            "work_max": w[-1], "over_228": sum(1 for x in work if x > 228)}


def vanilla_new(t, P):
    """soma_moves session A's way: the title, NEW, the opening, until Soma has control."""
    def press(k, hold=4, release=30):
        t.keys(k)
        t.run(hold)
        t.keys("none")
        t.run(release)

    def control():
        return (t.read(A_GS, 8) == 4 and t.read(A_MENU, 8) == 1 and t.read(A_LOCK, 8) == 0 and t.read(P0) != 0
                and t.read(A_HP, 16) > 0)
    t.until(3000, A_GS, 8, "==", 1)
    t.until(3000, A_LOCK, 8, "==", 0)
    t.run(120)
    for _ in range(40):
        if t.read(A_GS, 8) == 2:
            break
        press("A")
    press("A", 4, 40)
    press("A", 4, 40)
    for _ in range(6):
        press("START", 4, 40)
        if t.until(300, A_GS, 8, "==", 4)[0]:
            break
        press("A", 4, 40)
    for _ in range(1000):
        if control():
            t.run(60)
            if control():
                break
            continue
        press("B", 4, 30) if t.read(A_MENU, 8) == 6 else press("A", 2, 10)
    if not control():
        P.append("vanilla Aria never gave Soma control")


def walk_keys(i):
    """The rooms' input, about her place: RIGHT 20 frames, LEFT 40, RIGHT 20, over and over (80 frames); B tapped every
    8 frames (2 held); a jump (A held 14 frames) at frame 30 of every 80."""
    k = ["RIGHT" if i % 80 < 20 or i % 80 >= 60 else "LEFT"]
    if i % 8 < 2:
        k.append("B")
    if 30 <= i % 80 < 44:
        k.append("A")
    return "+".join(k)


def fight_keys(i):
    """Graham's fight: standing, B tapped every 8 frames; a step LEFT or RIGHT every 80 frames (20 frames), a jump at
    frame 40 of every 80."""
    k = []
    if i % 160 < 20:
        k.append("RIGHT")
    elif 80 <= i % 160 < 100:
        k.append("LEFT")
    if i % 8 < 2:
        k.append("B")
    if 40 <= i % 80 < 54:
        k.append("A")
    return "+".join(k) or "none"


def dump(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=str)
