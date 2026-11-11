#!/usr/bin/env python3
"""Round trip between the two engines over the proposed shared layout, with the proposed patches *emulated* inside
the tracer (`policy fusion` = firewall F1; `policy aria 0x4A00` = A1-A4: base shift, firewall, owned-offset format).

This is evidence that the layout and the patch semantics fit together (findings section 5.4). It is not evidence
that the patch code works: no ROM is patched here, and the emulation acts on byte accesses inside the emulator.

  R0 kernel format     blank chip; every kernel-owned byte (directory, shared blocks, spare) set to a pattern
  R1 Fusion first boot policy fusion, to the title (Fusion formats its own ranges: header invalid)
  R2 Fusion new game   file A, intro, until Samus is controllable
  R3 Aria first boot   policy aria, to the title (Aria finds no magic in its window and formats it), new game on
                       file 1, save at the statue in 0:14
  R4 Fusion again      policy fusion, to the title
  R5 Aria again        policy aria, load file 1 until Soma is controllable
After each step: how many kernel bytes, Aria-window bytes and Fusion-owned bytes changed, and by whom.

Run: python3 tools/spikes/sram/layout_roundtrip.py   (about 20 s, one tracer at a time)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import aria_sram as A  # noqa: E402
import fusion_sram as F  # noqa: E402

OUT = os.path.join(C.OUT, "roundtrip")
ARIA_BASE = 0x4A00
FUSION = [(0x0000, 0x0100), (0x0200, 0x4A00), (0x7000, 0x70C0), (0x7100, 0x7180), (0x7FE0, 0x7FF0)]
ARIA = [(ARIA_BASE, ARIA_BASE + 0x1200), (ARIA_BASE + 0x1AF8, ARIA_BASE + 0x1B00)]


def aria_magic():
    """Aria's 16-byte SRAM magic, read from the user's ROM (vanilla 0x084F0B18, the table SramInitialize copies)."""
    with open(C.rom("aria"), "rb") as f:
        f.seek(0x004F0B18)
        return f.read(16)


def owner_map():
    m = ["kernel"] * C.SRAM_SIZE
    for a, b in FUSION:
        for i in range(a, b):
            m[i] = "fusion"
    for a, b in ARIA:
        for i in range(a, b):
            m[i] = "aria"
    return m


OWN = owner_map()


def changes(before, after):
    out = {"kernel": [], "aria": [], "fusion": []}
    for i in range(C.SRAM_SIZE):
        if before[i] != after[i]:
            out[OWN[i]].append(i)
    return {k: {"bytes": len(v), "ranges": C.ranges(v)[:12]} for k, v in out.items()}


def session(game, image, policy, steps, name):
    t = C.Tracer(C.rom(game))
    try:
        t.sram_load_bytes(image, name + "-in.bin")
        t.cmd("policy " + policy)
        t.cmd("reset")
        t.cmd("trace clear")
        info = steps(t) or {}
        path = os.path.join(OUT, name + ".csv")
        t.cmd("trace save %s" % path)
        stats = t.cmd("policystats")
        after = t.sram_bytes(name + ".bin")
        with open(os.path.join(OUT, name + ".sav"), "wb") as f:
            f.write(after)
        C.shot(t, "roundtrip-" + name)
        widths = set()
        with open(path) as f:
            next(f)
            for line in f:
                widths.add(line.split(",")[4])
        info.update({"policy_dropped": stats["dropped"], "policy_moved": stats["moved"],
                     "store_widths": sorted(widths), "changed": changes(image, after)})
        return info, after
    finally:
        t.close()


def fusion_title(t):
    t.run(1500)
    return {"game_mode": t.read(F.F_MODE, 16)}


def fusion_new_game(t):
    t.run(1500)
    for k in ["START"] + ["A"] * 5:
        t.press(k, 4, 60)
    while t.frame() < 45000:
        if t.read(F.F_MODE, 16) == 1 and t.read(F.F_SUB1, 16) == 2:
            break
        t.press("A", 2, 8)
    t.run(120)
    return {"game_mode": t.read(F.F_MODE, 16), "sub_mode": t.read(F.F_SUB1, 16)}


def aria_new_and_save(t):
    A.to_title(t)
    ok = A.new_game(t)
    st = A.statue_save(t)
    st["control_after_new_game"] = ok
    st["save_slot_var"] = t.read(A.A_SAVESLOT, 8)
    return st


def aria_load(t):
    A.to_title(t)
    ok = A.load_file1(t)
    return {"control_after_load": ok, "room_ptr": "0x%08X" % t.read(A.A_ROOM)}


def main():
    os.makedirs(OUT, exist_ok=True)
    img = bytearray(b"\xFF" * C.SRAM_SIZE)
    p = C.pattern(9)
    for i in range(C.SRAM_SIZE):
        if OWN[i] == "kernel":
            img[i] = p[i]
    img = bytes(img)
    kernel_ref = img
    res = {}
    for name, game, policy, steps in (("R1_fusion_first_boot", "fusion", "fusion", fusion_title),
                                      ("R2_fusion_new_game", "fusion", "fusion", fusion_new_game),
                                      ("R3_aria_new_game_save", "aria", "aria 0x%X" % ARIA_BASE, aria_new_and_save),
                                      ("R4_fusion_again", "fusion", "fusion", fusion_title),
                                      ("R5_aria_load", "aria", "aria 0x%X" % ARIA_BASE, aria_load)):
        info, img = session(game, img, policy, steps, name)
        kernel_kept = sum(1 for i in range(C.SRAM_SIZE) if OWN[i] == "kernel" and img[i] == kernel_ref[i])
        info["kernel_bytes_intact"] = "%d/%d" % (kernel_kept, OWN.count("kernel"))
        info["aria_magic_at_base"] = img[ARIA_BASE:ARIA_BASE + 16] == aria_magic()
        info["fusion_file_A_checksum_ok"] = F.fusion_sum_ok(img[0x0200:0x1400])
        res[name] = info
        print(name, {k: v for k, v in info.items() if k != "changed"})
        for k, v in info["changed"].items():
            print("    %-6s %5d bytes changed %s" % (k, v["bytes"], v["ranges"][:6]))
    print("wrote", C.save_json(os.path.join("roundtrip", "results.json"), res))


if __name__ == "__main__":
    main()
