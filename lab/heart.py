"""Looks for three pages that together guard the heart of Pip, by hill climbing in the real physics. Writes lab/heart.json. No model."""
import sys, time, json; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import numpy as np, multiprocessing as mp
import book as b, engine as e, rules as r
from rules import R
Z = np.load(__file__.replace("heart.py", "map2.npz")); M = Z["m4"]; POOL = [b.limit(x) for x in Z["pool"]]
DIE = np.load(__file__.replace("heart.py", "die.npz"))["die"]
W = np.array([np.exp(-r.far(s, (0, 0)) ** 2 / 10) for s in r.SPOTS]) * DIE; W[W < .08] = 0
BITTEN = {i: e.bite(r.SPOTS[i], 4)[0] for i in np.where(W)[0]}
def cover(s, c, open_):
    ids = [i for i in np.where(W * open_)[0] if r.reaches(r.SPOTS[c], r.SPOTS[i])]
    ok = e.judge(np.concatenate([e.operate(BITTEN[i], r.SPOTS[i], [s]) for i in ids]))[0] if ids else []
    return [i for i, o in zip(ids, ok) if o]
def climb(job):
    seed, open_, end = job; rng = np.random.default_rng(seed); best = (0, None, None)
    while time.time() < end:
        w = W * open_; i = rng.choice(len(w), p=w / w.sum()); can = np.where(M[i])[0]
        j = max(rng.permutation(can)[:12], key=lambda j: (M[:, j] * w * (np.array([r.reaches(r.SPOTS[i], q) for q in r.SPOTS]))).sum()); s, c = POOL[j], i
        v = w[cover(s, c, open_)].sum(); dull = 0
        while dull < 14 and time.time() < end:
            t = b.limit(np.array(s) + rng.choice([.4, 1, 2]) * b.LOOSE * rng.normal(size=6) * (rng.random(6) < .6)); near = [k for k in np.where(W > .2)[0] if r.far(r.SPOTS[k], r.SPOTS[c]) < 2.3]; d = rng.choice(near) if near and rng.random() < .3 else c
            u = w[cover(t, d, open_)].sum()
            if u > v: s, c, v, dull = t, int(d), u, 0
            else: dull += 1
        if v > best[0]: best = (v, s, int(c))
    return best
if __name__ == "__main__":
    open_, out, sec = np.ones(197), [], float(sys.argv[1])
    for stage in range(3):
        with mp.Pool(4) as p: v, s, c = max(p.map(climb, [((stage, k), open_, time.time() + sec) for k in range(4)]), key=lambda x: x[0])
        open_[cover(s, c, open_)] = 0; out.append({"s": s, "at": r.SPOTS[c]}); print(stage, r.SPOTS[c], s, "adds", round(v / W.sum(), 2), "covered so far", round(1 - (W * open_).sum() / W.sum(), 2), flush=True)
        json.dump(out, open(__file__.replace("heart.py", "heart.json"), "w"))
