"""Hammer in 05-07 (lane X2, batch 15; the lead, 2026-11-26: "Yes, with his normal endgame shop option";
src/aria/ship.c hammer(), src/aria/hammer.s, docs/design/m14-ship-garden.md 7). The ship-garden image (the playtest
mode's, MARS base, one pool), New at the landing's arrival, Stay; then:

hammer-garden-HERO  D drawn: Aria's special object 0x20 with scene 26 (his talk and shop) at x 64 in 05-07, his
                    entries in OAM in palette row 11, his graphics in Aria's slots 6-7;
                    T his lines: walked to him, UP: his talk begins (the scene leaves its waiting state);
                    S his shop: A opens it (the menu state 9) with pool 2, the endgame stock (gEwramData+0x430);
                    B Soma: buying the list's first item takes its price from his gold and puts one in his inventory;
                      Samus (vanilla: Soma's gold and inventory, the coordinating session's choice): out of the shop
                      she is back in play, drawn, the ship drawn.
hammer-pool         a fresh game (New as Soma at 00-00's right door, no story flag but the start's), flag 0x2E poked
                    (Hammer met) and 00-00 entered again: his shop there opens with pool 0, as vanilla's.

Mutations (HAMMER_GARDEN_MUTATE): nohammer (ARIA_MUT_HAMMER_NONE: not made) breaks D (the rest is not reached); nopool
(ARIA_MUT_HAMMER_POOL: the vanilla choice in 05-07) breaks S; poor (the check's own: his gold 0 before buying) breaks
B; anypool (ARIA_MUT_HAMMER_POOL_ANY: pool 2 in every room) breaks hammer-pool.
"""
import json
import os
import struct

from . import _common as C
from . import adventure_play as AP
from . import ship_garden as G

import sram_trace as T  # noqa: E402

A_MENU = 0x02000064
POOL = 0x02000430                     # the shop's pool byte (sub_08067310: gEwramData+0x60 +0x3D0)
GOLD = 0x02013290                     # Soma's currentGold
INVENTORY = (0x02013294, 0x02013308 + 0x14)   # items, weapons, armour, accessories (cvaos ewram.h)
FLAGS_20_3F = 0x02000340              # event flags 0x20-0x3F (gEwramData+0x33C, word 1)
OBJECT20_UPDATE = 0x0885B511          # Object20Update (vanilla 0x0805B510) in the image
HAMMER_X = 64
MUTATIONS = {"nohammer": "ARIA_MUT_HAMMER_NONE", "nopool": "ARIA_MUT_HAMMER_POOL", "poor": None,
             "anypool": "ARIA_MUT_HAMMER_POOL_ANY"}


def _mutation():
    m = os.environ.get("HAMMER_GARDEN_MUTATE", "")
    if m and m not in MUTATIONS:
        raise ValueError("HAMMER_GARDEN_MUTATE must be one of %s" % ", ".join(MUTATIONS))
    return m


def image(mut, start=None):
    opts = G.SS.mode_opts()
    opts.update(start_arrival_samus=start or "aria:ship-landing", start_arrival_soma=start or "aria:ship-landing",
                one_pool=True, soma_pickups="seeds/soma-pickups.json")
    if mut and MUTATIONS[mut]:
        opts["defines"] = {MUTATIONS[mut]: 1}
    return C.build_variant("hammer-garden" + ("-00" if start else "") + ("-mut-" + mut if mut and MUTATIONS[mut] else ""),
                           units="all", front_end=True, hero_screen=True, hero_units=True, **opts)


def hammers(t):
    """Aria's live object-0x20 entities with scene 26: [(slot, state, x, y)]."""
    ents = t.mem(0x020004E4, 0xE0 * 0x84)
    out = []
    for i in range(0xE0):
        e = bytes(ents[i * 0x84:(i + 1) * 0x84])
        if struct.unpack_from("<I", e, 0)[0] == OBJECT20_UPDATE and struct.unpack_from("<h", e, 0x30)[0] == 26:
            out.append((i, e[0xA], struct.unpack_from("<h", e, 0x42)[0], struct.unpack_from("<h", e, 0x46)[0]))
    return out


