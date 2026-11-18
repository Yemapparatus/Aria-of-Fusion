"""Lane W, piece W1: Aria's weapon data as the spikes read it from the user's Aria ROM (vanilla addresses; read only,
nothing is written). Layouts read in cvaos (src/code/code_080211F0.c sub_080221CC: the weapon entity's start;
asm/code/code_08040A38.s sub_0804311C: the OAM builder) and confirmed by aria_draw.py against Aria's own OAM.

weapon record (59 x 28 B at 0x08505D3C): +8 class, +0xA ATK, +0x12 graphics (index into the list at 0x084F10C0),
  +0x13 sprite (list at 0x084F117C), +0x14 animation of that sprite, +0x15 palette (16 colours each, after a 4-byte
  header at 0x082098B8), +0x18 sound.
graphics: 4-byte header {type 0 = raw, ?, width in tiles 16, rows/4 4}, then 16 x 4 tiles, rows 0x200 bytes apart.
sprite: {u16 frames, u16 animations, frames*, anims*, anim pointer list*}; frame (16 B): {s8 x, s8 y, u16, u8 hit
  boxes, u8 parts, u16, hitboxes*, parts*}; part (12 B): {s8 x, s8 y, u16, u8 tile x px, u8 tile y px, u8 w, u8 h,
  u8 shape | size << 4, u8 (non-zero: tile offset in one mode), u8 flips (bit 0 vertical, bit 1 horizontal), u8
  palette mask}; animation: {u16 count, u16 flags} then {u8 frame, u8 duration, u16}.
"""
import struct

