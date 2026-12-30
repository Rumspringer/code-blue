"""Pip: Lenia's Orbium (Bert Chan's data), one fixed pose, bites and surgeries. Needs numpy. web/sim.js holds the same rules.

A bite is a disc removed at a whole-cell offset (dy, dx) from the middle of the body. A surgery is six numbers:
[graft, boost, turn, reach, width, dose]: how much of the mirrored good side is laid over the wound, how much every cell
is strengthened, then a round patch, `reach` cells from the middle towards the bite (turned by `turn` radians)."""
import json
from pathlib import Path
import numpy as np

N, R, T, MU, SG = 64, 13, 10, .15, .015
STEPS = 300                                                   # after which a patient is judged
LOW, HIGH = (0, .9, -np.pi, 0, 2, 0), (1, 1.6, np.pi, 12, 6, .5)      # the limits of the six numbers

def _kernel():
    i = np.mgrid[0:N, 0:N] - N // 2
    d = np.sqrt((i ** 2).sum(0)) / R
    with np.errstate(all="ignore"):
        k = np.nan_to_num((d < 1) * np.exp(4 - 1 / (d * (1 - d))))
    return np.fft.rfft2(np.fft.ifftshift(k / k.sum()))
K = _kernel()

def step(a, n=1):                                             # a: (..., N, N)
    for _ in range(n):
        u = np.fft.irfft2(np.fft.rfft2(a) * K, s=(N, N))
        a = np.clip(a + (2 * np.exp(-((u - MU) / SG) ** 2 / 2) - 1) / T, 0, 1)
    return a

def wrap(d):
    return (d + N / 2) % N - N / 2

_TH = 2 * np.pi * np.arange(N) / N
def com(a):                                                   # (..., N, N) -> (..., 2): y, x
    return np.stack([np.arctan2((a.sum(x) * np.sin(_TH)).sum(-1), (a.sum(x) * np.cos(_TH)).sum(-1)) * N / (2 * np.pi) % N for x in (-1, -2)], -1)

def _healthy():
    cells = np.array(json.loads((Path(__file__).parent / "orbium.json").read_text()))
    a = np.zeros((N, N))
    a[10:10 + cells.shape[0], 10:10 + cells.shape[1]] = cells
    return step(a, 100)

H = _healthy()                                                # the one pose Pip is always frozen in
C = com(H)
MASS, AREA = H.sum(), (H > .1).sum()
_v = wrap(com(step(H, 5)) - C)
V = _v / np.linalg.norm(_v)                                   # where it is going
SPEED = np.linalg.norm(wrap(com(step(H, 20)) - C))
_Y, _X = np.mgrid[0:N, 0:N]

def recovered(a):
    """For each body in the batch: does it look and move like Pip again?"""
    a = np.atleast_3d(a.T).T if a.ndim == 2 else a
    m, area = a.sum((1, 2)), (a > .1).sum((1, 2))
    ok = (.9 * MASS < m) & (m < 1.1 * MASS) & (.85 * AREA < area) & (area < 1.15 * AREA)
    if ok.any():
        b = a[ok]
        ok[ok] = np.linalg.norm(wrap(com(step(b, 20)) - com(b)), axis=-1) > .7 * SPEED
    return ok

def bite(spot, size=4):
    """(the body without that disc, the share of the body gone)"""
    hole = wrap(_Y - C[0] - spot[0]) ** 2 + wrap(_X - C[1] - spot[1]) ** 2 <= size * size
    return np.where(hole, 0, H), float(H[hole].sum() / MASS)

def facing(spot):
    return float(np.arctan2(spot[0], spot[1])) if spot[0] or spot[1] else float(np.arctan2(V[0], V[1]))

def _mirror(a):
    d = np.stack([wrap(_Y - C[0]), wrap(_X - C[1])])
    r = 2 * V[:, None, None] * np.tensordot(V, d, 1) - d
    py, px = C[0] + r[0], C[1] + r[1]
    y0, x0 = np.floor(py).astype(int), np.floor(px).astype(int)
    fy, fx = py - y0, px - x0
    g = lambda i, j: a[i % N, j % N]
    return g(y0, x0) * (1 - fy) * (1 - fx) + g(y0 + 1, x0) * fy * (1 - fx) + g(y0, x0 + 1) * (1 - fy) * fx + g(y0 + 1, x0 + 1) * fy * fx

def operate(body, spot, surgeries):
    """The bitten body after each surgery: (len(surgeries), N, N)."""
    both, turn0, out = np.maximum(body, _mirror(body)), facing(spot), []
    for graft, boost, turn, reach, width, dose in surgeries:
        x = np.clip(((1 - graft) * body + graft * both) * boost, 0, 1)
        q = C[0] + reach * np.sin(turn0 + turn), C[1] + reach * np.cos(turn0 + turn)
        out.append(np.clip(x + dose * (wrap(_Y - q[0]) ** 2 + wrap(_X - q[1]) ** 2 <= width * width), 0, 1))
    return np.stack(out)

def judge(bodies):
    """(lives, steps it lasted) for each body after STEPS steps. The plainly lost (nothing left, or grown over everything) stop early."""
    ok, lasted, live, a = np.zeros(len(bodies), bool), np.full(len(bodies), STEPS), np.arange(len(bodies)), bodies
    for t in range(25, STEPS + 1, 25):
        a = step(a, 25)
        m = a.sum((1, 2))
        keep = (m > .1 * MASS) & (m < 4 * MASS)
        lasted[live[~keep]] = t
        a, live = a[keep], live[keep]
        if not len(live):
            return ok, lasted
    ok[live] = recovered(a)
    return ok, lasted

def try_out(spot, size, surgeries):
    """For each surgery: does Pip live? None in the list stands for doing nothing."""
    body, _ = bite(spot, size)
    todo = [s for s in surgeries if s is not None]
    after = operate(body, spot, todo) if todo else np.zeros((0, N, N))
    ok, _ = judge(np.concatenate([after, body[None]]) if len(todo) < len(surgeries) else after)
    it = iter(ok)
    return [bool(ok[-1]) if s is None else bool(next(it)) for s in surgeries]
