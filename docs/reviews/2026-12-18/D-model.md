# Stream D — EP model and inputs audit (rounds 1–15, written 2026-12-18)

Sources: calibration ledgers data/retro/gw1–15-calibration.json, players/inputs files under data/analysis/, pre-deadline bootstraps, event-live snapshots, and read-only backtest runs on rounds 3–15 (5,981 player-rounds). GW16 is not scored yet. Repo untouched.

Detail files:
- /private/tmp/claude-501/s/935378556514/scratchpad/review/D/w1-accuracy.md: accuracy, start-probability calibration, p4, hauls, overrides, club blind spots
- /private/tmp/claude-501/s/935378556514/scratchpad/review/D/w2-ranking.md: ranking against baselines, top scorers, captaincy, breakout lag
- /private/tmp/claude-501/s/935378556514/scratchpad/review/D/w3-model.md: formula audit, unused signal, gate critique, variant runs (per-player lines in w3/all.csv)
- /private/tmp/claude-501/s/935378556514/scratchpad/review/D/w4-inputs.md: what the analysts' overrides and p_start are worth

Sign convention in this file: bias = predicted − actual (negative = under-prediction). The ledgers use the opposite sign.

## Verdict

EP is better than every simple baseline at picking a team, but it cannot tell nailed starters apart. Almost all its ranking power comes from knowing who will play. Among likely starters its rank correlation with points is 0.19, and within each round's top 50 its predictions spread 0.50 points (SD) against 3.64 actual, so the model treats the players who matter as interchangeable. It reacts 3–4 rounds late to breakout players. Every downstream decision uses the mean only, so no part of the system chases hauls. The backtest gate judges models on mean absolute error over ~460 mostly fringe players. That measure rewards shading predictions down, and it cannot detect improvements among the top 50. So the model has stayed frozen at its pre-backtest constants, and the one variant that passes the gate makes the model worse by squared error.

## 1. Accuracy (GW3–15, code predictions)

| Slice | n | bias | MAE | Spearman |
|---|---|---|---|---|
| All lines | 5981 | −0.19 | 1.53 | 0.63 |
| GKP / DEF / MID / FWD | 484 / 2171 / 2708 / 618 | −0.10 / −0.09 / −0.23 / −0.42 | 1.31 / 1.62 / 1.45 / 1.72 | 0.77 / 0.59 / 0.63 / 0.66 |
| Players who started | ~45% of lines | −0.83 | 2.41 | 0.12 |
| p_start ≥ 0.8 and price ≥ £6.5m | 319 | — | 3.09 | 0.11 |
| Price ≥ £10.0m | 30 | over-predicted | 3.96 | 0.19 |

- Non-starters are 55% of lines but only 27% of the absolute error. The pooled MAE and Spearman are flattered by the start/no-start split.
- Spearman falls with price: 0.64 (<£5.0m), 0.58, 0.48, 0.39 (£8.0–9.9m), 0.19 (≥£10.0m).
- Calibrated: home vs away (both −0.19); club-strength terciles (−0.13 / −0.24 / −0.17).
- Club blind spots (bias per start): BHA −2.0, HUL −1.9, ARS, BRE and LEE about −1.2 to −1.3; MUN +0.16. The most under-predicted players are BHA and HUL defenders and keepers (Vuskovic −2.7 a round, De Cuyper, Verbruggen, Groß, Ajayi, Tzolakis). The most over-predicted is the MUN defence. Clean-sheet and defence ratings adjust too slowly.

### Start probability

The analyst's p_start is well calibrated:

| p_start bucket | mean p_start | observed start rate | n |
|---|---|---|---|
| 0.8–0.9 | 0.852 | 0.813 | 706 |
| 0.9–0.95 | 0.922 | 0.925 | 965 |
| ≥ 0.95 | 0.950 | 0.953 | 571 |

It beats every mechanical rule (start Brier: analyst 0.112, last-3 starts 0.136, decayed last-6 0.125). The exception is injured players. 69 lines gave a p_start above 0 to players whose pre-deadline bootstrap said status `i` with a 0% chance. None started; their predicted EP summed to 39.6 against 10 actual points. I verified this on GW14: Palacios was given p_start 0.9 with news "Unknown return date", and McAtee 0.7.

## 2. Ranking power against simple baselines

Spearman among likely starters (p_start ≥ 0.8), mean of the per-round values, GW3–15:

