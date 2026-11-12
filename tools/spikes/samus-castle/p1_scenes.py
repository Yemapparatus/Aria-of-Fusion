"""Which OBJ palette rows Aria's own sprites use, scene by scene, with Soma and with Samus (m5-samus-castle.md 1).

  p1_scenes.py HERO SCENE [IMAGE_TAG] [BASE]
HERO soma|samus; SCENE hud, fight (00-00: hit sparks, enemy deaths, a level-up, a soul with luck raised), pool (00-05:
splashes), candle (00-03: the candle at 256,128 broken by Soma's weapon), pause (the pause screen), rooms (several
rooms, a few seconds each). Writes build/samus-castle/scenes/<tag>-<hero>-<scene>/result.json and screenshots."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib as L  # noqa: E402

hero, scene = sys.argv[1], sys.argv[2]
tag = sys.argv[3] if len(sys.argv) > 3 else "now"
base = sys.argv[4] if len(sys.argv) > 4 else None
samus = hero == "samus"
HER_ROWS = {int(r) for r in os.environ.get("HER_ROWS", "6,5,15,2,3").split(",")}
out = os.path.join(L.OUT, "scenes", "%s-%s-%s" % (tag, hero, scene))
img = os.environ.get("IMG")
if not img:
    img, info = L.build("%s-%s-%s" % (tag, hero, base or "vanilla"), hero, base=base)
s = L.Sess(img, out, hero)
t = s.t
res = {"hero": hero, "scene": scene, "frames": {}, "events": []}
rows_by_frame = []


def classify(o):
    """'hero' for the hero's own entries, else 'aria'."""
    if samus:
        return "hero" if o["tile"] >= 0x340 and o["pal"] in HER_ROWS else "aria"
    return "hero" if o["tile"] >= 0x380 and o["pal"] in (0, 1) else "aria"


def sample(label):
    used = {}
    for o in L.oam(t):
        if classify(o) == "aria":
            used.setdefault(o["pal"], set()).add(o["tile"])
    agg = res["frames"].setdefault(label, {})
    for r, ts in used.items():
        a = agg.setdefault(str(r), [])
        for x in sorted(ts):
            if x not in a and len(a) < 40:
                a.append(x)
    return used


WATCH = {int(r) for r in os.environ.get("WATCH_ROWS", "").split(",") if r}
watched = []


def run(n, label, keys=None):
    if keys:
        t.keys(keys)
    for _ in range(n):
        t.run(1)
        used = sample(label)
        hit = WATCH & set(used)
        if hit and len(watched) < 8 and (not watched or t.frame() - watched[-1] >= 12):
            watched.append(t.frame())
            s.shot("watch-%s-%d" % ("-".join(str(r) for r in sorted(hit)), t.frame()))
    if keys:
        t.keys("none")


