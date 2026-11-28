"""The randomizer's patcher (round R2, lane P; docs/design/m14-patcher.md 8): the command line's image of a seed equals
the build's, byte for byte, and a seed's image boots from New as each hero with the seed's items where its spoiler
says. MARS's base patch, its patcher and its packages are needed (SKIP without them, as for the mars-* checks).

rando-equal   Seed 1 with the default settings (python3 -m tools.rando's generator, in process). The release's bundle
              is built (build_combined.rando_build(bundle=True); not scanned against the ROMs here, `make
              rando-bundle` scans), then the seed's image two ways: the build's (rando_build with the SeedSpec: the
              compiler, MARS's writes, the tables) and the patcher's (tools/rando/patch/compose.py patch_seed() from
              the bundle and the ROMs' bytes, with subprocess blocked: no compiler, no child process). Equal byte for
              byte. Also: the header's title AOF RANDO and code AOFE, and the seed region's header naming the seed.
rando-boot    The same seed's build image in the emulator (through the tracer, the kernel's screen): New as Samus
              puts Samus in the docking bay under her ship (Main Deck room 0), New as Soma puts Soma in the castle's
              00-00 with Soma the castle's hero; and, read from the image, a station spot holding the spoiler's Samus
              item in MARS's minor table, a castle pickup holding the spoiler's Samus item in the castle's table, a
              castle pickup holding the spoiler's Soma thing in its room entity, a station spot holding the spoiler's
              Soma thing in the station's table.
rando-candles The castle's three candles (Fuse's candle locations, the lead's money bags of 2026-11-26) in play: each
              holds the seed's thing, Aria's or one the castle's table gives (rando_candles below).

Mutations (AOF_TEST_MUTATE; and PATCH_MUTATE=candles-kept, the patcher's own, for rando-candles):
  check:candles-no-scene   rando-candles makes its room requests during New's opening scene: it fails at the Arena
  check:rando-table-byte   one byte of the patcher's image changed in a seed table (Aria's crossing table's first
                           record): rando-equal fails
  check:rando-entity       the castle pickup's room entity put back to the player's ROM's bytes in the image before
                           it is read: rando-boot fails at that location
  check:rando-start        rando-boot expects Soma at Samus's start: it fails
"""
import hashlib
import json
import os
import subprocess
from unittest import mock

from . import _common as C
from . import heroes_play as H
from .adventure_play import Session
from .compass import close_fmsg

import build_combined  # noqa: E402
import mars_seed  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402
from rando.gen import core as gen_core  # noqa: E402
from rando.gen import data as gen_data  # noqa: E402
from rando.patch import compose, header  # noqa: E402
from rando.patch import PatchError  # noqa: E402

SEED = 1
# MARS's item numbers (its ItemType; schema valid_items in this order, NONE = 0)
MARS_ITEMS = ("NONE", "LEVEL_0", "MISSILES", "MORPH_BALL", "CHARGE_BEAM", "LEVEL_1", "BOMBS", "HI_JUMP",
              "SPEED_BOOSTER", "LEVEL_2", "SUPER_MISSILES", "VARIA_SUIT", "LEVEL_3", "ICE_MISSILES", "WIDE_BEAM",
              "POWER_BOMBS", "SPACE_JUMP", "PLASMA_BEAM", "GRAVITY_SUIT", "LEVEL_4", "DIFFUSION_MISSILES", "WAVE_BEAM",
              "SCREW_ATTACK", "ICE_BEAM", "MISSILE_TANK", "ENERGY_TANK", "POWER_BOMB_TANK", "ICE_TRAP",
              "INFANT_METROID")
MINOR_ARRAY_PTR, MINOR_SIZE = 0x087FF004, 16      # MARS address: the minor locations' array (tools/soma_pickups.py)


def _unavailable():
    return C.base_unavailable("mars-demo")       # the MARS base patch, the patcher and its packages


def _seed():
    d = gen_data.load_dir()
    return json.loads(gen_core.generate({}, SEED, d).spec_json())


def _seed_image(out, spec):
    d = os.path.join(out, "build")
    info = build_combined.rando_build(d, seedspec=spec)
    return os.path.join(d, "combined.gba"), info


