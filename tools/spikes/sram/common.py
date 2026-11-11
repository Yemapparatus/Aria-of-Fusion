"""Shared helpers for the SRAM spike (docs/design/m1-sram-findings.md).

- build_tracer(): compiles sram_tracer.c into build/sram/bin/ against the libmgba SDK that sits next to the configured
  GBA_RUNNER (<diamondsoul>/.tools/mgba/0.10.5/<platform>/sdk) or under SDK_DIR / MGBA_SDK if set. Nothing is
  downloaded or installed; the compiler is the host's gcc.
- Tracer: a client for the tracer's line protocol, with a hard wall-clock limit.
- pattern(): the position-dependent SRAM fill (identical to patternByte() in sram_tracer.c).
- ranges(): coalesce offsets into [lo, hi] ranges for reports.
"""
import json
import os
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import emu  # noqa: E402
import projconfig  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "sram")
BIN = os.path.join(OUT, "bin", "sram_tracer")
SRAM_SIZE = 0x8000
KEEP = 0x5A  # not used by the pattern; kept for readability of reports


def rom(game):
    return projconfig.path(projconfig.load(), "FUSION_ROM" if game == "fusion" else "ARIA_ROM")


def sdk_dir():
    for k in ("MGBA_SDK", "SDK_DIR"):
        if os.environ.get(k):
            return os.environ[k]
    runner = projconfig.path(projconfig.load(), "GBA_RUNNER")
    if not runner:
        raise SystemExit("GBA_RUNNER is not configured; the tracer links against the libmgba SDK next to it")
    sdk = os.path.normpath(os.path.join(os.path.dirname(runner), "..", "sdk"))
    if not os.path.isfile(os.path.join(sdk, "lib", "libmgba.a")):
        raise SystemExit("no libmgba SDK at %s (set MGBA_SDK)" % sdk)
    return sdk


def build_tracer(force=False):
    src = os.path.join(HERE, "sram_tracer.c")
    if not force and os.path.isfile(BIN) and os.path.getmtime(BIN) >= os.path.getmtime(src):
        return BIN
    os.makedirs(os.path.dirname(BIN), exist_ok=True)
    sdk = sdk_dir()
    cmd = ["gcc", "-O2", "-std=gnu11", "-Wall", "-I", os.path.join(sdk, "include"), src,
           os.path.join(sdk, "lib", "libmgba.a"), "-lm", "-lpthread", "-o", BIN]
    subprocess.run(cmd, check=True, timeout=120)
    return BIN


def pattern(seed):
    """32 KiB, never 0x00 or 0xFF in any byte. Same function as patternByte() in sram_tracer.c."""
    out = bytearray(SRAM_SIZE)
    s = (seed * 0x9E3779B9) & 0xFFFFFFFF
    for o in range(SRAM_SIZE):
        x = ((o * 2654435761) & 0xFFFFFFFF) ^ s ^ (o >> 7)
        x ^= x >> 15
        out[o] = (x % 253) + 1
    return bytes(out)


def ranges(offsets):
    offs = sorted(set(offsets))
    out = []
    for o in offs:
        if out and o == out[-1][1] + 1:
            out[-1][1] = o
        else:
            out.append([o, o])
    return [["0x%04X" % a, "0x%04X" % b] for a, b in out]


def diff_ranges(before, after):
    return ranges(i for i in range(SRAM_SIZE) if before[i] != after[i])


class Tracer:
    def __init__(self, game_rom, timeout=60):
        build_tracer()
        emu.heavy_acquire()  # the machine-wide emulator lock (tools/emu.py); released in close()
        self.p = subprocess.Popen([BIN, "--rom", game_rom, "--timeout", str(timeout)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, bufsize=1)
        self._t = threading.Timer(timeout + 5, self.p.kill)
        self._t.start()
        self.ready = self._line()

    def _line(self):
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("tracer exited (wall-clock limit or crash)")
        return json.loads(line)

    def cmd(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        return self._line()

    def run(self, n):
        return self.cmd("run %d" % n)

    def press(self, k, hold=4, release=30):
        return self.cmd("press %s %d %d" % (k, hold, release))

    def keys(self, k):
        return self.cmd("keys %s" % k)

    def read(self, addr, bits=32):
        return self.cmd("read 0x%X %d" % (addr, bits))["value"]

    def write(self, addr, bits, value):
        return self.cmd("write 0x%X %d %d" % (addr, bits, value))

    def until(self, maxf, addr, bits, op, value):
        r = self.cmd("until %d 0x%X %d %s %d" % (maxf, addr, bits, op, value))
        return r["met"], r["frame"]

    def frame(self):
        return self.cmd("status")["frame"]

    def sram_load_bytes(self, data, tmpname):
        path = os.path.join(OUT, "tmp", tmpname)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return self.cmd('sram load %s' % path)

    def sram_bytes(self, tmpname):
        path = os.path.join(OUT, "tmp", tmpname)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.cmd("sram save %s" % path)
        with open(path, "rb") as f:
            return f.read()

    def summary(self):
        return self.cmd("trace summary")

    def close(self):
        try:
            self.cmd("quit")
            self.p.wait(timeout=10)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired):
            self.p.kill()
        finally:
            self._t.cancel()
            emu.heavy_release()


def save_json(name, obj):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1)
    return path


def bmp_to_png(bmp_path, png_path):
    """Convert the tracer's 24-bit BMP screenshots to PNG (stdlib only)."""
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


def shot(tr, name):
    """Screenshot as build/sram/shots/<name>.png."""
    d = os.path.join(OUT, "shots")
    os.makedirs(d, exist_ok=True)
    bmp = os.path.join(OUT, "tmp", name + ".bmp")
    os.makedirs(os.path.dirname(bmp), exist_ok=True)
    tr.cmd("shot %s" % bmp)
    return bmp_to_png(bmp, os.path.join(d, name + ".png"))


def callers(csv_path):
    """Group a saved trace by (store pc, lr): writes, frames and coalesced SRAM ranges."""
    import csv
    groups = {}
    with open(csv_path) as f:
        for r in csv.DictReader(f):
            k = (r["pc"], r["lr"], r.get("chain", ""))
            g = groups.setdefault(k, {"pc": r["pc"], "lr": r["lr"], "chain": r.get("chain", ""), "writes": 0,
                                      "first": int(r["frame"]),
                                      "last": 0, "offs": set(), "changed": set()})
            g["writes"] += 1
            g["last"] = int(r["frame"])
            o = int(r["offset"], 16)
            g["offs"].add(o)
            if r["value"] != r["old"]:
                g["changed"].add(o)
    out = []
    for g in groups.values():
        out.append({"pc": g["pc"], "lr": g["lr"], "chain": g["chain"], "writes": g["writes"], "frames": [g["first"], g["last"]],
                    "ranges": ranges(g["offs"]), "changed_bytes": len(g["changed"])})
    return sorted(out, key=lambda x: (x["frames"][0], x["lr"]))
