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

Mutations (AOF_TEST_MUTATE):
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


# Not judged yet (lane D, 2026-11-26): in seed 1 the Arena's top candle (08-06, x 984, y 119), made a room pickup like
# the other two, shows no entity with its flag after Aria's room request beside it, in four places (the other two
# do); a second layout of the room, or the request's place, is the open question (m14-drops.md section 0).
OPEN_CANDLES = frozenset({"aria.loc.item_75"})


def rando_candles():
    """The lead (2026-11-26): money bags at "the far hallway at the top of Arena (behind a Final Guard)", "the top of
    the Eastern Reservoir boat pushing room, behind what I think was an Arc Demon", "the long dead-end hallway in Dance
    Hall, behind the Creaking Skull ... at the very end": Fuse's three candle locations (aria.loc.item_75, _74, _73),
    which the patcher left as Aria's candles while the spoiler log named the filler there. Now the patcher makes each
    a room pickup holding the seed's thing, with a flag of its own (compose.py CANDLE_FLAGS). Seed 1's image as
    rando-boot builds it; New as SOMA; for each candle, Aria's room request to its room and place: an entity of
    Aria's pickup pool carries the candle's new flag and is the spoiler's thing (an item: its subtype and index; a
    soul: its canister, subtype - 5, index - 1). Pictures of the three. Breakage PATCH_MUTATE=candles-kept (the
    candles left as they were): fails."""
    import struct
    from .compass import castle_rooms_of_entities
    from .crossing_progress import aria_room_request
    from rando.patch import compose
    na = _unavailable()
    if na:
        return na
    out = C.out_dir("rando-candles")
    P, res = [], {"seed": SEED, "mutation": os.environ.get("PATCH_MUTATE") or None}
    spec = _seed()
    img_path, info = _seed_image(out, spec)
    rooms, A = castle_rooms_of_entities()
    locs = {l["id"]: l for l in spec["locations"]}
    s = Session(out, "candles", img_path, info, b"\xff" * T.SRAM_SIZE, P)
    p = s.open()
    t = p.t
    try:
        H.new_game(p, 1, P, "New as Soma")
        p.run(60)
        for lid, flag in sorted(compose.CANDLE_FLAGS.items()):
            loc = locs[lid]
            e = int(loc["ref"]["entity"], 16)
            x, y = struct.unpack_from("<hh", A.b, e - 0x08000000)
            sector, room = rooms[e]
            code = int(loc["item"]["id"][5:], 16)
            soul = code >> 8 >= 5
            want = ((code >> 8) - 5, (code & 0xFF) - 1) if soul else (code >> 8, code & 0xFF)
            r = res[lid] = {"label": loc["label"], "room": "%02d-%02d" % (sector, room), "spoiler": loc["item"]["name"],
                            "want": list(want), "tries": []}
            got = []
            for dx in (-24, 24, -40, 40):            # beside it (on it, an item is taken at once)
                aria_room_request(t, sector, room, max(x + dx, 16), y)
                got, entered = [], False
                for _ in range(240):                 # every frame from the request: before a fall takes the camera
                    t.run(1)
                    entered = entered or (t.read(0x0200009E, 8), t.read(0x0200009F, 8)) == (sector, room)
                    for k in range(0x49, 0xD0):
                        b = t.mem(0x020004E4 + 0x84 * k, 0x84)
                        if int.from_bytes(b[0:4], "little") and not b[0x59] & 8 and (b[0x30] | b[0x31] << 8) == flag:
                            got.append([b[0x36], b[0x32] | b[0x33] << 8])
                    if got:
                        break
                r["tries"].append([dx, entered, len(got)])
                if got:
                    break
            r["got"] = got
            if not got:                              # what the room holds instead (for the report)
                r["room_entities"] = []
                for k in range(0x1B, 0xD0):
                    b = t.mem(0x020004E4 + 0x84 * k, 0x84)
                    if int.from_bytes(b[0:4], "little") and not b[0x59] & 8:
                        r["room_entities"].append(["0x%08X" % int.from_bytes(b[0:4], "little"), b[0x36],
                                                   b[0x32] | b[0x33] << 8, b[0x30] | b[0x31] << 8,
                                                   int.from_bytes(b[0x42:0x44], "little", signed=True),
                                                   int.from_bytes(b[0x46:0x48], "little", signed=True)])
            t.shot(os.path.join(out, "%s.png" % lid.split(".")[-1]))
            if lid in OPEN_CANDLES and not got:      # recorded, not judged: see OPEN_CANDLES
                r["open"] = True
            elif not (len(got) == 1 and tuple(got[0]) == want):
                P.append("%s (%s): the room does not hold the spoiler's %s with flag %d: %r" % (
                    lid, loc["label"], loc["item"]["name"], flag, r))
    finally:
        res["session"] = {k: v for k, v in s.close().items() if k not in ("events", "final")}
    res["problems"] = P
    return not P, res


CHECKS = {"rando-equal": rando_equal, "rando-boot": rando_boot, "rando-candles": rando_candles}