B = 0x08000000
WEAPONS, NAMES, GFX, SPRITES, PALS = 0x08505D3C, 0x08506B38, 0x084F10C0, 0x084F117C, 0x082098B8
DIMS = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
        (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def dims(shape, size):
    return DIMS[(shape, size)]


def u32(rom, a):
    return struct.unpack_from("<I", rom, a - B)[0]


def u16(rom, a):
    return struct.unpack_from("<H", rom, a - B)[0]


def record(rom, wid):
    return rom[WEAPONS + 28 * wid - B:WEAPONS + 28 * wid - B + 28]


def name(rom, wid):
    p = u32(rom, NAMES + 4 * (123 + wid)) - B
    return bytes(rom[p + 2:p + 40]).split(bytes([6, 10]))[0].decode("latin1")


def palette(rom, wid):
    p = PALS + 4 + 32 * record(rom, wid)[0x15] - B
    return rom[p:p + 32]


def sheet(rom, wid):
    g = u32(rom, GFX + 4 * record(rom, wid)[0x12]) - B
    assert rom[g] == 0 and rom[g + 2] == 16 and rom[g + 3] == 4, "sheet header"
    return rom[g + 4:g + 4 + 0x800]


def sheet_px(rom, wid, tx, ty, w, h):
    """The pixels of a w x h picture at tile (tx, ty) of the weapon's sheet, row by row of tiles, as VRAM holds an
    OAM entry in 2D mapping."""
    s = sheet(rom, wid)
    out = b""
    for r in range(h // 8):
        for c in range(w // 8):
            o = (ty + r) * 0x200 + (tx + c) * 32
            out += s[o:o + 32]
    return out


def find_in_sheet(rom, wid, px, w, h):
    for ty in range(0, 4 - h // 8 + 1):
        for tx in range(0, 16 - w // 8 + 1):
            if sheet_px(rom, wid, tx, ty, w, h) == px:
                return (tx * 8, ty * 8)
    return None


def anim(rom, wid):
    rec = record(rom, wid)
    sp = u32(rom, SPRITES + 4 * rec[0x13])
    a = u32(rom, u32(rom, sp + 12) + 4 * rec[0x14])
    n = u16(rom, a)
    return [(rom[a + 4 + 4 * q - B], rom[a + 5 + 4 * q - B]) for q in range(n)]


def frame_parts(rom, wid, f):
    rec = record(rom, wid)
    sp = u32(rom, SPRITES + 4 * rec[0x13])
    e = u32(rom, sp + 4) + 16 * f
    fx, fy = struct.unpack_from("<bb", rom, e - B)
    n, pp = rom[e + 5 - B], u32(rom, e + 12)
    out = []
    for j in range(n):
        p = pp + 12 * j - B
        x, y = struct.unpack_from("<bb", rom, p)
        out.append({"x": x, "y": y, "tx": rom[p + 4], "ty": rom[p + 5], "w": rom[p + 6], "h": rom[p + 7],
                    "shape": rom[p + 8] & 15, "size": rom[p + 8] >> 4, "b9": rom[p + 9], "flip": rom[p + 10],
                    "palmask": rom[p + 11], "fx": fx, "fy": fy})
    return out


# ---- the drawing model (what weapons.c does), checked against aria_draw.py's measurements by predict.py ----
SINE = 0x080E0368           # cvaos sSineTable, 0x400 u16: a quarter sine in 0.16 (found by its values in the ROM)
CLASS_FN = 0x084F124C       # the weapon entity's update by class: 0, 2, 3 sub_080221CC; 1 sub_080224BC; 4, 5 others
LIFE = 0x080E13B8           # sUnk_080E13B8: the heavy entity's last t by record +0x16


def sine16(rom, a):
    """cvaos sub_080009E4: sine of a (0x10000 a turn) in 16.16."""
    t = lambda i: u16(rom, SINE + 2 * i)
    a = (a + 8) & 0xFFFF
    neg = a & 0x8000
    if neg:
        a -= 0x8000
    if a & 0x4000:
        v = t((0x800F - a) >> 4) if a & 0xFFFFBFF0 else 0x10000
    else:
        v = t(a >> 4)
    return -v if neg else v


def q8(v):
    return v >> 8 if v >= 0 else -((-v) >> 8)


def heavy(rom, wid, r, left, crouch):
    """The heavy entity at row r (frames since the press, 0 on the press frame): (t, angle, x offset, y offset)."""
    b16 = record(rom, wid)[0x16]
    last_step, per = (16, 5) if b16 == 0 else (12, 4)
    step = 0x980 if b16 == 0 else 0xCC0
    t = r + 1
    ang = -0x3000 + min(t, last_step - 1) * step
    off = min(3, t // per + 1)
    if left:
        ang, off = -ang, -off
    return t, ang, off, -25 + (12 if crouch else 0)


def anim_frame(rom, wid, r):
    """The sprite frame shown at row r (the animation holds its last frame), and the animation's total."""
    a = anim(rom, wid)
    tot, acc = sum(d for _, d in a), 0
    for f, d in a:
        acc += d
        if r < acc:
            return f, tot
    return a[-1][0], tot


def predict(rom, wid, s, left, crouch, n, frac=(0, 0)):
    """Aria's OAM entries for the weapon on screen frame s (1 = the frame after the press) relative to his body's first
    part: [(shape, size, dx, dy, hflip, vflip, (tx, ty), matrix or None)]. n: the attack state's length."""
    rec = record(rom, wid)
    cls = rec[8]
    r = s - 1
    if r < 0 or r >= n:
        return []
    f, tot = anim_frame(rom, wid, r)
    out = []
    if cls == 1:
        t, ang, offx, offy = heavy(rom, wid, r, left, crouch)
        if t >= rom[LIFE - B + rec[0x16]]:
            return []
        sn, cs = sine16(rom, ang), sine16(rom, ang + 0x4000)
        mat = [q8(cs), q8(sn), q8(-sn), q8(cs)]
        if left:
            mat[0], mat[1] = -mat[0], -mat[1]
        m0, m1, m2, m3 = cs >> 8, (-sn) >> 8, sn >> 8, cs >> 8        # 16.16 (s >> 8) * (t >> 8), s = 1.0
        ex, ey = ((32 + offx) << 16) + frac[0], ((47 + offy) << 16) + frac[1]
        for p in frame_parts(rom, wid, f):
            w, h = p["w"], p["h"]
            x = -p["x"] - w if left else p["x"]
            vx, vy = (x << 16) + (w << 15), (p["y"] << 16) + (h << 15)
            ox = m0 * (vx >> 8) + m1 * (vy >> 8)
            oy = m2 * (vx >> 8) + m3 * (vy >> 8)
            X, Y = ox - (w << 15) + ex, oy - (h << 15) + ey
            tr = lambda v: v >> 16      # Aria truncates the screen place; on screen (positive) that is a floor
            out.append((p["shape"], p["size"], tr(X), tr(Y), 0, 0, (p["tx"], p["ty"]), tuple(mat)))
        return out
    if r >= tot - 1:
        return []
    dy = 47 + (13 if crouch else 0)
    for p in frame_parts(rom, wid, f):
        w = p["w"]
        x = -p["x"] - w if left else p["x"]
        hf = (1 if left else 0) ^ ((p["flip"] >> 1) & 1)
        out.append((p["shape"], p["size"], 32 + x, dy + p["y"], hf, p["flip"] & 1, (p["tx"], p["ty"]), None))
    return out
