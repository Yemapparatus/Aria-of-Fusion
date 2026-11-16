#!/usr/bin/env python3
"""samus-speed spike (m5 48): build the MARS demo with extra defines (probe or cut switches) and run speed.py's
scenario on it. The image is built the way samus-speed-mars-demo builds its own (tools/emu_checks/samus_speed.py).

    python3 tools/spikes/samus-speed/probe.py TAG [SCENARIO] [DEFINE[=V] ...]
Output: build/samus-speed/<TAG>/ (speed.py's result.json)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from emu_checks import _common as C  # noqa: E402
from emu_checks import demo_world as W  # noqa: E402

tag = sys.argv[1]
scen = sys.argv[2] if len(sys.argv) > 2 else "00"
defs = {}
for d in sys.argv[3:]:
    k, _, v = d.partition("=")
    defs[k] = int(v, 0) if v else 1
opts = dict(C.base_opts("mars-demo"))
opts.update(W.starts())
if defs:
    opts["defines"] = defs
img, _ = C.build_variant("speed-probe-" + tag, units="all", front_end=True, hero_screen=True, hero_units=True,
                         links=W.LINKS, **opts)
env = dict(os.environ, SS_IMG_MARS=img)
sys.exit(subprocess.call([sys.executable, os.path.join(HERE, "speed.py"), "mars", scen, tag], env=env))
