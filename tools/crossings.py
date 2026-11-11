#!/usr/bin/env python3
"""Crossing data: crossings/{fusion,aria,links}.json -> tables for the kernel and the engine hook units.

    python3 tools/crossings.py check              # validate crossings/ and print the arrival ids
    python3 tools/crossings.py gen OUT_DIR        # write the generated files into OUT_DIR (under build/)

Format (crossings/README.md has the full description):
  crossings/<engine>.json   {"engine", "arrival_fields", "exit_fields", "arrivals": [...], "exits": [...]}
      *_fields: [{"name": "room", "type": "u8|s8|u16|s16|u32|s32|rom_ptr", "comment": "..."}], owned by the
      engine track. Every arrival / exit record gives a value for every field (plus "name" and an optional
      "comment"). rom_ptr values are VANILLA ROM addresses of that engine; the generator translates Aria's.
  crossings/links.json      {"links": [{"exit": "<engine>/<exit>", "arrival": "<engine>/<arrival>"}]}
  crossings/links-demo.json the same format: the demo's links (make demo; build_combined.py --links), which add
                            a way to a castle save statue (docs/design/m1-crossing-prototype.md, part A)

    python3 tools/crossings.py check [LINKS_FILE]      validate (with another links file) and print the ids
    python3 tools/crossings.py gen OUT_DIR             generate into OUT_DIR (inside build/)

Arrival ids: engine << 15 | local index, local = 1-based position in the engine's "arrivals" list (local 0 means a
normal boot of that engine and needs no record). Generated, per engine E (fusion, aria):
  crossings_E.s     .rodata tables  E_arrivals[] {u16 id; fields...}, E_arrival_count (u32),
                                    E_exits[] {u16 target; fields...}, E_exit_count (u32)
                    target = the linked arrival id, or 0xFFFF (no link: keep the vanilla destination)
  crossings.h       ids (ARRIVAL_<E>_<NAME>, EXIT_<E>_<NAME> = exit index), C structs, extern declarations
  crossings.inc     the same ids plus record sizes and field offsets for assembly
  crossings.json    the resolved model (ids, targets, layouts), for tools and tests
Field layout follows the C rules (each field aligned to its size, record size a multiple of its largest field), so
the C structs in crossings.h and the assembled tables agree.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout  # noqa: E402
import projconfig  # noqa: E402

ENGINES = ("fusion", "aria")
ENGINE_BIT = {"fusion": 0, "aria": 1}
CROSSINGS_DIR = os.path.join(projconfig.ROOT, "crossings")
NO_ARRIVAL = 0xFFFF
MAX_LOCAL = 0x7FFE
# type: (size, signed, C type)
TYPES = {"u8": (1, False, "u8"), "s8": (1, True, "s8"), "u16": (2, False, "u16"), "s16": (2, True, "s16"),
         "u32": (4, False, "u32"), "s32": (4, True, "s32"), "rom_ptr": (4, False, "u32")}
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
FIELD_RE = re.compile(r"^[a-z_][a-z0-9_]*$")
RESERVED_KEYS = {"name", "comment"}


class CrossingError(ValueError):
    pass


def arrival_id(engine, local):
    return (ENGINE_BIT[engine] << 15) | local


def ident(s):
    return re.sub(r"[^A-Za-z0-9]", "_", s).upper()


def _int(v, what):
    if isinstance(v, bool):
        raise CrossingError("%s: expected a number, got %r" % (what, v))
    if isinstance(v, int):
        return v
    if isinstance(v, str):
        try:
            return int(v, 0)
        except ValueError:
            pass
    raise CrossingError("%s: expected a number, got %r" % (what, v))


def field_layout(fixed, fields, what):
    """[(name, type)] with the generated `fixed` field first -> ([(name, type, offset)], size)."""
    out, off, align, seen = [], 0, 1, set()
    for f in [fixed] + list(fields):
        name, typ = f["name"], f["type"]
        if not FIELD_RE.match(name or ""):
            raise CrossingError("%s: bad field name %r (lower-case C identifier)" % (what, name))
        if name in seen or name in RESERVED_KEYS:
            raise CrossingError("%s: field %r is duplicated or reserved" % (what, name))
        if typ not in TYPES:
            raise CrossingError("%s: field %r has unknown type %r (one of %s)" % (what, name, typ, ", ".join(TYPES)))
        seen.add(name)
        size = TYPES[typ][0]
        off = (off + size - 1) // size * size
        out.append((name, typ, off))
        off += size
        align = max(align, size)
    return out, (off + align - 1) // align * align


def encode_value(engine, typ, v, what, L):
    size, signed, _ = TYPES[typ]
    v = _int(v, what)
    if typ == "rom_ptr":
        g = L.games[engine]
        if not (g["vanilla_base"] <= v < g["vanilla_base"] + g["size"]):
            raise CrossingError("%s: 0x%X is not a vanilla %s ROM address" % (what, v, engine))
        v = L.to_combined(engine, v)
    lo, hi = (-(1 << (8 * size - 1)), (1 << (8 * size - 1)) - 1) if signed else (0, (1 << (8 * size)) - 1)
    if not lo <= v <= hi:
        raise CrossingError("%s: %d does not fit %s" % (what, v, typ))
    return v & ((1 << (8 * size)) - 1)


def load(dirpath=CROSSINGS_DIR, links=None):
    """Raw JSON of the three files. A missing engine file means no crossings for that engine. links: another links
    file to use instead of <dirpath>/links.json (a path relative to the repository root, or absolute), e.g. the
    demo's crossings/links-demo.json; it must exist."""
    raw = {}
    for e in ENGINES:
        p = os.path.join(dirpath, e + ".json")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                raw[e] = json.load(f)
        else:
            raw[e] = {"engine": e, "arrival_fields": [], "exit_fields": [], "arrivals": [], "exits": []}
    p = os.path.join(dirpath, "links.json") if links in (None, "") else links_path(links)
    raw["links"] = {"links": []}
    if links not in (None, "") and not os.path.isfile(p):
        raise CrossingError("no links file %s" % links)
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            raw["links"] = json.load(f)
    return raw


