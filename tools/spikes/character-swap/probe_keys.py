"""character-swap spike, step 1 (vanilla Aria only): boot to control, keep a savestate, and measure
  - the bit layout of Aria's held / pressed key words (0x02000014 / 0x02000016) for L, R, SELECT,
  - what SELECT, L+SELECT, L+R and R+SELECT do in game (menu state, game state, room) when pressed alone,
  - which slot-0 bytes change when Soma turns around (facing field).
Writes only build/character-swap/. One runner process, about 10 s.  Usage: python3 -I probe_keys.py
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Emu, AOS_ROM, OUT, aria_new_game, PLAYER  # noqa: E402

os.makedirs(OUT, exist_ok=True)
e = Emu(AOS_ROM)
aria_new_game(e)
e.cmd("savestate %s/vanilla-control.state" % OUT)
res = {"frame": e.cmd("status")["frame"]}


def snap():
    return {"game": e.rd(0x02000010, 8), "menu": e.rd(0x02000064, 8), "lock": e.rd(0x0200001B, 8),
            "room": hex(e.rd(0x02000088)), "held": hex(e.rd(0x02000014, 16)), "pressed": hex(e.rd(0x02000016, 16))}


# key layout: hold a key and read the held word on the next frame
res["keybits"] = {}
for k in ["A", "B", "SELECT", "START", "R", "L", "L+R", "L+R+SELECT"]:
    e.keys(k)
    e.run(2)
    res["keybits"][k] = {"held": hex(e.rd(0x02000014, 16))}
    e.keys("none")
    e.run(2)
# what chords do in vanilla
res["chords"] = {}
for k in ["SELECT", "L+SELECT", "R+SELECT", "L+R", "L+R+SELECT"]:
    e.cmd("loadstate %s/vanilla-control.state" % OUT)
    before = snap()
    e.press(k, 6, 30)
    after = snap()
    e.run(60)
    later = snap()
    e.shot("vanilla-after-%s.png" % k.replace("+", "_"))
    res["chords"][k] = {"before": before, "after30": after, "after90": later}
# facing: slot 0 bytes, facing right vs left
e.cmd("loadstate %s/vanilla-control.state" % OUT)
e.press("RIGHT", 4, 20)
r = e.rb(PLAYER, 0x84)
e.press("LEFT", 4, 20)
l = e.rb(PLAYER, 0x84)
res["facing_diff"] = {hex(i): [r[i], l[i]] for i in range(0x84) if r[i] != l[i]}
res["slot0_right"] = r.hex()
print(json.dumps(res, indent=1))
print(json.dumps(e.close().get("result")))
