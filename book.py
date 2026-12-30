"""The doctor's memory on disk, and the hands that work for it: copies are run here, numbers are searched here. No decisions are made here."""
import hashlib, json, os, threading, time
from pathlib import Path
import numpy as np
import engine as e
import rules as r
from rules import R

PUSH = {"as is": (0, 0, 0, 0, 0, 0), "more graft": (.3, 0, 0, 0, 0, 0), "less graft": (-.3, 0, 0, 0, 0, 0), "stronger": (0, .15, 0, 0, 0, .1),
        "gentler": (0, -.1, 0, 0, 0, -.1), "bigger patch": (0, 0, 0, 0, 1.3, 0), "smaller patch": (0, 0, 0, 0, -1.3, 0), "closer": (0, 0, 0, -3, 0, 0),
        "further": (0, 0, 0, 3, 0, 0), "turn left": (0, 0, -.6, 0, 0, 0), "turn right": (0, 0, .6, 0, 0, 0), "wild": (0, 0, 0, 0, 0, 0)}
LOOSE = np.array([.1, .05, .25, 1, .45, .05])               # how far copies of one plan differ from each other
SIM = threading.Semaphore(2)                                 # simulations at once: a small Sprite has few cores

def limit(s):
    s = [float(x) for x in s]
    s[2] = (s[2] + np.pi) % (2 * np.pi) - np.pi
    return [round(float(min(max(x, lo), hi)), 3) for x, lo, hi in zip(s, e.LOW, e.HIGH)]

def draw(rng):
    """A surgery from nothing."""
    return limit([rng.uniform(0, 1), rng.uniform(.9, 1.6), rng.normal(0, .9) if rng.random() < .7 else rng.uniform(-np.pi, np.pi),
                  rng.uniform(0, 12), rng.uniform(2, 6), rng.uniform(0, .5)])

def variants(rng, start, push, n):
    """n surgeries around a plan: start is six numbers, or None for nothing; push is a key of PUSH."""
    d, wide = np.array(PUSH[push]), 3 if push == "wild" else 1
    if start is None:
        return [limit(np.array(draw(rng)) + d) for _ in range(n)]
    base = np.array(start) + d
    return [limit(base)] * (push != "wild") + [limit(base + wide * LOOSE * rng.normal(size=6)) for _ in range(n - (push != "wild"))]

def rehearse(spot, size, surgeries):
    with SIM:
        return e.judge(e.operate(e.bite(spot, size)[0], spot, surgeries))

def practise(rng, spot, size, start=None, push="as is", copies=60):
    """Sixty copies of one bite, in three goes; each go follows the copy that lasted longest. (best surgery or None, how many lived, longest)"""
    lived, best, top = [], start, -1
    for go in range(3):
        n = copies // 3
        near = variants(rng, best, push if go == 0 else "as is", n // 2) if best is not None else []
        todo = near + [draw(rng) for _ in range(n - len(near))]
        ok, lasted = rehearse(spot, size, todo)
        lived += [s for s, o in zip(todo, ok) if o]
        i = int(np.argmax(lasted))
        if lived:
            best = lived[-1]
        elif lasted[i] > top:
            best, top = todo[i], int(lasted[i])
    if not lived:
        return None, 0, top
    if len(lived) == 1:
        return lived[0], 1, e.STEPS
    pick = [lived[i] for i in rng.permutation(len(lived))[:5]]     # of a few that lived, keep the one that saves the most bites around it
    around = [s for s in r.SPOTS if r.reaches(spot, s) and (s[0] + s[1] - spot[0] - spot[1]) % 2 and s[0] % 2]
    reach = np.sum([rehearse(s, size, pick)[0] for s in around], 0)
    return pick[int(np.argmax(reach))], len(lived), e.STEPS

def bits(row):
    return "".join("1" if x else "0" for x in row)

class Cover:
    """Which bites a page saves. Worked out once, kept on disk; the game looks its answers up here."""
    def __init__(self, folder):
        self.dir, self.mem, self.lock = Path(folder) / "cover", {}, threading.RLock()
        self.dir.mkdir(parents=True, exist_ok=True)

    def _name(self, p, size):
        return hashlib.sha1(json.dumps([[round(float(x), 3) for x in p["s"]] + list(p["at"]) if p else None, size]).encode()).hexdigest()[:20]

    def put(self, p, size, row):
        with self.lock:
            self.mem[self._name(p, size)] = row

    def _known(self, p, size):
        k = self._name(p, size)
        if k not in self.mem:
            try:
                row = (self.dir / k).read_text()
            except OSError:
                return None
            if len(row) != len(r.SPOTS) or set(row) - set("01"):
                return None
            self.put(p, size, row)
        return self.mem[k]

    def row(self, p, size=R["size"]):
        """The answer for all bites as a string of 0 and 1. A page saves nothing out of its reach. p is None: Pip is left alone."""
        row = self._known(p, size)
        if row:
            return row
        out, todo = ["0"] * len(r.SPOTS), [i for i, q in enumerate(r.SPOTS) if p is None or r.reaches(tuple(p["at"]), q)]
        for n in range(0, len(todo), 33):
            part = todo[n:n + 33]
            body = [e.bite(r.SPOTS[i], size)[0] for i in part]
            with SIM:
                ok = e.judge(np.stack(body) if p is None else np.concatenate([e.operate(b, r.SPOTS[i], [p["s"]]) for b, i in zip(body, part)]))[0]
            for i, x in zip(part, ok):
                out[i] = "1" if x else "0"
        row = "".join(out)
        tmp = self.dir / f"{self._name(p, size)}.{threading.get_ident()}.tmp"
        tmp.write_text(row); os.replace(tmp, self.dir / self._name(p, size))
        self.put(p, size, row)
        return row

    def saves(self, p, spot, size):
        if not r.reaches(tuple(p["at"]), spot):
            return False
        row = self._known(p, size)
        return row[r.INDEX[spot]] == "1" if row else bool(rehearse(spot, size, [p["s"]])[0][0])

class Disk:
    def __init__(self, folder):
        self.dir, self.lock = Path(folder), threading.RLock()
        (self.dir / "files").mkdir(parents=True, exist_ok=True)

    def load(self, name, empty):
        try:
            d = json.loads((self.dir / name).read_text())
            return d if isinstance(d, type(empty)) else empty
        except (OSError, ValueError):
            return empty

    def save(self, name, data):
        with self.lock:
            tmp = self.dir / (name + f".{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps(data)); os.replace(tmp, self.dir / name)
