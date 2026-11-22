"""The combined randomizer's logic: both games as one graph (docs/design/m14-logic.md). Pure Python 3 standard
library at run time (the generator runs in the browser under Pyodide); the converters (convert_*.py, make_caps.py) are
build-time tools.

    from rando.logic import load_world, sweep
    W = load_world()                                   # settings=..., links=crossings/links*.json "links"
    res = sweep(W, placement={loc_id: item_id}, start_hero="soma")
    res.beatable, res.collected, res.events
"""
from .expr import cost, holds, simplify, terms, to_text  # noqa: F401
from .reach import SweepResult, reachable_locations, spheres, sweep  # noqa: F401
from .world import DEFAULTS, HEROES, World, WorldError, load_world  # noqa: F401
