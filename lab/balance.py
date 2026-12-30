"""Scripted players against the plain-code doctor when a page only reaches L cells from where it was learned. python3 lab/balance.py cap apart reach careers [bags] """
import sys, math, random; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import numpy as np
import rules as r
Z = np.load(__file__.replace("balance.py", "map2.npz")); A = np.load(__file__.replace("balance.py", "die.npz"))
import json
ST = json.load(open(__file__.replace("lab/balance.py", "starter.json"))); base = Z["m4"].shape[1]
M = {z: np.concatenate([Z[f"m{z}"], np.array([[c == "1" for c in p["cover"][str(z)]] for p in ST["pages"]]).T], 1) for z in (4, 5)}; DIE = {4: A["die"], 5: A["die5"]}
SH = {z: M[z][:, :68].mean(1) for z in (4, 5)}
F = {z: np.array(r.FRAC[z]) for z in (4, 5)}; S = np.array(r.SPOTS)
D = np.sqrt(((S[:, None] - S[None]) ** 2).sum(-1)); CENTRE = np.hypot(*S.T)
FLOOR = r.R['floor']
def reachrow(j, c, L, z=4): return M[z][:, j] & (D[c] <= L)
def learnpage(c, L, rng, z=4, tries=5):
    can = np.where(M[z][c][:base])[0]
    if not len(can): return None
    return max(rng.sample(list(map(int, can)), min(tries, len(can))), key=lambda j: (reachrow(j, c, L) & DIE[4]).sum()), int(c)
def weights(bites, floor):
    w = np.full(197, floor / 197) + (np.exp(-CENTRE ** 2 / 32) / 60 if not bites else 0)
    for age, i in enumerate(reversed(bites[-20:])):
        k = np.exp(-D[i] ** 2 / 8); w = w + .85 ** age * k / k.sum()
    return w * DIE[4]
def greedy(rows, w, n):
    open_, out = w.copy(), []
    for _ in range(min(n, len(rows))):
        j = max((p for p in rows if p not in out), key=lambda p: (open_ * rows[p]).sum()); out.append(j); open_ = open_ * ~rows[j]
    return out
def starter(k, L, rng):
    book = []
    have = np.zeros(197, bool)
    for _ in range(k):
        best = max((learnpage(c, L, rng, tries=8) for c in rng.sample(range(197), 60) if DIE[4][c]), key=lambda p: (reachrow(*p, L) & DIE[4] & ~have).sum()); book.append(best); have |= reachrow(*best, L)
    return book, (have & DIE[4]).sum() / DIE[4].sum()
def choose(kind, ok, st, rng):
    if kind == "random": return rng.choice(ok)
    if kind == "middle": return min(ok, key=lambda i: CENTRE[i] + rng.random() * .5)
    if kind == "rim": return min(ok, key=lambda i: F[4][i] + rng.random() * .01)
    if kind == "small": return min(ok, key=lambda i: F[4][i] + (.5 if CENTRE[i] > 6 or SH[4][i] > .97 else 0) + rng.random() * .01)          # cheapest bites that still kill
    if kind == "nose": return min(ok, key=lambda i: math.dist(S[i], (5, 2)) + rng.random() * .5)
    if kind == "ring": return min(ok, key=lambda i: abs(CENTRE[i] - 4) + rng.random())
    if kind == "repeat":
        won = [i for i, died in st["past"][-9:] if died]
        return min(ok, key=lambda i: min([D[i][j] for j in won] or [CENTRE[i]]) + rng.random() * .5)
    hard = np.where(CENTRE <= 6, 1, .35)
    if kind == "gap":                                                      # only counts the pages that reach a place
        return max(ok, key=lambda i: hard[i] * .75 ** sum(D[i][c] <= st["L"] for _, c in st["book"]) / (max(FLOOR, F[4][i]) + .05) + rng.random() * .1)
    if kind in ("careful", "human"):                                                  # and thinks about which pages it will carry for this player
        rec = [i for i, _ in st["past"][-10:]]; odds = {}
        for p in st["book"]:
            near = sum(np.exp(-D[i][p[1]] ** 2 / 10) for i in rec); odds[p] = near + .3 + (.6 if CENTRE[p[1]] < 3.5 and not rec else 0)
        t = sum(odds.values()); k = st["k"]
        pr = {p: 1 - (1 - min(.95, o / t)) ** k for p, o in odds.items()}
        for p in st["seen"]: pr[p] = 1.
        for i, died in st["night"]:
            if died:
                for p in st["book"]:
                    if D[i][p[1]] <= st["L"] - 1 and p not in st["seen"]: pr[p] *= .25
        def v(i):
            q = hard[i]
            for p in st["book"]:
                if D[i][p[1]] <= st["L"]: q *= 1 - pr[p] * .8
            return q / (max(FLOOR, F[4][i]) + .05)
        return max(ok, key=lambda i: v(i) * math.exp(rng.gauss(0, .5 if kind == "human" else .02)))
    if kind == "oracle": return max(ok, key=lambda i: (DIE[4][i] and not any(reachrow(*p, st["L"])[i] for p in st["bag"]), -F[4][i]))
