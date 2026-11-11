"""Break one bound-* arrival record (x of a chosen end) in the built image, then run aria-bounds on it.
Run from the repository root: python3 tools/spikes/test-aria-bounds/mutate_record.py END FIELD VALUE
FIELD: x | cur_room | facing. Output: build/test-aria-bounds/mut-<END>-<FIELD>/."""
import json, os, struct, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import _common as C
from emu_checks import aria_bounds as AB
from emu_checks.aria_crossing import image_room

end, field, value = sys.argv[1], sys.argv[2], int(sys.argv[3], 0)
OFF = {"x": (0x10, "<h"), "cur_room": (0x9, "<B"), "facing": (0xA, "<B")}
out = os.path.join(ROOT, "build", "test-aria-bounds", "mut-%s-%s" % (end, field))
C._STATE["out"] = out
C._STATE["images"] = None
rec = next(r for r in AB.bound_arrivals() if r["name"] == end)
orig = C.build_variant

def broken(name, **opts):
    img, info = orig(name, **opts)
    data = bytearray(open(img, "rb").read())
    key = struct.pack("<HHI", rec["id"], 0, image_room(rec["room"]))
    hits = [i for i in range(0, len(data) - 8, 4) if data[i:i + 8] == key]
    assert len(hits) == 1, hits
    o, f = OFF[field]
    struct.pack_into(f, data, hits[0] + o, value)
    open(img, "wb").write(bytes(data))
    print("patched record at image offset 0x%X field %s := %d" % (hits[0], field, value))
    return img, info

C.build_variant = broken
AB.C.build_variant = broken
ok, det = AB.bounds()
print("aria-bounds", "PASS" if ok else "FAIL", "failed:", det["failed"])
for e in det["ends"]:
    if e["end"] == end:
        print(json.dumps({k: e.get(k) for k in ("asserts", "state")}))
