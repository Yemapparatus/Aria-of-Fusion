"""Small driver for the headless mGBA runner (aos-runner 1.1.0, configured as GBA_RUNNER).

The runner speaks one JSON line per command over stdin/stdout (protocol: docs/research/12, section 2.3).
Every session has a hard wall-clock limit (default 60 s) after which the runner is killed, so a hung game can
never keep the laptop busy. Pass aos=False for anything that is not plain Aria running (Fusion, the combined
image booting Fusion): the runner's Aria-specific probes would otherwise misfire.
"""
import fcntl
import json
import os
import struct
import subprocess
import threading
import time

import projconfig

# Emulators at a time on this machine (CLAUDE.md, local compute discipline): one by default. Every Runner holds one
# of EMU_SLOTS exclusive slot locks (build/.emu.lock, build/.emu.lock.1, ...) while it lives, so sessions started by
# different processes queue up for a free slot instead of all running side by side. EMU_SLOTS comes from the
# configuration (config.local.env or the environment; default 1); raise it only when the lead allows heavy use of
# the machine. Within one process the hold is counted, so a check may hold two runners on one slot. The operating
# system drops a lock when its process exits, whatever happened to it.
_HEAVY = {"fd": None, "n": 0}
_HEAVY_GUARD = threading.Lock()


def _slots():
    if os.environ.get("AOF_EMU_LOCK"):      # a private lock file (the unit test's): always one slot
        return 1
    try:
        return max(1, int(projconfig.load().get("EMU_SLOTS") or 1))
    except ValueError:
        return 1


def heavy_acquire():
    """Take one of the machine-wide emulator slots (waits while every slot is held by other processes)."""
    with _HEAVY_GUARD:
        if _HEAVY["n"] == 0:
            os.makedirs(projconfig.BUILD, exist_ok=True)
            base = os.environ.get("AOF_EMU_LOCK") or os.path.join(projconfig.BUILD, ".emu.lock")
            n = _slots()
            if n == 1:
                fd = os.open(base, os.O_CREAT | os.O_RDWR, 0o644)
                fcntl.flock(fd, fcntl.LOCK_EX)
            else:
                fd = None
                while fd is None:
                    for i in range(n):
                        f = os.open(base if i == 0 else "%s.%d" % (base, i), os.O_CREAT | os.O_RDWR, 0o644)
                        try:
                            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            fd = f
                            break
                        except OSError:
                            os.close(f)
                    else:
                        time.sleep(0.05)
            _HEAVY["fd"] = fd
        _HEAVY["n"] += 1


def heavy_release():
    with _HEAVY_GUARD:
        if _HEAVY["n"] == 0:
            return
        _HEAVY["n"] -= 1
        if _HEAVY["n"] == 0:
            fcntl.flock(_HEAVY["fd"], fcntl.LOCK_UN)
            os.close(_HEAVY["fd"])
            _HEAVY["fd"] = None


# Memory regions dumped at checkpoints: (name, address, length).
REGIONS = [("ewram", 0x02000000, 0x40000), ("iwram", 0x03000000, 0x8000), ("vram", 0x06000000, 0x18000),
           ("pal", 0x05000000, 0x400), ("oam", 0x07000000, 0x400)]


class RunnerError(RuntimeError):
    pass


class Runner:
    def __init__(self, rom, aos=True, hang_frames=300, timeout=60, cfg=None):
        exe = projconfig.require(cfg or projconfig.load(), "GBA_RUNNER")
        args = [exe, "--rom", rom, "--stdin", "--hang-frames", str(hang_frames)] + ([] if aos else ["--no-aos"])
        heavy_acquire()  # waits here while another process runs an emulator; the wall-clock limit starts after
        self._locked = True
        try:
            self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, text=True, bufsize=1)
        except OSError:
            self._unlock()
            raise
        self.timed_out = False
        self._timer = threading.Timer(timeout, self._kill)
        self._timer.start()
        self.ready = self._line()
        self.fail = None  # first watchdog failure reported by the runner (crash, hang, reset, ...)

    def _unlock(self):
        if self._locked:
            self._locked = False
            heavy_release()

    def _kill(self):
        self.timed_out = True
        self.p.kill()
        self._unlock()

    def _line(self):
        line = self.p.stdout.readline()
        if not line:
            raise RunnerError("runner exited" + (" (wall-clock limit reached)" if self.timed_out else ""))
        return json.loads(line)

    def cmd(self, line):
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        r = self._line()
        if r.get("fail") and not self.fail:
            self.fail = {"at": line, "frame": r.get("frame"), "fail": r["fail"]}
        return r

    def frame(self):
        return self.cmd("status").get("frame")

    def read(self, addr, bits=32):
        v = self.cmd("read 0x%X %d" % (addr, bits)).get("value")
        return int(v, 0) if isinstance(v, str) else v

    def run(self, n):
        return self.cmd("run %d nostatus" % n)

    def keys(self, k):
        """Hold keys (e.g. 'SELECT', 'L+R') until changed; '0x0' releases all."""
        return self.cmd("keys %s" % k)

    def press(self, k, hold=4, release=30):
        return self.cmd("press %s %d %d" % (k, hold, release))

    def until(self, maxf, addr, bits, op, value):
        """Run until the condition holds (at most maxf frames). Returns (met, frame)."""
        r = self.cmd("until %d 0x%X %d %s %d" % (maxf, addr, bits, op, value))
        return bool(r.get("met")), r.get("frame")

    def shot(self, path):
        return self.cmd('screenshot "%s" force' % path)

    def checkpoint(self, outdir, name):
        """Dump REGIONS and a screenshot as <outdir>/<name>-<region>.bin and <name>.png."""
        for rn, ad, ln in REGIONS:
            self.cmd('dump 0x%X 0x%X "%s"' % (ad, ln, os.path.join(outdir, "%s-%s.bin" % (name, rn))))
        self.shot(os.path.join(outdir, "%s.png" % name))

    def close(self):
        """Quit the runner; returns its final report (result, frames, fps, ...)."""
        final = {}
        try:
            self.p.stdin.write("quit\n")
            self.p.stdin.flush()
            for line in self.p.stdout.read().splitlines():
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                if j.get("type") == "report":
                    final = j
            self.p.wait(timeout=10)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            self.p.kill()
        finally:
            self._timer.cancel()
            self._unlock()
        return final


