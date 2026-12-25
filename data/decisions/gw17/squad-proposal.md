# GW17 squad proposal (weekly cycle)

Scored with `uv run python -m fpl objective --gw 17 --sell-file data/executor/gw17/sell-prices.json` (model 818bf3ed). Every EP figure below is copied from its output. Deadline 2026-12-26 11:00 UTC.

## Decision

- Transfers: Isak → Calvert-Lewin (sell £9.1m, buy £6.5m), E.Le Fée → Wirtz (sell £5.6m, buy £8.1m). No hit. Bank £0.4m → £0.5m.
- Free transfers: 4 held, 2 used, 3 carried into GW18.
- Captain Haaland, vice Calvert-Lewin. Chip: none.
- Predicted GW17 points (XI + captain): 58.256 (`objective`'s 58.426 less the C20 swap, Barnes 4.473 → Gabriel 4.303).
- `objective` verdict: PASS. The plan is the greedy reference.

Two things for the reviewer to weigh before approving:

1. **A second plan also passes, and scores 0.126 higher on blend.** Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison reads adj +9.264 / +4.177 against this plan's +9.138 / +0.966, for one more free transfer. Why the two-move plan is proposed: see "Two passing plans".
2. **Isak → Calvert-Lewin loses 4.006 on prior-only.** It passes the free gate (blend + prior +1.353 ≥ 0), but the blend gain rests on Calvert-Lewin's recent matches, and his rate carries the `xG EP>club` share flag. See "Accepted risks".

## objective output

```
objective gw17 — horizon GW17–GW22; squad from data/decisions/gw16/final.md
sell basis: relayed (Σ sell 100.2 + bank 0.4 = 100.6); sell file data/executor/gw17/sell-prices.json (my-team read 2026-12-25 21:40 UTC, free transfers 4)
transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), sold_own_form 0.0 (tracked), sold_club_form 0.0 (tracked), sold_points_form 0.0 (tracked), bought_form 0.0 (tracked), bought_club_form 0.0 (tracked), bought_points_form 0.0 (tracked)
  ft_held: 4 free transfers held (≥ 3)
plan: Isak → Calvert-Lewin, E.Le Fée → Wirtz — blend +9.216 prior +1.044; drop 0.078, adj blend +9.138 prior +0.966; bank 0.5; transfers 2 (free 4, hits 0); FT next 3
  move Isak → Calvert-Lewin: +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  move E.Le Fée → Wirtz: +3.857 / +5.050, drop 0.078, adj +3.779 / +4.972 — bar 1.5 (ft_held 0.0): passes free gate; n/a: sold_own_form
after plan, best single: Justin → Thiaw +0.033 / -1.178, drop -0.558, adj +0.591 / -0.620 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.03 < 0)
reference (greedy): Isak → Calvert-Lewin +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 (bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)), E.Le Fée → Wirtz +3.857 / +5.050, drop 0.078, adj +3.779 / +4.972 (bar 1.5 (ft_held 0.0)) — blend +9.216 prior +1.044; drop 0.078, adj blend +9.138 prior +0.966
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
tie-break move: none within 0.5
tie-break: none in band
verdict: PASS — Isak → Calvert-Lewin against bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0); E.Le Fée → Wirtz against bar 1.5 (ft_held 0.0)
GW17 XI 3-5-2 58.426: Trafford, Silva, De Cuyper, Hill, Wirtz, Gibbs-White, Groß, Barnes, Gomez, Haaland, Calvert-Lewin; captain top 5: Haaland 6.288 0.94, Calvert-Lewin 5.452 0.94, Wirtz 4.786 0.95, Gibbs-White 4.724 0.95, Silva 4.716 0.95
captain band-low top 5 (GW17 EP − band-low drop; differs, so it replaces the ranking above): Haaland 6.288 (drop 0.000) 0.94, Calvert-Lewin 5.452 (drop 0.000) 0.94, Gibbs-White 4.724 (drop 0.000) 0.95, Silva 4.716 (drop 0.000) 0.95, Groß 4.655 (drop 0.000) 0.95
boundary pairs within 0.25: Trafford 3.580 (DefCon 0.000) | Kinsky 3.436 (0.000) ; Hill 4.420 (DefCon 0.264) | Gabriel 4.303 (0.140) ; Barnes 4.473 (DefCon 0.009) | Gabriel 4.303 (0.140) ; Gomez 4.397 (DefCon 0.091) | Gabriel 4.303 (0.140)
bench: Kinsky 3.436, Gabriel 4.303, Barry 4.134, Justin 3.583
chip freehit GW20–38: GW20 +4.910 / +1.389, GW21 +2.983 / +1.445, GW22 +5.243 / +2.549 — verdict: opens GW20
chip bboost GW20–38: GW20 +13.872 / +12.868, GW21 +14.648 / +13.965, GW22 +15.171 / +13.586 — verdict: opens GW20
```

`plan:` is the line above, verbatim; `baseline: blend 346.349 prior 321.398`. Sell basis: relayed (sell file, `my-team` read 2026-12-25 21:40 UTC).

## Two passing plans

`objective` returns PASS for two plans. Every other plan tried fails (table under "Swap pass").

| | Proposed: Isak → Calvert-Lewin, E.Le Fée → Wirtz | Alternative: Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison |
|---|---|---|
| raw blend / prior-only | +9.216 / +1.044 | +9.057 / +3.970 |
| band-low drop | 0.078 | -0.207 |
| adj blend / prior-only (what the gates read) | +9.138 / +0.966 | +9.264 / +4.177 |
| Free transfers used / left for GW18 | 2 / 3 | 3 / 2 |
| Bank after | £0.5m | £0.1m |
| Marginals after the first move | E.Le Fée → Wirtz +3.779 / +4.972 | Barry → Thiago +2.078 / +4.199; E.Le Fée → Maddison +1.675 / +3.958 |
| Smallest margin over bar 1.5 | 2.279 | 0.175 (E.Le Fée → Maddison) |
| Flags on the players bought | Calvert-Lewin `xG EP>club`; Wirtz none, LOW | Calvert-Lewin `xG EP>club`; Maddison `xA EP>club`, HIGH, 7 starts; Thiago none, LOW |
| GW17 XI by EP | 58.426 | 58.639 |

The alternative's grading, verbatim:

```
plan: Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison — blend +9.057 prior +3.970; drop -0.207, adj blend +9.264 prior +4.177; bank 0.1; transfers 3 (free 4, hits 0); FT next 2
  move Isak → Calvert-Lewin: +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  move Barry → Thiago: +2.078 / +4.199, drop 0.000, adj +2.078 / +4.199 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0): passes free gate
      sold_club_form: Barry's club EVE xG for − against -0.72 per match over GW14–GW16 (3 matches) ≤ -0.50
      bought_points_form: Thiago actual − EP +1.00 a round over GW14–GW16 ≥ +1.00
  move E.Le Fée → Maddison: +1.468 / +3.751, drop -0.207, adj +1.675 / +3.958 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): passes free gate; n/a: sold_own_form
      bought_points_form: Maddison actual − EP +1.69 a round over GW14–GW16 ≥ +1.00
after plan, best single: Justin → Cash +0.000 / -2.034, drop -0.558, adj +0.558 / -1.476 — bar 1.5 (ft_held 0.0, bought_club_form 0.0): fails (blend + prior −0.92 < 0)
      bought_club_form: Cash's club AVL xG for − against +1.24 per match over GW14–GW16 (3 matches) ≥ +0.50
verdict: PASS — Isak → Calvert-Lewin against bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0); Barry → Thiago against bar 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0); E.Le Fée → Maddison against bar 1.5 (ft_held 0.0, bought_points_form 0.0)
GW17 XI 3-4-3 58.639: Trafford, Silva, De Cuyper, Hill, Gibbs-White, Groß, Maddison, Barnes, Haaland, Calvert-Lewin, Thiago; captain top 5: Haaland 6.288 0.94, Calvert-Lewin 5.452 0.94, Thiago 4.872 0.94, Gibbs-White 4.724 0.95, Silva 4.716 0.95
bench: Kinsky 3.436, Gomez 4.397, Gabriel 4.303, Justin 3.583
```

Why the two-move plan:

- The blend gap is 0.126 over six gameweeks, far inside the 0.5 band the spec treats as a tie between moves. On the reading the plans are ranked by, they are level. Before the band-low drop the order is the other way round: the proposed plan leads by 0.159 raw (+9.216 against +9.057). The alternative leads only because Maddison has no banded week and Wirtz has two.
- The alternative spends a third free transfer to get that 0.126. Its two extra moves each pass their own bar, but against the Wirtz move they add 0.126 between them.
- The alternative's third move clears its bar by 0.175, and the player it buys is the one the MID analyst calls least secure: Maddison has a HIGH tag, 565 minutes this season and an `xA EP>club` flag (implied xA share 0.18 against 0.10 taken), which says his blend EP may be high. A small cut to his rate turns that move into a fail. Wirtz carries no flag and has started 16 of 16.
- The proposed plan is the greedy reference and keeps £0.4m more in the bank.

What speaks for the alternative, stated plainly: it is 3.211 better on prior-only (+4.177 against +0.966), so it leans less on this season's form, and the squad has held free transfers at or near the cap, so the third transfer is cheap. If the reviewer or the user weighs prior-only above a free transfer and Maddison's flag, the alternative is `--moves 379:346,249:106,542:515`; it leaves bank £0.1m and 2 free transfers.

## Heuristic procedure

### 1. Budget skeleton

Premium slots (> £9m) before the plan: Haaland £15.9m (EP6 36.47) and Isak £9.2m (EP6 29.01).

- Isak: the split is the plan. His £9.1m sale buys Calvert-Lewin at £6.5m (EP6 33.91) and £2.5m of the rest lifts the dead E.Le Fée slot to Wirtz (EP6 29.25): adj +9.138 / +0.966. A second split, Isak → Calvert-Lewin with Barry → Thiago and E.Le Fée → Maddison, is the alternative above.
- Haaland: the split `objective` lists is Haaland → Calvert-Lewin with E.Le Fée → B.Fernandes, adj +8.300 / +2.056 as a pair. It is below the plan, and Haaland → Calvert-Lewin's own marginal is −3.022 / −7.766, which fails. Haaland stays.

After the plan Haaland is the only player above £9m. Bank £0.5m, at the spec's ceiling.

### 2. XI

`objective`'s GW17 XI by EP is 3-5-2, 58.426 with the captain doubled: Trafford; Silva, De Cuyper, Hill; Wirtz, Gibbs-White, Groß, Barnes, Gomez; Haaland, Calvert-Lewin.

XI/bench boundary (C20). `objective` prints four pairs inside 0.25:

| Pair (XI v bench) | GW17 EP gap | DefCon share of EP6 | C20 pick |
|---|---:|---|---|
| Trafford 3.580 v Kinsky 3.436 | 0.144 | 0.000 v 0.000 | Trafford: shares level, EP order stands |
| Hill 4.420 v Gabriel 4.303 | 0.117 | 0.264 v 0.140 | Hill: higher EP and higher share |
| Barnes 4.473 v Gabriel 4.303 | 0.170 | 0.009 v 0.140 | Gabriel: inside 0.25, the higher share starts |
| Gomez 4.397 v Gabriel 4.303 | 0.094 | 0.091 v 0.140 | Gabriel has the higher share; one place only, see below |

Gabriel can take one place. Of the two players he could replace, Barnes holds the lower share (0.009 against Gomez 0.091), and Barnes against Gomez is itself inside the band (gap 0.076), where the rule keeps Gomez. So Gabriel starts for Barnes. Result: 4-4-2, Trafford; Silva, De Cuyper, Hill, Gabriel; Wirtz, Gibbs-White, Groß, Gomez; Haaland, Calvert-Lewin. XI EP 58.256 with the captain doubled (58.426 − 0.170). The cost of the rule this week is 0.170 EP; the EP-order XI starts Barnes and benches Gabriel.

Club counts: BHA 3 (De Cuyper, Groß, Gomez), LEE 3 (Trafford, Justin, Calvert-Lewin), BOU 2 (Hill, Silva), one each for ARS, LIV, NFO, NEW, MCI, TOT, EVE.

### 3. Bench

Keepers: a playing pair. Trafford 3.580 starts over Kinsky 3.436; the pair is inside C8's band with level shares, so EP order stands. Kinsky → Tzolakis fails after the band-low drop (adj −3.213 / −3.420).

Outfield bench in EP order: Barnes 4.473, Barry 4.134, Justin 3.583. Barnes and Barry are 0.339 apart and Barry and Justin 0.551, so C8 does not apply. All three start for their clubs (p_start 0.95, 0.94, 0.93); no slot is dead. The dead E.Le Fée slot (p_start 0.25, the hole carried from GW16) is closed by the Wirtz move.

### 4. Swap pass

```
baseline: blend 346.349 prior 321.398
legal single moves: 1634 (pool 435); top 10 by blend net of the band-low drop (raw blend | raw prior | drop | adj blend / prior):
  1 | Isak → Calvert-Lewin | +5.359 | -4.006 | drop 0.000 | adj +5.359 / -4.006 | bank 3.0 | p4₃ 0.56 | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0) | passes free gate
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  2 | Gibbs-White → Wirtz | +0.835 | +1.978 | drop 0.142 | adj +0.693 / +1.836 | bank 0.2 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0))
      sold_points_form: Gibbs-White actual − EP -2.64 a round over GW14–GW16 ≤ -1.00
  3 | Justin → Thiaw | +0.073 | -1.579 | drop -0.558 | adj +0.631 / -1.021 | bank 0.0 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.39 < 0)
  4 | E.Le Fée → Kluivert | +0.399 | +0.078 | drop -0.072 | adj +0.471 / +0.150 | bank 0.1 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0) | fails (blend < 1.5 (ft_held 0.0)) | n/a: sold_own_form
  5 | Justin → Cash | -0.095 | -2.479 | drop -0.558 | adj +0.463 / -1.921 | bank 0.6 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −1.46 < 0)
      bought_club_form: Cash's club AVL xG for − against +1.24 per match over GW14–GW16 (3 matches) ≥ +0.50
  6 | Justin → Mings | -0.095 | -2.479 | drop -0.558 | adj +0.463 / -1.921 | bank 0.5 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0) | fails (blend + prior −1.46 < 0) | n/a: bought_form
      bought_club_form: Mings's club AVL xG for − against +1.24 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Mings actual − EP +1.90 a round over GW14–GW16 ≥ +1.00
  7 | Justin → Pau | -0.095 | -2.479 | drop -0.558 | adj +0.463 / -1.921 | bank 0.5 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −1.46 < 0)
      bought_club_form: Pau's club AVL xG for − against +1.24 per match over GW14–GW16 (3 matches) ≥ +0.50
  8 | Justin → Maatsen | -0.095 | -2.170 | drop -0.558 | adj +0.463 / -1.612 | bank 0.5 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0) | fails (blend + prior −1.15 < 0)
      bought_club_form: Maatsen's club AVL xG for − against +1.24 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Maatsen actual − EP +2.25 a round over GW14–GW16 ≥ +1.00
  9 | Justin → Disasi | -0.095 | -2.479 | drop -0.558 | adj +0.463 / -1.921 | bank 0.5 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend + prior −1.46 < 0)
      bought_points_form: Disasi actual − EP +1.17 a round over GW14–GW16 ≥ +1.00
  10 | Justin → Richards | -0.095 | -2.144 | drop -0.558 | adj +0.463 / -1.586 | bank 0.1 | p4₃ - | ret5 0/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −1.12 < 0)
plan: none — blend +0.000 prior +0.000; drop 0.000, adj blend +0.000 prior +0.000; bank 0.4; transfers 0 (free 4, hits 0); FT next 5
after plan, best single: Isak → Calvert-Lewin +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
reference (greedy): Isak → Calvert-Lewin +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 (bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)), E.Le Fée → Wirtz +3.857 / +5.050, drop 0.078, adj +3.779 / +4.972 (bar 1.5 (ft_held 0.0)) — blend +9.216 prior +1.044; drop 0.078, adj blend +9.138 prior +0.966
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
tie-break move: none within 0.5
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | Barry → Calvert-Lewin + Justin → Davies | +8.756 | +0.803 | drop -0.558 | adj +9.314 / +1.361 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0)
      sold_club_form: Barry's club EVE xG for − against -0.72 per match over GW14–GW16 (3 matches) ≤ -0.50
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  2 | E.Le Fée → Wirtz + Isak → Calvert-Lewin | +9.216 | +1.044 | drop 0.078 | adj +9.138 / +0.966 | bank 0.5 | bars 1.5 (ft_held 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      sold_own_form: Isak xG+xA/90 0.33 over GW14–GW16 (218 min) v model 0.59: ratio 0.55 < 0.6
      sold_points_form: Isak actual − EP -2.69 a round over GW14–GW16 ≤ -1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  3 | Barry → Calvert-Lewin + E.Le Fée → Williams-Barnett | +8.756 | +2.874 | drop -0.207 | adj +8.963 / +3.081 | bank 0.7 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0)
      sold_club_form: Barry's club EVE xG for − against -0.72 per match over GW14–GW16 (3 matches) ≤ -0.50
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  4 | Barry → Calvert-Lewin + Kinsky → Dubravka | +8.695 | +2.881 | drop 0.000 | adj +8.695 / +2.881 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0)
      sold_club_form: Barry's club EVE xG for − against -0.72 per match over GW14–GW16 (3 matches) ≤ -0.50
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
      sold_points_form: Kinsky actual − EP -1.63 a round over GW14–GW16 ≤ -1.00
  5 | E.Le Fée → B.Fernandes + Haaland → Calvert-Lewin | +8.093 | +1.849 | drop -0.207 | adj +8.300 / +2.056 | bank 3.5 | bars 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      bought_club_form: B.Fernandes's club MUN xG for − against +1.20 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: B.Fernandes actual − EP +6.09 a round over GW14–GW16 ≥ +1.00
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£0.2m | E.Le Fée → Maddison | +1.620 | +3.777 | drop -0.207 | adj +1.827 / +3.984 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | n/a: sold_own_form
      bought_points_form: Maddison actual − EP +1.69 a round over GW14–GW16 ≥ +1.00
  2 | +£0.5m | Barry → Calvert-Lewin | +8.756 | +2.881 | drop 0.000 | adj +8.756 / +2.881 | bar 1.5 (ft_held 0.0, sold_club_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      sold_club_form: Barry's club EVE xG for − against -0.72 per match over GW14–GW16 (3 matches) ≤ -0.50
      bought_form: Calvert-Lewin xG+xA/90 1.34 over GW14–GW16 (270 min) v model 0.89: ratio 1.51 ≥ 1.5
      bought_club_form: Calvert-Lewin's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Calvert-Lewin actual − EP +4.33 a round over GW14–GW16 ≥ +1.00
  3 | +£0.6m | Justin → Muharemović | +1.557 | -1.008 | drop 0.012 | adj +1.545 / -1.020 | bar 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0)
      bought_club_form: Muharemović's club LEE xG for − against +0.99 per match over GW14–GW16 (3 matches) ≥ +0.50
      bought_points_form: Muharemović actual − EP +1.50 a round over GW14–GW16 ≥ +1.00
```

No `tie-break group:` line is printed; `tie-break move: none within 0.5`. The graded plan's own line reads `tie-break: none in band`.

Move named by an open suggestion (S15, sell an out-of-form player for a cheaper in-form one): Isak → Calvert-Lewin, graded in the plan above as `move Isak → Calvert-Lewin: +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate`. No other open row names a move.

Rejected alternatives:

| Move or plan | objective figures (adj blend / prior) | Why not |
|---|---|---|
| Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison | +9.264 / +4.177, PASS | see "Two passing plans": +0.126 on blend for a third free transfer; third move 0.175 over its bar on a flagged, HIGH-tagged player |
| Barry → Calvert-Lewin, Justin → Davies | +9.314 / +1.361 | Justin → Davies fails: adj +0.558 / −1.520 (blend + prior −0.96 < 0); it only pays for the buy and leaves two dead bench slots |
| Barry → Calvert-Lewin, E.Le Fée → Williams-Barnett | +8.963 / +3.081 | E.Le Fée → Williams-Barnett fails: adj +0.207 < bar 1.5; plan below the reference |
| Barry → Calvert-Lewin, Kinsky → Dubravka | +8.695 / +2.881 | Kinsky → Dubravka fails: adj −0.061 / +0.000; plan below the reference |
| Barry → Calvert-Lewin alone | +8.756 / +2.881 (bank unlock row) | `cannot afford — bank after -0.5`; every sale that pays for it fails its own bar |
| E.Le Fée → Wirtz alone | — | `cannot afford — bank after -2.1` |
| Isak → Calvert-Lewin, E.Le Fée → Mbeumo | +8.637 / −1.118 | both moves pass, but the plan is 0.501 below the reference |
| the same with Justin → Muharemović | +9.860 / −2.122 | Justin → Muharemović fails: adj +1.223 < bar 1.5 |
| Isak → Calvert-Lewin, E.Le Fée → Wirtz, Justin → Thiaw | +9.729 / +0.346 | Justin → Thiaw fails: adj +0.591 / −0.620 (blend + prior −0.03 < 0) |
| Isak → Calvert-Lewin, Barry → N.Jackson, E.Le Fée → Maddison | +8.884 / +0.555 | E.Le Fée → Maddison fails beside N.Jackson: adj +1.294 < bar 1.5 |
| Isak → Calvert-Lewin, Barry → N.Jackson, E.Le Fée → Ødegaard | +8.245 / −2.361 | E.Le Fée → Ødegaard fails: adj +0.655 < bar 1.5 |
| Isak → Calvert-Lewin, Barnes → Wirtz, E.Le Fée → Maddison | +8.147 / +2.498 | Barnes → Wirtz fails: adj +0.961 < bar 1.5 |
| Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Kluivert | +7.925 / +0.369 | E.Le Fée → Kluivert fails: adj +0.336 < bar 1.5 |
| Isak → Calvert-Lewin, Barry → Thiago | +7.589 / +0.219 | a further free move passes (E.Le Fée → Maddison) |
| Isak → Calvert-Lewin alone | +5.359 / −4.006 | a further free move passes (E.Le Fée → Wirtz) |
| Haaland → Calvert-Lewin, E.Le Fée → B.Fernandes | +8.300 / +2.056 | Haaland → Calvert-Lewin fails: adj −3.022 / −7.766 |
| Gibbs-White → Wirtz | +0.693 / +1.836 | blend < bar 1.5 (singles row 2) |
| Kinsky → Tzolakis | −3.213 / −3.420 | fails after the band-low drop of 3.420 for six banded Hull weeks (C4/C12) |
| none (bank) | +0.000 / +0.000 | a further free move passes (Isak → Calvert-Lewin); banking would also reach the cap of 5 |

Verbatim `plan:` and `verdict:` lines:

```
--moves 379:346,542:366
plan: Isak → Calvert-Lewin, E.Le Fée → Wirtz — blend +9.216 prior +1.044; drop 0.078, adj blend +9.138 prior +0.966; bank 0.5; transfers 2 (free 4, hits 0); FT next 3
verdict: PASS — Isak → Calvert-Lewin against bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0); E.Le Fée → Wirtz against bar 1.5 (ft_held 0.0)
--moves 379:346,249:106,542:515
plan: Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison — blend +9.057 prior +3.970; drop -0.207, adj blend +9.264 prior +4.177; bank 0.1; transfers 3 (free 4, hits 0); FT next 2
verdict: PASS — Isak → Calvert-Lewin against bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0); Barry → Thiago against bar 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0); E.Le Fée → Maddison against bar 1.5 (ft_held 0.0, bought_points_form 0.0)
--moves 249:346,332:508
plan: Barry → Calvert-Lewin, Justin → Davies — blend +8.756 prior +0.803; drop -0.558, adj blend +9.314 prior +1.361; bank 0.2; transfers 2 (free 4, hits 0); FT next 3
verdict: FAIL: Justin → Davies +0.000 / -2.078, drop -0.558, adj +0.558 / -1.520 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0), blend + prior ≥ 0)
--moves 249:346,542:601
plan: Barry → Calvert-Lewin, E.Le Fée → Williams-Barnett — blend +8.756 prior +2.874; drop -0.207, adj blend +8.963 prior +3.081; bank 0.7; transfers 2 (free 4, hits 0); FT next 3
verdict: FAIL: E.Le Fée → Williams-Barnett +0.000 / -0.007, drop -0.207, adj +0.207 / +0.200 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0), blend + prior ≥ 0); plan gain +8.963 below the blend-only greedy reference +9.138
--moves 249:346,496:497
plan: Barry → Calvert-Lewin, Kinsky → Dubravka — blend +8.695 prior +2.881; drop 0.000, adj blend +8.695 prior +2.881; bank 0.2; transfers 2 (free 4, hits 0); FT next 3
verdict: FAIL: Kinsky → Dubravka -0.061 / +0.000, drop 0.000, adj -0.061 / +0.000 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0), blend + prior ≥ 0); plan gain +8.695 below the blend-only greedy reference +9.138
--moves 249:346
error: Barry → Calvert-Lewin: cannot afford — bank after -0.5
--moves 542:366
error: E.Le Fée → Wirtz: cannot afford — bank after -2.1
--moves 379:346,542:427
plan: Isak → Calvert-Lewin, E.Le Fée → Mbeumo — blend +8.430 prior -1.325; drop -0.207, adj blend +8.637 prior -1.118; bank 1.1; transfers 2 (free 4, hits 0); FT next 3
verdict: FAIL: plan gain +8.637 below the blend-only greedy reference +9.138
--moves 379:346,542:427,332:334
plan: Isak → Calvert-Lewin, E.Le Fée → Mbeumo, Justin → Muharemović — blend +9.665 prior -2.317; drop -0.195, adj blend +9.860 prior -2.122; bank 0.1; transfers 3 (free 4, hits 0); FT next 2
verdict: FAIL: Justin → Muharemović +1.235 / -0.992, drop 0.012, adj +1.223 / -1.004 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0), blend + prior ≥ 0)
--moves 379:346,542:366,332:445
plan: Isak → Calvert-Lewin, E.Le Fée → Wirtz, Justin → Thiaw — blend +9.249 prior -0.134; drop -0.480, adj blend +9.729 prior +0.346; bank 0.1; transfers 3 (free 4, hits 0); FT next 2
verdict: FAIL: Justin → Thiaw +0.033 / -1.178, drop -0.558, adj +0.591 / -0.620 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0), blend + prior ≥ 0)
--moves 379:346,249:166,542:515
plan: Isak → Calvert-Lewin, Barry → N.Jackson, E.Le Fée → Maddison — blend +8.677 prior +0.348; drop -0.207, adj blend +8.884 prior +0.555; bank 1.0; transfers 3 (free 4, hits 0); FT next 2
verdict: FAIL: E.Le Fée → Maddison +1.087 / +3.794, drop -0.207, adj +1.294 / +4.001 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, bought_points_form 0.0), blend + prior ≥ 0); plan gain +8.884 below the blend-only greedy reference +9.138
--moves 379:346,249:166,542:15
plan: Isak → Calvert-Lewin, Barry → N.Jackson, E.Le Fée → Ødegaard — blend +8.323 prior -2.283; drop 0.078, adj blend +8.245 prior -2.361; bank 0.4; transfers 3 (free 4, hits 0); FT next 2
verdict: FAIL: E.Le Fée → Ødegaard +0.733 / +1.163, drop 0.078, adj +0.655 / +1.085 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, bought_points_form 0.0), blend + prior ≥ 0); plan gain +8.245 below the blend-only greedy reference +9.138
--moves 379:346,453:366,542:515
plan: Isak → Calvert-Lewin, Barnes → Wirtz, E.Le Fée → Maddison — blend +8.225 prior +2.576; drop 0.078, adj blend +8.147 prior +2.498; bank 0.6; transfers 3 (free 4, hits 0); FT next 2
verdict: FAIL: Barnes → Wirtz +1.246 / +2.805, drop 0.285, adj +0.961 / +2.520 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0), blend + prior ≥ 0); plan gain +8.147 below the blend-only greedy reference +9.138
--moves 379:346,249:106,542:70
plan: Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Kluivert — blend +7.853 prior +0.297; drop -0.072, adj blend +7.925 prior +0.369; bank 0.4; transfers 3 (free 4, hits 0); FT next 2
verdict: FAIL: E.Le Fée → Kluivert +0.264 / +0.078, drop -0.072, adj +0.336 / +0.150 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0), blend + prior ≥ 0); plan gain +7.925 below the blend-only greedy reference +9.138
--moves 379:346,249:106
plan: Isak → Calvert-Lewin, Barry → Thiago — blend +7.589 prior +0.219; drop 0.000, adj blend +7.589 prior +0.219; bank 0.7; transfers 2 (free 4, hits 0); FT next 3
verdict: FAIL: further free move passes: E.Le Fée → Maddison +1.468 / +3.751, drop -0.207, adj +1.675 / +3.958 (bar 1.5 (ft_held 0.0, bought_points_form 0.0)); plan gain +7.589 below the blend-only greedy reference +9.138
--moves 379:346
plan: Isak → Calvert-Lewin — blend +5.359 prior -4.006; drop 0.000, adj blend +5.359 prior -4.006; bank 3.0; transfers 1 (free 4, hits 0); FT next 4
verdict: FAIL: further free move passes: E.Le Fée → Wirtz +3.857 / +5.050, drop 0.078, adj +3.779 / +4.972 (bar 1.5 (ft_held 0.0)); plan gain +5.359 below the blend-only greedy reference +9.138
--moves 411:346,542:426
plan: Haaland → Calvert-Lewin, E.Le Fée → B.Fernandes — blend +8.093 prior +1.849; drop -0.207, adj blend +8.300 prior +2.056; bank 3.5; transfers 2 (free 4, hits 0); FT next 3
verdict: FAIL: Haaland → Calvert-Lewin -3.022 / -7.766, drop 0.000, adj -3.022 / -7.766 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0), blend + prior ≥ 0); further free move passes: Gomez → Wirtz +2.726 / +4.737, drop 0.285, adj +2.441 / +4.452 (bar 1.5 (ft_held 0.0)); plan gain +8.300 below the blend-only greedy reference +9.138
--moves 496:572
plan: Kinsky → Tzolakis — blend +0.207 prior +0.000; drop 3.420, adj blend -3.213 prior -3.420; bank 0.2; transfers 1 (free 4, hits 0); FT next 4
verdict: FAIL: Kinsky → Tzolakis +0.207 / +0.000, drop 3.420, adj -3.213 / -3.420 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0), blend + prior ≥ 0); further free move passes: Isak → Calvert-Lewin +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 (bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)); plan gain -3.213 below the blend-only greedy reference +9.138
--moves none
plan: none — blend +0.000 prior +0.000; drop 0.000, adj blend +0.000 prior +0.000; bank 0.4; transfers 0 (free 4, hits 0); FT next 5
verdict: FAIL: further free move passes: Isak → Calvert-Lewin +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 (bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)); plan gain +0.000 below the blend-only greedy reference +9.138
```

After the plan the best single is `Justin → Thiaw +0.033 / -1.178, drop -0.558, adj +0.591 / -0.620 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.03 < 0)`, so no further move passes with the two free transfers left.

## Accepted risks

- **Calvert-Lewin's rate.** The FWD analyst flags `xG EP>club` on a default rate (implied share of Leeds' xG 0.57, taken this season 0.39), so his EP may be high. The flag is a reading aid, not an override, and the transfer rule prices the doubt through prior-only: the move reads −4.006 there and passes on blend + prior +1.353. The form conditions behind the blend all hold (`bought_form` ratio 1.51, `bought_club_form` +0.99, `bought_points_form` +4.33 a round), and so do Isak's (`sold_own_form` ratio 0.55, `sold_points_form` −2.69 a round). If the recent rate is a run of good matches and not a level, this move gives up a £9.1m forward for less than the blend shows.
- **Prior-only for the plan is +0.966**, all of it from the Wirtz move (+4.972) set against the Calvert-Lewin move (−4.006). No hit is taken, so C14 does not bind.
- **Banded weeks, transfers in.** Wirtz: Liverpool at Hull (GW17) and v Coventry (GW19); the move's drop is 0.078 and it passes after it (adj +3.779 / +4.972). Calvert-Lewin is a forward, drop 0.000.
- **Banded weeks, held players** (they start on EP order whatever the band): Trafford and Justin, Leeds at Hull (GW18); Gabriel, Arsenal v Ipswich (GW19) and at Hull (GW21); Gibbs-White, Forest v Hull (GW20); Hill and Silva, Bournemouth v Ipswich (GW21).
- **Three Leeds players** (Trafford, Justin, Calvert-Lewin): the club limit is full, so Muharemović and Elvedi cannot be bought without a Leeds sale.