def his_oam(t, x):
    oam = t.mem(0x07000000, 1024)
    rows = []
    for i in range(128):
        a0, a1, a2 = (oam[8 * i + 2 * k] | oam[8 * i + 2 * k + 1] << 8 for k in range(3))
        if (a0 >> 8) & 3 != 2 and x - 32 <= (a1 & 0x1FF) <= x + 16 and 80 <= (a0 & 0xFF) <= 140 and a2 >> 12 == 11:
            rows.append(a2 & 0x3FF)
    return rows


def inventory(t):
    lo, hi = INVENTORY
    return bytes(t.mem(lo, hi - lo))


def to_him(R, x):
    """Walk left until the hero is just right of him (his talk box is 64 px wide about him)."""
    t, p = R.t, R.p
    p.keys("LEFT")
    for _ in range(240):
        p.run(1)
        if G.sx(t.read(G.PX, 16)) <= x + 16:
            break
    p.keys("none")
    p.run(10)


def talk_and_shop(R, res, him_slot):
    """UP: his talk; A until the shop is up. Returns (talk began, shop opened)."""
    t, p = R.t, R.p
    before = t.read(0x020004E4 + him_slot * 0x84 + 0xA, 8)
    p.press("UP", 2, 20)
    after = t.read(0x020004E4 + him_slot * 0x84 + 0xA, 8)
    talk = after != before or t.read(0x0200042C, 32) & 1
    t.shot(os.path.join(R.out, "T-talk.png"))
    shop = False
    for _ in range(16):
        p.press("A", 2, 40)
        if t.read(A_MENU, 8) == 9:
            p.run(60)
            shop = True
            break
    if shop:
        p.press("A", 2, 60)                     # BUY: the list's setup chooses the pool (measured: not before)
    res["T"] = {"state_before": before, "state_after": after, "talk": bool(talk)}
    return bool(talk), shop


def leave_shop(R):
    t, p = R.t, R.p
    for _ in range(12):
        if t.read(A_MENU, 8) == 1:
            break
        p.press("B", 2, 40)
    p.run(60)


