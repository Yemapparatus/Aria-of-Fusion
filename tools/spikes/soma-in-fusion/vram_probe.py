"""DISPCNT/OBJ mapping in both games, Aria OBJ VRAM slot table, Soma OAM entries and palette use during idle,
attack (B) and slide.  Usage: python3 -I vram_probe.py"""
import json, sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
from emu import Emu, AOS_ROM, MF_ROM, OUT, PLAYER
out = {}
f = Emu(MF_ROM, aos=False); f.cmd("loadstate %s/fusion-try.state" % OUT); f.run(2)
d = f.rd(0x04000000, 16); out["fusion_dispcnt"] = hex(d); out["fusion_obj_1d"] = bool(d & 0x40)
oam = f.rb(0x07000000, 1024)
used = [i for i in range(128) if struct.unpack_from("<H", oam, i * 8)[0] & 0x300 != 0x200]
out["fusion_oam_live"] = len(used)
tiles = sorted(set(struct.unpack_from("<H", oam, i * 8 + 4)[0] & 0x3FF for i in used))
out["fusion_oam_tile_indices"] = tiles[:40]
f.close()
a = Emu(AOS_ROM); a.cmd("loadstate %s/aria-control.state" % OUT); a.run(2)
d = a.rd(0x04000000, 16); out["aria_dispcnt"] = hex(d); out["aria_obj_1d"] = bool(d & 0x40)
def snap(tag):
    tab = a.rb(0x02012FF0, 0x80)
    oam = a.rb(0x07000000, 1024)
    live = [i for i in range(128) if struct.unpack_from("<H", oam, i * 8)[0] & 0x300 != 0x200]
    ents = [(i, hex(struct.unpack_from("<H", oam, i*8+4)[0] & 0x3FF), struct.unpack_from("<H", oam, i*8+4)[0] >> 12) for i in live]
    out[tag] = {"vram_slot_table": tab.hex(), "slot_count": a.rd(0x02013070, 8), "oam_live": len(live), "oam_tile_pal": ents[:24],
                "player_0x5A_pal": (a.rd(PLAYER + 0x5A, 8) >> 3) & 0xF, "weapon_ptr": hex(a.rd(0x0201311C))}
snap("aria_idle")
a.cmd("keys B"); a.run(6); snap("aria_attack_f6"); a.cmd("keys none"); a.run(30)
a.cmd("writebytes 0x02013392 100000"); a.wr(0x02013396, 8, 2)
a.cmd("keys DOWN"); a.run(3); a.cmd("keys DOWN+A"); a.run(3); snap("aria_slide"); a.cmd("keys none"); a.run(30)
a.close()
print(json.dumps(out, indent=1))
