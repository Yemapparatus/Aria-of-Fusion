"""character-swap review: what does a mid-room swap do when the OBJ VRAM slots the incoming hero needs are already
taken by the room? (Soma-mode rooms may hand slots A-D to enemies; Julius's create wants 4 slots, Samus is planned
on B+F+A+E.)

Uses the study's v1 test ROM (build/character-swap/aria-swap-v1.gba) unchanged. Two cases in the start room:
  control: swap Soma -> Julius as the study did;
  full:    first mark OBJ slots A-D as used in the slot table 0x02012FF0 (byte 0 of each 8-byte entry = 1, which is
           how the study's scripts read "used"), simulating a room whose enemies took them, then swap.
Per case it records the slot table, a hash of each slot's tile rectangle in OBJ VRAM before and after the swap,
entity slots 0x00-0x1A, and a screenshot. Read-only use of the study's emu.py. One runner process per case, < 10 s.
Usage: python3 -I slot_pressure.py
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "character-swap"))
from emu import Emu, ROOT, aria_new_game, PLAYER  # noqa: E402

ROM = ROOT + "/build/character-swap/aria-swap-v1.gba"
OUT = ROOT + "/build/character-swap-review"
MAIL, SWB = 0x0203F810, 0x0203F800
BASES = [0x000, 0x080, 0x100, 0x180, 0x010, 0x090, 0x110, 0x190, 0x200, 0x280, 0x300, 0x380, 0x210, 0x290, 0x310, 0x390]


def slot_hashes(e):
    vram = e.rb(0x06010000, 0x8000)
    out = []
    for b in BASES:
        h = hashlib.sha1()
        for r in range(4):
            t = b + r * 32
            h.update(vram[t * 32:(t + 16) * 32])
        out.append(h.hexdigest()[:8])
    return out


def table(e):
    t = e.rb(0x02012FF0, 0x80)
    return "".join("U" if t[i * 8] else "." for i in range(16)), t.hex()


def ents(e):
    raw = e.rb(PLAYER, 0x1B * 0x84)
    return {hex(i): hex(int.from_bytes(raw[i * 0x84:i * 0x84 + 4], "little")) for i in range(0x1B)
            if raw[i * 0x84:i * 0x84 + 4] != b"\0\0\0\0"}


def run(case):
    e = Emu(ROM)
    aria_new_game(e)
    res = {"case": case}
    if case == "full":
        for s in (0xA, 0xB, 0xC, 0xD):
            e.wr(0x02012FF0 + s * 8, 8, 1)
        e.run(1)
    res["table_before"] = table(e)
    res["hash_before"] = slot_hashes(e)
    e.wr(MAIL, 8, 1)
    e.run(10)
    res["swaps"] = e.rd(SWB, 16)
    res["julius"] = e.rd(0x02013266, 8)
    res["table_after"] = table(e)
    res["hash_after"] = slot_hashes(e)
    res["changed_slots"] = ["%X" % i for i in range(16) if res["hash_before"][i] != res["hash_after"][i]]
    res["ents_after"] = ents(e)
    e.press("B", 4, 2)
    e.run(6)
    res["ents_attack"] = ents(e)
    e.cmd("screenshot %s/%s-julius-attack.png force" % (OUT, case))
    e.run(30)
    res["final"] = (e.close() or {}).get("result")
    return res


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    allres = [run("control"), run("full")]
    with open(os.path.join(OUT, "slot_pressure.json"), "w") as f:
        json.dump(allres, f, indent=1)
    for r in allres:
        print(json.dumps({k: v for k, v in r.items() if k not in ("hash_before", "hash_after")}))
