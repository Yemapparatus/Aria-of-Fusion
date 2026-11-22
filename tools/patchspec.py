#!/usr/bin/env python3
"""Guarded patch sites (patches.json of each unit), applied by tools/build_combined.py.

    python3 tools/patchspec.py guard ENGINE ADDRESS LENGTH [--base B]  # print the guard (a hash, no bytes) of the
                                                             # bytes there (Fusion: of base B, default vanilla)
    python3 tools/patchspec.py check                         # check every unit's guards against the ROMs, for every
                                                             # Fusion base available here

patches.json:
    {"patches": [ {"name": "...", "at": "0x08000824", "kind": "...", "guard": {"len": 8, "sha1": "..."},
                   "engine": "fusion" (default: the unit's engine; required in the kernel unit),
                   "why": "...", "group": "save" (optional; see below), "define": "NAME" (optional),
                   <kind fields>} ]}

`group` is free-form; tools/build_combined.py leaves out every patch with "group": "save" when it builds with
--no-save-layer (the kernel's save-layer patches, docs/design/m1-shared-save.md). `define` names a build define: the
patch is applied only to images built with that define set non-zero (the Samus playtest mode's pickups, SM_PICKUPS,
set by build_combined.py --samus-pickups), and every other image is as if the patch did not exist. `check` still
checks its guard on every base. `at` is a VANILLA address of
`engine`; Aria's are translated. The guard is the SHA-1 of the `len` vanilla bytes at
`at`; the build stops if the ROM holds anything else there, and if a patch is longer than its guard or overlaps
another patch. No ROM bytes are ever written into a spec: displaced instructions are re-written as mnemonics in the
unit's own source.

Fusion bases (layout.json "fusion_bases", tools/fusion_base.py). A Fusion patch is checked against the bytes of the
base the image is built on:
    "bases": ["vanilla", "mars"]   optional: the bases the patch applies to (default: every base). A patch the
                                   chosen base does not list is left out.
    "guards": {"mars": {...}}      optional: the guard for a base whose bytes at the site differ from vanilla's.
    "guard": {...}                 the guard for every other base it applies to (the vanilla bytes). May be left
                                   out only when "guards" covers every base in "bases".
So a site MARS changes needs its own MARS guard (or is limited to the bases it is right for), and a build on a base
whose bytes are not the expected ones stops. Aria patches take neither key.

Kinds (KINDS below; add one with @kind("name") and a function (patch, ctx, site) -> bytes):
    word       "value": number (written as is, not translated)  or  "symbol": name [, "add": number]
               -> one little-endian 32-bit word (e.g. a pointer in a literal pool or a jump table).
    asm        "code": ["mnemonic", ...], "mode": "thumb" (default) | "arm"
               -> the lines assembled AT the site address, so branches, `bl` to nearby engine code and
               `ldr rX, =sym` literals resolve there. Any symbol the unit can name is available.
    longjump   "to": symbol, "reg": "r0".."r7" (Thumb) or "r0".."r12" (ARM), "mode": "thumb" (default) | "arm"
               -> ldr reg, =to ; bx reg (8 bytes in Thumb at a 4-aligned site, 10 otherwise; 12 in ARM). Clobbers
               reg. A jump, not a call: lr is untouched, so the target either returns for the patched function
               (replacing it) or re-does the displaced instructions and jumps back.
Symbols: the unit's own globals, its symbols.txt (engine addresses, translated) and the kernel's globals; in a build,
also the seed region's table and field addresses (AOF_SEED_<TABLE>, AOF_SEED_<TABLE>_<FIELD>; tools/build_combined.py).
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402
import projconfig  # noqa: E402

KINDS = {}


class PatchError(RuntimeError):
    pass


def kind(name):
    def reg(fn):
        KINDS[name] = fn
        return fn
    return reg


def num(v, what):
    if isinstance(v, int) and not isinstance(v, bool):
        return v
    try:
        return int(v, 0)
    except (TypeError, ValueError):
        raise PatchError("%s: expected a number, got %r" % (what, v))


def guard_of(rom, vanilla_base, at, n):
    off = at - vanilla_base
    if n <= 0 or off < 0 or off + n > len(rom):
        raise PatchError("guard range 0x%08X+%d is outside the ROM" % (at, n))
    return {"len": n, "sha1": hashlib.sha1(rom[off:off + n]).hexdigest()}


class Context:
    """What a kind needs: symbol lookup and an assembler that places code at an image address.

    symbols: {name: (address, kind)} with kind thumb / arm / data (see units.symbol_asm)."""

    def __init__(self, cfg, symbols, workdir):
        self.cfg, self.symbols, self.workdir = cfg, symbols, workdir

    def resolve(self, name, what):
        """The value code would use for `name` (Thumb code with bit 0 set)."""
        import units
        if name not in self.symbols:
            raise PatchError("%s: unknown symbol %r" % (what, name))
        return units.sym_value(self.symbols[name])

    def assemble(self, lines, address, mode, what):
        """Assemble `lines` as if placed at `address`; returns the bytes."""
        import units
        if address % (4 if mode == "arm" else 2):
            raise PatchError("%s: %s code cannot start at 0x%08X (misaligned)" % (what, mode, address))
        # The section is placed at the word-aligned address below the site and starts with padding up to the site.
        # Placing it at the site itself is wrong for a halfword-aligned Thumb site: any .balign/.ltorg makes the
        # section 4-aligned, ld then moves it up by 2 bytes and every PC-relative literal load is assembled for the
        # wrong address. The padding is stripped from the result, and so is any alignment fill the assembler adds after
        # the last instruction or literal (the label aof_patch_end__ marks the real end).
        base, pad = address & ~3, address & 3
        os.makedirs(self.workdir, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.workdir) as d:
            src, obj, elf, binp = (os.path.join(d, n) for n in ("p.s", "p.o", "p.elf", "p.bin"))
            with open(src, "w") as f:
                f.write(".syntax unified\n.%s\n.section .text.patch, \"ax\", %%progbits\n" % mode)
                if pad:
                    f.write(".space %d\n" % pad)
                f.write("\n".join("    " + ln for ln in lines) + "\n.ltorg\naof_patch_end__:\n")
            with open(os.path.join(d, "p.ld"), "w") as f:
                f.write("SECTIONS { . = 0x%08X; .text : { *(.text.patch) } /DISCARD/ : { *(.ARM.attributes) } }\n"
                        % base)
            try:
                syms = units.symbol_object(self.cfg, self.symbols, d)
            except units.UnitError as e:
                raise PatchError("%s: %s" % (what, e))
            for cmd in ([projconfig.tool(self.cfg, "as"), "-mcpu=arm7tdmi", "-o", obj, src],
                        [projconfig.tool(self.cfg, "ld"), "-T", os.path.join(d, "p.ld"), "--no-warn-rwx-segments",
                         "-o", elf, obj, syms],
                        [projconfig.tool(self.cfg, "objcopy"), "-O", "binary", elf, binp]):
                r = subprocess.run(cmd, capture_output=True, text=True)
                if r.returncode:
                    raise PatchError("%s: %s failed:\n%s" % (what, os.path.basename(cmd[0]), r.stderr.strip()))
            r = subprocess.run([projconfig.tool(self.cfg, "nm"), elf], capture_output=True, text=True)
            ends = [int(ln.split()[0], 16) for ln in r.stdout.splitlines() if ln.endswith(" aof_patch_end__")]
            if r.returncode or len(ends) != 1:
                raise PatchError("%s: cannot find the end of the assembled patch" % what)
            with open(binp, "rb") as f:
                return f.read()[pad:ends[0] - base]


@kind("word")
def kind_word(p, ctx, site):
    if ("value" in p) == ("symbol" in p):
        raise PatchError("%s: give exactly one of value, symbol" % site["what"])
    v = num(p["value"], site["what"]) if "value" in p else ctx.resolve(p["symbol"], site["what"]) + num(
        p.get("add", 0), site["what"])
    return (v & 0xFFFFFFFF).to_bytes(4, "little")


@kind("asm")
def kind_asm(p, ctx, site):
    code = p.get("code")
    if not isinstance(code, list) or not code:
        raise PatchError("%s: asm needs a non-empty \"code\" list" % site["what"])
    return ctx.assemble(code, site["image_at"], p.get("mode", "thumb"), site["what"])


@kind("longjump")
def kind_longjump(p, ctx, site):
    mode, reg = p.get("mode", "thumb"), p.get("reg")
    low = ["r%d" % i for i in range(8)]
    if mode not in ("thumb", "arm") or reg not in (low if mode == "thumb" else low + ["r8", "r9", "r10", "r11", "r12"]):
        raise PatchError("%s: longjump needs mode thumb (reg r0-r7) or arm (reg r0-r12)" % site["what"])
    ctx.resolve(p.get("to"), site["what"])
    lines = ["ldr %s, 1f" % reg, "bx %s" % reg, ".balign 4", "1: .word %s" % p["to"]]
    return ctx.assemble(lines, site["image_at"], mode, site["what"])


def _guard(g, what):
    if not isinstance(g, dict) or not isinstance(g.get("sha1"), str) or len(g["sha1"]) != 40:
        raise PatchError("%s: guard needs len and a 40-digit sha1 (tools/patchspec.py guard ...)" % what)
    return {"len": num(g.get("len"), what), "sha1": g["sha1"].lower()}


def load(path, unit, base_names=None):
    """Patches of one unit, each with its engine, a label for messages, the bases it applies to ("bases", None =
    every base) and its guards ("guard" for the default, "guards" per base). base_names: the known Fusion bases
    (default: layout.json's)."""
    if not path:
        return []
    if base_names is None:
        import fusion_base
        base_names = fusion_base.data_names()   # a base that is "like" another uses that base's entries
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    out = []
    for i, p in enumerate(doc.get("patches", [])):
        what = "%s patch %s" % (os.path.relpath(path, projconfig.ROOT), p.get("name", "#%d" % i))
        eng = p.get("engine", unit.engine)
        if eng not in ("fusion", "aria"):
            raise PatchError("%s: engine must be fusion or aria" % what)
        if p.get("kind") not in KINDS:
            raise PatchError("%s: unknown kind %r (one of %s)" % (what, p.get("kind"), ", ".join(sorted(KINDS))))
        bases = p.get("bases")
        guards = p.get("guards") or {}
        if eng != "fusion" and ("bases" in p or "guards" in p):
            raise PatchError("%s: bases and guards are for Fusion patches only (the Fusion base)" % what)
        if bases is not None and (not isinstance(bases, list) or not bases
                                  or any(b not in base_names for b in bases)):
            raise PatchError("%s: bases must be a non-empty list of %s" % (what, ", ".join(base_names)))
        if any(b not in base_names for b in guards):
            raise PatchError("%s: guards names an unknown base (have %s)" % (what, ", ".join(base_names)))
        guards = {b: _guard(g, "%s (guard for %s)" % (what, b)) for b, g in guards.items()}
        default = _guard(p["guard"], what) if "guard" in p else None
        if default is None and any(b not in guards for b in (bases or base_names)):
            raise PatchError("%s: no guard for base(s) %s" % (what, ", ".join(b for b in (bases or base_names)
                                                                              if b not in guards)))
        out.append(dict(p, engine=eng, unit=unit.name, what=what, at=num(p.get("at"), what),
                        guard=default, guards=guards, bases=bases))
    return out


def applies(p, base):
    """True if patch p (from load) applies to an image built on Fusion base `base` (Aria patches always do)."""
    return p["engine"] != "fusion" or p.get("bases") is None or base in p["bases"]


def guard_for(p, base):
    """The guard p must pass on Fusion base `base`."""
    if p["engine"] == "fusion" and base in (p.get("guards") or {}):
        return p["guards"][base]
    return p["guard"]


def apply(patches, roms, L, img, ctx_for, fusion_base="vanilla"):
    """Check guards, build each patch and write it into img (bytearray of the image). Returns a report list.

    roms: {engine: bytes of that engine's ROM as the image holds it: Fusion's chosen base, vanilla Aria};
    ctx_for(unit name) -> Context. fusion_base: the base roms["fusion"] is; patches that do not apply to it are
    skipped, and each Fusion guard is the one for that base.
    """
    report, built = build_all(patches, roms, L, ctx_for, fusion_base)
    for p in built:
        off = L.offset(p["image_at"])
        img[off:off + len(p["data"])] = p["data"]
    return report


def build_all(patches, roms, L, ctx_for, fusion_base="vanilla"):
    """As apply(), without an image: (the report list, [{"name", "engine", "at", "image_at", "guard", "data"}]),
    the parts tools/rando/patch/image.py place() writes (R2, lane P: the one code bundle holds them)."""
    report, taken, built = [], [], []
    for p in patches:
        if not applies(p, fusion_base):
            continue
        g, eng = guard_for(p, fusion_base), p["engine"]
        if g is None:
            raise PatchError("%s: no guard for Fusion base %s" % (p["what"], fusion_base))
        base = L.games[eng]["vanilla_base"]
        if guard_of(roms[eng], base, p["at"], g["len"])["sha1"] != g["sha1"]:
            raise PatchError("%s: guard mismatch at %s 0x%08X: the %s bytes are not the expected ones"
                             % (p["what"], eng, p["at"], fusion_base + " Fusion" if eng == "fusion" else "vanilla"))
        image_at = L.to_combined(eng, p["at"])
        site = {"what": p["what"], "image_at": image_at, "engine": eng}
        data = KINDS[p["kind"]](p, ctx_for(p["unit"]), site)
        if not data or len(data) > g["len"]:
            raise PatchError("%s: %d bytes, but the guard covers %d (a branch the linker had to extend with a "
                             "veneer also makes a patch longer: name engine code in symbols.txt, never by a raw "
                             "address)" % (p["what"], len(data), g["len"]))
        lo, hi = image_at, image_at + len(data)
        for (a, b, other) in taken:
            if lo < b and a < hi:
                raise PatchError("%s overlaps %s" % (p["what"], other))
        taken.append((lo, hi, p["what"]))
        built.append({"name": p.get("name") or p["what"], "engine": eng, "at": p["at"], "image_at": image_at,
                      "guard": dict(g), "data": bytes(data)})
        rec = {"name": p.get("name"), "unit": p["unit"], "engine": eng, "kind": p["kind"],
               "vanilla_at": "0x%08X" % p["at"], "image_at": "0x%08X" % image_at, "bytes": len(data),
               "guard": dict(g)}
        if eng == "fusion" and fusion_base != "vanilla":
            rec["fusion_base"] = fusion_base
        report.append(rec)
    return report, built


def main(argv):
    import fusion_base
    import units
    import verify_roms
    cfg, L = projconfig.load(), layout.load()
    base = "vanilla"
    if len(argv) >= 2 and argv[-2] == "--base":
        base, argv = argv[-1], argv[:-2]
    if len(argv) == 4 and argv[0] == "guard":
        eng = argv[1]
        try:
            rom = fusion_base.rom(base, cfg, L) if eng == "fusion" else verify_roms.verified_rom(eng, cfg, L)
        except fusion_base.BaseError as e:
            raise SystemExit("patchspec: %s" % e)
        print(json.dumps(guard_of(rom, L.games[eng]["vanilla_base"], int(argv[2], 0), int(argv[3], 0))))
        return 0
    if argv == ["check"]:
        # Every patch against every Fusion base it applies to that is available here (vanilla always is).
        aria = verify_roms.verified_rom("aria", cfg, L)
        bad = 0
        for b in fusion_base.names(L):
            ok_b, msg = fusion_base.status(b, cfg, L)
            if not ok_b:
                print("skip Fusion base %s: %s" % (b, msg))
                continue
            roms = {"fusion": fusion_base.rom(b, cfg, L), "aria": aria}
            db = fusion_base.like(b, L)         # whose guards apply; checked against this base's own bytes
            for u in units.discover(L).values():
                for p in load(u.file("patches.json"), u):
                    if not applies(p, db) or (p["engine"] == "aria" and b != "vanilla"):
                        continue
                    g = guard_for(p, db)
                    ok = guard_of(roms[p["engine"]], L.games[p["engine"]]["vanilla_base"], p["at"],
                                  g["len"])["sha1"] == g["sha1"]
                    bad += not ok
                    print("%-4s %-9s %s" % ("ok" if ok else "BAD", b if p["engine"] == "fusion" else "-", p["what"]))
        return 1 if bad else 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
