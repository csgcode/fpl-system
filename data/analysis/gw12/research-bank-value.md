# Research: what money in the bank is worth (GW12 data)

Question from the user: Wirtz looks in strong form and costs less than Mbeumo
(id 427, in our squad). A swap might keep EP about the same and put money in
the bank for later upgrades. `objective` gives banked money no value. Should a
move that lowers squad cost with no EP loss, or a small gain, count for
something?

Inputs: squad from data/decisions/gw11/final.md STATE (no transfers made in
GW12), bank 0.5, 3 free transfers at GW12 (4 at GW13), selling prices from the
`--sell` list in data/decisions/gw12/squad-proposal.md. EP from
data/analysis/gw12/players-*.json (model 64ad9c9c). Horizon GW12–GW17.

Research only: nothing here changes a decision, a players file or a rule.
Scratch scripts are in /tmp/fpl-bank/.

## Part 1 — Mbeumo (427) → Wirtz (366)

### Prices and EP

| | Mbeumo (427, MUN) | Wirtz (366, LIV) |
|---|---|---|
| now_cost | 7.8 | 7.5 |
| our selling price | 7.8 (bought 8.0) | — |
| money freed by the swap | | **£0.3m** (bank 0.5 → 0.8) |
| p_start | 0.93 | 0.95 |
| EP6, blend | **27.31** | **25.39** (−1.92) |
| EP6, prior-only | 27.21 | 27.00 (−0.21) |
| fixtures GW12–17 | BRE(H) NEW(A) COV(H) CRY(A) ARS(A) NFO(H) | EVE(A) SUN(H) CHE(A) LEE(H) TOT(H) HUL(A) |

Per-gameweek EP, blend (prior-only in brackets):

| GW | 12 | 13 | 14 | 15 | 16 | 17 |
|---|---|---|---|---|---|---|
| Mbeumo | 4.703 (4.677) | 4.631 (4.610) | 5.001 (4.966) | 4.872 (4.834) | 3.694 (3.722) | 4.405 (4.397) |
| Wirtz | 4.163 (4.431) | 4.363 (4.637) | 4.204 (4.473) | 4.096 (4.360) | 4.151 (4.417) | 4.410 (4.686) |

Mbeumo is ahead in five of the six gameweeks on blend; only GW16 (Arsenal
away) favours Wirtz. The premise "EP about the same" holds on the prior-only
reading but not on blend.

### `objective --moves 427:366`

`uv run python -m fpl objective --gw 12 --sell <GW12 list> --bank 0.5 --free-transfers 3 --moves 427:366`

```
plan: Mbeumo → Wirtz — blend -2.235 prior -0.557; bank 0.8; transfers 1 (free 3, hits 0); FT next 3
  move Mbeumo → Wirtz: -2.235 / -0.557 — fails (prior sign flip)
after plan, best single: Wirtz → Mbeumo +2.235 / +0.557 — passes free gate
verdict: FAIL: Mbeumo → Wirtz -2.235 / -0.557 fails the free gate (blend ≥ 2.0, prior ≥ 0); ...
```

The move loses 2.235 EP6 on blend and 0.557 on prior-only. It fails the free
gate on both counts (needs blend ≥ +2.0 and prior-only ≥ 0). The squad loss is
larger than the player-to-player gap (−1.92) because Wirtz would not always
make the XI: in GW12 he drops to the bench (4.163) behind Gomez and Hill, so
part of his EP is never scored. Undoing the move would itself pass the free
gate — a clear sign it is a downgrade, not a sideways move.

### Is the hot streak real? (underlying data only)

From `history --ids 427,366 --last 11` and the ICT threat/creativity values in
the saved event-live snapshots. The data holds no shot or chance counts;
threat (shot-based) and creativity (chance-based) stand in for them.

| Window | Player | Minutes | G+A | xG | xA | xGI per 90 | G+A per 90 | Threat per 90 | Creativity per 90 |
|---|---|---|---|---|---|---|---|---|---|
| R1–5 | Wirtz | 402 | 2 | 1.00 | 0.40 | 0.31 | 0.45 | | |
| R6–11 | Wirtz | 479 | 6 | 1.19 | 1.91 | **0.58** | **1.13** | 26.1 | 59.0 |
| 2025/26 | Wirtz | 2374 | 9 | 6.83 | 5.14 | 0.45 | 0.34 | | |
| R1–5 | Mbeumo | 450 | 3 | 3.07 | 0.80 | 0.77 | 0.60 | | |
| R6–11 | Mbeumo | 463 | 2 | 1.56 | 0.49 | **0.40** | 0.39 | 30.1 | 13.3 |
| 2025/26 | Mbeumo | 2611 | 14 | 11.98 | 4.99 | 0.58 | 0.48 | | |

