"""Code-byte closure of Soma (player, weapons, all souls) by recursive descent (tools/romfacts.py Descent),
stopping at engine-service address bands.  Complements closure.py (which depends on Ghidra's function list,
which misses most pointer-only soul functions).  Usage: python3 -I closure2.py
"""
import collections, json, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import romfacts as RF
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
rom = open(ROOT + "/roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba", "rb").read()
used = 0x6511E8
w = lambda a: struct.unpack_from("<I", rom, a - 0x08000000)[0]
OWN = [(0x08014548, 0x08024000, "player+weapons"), (0x08024000, 0x08032444, "soul skills"),
       (0x08032444, 0x08038A38, "souls/levelling")]
def own(o):
    a = o + 0x08000000
    return any(x <= a < y for x, y, _ in OWN)
class Q(list):
    ext = collections.Counter()
    def append(self, v):
        if own(v):
            list.append(self, v)
        else:
            Q.ext[v] += 1
class D(RF.Descent):
    def __init__(self, rom, used, seeds):
        self.rom, self.used = rom, used
        self.code = bytearray(used); self.litbytes = bytearray(used)
        self.lits = set(); self.funcs = set(); self.swis = collections.Counter(); self.bad_bl = 0; self.jt_words = set()
        q = Q(seeds)
        while q:
            f = q.pop()
            if f in self.funcs or not (0 <= f < used - 1) or f & 1:
                continue
            self.funcs.add(f)
            self._walk(f, q)
roots = [0x08014628, 0x0801B0D8, 0x0801487C, 0x080221CC, 0x080224BC, 0x08022A54, 0x08022DEC]
roots += [w(0x080E1598 + 16 * i) - 1 for i in range(1, 0x38) if w(0x080E1598 + 16 * i) & 1]
roots += [w(0x080E192C + 12 * i) - 1 for i in range(1, 0x19) if w(0x080E192C + 12 * i) & 1]
roots += [w(0x080E1B08 + 12 * i) - 1 for i in range(1, 0x24) if w(0x080E1B08 + 12 * i) & 1]
roots += [w(0x080E1ED8 + 16 * i) - 1 for i in range(4)]  # Julius skills (to separate them)
d = D(rom, used, [r - 0x08000000 for r in roots])
code = sum(d.code); lit = sum(d.litbytes)
per = {n: sum(d.code[x - 0x08000000:y - 0x08000000]) + sum(d.litbytes[x - 0x08000000:y - 0x08000000]) for x, y, n in OWN}
span = {n: y - x for x, y, n in OWN}
ext = Q.ext
bands = collections.Counter()
for v, c in ext.items():
    a = v + 0x08000000
    bands["%07X" % (a >> 12 << 12)] += 1
ram = collections.Counter(); romdata = set(); base_off = collections.Counter()
for a in d.lits:
    v = struct.unpack_from("<I", rom, a)[0]
    if 0x02000000 <= v < 0x02040000: ram["EWRAM abs"] += 1
    elif 0x03000000 <= v < 0x03008000: ram["IWRAM abs"] += 1
    elif 0x08000000 + 0x0E0334 <= v < 0x08000000 + used: romdata.add(v)
    elif 0x100 <= v < 0x40000: base_off[v] += 1   # [0x084F0B14]+offset style EWRAM offsets
print(json.dumps({"functions_reached": len(d.funcs), "code_bytes": code, "literal_bytes": lit,
  "bytes_by_band_reached": per, "band_span": span, "distinct_service_targets": len(ext),
  "service_targets_by_4k_page": dict(sorted(bands.items())), "ram_literals": dict(ram),
  "ewram_offset_literals_distinct": len(base_off), "ewram_offsets_sample": sorted(hex(k) for k in base_off)[:400],
  "rom_data_literals_distinct": len(romdata)}, indent=1))
