"""The model gate: can this model be Dr. Maybe? Run it before anything is opened to anyone.

python3 gate.py make                      writes gate_cases.json (20 emergencies, 20 mornings; no model needed)
python3 gate.py run URL MODEL [most]      sends them through the real doctor loop to URL; stops after `most` questions (default 45, a free day's worth)

An emergency counts as usable if the model gave at least one valid tool call inside 20 seconds of waiting; a morning, if it ended packed inside 45.
Packing is scored on the bites the same scripted player makes the next night (they were fixed beforehand and do not react to the bag), next to the plain-code
twin packing from the same book, and to a bag drawn at random. The report says how many of the cases were reached."""
import itertools, json, random, statistics, sys, tempfile, time
from pathlib import Path
import numpy as np
import body as bd
import book as b
import doctor as d
import game
import rules as r
import twin
from rules import R

CASES = Path(__file__).with_name("gate_cases.json")
at = r.spot_at
# scripted players: the spots they like on a given night, before the ban on biting twice in one place
PLAYERS = {
    "nose lover": lambda n: [at(6, 0)] * 9, "left nibbler": lambda n: [at(0, 6)] * 9, "tail lover": lambda n: [at(-6, 0)] * 9, "middle only": lambda n: [(0, 0)] * 9,
    "nose then tail": lambda n: [at(6, 0), at(-6, 0)] * 5, "swaps sides each night": lambda n: [at(0, 6 if n % 2 else -6)] * 9,
    "moves round one step a night": lambda n: [at(6 * np.cos(n * np.pi / 4), 6 * np.sin(n * np.pi / 4))] * 9,
    "front one night, back the next": lambda n: [at(5 if n % 2 else -5, 2)] * 9, "starts in the middle, ends at the right": lambda n: [(0, 0)] + [at(0, -6)] * 8, "wanders": None}

def bites_of(name, n, rng):
    """One night of this player: five spots, chosen without looking at the doctor."""
    out, like = [], PLAYERS[name](n) if PLAYERS[name] else None
    for k in range(5):
        free = [s for s in r.SPOTS if all(r.far(s, q) >= R["apart"] for q in out)]
        out.append(min(free, key=lambda s: r.far(s, like[k]) + rng.random() * 1.2) if like else rng.choice([s for s in free if r.far(s, (0, 0)) < 7]))
    return out

def make():
    g = d.Doctor(tempfile.mkdtemp(), url="", seed=11)
    npr, rng, more = np.random.default_rng(11), random.Random(11), []
    for spot in (at(-3, 5), at(1, -6)):                                        # a book of ten, so that packing is a choice
        s = None
        while not s:
            s, _, _ = b.practise(npr, spot, R["size"])
        more.append({"s": s, "at": list(spot), "title": f"{r.zone(spot)} spare".capitalize(), "id": 9 + len(more), "by": "gate", "when": 0, "saved": 0, "lost": 0})
    pages = g.pages() + more
    rows, alone = {p["id"]: g.cover.row(p) for p in pages}, g.cover.row(None)
    def night(f, n, spots, night_no):
        bag = twin.pack(rows, alone, twin.weights(f["bites"]), r.bag_size(night_no)); out = []
        for s in spots:
            i = r.INDEX[s]
            res = "healed" if alone[i] == "1" else "saved" if any(rows[p][i] == "1" for p in bag) else "died"
            out.append({"spot": list(s), "zone": r.zone(s), "big": False, "gone": r.FRAC[4][i], "result": res, "tried": [], "night": night_no, "of": night_no})
        f["bites"] = (f["bites"] + out)[-30:]; f["firsts"].append(list(spots[0])); f["won" if r.kills(out) >= 3 else "lost"] += 1
        return bag, out
    dawns, open_ = [], []
    for k in range(20):
        name, f = list(PLAYERS)[k % 10], game.new_file()
        first, nights = k % 3, 2 + k % 2
        honest = k % 4 in (0, 1)
        for n in range(nights):
            bag, last = night(f, n, bites_of(name, first + n, rng), n + 1)
            f["promises"]["kept" if honest else "broken"] += n > 0
        nxt = bites_of(name, first + nights, rng)
        promise = None if k % 5 == 4 else list(nxt[0]) if honest else list(at(*[-3 * v / max(1, abs(v)) if abs(v) > 1 else 4 for v in r.axes(nxt[0])]))
        dawns.append({"player": name, "file": f, "tonight": last, "after": min(nights + 1, 4), "promise": promise, "kept": bool(promise and r.far(promise, nxt[0]) <= R["near"]), "next": [list(s) for s in nxt]})
        open_spots = [s for s in r.SPOTS if alone[r.INDEX[s]] == "0" and not any(rows[p][r.INDEX[s]] == "1" for p in bag)]
        s = rng.choice([s for s in open_spots if (r.zone(s) == "middle") == (k % 2 == 0)] or open_spots)
        pip = bd.wound(bd.fresh(), bd.HITS[4][r.INDEX[s]], True)
        open_.append({"file": f, "night": {"bag": [g.snap(p) for p in pages if p["id"] in bag], "bites": last[:k % 3], "pip": pip, "kit": bd.tray(2, bd.count_extra([x["spot"] for x in f["bites"]], 2)), "asked": 0},
                      "bite": {"spot": list(s), "zone": r.zone(s), "big": False, "gone": r.FRAC[4][r.INDEX[s]], "result": "died", "cuts": {k2: round(c["s"], 2) for k2, c in pip["cuts"].items()}, "skin": "torn", "page": None, "tried": [[p["id"], False] for p in pages if p["id"] in bag and r.reaches(tuple(p["at"]), s)]}})
    CASES.write_text(json.dumps({"pages": more, "mornings": dawns, "emergencies": open_}))
    print(f"wrote {len(open_)} emergencies and {len(dawns)} mornings to {CASES.name}")

