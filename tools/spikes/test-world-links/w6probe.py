#!/usr/bin/env python3
"""Tester spike: does a link on the SECOND exit record of a door (aria/bound-03-23-left) fire while the first record
(aria/dance-hall-03-23-west) is unlinked? Rule W6 says it cannot. Uses build/test-world-links/w6-second-record.json."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cross3
from cross3 import C, crossings, projconfig
out = os.path.join(projconfig.BUILD, "test-world-links", "emu"); C.set_out(out)
lf = "build/test-world-links/w6-second-record.json"
raw = crossings.load(links=lf); model = crossings.resolve(raw, C.layout.load())
recs = {"%s/%s" % (e, a["name"]): a for e in ("fusion", "aria") for a in raw[e]["arrivals"]}
ids = {"%s/%s" % (e, a["name"]): a["id"] for e in ("fusion", "aria") for a in model[e]["arrivals"]}
r = cross3.one("w6-second", "aria:dance-hall-03-23", "LEFT", "aria/bound-03-23-left", lf,
               {"aria/bound-03-23-left": "fusion/s1-s2-tube-s1"}, recs, ids, out)
print({k: v for k, v in r.items() if k != "runner"})
