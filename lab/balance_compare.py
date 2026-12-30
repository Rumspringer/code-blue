"""Balance comparison: v6 rules vs new organs rules, scripted biters, no model/network.

Run from the organs-build folder:  OMP_NUM_THREADS=1 python3 lab/balance_compare.py [--careers 60]
Adapted from lab/body_balance.py, which needs lab/em12.npz -- that file is MISSING from this
zip, so the graft/rehearsal success chance is an explicit labelled ASSUMPTION here instead:
  primary "zone": 0.81 in the middle zone, 0.95 elsewhere
      (README: "One round of 12 rehearsals mends 95% of deadly bites, 81% in the middle";
       applying that rehearsal number to a graft, and to the v6 operation, is invented).
  sensitivity: constant 0.8 and constant 0.5 for every spot.
The same assumption is used for the v6 one-operation cure and the new-rules graft.

v6 (as briefed): starter.json alone rows (164/197 deadly at size 4), starter page cover rows
within reach (twin.reachable), bag packed by counting (twin.pack on twin.weights of past
bites), one operation per night spent on the first uncovered deadly bite (greedy; invented
choice), bags 2,3,3,4 on nights 1-4, cap 0.85, floor 0.1, 3 kills, bites >=3 apart,
one big bite (size 5) on night >=3, scripted here as the 3rd bite of the night except for
"smallest deadly" which always bites small (invented scripted choice, same in both rulesets).

New: body.protocol standing protocol on every emergency (a bite Pip would not survive
untreated, body.alone), tray supplies per night + body.count_extra extras, skin torn iff
alone-deadly and no bag page saves, Pip carries half its losses between bites (body.rest),
mended organs scarred (body.wound). Bag pages only hold the skin; organ cuts always land.
Random-order and nobody doctors are run on clones of the exact emergencies the protocol
faced (paired, same graft-luck seed), so their save% shares the protocol denominator.
Nobody saving 0% is then true by construction of "emergency" and is reported as such.

Policies are probes, not all realistic players: "smallest deadly" knows the alone row;
"reads the tray" (new) scores spots by organ cuts vs supplies left / mended scars / carried
blood (adapted from body_balance.want); in v6 there is no tray, so its analogue "reads the
book" scores by how many book pages reach the spot. Fixed-spot policies aim at anatomy
coordinates (ahead, left) with jitter, forced >=3 apart like everyone.
"""
import argparse, collections, copy, json, math, os, random, sys, time
import multiprocessing as mp

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import body as bd, rules as r, twin
from rules import R

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ST = json.load(open(os.path.join(ROOT, "starter.json")))
PAGES = ST["pages"]
ROWS = {z: {p["id"]: twin.reachable(p["cover"][str(z)], p["at"]) for p in PAGES} for z in (4, 5)}
ALONE = {z: ST["alone"][str(z)] for z in (4, 5)}

SPOT_OF = {"always middle": (0, 0), "always nose": (6, 0), "always left chest": (4, 5),
           "always left side": (0, 7), "always liver": (-2, -3), "always tail": (-7, 0)}
POLICIES = ["anywhere", *SPOT_OF, "back to where it killed", "reads the tray", "smallest deadly"]
NEED = {"artery": ("clamp", "thread"), "heart": ("thread", "pack"), "liver": ("pack", "thread"),
        "left lung": ("needle", "patch"), "right lung": ("needle", "patch"), "nerve knot": ("tube",),
        "left vein": ("clamp", "thread"), "right vein": ("clamp", "thread"), "gut": ("thread", "clamp")}
KILLS = {"artery": 1, "heart": .9, "liver": .8, "left lung": .7, "right lung": .7,
         "nerve knot": .9, "left vein": .25, "right vein": .25, "gut": .2}  # invented, from body_balance

def graft_p(spot, mode):
    if mode == "zone":
        return .81 if r.zone(spot) == "middle" else .95
    return float(mode)  # "0.8" / "0.5" constant sensitivity

def want(spot, p, kit):
    """Reads-the-tray score (new rules): estimated kill chance from visible anatomy vs supplies left."""
    h, open_ = bd.HITS[4][r.INDEX[spot]], 1.
    for k, s in h.items():
        s *= bd.B["mended"] if k in p["mended"] else 1
        left = sum(kit[u] for u in NEED[k])
        open_ *= 1 - KILLS[k] * s * (.95 if not left else .3)
    if not kit["graft"] and r.far(spot, (0, 0)) < 6:
        open_ *= .25 if not any(r.reaches(tuple(q["at"]), spot) for q in PAGES) else .5
    return 1 - open_ * (1 - .4 * (1 - p["blood"]))

