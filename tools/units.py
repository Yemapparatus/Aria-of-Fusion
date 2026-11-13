"""Link units: discovery, symbol files, compile and link (used by tools/build_combined.py).

A unit is a folder with a unit.json:
    {"name": "fusion", "engine": "fusion" | "aria" | null, "region": "<layout.json region>",
     "first": "<symbol that must sit at the unit base>" (optional), "test": true (optional; test-only unit),
     "iwram": {"start": "0x03......", "end": "0x03......"} (optional; code that runs from IWRAM, LINKER_IWRAM)}
Its sources are every .c, .s and .S file under the folder, except inside sub-folders that hold their own unit.json
(those are separate units) and inside any "testhooks" sub-folder (test units only). Next to unit.json:
    symbols.txt    engine addresses the unit may name (VANILLA addresses; Aria's are translated):
                       name  address  kind  [engine]  [base=NAME[,NAME]]   [# comment]   kind: thumb | arm | data
                   `engine` defaults to the unit's engine (the kernel unit, engine null, must give it).
                   thumb symbols get bit 0 set, so C long calls and `bx` enter Thumb state.
                   `base=` limits a line to the named Fusion bases (layout.json "fusion_bases"; tools/fusion_base.py):
                   the symbol exists only when the image is built on one of them, so code that needs it fails to
                   link on any other base. A name may appear once per base (e.g. a routine at another address, or
                   one that a base no longer has). An address on a base= line other than vanilla may be valid in
                   that base only ("MARS address").
    patches.json   guarded patch sites (tools/patchspec.py)

Build rules (all units):
  C      arm-none-eabi-gcc -mcpu=arm7tdmi -mthumb -mthumb-interwork -mlong-calls -Os -ffreestanding -fno-common
  .s     arm-none-eabi-as  -mcpu=arm7tdmi (ARM unless the file says .thumb)
  .S     gcc -x assembler-with-cpp (C preprocessor first)
  All get the build defines (as --defsym for .s, -D for C and .S) and the include path
  src/kernel/include + the generated folder (crossings.h, crossings.inc).
  Link: one flat binary at the unit's base, libgcc available, no .data/.bss allowed (there is no start-up code that
  would copy or clear RAM for a unit: RAM a hook needs is named by address in symbols.txt). The engine symbols and
  every global symbol the kernel defines are visible to the unit.
"""
import json
import os
import re
import subprocess

import projconfig

C_FLAGS = ["-mcpu=arm7tdmi", "-mthumb", "-mthumb-interwork", "-mlong-calls", "-Os", "-ffreestanding", "-fno-builtin",
           "-fno-common", "-nostdlib", "-std=gnu11", "-Wall", "-Wextra", "-Wno-unused-parameter"]
KINDS = ("thumb", "arm", "data")
SYM_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


HERO_UNITS = ("samus", "soma")   # the shipping hero units (src/samus, src/soma; build_combined.py --hero-units)


class UnitError(RuntimeError):
    pass


class Unit:
    def __init__(self, folder):
        self.dir = folder
        with open(os.path.join(folder, "unit.json"), encoding="utf-8") as f:
            d = json.load(f)
        self.name = d["name"]
        self.engine = d.get("engine")
        self.region = d["region"]
        self.first = d.get("first")
        self.test = bool(d.get("test"))
        self.iwram = None
        if d.get("iwram") is not None:
            try:
                lo, hi = int(d["iwram"]["start"], 16), int(d["iwram"]["end"], 16)
            except (KeyError, TypeError, ValueError):
                raise UnitError("%s: iwram needs \"start\" and \"end\" as hex strings" % self.rel())
            if not (0x03000000 <= lo < hi <= 0x03008000) or (lo | hi) & 3:
                raise UnitError("%s: iwram range 0x%08X-0x%08X is not word-aligned IWRAM" % (self.rel(), lo, hi))
            self.iwram = (lo, hi)
        if self.engine not in (None, "fusion", "aria"):
            raise UnitError("%s: engine must be fusion, aria or null" % self.rel())

    def rel(self, p=None):
        return os.path.relpath(p or self.dir, projconfig.ROOT)

    def sources(self):
        out = []
        for root, dirs, files in os.walk(self.dir):
            # Sub-folders with their own unit.json are separate units, and a "testhooks" folder holds only test
            # units: it is never part of the unit above it, even while a test unit in it has no unit.json yet
            # (a half-made test unit must not break every build).
            if root != self.dir and (os.path.isfile(os.path.join(root, "unit.json"))
                                     or os.path.basename(root) == "testhooks"):
                dirs[:] = []
                continue
            dirs.sort()
            for fn in sorted(files):
                if fn.endswith((".c", ".s", ".S")):
                    out.append(os.path.join(root, fn))
        return out

    def file(self, name):
        p = os.path.join(self.dir, name)
        return p if os.path.isfile(p) else None


