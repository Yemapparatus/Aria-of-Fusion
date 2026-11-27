"""The one loader of the generator's data. Every data file has a logical name; the CLI reads them from the
repository (load_dir), and a web page passes the same files' texts in (load_texts), so both see the same bytes and
the same data version. Lane L's documents ("logic:KEY", rando.logic.world FILES) go to its load_world as docs.

The data version also hashes the Python source of everything that decides placements (SOURCES: every .py file of
tools/rando/gen and tools/rando/logic, and tools/world_links.py, which makes the seed's links), read as bytes in sorted
path order from the package's own files (the web page ships them; it imports them). So any change to the fill, the
logic or the link generator changes the data version and every seed code with it, and a code always names the same
placements (the coordinating session, R2 batch 3; this replaces bumping GENERATOR by hand, docs/design/m14-seedspec.md
8.4).

Since R3 (W4, the coordinating session's decision of 2026-11-23) the data version also covers what makes the image
from a SeedSpec: the patcher's own sources (every .py file of tools/rando/patch, and the tools/ modules its patch path
imports, PATCH_FILES) and the release's compiled code bundle, by its file's SHA-256 (load_dir's bundle_sha256; the
command line passes the bundle it patches with, the web page the one it ships). So within a release a seed code always
means the same image, and any change to the code or the patcher gives a new data version, a new tag and a new release
folder (docs/design/m16-web-python.md 10). Without a bundle (the unit tests, a generator run before `make
rando-bundle`) the version is the one without it.
"""
import hashlib
import json
import os

GENERATOR = "aof-rando r1.5"   # the generator's own version: part of the data version (the sources below are too)

# The placement-deciding sources (paths from the repository root): every .py file directly in these directories, and
# these files. Hashed as bytes, in sorted path order, after the data files (Data, source_texts).
SOURCE_DIRS = ("tools/rando/gen", "tools/rando/logic", "tools/rando/patch")
# tools/rando/patch's own imports from tools/ (compose.py, make.py; m16-web-python.md 4's pack holds the same list)
PATCH_FILES = tuple("tools/%s.py" % m for m in ("aria_doors", "bps", "crossings", "layout", "projconfig", "reloc_aria",
                                                "samus_pickups", "soma_pickups", "verify_roms"))
SOURCE_FILES = ("tools/world_links.py",) + PATCH_FILES
DEFAULT_BUNDLE = os.path.join("build", "rando", "bundle", "bundle.json")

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


def _tools_dir():
    """tools/ of this checkout or of the page's files (this file is tools/rando/gen/data.py)."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def source_texts(tools_dir=None):
    """{path from the repository root: bytes} of the placement-deciding sources (SOURCE_DIRS, SOURCE_FILES), read
    from tools_dir (default: the tools/ this module was loaded from)."""
    tools_dir = tools_dir or _tools_dir()
    out = {}
    for d in SOURCE_DIRS:
        sub = d[len("tools/"):]
        for fn in os.listdir(os.path.join(tools_dir, sub)):
            if fn.endswith(".py"):
                out[d + "/" + fn] = None
    for f in SOURCE_FILES:
        out[f] = None
    for rel in out:
        with open(os.path.join(tools_dir, rel[len("tools/"):]), "rb") as fh:
            out[rel] = fh.read()
    return out


class Data:
    """The data files' texts by logical name, their parsed forms, and the data version (a hash of the generator's
    version, the texts and the placement-deciding sources; sources: {path: bytes}, by default source_texts())."""

    def __init__(self, texts, sources=None, bundle_sha256=None):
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
        self.sources = source_texts() if sources is None else dict(sources)
        h.update(b"sources\0")
        for path in sorted(self.sources):
            b = bytes(self.sources[path])
            h.update(path.encode() + b"\0" + len(b).to_bytes(8, "big") + b)
        if os.environ.get("AOF_RANDO_MUTATE") == "bundle_unhashed":    # a unit test's mutation: the bundle left out
            bundle_sha256 = None
        self.bundle_sha256 = bundle_sha256
        h.update(b"bundle\0" + (bundle_sha256 or "").encode())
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


def bundle_hash(path):
    """The SHA-256 of a code bundle's file (hex), or None if there is none at path."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def load_dir(root=None, bundle_sha256=None):
    """The data files of the repository at root; bundle_sha256: the release's code bundle (bundle_hash), if any."""
    root = root or repo_root()
    texts = {}
    for name, rel in FILES.items():
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            texts[name] = f.read()
    return Data(texts, bundle_sha256=bundle_sha256)