def resolve(raw, L):
    """Validate and resolve raw data -> model {engine: {...}, "links": [...]}. Raises CrossingError."""
    model = {}
    for e in ENGINES:
        d = raw[e]
        if d.get("engine") != e:
            raise CrossingError("crossings/%s.json: \"engine\" must be %r" % (e, e))
        m = {"engine": e}
        for kind, fixed in (("arrival", {"name": "id", "type": "u16"}), ("exit", {"name": "target", "type": "u16"})):
            fields = d.get(kind + "_fields", [])
            lay, size = field_layout(fixed, fields, "crossings/%s.json %s_fields" % (e, kind))
            m[kind + "_layout"] = [{"name": n, "type": t, "offset": o} for n, t, o in lay]
            m[kind + "_size"] = size
            recs, names = [], set()
            for i, r in enumerate(d.get(kind + "s", [])):
                what = "crossings/%s.json %ss[%d]" % (e, kind, i)
                name = r.get("name")
                if not isinstance(name, str) or not NAME_RE.match(name):
                    raise CrossingError("%s: bad or missing name %r (lower-case letters, digits, '-')" % (what, name))
                if name in names:
                    raise CrossingError("%s: duplicate %s name %r" % (what, kind, name))
                names.add(name)
                extra = set(r) - RESERVED_KEYS - {f["name"] for f in fields}
                if extra:
                    raise CrossingError("%s (%s): unknown keys %s" % (what, name, ", ".join(sorted(extra))))
                vals = {}
                for f in fields:
                    if f["name"] not in r:
                        raise CrossingError("%s (%s): missing field %r" % (what, name, f["name"]))
                    vals[f["name"]] = encode_value(e, f["type"], r[f["name"]], "%s (%s).%s" % (what, name, f["name"]),
                                                   L)
                rec = {"name": name, "comment": r.get("comment", ""), "values": vals}
                if kind == "arrival":
                    if i + 1 > MAX_LOCAL:
                        raise CrossingError("%s: too many arrivals" % what)
                    rec["local"] = i + 1
                    rec["id"] = arrival_id(e, i + 1)
                    vals["id"] = rec["id"]
                else:
                    rec["index"] = i
                    rec["target"] = NO_ARRIVAL
                    vals["target"] = NO_ARRIVAL
                recs.append(rec)
            m[kind + "s"] = recs
        model[e] = m

    def find(ref, kind):
        if not isinstance(ref, str) or "/" not in ref:
            raise CrossingError("links.json: %r is not \"<engine>/<name>\"" % (ref,))
        eng, name = ref.split("/", 1)
        if eng not in ENGINES:
            raise CrossingError("links.json: unknown engine in %r" % ref)
        for rec in model[eng][kind + "s"]:
            if rec["name"] == name:
                return eng, rec
        raise CrossingError("links.json: no %s named %r in crossings/%s.json" % (kind, name, eng))

    links, used = [], set()
    for i, ln in enumerate(raw["links"].get("links", [])):
        xe, x = find(ln.get("exit"), "exit")
        ae, a = find(ln.get("arrival"), "arrival")
        if (xe, x["name"]) in used:
            raise CrossingError("links.json: exit %s/%s is linked twice" % (xe, x["name"]))
        used.add((xe, x["name"]))
        x["target"] = x["values"]["target"] = a["id"]
        links.append({"exit": "%s/%s" % (xe, x["name"]), "arrival": "%s/%s" % (ae, a["name"]),
                      "arrival_id": "0x%04X" % a["id"]})
    model["links"] = links
    return model


