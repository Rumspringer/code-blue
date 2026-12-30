"""One question to a chat-completions address, inside hard limits. No key is read or sent: MODEL_URL is the Sprites
connector's gateway address. MODEL is one model id, or several separated by commas, tried in order.
Free accounts allow about 50 questions a day and 20 a minute, failed ones may count, so every try is counted on disk."""
import json, math, os, threading, time, urllib.error, urllib.request
from pathlib import Path

DAY, MINUTE = int(os.environ.get("MODEL_DAY", 45)), 15        # questions allowed per UTC day and per minute
MORNING = 15                                                  # of the day's questions, how many may be spent at 00:00; the rest open up hour by hour
BIGGEST = 100_000                                             # bytes of a reply that are read at all

class Unusable(ValueError):
    pass

class NoQuestions(Exception):
    """The day's or the minute's questions are used up, or the service asked for a pause."""

class Ledger:
    def __init__(self, folder, clock=time.time, day=None):
        self.path, self.clock, self.day, self.lock = Path(folder) / "asked.json", clock, DAY if day is None else day, threading.RLock()

    def read(self):
        try:
            d = json.loads(self.path.read_text())
        except (OSError, ValueError):
            d = {}
        today = time.strftime("%Y-%m-%d", time.gmtime(self.clock()))
        if d.get("day") != today:
            d = {"day": today, "asked": 0, "usable": 0, "rest": d.get("rest", 0), "last": d.get("last", [])}
        return d

    def _write(self, d):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d)); os.replace(tmp, self.path)

    def left(self):
        """Questions that may be asked now. The day's allowance opens up over the day, so one busy hour cannot use all of it."""
        with self.lock:
            d, now = self.read(), self.clock()
            if now < d["rest"]:
                return 0
            hour = now % 86400 / 3600
            open_now = min(self.day, math.ceil(min(MORNING, self.day) + (self.day - min(MORNING, self.day)) * hour / 20))
            return max(0, min(open_now - d["asked"], MINUTE - sum(now - t < 60 for t in d["last"])))

    def take(self):
        with self.lock:
            if self.left() < 1:
                raise NoQuestions
            d, now = self.read(), self.clock()
            d["asked"] += 1
            d["last"] = [t for t in d["last"] if now - t < 60] + [now]
            self._write(d)

    def note(self, usable=False, rest=0):
        with self.lock:
            d = self.read()
            d["usable"] += bool(usable)
            if rest:
                d["rest"] = self.clock() + rest
            self._write(d)

def clean(text, most):
    """Words a model wrote, made safe to store and show: plain characters, one line, no addresses, not too long."""
    s = " ".join(str(text).split())
    s = "".join(c for c in s if c.isalnum() and ord(c) < 592 or c in " .,;:!?'\"()-+%/’“”…")
    for bad in ("http", "www.", "//", ".com", ".net", ".org", ".io"):
        while bad in s.lower():
            i = s.lower().index(bad); s = s[:i] + s[i + len(bad):]
    s = " ".join(s.split())
    return s if len(s) <= most else s[:most].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"

def post(url, model, messages, seconds, tokens=1200):
    """(reply text, model the service says answered). Gives up after `seconds` in all: a socket timeout alone lets a slow drip run for ever."""
    box = []
    def run():
        try:
            body = {"model": model, "temperature": .6, "max_tokens": tokens, "messages": messages}
            body.update(json.loads(os.environ.get("MODEL_EXTRA") or "{}"))
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=seconds) as r:
                d = json.loads(r.read(BIGGEST))
            text = d["choices"][0]["message"]["content"]
            if not isinstance(text, str) or not text.strip():
                raise Unusable("empty reply")
            box.append((text, d.get("model")))
        except (KeyError, IndexError, TypeError, ValueError, RecursionError) as x:
            box.append(x if isinstance(x, Unusable) else Unusable("not a chat reply"))
        except BaseException as x:
            box.append(x)
    t = threading.Thread(target=run, daemon=True)
    t.start(); t.join(seconds)
    if not box:
        raise TimeoutError("too slow")
    if isinstance(box[0], BaseException):
        raise box[0]
    return box[0]

def first_object(text):
    """The first JSON object in the reply that holds a list called "calls". Thinking aloud and code fences around it are ignored."""
    if "</think>" in text:
        text = text.rsplit("</think>", 1)[1]
    read, at, tries = json.JSONDecoder(parse_constant=lambda c: None), text.find("{"), 0
    while at >= 0 and tries < 60:
        tries += 1
        try:
            d, _ = read.raw_decode(text, at)
            if isinstance(d, dict) and isinstance(d.get("calls"), list):
                return d
        except (ValueError, RecursionError):
            pass
        at = text.find("{", at + 1)
    raise Unusable('no JSON object with "calls"')

class Model:
    """Asks, counts, and gives (object, model name, seconds) or raises NoQuestions, TimeoutError or Unusable."""
    def __init__(self, folder, url=None, models=None, clock=time.time, day=None):
        self.url = os.environ.get("MODEL_URL", "") if url is None else url
        self.models = models or [m.strip() for m in os.environ.get("MODEL", "").split(",") if m.strip()] or ["openrouter/free"]
        self.ledger = Ledger(folder, clock, day)

    def left(self):
        return self.ledger.left() if self.url else 0

    def ask(self, messages, until):
        """`until` is a time.monotonic() moment. The first model gets most of the time that is left, the next ones the rest."""
        start, why = time.monotonic(), None
        for i, model in enumerate(self.models):
            room = until - time.monotonic()
            if room < .3:
                break
            if not self.url:
                raise NoQuestions
            try:
                self.ledger.take()
            except NoQuestions:
                if why is None:
                    raise
                break
            try:
                text, used = post(self.url, model, messages, room if i + 1 == len(self.models) else room * .65)
                d = first_object(text)
                self.ledger.note(usable=True)
                name = "".join(c for c in str(used or model) if c.isascii() and (c.isalnum() or c in "-._:/"))[:60] or "a model without a name"
                return d, text, name, round(time.monotonic() - start, 1)
            except urllib.error.HTTPError as x:
                why = Unusable(f"the service answered {x.code}")
                if i + 1 == len(self.models):                 # refused by the last one: asking again at once will not help
                    self.ledger.note(rest=600 if x.code == 429 or x.code >= 500 else 3600)
            except (Unusable, TimeoutError) as x:
                why = x
            except OSError as x:
                why = TimeoutError("too slow") if "timed out" in str(x) else Unusable("no connection")
        raise why or TimeoutError("too slow")
