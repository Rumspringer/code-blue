"""Dr. Maybe: an agent that keeps Pip alive and studies whoever eats it.

The loop: a situation goes to the model; it answers with tool calls; they are checked and run here; the results go back; until
it closes, lets go, or has packed. Several calls fit in one answer, because free questions are few. What the model decides:
what to examine, which orders to give in which order, what to spend, what to practise, write, tear and learn, which extra supplies
to bring, what you will do next and whether you are lying. What code does: runs Pip's body, keeps the rules, refuses anything outside them.

Every line it leaves carries who said it: awake (a model answered just now), asleep (nobody asked it, or it has no answers left) or
froze (no usable answer in time). Asleep or froze, the standing protocol in body.py operates: plain code, and labelled so."""
import json, math, random, re, threading, time
import numpy as np
import body as bd
import book as b
import engine as e
import rules as r
import twin
from model import Model, NoQuestions, Unusable, clean
from pathlib import Path
from rules import GROUP, HABITS, R

THEATRE, DAWN = 20, 45                    # seconds of waiting for the model: in an emergency, and between nights
THEATRE_REPLIES, NIGHT_REPLIES, DAWN_REPLIES = 2, 4, 3
LESSONS = 6
MAX_CALLS, MAX_ORDERS, COPIES = 8, 12, 12  # tool calls run per answer; orders per plan; copies per graft
PROTOCOL = "standing protocol"
STARTER = "starter sheet"

class Bad(ValueError):
    """A tool call that cannot be run. The reason goes back to the model."""

RULES_TEXT = f"""You are Dr. Maybe. You keep Pip alive, a small simulated sea creature that swims nose first. One player is trying to eat Pip. In a night the player needs {R['kills']} kills before being full ({int(R['cap'] * 100)}% of a Pip eaten in all). Big bites near the middle fill the player fast (up to 47% each), small ones near the edge fill {int(R['floor'] * 100)}%.
Your book holds up to {R['book']} pages. A page is one surgery, made for one spot; it is only tried on bites within {R['span']:g} cells of that spot, and even there it does not always work. You carry only a few pages. The player can read your whole book (titles and spots) but never knows which pages you carry.
Zones: {', '.join(r.ZONES)}. Spots are [cells ahead of the middle, cells to Pip's left], each from -8 to 8. Two bites of a night are at least {R['apart']:g} cells apart.
A bite does two things. It tears the skin: if the hole would pull Pip apart, a page must be grafted over it. And it cuts what lies under it, within 4 cells: {'; '.join(f"{k} {[round(x, 1) for x in o['at']] if 'at' in o else 'all along from ' + str(o['path'][0]) + ' to ' + str(o['path'][-1])}" for k, o in bd.B['organs'].items())}.
Supplies are few and last the whole night: clamp, thread, pack, needle, patch, tube, blood, graft. The player sees what is spent and goes where nothing is left. What is mended stays mended and takes a third of the harm if bitten again, until Pip dies; a new Pip has nothing mended.
Results of a bite: healed (Pip closed it alone), saved (a page or an operation worked), died (a kill for the player).
You act only through tools. Answer with ONE JSON object and nothing else:
{{"calls": [{{"tool": "...", ...}}, ...], "say": "one short sentence the player will read"}}
Calls run in the order you give them, up to {MAX_CALLS} per answer. You have very few answers, so put several calls in one."""

def _act_line(k):
    a = bd.ACTS[k]
    on = ", ".join(f"{o}{' (partly)' if x >= .25 else ''}" for o, x in a.get("left", {}).items())
    return f"{k}: {a['s']} s" + (f", uses 1 {a['uses']}" if "uses" in a else "") + (f"; on: {on}" if on else "")

THEATRE_TEXT = RULES_TEXT + f"""

EMERGENCY. Pip is cut open and will die if nobody acts. The clock stands still while you think and runs while you work: every order takes its seconds, and all cuts go on meanwhile. Pip lives if it is still alive {bd.WATCH} seconds after the bite.
What kills, roughly fastest first: artery and heart bleed fast; a full chest (lung) stops the heart filling; the nerve knot stops the breathing; the liver bleeds hard; loose skin pulls Pip apart after {bd.B['skin']} s; veins bleed slowly and close by themselves if warm; the gut leaks acid. Less blood means a weaker heart. While Pip is open it cools. Cold and acid blood does not clot, so every bleed gets worse. The pulse misleads: it climbs with lost blood and falls just before the end.
So: stop the fast bleeding first, then free the chest, then breathing, blood, skin. Blood given while a big cut is open runs out again. A needle before a patch: a patch over a full chest shuts the pressure in. Do little, fast, and close: short and rough often beats long and perfect.
Tools:
{{"tool": "examine"}} 8 s. The list of cuts and how bad each is. Until then you only have signs, and what the map says lies under the bite.
{{"tool": "operate", "orders": [{{"do": "clamp", "on": "artery"}}, {{"do": "graft", "from": 3, "push": "as is"}}, {{"do": "close"}}]}} up to {MAX_ORDERS} orders, carried out in your order. After "close" you are done and it shows whether Pip lasts. Without "close" you may be asked once more.
Orders: {'. '.join(_act_line(k) for k in bd.ACTS if k != 'examine')}. An order that has nothing to mend, or no supply left, wastes time. "graft" closes the skin: {COPIES} copies are tried, "from" is a page of your book (a start, whatever its reach) or "nothing" (new ideas), "push" is one of: {', '.join(b.PUSH)}.
{{"tool": "read_file"}} what this player did before.
{{"tool": "let_go", "why": "..."}} Pip dies now and you keep every supply for a later bite.
One answer is enough: examine only if the cuts are not plain from the map, and give the whole plan at once.
Example: {{"calls": [{{"tool": "operate", "orders": [{{"do": "clamp", "on": "artery"}}, {{"do": "pack", "on": "liver"}}, {{"do": "graft", "from": 3}}, {{"do": "close"}}]}}], "say": "Artery first. The rest can wait."}}"""

