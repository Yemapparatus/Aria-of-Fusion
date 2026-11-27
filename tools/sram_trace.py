#!/usr/bin/env python3
"""Save-chip tracer: an exact record of every store to the save chip, with the PC that made it.

    python3 tools/sram_trace.py build                 # compile tools/sram_trace.c (about 5 s)
    python3 tools/sram_trace.py classify IMAGE.json TRACE.csv   # attribute a saved trace (see classify())

Library use (the save_* emulator checks):
    t = sram_trace.Tracer(rom)           # takes the machine-wide emulator lock (emu.heavy_acquire); 60 s limit
    t.sram_load(chip_bytes); t.cmd("reset"); t.run(600); t.save_trace(path); chip = t.sram(); t.close()
    rep = sram_trace.classify(path, sram_trace.writers(info), savelayout.load(), initial_chip, final_chip)

The C driver (tools/sram_trace.c, promoted from tools/spikes/sram/) links the libmgba SDK that sits beside the
configured GBA_RUNNER (<runner dir>/../sdk; MGBA_SDK overrides) with the host gcc; nothing is downloaded. The binary
goes to build/bin/sram_trace and is rebuilt when the source is newer. It runs mGBA 0.10.5 with its HLE BIOS, like the
runner, but has no watchdog; a session is killed after `timeout` seconds of wall time (default 60).

Writers are identified by the PC of the store instruction. In a save-layer image every store to the chip must come
from one of the four labelled store instructions of src/kernel/save_core.s (combined.json kernel_symbols):
ksram_store_kernel (writer "kernel"), ksram_store_fusion ("fusion", the F1 firewall), ksram_store_aria and
ksram_store_aria_fill ("aria"), and the kernel's checkpoint copies ksram_store_copy ("kernel-copy",
docs/design/m1-front-end.md), which may store only into a game's committed or live slots (layout.json save.slots;
the Aria lock byte is the first byte of a slot). Any other PC (a vanilla store loop in ROM, a RAM copy, DMA) is
"unknown" and a violation, as is any store wider than a byte.
"""
import csv
import json
import os
import subprocess
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu  # noqa: E402
import projconfig  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sram_trace.c")
BIN = os.path.join(projconfig.BUILD, "bin", "sram_trace")
SRAM_SIZE = 0x8000
STORE_LABELS = {"ksram_store_kernel": "kernel", "ksram_store_fusion": "fusion", "ksram_store_aria": "aria",
                "ksram_store_aria_fill": "aria", "ksram_store_copy": "kernel-copy"}


def sdk_dir():
    for k in ("MGBA_SDK", "SDK_DIR"):
        if os.environ.get(k):
            return os.environ[k]
    runner = projconfig.path(projconfig.load(), "GBA_RUNNER")
    if not runner:
        raise RuntimeError("GBA_RUNNER is not configured; the tracer links the libmgba SDK next to it")
    sdk = os.path.normpath(os.path.join(os.path.dirname(runner), "..", "sdk"))
    if not os.path.isfile(os.path.join(sdk, "lib", "libmgba.a")):
        raise RuntimeError("no libmgba SDK at %s (set MGBA_SDK)" % sdk)
    return sdk


def build(force=False):
    """Compile the tracer if needed. Atomic (a temporary name, then rename), so parallel builds cannot clash."""
    if not force and os.path.isfile(BIN) and os.path.getmtime(BIN) >= os.path.getmtime(SRC):
        return BIN
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    sdk = sdk_dir()
    tmp = "%s.%d.tmp" % (BIN, os.getpid())
    cmd = ["gcc", "-O2", "-std=gnu11", "-Wall", "-I", os.path.join(sdk, "include"), SRC,
           os.path.join(sdk, "lib", "libmgba.a"), "-lm", "-lpthread", "-o", tmp]
    subprocess.run(cmd, check=True, timeout=120)
    os.replace(tmp, BIN)
    return BIN


def pattern(seed):
    """32 KiB, never 0x00 or 0xFF in any byte. Same function as patternByte() in sram_trace.c."""
    out = bytearray(SRAM_SIZE)
    s = (seed * 0x9E3779B9) & 0xFFFFFFFF
    for o in range(SRAM_SIZE):
        x = ((o * 2654435761) & 0xFFFFFFFF) ^ s ^ (o >> 7)
        x ^= x >> 15
        out[o] = (x % 253) + 1
    return bytes(out)