Analyst escalations weighed: Calvert-Lewin is bought with the flag stated above. N.Jackson, B.Fernandes, Mbeumo and Maddison (all `EP>club`) are not bought; Maddison's flag and HIGH tag are part of why the three-move alternative is not proposed. Palmer (p_start 0.88 after an unexplained bench appearance) is in no plan tried. Hume (HIGH), Tzolakis and Rushworth (promoted-club clean sheets) are not bought; Kinsky → Tzolakis fails the band-low test. Saliba and Konsa are in no plan tried.

## Captaincy

`objective` prints a `captain band-low top 5` line, so that ranking replaces the undiscounted one:

`captain band-low top 5 (GW17 EP − band-low drop; differs, so it replaces the ranking above): Haaland 6.288 (drop 0.000) 0.94, Calvert-Lewin 5.452 (drop 0.000) 0.94, Gibbs-White 4.724 (drop 0.000) 0.95, Silva 4.716 (drop 0.000) 0.95, Groß 4.655 (drop 0.000) 0.95`

All five are in the XI after the C20 swap. Captain Haaland 6.288, 0.836 clear of Calvert-Lewin 5.452: outside the 0.5 band, no tie-break. Vice Calvert-Lewin 5.452, 0.728 clear of Gibbs-White 4.724. Wirtz (4.786 undiscounted) drops out of the top five on the Hull band.

