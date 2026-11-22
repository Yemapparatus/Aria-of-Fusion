"""The crossing ends as data, so lane X's link generator (tools/world_links.py gen_options) runs without a ROM (the web
page): `world(doc)` builds world_links' World from tools/rando/gen/data/crossing-ends.json, which the build-time
script make_crossing_ends.py writes from the ROM-derived connector inventory (names and numbers only, scanned
against both ROMs before it is committed).
"""


def wl():
    """Lane X's tools/world_links.py (its link generator needs no file once given the World below)."""
    try:
        from ... import world_links as WL          # python3 -m tools.rando: tools is the package
    except (ImportError, ValueError):
        import world_links as WL                   # tools/ on the path (the tests, the web page's bundle)
    return WL


def _tuple(v):
    return tuple(v) if isinstance(v, list) else v


def world(doc):
    """world_links' World from the data file's document."""
    table = {}
    for e in doc["ends"]:
        e = dict(e)
        e["key"] = _tuple(e["key"])
        if e.get("partner") is not None:
            e["partner"] = _tuple(e["partner"])
        table[e["key"]] = e
    by_ref = {(kind, ref): _tuple(key) for kind, ref, key in doc["by_ref"]}
    return wl().World(None, table=table, by_ref=by_ref)
