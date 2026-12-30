"""Pip's insides: organs, vessels, and what a bite does to them second by second. web/body.js holds the same rules; both read body.json.

Places are (cells ahead of the middle, cells to Pip's left), as in rules.axes. A bite cuts the organs that lie under it. Every cut has its own clock,
and they lean on each other: lost blood weakens the heart, a full chest stops it filling, a starved body turns to acid, an open one cools, and cold
or acid blood does not clot, so every bleed gets worse. Which effects are real medicine and which are made up is in the README. All numbers are made up."""
import json, math
from pathlib import Path
import rules as r

B = json.loads(Path(__file__).with_name("body.json").read_text())
ORGANS, ACTS, WATCH = list(B["organs"]), B["acts"], B["watch"]
LUNGS = ("left lung", "right lung")
lim = lambda x, a, b: a if x < a else b if x > b else x

def _points(o):
    """The organ as points: a disc of points half a cell apart, or a vessel in steps of about a quarter cell."""
    if "path" in o:
        out = []
        for (a, l), (c, m) in zip(o["path"], o["path"][1:]):
            n = math.ceil(math.hypot(c - a, m - l) * 4)
            out += [(a + (c - a) * i / n, l + (m - l) * i / n) for i in range(n)]
        t = o.get("taper", 1)                                           # a vessel may grow thinner along its way
        return [(a, l, 1 - (1 - t) * i / len(out)) for i, (a, l) in enumerate(out)]
    (a, l), (p, q) = o["at"], o["r"]
    return [(a + i / 2, l + j / 2, 1) for i in range(-8, 9) for j in range(-8, 9) if (i / 2 / p) ** 2 + (j / 2 / q) ** 2 <= 1]
POINTS = {k: _points(o) for k, o in B["organs"].items()}

def hits(spot, size):
    """{organ: how badly this bite cuts it, 0 to 1}. A vessel is cut or not; an organ counts by the share of it that is gone."""
    a, l = r.axes(spot)
    out = {}
    for k, pts in POINTS.items():
        under = [w for p, q, w in pts if (p - a) ** 2 + (q - l) ** 2 <= size * size]
        n = len(under)
        if "path" in B["organs"][k]:
            if n >= 4:
                out[k] = min(1, .5 + n / 32) * max(under)
        elif n >= .15 * len(pts):
            out[k] = min(1, .25 + n / len(pts))
    return out
HITS = {z: [hits(s, z) for s in r.SPOTS] for z in (r.R["size"], r.R["big"])}

def fresh():
    return {"blood": 1., "warm": 37., "acid": 0., "press": 0., "air": 1., "t": 0, "open": False, "skin": False, "cuts": {}, "mended": [], "ooze": 0., "dead": None}

def wound(p, found, skin):
    """The bite lands. A place mended earlier tonight is scarred over and takes a third of the harm. skin: does the hole itself pull Pip apart?"""
    p.update(t=0, open=False, skin=bool(skin), dead=None, press=0., air=1., ooze=0.)
    p["cuts"] = {k: {"s": s * (B["mended"] if k in p["mended"] else 1), "left": 1., "lost": 0.} for k, s in found.items()}
    return p

def heart(p):
    """How much the heart still moves: it needs blood to push, room to fill, and to be whole."""
    c = p["cuts"].get("heart")
    return lim((p["blood"] - .35) / .5, 0, 1) * (1 - .9 * p["press"]) * (1 - (.4 * c["s"] * c["left"] if c else 0))

def clotting(p):
    return lim(1 - .2 * (37 - p["warm"]) - .7 * p["acid"], .1, 1)

