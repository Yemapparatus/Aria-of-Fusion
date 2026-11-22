"""No byte of either game in what we ship (CLAUDE.md; m14-web.md 2 and W3 (2)): a blob is scanned against a ROM in
WINDOW-byte windows at a WINDOW-byte step, each searched anywhere in the ROM; a window of one byte value repeated
(fill, zeros) is skipped, since every ROM has those. Pure Python (the web page's release check can run it too).
"""
WINDOW = 32


def found(blob, rom, window=WINDOW, exempt=()):
    """[offsets in blob] of the windows that occur in rom. exempt: [(lo, hi)] byte ranges of the blob not scanned
    (a table of ours that is mathematics and equals a game's, each named with its reason by the caller)."""
    hits = []
    rom = bytes(rom)
    for o in range(0, len(blob) - window + 1, window):
        if any(lo < o + window and o < hi for lo, hi in exempt):
            continue
        w = bytes(blob[o:o + window])
        if w.count(w[0]) == window:
            continue
        if rom.find(w) >= 0:
            hits.append(o)
    return hits


def scan(blobs, roms, window=WINDOW, exempt=None):
    """{blob name: {rom name: [offsets]}} for every blob with a hit; {} when nothing of any ROM is in any blob.
    exempt: {blob name: [(lo, hi)]}."""
    out = {}
    for name, b in blobs.items():
        for rname, rom in roms.items():
            h = found(b, rom, window, (exempt or {}).get(name, ()))
            if h:
                out.setdefault(name, {})[rname] = h
    return out
