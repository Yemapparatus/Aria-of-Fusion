#!/usr/bin/env python3
"""Spike (lane HD, 2026-11-26): Hammer's box in 05-07, measured with a text of our own made for it (never the lead's
file; written to build/hammer-text/measure.txt): how wide a line shows (a line of 176 px, one of 180 px, past the
check's limit, which this spike lifts for itself), whether the font's accented letters and punctuation draw, the
dialogue's state byte while a page types and waits, and the string the dialogue reads. New as Soma at the landing,
Stay, walk to him, UP, then page by page: per frame the state (gEwramData+0x414) and the string's index
(gEwramData+0x418); at each wait a screenshot, the ink pixels in the glyph tiles against the page drawn from the ROM's
font, and the rightmost ink column. Numbers and screenshots only, under build/hammer-text/.

    python3 tools/spikes/hammer-text/measure.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..")))
import hammer_text  # noqa: E402
import projconfig  # noqa: E402
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import hammer_garden as HG  # noqa: E402
from emu_checks import hammer_text as HT  # noqa: E402
from emu_checks import ship_garden as G  # noqa: E402
import sram_trace as T  # noqa: E402

TEXT = """# measurement text (lane HD's spike), not the lead's
LINE176
The quick brown fox jumps over
LINE180

ÀÁÂÄÇÈÉÊËÖÛÜß
àâäçèéêëîïôöùûü
Œœ«»’‘”!?.,;:-()&#$%

0123456789 +/<=>[]_{|}~
"Quotes" and 'apostrophes'
""".replace("LINE176", "M" * 28 + "Hi").replace("LINE180", "M" * 29 + "H")     # 176 px and 180 px


def main():
    out = os.path.join(projconfig.BUILD, "hammer-text")
    os.makedirs(out, exist_ok=True)
    C.set_out(out)
    path = os.path.join(out, "measure.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(TEXT)
    hammer_text.LINE_PX = 240                        # this spike's own lines go past the limit on purpose
    opts = G.SS.mode_opts()
    opts.update(start_arrival_samus="aria:ship-landing", start_arrival_soma="aria:ship-landing", one_pool=True,
                soma_pickups="seeds/soma-pickups.json", hammer_text_file=path)
    img, info = C.build_variant("hammer-measure", units="all", front_end=True, hero_screen=True, hero_units=True,
                                **opts)
    data = hammer_text.encode(info["hammer_text"]["boxes"])
    at = open(img, "rb").read().find(data)
    font = HT.Font()
    want = HT.pages(data)
    R = G.Run("hammer-measure", "soma")
    R.out = out
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=150)
    t.sram_load(b"\xff" * T.SRAM_SIZE)
    t.cmd("reset")
    R.t, R.p = t, AP.Play(t, [])
    log = {"text_at": "0x%08X" % (0x08000000 + at), "pages": []}
    try:
        AP.wait_screen(R.p)
        AP.choose(R.p, "A", "A", "DOWN")
        AP.launch(R.p, "aria", "New at the landing", [])
        G._landed_and_saved(R)
        R.p.run(10)
        HG.to_him(R, HG.HAMMER_X)
        R.p.press("UP", 2, 0)
        for k, page in enumerate(want):
            trace = []
            calm = 0
            for f in range(700):
                t.run(1)
                st = t.read(HT.TEXT_STATE, 8)
                trace.append((f, st & 0xF, t.read(0x02000418, 16), "0x%08X" % t.read(HT.TEXT_PTR)))
                calm = calm + 1 if st & 0xF == 1 else 0
                if calm >= 8:
                    break
            seen = HT.ink_in_vram(t)
            exp = HT.ink_of_page(font, page)
            t.shot(os.path.join(out, "page%d.png" % (k + 1)))
            states = []
            for f, s, i, p_ in trace:
                if not states or states[-1][1] != s:
                    states.append((f, s, i, p_))
            log["pages"].append({"page": k + 1, "lines": HT.text(page), "states": states,
                                 "same": seen == exp, "ink": len(seen), "want": len(exp),
                                 "rightmost_ink": max(x for x, _ in seen) if seen else None,
                                 "rightmost_want": max(x for x, _ in exp) if exp else None,
                                 "ink_colour": t.read(HT.INK, 16), "paper": t.read(HT.PAPER, 16),
                                 "extra": sorted(seen - exp)[:10], "missing": sorted(exp - seen)[:10]})
            R.p.press("A", 2, 0)
        for f in range(200):
            t.run(1)
            if t.read(HT.A_MENU, 8) == 9:
                log["shop_after"] = f
                break
        t.run(60)
        t.shot(os.path.join(out, "shop.png"))
    finally:
        t.close()
    with open(os.path.join(out, "measure.json"), "w") as f:
        json.dump(log, f, indent=1)
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
