"""The one loader of the generator's data. Every data file has a logical name; the CLI reads them from the
repository (load_dir), and a web page passes the same files' texts in (load_texts), so both see the same bytes and
the same data version. Lane L's documents ("logic:KEY", rando.logic.world FILES) go to its load_world as docs.
"""
import hashlib
import json
import os

GENERATOR = "aof-rando r1.5"   # the generator's own version: part of the data version (code changes change seeds)

# logical name -> path from the repository root
FILES = {
    "pool": "tools/rando/gen/data/pool.json",
    "patcher": "tools/rando/gen/data/patcher.json",     # R2 lane P: locations the patcher cannot hold yet
    "crossing_ends": "tools/rando/gen/data/crossing-ends.json",
    "logic:fusion": "third_party/randovania-fusion/fusion-graph.json",
    "logic:aria": "third_party/fuse-logic/aria-graph.json",
    "logic:caps": "tools/rando/logic/data/capabilities.json",
    "logic:saves": "tools/rando/logic/data/aria-saves.json",
    "logic:crossings_fusion": "crossings/fusion.json",
    "logic:crossings_aria": "crossings/aria.json",
    "logic:drops": "tools/rando/logic/data/aria-drops.json",
    "logic:enemy_names": "tools/rando/logic/data/aria-enemy-names.json",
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
        unknown = sorted(set(texts) - set(FILES))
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

    def logic_docs(self):
        """Lane L's documents by its FILES keys, parsed (load_world's docs; it does not change them)."""
        return {k.split(":", 1)[1]: self.json(k) for k in FILES if k.startswith("logic:")}


def load_texts(texts):
    return Data(texts)


def repo_root():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def load_dir(root=None):
    root = root or repo_root()
    texts = {}
    for name, rel in FILES.items():
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            texts[name] = f.read()
    return Data(texts)
