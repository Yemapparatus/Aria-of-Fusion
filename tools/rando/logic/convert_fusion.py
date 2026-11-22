#!/usr/bin/env python3
"""Randovania's Fusion database to the combined logic graph (docs/design/m14-logic.md 4). A build-time tool.

    python3 tools/rando/logic/convert_fusion.py [RDV_DIR]   # default ref/randovania (git-ignored, pinned clone)

Reads Randovania's game folder `randovania/games/fusion/` (logic_database/*.json, pickup_database, presets) and its
Fusion test layouts (`test/test_files/log_files/fusion/*.rdvgame`), and writes, under third_party/randovania-fusion/:
    fusion-graph.json   the graph: nodes (every database node), edges (every connection and dock), locations,
                        items (the pickups), derived counts (ammo), templates, settings (misc resources, damage)
    test-layouts.json   Randovania's own Fusion test layouts in our ids, with the answer Randovania's resolver test
                        expects for each (test/conftest.py SOLO_RDVGAMES), for tools/tests/test_rando_logic.py
Nothing of the game is in either file: Randovania's data is its contributors' work, GPL-3.0 (THIRD-PARTY.md).
The runtime reads only the JSON (rando.logic.world); this script may be rerun when the pin moves.
"""
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
import projconfig  # noqa: E402
from rando.logic import expr as X  # noqa: E402

OUT_DIR = os.path.join(projconfig.ROOT, "third_party", "randovania-fusion")
PIN = {"url": "https://github.com/randovania/randovania", "release": "v12.0.0",
       "commit": "f6634c913f5783e42a696d7a47acf79ef7994404", "licence": "GPL-3.0"}
DEFAULT_PRESET = "open_sector_hub.rdvpreset"      # game_data.py presets[0]: Randovania's default for Fusion
TRICK_LEVELS = ["disabled", "beginner", "intermediate", "advanced", "expert", "ludicrous"]
# Randovania's resolver test (test/conftest.py SOLO_RDVGAMES at the pin): True = beatable, False = not.
LAYOUT_ANSWERS = {"starter_preset": True, "short_intro": True, "all_hidden_with_nothing": True,
                  "all_hidden_with_random": True, "starting_items": True, "lots_of_random_starting_items": True,
                  "high_lava_dmg": False}
# FusionBootstrap._get_enabled_misc_resources at the pin: BomblessPBs and GeneratorHack always; NerfGerons with the
# balanced Geron option, DoorLockRando and OpenHatchLockRando with door lock rando (both off by default).
MISC_ON = {"BomblessPBs", "GeneratorHack"}
# Randovania's layout migration v40 (randovania/layout/description_migration.py at the pin): Fusion areas renamed
# since the older test layouts were written.
AREA_RENAMES = {"Glass Tube to Sector 5 (ARC)": "Sector 3 (PYR) Westbound Glass Tube",
                "Cargo Hold to Sector 5 (ARC)": "Cargo Hold", "Flooded Airlock to Sector 4 (AQA)": "Flooded Airlock",
                "Ridley Arena": "Neo-Ridley Arena", "Zoro Zig-Zag": "Zig-Zag-Zone"}


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def node_id(region, area, node):
    return "fusion:%s/%s/%s" % (region, area, node)


