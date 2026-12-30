"""Builds lab/map.npz: which of ~400 surgeries saves Pip from which bite, at sizes 4 and 5. Run: python3 lab/map.py"""
import sys, time; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import numpy as np, multiprocessing as mp
import engine as e
SPOTS = [(y, x) for y in range(-8, 9) for x in range(-8, 9) if y * y + x * x <= 64]
NAMED = [[1,1,0,0,2,0],[0,1.25,0,0,2,0],[0,1.1,0,0,2,0],[0,1,0,7,3,.3],[0,1,0,7,4,.2],[0,1,0,7,5,.2],[0,1,0,7,4,.3],[.58,1.15,-.19,7.96,3.22,.28]]
def draw(rng):
    return [round(float(x), 3) for x in (rng.uniform(0, 1), rng.uniform(.9, 1.6), rng.normal(0, .9) if rng.random() < .7 else rng.uniform(-3.14, 3.14), rng.uniform(0, 12), rng.uniform(2, 6), rng.uniform(0, .5))]
def screen(seed):
    rng = np.random.default_rng(seed); s = [draw(rng) for _ in range(40)]; hit = np.zeros(40, int)
    for i in rng.choice(len(SPOTS), 9, replace=False):
        if not DIE[i]: continue
        hit += e.try_out(SPOTS[i], 4, s)
    return [(x, int(h)) for x, h in zip(s, hit) if h]
def full(job):
    size, i = job
    return size, i, e.try_out(SPOTS[i], size, POOL)
DIE = [not x for s in SPOTS for x in e.try_out(s, 4, [None])]
if __name__ == "__main__":
    t = time.time()
    with mp.Pool(4) as p:
        got = [x for r in p.imap_unordered(screen, range(60)) for x in r]
    print("screened", 60 * 40, "kept", len(got), "in", round(time.time() - t), "s", flush=True)
    got.sort(key=lambda x: -x[1])
    POOL = NAMED + [x for x, _ in got[:392]]
    with mp.Pool(4) as p:
        M = {4: np.zeros((197, len(POOL)), bool), 5: np.zeros((197, len(POOL)), bool)}
        for size, i, row in p.imap_unordered(full, [(z, i) for z in (4, 5) for i in range(197)]):
            M[size][i] = row
    np.savez(__file__.replace("map.py", "map.npz"), pool=np.array(POOL), m4=M[4], m5=M[5], spots=np.array(SPOTS))
    print("done", round(time.time() - t), "s", "cured4", M[4].any(1).sum(), "cured5", M[5].any(1).sum(), flush=True)