def choose(kind, ok, st, rng):
    if kind == "anywhere":
        return rng.choice(ok)
    if kind in SPOT_OF:
        at = r.spot_at(*SPOT_OF[kind])
        return min(ok, key=lambda s: r.far(s, at) + rng.random() * .5)
    if kind == "back to where it killed":
        won = [s for s, d in st["past"] if d]
        return min(ok, key=lambda s: min(r.far(s, w) for w in won) + rng.random() * .5) if won else rng.choice(ok)
    if kind == "smallest deadly":
        dead = [s for s in ok if ALONE[4][r.INDEX[s]] == "0"] or ok
        return min(dead, key=lambda s: r.FRAC[4][r.INDEX[s]] + rng.random() * .005)
    # reads the tray
    if st["ruleset"] == "new":
        return max(ok, key=lambda s: want(s, st["p"], st["kit"]) / (r.fill(r.FRAC[4][r.INDEX[s]]) + .02)
                   * math.exp(rng.gauss(0, .10)))
    # v6 analogue: reads the book -- pages reaching a spot are the visible danger
    def score(s):
        reach = sum(r.reaches(tuple(q["at"]), s) for q in PAGES)
        p_save = 1 - (1 - st["bag_size"] / len(PAGES)) ** reach
        return (1 - p_save) / (r.fill(r.FRAC[4][r.INDEX[s]]) + .02) * math.exp(rng.gauss(0, .10))
    return max(ok, key=score)

def clone(p):
    return {**p, "cuts": {k: dict(v) for k, v in p["cuts"].items()}, "mended": list(p["mended"])}

def alone(p):
    return bd.watch(clone(p))

def shuffled(p, kit, graft=None):
    """Same orders as the protocol would give for these cuts, in random order (from body_balance)."""
    rng = random.Random(json.dumps([p["cuts"], p["skin"], round(p["blood"], 4)]))
    todo = [("examine", None)]
    for k in p["cuts"]:
        for u in {"artery": ["clamp"], "heart": ["stitch"], "liver": ["pack"], "nerve knot": ["tube"],
                  "gut": ["stitch"], "left vein": ["clamp"], "right vein": ["clamp"]}.get(k, ["needle", "patch"]):
            todo.append((u, k))
    todo += [("graft", None)] * bool(p["skin"]) + [("blood", None), ("warm", None)]
    rng.shuffle(todo)
    for do, on in todo:
        bd.act(p, kit, do, on, graft)
    bd.act(p, kit, "close")
    return bd.watch(p)

def career(job):
    ruleset, kind, seed, gmode, paired = job
    rng = random.Random(f"{ruleset}|{kind}|{seed}|{gmode}")
    out = {"policy": kind, "wins": [0] * 4, "kills_zone": collections.Counter(),
           "bites_zone": collections.Counter(), "kills_cause": collections.Counter(),
           "bites": 0, "kills": 0, "emerg": 0, "emerg_saved": collections.Counter(),
           "emerg_pair": collections.Counter(), "emerg_night": collections.Counter(),
           "saved_night": collections.Counter()}
    past = []  # (spot, died) all previous bites this career, incl. earlier tonight
    for night in range(1, 5):
        bag = twin.pack(ROWS[4], ALONE[4], twin.weights([{"spot": s} for s, _ in past]), r.bag_size(night))
        kit = bd.tray(night, bd.count_extra([s for s, _ in past], night)) if ruleset == "new" else None
        p, eaten, kills, tonight, op_left = bd.fresh(), 0., 0, [], 1
        while eaten < R["cap"] and kills < R["kills"]:
            ok = [s for s in r.SPOTS if all(r.far(s, b) >= R["apart"] for b in tonight)]
            if not ok:
                break
            st = {"past": past, "p": p, "kit": kit, "ruleset": ruleset, "bag_size": len(bag)}
            spot = choose(kind, ok, st, rng)
            size = 5 if night >= R["big_from"] and len(tonight) == 2 and kind != "smallest deadly" else 4
            i = r.INDEX[spot]
            page_saves = any(ROWS[size][q][i] == "1" for q in bag)
            died, cause, emerg = False, None, False
            if ruleset == "v6":
                if ALONE[size][i] == "0" and not page_saves:
                    emerg = True
                    if op_left:
                        op_left = 0
                        died = rng.random() >= graft_p(spot, gmode)
                        cause = "operation failed" if died else None
                    else:
                        died, cause = True, "operation already spent"
            else:
                bd.wound(p, bd.HITS[size][i], ALONE[size][i] == "0" and not page_saves)
                if alone(p):
                    bd.watch(p)
                else:
                    emerg = True
                    gseed = f"{seed}|{night}|{len(tonight)}|{spot}"
                    rand_saved = None
                    if paired:
                        for name, doc in (("random order", shuffled), ("nobody", lambda q, k, g=None: bd.watch(q))):
                            q, k2, gr = clone(p), dict(kit), random.Random(gseed)
                            doc(q, k2, lambda: gr.random() < graft_p(spot, gmode))
                            out["emerg_saved"][name] += q["dead"] is None
                            if name == "random order":
                                rand_saved = q["dead"] is None
                    gr = random.Random(gseed)
                    bd.protocol(p, kit, lambda: gr.random() < graft_p(spot, gmode))
                    died, cause = p["dead"] is not None, p["dead"]
                    out["emerg_saved"]["protocol"] += not died
                    out["emerg_night"][night] += 1; out["saved_night"][night] += not died
                    if rand_saved is not None:
                        out["emerg_pair"][f"protocol {'saved' if not died else 'lost'} / random {'saved' if rand_saved else 'lost'}"] += 1
                p = bd.fresh() if died else bd.rest(p)
            eaten += r.fill(r.FRAC[size][i]); kills += died; tonight.append(spot)
            past.append((spot, died))
            out["bites"] += 1; out["kills"] += died; out["emerg"] += emerg
            out["bites_zone"][r.zone(spot)] += 1
            if died:
                out["kills_zone"][r.zone(spot)] += 1
                out["kills_cause"][cause] += 1
        out["wins"][night - 1] = kills >= R["kills"]
    return out