- **Wirtz:** the underlying output did rise. Over R6–11 his expected goal
  involvement per 90 is about double his R1–5 rate and above last season's.
  The rise is mostly chance creation (xA 1.91; creativity 102 in R7 and 122 in
  R11), not shooting. But his returns run about twice his underlying: 6 goals
  plus assists from 3.10 expected, and two rounds (R10, R11: 27 points with 6
  bonus) carry most of it. Part real, part finishing and assisting above
  expectation.
- **Mbeumo:** his underlying output fell. Expected goal involvement per 90
  dropped from 0.77 (R1–5) to 0.40 (R6–11), below his last two seasons. His
  shooting threat holds (30 per 90, higher than Wirtz) but his creativity has
  almost gone. R11 was a 21-minute early substitution (retro C19).
- **What the model does with this:** EP uses season-long rates blended with
  last season (prior weight about 0.40 for both). It ignores six-match
  windows on purpose: the persistence gate (persistence-gw11: slope +0.036,
  interval −0.047 to +0.119) and the recency gates (recency-gw11,
  recency-halflife-gw11: both FAIL) found no evidence that recent form carries
  over. Wirtz's season xGI per 90 (0.46) is level with his prior; Mbeumo's
  (0.58) is still higher. Whether a recency weight should change this is the
  form-gate re-run in research-form-gates.md, not this note.

## Part 2 — what £1m in the bank is worth in EP6

### GW12 curve

`objective --gw 12` with the same inputs, bank raised. "Greedy reference"
takes only moves that pass the gate; "best single, any prior" ignores the
gate to show the raw value.

| Extra bank | Bank | Greedy reference gain (blend / prior) | Best single, any prior | EP6 per extra £m (gated) |
|---|---|---|---|---|
| +0.0 | 0.5 | 0 (bank the FT) | +1.012 Barnes → Groß | — |
| +0.5 | 1.0 | 0 | +1.012 | 0 |
| +1.0 | 1.5 | 0 | +1.155 Gomez → Groß | 0 |
| +1.3 | 1.8 | **+2.888 / +0.907** Barnes → Gibbs-White | +2.888 | 2.22 |
| +1.5 | 2.0 | +2.888 / +0.907 | +2.888 | 1.93 |
| +2.0 | 2.5 | +2.888 / +0.907 | +2.888 | 1.44 |
| +3.0 | 3.5 | +2.888 / +0.907 | +2.888 | 0.96 |

Scanned in £0.1 steps from 0.5 to 4.0: the curve is **flat with one step**.
Money is worth nothing until the bank reaches £1.8, where Barnes → Gibbs-White
(+2.888 / +0.907) becomes affordable and passes the free gate; nothing more is
unlocked up to £4.0, and a three-move greedy chain (ignoring the gate, prior
≥ 0) finds no second move at any bank level.

So at GW12 money is not binding in general, only at one threshold £1.3 away.
Wirtz's £0.3 leaves the bank at £0.8, still £1.0 short of the step: it buys
nothing within the horizon.

I also checked whether any cheap downgrade unlocks a passing upgrade: 153
single moves at GW12 lose at most 1.0 blend EP6 and free at least £0.3m (most
are Barnes to a cheaper bench midfielder). After each one, none leaves a
single follow-up move that passes the free gate. The one upgrade money
unlocks (Barnes → Gibbs-White) sells Barnes himself, so the money has to come
from elsewhere, and no other near-neutral sale frees £1.3. (Two-move pairs in
general are in research-value-pairs.md.)

### Earlier gameweeks (same method, GW3–12)

`objective --gw g --bank <STATE bank + extra>`, squad from gw{g−1}/final.md.
Caveats: before GW12 the selling prices are `now_cost` (unverified), and the
greedy reference is not always monotone in money (GW6 dips at +1.5).

| GW | Bank | FT | +0 | +0.5 | +1.0 | +1.5 | +2.0 | +3.0 |
|---|---|---|---|---|---|---|---|---|
| 3 | 1.0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 4 | 0.0 | 1 | 0 | 0 | 2.869 | 5.732 | 5.732 | 5.732 |
| 5 | 0.0 | 2 | 4.105 | 4.105 | 8.216 | 8.325 | 8.359 | 8.359 |
| 6 | 0.0 | 3 | 10.131 | 10.131 | 12.672 | 11.274 | 11.274 | 18.195 |
| 7 | 0.3 | 1 | 2.223 | 4.017 | 4.017 | 4.123 | 4.123 | 4.123 |
| 8 (wildcard) | 0.4 | 1 | 0 | 3.144 | 3.389 | 3.389 | 3.389 | 3.389 |
| 9 | 0.0 | 2 | 0 | 0 | 0 | 0 | 0 | 2.035 |
| 10 | 0.1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 11 | 0.1 | 3 | 2.374 | 2.374 | 2.374 | 2.374 | 2.374 | 2.374 |
| 12 | 0.5 | 3 | 0 | 0 | 0 | 2.888 | 2.888 | 2.888 |

Gain added by the extra money (column minus the +0 column):

