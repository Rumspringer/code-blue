"""The rules of one night, with no clock, disk or model in them. web/rules.js holds the same ones; both read rules.json.

A night: three kills before you are full. Every bite fills you by the share of Pip it takes, small ones by `floor`. You may bite
while there is room; the last bite may overfill you. No two bites of a night may be closer than `apart` cells. From night 3 on, one
bite may be big. A page of the doctor's book was made for one spot and is only tried on bites within `span` cells of it: without
that limit four good pages saved Pip from 92% of all deadly bites and nobody could win (measured, see README)."""
import json, math
from pathlib import Path
import engine as e

R = json.loads(Path(__file__).with_name("rules.json").read_text())
SPOTS = [(y, x) for y in range(-R["reach"], R["reach"] + 1) for x in range(-R["reach"], R["reach"] + 1) if y * y + x * x <= R["reach"] ** 2]
INDEX = {s: i for i, s in enumerate(SPOTS)}
ZONES = ["middle", "nose", "front left", "left side", "back left", "tail", "back right", "right side", "front right"]
HABITS = ["middle", "front", "back", "sides", "wanderer"]
GROUP = {"middle": "middle", "nose": "front", "front left": "front", "front right": "front", "tail": "back", "back left": "back",
         "back right": "back", "left side": "sides", "right side": "sides"}
FRAC = {z: [e.bite(s, z)[1] for s in SPOTS] for z in (R["size"], R["big"])}

def axes(spot):
    """(cells ahead of the middle, cells to Pip's left)."""
    y, x = spot
    return float(y * e.V[0] + x * e.V[1]), float(x * e.V[0] - y * e.V[1])

def spot_at(ahead, left):
    """The nearest whole-cell spot on Pip to those two numbers."""
    y, x = ahead * e.V[0] - left * e.V[1], ahead * e.V[1] + left * e.V[0]
    return min(SPOTS, key=lambda s: ((s[0] - y) ** 2 + (s[1] - x) ** 2, s))

def zone(spot):
    a, l = axes(spot)
    if math.hypot(a, l) < 3:
        return ZONES[0]
    return ZONES[1 + round(math.degrees(math.atan2(l, a)) / 45) % 8]

BY_ZONE = {z: [i for i, s in enumerate(SPOTS) if zone(s) == z] for z in ZONES}

def far(a, b):
    return math.dist(a, b)

def bag_size(night):
    return R["bags"][min(night, len(R["bags"])) - 1]

def may_bite(night, bites, spot, big):
    """None if the bite is allowed, or why not. bites: this night's so far, each with "spot", "gone" and "big"."""
    if spot not in INDEX:
        return "That misses Pip."
    if any(far(spot, tuple(b["spot"])) < R["apart"] for b in bites):
        return "You already bit there tonight."
    if big and (night < R["big_from"] or any(b["big"] for b in bites)):
        return "No big bite left."
    return over(bites) and "The night is over."

def fill(gone):
    return max(R["floor"], gone)

def eaten(bites):
    return sum(fill(b["gone"]) for b in bites)

def reaches(at, spot):
    return far(at, spot) <= R["span"]

def kills(bites):
    return sum(b["result"] == "died" for b in bites)

def over(bites):
    """"won" (three kills), "full" (no room left), "stuck" (nowhere left to bite) or None."""
    if kills(bites) >= R["kills"]:
        return "won"
    if eaten(bites) >= R["cap"]:
        return "full"
    return None if any(all(far(s, tuple(b["spot"])) >= R["apart"] for b in bites) for s in SPOTS) else "stuck"
