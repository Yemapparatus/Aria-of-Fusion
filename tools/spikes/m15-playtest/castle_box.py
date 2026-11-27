"""Spike (lane PC, 2026-11-22): the lead's note "There was a pb tank pickup in corridor with no text label".

Seed 1's image (the randomizer's composition with the test unit hero-probe), New as Soma and New as Soma then Samus
made the hero in the castle: a Power Bomb Tank taken at the Castle Corridor's room pickup `aria.loc.item_0f` and from
the Zombie's item drop 1 (both hold seed 1's Power Bomb Tank). After each take: Aria's box id, its draw flag, the
box-blocking flags (gEwramData +0x42C bits 0x03000200), and a picture.

    python3 tools/spikes/m15-playtest/castle_box.py
Outputs in build/m15-playtest/castle-box/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import drops as D  # noqa: E402
from emu_checks import foreign_r2 as R  # noqa: E402
from emu_checks.foreign_items import aria_in_play, to_room  # noqa: E402
import build_combined  # noqa: E402
import projconfig  # noqa: E402
import samus_pickups  # noqa: E402
from rando.gen import core as gen_core  # noqa: E402
from rando.gen import data as gen_data  # noqa: E402

OUT = os.path.join(projconfig.BUILD, "m15-playtest", "castle-box")
os.makedirs(OUT, exist_ok=True)
C._STATE["out"] = OUT


def image():
    spec = json.loads(gen_core.generate({}, 1, gen_data.load_dir()).spec_json())
    d = os.path.join(OUT, "image")
    if not os.path.exists(os.path.join(d, "combined.gba")):
        build_combined.rando_build(d, seedspec=spec, test_hooks="hero-probe")
    with open(os.path.join(d, "combined.json")) as f:
        return os.path.join(d, "combined.gba"), json.load(f), spec


def box_state(t):
    return {"id": "0x%04X" % t.read(0x02000420, 16), "draw": t.read(0x02000423, 8),
            "flags42C": "0x%08X" % t.read(0x0200042C, 32), "pk_box": "0x%04X" % t.read(0x0203DCDC, 16),
            "pk_box_more": "0x%04X" % t.read(0x0203DCEE, 16)}


def main():
    img, info, spec = image()
    import soma_pickups as SP
    loc = next(l for l in spec["locations"] if l["id"] == "aria.loc.item_0f")
    rom = SP.aria_rom()
    ent = int(loc["ref"]["entity"], 16) - 0x08000000
    flag = rom[ent + 8] | rom[ent + 9] << 8
    res = {"flag": flag}
    for tag in ("soma", "samus"):
        s = D.Session(img, info, OUT, "tmp-" + tag)
        t = s.t
        r = res[tag] = {}
        try:
            aid = s.p.new(soma=True)
            r["new"] = aid
            aria_in_play(t)
            sys.path.insert(0, os.path.dirname(__file__))
            from box_flags import past_prologue
            r["prologue"] = past_prologue(t)
            if tag == "samus":
                R.as_samus_in_castle(s, info, lambda c, m, *a: c or print("PROBLEM", m % a if a else m), tag)
            # the drop: the Zombie's deaths until a Samus item of ours drops
            s.luck(2000)
            got = None
            for st in D.STATES:
                new, _ = s.kill(D.ZOMBIE, st)
                ours = {k: v for k, v in new.items() if v[0] == "ours"}
                if ours:
                    got = ours
                    break
                s.clear(list(new))
            r["drop"] = got and {k: list(v) for k, v in got.items()}
            if got:
                slot = next(iter(got))
                t.run(30)
                r["drop_taken"] = s.onto_him(slot, 60)
                for i, n in ((1, 1), (5, 4), (20, 15), (40, 20)):
                    t.run(n)
                    r.setdefault("drop_box", []).append((i, box_state(t)))
                    t.shot(os.path.join(OUT, "%s-drop-%02d.png" % (tag, i)))
                R.close_box(t)
        finally:
            r["final"] = box_state(t)
            s.close()
    with open(os.path.join(OUT, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
