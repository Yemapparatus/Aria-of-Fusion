"""The combined world: both games' logic graphs joined (docs/design/m14-logic.md 2, 7, 8). Pure standard library.

    W = load_world(settings=None, links=None)

loads the vendored graphs (third_party/randovania-fusion/fusion-graph.json, third_party/fuse-logic/aria-graph.json),
our tables (tools/rando/logic/data/: capabilities.json, aria-saves.json) and the crossing ends (crossings/*.json),
joins them with the crossing links given (crossings/links*.json's "links" list; None: no crossing) and, for the
default goal, the combined goal of m14-randomizer.md 6. `docs` may hand the JSON documents in instead of reading files
(the browser).
"""
import json
import math
import os

from . import expr as X

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
FILES = {"fusion": os.path.join(ROOT, "third_party", "randovania-fusion", "fusion-graph.json"),
         "aria": os.path.join(ROOT, "third_party", "fuse-logic", "aria-graph.json"),
         "caps": os.path.join(HERE, "data", "capabilities.json"),
         "saves": os.path.join(HERE, "data", "aria-saves.json"),
         "drops": os.path.join(HERE, "data", "aria-drops.json"),
         "enemy_names": os.path.join(HERE, "data", "aria-enemy-names.json"),
         "crossings_fusion": os.path.join(ROOT, "crossings", "fusion.json"),
         "crossings_aria": os.path.join(ROOT, "crossings", "aria.json")}
HEROES = ("samus", "soma")
WRECK_BEHIND, WRECK_BALL = "aria:TopFloor/Door_3", "aria:TopFloor/17"   # _samus_wave_wreck
MUTATION = os.environ.get("AOF_RANDO_MUTATE", "")     # unit tests' mutations (tools/tests/test_rando_logic.py)
# R2 (lane GF; lane SX's SO-X ending): the souls the SO-X takes from Soma at the end of the mimic fight, until the
# Omega: his red, blue and yellow ones (Fuse's codes 0x5nn, 0x6nn, 0x7nn; items.py ARIA_BASE); his ability souls stay
SOULS_TAKEN = (0x500, 0x800)
# R2 (lane GF; lane SX, m14-sox.md 10.4, check sox-reach): at the end of the mimic fight the blue core X rested on a
# middle platform of the Operations Deck (Fusion's own place, 1056, 896), and the room's doors stay locked until it
# flees, so Soma needed a climb (Fusion's Hi-Jump in his table: Malphas's double jump, or flight). Since lane SX's batch
# 3 (the lead's answer 11, m14-sox.md 12.1, check sox-rest) the core rests low when he owns neither Malphas nor
# Hippogryph, so he reaches it with nothing: the logic asks him nothing for the climb (the integration, R2 batch 3, on
# the coordinating session's word). SOMA_CORE_X_CLIMB is kept only for the mutation core_x_climb (the old rule).
SOMA_CORE_X_CLIMB = "fusion.Hi-Jump"

# Graham's three souls when the seed rolls none: Aria's own (Flame Demon red 43, Giant Bat blue 2, Succubus yellow 6;
# names read from the user's ROM in make_caps' way, codes as Fuse writes them).
VANILLA_GRAHAM_SOULS = ["aria.52c", "aria.602", "aria.707"]
DEFAULTS = {
    "goal": "combined",          # "combined" (m14-randomizer.md 6), "fusion" (Randovania's victory), "aria" (Fuse's)
    "swap": "save_rooms",        # where the other hero may take over: "save_rooms", "anywhere" (the generator's default
                                 # since 2026-11-22; swap_ok's windows refused), "never"
    "graham_souls": VANILLA_GRAHAM_SOULS,
    "metroids": 5,               # Infant Metroids 1..N to find before go mode (Randovania's default: 5)
    "vampire_metroid": "fusion.Vampire Metroid",   # lane V, 2026-11-27: one more, the world's, that go mode needs too
                                 # (the generator places it behind Graham, outside the fill); None: no such Metroid
    "ship_to_castle": True,      # the ship's dialogue: return to the castle (the lead, 2026-11-21)
    "castle_to_ship": True,      # Mina's or Arikado's "Return to the station?" (the playtest modes); Reading
    "resources": {},             # overrides of the games' settings: tricks, misc, flags ({"fusion.trick.WallJump": 2})
    "fusion_damage": {},         # overrides of Randovania's damage block (strictness, energy_per_tank, reductions)
    "ammo": {},                  # overrides of the ammo a pickup gives ({"fusion.MissileTank": 5})
    "aria_pairs": None,          # Fuse's area rando pairs ([[key, key], ...]); None: the castle's own doors
    "drops": True,               # the castle's enemy soul drops as locations (aria.drop.0xNN; the lead, 2026-11-21)
    "energy": "per_edge",        # Samus's damage on the station: "per_edge" (each edge against her full energy) or
                                 # "path" (energy carried along the way, refilled at recharge nodes: Randovania's way)
}

# Fusion's endgame in Randovania's database, and the combined goal's own nodes.
SAX = "fusion:Main Deck/Operations Deck/Event - SA-X"
SAX_HATCH = "fusion:Main Deck/Operations Deck/Beside Operations Room Hatch"
SAX_DOOR = "fusion:Main Deck/Operations Deck/Door to Operations Room"
CONTROLS_DOOR = "fusion:Main Deck/Operations Room/Door to Operations Deck"
CONTROLS = "fusion:Main Deck/Operations Room/Event - Flight Controls"
OMEGA = "fusion:Main Deck/Docking Bay Hangar/Event - Omega Metroid"
VICTORY = "fusion:Main Deck/Docking Bay Hangar/Event - Victory"
SHIP = "fusion:Main Deck/Docking Bay Hangar/Ship"
CASTLE_START = "aria:InnerCorridor/Start"
# Fusion's one-block passages: their crossing ends' names (m2-boundaries-fusion.md 1: md-s2-passage-*, md-s6-passage-*)
# and what passing one asks of a hero (the Morph Ball; Soma's table translates it to his slide or the Giant Bat)
PASSAGE_TAG = "-passage-"
PASSAGE_ITEM = "fusion.MorphBall"
CHAOTIC_DOOR = "aria:Chaotic/Door_1"
GARDEN_DOOR3 = "aria:FloatingGardens/Door_3"
CHAOS_END = "aria:Chaotic/End"


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class WorldError(ValueError):
    pass


