#!/usr/bin/env python3
"""Review spike R1: does Metroid Fusion preserve foreign (non-0xFF) bytes in SRAM outside its own header?

E9 of the study booted Fusion on blank (0xFF) SRAM, so a Fusion routine that fills SRAM with 0xFF would be invisible.
Here: boot, fill SRAM 0x100-0x7FFF with 0xA5 (as if Aria / the shared block lived there), power-cycle (SRAM kept),
drive to file select and beyond, and dump SRAM at each step. Prints which 256-byte blocks lost the pattern.
  python3 -I fusion_sram_foreign.py FUSION.gba OUTDIR
"""
import json, os, subprocess, sys
RUNNER = os.environ["DIAMONDSOUL_DIR"] + "/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0"
rom, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
p = subprocess.Popen([RUNNER, "--rom", rom, "--stdin", "--no-aos", "--hang-frames", "600"], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, text=True, bufsize=1)
print(p.stdout.readline().strip()[:200])
def c(line):
    p.stdin.write(line + "\n"); p.stdin.flush()
    r = json.loads(p.stdout.readline())
    return r
def dump(tag):
    path = os.path.join(out, "sram-%s.bin" % tag)
    c('dump 0x0E000000 0x8000 "%s"' % path)
    c('screenshot "%s" force' % os.path.join(out, "%s.png" % tag))
    b = open(path, "rb").read()
    lost = [i for i in range(0x100, 0x8000, 0x100) if any(x != 0xA5 for x in b[i:i + 0x100])]
    ff = [i for i in lost if all(x == 0xFF for x in b[i:i + 0x100])]
    print(json.dumps({"tag": tag, "frame": c("status").get("frame"), "blocks_changed": ["0x%04X" % i for i in lost],
                      "blocks_now_all_FF": len(ff), "hdr_nonFF": sum(1 for x in b[:0x100] if x != 0xFF)}))
c("config allow-reset 1")
c("run 30")
c("fill 0x0E000100 0x7F00 0xA5")
dump("prefill")
c("reset")
c("config allow-reset 1")
c("run 1500")
dump("boot1500")
for k in ["START", "START", "A", "A"]:
    c("press %s 4 90" % k)
dump("after_start_A")
for k in ["A", "A", "A"]:
    c("press %s 4 120" % k)
dump("after_more_A")
p.stdin.write("quit\n"); p.stdin.flush(); p.wait(timeout=30)
