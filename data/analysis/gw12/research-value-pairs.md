# GW12 research: value pairs and the free-move bar at the cap

Verifier's check of the two backlog rows appended on 2026-11-27 (ORCH, TOOL
and WORKFLOW). Every figure comes from `fpl objective` or from the same
`fpl/objective.py` functions called on the GW12 views; scratch scripts live
in /tmp/fpl-verify/, not in the repo.

Inputs, as the GW12 optimizer ran them (data/decisions/gw12/squad-proposal.md:51):
squad = data/decisions/gw11/final.md STATE, bank 0.5, 3 free transfers,
`--sell 411:15.6,379:9.2,4:8.0,427:7.8,68:6.4,453:6.0,115:5.5,542:5.7,249:5.6,60:5.6,112:5.0,127:5.0,385:5.0,332:4.5,496:4.5`.
Baseline blend 344.452, prior-only 334.208 (same as the proposal).

## Claim 1 — the greedy reference never finds a money-freeing pair

Verdict: **partly true.** The mechanism is real, but on GW12 no such pair
exists, and the bigger gap is the rule itself, not the search.

### What the code does

- The greedy reference is one swap at a time: `_greedy` loops
  (fpl/objective.py:448-468), each step calling `legal_singles` on the
  current squad and bank (fpl/objective.py:455) and stopping at the first
  step whose best candidate fails its gate.
- `legal_singles` drops any incoming player dearer than bank + that one
  sale (`row.price > budget`, fpl/objective.py:356). An upgrade that needs
  money from a second sale is never even scored.
- So a pair is found only when its money-freeing move passes the gate on its
  own first. That part of the claim is correct.
- Nothing else searches pairs. The optimizer spec's swap pass pastes the
  single-move table (agents/squad-optimizer.md:53-56); its budget-skeleton
  step (agents/squad-optimizer.md:46-48) asks the agent to think about
  splits but does not require scoring pairs. `--moves` only grades a plan
  the agent already wrote.
- **The claim misses this:** even a pair the agent found by hand fails
  today's rule. The gate applies to each move's marginal, not to the
  plan's total (`evaluate_plan`, fpl/objective.py:537-543;
  agents/squad-optimizer.md:62-73, "A move's gain is its marginal";
  docs/ep-model.md:468-473). A money-freeing move nearly always has a small
  or negative marginal, so the pair fails on that move whatever the pair
  adds up to. The row's proposed fix ("gated on its combined gain") is
  therefore a change to the transfer rule, not just a new search.

### Test on GW12

Exhaustive pair search: every pair of same-position swaps from the whole
pool (1,904 unconstrained singles), filtered to affordable, club-legal,
2/5/5/3 pairs, each scored with `objective()` on both readings
(/tmp/fpl-verify/pairs_full.py).

- Legal pairs scored: **1,505,342**.
- Best combined blend gain: **+1.499** (prior-only −2.461), well short of
  +2.0.
- Pairs with combined blend ≥ +0.5 and combined prior-only ≥ 0: **none**.
- Pairs whose two marginals both pass the free gate: **none**.

The pattern the claim describes does appear: Barnes → Gibbs-White is worth
+2.888 / +0.907 on its own but needs £1.3m more (`objective --moves 453:480`
refuses: "cannot afford — bank after −1.3"). Every way of funding it costs
more than the upgrade leaves over.

Graded with the CLI (`objective --gw 12 --sell … --bank 0.5 --free-transfers 3 --moves …`):

| Plan | Plan gain blend / prior | Each move's marginal blend / prior | Verdict |
|---|---|---|---|
| Barnes → Groß, De Cuyper → Silva (best pair) | +1.499 / −2.461 | +1.271 / −1.620; +0.487 / −0.440 | FAIL, both moves |
| Barnes → Gibbs-White, De Cuyper → Soler (cheapest funding of the upgrade) | +1.094 / −0.757 | +3.393 / +1.056; −1.794 / −1.664 | FAIL, Soler move |
| Barnes → Gibbs-White, Gabriel → Silva, Gomez → Groß (best triple found) | +2.129 / −3.073 | +2.726 / +1.056; −1.752 / −3.779; +0.993 / −0.201 | FAIL, two moves |
| Barnes → Gibbs-White, De Cuyper → Elvedi, Kinsky → Forster (best prior-near-zero triple) | +1.511 / −0.253 | +2.385 / +0.907; −1.251 / −0.986; −0.126 / −0.174 | FAIL, two moves |

Triples were searched around every upgrade worth ≥ +1.0 unconstrained
(/tmp/fpl-verify/triples.py, triples_wide.py); that search is not
exhaustive. The largest blocked upgrade, Barnes → B.Fernandes (+5.561 /
+4.634), needs £5.1m more, and no affordable pair or triple funding it
reached even +1.0.

So on GW12 the greedy reference missed nothing: no pair or triple clears
+2.0 on blend while keeping prior-only ≥ 0, even when judged on its total.

### What it means for the TOOL row

**Reword, keep open.** The search gap is real but has no GW12 example, and
the row as written hides the rule change.

- Drop "although the pair together may clear it" as GW12 evidence: on GW12
  no pair clears, best +1.499 / −2.461 over 1,505,342 legal pairs.
