"""The goal's castle side (round R2, lane GA; docs/design/m14-goal-castle.md): Graham's three rolled souls, the three
Ancient Books' text and Arikado's message after Graham, written from the SeedSpec's `goal` (m14-seedspec.md 4).

The table (layout.json seed table `castle_goal`, 8 KiB):

  +0x000  u8     version (1)
  +0x001  u8     what the seed gives (0 in an image built without a seed: the code keeps Aria's own):
                 bit 0 HAS_SOULS, bit 1 HAS_BOOKS, bit 2 HAS_SCENE
  +0x002  3 B    Graham's souls: the equipped bytes Aria's check compares (gEwramData+0x13269/A/B: the red, blue and
                 yellow slot), i.e. the low byte of the soul's code (Fuse's code: type << 8 | index; aria.52c = 0x2C)
  +0x005  11 B   spare (0)
  +0x010  240 B  spare (0)
  +0x100  3 x 0x80  the books' descriptions, Ancient Book 1 (red), 2 (blue), 3 (yellow): Aria item text (string
                 table entries 374-376: 01 00, the text, 06 between lines, 06 0A, then zeros)
  +0x280  128 B  spare (0)
  +0x300  0x1D00 the scene after Graham beaten with the souls (string table entry 28): Aria's own text, read from the
                 image at patch time, with Arikado's last box replaced by the message below (the lead, 2026-11-21:
                 "Arikado shoud deliver that message after Graham is defeated, not Graham himself")

The code (src/aria/goal.c, built into images with AOF_GOAL) reads it through the defines AOF_SEED_CASTLE_GOAL_*; a
table whose version byte is not 1 (the fill byte) or whose bit is clear leaves that part as Aria has it.

Pure Python, standard library only (the web page runs it): no ROM byte is in this file. The scene's text is the
user's own ROM text, copied inside the image at patch time; the SHA-1 below only checks that it is the text expected.
"""
import hashlib

from . import PatchError, offset, put, table

OWNS = ("castle_goal",)
VERSION = 1
HAS_SOULS, HAS_BOOKS, HAS_SCENE = 1, 2, 4
BOOK_AT, BOOK_SIZE, SCENE_AT = 0x100, 0x80, 0x300
FIELDS = {"castle_goal": {"version": 0x00, "has": 0x01, "souls": 0x02, "books": BOOK_AT, "scene": SCENE_AT}}
DEFINES = {"AOF_SEED_CASTLE_GOAL_HAS_SOULS": HAS_SOULS, "AOF_SEED_CASTLE_GOAL_HAS_BOOKS": HAS_BOOKS,
           "AOF_SEED_CASTLE_GOAL_HAS_SCENE": HAS_SCENE, "AOF_SEED_CASTLE_GOAL_BOOK_SIZE": BOOK_SIZE}

COLOURS = ("red", "blue", "yellow")
SOUL_TYPE = {"red": 5, "blue": 6, "yellow": 7}       # Fuse's soul codes: type << 8 | index (m14-seedspec.md 2)
LINE_MAX = 32                                         # a description line: Aria's own are at most 33 characters
# Aria's string table (vanilla address; entries are pointers) and the entry of the scene after Graham with the souls
STRING_TABLE, SCENE_ENTRY = 0x08506B38, 28
SCENE_SHA1 = "8d963d96eb6ac59c002cad7f6283e8dd46cc8adf"   # entry 28's bytes up to its end code (a check, no bytes)
# Arikado's last box in it begins with these codes (02 01: the scene's cue; 03 02 07 03: his portrait and name) and
# ends at 05 04 (the box's end); only the text between is ours.
ARIKADO_BOX = b"\x02\x01\x03\x02\x07\x03"
BOX_END = b"\x05\x04"
# The message (the lead, 2026-11-21: "be told that there's another evil they must defeat before they can access the
# Chaotic Realm"), in Aria's lines (06) and pages (05 09) of at most 27 characters, as Arikado's own.
MESSAGE = (("But the way there is sealed.", "Another evil remains, and", "you must defeat it first."),
           ("Only then will the", "Chaotic Realm open to you.", "Go quickly!"))
MESSAGE_LINE_MAX = 28


def _ascii(s, what):
    if not all(0x20 <= ord(c) < 0x7F for c in s):
        raise PatchError("castle_goal: %s %r has a character Aria's font lacks" % (what, s))
    return s.encode("ascii")


def book_text(text):
    """A book's description in Aria's item text: one line, or two split before the bracket if it is too long."""
    lines = [text]
    if len(text) > LINE_MAX:
        cut = text.rfind(" (")
        lines = [text[:cut], text[cut + 1:]] if cut > 0 else [text]
    if any(len(ln) > LINE_MAX for ln in lines):
        raise PatchError("castle_goal: the book text %r does not fit two lines of %d" % (text, LINE_MAX))
    b = b"\x01\x00" + b"".join(_ascii(ln, "book text") + b"\x06" for ln in lines) + b"\x0A"
    if len(b) + 2 > BOOK_SIZE:
        raise PatchError("castle_goal: the book text %r is too long" % text)
    return b + b"\x00\x00"


