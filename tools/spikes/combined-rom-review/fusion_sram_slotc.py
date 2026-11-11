#!/usr/bin/env python3
"""Review spike R2: with a header Fusion itself wrote (1500 frames of boot first), put foreign bytes ONLY where the
study's save layout puts Aria + the shared blocks (0x4A00-0x6DFF) and the combined directory (0x0100-0x01FF),
power-cycle and see whether Fusion keeps them.   python3 -I fusion_sram_slotc.py FUSION.gba OUTDIR"""
import json, os, subprocess, sys
RUNNER = os.environ["DIAMONDSOUL_DIR"] + "/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0"
rom, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
p = subprocess.Popen([RUNNER, "--rom", rom, "--stdin", "--no-aos", "--hang-frames", "600"], stdin=subprocess.PIPE,
                     stdout=subprocess.PIPE, text=True, bufsize=1)
p.stdout.readline()
def c(line):
    p.stdin.write(line + "\n"); p.stdin.flush()
    return json.loads(p.stdout.readline())
def dump(tag):
    path = os.path.join(out, "sram-%s.bin" % tag)
    c('dump 0x0E000000 0x8000 "%s"' % path)
    b = open(path, "rb").read()
    def summ(lo, hi):
        seg = b[lo:hi]
        return {"A5": sum(1 for x in seg if x == 0xA5), "FF": sum(1 for x in seg if x == 0xFF), "len": hi - lo}
    nonff = [i for i in range(0, 0x8000, 0x100) if any(x != 0xFF for x in b[i:i + 0x100])]
    print(json.dumps({"tag": tag, "frame": c("status").get("frame"), "dir_0100": summ(0x100, 0x200),
                      "aria_4A00": summ(0x4A00, 0x6980), "shared_6980": summ(0x6980, 0x6E00),
                      "nonFF_blocks": ["0x%04X" % i for i in nonff]}))
c("config allow-reset 1")
c("run 1500")
for k in ["START", "START", "A", "A"]:
    c("press %s 4 90" % k)
dump("fusion_own")
c("fill 0x0E000100 0x100 0xA5")
c("fill 0x0E004A00 0x2400 0xA5")
dump("prefill")
c("reset"); c("config allow-reset 1")
c("run 1500")
dump("reboot1500")
for k in ["START", "START", "A", "A"]:
    c("press %s 4 90" % k)
c('screenshot "%s" force' % os.path.join(out, "after_inputs.png"))
dump("after_inputs")
p.stdin.write("quit\n"); p.stdin.flush(); p.wait(timeout=30)