| | EP | ppg | form | last-4 | FPL ep_next | price | season total |
|---|---|---|---|---|---|---|---|
| ALL | **0.190** | 0.130 | 0.129 | 0.124 | 0.132 | 0.106 | 0.138 |
| GKP | 0.054 | 0.158 | 0.097 | 0.139 | 0.097 | 0.055 | **0.164** |
| DEF | **0.205** | 0.139 | 0.164 | 0.162 | 0.165 | 0.099 | 0.136 |
| MID | **0.178** | 0.086 | 0.077 | 0.048 | 0.081 | 0.088 | 0.110 |
| FWD | 0.196 | **0.215** | 0.202 | 0.197 | 0.204 | 0.119 | 0.199 |

Points captured by picking 1 GKP, 4 DEF, 4 MID and 2 FWD by each score, GW3–15:

| Score | Points | % of best possible (1712) | Rounds EP won/lost | Sign-test p |
|---|---|---|---|---|
| **EP** | **706** | **41%** | — | — |
| season total | 576 | 34% | 9/4 | 0.27 |
| FPL ep_next | 569 | 33% | 9/4 | 0.27 |
| last-4 | 557 | 33% | 10/3 | 0.09 |
| form | 546 | 32% | 10/3 | 0.09 |
| price | 533 | 31% | 12/1 | 0.003 |
| random likely starters | 502 | 29% | 11/2 | 0.02 |
| ppg | 491 | 29% | 10/3 | 0.09 |

- With outfield players capped at £7.0m: EP 679, best baseline 572 (ep_next).
- **Plain verdict:** EP beats the baselines by 130–215 points over 13 rounds, roughly 10–16 points per round on an 11-man pick. Every bootstrap CI excludes 0, but against the strongest baselines the round-by-round sign test is not significant. EP does not beat the simple baselines at goalkeeper.
- Top scorers: only 23% of each round's top-10 DEF and 19% of its top-10 MID were in EP's position top 10 (median EP rank 34 and 41). FPL's ep_next does no better. FWD median rank 12, GKP 10. Players missing from the analysts' pool are rare (≤2%), so coverage is not the problem.

### Captaincy (GW3–15, un-doubled)

| Choice | Points |
|---|---|
| EP top-1 | 88 |
| price top-1 | 86 |
| FPL ep_next | 60 |
| form / ppg | 56 / 49 |
| best of EP top-3 (perfect hindsight) | 119 |
| best of EP top-5 (perfect hindsight) | 137 |
| best possible | 208 |

- EP's top-1 is Haaland in 11 of 15 rounds: in effect "captain Haaland", worth about the same as "captain the most expensive player".
- The round's best captain had median EP rank 34 and was in EP's top 3 in only 2 of 13 rounds.

## 3. Tails: hauls and the p4 / returns5 columns

- EP does concentrate hauls (actual ≥ 10). EP's top 10% each round holds 37% of hauls, a 10.6% haul rate against a 2.9% base rate; the top 20% holds 59%.
- p4 (chance of 4+ points) is over-confident at the top: top-decile mean 0.55 against 0.39 observed (0.62 against 0.44 among starters).
- Among starters p4 has no discrimination (AUC 0.547; EP 0.543), and its Brier score loses to the position base rate (0.242 against 0.227).
- p4's top-20 lists match EP's except at MID, where EP's list catches more hauls (18 against 14). returns5 (AUC 0.70; 0.55 among starters) is worse than p4.
- Downstream uses the mean only. Captain choice, the transfer bar, objective and the chip verdicts read mean EP (objective.py:360, 397, 943; chips.py; transfer_bar.py). p4 is used only to break near ties between transfers, at GKP and FWD. There is no ceiling term, no P(≥10), and no Triple Captain verdict in code. **Nothing in the system targets 90+ weeks.**

## 4. Responsiveness

18 breakout players were detected: outside their position's top 15 over GW1–4, later in its top 10 for 4 or more rounds running.

| | EP | FPL ep_next | form |
|---|---|---|---|
| mean lag to position top-10 (rounds) | 4.2 | 2.6 | 2.8 |
| median lag | 3.5 | — | — |
| never ranked top-10 | 3 (Neto, O.Dango, Emegha) | 0 | 0 |

- The worst lags are new starters and role changes: Manzambi 9 rounds (51 points scored during the lag), Rudoni 7 (43), Ayari 7 (37), Neto never (59).
- EP was faster only for defenders who already played full minutes (Hill, Silva, Muharemović, Van Hecke) and for Delap.
- The cause is the prior weight: w_prior = 600/(600 + current minutes), so a player with 360 minutes still carries 62% prior weight (docs/ep-model.md line 145).
- The half-life-3 override went live in GW15, too recently to judge. On rounds 3–15, the leave-one-round-out sweep picks equal match weights in 11 of 13 folds; the effect is neutral either way.

## 5. Analyst inputs

