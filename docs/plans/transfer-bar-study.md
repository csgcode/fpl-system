# Transfer-bar study: should the free-move bar come down?

Written 2026-11-30. Research only: nothing in `fpl/`, the agent specs or any
decision file was changed. Evidence is realised FPL points and underlying
match data (minutes, xG, xA, DefCon, club xG); no price, ownership or
transfer figures were used.

## Question

Today `fpl objective` lets a free move through when its 6-gameweek blend
marginal is at least 2.0 EP and its prior-only marginal is at least 0
(`FREE_GATE`, fpl/objective.py). Three proposals were tested against the
points the moves actually scored:

- **X** — cut the bar for every free move to 2.0 − X.
- **Y** — a lower bar still for a move that sells a player who is out of form
  on underlying numbers, or who plays for a club that is doing badly.
- **Cap** — a lower bar for the one free transfer that would otherwise be lost
  at the 5-transfer cap (docs/backlog.md rows 202 and 204).

## Verdict

| Item | Recommended | Conservative | Why |
|---|---|---|---|
| X | **0.5** (bar 1.5) | 0.25 (bar 1.75) | The 1.5–2.0 band scored clearly above zero in every cut of the data; the 1.0–1.5 band did not. |
| Y | **none** (no separate bar) | none | None of the three out-of-form flags tried picks out players who then score below their EP. |
| Out-of-form definition | none adopted | — | The club flag (D2 below) is the only one worth testing again, at about GW19. |
| Cap rule | the one move that would otherwise be lost passes with **blend ≥ 0.5, prior-only ≥ 0** | blend ≥ 1.0, prior-only ≥ 0 | Never happened this season, so not tested directly. Moves below 0.5 scored about nothing; moves with a negative blend lost points. |
| Prior-only ≥ 0 condition | keep | keep | Not in scope. One side finding is below; it needs its own study. |

How sure is this? Not very. A single move's realised gain over six rounds
varies by about ±10 points, while the gains being compared differ by about
1 point. Only 9 decision gameweeks could be scored. The study can show
direction, not a precise value. The most useful firm finding is negative:
**the model does not overstate move gains**. Realised gains were at least as
large as predicted, so the 2.0 bar is not needed as a cushion against an
optimistic model. What sets the bar is the value of keeping a free transfer
banked, and that turned out small.

## Method

### 1. What the optimizer saw at each decision gameweek

Script: `docs/plans/transfer-bar-study/build_moves.py`.

- **Squad, bank, free transfers**: STATE block of
  data/decisions/gw{N−1}/final.md. Where the GW N squad-proposal states the
  `--sell … --bank … --free-transfers …` it passed to `objective` (GW8–12),
  those values are used. Elsewhere (GW3–7) the market is built from the STATE
  `team_value` exactly as `objective` does without `--sell` (players sell at
  `now_cost`, bank cut to fit). That leaves a slightly negative bank at GW5
  (−0.4) and GW7 (−0.2). It changes which moves are affordable, not their
  marginals.
- **Blend predictions**: players-*.json as published. For GW8–12 the
  predictions.lock.json holds only GW-N EP, not the six-round `ep_gw`, so the
  lock's sha256 was used to pick the matching committed file. In every case it
  was the file in the commit that first added data/decisions/gw{N}/final.md.
  GW3–7 have no lock and use that commit directly.
- **Prior-only predictions**: inputs-*.json and fixtures.json from the same
  commit, rebuilt by today's code at prior weight 1.0 with
  `fpl.objective.prior_documents`, which is what `objective` does.
- **Moves**: `fpl.objective.legal_singles`: every affordable, club-legal single
  swap, with its blend and prior-only marginal.
- **Unscored squad players**: early players files did not cover every squad
  player (cheap bench players at GW3). Such a player counts as 0 EP in both
  views. He can be sold but not bought.
- **Check**: GW12 reproduces data/analysis/gw12/research-value-pairs.md
  exactly: 1,729 singles, baseline 344.452 / 334.208, Barnes → Groß
  +1.012 / −2.021. GW7 Tarkowski → Hill gives +1.744 / +1.454 against the
  proposal's +1.744 / +1.458. The 0.004 difference comes from code changes
  since GW7.

Gameweeks used:

| GW | Used? | Note |
|---|---|---|
| 2 | no | EP was worked out by hand. There are no inputs files, so there is no prior-only view. |
| 3–6 | yes, full horizon | Six realised rounds each (N..N+5 ≤ 11). |
| 7–11 | yes, cut-off horizon | 5, 4, 3, 2 and 1 realised rounds. Round 11 is the last data-checked round. |
| 8 | yes, as a what-if | This was the wildcard week. Single moves are scored from the squad before the wildcard (GW7 STATE), meaning "one free move instead of the wildcard". Results without GW8 are shown too. |
| 12 | moves table only | No realised round yet. Used for the Mbeumo check. |

Moves scored: 13,252 legal singles across GW3–11.

### 2. Realised value of a move

Script: `docs/plans/transfer-bar-study/realise.py`.

- Horizon: rounds N to min(N+5, 11). Both the squad before and the squad after
  are held unchanged over the horizon, as the objective assumes.
- Every round, the XI, captain, vice-captain and bench order come from the
  **decision-time blend `ep_gw`** (`fpl.objective.best_lineup`), never from
  hindsight. They are then scored with actual `total_points` from the
  event-live snapshots.
