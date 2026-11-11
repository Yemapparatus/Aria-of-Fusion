#!/usr/bin/env python3
"""test-xsound: xsound + samus-hud in one image share the mailbox 0x0203FF00. Turn samus-hud on (flag [0]=1,
source [1]=0, energy 99) after aria-route, then log the box every 10 frames for 400 frames.
usage: hud_clash.py IMAGE   (build with --test-hooks xsound,samus-hud --boot-selector)"""
import importlib.util, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import emu  # noqa: E402
spec = importlib.util.spec_from_file_location("xr", ROOT / "tools/spikes/xsound-proto/xsound_run.py")
xr = importlib.util.module_from_spec(spec); spec.loader.exec_module(xr)
BOX = 0x0203FF00
r = emu.Runner(sys.argv[1], aos=False)
log = {}
try:
    log["route"] = xr.aria_new_game(r)
    for off, v in ((1, 0), (2, 99), (3, 0), (0, 1)):
        r.cmd("write 0x%X 8 %d" % (BOX + off, v))
    rows = []
    for i in range(40):
        r.run(10)
        rows.append([r.frame()] + [r.read(BOX + k, 8) for k in (0, 1, 2, 3, 4, 12, 13)] + [r.read(BOX + 12)])
        if i == 20:
            r.shot(str(ROOT / "build/test-xsound/hud-clash.png"))
    log["rows_frame_b0_b1_b2_b3_b4_b12_b13_u32at12"] = rows
finally:
    log["report"] = r.close().get("result")
(ROOT / "build/test-xsound/hud-clash.json").write_text(json.dumps(log))
print(json.dumps(log))