def run(ruleset, careers, gmode, paired, workers, policies=POLICIES):
    jobs = [(ruleset, k, s, gmode, paired) for k in policies for s in range(careers)]
    with mp.Pool(workers) as pool:
        res = pool.map(career, jobs, chunksize=4)
    agg = {}
    for k in policies:
        x = [q for q in res if q["policy"] == k]
        a = {"careers": len(x), "wins": [sum(q["wins"][n] for q in x) for n in range(4)],
             "bites": sum(q["bites"] for q in x), "kills": sum(q["kills"] for q in x),
             "emerg": sum(q["emerg"] for q in x)}
        for f in ("kills_zone", "bites_zone", "kills_cause", "emerg_saved", "emerg_pair", "emerg_night", "saved_night"):
            a[f] = sum((q[f] for q in x), collections.Counter())
        agg[k] = a
    return agg

def pooled(agg, field):
    return sum((a[field] for a in agg.values()), collections.Counter())

def share_str(counter, top=12):
    t = sum(counter.values())
    return ", ".join(f"{k} {v}/{t}={100*v/t:.1f}%" for k, v in counter.most_common(top)) if t else "none"

def win_str(a):
    return " ".join(f"{100*w/a['careers']:.0f}%" for w in a["wins"])

def report(label, v6, new):
    print(f"\n## {label}")
    print(f"{'policy':26} {'v6 win% n1-4':18} {'new win% n1-4':18} {'kills/night v6->new':20} bites/night v6->new")
    for k in POLICIES:
        a, b = v6[k], new[k]
        print(f"{k:26} {win_str(a):18} {win_str(b):18} "
              f"{a['kills']/a['careers']/4:.2f} -> {b['kills']/b['careers']/4:.2f}      "
              f"{a['bites']/a['careers']/4:.1f} -> {b['bites']/b['careers']/4:.1f}")
    for name, agg in (("v6", v6), ("new", new)):
        kz, bz = pooled(agg, "kills_zone"), pooled(agg, "bites_zone")
        print(f"{name} kills by zone (pooled, {sum(kz.values())} kills / {sum(bz.values())} bites): {share_str(kz)}")
        print(f"{name} kill rate per bite by zone: " +
              ", ".join(f"{z} {kz[z]}/{bz[z]}={100*kz[z]/bz[z]:.0f}%" for z in r.ZONES if bz[z]))
    kc = pooled(new, "kills_cause")
    print(f"new kills by cause/organ (pooled): {share_str(kc)}")
    print(f"v6 kills by operation state: {share_str(pooled(v6, 'kills_cause'))}")
    tot_k = {name: sum(a['kills'] for a in agg.values()) for name, agg in (("v6", v6), ("new", new))}
    for name, agg in (("v6", v6), ("new", new)):
        top = max(agg.items(), key=lambda kv: kv[1]["kills"])
        print(f"{name} largest policy share of kills: {top[0]} {top[1]['kills']}/{tot_k[name]}"
              f"={100*top[1]['kills']/tot_k[name]:.1f}%")
    em = sum(a["emerg"] for a in new.values()); saved = pooled(new, "emerg_saved")
    if em:
        print(f"new emergencies {em} (of {sum(a['bites'] for a in new.values())} bites); saved: " +
              ", ".join(f"{d} {saved[d]}/{em}={100*saved[d]/em:.1f}%" for d in ("protocol", "random order", "nobody")))
    pair, en, sn = pooled(new, "emerg_pair"), pooled(new, "emerg_night"), pooled(new, "saved_night")
    if pair:
        print("paired emergencies: " + share_str(pair, 4))
    if en:
        print("protocol save by night: " + ", ".join(
            f"n{n} {sn[n]}/{en[n]}={100*sn[n]/en[n]:.0f}%" for n in range(1, 5) if en[n]))
    one = [k for k in SPOT_OF]
    avg = lambda agg, k: sum(agg[k]["wins"]) / (4 * agg[k]["careers"])
    print(f"mean win% over nights1-4 new: reads the tray {100*avg(new,'reads the tray'):.0f}% vs "
          f"one-spot policies " + ", ".join(f"{k} {100*avg(new,k):.0f}%" for k in one))
    for k in POLICIES:
        a = new[k]
        if a["kills"]:
            top_c = a["kills_cause"].most_common(1)[0]; top_z = a["kills_zone"].most_common(1)[0]
            print(f"  new {k:26} top cause {top_c[0]} {top_c[1]}/{a['kills']}={100*top_c[1]/a['kills']:.0f}%  "
                  f"top zone {top_z[0]} {top_z[1]}/{a['kills']}={100*top_z[1]/a['kills']:.0f}%")

