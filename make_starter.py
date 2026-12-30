"""Makes starter.json: the first eight pages, chosen by code from lab/map2.npz and lab/heart.json, and the starter orders. Needs lab/ (not shipped). No model."""
import json, math, random, time
import numpy as np
import book as b
import engine as e
import rules as r
import twin
from rules import GROUP, HABITS, R

def title(s, at, taken):
    kind = "graft" if s[0] > .6 else "patch" if s[4] * s[5] > .9 else "tonic" if s[1] > 1.2 else "stitch"
    t = f"{r.zone(at)} {kind}".capitalize()
    n = 2
    while t in taken:
        t = f"{r.zone(at)} {kind} {n}".capitalize(); n += 1
    return t

if __name__ == "__main__":
    Z = np.load("lab/map2.npz"); pool = [b.limit(x) for x in Z["pool"]]; M = Z["m4"]
    alone = {str(z): b.bits(e.judge(np.stack([e.bite(s, z)[0] for s in r.SPOTS]))[0]) for z in (R["size"], R["big"])}
    deadly = np.array([c == "0" for c in alone[str(R["size"])]]); D = np.array([[r.far(a, c) for c in r.SPOTS] for a in r.SPOTS])
    heart = np.array([np.exp(-r.far(c, (0, 0)) ** 2 / 10) for c in r.SPOTS])
    rng, have, chosen = random.Random(5), np.zeros(len(r.SPOTS), bool), []
    reach = lambda j, c: M[:, j] & (D[c] <= R["span"]) & deadly
    for h in json.load(open("lab/heart.json")):                     # three pages for the middle, the hardest place, found by lab/heart.py
        pool.append(h["s"]); chosen.append((len(pool) - 1, r.INDEX[tuple(h["at"])]))
        M = np.concatenate([M, np.array([[e.try_out(q, R["size"], [h["s"]])[0]] for q in r.SPOTS])], 1); have |= reach(*chosen[-1])
    for _ in range(5):                                              # five for the rest: each the best of a few cures, not the best there is
        want, cand = np.where(heart < .2, 1., .1), []
        for c in rng.sample([i for i in range(len(r.SPOTS)) if deadly[i]], 60):
            can = [int(j) for j in np.where(M[c])[0]]
            tries = rng.sample(can, min(8, len(can)))
            j = max(tries, key=lambda j: want[reach(j, c) & ~have].sum())
            cand.append((j, c))
        j, c = max(cand, key=lambda p: want[reach(*p) & ~have].sum())
        have |= reach(j, c); chosen.append((j, c))
    pages, taken = [], set()
    for n, (j, c) in enumerate(chosen, 1):
        s, at = pool[j], r.SPOTS[c]
        t = title(s, at, taken); taken.add(t)
        pages.append({"id": n, "title": t, "s": s, "at": list(at), "cover": {str(z): b.bits([e.try_out(q, z, [s])[0] for q in r.SPOTS]) for z in (R["size"], R["big"])}})
    rows = {p["id"]: twin.reachable(p["cover"][str(R["size"])], p["at"]) for p in pages}
    snap = lambda i: {k: next(p for p in pages if p["id"] == i)[k] for k in ("id", "title", "s", "at")} | {"by": "starter sheet", "when": when}
    when = int(time.time())
    of = lambda g: twin.weights([]) if g == "middle" else [(1 if GROUP[r.zone(s)] == g else .1) for s in r.SPOTS] if g != "wanderer" else [1.] * len(r.SPOTS)
    pack = lambda w, n: [snap(i) for i in twin.pack(rows, alone[str(R["size"])], w, n)]
    orders = {"newcomers": {"pages": pack(twin.weights([]), 2), "guess": {"zone": "middle", "why": "Most people start in the middle. This line is from the starter sheet, not from a model."}},
              "habits": {g: pack(of(g), 4) for g in HABITS}}
    json.dump({"when": when, "alone": alone, "pages": pages, "orders": orders}, open("starter.json", "w"))
    cov = np.array([any(rows[p][i] == "1" for p in rows) for i in range(len(r.SPOTS))])
    print([(p["id"], p["title"], p["at"], p["s"]) for p in pages]); print("cover of deadly bites", round((cov & deadly).sum() / deadly.sum(), 2)); print({k: [p["id"] for p in v] for k, v in orders["habits"].items()}, [p["id"] for p in orders["newcomers"]["pages"]])