def message_bytes(message=MESSAGE):
    pages = []
    for page in message:
        if not 1 <= len(page) <= 3 or any(len(ln) > MESSAGE_LINE_MAX for ln in page):
            raise PatchError("castle_goal: a page of Arikado's message does not fit 3 lines of %d" % MESSAGE_LINE_MAX)
        pages.append(b"".join(_ascii(ln, "message line") + b"\x06" for ln in page))
    return b"\x05\x09".join(pages)


def soul_byte(spec, colour):
    """The equipped byte of Graham's soul of `colour`: the item at the soul's canister (its `location`)."""
    s = spec["goal"]["graham"]["souls"][colour]
    locs = {loc["id"]: loc for loc in spec["locations"]}
    item = locs.get(s["location"], {}).get("item", {})
    iid = str(item.get("id", ""))
    if item.get("name") != s["soul"] or not iid.startswith("aria."):
        raise PatchError("castle_goal: Graham's %s soul %r is not the item at %s (%r)" % (colour, s["soul"],
                                                                                         s["location"], item))
    code = int(iid[5:], 16)
    if code >> 8 != SOUL_TYPE[colour] or not 1 <= code & 0xFF <= 0x40:
        raise PatchError("castle_goal: %s is no %s soul" % (iid, colour))
    return code & 0xFF


def _scene_from_image(image, layout):
    """Entry 28 of the image's own string table, up to and with its end code (0A)."""
    delta = int(layout["ARIA_DELTA"], 0) if isinstance(layout["ARIA_DELTA"], str) else int(layout["ARIA_DELTA"])
    o = offset(layout, STRING_TABLE + delta + 4 * SCENE_ENTRY)
    p = offset(layout, int.from_bytes(image[o:o + 4], "little"))
    end = p
    while image[end] != 0x0A:                          # codes 01-09 take no 0A argument in this entry (checked by
        end += 1                                       # the SHA-1)
        if end - p > 0x1000:
            raise PatchError("castle_goal: no end code in the scene's text")
    text = bytes(image[p:end + 1])
    if hashlib.sha1(text).hexdigest() != SCENE_SHA1:
        raise PatchError("castle_goal: the scene's text in the image is not Aria's (USA) own")
    return text


def scene_text(image, layout, message=MESSAGE):
    """The scene's text with Arikado's last box saying the message."""
    text = _scene_from_image(image, layout)
    a = text.rfind(ARIKADO_BOX)
    if a < 0:
        raise PatchError("castle_goal: Arikado's last box is not in the scene's text")
    a += len(ARIKADO_BOX)
    b = text.find(BOX_END, a)
    if b < 0:
        raise PatchError("castle_goal: Arikado's last box has no end")
    return text[:a] + message_bytes(message) + text[b:] + b"\x00\x00"


def encode(image, spec, layout, size):
    b = bytearray(size)
    b[0] = VERSION
    goal = spec.get("goal")
    if spec.get("format") != "aof-seedspec" or not goal or "graham" not in goal:
        return bytes(b)                                # no seed: Aria's own souls, books and scene
    b[2:5] = bytes(soul_byte(spec, c) for c in COLOURS)
    books = {bk["colour"]: bk for bk in goal["graham"]["books"]}
    if sorted(books) != sorted(COLOURS):
        raise PatchError("castle_goal: the books are not one red, one blue and one yellow")
    for i, c in enumerate(COLOURS):
        t = book_text(books[c]["text"])
        b[BOOK_AT + BOOK_SIZE * i:BOOK_AT + BOOK_SIZE * i + len(t)] = t
    sc = scene_text(image, layout)
    if SCENE_AT + len(sc) > size:
        raise PatchError("castle_goal: the scene's text (%d bytes) does not fit" % len(sc))
    b[SCENE_AT:SCENE_AT + len(sc)] = sc
    b[1] = HAS_SOULS | HAS_BOOKS | HAS_SCENE
    return bytes(b)


def write(image, spec, layout):
    start, end = table(layout, "castle_goal")
    put(image, layout, "castle_goal", encode(image, spec, layout, end - start))


def decode(data):
    """The table's facts from its bytes (tools and tests)."""
    if data[0] != VERSION:
        raise PatchError("castle_goal: no table (version %d)" % data[0])
    out = {"has": data[1], "souls": dict(zip(COLOURS, data[2:5])), "books": {}}
    for i, c in enumerate(COLOURS):
        t = bytes(data[BOOK_AT + BOOK_SIZE * i:BOOK_AT + BOOK_SIZE * (i + 1)])
        out["books"][c] = t[2:t.index(b"\x0A")].replace(b"\x06", b"\n").decode("ascii").strip("\n") if t[0] else ""
    return out