| Input | Rows touched | Effect | Verdict |
|---|---|---|---|
| Rate overrides (92% `attack_mult` cuts of 0.65–0.85 on players with no PL history or at promoted clubs) | 921 of 5981 (15%), mean ΔEP 0.087 | MAE on those rows 1.394 → 1.368 (CI excludes 0, 12 of 13 rounds); Spearman 0.560 → 0.561; under-prediction widens (bias −0.23 → −0.31) | Helps absolute error only because absolute error rewards predicting low. The starters in these groups are already under-predicted by 0.5–1.1 points per start, and removing the cuts improves their squared error by 0.07–0.12. The cuts never expire and apply to this season's observed xG too. |
| Analyst p_start | all rows | Start Brier 0.112, against 0.125–0.136 for mechanical rules; EP MAE 3% better than last-3 starts | Adds real value |
| p_start > 0 for injured players (status `i`, 0% chance) | 69 lines | Setting them to 0 cuts pool MAE by 0.0056 (−0.48 per line, 12 of 12 rounds), more than all the rate overrides together | Cheapest fix on the list |

Guessed constants with no data fitted behind them (20-row table in w3 § A): the P60 table, the DefCon P_map anchors, bonus_adjust, pen_save_tail, the fallback table, the blend K of 600 with its 0.2 floor, the prior shrink K of 450, and the bonus shrink k. The base goal rate (1.54 home / 1.33 away) is 6.3% below this season's league xG (3.05 per match, against the model's 2.87), so clean-sheet chances are too high for every club. Unverified by me.

## 6. Missing signal

| Signal | In the model? | Data already collected? | Likely size |
|---|---|---|---|
| Bonus depends on the fixture | No: a constant per start (ep.py:925) | Yes: event-live bonus, goals, clean sheets. Verified: keepers 1.01 bonus with a clean sheet against about 0 without; forwards 1.54 with a goal or assist | Large for spreading the top 50 and for captaincy |
| Penalty and set-piece takers | No: `penalties_order` and the set-piece orders are parsed but unused (models.py:130–132, 431) | Yes: bootstrap | +0.35–0.45 points per match for a new main penalty taker |
| Substitute appearances, minutes beyond p_start | No (v1 simplification) | Yes: season store | Mostly fringe players; minutes per start is distorted |
| Opponent weakness by position (e.g. leaky on the flanks) | No: club-level attack and defence ratings only | Partly: per-player per-match xG/xA with opponent in the store | Unknown; needs work to test |
| Fixture congestion, European rotation | No | No: there is no European fixture data | Feeds p_start; the analysts cover it in prose |
| DefCon | Yes: hit probability with guessed anchors | Yes | Already present |
| Manager or tactical changes | Only through analyst notes | No structured data | Unknown |
| Club defensive over- or under-performance (BHA, HUL, MUN) | Club ratings only, which adjust slowly | Yes | Bias of about 1–2 points per start for those clubs |

## 7. The gate process (docs/ep-model.md §8)

| Gate | Rounds | ΔMAE | CI | Rounds won | Failed on |
|---|---|---|---|---|---|
| prior-weight (blend_k 300) | 3–7 / 3–11 | −0.0043 / −0.0040 | both exclude 0 | 5/5, 8/9 | **effect only** (narrow) |
| finishing (k=1) | 3–7 / 3–11 | −0.0026 / −0.0016 | includes 0 | 4/5, 6/9 | CI, effect |
| recency (half-life 2, opponent-adjust) | 3–11 | −0.0016 | includes 0 | 6/9 | CI, effect, rounds |
| recency-halflife (half-life 1) | 3–11 | −0.0010 | includes 0 | 6/9 | CI, effect, rounds |
| no-history-k (150) | 3–11 | −0.0015 | upper +0.000 | 7/9 | CI, effect, rounds |
| saves-club | 3–7 | −0.0003 | includes 0 | 4/5 | CI, effect |
| saves-adjust, effective-minutes | 3–11 | 0 / +0.0001 | — | 0–2/9 | everything; effective-minutes was never really tested (no half-life at the time) |
| drop-promoted, drop-no-history (policy) | 3–11 | +0.0020 / +0.0023 | above 0 | 1–2/9 | worse by absolute error |
| half_life 3 | — | −0.0007 | — | — | shipped by owner override |

Why the gate is the wrong instrument:

