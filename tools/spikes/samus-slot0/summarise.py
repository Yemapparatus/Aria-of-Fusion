"""samus-slot0 spike: summarise a census.csv (slot_watch dump) per field and context. Usage: summarise.py CSV"""
import collections
import csv
import sys

CTX = {"0": "outside", "1": "own-update", "2": "other-entity", "3": "post-step", "4": "other-post", "5": "own-second", "6": "other-second"}
PH = {"1": "walk", "2": "combat", "3": "pause", "4": "idle", "5": "door", "6": "save"}
rows = list(csv.DictReader(open(sys.argv[1])))
f = collections.defaultdict(lambda: collections.defaultdict(set))
for r in rows:
    o = int(r["offset"], 16)
    c = CTX[r["ctx"]]
    f[o][(c, r["kind"])].add((r["pc"], r["width"]))
    f[o][("phase", r["kind"])].add(PH.get(r["phase"], r["phase"]))
print("offset | own R/W | foreign readers (ctx:pc) | foreign writers (ctx:pc) | phases")
for o in sorted(f):
    d = f[o]
    own = "%d/%d %d/%d" % (len(d[("own-update", "r")]), len(d[("own-update", "w")]), len(d[("own-second", "r")]), len(d[("own-second", "w")]))
    fr = sorted("%s:%s" % (c[:5], pc) for c in ("outside", "other-entity", "post-step", "other-post", "other-second")
                for pc, w in d[(c, "r")])
    fw = sorted("%s:%s" % (c[:5], pc) for c in ("outside", "other-entity", "post-step", "other-post", "other-second")
                for pc, w in d[(c, "w")])
    ph = ",".join(sorted(d[("phase", "r")] | d[("phase", "w")]))
    print("0x%03X | %s | %s | %s | %s" % (o, own, " ".join(fr), " ".join(fw), ph))