def tick(p):
    """One second."""
    if p["dead"]:
        return
    p["t"] += 1
    cuts, flow, clot = p["cuts"], heart(p), clotting(p)
    worse = (.4 + .6 * flow) * (1 + 1.6 * (1 - clot))
    for k, c in cuts.items():
        if k in B["bleeds"]:
            x = B["bleeds"][k] * c["s"] * c["left"] * worse
            c["lost"] += x; p["blood"] -= x
        if k in B["clots"]:
            c["left"] *= 1 - B["clots"][k] * clot
    ooze = (.0045 if p["open"] else .0012) * (1 - clot)
    p["ooze"] += ooze; p["blood"] -= ooze
    leak = lambda k: cuts[k]["s"] * cuts[k]["left"] if k in cuts else 0
    chest = leak("left lung") + leak("right lung")
    p["press"] = lim(p["press"] + .0105 * chest - .001, 0, 1)
    room = 1 - .3 * sum(cuts[k]["s"] for k in LUNGS if k in cuts) - .3 * p["press"]
    p["air"] += (room * (1 - .95 * leak("nerve knot")) * (.35 + .65 * flow) - p["air"]) * .016
    p["warm"] = lim(p["warm"] + (-.022 if p["open"] else .008) - (.006 if p["skin"] else 0) - .008 * (1 - flow), 20, 37)
    clamped = "artery" in cuts and cuts["artery"].get("by") == "clamp"
    p["acid"] = lim(p["acid"] + .008 * max(0, .7 - flow) + .006 * max(0, .7 - p["air"]) + .0055 * leak("gut") + (.0012 if clamped else 0) - .0012, 0, 1)
    if p["blood"] < .4:
        big = max(cuts, key=lambda k: cuts[k]["lost"], default=None)
        p["dead"] = big if big and cuts[big]["lost"] >= p["ooze"] else "cold"
    elif p["press"] > .95 or flow < .08:
        p["dead"] = max(LUNGS, key=lambda k: cuts[k]["s"] if k in cuts else 0) if p["press"] > .5 else "heart"
    elif p["air"] < .3:
        p["dead"] = "nerve knot" if "nerve knot" in cuts else "heart" if not chest else max(LUNGS, key=lambda k: cuts[k]["s"] if k in cuts else 0)
    elif p["acid"] > .95:
        p["dead"] = "gut" if "gut" in cuts else "cold"
    elif p["skin"] and p["t"] >= B["skin"]:
        p["dead"] = "skin"

def act(p, kit, do, on=None, graft=None):
    """One order: it takes its seconds, then it works. Returns (did it do anything, why not). graft: called for a graft, True if a copy lived."""
    a = ACTS[do]
    if p["dead"] or p["t"] >= WATCH:
        return False, "too late"
    use = a.get("uses")
    if use and kit.get(use, 0) < 1:
        return False, f"no {use} left"
    if "left" in a and on not in a["left"]:
        return False, f"{do} does nothing for the {on}"
    if do != "close":
        p["open"] = p["open"] or do != "blood" and do != "warm"
    c = p["cuts"].get(on)
    idle = "left" in a and (not c or c["left"] <= a["left"][on]) or do == "graft" and not p["skin"]
    seconds = min(a["s"], 8) if idle else a["s"]
    for _ in range(seconds):
        tick(p)
    if p["dead"]:
        return False, "Pip died under the knife"
    if idle:
        return False, "nothing to mend there"
    if do == "graft":
        if graft and not graft():
            return False, "no copy lived with that graft"
        p["skin"] = False
    if "left" in a:
        c["left"], c["by"] = min(c["left"], a["left"][on]), do
        if do == "needle":
            p["press"] = .05
        if on not in p["mended"]:
            p["mended"].append(on)
    if do == "blood":
        p["blood"] = min(1, p["blood"] + .3); p["warm"] = max(20, p["warm"] - .3)
    if do == "warm":
        p["warm"] = min(37, p["warm"] + 1.6)
    if do == "close":
        p["open"] = False
    if use:
        kit[use] -= 1
    return True, ""

def watch(p):
    """Nobody touches Pip any more. Does it last the five minutes?"""
    if p["open"] and not p["dead"]:
        for _ in range(ACTS["close"]["s"]):
            tick(p)
        p["open"] = False
    while not p["dead"] and p["t"] < WATCH:
        tick(p)
    return not p["dead"]

def alone(p):
    """Would Pip live if nobody came?"""
    return watch(json.loads(json.dumps(p)))

def rest(p):
    """Between bites Pip gets half of what it lost back. What was mended stays mended."""
    for k, whole in (("blood", 1), ("warm", 37), ("acid", 0)):
        p[k] += (whole - p[k]) * B["carry"]
    p.update(cuts={}, press=0., air=1., t=0, skin=False, open=False, ooze=0)
    return p

def signs(p):
    """What anyone can see without looking inside. The pulse misleads: it climbs with lost blood, then falls just before the end."""
    lost, cuts = 1 - p["blood"], p["cuts"]
    runs = lambda *ks: any(k in cuts and cuts[k]["left"] > .15 for k in ks)
    pulse = 72 + 150 * min(lost, .33) - (260 * (lost - .33) if lost > .33 else 0) + 45 * p["press"] - 6 * (37 - p["warm"])
    nerve = cuts["nerve knot"]["s"] * cuts["nerve knot"]["left"] if "nerve knot" in cuts else 0
    seen = [w for on, w in ((runs("artery", "heart"), "bright blood in spurts"), (runs("left vein", "right vein", "liver"), "dark blood welling up"), (runs("gut"), "green water in the wound"),
                            (runs(*LUNGS), "bubbles in the wound"), (p["press"] > .3, "one side of the chest is stiff"), (nerve > .2, "long gaps between breaths"), (p["skin"], "the glow is fraying at the edges")) if on]
    return {"seconds": p["t"], "pulse": round(max(20, pulse)), "pressure": round(15 + 100 * heart(p)), "breaths": round((14 + 26 * lost + 14 * p["press"]) * (1 - .8 * nerve)),
            "oxygen": round(100 * lim(p["air"], 0, 1)), "warmth": round(p["warm"], 1), "seen": seen}

