"""Adds specialists for the hard bites to the map: lab/map2.npz"""
import sys, time; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import numpy as np, multiprocessing as mp, tempfile
import engine as e, book as b
Z = np.load(__file__.replace("hard.py", "map.npz")); S = [tuple(int(v) for v in s) for s in Z["spots"]]; M = {4: Z["m4"], 5: Z["m5"]}; pool = [list(map(float, x)) for x in Z["pool"]]
def hunt(job):
    i, size, rep = job
    rng = np.random.default_rng((i, size, rep)); t = time.time()
    best, got, top = None, [], -1
    for go in range(5):
        near = b.variants(rng, best, "as is", 14) if best is not None else []
        todo = near + [b.draw(rng) for _ in range(28 - len(near))]
        ok, last = b.rehearse(S[i], size, todo)
        got += [s for s, o in zip(todo, ok) if o]
        if got: break
        k = int(np.argmax(last))
        if last[k] > top: best, top = todo[k], last[k]
    return i, size, rep, got[:2], go
def full(job):
    size, i = job; return size, i, e.try_out(S[i], size, NEW)
if __name__ == "__main__":
    t = time.time(); jobs = [(i, z, rep) for z in (4, 5) for i in range(197) if M[z][i].mean() < .12 for rep in range(4 if z == 4 else 2)]
    print("jobs", len(jobs), flush=True)
    NEW = []; won = {}
    with mp.Pool(4) as p:
        for i, z, rep, got, go in p.imap_unordered(hunt, jobs):
            won.setdefault((z, i), []).append(len(got) > 0); NEW += got
    for z in (4, 5):
        w = {i: np.mean(v) for (q, i), v in won.items() if q == z}
        print("size", z, "hard spots", len(w), "ever cured", sum(v > 0 for v in w.values()), "mean success", round(np.mean(list(w.values())), 2), "never:", [S[i] for i, v in w.items() if v == 0])
    print("new", len(NEW), round(time.time() - t), "s", flush=True)
    keep = sorted(range(len(pool)), key=lambda j: -M[4][:, j].mean())[:60] + list(range(8)); keep = sorted(set(keep))
    with mp.Pool(4) as p:
        A = {z: np.zeros((197, len(NEW)), bool) for z in (4, 5)}
        for z, i, row in p.imap_unordered(full, [(z, i) for z in (4, 5) for i in range(197)]): A[z][i] = row
    np.savez(__file__.replace("hard.py", "map2.npz"), spots=Z["spots"], pool=np.array([pool[j] for j in keep] + NEW), m4=np.concatenate([M[4][:, keep], A[4]], 1), m5=np.concatenate([M[5][:, keep], A[5]], 1))
    print("done", round(time.time() - t), "s", flush=True)
