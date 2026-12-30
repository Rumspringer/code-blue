"""Practice nights before opening: the doctor leaves its standing orders, then plays scripted biters, so that its book on day one is its own work.
python3 practice.py [nights]     Asks the model at MODEL_URL: 1 to 2 questions for the orders, up to 6 a night. They count against the same daily limit.
Scripted players leave no trace in the public score or in what newcomers do."""
import os, random, sys, time
from pathlib import Path
import rules as r
from game import AWAKE_NIGHTS, Game

BITERS = {"loves the nose": lambda s: r.far(s, r.spot_at(6, 0)), "loves the middle": lambda s: r.far(s, (0, 0)), "goes round the tail": lambda s: r.far(s, r.spot_at(-6, 1)),
          "nibbles the left": lambda s: r.far(s, r.spot_at(0, 6)), "wanders": lambda s: random.random() * 8}

def play(g, name, taste, say=print):
    me = f"{random.SystemRandom().randrange(16 ** 16):016x}"
    g.keep(me, {**g.file(me), "scripted": True})
    def wait(done):
        while not done(v := g.look(me)):
            time.sleep(.1)
        return v
    for _ in range(AWAKE_NIGHTS):
        v = g.night(me)
        if not v["awake"]:
            say("no questions left; stopping"); break
        while not v["over"]:
            free = [s for s in r.SPOTS if not r.may_bite(v["night"], v["bites"], s, False)]
            v = g.bite(me, v["id"], list(min(free, key=lambda s: taste(s) + random.random())), False)
            v = wait(lambda v: v.get("theatre") != "open")
        g.promise(me, None)
        w = wait(lambda v: v["dawn"] == "done")
        say(f"{name}: {'lost' if v['over'] == 'won' else 'kept Pip alive'}, {len(v['bites'])} bites.", *(q["text"] for q in w["log"] if q["tool"] in ("write_page", "diary", "froze", "asleep")))
    g.forget(me)

if __name__ == "__main__":
    g = Game(os.environ.get("WARD_DIR", Path(__file__).parent / "ward"))
    print("orders written" if g.doc.write_orders(lambda q: print(" ", q["text"])) else "no usable orders")
    names = list(BITERS)
    for i in range((int(sys.argv[1]) if len(sys.argv) > 1 else 4) // AWAKE_NIGHTS):
        if g.model.left() < 6:
            print("stopping: questions are kept for visitors"); break
        play(g, names[i % len(names)], BITERS[names[i % len(names)]])
    print(f"{g.model.ledger.read()['asked']} questions asked today, {g.model.ledger.read()['usable']} usable")
