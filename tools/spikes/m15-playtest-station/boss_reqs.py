"""Lane PB (m15-playtest-station.md 9): every Fusion boss event's requirement in the converted graph
(third_party/randovania-fusion/fusion-graph.json, as world.py loads it: Samus's, and Soma's through the capability
table) against Randovania's own database (ref/randovania), converted again here by convert_fusion's own req(): an
edge into an event node whose name is a boss's.

    python3 tools/spikes/m15-playtest-station/boss_reqs.py
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
from rando.logic import load_world  # noqa: E402
from rando.logic import convert_fusion as CF  # noqa: E402

BOSSES = ("Arachnus", "Charge Core-X", "Zazabi", "Serris", "Yakuza", "Nettori", "Wide Core-X", "Nightmare", "Ridley",
          "Omega Metroid", "SA-X", "Mega Core-X", "Varia Core-X", "B.O.X", "X-B.O.X", "Wave Core-X", "Data Core-X",
          "Box")
RDV = os.path.join(TOOLS, "..", "ref", "randovania")


def main():
    W = load_world()
    conv = CF.Converter(os.path.abspath(RDV)) if hasattr(CF, "Converter") else None
    rd = {}
    for f in sorted(glob.glob(os.path.join(RDV, "randovania", "games", "fusion", "logic_database", "*.json"))):
        d = json.load(open(f))
        for an, a in d.get("areas", {}).items():
            for nn, n in a["nodes"].items():
                for tn, q in n.get("connections", {}).items():
                    rd[("fusion:%s/%s/%s" % (d["name"], an, nn), "fusion:%s/%s/%s" % (d["name"], an, tn))] = q
    g = json.load(open(os.path.join(TOOLS, "..", "third_party", "randovania-fusion", "fusion-graph.json")))
    graph = {(x["from"], x["to"]): x["req"] for x in g["edges"]}
    for e in W.edges:
        if e["game"] != "fusion" or "/Event - " not in e["to"]:
            continue
        name = e["to"].split("/Event - ")[1]
        if not any(b.lower().replace(" ", "") in name.lower().replace(" ", "") for b in BOSSES):
            continue
        q = rd.get((e["from"], e["to"]))
        again = conv.req(q) if (conv and q is not None) else None
        ours = graph.get((e["from"], e["to"]))
        same = again is None or json.dumps(again, sort_keys=True) == json.dumps(ours, sort_keys=True)
        print("%s <- %s\n   samus: %s\n   soma:  %s\n   rdv again: %s %s" % (
            e["to"].split("fusion:")[1], e["from"].split("/")[-1], json.dumps(W.edge_req(e, "samus"))[:260],
            json.dumps(W.edge_req(e, "soma"))[:200], json.dumps(again)[:260], "same as the graph file" if same else "DIFFERS from the graph file: %s" % json.dumps(ours)[:200]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
