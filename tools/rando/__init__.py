"""The combined randomizer's generator ("Metroidvania: Aria of Fusion Randomizer"; docs/design/m14-randomizer.md,
docs/design/m14-seedspec.md).

    python3 -m tools.rando generate --seed N [--settings FILE] [--out DIR] [--graph FILE]
    python3 -m tools.rando generate --code CODE [--out DIR]
    python3 -m tools.rando code --seed N [--settings FILE]

The core (core.generate: settings, seed, data -> SeedSpec and spoiler) is pure standard-library Python with no file
or process access, so the web page can run it under Pyodide; data.py is the one loader of its data files.
"""
from .core import generate, generate_json  # noqa: F401
