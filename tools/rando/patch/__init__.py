"""The patcher's seed tables (round R2, lane P; docs/design/m14-patcher.md).

The seed region (layout.json region "seed", its tables in layout.json "seed") holds fixed tables that a seed's data
is written into after the image is assembled. Code never names a table's address itself: the build passes every unit
AOF_SEED_<TABLE> (the table's address) and AOF_SEED_<TABLE>_SIZE, and for each field a writer lists in FIELDS,
AOF_SEED_<TABLE>_<FIELD> (that field's address).

A writer is a module of this package, listed in TABLES (one line each), with
    OWNS = ("<table>", ...)            the layout.json seed tables it fills; it may write nothing else
    write(image, spec, layout)         image: the assembled image (bytearray, 32 MiB, written in place);
                                       spec: the dict make_spec() gives (the SeedSpec's keys, if the image has a seed,
                                       plus "image", the image's composition); layout: layout.json's parsed dict
    FIELDS = {"<table>": {"<field>": offset}}   optional: the offsets the code reads, made into defines
    DEFINES = {"AOF_SEED_<...>": value}         optional: constants the code shares with the writer (bit values)
Writers are pure Python, standard library only: no subprocess, no file read beyond their arguments, no ROM byte in
their source (the web page runs them, m14-web.md 3). A table starts with a version byte (the header too: its byte 0).
A table no writer fills keeps the image's fill byte. write_all() runs the writers in TABLES order and refuses a writer
that writes outside its own tables.

spec["image"] (every image, seed or not; make_spec): "swap_rule" (0 never, 1 save rooms, 2 anywhere: the seed's when it has one),
"samus_pickups" and "soma_pickups" (the castle's and the station's pickup tables are in the image), "one_pool",
"hero_units". An image built without a seed has no other key: a writer then writes what such an image needs (its
defaults) or nothing.

spec["sources"] (make_spec's sources): {table: data assembly text} for the tables whose content the composer (the
build, or the patcher from a SeedSpec) has prepared as the generators' text (lane P's tables moved out of compiled
code: asmtables.py OWNS). write_all refuses a source no writer owns.
"""
import hashlib
import importlib

# The writers, run in this order. Lanes: edit your own line in place (keep the comment lines between, so the merges
# stay apart).
TABLES = (
    "asmtables",        # lane P: the tables moved out of compiled code (crossings, Soma's start, both pickup tables)
    "header",           # lane P: magic, versions, the seed and its code, the settings bytes the code reads
    "drops",            # lane D: each Aria enemy's drop and each hero's first record (docs/design/m14-drops.md)
    "castle_goal",      # lane GA: Graham's three souls, the books' text, Arikado's message (m14-goal-castle.md)
    "goal_fusion",      # lane GF: go mode's condition on the station (table station_goal; m14-goal-station.md 2)

    "compass",          # lane CP: the compass's counted locations by area (table compass; m15-compass.md)
)

IMAGE_KEYS = ("swap_rule", "samus_pickups", "soma_pickups", "one_pool", "hero_units")


class PatchError(ValueError):
    pass


def _int(v):
    return int(v, 0) if isinstance(v, str) else int(v)


def image_base(layout):
    return _int(layout["image"]["base"])


def region(layout):
    """(start, end) bus addresses of the seed region."""
    name = layout["seed"]["region"]
    for r in layout["regions"]:
        if r["name"] == name:
            return _int(r["start"]), _int(r["end"])
    raise PatchError("layout.json has no region %r" % name)


def table(layout, name):
    """(start, end) bus addresses of the seed table `name`."""
    for t in layout["seed"]["tables"]:
        if t["name"] == name:
            return _int(t["start"]), _int(t["end"])
    raise PatchError("layout.json has no seed table %r" % name)


def offset(layout, addr):
    """A bus address -> its offset in the image file."""
    o = addr - image_base(layout)
    if not 0 <= o < _int(layout["image"]["size"]):
        raise PatchError("0x%08X is outside the image" % addr)
    return o


def put(image, layout, name, data, at=0):
    """Write bytes `data` into table `name` at byte `at` of the table; the rest of the table is left as it is."""
    start, end = table(layout, name)
    if at < 0 or start + at + len(data) > end:
        raise PatchError("table %s: %d bytes at +0x%X do not fit its 0x%X bytes" % (name, len(data), at, end - start))
    o = offset(layout, start + at)
    image[o:o + len(data)] = data