# Top of IWRAM: the IRQ and system stacks of both games (Fusion sys 0x03007E60, Aria sys 0x03007F00, IRQ 0x03007FA0).
# Words left there by interrupted code depend on the exact cycle an interrupt lands. The combined image runs a few
# extra cycles in the boot selector before each game's crt0, so leftover stack words may differ from vanilla while
# everything the game actually uses is identical. Checks that boot through the selector ignore this range.
# The range stops at 0x03007FF0 so the BIOS words above it (IF copy 0x03007FF8, soft-reset flag 0x03007FFA,
# IRQ vector 0x03007FFC) are still compared.
STACK_RESIDUE = (0x03007C00, 0x03007FF0)


def diff_checkpoint(refdir, outdir, name, delta, ignore=()):
    """Compare a checkpoint against a reference run of vanilla Aria.

    RAM words are classified (feasibility-combined-rom.md 2.1):
      identical       same value
      relocated_ok    vanilla holds v in the old ROM window and this run holds v + delta (a moved pointer)
      stale           same value inside the old window (usually byte-pattern data; a hint, not a verdict)
      divergent       anything else (a real difference: the relocation is wrong somewhere)
      poison          a 0xDExxDExx word, i.e. bytes copied from the gate image's poisoned window
      ignored         differing words inside an `ignore` range (e.g. STACK_RESIDUE), counted separately
    VRAM, palette and OAM are compared byte for byte.
    """
    res = {}
    for rn, ad, _ in REGIONS:
        fa = os.path.join(refdir, "%s-%s.bin" % (name, rn))
        fb = os.path.join(outdir, "%s-%s.bin" % (name, rn))
        if not (os.path.exists(fa) and os.path.exists(fb)):
            res[rn] = "missing"
            continue
        with open(fa, "rb") as f:
            A = f.read()
        with open(fb, "rb") as f:
            B = f.read()
        if rn in ("ewram", "iwram"):
            n = len(A) // 4
            wa, wb = struct.unpack("<%dI" % n, A), struct.unpack("<%dI" % n, B)
            c = {"identical": 0, "relocated_ok": 0, "stale": 0, "divergent": 0, "poison": 0, "ignored": 0}
            first = []
            for i in range(n):
                x, y = wa[i], wb[i]
                if (y & 0xFF00FF00) == 0xDE00DE00:
                    c["poison"] += 1
                if x == y:
                    c["stale" if delta and 0x08000000 <= x < 0x08800000 else "identical"] += 1
                elif 0x08000000 <= x < 0x08800000 and y == x + delta:
                    c["relocated_ok"] += 1
                elif any(lo <= ad + 4 * i < hi for lo, hi in ignore):
                    c["ignored"] += 1
                else:
                    c["divergent"] += 1
                    if len(first) < 8:
                        first.append("0x%08X" % (ad + 4 * i))
            c["divergent_at"] = first
            res[rn] = c
        else:
            res[rn] = {"differing_bytes": sum(1 for i in range(len(A)) if A[i] != B[i])}
    return res


def diff_clean(d):
    """True if a diff_checkpoint result shows no divergence, no poison and identical video memory."""
    for rn, r in d.items():
        if r == "missing":
            return False
        if rn in ("ewram", "iwram"):
            if r["divergent"] or r["poison"]:
                return False
        elif r["differing_bytes"]:
            return False
    return True
