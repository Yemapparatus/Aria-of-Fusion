"""Unit tests for the web page's Python side (round R3, lane W2; docs/design/m16-web-python.md). No ROMs, no Node,
no download: the pack's ROM scan against romscan's rules, its zip, the Pyodide pin, and web/py/aof_web.py's answers
under this Python (the image itself is checked by tools/web_equal.py)."""
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import unittest

TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ROOT = os.path.normpath(os.path.join(TOOLS, ".."))
sys.path.insert(0, TOOLS)
import web_pack as WP  # noqa: E402
import web_pyodide as WY  # noqa: E402
from rando.gen import data as gen_data  # noqa: E402
from rando.gen import settings as S  # noqa: E402
from rando.patch import romscan  # noqa: E402


class ScanTest(unittest.TestCase):
    def setUp(self):
        r = random.Random(7)
        self.rom = bytes(r.getrandbits(8) for _ in range(1 << 16))
        self.addr = b"".join((0x03000000 + 4 * i).to_bytes(4, "little") for i in range(8))   # RAM addresses only
        rom = bytearray(self.rom)
        rom[0x8000:0x8020] = self.addr
        self.rom = bytes(rom)
        mine = bytearray(r.getrandbits(8) for _ in range(0x400))
        mine[0x40:0x60] = self.rom[0x1234:0x1254]             # a ROM window at a 32-byte step: a hit
        mine[0x80:0xA0] = bytes(32)                            # one value: skipped
        mine[0xA0:0xC0] = self.addr                            # addresses only: listed, not a hit
        mine[0x101:0x121] = self.rom[0x2000:0x2020]            # off the step: not looked for (romscan's rule)
        mine[0x200:0x220] = self.rom[0x3000:0x3020]            # exempted below
        self.blobs = {"mine": bytes(mine), "clean": bytes(r.getrandbits(8) for _ in range(0x300))}
        self.exempt = {"mine": [(0x200, 0x220)]}

    def test_same_answer_as_romscan(self):
        roms = {"rom": self.rom}
        want_skipped = {}
        want = romscan.scan(self.blobs, roms, exempt=self.exempt, skipped=want_skipped)
        hits, skipped = WP.scan(self.blobs, roms, self.exempt)
        self.assertEqual(hits, want)
        self.assertEqual(skipped, want_skipped)
        self.assertEqual(hits, {"mine": {"rom": [0x40]}})
        self.assertEqual(skipped, {"mine": {"rom": [0xA0]}})

    def test_planted_window_found(self):
        hits, _ = WP.scan({"clean": self.blobs["clean"] + self.rom[0x40:0x60]}, {"rom": self.rom})
        self.assertEqual(hits, {"clean": {"rom": [0x300]}})

    def test_window_kinds(self):
        self.assertEqual(WP.window_kind(bytes(range(16, 48))), "ramp8")
        self.assertEqual(WP.window_kind(b"".join(i.to_bytes(2, "little") for i in range(5, 21))), "ramp16")
        self.assertEqual(WP.window_kind(bytes([0, 1] * 16)), "few values")
        self.assertEqual(WP.window_kind(self.rom[0x1234:0x1254]), "other")


class ZipTest(unittest.TestCase):
    def test_same_bytes_for_same_files(self):
        files = {"b/x.py": b"print(1)\n", "a.json": b"{}", "c/d/e.txt": b"x" * 1000}
        z1, z2 = WP.zip_bytes(files), WP.zip_bytes(dict(reversed(list(files.items()))))
        self.assertEqual(z1, z2)
        import io
        import zipfile
        with zipfile.ZipFile(io.BytesIO(z1)) as z:
            self.assertEqual(z.namelist(), sorted(files))
            self.assertEqual({n: z.read(n) for n in z.namelist()}, files)

    def test_data_version_of_the_pack_is_the_repository_s(self):
        """The pack's data version (computed from the packed files) equals load_dir()'s on the repository: the
        placement-deciding sources are packed byte for byte."""
        files = {rel: WP._read(os.path.join(ROOT, rel)) for rel in gen_data.FILES.values()}
        files.update({p: b for p, b in gen_data.source_texts().items()})
        files["tools/rando/gen/README.txt"] = b"not a source"
        files["release/bundle.json"] = b'{"format": "a stand-in"}'
        sha = hashlib.sha256(files["release/bundle.json"]).hexdigest()
        self.assertEqual(WP.data_of(files).version, gen_data.load_dir(bundle_sha256=sha).version)


