"""A data assembler for the table sources the build's generators write (lane P; docs/design/m14-patcher.md).

The generators of the crossing tables (tools/crossings.py emit_asm), Soma's start (build_combined.py soma_start_asm)
and both pickup tables (tools/samus_pickups.py asm, tools/soma_pickups.py asm) write GNU assembler data. Before round
R2 that text was assembled into the units; now it is assembled here, in pure Python, into a table of the seed region,
and the units link against its labels as absolute symbols. Only the data subset those generators use is accepted:

    @ comment              .section ...      .global NAME / .globl NAME       NAME:
    .balign N              .byte / .hword / .short / .word / .long  V, V, ...  (numbers: decimal, 0x hex, negative)
    .space N [, FILL]

Anything else is an error, so a generator that starts to write code or a symbol reference is caught here rather than
silently assembled wrong. Byte order is little-endian, as on the GBA. Offsets count from the start of the data, which
the caller places on an address aligned to ALIGN (16), so every .balign up to 16 holds in the image too.

capacity ({label: bytes}): a label whose length differs from seed to seed (a list of things) is given that many bytes
whatever it holds, so every label after it lies at the same offset for every seed (the one code bundle links them
there, docs/design/m14-patcher.md 4). More than its capacity is an error.
"""
import re

ALIGN = 16
SIZES = {".byte": 1, ".hword": 2, ".short": 2, ".2byte": 2, ".word": 4, ".long": 4, ".4byte": 4}
LABEL = re.compile(r"^([A-Za-z_.$][A-Za-z0-9_.$]*):\s*(.*)$")
NAME = re.compile(r"^[A-Za-z_.$][A-Za-z0-9_.$]*$")


class AsmError(ValueError):
    pass


def _num(tok, where):
    t = tok.strip()
    try:
        return int(t, 0)
    except ValueError:
        raise AsmError("%s: %r is not a number" % (where, tok))


def assemble(text, name="table", capacity=None):
    """Data assembly text -> (bytes, {label: offset}, [global labels]). Raises AsmError."""
    capacity = capacity or {}
    out = bytearray()
    labels, globs, pending, last, data_end = {}, [], 1, None, 0

    def close(where):
        """The label before: no more than its capacity (its data, not the next label's alignment), then padded to
        it."""
        if last in capacity:
            lim, used = labels[last] + capacity[last], max(0, data_end - labels[last])
            if used > capacity[last]:
                raise AsmError("%s: %s holds %d bytes, over its capacity of %d" % (where, last, used, capacity[last]))
            return lim
        return None
    for n, raw in enumerate(text.splitlines(), 1):
        where = "%s:%d" % (name, n)
        line = raw.split("@", 1)[0].strip()
        while line:
            m = LABEL.match(line)
            if not m:
                break
            if m.group(1) in labels:
                raise AsmError("%s: label %s defined twice" % (where, m.group(1)))
            if m.group(1) in globs:     # a global label (declared before it, as the generators do) ends a span
                lim = close(where)
                if lim is not None:
                    out += bytes(max(0, lim - len(out)))
                    out += bytes((-len(out)) % pending)      # the alignment the source asked for this label
                pending, last = 1, m.group(1)
            labels[m.group(1)] = len(out)
            line = m.group(2).strip()
        if not line:
            continue
        op, _, rest = line.partition(" ")
        op, rest = op.strip(), rest.strip()
        if op == ".section":
            continue
        if op in (".global", ".globl"):
            for g in rest.split(","):
                g = g.strip()
                if not NAME.match(g):
                    raise AsmError("%s: bad symbol name %r" % (where, g))
                globs.append(g)
            continue
        if op == ".balign":
            a = _num(rest.split(",")[0], where)
            if a <= 0 or a & (a - 1) or a > ALIGN:
                raise AsmError("%s: .balign %d (a power of two up to %d)" % (where, a, ALIGN))
            out += bytes((-len(out)) % a)
            pending = max(pending, a)
            continue
        if op == ".space":
            parts = [p for p in rest.split(",")]
            k = _num(parts[0], where)
            fill = _num(parts[1], where) if len(parts) > 1 else 0
            if k < 0 or not 0 <= fill <= 0xFF or len(parts) > 2:
                raise AsmError("%s: bad .space %s" % (where, rest))
            out += bytes([fill]) * k
            data_end = len(out)
            continue
        if op in SIZES:
            size = SIZES[op]
            for tok in rest.split(","):
                v = _num(tok, where)
                if not -(1 << (8 * size - 1)) <= v < (1 << (8 * size)):
                    raise AsmError("%s: %d does not fit %s" % (where, v, op))
                out += (v & ((1 << (8 * size)) - 1)).to_bytes(size, "little")
            data_end = len(out)
            continue
        raise AsmError("%s: %r is not in the data subset this assembler takes" % (where, op))
    missing = [g for g in globs if g not in labels]
    if missing:
        raise AsmError("%s: .global without a label: %s" % (name, ", ".join(missing)))
    close("%s: end" % name)
    return bytes(out), labels, globs
