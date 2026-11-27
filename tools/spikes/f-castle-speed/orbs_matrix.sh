#!/bin/sh
# f-castle-speed spike: samus-chaos2-orbs-mars-demo on several versions of src/samus/samus.c, each with the box test
# (the check) and the point test (its mutation, SAMUS_CHAOS2_MUTATE=point), two at a time; the source is put back at
# the end. Versions are files named samus.c.<NAME> in DIR (e.g. the lane's, m1's, m1's with a delay loop).
#     sh tools/spikes/f-castle-speed/orbs_matrix.sh DIR NAME [NAME...]
# Results: build/f-castle-speed/orbs-<NAME>-{box,point}/samus-chaos2-orbs-mars-demo/result.json; a line each.
set -u
dir=$1
shift
cp src/samus/samus.c "$dir/samus.c.keep"
for v in "$@"; do
    cp "$dir/samus.c.$v" src/samus/samus.c
    rm -rf "build/f-castle-speed/orbs-$v-box" "build/f-castle-speed/orbs-$v-point"
    python3 tools/test_emu.py --out "build/f-castle-speed/orbs-$v-box" samus-chaos2-orbs-mars-demo > /dev/null 2>&1 &
    SAMUS_CHAOS2_MUTATE=point python3 tools/test_emu.py --out "build/f-castle-speed/orbs-$v-point" \
        samus-chaos2-orbs-mars-demo > /dev/null 2>&1 &
    wait
    for k in box point; do
        python3 -c "
import json, sys
r = json.load(open(sys.argv[1]))
print(sys.argv[2], sys.argv[3], 'tries hit', r.get('hits'), 'of', r.get('tried'),
      [(x.get('hit'), x.get('box'), x.get('frames')) for x in r.get('trials', [])], 'PASS' if not r['problems'] else 'FAIL')
" "build/f-castle-speed/orbs-$v-$k/samus-chaos2-orbs-mars-demo/result.json" "$v" "$k"
        rm -rf "build/f-castle-speed/orbs-$v-$k/images"
    done
done
cp "$dir/samus.c.keep" src/samus/samus.c
