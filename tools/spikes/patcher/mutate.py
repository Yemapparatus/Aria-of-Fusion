#!/usr/bin/env python3
"""Lane P (R2) evidence: break the patcher's code one way at a time, run its unit tests, and print which fail
(docs/design/m14-patcher.md, the checks). Each mutation is a text replacement in one source file, undone afterwards
(the file is restored even if the run is interrupted by an exception).

    python3 tools/spikes/patcher/mutate.py [NAME ...]      # default: every mutation
"""
import os
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
PATCH = "tools/rando/patch/"
MUTATIONS = {
    "header-swap-rule-misplaced": (PATCH + "header.py", "    b[9] = rule", "    b[0xC] = rule", "tools/tests/test_patch.py"),
    "confine-region-off": (PATCH + "__init__.py", "            if before[pos - r0:a - r0] != after[pos - r0:a - r0]:",
                           "            if False:", "tools/tests/test_patch.py"),
    "confine-outside-off": (PATCH + "__init__.py", "        if _outside(image, o0, o1) != outside:", "        if False:",
                            "tools/tests/test_patch.py"),
    "writer-imports-subprocess": (PATCH + "header.py", "import struct\n", "import struct\nimport subprocess  # noqa\n",
                                  "tools/tests/test_patch.py"),
    "writer-reads-a-file": (PATCH + "header.py", "def write(image, spec, layout):\n",
                            "def write(image, spec, layout):\n    open(__file__).close()\n", "tools/tests/test_patch.py"),
    "guard-unchecked": (PATCH + "image.py", "    g = p[\"guard\"]\n", "    return\n    g = p[\"guard\"]\n",
                        "tools/tests/test_patch.py"),
    "labels-unchecked": (PATCH + "make.py", "    if moved:\n", "    if False:\n", "tools/tests/test_patch.py"),
    "relink-unchecked": ("tools/reloc_aria.py", "    if sha != expect[\"file_sha256\"]:\n", "    if False:\n",
                         "tools/tests/test_patch.py"),
    "capacity-ignored": (PATCH + "dataasm.py", "        if last in capacity:\n", "        if False:\n",
                         "tools/tests/test_patch.py"),
    "mars-soma-as-tank": (PATCH + "mars.py", "item = loc[\"item\"].get(\"mars\") or \"NONE\"",
                          "item = loc[\"item\"].get(\"mars\") or \"MISSILE_TANK\"", "tools/tests/test_patch.py"),
    "unheld-rule-off": ("tools/rando/gen/unheld.py", "        if lid in self.unheld:\n            return False\n", "",
                        "tools/tests/test_patch.py"),
    "unheld-not-refused": (PATCH + "compose.py", "    unsupported = unheld(spec)\n    if unsupported:\n",
                           "    unsupported = unheld(spec)\n    if False:\n", "tools/tests/test_patch.py"),
    "palette-places": ("tools/rando/gen/settings.py", 'COSMETIC = ("compass", "castle_palette")', 'COSMETIC = ("compass",)',
                       "tools.tests.test_patch.CastlePaletteTest"),
    "palette-look-ignored": (PATCH + "make.py", "relocated_aria(aria if aria_look is None else aria_look, relink, L)",
                             "relocated_aria(aria, relink, L)", "tools.tests.test_patch.CastlePaletteTest"),
    "mars-count-unchecked": (PATCH + "mars.py", "    if len(majors) != MAJORS or len({m[\"source\"] for m in majors}) != MAJORS:",
                             "    if len(majors) > MAJORS:", "tools/tests/test_patch.py"),
}


def run(name):
    path, old, new, test = MUTATIONS[name]
    p = os.path.join(ROOT, path)
    with open(p, encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        return "%s: the text to replace is not in %s once" % (name, path)
    try:
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        r = subprocess.run([sys.executable, "-m", "unittest", test], cwd=ROOT, capture_output=True, text=True)
    finally:
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    failed = [ln.split(" ", 1)[1].split(" (")[0] for ln in r.stderr.splitlines() if ln.startswith(("FAIL:", "ERROR:"))]
    return "%-28s %s" % (name, ("fails: " + ", ".join(failed)) if r.returncode else "PASSES (the mutation is not caught)")


def main(argv):
    names = argv or list(MUTATIONS)
    out = [run(n) for n in names]
    print("\n".join(out))
    return 1 if any("PASSES" in o or "not in" in o for o in out) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
