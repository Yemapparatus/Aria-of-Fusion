"""Spike (lane S2, round R1; docs/design/m14-swap.md 10): the ship's prompt on the Samus playtest mode's image
(`make samus-mode`'s options), New as Samus under her ship in the docking bay.

    python3 tools/spikes/swap/ship_probe.py look      # board: the refill, then the prompt; its cursor at each place
    python3 tools/spikes/swap/ship_probe.py window    # Fusion's event set to 0x67 (the orbit change, the destruct
                                                      # sequence) before she boards: does the ship take her, and ask?
    python3 tools/spikes/swap/ship_probe.py save      # board, Save; then a soft reset and Continue: where she stands
                                                      # and what the ship does (Fusion's own load of a ship save)

Pictures and the result in build/swap2/spike/ship-<what>/.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from emu_checks import _common as C  # noqa: E402
from emu_checks import adventure_play as AP  # noqa: E402
from emu_checks import heroes_play as H  # noqa: E402
from emu_checks import samus_mode as SM  # noqa: E402
from emu_checks import swap_station as S  # noqa: E402
import projconfig  # noqa: E402
import sram_trace as T  # noqa: E402

EVENT = 0x03000B87
GUNSHIP = 0x1A


def image():
    sm = json.load(open(os.path.join(projconfig.ROOT, "layout.json")))["samus_mode"]
    opts = dict(C.base_opts("mars"))
    opts.update(dict(start_arrival_samus=sm["start_arrival_samus"], start_arrival_soma=sm["start_arrival_soma"],
                     samus_mode=True, samus_pickups="seeds/samus-pickups.json",
                     soma_pickups="seeds/soma-pickups.json"))
    return C.build_variant("samus-mode", units="all", front_end=True, hero_screen=True, hero_units=True,
                           links=sm["links"], **opts)


def ship(t):
    for i in range(24):
        e = S.SPRITES + S.SPRITE_SIZE * i
        if t.read(e, 16) & 1 and not t.read(e + 0x34, 8) & 0x80 and t.read(e + 0x1D, 8) == GUNSHIP:
            return {"slot": i, "pose": t.read(e + 0x24, 8), "x": t.read(e + 4, 16), "y": t.read(e + 2, 16)}
    return None


def samus(t):
    return {"x": t.read(SM.X, 16), "y": t.read(SM.Y, 16), "pose": t.read(SM.POSE, 8), "mode": t.read(C.F_MODE, 16),
            "sub": t.read(SM.SUBMODE, 16), "pause": t.read(SM.PAUSE_FLAG, 8), "event": t.read(EVENT, 8),
            "ship": ship(t), "cursor": S.cursor_x(t), "kind": t.read(0x03006FDC + 1, 8)}


def board(t, maxf=600):
    """Away from the ship and back under it (samus_mode.board_and_depart's walk); then until the prompt's cursor is
    up, or maxf frames. Returns the frames it took and what was seen of the ship's poses."""
    x0 = t.read(SM.X, 16)
    t.keys("LEFT")
    t.run(25)
    t.keys("none")
    t.run(50)
    for _ in range(200):
        x = t.read(SM.X, 16)
        if abs(x - x0) <= 4:
            break
        t.keys("RIGHT" if x < x0 else "LEFT")
        t.run(1)
    t.keys("none")
    poses = []
    for i in range(maxf):
        t.run(1)
        s = ship(t)
        if s and (not poses or poses[-1] != s["pose"]):
            poses.append(s["pose"])
        if S.cursor_x(t) is not None:
            t.run(10)
            return i, poses
    return None, poses


def row_band(t, y0=50, y1=66):
    """The banner's second line as text: '#' for a light pixel (the letters, the cursor), '.' otherwise."""
    w, h, px = t.pixels()
    out = []
    for y in range(y0, y1):
        out.append("".join("#" if sum(px[(y * w + x) * 3:(y * w + x) * 3 + 3]) > 600 else "." for x in range(w)))
    return out


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "look"
    C.set_out(os.path.join(projconfig.BUILD, "swap2", "spike"))
    out = C.out_dir("ship-" + what)
    img, _ = image()
    t = T.Tracer(img, os.path.join(out, "tmp"), timeout=90)
    P = []
    p = AP.Play(t, P)
    res = {"what": what}
    try:
        t.sram_load(b"\xff" * T.SRAM_SIZE)
        t.cmd("reset")
        H.new_game(p, 0, P, "New as SAMUS")
        res["start"] = SM.release(t)
        if what == "window":
            t.write(EVENT, 8, 0x67)
        res["board"], res["poses"] = board(t)
        res["at_prompt"] = samus(t)
        t.shot(os.path.join(out, "1-prompt.png"))
        if what == "look":
            seq = []
            for i, k in enumerate(["RIGHT", "RIGHT", "RIGHT", "LEFT", "LEFT"]):
                p.press(k, 2, 6)
                seq.append((k, S.cursor_x(t)))
                t.shot(os.path.join(out, "2-%d-%s.png" % (i, k)))
                if os.environ.get("SHIP_PROBE_ROWS"):
                    print("\n".join(row_band(t)))
            res["cursor"] = seq
        elif what == "window":
            for i in range(300):
                t.run(1)
            res["after"] = samus(t)
            t.shot(os.path.join(out, "2-after.png"))
        elif what == "swap":
            p.press("RIGHT", 2, 6)
            p.press("A", 2, 0)
            seen = []
            for i in range(600):
                t.run(1)
                s = samus(t)
                if not seen or (seen[-1][1], seen[-1][2]) != (s["mode"], s["pose"]):
                    seen.append((i, s["mode"], s["pose"], s["x"], s["y"], s["ship"] and s["ship"]["pose"]))
                if i == 300:
                    t.shot(os.path.join(out, "2-swapped.png"))
            res["seen"] = seen[:40]
            res["after"] = samus(t)
            res["soma_switch"] = t.read(0x03006000, 8)
            t.shot(os.path.join(out, "3-after.png"))
        elif what == "save":
            d0 = AP.F.S.parse_directory(t.sram())[0] if hasattr(AP, "F") else None
            p.press("A", 2, 0)
            for i in range(400):
                t.run(1)
                if t.read(C.F_MODE, 16) != 1:
                    break
            res["after_save"] = samus(t)
            from emu_checks import frontend_common as F
            res["directory"] = F.S.parse_directory(t.sram())[0]
            t.shot(os.path.join(out, "2-saved.png"))
            for i in range(600):
                t.run(1)
                if t.read(C.F_MODE, 16) == 1 and t.read(SM.SUBMODE, 16) == 2:
                    break
            res["back_in_play"] = samus(t)
            seen = []
            every = int(os.environ.get("SHIP_PROBE_EVERY", "40"))
            for i in range(1500):
                if i % every == 0:
                    t.keys(os.environ.get("SHIP_PROBE_KEY", "A"))
                elif i % every == 2:
                    t.keys("none")
                t.run(1)
                s = samus(t)
                k = (s["mode"], s["pose"], s["ship"] and s["ship"]["pose"], s["pause"])
                if not seen or seen[-1][1:] != k:
                    seen.append((i,) + k)
                if i == 700:
                    t.shot(os.path.join(out, "3-map.png"))
            res["leaving"] = seen[:40]
            res["later"] = samus(t)
            t.shot(os.path.join(out, "4-later.png"))
    finally:
        t.close()
    res["problems"] = P
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