try:
    ok = L.wait_play(t, samus)
    res["in_play"] = ok
    t.run(30)
    if samus:
        L.give_kit(t)
    if scene == "hud":
        run(60, "hud")
        s.shot("hud")
    elif scene == "fight":
        if os.environ.get("FIGHT_ROOM"):
            sec, rm, fx, fy = (int(v) for v in os.environ["FIGHT_ROOM"].split(","))
            res["goto"] = L.goto(s, samus, sec, rm, fx, fy)
        t.write(0x020131F8, 16, 0x7FFF)          # luck (0x02013110 + 0xE8, read by the soul chance at 0x080684C8)
        t.write(0x0201326D, 8, 0x28)               # accessory 0x28 (player block +0x11): soul chance + 8 (0x080684BC)
        t.write(L.EXP, 32, 83)                    # one kill short of level 2
        lv0 = t.read(0x02013279, 8)
        souls0 = t.mem(0x0201331C, 0x40)
        shots_lv = shots_soul = None
        for i in range(int(os.environ.get('FIGHT_N', '160'))):
            ents = [e for e in L.entities(t, True) if e["h80"]]
            hx = L.hero_xy(t)[0]
            k = "RIGHT"
            if ents:
                e = min(ents, key=lambda q: abs(q["x"] - hx))
                k = "RIGHT" if e["x"] > hx else "LEFT"
                if abs(e["x"] - hx) > 40 or samus:
                    run(4, "fight", k)
                run(3, "fight", k + "+B")
                run(8, "fight")
            else:
                run(10, "fight", k)
            if shots_lv is None and t.read(0x02013279, 8) != lv0:
                shots_lv = i
                res["events"].append(("level", t.frame()))
                run(8, "levelup")
                s.shot("levelup8")
                run(30, "levelup")
                s.shot("levelup38")
            if shots_soul is None and t.mem(0x0201331C, 0x40) != souls0:
                shots_soul = i
                res["events"].append(("soul", t.frame()))
                for j in range(6):
                    run(10, "soul")
                    s.shot("soul%d" % (j * 10 + 10))
            if shots_lv is not None and shots_soul is not None:
                break
        res["level"] = [lv0, t.read(0x02013279, 8)]
        res["exp"] = t.read(L.EXP)
        res["soul_changed"] = shots_soul is not None
        s.shot("fight-end")
    elif scene == "pool":
        res["goto"] = L.goto(s, samus, 0, 5, int(os.environ.get("PX", "300")), int(os.environ.get("PY", "350")))
        n = 0
        for i in range(400):
            used = sample("pool")
            t.run(1)
            if 6 in used and n < 3 and i % 20 == 0:
                n += 1
                s.shot("splash%d" % i)
        s.shot("pool-end")
    elif scene == "candle":
        res["goto"] = L.goto(s, samus, 0, 3, 215, 150)
        res["candles0"] = [e for e in L.entities(t) if e["hp"] <= 0]
        res["hero0"] = L.hero_xy(t)
        for i in range(60):
            x = L.hero_xy(t)[0]
            if abs(x - 256) <= 6:
                break
            run(2, "walk", "RIGHT" if x < 256 else "LEFT")
        res["hero1"] = L.hero_xy(t)
        g0 = t.read(0x02013290)
        mp0 = t.read(0x0201327C, 16)
        if not samus:
            t.write(0x0201327C, 16, 10)              # MP below its maximum: a heart, not gold (the candle's rule)
        for i in range(6):
            run(4, "candle", "A")
            run(6, "candle", "A+B")
            if i == 0:
                s.shot("swing")
            run(24, "candle")
            if [e for e in L.entities(t) if e["hp"] <= 0 and e["state"] == 1]:
                s.shot("flame")
                run(10, "candle")
                s.shot("flame10")
                break
        run(60, "drop")
        s.shot("drop")
        res["candles1"] = [e for e in L.entities(t) if e["hp"] <= 0]
        res["gold"] = [g0, t.read(0x02013290)]
        res["mp"] = [mp0, t.read(0x0201327C, 16)]
        # walk over the drop
        run(40, "pickup", "LEFT")
        run(80, "pickup", "RIGHT")
        s.shot("pickup")
        res["gold2"] = t.read(0x02013290)
        res["mp2"] = t.read(0x0201327C, 16)
    elif scene == "pause":
        run(30, "before")
        t.keys("START"); t.run(4); t.keys("none")
        run(80, "pause")
        s.shot("pause")
        res["state_in_pause"] = t.read(L.A_STATE, 8)
        t.keys("START"); t.run(4); t.keys("none")
        run(80, "after")
        s.shot("after")
    elif scene == "rooms":
        for (sec, rm, x, y) in ((0, 3, 215, 150), (0, 6, 100, 150), (0, 9, 60, 150), (0, 2, 100, 150), (3, 23, 100, 150),
                                (0, 4, 100, 150)):
            ok = L.goto(s, samus, sec, rm, x, y)
            run(90, "%02d-%02d" % (sec, rm), "RIGHT")
            s.shot("%02d-%02d" % (sec, rm))
    res["pal"] = t.mem(0x05000200, 0x200).hex()
finally:
    s.close()
    L.dump(os.path.join(out, "result.json"), res)
print(hero, scene, {k: {r: len(v) for r, v in d.items()} for k, d in res["frames"].items()})
print({k: v for k, v in res.items() if k not in ("frames", "pal")})
