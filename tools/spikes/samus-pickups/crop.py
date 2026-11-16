#!/usr/bin/env python3
"""samus-pickups spike: crop a screenshot and zoom it (PNG in, PNG out; no third-party packages).

    python3 tools/spikes/samus-pickups/crop.py IN.png OUT.png x y w h [zoom]
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "tools"))
import title_art  # noqa: E402

src, out, x, y, w, h = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7])
zoom = int(sys.argv[7]) if len(sys.argv) > 7 else 6
_, _, rows = title_art.read_png(src)
title_art.write_png(out, [r[x:x + w] for r in rows[y:y + h]], zoom)
