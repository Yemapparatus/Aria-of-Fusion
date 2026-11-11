#!/usr/bin/env python3
"""Review spike R4: Fusion's InitializeGame enters GAME_MODE_ERASE_SRAM_MENU when gChangedInput == L|R at boot
(mf src/init_game.c). After a warm switch the player may still be holding keys. Hold L+R from power-on and compare
the screen at frame 400 against a run with no keys held.  python3 -I fusion_lr_boot.py FUSION.gba OUTDIR"""
import json, os, subprocess, sys
RUNNER = os.environ["DIAMONDSOUL_DIR"] + "/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0"
rom, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
for tag, keys in (("nokeys", None), ("hold_LR", "L+R")):
    p = subprocess.Popen([RUNNER, "--rom", rom, "--stdin", "--no-aos", "--hang-frames", "600"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True, bufsize=1)
    p.stdout.readline()
    def c(line):
        p.stdin.write(line + "\n"); p.stdin.flush()
        return json.loads(p.stdout.readline())
    if keys:
        c("keys %s" % keys)
    c("run 60")
    c("keys 0x0")
    c("run 340")
    c('screenshot "%s" force' % os.path.join(out, "%s.png" % tag))
    c('dump 0x03000000 0x8000 "%s"' % os.path.join(out, "%s-iwram.bin" % tag))
    print(tag, json.dumps(c("status"))[:300])
    p.stdin.write("quit\n"); p.stdin.flush(); p.wait(timeout=30)
