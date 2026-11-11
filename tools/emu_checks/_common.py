"""Shared helpers for the emulator checks (tools/emu_checks/*.py). Not a check module (leading underscore).

A check is a function () -> (ok: bool, result: dict). It writes what it wants to keep under out_dir(<check name>)
and builds the image variants it needs with build_variant(), which places them under <test out>/images/<variant>/
so two people running checks with different --out folders never share an image.
"""
import os
import sys

TOOLS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import build_combined  # noqa: E402
import emu  # noqa: E402
import layout  # noqa: E402
import projconfig  # noqa: E402
import savelayout  # noqa: E402

_STATE = {"out": os.path.join(projconfig.BUILD, "test")}

# Fusion (mf decomp): gMainGameMode s16; 0 = title, 6 = erase-all-saves prompt, 7 = file select or intro.
F_MODE, F_TITLE, F_ERASE_SRAM, F_FILESELECT_OR_INTRO = 0x03000BDE, 0, 6, 7
F_FRAME16 = 0x03000002            # gFrameCounter16Bit, +1 per main-loop pass
# Aria: frame counter, game state, input lock, menu state, room, HP, player update pointer (DS EMULATOR-TESTS).
A_FRAME, A_GS, A_LOCK, A_MENU, A_ROOM, A_HP, A_PUPD = (0x02000000, 0x02000010, 0x0200001B, 0x02000064, 0x02000088,
                                                       0x0201327A, 0x020004E4)
# I/O registers compared between runs (readable ones only; DMA addresses and FIFOs are write-only).
IO_REGS = [("DISPCNT", 0x04000000), ("DISPSTAT", 0x04000004), ("BG0CNT", 0x04000008), ("BG1CNT", 0x0400000A),
           ("BG2CNT", 0x0400000C), ("BG3CNT", 0x0400000E), ("WININ", 0x04000048), ("WINOUT", 0x0400004A),
           ("BLDCNT", 0x04000050), ("BLDALPHA", 0x04000052), ("SOUNDCNT_L", 0x04000080), ("SOUNDCNT_H", 0x04000082),
           ("SOUNDCNT_X", 0x04000084), ("SOUNDBIAS", 0x04000088), ("DMA0CNT_H", 0x040000BA), ("DMA1CNT_H", 0x040000C6),
           ("DMA2CNT_H", 0x040000D2), ("DMA3CNT_H", 0x040000DE), ("TM0CNT_H", 0x04000102), ("TM1CNT_H", 0x04000106),
           ("TM2CNT_H", 0x0400010A), ("TM3CNT_H", 0x0400010E), ("KEYCNT", 0x04000132), ("IE", 0x04000200),
           ("WAITCNT", 0x04000204), ("IME", 0x04000208)]


def set_out(path):
    _STATE["out"] = os.path.abspath(path)


def out_root():
    return _STATE["out"]


def out_dir(check):
    d = os.path.join(_STATE["out"], check)
    os.makedirs(d, exist_ok=True)
    return d


def rom(game):
    return projconfig.path(projconfig.load(), "FUSION_ROM" if game == "fusion" else "ARIA_ROM")


def build_variant(name, **opts):
    """Build an image variant under <test out>/images/<name>/ (about 1 s). Returns (image path, build info).

    opts are build_combined.build()'s. save_layer defaults to on; a check that proves something about the engines
    without the kernel's save layer passes save_layer=False. The environment variable AOF_TEST_SAVE_LAYER=0 turns
    the default off for every check that does not say (used to measure the crossings with and without the save
    layer, docs/design/m1-shared-save.md); variants built that way get a "-nosave" suffix so the two never mix."""
    if "save_layer" not in opts and os.environ.get("AOF_TEST_SAVE_LAYER", "1") == "0":
        opts["save_layer"] = False
        name += "-nosave"
    d = os.path.join(_STATE["out"], "images", name)
    info = build_combined.build(out_dir=d, **opts)
    return os.path.join(d, "combined.gba"), info


def token_layout():
    ho = layout.load().raw["handover"]
    return int(ho["token"], 0), int(ho["token_salt"], 0)


def token_check(arrival):
    _, salt = token_layout()
    return (((arrival & 0xFF) + (arrival >> 8)) ^ salt) & 0xFF


def read_token(r):
    """(check, id, valid) of the token bytes in a running emulator (validity without the arrival-count test)."""
    addr, _ = token_layout()
    c, lo, hi = (r.read(addr + i, 8) for i in range(3))
    aid = lo | hi << 8
    return c, aid, c == token_check(aid)


def io_snapshot(r):
    return {n: r.read(a, 16) for n, a in IO_REGS}


def until_title_aria(r, maxf=3000):
    """Run to Aria's title (game state 1) and then to input unlock. Returns (title_frame, unlock_frame) or Nones."""
    met, fr = r.until(maxf, A_GS, 8, "==", 1)
    if not met:
        return None, None
    met2, fr2 = r.until(maxf, A_LOCK, 8, "==", 0)
    return fr, (fr2 if met2 else None)


def need(path, hint):
    if not os.path.isfile(path):
        raise SystemExit("missing %s: run `%s` first" % (os.path.relpath(path, projconfig.ROOT), hint))


Runner = emu.Runner
RunnerError = emu.RunnerError
diff_checkpoint = emu.diff_checkpoint
diff_clean = emu.diff_clean
STACK_RESIDUE = emu.STACK_RESIDUE
