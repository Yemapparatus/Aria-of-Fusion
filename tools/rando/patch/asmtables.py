"""Lane P's tables moved out of compiled code (round R2 step 2; docs/design/m14-patcher.md 2).

Before R2 the build assembled its generated tables into the units: both engines' crossing tables
(tools/crossings.py emit_asm), Soma's start (build_combined.py soma_start_asm) and both pickup tables
(tools/samus_pickups.py asm, tools/soma_pickups.py asm). They are now fixed tables of the seed region: the composer
(the build, or the patcher from a SeedSpec) gives each table's text in spec["sources"], this writer assembles it
(dataasm.py, pure Python) into its table, and the units link the table's labels as absolute symbols (symbols()), so
the code reads them where they lie and is unchanged.

Each table:  +0x00 u8 version (1)   +0x04 u32 the data's length   +0x10 the data (its labels' offsets from here)
A table whose source is not given keeps the fill byte (an image without that table: no pickups, say).
"""
from . import PatchError, put, table
from . import dataasm

VERSION = 1
DATA_AT = 0x10
OWNS = ("crossings_fusion", "crossings_aria", "soma_start", "samus_pickups", "soma_pickups")
# Labels whose length differs from seed to seed get a fixed number of bytes, so every label after them lies at the
# same address for every seed: the one code bundle (step 3) is linked with those addresses. Every other label's length
# is fixed by the release (the arrival and exit counts, the MARS location counts); the patcher compares each seed's
# label addresses with its bundle's and stops if one moved.
CAPACITY = {"soma_pk_minor": 0x200,    # 2 bytes a MARS minor location, up to the last the seed names (at most 256)
            "soma_pk_things": 0x400,   # 2 bytes a thing (the unit's offsets are one byte: at most 256 things)
            "soma_pk_adds": 0x100,     # 6 bytes a tank the base's room data lacks
            "soma_pk_pic": 0x100}      # 1 byte a minor location, as soma_pk_minor
FIELDS = {"crossings_fusion": {"data": DATA_AT}, "crossings_aria": {"data": DATA_AT}, "soma_start": {"data": DATA_AT},
          "samus_pickups": {"data": DATA_AT}, "soma_pickups": {"data": DATA_AT}}


def blob(layout, name, text):
    """(the table's bytes, {global label: absolute address}) for table `name` from its source text."""
    if name not in OWNS:
        raise PatchError("asmtables owns no table %r" % name)
    try:
        data, labels, globs = dataasm.assemble(text, name, CAPACITY)
    except dataasm.AsmError as e:
        raise PatchError("table %s: %s" % (name, e))
    start, end = table(layout, name)
    if start % dataasm.ALIGN:
        raise PatchError("table %s must start on a %d-byte boundary" % (name, dataasm.ALIGN))
    if DATA_AT + len(data) > end - start:
        raise PatchError("table %s: %d bytes of data do not fit its 0x%X bytes" % (name, len(data), end - start))
    head = bytearray(DATA_AT)
    head[0] = VERSION
    head[4:8] = len(data).to_bytes(4, "little")
    return bytes(head) + data, {g: start + DATA_AT + labels[g] for g in globs}


def symbols(layout, sources):
    """{table: {label: absolute address}} for every owned table in sources (the build links the units with them)."""
    out, seen = {}, {}
    for name in OWNS:
        if name in sources:
            out[name] = blob(layout, name, sources[name])[1]
            for g in out[name]:
                if g in seen:
                    raise PatchError("label %s is in tables %s and %s" % (g, seen[g], name))
                seen[g] = name
    return out


def write(image, spec, layout):
    src = spec.get("sources", {})
    for name in OWNS:
        if name in src:
            put(image, layout, name, blob(layout, name, src[name])[0])
