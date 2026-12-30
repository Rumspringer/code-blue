# Code Blue

**Everyone else built an agent that helps you. This one studies you so it can stop you.** A game, not medical advice.

Pip is a glowing creature made of numbers. You are the thing in the dark water: you bite. Dr. Maybe, an agent on a Fly.io Sprite, keeps Pip alive. It carries
a few pages of surgery, face down. It remembers where you bite, writes new pages against you, guesses where you will start, and decides whether you lie.

## A night
Three kills before you are full, and the night is yours. You are full after eating one whole Pip. Full first, the doctor wins and your run is over.
1. Aim. The lilac marks are the pages in its book: a page is made for one spot and reaches four cells around it. You can see the book, never the bag.
2. Bite. Time freezes while it thinks. The pages in the bag that reach the bite are tried on copies of Pip, for real. One grafts over the torn skin: Pip may live, and you now know that page is there. But the bite also cuts what lies inside Pip — nerve knot, lungs, heart, liver, gut, artery, veins, all drawn on its body — and each cut has its own clock.
3. If Pip would die untreated, the doctor operates: it reads vitals and signs (examining costs seconds), then gives ordered surgical orders — clamp, needle, tube, patch, pack, stitch, blood, warm, graft, close — each taking seconds while every cut goes on. Supplies last the whole night, so spending them on one injury leaves another open; the tray and vitals are shown to you. It may also let Pip go to keep its supplies.
4. In the morning it asks where you will start tomorrow. You may lie; it keeps count. Then it works on its book and seals a guess; plain code fills its bag from that book by counting your bites.

Night 1: two pages. Night 2: three. Night 3: you get one big bite. Night 4 on: four pages. The score is nights in a row.

## Where the agent is
`doctor.py` is the loop: a situation goes to the model, it answers with tool calls, the server checks and runs them, the results go back, until it operates, lets go or has packed.

| When | Tools | Answers it may give |
|---|---|---|
| Emergency, live, 20 s | examine, read_file, operate (ordered orders), let_go | 2 a bite, 4 a night |
| Morning, 45 s | read_file, practise, write_page, tear_page, ask, diary, pack | up to 3, usually 1 |
| Twice a day | practise, write_page, tear_page, orders | up to 2 |

It decides which plans to rehearse, when to spend its one operation, what to practise, write and tear, what to ask you, where you will start, whether you lie. It does not fill its own bag: on 10 real-model mornings
it stopped 30 of 44 deadly bites where plain counting stopped 36, so counting fills the bag from the book the doctor keeps.
Code decides nothing for it: it runs copies, keeps the rules and refuses what is outside them. Memory on disk: the book (shared by all visitors), your file (bites under a
random number, with a forget-me button), a diary, its standing orders.

Every line on the page is labelled: **awake** (a model answered just now, with name and seconds), **asleep** (notes from earlier, dated) or **froze** (no usable answer in time; nothing
steps in: the standing protocol — plain code, labelled as such — operates instead, as it does when the doctor is asleep. The same protocol is the plain-code comparison shown beside live operations; nothing measured says the model out-operates it). A plain-code twin counts the same way over the starting book, so the two scores differ only by the pages a doctor wrote.
Its last live emergency is kept and shown as a dated replay while it sleeps.

Free models allow about 50 questions a day. `model.py` counts every try on disk: 45 a day, 15 a minute, 15 at 00:00 UTC and the rest opening up by 20:00. A visitor gets
two awake nights a day. After that the doctor is asleep and you meet its notes.

## Run
    python3 -m pip install numpy
    python3 build.py                                  # index.html and preview.html
    python3 server.py 8080                            # asleep; add MODEL_URL=<connector chat URL> MODEL=<ids> to wake it
    python3 gate.py run <connector chat URL> <model>  # can this model be the doctor? about 45 questions
    python3 practice.py 4                             # practice nights against scripted biters, before opening
    python3 -m unittest test_game                     # stub model only, node for the page tests; includes body parity
    sh deploy.sh <connector chat URL>                 # a Sprite, private unless PUBLIC=1
If a model thinks too long, `MODEL_EXTRA` holds JSON that is merged into each request, e.g. `{"reasoning": {"enabled": false}}`.
`preview.html` is the whole game in one file with no network and no AI: a stand-in made of plain code plays the doctor and says so.