class Tracer:
    """One tracer session. Holds the machine-wide emulator lock (tools/emu.py) from start to close; the wall-clock
    limit starts once the lock is held. `scratch` is a folder for the files the protocol exchanges."""

    def __init__(self, rom, scratch, timeout=60):
        build()
        self.scratch = scratch
        os.makedirs(scratch, exist_ok=True)
        emu.heavy_acquire()
        self._locked = True
        try:
            self.p = subprocess.Popen([BIN, "--rom", rom, "--timeout", str(timeout)], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        except OSError:
            self._unlock()
            raise
        self.timed_out = False
        self._t = threading.Timer(timeout + 2, self._kill)
        self._t.start()
        self.ready = self._line()
        self._n = 0
        # AOF_ACCESS_MAP=LO:HI:GATE:VALUE:DIR (a study, never set by a check): every session records the tracer's access
        # map ("access") and writes it to DIR at close, one file a session (docs/design/m5-samus-speed.md 11).
        self._acc = os.environ.get("AOF_ACCESS_MAP", "").split(":")
        if len(self._acc) == 5:
            self.cmd("access %s %s %s %s" % tuple(self._acc[:4]))

    def _unlock(self):
        if self._locked:
            self._locked = False
            emu.heavy_release()

    def _kill(self):
        self.timed_out = True
        self.p.kill()

    def _line(self):
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("tracer exited" + (" (wall-clock limit reached)" if self.timed_out else ""))
        return json.loads(line)

    def cmd(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        r = self._line()
        if r.get("error"):
            raise RuntimeError("tracer: %s -> %s" % (line, r["error"]))
        return r

    def _tmp(self, stem):
        self._n += 1
        return os.path.join(self.scratch, "%s-%d.bin" % (stem, self._n))

    def run(self, n):
        return self.cmd("run %d" % n)

    def frame(self):
        return self.cmd("status")["frame"]

    def keys(self, k):
        return self.cmd("keys %s" % (k or "none"))

    def press(self, k, hold=4, release=30):
        return self.cmd("press %s %d %d" % (k, hold, release))

    def read(self, addr, bits=32):
        return self.cmd("read 0x%X %d" % (addr, bits))["value"]

    def mem(self, addr, n):
        """n bytes of the bus from addr (byte reads, not traced)."""
        p = self._tmp("mem")
        self.cmd("mem 0x%X %d %s" % (addr, n, p))
        with open(p, "rb") as f:
            d = f.read()
        os.remove(p)
        return d

    def audio_start(self, raw_path):
        """Record every output sample (s16 left, s16 right, mGBA's own rate) to raw_path until audio_stop()."""
        return self.cmd("audio start %s" % raw_path)

    def audio_stop(self):
        """End a recording: {"samples": n, "frame": f, "interval": cycles per sample}."""
        return self.cmd("audio stop")

    def frames(self, n, watch=(), stop=None):
        """Run up to n frames one at a time; per frame a dict: frame, lit (pixels not black), white (pixels white) and
        the value of each (addr, bits) of `watch` under its index ("v": [...]). stop = (addr, bits, op, value) ends
        the run after the first frame at which it holds. Returns (rows, met). One round trip for the whole run."""
        w = ",".join("0x%X:%d" % (a, b) for a, b in watch) or "-"
        line = "frames %d %s" % (n, w)
        if stop:
            line += " 0x%X %d %s %d" % stop
        r = self.cmd(line)
        return [{"frame": x[0], "lit": x[1], "white": x[2], "v": x[3:]} for x in r["rows"]], r["met"]

    def write(self, addr, bits, value):
        return self.cmd("write 0x%X %d %d" % (addr, bits, value))

    def until(self, maxf, addr, bits, op, value):
        r = self.cmd("until %d 0x%X %d %s %d" % (maxf, addr, bits, op, value))
        return r["met"], r["frame"]

    def sram_load(self, data):
        p = self._tmp("load")
        with open(p, "wb") as f:
            f.write(data)
        self.cmd("sram load %s" % p)
        os.remove(p)

    def sram(self):
        p = self._tmp("save")
        self.cmd("sram save %s" % p)
        with open(p, "rb") as f:
            d = f.read()
        os.remove(p)
        return d

    def save_trace(self, path):
        r = self.cmd("trace save %s" % path)
        if r.get("dropped", 0):
            # The event buffer overflowed: stores past it were not recorded, so no ownership verdict is possible.
            raise RuntimeError("tracer dropped %d store events (buffer full); the trace is incomplete" % r["dropped"])
        return r["events"]

    def reads(self):
        """Save-chip loads since the last trace clear, aggregated per load instruction: [{pc, reads, lo, hi, ...}]."""
        return self.cmd("trace reads")["read_pcs"]

    def clear_trace(self):
        return self.cmd("trace clear")

    def shot(self, png_path):
        bmp = self._tmp("shot") + ".bmp"
        self.cmd("shot %s" % bmp)
        bmp_to_png(bmp, png_path)
        os.remove(bmp)
        return png_path

    def pixels(self, png_path=None):
        """The current frame as (width, height, rgb bytes, top row first); also kept as a PNG when png_path is given."""
        bmp = self._tmp("px") + ".bmp"
        self.cmd("shot %s" % bmp)
        try:
            if png_path:
                bmp_to_png(bmp, png_path)
            return bmp_pixels(bmp)
        finally:
            os.remove(bmp)

    def close(self):
        try:
            if len(getattr(self, "_acc", ())) == 5:
                os.makedirs(self._acc[4], exist_ok=True)
                self.p.stdin.write("access dump %s\n" % os.path.join(self._acc[4], "%d-%d.txt" % (os.getpid(),
                                                                                                id(self))))
            self.p.stdin.write("quit\n")
            self.p.stdin.flush()
            self.p.wait(timeout=10)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            self.p.kill()
        finally:
            self._t.cancel()
            self._unlock()


def bmp_pixels(bmp_path):
    """(width, height, rgb bytes, top row first) of the tracer's 24-bit BMP."""
    import struct
    with open(bmp_path, "rb") as f:
        b = f.read()
    off, w, h = struct.unpack_from("<I", b, 10)[0], struct.unpack_from("<i", b, 18)[0], struct.unpack_from("<i", b, 22)[0]
    row = (w * 3 + 3) & ~3
    out = bytearray()
    for y in range(h):
        src = b[off + (h - 1 - y) * row: off + (h - 1 - y) * row + w * 3]
        for x in range(w):
            out += bytes((src[x * 3 + 2], src[x * 3 + 1], src[x * 3]))
    return w, h, bytes(out)


def bmp_to_png(bmp_path, png_path):
    """The tracer's 24-bit BMP screenshot as a PNG (stdlib only)."""
    import struct
    import zlib
    with open(bmp_path, "rb") as f:
        b = f.read()
    off, w, h = struct.unpack_from("<I", b, 10)[0], struct.unpack_from("<i", b, 18)[0], struct.unpack_from("<i", b, 22)[0]
    row = (w * 3 + 3) & ~3
    raw = bytearray()
    for y in range(h):
        src = b[off + (h - 1 - y) * row: off + (h - 1 - y) * row + w * 3]
        raw.append(0)
        for x in range(w):
            raw += bytes((src[x * 3 + 2], src[x * 3 + 1], src[x * 3]))

    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    with open(png_path, "wb") as f:
        f.write(png)
    return png_path


# ---------------------------------------------------------------- attribution

def writers(info):
    """{store pc: writer} from a build's combined.json info (kernel_symbols)."""
    ks = info["kernel_symbols"]
    return {int(ks[k], 16) & ~1: w for k, w in STORE_LABELS.items() if k in ks}


def read_trace(path):
    out = []
    with open(path) as f:
        for r in csv.DictReader(f):
            out.append({"frame": int(r["frame"]), "pc": int(r["pc"], 16), "width": int(r["width"]),
                        "offset": int(r["offset"], 16), "value": int(r["value"], 16), "old": int(r["old"], 16),
                        "lr": r["lr"], "chain": r.get("chain", "")})
    return out


def ram_pc(pc):
    """True for code running from EWRAM or IWRAM. Both games' libraries and the kernel read the save chip only from
    RAM copies of their read loops (a hardware rule: the chip is not read by code running from the cartridge ROM)."""
    return 0x02000000 <= pc < 0x04000000


def classify(events, wmap, S, before=None, after=None, reads=None):
    """Attribute every store and check ownership.

    events: read_trace() list (or a CSV path); wmap: writers(); S: savelayout.SaveLayout.
    A store passes when its PC is a known writer, it is a byte store, and its chip offset lies in a row of that
    writer. With `before` and `after` (the chip at the start and end of the traced span), it also checks that every
    kernel row ends holding exactly what the kernel last wrote there (replaying the kernel's stores over `before`), and
    that no byte changed outside a store of the trace.
    With `reads` (Tracer.reads()), every load of the chip must come from a PC in RAM (ram_pc).
    Returns a dict with per-writer counts, the first violations, and "ok"."""
    if isinstance(events, str):
        events = read_trace(events)
    owner = [S.owner(o) for o in range(SRAM_SIZE)]
    copy_ok = S.copy_targets()
    counts, viol, nviol = {}, [], 0
    for e in events:
        w = wmap.get(e["pc"], "unknown")
        c = counts.setdefault(w, {"stores": 0, "frames": [e["frame"], e["frame"]]})
        c["stores"] += 1
        c["frames"][1] = e["frame"]
        bad = None
        if w == "unknown":
            bad = "store from a PC that is no save-layer writer"
        elif e["width"] != 8:
            bad = "store wider than a byte"
        elif w == "kernel-copy":
            if e["offset"] not in copy_ok:
                bad = "kernel-copy stored outside every game slot (into a %s row)" % owner[e["offset"]]
        elif owner[e["offset"]] != w:
            bad = "%s stored into a %s row" % (w, owner[e["offset"]])
        if bad:
            nviol += 1
            if len(viol) < 20:
                viol.append({"frame": e["frame"], "pc": "0x%08X" % e["pc"], "lr": e["lr"], "chain": e["chain"],
                             "offset": "0x%04X" % e["offset"], "width": e["width"], "why": bad})
    rep = {"stores": len(events), "by_writer": counts, "violations": nviol, "first_violations": viol}
    if before is not None and after is not None:
        exp = bytearray(before)
        touched = bytearray(SRAM_SIZE)
        for e in events:
            touched[e["offset"]] = 1
            if wmap.get(e["pc"]) == "kernel" and e["width"] == 8:
                exp[e["offset"]] = e["value"]
        kernel_bad = [o for o in range(SRAM_SIZE) if owner[o] == "kernel" and after[o] != exp[o]]
        untraced = [o for o in range(SRAM_SIZE) if after[o] != before[o] and not touched[o]]
        rep["kernel_rows_differ_from_kernel_writes"] = len(kernel_bad)
        rep["kernel_rows_first_bad"] = ["0x%04X" % o for o in kernel_bad[:8]]
        rep["bytes_changed_without_a_traced_store"] = len(untraced)
        rep["changed_by_owner"] = {}
        for o in range(SRAM_SIZE):
            if after[o] != before[o]:
                rep["changed_by_owner"][owner[o]] = rep["changed_by_owner"].get(owner[o], 0) + 1
    if reads is not None:
        rep["load_pcs"] = len(reads)
        rep["loads_from_rom"] = ["0x%08X" % int(r["pc"], 16) for r in reads if not ram_pc(int(r["pc"], 16))]
    rep["ok"] = (nviol == 0 and not rep.get("kernel_rows_differ_from_kernel_writes")
                 and not rep.get("bytes_changed_without_a_traced_store") and not rep.get("loads_from_rom"))
    return rep


def main(argv):
    if argv[:1] == ["build"]:
        print(build(force=True))
        return 0
    if len(argv) == 3 and argv[0] == "classify":
        import savelayout
        with open(argv[1]) as f:
            info = json.load(f)
        print(json.dumps(classify(argv[2], writers(info), savelayout.load()), indent=1))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
