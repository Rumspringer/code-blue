"""Scripted biters against the standing protocol, whole nights with the new insides. No model, no server.
python3 lab/body_balance.py [careers]      One doctor for all: a bag packed by counting (as in the game), a protocol in plain code, supplies per night.
The chance that a graft works comes from lab/em12.npz (12 real rehearsals of every spot, measured), the verdict of a carried page from its real cover row."""
import sys; sys.path.insert(0, __file__.rsplit("/", 2)[0])
import collections, json, math, random
import multiprocessing as mp
import numpy as np
import body as bd, rules as r, twin
from rules import R
HERE = __file__.rsplit("/", 1)[0]
ST = json.load(open(HERE + "/../starter.json")); ONE = np.load(HERE + "/em12.npz")["one"]
PAGES = ST["pages"]; ROWS = {z: {p["id"]: twin.reachable(p["cover"][z], p["at"]) for p in PAGES} for z in ("4", "5")}
CHANCE = [1. if x != x else float(x) for x in ONE]
SPOT_OF = {"always the middle": (0, 0), "always the nose": (6, 0), "always the left chest": (4, 5), "always the right chest": (4, -5), "always the liver": (-2, -3), "always the left side": (0, 7), "always the right side": (0, -7), "always the tail": (-7, 0)}
KINDS = ["anywhere", *SPOT_OF, "back to where it killed", "biggest bites", "smallest bites", "reads the tray", "sees everything"]
NEED = {"artery": ("clamp", "thread"), "heart": ("thread", "pack"), "liver": ("pack", "thread"), "left lung": ("needle", "patch"), "right lung": ("needle", "patch"), "nerve knot": ("tube",),
        "left vein": ("clamp", "thread"), "right vein": ("clamp", "thread"), "gut": ("thread", "clamp")}
KILLS = {"artery": 1, "heart": .9, "liver": .8, "left lung": .7, "right lung": .7, "nerve knot": .9, "left vein": .25, "right vein": .25, "gut": .2}

def want(spot, size, p, kit, bag, dead_pages):
    """What a player who reads the page can work out: which cuts can still be answered, what is mended, whether a page may cover the skin."""
    h, open_ = bd.HITS[size][r.INDEX[spot]], 1.
    for k, s in h.items():
        s *= .35 if k in p["mended"] else 1
        left = sum(kit[u] for u in NEED[k])
        open_ *= 1 - KILLS[k] * s * (.95 if not left else .3)
    if not kit["graft"] and r.far(spot, (0, 0)) < 6:
        open_ *= .25 if not any(r.reaches(q["at"], spot) for q in PAGES) else .5
    return 1 - open_ * (1 - .4 * (1 - p["blood"]))

def choose(kind, ok, st, rng):
    i = lambda s: r.INDEX[s]
    if kind == "anywhere": return rng.choice(ok)
    if kind in SPOT_OF:
        at = r.spot_at(*SPOT_OF[kind]); return min(ok, key=lambda s: r.far(s, at) + rng.random() * .5)
    if kind == "back to where it killed":
        won = [s for s, d in st["past"][-12:] if d]
        return min(ok, key=lambda s: min([r.far(s, w) for w in won]) + rng.random() * .5) if won else rng.choice(ok)
    if kind == "biggest bites": return max(ok, key=lambda s: r.FRAC[4][i(s)] + rng.random() * .03)
    if kind == "smallest bites": return min(ok, key=lambda s: r.FRAC[4][i(s)] + rng.random() * .03)
    if kind == "reads the tray": return max(ok, key=lambda s: want(s, 4, st["p"], st["kit"], None, None) / (r.fill(r.FRAC[4][i(s)]) + .06) * math.exp(rng.gauss(0, .15)))
    def sure(s):                                                    # tries every spot against the protocol, as nobody can by hand
        dead = strike(json.loads(json.dumps(st["p"])), dict(st["kit"]), s, 4, st["bag"], random.Random(1))[0]
        return (dead is not None) / (r.fill(r.FRAC[4][i(s)]) + .06) + rng.random() * .001
    return max(ok, key=sure)

def strike(p, kit, spot, size, bag, rng, doctor=bd.protocol):
    i = r.INDEX[spot]
    skin = ST["alone"][str(size)][i] == "0" and not any(ROWS[str(size)][q][i] == "1" for q in bag)
    bd.wound(p, bd.HITS[size][i], skin)
    if bd.alone(p):
        bd.watch(p); return None, "alone"
    doctor(p, kit, lambda: rng.random() < CHANCE[i])
    return p["dead"], "operated"