- Say plainly that a pair can only pass if the transfer rule changes from
  per-move marginals (fpl/objective.py:537-543,
  agents/squad-optimizer.md:70) to a combined gain for linked moves. That is
  a WORKFLOW decision, and it needs a rule for how much of the 2.0 bar a
  two-move plan must clear (2 × 2.0 is the consistent reading, since it
  spends two free transfers).
- The search itself is cheap: the exhaustive pair search ran in 43 s, so
  printing the best pairs next to the greedy reference is affordable.

## Claim 2 — the 2.0 bar applies even when the transfer would be lost at the cap

Verdict: **true as a rule statement; the urgency is overstated.** No free
transfer has been lost all season. None can be lost at GW13, and GW12 has
nothing a lower bar would admit.

### Rule text

- The free gate takes no account of how many transfers are banked:
  `_passes` is blend ≥ 2.0 and prior-only ≥ 0 (fpl/objective.py:47,
  389-392); agents/squad-optimizer.md:62-70; docs/ep-model.md:470.
- Free transfers next GW = min(5, free − used + 1) (fpl/objective.py:480-483,
  docs/ep-model.md:481). No clause in the spec, the docs or the code treats
  a transfer that the cap would otherwise waste differently.

### Free transfers this season

From each final.md STATE `free_transfers_banked` (free transfers available at
the next deadline) and data/raw/gw12/entry-history-8455344.json
(`event_transfers`, all cost 0):

| GW | FT available | Used | Banked for next GW (STATE) | Note |
|---|---|---|---|---|
| 1 | — | 0 | 1 | initial squad |
| 2 | 1 | 1 | 1 | |
| 3 | 1 | 1 | 1 | |
| 4 | 1 | 0 | 2 | |
| 5 | 2 | 0 | 3 | |
| 6 | 3 | 3 | 1 | |
| 7 | 1 | 1 | 1 | |
| 8 | 1 | wildcard (8 moves) | 2 | entry-history counts 0 |
| 9 | 1 live (my-team) | 0 | 2 | GW8 STATE said 2; live read said 1 |
| 10 | 2 live | 0 | 3 | |
| 11 | 3 live | 1 | 3 | |
| 12 | 3 live | 0 (Bench Boost) | 4 | |

- Highest count held: 3 (GW6, GW11, GW12). **Free transfers lost at the cap
  so far: 0.**
- GW13 starts with 4. Banking at GW13 gives 5 at GW14 — nothing is lost at
  GW13 whatever is done.
- The first possible loss is at GW14: only if GW13 makes 0 moves and GW14
  also makes 0, one free transfer is lost going into GW15. At most one
  move per gameweek is free of transfer cost at the cap (5 − 1 + 1 = 5;
  a second move drops the next count to 4).
- The row's "(GW13 starts with 4 banked)" reads as if GW13 is the
  gameweek at risk. It is not; GW14 is, and only if GW13 banks.

### Singles a lower bar would admit at GW12

From the full single-move table (`objective --gw 12 … --top 2000`, 1,729
legal singles):

| Move | Blend | Prior-only | Admitted by a 1.0 bar? |
|---|---|---|---|
| Barnes → Groß | +1.012 | −2.021 | no — prior-only flips sign |

That is the only single in the +1.0 to +2.0 band. The best single that keeps
prior-only ≥ 0 is Barnes → McAtee, −0.366 / +0.701 — a blend loss. A lower
bar would have admitted **nothing** at GW12.

For context only (not at the cap): earlier proposals did list band moves
with prior-only ≥ 0 — GW7 Tarkowski → Hill +1.744 / +1.458 and Shaw →
Justin +1.219 / +0.968; GW8 Schade → Stach +1.764 / +0.894 and others (a
wildcard week); GW11 Calafiori → Vuskovic +1.379 / +0.300 and Calafiori →
Muharemović +1.172 / +0.281. So the band is not empty every week.

### Is the real cost "near zero"?

At the cap the transfer itself costs nothing, but the 2.0 bar also covers
EP error: a +1.5 predicted gain is a forecast, not a gain. Whether the
lower bar pays depends on how predicted gains of this size have turned
out, which the calibration ledgers (data/retro/gw*-calibration.json) can
answer. The row's evidence gate (form/recency re-run plus this study) is the
right brake; this study adds nothing in favour of lowering the bar.

### What it means for the WORKFLOW row

**Keep, reword.**

- Replace "(GW13 starts with 4 banked)" with "a free transfer is first at
  risk at GW14, and only if GW13 banks (GW13 starts with 4; none lost all
  season)".
- Limit the lower bar to the one move per gameweek that would otherwise be
  wasted (free = 5 and no other move made), and keep the prior-only ≥ 0
  condition — at GW12 that condition, not the 2.0 bar, is what blocked the
  only band move.
- Add as evidence the realised-versus-predicted gain of past moves in the
  +1.0 to +2.0 band from the calibration ledgers, since that decides whether
  "near zero" holds.

## Commands run

```
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --top 60
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --top 2000
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --moves 453:124,115:566
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --moves 453:480,115:66
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --moves 453:480,4:566,127:124
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --moves 453:480,115:598,496:58
uv run python -m fpl objective --gw 12 --sell <list> --bank 0.5 --free-transfers 3 --moves 453:480
uv run python /tmp/fpl-verify/pairs_full.py     # exhaustive pairs, 43 s
uv run python /tmp/fpl-verify/triples.py        # triples around upgrades ≥ +1.0
uv run python /tmp/fpl-verify/triples_wide.py   # triples around upgrades ≥ +2.5, wider funding
```