class DataVersionTest(unittest.TestCase):
    """The data version covers the code bundle and the patcher's sources (the coordinating session, 2026-11-23;
    gen/data.py): within a release a seed code means one image. Mutation: AOF_RANDO_MUTATE=bundle_unhashed (the
    bundle left out of the version) fails test_bundle_byte_changes_the_version."""

    def setUp(self):
        self.d = gen_data.load_dir()
        self.src = gen_data.source_texts()

    def test_bundle_byte_changes_the_version(self):
        bundle = bytearray(json.dumps({"format": "aof-bundle", "parts": {"units": [{"data": "AAAA" * 64}]}}).encode())
        a = gen_data.Data(self.d.texts, self.src, hashlib.sha256(bundle).hexdigest())
        bundle[40] ^= 0x01
        b = gen_data.Data(self.d.texts, self.src, hashlib.sha256(bundle).hexdigest())
        self.assertNotEqual(a.version, b.version)
        self.assertNotEqual(a.tag, b.tag)
        self.assertNotEqual(a.version, self.d.version)          # a bundle, or none: another version
        self.assertEqual(gen_data.Data(self.d.texts, self.src).version, self.d.version)

    def test_patcher_sources_change_the_version(self):
        for p in ("tools/rando/patch/compose.py", "tools/rando/patch/make.py", "tools/rando/patch/image.py",
                  "tools/rando/patch/mars.py", "tools/bps.py", "tools/reloc_aria.py", "tools/soma_pickups.py"):
            self.assertIn(p, self.src)
        self.assertEqual(set(gen_data.PATCH_FILES) | {"tools/world_links.py"},
                         {"tools/%s.py" % m for m in WP.TOOLS})        # the pack carries what the version hashes
        c = bytearray(self.src["tools/rando/patch/compose.py"])
        c[len(c) // 2] ^= 0x01
        changed = gen_data.Data(self.d.texts, dict(self.src, **{"tools/rando/patch/compose.py": bytes(c)}))
        self.assertNotEqual(changed.version, self.d.version)

    def test_bundle_hash(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "bundle.json")
            with open(p, "wb") as f:
                f.write(b"{}")
            self.assertEqual(gen_data.bundle_hash(p), hashlib.sha256(b"{}").hexdigest())
            self.assertIsNone(gen_data.bundle_hash(os.path.join(t, "none.json")))


class PinTest(unittest.TestCase):
    def test_manifest(self):
        m = WY.manifest()
        self.assertRegex(m["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual(m["licence"], "MPL-2.0")
        pins = [m["archive"]] + list(m["core"].values()) + m["packages"]
        for p in pins:
            self.assertRegex(p["sha256"], r"^[0-9a-f]{64}$")
            self.assertGreater(p["size"], 0)
        for p in [m["archive"]] + m["packages"]:
            self.assertTrue(p["url"].startswith("https://"), p["url"])
            self.assertIn(m["version"], p["url"])
        for f in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"):
            self.assertIn(f, m["core"])
        with open(os.path.join(ROOT, "THIRD-PARTY.md"), encoding="utf-8") as f:
            self.assertIn("Pyodide %s" % m["version"], f.read())

    def test_mars_copy(self):
        """third_party/mars/ is what its manifest says (each file scanned when it was copied: tools/mars_vendor.py)."""
        import mars_vendor
        files = mars_vendor.files()
        self.assertIn(mars_vendor.BASE_PATCH, files)
        self.assertIn("mars_patcher/mf/patcher.py", files)
        self.assertTrue(all(k.endswith((".py", ".json")) for k in files if k.startswith("mars_patcher/")))


class WebModuleTest(unittest.TestCase):
    """web/py/aof_web.py on this Python, the repository as its root, with a stand-in bundle (only its layout) and no
    base patch: everything but the image."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(ROOT, "layout.json"), encoding="utf-8") as f:
            layout = json.load(f)
        cls.bundle = os.path.join(cls.tmp.name, "bundle.json")
        with open(cls.bundle, "w", encoding="utf-8") as f:
            json.dump({"layout": layout}, f)
        cls.bp = os.path.join(cls.tmp.name, "m4rs.bps")
        open(cls.bp, "wb").close()
        cls.path, cls.dwb = list(sys.path), sys.dont_write_bytecode
        sys.path.insert(0, os.path.join(ROOT, "web", "py"))
        import aof_web
        cls.W = aof_web
        cls.info = json.loads(aof_web.init(ROOT, bundle=cls.bundle, base_patch=cls.bp, site_packages=[]))

    @classmethod
    def tearDownClass(cls):
        sys.path[:], sys.dont_write_bytecode = cls.path, cls.dwb
        cls.tmp.cleanup()

    def test_init(self):
        d = gen_data.load_dir(bundle_sha256=gen_data.bundle_hash(self.bundle))
        self.assertEqual(self.info, {"dataVersion": d.version, "dataTag": d.tag, "generator": gen_data.GENERATOR})

    def test_schema(self):
        a = json.loads(self.W.schema())
        self.assertTrue(a["ok"], a)
        from rando import schema as SCH
        self.assertEqual(a["schema"], json.loads(json.dumps(SCH.settings_schema())))

    def test_decode(self):
        code = S.encode(5, {"metroids": 3}, self.info["dataTag"])
        a = json.loads(self.W.decode(code))
        self.assertEqual((a["ok"], a["seed"], a["settings"]["metroids"], a["dataVersion"], a["dataTag"]),
                         (True, 5, 3, self.info["dataVersion"], self.info["dataTag"]))
        big = json.loads(self.W.decode(S.encode(2 ** 60, {}, self.info["dataTag"])))
        self.assertEqual(big["seed"], str(2 ** 60))          # beyond 2^53: as text, for JavaScript

    def test_errors_in_words(self):
        e = json.loads(self.W.decode("AOF1-mistyped"))["error"]
        self.assertEqual(e["kind"], "code")
        other = "0000" if self.info["dataTag"] != "0000" else "ffff"
        e = json.loads(self.W.decode(S.encode(1, {}, other)))["error"]
        self.assertEqual((e["kind"], e["version"], e["dataVersion"]), ("version", other, other))
        img, out = self.W.build(b"\0" * 16, b"\0" * 16, seed=1)
        e = json.loads(out)["error"]
        self.assertIsNone(img)
        self.assertEqual(e["kind"], "rom")
        self.assertTrue(re.match(r"^The fusion file is 16 bytes", e["text"]), e["text"])
        with open(self.bundle, encoding="utf-8") as f:
            size = json.load(f)["layout"]["games"]["fusion"]["rom_size"]
        size = int(size, 0) if isinstance(size, str) else size
        _, out = self.W.build(b"\0" * size, b"\0" * 16, seed=1)
        self.assertIn("not a clean dump", json.loads(out)["error"]["text"])
        _, out = self.W.build(b"\0" * 16, b"\0" * 16, seed=1.5)
        self.assertEqual(json.loads(out)["error"]["kind"], "rom")     # the ROMs are checked first


if __name__ == "__main__":
    unittest.main()