def rando_equal():
    na = _unavailable()
    if na:
        return na
    out = C.out_dir("rando-equal")
    P, res = [], {"seed": SEED}
    cfg = projconfig.load()
    spec = _seed()
    res["seed_code"] = spec["seed_code"]
    bdir = os.path.join(out, "bundle")
    build_combined.rando_build(bdir, bundle=True, bundle_scan=False)
    with open(os.path.join(bdir, "bundle.json")) as f:
        bundle = json.load(f)
    img_path, info = _seed_image(out, spec)
    with open(img_path, "rb") as f:
        built = f.read()
    rd = lambda p: open(p, "rb").read()  # noqa: E731
    fusion, aria = rd(projconfig.require(cfg, "FUSION_ROM")), rd(projconfig.require(cfg, "ARIA_ROM"))
    relink, bp = rd(projconfig.require(cfg, "ARIA_RELINK_DATA")), rd(projconfig.path(cfg, "MARS_BASE_PATCH"))
    mars_seed.importable(cfg)

    def blocked(*a, **k):
        raise AssertionError("subprocess on the patch path")
    try:
        with mock.patch.object(subprocess, "run", blocked), mock.patch.object(subprocess, "Popen", blocked):
            made, report = compose.patch_seed(fusion, aria, bundle, relink, bp, spec)
    except (PatchError, AssertionError) as e:
        P.append("the patcher failed: %s" % e)
        return False, dict(res, problems=P)
    if C.check_mutation("rando-table-byte"):
        o = int(info["seed"]["symbols"]["aria_arrivals"], 16) - 0x08000000
        made[o] ^= 0x01
        res["mutation"] = "one byte of aria_arrivals changed in the patcher's image"
    res["built_sha1"], res["made_sha1"] = hashlib.sha1(built).hexdigest(), hashlib.sha1(made).hexdigest()
    diff = [i for i in range(0, len(built), 0x1000) if built[i:i + 0x1000] != made[i:i + 0x1000]]
    res["differing_pages"] = ["0x%08X" % (0x08000000 + i) for i in diff[:8]]
    res["unsupported"] = len(report["unsupported"])
    if bytes(made) != built:
        P.append("the patcher's image differs from the build's (first pages %s)" % res["differing_pages"])
    res["header"] = {"title": built[0xA0:0xAC].rstrip(b"\0").decode("ascii"), "game_code": built[0xAC:0xB0].decode()}
    if res["header"] != {"title": "AOF RANDO", "game_code": "AOFE"}:
        P.append("the header is %r, not AOF RANDO / AOFE" % res["header"])
    h = header.decode(built[0x017E0000:0x017E0100])
    res["seed_header"] = h
    if (h["seed"], h["seed_code"], h["swap_rule"]) != (SEED, spec["seed_code"], spec["swap_rule"]):
        P.append("the seed region's header does not name the seed: %r" % h)
    res["problems"] = P
    return not P, res


def _locations(spec, aria):
    """One location of each kind the patcher writes, from the SeedSpec (its spoiler's facts): castle spots only at
    Aria's room pickups (entity type 4)."""
    pick = {}
    for loc in spec["locations"]:
        ref, it = loc["ref"], loc["item"]
        if "entity" in ref and aria[int(ref["entity"], 16) - 0x08000000 + 5] != 4:
            continue
        if ref.get("engine") == "fusion" and ref.get("mars") == "minor" and it["hero"] == "samus":
            pick.setdefault("station-samus", loc)
        elif ref.get("engine") == "fusion" and ref.get("mars") == "minor" and it["hero"] == "soma":
            pick.setdefault("station-soma", loc)
        elif "entity" in ref and it["hero"] == "samus":
            pick.setdefault("castle-samus", loc)
        elif "entity" in ref and it["hero"] == "soma" and it["kind"] != "special":
            pick.setdefault("castle-soma", loc)
    return pick


