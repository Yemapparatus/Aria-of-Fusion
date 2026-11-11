"""The native hero with the Soma unit built in (docs/design/m3-soma-in-fusion.md 7): Samus plays exactly as without it.

soma-native  Two tracer sessions on two front-end images that differ only in --hero-units (the Soma unit and its
             nine Fusion patches, the Samus unit, and the Fusion hook's visitor_store call). In each: blank chip, New
             with SAMUS (the question's default), the tube room, a fixed key script (walk, jump, shoot, walk back), then
             LEFT into the tube: the crossing into the castle. Compared, frame for frame: the screen at 12 sample
             frames of play; at the end of play (before the crossing) EWRAM, VRAM, palette RAM, OAM and IWRAM outside
             the Soma unit's own range (0x03006000-0x0300613F) and the System stack's free part below the deepest
             frame both images reach, and words that are return addresses into the Fusion hook unit (its code is
             32 bytes longer with the hero units) (stack residue; both are reported); and the whole save chip after the
             crossing. The image without the unit is the reference: its Fusion is the base's own code (every hook of
             src/fusion is the same in both, with visitor_store empty), so "the same as the reference" is "the same as
             the game without the port".
             Also: with Samus the hero the Soma unit's state must be zero apart from its resolve marker and the
             drawing state soma_gfx.c writes (0x0300607C, a known write of the test unit as well).
soma-native-mars  The same on the MARS base.
Mutation: SOMA_NATIVE_MUTATE=switch-on sets the Soma switch at the first lit frame of the hero-units session (a
resolve that picks the wrong hero); the check must fail.
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import hashlib
import os

from . import _common as C
from . import frontend_common as F

IWRAM, EWRAM, VRAM, PAL, OAM = (0x03000000, 0x8000), (0x02000000, 0x40000), (0x06000000, 0x18000), \
    (0x05000000, 0x400), (0x07000000, 0x400)
UNIT = (0x03006000, 0x03006140)
SCRIPT = [("none", 30), ("RIGHT", 50), ("A", 12), ("none", 30), ("B", 4), ("none", 20), ("RIGHT+B", 30),
          ("none", 20), ("LEFT", 60), ("A", 8), ("LEFT", 30), ("none", 30)]


def session(img, out, tag):
    t = F.tracer(img, out, sub="tmp-" + tag)
    r = {"shots": []}
    try:
        t.sram_load(b"\x00" * 0x8000)
        t.cmd("reset")
        F.wait_screen(t)
        F.key(t, "A")
        F.key(t, "A")
        t.keys("A")                       # the question's cursor starts on SAMUS
        r["entry"] = F.catch_entry(t, 40)
        t.keys("none")
        lit = None
        for i in range(400):
            t.run(1)
            if t.read(F.F_MODE, 16) == 1 and F.frame_class(t.pixels())[0] != "black":
                lit = i
                break
        r["lit_frame"] = lit
        if tag == "units" and os.environ.get("SOMA_NATIVE_MUTATE") == "switch-on":
            t.write(0x03006000, 8, 1)     # mutation: the unit takes over although Samus is the hero
        n = 0
        for k, frames in SCRIPT:
            t.keys(k)
            t.run(frames)
            n += 1
            r["shots"].append(hashlib.sha1(t.pixels()[2]).hexdigest())
        t.keys("none")
        r["iwram"] = bytes(t.mem(*IWRAM))
        r["ewram"] = bytes(t.mem(*EWRAM))
        r["vram"] = bytes(t.mem(*VRAM))
        r["pal"] = bytes(t.mem(*PAL))
        r["oam"] = bytes(t.mem(*OAM))
        r["unit"] = bytes(t.mem(UNIT[0], UNIT[1] - UNIT[0]))
        t.pixels(os.path.join(out, tag + "-end.png"))
        t.keys("B")                     # the tube's hatch closed behind her: shoot it open
        t.run(4)
        t.keys("none")
        t.run(30)
        t.keys("LEFT")
        r["exit"] = F.catch_entry(t, 400)
        t.keys("none")
        t.run(60)
        r["chip"] = bytes(t.sram())
    finally:
        t.close()
    return r


def diff_ranges(a, b, base):
    out, start = [], None
    for i in range(len(a)):
        if a[i] != b[i]:
            if start is None:
                start = i
        elif start is not None:
            out.append((base + start, base + i))
            start = None
    if start is not None:
        out.append((base + start, base + len(a)))
    return out


def soma_native(check="soma-native", base=None):
    if C.base_unavailable(base):
        return C.base_unavailable(base)
    out = C.out_dir(check)
    common = dict(units="all", front_end=True, hero_screen=True, **C.base_opts(base))
    ref_img, _ = C.build_variant("soma-native-ref" + C.base_suffix(base), **common)
    # The native records (src/fusion, src/aria: Samus's own record at exits and saves, applied at arrivals) are
    # compiled out here: they change the chip's hero block and cost a frame at an arrival by design (heroes checks,
    # docs/design/m3-heroes.md 4). This check compares only what the hero units themselves do to Samus.
    img, _ = C.build_variant("soma-native-units" + C.base_suffix(base), hero_units=True,
                             defines={"AOF_NO_NATIVE_RECORD": 1}, **common)
    problems, res = [], {}

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    a = session(ref_img, out, "ref")
    b = session(img, out, "units")
    res["entry"] = (a["entry"], b["entry"])
    res["lit_frame"] = (a["lit_frame"], b["lit_frame"])
    res["exit"] = (a["exit"], b["exit"])
    want(a["entry"] == b["entry"] == 0x0001, "New with SAMUS entered %r", res["entry"])
    want(a["lit_frame"] == b["lit_frame"] and a["lit_frame"] is not None, "first lit frame %r", res["lit_frame"])
    want(a["exit"] == b["exit"] and a["exit"] is not None, "the crossing %r", res["exit"])
    res["screens_differ"] = [i for i, (x, y) in enumerate(zip(a["shots"], b["shots"])) if x != y]
    want(not res["screens_differ"], "screens differ at script steps %r", res["screens_differ"])
    for k, (lo, _) in (("ewram", EWRAM), ("vram", VRAM), ("pal", PAL), ("oam", OAM)):
        d = diff_ranges(a[k], b[k], lo)
        res[k + "_diff"] = [("0x%08X" % x, "0x%08X" % y) for x, y in d][:10]
        want(not d, "%s differs: %r", k, res[k + "_diff"])
    d = [(x, y) for x, y in diff_ranges(a["iwram"], b["iwram"], IWRAM[0]) if not (UNIT[0] <= x and y <= UNIT[1])]
    # Code-address residue: the Fusion hook unit is 32 bytes longer with --hero-units (visitor_store), so return
    # addresses into it that stack frames leave behind differ. A difference whose aligned words are, in both images,
    # addresses inside the Fusion hook unit's region (0x09800000-0x0980FFFF) is tolerated and reported.
    def hook_addr_words(x, y):
        for w in range(x & ~3, y, 4):
            o = w - IWRAM[0]
            va, vb = (int.from_bytes(m[o:o + 4], "little") for m in (a["iwram"], b["iwram"]))
            if va != vb and not (0x09800000 <= va < 0x09810000 and 0x09800000 <= vb < 0x09810000):
                return False
        return True
    code = [(x, y) for x, y in d if hook_addr_words(x, y)]
    res["iwram_code_address_residue"] = [("0x%08X" % x, "0x%08X" % y) for x, y in code]
    d = [r for r in d if r not in code]
    # Stack residue: differences in the free part of the stacks are tolerated only inside 0x03007C00-0x03007E5F
    # (Fusion's System stack starts at 0x03007E60; the kernel's hero call runs on it, about 320 bytes deep) and
    # 0x03007E60-0x03007F9F (the deeper System frames and the IRQ stack), and are reported.
    stack = [(x, y) for x, y in d if 0x03007C00 <= x and y <= 0x03007FA0]
    res["iwram_stack_residue"] = [("0x%08X" % x, "0x%08X" % y) for x, y in stack]
    d = [r for r in d if r not in stack]
    res["iwram_diff"] = [("0x%08X" % x, "0x%08X" % y) for x, y in d][:10]
    want(not d, "IWRAM differs outside the unit and the stack: %r", res["iwram_diff"])
    u = bytearray(b["unit"])
    nz = [UNIT[0] + i for i, v in enumerate(u) if v]
    res["unit_nonzero"] = ["0x%08X" % x for x in nz]
    want(set(nz) <= {0x03006120, 0x03006121, 0x0300607C}, "the unit's state with Samus the hero: %r",
         res["unit_nonzero"])
    want(b["unit"][0] == 0, "the switch is set with Samus the hero")
    d = diff_ranges(a["chip"], b["chip"], 0)
    res["chip_diff"] = [("0x%04X" % x, "0x%04X" % y) for x, y in d][:10]
    want(not d, "the save chip differs after the crossing: %r", res["chip_diff"])
    res["problems"] = problems
    return not problems, res


CHECKS = {"soma-native": soma_native,
          "soma-native-mars": lambda: soma_native("soma-native-mars", "mars")}