DAWN_TOOLS = f"""{{"tool": "practise", "bite": 2, "from": 7, "push": "as is"}} 60 copies of one of tonight's bites (or "ahead": 3, "left": -2 for any spot). "from" is a page or "nothing". The first practice of this answer is called "practice 1", then "practice 2". At most 2.
{{"tool": "write_page", "from": "practice 1", "title": "...", "tear": 4}} keeps a cure that worked ("emergency" keeps tonight's operation). The book holds {R['book']} pages; when it is full you must name one to tear. In this answer the new page is called "new 1", then "new 2".
{{"tool": "tear_page", "page": 4}}"""

DAWN_TEXT = RULES_TEXT + f"""

MORNING. The night is over. Study what happened, improve the book, then pack the bag for THIS player's next night. Pages reach different places: what this player will do matters more than what is good on average. They saw your book and will see new pages in it. Do they return to where they killed Pip, or expect you to guard it? Some lie about tomorrow.
Plain code fills the bag: it counts their past bites and carries the pages of the book that save the likeliest ones (scored on real mornings, counting packed better than a model did). "counting_says" is what it would carry and guess now. Your part is what counting cannot do: which cures to write into the book and which to tear, so that it has better pages to carry; what to ask them; whether to believe them; and where they will start.
Tools:
{{"tool": "read_file"}} the last 30 bites; you already have the newest 20 below.
{DAWN_TOOLS}
{{"tool": "ask", "words": "..."}} the question you will put to the player after the next night, about where they will bite first. They can only answer by tapping a spot on Pip, so never ask a yes or no question. It should make them give something away.
{{"tool": "note", "text": "..."}} your theory of this player, kept in their file; you read it again next morning. Say what they do and what you will try. They can read it too.
{{"tool": "lesson", "text": "..."}} one short rule about operating, learned from tonight's cuts, orders and deaths. You read your last {LESSONS} lessons in every emergency, with any player.
{{"tool": "diary", "line": "..."}} one line for your diary, about yourself or the book, not about this player. Every visitor may read it.
{{"tool": "pack", "guess": "nose", "why": "...", "believe": false, "extra": ["clamp", "tube"]}} seals your guess of the zone of their first bite, and closes the bag, which plain code fills from the book as you leave it. "extra" is {bd.B['extras']} more supplies for the tray, your choice for THIS player (the player sees the tray): of {', '.join(bd.B['trays'][0])}. "believe" says whether you trust what they told you about tomorrow. Start from the guess in "counting_says" and leave it only for a reason you can name in "why"; the why is shown to them after that bite. Packing ends the morning, so put it last. Always pack.
One answer is enough if it ends with pack."""

ORDERS_TEXT = RULES_TEXT + f"""

STANDING ORDERS. Most of the time you are asleep and players meet the orders you leave now. Write a bag for people who have never played, and one for each habit. Newcomers are shown Pip and told to take a bite.
Tools:
{DAWN_TOOLS.replace("one of tonight's bites", "one of the listed bites")}
{{"tool": "orders", "newcomers": {{"pages": [2, 5], "guess": "middle", "why": "..."}}, "habits": {{"middle": [1, 2, 3, 4], "front": [1, 2, 3, 4], "back": [1, 2, 3, 4], "sides": [1, 2, 3, 4], "wanderer": [1, 2, 3, 4]}}}} Newcomers get 2 pages. For each habit list 4 pages, most important first: early nights carry only the first 2 or 3. This ends the round, so put it last.
One answer is enough if it ends with orders."""

def num(x, lo, hi, what):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not lo <= x <= hi:
        raise Bad(f"{what} must be a number from {lo} to {hi}")
    return float(x)

def zone_of(x):
    z = " ".join(str(x).lower().replace("-", " ").replace("_", " ").split())[:20]
    if z not in r.ZONES:
        raise Bad(f"no such zone; use one of {', '.join(r.ZONES)}")
    return z

SAME = {"decompress": "needle", "seal": "patch", "breathe": "tube", "sew": "stitch", "suture": "stitch", "give blood": "blood", "transfuse": "blood", "graft a page": "graft", "graft page": "graft", "brain": "nerve knot", "nerve": "nerve knot", "look": "examine"}

