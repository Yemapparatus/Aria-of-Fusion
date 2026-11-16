#!/usr/bin/env python3
"""samus-pickups spike (m7, research only): the canister of 00-05 broken by her, its Fusion item and its jingle.
Builds the check's mode image (tools/emu_checks/samus_pickups.py), breaks the canister, dumps the item's entity and
a room pickup of ours for comparison, takes the item, then records per frame the jingle state (the unit's PK+2,
PK+0x1B), Aria's player 0 and 1 status words and her sound bridge's last request. build/samus-pickups/canister.json.

    python3 tools/spikes/samus-pickups/canister.py [frames]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C  # noqa: E402
from emu_checks import samus_pickups as K  # noqa: E402
import layout  # noqa: E402
import sram_trace as T  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-pickups")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    C.set_out(os.path.join(ROOT, "build", "samus-pickups", "check-images"))
    img, info = C.build_variant("pickups-samus-mars-demo", units="all", cold_boot_arrival="aria:castle-corridor-00-00",
                                hero_units=True, fusion_base="mars-demo", cold_boot_hero="samus",
                                samus_pickups=K.SEED)
    ours = K._symbol(os.path.join(ROOT, info["units"]["samus"]["elf"]), "sm_pk_update")
    delta = layout.load().aria_delta
    t = T.Tracer(img, os.path.join(OUT, "tmp-can"), timeout=60)
    P, res = [], {}
    p = K.SB_.AP.Play(t, P)
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        for _ in range(300):
            t.run(3)
            if t.read(0x02000064, 8) == 1 and t.read(0x0203F400 + 0x1C0 + 4, 8) == 1:
                break
        K.to_room(p, t, True, (0, 5), (215, 300))
        t.run(4)
        pl = K.pool(t, delta, ours)
        room_item = next(e for e in pl if e["upd"] == "ours")
        res["room_item_raw"] = t.mem(K.P0 + room_item["slot"] * K.SLOT, K.SLOT).hex()
        can = next(e for e in pl if e["flag"] == 1)
        res["can_frames"] = K.SB_.hit_one(t, K.P0 + can["slot"] * K.SLOT, True, 90)
        t.keys("none")
        t.run(12)
        it = next((e for e in K.pool(t, delta, ours) if e["flag"] == 1 and e["upd"] == "ours"), None)
        res["item"] = it
        if it:
            res["item_raw"] = t.mem(K.P0 + it["slot"] * K.SLOT, K.SLOT).hex()
            res["oam"] = K.SL_oam(t)
            t.shot(os.path.join(OUT, "can-item.png"))
            K.hold_on(t, 60, 383, 20)
            t.run(10)
            it2 = next((e for e in K.pool(t, delta, ours) if e["flag"] == 1 and e["upd"] == "ours"), None)
            res["item_away"] = it2
            res["oam_away"] = [o for o in K.SL_oam(t) if 0x1C0 <= o["tile"] < 0x1D0]
            res["shadow_away"] = t.mem(0x03000C58, 0x400).hex()
            res["ctl_b4"] = list(t.mem(0x0203B0B4, 4))
            t.shot(os.path.join(OUT, "can-item-away.png"))
            print("away", it2, res["oam_away"], res["ctl_b4"])
            K.hold_on(t, it["x"], it["y"] + 8, 3)
            rows = []
            for k in range(n):
                rows.append([k, t.read(K.PK + 2, 8), t.read(K.PK + 0x1B, 8), "%08X" % t.read(0x03005360 + 4),
                             "%08X" % t.read(0x030053E0 + 4), t.read(K.SND + 0x1C, 16), t.read(0x02000064, 8),
                             K.her(t)["energy"]])
                if k < 12:
                    K.hold_on(t, it["x"], it["y"] + 8, 1)
                else:
                    t.run(1)
            res["rows"] = rows
    finally:
        t.close()
    K.json.dump(res, open(os.path.join(OUT, "canister.json"), "w"), indent=1, default=str)
    a, b = bytes.fromhex(res["room_item_raw"]), bytes.fromhex(res.get("item_raw", "00" * 0x84))
    print("item", res.get("item"))
    print("differing bytes (offset: room item / canister item):",
          ["%02X:%02X/%02X" % (i, a[i], b[i]) for i in range(0x84) if a[i] != b[i]])
    for r in res.get("rows", [])[:20] + res.get("rows", [])[20::20]:
        print(r)


if __name__ == "__main__":
    main()
