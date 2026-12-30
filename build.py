"""Puts the page together:  index.html (served by the Sprite) and preview.html (one file, no server, no network, no model)."""
import json
from pathlib import Path
HERE = Path(__file__).parent
read = lambda n: (HERE / n).read_text().strip()
flat = lambda d: json.dumps(d, separators=(",", ":")).replace("</", "<\\/")

COMMON = """<h2>What is real here</h2><p>Pip is Orbium, a creature from Bert Chan's Lenia: numbers on a grid that hold each other together. A bite deletes
some of them. A surgery changes the rest and puts nothing back from a stored copy. Whether Pip lives is worked out by running its rules for 300 steps,
on your device for the picture and by the same rules for the verdict. Nobody scripted which bites kill. It is a game, not medicine.</p>
<h2>Pip's insides</h2><p>Pip now has invented organs and veins inside it: a nerve knot, two lungs, a heart, a liver, a gut, one artery and two veins.
A bite cuts what lies under it, and each cut has its own clock while the surgeon works: fast bleeding, a chest filling with pressure, breathing
slowing, slow leaks, cooling, and blood that stops clotting when cold or acid. Surgery supplies (clamps, thread, a pack, a needle, a patch, a tube, blood, and new skin to regrow over a hole) last the whole night, so spending them on one injury leaves another open. The surgery supplies are shown, and during surgery the few health numbers that decide life or death stay up (blood left, oxygen, warmth) with the rest one tap away; the pulse can mislead. Mended organs stay scarred for the night, so Pip does not grow back whole: biting a scarred organ again does about a third of the harm. You are the villain hunting Pip; the surgeon tries to undo your damage.</p>
<p>Mechanics borrowed from real trauma care, with sources: stop catastrophic bleeding before airway and breathing
(<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2579588/">PMC2579588</a>); cold, acid and failing clotting, and short damage-control surgery
before repair (<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC8600903/">PMC8600903</a>); heart rate has no simple linear link to bleeding
deaths (<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC9582324/">PMC9582324</a>); a tension pneumothorax compresses the heart's return and
is needled first (<a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC10332561/">PMC10332561</a>).
Everything else is invented: the creature, the organ layout, every number, and the gut and nerve-knot mechanics. It is a game, not medicine.</p>"""
LIVE = """<p>How this uses a Sprite + connector: Dr. Maybe, the AI surgeon, is a language model reached from a private Fly Sprite (code-blue). This page talks to the game on that Sprite; the Sprite reaches free models through the Fly Sprites OpenRouter connector, and plain code on the Sprite runs Pip's rules, counts your bites and holds the fixed-rules fallback. The agent panel on the game screen names the connector and the configured free models, says whether the AI doctor is awake, and shows what it just did.</p><p>Dr. Maybe decides what to examine, the order of its surgery and what to spend, what to practise and write down overnight,
which repair recipes to throw away, what to ask you, whether you lie, and where you will start. Plain code chooses the repair recipes it brings tonight by counting your bites, because counting did that better. Plain code runs the copies and keeps the rules. Every line says how it came about:
<b>AI surgeon answered just now</b>, a model answered. <b>AI surgeon's earlier notes</b>, with the date. <b>AI surgeon did not answer in time</b>, and simple fixed rules (plain code, no AI, labelled as such) operate instead.
Free questions are few, so it is often asleep. Text the AI surgeon writes is labelled as its own words.</p><p>It keeps where you bit, what you promised and who won, under a random number stored in your browser. No name, no address.</p>"""
PREVIEW = """<p><b>No AI is running in this preview.</b> Dr. Maybe is asleep here: no Sprite, no connector and no model — simple fixed rules made of plain code on this device act instead, and their lines say so. In the live game Dr. Maybe runs on a private Fly Sprite (code-blue) and reaches free models through the Fly Sprites OpenRouter connector, with those same fixed rules as the fallback when it does not answer in time.
The physics, the rules, the first eight repair recipes and the bites are the real ones. Your bites stay in this browser.</p>"""

def page(api, how, data):
    out = read("web/page.html")
    for mark, text in (("<!--HOW-->", COMMON + how), ("/*DATA*/", data), ("/*SIM*/", read("web/sim.js")), ("/*RULES*/", read("web/rules.js")), ("/*BODY*/", read("web/body.js")), ("/*API*/", read("web/" + api)),
                       ("/*STAGE*/", read("web/stage.js")), ("/*GAME*/", read("web/game.js"))):
        assert out.count(mark) == 1, mark
        out = out.replace(mark, text)
    return out

if __name__ == "__main__":
    data = "const ORBIUM=" + flat(json.loads(read("orbium.json"))) + ";\nconst RULES=" + flat(json.loads(read("rules.json"))) + ";\nconst BODY=" + flat(json.loads(read("body.json"))) + ";"
    (HERE / "index.html").write_text(page("remote.js", LIVE, data))
    import re
    preview = re.sub(r'<a href="https://pmc\.ncbi\.nlm\.nih\.gov/articles/(PMC\d+)/">\1</a>', r"\1 (full link in README)", page("local.js", PREVIEW, data + "\nconst START=" + flat(json.loads(read("starter.json"))) + ";"))
    (HERE / "preview.html").write_text(preview.replace("<title>Code Blue</title>", "<title>Code Blue (preview, no AI running)</title>"))
    print({n: (HERE / n).stat().st_size for n in ("index.html", "preview.html")})