## Chips

Chip: none. All four set-1 chips are played (wildcard GW8, 3xc GW9, bboost GW12, freehit GW14). Set 2 opens at GW20:

```
chip freehit GW20–38: GW20 +4.910 / +1.389, GW21 +2.983 / +1.445, GW22 +5.243 / +2.549 — verdict: opens GW20
chip bboost GW20–38: GW20 +13.872 / +12.868, GW21 +14.648 / +13.965, GW22 +15.171 / +13.586 — verdict: opens GW20
```

Neither window is expiring, so nothing is played or earmarked on these lines.

## Squad

| Slot | Player | Club | Pos | Price | EP6 | GW17 EP |
|---|---|---|---|---:|---:|---:|
| 1 | Trafford | LEE | GKP | 5.2 | 22.27 | 3.580 |
| 2 | Silva | BOU | DEF | 5.3 | 29.74 | 4.716 |
| 3 | De Cuyper | BHA | DEF | 5.8 | 26.80 | 4.647 |
| 4 | Hill | BOU | DEF | 6.0 | 27.04 | 4.420 |
| 5 | Gabriel (C20) | ARS | DEF | 8.3 | 27.54 | 4.303 |
| 6 | Wirtz (in) | LIV | MID | 8.1 | 29.25 | 4.786 |
| 7 | Gibbs-White | NFO | MID | 8.0 | 28.42 | 4.724 |
| 8 | Groß | BHA | MID | 6.4 | 27.90 | 4.655 |
| 9 | Gomez | BHA | MID | 5.1 | 26.34 | 4.397 |
| 10 | Haaland (C) | MCI | FWD | 15.9 | 36.47 | 6.288 |
| 11 | Calvert-Lewin (in, VC) | LEE | FWD | 6.5 | 33.91 | 5.452 |
| 12 | Kinsky | TOT | GKP | 4.5 | 20.60 | 3.436 |
| 13 | Barnes | NEW | MID | 6.6 | 27.87 | 4.473 |
| 14 | Barry | EVE | FWD | 5.7 | 24.05 | 4.134 |
| 15 | Justin | LEE | DEF | 4.6 | 22.87 | 3.583 |