def _held(img, info, spec, aria, P, res):
    """Each picked location holds its spoiler item in the image's own data."""
    u32 = lambda a: int.from_bytes(img[a - 0x08000000:a - 0x08000000 + 4], "little")  # noqa: E731
    syms = {k: int(v, 16) for k, v in info["seed"]["symbols"].items()}
    out = {}
    for kind, loc in sorted(_locations(spec, aria).items()):
        ref, it = loc["ref"], loc["item"]
        r = out[kind] = {"location": loc["id"], "label": loc["label"], "item": it["name"]}
        if kind.startswith("station"):
            arr = u32(MINOR_ARRAY_PTR)
            idx = next((i for i in range(256) if tuple(img[arr - 0x08000000 + MINOR_SIZE * i + j] for j in
                                                       (0, 1, 3, 4)) ==
                        (ref["area"], ref["room"], ref["block_x"], ref["block_y"])), None)
            if idx is None:
                P.append("%s: not in MARS's minor table" % loc["id"])
                continue
            mars_item = MARS_ITEMS[img[arr - 0x08000000 + MINOR_SIZE * idx + 5]]
            r["mars_item"] = mars_item
            if kind == "station-samus":
                r["held"] = mars_item == it["mars"]
            else:
                first, n = img[syms["soma_pk_minor"] - 0x08000000 + 2 * idx:][:2]
                t0 = syms["soma_pk_things"] - 0x08000000 + 2 * first
                r["thing"] = list(img[t0:t0 + 2 * n])
                r["held"] = mars_item == "NONE" and n == 1
        else:
            ent = int(ref["entity"], 16)
            flag = int.from_bytes(aria[ent - 0x08000000 + 8:ent - 0x08000000 + 10], "little")
            if kind == "castle-samus":
                v = img[syms["sm_pk_table"] - 0x08000000 + flag]
                from samus_pickups import UPGRADES
                r["table"] = v
                r["held"] = v == UPGRADES.get(it["name"])
            else:
                e = ent + 0x00800000 - 0x08000000            # Aria's region in the image (ARIA_DELTA)
                if C.check_mutation("rando-entity"):
                    img[e:e + 12] = aria[ent - 0x08000000:ent - 0x08000000 + 12]
                    res["mutation"] = "the entity put back to the ROM's bytes"
                code = int(it["id"].split(".")[1], 16)
                r["entity"] = {"subtype": img[e + 6], "item": int.from_bytes(img[e + 10:e + 12], "little")}
                r["held"] = (img[e + 6], int.from_bytes(img[e + 10:e + 12], "little")) == (code >> 8, code & 0xFF)
        if not r.get("held"):
            P.append("%s (%s) does not hold the spoiler's %s: %r" % (loc["id"], loc["label"], it["name"], r))
    return out


def rando_boot():
    na = _unavailable()
    if na:
        return na
    out = C.out_dir("rando-boot")
    P, res = [], {"seed": SEED}
    cfg = projconfig.load()
    spec = _seed()
    img_path, info = _seed_image(out, spec)
    with open(img_path, "rb") as f:
        img = bytearray(f.read())
    res["image_sha1"] = hashlib.sha1(img).hexdigest()
    with open(projconfig.require(cfg, "ARIA_ROM"), "rb") as f:
        aria = f.read()
    res["locations"] = _held(img, info, spec, aria, P, res)
    wrong = C.check_mutation("rando-start")
    for hero, tag in ((0, "samus"), (1, "soma")):
        s = Session(out, tag, img_path, info, b"\xff" * T.SRAM_SIZE, P)
        p = s.open()
        t = p.t
        r = res[tag] = {}
        try:
            r["new"] = H.new_game(p, hero, P, "New as %s" % tag)
            r["engine"] = p.run(30)[-1]["engine"]
            t.shot(os.path.join(out, "%s-start.png" % tag))
            if hero == 0 and not wrong:
                st = H._station(t)
                r["station"] = st
                if r["engine"] != "fusion" or st["area_room"] != [0, 0] or st["soma"]:
                    P.append("New as Samus is not Samus in Main Deck room 0 (the docking bay): %s %r"
                             % (r["engine"], st))
            else:
                room = [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]
                r["castle_room"] = room
                r["hook"] = "0x%08X" % t.read(H.HOOK, 32)
                if r["engine"] != "aria" or room != [0, 0] or t.read(H.HOOK, 32) == 0x56495331:
                    P.append("New as %s is not Soma in the castle's 00-00: %s, room %r, hook %s"
                             % (tag, r["engine"], room, r["hook"]))
        finally:
            r["session"] = s.close()
        r["session"].pop("events", None)
        r["session"].pop("final", None)
    res["problems"] = P
    return not P, res


