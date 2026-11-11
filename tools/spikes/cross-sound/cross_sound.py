#!/usr/bin/env python3
"""cross-sound spike: decode the sound tables of Metroid Fusion (USA) and Castlevania:
Aria of Sorrow (USA) from the user's ROMs and report, for chosen sound ids, the song
header, track count, priority, voice group, the voice types and track commands the
song uses, and where its samples live. Then compare the two drivers' needs.

Prints addresses, counts and small integers only (no ROM bytes are stored).
Writes build/cross-sound/report.json.

Addresses (vanilla GBA bus):
  Fusion sMusicTrackDataRom 0x080A8CDC (8 x 12 B) and sSoundDataEntries 0x080A8D3C
    (8 B each: header ptr, u16 group, u16 group2), read from the literal pool of
    SoundPlay 0x0800270C (ref/mf src/audio_wrappers.c).
  Aria gMPlayTable 0x0827CCD8 (8 x 12 B), gSongTable 0x0827CD38 (8 B each:
    header ptr, u16 ms, u16 me) (ref/cvaos sound/*.inc).
"""
import json, pathlib, struct, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
ROMS = {
    "fusion": ROOT / "roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba",
    "aria": ROOT / "roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba",
}
BASE = 0x08000000

# Opcodes as in MP2K (ref/mf include/constants/audio_engine.h uses the same values).
CMD_ARGS = {0xB1: 0, 0xB2: 4, 0xB3: 4, 0xB4: 0, 0xB5: 5, 0xB9: 3, 0xBA: 1, 0xBB: 1,
            0xBC: 1, 0xBD: 1, 0xBE: 1, 0xBF: 1, 0xC0: 1, 0xC1: 1, 0xC2: 1, 0xC3: 1,
            0xC4: 1, 0xC5: 1, 0xC8: 1, 0xCD: 2, 0xCE: 0}
CMD_NAME = {0xB1: "FINE", 0xB2: "GOTO", 0xB3: "PATT", 0xB4: "PEND", 0xB5: "REPT", 0xB6: "B6",
            0xB9: "MEMACC", 0xBA: "PRIO", 0xBB: "TEMPO", 0xBC: "KEYSH", 0xBD: "VOICE",
            0xBE: "VOL", 0xBF: "PAN", 0xC0: "BEND", 0xC1: "BENDR", 0xC2: "LFOS", 0xC3: "LFODL",
            0xC4: "MOD", 0xC5: "MODT", 0xC8: "TUNE", 0xCD: "XCMD", 0xCE: "EOT", 0xCF: "TIE"}

# Sounds each visiting hero needs first. Fusion ids from ref/mf include/constants/audio.h
# and the SoundPlay call sites (tools/spikes/cross-sound/fusion_sound_calls.py).
FUSION_WANTED = {
    0xC8: "normal beam fire (SOUND_NORMAL_BEAM_FIRE)",
    0xCA: "charge beam fire (SOUND_CHARGE_BEAM_FIRE)",
    0xCE: "normal missile fire (SOUND_NORMAL_MISSILE_FIRE)",
    0xDD: "bomb set (SOUND_BOMB_SET)",
    0x88: "Samus hurt (SOUND_SAMUS_HURT)",
    0x7E: "jump (SamusSetMidAirPose, not slowed)",
    0x71: "spin jump start (SamusSetMidAirPose)",
    0x7F: "mid-air / landing-related (SamusMidAir)",
    0x81: "standing landing (SamusStanding)",
    0x80: "morph ball (SamusMorphBall)",
    0x64: "running step 1 (SamusRunningGfx)",
    0x65: "running step 2 (SamusRunningGfx)",
    0x91: "weapon highlight change (SamusUpdateHighlightedWeaponsAndCharge)",
    0x8E: "Samus dying (SamusDying)",
}
ARIA_WANTED = {}  # filled from the weapon table (swing sounds) and the trace, see main()


class Rom:
    def __init__(self, path):
        self.b = path.read_bytes()

    def ok(self, a):
        return BASE <= a < BASE + len(self.b)

    def u8(self, a): return self.b[a - BASE]
    def u16(self, a): return struct.unpack_from("<H", self.b, a - BASE)[0]
    def u32(self, a): return struct.unpack_from("<I", self.b, a - BASE)[0]