- Main scoring follows FPL rules. A starter with 0 minutes is replaced by the
  first bench player, in the predicted bench order, who played and keeps the
  formation legal. A captain with 0 minutes passes the armband to the vice
  (the XI's second-highest EP).
- Sensitivity check: the objective's own rules (bench scores nothing, no vice).
- Realised gain = realised points after − realised points before.
- Results are given **per round** so that cut-off horizons can be compared
  with full ones. Multiply by 6 to read them on the scale of the bar.

### 3. Buckets and confidence intervals

Script: `docs/plans/transfer-bar-study/analyze.py`.

- Buckets by 6-gameweek blend marginal. Main tables keep prior-only ≥ 0; one
  table shows prior-only < 0.
- The mean is pooled over moves. The 90% interval comes from a bootstrap that
  resamples whole gameweeks (4,000 draws, fixed seed), because moves in one
  gameweek share the sold player and the same matches.
- Caution: with only 3–9 gameweeks in a bucket, a percentile bootstrap gives
  intervals that are too narrow. Read them as a rough guide.

### 4. Out-of-form flags

Window: the last 4 completed rounds before the GW N deadline (2 at GW3, 3 at
GW4). Thresholds were fixed before looking at outcomes and were not tuned.
**Three definitions were tried, no more:**

| Code | Definition |
|---|---|
| D1 player rate | At least 180 minutes in the window, and: for a MID or FWD, (xG+xA) per 90 below 0.6 × his model rate (xg90 + xa90 in the GW N players file); for a DEF, DefCon per 90 below 0.6 × his model dc90. A GKP is never flagged. |
| D2 club | The club's xG for minus xG against, per match over the window, is −0.5 or worse. xG is summed from the event-live player rows and opponents come from the fixtures. |
| D3 | D1 or D2. |

Each flag was tested two ways:

- **Player-level**: every player with p_start ≥ 0.5. Does a flagged player
  score below his EP over the next rounds by more than an unflagged one?
- **Move-level**: do moves that sell a flagged player realise more than
  predicted, compared with moves that sell an unflagged player?

### 5. Greedy plan at a lower bar

`fpl.objective.greedy_reference` was run with `FREE_GATE` set to 1.5, 1.0, 0.5
and 0. Settings: hits switched off, each gameweek's real free transfers, and
no p4 or ret5 tie-break (the rebuilt rows do not carry those columns). Each
plan's realised gain was then compared with the plan at 2.0.

## Results

### Buckets: all decision GWs 3–11, prior-only ≥ 0, FPL rules with auto-subs

| Blend marginal (EP6) | Moves | GWs | Predicted / round | Realised / round | 90% CI | Share of draws > 0 |
|---|---|---|---|---|---|---|
| < 0 | 65 | 9 | −0.27 | −0.72 | [−1.50, +0.12] | 8% |
| [0, 0.5) | 479 | 8 | +0.00 | −0.02 | [−0.06, +0.02] | 20% |
| [0.5, 1.0) | 37 | 6 | +0.11 | +0.60 | [+0.19, +1.01] | 99% |
| [1.0, 1.5) | 21 | 5 | +0.19 | −0.08 | [−0.56, +0.21] | 35% |
| [1.5, 2.0) | 10 | 4 | +0.30 | +1.54 | [+0.63, +3.68] | 100% |
| ≥ 2.0 | 21 | 3 | +0.57 | +0.87 | [+0.43, +2.28] | 100% |
| prior-only < 0, blend [1.0, 1.5) | 18 | 6 | +0.18 | +0.64 | [−0.15, +1.66] | 92% |
| prior-only < 0, blend [1.5, 2.0) | 7 | 5 | +0.24 | +1.00 | [+0.23, +2.00] | 97% |
| prior-only < 0, blend ≥ 2.0 | 10 | 5 | +0.50 | +2.25 | [+1.12, +3.83] | 100% |

Pooled bands (prior-only ≥ 0):

| Band | Moves | GWs | Predicted / round | Realised / round | 90% CI | Realised ÷ predicted |
|---|---|---|---|---|---|---|
| [0.5, 2.0) | 68 | 7 | +0.16 | +0.53 | [+0.20, +1.01] | 3.2 |
| [1.0, 2.0) | 31 | 6 | +0.22 | +0.44 | [+0.06, +1.24] | 2.0 |
| ≥ 2.0 | 21 | 3 | +0.57 | +0.87 | [+0.43, +2.28] | 1.5 |

### Same buckets, other cuts (realised / round, 90% CI)

| Blend marginal | Full horizon GWs 3–6 | Cut-off horizon GWs 7–11 | Without GW8 | No auto-subs (objective rules) |
|---|---|---|---|---|
| < 0 | −0.33 [−0.85, +0.56] (n 28) | −1.02 [−2.07, +0.46] (n 37) | −0.24 [−0.86, +0.32] | −0.65 [−1.44, +0.23] |
| [0, 0.5) | −0.01 [−0.05, +0.03] (n 375) | −0.05 [−0.20, +0.03] (n 104) | −0.01 [−0.06, +0.03] | −0.03 [−0.08, −0.01] |
| [0.5, 1.0) | +0.28 [−0.39, +0.50] (n 27) | +1.44 [+1.15, +1.72] (n 10) | +0.51 [+0.03, +0.99] | +0.71 [+0.30, +1.27] |
| [1.0, 1.5) | −0.28 [−1.07, +0.03] (n 13) | +0.25 [+0.17, +0.50] (n 8) | −0.18 [−0.92, +0.30] | −0.25 [−0.42, −0.06] |
| [1.5, 2.0) | +1.36 [+1.13, +1.92] (n 7) | +1.98 [−0.62, +7.20] (n 3) | +2.09 [+1.26, +4.56] | +1.18 [+0.02, +3.47] |
| ≥ 2.0 | +0.60 [+0.19, +1.47] (n 19) | +3.50 (n 2, one GW) | +0.87 [+0.43, +2.28] | +0.71 [+0.33, +1.95] |

Cut-off horizons, per round after the decision (mean realised gain per move;
predicted in brackets; prior-only ≥ 0, GWs 7–11):

| Blend marginal | Round N | N+1 | N+2 | N+3 | N+4 |
|---|---|---|---|---|---|
| [0, 0.5) | −0.22 (+0.01), n 104 | −0.23 (−0.00), n 104 | +0.05 (−0.02), n 102 | +0.15 (−0.01), n 101 | +0.41 (+0.00), n 17 |
| [0.5, 1.0) | +0.40 (+0.21), n 10 | +1.00 (+0.21), n 10 | +0.80 (+0.04), n 10 | +2.00 (−0.16), n 10 | +4.80 (+0.34), n 5 |
| [1.0, 1.5) | +0.62 (+0.36), n 8 | −0.50 (+0.14), n 6 | −0.33 (+0.29), n 6 | +0.83 (−0.01), n 6 | — |
| [1.5, 2.0) | +0.00 (+0.71), n 3 | +2.33 (+0.15), n 3 | +1.33 (+0.29), n 3 | +0.67 (−0.02), n 3 | +18.00 (+0.73), n 1 |
| ≥ 2.0 | +3.50 (+0.23), n 2 | — | — | — | — |

### Is the model optimistic about move gains?

Least-squares slope of realised gain on predicted gain over the same rounds,
through the origin. A slope of 1 means the predictions are fair; below 1
means they are optimistic.

| Moves | n | GWs | Slope | 90% CI |
|---|---|---|---|---|
| All legal singles | 13,252 | 9 | 1.65 | [1.37, 2.02] |
| Blend ≥ 0, prior-only ≥ 0 | 568 | 9 | 1.34 | [0.55, 4.03] |
| Blend ≥ 0.5, prior-only ≥ 0 | 89 | 7 | 1.36 | [0.59, 4.31] |
| Best single per sold player per GW, blend ≥ 0 | 58 | 9 | 2.84 | [2.00, 4.97] |

No subset gives a slope below 1. In particular, picking the best of many
moves does not inflate the predictions: the best single per sold player has
the steepest slope. Predicted gains have, if anything, been too small.

### Greedy plan at a lower bar

| GW | Free | Bar 2.0 | Also admitted at 1.5 | Also admitted at 1.0 | Also admitted at 0.5 |
|---|---|---|---|---|---|
| 3 | 1 | Shaw → De Cuyper +4.02 | — | — | — |
| 4 | 1 | none | — | Thiago → João Pedro +1.27 (realised +0.17 / round) | same |
| 5 | 2 | none | — | — | Ndiaye → Xhaka +0.54, then Scott → E.Le Fée +2.06 (+2.00 / round) |
| 6 | 3 | three moves (Le Fée, Groß, Schade) | — | — | — |
| 7 | 1 | none | Tarkowski → Hill +1.74 (+7.20 / round, +36 in total) | same | same |
| 8 | 1 | none | Schade → Stach +1.76 (−0.75 / round) | same | same |
| 9 | 1 | none | — | — | — |
| 10 | 2 | none | — | — | — |
| 11 | 3 | Calafiori → De Cuyper +2.37 | — | — | — |

Extra realised gain per round over the 2.0 plan, averaged over GWs 3–11:

| Bar | GWs where the plan changes | Extra predicted | Extra realised [90% CI] | Without GW7 |
|---|---|---|---|---|
| 1.5 | 2 (7, 8) | +0.06 | +0.72 [−0.17, +2.32] | −0.09 |
| 1.0 | 3 (4, 7, 8) | +0.08 | +0.74 [−0.17, +2.32] | −0.07 |
| 0.5 | 4 (4, 5, 7, 8) | +0.13 | +0.96 [−0.08, +2.40] | +0.18 |

Lowering the bar would have changed the plan in only 2 to 4 gameweeks. The
gain rests on one move, Tarkowski → Hill at GW7 (Hill was bought one week
later, in the wildcard). At the level of what the optimizer would actually
have done, this test **cannot decide** the question. The bucket and slope
results carry the decision.

### Value of keeping a free transfer banked

The cost of a free move is the transfer it uses up. That transfer is worth
something only if a later week has more good moves than free transfers.

- The greedy plan at 2.0 was rerun with one more free transfer in every
  gameweek. The extra transfer added realised +0.04 per round (90% CI
  [+0.00, +0.11]) and predicted +0.05. It changed the plan only at GW3.
- This season free transfers were never the limit. The team banked up to 3
  three times (GW6, GW11, GW12) and holds 4 going into GW13. No week had more
  moves passing the bar than free transfers, except GW3 by one move.
- At bar 1.5 the extra moves never competed for a transfer either: at most
  one extra move in any week.

**Estimate**: a banked free transfer is worth about **0.25–0.5 EP6** when the
team holds 1 or 2, and close to 0 when it holds 3 or more. At the cap it is
worth exactly 0. This sits well below the realised value of a move at bar 1.5
(about +1.5 to +2.5 EP6, given a slope of at least 1). It is not small enough
to support going below 1.0 on the bucket evidence.

### Out-of-form flags

Player level (every player with p_start ≥ 0.5; residual = actual − EP per
round; a negative difference means flagged players fell further below their
EP):

| Definition | Flagged player-GWs | Flagged residual | Unflagged residual | Difference [90% CI] | Draws < 0 |
|---|---|---|---|---|---|
| D1 player rate | 201 | −0.077 | −0.118 | +0.041 [−0.179, +0.276] | 40% |
| D2 club xGD | 459 | −0.206 | −0.085 | −0.121 [−0.364, +0.097] | 82% |
| D3 D1 or D2 | 597 | −0.174 | −0.087 | −0.087 [−0.265, +0.087] | 80% |

Squad players only: D1 flagged 3 player-GWs (+0.65 against +0.13 unflagged);
D2 flagged 23 (−0.53 against +0.28).

Move level (blend ≥ 0, prior-only ≥ 0; realised minus predicted per round):

| Definition | Moves selling a flagged player | GWs | Flagged | Unflagged | Difference [90% CI] |
|---|---|---|---|---|---|
| D1 | 6 | 1 | +0.54 | +0.03 | +0.51 (one GW, no interval) |
| D2 | 70 | 4 | −0.13 | +0.06 | −0.20 [−0.36, +0.54] |
| D3 | 76 | 5 | −0.08 | +0.05 | −0.14 [−0.33, +0.63] |

Buckets for moves that sell a flagged player (realised per round; few moves,
mostly one or two GWs):

| Blend marginal | D1 flagged | D2 flagged | D3 flagged |
|---|---|---|---|
| [0.5, 1.0) | +0.17 (n 1) | −0.38 (n 8, 2 GWs) | −0.31 (n 9, 3 GWs) |
| [1.0, 1.5) | — | −1.50 (n 2, 1 GW) | −1.50 (n 2, 1 GW) |
| [1.5, 2.0) | +2.33 (n 1) | +0.33 (n 3, 1 GW) | +0.83 (n 4, 2 GWs) |
| ≥ 2.0 | +0.83 (n 3, 1 GW) | +0.08 (n 2, 1 GW) | +0.53 (n 5, 2 GWs) |

What this shows:

- **D1 (player's own xGI or DefCon rate) does not separate.** Flagged players
  did slightly *better* against their EP than unflagged ones. This matches the
  GW11 form gates in data/analysis/gw12/research-form-gates.md: a player's
  recent under-performance carries at most about 12% into the next round, and
  probably 3–4%.
- **D2 (club xGD) leans the right way among players but not among moves.**
  Players at clubs with xGD ≤ −0.5 per match fell 0.12 per round further below
  their EP (82% of draws), but the interval includes 0. Moves that sold such
  players did *worse* than predicted. In the bands that matter (0.5 to 2.0),
  selling a D2-flagged player realised less than selling an unflagged one.
- **Nothing supports a lower bar Y for these sales.** A Y would admit worse
  moves, not better ones. **Recommendation: no separate Y.** Run D2 again at
  about GW19, when twice the data exists, without changing its threshold.

### Mbeumo (id 427)

Flags at each decision GW (window = last 4 completed rounds; model rate =
xg90 + xa90 in that GW's players file):

| GW | Minutes | xGI/90 in window | Model xGI/90 | Ratio | D1 (< 0.6) | Club xGD / match | D2 (≤ −0.5) |
|---|---|---|---|---|---|---|---|
| 7 | 360 | 0.378 | 0.617 | 0.61 | no | −0.32 | no |
| 8 | 360 | 0.520 | 0.620 | 0.84 | no | −0.35 | no |
| 9 | 360 | 0.453 | 0.597 | 0.76 | no | −0.57 | yes |
| 10 | 360 | 0.410 | 0.582 | 0.70 | no | −1.01 | yes |
| 11 | 352 | 0.437 | 0.574 | 0.76 | no | −0.65 | yes |
| 12 | 283 | 0.337 | 0.566 | 0.595 | yes (just) | −1.45 | yes |
| 13 (rounds 9–11 only) | 193 | 0.354 | 0.566 (GW12 rate) | 0.63 | no | −1.61 | yes |

GW13 cannot be judged fully: round 12 is not data-checked yet, so the window
holds 3 rounds, and the GW13 model rate does not exist yet (GW12's is used).

His actual points against the model: rounds 8–11 he scored **6 against
19.7 predicted** (points 2, 1, 2, 1 in rounds 8–11). Wirtz scored 35 against
15.5 over the same rounds.

Mbeumo sales, as scored by the decision-time model:

| GW | Mbeumo → Wirtz, blend / prior-only | Predicted over realised rounds | Realised | Best Mbeumo sale by blend |
|---|---|---|---|---|
| 7 | −6.12 / −1.86 | −4.76 (5 rounds) | +26 | → Sávio −3.13 / +0.54, realised −6 |
| 8 | −7.07 / −1.68 | −4.07 (4) | +29 | → Gibbs-White −5.33, realised +5 |
| 9 | −7.36 / −3.56 | −2.91 (3) | +11 | → Gibbs-White −4.37, realised +6 |
| 10 | −6.52 / −2.91 | −1.36 (2) | +15 | → Gibbs-White −4.33, realised +5 |
| 11 | −4.79 / −1.38 | −0.07 (1) | +13 | → Gibbs-White −2.61, realised +1 |
| 12 | −2.24 / −0.56 | — | not yet scored | → Gibbs-White +0.13 / −0.86 |

At every GW from 3 to 11, **every** Mbeumo sale had a negative blend
marginal. At GW12 the best, Mbeumo → Gibbs-White, was +0.13 on blend but
−0.86 on prior-only. No bar in the range discussed (2.0 down to 0, with
prior-only ≥ 0) would have let any Mbeumo sale through, with or without a Y.
Mbeumo → Wirtz needed the model to be wrong by 2 to 7 EP6. That is a problem
in his EP: at GW11 he still had a 0.40 prior weight on his previous season
while his club's xGD fell. It is not a gate setting. The club
flag D2 did fire from GW9, but across all players D2 did not prove it predicts
under-performance (see above). Mbeumo is one strong example, not evidence of
a rule.

### Cap case (backlog rows 202, 204)

- No free transfer was lost to the cap this season. The most held was 3 (GW6,
  GW11, GW12). GW13 starts with 4. The first possible loss is going into
  GW15, and only if GW13 and GW14 both bank
  (data/analysis/gw12/research-value-pairs.md).
- **Not tested directly.** Reasoning from the buckets: at the cap the
  transfer's option value is 0, so a move only needs a positive expected
  realised gain. The [0, 0.5) bucket realised about 0 (−0.02 per round), the
  [0.5, 1.0) bucket about +0.6, and moves with a negative blend lost points
  (−0.72 per round).
- **Recommended**: the one move that would otherwise be lost passes with
  blend ≥ 0.5 and prior-only ≥ 0. **Conservative**: blend ≥ 1.0.
- Row 204 proposes blend ≥ −0.5 and prior-only ≥ −0.5, plus at least £0.5m
  freed. The negative-blend bucket does not support a bar below 0 on points.
  Any case for it would have to rest on the money freed, which this study did
  not measure (data/analysis/gw12/research-bank-value.md covers money).

## Choosing X

The rule set for this study: take the lowest bar at which the bucket's
realised mean gain is positive, with the interval mostly above zero, and
which beats the value of a banked transfer.

- **≥ 2.0**: positive (+0.87 per round, interval above 0). The current bar is
  sound.
- **[1.5, 2.0)**: positive in every cut. All GWs +1.54 [+0.63, +3.68]; full
  horizon +1.36; without GW8 +2.09; no auto-subs +1.18 [+0.02, +3.47]. Its
  realised value (about +9 per six rounds, predicted about +1.8) is far above
  a banked transfer's 0.25–0.5. **Passes.**
- **[1.0, 1.5)**: not positive. All GWs −0.08 [−0.56, +0.21]; no auto-subs
  −0.25 [−0.42, −0.06]. **Fails.** The pooled [1.0, 2.0) band is positive, but
  only because of the 1.5–2.0 moves.
- **[0.5, 1.0)**: positive (+0.60 [+0.19, +1.01]), but it sits below a failing
  bucket. The pattern up and down the buckets is noise, not a trend, so it is
  not used to go lower. It does support the cap rule, where a banked transfer
  is worth nothing.

**X = 0.5 recommended (free bar 1.5). X = 0.25 conservative (free bar 1.75)**,
because the deciding bucket holds only 10 moves from 4 gameweeks.
Keep prior-only ≥ 0, because every bucket here was conditioned on it.
X = 0 is still defensible if the greedy-plan test is given the most weight:
there, the whole gain from lowering the bar rests on one move (Tarkowski →
Hill).

## Side finding, not acted on

Moves with prior-only < 0 did not do worse than those with prior-only ≥ 0. At
blend ≥ 2.0 they realised +2.25 per round (n 10, 5 GWs) against +0.87 (n 21,
3 GWs). The prior-only ≥ 0 condition is what blocked the only band move at
GW12 (Barnes → Groß, +1.012 / −2.021). That condition deserves its own test
before any change. This study does not support dropping it.

## Assumptions and limits

- **Noise**: a move's realised gain over six rounds has a spread of about ±10
  points; the gains compared are about 1–2 EP6. Bucket sizes are 10–37 moves
  from 3–6 gameweeks, and moves inside a gameweek share their sold player.
  The number of independent (gameweek, sold player) pairs per bucket is
  roughly 5–20.
- **Bootstrap**: resampling 3–9 gameweeks gives intervals that are too narrow.
  A bucket's "100% of draws > 0" means "every gameweek in it was positive",
  not certainty.
- **Squads held still**: real squads changed every week. The what-if holds
  both squads fixed over the horizon, as the objective does.
- **Lineups**: the XI and captain come from the decision-time `ep_gw` for each
  round, not from the later weeks' fresher predictions. This is what the
  objective prices.
- **Prior-only view**: rebuilt with today's code, so small differences from
  the prior-only figures the optimizer saw are possible (GW7: 0.004).
- **Selling prices**: GW3–7 use the STATE team value without per-player
  selling prices, which may admit or drop a few marginal-cost moves.
- **GW2 excluded; GW8 included as a what-if** (shown with and without).
- **Cut-off horizons**: GW7–11 have 5 down to 1 realised rounds and are shown
  per round. A late round can swing a bucket. For example, [1.5, 2.0) at
  round N+4 is a single move worth +18.
- **Form window**: 4 rounds (2 at GW3, 3 at GW4); thresholds 0.6 × model rate,
  180 minutes and xGD −0.5 per match were set in advance. Three definitions
  were tried, so one of them could look good by chance. None did.
- **Not used**: price, ownership and transfer trends.

## Re-running

From the repo root, with data/raw holding gw12 (round 11's event-live):

```
uv run python -m fpl store sync --gw 12
uv run python docs/plans/transfer-bar-study/build_moves.py      # out/gw{3..12}.json, ~10 s
uv run python docs/plans/transfer-bar-study/realise.py          # out/moves.csv, out/form.csv
PYTHONPATH=docs/plans/transfer-bar-study uv run python docs/plans/transfer-bar-study/analyze.py > docs/plans/transfer-bar-study/out/results.md
```

`commits.py` lists the decision commit for each gameweek. Outputs go to
docs/plans/transfer-bar-study/out/ (git-ignored). Once a later round is
data-checked, raise `LAST_ROUND` in realise.py to extend the horizons.

## Follow-up: one bar per player (added 2026-11-30)

This section was added after the sections above and does not change them.
New scripts: `docs/plans/transfer-bar-study/windows.py` (outputs
`out/windows.md`) and `docs/plans/transfer-bar-study/conditions.py` (outputs
`out/conditions.md`). Both read the outputs of the first three scripts.

### Design brief, in the user's words and in short

> "We should have different transfer bar for each player based on different
> conditions, not a single transfer bar for all the players. 2 is too much;
> reduce the overall bar. We have mostly done sensible transfers and not had
> transfers for the sake of it; the bar might have helped in the past, but
> re-evaluate it now with more data. Lower the bar now, and increase it on
> specific instances where a higher bar would have helped — added in
> code/rule so it feeds into individual player bars, not the overall bar.
> Check player form, maybe a custom 3GW form check; decide the ideal lookback
> from the numbers."

In short:

- One base bar, lower than 2.0, for every free move.
- Each move then gets its own bar. The base is adjusted down or up by
  conditions on the sold and the bought player.
- A raise applies only to the moves where a higher bar would have helped. It
  never raises the base.
- The form lookback window is chosen from the data. The user suggested 3
  gameweeks.
- The user's claim that past transfers were sensible is tested below.

### Tests and thresholds, fixed before looking

Form flags. The window is the last w completed rounds before the deadline,
with w = 3, 4, 5 or 6. The minutes floor is 45 × the rounds in the window
(180 for 4 rounds).

| Flag | Player | Condition |
|---|---|---|
| D1 sell | sold | MID or FWD: (xG+xA) per 90 < 0.6 × model (xg90+xa90). DEF: DefCon per 90 < 0.6 × model dc90. GKP never. |
| D2 sell | sold | Club's xG for minus xG against, per match, ≤ −0.5 |
| D1 buy (mirror) | bought | The same rates ≥ 1.5 × model rate |
| D2 buy (mirror) | bought | Club xG difference per match ≥ +0.5 |

Two kinds of test:

- **Player residual**: actual points − EP per round, over the rounds after
  the decision, for every player with p_start ≥ 0.5. Flagged players are
  compared with the rest.
- **Move residual**: realised − predicted gain per round, for moves selling
  (sell flags) or buying (buy flags) a flagged player, against the rest.

Two move samples:

- *narrow*: blend ≥ 0 and prior-only ≥ 0, the moves near a lowered bar;
- *wide*: blend ≥ −2, any prior-only.

A sell flag supports a lower bar only if the player residual is below 0 and
the move residual is above 0. A buy flag supports a lower bar only if both are
above 0.

Conditions for a **higher** bar. The list was fixed before looking: six
conditions, eleven comparisons because two of them have levels.

| Code | Condition |
|---|---|
| C1 | bought player's p_start < 0.8 |
| C2 | bought player is at a promoted club, or has no past PL season |
| C3 | bought player started fewer than half his club's matches this season |
| C4 | sold player is a nailed starter (p_start ≥ 0.9) |
| C5 | position (each position against the rest) |
| C6 | bought player's price band: < £5.5m, £5.5m–7.9m, ≥ £8.0m |

How many tries: the window sweep has 96 result cells and the raising
conditions 33. With 90% intervals, about one null cell in ten will exclude
zero by chance. A cell counts below only if its sign holds across windows or
samples.

### Window sweep: all decision GWs 3–11

Difference = flagged − unflagged, per round, with 90% CI and the share of
bootstrap draws above 0. Early gameweeks have windows that are cut short
(GW3 has 2 rounds). The common sample GW7–11, where every window is full, is
in `out/windows.md`.

| Flag | w | Player residual [CI], draws > 0, n | Move residual, narrow [CI], draws > 0, n | Move residual, wide [CI], draws > 0, n |
|---|---|---|---|---|
| D1 sell | 3 | +0.08 [−0.09, +0.27], 75%, 296 | +0.05 [−0.12, +0.28], 75%, 25 (2 GWs) | +0.37 [−0.50, +0.98], 72%, 373 |
| D1 sell | 4 | −0.00 [−0.19, +0.21], 47%, 244 | +0.63 (1 GW), 6 | +0.16 [−0.19, +0.41], 75%, 211 |
| D1 sell | 5 | −0.01 [−0.22, +0.29], 45%, 212 | none | +1.02 [+0.41, +1.60], 100%, 145 (2 GWs) |
| D1 sell | 6 | −0.08 [−0.23, +0.13], 24%, 201 | none | +0.53 [−0.29, +1.21], 85%, 216 |
| D2 sell | 3 | **−0.29 [−0.50, −0.10], 0%, 496** | −0.31 [−0.51, −0.29], 0%, 71 (4 GWs) | **+0.66 [+0.26, +1.05], 99%, 587** |
| D2 sell | 4 | −0.12 [−0.36, +0.10], 18%, 459 | −0.25 [−0.36, +0.55], 19%, 70 | +0.67 [+0.28, +1.06], 100%, 583 |
| D2 sell | 5 | −0.16 [−0.42, +0.06], 12%, 443 | −0.16 [−0.33, +0.48], 19%, 71 | +0.46 [+0.12, +0.67], 98%, 421 |
| D2 sell | 6 | −0.28 [−0.54, −0.07], 1%, 449 | −0.15 [−0.34, +0.72], 27%, 73 | +0.74 [+0.38, +1.11], 100%, 665 |
| D1 buy | 3 | −0.27 [−0.65, +0.12], 14%, 114 | +0.04 [−0.28, +0.34], 56%, 28 | +0.15 [−0.22, +0.47], 74%, 137 |
| D1 buy | 4 | −0.21 [−0.51, +0.22], 19%, 94 | −0.03 [−0.30, +0.23], 41%, 23 | −0.03 [−0.33, +0.25], 43%, 114 |
| D1 buy | 5 | −0.31 [−0.58, +0.08], 10%, 79 | −0.13 [−0.30, +0.08], 29%, 19 | +0.21 [−0.20, +0.63], 80%, 82 |
| D1 buy | 6 | −0.48 [−0.75, −0.12], 2%, 69 | −0.13 [−0.30, +0.08], 29%, 19 | +0.21 [−0.22, +0.62], 78%, 74 |
| D2 buy | 3 | +0.01 [−0.26, +0.31], 51%, 479 | +0.08 [−0.07, +0.52], 77%, 114 | −0.06 [−0.23, +0.13], 39%, 832 |
| D2 buy | 4 | −0.18 [−0.42, +0.11], 14%, 438 | +0.09 [−0.07, +0.49], 78%, 104 | −0.20 [−0.40, +0.04], 13%, 728 |
| D2 buy | 5 | −0.06 [−0.33, +0.32], 38%, 430 | +0.07 [−0.08, +0.78], 73%, 108 | −0.08 [−0.32, +0.22], 36%, 686 |
| D2 buy | 6 | −0.08 [−0.30, +0.17], 30%, 423 | +0.05 [−0.14, +0.76], 63%, 108 | +0.11 [−0.04, +0.27], 88%, 593 |

Player residual on the common sample GW7–11 (every window full):

| Flag | w = 3 | w = 4 | w = 5 | w = 6 |
|---|---|---|---|---|
| D1 sell | +0.32 [+0.12, +0.52] | +0.31 [+0.13, +0.52] | +0.38 [+0.04, +0.87] | +0.26 [+0.07, +0.47] |
| D2 sell | −0.40 [−0.72, −0.20] | −0.21 [−0.65, +0.18] | −0.28 [−0.70, +0.15] | −0.53 [−0.86, −0.23] |
| D1 buy | −0.26 [−0.94, +0.32] | +0.09 [−0.43, +0.60] | −0.09 [−0.68, +0.30] | −0.61 [−1.30, −0.09] |
| D2 buy | +0.17 [−0.30, +0.71] | +0.03 [−0.35, +0.53] | +0.32 [−0.13, +1.16] | +0.29 [+0.05, +0.54] |

What the sweep shows:

- **D2 sell (club doing badly) is the only flag that separates.**
  - At window 3, players at a club with xG difference ≤ −0.5 per match scored
    0.29 per round below their EP more than other players, with the interval
    below zero on both samples.
  - Moves selling them in the wide sample realised 0.66 per round more than
    predicted (99% of draws).
  - Window 4, the one the first study used, is the weakest window. That is why
    the first study found no signal.
  - The pattern across windows (3 and 6 strong, 4 and 5 weaker) is not
    smooth, which warns of noise.
  - **Contradiction**: in the narrow sample (71 moves, 4 GWs, mostly swaps
    between bench defenders), selling flagged players realised *less* than
    predicted at every window.
- **D1 sell (player's own rate) does not separate.** Over GW3–11 the
  difference is about 0. In GW7–11 flagged players scored *above* their EP at
  every window (+0.26 to +0.38), which looks like a return to normal after a
  quiet spell. Selling them is not under-rated by the model.
- **The mirror fails.** Bought players in form on their own rate (D1 buy)
  scored *below* their EP at every window (−0.21 to −0.48; interval below
  zero only at window 6). Their moves realised about as predicted. Players at
  strong clubs (D2 buy) showed nothing.

**Window picked: 3 completed rounds.** It gives the clearest D2 result on the
full GW3–11 sample, it is the only window whose player interval is below zero
on both samples, it reacts fastest, and it matches the user's suggestion.
Window 6 is close behind. No window makes D1 or either mirror flag separate.

### Conditions for a higher bar

Move residual, flagged − rest, per round (from `out/conditions.md`):

| Condition | Narrow: diff [CI], draws > 0, n | Blend ≥ 0.5: diff [CI], draws > 0, n | Wide: diff [CI], draws > 0, n |
|---|---|---|---|
| C1 bought p_start < 0.8 | −0.06 [−0.24, +0.12], 31%, 302 | −0.27 (1 move) | −0.09 [−0.29, +0.10], 21%, 2336 |
| C2 promoted / no past PL season | −0.03 [−0.14, +0.10], 29%, 221 | +0.11 [−1.04, +1.07], 55%, 10 | −0.10 [−0.15, −0.04], 0%, 1441 |
| C3 bought started < half | −0.04 [−0.20, +0.11], 33%, 233 | no moves | −0.19 [−0.35, −0.02], 3%, 1862 |
| C4 sold p_start ≥ 0.9 | −0.13 [−0.73, +0.88], 35%, 34 | −0.11 [−1.23, +1.61], 36%, 21 | −0.50 [−1.37, +0.27], 18%, 1472 |
| C5 GKP | −0.10 [−0.28, +0.20], 25%, 41 | −0.91 [−3.45, −0.42], 0%, 4 | −0.10 [−0.73, +0.39], 36%, 138 |
| C5 DEF | +0.21 [+0.06, +0.40], 98%, 304 | +0.94 [+0.19, +1.87], 97%, 40 | −0.25 [−1.04, +0.71], 36%, 1817 |
| C5 MID | −0.13 [−0.59, +0.10], 16%, 189 | −0.68 [−1.47, +0.90], 13%, 35 | +0.31 [−0.55, +1.07], 70%, 1887 |
| C5 FWD | −0.18 [−2.58, +0.02], 5%, 29 | +0.33 (3 moves) | −0.75 [−1.54, −0.09], 2%, 70 |
| C6 bought < £5.5m | +0.12 [−0.02, +0.25], 93%, 446 | +0.80 [+0.46, +1.17], 100%, 38 | −0.16 [−0.66, +0.34], 32%, 3201 |
| C6 bought £5.5m–7.9m | −0.14 [−0.26, −0.01], 4%, 120 | −0.88 [−1.22, −0.48], 0%, 50 | +0.16 [−0.34, +0.65], 67%, 710 |
| C6 bought ≥ £8.0m | 1 move | 1 move | 1 move |

What this shows:

- **C1–C4 do not reach the bar.** Their only significant cells are in the wide
  sample, which is made up of moves already well below any bar. C1 and C3
  have one move or none at blend ≥ 0.5: low-p_start and rarely-starting
  players almost never reach the bar, because p_start already cuts their EP.
- **Mid-price buys (£5.5m–7.9m) realised less, relative to the rest, near the
  bar** (−0.88 per round, 0% of draws). But that is because the *other* moves
  beat their predictions, not because these failed. Mid-price moves at
  blend ≥ 0.5 realised +0.28 per round against +0.32 predicted, about +1.7
  per six rounds. That is still worth more than a banked transfer, so a
  higher bar would have lost points. Not adopted.
- **Cheap buys (< £5.5m) and defender moves realised far more than
  predicted** (+0.80 and +0.94 per round near the bar). The two overlap
  heavily: the cheap defenders bought or available at GW3, 7 and 8, such as
  Hill and Van Hecke. This points to a *lower* bar, not a higher one. It was
  found after the fact, in a few gameweeks, and is the kind of cell expected
  by chance. Not adopted; to re-test.
- **No condition was found where a higher bar would have helped.**

### Were past transfers sensible?

The transfers actually made, from the STATE picks of gw{N−1} and gw{N}. Each
plan is scored as a whole, with both squads held over the horizon and lineups
from the decision-time EP. The GW2 transfer (Enzo → Tavernier) has no
prior-only view and is left out.

| GW | Transfers | Rounds | Predicted gain | Realised gain |
|---|---|---|---|---|
| 3 | Kusi-Asare → Barry | 6 | +1.84 | −1 |
| 6 | Scott → E.Le Fée, Ndiaye → Groß, Anderson → Schade | 6 | +14.45 | +4 |
| 7 | Thiaw → Van Hecke | 5 | +2.22 | +32 |
| 8 (wildcard) | Eight moves | 4 | +4.73 | +38 |
| 11 | Calafiori → De Cuyper | 1 | +0.38 | 0 |
| Total without the wildcard | 6 transfers in 4 GWs | | +18.89 | +35 |
| Total with the wildcard | | | +23.62 | +73 |

The claim holds in total: realised beat predicted, and no transfer cost much.
It rests on two results, though. Thiaw → Van Hecke (+32) and the wildcard
(+38). Without GW7 the plain transfers realised +3 against +16.7 predicted.
GW6's three moves, the only plan with gains well above 2.0, realised +4
against +14.45. So the 2.0 bar did not visibly protect past decisions. The
moves it let through did no better than the rest.

### Per-player bar proposal

A move's bar = base bar + the adjustment for each condition that applies.
Prior-only ≥ 0 stays in every case. The cap rule from the first study
overrides when it is lower.

| Rule | Window | Threshold | Adjustment (EP6) | Conservative | Evidence |
|---|---|---|---|---|---|
| Base bar | — | — | **1.5** (2.0 − 0.5) | 1.75 | Buckets in the first study |
| Sold player's club doing badly (D2 sell) | 3 completed rounds | club xG for − xG against per match ≤ −0.5 | **−0.5** (bar 1.0) | 0 | Player residual −0.29 per round, interval below 0, which is about 1.7 EP6 over six rounds. Wide move sample agrees; narrow sample disagrees, so only part of it is taken. |
| Sold player's own rate low (D1 sell) | 3 | (xG+xA)/90 or DefCon/90 < 0.6 × model | 0 | 0 | No separation; recently quiet players scored above EP in GW7–11 |
| Bought player in form (D1 buy) | 3 | rate ≥ 1.5 × model | 0 | 0 | Player residual negative at every window, but moves were not hurt. Re-test as a *raising* rule at GW19. |
| Bought player's club doing well (D2 buy) | 3 | club xG difference ≥ +0.5 per match | 0 | 0 | No separation |
| C1–C4 (p_start < 0.8, promoted or no history, few starts, sold nailed starter) | — | as listed | 0 | 0 | No effect near the bar |
| C5 position, C6 price band | — | as listed | 0 | 0 | Found after the fact; points to *lowering* for cheap defenders. Re-test at GW19. |
| Cap (one transfer would otherwise be lost) | — | — | bar 0.5 | bar 1.0 | First study; not tested directly |

Mbeumo under this proposal:

- At GW12 the D2 flag fires on window 3: Man Utd's xG difference over rounds
  9–11 was −1.61 per match. His sale bar becomes 1.0.
- His best sale at GW12 (→ Gibbs-White +0.13 / −0.86) still fails on both
  blend and prior-only, and Mbeumo → Wirtz (−2.24) is far away. The proposal
  would not have sold him.
- For GW13, window 3 needs round 12, which is not data-checked yet.

Caveats beyond those listed earlier:

- The one adjustment proposed rests on a flag whose two move samples point
  in opposite directions.
- Window 3 was chosen from the same data it is tested on.
- Run `windows.py` and `conditions.py` again unchanged at about GW19, with
  twice the rounds, before taking the conservative values any further.

## Follow-up 2: the prior-only gate (added 2026-11-30, before the GW13 cycle)

This section was added after the sections above and does not change them.
New script: `docs/plans/transfer-bar-study/prior_gate.py` (outputs
`out/prior-gate.md`).

### The question and the user's standard

An outside review found two things:

- Moves with prior-only < 0 and blend ≥ 1 realised more than moves with
  prior-only ≥ 0.
- At GW12 the prior-only condition, not the blend bar, is what blocks every
  move.

The user's standard is that a transfer must clearly improve expected points:
no transfers for the sake of it. So the question is **which gate best
separates moves that truly gained from moves that did not**. It is not how to
let more moves through.

### Changes to method

- **Honest errors.** Every estimate now carries cluster-robust (CR1) t-values,
  computed one clustering at a time: by decision GW, by bought player, by
  sold player, and by bought player's club. Each also carries the range of
  the estimate when each GW is left out in turn. The GW bootstrap intervals
  in earlier sections are too narrow and should be read only as a rough guide.
- **Club xG defect fixed.** Club xG used to be summed only over players in
  the players files (realise.py, form features). It now sums every player in
  the gw N bootstrap (`realise.bootstrap_teams`). The files changed are:
  - realise.py and windows.py: club xG;
  - analyze.py: the Mbeumo club line;
  - out/form.csv, regenerated;
  - out/windows-fixed.md, the re-run sweep.

  out/moves.csv came out byte-identical. The outputs from before the fix are
  kept in out/pre-fix/.

### Correction to Follow-up 1: the club flag (D2 sell)

With club xG fixed, D2 sell is stronger and its pattern across windows is
smoother. Player residual, flagged − rest, per round, GW3–11:

| Window | Flagged player-GWs | Difference | t (GW / player / club) | Leave-one-GW-out range |
|---|---|---|---|---|
| 3 | 532 | −0.33 | −3.2 / −2.3 / −1.2 | [−0.42, −0.29] |
| 4 | 507 | −0.23 | −1.5 / −1.5 / −0.9 | [−0.32, −0.17] |
| 5 | 492 | −0.27 | −1.8 / −1.7 / −1.0 | [−0.37, −0.22] |
| 6 | 489 | −0.47 | −2.9 / −3.0 / −2.0 | [−0.60, −0.38] |

The flag is a club condition, and there are only 20 clubs. Clustered by club,
which is the honest clustering for it, window 3 gives t = −1.2. **The −0.5 D2
adjustment proposed in Follow-up 1 does not survive honest errors. Withdraw
it (adjustment 0).** Window 6 holds up best (t −2.0 by club), but it was
picked after seeing the results. Test it again, as the single pre-registered
candidate, at about GW19.

### 1. Realised gain per round by prior-only band and blend band

t clustered by GW / bought player / sold player / bought player's club.

| Prior-only | Blend | Moves | GWs | Predicted | Realised | t | LOO-GW range | Share > 0 | Share < 0 |
|---|---|---|---|---|---|---|---|---|---|
| < −2 | [0, 1) | 15 | 5 | +0.07 | −0.21 | −0.4/−0.5/−0.3/−0.5 | [−0.83, +0.02] | 20% | 73% |
| [−2, −1) | [0, 1) | 14 | 5 | +0.04 | +1.54 | +1.5/+2.3/+2.0/+2.2 | [+0.61, +2.23] | 79% | 21% |
| [−1, 0) | [0, 1) | 143 | 8 | −0.00 | −0.48 | −1.5/−4.2/−1.7/−4.4 | [−0.61, +0.89] | 20% | 79% |
| ≥ 0 | [0, 1) | 516 | 8 | +0.01 | +0.02 | +0.7/+0.7/+0.7/+0.6 | [−0.00, +0.05] | 10% | 9% |
| < −2 | [1, 1.5) | 4 | 3 | +0.22 | +0.67 | +1.3/+1.3/+1.0/+1.3 | [+0.22, +1.08] | 75% | 25% |
| [−2, −1) | [1, 1.5) | 7 | 3 | +0.21 | +0.40 | +0.3/+0.3/+0.3/+0.3 | [−0.47, +1.38] | 43% | 57% |
| [−1, 0) | [1, 1.5) | 7 | 6 | +0.12 | +0.86 | +1.2/+1.2/+1.2/+1.4 | [+0.54, +1.38] | 71% | 29% |
| ≥ 0 | [1, 1.5) | 21 | 5 | +0.19 | −0.08 | −0.4/−0.2/−0.3/−0.3 | [−0.18, +0.12] | 43% | 52% |
| < −2 | ≥ 1.5 | 6 | 4 | +0.34 | +2.21 | +2.9/+1.7/+1.8/+1.5 | [+1.69, +2.88] | 67% | 33% |
| [−2, −1) | ≥ 1.5 | 8 | 6 | +0.49 | +1.34 | +1.5/+2.7/+1.1/+2.6 | [+0.70, +1.84] | 62% | 38% |
| [−1, 0) | ≥ 1.5 | 3 | 2 | +0.27 | +1.83 | +1.8/+2.1/+1.8/+2.1 | [+1.08, +3.33] | 100% | 0% |
| ≥ 0 | ≥ 1.5 | 31 | 5 | +0.48 | +1.09 | +2.3/+2.6/+2.5/+2.2 | [+0.89, +1.72] | 61% | 35% |

What this shows:

- At blend ≥ 1, no prior-only band does worse than prior-only ≥ 0.
- Below blend 1, the picture is mixed. The [−1, 0) band lost (−0.48,
  t −4.2 by bought player), but those moves sit below any bar being
  considered.

### 2. Alternative gates

Moves admitted by each gate; realised gain per round over the move's horizon.
"Losses" is the total realised points of admitted moves that lost.

| Bar | Gate | Admitted | (GW, sold) pairs | Realised | t (GW/in/out/club) | LOO-GW range | Share > 0 | Share < 0 | Losses |
|---|---|---|---|---|---|---|---|---|---|
| 1.5 | blend only, no prior condition | 48 | 20 | +1.32 | +2.5/+3.1/+2.9/+2.6 | [+1.09, +1.95] | 65% | 33% | −95 |
| 1.5 | **prior ≥ 0 (current)** | 31 | 14 | +1.09 | +2.3/+2.6/+2.5/+2.2 | [+0.89, +1.72] | 61% | 35% | −61 |
| 1.5 | prior ≥ −1 | 34 | 16 | +1.16 | +2.5/+2.8/+2.6/+2.3 | [+0.97, +1.73] | 65% | 32% | −61 |
| 1.5 | prior ≥ −0.5 × blend | 37 | 17 | +1.13 | +2.4/+2.6/+2.8/+2.3 | [+0.96, +1.79] | 65% | 32% | −71 |
| 1.5 | prior ≥ −blend (blend + prior ≥ 0) | 42 | 19 | +1.32 | +2.5/+3.0/+2.9/+2.5 | [+1.06, +1.98] | 67% | 31% | −77 |
| 1.5 | ½ blend + ½ prior ≥ bar | 25 | 9 | +1.04 | +2.7/+2.5/+2.1/+2.3 | [+0.79, +1.54] | 68% | 28% | −51 |
| 1.5 | ¾ blend + ¼ prior ≥ bar | 34 | 13 | +1.41 | +2.0/+2.7/+2.4/+2.2 | [+1.09, +2.46] | 71% | 26% | −63 |
| 1.0 | blend only | 87 | 31 | +0.84 | +2.6/+2.3/+2.7/+2.1 | [+0.68, +1.17] | 59% | 39% | −226 |
| 1.0 | prior ≥ 0 (current) | 52 | 19 | +0.62 | +2.2/+1.8/+2.5/+1.6 | [+0.49, +0.87] | 54% | 42% | −131 |
| 1.0 | prior ≥ −blend | 71 | 27 | +0.83 | +2.6/+2.4/+3.0/+2.1 | [+0.64, +1.12] | 59% | 38% | −166 |
| 1.0 | ¾ blend + ¼ prior ≥ bar | 60 | 22 | +1.05 | +2.7/+2.4/+3.3/+2.1 | [+0.86, +1.48] | 62% | 35% | −123 |
| 2.0 | prior ≥ 0 (current) | 21 | 6 | +0.87 | +1.4/+1.8/+1.4/+1.9 | [+0.60, +1.98] | 62% | 33% | −50 |
| 2.0 | prior ≥ −blend | 29 | 12 | +1.27 | +1.8/+2.1/+2.1/+2.1 | [+1.06, +2.47] | 69% | 28% | −60 |
| 2.0 | ¾ blend + ¼ prior ≥ bar | 17 | 7 | +0.78 | +2.2/+1.4/+2.0/+1.3 | [+0.56, +1.36] | 65% | 29% | −43 |

The full table, with every gate at every bar, is in out/prior-gate.md.

Does the prior-only condition filter out losers? Moves that pass the blend
bar, split by the condition (difference = admitted − filtered out):

| Bar | Condition | Admitted: n, realised | Filtered out: n, realised | Difference | t (GW/in/out/club) |
|---|---|---|---|---|---|
| 1.0 | prior ≥ 0 | 52, +0.62 | 35, +1.17 | −0.55 | −2.1/−1.2/−1.1/−1.1 |
| 1.0 | prior ≥ −1 | 62, +0.70 | 25, +1.18 | −0.47 | −1.1/−0.8/−0.6/−0.7 |
| 1.0 | prior ≥ −blend | 71, +0.83 | 16, +0.88 | −0.04 | −0.1/−0.1/−0.1/−0.0 |
| 1.5 | prior ≥ 0 | 31, +1.09 | 17, +1.73 | −0.64 | −2.0/−1.4/−0.8/−1.2 |
| 1.5 | prior ≥ −1 | 34, +1.16 | 14, +1.71 | −0.56 | −1.0/−1.0/−0.6/−0.8 |
| 1.5 | prior ≥ −blend | 42, +1.32 | 6, +1.31 | +0.01 | +0.0/+0.0/+0.0/+0.0 |

What the optimizer would have taken at bar 1.5 (one free transfer: the
admitted move with the highest blend in each GW):

| Gate | GWs with a move | Realised per round, mean | Where it differs from the current gate |
|---|---|---|---|
| prior ≥ 0 (current) | 5 | +2.46 | — |
| prior ≥ −1 | 6 | +2.60 | adds GW9 Calafiori → Silva +1.80 / −0.09 (+10 over 3 rounds) |
| prior ≥ −blend | 7 | +3.04 | adds GW5 Anderson → E.Le Fée +3.67 / −1.33 (+17); GW7 Silva instead of Hill (+29 against +36); GW8 Richards → Silva instead of Schade → Stach (+14 against −3); GW9 Calafiori → Silva (+10) |
| ¾ blend + ¼ prior | 6 | +2.29 | adds GW5 Anderson → E.Le Fée; GW7 Silva instead of Hill |

What this shows:

- **The prior-only ≥ 0 condition does not separate winners from losers this
  season.**
  - The moves it filters out realised *more* than the moves it admits:
    −0.55 per round at bar 1.0, −0.64 at bar 1.5.
  - Clustered by GW that is t ≈ −2. Clustered by player or club it is
    t ≈ −1. So the gate is not proven harmful either.
  - Its share of admitted moves that gained (61% at bar 1.5) is the lowest of
    the gates that keep blend ≥ 1.5.
- **No gate separates clearly better than another.**
  - Every gate at bar 1.5 admits moves that realised +1.0 to +1.4 per round,
    with t of 2 to 3. Every one admits a quarter to a third of moves that
    lost.
  - The differences between gates are smaller than their errors.
  - The best-looking ones are ¾ blend + ¼ prior (71% gained, 26% lost) and
    blend + prior ≥ 0 (67% / 31%). Neither keeps its lead at every bar:
    ¾ blend + ¼ prior is the worst gate at bar 2.0.
- **Mixed scores can let in a move the blend says loses.** At GW12, ½ blend +
  ½ prior at bar 1.0 admits Barry → Calvert-Lewin, blend −0.70 / prior
  +3.06. Any mixed rule must also require blend ≥ bar, or it breaks the
  user's standard.
- **"blend + prior ≥ 0" filters out only moves that did no worse than the
  ones it keeps** (difference 0.0 at both bars). It costs nothing this season.
  It keeps a guard against a move that the earlier-seasons view says loses
  more than the blend says it gains.

### 3. Why blend and prior-only disagree

The gap is a player's blend EP6 minus his prior-only EP6. It is positive when
this season's matches rate him above his earlier seasons. Moves with
blend ≥ 1:

| Feature | prior < 0 (disagree), 35 moves | prior ≥ 0 (agree), 52 moves |
|---|---|---|
| Bought player's gap, mean | +2.81 | +1.53 |
| Sold player's gap, mean | −1.01 | −0.14 |
| Bought player at a club doing well (D2 buy, window 3) | 51% | 31% |
| Sold player at a club doing badly (D2 sell, window 3) | 26% | 13% |
| Bought player in form on own rate (D1 buy) | 20% | 13% |
| Sold player out of form on own rate (D1 sell) | 17% | 13% |
| Bought player with no past PL season | 17% | 12% |
| Distinct bought players | 18 | 34 |

What this shows:

- **The disagreement is this season against earlier seasons.**
  - In the disagreeing moves, this season lifts the bought player and
    lowers the sold one. That is the in-form / out-of-form trade the user
    cares about, read through the whole season so far rather than the last
    3 rounds.
  - It goes with club strength more than with a player's own recent xG: the
    bought player's club is doing well in 51% of disagreeing moves against
    31% of agreeing ones.
- **The prior-only view is most wrong where it has least to go on.**
  - Silva has no past PL season, so his prior is the league mean. He is the
    buy in 6 of the 35 disagreeing moves.
  - De Cuyper, rated much better this season than before, is the buy in 5.
  - Anderson is the sale in 13.
  - So the 35 moves are about 18 decisions, not 35.
- **One case looks like "a higher bar would have helped": selling a player
  whose own xG rate slumped (D1 sell).** Those disagreeing moves realised
  −0.42 per round against +1.50 for the rest. All 6 are GW6 sales of Anderson,
  so it is one decision, and its large t-values (−2.8 to −5.2) are not
  evidence of a rule. It does agree with Follow-up 1: players whose own rate
  slumped scored above their EP afterwards.

### 4. External validity

| Moves with blend ≥ 1 | GW3–8 (squad before the wildcard) | GW9–11 (wildcard squad) |
|---|---|---|
| prior ≥ 0 | 48, realised +0.50 / round | 4, realised +2.00 / round |
| prior < 0 | 32, realised +1.18 / round | 3, realised +1.11 / round |

- 80 of the 87 moves with blend ≥ 1 come from the weaker squad held before
  the wildcard, with Anderson, Tarkowski, Richards and Thiaw as easy sales.
- The wildcard squad produces few moves near the bar: 7 in three gameweeks,
  and at GW12 only Barnes → Groß (+1.01) reaches 1.0.
- What held for upgrading a weak squad may not hold for fine-tuning a strong
  one. The choice of gate will matter less from here.

### Verdict

| | Rule for a free move | Evidence | GW12 under it |
|---|---|---|---|
| **Recommended** | blend ≥ 1.5 **and** blend + prior-only ≥ 0 (prior-only may be negative, but by no more than the blend gain) | Admitted moves realised +1.32 per round (t 2.5–3.0 under every clustering; leave-one-GW-out [+1.06, +1.98]); 67% gained, 31% lost. The moves it filters out did no worse (difference 0.0). The current gate filters out moves that did better (−0.64, t −0.8 to −2.0). | No move passes. Barnes → Groß +1.01 / −2.02 fails the blend bar, and fails blend + prior ≥ 0 too (−1.01). |
| **Conservative** | blend ≥ 1.5 **and** prior-only ≥ −1 | Smallest change. On this season it is no worse than the current gate on every measure: realised +1.16 against +1.09, 65% gained against 61%, losses the same (−61). It adds one move: GW9 Calafiori → Silva, +10 over 3 rounds. | No move passes. |
| Current | blend ≥ 2.0 and prior-only ≥ 0 | Admits the fewest moves: 21 in 3 GWs. They realised +0.87 per round (t 1.4–1.9), 62% gained. | No move passes. |
| Not recommended | Drop the prior condition entirely | Same realised gain as the recommended rule, but more admitted moves and more losses (−95 against −77). Below bar 1.5 it lets through blend-only moves the prior strongly disputes. | At bar 1.0 it would admit Barnes → Groß. |
| Not recommended | Mixed scores (½ or ¾ blend + prior) | Not consistently better. Without a separate blend ≥ bar condition, they admit moves the blend says lose (GW12 Barry → Calvert-Lewin, −0.70). | — |

Also:

- The D2 club adjustment from Follow-up 1 is withdrawn (0). It does not
  survive clustering by club at window 3 (t −1.2).
- Re-test D2 at window 6 at about GW19, fixed in advance.

What this does **not** show:

- That any gate meets the user's standard of a near-certain gain. Under every
  gate, a quarter to a third of admitted moves lost points over their
  horizon. The per-move spread of about ±10 points over six rounds is far
  larger than any gate's effect.
- A gate can only shift the odds. With about 18 effective decisions behind
  the prior-only comparison, the shift is not measurable this season.
