#!/usr/bin/env python3
"""Spike (lane H): a copy of a save chip with its directory's write counter set to SEQ (both copies, checksums made
again), so that the kernel screen's music roll at power-on (src/kernel/front.c theme_roll) picks the other theme.

    python3 tools/spikes/hammer-music/reseq.py IN.sav OUT.sav SEQ
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
from emu_checks import frontend_common as F  # noqa: E402
from emu_checks import frontend_music as FM  # noqa: E402


def main(argv):
    src, dst, seq = argv[0], argv[1], int(argv[2])
    chip = bytearray(open(src, "rb").read())
    d = F.S.parse_directory(chip)[0]
    rec = F.S.pack_directory(seq, d["active"], d["live"], d["flags"], d["committed"], d["saves"], d["pending"],
                             d["heroes"], d["shared_live"], d["shared_committed"])
    for off in (F.S.dir_primary, F.S.dir_backup):
        chip[off:off + len(rec)] = rec
    assert F.S.parse_directory(chip)[0]["seq"] == seq
    open(dst, "wb").write(bytes(chip))
    print("seq", d["seq"], "->", seq, "theme", FM.model_roll(seq)[1])


if __name__ == "__main__":
    main(sys.argv[1:])
