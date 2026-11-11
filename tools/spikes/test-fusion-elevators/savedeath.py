"""Tester (test-fusion-elevators): right after an elevator arrival (stopped on the platform) make a save-point save
through the front-probe test unit, set energy to 20, then die (kernel_restore_entry). Log where Samus comes back.
usage: savedeath.py BASE START [nosave]   Output build/test-fusion-elevators/savedeath/<tag>/."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from emu_checks import _common as C  # noqa
from emu_checks import fusion_elevator as E  # noqa
base, start = sys.argv[1], sys.argv[2]
nosave = len(sys.argv) > 3
BOX = 0x03007FE0
C.set_out(os.path.join(C.projconfig.BUILD, "test-fusion-elevators"))
tag = "-".join(sys.argv[1:])
out = C.out_dir(os.path.join("savedeath", tag))
arr, _ = E._ends()
b = None if base == "vanilla" else base
links = E.write_chain_links(out, E.chain_order(E.SECTORS))
img, _ = C.build_variant("savedeath-%s%s" % (start, C.base_suffix(b)), units="fusion", test_hooks="front-probe",
                         start_arrival="fusion:%d" % arr[start]["id"], links=links, front_end=True, **C.base_opts(b))
import sram_trace as T
from emu_checks import frontend_common as F
r = F.tracer(img, out)
r.fail = None
r.sram_load(b"\x00" * 0x8000)
r.cmd("reset")
F.wait_screen(r)
aid = None
for _ in range(4):
    F.key(r, "A")
    aid = F.catch_entry(r, 30)
    if aid:
        break
ENTRY = aid
res = {"tag": tag, "entry": ENTRY}


def probe(cmd, a1=0):
    for i in range(1, 4):
        r.write(BOX + i, 8, a1 if i == 1 else 0)
    r.write(BOX + 15, 8, 0)
    r.write(BOX, 8, cmd)
    for _ in range(120):
        r.run(1)
        if r.read(BOX + 15, 8) == cmd | 0x80:
            return [r.read(BOX + 4 + i, 8) for i in range(11)]
    return [r.read(BOX + i, 8) for i in range(16)]


try:
    a = dict(arr[start], door_bottom=arr[start]["area"] == 0)
    res["arrive"], res["arrive_problems"] = E._arrive(r, out, "a", a, False)
    res["before_save"] = E._sample(r)
    if not nosave:
        res["save"] = probe(1)
    r.write(0x3001310, 16, 20)
    r.run(2)
    res["death"] = probe(2)
    ch, prev = [], None
    for i in range(700):
        r.run(1)
        s = E._sample(r)
        k = (s["mode"], s["sub1"], s["area"], s["room"], s["pose"], s["token"])
        if k != prev:
            ch.append([i, s["mode"], s["sub1"], s["area"], s["room"], s["door"], s["pose"], s["x"], s["y"], s["token"]])
            prev = k
        if i in (100, 300, 699):
            r.shot(os.path.join(out, "d%03d.png" % i))
    res["changes"] = ch
    res["energy_end"] = r.read(0x03001310, 16)
    res["fail"] = r.fail
finally:
    res["report"] = str(r.close())[:300]
json.dump(res, open(os.path.join(out, "res.json"), "w"), indent=0)
print("ok")
