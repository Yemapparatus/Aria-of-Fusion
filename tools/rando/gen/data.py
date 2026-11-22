"""The one loader of the generator's data. Every data file has a logical name; the CLI reads them from the
repository (load_dir), and a web page passes the same files' texts in (load_texts), so both see the same bytes and
the same data version.
"""
import hashlib
import json
import os

GENERATOR = "aof-rando r1.0"   # the generator's own version: part of the data version (code changes change seeds)

# logical name -> path from the repository root
FILES = {
    "pool": "tools/rando/gen/data/pool.json",
    "stub_ends": "tools/rando/gen/data/stub-ends.json",
    "mars_locations": "third_party/mars/mf-locations.json",
    "fuse_defs": "third_party/fuse-logic/logic-defs-b.txt",
    "fuse_items": "third_party/fuse-logic/items.json",
}
OPTIONAL = {
    "graph": None,        # lane L's graph document (aof-logic/1); when given it replaces the stub graph
}


class DataError(ValueError):
    pass


class Data:
    """The data files' texts by logical name, their parsed forms, and the data version (a hash of the generator's
    version and the texts)."""

    def __init__(self, texts):
        missing = sorted(set(FILES) - set(texts))
        if missing:
            raise DataError("data files missing: %s" % ", ".join(missing))
        unknown = sorted(set(texts) - set(FILES) - set(OPTIONAL))
        if unknown:
            raise DataError("unknown data files: %s" % ", ".join(unknown))
        self.texts = dict(texts)
        h = hashlib.sha256(GENERATOR.encode() + b"\0")
        for name in sorted(self.texts):
            t = self.texts[name].encode("utf-8")
            h.update(name.encode() + b"\0" + len(t).to_bytes(8, "big") + t)
        self.version = h.hexdigest()[:16]
        self._json = {}

    @property
    def tag(self):
        """The data version's first four hex digits, carried in the seed code."""
        return self.version[:4]

    def json(self, name):
        if name not in self._json:
            self._json[name] = json.loads(self.texts[name])
        return self._json[name]

    def text(self, name):
        return self.texts[name]

    def has(self, name):
        return name in self.texts


def load_texts(texts):
    return Data(texts)


def repo_root():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def load_dir(root=None, graph_path=None):
    root = root or repo_root()
    texts = {}
    for name, rel in FILES.items():
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            texts[name] = f.read()
    if graph_path:
        with open(graph_path, encoding="utf-8") as f:
            texts["graph"] = f.read()
    return Data(texts)