## Pip's insides, and what is invented
Organs and veins are drawn inside Pip where `body.json` puts them; `body.py` and `web/body.js` run the same second-by-second rules (parity-tested), and the page shows the tray of supplies left and Pip's vitals after every order. Borrowed mechanics, with sources: stop catastrophic bleeding before airway/breathing (https://pmc.ncbi.nlm.nih.gov/articles/PMC2579588/); cold, acid and failing clotting, and short damage-control surgery before repair (https://pmc.ncbi.nlm.nih.gov/articles/PMC8600903/); heart rate has no simple linear link to bleeding deaths, so the pulse misleads (https://pmc.ncbi.nlm.nih.gov/articles/PMC9582324/); tension pneumothorax compresses the heart's return, needle first (https://pmc.ncbi.nlm.nih.gov/articles/PMC10332561/). Everything else is invented: the creature, organ layout, every number, and the gut and nerve-knot mechanics. It is a game, not medicine.

Balance (scripted biters, no model, 80 careers/policy; full tables and assumptions in `BALANCE.md`): pooled kills by zone in the new rules top out at middle 16.8% (v6: right side 26.4%); by cause cold 23.6%, nerve knot 21.7%, artery 12.4%, heart 10.8%, gut 8.7%, liver 7.0%, skin 5.0%, lungs 9.2% together, veins 1.7% together — no organ, zone or policy above ~35% of kills. The standing protocol saves 65.7% of emergencies vs 54.4% for the same orders in random order. An always-one-spot player wins 0-25% of nights on average; a tray-reading oracle wins 74% (a ceiling, not a human prediction).

## Measured (v6, before organs; kept for the record)
Scripted players, all four nights played whether won or not. "Thinker" uses only what the page shows (which pages reach a place, which are face up or ruled out) and past bites.

| Player | Against the doctor asleep, real game code, 48 careers: nights 1 to 4 | Against a doctor made of plain code that learns and packs, by lookup table, 80 careers: nights 1 to 5 |
|---|---|---|
| always the middle | 0, 23, 21, 0% | 0% on all |
| only the rim | 0, 0, 2, 0% | 0% on all |
| always the nose | 54, 0, 0, 0% | 61, 0, 0, 0, 0% |
| back to where it killed | 0, 15, 10, 0% | 0% on all |
| anywhere | 21, 15, 17, 10% | 31, 16, 12, 4, 6% |
| smallest bites that still kill | 100, 31, 33, 12% | 100, 0, 0, 0, 0% |
| thinker, careless | 96, 46, 29, 31% | 99, 56, 44, 16, 26% |
| thinker | 100, 79, 56, 29% | 100, 91, 88, 20, 24% |

- Whether the doctor packs well matters. Mean streak of the careless thinker: 1.8 nights against a bag counted for them, 1.1 against the best general bag, 2.4 against a random bag. For a
  creature of habit (the nose) personal packing is best: 0% from night 2 on, though the general bag does nearly as well (0 to 1%). So "knowing you" by counting helps against habits and can be read by someone who thinks. That gap is the model's chance.
- **Two rules changed from DESIGN-v2, because the measurements asked for it.** (1) With pages found by guided search, four pages saved Pip from 92% of all deadly bites and scripted players won 0%. So a page
  now reaches only four cells, and the bag is fully face down while the book is open to read. (2) A stomach of 1.4 let "always the middle" win up to 100% of nights against the sleeping doctor. It is now one whole Pip, and a small bite fills at least a tenth.
- One round of 12 rehearsals mends 95% of deadly bites, 81% in the middle. So spending the operation is a real question mostly in the middle.
- Phone and server gave the same verdict on 1,508 of 1,508 operations over all 197 spots and both bite sizes.
- One bite takes 10 to 15 seconds until the next choice, a night 4 to 7 bites.
- The gate, answered by the test stub (a few fixed rules, not a model): 40 of 40 usable, 43 questions; its bags stopped 59 of 89 deadly bites, the twin's 70, random ones 44, the best in hindsight 81.

Reproduce: `lab/asleep.py`, `lab/balance.py 1.0 3 4 80 2,3,3,4`, `lab/em12.py`, `gate.py`. The learning doctor in `lab/balance.py` is a sketch of the twin, not a language model.

## Honest limits
- Real free model (`openrouter/free`, reasoning off; run on Dec 29 by a second agent, not rerun here): 10 of 10 new mornings usable, median 2.25 s; choosing its own bag it stopped 30 of 44 deadly bites, counting 36, and it read 3 of 7 lies. That is why
  counting fills the bag now. No real model has been scored on the page writing yet, and no person has played this version.
- The model is not needed to find cures: 12 random copies mend almost any bite outside the middle. Its case rests on reading you.
- Asleep, the notes do not learn. Then it is a puzzle, not an agent.
- The kill rule is fixed physics from one frozen pose. Someone who maps every spot by hand wins.
- On night 1 the smallest deadly bites always win: every newcomer meets the same two pages.
- The page has been run in a stub browser and its frames drawn by a script, not looked at in a real browser.
- deploy.sh has been rehearsed with a pretend `fly`, never on a Sprite.

Pip is Orbium from Bert Chan's Lenia. MIT licence.
