# Balance: v6 vs organs (scripted biters, no model) — FINAL tuned run

Run Dec 29 2026 with scripted biters only; no model calls, no network, no deploy.
Script: `lab/balance_compare.py`. Reproduce primary:
`OMP_NUM_THREADS=1 python3 lab/balance_compare.py --careers 80 --sens-careers 20`
(80 careers/policy primary; raw run outputs are not included in this source bundle).
Win% SE <= ~5.6 points at n=80. Shares recomputed from raw counts.

## Tuning applied after the first run (below, kept for the record)
First run: protocol saved 53.1%, night-1 player wins 52-100%, reads-the-tray 100/95/81/68,
gut never killed alone, veins drawn outside the body and almost never cut. Changes, all
invented numbers: gut acid clock up (untreated gut death ~221 s, stitch saves); veins moved
inside the silhouette; tray strengthened (night 1: clamp 4, thread 2, pack 2, needle 1,
patch 2, tube 1, blood 2, graft 3, rising after); carry 0.5 -> 0.65; default extra supplies
clamp+graft for a player with no past bites; protocol order needle -> tube -> patch,
blood below 0.8, warm below 36.

## Final numbers (primary graft/cure assumption, labelled invented: 0.81 middle / 0.95
elsewhere, from the README rehearsal line, because `lab/em12.npz` is missing from the zip;
sensitivity constant 0.8 / 0.5 at 20 careers: protocol 63.6% / 59.6%, conclusions unchanged)

Win% nights 1-4, v6 -> new: anywhere 25/10/9/8 -> 24/29/18/10; always middle 0/0/0/0 ->
0/0/1/0; always nose 12/0/0/0 -> 22/14/20/0; always left chest 8/0/0/0 -> 61/0/0/0;
always left side 5/0/0/0 -> 0/0/0/0; always liver 0/0/0/0 -> 5/0/2/0; always tail
1/0/0/0 -> 44/0/28/30; back-to-where-it-killed 18/5/0/0 -> 38/21/21/16;
reads-the-tray 1/0/16/15 -> 79/85/75/58; smallest-deadly 100/100/100/72 -> 100/34/15/1.
Kills/night v6->new range 0.12-2.52 new vs 0.13-2.93 v6 (per policy in balance-rerun2.txt).

Kills by zone, pooled: v6 2,641 kills — right side 26.4%, nose 17.2%, front left 13.7%,
back left 10.8%, left side 8.8%, middle 8.0%, front right 7.7%, back right 5.4%, tail 2.2%.
New 4,422 kills / 15,471 bites — middle 741 (16.8%), nose 731 (16.5%), front left 691
(15.6%), front right 586 (13.3%), back right 443 (10.0%), back left 427 (9.7%), tail 315
(7.1%), right side 302 (6.8%), left side 186 (4.2%). Kill rate/bite new: middle 63%,
front right 54%, nose 45%, others 12-23%.

Kills by cause/organ, new pooled: cold 1,043/4,422 = 23.6%, nerve knot 960 (21.7%),
artery 548 (12.4%), heart 479 (10.8%), gut 383 (8.7%), liver 311 (7.0%), skin 222 (5.0%),
left lung 220 (5.0%), right lung 184 (4.2%), right vein 69 (1.6%), left vein 3 (0.1%).
Largest policy share: v6 smallest-deadly 938/2,641 = 35.5%; new reads-the-tray
805/4,422 = 18.2%.

## Aim check
- No organ/zone/policy above ~35% of pooled kills: **met** (max cause cold 23.6%, max zone
  middle 16.8%, max policy reads-the-tray 18.2%). Per-policy concentration remains by
  anatomy (e.g. always-nose kills are 76% nerve knot; smallest-deadly 53% skin) — a
  one-spot biter necessarily dies of what is under that spot.
- Several ways to lose at different speeds, counter to each, spending opens another:
  clocks measured alone at full severity — nerve knot 83 s, lung 101 s, artery 138 s,
  heart 209 s, gut 221 s, liver 233 s, skin 150 s (torn, ungrafted); veins clot if warm and
  kill mainly when cold/acid or supplies are spent. Counters: clamp/stitch, needle+patch,
  tube, pack, blood, warm, graft — each spends a finite tray item (see tray in body.json).
- Standing protocol neither saves everything nor nothing: 8,453/12,875 = 65.7% of
  emergencies (54% night 1 -> 72% night 4). Random order of the same orders: 7,008/12,875
  = 54.4% (paired discordant 1,734 protocol-only vs 289 random-only). Nobody 0% by
  construction (emergency = would not survive untreated).