P0, SLOT, POOL = 0x020004E4, 0x84, (0x49, 0xD0)   # Aria's entities; the pickup pool (slots 0x49-0xCF)
FLAGS = 0x02000360                                 # Aria's collected flags (a bit by flag index)
CAM_HOLD = 0x02000427      # cvaos unk_427: while above 0, the camera does not follow the hero (sub_0800ED24)
FOREIGN = 0x0203DCE9       # src/samus/pickups.c PK +0x29: items of hers Soma took in the castle (the foreign record)


def _table_thing(it):
    """A thing the castle's table gives (compose.castle_writes): Samus's, a keycard, a Metroid, the charged swing."""
    return it["hero"] == "samus" or bool(it.get("mars")) or it["kind"] == "special"


def _candles_spec(spec):
    """Seed 1's SeedSpec, and, unless one of the three candles holds a thing of the castle's table already, the Dance
    Hall's candle swapped with the first castle place holding one of Samus's abilities (so that every run sees both
    kinds at a candle). Returns (spec, the swap or None)."""
    from rando.patch import compose
    spec = json.loads(json.dumps(spec))
    locs = {l["id"]: l for l in spec["locations"]}
    if any(_table_thing(locs[lid]["item"]) for lid in compose.CANDLE_FLAGS):
        return spec, None
    src = next(l for l in spec["locations"] if l["id"].startswith("aria.loc.") and l["id"] not in compose.CANDLE_FLAGS
               and l["item"]["hero"] == "samus" and l["item"]["kind"] == "ability")
    dst = locs["aria.loc.item_73"]
    dst["item"], src["item"] = src["item"], dst["item"]
    return spec, {"to": dst["id"], "from": src["id"], "item": dst["item"]["name"]}


def _screen_y(A, sector, room, y):
    """The hero's place on the screen for Aria's room request (crossing_progress.aria_room_request gives his place on
    the screen with the camera at 0, 0) so that he stands at room y `y`: Aria shows a room one screen tall with its
    camera 48 px down (measured after a request: 03-28 and 08-06 read camera y 48; the layer's height in screens is
    byte 1 of the room's first layer, cvaos sub_0800ECA0), so 48 comes off there. Without it his room y in 03-28 (184)
    lay below the room's floor bound (cvaos sub_08011A44: height - 0x30) and the game began a door transition out of
    the room on his first frame (lane D2, measured)."""
    hdr = A.rooms()[(sector, room)]
    return y - 48 if A.b[A.w(A.w(hdr + 8) + 8) - 0x08000000 + 1] == 1 else y


def _with_flag(t, flag):
    """[(slot, entity bytes)] of the pickup pool's live entities carrying that collected flag (one read)."""
    d = t.mem(P0 + SLOT * POOL[0], SLOT * (POOL[1] - POOL[0]))
    out = []
    for i in range(POOL[1] - POOL[0]):
        b = d[SLOT * i:SLOT * (i + 1)]
        if int.from_bytes(b[0:4], "little") and not b[0x59] & 8 and (b[0x30] | b[0x31] << 8) == flag:
            out.append((POOL[0] + i, b))
    return out


def _flag_set(t, flag):
    return bool((t.read(FLAGS + (flag >> 3), 8) >> (flag & 7)) & 1)


def _take(t, flag, frames=60):
    """The pickup with that flag moved onto the hero, frame by frame (both are screen positions), until it is gone;
    then whether its collected flag is set."""
    for _ in range(frames):
        got = _with_flag(t, flag)
        if not got:
            break
        a = P0 + SLOT * got[0][0]
        t.write(a + 0x42, 16, t.read(P0 + 0x42, 16))
        t.write(a + 0x46, 16, (t.read(P0 + 0x46, 16) - 8) & 0xFFFF)
        t.run(1)
    t.run(4)
    return not _with_flag(t, flag) and _flag_set(t, flag)