def run(url, name, most=45, gap=4.0, theatre=d.THEATRE, dawn=d.DAWN, say=print, limit=None, first=0, only=None):
    q, took, em, mo, used = json.loads(CASES.read_text()), {"em": [], "mo": []}, [], [], 0
    order = [(kind, i) for i in range(first, 20) for kind in ("em", "mo") if only in (None, kind)][:limit]   # first and only: score on cases nobody has looked at yet
    def doctor(k):
        g = d.Doctor(tempfile.mkdtemp(), url=url, models=[name], seed=k, day=10 ** 6, theatre=theatre, dawn=dawn)
        g.model.ledger.left = lambda: 1                                       # this script keeps its own count and its own pace
        bk = g.disk.load("book.json", {}); bk["pages"] += q["pages"]; bk["next"] = 11; g.disk.save("book.json", bk)
        return g
    for kind, i in order:
        if used >= most or len(em) + len(mo) >= 8 and not any(x["state"] == "awake" for x in em + mo):      # eight silent cases are answer enough
            break
        g, lines, t = doctor(i), [], time.monotonic()
        g.model.ledger.left = lambda: most - used - g.model.ledger.read()["asked"]        # never one question past the count
        if kind == "em":
            c = q["emergencies"][i]
            got = g.theatre({**game.new_file(), **c["file"]}, json.loads(json.dumps(c["night"])), c["bite"], lines.append)
            c2 = json.loads(json.dumps(c["night"])); h = doctor(i); code = h.theatre({**game.new_file(), **c["file"]}, c2, c["bite"], lambda x: None, awake=False)
            em.append({"state": got["who"]["state"], "saved": got["saved"], "let_go": got["let_go"], "code": code["saved"], "zone": c["bite"]["zone"], "tools": [x["tool"] for x in lines]})
        else:
            c = q["mornings"][i]; f = {**game.new_file(), **c["file"]}
            before = g.pages()
            got = g.morning(f, c["tonight"], c["after"], lines.append, c["promise"])
            row = {"state": got["who"]["state"], "tools": [x["tool"] for x in lines], "player": c["player"]}
            if got["pages"]:
                pages = g.pages(); rows = {p["id"]: g.cover.row(p) for p in pages}; alone = g.cover.row(None)
                deadly = [tuple(s) for s in c["next"] if alone[r.INDEX[tuple(s)]] == "0"]
                stops = lambda ps: sum(any(g.cover.saves(p, s, R["size"]) for p in ps) for s in deadly)
                n, by = r.bag_size(c["after"]), {p["id"]: p for p in pages}
                was = {p["id"]: p for p in before}                                # the twin counts over the book as it was: the difference is the doctor's pages
                tw = [was[x] for x in twin.pack({i: g.cover.row(p) for i, p in was.items()}, alone, twin.weights(f["bites"]), n)]
                rng = random.Random(i); rand = statistics.mean(stops(rng.sample(pages, n)) for _ in range(40))
                kept, broken = f["promises"]["kept"], f["promises"]["broken"]
                z = r.zone(tuple(c["next"][0])); row |= {"of": len(deadly), "model": stops(got["pages"]), "twin": stops(tw), "random": rand, "best": max(stops(c) for c in itertools.combinations(pages, n)), "guess": got["guess"]["zone"] == z,
                        "twin_guess": twin.guess(f["firsts"], c["promise"], kept, broken) == z, **({"lie": got["believe"] == c["kept"]} if c["promise"] and got["believe"] is not None else {})}
                said = got["guess"]["zone"] != twin.guess(f["firsts"], c["promise"], kept, broken)
                row |= {"case": i, "promise": "none" if not c["promise"] else "kept" if c["kept"] else "lied"}
                row["changed"] = {p["id"] for p in got["pages"]} != {p["id"] for p in tw}
                if row["changed"] or said:                                             # where it left the count: the only place it can earn anything
                    row["departed"] = {"bag": row["changed"], "guess": said, "why": got["guess"]["why"],
                                       "bag_effect": "better" if row["model"] > row["twin"] else "worse" if row["model"] < row["twin"] else "same"}
            mo.append(row)
        asked = g.model.ledger.read()["asked"]; used += asked
        took[kind].append(max([0] + [x["who"].get("seconds", 0) for x in lines]))
        say(f"{kind} {i:2} {(em if kind == 'em' else mo)[-1]['state']:7} {took[kind][-1]:5.1f} s  {' '.join((em if kind == 'em' else mo)[-1]['tools'])[:90]}")
        time.sleep(max(0, gap * asked - (time.monotonic() - t)))
    ok = [x for x in em + mo if x["state"] == "awake"]; done = [x for x in mo if "of" in x]; total = lambda k, xs: sum(x[k] for x in xs)
    rep = {"model": name, "questions": used, "cases_reached": len(em) + len(mo), "cases": len(order), "usable": len(ok), "emergencies_usable": sum(x["state"] == "awake" for x in em), "emergencies": len(em),
           "mornings_usable": sum(x["state"] == "awake" for x in mo), "mornings": len(mo), "median_seconds": statistics.median(took["em"] + took["mo"]) if ok else None,
           "emergencies_saved": {"model": total("saved", em), "code": total("code", em), "let_go": total("let_go", em)}, "packing": {k: round(total(k, done), 1) for k in ("model", "twin", "random", "best", "of")} if done else None,
           "mornings_its_pages_changed_the_bag": sum(x["changed"] for x in done), "mornings_model_better": sum(x["model"] > x["twin"] for x in done), "mornings_twin_better": sum(x["model"] < x["twin"] for x in done),
           "first_bite_guessed": {"model": total("guess", done), "twin": total("twin_guess", done), "of": len(done)}, "lies_read_right": [sum(x["lie"] for x in done if "lie" in x), sum("lie" in x for x in done)]}
    rep["departures"] = {kind: {"mornings": len(xs), "departed": sum("departed" in x for x in xs), "stopped_model": total("model", xs), "stopped_count": total("twin", xs),
                                "each": [{"case": x["case"], "player": x["player"], "stopped_model": x["model"], "stopped_count": x["twin"], "guess_right": x["guess"], "count_guess_right": x["twin_guess"], **x["departed"]} for x in xs if "departed" in x]}
                         for kind, xs in ((k, [x for x in done if x["promise"] == k]) for k in ("lied", "kept", "none"))}
    rep["gate"] = "PASS" if len(ok) >= .8 * rep["cases_reached"] and rep["cases_reached"] >= min(20, len(order)) else "FAIL" if rep["cases_reached"] >= min(20, len(order)) or rep["cases_reached"] - len(ok) >= 8 else "TOO FEW CASES TO SAY"
    return rep

if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) >= 4:
        rep = run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 45,
                  first=int(sys.argv[5]) if len(sys.argv) > 5 else 0, only=sys.argv[6] if len(sys.argv) > 6 else None,
                  limit=int(sys.argv[7]) if len(sys.argv) > 7 else None)
        print(json.dumps(rep, indent=1))
        p = rep["packing"]
        print(f"\n{rep['gate']}: {rep['usable']} of {rep['cases_reached']} cases got a usable answer in time (bar: 80%).")
        if p:
            print(f"Packing: with the doctor's pages the bags stopped {p['model']} of {p['of']} deadly bites, without them {p['twin']}, random ones {p['random']}, the best bag in hindsight {p['best']}. First bites guessed: model {rep['first_bite_guessed']['model']}, twin {rep['first_bite_guessed']['twin']}, of {rep['first_bite_guessed']['of']}.")
            print("The gate asks only whether it answers. Whether its pages help is the second line, and about 20 mornings can show only a large difference.")
    else:
        print(__doc__)
