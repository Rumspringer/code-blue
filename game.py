"""Nights, bites, files. The server's side of the game: it holds the rules, the bag stays here until it is used, and the doctor is called from here."""
import os, random, re, threading, time
from pathlib import Path
import body as bd
import book as b
import doctor as d
import rules as r
import twin
from rules import R

FILES, AWAKE_NIGHTS = 1500, 2            # files kept; nights per visitor and day in which the model may be asked live
FRESH = 900                              # a bag packed by the model this recently is still called awake; older ones are dated notes

class Refused(ValueError):
    pass

def new_file():
    return {"bites": [], "bites_total": 0, "firsts": [], "won": 0, "lost": 0, "streak": 0, "best": 0, "promises": {"kept": 0, "broken": 0},
            "guesses": {"right": 0, "wrong": 0}, "pack": None, "promise": None, "question": None, "night": None, "dawn": None, "awake": {}, "scripted": False, "notes": []}

class Game:
    def __init__(self, folder, **kw):
        self.doc = d.Doctor(folder, **kw)
        self.disk, self.clock, self.model = self.doc.disk, self.doc.clock, self.doc.model
        self.live, self.guard, self.locks = {}, threading.RLock(), {}          # jobs running now, by visitor

    # ---- files ----
    def lock(self, me):
        with self.guard:
            if len(self.locks) > 5000:
                self.locks = {k: v for k, v in self.locks.items() if k in self.live}
            return self.locks.setdefault(me, threading.RLock())

    def who(self, me):
        if not (isinstance(me, str) and re.fullmatch(r"[0-9a-f]{16}", me)):
            raise Refused("Your page has no number yet. Reload it.")
        return me

    def file(self, me):
        raw = self.disk.load(f"files/{self.who(me)}.json", {})
        f = {**new_file(), **raw}
        if "bites_total" not in raw:   # older files only kept the last 30 bites; that count is the floor
            f["bites_total"] = len(f["bites"])
        return f

    def keep(self, me, f):
        self.disk.save(f"files/{me}.json", f)

    def tidy(self):
        old = sorted((self.disk.dir / "files").glob("*.json"), key=lambda p: p.stat().st_mtime)
        for p in old[:-FILES]:
            p.unlink(missing_ok=True)

    def forget(self, me):
        """Deletes the file. Pages learned from those bites stay in the book: they hold no trace of who bit."""
        with self.lock(self.who(me)):
            (self.disk.dir / "files" / f"{me}.json").unlink(missing_ok=True)
        return {"forgotten": True}

    # ---- a night ----
    def _awake(self, f):
        """May the model be asked live tonight? First-time players first; two such nights per visitor and day; a few questions held back for newcomers."""
        day = time.strftime("%Y-%m-%d", time.gmtime(self.clock()))
        used, left = f["awake"].get(day, 0), self.model.left()
        return left >= (1 if not f["bites"] else 6) and used < AWAKE_NIGHTS

    def _spent(self, f):
        day = time.strftime("%Y-%m-%d", time.gmtime(self.clock()))
        f["awake"] = {day: f["awake"].get(day, 0) + 1}

    def night(self, me):
        """Opens the next night, or gives back the one that is open."""
        with self.lock(self.who(me)):
            f = self.file(me)
            if f["night"] and not f["night"]["over"]:
                return self.view(f)
            if me in self.live and self.live[me]["kind"] == "dawn":
                return {"packing": True, **self.dawn_view(me, f)}
            n = f["streak"] + 1
            pack, size = f["pack"], r.bag_size(n)
            if not pack or pack["for"] != n or not pack["pages"]:
                old = f["night"]["bag"] if f["night"] else None
                if pack and pack["who"]["state"] == "froze" and old:            # it never packed: the old bag, and no rule packs for it
                    pack = {"pages": old[:size], "guess": None, "believe": None, "who": pack["who"], "for": n, "extra": bd.count_extra([x["spot"] for x in f["bites"]], n), "extra_by": "counting"}
                else:
                    pack = self.doc.from_orders(f, n)
            live = pack["who"]["state"] == "awake"
            if live and self.clock() - pack["who"]["at"] > FRESH:
                pack["who"] = {"state": "asleep", "by": pack["who"]["model"], "at": pack["who"]["at"], "for_you": True}
            pages = self.doc.first_book                                  # the twin counts the same way, without any page a doctor wrote
            rows = {p["id"]: self.doc.cover.row(p) for p in pages}
            kept, broken = f["promises"]["kept"], f["promises"]["broken"]
            tw = {"bag": [self.doc.snap(p) for i in twin.pack(rows, self.doc.cover.row(None, R["size"]), twin.weights(f["bites"]), len(pack["pages"])) for p in pages if p["id"] == i],
                  "guess": twin.guess(f["firsts"], f["promise"], kept, broken)}
            awake = self._awake(f)
            f["night"] = {"id": f"{random.SystemRandom().randrange(16 ** 8):08x}", "n": n, "bag": pack["pages"], "guess": pack["guess"], "believe": pack["believe"], "who": pack["who"], "model_packed": live,
                          "twin": tw, "bites": [], "pip": bd.fresh(), "kit": bd.tray(n, pack.get("extra") or []), "tray": bd.tray(n, pack.get("extra") or []), "extra": pack.get("extra") or [], "extra_by": pack.get("extra_by"), "asked": 0, "awake": awake, "over": None, "at": int(self.clock()),
                          "promise": f["promise"], "shelf": self.shelf(), "log": [], "theatre": None, "first": not f["bites"]}
            f["pack"] = f["promise"] = f["dawn"] = None
            if awake:
                self._spent(f)
            self.keep(me, f)
            if random.random() < .05:
                self.tidy()
            return self.view(f)

    def bite(self, me, night, spot, big):
        with self.lock(self.who(me)):
            f = self.file(me)
            n = f["night"]
            if not n or n["id"] != night:
                raise Refused("That night is over.")
            if n["theatre"] == "open":
                raise Refused("Time is frozen. Wait for the doctor.")
            if not (isinstance(spot, (list, tuple)) and len(spot) == 2 and all(type(x) is int for x in spot)) or type(big) is not bool:
                raise ValueError
            spot = tuple(spot)
            no = r.may_bite(n["n"], n["bites"], spot, big)
            if no:
                raise Refused(no)
            size = R["big"] if big else R["size"]
            gone = r.FRAC[size][r.INDEX[spot]]
            alone = self.doc.cover.row(None, size)[r.INDEX[spot]] == "1"
            tried = [] if alone else [[p["id"], self.doc.cover.saves(p, spot, size)] for p in n["bag"] if r.reaches(tuple(p["at"]), spot)]
            good = next((i for i, ok in tried if ok), None)
            p = bd.wound(n["pip"], bd.HITS[size][r.INDEX[spot]], not alone and not good)
            lives = bd.alone(p)
            x = {"spot": list(spot), "zone": r.zone(spot), "big": big, "gone": gone, "tried": tried, "result": "died" if not lives else "saved" if good else "healed",
                 "cuts": {k: round(c["s"], 2) for k, c in p["cuts"].items()}, "skin": "torn" if p["skin"] else "page" if good else "holds", "page": good, "by": next((f"page {p['id']}" for p in n["bag"] if p["id"] == good), "")}
            if not alone:
                x["twin"] = any(self.doc.cover.saves(p, spot, size) for p in n["twin"]["bag"])
                for i, ok in tried:
                    self.doc.score_page(i, ok)
            if not n["bites"]:
                self._first(f, n, spot)
            n["log"] = []
            if not lives:                                                     # somebody has to operate: the doctor, or the plain-code protocol when it cannot be asked
                n["theatre"], n["frozen"] = "open", x
                self.keep(me, f)
                self._start(me, "theatre", self._theatre, me)
                return self.view(f)
            bd.watch(p)
            self._land(f, n, x)
            self.keep(me, f)
            return self.view(f)

    def _first(self, f, n, spot):
        z, gs, tally = r.zone(spot), n["guess"], self.disk.load("tally.json", {})
        if f["scripted"]:
            tally = {}
        n["opened"] = {"zone": z, "right": bool(gs and gs["zone"] == z), "twin": n["twin"]["guess"], "twin_right": n["twin"]["guess"] == z}
        if gs:
            f["guesses"]["right" if gs["zone"] == z else "wrong"] += 1
        kind = "awake" if n["model_packed"] else "asleep"
        t = tally.setdefault(kind, {"bites": 0, "doctor": 0, "twin": 0, "guesses": 0, "right": 0, "twin_right": 0})
        if gs:
            t["guesses"] += 1; t["right"] += n["opened"]["right"]; t["twin_right"] += n["opened"]["twin_right"]
        if n["promise"]:
            kept = r.far(spot, tuple(n["promise"])) <= R["near"]
            f["promises"]["kept" if kept else "broken"] += 1
            n["opened"]["kept"] = kept
        if not f["scripted"]:
            self.disk.save("tally.json", tally)
        f["firsts"] = (f["firsts"] + [list(spot)])[-10:]
        if n["first"] and not f["scripted"]:
            with self.disk.lock:
                c = self.disk.load("crowd.json", {"zones": {}, "died": {}, "recent": []})
                c["zones"][z] = c["zones"].get(z, 0) + 1
                self.disk.save("crowd.json", c)

    def _land(self, f, n, x):
        """The bite is settled: it goes on the night's list and in the file, and may end the night. A Pip that lived carries half of its losses to the next bite."""
        n["pip"] = bd.fresh() if x["result"] == "died" else bd.rest(n["pip"])
        n["bites"].append(x)
        n.pop("frozen", None)
        f["bites"] = (f["bites"] + [{k: x[k] for k in ("spot", "zone", "big", "gone", "result", "cuts", "cause") if k in x} | {"night": n["n"], "of": n["id"]}])[-30:]
        f["bites_total"] = f.get("bites_total", len(f["bites"])) + 1   # the file keeps 30 bites; the count is all of them
        with self.disk.lock:
            t = self.disk.load("tally.json", {})
            k = t.setdefault("awake" if n["model_packed"] else "asleep", {"bites": 0, "doctor": 0, "twin": 0, "guesses": 0, "right": 0, "twin_right": 0})
            if "twin" in x:
                k["bites"] += 1; k["doctor"] += any(ok for _, ok in x["tried"]); k["twin"] += x["twin"]
            t["pips"] = t.get("pips", 0) + (x["result"] == "died")
            c = self.disk.load("crowd.json", {"zones": {}, "died": {}, "recent": []})
            if x.get("who", {}).get("state") == "awake" and not x["let_go"]:      # live operations, and what the plain-code protocol would have done with the same bite and supplies
                o = t.setdefault("operations", {"of": 0, "doctor": 0, "code": 0}); o["of"] += 1; o["doctor"] += x["result"] == "saved"; o["code"] += x["code"]
            if x["result"] == "died":
                t.setdefault("causes", {}); t["causes"][x.get("cause", "?")] = t["causes"].get(x.get("cause", "?"), 0) + 1
                c["died"][x["zone"]] = c["died"].get(x["zone"], 0) + 1
            c["recent"] = (c["recent"] + [{"spot": x["spot"], "big": x["big"], "result": x["result"]}])[-20:]
            if not f["scripted"]:
                self.disk.save("crowd.json", c)
            end = r.over(n["bites"])
            if end:
                n["over"] = end
                won = end == "won"
                f["won"] += won; f["lost"] += not won
                f["streak"] = f["streak"] + 1 if won else 0
                f["best"] = max(f["best"], f["streak"])
                t["nights"] = t.get("nights", 0) + 1; t["doctor_nights"] = t.get("doctor_nights", 0) + (not won)
                f["dawn"] = {"state": "asked"}                                  # the question about tomorrow is open
            if not f["scripted"]:
                self.disk.save("tally.json", t)

    # ---- the doctor at work, in a thread; the page watches the log ----
    def _start(self, me, kind, fn, *args):
        job = {"kind": kind, "log": [], "at": time.monotonic()}
        self.live[me] = job
        def run():
            try:
                fn(job, *args)
            except Exception as x:
                print(kind, "failed:", type(x).__name__, x, flush=True)
                job["failed"] = True
            finally:
                if self.live.get(me) is job:
                    del self.live[me]
        threading.Thread(target=run, daemon=True).start()

    def _theatre(self, job, me):
        f = self.file(me)
        n, x = f["night"], f["night"]["frozen"]
        try:
            got = self.doc.theatre(f, n, x, lambda line: job["log"].append({**line, "t": round(time.monotonic() - job["at"], 1)}), n["awake"])
        except Exception as err:
            print("theatre failed:", type(err).__name__, err, flush=True)
            f = self.file(me); n = f["night"]                                    # from the start again, by plain code
            got = self.doc.theatre(f, n, x, lambda line: job["log"].append({**line, "t": round(time.monotonic() - job["at"], 1)}), False, "something broke in its theatre")
        with self.lock(me):
            now = self.file(me)
            if not now["night"] or now["night"]["id"] != n["id"] or now["night"]["theatre"] != "open":
                return                                                          # forgotten, or settled by the clock, meanwhile
            now["night"].update(kit=n["kit"], pip=n["pip"], asked=n["asked"], theatre=None, log=[{k: v for k, v in q.items()} for q in job["log"]][-40:])
            x = self._settle(x, n["pip"], got)
            if got["s"]:
                now["night"]["cure"] = {"s": got["s"], "at": x["spot"]}
            self._land(now, now["night"], x)
            self.keep(me, now)
            if got["who"]["state"] == "awake" and not f["scripted"]:               # the last real one is kept, to be shown, dated, while it sleeps
                self.disk.save("replay.json", {"model": got["who"]["model"], "at": got["who"]["at"], "zone": x["zone"], "gone": x["gone"], "saved": got["saved"], "let_go": got["let_go"],
                                               "lines": [q["text"] for q in job["log"] if q["text"] and q["tool"] != "read_file"][:14]})

    def _settle(self, x, p, got):
        return {**x, "result": "saved" if got["saved"] else "died", "s": got["s"], "op": True, "who": got["who"], "let_go": got["let_go"], "code": got["code"], "secs": p["t"],
                **({} if got["saved"] else {"cause": p["dead"]}), "by": "the operation" if got["saved"] else ""}

    def _stale(self, me, f):
        """A sleep or a crash can cut a job short. An operation cut short is a freeze, and the plain-code protocol takes over; a morning cut short leaves no pack."""
        n = f["night"]
        if n and n["theatre"] == "open" and me not in self.live:
            n["theatre"] = None
            n["log"] = []
            got = self.doc.theatre(f, n, n["frozen"], n["log"].append, False, "the server slept through it")
            self._land(f, n, self._settle(n["frozen"], n["pip"], got))
            self.keep(me, f)
        if f["dawn"] and f["dawn"]["state"] == "packing" and me not in self.live:
            f["dawn"]["state"] = "done"
            self.keep(me, f)
        return f

    def promise(self, me, spot):
        """The player's answer about tomorrow's first bite (None: would not say). It starts the doctor's morning."""
        with self.lock(self.who(me)):
            f = self.file(me)
            if not f["dawn"] or f["dawn"]["state"] != "asked":
                raise Refused("Nobody is asking.")
            if spot is not None:
                if not (isinstance(spot, (list, tuple)) and len(spot) == 2 and all(type(v) is int for v in spot)) or tuple(spot) not in r.INDEX:
                    raise ValueError
                spot = list(spot)
            f["promise"], f["dawn"] = spot, {"state": "packing"}
            self.keep(me, f)
            if f["night"]["awake"] and self.model.left() >= 1:
                self._start(me, "dawn", self._dawn, me)
            else:
                self._sleep_on_it(me, f)
            return self.dawn_view(me, f)

    def _sleep_on_it(self, me, f):
        """No questions left: tonight's bites wait until it wakes, and the player meets its standing orders."""
        o = self.disk.load("orders.json", {})
        f["dawn"] = {"state": "done", "log": [{"who": {"state": "asleep", "by": o["by"], "at": o["when"]}, "tool": "asleep", "text": "Dr. Maybe is asleep. It will read these bites when it wakes. Until then you meet its notes."}]}
        self.keep(me, f)
        with self.disk.lock:
            q = [x for x in self.disk.load("queue.json", []) if x != me]
            self.disk.save("queue.json", (q + [me])[-40:])

    def _dawn(self, job, me):
        f = self.file(me)
        n = f["night"]
        try:
            pack = self.doc.morning(f, n["bites"], f["streak"] + 1, lambda line: job["log"].append({**line, "t": round(time.monotonic() - job["at"], 1)}), f["promise"], n.get("cure"), n["kit"])
        except Exception as err:
            print("morning failed:", type(err).__name__, err, flush=True)
            pack = {"pages": None, "guess": None, "believe": None, "ask": None, "note": None, "who": {"state": "froze", "why": "something broke over your file", "seconds": 0}, "for": f["streak"] + 1}
        with self.lock(me):
            now = self.file(me)
            if not now["night"] or now["night"]["id"] != n["id"] or not now["dawn"]:
                return
            if pack["who"]["state"] == "asleep":
                return self._sleep_on_it(me, now)
            now["pack"], now["dawn"] = pack, {"state": "done", "log": job["log"][-30:]}
            now["question"] = pack["ask"] or now["question"]
            now["notes"] = (now["notes"] + [pack["note"]] * bool(pack["note"]))[-3:]
            self.keep(me, now)

    def catch_up(self):
        """While nobody is waiting: orders if they are old, then the files of those who played while it slept. One step; True if it did something."""
        if not self.model.url or self.model.left() < 8 or self.live:
            return False
        o = self.disk.load("orders.json", {})
        tried = self.disk.load("woke.json", {})
        if self.clock() - tried.get("orders", 0) > 3 * 3600 and (o["by"] == d.STARTER or self.clock() - o["when"] > 12 * 3600):
            self.disk.save("woke.json", {**tried, "orders": self.clock()})
            return self.doc.write_orders()
        with self.disk.lock:
            q = self.disk.load("queue.json", [])
            if not q:
                return False
            me = q.pop(); self.disk.save("queue.json", q)
        f = self.file(me)
        if f["dawn"] and f["dawn"]["state"] == "done" and not f["pack"] and f["night"]:
            with self.lock(me):
                f["dawn"]["state"] = "packing"; self.keep(me, f)
            job = {"kind": "dawn", "log": [], "at": time.monotonic()}
            self.live[me] = job
            try:
                self._dawn(job, me)
            finally:
                self.live.pop(me, None)
            return True
        return False

    # ---- what the page may see ----
    def label(self, w):
        out = {k: w[k] for k in ("state", "model", "by", "seconds", "why", "for_you", "at") if k in w}
        if "at" in w:
            out["when"] = d.stamp(w["at"])
        return out

    def lines(self, log):
        return [{**{k: q[k] for k in ("tool", "text", "copies", "lived", "names", "t", "do", "on", "ok", "v", "kit") if k in q}, "who": self.label(q["who"])} for q in log]

    def shelf(self):
        """The book as anyone may read it: titles and spots, never the numbers."""
        return [{"id": p["id"], "title": p["title"], "at": p["at"], "by": p["by"], "when": d.stamp(p["when"]), "saved": p["saved"], "lost": p["lost"]} for p in self.doc.pages()]

    def view(self, f):
        n = f["night"]
        if not n:
            return {"night": None, "best": f["best"], "streak": f["streak"], "new": not f["bites"], "bites_on_file": f.get("bites_total", len(f["bites"])), "nights_played": f["won"] + f["lost"], "promises": f["promises"]}
        used = {i for x in n["bites"] + ([n["frozen"]] if n.get("frozen") else []) for i, _ in x["tried"]}
        bag = [{"id": p["id"], "title": p["title"], "at": p["at"], "by": p["by"], "when": d.stamp(p["when"]), "s": p["s"]} if p["id"] in used or n["over"] else {"down": True} for p in n["bag"]]
        x = [{k: v for k, v in q.items() if k not in ("twin", "by", "code") or k == "code" and n["over"]} | ({"who": self.label(q["who"])} if "who" in q else {}) for q in n["bites"]]
        out = {"night": n["n"], "id": n["id"], "bag": bag, "sealed": bool(n["guess"]), "who": self.label(n["who"]), "bites": x, "over": n["over"], "awake": n["awake"], "kit": n["kit"], "tray": n["tray"], "extra": n["extra"], "extra_by": n["extra_by"], "pip": {k: n["pip"][k] for k in ("blood", "warm", "acid", "mended")}, "best": f["best"],
               "streak": f["streak"], "first": n["first"], "theatre": n["theatre"], "frozen": {k: v for k, v in n["frozen"].items() if k != "twin"} if n.get("frozen") else None,
               "promise": n["promise"], "bites_on_file": f.get("bites_total", len(f["bites"])) + (1 if n.get("frozen") else 0), "nights_played": f["won"] + f["lost"], "promises": f["promises"], "notes": f["notes"], "shelf": n["shelf"], "past": [[*q["spot"], q["result"]] for q in f["bites"][:-len(n["bites"]) or None]]}
        out["tlog"] = self.lines(n["log"])
        if "opened" in n:
            out["opened"] = {**n["opened"], "guess": n["guess"], "believe": n["believe"]}
        if n["over"]:
            seen = [q for q in n["bites"] if "twin" in q]
            out["score"] = {"doctor": sum(any(ok for _, ok in q["tried"]) for q in seen), "twin": sum(q["twin"] for q in seen), "of": len(seen)}
            ops = [q for q in n["bites"] if q.get("who", {}).get("state") == "awake" and not q["let_go"]]
            fixed = [q for q in n["bites"] if q.get("op") and q.get("who", {}).get("state") != "awake" and not q.get("let_go")]
            out["score"]["ops"] = {"of": len(ops), "doctor": sum(q["result"] == "saved" for q in ops), "code": sum(q["code"] for q in ops),
                                    "fixed_of": len(fixed), "fixed_saved": sum(q["result"] == "saved" for q in fixed)}
            out["question"] = f["question"]
        return out

    def dawn_view(self, me, f):
        job = self.live.get(me)
        if job and job["kind"] == "dawn":
            return {"dawn": "packing", "log": self.lines(list(job["log"])), "waited": round(time.monotonic() - job["at"], 1)}
        dawn = f["dawn"] or {}
        return {"dawn": dawn.get("state"), "log": self.lines(dawn.get("log", []))}

    def look(self, me):
        """What a waiting page asks for, about once a second."""
        with self.lock(self.who(me)):
            f = self._stale(me, self.file(me))
        job = self.live.get(me)
        if f["night"] and f["night"]["theatre"] == "open":
            return {"theatre": "open", "log": self.lines(list(job["log"])) if job else [], "waited": round(time.monotonic() - job["at"], 1) if job else 0}
        if f["dawn"]:
            return {**self.view(f), **self.dawn_view(me, f)}
        return {**self.view(f), "log": self.lines(f["night"]["log"]) if f["night"] else []}

    def status(self):
        """The doctor's public side: its book without what the pages do, its diary, its score next to the twin's, and whether it can be asked."""
        bk, o, t = self.disk.load("book.json", {}), self.disk.load("orders.json", {}), self.disk.load("tally.json", {})
        rest = self.model.ledger.read()
        return {"awake": self.model.left() > 0, "connected": bool(self.model.url), "left": self.model.left(), "asked": rest["asked"], "usable": rest["usable"],
                "connector": os.environ.get("MODEL_CONNECTOR", "Fly Sprites OpenRouter connector") if self.model.url else None,
                "models": list(self.model.models), "sprite": os.environ.get("CODE_BLUE_SPRITE", "code-blue"),
                "orders": {"by": o["by"], "when": d.stamp(o["when"])}, "book": self.shelf(),
                "torn": [{**x, "when": d.stamp(x["when"])} for x in bk["torn"][-5:]], "replay": {**w, "when": d.stamp(w["at"])} if (w := self.disk.load("replay.json", {})) else None, "lessons": [{**x, "when": d.stamp(x["at"])} for x in self.disk.load("lessons.json", [])[-d.LESSONS:]], "diary": [{**x, "when": d.stamp(x["at"])} for x in self.disk.load("diary.json", [])[-6:]], "tally": t}

    def work(self, pause=30, rest=300):
        while True:
            try:
                did = self.catch_up()
            except Exception as x:
                did = False
                print("catching up failed:", type(x).__name__, x, flush=True)
            time.sleep(pause if did else rest)