class Converter:
    def __init__(self, rdv):
        self.rdv = rdv
        self.game = os.path.join(rdv, "randovania", "games", "fusion")
        db = os.path.join(self.game, "logic_database")
        self.header = _json(os.path.join(db, "header.json"))
        self.regions = [_json(os.path.join(db, f)) for f in self.header["regions"]]
        self.pickups = _json(os.path.join(self.game, "pickup_database", "pickup-database.json"))
        self.preset = _json(os.path.join(self.game, "presets", DEFAULT_PRESET))
        rd = self.header["resource_database"]
        self.kind_of = {}
        for kind in ("items", "events", "tricks", "misc", "damage"):
            for name in rd[kind]:
                self.kind_of[(kind, name)] = kind
        self.weak = {(t, w): v for t, d in self.header["dock_type_database"]["types"].items()
                     for w, v in d["items"].items()}

    # ------------------------------------------------------------ requirements
    def rid(self, kind, name):
        return {"items": "fusion.%s", "events": "fusion.event.%s", "tricks": "fusion.trick.%s",
                "misc": "fusion.misc.%s", "damage": "fusion.dmg.%s"}[kind] % name

    def req(self, q):
        t = q["type"]
        if t in ("and", "or"):
            return X.simplify({t: [self.req(i) for i in q["data"]["items"]]})
        if t == "resource":
            d = q["data"]
            if d["type"] == "damage":
                return {"dmg": self.rid("damage", d["name"]), "n": d["amount"]}
            return X.res(self.rid(d["type"], d["name"]), d["amount"], d["negate"])
        if t == "template":
            name = q["data"] if isinstance(q["data"], str) else q["data"]["name"]
            return {"t": "fusion.tpl." + name}
        raise ValueError("requirement type %r not handled" % t)

    # ------------------------------------------------------------ items
    def items(self):
        """The pool's Fusion items: one per pickup kind (Randovania's standard and ammo pickups, the Infant Metroids),
        what each grants, and the counts derived from them (ammo needs its data first: requires_main_item)."""
        rd = self.header["resource_database"]["items"]
        cfg = self.preset["configuration"]
        out, pickup_item = {}, {}
        for name, p in self.pickups["standard_pickups"].items():
            prog = p["progression"]
            iid = "fusion." + prog[0]
            grants = {iid: 1}
            for k, v in (p.get("additional_resources") or {}).items():
                grants["fusion." + k] = v
            st = cfg["standard_pickup_configuration"]["pickups_state"].get(name, {})
            out[iid] = {"name": name, "owner": "world" if prog[0].startswith("L") and prog[0].endswith("Locks")
                        else "samus", "max": rd[prog[0]]["max_capacity"], "grants": grants,
                        "ammo": st.get("included_ammo", [0])[0] if p.get("ammo") else 0}
            pickup_item[name] = iid
        for name, p in self.pickups["ammo_pickups"].items():
            iid = "fusion." + name.replace(" ", "")
            st = cfg["ammo_pickup_configuration"]["pickups_state"][name]
            out[iid] = {"name": name, "owner": "samus", "max": st["pickup_count"], "grants": {},
                        "ammo": st["ammo_count"][0], "ammo_of": "fusion." + p["items"][0],
                        "unlocked_by": "fusion." + p["unlocked_by"]}
            pickup_item[name] = iid
        for i in range(1, 21):
            iid = "fusion.Infant Metroid %d" % i
            out[iid] = {"name": "Infant Metroid %d" % i, "owner": "world", "max": 1, "grants": {iid: 1}}
            pickup_item["Infant Metroid %d" % i] = iid
        out["fusion.Nothing"] = {"name": "Nothing", "owner": "world", "max": 999, "grants": {}}
        pickup_item["Nothing"] = "fusion.Nothing"
        derived = {}
        for iid, it in out.items():
            if it.get("ammo_of"):
                data = it["unlocked_by"]
                d = derived.setdefault(it["ammo_of"], {"needs": data, "sum": {data: out[data]["ammo"]}})
                d["sum"][iid] = it["ammo"]
        derived["fusion.BothSuits"] = {"sum": {"fusion.VariaSuit": 1, "fusion.GravitySuit": 1}}
        for iid, it in out.items():                      # a pickup's own resource stays countable by its id
            it["grants"] = {k: v for k, v in it["grants"].items() if k not in derived}
        return out, derived, pickup_item

    # ------------------------------------------------------------ graph
    def convert(self):
        rd = self.header["resource_database"]
        cfg = self.preset["configuration"]
        items, derived, pickup_item = self.items()
        vanilla = {}
        for name, p in self.pickups["standard_pickups"].items():
            for idx in p.get("original_locations") or []:
                vanilla[idx] = pickup_item[name]
        nodes, edges, locations, doors, saves, events = {}, [], {}, {}, [], {}
        hub_doors = []
        for R in self.regions:
            region, area_id = R["name"], R["extra"]["area_id"]
            for an, A in R["areas"].items():
                for nn, N in A["nodes"].items():
                    nid = node_id(region, an, nn)
                    n = {"kind": N["node_type"], "name": nn, "region": region, "area": an, "area_id": area_id,
                         "rooms": A["extra"].get("room_id", [])}
                    if N.get("heal"):
                        n["heal"] = True
                    if N["node_type"] == "event":
                        ev = "fusion.event." + N["event_name"]
                        n["event"] = ev
                        events.setdefault(ev, []).append(nid)
                    if N["node_type"] == "pickup":
                        lid = "fusion.loc.%d" % N["pickup_index"]
                        n["location"] = lid
                        ex = N["extra"]
                        v = vanilla.get(N["pickup_index"])
                        if v is None:
                            m = re.search(r"\((?:Hidden )?(.*)\)$", nn)
                            v = pickup_item.get(m.group(1)) if m else None
                        L = {"node": nid, "label": "%s - %s" % (an, nn), "category": N["location_category"],
                             "room": [ex.get("area", area_id), ex.get("room", (A["extra"].get("room_id") or [None])[0])],
                             "vanilla": v,
                             "infant_weight": ex.get("infant_weight", 0)}
                        if "blockx" in ex:                  # a tank's block; a major spot has MARS's source name
                            L["block"] = [ex["blockx"], ex["blocky"]]
                        for k in ("source", "boss_hint_name"):
                            if k in ex:
                                L[k] = ex[k]
                        L["rooms"] = A["extra"].get("room_id", [])
                        locations[lid] = L
                    if N.get("grants_on_collect"):
                        raise ValueError("%s grants on collect: not handled" % nid)
                    if nn == "Save Station" or (nn == "Ship" and an == "Docking Bay Hangar"):
                        n["save"] = True
                        saves.append(nid)
                    if N["node_type"] == "dock":
                        n["dock_type"] = N["dock_type"]
                        n["weakness"] = N["default_dock_weakness"]
                        for d in N["extra"].get("door_idx", []):
                            doors["%d/%d" % (area_id, d)] = nid
                        if N["extra"].get("sector_hub_elevator_door"):
                            hub_doors.append(nid)
                        dc = N["default_connection"]
                        if N["override_default_open_requirement"] is not None:
                            r = self.req(N["override_default_open_requirement"])
                        else:
                            r = self.req(self.weak[(N["dock_type"], N["default_dock_weakness"])]["requirement"])
                        if N["dock_type"] == "Door":            # the preset's hatch options (base_patches_factory)
                            opts = []
                            if N["extra"].get("sector_hub_elevator_door"):
                                opts.append(X.res("fusion.setting.unlock_sector_hub"))
                            if A["extra"].get("unlocked_save_recharge_station") or A["extra"].get(
                                    "unlocked_save_recharge_station_no_entrance_rando"):
                                opts.append(X.res("fusion.setting.open_save_recharge_hatches"))
                            if opts:
                                r = X.any_of(r, *opts)
                        edges.append({"from": nid, "to": node_id(dc["region"], dc["area"], dc["node"]), "req": r,
                                      "kind": "dock", "dock_type": N["dock_type"]})
                    nodes[nid] = n
                    for tn, q in N["connections"].items():
                        edges.append({"from": nid, "to": node_id(region, an, tn), "req": self.req(q)})
        # the forced-open hatches every preset gets (base_patches_factory: the 6-hatch limit rooms)
        for region, area, dock in (("Sector 2 (TRO)", "Cathedral", "Door to Ripper Tower"),
                                   ("Sector 2 (TRO)", "Ripper Tower", "Door to Cathedral"),
                                   ("Sector 5 (ARC)", "Arctic Containment", "Door to Ripper Road"),
                                   ("Sector 5 (ARC)", "Ripper Road", "Door to Arctic Containment")):
            nid = node_id(region, area, dock)
            for e in edges:
                if e["from"] == nid and e.get("kind") == "dock":
                    e["req"] = True
        for e in edges:
            if e["to"] not in nodes:
                raise ValueError("edge to an unknown node: %r" % e)
        self.mars_refs(locations)
        templates = {"fusion.tpl." + k: self.req(v["requirement"]) for k, v in rd["requirement_template"].items()}
        resources = {}
        for kind in ("events", "tricks", "misc", "damage"):
            for name, v in rd[kind].items():
                r = {"kind": kind.rstrip("s") if kind != "misc" else "misc", "name": v["long_name"]}
                if kind == "tricks":
                    r["levels"] = self.header["used_trick_levels"].get(name, [])
                resources[self.rid(kind, name)] = r
        settings = {"fusion.misc." + m: (1 if m in MISC_ON else 0) for m in rd["misc"]}
        settings["fusion.setting.unlock_sector_hub"] = 1 if cfg["unlock_sector_hub"] else 0
        settings["fusion.setting.open_save_recharge_hatches"] = 1 if cfg["open_save_recharge_hatches"] else 0
        for t in rd["tricks"]:
            settings["fusion.trick." + t] = 0
        for t, lv in cfg["trick_level"]["specific_levels"].items():
            settings["fusion.trick." + t] = TRICK_LEVELS.index(lv)
        damage = {"strictness": cfg["damage_strictness"], "energy_per_tank": cfg["energy_per_tank"],
                  "starting_energy": cfg["energy_per_tank"] - 1, "tank": "fusion.EnergyTank",
                  "suits": ["fusion.VariaSuit", "fusion.GravitySuit"], "suit_base": [1.0, 0.9, 0.8],
                  "config": {k: cfg[k] for k in ("lava_damage", "acid_damage", "heat_damage", "cold_damage")},
                  "reductions": self.reductions(cfg)}
        sl = self.header["starting_location"]
        return {"format": "aof-logic-graph", "version": 1, "game": "fusion",
                "source": dict(PIN, name="Randovania's Fusion database (randovania/games/fusion)",
                               schema_version=self.header["schema_version"],
                               note="Converted by tools/rando/logic/convert_fusion.py; Randovania's contributors' "
                                    "work under GPL-3.0. Defaults are Randovania's default preset (%s)."
                                    % self.preset["name"]),
                "start": node_id(sl["region"], sl["area"], sl["node"]),
                "victory": self.req(self.header["victory_condition"]),
                "items": items, "derived": derived, "pickups": pickup_item, "resources": resources,
                "templates": templates, "settings": settings, "damage": damage, "nodes": nodes, "edges": edges,
                "locations": locations, "events": events, "saves": saves, "doors": doors}

    def mars_refs(self, locations):
        """Each location's spot in MARS's patcher (its data/locations.json, read from MARS_PATCHER; only the keys are
        written): a major by its source, a minor by area, room and block. Randovania's room for a minor is checked
        against the area's rooms when MARS lists it in another of them (Animorphs Cache: 51 here, 52 in MARS 0.14.1)."""
        cfg = projconfig.load()
        path = os.path.join(projconfig.path(cfg, "MARS_PATCHER"), "src", "mars_patcher", "mf", "data", "locations.json")
        if not os.path.exists(path):
            print("warning: no MARS location list at %s: no refs" % path)
            return
        mars = _json(path)
        majors = {m["source"] for m in mars["major_locations"]}
        minors = {(m["area"], m["room"], m["block_x"], m["block_y"]) for m in mars["minor_locations"]}
        for L in locations.values():
            if "source" in L:
                if L["source"] not in majors:
                    raise ValueError("major %s not in MARS's list" % L["source"])
                L["ref"] = {"engine": "fusion", "mars": "major", "source": L["source"]}
                continue
            a, (bx, by) = L["room"][0], L["block"]
            rooms = [L["room"][1]] + [r for r in L["rooms"] if r != L["room"][1]]
            hit = [r for r in rooms if (a, r, bx, by) in minors]
            if not hit:
                raise ValueError("minor %r not in MARS's list" % L)
            L["ref"] = {"engine": "fusion", "mars": "minor", "area": a, "room": hit[0], "block_x": bx, "block_y": by}

    def reductions(self, cfg):
        """FusionBootstrap.patch_resource_database at the pin, as data: per damage kind, (item or None, quantity,
        multiplier) with the configured strengths; the lowest applicable multiplier times the suits' base."""
        def c(key, default):
            v = cfg.get(key)
            return (v if v is not None else default) / default
        lava, acid, heat, cold = c("lava_damage", 20), c("acid_damage", 60), c("heat_damage", 6), c("cold_damage", 15)
        return {"fusion.dmg.LavaDamage": [[None, 0, lava], ["fusion.VariaSuit", 1, lava / 0.9],
                                          ["fusion.BothSuits", 2, 0.0]],
                "fusion.dmg.AcidDamage": [[None, 0, acid]],
                "fusion.dmg.HeatDamage": [[None, 0, heat], ["fusion.VariaSuit", 1, 0.0]],
                "fusion.dmg.ColdDamage": [[None, 0, cold], ["fusion.VariaSuit", 1, 0.0]]}

    # ------------------------------------------------------------ Randovania's own test layouts
    def layouts(self, graph):
        out = {}
        for path in sorted(glob.glob(os.path.join(self.rdv, "test", "test_files", "log_files", "fusion", "*.rdvgame"))):
            name = os.path.basename(path)[:-len(".rdvgame")]
            d = _json(path)
            gm = d["game_modifications"][0]
            cfg = d["info"]["presets"][0]["configuration"]
            loc_by_label = {}
            for lid, L in graph["locations"].items():
                n = graph["nodes"][L["node"]]
                loc_by_label["%s/%s/%s" % (n["region"], n["area"], n["name"])] = lid
            placement = {}
            if isinstance(gm["locations"], list):           # schema 40 and later
                rows = [(r["node_identifier"]["region"], r["node_identifier"]["area"], r["node_identifier"]["node"],
                         r["pickup"]) for r in gm["locations"]]
            else:
                rows = [(region, key.split("/", 1)[0], key.split("/", 1)[1], pick)
                        for region, locs in gm["locations"].items() for key, pick in locs.items()]
            for region, area, node, pick in rows:
                area = AREA_RENAMES.get(area, area)
                placement[loc_by_label["%s/%s/%s" % (region, area, node)]] = graph["pickups"][pick]
            start = gm["starting_location"].split("/")
            settings = {"fusion.setting.unlock_sector_hub": 1 if cfg.get("unlock_sector_hub") else 0,
                        "fusion.setting.open_save_recharge_hatches": 1 if cfg.get("open_save_recharge_hatches") else 0}
            for t in graph["resources"]:
                if t.startswith("fusion.trick."):
                    settings[t] = 0
            for t, lv in cfg["trick_level"]["specific_levels"].items():
                settings["fusion.trick." + t] = TRICK_LEVELS.index(lv)
            ammo = {}
            for pname, st in cfg["standard_pickup_configuration"]["pickups_state"].items():
                if st.get("included_ammo"):
                    ammo[graph["pickups"][pname]] = st["included_ammo"][0]
            for pname, st in cfg["ammo_pickup_configuration"]["pickups_state"].items():
                ammo[graph["pickups"][pname]] = st["ammo_count"][0]
            out[name] = {"randovania_version": d["info"]["randovania_version"], "beatable": LAYOUT_ANSWERS[name],
                         "start": node_id(start[0], start[1], start[2]),
                         "starting": [graph["pickups"][p] for p in gm["starting_equipment"]["pickups"]],
                         "placement": placement, "settings": settings, "ammo": ammo,
                         "damage": {"strictness": cfg["damage_strictness"], "energy_per_tank": cfg["energy_per_tank"],
                                    "reductions": self.reductions(cfg)}}
        return {"comment": "Randovania's own Fusion test layouts (test/test_files/log_files/fusion at %s %s), in the "
                           "combined graph's ids, with the answer Randovania's resolver test expects for each "
                           "(test/conftest.py SOLO_RDVGAMES). Randovania contributors' work, GPL-3.0. Made by "
                           "tools/rando/logic/convert_fusion.py." % (PIN["release"], PIN["commit"]), "layouts": out}


def rdv_commit(rdv):
    try:
        return subprocess.run(["git", "-C", rdv, "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def write(path, doc):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=None, separators=(",", ":"), sort_keys=False)
        f.write("\n")


def main(argv):
    rdv = argv[1] if len(argv) > 1 else os.path.join(projconfig.ROOT, "ref", "randovania")
    head = rdv_commit(rdv)
    if head != PIN["commit"]:
        print("warning: %s is at %s, not the pinned %s" % (rdv, head, PIN["commit"]))
    c = Converter(rdv)
    g = c.convert()
    os.makedirs(OUT_DIR, exist_ok=True)
    write(os.path.join(OUT_DIR, "fusion-graph.json"), g)
    write(os.path.join(OUT_DIR, "test-layouts.json"), c.layouts(g))
    print("fusion: %d nodes, %d edges, %d locations, %d templates, %d saves -> %s" % (
        len(g["nodes"]), len(g["edges"]), len(g["locations"]), len(g["templates"]), len(g["saves"]),
        os.path.relpath(OUT_DIR, projconfig.ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
