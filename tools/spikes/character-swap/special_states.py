"""character-swap spike, step 3: swaps in awkward states, on a swap test ROM (VARIANT 1 recommended).
In the second room (Castle Corridor entrance): (a) swap 8 frames into a jump, trace y/state/vy;
(b) swap 3 frames into an attack; (c) 20 swaps, one every 3 frames, then check entity slots, the OBJ VRAM slot table
and the player block; (d) swap while an enemy is touching the hero (walk into the zombies), trace HP/state.
Writes only build/character-swap/<tag>/. One runner process, well under 60 s.
Usage: python3 -I special_states.py <rom> <tag>
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Emu, OUT, aria_new_game, PLAYER  # noqa: E402

rom, tag = sys.argv[1], sys.argv[2]
odir = os.path.join(OUT, tag)
os.makedirs(odir, exist_ok=True)
e = Emu(rom)
SWB, MAIL = 0x0203F800, 0x0203F810
res = {}
aria_new_game(e)
# go to room 2
r0 = e.rd(0x02000088)
e.keys("RIGHT")
for _ in range(60):
    e.run(30)
    if e.rd(0x02000088) != r0:
        break
e.keys("none")
h = e.rd(SWB + 2, 16)
for _ in range(400):  # wait out the area-name banner (hook paused)
    e.run(1)
    if e.rd(SWB + 2, 16) != h:
        break
e.run(20)
start_blk = e.rb(0x0201325C, 0x190)


def slots():
    raw = e.rb(PLAYER, 0x1A * 0x84)
    return {hex(i): hex(int.from_bytes(raw[i * 0x84:i * 0x84 + 4], "little")) for i in range(0x1A) if raw[i * 0x84:i * 0x84 + 4] != b"\0\0\0\0"}


def used_obj():
    t = e.rb(0x02012FF0, 0x80)
    return "".join("U" if t[i * 8] else "." for i in range(16))


def tr(n):
    out = []
    for _ in range(n):
        e.run(1)
        out.append([e.rd(0x02013266, 8), e.rds(PLAYER + 0x42, 16), e.rds(PLAYER + 0x46, 16), e.rd(PLAYER + 0x0A, 8),
                    round(e.rds(PLAYER + 0x4C) / 65536, 3), e.rd(0x0201327A, 16)])
    return out


# (a) mid-air
e.keys("A"); e.run(8)
res["a_midair_before"] = tr(1)
e.wr(MAIL, 8, 1)
res["a_midair_trace_mode_x_y_state_vy_hp"] = tr(45)
e.keys("none"); e.run(20)
e.cmd("screenshot %s/a-after-midair.png force" % odir)
# (b) mid-attack
e.keys("B"); e.run(3)
res["b_slots_before"] = slots()
e.wr(MAIL, 8, 1); e.run(2); e.keys("none")
res["b_slots_after"] = slots()
res["b_state_after"] = tr(20)
e.cmd("screenshot %s/b-after-attack-swap.png force" % odir)
# (c) 20 swaps, one every 3 frames
res["c_obj_before"] = used_obj()
n0 = e.rd(SWB, 16)
for _ in range(20):
    e.wr(MAIL, 8, 1); e.run(3)
res["c_swaps_done"] = e.rd(SWB, 16) - n0
e.run(30)
res["c_obj_after"] = used_obj()
res["c_slots_after"] = slots()
blk = e.rb(0x0201325C, 0x190)
res["c_block_diff"] = {hex(0x0201325C + i): [start_blk[i], blk[i]] for i in range(0x190) if blk[i] != start_blk[i]}
res["c_mode"] = e.rd(0x02013266, 8)
e.cmd("screenshot %s/c-after-20-swaps.png force" % odir)
# (d) walk into the zombies and swap on contact
hp0 = e.rd(0x0201327A, 16)
e.keys("RIGHT")
hit = None
for f in range(400):
    e.run(1)
    if e.rd(0x0201327A, 16) < hp0 or e.rd(PLAYER + 0x0A, 8) in (0x0C, 0x0D):
        hit = f
        break
e.keys("none")
res["d_hit_frame"] = hit
res["d_at_hit"] = tr(1)
e.wr(MAIL, 8, 1)
res["d_after_swap_trace"] = tr(40)
e.cmd("screenshot %s/d-after-hurt-swap.png force" % odir)
res["final"] = e.close().get("result")
with open(os.path.join(odir, "special.json"), "w") as f:
    json.dump(res, f, indent=1)
print(json.dumps(res))