def read_order(q):
    """{"do": ..., "on": ...} from the model, or Bad."""
    if not isinstance(q, dict):
        raise Bad('each order is {"do": ..., "on": ...}')
    say = lambda x: " ".join(str(x or "").lower().replace("_", " ").replace("-", " ").split())[:20]
    do, on = say(q.get("do")), say(q.get("on"))
    do, on = SAME.get(do, do), SAME.get(on, on)
    if do not in bd.ACTS:
        raise Bad("no such order; use " + ", ".join(bd.ACTS))
    if "left" not in bd.ACTS[do]:
        return do, None
    if on not in bd.ORGANS:
        raise Bad(f"{do} needs \"on\": one of {', '.join(bd.ACTS[do]['left'])}")
    return do, on

def many(n, what):
    return f"{n} {what}{'' if n == 1 else 's'}"

def stamp(t):
    return time.strftime("%b %-d, %H:%M UTC", time.gmtime(t))

class Doctor:
    def __init__(self, folder, url=None, models=None, clock=time.time, seed=None, day=None, theatre=THEATRE, dawn=DAWN):
        self.disk, self.clock = b.Disk(folder), clock
        self.cover, self.model = b.Cover(folder), Model(folder, url, models, clock, day)
        self.rng, self.py = np.random.default_rng(seed), random.Random(seed)
        self.seconds = {"theatre": theatre, "dawn": dawn}
        start = json.loads(Path(__file__).with_name("starter.json").read_text())
        self.first_book = [{k: p[k] for k in ("id", "title", "s", "at")} | {"by": STARTER, "when": start["when"]} for p in start["pages"]]
        for size, row in start["alone"].items():
            self.cover.put(None, int(size), row)
            for p in start["pages"]:
                self.cover.put(p, int(size), twin.reachable(p["cover"][size], p["at"]))
        with self.disk.lock:
            if not self.disk.load("book.json", {}):
                pages = [{k: p[k] for k in ("id", "title", "s", "at")} | {"by": STARTER, "when": start["when"], "saved": 0, "lost": 0} for p in start["pages"]]
                self.disk.save("book.json", {"pages": pages, "torn": [], "next": max(p["id"] for p in pages) + 1})
            if not self.disk.load("orders.json", {}):
                self.disk.save("orders.json", {**start["orders"], "by": STARTER, "when": start["when"]})

    # ---- the book ----
    def pages(self):
        return self.disk.load("book.json", {})["pages"]

    def page(self, x, new=(), pages=None):
        """The page a model meant: 7, "7", "page 7" or "new 1"."""
        pages, s = self.pages() if pages is None else pages, str(x).lower().strip()[:20]
        m = re.fullmatch(r"new\s*#?(\d)", s)
        if m and not isinstance(x, bool):
            if not 1 <= int(m[1]) <= len(new):
                raise Bad(f"there is no new {m[1]}")
            want = new[int(m[1]) - 1]
        else:
            m = re.fullmatch(r"(?:page\s*)?#?(\d{1,6})", s)
            if not m or isinstance(x, bool):
                raise Bad(f"no such page: {clean(x, 20)}")
            want = int(m[1])
        for p in pages:
            if p["id"] == want:
                return p
        raise Bad(f"no page {want} in the book")

    def strength(self, p, size=R["size"]):
        """Per zone, the share of deadly bites this page saves, in percent. Zones it does not reach are left out."""
        row, alone = self.cover.row(p, size), self.cover.row(None, size)
        out = {}
        for z, ids in r.BY_ZONE.items():
            deadly = [i for i in ids if alone[i] == "0"]
            n = round(100 * sum(row[i] == "1" for i in deadly) / max(len(deadly), 1))
            if n:
                out[z] = n
        return out

    def at(self, spot):
        return [round(x) for x in r.axes(tuple(spot))]

    def facts(self, p, bites=()):
        return {"page": p["id"], "title": p["title"], "zone": r.zone(tuple(p["at"])), "at": self.at(p["at"]), "saves_percent": self.strength(p),
                **({"saves_bites": [n for n, x in bites if self.cover.saves(p, tuple(x["spot"]), R["big"] if x["big"] else R["size"])]} if bites else {})}

    def snap(self, p):
        return {k: p[k] for k in ("id", "title", "s", "at", "by", "when")}

    def score_page(self, pid, won):
        with self.disk.lock:
            d = self.disk.load("book.json", {})
            for p in d["pages"]:
                if p["id"] == pid:
                    p["saved" if won else "lost"] += 1
            self.disk.save("book.json", d)

    # ---- the loop ----
    def converse(self, system, opener, tools, done, seconds, replies, emit):
        """Asks, runs the calls, sends the results back. Returns (who, answers used). `tools` maps a name to a function of the call."""
        until, waited, usable, why, name = time.monotonic() + seconds, 0, 0, "", None
        last = until + 30                                                  # running copies does not count against the model, up to here
        talk = [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(opener, allow_nan=False)}]
        asleep = {"state": "asleep"}
        for turn in range(replies):
            try:
                d, _, name, took = self.model.ask(talk, until)
            except NoQuestions:
                if turn == 0:
                    return asleep, 0
                return {"state": "froze", "why": "it ran out of questions", "seconds": round(waited, 1)}, turn
            except (TimeoutError, Unusable) as x:
                why = "no answer in time" if isinstance(x, TimeoutError) else str(x)
                waited = seconds - max(0, until - time.monotonic())
                if isinstance(x, Unusable) and "no JSON" in why and turn + 1 < replies and until - time.monotonic() > 2:
                    talk.append({"role": "user", "content": 'That was not usable. Answer with one JSON object only: {"calls": [...], "say": "..."}'})
                    continue
                return {"state": "froze", "why": why, "seconds": round(waited, 1)}, turn + 1
            waited += took
            who = {"state": "awake", "model": name, "seconds": took, "at": int(self.clock())}
            say = clean(d.get("say") or "", 160) if isinstance(d.get("say"), str) else ""
            start, results, good, kept = time.monotonic(), [], 0, []
            emit({"who": who, "tool": "say", "text": say})
            for c in d["calls"][:MAX_CALLS]:
                tool = str(c.get("tool"))[:20].strip().lower().replace(" ", "_") if isinstance(c, dict) else "?"
                try:
                    if tool not in tools:
                        raise Bad("no such tool; use " + ", ".join(tools))
                    out = tools[tool](c)
                    good += 1
                    kept.append({k: v for k, v in c.items() if isinstance(k, str) and len(json.dumps(v)) < 400})
                    results.append({"tool": tool, **out["result"]})
                    if out.get("line"):
                        emit({"who": who, "tool": tool, "text": out["line"], **out.get("show", {})})
                except Bad as x:
                    results.append({"tool": clean(tool, 20), "error": str(x)[:200]})
                    emit({"who": who, "tool": "refused", "text": f"It tried something the rules don't allow ({clean(tool, 20) or 'nothing'}): {clean(x, 110)}"})
                except (TypeError, KeyError, ValueError, AttributeError, RecursionError, OverflowError):
                    results.append({"tool": clean(tool, 20), "error": "that call makes no sense"})
                if done():
                    break
            usable += bool(good)
            if done():
                return who, turn + 1
            until = min(last, until + time.monotonic() - start)
            talk += [{"role": "assistant", "content": json.dumps({"calls": kept})},
                     {"role": "user", "content": json.dumps({"results": results, "answers_left": replies - turn - 1})}]
        if usable:
            return {**who, "unfinished": True}, replies
        return {"state": "froze", "why": "no usable answer", "seconds": round(waited, 1)}, replies

    # ---- emergency ----
    def _grafts(self, spot, size, pages, seed):
        """A function that rehearses one graft on copies: (surgery that lived or None, copies, which lived, what they were bent from). The same graft asked for twice gives the same answer."""
        rng, seen, box = np.random.default_rng(seed), {}, {"best": None, "top": -1}

        def graft(page=None, push="as is", go=0):                             # go: the how-manieth try without a page; later ones bend the best copy so far
            key = (page["id"] if page else None, push, go)
            if key not in seen:
                src = [page] if page else pages[:2]
                starts = [p["s"] for p in src] if page or not go else [box["best"]]
                todo = [v for q in starts for v in b.variants(rng, q, push, COPIES // 2 // len(starts) or 1)]
                todo += b.variants(rng, None, "wild", COPIES - len(todo))
                ok, lasted = b.rehearse(spot, size, todo)
                k = int(np.argmax(lasted))
                if lasted[k] > box["top"]:
                    box["best"], box["top"] = todo[k], int(lasted[k])
                seen[key] = next((q for q, x in zip(todo, ok) if x), None), todo, [bool(x) for x in ok], [p["title"] for p in src]
            return seen[key]
        return graft

    def theatre(self, file, night, bite, emit, awake=True, froze=None):
        """One bite Pip would not survive alone. Works on night["pip"] and night["kit"]. Returns {"saved", "s": the graft that held or None, "who", "let_go", "code": would the standing protocol have saved it from the same start}."""
        spot, size = tuple(bite["spot"]), R["big"] if bite["big"] else R["size"]
        p, kit = night["pip"], night["kit"]
        before = json.loads(json.dumps([p, kit]))
        box = {"over": None, "orders": 0, "s": None, "autos": 0}
        failed = [i for i, _ in bite["tried"]]
        others = sorted((q for q in self.pages() if q["id"] not in failed), key=lambda q: r.far(tuple(q["at"]), spot))
        seed = int(self.rng.integers(2 ** 31))
        graft = self._grafts(spot, size, others, seed)

        def did(who, do, on, ok, why, show=None):
            emit({"who": who, "tool": "order", "text": bd.words(do, on, ok, why), "do": do, "on": on, "ok": ok, "v": bd.vitals(p), "kit": dict(kit), **(show or {})})

        def run(order, page=None, push="as is"):
            """One order on the real Pip: (worked, why not, what to show)."""
            show = {}
            def tried():
                s, copies, lived, names = graft(page, push, box["autos"])
                box["autos"] += page is None
                show.update(copies=copies, lived=lived, names=names)
                box["s"] = s or box["s"]
                return bool(s)
            ok, why = bd.act(p, kit, order[0], order[1], tried)
            return ok, why, show

        def cuts():
            return [{"organ": k, "how_bad": "badly" if c["s"] > .75 else "deep" if c["s"] > .4 else "nicked", "stopped_percent": round(100 - 100 * c["left"]), "mended_before": k in p["mended"] and c["left"] == 1} for k, c in p["cuts"].items()]

        def examine(c):
            if box["over"]:
                raise Bad("it is over")
            ok, why, _ = run(("examine", None))
            return {"result": {"cuts": cuts(), "skin": "torn, needs a graft" if p["skin"] else "holds", "signs": bd.signs(p)},
                    "line": "Looks inside: " + (", ".join(p["cuts"]) or "nothing cut") + (". The skin is torn." if p["skin"] else "."), "show": {"do": "examine", "on": None, "ok": ok, "v": bd.vitals(p), "kit": dict(kit)}}

        def operate(c):
            orders = c.get("orders") if isinstance(c.get("orders"), list) else [c]
            out = []
            for q in orders[:MAX_ORDERS]:
                try:
                    do, on = read_order(q)
                    page = self.page(q["from"]) if do == "graft" and str(q.get("from") or "nothing").lower() not in ("nothing", "none", "null", "best", "new", "nearest") else None
                except Bad as x:
                    out.append({"order": clean(json.dumps(q)[:60], 40), "error": str(x)[:120]}); continue
                push = " ".join(str(q.get("push") or "as is").lower().replace("_", " ").split())[:20]
                ok, why, show = run((do, on), page, push if push in b.PUSH else "as is")
                box["orders"] += do != "examine"
                did(box["who"], do, on, ok, why, show)
                out.append({"order": f"{do} {on or ''}".strip(), "done": ok, **({"why": why} if why else {}), "seconds": p["t"], **({"cuts": cuts()} if do == "examine" else {})})
                if p["dead"] or do == "close":
                    box["over"] = "dead" if p["dead"] else "closed"
                    break
            if not out:
                raise Bad("no orders given")
            return {"result": {"orders": out, "signs": bd.signs(p), "supplies": dict(kit)}}

        def let_go(c):
            box["over"] = "let go"
            why = clean(c.get("why") or "", 110)
            return {"result": {"let_go": True}, "line": "Lets Pip go and keeps its supplies." + (f" “{why}”" if why else "")}

        def read_file(c):
            f = self.dossier(file)
            return {"result": f, "line": f"Reads your file: {many(len(file['bites']), 'bite')}, {many(file['promises']['broken'], 'broken promise')}."}

        opener = {"bite": {"zone": r.zone(spot), "at": [round(x, 1) for x in r.axes(spot)], "gone_percent": round(bite["gone"] * 100), "big": bite["big"]},
                  "signs": bd.signs(p), "skin": "torn, needs a graft" if p["skin"] else "holds" + (f": page {bite['page']} covers it" if bite.get("page") else ""), "mended_earlier_tonight": p["mended"], "supplies": dict(kit),
                  "kills_so_far": r.kills(night["bites"]), "player_room_left_percent": round(100 * max(0, R["cap"] - r.eaten(night["bites"]) - r.fill(bite["gone"])) / R["cap"]),
                  "pages_that_failed_here": failed, "other_pages": [{"page": q["id"], "title": q["title"], "at": self.at(q["at"]), "cells_away": round(r.far(tuple(q["at"]), spot), 1)} for q in others[:5]],
                  "your_lessons": [x["text"] for x in self.disk.load("lessons.json", [])[-LESSONS:]]}
        def note(line):
            box["who"] = line["who"]                                     # its "say" line comes before its tool calls run
            emit(line)
        who, used = {"state": "asleep", "by": PROTOCOL}, 0
        if froze:
            who = {"state": "froze", "why": froze, "seconds": 0}
        elif awake:
            allowed = min(THEATRE_REPLIES, NIGHT_REPLIES - night["asked"])
            if allowed > 0:
                who, used = self.converse(THEATRE_TEXT, opener, {"examine": examine, "operate": operate, "let_go": let_go, "read_file": read_file}, lambda: box["over"] is not None, self.seconds["theatre"], allowed, note)
                night["asked"] += used
                if who["state"] == "asleep":
                    who = {"state": "asleep", "by": PROTOCOL}
            else:
                who["why"] = "its answers for tonight are used up"
        if who["state"] == "awake" and not box["orders"] and box["over"] is None:
            who = {"state": "froze", "why": "it gave no orders", "seconds": who["seconds"], "model": who["model"]}
        if who["state"] == "froze":
            emit({"who": who, "tool": "froze", "text": f"Dr. Maybe froze: {who['why']}, {who['seconds']:.0f} seconds. The standing protocol takes over: plain code, not the AI."})
        elif who["state"] == "asleep":
            emit({"who": who, "tool": "protocol", "text": ("Dr. Maybe is out of answers for tonight" if who.get("why") else "Dr. Maybe is asleep") + ". The standing protocol operates: plain code, not the AI."})
        if who["state"] != "awake":                                       # the protocol goes on from wherever Pip is
            def step(do, on=None, page=None):
                ok, why, show = run((do, on)); did(who, do, on, ok, why, show); return ok
            bd.protocol(p, kit, step=step)
        if box["over"] == "let go":
            p["dead"] = "let go"
        else:
            if not p["dead"] and p["open"]:
                run(("close", None)); did(who, "close", None, not p["dead"], "it never said close; code closed")
            bd.watch(p)
        lived = not p["dead"]
        emit({"who": who, "tool": "end", "text": f"{bd.WATCH // 60} minutes after the bite Pip is still alive." if lived else bd.died(p), "v": bd.vitals(p), "kit": dict(kit)})
        code = lived
        if who["state"] == "awake":                                         # the plain code, from the same start, with the same dice: shown beside the model's score
            (q, k), goes = before, iter(range(9))
            code = bd.protocol(q, k, graft=lambda: bool(graft(go=next(goes))[0]))
        if used:
            with self.disk.lock:
                t = self.disk.load("tries.json", {}); z = t.setdefault(r.zone(spot), [0, 0]); z[0] += lived; z[1] += 1
                self.disk.save("tries.json", t)
        return {"saved": lived, "s": box["s"] if not p["skin"] else None, "who": who, "let_go": box["over"] == "let go", "code": code}

    # ---- what it knows about a player ----
    def dossier(self, f, most=30):
        by = {}
        for x in f["bites"]:
            z = by.setdefault(x["zone"], [0, 0]); z[0] += 1; z[1] += x["result"] == "died"
        nights, last = [], None
        for x in f["bites"][-most:]:                                          # oldest night first, each in the order it was bitten
            if x.get("of") != last or not nights:
                nights.append([]); last = x.get("of")
            nights[-1].append([x["zone"], *self.at(x["spot"]), x["result"]] + ["big"] * x["big"])
        return {"nights_oldest_first": nights, "bites_and_kills_per_zone": by, "first_bite_of_each_night": [r.zone(tuple(s)) for s in f["firsts"][-8:]], "nights_the_player_won": f["won"], "nights_you_won": f["lost"],
                "your_notes_on_them_oldest_first": f["notes"], "promises": f["promises"], "your_guesses_of_their_first_bite": f["guesses"]}

    # ---- between nights ----
    def _study_tools(self, bites, extra, emit_done):
        """practise, write_page and tear_page, shared by the morning and the standing orders."""
        st = {"cures": [], "new": [], "torn": [], "done": None}

        def practise(c):
            if len(st["cures"]) >= 2:
                raise Bad("only two practices a morning")
            if c.get("bite") is not None:
                n = int(num(c["bite"], 1, 99, "bite"))
                x = next((x for i, x in bites if i == n), None)
                if not x:
                    raise Bad(f"there is no bite {n}")
                spot, size = tuple(x["spot"]), R["big"] if x["big"] else R["size"]
            else:
                spot, size = r.spot_at(num(c.get("ahead"), -9, 9, "ahead"), num(c.get("left"), -9, 9, "left")), R["size"]
            src, push = c.get("from", "nothing"), " ".join(str(c.get("push") or "as is").lower().replace("_", " ").split())[:20]
            start = None if src is None or str(src).lower() in ("nothing", "none", "null", "") else self.page(src, st["new"])["s"]
            s, lived, top = b.practise(self.rng, spot, size, start, push if push in b.PUSH else "as is")
            st["cures"].append({"s": s, "at": spot})
            n = len(st["cures"])
            res = {"name": f"practice {n}", "lived": lived, "of": 60, **({"would_save_percent": self.strength(st["cures"][-1])} if s else {"longest": top, "steps_to_live": e.STEPS})}
            return {"result": res, "line": f"Practised the {r.zone(spot)} bite 60 times: {lived or 'none'} lived.", "show": {"at": list(spot)}}

        def tear(d, page):
            if len(d["pages"]) <= 4:
                raise Bad("the book must keep at least 4 pages")
            d["pages"] = [p for p in d["pages"] if p["id"] != page["id"]]
            d["torn"] = (d["torn"] + [{"title": page["title"], "by": page["by"], "when": int(self.clock())}])[-20:]
            st["torn"].append(page["title"])

        def write_page(c):
            src = " ".join(str(c.get("from", "practice 1")).lower().split())
            m = re.fullmatch(r"(?:practi[cs]e\s*)?#?([12])", src)
            cure = extra if src == "emergency" else st["cures"][int(m[1]) - 1] if m and int(m[1]) <= len(st["cures"]) else None
            if not cure or not cure["s"]:
                raise Bad("that practice found no cure, so there is nothing to write" if m else 'write from "practice 1", "practice 2" or "emergency"')
            title = clean(c.get("title") or "", 28)
            if sum(ch.isalpha() for ch in title) < 3:
                raise Bad("a page needs a title of a few letters")
            self.cover.row(cure)                                             # worked out before the book is locked
            with self.disk.lock:
                d = self.disk.load("book.json", {})
                gone = None
                if c.get("tear") is not None:
                    gone = self.page(c["tear"], st["new"], d["pages"]); tear(d, gone)
                if len(d["pages"]) >= R["book"]:
                    raise Bad(f"the book is full ({R['book']} pages); name one to tear")
                pid = d["next"]; d["next"] += 1
                d["pages"].append({"id": pid, "title": title, "s": cure["s"], "at": list(cure["at"]), "by": st["by"], "when": int(self.clock()), "saved": 0, "lost": 0})
                self.disk.save("book.json", d)
            st["new"].append(pid)
            return {"result": {"page": pid, "called": f"new {len(st['new'])}", "saves_percent": self.strength(cure)},
                    "line": f"Wrote page “{title}”" + (f" and tore out “{gone['title']}”." if gone else ".")}

        def tear_page(c):
            with self.disk.lock:
                d = self.disk.load("book.json", {})
                p = self.page(c.get("page"), st["new"], d["pages"]); tear(d, p)
                self.disk.save("book.json", d)
            return {"result": {"torn": p["id"]}, "line": f"Tore out “{p['title']}”."}
        return st, {"practise": practise, "write_page": write_page, "tear_page": tear_page}

    def bag(self, ids, n, new=()):
        """The first n of the pages named, as they are now, without repeats. A name with no page behind it, like a cure that practice never found, is passed over."""
        out, pages = [], self.pages()
        for x in ids[:16] if isinstance(ids, list) else []:
            try:
                p = self.page(x, new, pages)
            except Bad:
                continue
            if p["id"] not in [q["id"] for q in out]:
                out.append(self.snap(p))
        if not out:
            raise Bad("none of those pages is in the book; name pages by number")
        return out[:n]

    def morning(self, file, tonight, after, emit, promise=None, extra=None, left=None):
        """Studies one night and packs for the next, which will be night number `after`. Returns the pack; its "who" says how it came about."""
        n = r.bag_size(after)
        bites = list(enumerate(tonight, 1))
        st, tools = self._study_tools(bites, extra, None)
        st["by"], box = "the model", {"pack": None, "ask": None, "note": None}

        def pack(c):
            now = self.pages()
            ids = twin.pack({p["id"]: self.cover.row(p) for p in now}, self.cover.row(None), twin.weights(past), n)
            pages = self.bag(ids, n)
            extra = [str(x).lower()[:12] for x in (c.get("extra") if isinstance(c.get("extra"), list) else [])]
            extra = [x for x in extra if x in bd.B["trays"][0]][:bd.B["extras"]]
            mine = len(extra) == bd.B["extras"]
            box["pack"] = {"extra": extra if mine else counted["extra"], "extra_by": "model" if mine else "counting", "pages": pages, "guess": {"zone": zone_of(c.get("guess")), "why": clean(c.get("why") or "", 130)}, "believe": c.get("believe") if isinstance(c.get("believe"), bool) and promise else None}
            own = [p["title"] for p in pages if p["by"] != STARTER]
            return {"result": {"packed": len(pages)}, "line": f"Sealed a guess. Counting filled the bag with {many(len(pages), 'page')}" + (f", {len(own)} of them written by a doctor." if own else ".") + f" Extra on the tray: {' and '.join(box['pack']['extra']) or 'nothing'}" + ("." if mine else ", by counting.")}

        def ask(c):
            q = clean(c.get("words") or "", 110)
            if sum(ch.isalpha() for ch in q) < 8:
                raise Bad("ask in a few words")
            box["ask"] = q
            return {"result": {"kept": True}, "line": "Prepared a question for you."}

        def diary(c):
            t = clean(c.get("line") or "", 140)
            if len(t) < 5:
                raise Bad("one line, please")
            with self.disk.lock:
                self.disk.save("diary.json", (self.disk.load("diary.json", []) + [{"text": t, "at": int(self.clock()), "by": st["by"]}])[-60:])
            return {"result": {"kept": True}, "line": f"Diary: “{t}”"}

        def lesson(c):
            t = clean(c.get("text") or "", 140)
            if len(t) < 8:
                raise Bad("one short rule, please")
            with self.disk.lock:
                self.disk.save("lessons.json", (self.disk.load("lessons.json", []) + [{"text": t, "at": int(self.clock()), "by": st["by"]}])[-30:])
            return {"result": {"kept": True}, "line": f"Lesson for the next emergency: “{t}”"}

        def note_down(c):
            t = clean(c.get("text") or "", 180)
            if len(t) < 8:
                raise Bad("one sentence, please")
            box["note"] = t
            return {"result": {"kept": True}, "line": "Wrote a note in your file."}

        def read_file(c):
            return {"result": self.dossier(file), "line": f"Read your file: {many(len(file['bites']), 'bite')}."}

        pages = self.pages()
        size = lambda x: R["big"] if x["big"] else R["size"]
        past = file["bites"] + [x for x in tonight if x not in file["bites"]]
        by_id = {p["id"]: self.cover.row(p) for p in pages}
        counted = {"pages": twin.pack(by_id, self.cover.row(None), twin.weights(past), n),
                   "guess": twin.guess(file["firsts"], promise, file["promises"]["kept"], file["promises"]["broken"]),
                   "extra": bd.count_extra([x["spot"] for x in past], after)}
        opener = {"tonight": [{"bite": i, "zone": x["zone"], "at": [round(v) for v in r.axes(tuple(x["spot"]))], "gone_percent": round(100 * x["gone"]), "big": x["big"], "result": x["result"], "by": x.get("by", ""),
                              **({"cut": list(x["cuts"])} if x.get("cuts") else {}), **({"died_of": x["cause"], "after_seconds": x["secs"]} if x.get("cause") else {}),
                              **({"you_operated": True, "plain_code_would_have_saved_it": x["code"]} if x.get("who", {}).get("state") == "awake" else {})} for i, x in bites],
                  "night": "you lost, Pip died three times" if r.kills(tonight) >= R["kills"] else "you won, the player is full",
                  "about_tomorrow_the_player": f"says the first bite will be: {r.zone(tuple(promise))}" if promise else "would not say",
                  "player": self.dossier(file, 20), "supplies_left_at_the_end": left or {}, "your_lessons": [x["text"] for x in self.disk.load("lessons.json", [])[-LESSONS:]],
                  "next_night": {"pages_to_pack": n, "tray": bd.tray(after), "extra_supplies_you_choose": bd.B["extras"], "player_has_one_big_bite": after >= R["big_from"]},
                  "counting_says": counted, "book": [self.facts(p, bites) for p in pages], "book_holds": R["book"], "operation_you_can_write_down": bool(extra), "note": "saves_bites are tonight's bites that page would have saved"}
        def note(line):
            if line["who"].get("model"):
                st["by"] = line["who"]["model"]                              # its "say" line comes before its tool calls run
            emit(line)
        who, _ = self.converse(DAWN_TEXT, opener, {"read_file": read_file, **tools, "ask": ask, "lesson": lesson, "note": note_down, "diary": diary, "pack": pack}, lambda: box["pack"] is not None, self.seconds["dawn"], DAWN_REPLIES, note)
        if box["pack"]:
            return {**box["pack"], "ask": box["ask"], "note": box["note"], "who": who, "for": after}
        if who["state"] == "awake":
            who = {"state": "froze", "why": "it never packed", "seconds": who["seconds"], "model": who["model"]}
        if who["state"] == "froze":
            emit({"who": who, "tool": "froze", "text": f"Dr. Maybe froze over your file: {who['why']}. It carries the same bag as last night."})
        return {"pages": None, "guess": None, "believe": None, "ask": box["ask"], "note": box["note"], "who": who, "for": after, "extra": counted["extra"], "extra_by": "counting"}

    # ---- the orders it leaves for when it is asleep ----
    def habit(self, file):
        last = [GROUP[x["zone"]] for x in file["bites"][-10:]]
        for g in HABITS[:4]:
            if last.count(g) >= .5 * len(last) and last:
                return g
        return "wanderer"

    def from_orders(self, file, night):
        o = self.disk.load("orders.json", {})
        who, n = {"state": "asleep", "by": o["by"], "at": o["when"]}, r.bag_size(night)
        now = self.pages()                                   # asleep or awake, counting fills the bag from the book as it stands
        ids = self.bag(twin.pack({p["id"]: self.cover.row(p) for p in now}, self.cover.row(None), twin.weights(file["bites"]), n), n)
        extra = {"extra": bd.count_extra([x["spot"] for x in file["bites"]], night), "extra_by": "counting"}
        if not file["bites"]:
            return {**extra, "pages": ids, "guess": o["newcomers"]["guess"], "believe": None, "ask": None, "who": who, "for": night, "order": "newcomers"}
        return {**extra, "pages": ids, "guess": None, "believe": None, "ask": None, "who": who, "for": night, "order": self.habit(file)}

    def write_orders(self, emit=lambda x: None):
        """The model writes what will happen while it sleeps. True if it did."""
        crowd = self.disk.load("crowd.json", {"zones": {}, "died": {}, "recent": []})
        bites = list(enumerate(crowd["recent"][-8:], 1))
        st, tools = self._study_tools(bites, None, None)
        st["by"], box = "the model", {"orders": None}

        def orders(c):
            w, h = c.get("newcomers") or {}, c.get("habits") or {}
            new = {"newcomers": {"pages": self.bag(w.get("pages"), 2, st["new"]), "guess": {"zone": zone_of(w.get("guess")), "why": clean(w.get("why") or "", 130)}}, "habits": {}}
            for g in HABITS:
                new["habits"][g] = self.bag(h.get(g), 4, st["new"])
            box["orders"] = new
            return {"result": {"kept": True}, "line": "Left its standing orders."}

        def note(line):
            if line["who"].get("model"):
                st["by"] = line["who"]["model"]
            emit(line)
        first = {z: n for z, n in crowd["zones"].items()}
        opener = {"where_newcomers_bit_first": first or "nobody has played yet", "kills_per_zone_all_players": crowd["died"],
                  "listed_bites": [{"bite": i, "zone": r.zone(tuple(x["spot"])), "at": [round(v) for v in r.axes(tuple(x["spot"]))], "result": x["result"]} for i, x in bites],
                  "book": [self.facts(p) for p in self.pages()], "book_holds": R["book"]}
        who, _ = self.converse(ORDERS_TEXT, opener, {**tools, "orders": orders}, lambda: box["orders"] is not None, self.seconds["dawn"], 2, note)
        if box["orders"]:
            self.disk.save("orders.json", {**box["orders"], "by": who["model"], "when": int(self.clock())})
            return True
        return False