def rando_candles():
    """The lead (2026-11-26): money bags at "the far hallway at the top of Arena (behind a Final Guard)", "the top of
    the Eastern Reservoir boat pushing room, behind what I think was an Arc Demon", "the long dead-end hallway in Dance
    Hall, behind the Creaking Skull ... at the very end": Fuse's three candle locations (aria.loc.item_75, _74, _73),
    which the patcher left as Aria's candles while the spoiler log named the filler there. The patcher makes each a
    room pickup with a flag of its own (compose.py CANDLE_FLAGS) holding the seed's thing, whatever it is (lane D2:
    Samus's things through the castle's table's row for the flag).

    Seed 1's SeedSpec (_candles_spec: one of Samus's abilities swapped onto the Dance Hall's candle unless a candle
    holds a thing of the castle's table already), built as rando-boot builds; New as SOMA, then A through New's
    opening scene until he is in control, as a player does: the scene holds the camera (EWRAM 0x02000427, cvaos
    sub_0800ED24) until it ends, and a room request made during it left the camera on the room's first screen, so
    the Arena's candle (08-06, x 984, its fourth screen) never came into view (lane D's open question, measured by
    lane D2: tools/spikes/arena-candle/). For each candle, Aria's room request beside it; every frame, the pickup pool
    is searched for its flag: Aria's thing is an entity of Aria's own with the spoiler's kind and index (a soul: its
    canister, kind - 5, index - 1); a thing of the castle's table is the Samus unit's entity (sm_pk_update) and the
    image's table names the spoiler's item at the flag. Then (not a canister, which a blow opens) it is moved onto him:
    gone and its flag set. Pictures before and after.

    Breakages: PATCH_MUTATE=candles-kept (the candles left as they were; the compass's writer then leaves them out, as
    for a --seed-tables image): fails, none found. AOF_TEST_MUTATE=check:candles-no-scene (the
    request made during the opening scene, as before): fails at the Arena's candle."""
    import struct
    from .compass import castle_rooms_of_entities
    from .crossing_progress import aria_room_request
    from .save_survival import aria_in_control
    from . import samus_pickups as SPK
    import samus_pickups as SP
    from rando.patch import compose
    na = _unavailable()
    if na:
        return na
    out = C.out_dir("rando-candles")
    mut = os.environ.get("PATCH_MUTATE")
    no_scene = C.check_mutation("candles-no-scene")
    P, res = [], {"seed": SEED, "mutation": mut or ("check:candles-no-scene" if no_scene else None)}
    spec, res["swap"] = _candles_spec(_seed())
    img_path, info = _seed_image(out, spec)
    with open(img_path, "rb") as f:
        img = f.read()
    table = int(info["seed"]["symbols"]["sm_pk_table"], 16) - 0x08000000
    ours = SPK._symbol(os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"]), "sm_pk_update")
    ups = SP.upgrades(one_pool=True)
    rooms, A = castle_rooms_of_entities()
    locs = {l["id"]: l for l in spec["locations"]}
    s = Session(out, "candles", img_path, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        H.new_game(p, 1, P, "New as Soma")
        p.run(60)
        spent = 0
        while not no_scene and spent < 4000:          # the opening scene, by A as a player passes it
            if aria_in_control(t):
                t.run(30)
                if aria_in_control(t):
                    break
                continue
            t.press("A", 2, 10)
            spent += 12
        res["scene"] = {"frames": spent, "in_control": aria_in_control(t), "camera_hold": t.read(CAM_HOLD, 8)}
        if not no_scene and (not res["scene"]["in_control"] or res["scene"]["camera_hold"]):
            P.append("Soma is not in control after New's opening scene, or the camera is held: %r" % res["scene"])
        for lid, flag in sorted(compose.CANDLE_FLAGS.items()):
            loc = locs[lid]
            it = loc["item"]
            e = int(loc["ref"]["entity"], 16)
            x, y = struct.unpack_from("<hh", A.b, e - 0x08000000)
            sector, room = rooms[e]
            r = res[lid] = {"label": loc["label"], "room": "%02d-%02d" % (sector, room), "spoiler": it["name"],
                            "tries": []}
            if _table_thing(it):
                name = "Infant Metroid" if it["kind"] == "metroid" else it["name"]
                r["want"] = {"update": "sm_pk_update", "table": ups[name]}
                canister = False
            else:
                code = int(it["id"][5:], 16)
                canister = code >> 8 >= 5
                r["want"] = list(((code >> 8) - 5, (code & 0xFF) - 1) if canister else (code >> 8, code & 0xFF))
            got = []
            for dx in (-24, 24, -40, 40):            # beside it (on it, an item is taken at once)
                # the last request's room change finished first (lane I2: a canister, found before its room is
                # entered and not taken, left the change running, menu 8; a request then sent Soma astray)
                for _ in range(600):
                    if t.read(C.A_MENU, 8) != 8:
                        break
                    t.run(1)
                aria_room_request(t, sector, room, max(x + dx, 16), _screen_y(A, sector, room, y))
                entered = False
                for _ in range(240):                 # every frame from the request
                    t.run(1)
                    entered = entered or (t.read(0x0200009E, 8), t.read(0x0200009F, 8)) == (sector, room)
                    got = _with_flag(t, flag)
                    # an item of Aria's is first an entity of the Samus unit's (the gate on Aria's create makes one
                    # for every room pickup with --one-pool), which hands itself back to Aria's own on its first
                    # update when the table says Aria's own (src/samus/pickups.c pk_hand_back): judged after that
                    if got and (_table_thing(it) or canister or
                                all(int.from_bytes(b[0:4], "little") & ~1 != ours for _, b in got)):
                        break
                r["tries"].append([dx, entered, len(got)])
                if got:
                    break
            r["got"] = [{"slot": k, "update": "0x%08X" % (int.from_bytes(b[0:4], "little") & ~1), "kind": b[0x36],
                         "value": b[0x32] | b[0x33] << 8, "ours": (int.from_bytes(b[0:4], "little") & ~1) == ours}
                        for k, b in got]
            r["camera"] = t.read(0x0200A098, 32) >> 16
            for _ in range(90):                      # its picture once it is on the screen (the camera may follow)
                seen = _with_flag(t, flag)
                if not seen or 8 <= int.from_bytes(seen[0][1][0x42:0x44], "little", signed=True) <= 232:
                    break
                t.run(1)
            t.shot(os.path.join(out, "%s.png" % lid.split(".")[-1]))
            if _table_thing(it):
                r["table"] = img[table + flag]
                held = len(got) == 1 and r["got"][0]["ours"] and r["table"] == ups[name]
            else:
                held = len(got) == 1 and not r["got"][0]["ours"] and [r["got"][0]["kind"],
                                                                     r["got"][0]["value"]] == r["want"]
            if not held:
                P.append("%s (%s): the room does not hold the spoiler's %s with flag %d: %r" % (
                    lid, loc["label"], it["name"], flag, r))
                continue
            if canister:
                r["taken"] = "a canister: opened by a blow, not taken here"
                continue
            before = t.read(FOREIGN, 8)
            r["taken"] = _take(t, flag)
            r["foreign_record_takes"] = [before, t.read(FOREIGN, 8)]
            t.shot(os.path.join(out, "%s-taken.png" % lid.split(".")[-1]))
            r["boxes_closed"] = close_fmsg(t)    # batch 16: her item's two-line box stops the world until A
            if not r["taken"]:
                P.append("%s (%s): moved onto Soma, the flag-%d pickup was not taken: %r" % (lid, loc["label"], flag,
                                                                                            r))
    finally:
        res["session"] = {k: v for k, v in s.close().items() if k not in ("events", "final")}
    res["problems"] = P
    return not P, res


CHECKS = {"rando-equal": rando_equal, "rando-boot": rando_boot, "rando-candles": rando_candles}