Prices are bootstrap now_cost; the budget is graded on selling prices from the sell file. Formation 4-4-2. Bank £0.5m; team value £100.6m (selling prices £100.1m + bank £0.5m: the sell file's £100.6m budget, unchanged by the two moves).

Gate ids: 385,566,115,60,4,366,480,124,127,411,346,496,453,249,332

Provisional chip plan: none — all four set-1 chips are played (wildcard GW8, 3xc GW9, bboost GW12, freehit GW14). Set 2 opens at GW20 (`verdict: opens GW20` on both chip lines); nothing is earmarked yet.

Bench check: none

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
| S8 | 7 | standing | honoured: both players bought have started 16 of 16 (Calvert-Lewin ret5 3/5; Wirtz LOW tag, no share flag); `tie-break move: none within 0.5` and no `tie-break group:` line is printed, so no squad tie is open to this row; the other passing plan (Barry → Thiago and E.Le Fée → Maddison in place of E.Le Fée → Wirtz, adj +9.264 against +9.138) was turned down on the free transfer it costs and on Maddison's HIGH tag and xA share flag, which is also what this row asks for, so the plan is the same without it; captain Haaland 6.288 leads Calvert-Lewin 5.452 by 0.836, outside 0.5; EP6 delta of the row 0.00 |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: one single passes from the squad as held (Isak → Calvert-Lewin +5.359) and `tie-break move: none within 0.5`, so no two passing moves with different players sold are within 0.5; EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |
| S12 | 13 | withdrawn | retracted by S13 |
| S13 | 13 | followed | withdraws S12 |
| S14 | 13 | followed | Mbeumo sold for Gibbs-White (£7.8m v his £7.7m sale), +2.048 blend / +0.568 prior-only against bar 1.5 as objective prints it, +1.906 / +0.426 after the NFO v HUL band-low drop; it is the greedy reference, so the plan is the same without this row: EP6 delta 0.00; not taken: Wirtz, Mbeumo → Wirtz −1.241 / +1.006 fails the free gate (blend + prior −0.23 < 0) |
| S15 | 13 | standing | honoured this week: Isak (sold_own_form and sold_points_form both hold) is sold for Calvert-Lewin, £2.6m cheaper than his £9.1m sale and with bought_form, bought_club_form and bought_points_form all holding, adj +5.359 / −4.006 against bar 1.5 as objective prints it; every condition adjustment is 0.0 (tracked), so no lower out-of-form bar was used; objective reaches the move unaided, EP6 delta of the row 0.00; not taken: the money saved is not kept in the bank, £2.5m of it buys Wirtz for E.Le Fée (adj +3.779 / +4.972), because with it unspent a further free move passes |
| S16 | 13 | standing | the every-move part is in force through objective: base bar 1.5 on every row; it decided nothing this week, since both moves made also clear the earlier 2.0 (+5.359 and +3.779); the lower out-of-form bar is not numbered yet: sold_own_form and sold_points_form hold for Isak and print 0.0 (tracked); stays standing until objective carries that number, never set by hand here; EP6 delta of the row 0.00 |

Malformed: none

## STATE

```yaml
# free_transfers_banked = FTs available at the GW18 deadline: 4 live at GW17 (sell file, relayed) − 2 used + 1 accrued = 3 (objective: FT next 3).
# team_value 100.6 = selling-price sum 100.1 + bank 0.5, the sell file's budget; the two sales (9.1 + 5.6) pay for the two buys (6.5 + 8.1) and add 0.1 to the bank.
gw: 17
team_id: 8455344
team_value: 100.6
bank: 0.5
free_transfers_banked: 3
chip: null
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
  - {chip: bboost, gw: 12}
  - {chip: freehit, gw: 14}
transfers_made:
  - {out: Isak, in: Calvert-Lewin, cost: 0}
  - {out: E.Le Fée, in: Wirtz, cost: 0}
chip_plan: []
picks:
  - {id: 385, name: Trafford, position: 1, captain: false, vice: false}
  - {id: 566, name: Silva, position: 2, captain: false, vice: false}
  - {id: 115, name: De Cuyper, position: 3, captain: false, vice: false}
  - {id: 60, name: Hill, position: 4, captain: false, vice: false}
  - {id: 4, name: Gabriel, position: 5, captain: false, vice: false}
  - {id: 366, name: Wirtz, position: 6, captain: false, vice: false}
  - {id: 480, name: Gibbs-White, position: 7, captain: false, vice: false}
  - {id: 124, name: Groß, position: 8, captain: false, vice: false}
  - {id: 127, name: Gomez, position: 9, captain: false, vice: false}
  - {id: 411, name: Haaland, position: 10, captain: true, vice: false}
  - {id: 346, name: Calvert-Lewin, position: 11, captain: false, vice: true}
  - {id: 496, name: Kinsky, position: 12, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 13, captain: false, vice: false}
  - {id: 249, name: Barry, position: 14, captain: false, vice: false}
  - {id: 332, name: Justin, position: 15, captain: false, vice: false}
```
