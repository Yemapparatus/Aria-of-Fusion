"""A Samus item Soma takes shows vanilla Fusion's message for it (batch 16, lane C; the lead, 2026-11-27: "Samus item
descriptions shouid match vanilla when Soma picks them up"; the Reading: the message vanilla Fusion shows for that
item, in either world; docs/design/m14-foreign-items.md 13). The station's part: his take of one of MARS's own items.

foreign-messages  One image: the bare MARS base, the front end with the hero question, the hero units, the test unit
        hero-probe, the castle's playtest table, --one-pool, and the station's playtest table without its spot at
        Sector 4 room 23, block (57, 19) (MARS minor location 68), so that MARS's own item lies there (the base's Power
        Bomb Tank), as a Samus item of the one pool lies at a station spot.
          table  vanilla Fusion's English message table (MessageTextPtrs 0x0879CDF4, language 2, read from the user's
                 Fusion ROM) against the image's (MARS's, at the same lookup): MARS's entries 1-22 (the security levels
                 and the upgrades) and 50-52 (the three tanks) point at vanilla's entries 0-21 and 39-41, and the text
                 bytes there are the vanilla ROM's. So the message MARS shows Samus for an item is vanilla Fusion's.
          S      New as SAMUS, the probe's hand-over to Sector 4 room 23, her position on the spot: MARS's touch and
                 box; 40 frames after the touch (the box drawn whole) the box's two rendered lines, Fusion's text
                 buffers at EWRAM 0x02000000 and 0x02000800 (mf TextDrawMessageBanner stages 5 and 4, MARS's
                 RenderMessage), and a picture.
          M      New as SOMA, his record written (the probe), the same hand-over and spot: the same reading.
        Judged: both boxes came and closed; both lines have ink; his two lines are hers, pixel for pixel; MARS's
        collected bit 68 set in each; no text of ours stood for his (pickups.c struct Fg +4 counts his take of her
        item, struct Pk's text not pending).
Mutation (FOREIGN_MESSAGES_MUTATE=name-box: SOMA_MUT_FG_NAME_BOX, his box the item's name alone and a blank line, as
before batch 16): fails.
Not here: the castle's box (Aria's one-line item box cannot hold Fusion's two lines; m14-foreign-items.md 13 asks the
lead), a major spot (the same code: fg_samus_box from soma_pk_major_obtain).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import json
import os
import struct

from . import _common as C
from . import compass as CP
from . import soma_pickups as SOP
from .soma_life import Play

import crossings  # noqa: E402
import layout  # noqa: E402
import verify_roms  # noqa: E402

BASE = "mars"
MUT_DEFINES = {"name-box": "SOMA_MUT_FG_NAME_BOX"}
LOOKUP, ENGLISH = 0x0879CDF4, 2            # Fusion's MessageTextPtrs (mf_u.sym), language 2 English
PAIRS = [(i, i - 1) for i in range(1, 23)] + [(50, 39), (51, 40), (52, 41)]   # (MARS's entry, vanilla's entry)
LINES = (0x02000000, 0x02000800)           # Fusion's two message lines' text buffers (mf text.c)
LINE_BYTES = 0x700                         # what the banner copies of each (stages 3-0: 0xE0 words a part, x2)
FG = 0x03006410                            # src/soma/pickups.c struct Fg: +4 Samus items he took, +6 the last's id
PK_PENDING = 0x03006400                    # struct Pk +0: his text pending
TANKS = 0x02037200                         # MARS TanksCollected
MINOR = 68


def mutation():
    m = os.environ.get("FOREIGN_MESSAGES_MUTATE", "")
    if m and m not in MUT_DEFINES:
        raise ValueError("FOREIGN_MESSAGES_MUTATE must be one of %s" % ", ".join(MUT_DEFINES))
    return m


def station_seed(out):
    """seeds/soma-pickups.json without Sector 4 room 23's spot (57, 19): MARS's own item stays there."""
    with open("seeds/soma-pickups.json") as f:
        s = json.load(f)
    n = len(s["spots"])
    s["spots"] = [x for x in s["spots"] if not (x["area"], x["room"], x.get("x"), x.get("y")) == (4, 23, 57, 19)]
    if len(s["spots"]) != n - 1:
        raise RuntimeError("the station seed has no single spot at Sector 4 room 23 (57, 19)")
    s["name"] = "foreign-messages"
    path = os.path.join(out, "station-seed.json")
    with open(path, "w") as f:
        json.dump(s, f, indent=1)
    return path


def tables(img_bytes, van):
    """[(MARS entry, vanilla entry, pointers equal, bytes equal)] of PAIRS."""
    def w(b, a):
        return struct.unpack_from("<I", b, a - 0x08000000)[0]

    def text(b, a):
        o, n = a - 0x08000000, 0
        while struct.unpack_from("<H", b, o + 2 * n)[0] != 0xFF00 and n < 400:
            n += 1
        return b[o:o + 2 * n + 2]

    vl, il = w(van, LOOKUP + 4 * ENGLISH), w(img_bytes, LOOKUP + 4 * ENGLISH)
    out = []
    for i, k in PAIRS:
        pi, pv = w(img_bytes, il + 4 * i), w(van, vl + 4 * k)
        out.append((i, k, pi == pv, pi == pv and text(img_bytes, pi) == text(van, pv)))
    return out


def take(p, t, out, tag, r):
    """On the spot: the touch, the box's lines 40 frames after it, then until it closes."""
    SOP.to_tank(t)
    touched = closed = None
    for f in range(900):
        lt = t.read(SOP.LAST_TANK, 16)
        if touched is None and lt:
            touched = f
        if touched is not None and not lt and f > touched:
            closed = f
            break
        if touched is not None and f == touched + 40:
            t.shot(os.path.join(out, "%s-box.png" % tag))
            r["lines"] = [bytes(t.mem(a, LINE_BYTES)) for a in LINES]
            r["fg"] = list(t.mem(FG, 8))
            r["pending"] = t.read(PK_PENDING, 8)
        t.keys("A" if touched is not None and f % 40 == 20 else "none")
        t.run(1)
    t.keys("none")
    r["touched"], r["closed"] = touched, closed
    r["bit68"] = (t.read(TANKS + MINOR // 8, 8) >> (MINOR % 8)) & 1


def foreign_messages(check="foreign-messages"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut = mutation()
    o = dict(C.base_opts(BASE))
    o.update(units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
             samus_pickups="seeds/samus-pickups.json", soma_pickups=station_seed(out), one_pool=True,
             defines={MUT_DEFINES[mut]: 1} if mut else None)
    img, info = C.build_variant("foreign-messages" + ("-" + mut if mut else ""), **o)
    img_bytes = open(img, "rb").read()
    van = verify_roms.verified_rom("fusion")
    problems = []
    res = {"base": BASE, "mutation": mut or None}

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    tb = res["table"] = tables(img_bytes, van)
    want(all(x[3] for x in tb), "MARS's message table is not vanilla Fusion's texts for the items: %r",
         [x for x in tb if not x[3]])
    model = crossings.resolve(crossings.load(), layout.load())
    arrival = crossings.parse_arrival(SOP.ARRIVAL, model)
    S, M = res["S"], res["M"] = {}, {}
    p = Play(img, out, "tmp-s")
    t = p.t
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "S: New as Samus did not reach the station (%r)", aid)
        aid = p.exit_to(arrival)
        want(aid is not None and p.fusion_lit(), "S: no arrival in Sector 4's tube room (%r)", aid)
        want(t.read(0x03006000, 8) == 0, "S: Samus is not the hero on the station")
        take(p, t, out, "S", S)
    finally:
        t.close()
    p = Play(img, out, "tmp-m")
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(0x0201325C, 0x190))
        want(p.put_record(bytes(block), 100, 10) is not None, "M: the probe could not write his record")
        aid = p.exit_to(arrival)
        want(aid is not None and p.fusion_lit(), "M: no arrival in Sector 4's tube room (%r)", aid)
        want(t.read(0x03006000, 8) == 1, "M: Soma is not the hero on the station")
        fg0 = t.read(FG + 4, 8)
        take(p, t, out, "M", M)
        M["samus_items"] = (fg0, M.get("fg", [0] * 8)[4])
    finally:
        t.close()
    for tag, r in (("S", S), ("M", M)):
        want(r.get("touched") is not None and r.get("closed") is not None, "%s: no touch of the spot, or its box stayed",
             tag)
        want(r.get("bit68") == 1, "%s: MARS's collected bit 68 not set", tag)
        want(r.get("lines") and all(any(b != 0xFF for b in ln) for ln in r["lines"]),
             "%s: a line of the box has no ink", tag)
    same = S.get("lines") is not None and S.get("lines") == M.get("lines")
    res["same_lines"] = same
    if S.get("lines") and M.get("lines"):
        res["lines_differ_bytes"] = [sum(1 for a, b in zip(S["lines"][i], M["lines"][i]) if a != b) for i in (0, 1)]
    want(same, "M: his box's lines are not hers (bytes differing per line: %r)", res.get("lines_differ_bytes"))
    want(M.get("pending") == 0, "M: a text of ours was pending for his box (%r)", M.get("pending"))
    want(M.get("samus_items", (0, 0))[1] == M.get("samus_items", (0, 0))[0] + 1,
         "M: his take of her item was not counted (struct Fg +4: %r)", M.get("samus_items"))
    for r in (S, M):
        if "lines" in r:
            r["lines"] = [ln[:64].hex() + "..." for ln in r["lines"]]
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"foreign-messages": foreign_messages}
