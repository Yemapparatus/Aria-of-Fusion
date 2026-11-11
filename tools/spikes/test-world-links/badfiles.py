#!/usr/bin/env python3
"""Write hand-made bad world-link files into build/test-world-links/bad/ (tester's spike)."""
import json, os, sys
out = sys.argv[1]
def L(*p): return [{"exit": a, "arrival": b} for a, b in p]
F1, F1b = "fusion/s1-west-tube", "fusion/s1-s2-tube-s1"      # out left, out right
AL, AR = "aria/bound-00-04-left", "aria/bound-00-04-right"  # out left (in right), out right (in left)
AR2 = "aria/bound-00-07-right"
EL = "fusion/md-s1-elev-md"
cases = {
 "good-pair": L((F1, AR), (AR, F1)),
 "end-twice": L((F1, AR), (AR, F1), (F1, AR2), (AR2, F1)),
 "arrival-twice-dup-record": L((F1, "aria/dance-hall-03-23"), ("aria/dance-hall-03-23", F1),
                               (F1b, "aria/bound-03-23-right"), ("aria/bound-03-23-right", F1b)),
 "wrong-facing": L((F1, AL), (AL, F1)),
 "one-way": L((F1, AR)),
 "unknown-name": L((F1, "aria/no-such-room"), ("aria/no-such-room", F1)),
 "self-link": L((AL, AL)),
 "elev-fusion-horizontal": L((EL, F1), (F1, EL)),
 "excluded-forbidden": L((F1, "aria/bound-02-13-right"), ("aria/bound-02-13-right", F1)),
 "shadowed-exit": L((F1, AR), ("aria/bound-03-23-left", F1)),
 "missing-arrival-field": [{"exit": F1}],
 "non-boundary": L((F1, "aria/dance-hall-03-20"), ("aria/save-room-03-21", F1)),
 "vanilla-partner-link": L(("fusion/s1-west-tube", "fusion/s1-s3-tube-s3"), ("fusion/s1-s3-tube-s3", "fusion/s1-west-tube")),
 "empty": [],
}
for n, links in cases.items():
    with open(os.path.join(out, n + ".json"), "w") as f:
        json.dump({"rules": "world", "links": links}, f, indent=1)
print(" ".join(cases))
