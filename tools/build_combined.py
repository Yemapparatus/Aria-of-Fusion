#!/usr/bin/env python3
"""Assemble the combined 32 MiB image.

    python3 tools/build_combined.py [--units all|none|fusion|aria|fusion,aria] [--out-dir build/<variant>]
                                    [--cold-boot-arrival ID] [--test-hooks NAME[,NAME]] [--define NAME=VALUE]...
                                    [--no-save-layer] [--fusion-base vanilla|mars]

Needs build/aria/aria-relocated.bin from tools/reloc_aria.py (`make aria-reloc`).

Image (addresses from layout.json):
  0x08000000  Fusion, unchanged except header word 0 (`b kernel_boot`) and the guarded patches of the applied units
  0x08800000  Aria relocated by ARIA_DELTA (its own header copy there is inert data), plus guarded patches
  0x09000000  the kernel unit (src/kernel), always applied
  regions     the hook units chosen with --units (src/fusion -> fusion_hooks, src/aria -> aria_hooks) and the
              test-only units chosen with --test-hooks (src/kernel/testhooks/<name> -> test_hooks)
  elsewhere   0xFF

Options:
  --units              hook units to apply (default all). With none, the image behaves as the v0 boot selector did:
                       the kernel's only engine patch (Fusion's L+R gate) is inert without a pending arrival.
  --out-dir            output folder under build/ (default build/): <dir>/combined.gba, <dir>/combined.json, and
                       the intermediates in <dir>/units/ and <dir>/gen/. Use one folder per variant.
  --cold-boot-arrival  the kernel starts this arrival at power-on instead of the selector: "aria:0" (Aria's normal
                       boot), "fusion:1", "aria:dance-hall-03-23" (by name) or a number such as 0x8001.
  --test-hooks         test-only units (tools/emu_checks use them), e.g. fusion-to-aria.
  --define             extra build define for every unit (as --defsym / -D), e.g. AOF_TEST_HANDOVER_FRAME=200.
  --fusion-base        the Fusion ROM to build on (layout.json "fusion_bases", tools/fusion_base.py): vanilla (the
                       default) or mars (MARS's 0.14.1 base patch applied to the verified ROM at build time; needs the
                       local patch file named by MARS_BASE_PATCH). Guards, engine symbols and unit code paths follow
                       the base (docs/design/m1-mars-base.md).
  --no-save-layer      leave the kernel's save layer out (AOF_SAVE_LAYER = 0 and no patch of group "save"): the
                       image then treats the save chip exactly as the two vanilla games do, which is what the
                       baseline and hand-over checks compare frame for frame with vanilla. Default: save layer on.

The header stays valid: Nintendo logo and title/code/complement are Fusion's, the complement is recomputed and
checked (it covers 0xA0-0xBC, which word 0 is not part of).

The save layer (docs/design/m1-shared-save.md) shares the 32 KiB save chip: layout.json "save" gives the rows, the
build generates <out>/gen/aof_save_layout.h and .inc from it, and the kernel's patches of group "save" confine each
engine to its rows. Live copies are not written or used by the engine units yet, so an arrival still starts the
target engine from its own fresh state.
"""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crossings  # noqa: E402
import fusion_base as fbase  # noqa: E402
import layout  # noqa: E402
import patchspec  # noqa: E402
import projconfig  # noqa: E402
import savelayout  # noqa: E402
import units as unitlib  # noqa: E402
import verify_roms  # noqa: E402

KEY_BITS = {"A": 0, "B": 1, "SELECT": 2, "START": 3, "RIGHT": 4, "LEFT": 5, "UP": 6, "DOWN": 7, "R": 8, "L": 9}
HOOK_UNITS = ("fusion", "aria")
LIMITATIONS = ("Each engine is confined to its rows of the save chip. Leaving through a crossing writes the hero's live "
               "copy and an arrival resumes from it (docs/design/m1-shared-save.md section 16); every cold boot "
               "(power-on, BIOS soft reset) starts a new adventure; the games' own saves do not join the adventure "
               "(no commit hooks yet). Emulator-verified only.")