- Always-one-spot vs reads-the-tray: mean win% nights 1-4 reads-the-tray 74% vs one-spot
  0-25%. Reads-the-tray is an oracle-ish scorer (exact organ/supply scoring), so 74% is a
  ceiling for a thinking human, not a prediction; it is still the strongest policy and the
  main difficulty caveat. Left side is near-useless (0.12 kills/night); left vein almost
  never the recorded cause (0.1%) though vein cuts contribute blood loss credited elsewhere.

Assumptions/invented: graft/cure chance above; no overnight page learning in either ruleset
(starter book only, so v6 doctor weaker than README's); v6 operation spent greedily on first
uncovered deadly bite; big bite scripted as 3rd bite; policy definitions in the script.
All organ numbers/layout invented. It is a game, not medicine.

---
# First run (pre-tuning, for the record)

# Balance: v6 vs organs (scripted biters, no model)

Run 2026-12-29; no model used, no network/browser/deploy.
Script: `lab/balance_compare.py` (adapted from `lab/body_balance.py`).
Reproduce: `OMP_NUM_THREADS=1 python3 lab/balance_compare.py --careers 80 --sens-careers 30 --variant-careers 30 --variants graft1,extras3,carry65`
Runtime of that run: 135.8 s (4 workers). Primary: 80 careers/policy/ruleset
(800 careers, 3,200 nights per ruleset); sensitivity and variants: 30 careers/policy.
Win% standard error is at most ~5.6 points at n=80, ~9.1 points at n=30. All shares below
were recomputed from the raw counts shown.

## Headline verdict

- **Pooled aim met in the new rules.** No zone above 15.5% of kills, no cause/organ above
  19.9% (`cold`), no policy above 14.5% of kills — all well under the ~35% aim.
- **Standing protocol neither saves everything nor nothing:** 6,940/13,077 = 53.1% of
  emergencies, rising by night (34% → 55% → 57% → 67%) as tray/bag/extras adapt.
- **Ordered beats random, paired on the same emergencies:** protocol 53.1% vs random order
  5,858/13,077 = 44.8% (gap 8.3 points; discordant pairs 1,308 protocol-only saves vs
  226 random-only). Nobody saves 0/13,077 — true by construction, see Method.
- **Always-one-spot does clearly worse than reads-the-tray (new):** mean win% over nights
  1–4 is 86% for reads-the-tray vs 2–38% for the six one-spot policies. On nights 2–4
  reads-the-tray wins 95/81/68% while the best one-spot policy manages 34/16/14%.
- **Difficulty caveats (not the ~35% aim, but real):** the player wins far more in the new
  rules than in starter-book v6, especially night 1 (most policies 52–100% night-1 wins;
  protocol saves only 34% of night-1 emergencies) and with two policies all run:
  reads-the-tray 100/95/81/68% and smallest-deadly 100/96/84/12%. Fixed-spot policies
  collapse after night 1 (counting bag + `count_extra` adaptation is a cliff, not a slope).
  `always left side` is near-useless (0.62 kills/night, 6/0/0/0% wins); veins and gut
  almost never cause death (left vein 10/6,137 = 0.2%, right vein 1.2%, gut 3.2%).
- **Per-policy concentration exists by anatomy:** within a one-spot policy the top cause is
  31–57% of its kills (nose→nerve knot 49%, tail→artery 57%, middle→cold 52%,
  smallest-deadly→skin 43%). The SPEC aim ("no single organ/zone or scripted policy
  accounts for most kills") reads as pooled, and pooled it is met; if it was meant
  per-policy, it is missed for the fixed-spot probes, unavoidably for a one-spot biter.

## Assumptions (labelled invented where they are)

- `lab/em12.npz` is **missing from this zip**, so `lab/body_balance.py` cannot run as-is.
  Graft success (new) and operation cure (v6) use an explicit assumption instead:
  **primary "zone": 0.81 in the middle zone, 0.95 elsewhere** — from the README line
  "One round of 12 rehearsals mends 95% of deadly bites, 81% in the middle"; applying that
  rehearsal number to a graft and to the v6 operation is invented. Sensitivity runs use
  constant 0.8 and constant 0.5 for every spot (below); conclusions do not change.
- v6: `starter.json` alone rows (164/197 deadly at size 4; 195/197 at size 5), starter
  page cover rows within reach (`twin.reachable`), bag packed by counting (`twin.pack` on
  `twin.weights` of past bites), bags 2/3/3/4 on nights 1–4, cap 0.85, floor 0.1, 3 kills,
  bites ≥3 apart, big bite night ≥3. **No overnight page learning in either ruleset**
  (starter book only), so this v6 doctor is weaker than the README's learning doctor.
  Invented scripted choices: the one operation/night is spent greedily on the first
  uncovered deadly bite; the big bite is the 3rd bite of the night (smallest-deadly always
  bites small); same big-bite rule in both rulesets.
- New: `body.protocol` on every emergency; tray per night + `body.count_extra` extras;
  skin torn iff alone-deadly and no bag page saves (bag pages only hold skin; organ cuts
  always land); Pip carries half its losses between bites (`body.rest`); mended organs
  scarred (`body.wound`). An **emergency** is a bite Pip would not survive untreated
  (`body.alone` false) — 13,077/14,865 = 88.0% of bites. Random-order and nobody doctors
  were run on clones of the exact emergencies the protocol faced, with the same graft-luck
  seed, so all three save% share one denominator; nobody = 0% is then tautological.
  Random order = the protocol's orders for those cuts, shuffled (from `body_balance.py`).
- Policies are probes, not all realistic: smallest-deadly knows the alone row;
  reads-the-tray (new) scores spots by organ cuts vs supplies left / mended scars / carried
  blood (adapted from `body_balance.want`); in v6 there is no tray, so its analogue reads
  the book (pages reaching a spot). Fixed spots aim at anatomy coordinates (ahead, left):
  middle (0,0), nose (6,0), left chest (4,5), left side (0,7), liver (−2,−3), tail (−7,0),
  with jitter and the ≥3-apart rule. Back-to-where-it-killed uses all prior kills this
  career, including earlier tonight.

## Win% by policy, nights 1–4 (primary, 80 careers/policy)

| policy | v6 win% n1–4 | new win% n1–4 | kills/night v6→new | bites/night v6→new |
|---|---|---|---|---|
| anywhere | 25 10 9 8 | 64 39 25 9 | 1.29→2.08 | 4.6→4.3 |
| always middle | 0 0 0 0 | 75 1 1 0 | 0.29→1.81 | 2.8→2.8 |
| always nose | 12 0 0 0 | 68 16 16 14 | 0.57→1.99 | 3.6→3.6 |
| always left chest | 8 0 0 0 | 95 0 0 4 | 0.47→1.67 | 4.8→4.7 |
| always left side | 5 0 0 0 | 6 0 0 0 | 0.44→0.62 | 5.7→5.8 |
| always liver | 0 0 0 0 | 52 1 1 0 | 0.32→1.58 | 4.3→4.3 |
| always tail | 1 0 0 0 | 95 34 14 9 | 0.13→2.21 | 5.3→5.2 |
| back to where it killed | 18 5 0 0 | 71 22 18 24 | 0.63→2.06 | 4.2→3.6 |
| reads the tray | 1 0 16 15 | 100 95 81 68 | 1.16→2.78 | 8.3→5.2 |
| smallest deadly | 100 100 100 72 | 100 96 84 12 | 2.93→2.40 | 6.2→7.0 |

## Kills by zone, pooled over policies

v6: 2,641 kills / 15,918 bites (16.6% of bites kill). New: 6,137 kills / 14,865 bites (41.3%).

| zone | v6 share of kills | v6 kill rate/bite | new share of kills | new kill rate/bite |
|---|---|---|---|---|
| front left | 362/2,641 = 13.7% | 362/2,771 = 13% | 951/6,137 = 15.5% | 951/2,912 = 33% |
| nose | 453/2,641 = 17.2% | 453/1,606 = 28% | 910/6,137 = 14.8% | 910/1,523 = 60% |
| middle | 210/2,641 = 8.0% | 210/1,101 = 19% | 821/6,137 = 13.4% | 821/1,169 = 70% |
| back right | 142/2,641 = 5.4% | 142/2,170 = 7% | 795/6,137 = 13.0% | 795/2,145 = 37% |
| right side | 696/2,641 = 26.4% | 696/1,653 = 42% | 759/6,137 = 12.4% | 759/1,473 = 52% |
| front right | 203/2,641 = 7.7% | 203/1,268 = 16% | 730/6,137 = 11.9% | 730/1,158 = 63% |
| back left | 285/2,641 = 10.8% | 285/2,340 = 12% | 574/6,137 = 9.4% | 574/1,908 = 30% |
| tail | 58/2,641 = 2.2% | 58/1,182 = 5% | 325/6,137 = 5.3% | 325/1,178 = 28% |
| left side | 232/2,641 = 8.8% | 232/1,827 = 13% | 272/6,137 = 4.4% | 272/1,399 = 19% |

v6 deaths concentrate on the right side (26.4% of kills; 42% kill rate/bite vs 5% at the
tail) — the starter book/bag covers it worst. New-rules kill rates still vary by zone
(19% left side to 70% middle), but no zone dominates the kill count. Largest policy share
of kills: v6 smallest-deadly 938/2,641 = 35.5% (just over the aim); new reads-the-tray
889/6,137 = 14.5%. v6 kills by operation state: operation already spent 2,474/2,641 =
93.7%, operation failed 167/2,641 = 6.3% — under the zone assumption the v6 operation
almost always cures; it is the one-per-night limit that kills.

## Kills by cause/organ, new rules, pooled (6,137 kills)

cold 1,219 (19.9%), left lung 823 (13.4%), nerve knot 820 (13.4%), artery 816 (13.3%),
liver 656 (10.7%), heart 585 (9.5%), right lung 478 (7.8%), skin 459 (7.5%),
gut 197 (3.2%), right vein 74 (1.2%), left vein 10 (0.2%).

`cold` (cold/acid ooze, per `body.tick`) is the single largest cause but under 20%.
Left/right asymmetry is marked: left lung 13.4% vs right lung 7.8%; left vein 0.2% vs
right vein 1.2% (the liver sits right, the left chest is the strong night-1 target).

Per-policy top cause / top zone (new): anywhere cold 153/664=23% / middle 26%;
always middle cold 300/578=52% / middle 33%; always nose nerve knot 311/636=49% / nose 69%;
always left chest left lung 168/534=31% / front left 39%; always left side left lung
55/197=28% / front left 59%; always liver liver 156/506=31% / middle 44%;
always tail artery 402/707=57% / back left 43%; back-to-where-it-killed cold 156/658=24% /
middle 31%; reads-the-tray cold 155/889=17% / front left 26%;
smallest-deadly skin 327/768=43% / right side 41%.

## Emergencies: protocol vs random order vs nobody (new, paired)

13,077 emergencies. Protocol saved 6,940 (53.1%), random order 5,858 (44.8%), nobody 0 (0%,
by construction of "emergency"). Paired: both saved 5,632 (43.1%), protocol only 1,308
(10.0%), random only 226 (1.7%), neither 5,911 (45.2%). Protocol save by night:
n1 1,101/3,249=34%, n2 1,843/3,370=55%, n3 1,837/3,236=57%, n4 2,159/3,222=67%.

## Sensitivity to the graft/cure assumption (30 careers/policy)

| assumption | new max zone | new top cause | protocol / random save | reads-tray mean win% | smallest-deadly win% n1–4 |
|---|---|---|---|---|---|
| zone 0.81/0.95 (primary, n=80) | front left 15.5% | cold 19.9% | 53.1% / 44.8% of 13,077 | 86% | 100/96/84/12 |
| constant 0.8 | front left 395/2,335=16.9% | cold 472/2,335=20.2% | 52.2% / 43.3% of 4,884 | 86% | 100/90/80/27 |
| constant 0.5 | front left 426/2,423=17.6% | cold 474/2,423=19.6% | 49.7% / 40.3% of 4,817 | 89% | 100/97/97/70 |

Even at graft/cure = 0.5 the pooled aim holds and protocol still beats random by ~9 points;
the main effect of a worse graft is more skin deaths (7.5% → 11.0% of kills) and a stronger
smallest-deadly policy. In v6, lowering the cure assumption mainly converts "operation
already spent" deaths into "operation failed" (6.3% → 17.0% → 35.3% of kills).

## Tuning variants tested in-process only (body.json untouched; 30 careers/policy, new, zone assumption)

Variant denominators differ from the primary n=80 run, so comparisons are indicative
(win% SE up to ~9 points at n=30).

- **graft1: +1 graft in every night's tray.** Skin deaths 67/2,191 = 3.1% of kills (vs
  7.5% primary); smallest-deadly win% 100/53/27/13 (vs 100/96/84/12 primary) — the only
  variant that breaks smallest-deadly on nights 2–3. Protocol save 2,668/4,859 = 54.9%.
  Reads-the-tray still 100/93/73/60.
- **extras3: `extras` 2→3 (one number).** Protocol save 2,703/4,897 = 55.2%, but
  smallest-deadly still 100/100/83/7 and reads-the-tray 100/97/57/70.
- **carry65: `carry` 0.5→0.65 (Pip recovers more between bites).** Best protocol save,
  2,682/4,758 = 56.4%; cold share 386/2,076 = 18.6%; always-tail collapses to 97/3/0/0;
  but smallest-deadly still 100/100/77/7.

**Smallest suggested tuning change, if wanted (not applied):** +1 graft per
tray (`graft` in each `trays` entry) if smallest-deadly/skin is the concern — it is the
only tested change that moves that policy. If overall protocol save is the concern,
`carry` 0.5→0.65 is a single number and buys the most save%. Neither fixes reads-the-tray
(60–70% night-4 wins in all variants); that policy exploits spent supplies, so countering
it needs supply depth or a doctor that rations, not a one-number tweak tested here.
No tuning is needed for the pooled ~35% aim itself.

## Not checked

Real model doctor (protocol only), overnight page learning in either ruleset, human
players, big-bite timing other than 3rd bite, operation rationing in v6, graft chances
measured from real rehearsals (em12.npz missing — assumption above), web/server parity.