def scan_track(rom, start, limit=4096):
    """Walk one MP2K track; return (commands used, voice numbers, end reached)."""
    cmds, voices, a, seen = set(), set(), start, set()
    stack = []
    running = None
    for _ in range(limit):
        if not rom.ok(a) or a in seen and not stack:
            break
        seen.add(a)
        c = rom.u8(a)
        if c < 0x80:  # running status argument
            if running is None:
                break
            if running == 0xBD:
                voices.add(c)
            a += 1 if running < 0xCF else 0
            if running >= 0xCF:  # note args: key [vel [gate]]
                a += 1
                while rom.ok(a) and rom.u8(a) < 0x80:
                    a += 1
            continue
        if c <= 0xB0:  # wait
            a += 1
            continue
        a += 1
        if c >= 0xCF:  # notes
            running = c
            cmds.add("NOTE" if c > 0xCF else "TIE")
            while rom.ok(a) and rom.u8(a) < 0x80:
                a += 1
            continue
        cmds.add(CMD_NAME.get(c, hex(c)))
        if c == 0xB1 or c == 0xB6:
            return cmds, voices, True
        if c == 0xB2:
            return cmds, voices, True
        if c == 0xB3:
            stack.append(a + 4)
            a = rom.u32(a)
            continue
        if c == 0xB4:
            if stack:
                a = stack.pop()
            continue
        if c == 0xBD:
            voices.add(rom.u8(a))
        if c >= 0xBA and c != 0xCE:
            running = c
        a += CMD_ARGS.get(c, 0)
    return cmds, voices, False


def voice_info(rom, vg, n, depth=0):
    """Decode voice n of voice group vg (12 B entries, MP2K ToneData layout)."""
    a = vg + 12 * n
    if not rom.ok(a):
        return {"bad": True}
    t = rom.u8(a)
    ptr = rom.u32(a + 4)
    d = {"type": t, "addr": hex(a), "ptr": hex(ptr)}
    if t in (0x00, 0x08, 0x10, 0x18, 0x03, 0x0B) and rom.ok(ptr):
        if t & 7 == 0:  # DirectSound WaveData header: u16 type, u16 status, u32 freq, loop, size
            d["sample"] = {"addr": hex(ptr), "hdr_type": rom.u16(ptr), "status": rom.u16(ptr + 2),
                           "freq": rom.u32(ptr + 4), "loop": rom.u32(ptr + 8), "size": rom.u32(ptr + 12)}
    if t in (0x40, 0x80) and depth == 0:
        d["sub_group"] = hex(ptr)
    return d


def song(rom, hdr):
    if not rom.ok(hdr):
        return {"header": hex(hdr), "bad": True}
    ntr, blocks, prio, reverb = (rom.u8(hdr + i) for i in range(4))
    vg = rom.u32(hdr + 4)
    tracks = [rom.u32(hdr + 8 + 4 * i) for i in range(ntr)]
    cmds, voices, ends = set(), set(), True
    for t in tracks:
        c, v, e = scan_track(rom, t)
        cmds |= c
        voices |= v
        ends &= e
    vinfo = {v: voice_info(rom, vg, v) for v in sorted(voices)}
    return {"header": hex(hdr), "tracks": ntr, "blocks": blocks, "priority": prio,
            "reverb": reverb, "voicegroup": hex(vg), "track_ptrs": [hex(t) for t in tracks],
            "commands": sorted(cmds), "voices": vinfo,
            "voice_types": sorted({vi.get("type") for vi in vinfo.values()}),
            "all_tracks_end": ends}


def fusion(rom):
    groups = []
    for g in range(8):
        a = 0x080A8CDC + 12 * g
        groups.append({"group": g, "track_ram": hex(rom.u32(a)), "vars_ram": hex(rom.u32(a + 4)),
                       "max_tracks": rom.u16(a + 8), "unk_a": rom.u16(a + 10)})
    entries, a = [], 0x080A8D3C
    while rom.ok(rom.u32(a)) and len(entries) < 0x400:
        entries.append((rom.u32(a), rom.u16(a + 4), rom.u16(a + 6)))
        a += 8
    return groups, entries