LIMITATIONS_NO_SAVE = ("Built with --no-save-layer: each game uses the save chip as if alone, and every crossing "
                       "destroys the other game's saves.")
NO_ARRIVAL = 0xFFFF


class BuildError(RuntimeError):
    pass


def arm_b(src, dst):
    """ARM `b dst` placed at src (always-condition). Reach is +-32 MiB."""
    off = dst - (src + 8)
    if off & 3 or not (-(1 << 25) <= off < (1 << 25)):
        raise ValueError("ARM branch out of range: 0x%08X -> 0x%08X" % (src, dst))
    return 0xEA000000 | ((off >> 2) & 0xFFFFFF)


def decode_arm_b(word, src):
    """Target of an always-condition ARM `b` at src; ValueError if word is not one."""
    if word >> 24 != 0xEA:
        raise ValueError("not an ARM b instruction: 0x%08X" % word)
    off = word & 0xFFFFFF
    if off & 0x800000:
        off -= 0x1000000
    return src + 8 + off * 4


def header_complement(hdr):
    """GBA header checksum byte 0xBD: -(sum of 0xA0..0xBC) - 0x19, mod 256. The BIOS refuses a wrong value."""
    return (-(sum(hdr[0xA0:0xBD]) + 0x19)) & 0xFF


def parse_units(spec):
    """'all' | 'none' | 'fusion' | 'aria' | 'fusion,aria' -> tuple of hook unit names."""
    if spec in ("all", None):
        return HOOK_UNITS
    if spec == "none":
        return ()
    names = tuple(s for s in spec.split(",") if s)
    for n in names:
        if n not in HOOK_UNITS:
            raise BuildError("unknown hook unit %r (choose from all, none, %s)" % (n, ", ".join(HOOK_UNITS)))
    return tuple(n for n in HOOK_UNITS if n in names)


