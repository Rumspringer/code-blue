"""Scripted players against the real game code with the doctor asleep (starter sheet, no model, nothing learned). python3 lab/asleep.py [careers]"""
import sys; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import math, random, tempfile, time
import multiprocessing as mp
import game, rules as r
from rules import R
far, mid = r.far, (0, 0)
def choose(kind, ok, v, rng):
    if kind == "random": return rng.choice(ok)
    if kind == "middle": return min(ok, key=lambda s: far(s, mid) + rng.random() * .5)
    if kind == "rim": return max(ok, key=lambda s: far(s, mid) + rng.random() * .1)
    if kind == "small but deadly": return min(ok, key=lambda s: abs(far(s, mid) - 5.7) + rng.random() * .5)
    if kind == "nose": return min(ok, key=lambda s: far(s, r.spot_at(6, 0)) + rng.random() * .5)
    if kind == "repeat":
        won = [p[:2] for p in v["past"][-9:] if p[2] == "died"]
        return min(ok, key=lambda s: min([far(s, w) for w in won] or [far(s, mid)]) + rng.random() * .5)
    up = [p for p in v["bag"] if "down" not in p]; deadly = [b["spot"] for b in v["bites"] if b["result"] != "healed"]       # what the page shows a thinking player
    may = [p for p in v["shelf"] if p["id"] not in [q["id"] for q in up] and not any(r.reaches(p["at"], b) for b in deadly)]; left = len(v["bag"]) - len(up)
    w = {p["id"]: .3 + sum(math.exp(-far(q[:2], p["at"]) ** 2 / 10) for q in v["past"][-10:]) for p in may}; t = sum(w.values()) or 1
    def val(s):
        p = 1 if far(s, mid) <= 6 else .35
        for q in up: p *= .2 if r.reaches(q["at"], s) else 1
        for q in may:
            if r.reaches(q["at"], s): p *= 1 - .8 * (1 - (1 - min(.95, w[q["id"]] / t)) ** left)
        return p / (r.fill(r.FRAC[4][r.INDEX[s]]) + .05) * math.exp(rng.gauss(0, .5 if kind == "thinker, careless" else .05))
    return max(ok, key=val)
def career(job):
    kind, seed = job; rng = random.Random(seed); g = game.Game(tempfile.mkdtemp(), url="", seed=seed); me = f"{seed:016x}"; out, n_b = [], 0
    for n in range(4):
        f = g.file(me); f["streak"] = n; g.keep(me, f); v = g.night(me)                    # every night is played, whether the last was won or not
        while not v["over"]:
            ok = [s for s in r.SPOTS if not r.may_bite(v["night"], v["bites"], s, False)]; big = v["night"] >= 3 and len(v["bites"]) == 2 and kind != "rim"
            s = choose(kind, ok, v, rng); g.bite(me, v["id"], list(s), big and not r.may_bite(v["night"], v["bites"], s, True))
            while (v := g.look(me)).get("theatre") == "open": time.sleep(.005)
        out.append(v["over"] == "won"); n_b += len(v["bites"]); g.promise(me, None)
    return kind, out, n_b / 4
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 25; kinds = ["random", "rim", "small but deadly", "middle", "nose", "repeat", "thinker, careless", "thinker"]
    with mp.Pool(4) as p: res = p.map(career, [(k, s) for k in kinds for s in range(n)], chunksize=4)
    for k in kinds:
        x = [q for q in res if q[0] == k]; print(f"{k:18}", " ".join(f"{100 * sum(q[1][i] for q in x) / len(x):4.0f}%" for i in range(4)), f"  {sum(q[2] for q in x) / len(x):.1f} bites a night", flush=True)
