#!/usr/bin/env python3
"""Compare two verify_*_gameplay runs (native vs foreign): per frame, whether the PCM buffer is
identical, the summed absolute difference, and the channels each run had busy.
usage: verify_compare.py DIR_NATIVE DIR_FOREIGN   (prints a table; writes compare.json in DIR_FOREIGN)"""
import json, pathlib, sys

a, b = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
la, lb = json.loads((a / "log.json").read_text()), json.loads((b / "log.json").read_text())
rows = []
for fa, fb in zip(la["frames"], lb["frames"]):
    n = fa["n"]
    pa, pb = (d / ("pcm-%03d.bin" % n) for d in (a, b))
    xa, xb = pa.read_bytes(), pb.read_bytes()
    diff = sum(abs(((p + 128) & 255) - ((q + 128) & 255)) for p, q in zip(xa, xb))
    nz = sum(1 for v in xb if v)
    rows.append({"n": n, "tag": fa["tag"], "same": xa == xb, "absdiff": diff, "foreign_nonzero": nz,
                 "native_ch": [(c["ch"], c["type"], c["wav"]) for c in fa["chans"]],
                 "foreign_ch": [(c["ch"], c["type"], c["wav"], c["cur"], c.get("count", c.get("vars"))) for c in fb["chans"]],
                 "p0": (fa["p0_status"], fb["p0_status"]), "reverb": (fa["reverb"], fb["reverb"])})
    print(n, fa["tag"], "same" if xa == xb else "DIFF %d" % diff, rows[-1]["p0"], rows[-1]["foreign_ch"])
(b / "compare.json").write_text(json.dumps(rows, indent=1))
