# GW18 squad proposal (weekly cycle, first run)

Scored with `uv run python -m fpl objective --gw 18 --sell-file data/executor/gw18/sell-prices.json` (model 818bf3ed). Every EP figure below is copied from its output. Deadline 2026-12-29 18:00 UTC.

## Decision

- Transfers: none. No hit. Bank stays £0.5m.
- Free transfers: 3 held (sell file, matching the GW17 forecast), none used, 4 carried into GW19.
- Captain Haaland, vice Calvert-Lewin. Chip: none.
- XI 4-4-2: Trafford; Silva, Hill, Gabriel, Justin; Wirtz, Gibbs-White, Groß, Barnes; Haaland, Calvert-Lewin. Bench: Kinsky, De Cuyper, Gomez, Barry.
- Predicted GW18 points (XI + captain): 57.964 (`objective`'s 58.090 less the C20 swap, De Cuyper 4.208 → Justin 4.082).
- `objective --moves none` verdict: PASS. Banking is the greedy reference (`reference (greedy): bank — no move passes its gate`).

Three things for the reviewer to weigh:

1. **A two-move plan scores adj +7.361 / +4.045 and is not proposed.** `objective` recommends Gabriel → Van Hecke, Barry → Isak (`plan rule: PASS`, net +4.361), but its `verdict:` is FAIL, because Gabriel → Van Hecke only pays for Isak and loses on its own (adj −0.435 / −3.142). The `plan door:` line is CLOSED, so the verdict decides and the plan is banked. See "Plan search".
2. **`--moves none` prints `plan rule: FAIL` beside `verdict: PASS`.** The plan rule fails banking because the recommended plan exists. The spec allows a failing-verdict plan only through an OPEN door; `recommended plan:` and `plan rule: PASS` alone allow nothing.
3. **C20 starts Justin for De Cuyper at a cost of 0.126 EP, and C8 puts Gomez ahead of Barry on the bench.** See "XI" and "Bench".

## Money and free transfers

From the sell file data/executor/gw18/sell-prices.json (auth PASS, `my-team` read 2026-12-29 14:29 UTC), passed to every `objective` call as `--sell-file`; no price was copied by hand. `objective` prints:

`sell basis: relayed (Σ sell 100.2 + bank 0.5 = 100.7); sell file data/executor/gw18/sell-prices.json (my-team read 2026-12-29 14:29 UTC, free transfers 3)`

- Budget £100.7m = selling prices £100.2m + bank £0.5m. The GW17 STATE carried £100.6m; the sell file is £0.1m higher on selling prices.
- Free transfers: the sell file reads 3, the same as the GW17 forecast (`free_transfers_banked: 3`).
- Bank £0.5m, at the spec's ceiling of £0.5m.

## objective output (final run, `--moves none`, verbatim)

```
objective gw18 — horizon GW18–GW23; squad from data/decisions/gw17/final.md
week weights: GW18 1.112, GW19 1.083, GW20 1.020, GW21 1.004, GW22 0.898, GW23 0.883 (sum 6), fitted on rounds 1-17 for GW18 — every gain, bar check, drop and bench charge over the horizon is weighed; the XI, captain, bench, free hit and chip readings of one gameweek are not
sell basis: relayed (Σ sell 100.2 + bank 0.5 = 100.7); sell file data/executor/gw18/sell-prices.json (my-team read 2026-12-29 14:29 UTC, free transfers 3)
transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), sold_own_form 0.0 (tracked), sold_club_form 0.0 (tracked), sold_points_form 0.0 (tracked), bought_form 0.0 (tracked), bought_club_form 0.0 (tracked), bought_points_form 0.0 (tracked)
  ft_held: 3 free transfers held (≥ 3)
baseline: blend 351.207 prior 321.417
legal single moves: 1639 (pool 439); top 10 by blend net of the band-low drop (raw blend | raw prior | drop | adj blend / prior):
  1 | Justin → Andersen | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.0 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.26 < 0) | n/a: bought_form
  2 | Justin → Robinson | +0.000 | -2.486 | drop -1.125 | adj +1.125 / -1.361 | bank 0.7 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.24 < 0)
  3 | Justin → J.Cuenca | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.6 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.26 < 0) | n/a: bought_form
  4 | Justin → Tete | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.6 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.26 < 0)
  5 | Justin → Bassey | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.5 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.26 < 0)
  6 | Justin → Castagne | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.5 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.26 < 0)
  7 | Justin → Lewis | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.8 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.26 < 0) | n/a: bought_form
      bought_club_form: Lewis's club MCI xG for − against +1.56 per match over GW15–GW17 (3 matches) ≥ +0.50
  8 | Justin → Vitor Reis | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.6 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.26 < 0) | n/a: bought_form
      bought_club_form: Vitor Reis's club MCI xG for − against +1.56 per match over GW15–GW17 (3 matches) ≥ +0.50
  9 | Justin → De Ligt | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.1 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.26 < 0) | n/a: bought_form
      bought_club_form: De Ligt's club MUN xG for − against +0.70 per match over GW15–GW17 (3 matches) ≥ +0.50
  10 | Justin → Dalot | +0.000 | -2.510 | drop -1.125 | adj +1.125 / -1.385 | bank 0.4 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.26 < 0)
      bought_club_form: Dalot's club MUN xG for − against +0.70 per match over GW15–GW17 (3 matches) ≥ +0.50
plan: none — blend +0.000 prior +0.000; drop 0.000, adj blend +0.000 prior +0.000; bank 0.5; transfers 0 (free 3, hits 0); FT next 4
after plan, best single: Justin → Andersen +0.000 / -2.510, drop -1.125, adj +1.125 / -1.385 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.26 < 0); n/a: bought_form
reference (greedy): bank — no move passes its gate
tie-break move: none within 0.5
tie-break: none in band
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | Barry → Isak + Gabriel → Van Hecke | +6.172 | +2.856 | drop -1.189 | adj +7.361 / +4.045 | bank 0.1 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_club_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0)
      sold_own_form: Barry xG+xA/90 0.29 over GW15–GW17 (242 min) v model 0.50: ratio 0.58 < 0.6
      sold_club_form: Barry's club EVE xG for − against -0.94 per match over GW15–GW17 (3 matches) ≤ -0.50
      sold_points_form: Barry actual − EP -2.18 a round over GW15–GW17 ≤ -1.00
      bought_club_form: Isak's club LIV xG for − against +1.00 per match over GW15–GW17 (3 matches) ≥ +0.50
      sold_points_form: Gabriel actual − EP -2.33 a round over GW15–GW17 ≤ -1.00
  2 | Wirtz → B.Fernandes + Gabriel → Van Hecke | +4.143 | +1.708 | drop -1.335 | adj +5.479 / +3.043 | bank 0.0 | bars 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0)
      sold_points_form: Wirtz actual − EP -1.20 a round over GW15–GW17 ≤ -1.00
      bought_club_form: B.Fernandes's club MUN xG for − against +0.70 per match over GW15–GW17 (3 matches) ≥ +0.50
      bought_points_form: B.Fernandes actual − EP +2.70 a round over GW15–GW17 ≥ +1.00
      sold_points_form: Gabriel actual − EP -2.33 a round over GW15–GW17 ≤ -1.00
  3 | Barry → Isak + Wirtz → Reed | +5.154 | +3.655 | drop -0.146 | adj +5.300 / +3.801 | bank 0.9 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_club_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0)
      sold_own_form: Barry xG+xA/90 0.29 over GW15–GW17 (242 min) v model 0.50: ratio 0.58 < 0.6
      sold_club_form: Barry's club EVE xG for − against -0.94 per match over GW15–GW17 (3 matches) ≤ -0.50
      sold_points_form: Barry actual − EP -2.18 a round over GW15–GW17 ≤ -1.00
      bought_club_form: Isak's club LIV xG for − against +1.00 per match over GW15–GW17 (3 matches) ≥ +0.50
      sold_points_form: Wirtz actual − EP -1.20 a round over GW15–GW17 ≤ -1.00
  4 | Gomez → B.Fernandes + Haaland → Isak | +5.023 | +6.404 | drop 0.000 | adj +5.023 / +6.404 | bank 0.4 | bars 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, bought_club_form 0.0)
      bought_club_form: B.Fernandes's club MUN xG for − against +0.70 per match over GW15–GW17 (3 matches) ≥ +0.50
      bought_points_form: B.Fernandes actual − EP +2.70 a round over GW15–GW17 ≥ +1.00
      bought_club_form: Isak's club LIV xG for − against +1.00 per match over GW15–GW17 (3 matches) ≥ +0.50
  5 | Gomez → Szoboszlai + Wirtz → Maddison | +3.543 | +2.763 | drop 0.008 | adj +3.535 / +2.755 | bank 0.4 | bars 1.5 (ft_held 0.0, bought_club_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0)
      bought_club_form: Szoboszlai's club LIV xG for − against +1.00 per match over GW15–GW17 (3 matches) ≥ +0.50
      sold_points_form: Wirtz actual − EP -1.20 a round over GW15–GW17 ≤ -1.00
      bought_points_form: Maddison actual − EP +3.53 a round over GW15–GW17 ≥ +1.00
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£0.1m | Justin → Van Hecke | +0.434 | -0.750 | drop -1.125 | adj +1.559 / +0.375 | bar 1.5 (ft_held 0.0)
  2 | +£0.3m | Gomez → Hinshelwood | +1.613 | -0.268 | drop 0.000 | adj +1.613 / -0.268 | bar 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      bought_form: Hinshelwood xG+xA/90 0.89 over GW15–GW17 (235 min) v model 0.55: ratio 1.62 ≥ 1.5
      bought_club_form: Hinshelwood's club BHA xG for − against +2.12 per match over GW15–GW17 (3 matches) ≥ +0.50
      bought_points_form: Hinshelwood actual − EP +4.17 a round over GW15–GW17 ≥ +1.00
  3 | +£0.8m | Gomez → Maddison | +3.197 | +3.992 | drop 0.000 | adj +3.197 / +3.992 | bar 1.5 (ft_held 0.0, bought_points_form 0.0)
      bought_points_form: Maddison actual − EP +3.53 a round over GW15–GW17 ≥ +1.00
plan search: 1–3 free moves (free 3); 502515379 squads in the space, 1546 scored; exact. Best passing plan per number of transfers, blend / prior over doing nothing after the band-low drop and the bench charge:
  1 transfer: none passes
  2 transfers: Gabriel → Van Hecke, Barry → Isak | +7.361 / +4.045 | drop -1.189 | bench charge 0.000 / 0.000 (bench value +0.263 / +0.091) | bars 3.0 | net +4.361 | bank 0.1 | dead bench slots created 0 (0 → 0) | FT next 2
  3 transfers: Gabriel → Davies, Gomez → Maddison, Barry → Isak | +9.353 / +5.820 | drop -1.189 | bench charge 0.045 / 0.534 (bench value -0.045 / -0.534) | bars 4.5 | net +4.853 | bank 0.1 | dead bench slots created 1 (0 → 1) | FT next 1
recommended plan: Gabriel → Van Hecke, Barry → Isak — net within 0.5 of the best plan of up to 3 moves (+4.361 v +4.853) for fewer transfers (2 v 3); --moves 4:112,249:379
plan door: CLOSED — under the cut, net +0.494 is less than 1.5 above the +0.000 of the default's best; recommended plan net +4.361, +0.494 under the cut (bought EP −10%), FT next 2; default doing nothing net +0.000, +0.000 under the cut (best there: doing nothing +0.000), FT next 4
plan rule: FAIL — no transfer made while a plan of up to 3 moves passes: Gabriel → Van Hecke, Barry → Isak (net +4.361)
verdict: PASS
GW18 XI 4-4-2 58.090: Trafford, Silva, Hill, Gabriel, De Cuyper, Gibbs-White, Barnes, Groß, Wirtz, Haaland, Calvert-Lewin; captain top 5: Haaland 6.394 0.94, Calvert-Lewin 5.317 0.94, Gibbs-White 4.980 0.95, Silva 4.756 0.95, Barnes 4.732 0.95
boundary pairs within 0.25: De Cuyper 4.208 (DefCon 0.012) | Justin 4.082 (0.129) ; Wirtz 4.240 (DefCon 0.016) | Justin 4.082 (0.129)
bench: Kinsky 3.441, Justin 4.082, Barry 3.908, Gomez 3.749
chip freehit GW20–38: GW20 +3.555 / +2.278, GW21 +3.424 / +1.877, GW22 +3.856 / +2.293, GW23 +2.857 / +2.659 — verdict: opens GW20
chip bboost GW20–38: GW20 +14.932 / +13.768, GW21 +15.638 / +14.739, GW22 +15.183 / +13.618, GW23 +15.136 / +14.917 — verdict: opens GW20
chip-window: 3xc GW20–38 (opens GW20); bboost GW20–38 (opens GW20) — squad before any move, held still; gains blend / prior-only (3xc prior-only: the blend captain's own EP; bboost prior-only: the bench left out of the best XI picked on prior-only); top 3 = best blend EP that week, * owned
chip-window 3xc: opens GW20: hold — no double worth it (none listed for that week's captain); gate +9.322 / +6.544 (median ordinary week +6.322 plus 3.0 / best ordinary week); best single-match week GW32 captain Haaland +7.1 / +6.5 (far: advice only); expiring rule from GW33, fallback GW34 (provisional)
chip-window bboost: opens GW20: hold — no double worth it (none listed for the squad); gate +18.386 / +14.997 (median ordinary week +15.386 plus 3.0 / best ordinary week); best single-match week GW28 +15.8 / +14.6 (far: advice only); expiring rule from GW33, fallback GW36 (provisional)
  GW | 3xc | bboost | top 3 | double | blank
  20 | Gibbs-White +5.562 / +4.776 | +14.932 / +13.768 | B.Fernandes 6.1, Gibbs-White* 5.6, Haaland* 5.5 | - | -
  21 | Haaland +6.322 / +5.837 | +15.638 / +14.739 | Haaland* 6.3, Isak 6.2, Silva* 5.5 | - | -
  22 | Haaland +5.906 / +5.480 | +15.183 / +13.618 | Haaland* 5.9, Calvert-Lewin* 5.5, B.Fernandes 5.4 | - | -
  23 | Haaland +5.743 / +5.341 | +15.136 / +14.917 | Isak 5.8, Haaland* 5.7, B.Fernandes 5.6 | - | -
  far weeks, past GW23: today's club ratings, player rates and GW23 start chances held flat; in [] the figure the verdict reads, 0.75 of the way from an average opponent's
  24 | Haaland +6.3 / +5.8 [+6.3 / +5.8] | +15.3 / +14.3 [+15.5 / +14.5] | Haaland* 6.3, B.Fernandes 5.9, De Cuyper* 5.5 | - | -
  25 | Haaland +5.5 / +5.2 [+5.7 / +5.3] | +15.2 / +13.8 [+15.3 / +14.0] | B.Fernandes 5.6, Haaland* 5.5, Isak 5.5 | - | -
  26 | Haaland +6.8 / +6.3 [+6.7 / +6.2] | +15.2 / +14.5 [+15.3 / +14.6] | Haaland* 6.8, Isak 5.8, Gibbs-White* 5.4 | - | -
  27 | Haaland +6.5 / +6.0 [+6.4 / +5.9] | +15.4 / +15.0 [+15.5 / +15.0] | Haaland* 6.5, Calvert-Lewin* 5.2, Groß* 5.2 | - | -
  28 | Haaland +6.9 / +6.4 [+6.8 / +6.2] | +15.8 / +14.5 [+15.8 / +14.6] | Haaland* 6.9, Calvert-Lewin* 5.8, Isak 5.4 | - | -
  29 | Haaland +6.6 / +6.0 [+6.5 / +6.0] | +14.8 / +14.2 [+15.0 / +14.4] | Haaland* 6.6, Isak 6.2, B.Fernandes 6.1 | - | -
  30 | Haaland +7.0 / +6.4 [+6.8 / +6.3] | +15.3 / +13.8 [+15.5 / +14.1] | Haaland* 7.0, De Cuyper* 5.6, Groß* 5.4 | - | -
  31 | Haaland +6.0 / +5.6 [+6.1 / +5.7] | +15.2 / +13.7 [+15.4 / +14.0] | B.Fernandes 6.2, Haaland* 6.0, Isak 5.7 | - | -
  32 | Haaland +7.4 / +6.8 [+7.1 / +6.5] | +15.3 / +14.6 [+15.5 / +14.7] | Haaland* 7.4, B.Fernandes 6.0, Calvert-Lewin* 5.3 | - | -
  33 | Haaland +6.2 / +5.8 [+6.3 / +5.8] | +15.1 / +14.6 [+15.4 / +14.7] | B.Fernandes 6.5, Haaland* 6.2, Barnes* 5.5 | - | -
  34 | Haaland +6.9 / +6.4 [+6.8 / +6.2] | +15.6 / +14.7 [+15.6 / +14.7] | Haaland* 6.9, B.Fernandes 5.8, Isak 5.7 | - | -
  35 | Haaland +6.2 / +5.7 [+6.2 / +5.8] | +15.0 / +14.5 [+15.2 / +14.7] | Haaland* 6.2, Gibbs-White* 5.8, Barnes* 5.3 | - | -
  36 | Haaland +6.8 / +6.3 [+6.7 / +6.2] | +15.4 / +14.7 [+15.5 / +14.7] | Haaland* 6.8, Isak 5.8, Calvert-Lewin* 5.3 | - | -
  37 | Haaland +6.5 / +6.0 [+6.4 / +5.9] | +15.5 / +14.2 [+15.5 / +14.3] | Haaland* 6.5, Gibbs-White* 5.8, Barnes* 5.5 | - | -
  38 | Haaland +6.1 / +5.7 [+6.2 / +5.7] | +14.4 / +12.9 [+14.8 / +13.3] | Haaland* 6.1, B.Fernandes 6.1, Calvert-Lewin* 5.6 | - | -
```

## Heuristic procedure

### 1. Budget skeleton

Premium slots (> £9m): Haaland £15.9m (EP6 35.81), the only one.

- Haaland against two mid-priced players. The split `objective` lists is Gomez → B.Fernandes with Haaland → Isak: adj +5.023 / +6.404 as a pair, but Haaland → Isak's own marginal is −3.425 / −2.873, so the verdict is FAIL and the plan rule too (net +2.023, more than 0.5 below the best passing plan). As a single, Haaland → Isak reads −4.030 / −4.371. Haaland stays.
- A second premium slot (Isak £9.1m, EP6 33.51) is the recommended plan. It is not proposed: verdict FAIL, door CLOSED.
- C15: the premium-restructure conditions stay answered NO. The ≥£8.0m band's bias is −0.58 on n=11 after +0.48, so the sign flipped again and no premium correction applies.

### 2. XI

`objective`'s GW18 XI by EP is 4-4-2, 58.090 with the captain doubled: Trafford; Silva, Hill, Gabriel, De Cuyper; Gibbs-White, Barnes, Groß, Wirtz; Haaland, Calvert-Lewin.

XI/bench boundary (C20). `objective` prints two pairs inside 0.25:

`boundary pairs within 0.25: De Cuyper 4.208 (DefCon 0.012) | Justin 4.082 (0.129) ; Wirtz 4.240 (DefCon 0.016) | Justin 4.082 (0.129)`

| Pair (XI v bench) | GW18 EP gap | DefCon share of EP6 | C20 pick |
|---|---:|---|---|
| De Cuyper 4.208 v Justin 4.082 | 0.126 | 0.012 v 0.129 | Justin: inside 0.25, the higher share starts |
| Wirtz 4.240 v Justin 4.082 | 0.158 | 0.016 v 0.129 | Justin has the higher share; one place only, see below |

Justin can take one place. Of the two players he could replace, De Cuyper holds the lower share (0.012 against Wirtz 0.016) and the lower EP, and De Cuyper against Wirtz is itself inside the band (gap 0.032), where the rule keeps Wirtz. So Justin starts for De Cuyper, a defender for a defender, and the formation stays 4-4-2. XI EP 57.964 with the captain doubled (58.090 − 0.126). The cost of the rule this week is 0.126 EP; the EP-order XI starts De Cuyper and benches Justin.

Two things that bear on the swap and do not decide it:

- Justin's GW18 match is Leeds at Hull, a banded row (P(CS) 0.38 ±). A held player starts on EP order whatever the band, so the band is named here as accepted risk and not applied.
- De Cuyper carries the analyst's unadjusted `xA EP>club` flag (implied 0.17, season 0.11), so his 4.208 is more likely high than low.

Club counts: LEE 3 (Trafford, Justin, Calvert-Lewin), BHA 3 (De Cuyper, Groß, Gomez), BOU 2 (Silva, Hill), one each for ARS, LIV, NFO, NEW, MCI, TOT, EVE.

### 3. Bench

Keepers: a playing pair. Trafford 3.927 starts over Kinsky 3.441; the gap is 0.486, outside C8's band.

Outfield bench after the C20 swap, by GW18 EP: De Cuyper 4.208, Barry 3.908, Gomez 3.749.

| Pair | GW18 EP gap | DefCon share of EP6 | C8 pick |
|---|---:|---|---|
| De Cuyper 4.208 v Barry 3.908 | 0.300 | 0.012 v 0.005 | outside 0.25: EP order |
| Barry 3.908 v Gomez 3.749 | 0.159 | 0.005 v 0.094 | Gomez: inside 0.25, the higher share goes first |
| De Cuyper 4.208 v Gomez 3.749 | 0.459 | 0.012 v 0.094 | outside 0.25: EP order |

Bench order: Kinsky, De Cuyper, Gomez, Barry. The share is each player's `terms.defcon` over his `ep_total6` in players-*.json; that ratio gives the 0.012, 0.016 and 0.129 `objective` prints on the boundary line, so Barry's 0.005 and Gomez's 0.094 are the same reading. The cost of C8 is nil unless two outfield starters miss out.

All three outfield substitutes start for their clubs (p_start 0.95, 0.95, 0.94). No slot is dead.

### 4. Swap pass

Single moves, from the final run above: `legal single moves: 1639 (pool 439)`, and none passes its gate. The top 10 are all Justin sales that read +0.000 on blend and rank only on the band-low credit for his Hull and Coventry weeks (drop −1.125); each fails on blend + prior. The first 86 rows of the full table (`--top 1639`) are Justin sales, 85 of them at +0.000 on blend and one at +0.065. The first rows that sell anyone else:

```
  87 | Wirtz → Maddison | +0.451 | +0.742 | drop -0.146 | adj +0.598 / +0.888 | bank 2.3 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0))
  101 | Barnes → Maddison | +0.423 | +1.880 | drop 0.000 | adj +0.423 / +1.880 | bank 0.6 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, bought_points_form 0.0))
  102 | Wirtz → Szoboszlai | +0.347 | -1.229 | drop 0.008 | adj +0.339 / -1.237 | bank 1.7 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0) | fails (blend + prior −0.90 < 0)
  105 | Barnes → Szoboszlai | +0.318 | -0.091 | drop 0.154 | adj +0.163 / -0.246 | bank 0.0 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.08 < 0)
```

Tie-break lines, verbatim:

```
tie-break move: none within 0.5
tie-break: none in band
```

No `tie-break group:` line is printed.

The recommended plan, graded with `--moves 4:112,249:379` (exit 1):

```
plan: Gabriel → Van Hecke, Barry → Isak — blend +6.172 prior +2.856; drop -1.189, adj blend +7.361 prior +4.045; bank 0.1; transfers 2 (free 3, hits 0); FT next 2
  move Gabriel → Van Hecke: -1.624 / -4.331, drop -1.189, adj -0.435 / -3.142 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): fails (blend + prior −3.58 < 0)
      sold_points_form: Gabriel actual − EP -2.33 a round over GW15–GW17 ≤ -1.00
  move Barry → Isak: +7.842 / +7.174, drop 0.000, adj +7.842 / +7.174 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_club_form 0.0): passes free gate
      sold_own_form: Barry xG+xA/90 0.29 over GW15–GW17 (242 min) v model 0.50: ratio 0.58 < 0.6
      sold_club_form: Barry's club EVE xG for − against -0.94 per match over GW15–GW17 (3 matches) ≤ -0.50
      sold_points_form: Barry actual − EP -2.18 a round over GW15–GW17 ≤ -1.00
      bought_club_form: Isak's club LIV xG for − against +1.00 per match over GW15–GW17 (3 matches) ≥ +0.50
after plan, best single: Justin → Robinson +0.000 / -3.034, drop -1.125, adj +1.125 / -1.908 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.78 < 0)
reference (greedy): bank — no move passes its gate
tie-break move: none within 0.5
tie-break: none in band
plan rule: PASS — beats every affordable part of itself, doing nothing included, by the bars of the extra moves; net +4.361, best passing plan of up to 3 moves +4.853
verdict: FAIL: Gabriel → Van Hecke -1.624 / -4.331, drop -1.189, adj -0.435 / -3.142 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0), blend + prior ≥ 0)
GW18 XI 3-4-3 58.772: Trafford, Silva, Hill, De Cuyper, Gibbs-White, Barnes, Groß, Wirtz, Haaland, Calvert-Lewin, Isak; captain top 5: Haaland 6.394 0.94, Calvert-Lewin 5.317 0.94, Isak 5.050 0.94, Gibbs-White 4.980 0.95, Silva 4.756 0.95
boundary pairs within 0.25: De Cuyper 4.208 (DefCon 0.012) | Justin 4.082 (0.129) ; Wirtz 4.240 (DefCon 0.016) | Justin 4.082 (0.129)
bench: Kinsky 3.441, Justin 4.082, Van Hecke 3.875, Gomez 3.749
```

The three-move plan of the search, `--moves 4:508,127:515,249:379` (exit 1). It also puts Davies (p_start 0.03) on the bench as a dead slot:

```
plan: Gabriel → Davies, Gomez → Maddison, Barry → Isak — blend +8.209 prior +5.164; drop -1.189, adj blend +9.398 prior +6.354; bank 0.1; transfers 3 (free 3, hits 0); FT next 1
  move Gabriel → Davies: -1.995 / -6.017, drop -1.189, adj -0.806 / -4.828 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): fails (blend + prior −5.63 < 0); n/a: bought_form
      sold_points_form: Gabriel actual − EP -2.33 a round over GW15–GW17 ≤ -1.00
  move Gomez → Maddison: +2.408 / +4.033, drop 0.000, adj +2.408 / +4.033 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): passes free gate
      bought_points_form: Maddison actual − EP +3.53 a round over GW15–GW17 ≥ +1.00
  move Barry → Isak: +7.407 / +7.190, drop 0.000, adj +7.407 / +7.190 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_club_form 0.0): passes free gate
      sold_own_form: Barry xG+xA/90 0.29 over GW15–GW17 (242 min) v model 0.50: ratio 0.58 < 0.6
      sold_club_form: Barry's club EVE xG for − against -0.94 per match over GW15–GW17 (3 matches) ≤ -0.50
      sold_points_form: Barry actual − EP -2.18 a round over GW15–GW17 ≤ -1.00
      bought_club_form: Isak's club LIV xG for − against +1.00 per match over GW15–GW17 (3 matches) ≥ +0.50
after plan, best single: Justin → F.Kadıoğlu +0.000 / -4.192, drop -1.125, adj +1.125 / -3.066 — bar 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0): fails (blend + prior −1.94 < 0)
      bought_club_form: F.Kadıoğlu's club BHA xG for − against +2.12 per match over GW15–GW17 (3 matches) ≥ +0.50
      bought_points_form: F.Kadıoğlu actual − EP +1.84 a round over GW15–GW17 ≥ +1.00
reference (greedy): bank — no move passes its gate
tie-break move: none within 0.5
tie-break: none in band
plan rule: PASS — beats every affordable part of itself, doing nothing included, by the bars of the extra moves; net +4.853, best passing plan of up to 3 moves +4.853
verdict: FAIL: Gabriel → Davies -1.995 / -6.017, drop -1.189, adj -0.806 / -4.828 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0), blend + prior ≥ 0)
GW18 XI 3-4-3 59.284: Trafford, Silva, Hill, De Cuyper, Gibbs-White, Maddison, Barnes, Groß, Haaland, Calvert-Lewin, Isak; captain top 5: Haaland 6.394 0.94, Calvert-Lewin 5.317 0.94, Isak 5.050 0.94, Gibbs-White 4.980 0.95, Silva 4.756 0.95
bench: Kinsky 3.441, Wirtz 4.240, Justin 4.082, Davies 0.110 (p 0.03 — dead)
```

Linked pairs 2 to 5, each graded (all exit 1):

```
--moves 366:426,4:112
plan: Wirtz → B.Fernandes, Gabriel → Van Hecke — blend +4.143 prior +1.708; drop -1.335, adj blend +5.479 prior +3.043; bank 0.0; transfers 2 (free 3, hits 0); FT next 2
  move Wirtz → B.Fernandes: +5.814 / +6.027, drop -0.146, adj +5.960 / +6.173 — bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate
  move Gabriel → Van Hecke: -1.670 / -4.319, drop -1.189, adj -0.481 / -3.130 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): fails (blend + prior −3.61 < 0)
plan rule: FAIL — net +2.447 is more than 0.5 below the +4.853 of the best passing plan of up to 3 moves
verdict: FAIL: Gabriel → Van Hecke -1.670 / -4.319, drop -1.189, adj -0.481 / -3.130 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0), blend + prior ≥ 0)
--moves 249:379,366:270
plan: Barry → Isak, Wirtz → Reed — blend +5.154 prior +3.655; drop -0.146, adj blend +5.300 prior +3.801; bank 0.9; transfers 2 (free 3, hits 0); FT next 2
  move Barry → Isak: +8.120 / +7.212, drop 0.000, adj +8.120 / +7.212 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_club_form 0.0): passes free gate
  move Wirtz → Reed: -2.642 / -3.532, drop -0.146, adj -2.496 / -3.385 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): fails (blend + prior −5.88 < 0); n/a: bought_form, bought_points_form
plan rule: FAIL — net +1.418 is more than 0.5 below the +4.853 of the best passing plan of up to 3 moves
verdict: FAIL: Wirtz → Reed -2.642 / -3.532, drop -0.146, adj -2.496 / -3.385 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0), blend + prior ≥ 0); further free move passes: Gomez → Hinshelwood +1.620 / -0.461, drop 0.000, adj +1.620 / -0.461 (bar 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0))
--moves 127:426,411:379
plan: Gomez → B.Fernandes, Haaland → Isak — blend +5.023 prior +6.404; drop 0.000, adj blend +5.023 prior +6.404; bank 0.4; transfers 2 (free 3, hits 0); FT next 2
  move Gomez → B.Fernandes: +9.053 / +10.775, drop 0.000, adj +9.053 / +10.775 — bar 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate
  move Haaland → Isak: -3.425 / -2.873, drop 0.000, adj -3.425 / -2.873 — bar 1.5 (ft_held 0.0, bought_club_form 0.0): fails (blend + prior −6.30 < 0)
plan rule: FAIL — net +2.023 is more than 0.5 below the +4.853 of the best passing plan of up to 3 moves
verdict: FAIL: Haaland → Isak -3.425 / -2.873, drop 0.000, adj -3.425 / -2.873 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, bought_club_form 0.0), blend + prior ≥ 0)
--moves 127:368,366:515
plan: Gomez → Szoboszlai, Wirtz → Maddison — blend +3.543 prior +2.763; drop 0.008, adj blend +3.535 prior +2.755; bank 0.4; transfers 2 (free 3, hits 0); FT next 2
  move Gomez → Szoboszlai: +3.092 / +2.021, drop 0.154, adj +2.937 / +1.867 — bar 1.5 (ft_held 0.0, bought_club_form 0.0): passes free gate
  move Wirtz → Maddison: +0.562 / +0.742, drop -0.146, adj +0.708 / +0.888 — bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0): fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0))
plan rule: FAIL — net +0.535 is more than 0.5 below the +4.853 of the best passing plan of up to 3 moves
verdict: FAIL: Wirtz → Maddison +0.562 / +0.742, drop -0.146, adj +0.708 / +0.888 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0), blend + prior ≥ 0)
```

Every plan above fails the verdict on the sale that pays for the buy. The spec measures a move's gain as its marginal, and a sale that only frees money has a negative or sub-bar marginal. The door is the one route for such a plan, and it is CLOSED.

Open suggestions name no move this week (S8, S10, S15 and S16 are policies), so no extra `--moves` row is owed.

After the plan (`--moves none`), the best single is `Justin → Andersen +0.000 / -2.510, drop -1.125, adj +1.125 / -1.385 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.26 < 0)`, so no further move passes with the three free transfers held.

C14: no hit is taken. Both readings are printed for every move above.

## Plan search

Verbatim from the final run (`--moves none`):

```
plan search: 1–3 free moves (free 3); 502515379 squads in the space, 1546 scored; exact. Best passing plan per number of transfers, blend / prior over doing nothing after the band-low drop and the bench charge:
  1 transfer: none passes
  2 transfers: Gabriel → Van Hecke, Barry → Isak | +7.361 / +4.045 | drop -1.189 | bench charge 0.000 / 0.000 (bench value +0.263 / +0.091) | bars 3.0 | net +4.361 | bank 0.1 | dead bench slots created 0 (0 → 0) | FT next 2
  3 transfers: Gabriel → Davies, Gomez → Maddison, Barry → Isak | +9.353 / +5.820 | drop -1.189 | bench charge 0.045 / 0.534 (bench value -0.045 / -0.534) | bars 4.5 | net +4.853 | bank 0.1 | dead bench slots created 1 (0 → 1) | FT next 1
recommended plan: Gabriel → Van Hecke, Barry → Isak — net within 0.5 of the best plan of up to 3 moves (+4.361 v +4.853) for fewer transfers (2 v 3); --moves 4:112,249:379
plan door: CLOSED — under the cut, net +0.494 is less than 1.5 above the +0.000 of the default's best; recommended plan net +4.361, +0.494 under the cut (bought EP −10%), FT next 2; default doing nothing net +0.000, +0.000 under the cut (best there: doing nothing +0.000), FT next 4
plan rule: FAIL — no transfer made while a plan of up to 3 moves passes: Gabriel → Van Hecke, Barry → Isak (net +4.361)
verdict: PASS
```

- Recommended plan: Gabriel → Van Hecke, Barry → Isak; net +4.361; free transfers next gameweek 2.
- Best plan that passes the verdict: doing nothing (the door line's default); net +0.000; free transfers next gameweek 4.
- Door CLOSED. The recommended plan would have added net +4.361 (adj +7.361 / +4.045). The line's reason: with 10% taken off the EP of the players bought, its net is +0.494, less than 1.5 above the +0.000 of the default. The lead rests on Isak's EP holding at its printed level, and Isak carries the analyst's MED tag.

## Accepted risks

- **Banking leaves a printed gain unused.** Barry → Isak's marginal is +7.842 / +7.174, the largest in the pool, and Barry's three sale conditions hold (`sold_own_form` ratio 0.58, `sold_club_form` −0.94, `sold_points_form` −2.18 a round). Isak is £3.0m above Barry's sale plus the bank, and every sale that pays for him fails its own gate. With 4 free transfers at GW19 the same plan is priced again on fresh files.
- **Wirtz** was benched in GW17 with no known reason; p_start 0.90 is the analyst's judgment. He starts on EP order (4.240). Selling him fails: Wirtz → Maddison adj +0.598 / +0.888 (blend < 1.5), Wirtz → Szoboszlai adj +0.339 / −1.237.
- **De Cuyper** carries an unadjusted `xA EP>club` flag. He is first outfield substitute this week under C20.
- **Barnes** also carries `xA EP>club` (implied 0.19, season 0.12) and starts on EP order (4.732).
- **Banded weeks, held players** (they start on EP order whatever the band): Trafford and Justin, Leeds at Hull (GW18) and at Coventry (GW23); Gabriel, Arsenal v Ipswich (GW19) and at Hull (GW21); Wirtz, Liverpool v Coventry (GW19); Gibbs-White, Forest v Hull (GW20); Hill and Silva, Bournemouth v Ipswich (GW21). No transfer in, so no band-low drop decides anything; captain and vice are unaffected (below).
- **Fixture congestion.** The GW19 deadline is 1 Jan, three days after this one. The start chances carry no allowance for it (retro M3, open). It affects both sides of every comparison.
- **Three Leeds and three Brighton players**: both club limits are full.

Analyst escalations weighed: N.Jackson and Kostoulas (`xG EP>club`), Maddison (`xA EP>club`, HIGH), João Pedro (d/75) and Evanilson (benched in GW17, unexplained) are not bought. Maddison appears only in plans that fail the verdict.

## Captaincy

No `captain band-low top 5` line is printed, so the undiscounted ranking stands:

`GW18 XI 4-4-2 58.090: Trafford, Silva, Hill, Gabriel, De Cuyper, Gibbs-White, Barnes, Groß, Wirtz, Haaland, Calvert-Lewin; captain top 5: Haaland 6.394 0.94, Calvert-Lewin 5.317 0.94, Gibbs-White 4.980 0.95, Silva 4.756 0.95, Barnes 4.732 0.95`

All five are in the XI after the C20 swap. Captain Haaland 6.394 (Man City at Everton), 1.077 clear of Calvert-Lewin 5.317: outside the 0.5 band, no tie-break. Vice Calvert-Lewin 5.317, 0.337 ahead of Gibbs-White 4.980: inside 0.5, both with p_start_gw[0] ≥ 0.85 (0.94 and 0.95), so the tie-break separates nothing and the higher EP is vice.

## Chips

Chip: none. All four set-1 chips are played (wildcard GW8, 3xc GW9, bboost GW12, freehit GW14). Set 2 opens at GW20 (bootstrap `chips`: start_event 20, stop_event 38).

```
chip freehit GW20–38: GW20 +3.555 / +2.278, GW21 +3.424 / +1.877, GW22 +3.856 / +2.293, GW23 +2.857 / +2.659 — verdict: opens GW20
chip bboost GW20–38: GW20 +14.932 / +13.768, GW21 +15.638 / +14.739, GW22 +15.183 / +13.618, GW23 +15.136 / +14.917 — verdict: opens GW20
```

Chip verdicts (final run, verbatim):

```
chip-window 3xc: opens GW20: hold — no double worth it (none listed for that week's captain); gate +9.322 / +6.544 (median ordinary week +6.322 plus 3.0 / best ordinary week); best single-match week GW32 captain Haaland +7.1 / +6.5 (far: advice only); expiring rule from GW33, fallback GW34 (provisional)
chip-window bboost: opens GW20: hold — no double worth it (none listed for the squad); gate +18.386 / +14.997 (median ordinary week +15.386 plus 3.0 / best ordinary week); best single-match week GW28 +15.8 / +14.6 (far: advice only); expiring rule from GW33, fallback GW36 (provisional)
```

- Both verdicts start `opens GW20:`, so neither chip can be played yet, and the rest of each line is `hold — no double worth it` with a fallback. `chip_plan` takes the fallbacks, `status: provisional`: 3xc GW34, bboost GW36.
- Free hit and wildcard (set 2): the free hit line reads `opens GW20`, not expiring, so the 6.0 rule applies from GW20 and nothing is earmarked. No wildcard line is printed.
- The best single-match weeks the lines name (GW32 for 3xc, GW28 for bboost) are far weeks, `advice only`: never a reason to play a chip, hold a player or sell one. `objective` prints no `far weeks rest on these start chances` line and no `no gameweek yet` match.

Provisional chip plan: 3xc GW34 (fallback, provisional), bboost GW36 (fallback, provisional); freehit and wildcard of set 2 not earmarked (windows open at GW20).

## Squad

| Slot | Player | Club | Pos | Price | EP6 | GW18 EP |
|---|---|---|---|---:|---:|---:|
| 1 | Trafford | LEE | GKP | 5.2 | 22.84 | 3.927 |
| 2 | Silva | BOU | DEF | 5.3 | 28.65 | 4.756 |
| 3 | Hill | BOU | DEF | 6.0 | 26.90 | 4.426 |
| 4 | Gabriel | ARS | DEF | 8.4 | 26.37 | 4.368 |
| 5 | Justin (C20) | LEE | DEF | 4.6 | 23.18 | 4.082 |
| 6 | Wirtz | LIV | MID | 8.1 | 28.05 | 4.240 |
| 7 | Gibbs-White | NFO | MID | 7.9 | 30.19 | 4.980 |
| 8 | Groß | BHA | MID | 6.4 | 28.71 | 4.348 |
| 9 | Barnes | NEW | MID | 6.7 | 27.99 | 4.732 |
| 10 | Haaland (C) | MCI | FWD | 15.9 | 35.81 | 6.394 |
| 11 | Calvert-Lewin (VC) | LEE | FWD | 6.5 | 31.41 | 5.317 |
| 12 | Kinsky | TOT | GKP | 4.5 | 21.15 | 3.441 |
| 13 | De Cuyper | BHA | DEF | 5.8 | 26.76 | 4.208 |
| 14 | Gomez (C8) | BHA | MID | 5.1 | 24.42 | 3.749 |
| 15 | Barry | EVE | FWD | 5.7 | 24.20 | 3.908 |

Prices are bootstrap now_cost; the budget is graded on selling prices from the sell file. EP6 is each player's plain six-gameweek sum; the week weights are not equal (`week weights:` line above), so the column does not add up to `objective`'s figures. Formation 4-4-2. Bank £0.5m; team value £100.7m (selling prices £100.2m + bank £0.5m, the sell file's budget). Transfers made: none.

Gate ids: 385,566,60,4,332,366,480,124,453,411,346,496,115,127,249

Bench check: none

## Rejected alternatives

| Plan | adj blend / prior | Why not |
|---|---|---|
| Gabriel → Van Hecke, Barry → Isak (recommended plan) | +7.361 / +4.045 | verdict FAIL: Gabriel → Van Hecke adj −0.435 / −3.142 fails the free gate; door CLOSED (net +0.494 under the cut) |
| Gabriel → Davies, Gomez → Maddison, Barry → Isak | +9.398 / +6.354 | verdict FAIL: Gabriel → Davies adj −0.806 / −4.828; adds a dead bench slot (Davies p_start 0.03); three free transfers |
| Wirtz → B.Fernandes, Gabriel → Van Hecke | +5.479 / +3.043 | verdict FAIL (Gabriel → Van Hecke adj −0.481 / −3.130); plan rule FAIL |
| Barry → Isak, Wirtz → Reed | +5.300 / +3.801 | verdict FAIL (Wirtz → Reed adj −2.496 / −3.385); dead bench slot (Reed p_start 0.15) |
| Gomez → B.Fernandes, Haaland → Isak | +5.023 / +6.404 | verdict FAIL (Haaland → Isak adj −3.425 / −2.873); plan rule FAIL |
| Gomez → Szoboszlai, Wirtz → Maddison | +3.535 / +2.755 | verdict FAIL (Wirtz → Maddison adj +0.708 / +0.888, blend < 1.5); plan rule FAIL |
| Wirtz → Maddison (best single that sells anyone but Justin) | +0.598 / +0.888 | fails the free gate (blend < 1.5) |
| Justin → Van Hecke, Gomez → Hinshelwood, Gomez → Maddison (bank unlock) | printed only | unaffordable by £0.1m, £0.3m and £0.8m; never graded |
| Any hit | n/a | three free transfers are held and no plan tried needs a fourth move |

## Suggestions

Read data/suggestions.md through S16

| S# | GW | Status | Reason |
|---|---|---|---|
| S1 | 6 | followed | both halves now complete: Ndiaye → Groß and Anderson → Schade inside the +14.449 blend / +5.210 prior-only triple; Ndiaye's marginal +2.503 / +0.665 and Anderson's +2.488 / +0.757 each clear the 2.0 gate on their own, so the steer broke no tie and the optimizer reached it unaided; EP6 delta of the row itself 0.00. The GW5 ledger's "Ndiaye half completed" was false in fact (never POSTed) and is superseded here |
| S2 | 4 | rejected | unreachable: unconstrained model ceiling 62.8 EP per GW (376.98 over GW4–9 incl. captain, no budget or club cap); this plan 55.2 GW4, 56.4 per GW mean; a reachable restatement (share of ceiling, or rank-relative) can be re-appended under a new S# |
| S3 | 6 | followed | Ndiaye → Groß made; marginal +2.503 blend / +0.665 prior against the plan without this sale (Scott + Anderson → E.Le Fée + Schade, +11.946 / +4.545), so the below-threshold clause was not needed |
| S4 | 6 | followed | Anderson → Schade made; marginal +2.488 blend / +0.757 prior against the plan without this sale (Scott + Ndiaye → E.Le Fée + Groß, +11.961 / +4.453); clears the gate on both readings, below-threshold clause not needed |
| S5 | 6 | followed | Scott → E.Le Fée made; EP6 0.00 for GW6–11 (status i, 0%); marginal +2.503 / +0.675 against the plan without this sale (Ndiaye + Anderson → E.Le Fée + Schade, +11.946 / +4.535) |
| S6 | 8 | followed | wildcard played at GW8, the timing the row left open (GW6 or GW8): the package +8.304 blend / +8.078 prior-only clears the chip gate against bank (+0.000); EP per GW over GW8–13 rises from 54.68 to 56.06 (336.354 / 6, captain included); the user's earlier hold today was withdrawn by the delegation quoted in this proposal; not taken: 60 per GW stays unreachable — the best package found on the post-Saka files is 56.06 |
| S7 | 12 | withdrawn | retracted by S9 |
| S8 | 7 | standing | honoured: no transfer is made, so no buy falls outside the reliable-scorer profile; `tie-break move: none within 0.5` and no `tie-break group:` line is printed, so no squad tie is open to this row; the plan not made (Gabriel → Van Hecke, Barry → Isak, adj +7.361 / +4.045) fails the verdict with the door CLOSED, so it is turned down on the rule and the plan is the same without this row; captain Haaland 6.394 leads Calvert-Lewin 5.317 by 1.077, outside 0.5; EP6 delta of the row 0.00 |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: no single passes its gate (`reference (greedy): bank — no move passes its gate`) and `tie-break move: none within 0.5`, so no two passing moves are within 0.5; EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |
| S12 | 13 | withdrawn | retracted by S13 |
| S13 | 13 | followed | withdraws S12 |
| S14 | 13 | followed | Mbeumo sold for Gibbs-White (£7.8m v his £7.7m sale), +2.048 blend / +0.568 prior-only against bar 1.5 as objective prints it, +1.906 / +0.426 after the NFO v HUL band-low drop; it is the greedy reference, so the plan is the same without this row: EP6 delta 0.00; not taken: Wirtz, Mbeumo → Wirtz −1.241 / +1.006 fails the free gate (blend + prior −0.23 < 0) |
| S15 | 13 | standing | honoured by test, no move made: the owned players with a sale condition holding and a cheaper buy near their EP6 are Wirtz (sold_points_form) for Maddison, adj +0.598 / +0.888, or for Szoboszlai, adj +0.339 / −1.237, and Gabriel (sold_points_form) for Van Hecke, adj −0.481 / −3.130; each fails bar 1.5 as objective prints it, and every condition adjustment is 0.0 (tracked), so no lower out-of-form bar exists to judge them against; Barry (all three sale conditions hold) has no affordable buy that gains: the best Barry sale is Barry → Abraham adj −0.359 / −0.662; EP6 delta of the row 0.00 |
| S16 | 13 | standing | the every-move part is in force through objective: base bar 1.5 on every row; it decided nothing this week, since no single reaches 1.5 on blend and prior together (best that sells anyone but Justin: Wirtz → Maddison adj +0.598); the lower out-of-form bar is not numbered yet: sold_own_form, sold_club_form and sold_points_form hold for Barry and print 0.0 (tracked); stays standing until objective carries that number, never set by hand here; EP6 delta of the row 0.00 |

Malformed: none

## STATE

```yaml
# free_transfers_banked = FTs available at the GW19 deadline: 3 live at GW18 (sell file, relayed) − 0 used + 1 accrued = 4 (objective: FT next 4).
# team_value 100.7 = selling-price sum 100.2 + bank 0.5, the sell file's budget; no transfer, so both are unchanged.
gw: 18
team_id: 8455344
team_value: 100.7
bank: 0.5
free_transfers_banked: 4
chip: null
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
  - {chip: bboost, gw: 12}
  - {chip: freehit, gw: 14}
transfers_made: []
chip_plan:
  - {chip: 3xc, gw: 34, status: provisional}
  - {chip: bboost, gw: 36, status: provisional}
picks:
  - {id: 385, name: Trafford, position: 1, captain: false, vice: false}
  - {id: 566, name: Silva, position: 2, captain: false, vice: false}
  - {id: 60, name: Hill, position: 3, captain: false, vice: false}
  - {id: 4, name: Gabriel, position: 4, captain: false, vice: false}
  - {id: 332, name: Justin, position: 5, captain: false, vice: false}
  - {id: 366, name: Wirtz, position: 6, captain: false, vice: false}
  - {id: 480, name: Gibbs-White, position: 7, captain: false, vice: false}
  - {id: 124, name: Groß, position: 8, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 9, captain: false, vice: false}
  - {id: 411, name: Haaland, position: 10, captain: true, vice: false}
  - {id: 346, name: Calvert-Lewin, position: 11, captain: false, vice: true}
  - {id: 496, name: Kinsky, position: 12, captain: false, vice: false}
  - {id: 115, name: De Cuyper, position: 13, captain: false, vice: false}
  - {id: 127, name: Gomez, position: 14, captain: false, vice: false}
  - {id: 249, name: Barry, position: 15, captain: false, vice: false}
```
