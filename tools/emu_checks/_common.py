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


def set_images(path):
    """Where build_variant() puts its images (default <test out>/images). tools/test_emu.py --jobs gives each job
    its own folder, so two jobs never build the same variant into the same place."""
    _STATE["images"] = os.path.abspath(path) if path else None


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
    layer, docs/design/m1-shared-save.md); variants built that way get a "-nosave" suffix so the two never mix.

    front_end defaults to False here (not to build_combined's "whenever possible"): a check variant without a
    cold-boot arrival powers on to the v0 selector, so every check written before the front end (2026-11-11) still
    reaches the games' own titles and file selects. The front-end checks pass front_end=True.

    hero_screen defaults to False here (build_combined's default is True): New then begins with the default hero
    without asking, and the file lines name no hero, so the screen of every check written before the hero question
    (docs/design/m3-hero-kernel.md) is as it was. The hero checks pass hero_screen=True."""
    opts.setdefault("front_end", False)
    opts.setdefault("hero_screen", False)   # New asks no hero (checks written before m3-hero-kernel.md)
    if "save_layer" not in opts and os.environ.get("AOF_TEST_SAVE_LAYER", "1") == "0":
        opts["save_layer"] = False
        name += "-nosave"
    muts = mutations_requested()
    if muts:
        name += "-mut-" + "-".join(muts)
    d = os.path.join(_STATE.get("images") or os.path.join(_STATE["out"], "images"), name)
    info = build_combined.build(out_dir=d, **opts)
    img = os.path.join(d, "combined.gba")
    if muts:
        info["mutations"] = apply_mutations(img, info, muts)
    return img, info


# ---------------------------------------------------------------- deliberate breakage (mutation runs)
# AOF_TEST_MUTATE=name[,name] in the environment breaks every image build_variant() builds, after the build, in the
# image file under build/ (never in a source file), so a check can be watched failing. Run mutations with their own
# --out folder: python3 tools/test_emu.py --out build/mut-x CHECK. Each mutation names the base it applies to and
# does nothing to images of other bases. Results: docs/design/m1-mars-base.md.

MUTATIONS = {}


def mutation(name, doc):
    def reg(fn):
        MUTATIONS[name] = (doc, fn)
        return fn
    return reg


def mutations_requested():
    names = [m for m in os.environ.get("AOF_TEST_MUTATE", "").split(",") if m]
    for m in names:
        if m not in MUTATIONS and not m.startswith("check:"):
            raise RuntimeError("unknown AOF_TEST_MUTATE %r (have %s; check:<name> for a check's own)"
                               % (m, ", ".join(sorted(MUTATIONS))))
    return [m for m in names if not m.startswith("check:")]


def check_mutation(name):
    """True if AOF_TEST_MUTATE asks a check for its own deliberate breakage `check:<name>` (not an image change)."""
    return ("check:" + name) in os.environ.get("AOF_TEST_MUTATE", "").split(",")


def apply_mutations(img_path, info, names):
    import fusion_base
    base = (info.get("fusion_base") or {}).get("name", "vanilla")
    with open(img_path, "rb") as f:
        img = bytearray(f.read())
    notes = {}
    for n in names:
        notes[n] = MUTATIONS[n][1](img, info, base, fusion_base)
    with open(img_path, "wb") as f:
        f.write(img)
    return notes


def _restore_base_bytes(img, base, fb, at, n):
    rom = fb.rom(base)
    o = at - 0x08000000                      # Fusion sits at its vanilla base in the image (layout.json)
    img[o:o + n] = rom[o:o + n]


REQ_METROID_POOLS = (0x08087B98, 0x08081544, 0x08083DD0, 0x08079718, 0x0807E700)


@mutation("mars-req-metroids", "MARS playtest images: MARS's five pointers to its RequiredMetroidCount put back (patches "
          "fusion-mars-req-metroids-* undone): go mode asks for the bare base's 4 infant Metroids again")
def _m_reqmet(img, info, base, fb):
    if fb.like(base) != "mars":
        return "not applied (base %s)" % base
    for a in REQ_METROID_POOLS:
        _restore_base_bytes(img, base, fb, a, 4)
    return "the five literal-pool words of the MARS base restored"


@mutation("mars-exitpos", "MARS images: put MARS's own bytes back at 0x08064E38 (patch fusion-mars-exit-pos undone): "
          "an arrival is placed by MARS's SetSamusExitPos at its StartingLocation")
def _m_exitpos(img, info, base, fb):
    if fb.like(base) != "mars":
        return "not applied (base %s)" % base
    _restore_base_bytes(img, base, fb, 0x08064E38, 8)
    return "0x08064E38: 8 bytes of the MARS base restored"


@mutation("mars-backup-routine", "MARS images: the exit's call to WriteMostRecentFileBackupToSram (0x08000D34) is "
          "sent to 0x0807FB48 instead, the routine the vanilla exit uses, which MARS reuses for the opposite copy: "
          "the live copy is never written to the chip")
def _m_backup(img, info, base, fb):
    if fb.like(base) != "mars":
        return "not applied (base %s)" % base
    u = info["units"]["fusion"]
    lo = int(u["base"], 16) - 0x08000000
    hi = lo + u["bytes"]
    old, new = (0x08000D35).to_bytes(4, "little"), (0x0807FB49).to_bytes(4, "little")
    hits = [o for o in range(lo, hi - 3, 4) if img[o:o + 4] == old]
    if len(hits) != 1:
        raise RuntimeError("mars-backup-routine: expected one literal 0x08000D35 in the Fusion unit, found %d"
                           % len(hits))
    img[hits[0]:hits[0] + 4] = new
    return "literal at 0x%08X: 0x08000D35 -> 0x0807FB49" % (0x08000000 + hits[0])


@mutation("f1-firewall-off", "every image with the save layer: Fusion's SramWrite (0x08004C54) back to the base's own "
          "bytes, so Fusion stores to the whole chip")
def _m_f1(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied (no save layer)"
    _restore_base_bytes(img, base, fb, 0x08004C54, 8)
    return "0x08004C54: 8 bytes of the %s base restored" % base


@mutation("seed-swap-flip", "every image: the seed region header's swap rule byte (combined.json swap_rule.address) "
          "flipped between 0 (never) and 1 (save rooms) after the build (R2 lane P, docs/design/m14-patcher.md): the "
          "kernel reads the rule there, so a check of either rule sees the other")
def _m_seed_swap(img, info, base, fb):
    a = int(info["swap_rule"]["address"], 16)
    o = a - 0x08000000
    if img[o] not in (0, 1):
        raise RuntimeError("seed-swap-flip: the byte at 0x%08X is %d, not a swap rule" % (a, img[o]))
    img[o] ^= 1
    return "0x%08X: %d -> %d" % (a, img[o] ^ 1, img[o])


# Kernel mutations for the front end and checkpoints (docs/design/m1-front-end.md, "Proofs"). Each changes the built
# image at a kernel symbol from combined.json kernel_symbols, never a source file.

def _kernel_sym(info, name):
    v = info["kernel_symbols"].get(name)
    if v is None:
        raise RuntimeError("mutation: kernel symbol %s not in this image" % name)
    return int(v, 16) & ~1


def _thumb_return(img, info, name):
    a = _kernel_sym(info, name)
    img[a - 0x08000000:a - 0x08000000 + 2] = (0x4770).to_bytes(2, "little")      # bx lr
    return "%s (0x%08X): bx lr" % (name, a)


@mutation("k-recover-off", "the kernel never settles an interrupted commit (ksave_recover returns at once)")
def _m_recover(img, info, base, fb):
    return _thumb_return(img, info, "ksave_recover") if info.get("save_layer") else "not applied"


@mutation("k-begin-off", "kernel_save_commit_begin does nothing: no backup of the committed copy, no roll-back mark")
def _m_begin(img, info, base, fb):
    return _thumb_return(img, info, "kernel_save_commit_begin") if info.get("save_layer") else "not applied"


@mutation("k-copy-off", "the kernel's slot copy does nothing (commit and restore copy nothing)")
def _m_copy(img, info, base, fb):
    return _thumb_return(img, info, "ksave_copy_slot") if info.get("save_layer") else "not applied"


@mutation("k-copy-into-kernel-rows", "the kernel's table of slots sends Aria file 1's committed copy to chip 0x5C00 (a "
          "kernel row)")
def _m_copy_rows(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    a = _kernel_sym(info, "ksave_slot_table") + 4 * 4           # [aria][file 0][committed]
    o = a - 0x08000000
    if int.from_bytes(img[o:o + 4], "little") != 0x4A10:
        raise RuntimeError("k-copy-into-kernel-rows: table entry is not 0x4A10")
    img[o:o + 4] = (0x5C00).to_bytes(4, "little")
    return "ksave_slot_table[1][0][0] (0x%08X): 0x4A10 -> 0x5C00" % a


@mutation("k-file2-into-file1", "the kernel's table of slots sends Aria file 2's live copy to file 1's committed slot (chip "
          "0x4A10): a restore of file 2 overwrites file 1's checkpoint")
def _m_file2(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    a = _kernel_sym(info, "ksave_slot_table") + 7 * 4           # [aria][file 1][live]
    o = a - 0x08000000
    if int.from_bytes(img[o:o + 4], "little") != 0x5784:
        raise RuntimeError("k-file2-into-file1: table entry is not 0x5784")
    img[o:o + 4] = (0x4A10).to_bytes(4, "little")
    return "ksave_slot_table[1][1][1] (0x%08X): 0x5784 -> 0x4A10" % a


@mutation("k-forward-mark-off", "kernel_save_commit records the new checkpoint without the roll-forward mark (its "
          "'movs r3, #2; orrs r3, rN' that builds the pending byte becomes 'movs r3, #0; nop')")
def _m_forward(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    a = _kernel_sym(info, "kernel_save_commit") - 0x08000000
    # 'movs r3, #2' then 'orrs r3, rN' (the register changed with the shared block's code: r5 before, r4 since m3)
    hits = [o for o in range(a, a + 0x100, 2) if img[o:o + 2] == bytes.fromhex("0223")
            and (int.from_bytes(img[o + 2:o + 4], "little") & 0xFFC7) == 0x4303]
    if len(hits) != 1:
        raise RuntimeError("k-forward-mark-off: expected one 'movs r3, #2; orrs r3, rN', found %d" % len(hits))
    img[hits[0]:hits[0] + 4] = bytes.fromhex("0023c046")
    return "0x%08X: movs r3, #0; mov r8, r8" % (0x08000000 + hits[0])


@mutation("k-shared-copy-off", "the shared block's copy between committed and live does nothing (a commit keeps the "
          "old heroes in the checkpoint; a restore keeps the live ones)")
def _m_shared_copy(img, info, base, fb):
    return _thumb_return(img, info, "ksave_copy_shared") if info.get("save_layer") else "not applied"


@mutation("k-shared-seal-off", "the shared block is never sealed (no header, no CRC): no block ever checks")
def _m_shared_seal(img, info, base, fb):
    return _thumb_return(img, info, "ksave_sb_seal") if info.get("save_layer") else "not applied"


@mutation("k-front-white", "the screen's backdrop colour is white instead of black")
def _m_white(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    o = _kernel_sym(info, "kfront_palette") - 0x08000000
    img[o:o + 2] = (0x7FFF).to_bytes(2, "little")
    return "kfront_palette[0] := 0x7FFF"


@mutation("k-confirm-yes", "a confirmation (Erase, New over an adventure) starts on YES instead of NO")
def _m_yes(img, info, base, fb):
    if not info.get("save_layer"):
        return "not applied"
    o = _kernel_sym(info, "kfront_confirm_default") - 0x08000000
    img[o] = 1
    return "kfront_confirm_default := 1"


def base_suffix(base):
    """Image-variant name suffix for a Fusion base: none for the default (vanilla), "-<base>" otherwise, so the
    vanilla checks keep their variant names and images, and a base's images never mix with them."""
    return "" if base in (None, "vanilla") else "-" + base


def base_opts(base):
    """build_variant() options for a Fusion base: nothing for the default, so vanilla builds are called as before."""
    return {} if base in (None, "vanilla") else {"fusion_base": base}


def base_like(base):
    """The base whose guards, symbols and base-keyed expectations apply to `base`: "vanilla" for the default, the
    base's "like" (layout.json "fusion_bases") otherwise. A seeded MARS base (mars-demo) is like "mars"."""
    if base in (None, "vanilla"):
        return "vanilla"
    import fusion_base
    return fusion_base.like(base)


def base_missing(base):
    """None if the Fusion base can be built here, else the reason (a check that needs it reports a skip)."""
    if base in (None, "vanilla"):
        return None
    import fusion_base
    ok, msg = fusion_base.status(base)
    return None if ok else msg


def base_unavailable(base):
    """How a check that needs Fusion base `base` should end when the base cannot be built here: None if it can be
    built; (None, {"skipped": why}) when something optional is absent (MARS's base patch, or for a seeded base the
    patcher clone or its Python packages), which test_emu prints as SKIP; (False, {"problems": [...]}) when everything
    is present but the base still does not build (a wrong download or a changed seed must not make checks vanish)."""
    why = base_missing(base)
    if not why:
        return None
    import fusion_base
    import projconfig
    absent = []
    patch = fusion_base.patch_path(base)
    if not (patch and os.path.isfile(patch)):
        absent.append("MARS's base patch (MARS_BASE_PATCH)")
    if (fusion_base.info(base).get("patch") or {}).get("format") == "mars-patcher":
        import mars_seed
        import pydeps
        if not pydeps.installed():
            absent.append("the patcher's Python packages (make mars-pydeps)")
        try:
            mars_seed.patcher_dir(projconfig.load())
        except mars_seed.SeedError:
            absent.append("MARS's patcher (MARS_PATCHER)")
    if absent:
        return None, {"skipped": "Fusion base %s is not available: missing %s" % (base, ", ".join(absent))}
    return False, {"problems": ["Fusion base %s should build here but does not: %s" % (base, why)]}


def token_layout():
    ho = layout.load().raw["handover"]
    return int(ho["token"], 0), int(ho["token_salt"], 0)


def token_check(arrival):
    _, salt = token_layout()
    return (((arrival & 0xFF) + (arrival >> 8)) ^ salt) & 0xFF


def handover_row(words, arrival, start=0):
    """(i, mid): i the first index from `start` whose token word (the 32-bit read at the token) holds the complete
    token of `arrival` (its id and the right check byte), None if none does; mid the words seen before it holding the
    id without the right check byte. The kernel stores the token a byte at a time (kernel_token_write: the id's two
    bytes, then the check byte), so a frame can end between the stores (measured 2026-11-26, x-tubes-samus-mars-demo:
    0x801400, then 0x8014CE a frame later): such a word is not the hand-over; the complete one must follow, so a
    wrong check byte still fails."""
    want = token_check(arrival) | (arrival & 0xFF) << 8 | (arrival >> 8) << 16
    mid = []
    for i in range(start, len(words)):
        w = words[i] & 0xFFFFFF
        if w == want:
            return i, mid
        if (w >> 8) == arrival:
            mid.append("0x%06X" % w)
    return None, mid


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