def writers():
    """The writer modules in TABLES order."""
    return [importlib.import_module("." + n, __name__) for n in TABLES]


def defines(layout):
    """The field addresses (AOF_SEED_<TABLE>_<FIELD>) and the shared constants (DEFINES) of every writer."""
    out = {}
    for m in writers():
        for tname, fields in getattr(m, "FIELDS", {}).items():
            if tname not in getattr(m, "OWNS", ()):
                raise PatchError("writer %s: FIELDS names table %s, which it does not own" % (m.__name__, tname))
            start, end = table(layout, tname)
            for f, off in fields.items():
                if not 0 <= off < end - start:
                    raise PatchError("writer %s: field %s.%s at +0x%X is outside the table" % (m.__name__, tname, f, off))
                k = "AOF_SEED_%s_%s" % (tname.upper(), f.upper())
                if k in out:
                    raise PatchError("define %s is made twice" % k)
                out[k] = start + off
        for k, v in getattr(m, "DEFINES", {}).items():
            if not k.startswith("AOF_SEED_") or k in out:
                raise PatchError("writer %s: DEFINES %s must start AOF_SEED_ and be new" % (m.__name__, k))
            out[k] = v
    return out


def make_spec(seedspec=None, image=None, sources=None):
    """The dict every writer gets: the SeedSpec's keys (nothing for an image built without a seed), "image", and
    "sources" (the composer's table texts, by table)."""
    if seedspec is not None:
        if seedspec.get("format") != "aof-seedspec" or seedspec.get("version") != 1:
            raise PatchError("not a SeedSpec of version 1 (format %r, version %r)"
                             % (seedspec.get("format"), seedspec.get("version")))
        for k in ("image", "sources"):
            if k in seedspec:
                raise PatchError("a SeedSpec has no key %r: that key is the patcher's" % k)
    im = dict(image or {})
    unknown = sorted(set(im) - set(IMAGE_KEYS))
    if unknown:
        raise PatchError("unknown image keys %s" % ", ".join(unknown))
    im.setdefault("swap_rule", seedspec["swap_rule"] if seedspec is not None else 1)
    for k in IMAGE_KEYS[1:]:
        im[k] = bool(im.get(k, False))
    spec = dict(seedspec or {})
    spec["image"] = im
    spec["sources"] = dict(sources or {})
    for k, v in spec["sources"].items():
        if not isinstance(v, str):
            raise PatchError("source %s is not text" % k)
    return spec


def _outside(image, o0, o1):
    mv = memoryview(image)
    try:
        return hashlib.sha1(mv[:o0]).digest() + hashlib.sha1(mv[o1:]).digest()
    finally:
        mv.release()


def write_all(image, spec, layout):
    """Run every writer of TABLES on the assembled image. Returns {writer: [tables]}. Raises PatchError if a writer
    changes a byte outside its own tables (inside the seed region: compared; outside it: hashed) or the image's size."""
    if not isinstance(image, bytearray):
        raise PatchError("the image must be a bytearray")
    size = len(image)
    r0, r1 = region(layout)
    o0, o1 = offset(layout, r0), offset(layout, r1 - 1) + 1
    report = {}
    mods = writers()
    owned_all = {t for m in mods for t in getattr(m, "OWNS", ())}
    stray = sorted(set(spec.get("sources", {})) - owned_all)
    if stray:
        raise PatchError("sources for tables no writer owns: %s" % ", ".join(stray))
    for m in mods:
        owned = sorted(table(layout, t) for t in getattr(m, "OWNS", ()))
        before, outside = bytes(image[o0:o1]), _outside(image, o0, o1)
        m.write(image, spec, layout)
        if len(image) != size:
            raise PatchError("writer %s changed the image's size" % m.__name__)
        if _outside(image, o0, o1) != outside:
            raise PatchError("writer %s wrote outside the seed region" % m.__name__)
        after, pos = image[o0:o1], r0
        for a, b in owned + [(r1, r1)]:
            if before[pos - r0:a - r0] != after[pos - r0:a - r0]:
                raise PatchError("writer %s wrote outside its tables (in the seed region, 0x%08X-0x%08X)"
                                 % (m.__name__, pos, a))
            pos = max(pos, b)
        report[m.__name__.rsplit(".", 1)[1]] = list(getattr(m, "OWNS", ()))
    return report