def discover(L):
    """{name: Unit} for the kernel, the hook units and every test unit, from layout.json "units"."""
    cfg = L.raw.get("units", {})
    units = {}
    for key in ("kernel", "fusion", "aria") + tuple(k for k in HERO_UNITS if k in cfg):
        u = Unit(os.path.join(projconfig.ROOT, cfg[key]))
        if u.name != key:
            raise UnitError("%s: unit.json name must be %r" % (u.rel(), key))
        units[key] = u
    tdir = os.path.join(projconfig.ROOT, cfg["testhooks"])
    for sub in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        if os.path.isfile(os.path.join(tdir, sub, "unit.json")):
            u = Unit(os.path.join(tdir, sub))
            if not u.test or u.name in units:
                raise UnitError("%s: test units need \"test\": true and a unique name" % u.rel())
            units[u.name] = u
    for u in units.values():
        if not any(r["name"] == u.region for r in L.regions):
            raise UnitError("%s: unknown region %r" % (u.rel(), u.region))
    return units


def parse_symbols(path, default_engine, L, base=None):
    """symbols.txt -> {name: {"value", "vanilla", "kind", "engine"}}; values translated for the combined image.

    base: the Fusion base the image is built on (default: layout.json's default). Lines with base=... for other
    bases are skipped."""
    import fusion_base
    syms = {}
    if not path:
        return syms
    known_bases = fusion_base.names(L)
    base = base or fusion_base.default(L)
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            where = "%s:%d" % (os.path.relpath(path, projconfig.ROOT), n)
            only = None
            if parts and parts[-1].startswith("base="):
                only = [b for b in parts.pop()[5:].split(",") if b]
                unknown = [b for b in only if b not in known_bases]
                if not only or unknown:
                    raise UnitError("%s: base= names unknown Fusion bases %r (have %s)"
                                    % (where, unknown or only, ", ".join(known_bases)))
            if len(parts) not in (3, 4):
                raise UnitError("%s: expected 'name address kind [engine] [base=NAME]'" % where)
            name, addr, kind = parts[:3]
            engine = parts[3] if len(parts) == 4 else default_engine
            if only is not None and base not in only:
                if not SYM_RE.match(name):
                    raise UnitError("%s: bad symbol name %r" % (where, name))
                continue
            if not SYM_RE.match(name):
                raise UnitError("%s: bad symbol name %r" % (where, name))
            if kind not in KINDS:
                raise UnitError("%s: kind must be one of %s" % (where, ", ".join(KINDS)))
            if engine not in ("fusion", "aria"):
                raise UnitError("%s: engine must be fusion or aria" % where)
            if name in syms:
                raise UnitError("%s: %s defined twice" % (where, name))
            try:
                v = int(addr, 0)
            except ValueError:
                raise UnitError("%s: bad address %r" % (where, addr))
            if kind != "data" and v & 1:
                raise UnitError("%s: give code addresses even; the kind sets the Thumb bit" % where)
            try:
                c = L.to_combined(engine, v)
            except ValueError as e:
                raise UnitError("%s: %s" % (where, e))
            syms[name] = {"addr": c, "value": c | (1 if kind == "thumb" else 0), "vanilla": v, "kind": kind,
                          "engine": engine}
    return syms


def sym_value(entry):
    """(address, kind) -> the value code uses: Thumb code gets bit 0 set."""
    addr, kind = entry
    return addr | 1 if kind == "thumb" else addr


def elf_globals(readelf, elf):
    """Global symbols an ELF defines in its sections, as {name: (address, kind)}; kind thumb/arm/data."""
    out = {}
    txt = subprocess.run([readelf, "-sW", elf], check=True, capture_output=True, text=True).stdout
    for line in txt.splitlines():
        p = line.split()
        if len(p) < 8 or not p[0].endswith(":"):
            continue
        _, val, _, typ, bind, _, ndx, name = p[:8]
        if bind != "GLOBAL" or ndx in ("UND", "ABS"):
            continue
        v = int(val, 16)
        kind = ("thumb" if v & 1 else "arm") if typ == "FUNC" else "data"
        out[name] = (v & ~1 if kind == "thumb" else v, kind)
    return out


