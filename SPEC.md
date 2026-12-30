# Code Blue v3: Pip gets a body (build spec, Dec 29 2026)

## Design requirement
There must be several distinct ways to lose, in different places, at different speeds, so covering one opens another, and the player has a counter to each. Difficulty comes from parts that affect each other, not from more things to tap. Keep it readable on a 390 px phone. Creature fictional, data made up, keep "it is a game, not medicine".

## Shape (improve it if you can, say why)
- Keep the Lenia Pip and the page system (tissue). Add an anatomy layer in Pip coordinates: heart, two lungs, liver, gut, nerve knot (brain) at the nose, a main artery along the middle, veins branching out. Show them as soft glowing shapes and vessels inside Pip.
- A bite injures what lies inside it. Each injury has its own clock: artery bleeds fast, vein slow; punctured lung builds pressure that stops the heart filling; liver bleeds hard; gut leaks slowly; nerve knot slows breathing. Blood loss speeds lungs and heart; heart rate is a misleading sign; long open surgery cools Pip, cold and acid stop clotting, so every bleed gets worse.
- The surgeon's emergency becomes an ordered plan: it reads vitals and signs (it does not see the wound list for free; examining costs time), then orders actions (clamp, decompress, seal, pack, stitch, warm, give blood, graft a page, close). Each action takes time while Pip's vitals tick. Wrong order kills. Short "temporise now" surgery beats long perfect surgery. One model reply should be enough for a plan.
- Supplies are limited per night (few clamps, one needle, one pack, one unit of blood...), so spending on one injury leaves another open. That is the player's counter; show the player what has been spent.
- Model off or out of time: a fixed standing protocol in plain code runs, labelled as such (keep the awake / asleep / froze labels honest). The same protocol is the plain-code twin the model is compared with. Never claim the model out-predicts or out-operates the code unless measured; nothing measured so far says it does.
- Agentic stays: the model decides what to examine, the order of actions, what to write in its book overnight, what to ask the player, whether to believe them.

## Sources (note in README and the in-game "how" section which mechanic comes from which; everything else is labelled invented)
- Stop catastrophic bleeding before airway/breathing: https://pmc.ncbi.nlm.nih.gov/articles/PMC2579588/
- Cold, acid, failing clotting; short damage-control surgery then repair later: https://pmc.ncbi.nlm.nih.gov/articles/PMC8600903/
- Heart rate has no simple linear link to bleeding deaths: https://pmc.ncbi.nlm.nih.gov/articles/PMC9582324/
- Tension pneumothorax compresses the heart's return; needle first: https://pmc.ncbi.nlm.nih.gov/articles/PMC10332561/
Numbers, organ layout, gut and nerve-knot mechanics are invented.

## Proof, by simulation (put the tables in BALANCE.md)
1. In the CURRENT rules (../game2), measure where deaths come from by bite zone against scripted biters.
2. In the new rules, show no single organ/zone or scripted policy accounts for most kills (aim: none above ~35% of kills; an always-one-spot player does clearly worse than a player who reads what is spent), the standing protocol neither saves everything nor nothing, and a sensible ordered plan saves clearly more than a random order.

## Rules
- Work only in this folder (game3/). ../game2 is deployed; do not touch it.
- Keep tests passing and add tests for the new physics and tools (python3 -m unittest test_game; stub model in test/stub.py, teach it the new tools). Server and phone page must agree (test/parity).
- No real model calls, no network deploys, nothing public, no installs, never launch a browser.
- Run lab/sim work with OMP_NUM_THREADS=1. Rebuild index.html with build.py (edit web/ sources, not the built file).
- Deadline is tight: a smaller thing that works and is clear beats a bigger one half done. Build the thinnest complete version first (two or three injury types end to end), then add the rest.
- Append short progress lines to PROGRESS.md as you go. Final report under 250 words: what works, the balance numbers, what you did not check, what is invented.