class World:
    def __init__(self, docs, settings, links):
        self.settings = dict(DEFAULTS)
        self.settings.update(settings or {})
        self.nodes, self.edges, self.items, self.derived, self.templates = {}, [], {}, {}, {}
        self.locations, self.events, self.values, self.resources = {}, {}, {}, {}
        self.saves, self.after_ponr, self.ends = set(), set(), {}
        self.sources = {}
        for game in ("fusion", "aria"):
            g = docs[game]
            self.sources[game] = g["source"]
            for k, n in g["nodes"].items():
                n = dict(n)
                n["game"] = game
                self.nodes[k] = n
            for e in g["edges"]:
                e = dict(e)
                e["game"] = game
                self.edges.append(e)
            self.items.update(g["items"])
            self.derived.update({k: dict(v) for k, v in g["derived"].items()})
            self.templates.update(g["templates"])
            self.locations.update({k: dict(v) for k, v in g["locations"].items()})
            self.values.update(g["settings"])
            self.resources.update(g.get("resources", {}))
            for ev, ns in g["events"].items():
                self.events.setdefault(ev, []).extend(ns)
        F = docs["fusion"]
        self.damage = dict(F["damage"])
        self.damage.update(self.settings["fusion_damage"])
        self.pickups = F["pickups"]
        for iid, n in self.settings["ammo"].items():
            for d in self.derived.values():
                if iid in d["sum"]:
                    d["sum"] = dict(d["sum"], **{iid: n})
        self.saves.update(F["saves"])
        caps = docs["caps"]
        self.native = caps["native"]
        self.cap_tables = {k: dict(v) for k, v in caps["tables"].items()}
        self.cap_events = {k: dict(v) for k, v in caps["events"].items()}
        self.cap_tricks, self.cap_damage = caps["tricks"], caps["damage"]
        for iid in caps["soma_items"]:
            self.items.setdefault(iid, {"name": iid, "owner": "soma", "max": 1})
        self._soma_gravity()
        self._soma_speed(caps.get("speed_rooms", {}).get("soma@fusion", {}))
        self._soma_morph(caps.get("morph_wet_rooms", {}).get("soma@fusion", []))
        self._soma_height(caps.get("height_edges", {}).get("soma@fusion", {}))
        self._samus_wave_wreck()
        for iid in self.settings["graham_souls"]:
            self.items.setdefault(iid, {"name": iid, "owner": "soma", "max": 1})
        self.values.update(self.settings["resources"])
        self.starts = {"samus": SHIP, "soma": CASTLE_START}
        self.goal = {"combined": "goal.chaos", "fusion": "fusion.event.VictoryEvent",
                     "aria": "aria.event.chaos"}[self.settings["goal"]]
        if self.settings.get("aria_pairs") is not None:
            self._aria_pairs(self.settings["aria_pairs"])
        self._aria_saves(docs["saves"])
        if self.settings["drops"]:
            self._aria_drops(docs["drops"], docs["enemy_names"]["names"])
        self.enemy_names = dict(docs["enemy_names"]["names"])     # enemy id -> DSVEdit's name, all 113
        # Graham: the three souls in Soma's inventory, equipped by whichever hero fights (Samus has his soul menu; the
        # lead, 2026-11-21), so they count for either
        self.templates["aria.tpl.graham_souls"] = X.all_of(*[dict(X.res(i), of="soma")
                                                             for i in self.settings["graham_souls"]])
        self.nodes[CHAOS_END]["event"] = "aria.event.chaos"
        self.events["aria.event.chaos"] = [CHAOS_END]
        if self.settings["goal"] == "combined":
            self._combined_goal(F)
        self._ends(docs["crossings_fusion"], docs["crossings_aria"], F)
        self.links = []
        for L in links or []:
            self._link(L["exit"], L["arrival"])
        self._fold()
        self._locations()
        self._index()

    # ------------------------------------------------------------ building
    def _aria_pairs(self, pairs):
        """Fuse's area rando: the castle's area doors paired as given ([[door key, door key], ...], defs-b's
        `<area>_door_N` keys) instead of vanilla (the Chaotic Realm's pair stays, as in Fuse)."""
        by_key = {v["door_key"]: k for k, v in self.nodes.items() if v.get("door_key")}
        keep = {CHAOTIC_DOOR, GARDEN_DOOR3}
        self._cut(lambda e: e.get("kind") == "pair" and not (e["from"] in keep and e["to"] in keep))
        for a, b in pairs:
            for f, t in ((by_key[a], by_key[b]), (by_key[b], by_key[a])):
                self.edges.append({"from": f, "to": t, "req": True, "game": "aria", "kind": "pair"})

    def _aria_saves(self, doc):
        for room, s in doc["saves"].items():
            if not s:
                continue
            nid = "aria:save/%s" % room
            self.nodes[nid] = {"kind": "save", "game": "aria", "area": self.nodes[s["node"]]["area"], "name": room,
                               "room": room, "save": True}
            self.saves.add(nid)
            for a, b in ((s["node"], nid), (nid, s["node"])):
                self.edges.append({"from": a, "to": b, "req": True, "game": "aria", "kind": "save"})

    def _aria_drops(self, doc, names):
        """The castle's enemy soul drops (aria-drops.json) as locations (the lead, 2026-11-21: every enemy's drop is a
        location, holding any item of either game at Aria's own drop rate for that enemy; either hero's kill gives
        it): one per enemy kind with a soul, its node reached from the Fuse node of every room that places the enemy
        (one way: a drop is no way through). Defeating an ordinary enemy asks nothing more (ASSUMED: Fuse's maps hold
        no enemy); a boss's room is its trigger node, whose edges carry the fight's skill. A drop is `chance`: what it
        holds never counts for the logic (the sweep does not take it), so nothing needed may be put there.
        The lead (2026-11-22, "drops by kind"): the soul drop (`aria.drop.0xNN`, slot "soul") holds only an Aria soul, at
        the soul's chance; the enemy's one or two item drop slots (`aria.drop.0xNN.item1`, `.item2`: those its record
        names an item in) are locations too, holding an item (Aria's or a Samus item), at Aria's own chance of that
        slot. All of an enemy's drops are at its drop node."""
        for eid, d in doc["drops"].items():
            if not d["places"]:
                continue
            nid = "aria:drop/%s" % eid
            srcs = sorted({p["node"] for p in d["places"]})
            self.nodes[nid] = {"kind": "drop", "game": "aria", "area": self.nodes[srcs[0]]["area"], "name": eid}
            for s in srcs:
                self.edges.append({"from": s, "to": nid, "req": True, "game": "aria", "kind": "drop"})
            name = names.get(eid, eid)              # DSVEdit's enemy name (aria-enemy-names.json)
            where = ", ".join(d["areas"])
            common = {"node": nid, "enemy_name": name, "kind": "drop", "enemy": eid, "areas": d["areas"],
                      "rooms": [p["room"] for p in d["places"]], "chance": True}
            if d["soul"]:
                self.locations["aria.drop.%s" % eid] = dict(
                    common, label="%s's soul drop (%s)" % (name, where), slot="soul", vanilla=d["soul"],
                    rarity=d["rarity"], drop_rate=d["rarity"],
                    ref={"engine": "aria", "enemy": eid, "slot": "soul", "soul": d["soul"]})
                self.items.setdefault(d["soul"], {"name": d["soul"], "owner": "soma", "max": 1})
            for it in d.get("items", ()):
                self.locations["aria.drop.%s.item%d" % (eid, it["slot"])] = dict(
                    common, label="%s's item drop %d (%s)" % (name, it["slot"], where), slot="item%d" % it["slot"],
                    vanilla=it.get("item"), drop_rate=it["chance"],
                    own_item={"kind": it["kind"], "name": it["name"], "id": it["item"]} if it.get("item") else None,
                    ref={"engine": "aria", "enemy": eid, "slot": it["slot"]})

    def _soma_gravity(self):
        """The lead (2026-11-23, "Match the game"; src/soma/life.c): Galamoth with Skula stops lava damage, Skula alone
        none of it, and Skula is his way of moving under water. So where Fusion's database asks the Gravity Suit in a
        room of water, Soma is asked his table's "fusion.GravitySuit.water" (Skula) instead; everywhere else (a room
        of lava, or one the database's names and terms cannot tell) the table's "fusion.GravitySuit" (Galamoth with
        Skula: the safe side). A room is lava when one of its edges takes lava damage or its name says lava or fire;
        water when one names an underwater trick or template or the lower water level, its name says water, or it is
        in Sector 4 (AQA). His copy is the edge's "req_by" (edge_req). Counts in self.gravity_split."""
        tab = self.cap_tables.get("soma@fusion", {})
        water_need = tab.get("fusion.GravitySuit.water")
        self.gravity_split = {"lava": 0, "water": 0, "undecided": 0}
        if water_need is None:
            return
        room = lambda n: "/".join(n.split("/")[:2])  # noqa: E731
        signs = {}
        for e in self.edges:
            if e["game"] == "fusion":
                signs.setdefault(room(e["from"]), set()).update(t for _, t in X.terms(e["req"]))
        lava_name = ("Lava", "Magma", "Fire")
        water_name = ("Water", "Reservoir", "Flood", "Aqua", "Oasis", "Pool", "Pump", "Lake")
        water_terms = {"fusion.trick.UnderwaterWallJump", "fusion.event.LowerWaterLevel",
                       "fusion.tpl.Can Kill Tough Underwater Beam-Resistant Enemy"}
        def kind(r):
            sg = signs.get(r, set())
            if "fusion.dmg.LavaDamage" in sg or any(w in r for w in lava_name):
                return "lava"
            if sg & water_terms or any(w in r for w in water_name) or "Sector 4 (AQA)" in r:
                return "water"
            return "undecided"

        self._soma_water(tab, room, kind)
        for e in self.edges:
            if e["game"] != "fusion" or "fusion.GravitySuit" not in {t for _, t in X.terms(e["req"])}:
                continue
            r = room(e["from"])
            k = kind(r)
            if k == "lava":
                self.gravity_split["lava"] += 1
            elif k == "water":
                self.gravity_split["water"] += 1
                if MUTATION != "gravity_all_lava":       # the mutation: every Gravity edge asks the lava side
                    base = e.get("req_by", {}).get("soma", e["req"])    # (over _soma_water's copy)
                    e["req_by"] = dict(e.get("req_by", {}), soma=_swap_res(base, "fusion.GravitySuit", water_need))
            else:
                self.gravity_split["undecided"] += 1

    def _soma_water(self, tab, room, kind):
        """Lane PB (the lead, 2026-11-24: "Giant Ghost shouldn't work underwater in the station without Skula"): where
        Fusion's database asks the Screw Attack in a room of water (_soma_gravity's rule: a room is water when one of
        its edges names an underwater trick or template or the lower water level, its name says water, or it is in
        Sector 4, and not lava), Soma is asked his table's "fusion.ScrewAttack.water" (the Giant Ghost and Skula). His
        copy is the edge's "req_by", under the Gravity split's. Counts in self.screw_split."""
        need = tab.get("fusion.ScrewAttack.water")
        self.screw_split = {"water": 0, "dry": 0}
        if need is None:
            return
        for e in self.edges:
            if e["game"] != "fusion" or "fusion.ScrewAttack" not in {t for _, t in X.terms(e["req"])}:
                continue
            if kind(room(e["from"])) == "water" and MUTATION != "screw_water_dry":   # the mutation: no water rule
                self.screw_split["water"] += 1
                base = e.get("req_by", {}).get("soma", e["req"])
                e["req_by"] = dict(e.get("req_by", {}), soma=_swap_res(base, "fusion.ScrewAttack", need))
            else:
                self.screw_split["dry"] += 1

    def _soma_morph(self, rooms):
        """Lane PB, batch 15 (the lead, 2026-11-26: "Logic should count bat"): the table's "fusion.MorphBall" is his
        slide or the Giant Bat's form. The bat flies in a liquid only with Skula (src/soma/combat.c guard_step), so
        where Fusion's database asks the Morph Ball in a room whose one-block passages lie in its liquid
        (capabilities.json "morph_wet_rooms": make_caps.py from tools/soma_logic.py wet_passage_rooms) he is asked the
        table's "fusion.MorphBall.wet" (Skeleton Blaze, or the Giant Bat with Skula). The room is the edge's start
        node's. His copy is the edge's "req_by", over the other splits'. Counts in self.morph_split."""
        tab = self.cap_tables.get("soma@fusion", {})
        self.morph_split = {"wet": 0, "dry": 0}
        self.morph_wet_rooms = wet = set(rooms)
        need = tab.get("fusion.MorphBall.wet")
        if need is None:
            return
        for e in self.edges:
            if e["game"] != "fusion" or "fusion.MorphBall" not in {t for _, t in X.terms(e["req"])}:
                continue
            n = self.nodes.get(e["from"], {})
            here = {"%d/%d" % (n["area_id"], r) for r in n.get("rooms", ())} if "area_id" in n else set()
            if here & wet and MUTATION != "morph_wet_dry":          # the mutation: the bat needs no Skula there
                self.morph_split["wet"] += 1
                mine = e.get("req_by", {}).get("soma", e["req"])
                e["req_by"] = dict(e.get("req_by", {}), soma=_swap_res(mine, "fusion.MorphBall", need))
            else:
                self.morph_split["dry"] += 1

    def _soma_height(self, heights):
        """Lane PB (the lead's playtest, 2026-11-24: "Soma can't reach Arachnus as he can't jump high enough to make it
        through the first half of his room"). Fusion's database asks nothing for what Samus's base jump climbs, and a
        requirement of nothing stays nothing through the table. The edges whose height his own base jump and ledge
        grab do not climb (make_heights.py, in capabilities.json "height_edges": INFERRED from tools/soma_logic.py's
        model of his moves in each room) ask him also the table's "fusion.Hi-Jump" ("hi": Malphas, the Giant Bat or
        Hippogryph) or "fusion.SpaceJump" ("fly": the Giant Bat or Hippogryph; also an edge the model could not place);
        "none" (the model does not pass it even with his height) is Samus's only. His copy is the edge's "req_by", over
        the other splits'. Counts in self.height_split."""
        tab = self.cap_tables.get("soma@fusion", {})
        need = {"hi": tab.get("fusion.Hi-Jump"), "fly": tab.get("fusion.SpaceJump"), "none": False}
        self.height_split = {"hi": 0, "fly": 0, "none": 0}
        if not heights or None in need.values() or MUTATION == "height_none":     # the mutation: no height asked
            return
        for e in self.edges:
            k = heights.get("%s|%s" % (e["from"], e["to"])) if e["game"] == "fusion" else None
            if k not in need:
                continue
            self.height_split[k] += 1
            base = e.get("req_by", {}).get("soma", e["req"])
            # "none": beyond the model even with his height (the coordinating session, 2026-11-24: Samus's only)
            e["req_by"] = dict(e.get("req_by", {}), soma=False if k == "none" else X.all_of(base, need[k]))

    def _soma_speed(self, rooms):
        """The lead (2026-11-23): "Hippogryph should be logically required for vertical speed booster blocks". Where
        Fusion's database asks the Speed Booster in a room whose Speed Booster blocks are all struck from straight
        below (make_caps.py SPEED_ROOMS, by Fusion area/room), Soma is asked the table's "fusion.SpeedBooster.below"
        (Hippogryph) instead of Black Panther; in a room with blocks of both kinds "fusion.SpeedBooster.both" (both
        souls: the safe side); elsewhere (blocks beside him only, or none) the table's row, Black Panther. The room is
        the edge's start node's (its "rooms" in its area). His copy is the edge's "req_by", over the Gravity split's.
        Counts in self.speed_split."""
        tab = self.cap_tables.get("soma@fusion", {})
        self.speed_split = {"below": 0, "both": 0, "beside": 0, "none": 0}
        if "fusion.SpeedBooster.below" not in tab:
            return
        below, beside = set(rooms.get("below", ())), set(rooms.get("beside", ()))
        for e in self.edges:
            if e["game"] != "fusion" or "fusion.SpeedBooster" not in {t for _, t in X.terms(e["req"])}:
                continue
            n = self.nodes.get(e["from"], {})
            here = {"%d/%d" % (n["area_id"], r) for r in n.get("rooms", ())} if "area_id" in n else set()
            k = ("both" if here & beside else "below") if here & below else "beside" if here & beside else "none"
            self.speed_split[k] += 1
            if k in ("below", "both") and MUTATION != "speed_all_beside":   # the mutation: Black Panther everywhere
                mine = e.get("req_by", {}).get("soma", e["req"])
                e["req_by"] = dict(e.get("req_by", {}), soma=_swap_res(mine, "fusion.SpeedBooster",
                                                                      tab["fusion.SpeedBooster." + k]))

    def _samus_wave_wreck(self):
        """The lead (2026-11-23): "Samus wave beam should allow breaking the top floor dead end wrecking ball from
        behind, ensure the logic accounts for this". Fuse's Top Floor: the wall the wrecking ball breaks stands between
        its door to the Clock Tower (Door_3) and the ball's side (17), and both ways ask aria.event.top_wreck (the ball
        broke it), so arriving by Door_3 with the wall standing is a dead end. Samus's Wave Beam goes through the wall
        to the ball and swings it into the wall from there (lane PA, src/samus/candles.c BALL_WIN; the emulator check
        samus-balls-behind-mars-demo; m15-playtest-castle.md 4a), so for her the way from Door_3 to 17 asks the event
        or fusion.WaveBeam (her copy, the edge's "req_by"). Mutation wave_wreck_off: no such copy."""
        if MUTATION == "wave_wreck_off":
            return
        for e in self.edges:
            if (e["from"], e["to"]) == (WRECK_BEHIND, WRECK_BALL):
                mine = e.get("req_by", {}).get("samus", e["req"])
                e["req_by"] = dict(e.get("req_by", {}), samus=X.any_of(mine, X.res("fusion.WaveBeam")))
                return
        raise WorldError("the Top Floor has no edge %s -> %s" % (WRECK_BEHIND, WRECK_BALL))

    def _cut(self, pred):
        self.edges = [e for e in self.edges if not pred(e)]

    def _combined_goal(self, F):
        """m14-randomizer.md 6: Graham (with the rolled souls) and every Metroid, in either order, open go mode (the
        mimic, SA-X or SO-X); the destruct sequence (Flight Controls) is the point of no return; then the Omega, the
        ship, the flight to the room before Julius (sealed until then), Julius, the Chaotic Realm, Chaos."""
        n = self.settings["metroids"]
        need = [X.res("fusion.Infant Metroid %d" % i) for i in range(1, n + 1)]
        vm = self.settings["vampire_metroid"]
        if vm:        # lane V (the lead, 2026-11-27): the vampire Metroid behind Graham counts with the scattered ones
            self.items.setdefault(vm, {"name": vm.split(".", 1)[1], "owner": "world", "max": 1})
            if MUTATION != "vampire_uncounted":     # the mutation: go mode on the scattered ones alone, as before
                need.append(X.res(vm))
        self.templates["goal.metroids"] = X.all_of(*need)
        self.templates["fusion.tpl.All Infants Collected"] = {"t": "goal.metroids"}
        self.templates["goal.graham"] = X.res("aria.event.grahm_beat")
        self.templates["goal.go_mode"] = X.all_of({"t": "goal.graham"}, {"t": "goal.metroids"})
        for e in self.edges:
            if e["to"] == SAX:
                e["gate"] = {"t": "goal.go_mode"}        # kept when a hero's boss need replaces the fight's own
        omega = [e for e in self.edges if e["to"] == OMEGA and e["from"] != OMEGA]
        omega_req = X.any_of(*[e["req"] for e in omega]) if omega else True
        # the Fusion finale moves into the goal's own nodes; nothing leads back from the destruct sequence
        self._cut(lambda e: e["to"] in (OMEGA, VICTORY) or e["from"] in (OMEGA, VICTORY, CONTROLS))
        self._mimic_route()
        # the room before Julius is sealed: the way from the Floating Garden to the Chaotic Realm is cut
        self._cut(lambda e: (e["from"], e["to"]) in ((GARDEN_DOOR3, CHAOTIC_DOOR), (CHAOTIC_DOOR, GARDEN_DOOR3)))
        G = {"goal:escape": {"name": "escape"}, "goal:omega": {"name": "Omega Metroid", "event":
             "fusion.event.OmegaMetroid"}, "goal:ship": {"name": "the gunship after the Omega", "save": True},
             "goal:before-julius": {"name": "the room before Julius (the ship lands)"},
             "goal:julius": {"name": "Julius", "event": "goal.julius"}}
        for k, v in G.items():
            v = dict(v, kind="goal", game="fusion" if k in ("goal:escape", "goal:omega", "goal:ship") else "aria")
            self.nodes[k] = v
        self.nodes[CONTROLS]["event"] = "fusion.event.Controls"
        self.nodes[CHAOS_END]["event"] = "goal.chaos"
        self.events["goal.chaos"] = [CHAOS_END]
        self.events["goal.julius"] = ["goal:julius"]
        self.events["fusion.event.OmegaMetroid"] = ["goal:omega"]
        self.edges.append({"from": CONTROLS, "to": "goal:escape", "req": True, "game": "fusion", "kind": "goal",
                           "souls_taken": ("soma",)})
        for a, b, req, game in (("goal:escape", "goal:omega", omega_req, "fusion"),
                                ("goal:omega", "goal:ship", True, "fusion"),
                                ("goal:ship", "goal:before-julius", True, "fusion"),
                                ("goal:before-julius", "goal:julius", True, "aria"),
                                ("goal:julius", CHAOTIC_DOOR, True, "aria")):
            self.edges.append({"from": a, "to": b, "req": req, "game": game, "kind": "goal"})
        self.saves.add("goal:ship")
        self.after_ponr = {SAX, CONTROLS} | set(G) | {k for k, v in self.nodes.items() if v.get("area") == "Chaotic"}
        if self.settings["ship_to_castle"]:
            self.edges.append({"from": SHIP, "to": CASTLE_START, "req": True, "game": "fusion", "kind": "ship"})
        if self.settings["castle_to_ship"]:
            self.edges.append({"from": CASTLE_START, "to": SHIP, "req": True, "game": "aria", "kind": "ship"})

    def _mimic_route(self):
        """Round R2 (lane GF, docs/design/m14-goal-station.md 7; lane SX's SO-X ending, m14-sox.md): at the end of the
        mimic fight the SO-X takes Soma's red, blue and yellow souls until the Omega, so the way from the mimic fight to
        the destruct sequence must not need them. The mimic fight is the logic's point of no return now (its edge
        "ponr": the sweep fights it only when everything before it is reached), and its way to the Flight Controls is
        one edge from the fight's node, whose requirement is the room's own chain (the hatch, the SA-X's event, the
        Operations Room's door), passed by Soma without those souls ("souls_taken"; edge_cost). The Operations Room is
        reached only that way (its other edges cut), and nothing but the finale's nodes is walked after the fight, so no
        swap and no pickup is counted between the fight and the destruct sequence (both allowed in play: the logic asks
        less of a seed than the game allows). The Omega's own fight is left as Randovania has it: the SO-X gives the
        souls back during it (lane SX's design).
        The lead, 2026-11-22: "You shouldn't be able to swap characters between the SA-X/SO-X and Omega fights": the
        hero who fights the mimic is the hero at the Omega. The sweep's phase after the point of no return walks only
        the finale's nodes, whose first save is the ship after the Omega (goal:ship), so no swap is counted between
        the two fights (unit test test_mimic_fighter_fights_the_omega; mutation mimic_swap: a swap at the fight).
        The core X the fight leaves rests low when Soma cannot climb (lane SX, sox-rest), so the edge asks him nothing
        for it (unit test test_soma_reaches_the_core_x; mutation core_x_climb: the old climb rule, SOMA_CORE_X_CLIMB as
        his "hero_req", asked again)."""
        chain = []
        for a, b in ((SAX, SAX_HATCH), (SAX_HATCH, SAX_DOOR), (SAX_DOOR, CONTROLS_DOOR), (CONTROLS_DOOR, CONTROLS)):
            e = next((e for e in self.edges if e["from"] == a and e["to"] == b), None)
            if e is None:
                raise WorldError("the mimic's way to the Flight Controls has no edge %s -> %s" % (a, b))
            chain.append(e["req"])
        self._cut(lambda e: e["from"] in (SAX, CONTROLS_DOOR) or e["to"] in (CONTROLS_DOOR, CONTROLS)
                  or (e["from"], e["to"]) == (SAX_HATCH, SAX_DOOR))
        for e in self.edges:
            if e["to"] == SAX:
                e["ponr"] = True
        route = {"from": SAX, "to": CONTROLS, "req": X.all_of(*chain), "game": "fusion", "kind": "goal",
                 "souls_taken": ("soma",)}
        if MUTATION == "core_x_climb":        # the mutation: Soma's climb to the core X asked again (before SX's rest)
            route["hero_req"] = {"soma": X.res(SOMA_CORE_X_CLIMB)}
        self.edges.append(route)
        if MUTATION == "mimic_swap":          # the mutation: the other hero may take over at the mimic's fight
            self.saves.add(SAX)

    def _ends(self, cf, ca, F):
        """Each crossing end (crossings/*.json) placed on a node: Fusion's by its door (Randovania's dock node with
        that door index), Aria's on Fuse's door node of its transition room ('far': the end whose door is that
        Fuse door's own record, leading to the partner area; 'near': the room's other end, leading into the area).
        Round R2 (lane X2; the lead's two-way castle crossings, 2026-11-22): each side of a transition room is one
        boundary with two ends, the room's door (bound-SS-RR-side) and the neighbour's door into the room
        (nbr-SS-RR-side). On the far side the neighbour's door is Fuse's partner door node ('far' too: its own
        record). On the near side Fuse has no node for the neighbour's door (the room is part of the area), so one is
        made here, aria:door/SS-RR-side: the room's node keeps its pair edge, the new node takes every other edge of
        the room's node (the way through the near door into the area, with its requirements), and the two are joined
        by a vanilla 'near' edge each way. Vanilla reachability is unchanged; a link cuts one of those edges."""
        doors = F["doors"]
        for kind in ("exits", "arrivals"):
            for e in cf[kind]:
                key = "%d/%d" % (e["area"], e["door"])
                node = doors.get(key)
                if e["name"] == "md-docking-bay-ship":
                    node = SHIP
                if node:
                    self.ends.setdefault("fusion/" + e["name"], {"game": "fusion", "node": node, "side": "dock"})
        rec = {int(v["record"], 16): k for k, v in self.nodes.items() if v.get("record")}
        arr = {a["name"]: int(a["room"], 16) for a in ca["arrivals"]}
        ex = {e["name"]: int(e["door"], 16) for e in ca["exits"]}
        near = self._near_doors(rec, ex)
        for name in sorted(set(arr) | set(ex)):
            node, side = None, None
            if ex.get(name) in rec:
                node, side = rec[ex[name]], "far"
            elif name in near:
                node, side = near[name], "nbr-near"
            elif name.startswith("nbr-"):
                pass            # a neighbour's door of a room Fuse's graph does not know: no node
            elif name in arr:
                for other in ex:
                    if other != name and arr.get(other) == arr[name] and ex[other] in rec:
                        node, side = rec[ex[other]], "near"
            if name == "castle-corridor-00-00":
                node, side = CASTLE_START, "start"
            if name == "save-room-03-21" and "aria:save/03-21" in self.nodes:
                node, side = "aria:save/03-21", "save"
            if node:
                self.ends["aria/" + name] = {"game": "aria", "node": node, "side": side}

    def _near_doors(self, rec, ex):
        """{nbr end name: its new node} for each transition room's near side (the side whose room door is not a Fuse
        door record), after splitting the room's node (see _ends)."""
        out = {}
        for name, door in sorted(ex.items()):
            if not (name.startswith("bound-") and door in rec):
                continue
            room, side = name[len("bound-"):].rsplit("-", 1)
            other = "right" if side == "left" else "left"
            nbr = "nbr-%s-%s" % (room, other)
            if nbr not in ex or ex[nbr] in rec:
                continue
            tn, nn = rec[door], "aria:door/%s-%s" % (room, other)
            if nn in self.nodes:
                continue
            self.nodes[nn] = {"kind": "door", "game": "aria", "area": self.nodes[tn].get("area"),
                              "name": "%s's door into %s" % (nbr, room), "record": "0x%08X" % ex[nbr],
                              "split_from": tn}
            for e in self.edges:
                if e.get("kind") == "pair":
                    continue
                if e["from"] == tn and e["to"] != tn:
                    e["from"] = nn
                if e["to"] == tn and e["from"] not in (tn, nn):
                    e["to"] = nn
            for a, b in ((tn, nn), (nn, tn)):
                self.edges.append({"from": a, "to": b, "req": True, "game": "aria", "kind": "near"})
            out[nbr] = nn
        return out

    def _link(self, exit_end, arrival_end):
        """One crossing link: leaving through exit_end goes to arrival_end. The exit's vanilla way out is cut: a far
        end's (the room's door to the partner area, or the partner's door into the room) its pair edge; the room's
        near door its near edge into the area's new node; the near neighbour's door its near edge into the room. So a
        boundary linked whole (both its ends, as every seed's table links them) leaves no one-way door. A Fusion
        exit's crossing edge keeps the dock's own requirement (the hatch, or a one-block passage's Morph Ball, which
        Randovania puts on the dock), as leaving through the end still passes that door."""
        if exit_end not in self.ends or arrival_end not in self.ends:
            raise WorldError("no node for crossing end %s or %s" % (exit_end, arrival_end))
        x, a = self.ends[exit_end], self.ends[arrival_end]
        n = x["node"]
        req = True
        if x["game"] == "fusion":
            docks = [e for e in self.edges if e["from"] == n and e.get("kind") == "dock"]
            if docks and len({json.dumps(e["req"], sort_keys=True) for e in docks}) == 1:
                req = docks[0]["req"]
            self._cut(lambda e: e["from"] == n and e.get("kind") == "dock")
        elif x["side"] == "far":
            self._cut(lambda e: e["from"] == n and e.get("kind") == "pair")
        elif x["side"] == "near":
            self._cut(lambda e: e["from"] == n and e.get("kind") == "near")
        elif x["side"] == "nbr-near":
            self._cut(lambda e: e["from"] == n and e.get("kind") == "near")
        game = x["game"]
        if PASSAGE_TAG in exit_end or PASSAGE_TAG in arrival_end:
            # the lead (2026-11-22): a one-block passage is passable for Samus with the Morph Ball, for Soma with his
            # slide (Skeleton Blaze) or the Giant Bat (his capability table's translation of the Morph Ball), and the
            # logic asks exactly that, leaving through one and arriving in one (Soma arrives crouched in the tunnel)
            req = X.res(PASSAGE_ITEM) if req is True else X.all_of(req, X.res(PASSAGE_ITEM))
            game = "fusion"
        self.edges.append({"from": n, "to": a["node"], "req": req, "game": game, "kind": "crossing",
                           "end": exit_end, "arrival": arrival_end})
        self.links.append((exit_end, arrival_end))

    def _fold(self):
        """Settings are constants of a world: decided in every expression now. What is left names only items,
        events, tricks (a hero's: 0 for the foreign one) and damage, and has no "not" (VERIFIED by a test): the
        requirements are monotone, as an assumed fill needs."""
        const = {k: v for k, v in self.values.items() if ".trick." not in k}
        for e in self.edges:
            e["req"] = X.fold(e["req"], const)
            if "gate" in e:
                e["gate"] = X.fold(e["gate"], const)
            if "hero_req" in e:
                e["hero_req"] = {h: X.fold(r, const) for h, r in e["hero_req"].items()}
        self.templates = {k: X.fold(v, const) for k, v in self.templates.items()}
        for tab in list(self.cap_tables.values()) + list(self.cap_events.values()):
            for k in tab:
                tab[k] = X.fold(tab[k], const)

    def _locations(self):
        """Each location's kind and its ref for the patcher: Fusion's MARS spot (from the converter), the castle's
        room entity record and Fuse's key."""
        for lid, L in self.locations.items():
            if lid.startswith("aria.drop."):
                continue
            if lid.startswith("aria."):
                L["kind"] = "item"
                L["ref"] = {"engine": "aria", "entity": L["entity"], "fuse": L["key"]}
            else:
                L["kind"] = L["category"]
        self.goal_nodes = {"graham": "aria:TopFloor/24", "mimic": SAX, "destruct": CONTROLS,
                           "finale_entry": "goal:escape", "end": CHAOS_END}

    def _index(self):
        self.out = {k: [] for k in self.nodes}
        for i, e in enumerate(self.edges):
            if e["from"] not in self.nodes or e["to"] not in self.nodes:
                raise WorldError("edge with an unknown node: %r" % e)
            e["i"] = i
            self.out[e["from"]].append(e)
        self.event_node = {}
        for ev, ns in self.events.items():
            for n in ns:
                self.event_node[n] = ev
        self.loc_at = {}
        for lid, L in self.locations.items():
            self.loc_at.setdefault(L["node"], []).append(lid)
        self._deps = {}
        self._gated = {}
        self._swap_windows()

    def _swap_windows(self):
        """R2 playtest, lane SW (docs/design/m15-swap-anywhere.md 5; the lead, 2026-11-22: "swap anywhere", asked for
        from the pause menu; the refusals confirmed the same day): with the rule "anywhere" the other hero may take over
        at any node a hero has reached, except
          - from the mimic's defeat to the Omega's (the lead: "You shouldn't be able to swap characters between the
            SA-X/SO-X and Omega fights"): the mimic's node, the Flight Controls and the escape (no_swap);
          - in a boss fight: a node of a Fusion boss's arena while that boss's event is not set (boss_room: node ->
            event; the game refuses the swap while the arena's hatches are locked). The bosses are the events a hero's
            table overrides (capabilities.json "events", soma@fusion). The castle's bosses are their rooms' trigger
            nodes, reached only by the fight, so a castle boss's room asks nothing more here.
          - during an elevator ride (R2 batch 16, lane K; the lead, 2026-11-27: "I swapped characters mid elevator ride
            and got stuck, so forbid that"; the game refuses the swap while Samus's pose is SPOSE_USING_ELEVATOR): a
            ride is one Elevator dock edge, so its two ends (the platforms) take a swap, but the nodes passed only in
            the middle of a ride do not: those of an area whose every node is an Elevator edge's end (ride: the Main
            Elevator Shaft's two nodes, rooms 34 and 43, between the Main Elevator and the Sector Hub).
        Scenes and room transitions are moments, not places: the logic has nothing to refuse for them.
        Mutations: window_swap (the first refusal left out), boss_swap (the second), ride_swap (the third)."""
        self.no_swap = set() if MUTATION == "window_swap" else \
            {n for n in (SAX, CONTROLS, "goal:escape") if n in self.nodes}
        self.ride = set()
        if MUTATION != "ride_swap":
            ends = {e["to"] for e in self.edges if e.get("dock_type") == "Elevator"}
            areas = {}
            for n in self.nodes:
                if n.startswith("fusion:") and n.count("/") == 2:
                    areas.setdefault(n.rsplit("/", 1)[0], []).append(n)
            for ns in areas.values():
                if all(n in ends for n in ns):
                    self.ride.update(ns)
        self.no_swap |= self.ride
        self.boss_room = {}
        if MUTATION == "boss_swap":
            return
        bosses = set()
        for k, ev in self.cap_events.items():
            if k.endswith("@fusion"):
                bosses.update(ev)
        bosses.discard("fusion.event.SA-X")     # the mimic: its window above; its room, a hub, locks only at the fight
        rooms = {}
        for n, ev in self.event_node.items():
            if ev in bosses and n.startswith("fusion:") and n.count("/") == 2:
                rooms[n.rsplit("/", 1)[0] + "/"] = ev
        for n in self.nodes:
            if n.startswith("fusion:") and n.count("/") == 2:
                ev = rooms.get(n.rsplit("/", 1)[0] + "/")
                if ev is not None:
                    self.boss_room[n] = ev

    def swap_ok(self, n, events):
        """Whether the other hero may take over at node n with the rule "anywhere" (_swap_windows)."""
        if n in self.no_swap:
            return False
        ev = self.boss_room.get(n)
        return ev is None or ev in events

    # ------------------------------------------------------------ queries
    def owner(self, rid):
        it = self.items.get(rid)
        if it is not None:
            return it["owner"]
        d = self.derived.get(rid)
        if d is not None:
            return self.items[next(iter(d["sum"]))]["owner"]
        if rid.startswith("aria."):                  # any other Aria item code (weapons, armour, souls...): his
            try:
                int(rid[5:], 16)
                return "soma"
            except ValueError:
                pass
        return None

    def count(self, rid, inv, events):
        if rid in self.values:
            return self.values[rid]
        d = self.derived.get(rid)
        if d is not None:
            # a tank's ammo counts only with its data (the lead, 2026-11-24: "missile tanks without missile launcher,
            # and pb tanks without power bombs, do not let you fire the weapon"); the mutation tank_ammo: it counts
            if d.get("needs") and not inv.get(d["needs"]) and MUTATION != "tank_ammo":
                return 0
            return sum(n * inv.get(k, 0) for k, n in d["sum"].items())
        if rid in events:
            return 1
        return inv.get(rid, 0)

    def energy(self, inv):
        D = self.damage
        return D["starting_energy"] + D["energy_per_tank"] * inv.get(D["tank"], 0)

    def damage_of(self, did, n, inv, events):
        D = self.damage
        suits = sum(1 for s in D["suits"] if inv.get(s))
        base = D["suit_base"][min(suits, len(D["suit_base"]) - 1)]
        mults = [m for (item, q, m) in D["reductions"].get(did, [])
                 if item is None or self.count(item, inv, events) >= q]
        return math.ceil(base * (min(mults) if mults else 1.0) * n * D["strictness"])

    def deps(self, req, hero, game):
        """The resources whose counts can change whether `req` holds for this hero in this game (templates and the
        hero's capabilities followed): {resource id}. Damage adds the energy's items."""
        key = (id(req), hero, game)
        got = self._deps.get(key)
        if got is not None:
            return got
        out, seen = set(), set()
        cap = self.cap_tables.get("%s@%s" % (hero, game), {})

        def walk(e):
            for kind, i in X.terms(e):
                if kind == "r":
                    out.add(i)                       # itself too: an "of" term counts it whoever is in play
                    sub = cap.get(i) if self.owner(i) not in (None, "world", hero) else None
                    if sub is not None and sub is not True and sub is not False:
                        walk(sub)
                    elif i in self.derived:
                        out.update(self.derived[i]["sum"])
                        if self.derived[i].get("needs"):
                            out.add(self.derived[i]["needs"])
                    else:
                        out.add(i)
                elif kind == "dmg":
                    if cap.get(i) not in (None, True, False):   # a damage the table asks of a foreign hero
                        walk(cap[i])
                    out.add(self.damage["tank"])
                    out.update(self.damage["suits"])
                    out.add("fusion.BothSuits")
                elif kind == "t" and i not in seen:
                    seen.add(i)
                    walk(cap.get(i, self.templates[i]) if i in cap else self.templates[i])
        walk(req)
        self._deps[key] = out
        return out

    def edge_req(self, e, hero):
        """The requirement of edge e for this hero: a boss fight's need replaces the edge's own for a hero whose table
        names that event (capabilities.json "events"); the edge's gate, and its "hero_req" for this hero (what only
        that hero needs there: Soma's climb to the core X, _mimic_route), are added."""
        req = e.get("req_by", {}).get(hero, e["req"])     # lane D, 2026-11-23: Soma's copy (_soma_gravity, _speed)
        ev = self.event_node.get(e["to"])
        if ev is not None:
            over = self.cap_events.get("%s@%s" % (hero, e["game"]), {})
            if ev in over:
                req = over[ev]
        extra = [x for x in (e.get("gate"), e.get("hero_req", {}).get(hero)) if x is not None]
        if extra:
            key = (e["i"], hero)
            got = self._gated.get(key)
            if got is None:
                got = self._gated[key] = X.all_of(req, *extra)
            return got
        return req

    def edge_cost(self, e, hero, inv, events):
        """The damage edge e costs this hero (0 for none or where damage is not counted), or None: impassable. On an
        edge with "souls_taken" naming this hero (the way from the mimic fight to the destruct sequence: Soma's red,
        blue and yellow souls taken by the SO-X; _mimic_route) those souls count as not held."""
        if hero in e.get("souls_taken", ()) and MUTATION != "souls_kept":
            inv = {k: n for k, n in inv.items() if not self.taken_soul(k)}
        return X.cost(self.edge_req(e, hero), Ctx(self, hero, e["game"], inv, events))

    def taken_soul(self, rid):
        """One of the souls the SO-X takes (Soma's red, blue and yellow ones), by its Fuse code."""
        if not rid.startswith("aria.") or self.owner(rid) != "soma":
            return False
        try:
            return SOULS_TAKEN[0] <= int(rid[5:], 16) < SOULS_TAKEN[1]
        except ValueError:
            return False

    def counts_energy(self, hero, game):
        return self.native[hero] == game == "fusion"

    def passable(self, e, hero, inv, events, energy=None):
        """Edge e passable for this hero; damage against `energy` (default: full energy, the per-edge model)."""
        c = self.edge_cost(e, hero, inv, events)
        if c is None:
            return False
        if c and self.counts_energy(hero, e["game"]):
            return c < (self.energy(inv) if energy is None else energy)
        return True

    def evaluate(self, req, hero, game, inv=None, events=()):
        """Whether `req` holds for `hero` in `game` with inventory `inv` ({item id: count}) and `events`."""
        return X.holds(req, Ctx(self, hero, game, inv or {}, set(events)))


