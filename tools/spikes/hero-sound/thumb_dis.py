#!/usr/bin/env python3
"""hero-sound spike: disassemble a stretch of a vanilla ROM as Thumb (to the terminal only; nothing is stored).

    python3 tools/spikes/hero-sound/thumb_dis.py fusion|aria ADDR LEN [--base mars]"""
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import projconfig  # noqa: E402


def main(argv):
    game, addr, n = argv[0], int(argv[1], 0), int(argv[2], 0)
    cfg = projconfig.load()
    path = projconfig.path(cfg, "FUSION_ROM" if game == "fusion" else "ARIA_ROM")
    if "--base" in argv:
        import fusion_base
        path = fusion_base.rom_path(argv[argv.index("--base") + 1]) if hasattr(fusion_base, "rom_path") else path
    with open(path, "rb") as fh:
        fh.seek(addr - 0x08000000)
        data = fh.read(n)
    objdump = projconfig.tool(cfg, "objdump")
    with tempfile.NamedTemporaryFile(suffix=".bin") as tf:
        tf.write(data)
        tf.flush()
        out = subprocess.run([objdump, "-D", "-b", "binary", "-marm", "-Mforce-thumb", "--adjust-vma=0x%X" % addr,
                              tf.name], capture_output=True, text=True, check=True).stdout
    print("\n".join(l for l in out.splitlines() if ":\t" in l))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