def build(units="all", out_dir=None, cold_boot_arrival=None, test_hooks=(), defines=None, quiet=True,
          save_layer=True, fusion_base=None):
    """Build one image variant. Returns the info dict also written to <out_dir>/combined.json."""
    out_dir = os.path.abspath(out_dir or projconfig.BUILD)
    if not projconfig.under_build(out_dir):
        raise BuildError("refusing to write outside build/: %s" % out_dir)
    cfg, L = projconfig.load(), layout.load()
    base = fusion_base or fbase.default(L)
    try:
        roms = {"fusion": fbase.rom(base, cfg, L), "aria": verify_roms.verified_rom("aria", cfg, L)}
        base_defs = fbase.defines(base, L)
    except fbase.BaseError as e:
        raise BuildError(str(e))
    rel_path = os.path.join(projconfig.BUILD, "aria", "aria-relocated.bin")
    if not os.path.isfile(rel_path):
        raise BuildError("missing %s: run `make aria-reloc` first" % rel_path)
    with open(rel_path, "rb") as f:
        rel = f.read()
    if len(rel) != len(roms["aria"]):
        raise BuildError("%s has the wrong size" % rel_path)
    hook_units = parse_units(units) if isinstance(units, str) or units is None else tuple(units)
    test_hooks = tuple(t for t in (test_hooks.split(",") if isinstance(test_hooks, str) else test_hooks) if t)

    # Crossing data -> generated tables and the per-engine arrival counts the kernel validates against.
    gen = os.path.join(out_dir, "gen")
    try:
        model = crossings.generate(gen, L)
        cold = NO_ARRIVAL if cold_boot_arrival in (None, "") else crossings.parse_arrival(str(cold_boot_arrival), model)
    except crossings.CrossingError as e:
        raise BuildError("crossings: %s" % e)
    counts = crossings.counts(model)
    ho = L.raw["handover"]
    all_defs = {"AOF_TOKEN": int(ho["token"], 0), "AOF_TOKEN_SALT": int(ho["token_salt"], 0),
                "AOF_HANDOVER_SYNC_LINE": int(ho["sync_line"]),
                "AOF_ARRIVALS_FUSION": counts["fusion"], "AOF_ARRIVALS_ARIA": counts["aria"],
                "AOF_COLD_BOOT_ARRIVAL": cold, "AOF_BOOT_KEY_MASK": 1 << KEY_BITS[L.boot_selector["key"]],
                "AOF_SAVE_LAYER": 1 if save_layer else 0}
    for k, v in base_defs.items():
        all_defs[k] = v
    for k, v in (defines or {}).items():
        if k in all_defs:
            raise BuildError("--define %s would override a build setting" % k)
        all_defs[k] = v
    incs = [os.path.join(projconfig.ROOT, "src", "kernel", "include"), gen]
    S = savelayout.load()
    os.makedirs(gen, exist_ok=True)
    for name, asm in (("aof_save_layout.h", False), ("aof_save_layout.inc", True)):
        with open(os.path.join(gen, name), "w") as f:
            f.write(S.header(asm=asm))

    known = unitlib.discover(L)
    for t in test_hooks:
        if t not in known or not known[t].test:
            raise BuildError("unknown test hook %r (have: %s)" % (t, ", ".join(n for n, u in known.items() if u.test)))
    udir = os.path.join(out_dir, "units")
    regions = {r["name"]: r for r in L.regions}
    cursor = {}

    def place(u):
        r = regions[u.region]
        base = cursor.get(u.region, r["start"])
        return base, r["end"]

    built = {}
    order = ["kernel"] + list(hook_units) + list(test_hooks)
    kernel_exports = {}
    for name in order:
        u = known[name]
        ubase, limit = place(u)
        extra_src = []
        if not u.test and u.engine in ("fusion", "aria"):
            extra_src.append(os.path.join(gen, "crossings_%s.s" % u.engine))
        try:
            b = unitlib.build(u, ubase, limit, cfg, L, all_defs, incs, extra_src,
                              kernel_exports if name != "kernel" else {}, os.path.join(udir, name), base)
        except unitlib.UnitError as e:
            raise BuildError(str(e))
        b["base"] = ubase
        built[name] = b
        cursor[u.region] = (ubase + b["size"] + 0xFF) & ~0xFF
        if name == "kernel":
            kernel_exports = dict(b["globals"])

    k = built["kernel"]
    if k["base"] != L.boot_selector["address"] or k["globals"].get("kernel_boot", (None,))[0] != k["base"]:
        raise BuildError("kernel_boot must be at 0x%08X (layout.json boot_selector)" % L.boot_selector["address"])
    # The crt0 addresses the kernel names must be where each ROM header's entry branch points.
    for eng, sym in (("fusion", "fusion_crt0"), ("aria", "aria_crt0")):
        want = L.to_combined(eng, decode_arm_b(int.from_bytes(roms[eng][0:4], "little"), 0x08000000))
        if k["engine_symbols"][sym]["value"] != want:
            raise BuildError("src/kernel/symbols.txt %s is not the %s entry point 0x%08X" % (sym, eng, want))

    fus, ari = L.games["fusion"], L.games["aria"]
    img = bytearray(bytes([L.fill]) * L.image_size)
    img[L.offset(fus["base"]):L.offset(fus["base"]) + len(roms["fusion"])] = roms["fusion"]
    img[L.offset(ari["base"]):L.offset(ari["base"]) + len(rel)] = rel
    for b in built.values():
        img[L.offset(b["base"]):L.offset(b["base"]) + b["size"]] = b["bin"]

    # Guarded patches of every applied unit (the kernel's included).
    pats = []
    try:
        for name in order:
            pats += [p for p in patchspec.load(known[name].file("patches.json"), known[name])
                     if save_layer or p.get("group") != "save"]

        def ctx_for(uname):
            b = built[uname]
            syms = {kk: (v["addr"], v["kind"]) for kk, v in b["engine_symbols"].items()}
            for src in (kernel_exports, b["globals"]):
                for kk, v in src.items():
                    if kk in syms and syms[kk] != v:
                        raise patchspec.PatchError("unit %s: symbol %s has two values" % (uname, kk))
                    syms[kk] = v
            return patchspec.Context(cfg, syms, os.path.join(udir, uname, "patches"))
        report = patchspec.apply(pats, roms, L, img, ctx_for, base)
    except patchspec.PatchError as e:
        raise BuildError(str(e))

    # Header: Fusion's, with the entry word redirected to the kernel.
    img[0:4] = arm_b(L.image_base, L.boot_selector["address"]).to_bytes(4, "little")
    img[0xBD] = header_complement(img)
    if img[0x04:0xA0] != roms["aria"][0x04:0xA0]:  # both carry the same Nintendo logo; a mismatch means a bad header
        raise BuildError("header logo check failed")
    if img[0xB2] != 0x96 or header_complement(img) != img[0xBD]:
        raise BuildError("header fixed byte or complement check failed")

    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "combined.gba")
    with open(out, "wb") as f:
        f.write(img)
    rel_ = lambda p: os.path.relpath(p, projconfig.ROOT)  # noqa: E731
    info = {"out": rel_(out), "size": len(img),
            "units": {n: {"dir": rel_(known[n].dir), "region": known[n].region, "base": "0x%08X" % b["base"],
                          "bytes": b["size"], "elf": rel_(b["elf"]), "test": known[n].test}
                      for n, b in built.items()},
            "hook_units": list(hook_units), "test_hooks": list(test_hooks),
            "cold_boot_arrival": None if cold == NO_ARRIVAL else "0x%04X" % cold,
            "defines": {kk: "0x%X" % v for kk, v in sorted(all_defs.items())},
            "kernel_symbols": {kk: "0x%08X" % unitlib.sym_value(v) for kk, v in sorted(kernel_exports.items())},
            "patches": report, "arrivals": crossings.summary(model),
            "fusion_entry": "0x%08X" % k["engine_symbols"]["fusion_crt0"]["value"],
            "aria_entry": "0x%08X" % k["engine_symbols"]["aria_crt0"]["value"],
            "kernel_boot": "0x%08X" % k["base"], "boot_key_for_aria": L.boot_selector["key"],
            "title": img[0xA0:0xAC].rstrip(b"\0").decode("ascii"), "game_code": img[0xAC:0xB0].decode("ascii"),
            "complement": "0x%02X" % img[0xBD], "save_layer": bool(save_layer),
            "limitations": LIMITATIONS if save_layer else LIMITATIONS_NO_SAVE}
    if base != fbase.VANILLA:
        info["fusion_base"] = {"name": base, "family": fbase.family(base, L),
                               "rom_sha1": hashlib.sha1(roms["fusion"]).hexdigest()}
    with open(os.path.join(out_dir, "combined.json"), "w") as f:
        json.dump(info, f, indent=1)
    if not quiet:
        brief = dict(info)
        brief.pop("kernel_symbols")
        brief.pop("arrivals")
        print(json.dumps(brief, indent=1))
    return info


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--units", default="all")
    ap.add_argument("--out-dir", default=projconfig.BUILD)
    ap.add_argument("--cold-boot-arrival", default=None)
    ap.add_argument("--test-hooks", default="")
    ap.add_argument("--define", action="append", default=[], metavar="NAME=VALUE")
    ap.add_argument("--no-save-layer", action="store_true")
    ap.add_argument("--fusion-base", default=None)
    a = ap.parse_args()
    defs = {}
    for d in a.define:
        if "=" not in d:
            raise SystemExit("--define needs NAME=VALUE")
        n, v = d.split("=", 1)
        defs[n.strip()] = int(v, 0)
    try:
        build(a.units, a.out_dir, a.cold_boot_arrival, a.test_hooks, defs, quiet=False,
              save_layer=not a.no_save_layer, fusion_base=a.fusion_base)
    except BuildError as e:
        raise SystemExit("build_combined: %s" % e)


if __name__ == "__main__":
    main()
