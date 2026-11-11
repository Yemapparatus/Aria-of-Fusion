"""samus-all tour (docs/design/port-samus-all.md). Builds the image (Aria unit, cold-boot arrival, test unit samus-all)
under build/samus-all/, runs one tracer session (< 60 s): walk, jump, morph and roll, shoot, take the right door of
03-20, and samples Samus, slot 0, her projectiles, the hurt count and the IWRAM word 0x03004810. Screenshots under
build/samus-all/<arrival>-tour/.

    python3 tools/spikes/samus-all/run_all.py [--arrival dance-hall-03-20] [--hit]
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_combined  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-all")
CTL = 0x0203B000
SD = 0x02035800 + 0x1244
PROJ = 0x02035800 + 0x960
P = 0x020004E4
A_MENU, A_FRAME, HP, ROOM = 0x02000064, 0x02000000, 0x0201327A, 0x02000088


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


TILE_OFF = (0, 32, 20, 52, 64, 96)


def tiles_ok(t):
    """Her six tile strips in OBJ VRAM (tile 0x380 + Fusion tile) against the ROM source last copied: bytes that
    differ per strip (0 = intact). Something else writing her slot shows here."""
    out = []
    for k in range(6):
        src, n = t.read(CTL + 0x78 + 4 * k), t.read(CTL + 0xA8 + 2 * k, 16)
        if not src or not n:
            out.append(None)
            continue
        if k < 2:
            n = min(n, 20 * 32)     # strips 2-3 (legs, tiles 20 / 52) are written after and overlap a long body strip
        a, b = t.mem(src, n), t.mem(0x06010000 + (0x380 + TILE_OFF[k]) * 32, n)
        out.append(sum(1 for x, y in zip(a, b) if x != y))
    return out


def sample(t, tag):
    projs = [i for i in range(16) if t.read(PROJ + i * 0x20, 8) & 1]
    return {"tag": tag, "frame": t.frame(), "aria_frame": t.read(A_FRAME), "menu": t.read(A_MENU, 8),
            "upd": t.read(CTL + 4), "cost": t.read(CTL + 8, 16), "max_cost": t.read(CTL + 0xA, 16),
            "crumb": t.read(CTL + 0x16, 8), "oam": t.read(CTL + 0x14, 8), "hp": t.read(HP, 16),
            "hurts": t.read(CTL + 0x38), "room": hex(t.read(ROOM)), "resync": t.read(CTL + 0x10),
            "samus_xy_px": [t.read(SD + 0x16, 16) // 4 - 64, t.read(SD + 0x18, 16) // 4], "pose": t.read(SD + 1, 8),
            "projs": projs, "pflags": t.read(CTL + 0x40, 8), "hits": t.read(CTL + 0x42, 16), "hit_hp": s16(t.read(CTL + 0x44, 16)), "hit_ret": t.read(CTL + 0x46, 8), "hit_slot": t.read(CTL + 0x47, 8), "hits_handler": t.read(CTL + 0x4A, 8),
            "seg": [t.read(CTL + 0x60 + i, 8) for i in range(9)], "seg_max": [t.read(CTL + 0x98 + i, 8) for i in range(9)],
            "waitcnt": hex(t.read(0x04000204, 16)),
            "tile_parts": t.read(CTL + 0x1C), "tiles_bad": tiles_ok(t),
            "oam_place": [t.read(CTL + 0xB4 + i, 8) for i in range(4)], "place_cost": [t.read(CTL + 0xB8, 8), t.read(CTL + 0xB9, 8)],
            "slots": [t.read(0x02012FF0 + 8 * i, 8) for i in range(16)],
            "iwram_4810": hex(t.read(0x03004810)), "cam": [t.read(0x0200A09A, 16), t.read(0x0200A09E, 16)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arrival", default="dance-hall-03-20")
    ap.add_argument("--hit", action="store_true", help="CTL+0x40 bit2: her shots call Aria's DamageEnemy")
    ap.add_argument("--old-swap", action="store_true", help="CTL+0x41 bit1: leave 0x03004810 out of the swap")
    ap.add_argument("--nobuild", action="store_true")
    ap.add_argument("--weak", action="store_true", help="after her first hit, set that enemy's HP to 1 (kill test)")
    ap.add_argument("--hp", type=int, default=None, help="set Aria's HP word before the walk back left (death test)")
    ap.add_argument("--fusion-base", default="vanilla", help="vanilla, mars or mars-demo")
    ap.add_argument("--out", default=os.path.join("build", "samus-fix"), help="output folder under build/")
    ap.add_argument("--set", action="append", default=[], help="CTL_OFFSET=VALUE (u8) written on the first frame")
    a = ap.parse_args()
    global OUT
    OUT = os.path.join(ROOT, a.out)
    d = os.path.join(OUT, "img-%s-%s" % (a.fusion_base, a.arrival))
    if not a.nobuild:
        build_combined.build(units="aria", out_dir=d, cold_boot_arrival="aria:" + a.arrival, test_hooks=("samus-all",),
                             fusion_base=a.fusion_base)
    od = os.path.join(OUT, a.fusion_base + "-" + a.arrival + "-tour" + ("-hit" if a.hit else "")
                      + ("-oldswap" if a.old_swap else "") + ("-weak" if a.weak else "") + "".join("-s" + x.replace("=", "_") for x in a.set) + ("-hp%d" % a.hp if a.hp is not None else ""))
    os.makedirs(od, exist_ok=True)
    res = {"samples": []}
    t = T.Tracer(os.path.join(d, "combined.gba"), os.path.join(OUT, "scratch"), timeout=58)
    S = lambda tag: res["samples"].append(sample(t, tag))
    try:
        met, fr = t.until(1500, A_MENU, 8, "==", 1)
        res["in_play_frame"] = fr if met else None
        # Switches are written in play: the boot and the arrival's room load clear this EWRAM (measured: a value
        # written on frame 1 was gone, so the earlier --old-swap runs ran without their switch).
        t.run(2)
        if a.old_swap:
            t.write(CTL + 0x41, 8, t.read(CTL + 0x41, 8) | 2)
        for x in a.set:
            k, v = x.split("=")
            t.write(CTL + int(k, 0), 8, int(v, 0))
        t.run(60)
        res["iwram_4810_in_play"] = hex(t.read(0x03004810))
        S("start")
        t.shot(os.path.join(od, "1-start.png"))
        EQ = 0x02035800 + 0x1310                    # gEquipment in her buffer (as samus-moves' driver)
        t.write(EQ + 0xC, 8, 0x40)                  # suitMiscStatus = SMF_MORPH_BALL
        if a.hit:
            t.write(CTL + 0x40, 8, t.read(CTL + 0x40, 8) | 4)
        t.keys("RIGHT")
        t.run(30)
        S("walk")
        t.shot(os.path.join(od, "2-walk.png"))
        t.keys("none")
        t.run(10)
        t.keys("A")
        t.run(12)
        S("jump")
        t.shot(os.path.join(od, "3-jump.png"))
        t.keys("none")
        t.run(40)
        S("landed")
        for _ in range(3):
            t.press("B", 3, 8)
        S("shoot")
        t.shot(os.path.join(od, "4-shoot.png"))
        t.keys("DOWN")
        t.run(8)
        t.keys("none")
        t.run(4)
        t.keys("DOWN")
        t.run(12)
        t.keys("none")
        t.run(10)
        S("morph")
        t.keys("RIGHT")
        t.run(20)
        S("roll")
        t.shot(os.path.join(od, "5-roll.png"))
        t.keys("none")
        t.keys("UP")
        t.run(10)
        t.keys("none")
        t.run(4)
        t.keys("UP")
        t.run(10)
        t.keys("none")
        t.run(10)
        S("unmorph")
        r0 = t.read(ROOM)
        t.keys("RIGHT")
        for i in range(40):
            if a.hit:
                t.keys("RIGHT+B" if i % 2 == 0 else "RIGHT")   # shoot while walking (hit test)
            t.run(10)
            if a.hit and i % 4 == 0:
                S("walk-shoot")
            if a.weak and t.read(CTL + 0x42, 16) >= 1 and not res.get("weakened"):
                # every live enemy entity (slots 0x1B-0x48 with an update and HP > 0) down to 1 HP
                res["weakened"] = {"slots": [], "hits_at": t.read(CTL + 0x42, 16)}
                for slot in range(0x1B, 0x49):
                    ent = P + slot * 0x84
                    if t.read(ent) and 0 < s16(t.read(ent + 0x34, 16)):
                        res["weakened"]["slots"].append([slot, s16(t.read(ent + 0x34, 16))])
                        t.write(ent + 0x34, 16, 1)
            w = res.get("weakened")
            if w and "after" not in w and t.read(CTL + 0x42, 16) > w["hits_at"]:
                slot = t.read(CTL + 0x47, 8)
                ent = P + slot * 0x84
                w["after"] = {"slot": slot, "hp": s16(t.read(ent + 0x34, 16)), "ret": t.read(CTL + 0x46, 8),
                              "state_0A": t.read(ent + 0xA, 8), "update": hex(t.read(ent)), "frame": t.frame()}
                t.shot(os.path.join(od, "5b-kill.png"))
                t.run(30)
                w["after30"] = {"hp": s16(t.read(ent + 0x34, 16)), "state_0A": t.read(ent + 0xA, 8),
                                "update": hex(t.read(ent))}
                t.shot(os.path.join(od, "5c-kill-30.png"))
            if t.read(ROOM) != r0 and t.read(A_MENU, 8) == 1:
                break
        t.keys("none")
        t.run(30)
        S("door")
        t.shot(os.path.join(od, "6-door.png"))
        if a.hp is not None:
            t.write(HP, 16, a.hp)
            t.write(CTL + 0x34, 16, a.hp)          # her last-seen HP too, so the write is not taken as a hit
        t.keys("LEFT")
        for i in range(8):
            t.run(15)
            S("left")
        if a.hp is not None:
            for i in range(16):                   # pace the corridor until a zombie hits her or the game leaves play
                t.keys("RIGHT" if i % 4 < 2 else "LEFT")
                t.run(60)
                S("after")
                if t.read(A_MENU, 8) == 2:
                    t.keys("none")
                    t.shot(os.path.join(od, "7-dying.png"))
                    t.run(200)
                    S("after-death")
                    break
            t.keys("none")
            t.shot(os.path.join(od, "8-after.png"))
        t.keys("none")
        t.run(30)
        S("end")
        res["iwram_4810_end"] = hex(t.read(0x03004810))
        t.shot(os.path.join(od, "9-end.png"))
    except Exception as e:  # noqa: BLE001
        res["error"] = repr(e)
    finally:
        t.close()
    # Tile check (verifier, 2026-11-11): samples whose body strips in VRAM differ from their ROM source. Must be 0;
    # with CTL+0xBB = 1 (the old 32-bit copy) it is not (her upper body garbled).
    res["tiles_bad_samples"] = sum(1 for s in res["samples"] if any(s["tiles_bad"][:4]))
    with open(os.path.join(od, "result.json"), "w") as f:
        json.dump(res, f, indent=1)
    for s in res["samples"]:
        print(s)
    print({k: v for k, v in res.items() if k != "samples"})


if __name__ == "__main__":
    main()
