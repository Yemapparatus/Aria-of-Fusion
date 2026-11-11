"""Boot Aria to control in the first room and keep a savestate in build/soma-in-fusion/aria-control.state.
Also prints the player's start state, button config and hurtbox slot.  ~5 s.
"""
import json
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from emu import Emu, AOS_ROM, OUT, aria_new_game, PLAYER

e = Emu(AOS_ROM)
aria_new_game(e)
e.cmd("savestate %s/aria-control.state" % OUT)
info = {
    "frame": e.cmd("status")["frame"],
    "room": hex(e.rd(0x02000088)),
    "sector_room": [e.rd(0x0200009E, 8), e.rd(0x0200009F, 8)],
    "player_update": hex(e.rd(PLAYER)),
    "screen_xy_px": [e.rds(PLAYER + 0x42, 16), e.rds(PLAYER + 0x46, 16)],
    "camera_xy_px": [e.rds(0x0200A09A, 16), e.rds(0x0200A09E, 16)],
    "buttons_atk_jump_abil_guard": [hex(e.rd(0x02013398 + 2 * i, 16)) for i in range(4)],
    "hitslot_0x73": e.rd(PLAYER + 0x73, 8),
    "flags10": e.rb(PLAYER + 0x10, 4).hex(),
    "abilities_owned": e.rb(0x02013392, 3).hex(), "abil_equip": hex(e.rd(0x02013396, 8)),
    "hp_mp": [e.rd(0x0201327A, 16), e.rd(0x0201327C, 16)],
}
slot = info["hitslot_0x73"]
info["hitbox_hurtbox_raw"] = e.rb(0x03001A58 + 8 * slot, 8).hex()
e.shot("aria-control.png")
print(json.dumps(info, indent=1))
print(json.dumps(e.close().get("result")))
