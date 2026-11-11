"""character-swap spike, step 2: drive a swap test ROM (swap-hook.asm) in the headless runner.

Boots the test ROM to Soma's first control frame, then in two rooms swaps Soma -> Julius -> Soma in place (mailbox
trigger), plays a few actions after each swap, tries the L+R+SELECT chord once, and records per checkpoint:
screenshot, JuliusMode, slot 0 (update ptr, position, flags), HP/MP, the 0x190-byte player save block (diffed against
the start), occupied entity slots 0x00-0x1A and counts in the room/particle ranges, the OBJ VRAM slot table, OBJ palette
rows 0-1, visible OAM entries, and the hook's game-frame counter (to see lag frames around a swap).
Writes only build/character-swap/<tag>/. One runner process, well under 60 s.
Usage: python3 -I swap_run.py <rom> <tag>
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
SAVEBLK, SAVELEN = 0x0201325C, 0x190
log = {"rom": os.path.basename(rom), "checkpoints": [], "events": []}
aria_new_game(e)
start_block = e.rb(SAVEBLK, SAVELEN)
log["controlFrame"] = e.cmd("status")["frame"]


def ents():
    raw = e.rb(PLAYER, 0xE0 * 0x84)
    occ = {}
    room = part = 0
    for i in range(0xE0):
        upd = int.from_bytes(raw[i * 0x84:i * 0x84 + 4], "little")
        if not upd:
            continue
        if i <= 0x1A:
            occ[hex(i)] = hex(upd)
        elif i <= 0x48:
            room += 1
        else:
            part += 1
    return occ, room, part


def oam_visible():
    o = e.rb(0x07000000, 0x400)
    n = 0
    for i in range(128):
        a0 = int.from_bytes(o[i * 8:i * 8 + 2], "little")
        a1 = int.from_bytes(o[i * 8 + 2:i * 8 + 4], "little")
        if (a0 & 0x300) == 0x200:
            continue
        y, x = a0 & 0xFF, a1 & 0x1FF
        if (160 <= y < 224) or (240 <= x < 480):
            continue
        n += 1
    return n


def cp(name, shot=True):
    blk = e.rb(SAVEBLK, SAVELEN)
    occ, room, part = ents()
    p = e.rb(PLAYER, 0x84)
    c = {
        "name": name, "frame": e.cmd("status")["frame"],
        "game": e.rd(0x02000010, 8), "menu": e.rd(0x02000064, 8), "lock": e.rd(0x0200001B, 8),
        "room": hex(e.rd(0x02000088)), "julius": e.rd(0x02013266, 8),
        "swaps": e.rd(SWB, 16), "hookFrames": e.rd(SWB + 2, 16),
        "p_update": hex(int.from_bytes(p[0:4], "little")),
        "p_xy_px": [int.from_bytes(p[0x42:0x44], "little", signed=True), int.from_bytes(p[0x46:0x48], "little", signed=True)],
        "cam_xy_px": [e.rds(0x0200A09A, 16), e.rds(0x0200A09E, 16)],
        "p_state_0A": p[0x0A], "p_flags58": hex(p[0x58]), "p_flags10": p[0x10:0x14].hex(),
        "playerPtrs": [hex(e.rd(0x02013110)), hex(e.rd(0x02013168))],
        "hp_mp": [e.rd(0x0201327A, 16), e.rd(0x0201327C, 16)],
        "saveBlockDiffVsStart": {hex(SAVEBLK + i): [start_block[i], blk[i]] for i in range(SAVELEN) if blk[i] != start_block[i]},
        "slots00_1A": occ, "roomEnts": room, "particles": part,
        "objSlotTable": e.rb(0x02012FF0, 0x80).hex(),
        "objPalRow0": e.rb(0x05000200, 32).hex(), "objPalRow1": e.rb(0x05000220, 32).hex(),
        "oamVisible": oam_visible(),
    }
    if shot:
        e.cmd("screenshot %s/%s.png force" % (odir, name))
    log["checkpoints"].append(c)
    return c


def swap(name, settle=10):
    # wait until the per-frame hook runs (it is paused during the area-name banner, dialogue, menus)
    waited = 0
    h = e.rd(SWB + 2, 16)
    while waited < 400:
        e.run(1)
        waited += 1
        if e.rd(SWB + 2, 16) != h:
            break
    f0 = e.rd(SWB + 2, 16)
    e.wr(MAIL, 8, 1)
    e.run(settle)
    f1 = e.rd(SWB + 2, 16)
    log["events"].append({"swap": name, "waitedForHook": waited, "hookFramesInSettle": [f1 - f0, settle],
                          "vcountBeforeAfter": [e.rd(SWB + 0x14, 16), e.rd(SWB + 0x16, 16)],
                          "julius": e.rd(0x02013266, 8)})
    return cp(name)


def to_next_room(direction, maxf=1800):
    r0 = e.rd(0x02000088)
    e.keys(direction)
    spent = 0
    while spent < maxf:
        e.run(30)
        spent += 30
        if e.rd(0x02000088) != r0:
            break
        if spent % 120 == 0:
            e.keys(direction + "+A")
            e.run(20)
            spent += 20
            e.keys(direction)
    e.keys("none")
    e.until(300, 0x02000064, 8, "==", 1)
    e.run(30)
    return e.rd(0x02000088) != r0


# ---- room 1 (start room)
cp("r1-0-soma-start")
e.keys("RIGHT"); e.run(40); e.keys("none"); e.run(10)
cp("r1-1-soma-mid")
swap("r1-2-julius-after-swap")
e.run(30); cp("r1-3-julius-idle30")
e.press("B", 4, 2); cp("r1-4-julius-attack")
e.run(30)
e.keys("LEFT"); e.run(20); e.keys("LEFT+A"); e.run(15); cp("r1-5-julius-jump"); e.keys("none"); e.run(40)
cp("r1-6-julius-landed")
swap("r1-7-soma-back")
e.run(30); e.press("B", 4, 2); cp("r1-8-soma-attack")
e.run(40)
# chord test: L+R held, then SELECT
e.keys("L+R"); e.run(4); e.keys("L+R+SELECT"); e.run(2); e.keys("none"); e.run(20)
cp("r1-9-chord")
log["events"].append({"chord": "L+R then SELECT", "julius": e.rd(0x02013266, 8), "menu": e.rd(0x02000064, 8)})
if e.rd(0x02000064, 8) != 1:  # map opened: close it
    e.press("SELECT", 4, 30); e.press("B", 4, 30)
    e.until(300, 0x02000064, 8, "==", 1)
if e.rd(0x02013266, 8) == 1:
    swap("r1-10-soma-again")
# mid-air swap: jump, swap 12 frames into the jump, trace y and state
e.keys("A"); e.run(12)
y0 = e.rds(PLAYER + 0x46, 16)
e.wr(MAIL, 8, 1)
trace = []
for i in range(40):
    e.run(1)
    trace.append([e.rd(0x02013266, 8), e.rds(PLAYER + 0x46, 16), e.rd(PLAYER + 0x0A, 8), e.rds(PLAYER + 0x4C, 32)])
e.keys("none")
log["events"].append({"midAirSwap": {"yBefore": y0, "trace_mode_y_state_vy": trace}})
cp("r1-11-after-midair-swap")
e.run(30)
if e.rd(0x02013266, 8) == 1:
    swap("r1-12-soma-again")
# ---- room 2
ok = to_next_room("RIGHT")
log["events"].append({"room2": ok})
cp("r2-0-soma-arrived")
e.keys("RIGHT"); e.run(30); e.keys("none"); e.run(10)
swap("r2-1-julius")
e.keys("RIGHT+A"); e.run(20); cp("r2-2-julius-jump"); e.keys("none"); e.run(40)
e.press("B", 4, 2); cp("r2-3-julius-attack"); e.run(30)
swap("r2-4-soma")
e.keys("LEFT"); e.run(30); e.keys("none"); e.run(10)
cp("r2-5-soma-walk")
# ---- back through the door as Julius, to see a room load with a swapped hero
if e.rd(0x02013266, 8) == 0:
    swap("r2-6-julius-again")
ok = to_next_room("LEFT")
log["events"].append({"backToRoom1AsJulius": ok})
cp("r3-0-julius-after-door")
swap("r3-1-soma")
e.run(60); cp("r3-2-soma-60")
log["final"] = e.close()
with open(os.path.join(odir, "log.json"), "w") as f:
    json.dump(log, f, indent=1)
print(json.dumps({"events": log["events"], "final": log["final"].get("result") if isinstance(log["final"], dict) else None}, indent=1))