class Ctx:
    """The expression context for one hero in one game (expr.cost's interface)."""
    __slots__ = ("W", "hero", "game", "inv", "events", "cap", "foreign", "tcache")

    def __init__(self, W, hero, game, inv, events):
        self.W, self.hero, self.game, self.inv, self.events = W, hero, game, inv, events
        self.foreign = W.native[hero] != game
        self.cap = W.cap_tables.get("%s@%s" % (hero, game), {}) if self.foreign else {}

    def count(self, rid):
        if self.foreign and rid.startswith(self.game + ".trick."):
            return self.W.cap_tricks.get("%s@%s" % (self.hero, self.game), 0)
        return self.W.count(rid, self.inv, self.events)

    def capability(self, rid):
        if not self.foreign:
            return None
        if self.W.owner(rid) in (None, "world", self.hero):
            return None
        return self.cap.get(rid, False)

    def template(self, tid):
        if tid in self.cap:
            return self.cap[tid]
        return self.W.templates[tid]

    def damage(self, did, n):
        if self.foreign:
            # lane D, 2026-11-23 ("Match the game"): a damage his soul stops is asked of him (the table's row: heat,
            # cold and the Ice-X are Galamoth); any other damage is not counted for a foreign hero
            need = self.cap.get(did)
            if need is None or need is True or MUTATION == "damage_free":
                return 0
            return 0 if X.cost(need, self) is not None else None
        return self.W.damage_of(did, n, self.inv, self.events)


def _swap_res(e, rid, sub):
    """Expression e with every {"r": rid} term (no count, no "not") replaced by sub."""
    if isinstance(e, dict):
        if e.get("r") == rid and e.get("n", 1) == 1 and not e.get("not"):
            return sub
        return {k: (_swap_res(v, rid, sub) if k in ("and", "or") else v) for k, v in e.items()}
    if isinstance(e, list):
        return [_swap_res(v, rid, sub) for v in e]
    return e


def load_world(settings=None, links=None, docs=None):
    """The combined world. settings: see DEFAULTS. links: a list of {"exit": end, "arrival": end} (crossings/links*.json
    "links"); None: no crossing. docs: the JSON documents by FILES key (default: read from the repository)."""
    d = {}
    for k, path in FILES.items():
        d[k] = (docs or {}).get(k) or _load(path)
    return World(d, settings, links)
