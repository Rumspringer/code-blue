"""The plain-code twin. It gets the same bites as the doctor and packs its own bag by counting. No model. Its score is shown beside the doctor's.
It is also the clearly marked stand-in where no model can be."""
import math
import rules as r
from rules import R

def weights(bites, floor=.15):
    """How likely each spot of Pip is to be bitten next, going by past bites (newest count most)."""
    w = [floor / len(r.SPOTS)] * len(r.SPOTS)
    if not bites:
        return [math.exp(-(s[0] ** 2 + s[1] ** 2) / 32) for s in r.SPOTS]        # newcomers go for the middle
    for age, b in enumerate(reversed(bites[-20:])):
        k = [math.exp(-r.far(s, tuple(b["spot"])) ** 2 / 8) for s in r.SPOTS]
        t = sum(k)
        w = [a + .85 ** age * x / t for a, x in zip(w, k)]
    return w

def reachable(row, at):
    """The bites a page saves and may be tried on: what its numbers save, within reach of the spot it was made for."""
    return "".join(c if r.reaches(tuple(at), s) else "0" for c, s in zip(row, r.SPOTS))

def pack(rows, alone, w, n):
    """rows: {page id: string of 0/1 per spot}. Greedy: each page is the one that adds the most of what is still open."""
    open_, out = [x if a == "0" else 0 for x, a in zip(w, alone)], []
    for _ in range(min(n, len(rows))):
        best = max((i for i in rows if i not in out), key=lambda i: (sum(x for x, c in zip(open_, rows[i]) if c == "1"), -i))
        out.append(best)
        open_ = [0 if c == "1" else x for x, c in zip(open_, rows[best])]
    return out

def guess(firsts, promise=None, kept=0, broken=0):
    """The zone of tomorrow's first bite: the promise if this player keeps them, else where they began most often of late."""
    if promise and kept >= broken:
        return r.zone(tuple(promise))
    if not firsts:
        return "middle"
    score = {}
    for age, s in enumerate(reversed(firsts[-10:])):
        z = r.zone(tuple(s))
        score[z] = score.get(z, 0) + .8 ** age
    return max(score, key=score.get)