def counts(model):
    return {e: len(model[e]["arrivals"]) for e in ENGINES}


def parse_arrival(spec, model):
    """'aria:0', 'fusion:3', 'aria:dance-hall-03-23' or a number ('0x8001') -> arrival id. Checked against model."""
    if ":" in spec:
        eng, rest = spec.split(":", 1)
        if eng not in ENGINES:
            raise CrossingError("unknown engine %r in arrival %r" % (eng, spec))
        try:
            local = int(rest, 0)
        except ValueError:
            for a in model[eng]["arrivals"]:
                if a["name"] == rest:
                    return a["id"]
            raise CrossingError("no arrival named %r in crossings/%s.json" % (rest, eng))
        aid = arrival_id(eng, local)
    else:
        aid = _int(spec, "arrival id")
        eng = ENGINES[(aid >> 15) & 1]
        local = aid & 0x7FFF
    if not (0 <= aid <= 0xFFFF) or local > len(model[eng]["arrivals"]):
        raise CrossingError("arrival %r: %s has %d arrivals" % (spec, eng, len(model[eng]["arrivals"])))
    return aid


DIRECTIVE = {1: ".byte", 2: ".hword", 4: ".word"}


def emit_asm(model, e):
    m = model[e]
    lines = ["@ Generated by tools/crossings.py from crossings/%s.json and crossings/links.json. Do not edit." % e,
             "    .section .rodata.crossings_%s, \"a\", %%progbits" % e, "    .balign 4"]
    for kind in ("arrival", "exit"):
        recs, lay, size = m[kind + "s"], m[kind + "_layout"], m[kind + "_size"]
        # .balign before the u32 count too: after a table of 2-byte records it would otherwise sit at a halfword
        # offset, and an unaligned LDR on the ARM7TDMI returns a rotated word (a wrong count), not an abort.
        lines += ["    .global %s_%s_count" % (e, kind), "    .balign 4", "%s_%s_count:" % (e, kind),
                  "    .word %d" % len(recs),
                  "    .global %s_%ss" % (e, kind), "    .balign 4", "%s_%ss:" % (e, kind)]
        for r in recs:
            lines.append("    @ %s %s" % (("0x%04X" % r["id"]) if kind == "arrival" else "#%d" % r["index"], r["name"]))
            pos = 0
            for f in lay:
                if f["offset"] > pos:
                    lines.append("    .space %d" % (f["offset"] - pos))
                sz = TYPES[f["type"]][0]
                lines.append("    %s 0x%X    @ %s" % (DIRECTIVE[sz], r["values"][f["name"]], f["name"]))
                pos = f["offset"] + sz
            if size > pos:
                lines.append("    .space %d" % (size - pos))
    return "\n".join(lines) + "\n"