def garden(hero):
    if G._base_skip():
        return G._base_skip()
    mut = _mutation()
    R = G.Run("hammer-garden-" + hero, hero)
    R.mut = mut
    R.res["mutation"] = mut or None
    img, info = image(mut)
    t = T.Tracer(img, os.path.join(R.out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    try:
        AP.wait_screen(R.p)
        AP.choose(R.p, "A", "A", "UP" if hero == "samus" else "DOWN")
        R.res["new"] = AP.launch(R.p, "aria", "New at the landing", [])
        G._landed_and_saved(R)
        R.p.run(10)
        hs = hammers(t)
        tab = t.mem(0x02012FF0, 17 * 8)
        R.res["D"] = d = {"hammers": hs, "oam": his_oam(t, HAMMER_X), "slots": [i for i in range(17) if tab[8 * i] & 1],
                          "flags_20_3f": "0x%08X" % t.read(FLAGS_20_3F)}
        t.shot(os.path.join(R.out, "D-drawn.png"))
        R.want(len(hs) == 1 and hs[0][2] == HAMMER_X and d["oam"] and 6 in d["slots"] and 7 in d["slots"]
               and not t.read(FLAGS_20_3F) & (1 << 14),
               "D: Hammer is not drawn at x 64 in 05-07 with his own graphics, or flag 0x2E outlived his making: %r", d)
        if not hs:
            return R.finish()
        if hero == "soma":
            t.write(GOLD, 32, 0 if mut == "poor" else 50000)
        to_him(R, HAMMER_X)
        talk, shop = talk_and_shop(R, R.res, hs[0][0])
        R.want(talk, "T: UP beside him did not begin his talk: %r", R.res["T"])
        pool = t.read(POOL, 8)
        R.res["S"] = s = {"shop": shop, "pool": pool}
        t.shot(os.path.join(R.out, "S-shop.png"))
        R.want(shop and pool == 2, "S: his shop did not open with pool 2, the endgame stock: %r", s)
        if hero == "soma" and shop:
            gold0, inv0 = t.read(GOLD), inventory(t)
            for k in ("A", "A", "A"):              # (BUY chosen) the first item, its count, yes
                R.p.press(k, 2, 30)
            gold1, inv1 = t.read(GOLD), inventory(t)
            changed = [(i, inv0[i], inv1[i]) for i in range(len(inv0)) if inv0[i] != inv1[i]]
            R.res["B"] = b = {"gold_before": gold0, "gold_after": gold1, "inventory_changed": changed}
            t.shot(os.path.join(R.out, "B-bought.png"))
            R.want(gold1 < gold0 and len(changed) == 1 and changed[0][2] == changed[0][1] + 1,
                   "B: buying did not take his gold and give him one item: %r", b)
        leave_shop(R)
        R.res["after"] = a = {"menu": t.read(A_MENU, 8), "samus": G.is_samus(t), "ship": G.ours_in_oam(t)[0],
                              "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]}
        t.shot(os.path.join(R.out, "after-shop.png"))
        R.want(a["menu"] == 1 and a["samus"] == (hero == "samus") and a["ship"] >= 3 and a["room"] == [5, 7],
               "after: the shop did not let the hero back into play in 05-07 beside the drawn ship: %r", a)
    finally:
        t.close()
    return R.finish()


def pool_00():
    """A fresh game's Hammer in 00-00 sells pool 0, as vanilla's: only 05-07's choice changes."""
    if G._base_skip():
        return G._base_skip()
    mut = _mutation()
    R = G.Run("hammer-pool", "soma")
    R.res["mutation"] = mut or None
    img, info = image(mut, start="aria:castle-corridor-00-00")
    t = T.Tracer(img, os.path.join(R.out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    p = R.p
    try:
        AP.wait_screen(p)
        AP.choose(p, "A", "A", "DOWN")
        R.res["new"] = AP.launch(p, "aria", "New at 00-00's right door", [])
        p.run(30)
        t.write(FLAGS_20_3F, 32, t.read(FLAGS_20_3F) | 1 | 1 << 14)   # the start's flag and "Hammer met" (0x2E)
        room0 = t.read(0x02000088)
        p.keys("RIGHT")                         # through 00-00's door into 00-03 and back: 00-00 made again
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) != room0:
                break
        p.keys("none")
        p.run(60)
        p.keys("LEFT")
        for _ in range(300):
            p.run(1)
            if t.read(0x02000088) == room0 and t.read(A_MENU, 8) == 1:
                break
        p.run(40)
        hs = hammers(t)
        R.res["D"] = {"hammers": hs, "room": [t.read(0x0200009E, 8), t.read(0x0200009F, 8)]}
        R.want(len(hs) == 1 and R.res["D"]["room"] == [0, 0], "D: no Hammer in 00-00 after the flag: %r", R.res["D"])
        if hs:
            p.keys("LEFT")
            for _ in range(400):
                p.run(1)
                now = hammers(t)                # his screen x moves with the camera
                if now and abs(G.sx(t.read(G.PX, 16)) - now[0][2]) <= 20:
                    break
            p.keys("none")
            p.run(10)
            talk, shop = talk_and_shop(R, R.res, hs[0][0])
            R.res["S"] = s = {"talk": talk, "shop": shop, "pool": t.read(POOL, 8)}
            t.shot(os.path.join(R.out, "S-shop-00-00.png"))
            R.want(shop and s["pool"] == 0, "S: 00-00's Hammer in a fresh game did not sell pool 0: %r", s)
    finally:
        t.close()
    return R.finish()


CHECKS = {"hammer-garden-soma": lambda: garden("soma"), "hammer-garden-samus": lambda: garden("samus"),
          "hammer-pool": pool_00}
