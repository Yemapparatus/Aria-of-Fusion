"""Tester (test-fusion-elevators): power on into an elevator arrival, press keys during the ride-in, log the outcome.
usage: ridein.py BASE(vanilla|mars) LINKS(chain|none) ACTION   ACTION: none|hold:KEY|tap:KEY@frame|pause|reset
Output: build/test-fusion-elevators/ridein/<base>-<links>-<action>/ (log.json, screenshots)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa
from emu_checks import fusion_elevator as E  # noqa
base, linkmode, action = sys.argv[1], sys.argv[2], sys.argv[3]
start = sys.argv[4] if len(sys.argv) > 4 else "md-s1-elev-md"
C.set_out(os.path.join(C.projconfig.BUILD, "test-fusion-elevators"))
tag = "%s-%s-%s-%s" % (base, linkmode, action.replace(":", "_").replace("@", "_").replace("+", "_"), start)
out = C.out_dir(os.path.join("ridein", tag))
arr, _ = E._ends()
b = None if base == "vanilla" else base
opts = dict(units="fusion", cold_boot_arrival="fusion:%d" % arr[start]["id"], **C.base_opts(b))
if linkmode == "chain":
    opts["links"] = E.write_chain_links(out, E.chain_order(E.SECTORS))
else:
    p = os.path.join(out, "nolinks.json")
    json.dump({"links": []}, open(p, "w"))
    opts["links"] = p
img, _ = C.build_variant("ridein-%s-%s%s" % (linkmode, start, C.base_suffix(b)), **opts)
r = C.Runner(img, aos=False)
log = []
res = {"tag": tag}
try:
    fade = None
    for i in range(400):
        r.run(1)
        s = E._sample(r)
        if s["token"] is None and s["mode"] == 1 and s["area"] == arr[start]["area"] and s["room"] == arr[start]["room"]:
            fade = s["frame"]
            break
    res["fade_in_frame"] = fade
    res["at_fade_in"] = s
    held = "0x0"
    for i in range(700):
        if action.startswith("hold:") and i < 300:
            held = action[5:]
        elif action.startswith("tap:"):
            k, at = action[4:].split("@")
            held = k if int(at) <= i < int(at) + 3 else "0x0"
        elif action == "pause":
            held = "START" if i in (60, 61, 62) or i in (200, 201, 202) else "0x0"
        elif action == "reset":
            held = "A+B+START+SELECT" if 60 <= i < 70 else "0x0"
        else:
            held = "0x0"
        r.keys(held)
        r.run(1)
        s = E._sample(r)
        s["keys"] = held
        log.append(s)
        if i in (30, 100, 200, 320, 699):
            r.shot(os.path.join(out, "f%03d.png" % i))
        if s["token"] is not None:
            res["token_after"] = i
            res["token"] = "0x%04X" % s["token"]
            r.shot(os.path.join(out, "token.png"))
            break
    r.keys("0x0")
    res["end"] = log[-1]
    # compress the log: print state changes
    ch = []
    prev = None
    for i, s in enumerate(log):
        k = (s["mode"], s["sub1"], s["area"], s["room"], s["pose"])
        if k != prev:
            ch.append([i, s["mode"], s["sub1"], s["area"], s["room"], s["pose"], s["x"], s["y"], s["keys"]])
            prev = k
    res["changes"] = ch
    res["fail"] = r.fail
finally:
    res["report"] = r.close().get("result")
json.dump({"res": res, "log": log}, open(os.path.join(out, "log.json"), "w"), indent=0)
print(json.dumps(res, indent=None)[:3000])