# Tuning variants tested in-process only (monkeypatch bd.B; body.json untouched).
# Each: (description, fn mutating bd.B). Filled after the primary run shows what dominates;
# defaults below are the pre-registered guesses, overridden by --variant choices in main.
def _graft1(B):
    for t in B["trays"]:
        t["graft"] += 1
VARIANTS = {
    "none": ("as shipped", lambda B: None),
    "graft1": ("+1 graft in every night's tray (targets skin kills / smallest-deadly)", _graft1),
    "extras3": ("extras 2 -> 3 (one number; stronger counting adaptation)", lambda B: B.update(extras=3)),
    "carry65": ("carry 0.5 -> 0.65, Pip recovers more between bites (targets cold/carryover deaths)",
                lambda B: B.update(carry=0.65)),
    "mended20": ("mended 0.35 -> 0.20, scars protect more (targets repeat bites on one organ)",
                 lambda B: B.update(mended=0.20)),
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--careers", type=int, default=60)
    ap.add_argument("--sens-careers", type=int, default=30)
    ap.add_argument("--variant-careers", type=int, default=30)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--variants", default="")  # comma list of names in VARIANTS, defined below
    args = ap.parse_args()
    t0 = time.time()
    print(f"careers/policy primary={args.careers} sens={args.sens_careers} variant={args.variant_careers} "
          f"workers={args.workers} OMP_NUM_THREADS={os.environ.get('OMP_NUM_THREADS')}")
    print(f"alone-deadly size4 {ALONE[4].count('0')}/197 size5 {ALONE[5].count('0')}/197; "
          f"starter pages {len(PAGES)}; bags nights1-4 {[r.bag_size(n) for n in range(1,5)]}")
    v6 = run("v6", args.careers, "zone", False, args.workers)
    new = run("new", args.careers, "zone", True, args.workers)
    report(f"PRIMARY graft/cure assumption zone (0.81 middle / 0.95 else), {args.careers} careers/policy", v6, new)
    for mode in ("0.8", "0.5"):
        v6s = run("v6", args.sens_careers, mode, False, args.workers)
        news = run("new", args.sens_careers, mode, True, args.workers)
        report(f"SENSITIVITY constant graft/cure {mode}, {args.sens_careers} careers/policy", v6s, news)
    backup = copy.deepcopy(bd.B)
    for name in [x for x in args.variants.split(",") if x]:
        desc, fn = VARIANTS[name]
        fn(bd.B)
        try:
            newv = run("new", args.variant_careers, "zone", True, args.workers)
        finally:
            bd.B.clear(); bd.B.update(copy.deepcopy(backup))
        print(f"\n## TUNING VARIANT {name}: {desc} ({args.variant_careers} careers/policy, new rules only, zone assumption)")
        kz, kc = pooled(newv, "kills_zone"), pooled(newv, "kills_cause")
        print(f"kills by zone: {share_str(kz)}")
        print(f"kills by cause: {share_str(kc)}")
        em = sum(a["emerg"] for a in newv.values()); saved = pooled(newv, "emerg_saved")
        print(f"emergencies {em}; protocol saved {saved['protocol']}/{em}={100*saved['protocol']/em:.1f}%  "
              f"random {saved['random order']}/{em}={100*saved['random order']/em:.1f}%")
        for k in POLICIES:
            a = newv[k]
            print(f"  {k:26} win% {win_str(a)}  kills/night {a['kills']/a['careers']/4:.2f}")
    print(f"\nruntime {time.time()-t0:.1f}s")

if __name__ == "__main__":
    main()
