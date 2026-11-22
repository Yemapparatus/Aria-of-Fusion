"""No byte of either game in what we ship (CLAUDE.md; m14-web.md 2 and W3 (2)): a blob is scanned against a ROM in
WINDOW-byte windows at a WINDOW-byte step, each searched anywhere in the ROM; a window of one byte value repeated
(fill, zeros) is skipped, since every ROM has those. Pure Python (the web page's release check can run it too).
"""
WINDOW = 32


def addresses_only(w):
    """True if every aligned word of the window is an address of the GBA's RAM, I/O or video memory (0x02000000-
    0x07FFFFFF): a literal pool of our compiled code naming the game's variables (symbols.txt), which can line up with
    one of the game's own pools that names the same variables in the same order. Addresses, not the game's data."""
    return len(w) % 4 == 0 and all(0x02000000 <= int.from_bytes(w[i:i + 4], "little") < 0x08000000
                                   for i in range(0, len(w), 4))


def found(blob, rom, window=WINDOW, exempt=(), skipped=None):
    """[offsets in blob] of the windows that occur in rom. exempt: [(lo, hi)] byte ranges of the blob not scanned
    (a table of ours that is mathematics and equals a game's, each named with its reason by the caller). skipped: a
    list that gets the offsets of address-only windows found in the ROM (reported, not hits)."""
    hits = []
    rom = bytes(rom)
    for o in range(0, len(blob) - window + 1, window):
        if any(lo < o + window and o < hi for lo, hi in exempt):
            continue
        w = bytes(blob[o:o + window])
        if w.count(w[0]) == window:
            continue
        if addresses_only(w):
            if skipped is not None and rom.find(w) >= 0:
                skipped.append(o)
            continue
        if rom.find(w) >= 0:
            hits.append(o)
    return hits


def scan(blobs, roms, window=WINDOW, exempt=None, skipped=None):
    """{blob name: {rom name: [offsets]}} for every blob with a hit; {} when nothing of any ROM is in any blob.
    exempt: {blob name: [(lo, hi)]}. skipped: a dict that gets {blob name: {rom name: [offsets]}} of the
    address-only windows found (addresses_only)."""
    out = {}
    for name, b in blobs.items():
        for rname, rom in roms.items():
            sk = []
            h = found(b, rom, window, (exempt or {}).get(name, ()), sk)
            if h:
                out.setdefault(name, {})[rname] = h
            if sk and skipped is not None:
                skipped.setdefault(name, {})[rname] = sk
    return out
