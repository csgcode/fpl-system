# Research: does recent form predict the next round better than the EP model?

Written 2026-11-27. No model
setting, analysis input, decision or retro file was changed. Evidence is
underlying match data and prediction errors only; no price, ownership or
transfer figures were used.

## Question

Earlier gate records (rounds up to GW7) found no evidence that a player in
rising form scores more than the EP model already predicts. This repeats the
same two tests on every completed round now available (GW1–11):

1. **Persistence** (`fpl persistence`): when a player's recent predictions
   were too low (or too high), is his next prediction also too low (or too
   high)? A positive slope would mean the model misses form.
2. **Recency** (`fpl backtest`): would the model predict better if it gave
   recent matches more weight than older ones (`half_life_matches`), with or
   without adjusting xG and xA for the opponent (`opponent_adjust`)?

## Settings

Same settings as the existing records, wider round range.

| Test | Command (all `--gw 12`) | Rounds | New record |
|---|---|---|---|
| Persistence | `persistence --window 3 --min-starts 2` (windows 1 and 2 print as sensitivity) | ledgers 1–11, targets 4–11 | `data/model/gates/persistence-gw11.json` |
| Persistence, window 4 | `persistence --window 4 --min-starts 2` | ledgers 1–11 | not recorded (sensitivity only) |
| Recency | `backtest --rounds 3-11 --sweep half_life_matches=none,2,3,4,6 --sweep opponent_adjust=false,true --cv` | 3–11 | `data/model/gates/recency-gw11.json` |
| Recency weighting only | `backtest --rounds 3-11 --sweep half_life_matches=none,1,2,3,4,6 --cv` | 3–11 | `data/model/gates/recency-halflife-gw11.json` |

- Rounds 3–11 is the widest range the backtest accepts: §8 starts at round 3
  because GW1–2 EP was computed by hand, so there is no code prediction to
  re-score. No round refused; every judged player had match history. Line
  counts matched the calibration ledgers in every round (Δn 0).
- The third test drops `opponent_adjust` so that only the "weight recent
  matches more" part is judged, and adds a half-life of 1 match, the
  strongest form weighting the setting allows, to give form its best chance.
- The existing `persistence` and `recency` records were not touched.

## Results

### Persistence: slope of next-round error on recent mean error

Slope 0 means recent errors say nothing about the next one; 1 would mean they
carry over in full. CI is clustered by player.

| Window (rounds) | Min starts | GW1–7 n | GW1–7 slope [CI] | GW1–11 n | GW1–11 slope [CI] | Significant? |
|---|---|---|---|---|---|---|
| 1 | 1 | 1098 | +0.007 [−0.046, +0.060] | 1817 | +0.026 [−0.015, +0.066] | no |
| 2 | 2 | 805 | +0.018 [−0.083, +0.119] | 1417 | +0.017 [−0.051, +0.085] | no |
| 3 (recorded) | 2 | 711 | +0.034 [−0.095, +0.162] | 1390 | +0.036 [−0.047, +0.119] | no |
| 4 | 2 | — | — | 1260 | +0.007 [−0.079, +0.092] | no |

By position (window 3, GW1–11): DEF +0.103 [−0.022, +0.227], FWD +0.141
[−0.137, +0.419], GKP −0.040 [−0.339, +0.258], MID −0.058 [−0.191, +0.074].
One of the sixteen position-by-window cells has a lower bound above 0: DEF at
window 1, +0.074 [+0.003, +0.144]. With sixteen cells, about one is expected
to cross by chance, and the same DEF slope is not significant at windows 2, 3
or 4, so this is not read as a signal.

### Recency: backtest gate (§8)

ΔMAE is the change in mean absolute error per player-round against the
current model; negative is better.

| Gate | Rounds | n | LORO pick | ΔMAE [CI] | Bias | Round wins | Verdict |
|---|---|---|---|---|---|---|---|
| `recency` (old) | 3–7 | 2127 | half-life none, opponent adjust on | +0.0007 [−0.001, +0.002] | +0.183→+0.185 | 3/5 | FAIL |
| `recency-gw11` | 3–11 | 4008 | half-life 2, opponent adjust on | −0.0016 [−0.004, +0.001] | +0.195→+0.199 | 6/9 | FAIL |
| `recency-halflife-gw11` | 3–11 | 4008 | half-life 1 | −0.0010 [−0.005, +0.003] | +0.195→+0.199 | 6/9 | FAIL |

Per-round ΔMAE, `recency-gw11`: 3 +0.0002, 4 −0.0020, 5 −0.0031,
6 +0.0004, 7 +0.0062, 8 −0.0054, 9 −0.0045, 10 −0.0017, 11 −0.0038.

Per-position ΔMAE, `recency-gw11`: GKP −0.0004, DEF −0.0031, MID −0.0002,
FWD −0.0033.

Baseline for context (rounds 3–11, current model): n 4008, bias +0.195,
MAE 1.577.

### Verdict against the five §8 rules

| Rule | Needs | `recency-gw11` | `recency-halflife-gw11` |
|---|---|---|---|
| 1 ci | CI upper < 0 | +0.001: fail | +0.003: fail |
| 2 bias | \|bias\| ≤ 0.195 + 0.05 | 0.199: pass | 0.199: pass |
| 3 position | every position ΔMAE ≤ +0.02 | pass | pass |
| 4 effect | ΔMAE ≤ −0.01 | −0.0016: fail | −0.0010: fail |
| 5 rounds | wins ≥ 8 of 9 | 6: fail | 6: fail |

Both variants fail three of the five rules. Persistence is not significant at
any window.

## What changed with more rounds

- With almost twice the data, the persistence intervals narrowed (window 3:
  width 0.26 → 0.17) and stayed centred near 0. At the upper bound, at most
  about 12% of a player's recent over- or under-performance carries into his
  next round; the best estimate is about 3–4%.
- The recency sweep now prefers weighting recent matches (every held-out round
  picked half-life 2, or 1 when allowed), where at GW7 it did not. The gain is
  real in direction but small: −0.0016 points per player-round, about a sixth
  of the smallest change the gate counts as worth shipping, and three of nine
  rounds got worse.

Side check, not recorded: the same backtest with a smaller prior weight
(`blend_k` 300 instead of 600, i.e. trusting this season's matches sooner)
gives ΔMAE −0.0040 [−0.006, −0.002], 8 of 9 round wins, failing only rule 4
(effect). That is a larger and more consistent gain than any recency
weighting, but still below the shipping threshold, as the existing
`prior-weight` gate found at GW7.

## Recommendation

No: a player's rising form does not predict his next points better than the
current EP model on GW1–11, so no form or recency term should be switched on.

Cautions:
- The GW1–2 ledgers score EP the analyst computed by hand; the persistence
  test pools them with code-computed rounds (§10).
- `persistence-gw11`, `recency-gw11` and `recency-halflife-gw11` were
  recorded with `--record` outside the manifest, so `gates --render` would
  add them to the §8 table; the table was not re-rendered here.