| Extra | GWs where it added anything | Mean EP6 added | Per £m |
|---|---|---|---|
| +£0.5 | 2 of 10 (GW7, GW8) | 0.49 | 1.0 |
| +£1.0 | 5 of 10 (GW4–8) | 1.47 | 1.5 |
| +£3.0 | 7 of 10 | 2.83 | 0.94 |

Reading: money was valuable early in the season (GW4–8, about 2–4 EP6 per
£m) and has been close to worthless since GW9, apart from the GW12 step. An
average of roughly **1 EP6 per £m** is fair over the season, but it arrives in
lumps: a small sum is worth nothing in most weeks and a lot in the week it
crosses a price gap.

### Limits of this estimate

- Money banked now is spent later. The curve measures what the money would
  buy at this deadline; its real value is what it buys at the deadline when
  it is used, against prices and EP that do not exist yet.
- The 6-GW horizon undervalues money that is held for a long time: an upgrade
  made at GW18 pays out over GW18–38, which no single EP6 reading sees.
- Squad value also moves with price changes. A held player whose price falls
  below his purchase price loses selling value one-for-one (Mbeumo was bought
  at 8.0 and now sells for 7.8); a rise only earns half. This is a statement
  about money only, never evidence about how a player will play.
- The greedy reference is a heuristic; a full search (the planned MILP) could
  find money-dependent plans the greedy misses.

## Proposed rule (for triage, not implemented)

A straight linear credit (for example 1 EP6 per £m freed) is not supported:
the curve is a step function, and a linear credit would pay Wirtz's £0.3m
about +0.3 EP6 for money that buys nothing. Two rules the data does support:

1. **Cap rule — don't waste a free transfer that would expire.** When the
   free transfer would otherwise be lost at the cap of 5, a free move passes
   when its blend EP6 change is ≥ −0.5 and its prior-only change is ≥ −0.5
   and it frees ≥ £0.5m. Reasoning: at the cap the free transfer has no option
   value, so the 2.0 bar (which prices that option) no longer applies; 0.5 is
   the band `objective` already treats as a near tie (NEAR_TIE_MOVE), and
   £0.5m at the season-average ~1 EP6 per £m roughly covers a 0.5 EP6 loss.
   Prefer, among passing moves, the one with the highest blend change, then
   the most money freed.
2. **Unlock credit — value money only when it reaches a named move.** A move
   that frees money may count its freed money only if, at the new bank,
   `objective` shows a move that passes the free gate and did not pass
   before. The pair is then judged together against the existing gates. This
   needs one new `objective` output: the smallest extra bank at which a new
   move passes the free gate, and that move (at GW12: +£1.3m, Barnes →
   Gibbs-White +2.888 / +0.907). It overlaps with the two-move study in
   research-value-pairs.md, which should take precedence on pair gates.

How to backtest on GW2–12:

- The cap rule cannot be tested on past decisions: free transfers never
  reached 5 in GW2–12 (the most banked was 4, at GW13), so it would never have
  fired. It is first relevant at GW14 if no transfer is made at GW13.
- A counterfactual test is possible: for each GW g from 3 to 11, list the
  single moves with blend ≥ −0.5, prior-only ≥ −0.5 and £0.5m or more freed
  (from `objective --gw g`); score each one's realised points against the
  player sold over GW g..g+5 with `actuals`; and for each later GW h ≤ g+5
  rerun `objective --gw h --bank <bank + freed>` to see whether the money
  would have made a gate-passing move affordable that the actual squad could
  not make. Report how many money-freeing moves turned into an upgrade, and
  their realised points net of the downgrade. The rule earns its place only if
  that net is positive across rounds.

## Verdict

- **(a) Current rule: no.** Mbeumo → Wirtz loses 2.235 EP6 on blend and 0.557
  on prior-only; both fail the free gate, and the reverse move would pass it.
  On GW13 data the horizon shifts one week (GW12 drops, GW18 enters); over the
  five gameweeks they share (GW13–17) Wirtz still trails by 1.38 blend EP6, so
  the answer is unlikely to change. This needs confirming on the GW13
  players files.
- **(b) Proposed rule: no.** The blend loss (−2.2) is far outside the −0.5
  band; it frees £0.3m, below £0.5m; and GW13 is not a cap week (4 free
  transfers then, 5 at GW14, so none is lost). Under the unlock credit the
  £0.3m leaves the bank at £0.8m, £1.0m short of the only money-dependent
  upgrade the objective finds. Even at the best rate seen this season (about
  6 EP6 per £m, the GW8 wildcard week) £0.3m would be worth ~1.9, still short
  of the 2.2 lost.
- Wirtz's rise is partly real (more chances created) and partly returns
  above expectation; Mbeumo's underlying output has fallen. The model's
  season-long rates still rank Mbeumo higher, and the gates give no reason to
  trust a six-match window over them. If Wirtz is wanted, the better-fitting
  sale is Barnes (Barnes → Wirtz: +0.577 / +1.208), which needs a bank of £1.5m
  and still would not pass the 2.0 bar.
