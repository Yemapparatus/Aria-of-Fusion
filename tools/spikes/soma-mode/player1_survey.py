#!/usr/bin/env python3
"""soma-mode spike (research only): which of Soma's sounds on the station Aria plays on its music players 0 and 1
(round 6, lane E; docs/design/m8-soma-engine-r6.md 5). src/soma/sound.c gives Aria's players 0 and 1 no Fusion track
group (group_of_player), so play() refuses every song whose Aria player is 0 or 1.

The songs the Soma unit names are collected from its sources (src/soma/*.c): every #define of an id named SND_* or
SONG_* or *_SONG, the arrays of song ids (u16 ... _SONG[] = {...}), and the literal ids passed to soma_snd_*, song(),
blues_song(), th_song() and cb_song(); and from the user's Aria ROM: every weapon's swing sound (its record +0x18,
sa_aria_weapons), the hit songs (sa_aria_hit_songs), the thrower's variant songs that the red soul records name
(record +0xE, the variant's +0x10: reds.c reds_throw_song, web_begin, souls.c's bone) and the Siren's two. Event
numbers (SOMA_SND_*, MSND_*) and times (*_T) are not ids and are left out. For each id: its Aria music player
(gSongTable +4, read from the ROM) and the source lines or records that name it.

Prints the ids on players 0 and 1 and writes build/soma-mode/player1-survey.json (ids, players and source lines only;
no ROM bytes).

    python3 tools/spikes/soma-mode/player1_survey.py
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import projconfig  # noqa: E402

SONG_TABLE, N_SONGS = 0x0827CD38, 495         # cvaos gSongTable (src/soma/symbols.txt sa_a_gSongTable)
WEAPONS, N_WEAPONS = 0x08505D3C, 59           # sa_aria_weapons, 28 B each, +0x18 the swing sound
HIT_SONGS = 0x08526D0C                        # sa_aria_hit_songs, 4 B each, the song at +2, 7 entries
RED_SOULS, N_RED = 0x080E1598, 0x38           # sa_aria_red_souls, 16 B each, +0xE the thrower's variant
THROWER = 0x084F12C8                          # soma_a_thrower, 24 B a variant, +0x10 its song (reds.c, souls.c)
SIREN_SONGS = 0x084F13A6                      # soma_a_siren_songs, u16 x 2

NUM = r"(0x[0-9A-Fa-f]+|\d+)u?"
PATTERNS = [
    re.compile(r"#define\s+(\w*(?:SND|SONG)\w*)\s+" + NUM + r"\b"),
    re.compile(r"\b(soma_snd_(?:soul|song|as|voice|id|menu)|blues_song|th_song|cb_song|song|play)\(\s*" + NUM),
]
ARRAY = re.compile(r"(\w*SONG\w*)\s*\[\s*\d*\s*\]\s*=\s*\{([^}]*)\}")


def main():
    cfg = projconfig.load()
    rom = open(projconfig.path(cfg, "ARIA_ROM"), "rb").read()

    def rd(addr, n):
        o = addr - 0x08000000
        return int.from_bytes(rom[o:o + n], "little")

    def player(i):
        return rd(SONG_TABLE + 8 * i + 4, 2)

    named = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "soma", "*.c"))):
        rel = os.path.relpath(path, ROOT)
        for ln, line in enumerate(open(path, encoding="utf-8"), 1):
            for pat in PATTERNS:
                for m in pat.finditer(line):
                    v = int(m.group(2), 0)
                    if m.group(1).startswith(("SOMA_SND_", "MSND_")) or m.group(1).endswith("_T"):
                        continue
                    if 0 < v < N_SONGS:
                        named.setdefault(v, []).append("%s:%d %s" % (rel, ln, m.group(1)))
            for m in ARRAY.finditer(line):
                for tok in m.group(2).split(","):
                    tok = tok.strip().rstrip("u")
                    if tok:
                        v = int(tok, 0)
                        if 0 < v < N_SONGS:
                            named.setdefault(v, []).append("%s:%d %s[]" % (rel, ln, m.group(1)))
    for w in range(N_WEAPONS):
        v = rd(WEAPONS + 28 * w + 0x18, 2)
        if 0 < v < N_SONGS:
            named.setdefault(v, []).append("weapon %d swing (+0x18)" % w)
    for soul in range(1, N_RED):
        var = rd(RED_SOULS + 16 * soul + 0xE, 2)
        if var < 64:
            v = rd(THROWER + 24 * var + 0x10, 2)
            if 0 < v < N_SONGS:
                named.setdefault(v, []).append("red soul %d's thrower variant %d (+0x10)" % (soul, var))
    for n in range(2):
        v = rd(SIREN_SONGS + 2 * n, 2)
        if 0 < v < N_SONGS:
            named.setdefault(v, []).append("the Siren's song %d" % n)
    for n in range(7):
        v = rd(HIT_SONGS + 4 * n + 2, 2)
        if 0 < v < N_SONGS:
            named.setdefault(v, []).append("hit song index %d" % n)
    rows = [{"id": i, "hex": "0x%X" % i, "player": player(i), "named": named[i]} for i in sorted(named)]
    low = [r for r in rows if r["player"] in (0, 1)]
    out = os.path.join(ROOT, "build", "soma-mode")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "player1-survey.json"), "w") as f:
        json.dump({"songs": rows, "players_0_1": low}, f, indent=1)
    by = {}
    for r in rows:
        by[r["player"]] = by.get(r["player"], 0) + 1
    print("ids named: %d; by Aria player: %s" % (len(rows), dict(sorted(by.items()))))
    for r in low:
        print("player %d  %-6s %s" % (r["player"], r["hex"], "; ".join(r["named"])))


if __name__ == "__main__":
    main()
