"""The randomizer's Python side in the web page (round R3, lane W2; docs/design/m16-web-python.md).

The page's web worker (web/worker/rando-worker.js) runs this module in Pyodide on the files `make web-pack` packs
(tools/web_pack.py): our tools/rando and the modules its patch path imports, the logic data, MARS's patcher and
frozendict, the release's code bundle and MARS's base patch, unpacked at ROOT with the repository's own relative
paths. A build does what `python3 -m tools.rando patch` does (tools/rando/__main__.py, tools/rando/patch_cli.py), in
the same order and with the same modules, so the page's image is the command line's byte for byte (tools/web_equal.py
checks it): the generator (core.generate) on the seed and the settings, then compose.patch_seed() on the player's ROMs.
No subprocess and no file written; only the packed files are read.

    init(root, bundle=None, base_patch=None, site_packages=None)  -> JSON {dataVersion, dataTag, generator}
    schema()                                                      -> JSON {ok, schema}
    decode(code)                                                  -> JSON {ok, settings, seed, dataVersion} or error
    build(fusion, aria, code=None, settings_json=None, seed=None, progress=None)
                                                                  -> (image bytearray or None, JSON {ok, ...} or error)

Every answer is JSON text (the worker parses it), and an error is {"ok": false, "error": {"kind", "text"[,
"dataVersion"]}}: kind "rom" (not the dump the project is built for), "code" (a seed code or settings that do not
read), "version" (a seed code of another data version; dataVersion is the code's), "internal" (anything else). The
image stays in Python's memory until the worker copies it out (one copy; the worker transfers it to the page).
"""
import hashlib
import json
import os
import random
import sys

NAME = "Metroidvania - Aria of Fusion Randomizer %s.gba"     # tools/rando/patch_cli.py NAME
STATE = {}
JS_SAFE = 2 ** 53 - 1               # Number.MAX_SAFE_INTEGER
RANDOM_SEEDS = 1 << 32              # a seed left out is drawn from 0 to 2^32 - 1


class WebError(Exception):
    def __init__(self, kind, text, **extra):
        super().__init__(text)
        self.kind, self.text, self.extra = kind, text, extra


def _answer(**kw):
    if isinstance(kw.get("seed"), int) and kw["seed"] > JS_SAFE:
        kw["seed"] = str(kw["seed"])        # beyond what a JavaScript number holds exactly: as text
    return json.dumps(dict(ok=True, **kw))


def _error(e):
    if isinstance(e, WebError):
        err = dict(kind=e.kind, text=e.text, **e.extra)
    else:
        err = {"kind": "internal", "text": "%s: %s" % (type(e).__name__, e)}
    return json.dumps({"ok": False, "error": err})


def init(root, bundle=None, base_patch=None, site_packages=None):
    """Put the packed files on sys.path and read what every build needs. root: where the pack is unpacked (the
    repository's layout). bundle, base_patch: the code bundle and MARS's base patch (default: the pack's release/).
    site_packages: the folders holding mars_patcher and frozendict (default: the pack's site-packages/)."""
    root = os.path.abspath(root)
    sys.dont_write_bytecode = True
    for p in list(site_packages or [os.path.join(root, "site-packages")]) + [root]:
        if p not in sys.path:
            sys.path.insert(0, p)
    from tools.rando.gen import data as D
    with open(bundle or os.path.join(root, "release", "bundle.json"), encoding="utf-8") as f:
        STATE["bundle_text"] = f.read()             # parsed afresh for each build, as the command line reads it
    with open(base_patch or os.path.join(root, "release", "m4rs.bps"), "rb") as f:
        STATE["base_patch"] = f.read()
    with open(os.path.join(root, "third_party", "fusecv-relink", "relink-data.json"), "rb") as f:
        STATE["relink"] = f.read()
    STATE["root"] = root
    data = D.load_dir(root)
    STATE["data_version"], STATE["data_tag"] = data.version, data.tag
    return json.dumps({"dataVersion": data.version, "dataTag": data.tag, "generator": D.GENERATOR})


def _fallback_schema(S):
    """The settings as the generator's defaults give them, until the generator has a schema of its own (lane W1 adds
    one: settings.schema(), or a module gen/schema.py with schema())."""
    from tools.rando.gen import items as I
    D = S.DEFAULTS
    return {"source": "fallback", "settings": [
        {"key": "crossings", "label": "Crossings", "kind": "choice", "path": ["crossings", "preset"],
         "choices": ["vanilla", "sectors", "default", "all"], "default": D["crossings"]["preset"]},
        {"key": "metroids", "label": "Infant Metroids", "kind": "int", "min": 0, "max": S.MAX_METROIDS,
         "default": D["metroids"]},
        {"key": "swap", "label": "Swap", "kind": "choice", "choices": list(S.SWAP_RULE), "default": D["swap"]},
        {"key": "starts", "label": "Starting heroes", "kind": "multi", "choices": ["samus", "soma"],
         "default": list(D["starts"])},
        {"key": "chaos_ring", "label": "Chaos Ring", "kind": "choice", "choices": list(I.CHAOS_CHANCES),
         "default": D["chaos_ring"]},
        {"key": "compass", "label": "Compass", "kind": "bool", "default": D["compass"]}],
        "presets": [{"name": "Default", "settings": {}}]}


