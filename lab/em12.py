"""How often the emergency works, by zone: plain code, 1 and 2 rounds of 24 copies. Real physics."""
import sys; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import json, numpy as np, multiprocessing as mp
import book as b, rules as r
ST = json.load(open("starter.json")); PG = ST["pages"]
def go(i):
    s = r.SPOTS[i]; out = []
    if ST["alone"]["4"][i] == "1": return i, None
    for rep in range(6):
        rng = np.random.default_rng((i, rep)); near = sorted(PG, key=lambda p: r.far(p["at"], s)); best, top, got = None, -1, []
        for rd in range(2):
            todo = [v for p in near[:2] for v in b.variants(rng, p["s"], "as is", 4)] if rd == 0 else b.variants(rng, best, "as is", 8)
            todo += b.variants(rng, None, "wild", 4)
            ok, la = b.rehearse(s, 4, todo); k = int(np.argmax(la)); best = todo[k]; got.append(bool(ok.any()))
            if ok.any(): got += [True] * (1 - rd); break
        out.append(got)
    return i, np.array(out).mean(0)
if __name__ == "__main__":
    with mp.Pool(4) as p: res = dict(p.map(go, range(197)))
    for z in r.ZONES:
        v = [res[i] for i in r.BY_ZONE[z] if res[i] is not None]
        if v: print(f"{z:12} deadly {len(v):3}  one round {np.mean([x[0] for x in v]):.2f}  two rounds {np.mean([x[1] for x in v]):.2f}")
    v = [x for x in res.values() if x is not None]; print("all", np.mean(v, 0).round(2))
    np.savez("lab/em12.npz", one=np.array([np.nan if res[i] is None else res[i][0] for i in range(197)]), two=np.array([np.nan if res[i] is None else res[i][1] for i in range(197)]))