def aria(rom):
    players = []
    for p in range(8):
        a = 0x0827CCD8 + 12 * p
        players.append({"player": p, "info_ram": hex(rom.u32(a)), "track_ram": hex(rom.u32(a + 4)),
                        "tracks": rom.u8(a + 8)})
    entries, a = [], 0x0827CD38
    while rom.ok(rom.u32(a)) and len(entries) < 0x800:
        entries.append((rom.u32(a), rom.u16(a + 4), rom.u16(a + 6)))
        a += 8
    return players, entries


def aria_swing_sounds(rom):
    """Weapon table 0x08505D3C, 59 x 28 B, +0x18 swing sound (DSVEdit layout via
    diamondsoul aos-kb.md section 8)."""
    out = {}
    for i in range(59):
        s = rom.u16(0x08505D3C + 28 * i + 0x18)
        out.setdefault(s, []).append(i)
    return out


def census(rom, entries):
    """Voice types and commands over every song in a table."""
    types, cmds = {}, {}
    for idx, (hdr, *_r) in enumerate(entries):
        s = song(rom, hdr)
        if s.get("bad"):
            continue
        for t in s["voice_types"]:
            types.setdefault(t, 0)
            types[t] += 1
        for c in s["commands"]:
            cmds.setdefault(c, 0)
            cmds[c] += 1
    return {hex(k) if isinstance(k, int) else str(k): v for k, v in sorted(types.items(), key=lambda x: (x[0] is None, x[0] or 0))}, dict(sorted(cmds.items()))


def main():
    f, a = Rom(ROMS["fusion"]), Rom(ROMS["aria"])
    rep = {}
    groups, fent = fusion(f)
    players, aent = aria(a)
    rep["fusion_groups"] = groups
    rep["fusion_sound_count"] = len(fent)
    rep["aria_players"] = players
    rep["aria_song_count"] = len(aent)
    # usage of groups / players
    rep["fusion_group_use"] = {g: sum(1 for e in fent if e[1] == g) for g in range(8)}
    rep["aria_player_use"] = {p: sum(1 for e in aent if e[1] == p) for p in range(8)}
    rep["fusion_wanted"] = {hex(i): dict(name=n, group=fent[i][1], **song(f, fent[i][0]))
                            for i, n in FUSION_WANTED.items()}
    swings = aria_swing_sounds(a)
    rep["aria_weapon_swing_sounds"] = {hex(k): v for k, v in sorted(swings.items())}
    extra = [int(x, 0) for x in sys.argv[1:]]
    wanted = sorted(set(k for k in swings if 0 < k < len(aent)) | set(extra))
    rep["aria_wanted"] = {hex(i): dict(player=aent[i][1], **song(a, aent[i][0])) for i in wanted}
    rep["fusion_census"] = census(f, fent)
    rep["aria_census"] = census(a, aent)
    out = ROOT / "build/cross-sound"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    # short text summary
    print("fusion groups", [(g["group"], g["max_tracks"], rep["fusion_group_use"][g["group"]]) for g in groups])
    print("fusion sounds", len(fent))
    print("aria players", [(p["player"], p["tracks"], rep["aria_player_use"][p["player"]]) for p in players])
    print("aria songs", len(aent))
    for k, s in rep["fusion_wanted"].items():
        print("F", k, s["name"][:34].ljust(34), "grp", s["group"], "hdr", s["header"], "tr", s.get("tracks"),
              "pri", s.get("priority"), "vg", s.get("voicegroup"), "types", s.get("voice_types"),
              "cmds", ",".join(s.get("commands", [])))
    for k, s in rep["aria_wanted"].items():
        print("A", k, "ply", s["player"], "hdr", s["header"], "tr", s.get("tracks"), "pri", s.get("priority"),
              "vg", s.get("voicegroup"), "types", s.get("voice_types"), "cmds", ",".join(s.get("commands", [])))
    print("aria swing sounds by weapon", rep["aria_weapon_swing_sounds"])
    print("fusion census", rep["fusion_census"])
    print("aria census", rep["aria_census"])


if __name__ == "__main__":
    main()