def emit_header(model):
    out = ["/* Generated by tools/crossings.py from crossings/. Do not edit. */", "#ifndef AOF_CROSSINGS_H",
           "#define AOF_CROSSINGS_H", "",
           "typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16;",
           "typedef unsigned int u32; typedef int s32;", "", "#define CROSSING_NO_ARRIVAL 0x%04X" % NO_ARRIVAL, ""]
    for e in ENGINES:
        m, E = model[e], ident(e)
        out.append("/* %s: %d arrivals, %d exits */" % (e, len(m["arrivals"]), len(m["exits"])))
        out.append("#define CROSSING_%s_ARRIVAL_COUNT %d" % (E, len(m["arrivals"])))
        out.append("#define CROSSING_%s_EXIT_COUNT %d" % (E, len(m["exits"])))
        for a in m["arrivals"]:
            out.append("#define ARRIVAL_%s_%s 0x%04X" % (E, ident(a["name"]), a["id"]))
        for x in m["exits"]:
            out.append("#define EXIT_%s_%s %d" % (E, ident(x["name"]), x["index"]))
        for kind in ("arrival", "exit"):
            sname = "%s%s" % (e.capitalize(), kind.capitalize())
            out.append("struct %s {" % sname)
            for f in m[kind + "_layout"]:
                out.append("    %s %s; /* +0x%X */" % (TYPES[f["type"]][2], f["name"], f["offset"]))
            out.append("};")
            out.append("_Static_assert(sizeof(struct %s) == %d, \"layout\");" % (sname, m[kind + "_size"]))
            out.append("extern const struct %s %s_%ss[];" % (sname, e, kind))
            out.append("extern const u32 %s_%s_count;" % (e, kind))
        out.append("")
    out.append("#endif")
    return "\n".join(out) + "\n"


def emit_inc(model):
    out = ["@ Generated by tools/crossings.py from crossings/. Do not edit.", "    .equ CROSSING_NO_ARRIVAL, 0x%04X" % NO_ARRIVAL]
    for e in ENGINES:
        m, E = model[e], ident(e)
        out.append("    .equ CROSSING_%s_ARRIVAL_COUNT, %d" % (E, len(m["arrivals"])))
        out.append("    .equ CROSSING_%s_EXIT_COUNT, %d" % (E, len(m["exits"])))
        for a in m["arrivals"]:
            out.append("    .equ ARRIVAL_%s_%s, 0x%04X" % (E, ident(a["name"]), a["id"]))
        for x in m["exits"]:
            out.append("    .equ EXIT_%s_%s, %d" % (E, ident(x["name"]), x["index"]))
        for kind in ("arrival", "exit"):
            K = "%s_%s" % (E, kind.upper())
            out.append("    .equ %s_SIZE, %d" % (K, m[kind + "_size"]))
            for f in m[kind + "_layout"]:
                out.append("    .equ %s_%s, %d" % (K, f["name"].upper(), f["offset"]))
    return "\n".join(out) + "\n"


def summary(model):
    s = {"links": model["links"]}
    for e in ENGINES:
        m = model[e]
        s[e] = {"arrival_layout": m["arrival_layout"], "arrival_size": m["arrival_size"],
                "exit_layout": m["exit_layout"], "exit_size": m["exit_size"],
                "arrivals": [{"name": a["name"], "id": "0x%04X" % a["id"], "local": a["local"]} for a in m["arrivals"]],
                "exits": [{"name": x["name"], "index": x["index"], "target": "0x%04X" % x["target"]}
                          for x in m["exits"]]}
    return s


def links_path(links):
    return links if os.path.isabs(links) else os.path.join(projconfig.ROOT, links)


def generate(outdir, L=None, dirpath=CROSSINGS_DIR, links=None):
    """Validate crossings/ and write the generated files into outdir. Returns the model. links: as load()."""
    L = L or layout.load()
    model = resolve(load(dirpath, links), L)
    os.makedirs(outdir, exist_ok=True)
    files = {"crossings.h": emit_header(model), "crossings.inc": emit_inc(model),
             "crossings.json": json.dumps(summary(model), indent=1) + "\n"}
    for e in ENGINES:
        files["crossings_%s.s" % e] = emit_asm(model, e)
    for name, text in files.items():
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as f:
            f.write(text)
    return model


def main(argv):
    if not argv or argv[0] not in ("check", "gen"):
        print(__doc__)
        return 0 if not argv else 1
    L = layout.load()
    try:
        if argv[0] == "gen":
            if len(argv) != 2 or not projconfig.under_build(argv[1]):
                raise SystemExit("usage: crossings.py gen OUT_DIR (inside build/)")
            model = generate(argv[1], L)
        else:
            model = resolve(load(links=argv[1] if len(argv) > 1 else None), L)
    except CrossingError as e:
        raise SystemExit("crossings: %s" % e)
    print(json.dumps(summary(model), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