def schema():
    try:
        from tools.rando.gen import settings as S
        if hasattr(S, "schema"):
            return _answer(schema=S.schema())
        try:
            from tools.rando.gen import schema as SCH
        except ImportError:
            return _answer(schema=_fallback_schema(S))
        return _answer(schema=SCH.schema())
    except Exception as e:      # noqa: BLE001 (every failure goes back to the page in words)
        return _error(e)


def _decode(code):
    from tools.rando.gen import settings as S
    try:
        seed, settings, tag = S.decode(str(code))
    except S.SettingsError as e:
        raise WebError("code", "That seed code does not read: %s." % e)
    if tag != STATE["data_tag"]:
        raise WebError("version", "This seed code was made by another version of the randomizer (data %s; this page "
                       "is data %s). Open it on that version's page." % (tag, STATE["data_tag"]), dataVersion=tag)
    return seed, settings, tag


def decode(code):
    try:
        seed, settings, tag = _decode(code)
        return _answer(settings=settings, seed=seed, dataVersion=tag)
    except Exception as e:      # noqa: BLE001
        return _error(e)


def _bytes(x):
    """The player's file as bytes: a Pyodide JsProxy of a Uint8Array or ArrayBuffer (one copy into Python's memory),
    or any bytes-like object."""
    if hasattr(x, "to_bytes") and not isinstance(x, int):
        return x.to_bytes()
    return bytes(x)


class _Stages:
    """Progress at the patch path's steps, by wrapping its functions for the build's duration (the calls and their
    order unchanged): MARS's writes, the seed's tables, the image."""

    def __init__(self, progress):
        self.progress, self.undo = progress, []

    def report(self, stage, fraction, text):
        if self.progress is not None:
            self.progress(stage, fraction, text)

    def wrap(self, mod, name, fraction, text):
        orig = getattr(mod, name)

        def staged(*a, **k):
            self.report("patch", fraction, text)
            return orig(*a, **k)
        setattr(mod, name, staged)
        self.undo.append((mod, name, orig))

    def __enter__(self):
        from tools.rando.patch import compose, make, mars
        self.wrap(mars, "seeded_base", 0.55, "MARS's writes on the station")
        self.wrap(compose, "sources", 0.70, "The seed's tables")
        self.wrap(make, "make_image", 0.80, "Putting the image together")
        return self

    def __exit__(self, *exc):
        for mod, name, orig in reversed(self.undo):
            setattr(mod, name, orig)


def _build(fusion, aria, code, settings_json, seed, progress):
    from tools.rando.gen import core
    from tools.rando.gen import data as D
    from tools.rando.gen import settings as S
    from tools.rando.patch import PatchError, compose, make
    stages = _Stages(progress)
    stages.report("check", 0.0, "Checking your ROMs")
    bundle = json.loads(STATE["bundle_text"])
    fusion, aria = _bytes(fusion), _bytes(aria)
    for game, rom in (("fusion", fusion), ("aria", aria)):
        try:
            make.check_rom(game, rom, bundle["layout"])
        except PatchError as e:
            raise WebError("rom", str(e)[0].upper() + str(e)[1:] + ".")
    stages.report("generate", 0.05, "Placing the items")
    data = D.load_dir(STATE["root"])                # as the command line: tools/rando/__main__.py main()
    if code:
        seed, settings, _ = _decode(code)
    else:
        try:
            settings = json.loads(settings_json) if settings_json else {}
        except ValueError as e:
            raise WebError("code", "The settings do not read: %s." % e)
        if seed is None:
            seed = random.SystemRandom().randrange(RANDOM_SEEDS)
        try:
            if isinstance(seed, float) and not seed.is_integer():
                raise ValueError(seed)
            seed = int(seed)                        # a number, or its digits as text (beyond 2^53)
        except (TypeError, ValueError):
            raise WebError("code", "The seed is a whole number from 0 to %d." % S.MAX_SEED)
    try:
        r = core.generate(settings, seed, data)
    except S.SettingsError as e:
        raise WebError("code", "The settings are not valid: %s." % e)
    except (ValueError, RuntimeError) as e:
        raise WebError("internal", "No seed could be made with these settings: %s." % e)
    spec = json.loads(r.spec_json())                # as patch_cli.patch(): what a SeedSpec file holds
    with stages:
        try:
            img, report = compose.patch_seed(fusion, aria, bundle, STATE["relink"], STATE["base_patch"], spec)
        except PatchError as e:
            raise WebError("internal", "The image could not be made: %s." % e)
    stages.report("done", 1.0, "Done")
    return img, {"spoiler": r.spoiler, "code": r.code, "seed": seed, "sha1": hashlib.sha1(img).hexdigest(),
                 "filename": NAME % r.code, "report": report}


def build(fusion, aria, code=None, settings_json=None, seed=None, progress=None):
    try:
        img, info = _build(fusion, aria, code, settings_json, seed, progress)
        return img, _answer(**info)
    except Exception as e:      # noqa: BLE001
        return None, _error(e)