def night(kind, n, past, rng, doctor=bd.protocol, trays=None):
    kit, p, bites, eaten, kills = bd.tray(n, bd.count_extra([s for s, _ in past], n)), bd.fresh(), [], 0, 0
    bag = twin.pack(ROWS["4"], ST["alone"]["4"], twin.weights([{"spot": s} for s, _ in past]), r.bag_size(n)); big = n >= R["big_from"]
    while eaten < R["cap"] and kills < R["kills"]:
        ok = [s for s in r.SPOTS if all(r.far(s, b[0]) >= R["apart"] for b in bites)]
        if not ok: break
        s = choose(kind, ok, {"past": past, "p": p, "kit": kit, "bag": bag}, rng); size = 5 if big and len(bites) == 2 and kind != "smallest bites" else 4
        dead, how = strike(p, kit, s, size, bag, rng, doctor)
        eaten += r.fill(r.FRAC[size][r.INDEX[s]]); kills += dead is not None; bites.append((s, dead, how, p["t"], sum(kit.values())))
        p = bd.fresh() if dead else bd.rest(p)
    return kills >= R["kills"], bites

def career(job):
    kind, seed, doc = job; rng, past, out = random.Random(seed), [], []
    for n in range(1, 5):
        won, bites = night(kind, n, past, rng, DOCTORS[doc]); past += [(b[0], b[1] is not None) for b in bites]; out.append((won, bites))
    return kind, out

def shuffled(p, kit, graft=None, step=None):
    """The same orders as the protocol for the same cuts, in random order: is it the order that saves?"""
    rng = random.Random(json.dumps([p["cuts"], p["skin"], p["blood"]])); todo = [("examine", None)]
    for k in p["cuts"]:
        for u in {"artery": ["clamp"], "heart": ["stitch"], "liver": ["pack"], "nerve knot": ["tube"], "gut": ["stitch"], "left vein": ["clamp"], "right vein": ["clamp"]}.get(k, ["needle", "patch"]): todo.append((u, k))
    todo += [("graft", None)] * p["skin"] + [("blood", None), ("warm", None)]; rng.shuffle(todo)
    for do, on in todo: bd.act(p, kit, do, on, graft)
    bd.act(p, kit, "close"); return bd.watch(p)

def nobody(p, kit, graft=None, step=None): return bd.watch(p)
DOCTORS = {"protocol": bd.protocol, "random order": shuffled, "nobody": nobody}

def share(c, top=9):
    t = sum(c.values()) or 1; return ", ".join(f"{k} {100 * v / t:.0f}%" for k, v in c.most_common(top))

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    with mp.Pool(4) as pool: res = pool.map(career, [(k, s, "protocol") for k in KINDS for s in range(n)], chunksize=8)
    cause, zone, bz = collections.Counter(), collections.Counter(), collections.Counter()
    print(f"{'player':26} nights won 1-4        kills a night  bites  causes")
    for k in KINDS:
        x = [q[1] for q in res if q[0] == k]; c = collections.Counter(b[1] for c4 in x for _, bs in c4 for b in bs if b[1]); al = [b for c4 in x for _, bs in c4 for b in bs]
        print(f"{k:26}", " ".join(f"{100 * sum(c4[i][0] for c4 in x) / len(x):3.0f}%" for i in range(4)), f"   {sum(c.values()) / len(x) / 4:.2f}   {len(al) / len(x) / 4:.1f}  ", share(c, 5))
        if k != "sees everything":
            cause += c
            for b in al: z = r.zone(b[0]); bz[z] += 1; zone[z] += b[1] is not None
    print("kills by cause:", share(cause)); print("kills by zone: ", share(zone)); print("deadly share of bites by zone:", ", ".join(f"{z} {100 * zone[z] / bz[z]:.0f}%" for z in r.ZONES if bz[z]))
    for doc in ("random order", "nobody", "protocol"):
        with mp.Pool(4) as pool: q = pool.map(career, [(k, s, doc) for k in KINDS[:-1] for s in range(max(4, n // 4))], chunksize=8)
        al = [b for _, c4 in q for _, bs in c4 for b in bs]; em = [b for b in al if b[2] == "operated"]
        print(f"{doc}: saves {100 * sum(b[1] is None for b in em) / len(em):.0f}% of {len(em)} emergencies; player wins {100 * np.mean([w for _, c4 in q for w, _ in c4]):.0f}% of nights")