def symbol_asm(symbols):
    """Assembly that defines {name: (address, kind)} as typed absolute symbols. Typing matters: the linker only emits
    a direct Thumb `bl` (and sets bit 0 in literals) for a symbol it knows is Thumb code; an untyped linker-script
    symbol is taken as ARM and gets an interworking stub."""
    out = ["@ Generated by tools/units.py: engine and kernel symbols as typed absolute symbols.", ".syntax unified"]
    for name, (addr, kind) in sorted(symbols.items()):
        out.append(".global %s" % name)
        if kind == "thumb":
            out.append(".thumb_set %s, 0x%08X" % (name, addr))
        else:
            if kind == "arm":
                out.append(".type %s, %%function" % name)
            out.append(".set %s, 0x%08X" % (name, addr))
    return "\n".join(out) + "\n"


def symbol_object(cfg, symbols, outdir, stem="symbols"):
    """Assemble symbol_asm(symbols) into <outdir>/<stem>.o and return its path."""
    os.makedirs(outdir, exist_ok=True)
    src, obj = os.path.join(outdir, stem + ".s"), os.path.join(outdir, stem + ".o")
    with open(src, "w") as f:
        f.write(symbol_asm(symbols))
    r = subprocess.run([projconfig.tool(cfg, "as"), "-mcpu=arm7tdmi", "-o", obj, src], capture_output=True, text=True)
    if r.returncode:
        raise UnitError("symbol object %s failed:\n%s" % (src, r.stderr.strip()))
    return obj


LINKER_SCRIPT = """/* Generated by tools/units.py for unit %(name)s. */
SECTIONS
{
    . = 0x%(base)08X;
    .text : {
        KEEP(*(.text.unit_first))
        *(.text .text.*)
        *(.glue_7 .glue_7t .vfp11_veneer .v4_bx)
        *(.rodata .rodata.*)
        . = ALIGN(4);
    }
    .data : { *(.data .data.*) }
    .bss : { *(.bss .bss.* COMMON) }
    .linker_made : { *(.iplt .rel.iplt .igot.plt .got .got.plt .rel.dyn) }
    /DISCARD/ : { *(.ARM.attributes) *(.comment) *(.note*) *(.ARM.exidx*) *(.ARM.extab*) *(.debug*) }
}
ASSERT(SIZEOF(.data) == 0, "unit %(name)s: initialised RAM data is not supported (name RAM by address in symbols.txt)")
ASSERT(SIZEOF(.bss) == 0, "unit %(name)s: .bss is not supported (name RAM by address in symbols.txt)")
ASSERT(SIZEOF(.linker_made) == 0, "unit %(name)s: needs a PLT or GOT (position-independent code is not supported)")
%(iwram)s"""

# Code that runs from IWRAM (unit.json "iwram": {"start", "end"}): sections .iwram_head, .iwram / .iwram.*, .iwram_tail
# are linked at the range's start and loaded right after .text (the flat binary holds .text, then that image). Nothing
# copies them: the unit does, from __iwram_load to __iwram_start (__iwram_end - __iwram_start bytes, word-aligned).
# The image itself may call nothing outside it (no BL can reach ROM from IWRAM); a call that needs one fails the link.
LINKER_IWRAM = """SECTIONS
{
    .iwram 0x%(lo)08X : AT(LOADADDR(.text) + SIZEOF(.text)) {
        KEEP(*(.iwram_head))
        *(.iwram .iwram.*)
        KEEP(*(.iwram_tail))
        . = ALIGN(4);
    }
}
__iwram_start = ADDR(.iwram);
__iwram_end = ADDR(.iwram) + SIZEOF(.iwram);
__iwram_load = LOADADDR(.iwram);
ASSERT(__iwram_end <= 0x%(hi)08X, "unit %(name)s: its IWRAM code overflows unit.json iwram (ends 0x%(hi)08X)")
"""
LINKER_NO_IWRAM = """SECTIONS
{
    .iwram_none : { *(.iwram_head .iwram .iwram.* .iwram_tail) }
}
ASSERT(SIZEOF(.iwram_none) == 0, "unit %(name)s: IWRAM code needs an iwram range in its unit.json")
"""