FIRST = {"artery": "clamp", "heart": "thread", "liver": "pack", "left lung": "needle", "right lung": "needle", "nerve knot": "tube", "left vein": "clamp", "right vein": "clamp", "gut": "thread"}

def vitals(p):
    """What the page's monitor shows after an order."""
    return {**{k: v for k, v in signs(p).items() if k != "seen"}, "blood": round(p["blood"], 3), "acid": round(p["acid"], 3), "press": round(p["press"], 3),
            "cuts": {k: [round(c["s"], 2), round(c["left"], 2)] for k, c in p["cuts"].items()}, "skin": p["skin"], "dead": p["dead"]}

DOING = {"examine": "Looks inside", "clamp": "Clamps the {}", "stitch": "Stitches the {}", "pack": "Packs the {}", "needle": "Puts a needle in the {}", "patch": "Patches the {}", "tube": "Breathes for Pip through a tube",
         "blood": "Gives a unit of blood", "warm": "Warms Pip", "graft": "Grafts a page over the hole", "close": "Closes"}
DEATHS = {"artery": "Pip bled out from the artery", "heart": "Pip's heart gave out", "liver": "Pip bled out from the liver", "nerve knot": "Pip stopped breathing", "gut": "Pip was poisoned by its own gut", "skin": "Pip's skin came apart",
          "cold": "Pip got cold and acid, its blood stopped clotting, and it oozed away", "let go": "Pip was let go"}

def words(do, on, ok, why):
    return DOING[do].format(on) + ("." if ok and not why else f": {why}.")

def died(p):
    k = p["dead"]
    return DEATHS.get(k, f"Pip bled out from the {k}" if "vein" in k else f"The {k} filled Pip's chest until the heart stopped") + (f", {p['t']} seconds after the bite." if k != "let go" else ".")

def tray(night, extra=()):
    """Tonight's supplies: the same for everyone, and `extra` pieces the doctor chose for this player."""
    kit = dict(B["trays"][min(night, len(B["trays"])) - 1])
    for x in list(extra)[:B["extras"]]:
        kit[x] = kit.get(x, 0) + 1
    return kit

def count_extra(spots, night):
    """The plain-code choice of the extra pieces: what this player's last bites would have used up, against what the tray holds."""
    if not spots:
        return ["clamp", "graft"][:B["extras"]]
    need, out = {}, []
    for s in spots[-12:]:
        for k in HITS[r.R["size"]][r.INDEX[tuple(s)]]:
            need[FIRST[k]] = need.get(FIRST[k], 0) + (.5 if "vein" in k or k == "gut" else 1)
    for _ in range(B["extras"]):
        kit = tray(night, out)
        out.append(max(sorted(need), key=lambda u: need[u] / (kit[u] + .5)))
    return out

def protocol(p, kit, graft=None, step=None):
    """The standing protocol: plain code, always the same order. Look once; stop the fast bleeds; free the chest; breathing; blood; skin; slow leaks; close."""
    def do(what, on=None):
        if p["dead"]:
            return False
        return step(what, on) if step else act(p, kit, what, on, graft)[0]
    open_ = lambda k, most=.5: k in p["cuts"] and p["cuts"][k]["left"] > most
    do("examine")
    if open_("artery"): do("clamp", "artery") if kit["clamp"] else kit["thread"] and do("stitch", "artery")
    if open_("heart"): do("stitch", "heart") if kit["thread"] else kit["pack"] and do("pack", "heart")
    if open_("liver"): do("pack", "liver") if kit["pack"] else kit["thread"] and do("stitch", "liver")
    for k in LUNGS:
        if open_(k) and kit["needle"]: do("needle", k)
    if open_("nerve knot") and kit["tube"]: do("tube", "nerve knot")
    for k in LUNGS:
        if open_(k) and kit["patch"]: do("patch", k)
    if kit["blood"] and p["blood"] < .8: do("blood")
    if p["skin"] and kit["graft"]: do("graft") or kit["graft"] and do("graft")
    for k in ("left vein", "right vein"):
        if open_(k): do("clamp", k) if kit["clamp"] else kit["thread"] and do("stitch", k)
    if open_("gut"): do("stitch", "gut") if kit["thread"] else kit["clamp"] and do("clamp", "gut")
    if p["warm"] < 36: do("warm")
    do("close")
    return watch(p)