def night(kind, n, bag, book, past, rng, cap, apart, L, em):
    eaten = k = 0; ops = 1; mine = []; seen = set(); big = n >= 3; k_ = len(bag)
    while eaten < cap - 1e-9 and k < 3:
        ok = [i for i in range(197) if all(D[i][j] >= apart for j, _ in mine)]
        if not ok: break
        i = choose(kind, ok, {"book": book, "night": mine, "past": past, "bag": bag, "seen": seen, "L": L, "k": k_}, rng); z = 4
        if big and kind != "rim" and (k == 2 or eaten + .4 >= cap): z, big = 5, False
        eaten += max(FLOOR, F[z][i]); near = [p for p in bag if D[i][p[1]] <= L]; seen |= set(near)
        died = bool(DIE[z][i]) and not any(M[z][i, p[0]] for p in near)
        if died and ops and rng.random() < em(i): ops = 0; died = False
        k += died; mine.append((i, died))
    return k, mine, eaten
def career(kind, rng, cap, apart, L, start, bags, em, nights=5, full=10, doc='smart'):
    book, past, out, eat = list(start), [], [], []
    for n in range(1, nights + 1):
        rows = {p: reachrow(*p, L) for p in book}
        bag = greedy(rows, weights([i for i, _ in past], .3), bags[min(n, len(bags)) - 1])
        if n == 1: bag = [start[p["id"] - 1] for p in ST["orders"]["newcomers"]["pages"]]
        if doc == 'random': bag = rng.sample(book, min(len(book), len(bag)))
        if doc == 'fixed': bag = greedy(rows, DIE[4] / 164, len(bag))
        k, mine, e = night(kind, n, bag, book, past, rng, cap, apart, L, em); past += mine; out.append(k >= 3); eat.append(len(mine))
        kills = [i for i, d in mine if d]; rng.shuffle(kills)
        for i in kills[:2]:
            if rng.random() < .85:
                p = learnpage(i, L, rng)
                if p and p not in book:
                    if len(book) >= full:
                        rows = {q: reachrow(*q, L) for q in book}; keep = greedy(rows, weights([i for i, _ in past], 2.), full - 1); book.remove(next(q for q in book if q not in keep))
                    book.append(p)
    return out, eat
if __name__ == "__main__":
    cap, apart, L, N = map(float, sys.argv[1:5]); bags = list(map(int, sys.argv[5].split(","))) if len(sys.argv) > 5 else [2, 3, 4, 4]; first = int(sys.argv[6]) if len(sys.argv) > 6 else 6
    EM = np.load(__file__.replace("balance.py", "em12.npz")); em = lambda i: EM["two"][i] if EM["two"][i] == EM["two"][i] else .7
    start = [(base + n, r.INDEX[tuple(p["at"])]) for n, p in enumerate(ST["pages"])]; have = np.any([reachrow(*p, L) for p in start], 0); cov = (have & DIE[4]).sum() / DIE[4].sum()
    print(f"cap {cap} apart {apart} reach {L} bags {bags}; starter pages cover {cov:.2f}")
    kinds = ("random", "rim", "small", "middle", "ring", "nose", "repeat", "gap", "human", "careful", "oracle")
    for doc in ("smart", "fixed", "random"):
        print("doctor packs:", {"smart": "for this player", "fixed": "best general bag", "random": "at random"}[doc])
        for kind in kinds if doc == "smart" else ("nose", "repeat", "human", "careful"):
            res = [career(kind, random.Random(s), cap, apart, L, start, bags, em, doc=doc) for s in range(int(N))]; c = np.array([x[0] for x in res])
            run = [next((i for i, w in enumerate(x[0]) if not w), len(x[0])) for x in res]
            print(f"  {kind:8}", " ".join(f"{100 * x:4.0f}" for x in c.mean(0)), " | mean streak", round(np.mean(run), 1), " bites a night", round(np.mean([x[1] for x in res]), 1))
