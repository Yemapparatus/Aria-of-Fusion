"""Adversarial walk of the bound-* ends in the aria-bounds image (front-probe, no links).
python3 tools/spikes/test-aria-bounds/probe_ends.py IMAGE FIRST LAST IDLE OUTJSON
Per end: probe hand-over, control; walk BACK through the door he came in by (into the arrival-side neighbour);
idle IDLE frames there (HP, mode, room before/after; screenshot); walk back into the transition room (a vanilla door
entry of that same end) and compare room, position, camera, facing, cur sector/room with the record."""
import json, os, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C
from emu_checks import aria_bounds as AB
from emu_checks.aria_crossing import TOKEN, image_room, sx, P, A_CAM_X, A_CAM_Y
import sram_trace as T

img, first, last, idle, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
odir = os.path.dirname(outp)
recs = AB.bound_arrivals()

def state(t):
    return {"room": "0x%08X" % t.read(C.A_ROOM), "px": [sx(t.read(P + 0x42, 16)), sx(t.read(P + 0x46, 16))],
            "camera": [t.read(A_CAM_X, 16), t.read(A_CAM_Y, 16)], "facing_left": bool(t.read(P + 0x58, 8) & 0x40),
            "cur": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)], "hp": t.read(C.A_HP, 16),
            "gs": t.read(C.A_GS, 8), "menu": t.read(C.A_MENU, 8), "token": "0x%06X" % (t.read(TOKEN) & 0xFFFFFF)}

def door(t, key, maxf=300):
    t.keys(key)
    met, fr = t.until(maxf, C.A_MENU, 8, "==", 3)
    if not met:
        t.keys("none")
        return False
    met2, _ = t.until(90, C.A_MENU, 8, "==", 1)
    t.keys("none")
    t.run(2)
    return met2

t = T.Tracer(img, os.path.join(odir, "scratch-%d" % first), timeout=58)
res = []
try:
    for k in range(first, last + 1):
        rec = recs[k]
        r = {"end": rec["name"]}
        res.append(r)
        if k:
            t.write(AB.BOX + 1, 8, rec["id"] & 0xFF); t.write(AB.BOX + 2, 8, rec["id"] >> 8)
            t.write(AB.BOX + 15, 8, 0); t.write(AB.BOX, 8, AB.CMD_HANDOVER)
        rows = AB.run_rows(t, 90 if k else 120)
        a = AB.arrive(t, rec, rows, 0, cold_boot=not k)
        r["arrive_ok"], r["arrive_state"] = a["ok"], a.get("state")
        if a.get("frames_handover_to_control") is None:
            continue
        t.run(5)
        back = "RIGHT" if rec["facing"] else "LEFT"   # toward the door he came in by
        fwd = "LEFT" if rec["facing"] else "RIGHT"
        r["back_out_ok"] = door(t, back)
        r["in_neighbour"] = state(t)
        r["neighbour_cur_equals_record"] = r["in_neighbour"]["cur"] == [rec["cur_sector"], rec["cur_room"]]
        t.run(idle)
        r["after_idle"] = state(t)
        t.shot(os.path.join(odir, "idle-%02d-%s.png" % (k, rec["name"])))
        r["walk_back_in_ok"] = door(t, fwd)
        s = state(t)
        r["vanilla_entry"] = s
        r["vanilla_vs_record"] = {
            "room": s["room"] == "0x%08X" % image_room(rec["room"]),
            "px": s["px"] == [rec["x"], rec["y"]], "camera": s["camera"] == [rec["cam_x"], rec["cam_y"] + 48],
            "facing": s["facing_left"] == bool(rec["facing"]), "cur": s["cur"] == [rec["cur_sector"], rec["cur_room"]]}
        r["vs_arrival_state"] = {kk: (a["state"][kk if kk != "cur" else "cur_sector_room"], s[kk])
                                 for kk in ("px", "camera", "cur")}
        t.keys("none")
        # leave the transition room through the far door so the next hand-over starts from an ordinary room
finally:
    t.close()
json.dump(res, open(outp, "w"), indent=1)
for r in res:
    print(r["end"], "arrive", r.get("arrive_ok"), "back", r.get("back_out_ok"), "nbcur", r.get("neighbour_cur_equals_record"),
          "hp", (r.get("in_neighbour") or {}).get("hp"), "->", (r.get("after_idle") or {}).get("hp"),
          "gs", (r.get("after_idle") or {}).get("gs"), "in", r.get("walk_back_in_ok"), "vanilla_vs_rec", r.get("vanilla_vs_record"),
          "van_px", (r.get("vanilla_entry") or {}).get("px"), "van_cur", (r.get("vanilla_entry") or {}).get("cur"))