1. **The wrong loss.** EP is a mean, but absolute error rewards the median, which for skewed points sits below the mean. Cutting DefCon hit probabilities by 40% passes all five rules (ΔMAE −0.0121, 13 of 13 rounds) while squared error and bias get worse. blend_k 300, the "closest miss", is worse on squared error (+0.0143, CI excludes 0).
2. **The wrong population.** 42% of lines are predicted below 1.0. To move the whole-pool ΔMAE by −0.01, a change touching only the top 50 would have to cut their error by 0.09 points (3%); nothing tested comes close. blend_k 300 improves the pool but worsens the top 50 (won 2 of 13 rounds). effective-minutes does the reverse: worse on the pool, better on the top 50 (−0.0093, 11 of 13).
3. **The rounds rule gets stricter as data grows.** "Win M−1 of M rounds" gives a real −0.01 effect on the top 50 about a 9% chance of passing at M = 13.
4. **Blocked at round 13.** Commit b1b830b saved make-transfers' send-time bootstrap over gw13's decision-time copy, so the drift check refuses round 13. The GW19 gate run will refuse until that copy is restored. Verified in git log.

## 8. Ranked model changes

| # | Change | Evidence | Expected effect (how estimated) | Effort | Backtest on disk? |
|---|---|---|---|---|---|
| 1 | Code rule: status i/s/u/n or 0% chance → p_start 0, unless the kickoff dates show him back for GW N (`players --kickoffs` back_gw) | W4: 69 lines, 39.6 EP for 10 points | Pool MAE −0.0056, 12 of 12 rounds (in-memory counterfactual) | S | Yes |
| 2 | Re-base the gate: squared error (or bias plus squared error) on a pre-match decision slice (top 50 by EP, or p_start ≥ 0.8 and price ≥ £6.5m), plus a rank or top-k capture metric; replace the rounds rule with the CI | W3 § D; the DefCon −40% artifact | Unblocks every change below; nothing can pass today without it | M | Yes: `GATE_*` constants in backtest.py |
| 3 | Restore gw13's decision-time bootstrap from the decision commit | Drift check refuses round 13 | Needed for any gate run on rounds ≥ 13 | S | — |
| 4 | Faster adaptation: turn on `blend_on_effective_minutes` and raise the prior shrink K from 450 to 900 (make it a ModelConfig field); test a lower blend K on the decision slice | Lag of 4.2 rounds; points lost in the lag of 37–59 per breakout | Squared error −0.0108 overall (CI −0.020 to −0.002), −0.045 on the top 50 (CI includes 0) (in-memory) | S | Yes |
| 5 | `attack_mult` on the prior only, or expiring after N starts (new field `attack_mult_prior_only`) | Group starters under-predicted by 0.5–1.1 per start | Squared error −0.07 to −0.12 per affected starter (in-memory) | S spec / M code | Yes (`--inputs-policy`, plus new code) |
| 6 | Fixture-dependent bonus from expected goals plus assists and clean-sheet chance (field `bonus_model`) | Verified conditional bonus means | Widens the top-50 spread; most help to captaincy. Size not estimated | M | Yes (season store) |
| 7 | Penalty-taker term from `penalties_order` | Parsed but unused | +0.35–0.45 points per match for the taker (W3's estimate) | M | Partly: penalty xG cannot be separated from history in the data collected |
| 8 | Ceiling: P(≥10) column, calibrated as p4 was; captain and Triple Captain rules that weigh ceiling among the EP top 3; Triple Captain verdict in chips.py | Best of EP top-3 is 119 against 88 for top-1, an upper bound of 31 points over 13 rounds; p4 adds nothing at the top | Not estimated; needs a calibration record first | S/M | Calibration yes; decision value only by replay |
| 9 | Refit the base goal rate from league xG | 6.3% gap | Clean-sheet chance −0.02 per match for every club | S | Only by re-rating fixtures into a scratch folder |
| 10 | Investigate why club defence ratings lag (BHA, HUL, MUN) | W1 club bias | 1–2 points per start for those clubs' defenders | M | Yes |
| 11 | Substitute-appearance term; minutes per start from starts only | v1 simplification | Small, mostly fringe | M | Yes |
| 12 | Do not ship blend_k 300 or the finishing multiplier | Both worse on the top 50 by both error measures | — | — | Done |
| 13 | Reconsider half-life 3 against equal weights | Leave-one-round-out picks equal weights in 11 of 13 folds; neutral | ~0 | S | Yes |

## What is unverified

- I reproduced the top-50 spread, the bonus conditional means, the injured-p_start lines on GW14, the gw13 bootstrap overwrite, and EP's captain total and likely-starter Spearman (88 points, about 0.19). I did not reproduce W3's or W4's in-memory variant numbers (squared-error deltas, DefCon −40%, base goal rate, the mechanical-p_start comparisons).
- No change has an estimate of its effect on season points; every effect above is a prediction-error delta. Only items 1, 4 and 5 have counterfactual numbers.
- 13 scored rounds; the analysts' p_start is held fixed in every variant; GW1–2 predictions were hand-made; p4 and returns5 exist only for GW9–15; GW16 is not yet scored.