def build(unit, base, limit, cfg, L, defines, include_dirs, extra_sources, extra_symbols, outdir, fusion_base=None):
    """Compile and link `unit` at `base` (must end by `limit`). Returns a dict with bin, elf, size, globals.

    fusion_base: the Fusion base of the image (selects base= lines of symbols.txt; default layout.json's default).

    extra_symbols: {name: (address, kind)} visible to the link in addition to symbols.txt (the kernel's exports).
    Returns "globals" as {name: (address, kind)} and "engine_symbols" as parse_symbols() gives them.
    """
    tool = lambda t: projconfig.tool(cfg, t)  # noqa: E731
    os.makedirs(outdir, exist_ok=True)
    incs = []
    for d in include_dirs:
        incs += ["-I", d]
    objs = []
    for src in unit.sources() + list(extra_sources):
        obj = os.path.join(outdir, os.path.relpath(src, unit.dir).replace(os.sep, "__").replace("..", "up") + ".o")
        if src.endswith(".c") or src.endswith(".S"):
            cmd = [tool("gcc")] + C_FLAGS + incs + ["-D%s=0x%X" % kv for kv in sorted(defines.items())]
            if src.endswith(".S"):
                cmd += ["-x", "assembler-with-cpp"]
            cmd += ["-c", src, "-o", obj]
        else:
            cmd = [tool("as"), "-mcpu=arm7tdmi"] + incs + ["-o", obj, src]
            for k, v in sorted(defines.items()):
                cmd += ["--defsym", "%s=0x%X" % (k, v)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            raise UnitError("unit %s: %s failed:\n%s" % (unit.name, os.path.basename(src), r.stderr.strip()))
        objs.append(obj)
    syms = parse_symbols(unit.file("symbols.txt"), unit.engine, L, fusion_base)
    values = {k: (v["addr"], v["kind"]) for k, v in syms.items()}
    for k, v in extra_symbols.items():
        if k in values and values[k] != v:
            raise UnitError("unit %s: symbols.txt redefines %s, which the kernel exports" % (unit.name, k))
        values[k] = v
    objs.append(symbol_object(cfg, values, outdir))
    ld = os.path.join(outdir, "unit.ld")
    with open(ld, "w") as f:
        iw = (LINKER_IWRAM % {"name": unit.name, "lo": unit.iwram[0], "hi": unit.iwram[1]} if unit.iwram
              else LINKER_NO_IWRAM % {"name": unit.name})
        f.write(LINKER_SCRIPT % {"name": unit.name, "base": base, "iwram": iw})
    elf, binp = os.path.join(outdir, unit.name + ".elf"), os.path.join(outdir, unit.name + ".bin")
    cmd = [tool("gcc"), "-mcpu=arm7tdmi", "-mthumb", "-nostdlib", "-T", ld, "-Wl,-Map," + os.path.join(outdir, "unit.map"),
           "-Wl,--no-warn-rwx-segments", "-Wl,--orphan-handling=error", "-o", elf] + objs + ["-lgcc"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise UnitError("unit %s: link failed:\n%s" % (unit.name, r.stderr.strip()))
    subprocess.run([tool("objcopy"), "-O", "binary", "-j", ".text"] + (["-j", ".iwram"] if unit.iwram else [])
                   + [elf, binp], check=True)
    with open(binp, "rb") as f:
        blob = f.read()
    if base + len(blob) > limit:
        raise UnitError("unit %s (%d bytes at 0x%08X) overflows its region (ends 0x%08X)"
                        % (unit.name, len(blob), base, limit))
    glb = elf_globals(tool("readelf"), elf)
    if unit.first and glb.get(unit.first, (None,))[0] != base:
        raise UnitError("unit %s: %s must be first (at 0x%08X)" % (unit.name, unit.first, base))
    iwram = None
    if unit.iwram:
        txt = subprocess.run([tool("readelf"), "-sW", elf], check=True, capture_output=True, text=True).stdout
        v = {p[7]: int(p[1], 16) for p in (ln.split() for ln in txt.splitlines())
             if len(p) >= 8 and p[7] in ("__iwram_start", "__iwram_end", "__iwram_load")}
        iwram = {"start": v["__iwram_start"], "end": v["__iwram_end"], "load": v["__iwram_load"]}
    return {"bin": blob, "elf": elf, "size": len(blob), "globals": glb, "engine_symbols": syms, "iwram": iwram}

