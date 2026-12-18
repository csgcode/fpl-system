# GW16 squad proposal (weekly cycle)

Scored with `uv run python -m fpl objective --gw 16 --sell-file data/executor/gw16/sell-prices.json` (model 818bf3ed). Every EP figure below is copied from its output.

## Decision

- Transfers: Tavernier → Groß (sell £6.4m, buy £6.3m), Van Hecke → Silva (sell £5.1m, buy £5.2m). No hit. Bank stays £0.4m.
- Free transfers: 5 held, 2 used, 4 carried into GW17.
- Captain Haaland, vice Groß. Chip: none.
- Predicted GW16 points (XI + captain): 62.510.

**`objective` returns `verdict: FAIL` for this plan and for every other plan tried, banking included.** The plan below is the highest-blend plan that meets the written transfer rule in full; the one check it fails is the comparison with the greedy reference, and the greedy reference fails the transfer rule itself. See "Why no plan passes" before approving.

## objective output

```
objective gw16 — horizon GW16–GW21; squad from data/decisions/gw15/final.md
sell basis: relayed (Σ sell 100.1 + bank 0.4 = 100.5); sell file data/executor/gw16/sell-prices.json (my-team read 2026-12-18 09:19 UTC, free transfers 5)
transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), sold_own_form 0.0 (tracked), sold_club_form 0.0 (tracked), sold_points_form 0.0 (tracked), bought_form 0.0 (tracked), bought_club_form 0.0 (tracked), bought_points_form 0.0 (tracked)
  ft_held: 5 free transfers held (≥ 3)
plan: Tavernier → Groß, Van Hecke → Silva — blend +5.757 prior -2.483; drop 1.012, adj blend +4.745 prior -3.496; bank 0.4; transfers 2 (free 5, hits 0); FT next 4
  move Tavernier → Groß: +2.728 / -2.911, drop -0.128, adj +2.856 / -2.784 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0): passes free gate
  move Van Hecke → Silva: +2.821 / +0.403, drop 1.140, adj +1.681 / -0.737 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): passes free gate
after plan, best single: Isak → Mateta +1.374 / -3.463, drop 0.000, adj +1.374 / -3.463 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0): fails (blend + prior −2.09 < 0)
reference (greedy): Tavernier → Groß +2.936 / -2.886, drop -0.128, adj +3.063 / -2.758 (bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0)), Van Hecke → Muharemović +3.056 / +0.359, drop 0.570, adj +2.486 / -0.211 (bar 1.5 (ft_held 0.0, sold_points_form 0.0)) — blend +5.992 prior -2.527; drop 0.442, adj blend +5.550 prior -2.969
tie-break move: Tavernier → Groß +3.063 v Tavernier → Ødegaard +2.566 — winner Tavernier → Groß (blend)
tie-break group: Tavernier winner Groß (decided by blend)
tie-break: plan takes Tavernier → Groß
verdict: FAIL: plan gain +4.745 below the blend-only greedy reference +5.550
GW16 XI 4-4-2 62.510: Trafford, Hill, De Cuyper, Silva, Gabriel, Groß, Gibbs-White, Gomez, Barnes, Haaland, Isak; captain top 5: Haaland 6.685 0.94, Hill 5.486 0.95, Groß 5.451 0.95, De Cuyper 5.362 0.95, Gibbs-White 5.239 0.95
captain band-low top 5 (GW16 EP − band-low drop; differs, so it replaces the ranking above): Haaland 6.685 (drop 0.000) 0.94, Groß 5.308 (drop 0.142) 0.95, Gibbs-White 5.239 (drop 0.000) 0.95, Hill 4.916 (drop 0.570) 0.95, Gabriel 4.879 (drop 0.000) 0.95
boundary pairs within 0.25: none
bench: Kinsky 3.170, Barry 4.075, Justin 3.228, E.Le Fée 0.000 (p 0.00 — dead)
chip freehit GW20–38: GW20 +4.404 / +1.869, GW21 +4.512 / +2.137 — verdict: opens GW20
chip bboost GW20–38: GW20 +13.706 / +13.516, GW21 +14.413 / +14.049 — verdict: opens GW20
```

`baseline:` and `plan:` are the lines above, verbatim. Sell basis: relayed (sell file, `my-team` read 2026-12-18 09:19 UTC).

## Why no plan passes

The reference is built one move at a time: Tavernier → Groß passes alone (adj +3.063 / -2.758, blend + prior +0.31), then Van Hecke → Muharemović passes on top of it. The plan verdict then re-judges each move as a marginal against the finished plan, and with Muharemović in the squad Tavernier → Groß reads +2.684 / -2.711, blend + prior −0.03. So the reference fails the rule it is the yardstick for, and any plan that keeps the rule falls more than 0.05 below it.

| Plan | adj blend / prior | Transfer rule (each marginal, no further move) | Reference check |
|---|---|---|---|
| Tavernier → Groß, Van Hecke → Silva (proposed) | +4.745 / -3.496 | holds: +2.856 / -2.784 and +1.681 / -0.737, both pass; best further single Isak → Mateta fails | fails by 0.805 |
| Van Hecke → Muharemović alone | +2.866 / -0.258 | holds: passes; best further single Tavernier → Groß fails (blend + prior −0.03 < 0) | fails by 2.684 |
| Tavernier → Groß, Van Hecke → Muharemović (the reference) | +5.550 / -2.969 | breaks: Tavernier → Groß fails (blend + prior −0.03 < 0) | equal |
| Tavernier → Groß, Van Hecke → Jacquet | +4.569 / -3.102 | breaks: Tavernier → Groß fails (blend + prior −0.12 < 0) | fails |
| Tavernier → Groß alone | +3.063 / -2.758 | breaks: further free move passes (Van Hecke → Muharemović) | fails |
| none (bank) | +0.000 / +0.000 | breaks: further free move passes (Tavernier → Groß) | fails |

Two plans keep the transfer rule. The proposed one has the higher blend gain (+4.745 against +2.866) and is the one the standing steer S15 points at. Its weak points, stated plainly:

- It buys Silva where Muharemović is the better single replacement for Van Hecke (adj +2.866 against +1.889 alone). Silva is taken because the Groß move keeps its rule beside him (+0.07) and not beside Muharemović (−0.03). Both margins are far inside the model's error.
- Prior-only is −3.496 for the plan, almost all of it Tavernier → Groß (-2.784). The single-move alternative is −0.258.
- Silva's gain leans on banded clean sheets: drop 1.140 of a raw +2.821 (BOU v COV GW16, v IPS GW21). After the drop it clears the bar by 0.181.

If the reviewer or the user reads the 0.03 miss as noise in the other direction, the alternative is Van Hecke → Muharemović alone, which keeps 5 free transfers for GW17 and leaves Tavernier → Groß to be re-judged then.

Verbatim verdict lines:

```
--moves 68:124,112:566
verdict: FAIL: plan gain +4.745 below the blend-only greedy reference +5.550
--moves 112:334
verdict: FAIL: plan gain +2.866 below the blend-only greedy reference +5.550
--moves 68:124,112:334
verdict: FAIL: Tavernier → Groß +2.556 / -2.839, drop -0.128, adj +2.684 / -2.711 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0), blend + prior ≥ 0)
--moves 68:124,112:362
verdict: FAIL: Tavernier → Groß +2.533 / -2.911, drop -0.128, adj +2.661 / -2.784 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0), blend + prior ≥ 0); plan gain +4.569 below the blend-only greedy reference +5.550
--moves 68:124
verdict: FAIL: further free move passes: Van Hecke → Muharemović +3.056 / +0.359, drop 0.570, adj +2.486 / -0.211 (bar 1.5 (ft_held 0.0, sold_points_form 0.0)); plan gain +3.063 below the blend-only greedy reference +5.550
--moves none
verdict: FAIL: further free move passes: Tavernier → Groß +2.936 / -2.886, drop -0.128, adj +3.063 / -2.758 (bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0)); plan gain +0.000 below the blend-only greedy reference +5.550
```

## Heuristic procedure

### 1. Budget skeleton

Premium slots (> £9m): Haaland £15.8m (EP6 36.36) and Isak £9.3m (EP6 28.69). The split test for Isak is in the swap pass: Isak → Mateta frees £2.7m and scores +1.374 / -3.463, which fails (blend + prior −2.09 < 0); paired with the best use of the money (E.Le Fée → Wirtz) the pair reads +6.936 / +1.150 but Isak → Mateta's own marginal still fails, so the premium stays. Haaland has no two-player split that `objective` lists inside the top singles or linked pairs.

### 2. XI

GW16 XI 4-4-2 by EP: Trafford; Hill, De Cuyper, Silva, Gabriel; Groß, Gibbs-White, Gomez, Barnes; Haaland, Isak. `boundary pairs within 0.25: none`, so C20 has nothing to decide (Barnes 4.567 against Barry 4.075).

### 3. Bench

Playing pair of keepers: Trafford 3.903 starts over Kinsky 3.170 (gap 0.733, outside C8's band). Outfield bench in EP order: Barry 4.075, Justin 3.228 (75% knock, p_start 0.72), E.Le Fée 0.000. Barry and Justin are 0.847 apart, so C8 does not apply.

### 4. Swap pass

```
baseline: blend 343.981 prior 329.136
legal single moves: 1756 (pool 447); top 10 by blend net of the band-low drop (raw blend | raw prior | drop | adj blend / prior):
  1 | Tavernier → Groß | +2.936 | -2.886 | drop -0.128 | adj +3.063 / -2.758 | bank 0.5 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0) | passes free gate
      sold_own_form: Tavernier xG+xA/90 0.24 over GW13–GW15 (174 min) v model 0.46: ratio 0.53 < 0.6
      sold_points_form: Tavernier actual − EP -2.80 a round over GW13–GW15 ≤ -1.00
      bought_points_form: Groß actual − EP +1.13 a round over GW13–GW15 ≥ +1.00
  2 | Van Hecke → Muharemović | +3.436 | +0.312 | drop 0.570 | adj +2.866 / -0.258 | bank 0.1 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | passes free gate
      sold_points_form: Van Hecke actual − EP -3.45 a round over GW13–GW15 ≤ -1.00
  3 | Tavernier → Ødegaard | +2.581 | -2.372 | drop 0.015 | adj +2.566 / -2.387 | bank 0.1 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0, bought_points_form 0.0) | passes free gate
      sold_own_form: Tavernier xG+xA/90 0.24 over GW13–GW15 (174 min) v model 0.46: ratio 0.53 < 0.6
      sold_points_form: Tavernier actual − EP -2.80 a round over GW13–GW15 ≤ -1.00
      bought_club_form: Ødegaard's club ARS xG for − against +0.96 per match over GW13–GW15 (3 matches) ≥ +0.50
      bought_points_form: Ødegaard actual − EP +2.50 a round over GW13–GW15 ≥ +1.00
  4 | Van Hecke → Jacquet | +3.048 | +0.821 | drop 1.140 | adj +1.908 / -0.319 | bank 0.3 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | passes free gate
      sold_points_form: Van Hecke actual − EP -3.45 a round over GW13–GW15 ≤ -1.00
  5 | Van Hecke → Silva | +3.029 | +0.428 | drop 1.140 | adj +1.889 / -0.712 | bank 0.3 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | passes free gate
      sold_points_form: Van Hecke actual − EP -3.45 a round over GW13–GW15 ≤ -1.00
  6 | Isak → Mateta | +1.374 | -3.463 | drop 0.000 | adj +1.374 / -3.463 | bank 3.1 | p4₃ 0.47 | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0) | fails (blend + prior −2.09 < 0)
      sold_own_form: Isak xG+xA/90 0.34 over GW13–GW15 (232 min) v model 0.59: ratio 0.58 < 0.6
      sold_points_form: Isak actual − EP -2.94 a round over GW13–GW15 ≤ -1.00
      bought_points_form: Mateta actual − EP +7.91 a round over GW13–GW15 ≥ +1.00
  7 | E.Le Fée → Anthony | +1.540 | +0.000 | drop 0.189 | adj +1.351 / -0.189 | bank 0.1 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0)) | n/a: sold_own_form
      sold_club_form: E.Le Fée's club SUN xG for − against -0.69 per match over GW13–GW15 (3 matches) ≤ -0.50
      bought_points_form: Anthony actual − EP +1.68 a round over GW13–GW15 ≥ +1.00
  8 | Barnes → Groß | +1.433 | -1.752 | drop 0.142 | adj +1.290 / -1.894 | bank 0.4 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend + prior −0.60 < 0)
      bought_points_form: Groß actual − EP +1.13 a round over GW13–GW15 ≥ +1.00
  9 | Van Hecke → Branthwaite | +1.667 | -0.294 | drop 0.570 | adj +1.097 / -0.864 | bank 0.0 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -3.45 a round over GW13–GW15 ≤ -1.00
  10 | Justin → O'Nien | +1.018 | -1.196 | drop 0.018 | adj +1.000 / -1.214 | bank 1.0 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0) | fails (blend + prior −0.21 < 0)
      sold_points_form: Justin actual − EP -1.48 a round over GW13–GW15 ≤ -1.00
      bought_points_form: O'Nien actual − EP +3.19 a round over GW13–GW15 ≥ +1.00
plan: none — blend +0.000 prior +0.000; drop 0.000, adj blend +0.000 prior +0.000; bank 0.4; transfers 0 (free 5, hits 0); FT next 5
after plan, best single: Tavernier → Groß +2.936 / -2.886, drop -0.128, adj +3.063 / -2.758 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0): passes free gate
      sold_own_form: Tavernier xG+xA/90 0.24 over GW13–GW15 (174 min) v model 0.46: ratio 0.53 < 0.6
      sold_points_form: Tavernier actual − EP -2.80 a round over GW13–GW15 ≤ -1.00
tie-break move: Tavernier → Groß +3.063 v Tavernier → Ødegaard +2.566 — winner Tavernier → Groß (blend)
tie-break group: Tavernier winner Groß (decided by blend)

linked pairs and bank unlocks (printed only, never graded):
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | E.Le Fée → Wirtz + Isak → Mateta | +7.131 | +1.345 | drop 0.195 | adj +6.936 / +1.150 | bank 0.6 | bars 1.5 (ft_held 0.0, sold_club_form 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0)
  2 | Gomez → Wirtz + Isak → Mateta | +5.670 | +0.612 | drop 0.142 | adj +5.527 / +0.470 | bank 0.0 | bars 1.5 (ft_held 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0)
  3 | E.Le Fée → Groß + Justin → Amass | +4.902 | -0.133 | drop -0.500 | adj +5.402 / +0.367 | bank 0.3 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0)
  4 | Tavernier → Wirtz + Isak → Mateta | +5.153 | -2.112 | drop 0.015 | adj +5.138 / -2.127 | bank 1.4 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0)
  5 | Barry → N.Jackson + Isak → Mateta | +5.115 | -2.509 | drop 0.000 | adj +5.115 / -2.509 | bank 1.6 | bars 1.5 (ft_held 0.0, bought_club_form 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0)
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£0.3m | E.Le Fée → Groß | +4.914 | +0.636 | drop 0.052 | adj +4.861 / +0.584 | bar 1.5 (ft_held 0.0, sold_club_form 0.0, bought_points_form 0.0) | n/a: sold_own_form
  2 | +£0.3m | Justin → Silva | +3.017 | -0.523 | drop 0.588 | adj +2.429 / -1.111 | bar 1.5 (ft_held 0.0, sold_points_form 0.0)
  3 | +£0.3m | Justin → Jacquet | +3.004 | +0.264 | drop 0.588 | adj +2.416 / -0.324 | bar 1.5 (ft_held 0.0, sold_points_form 0.0)
```

Move named by an open suggestion (S15, sell an out-of-form player for a cheaper in-form one): Tavernier → Groß, graded in the plan above as `move Tavernier → Groß: +2.728 / -2.911, drop -0.128, adj +2.856 / -2.784 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0): passes free gate`.

Rejected alternatives:

| Move or plan | objective figures | Why not |
|---|---|---|
| Van Hecke → Muharemović with Tavernier → Groß | plan adj +5.550 / -2.969 | Tavernier → Groß then fails the free gate (blend + prior −0.03 < 0) |
| Tavernier → Ødegaard, Van Hecke → Silva | plan adj +4.247 / -3.099 | Tavernier → Ødegaard fails (blend + prior −0.03 < 0); `tie-break: plan takes Tavernier → Ødegaard, not the winner Tavernier → Groß` |
| Tavernier → Ødegaard, Van Hecke → Muharemović | — | `cannot afford — bank after -0.2` |
| E.Le Fée → Wirtz, Isak → Mateta | plan adj +6.936 / +1.150 | Isak → Mateta's marginal +1.374 / -3.463 fails (blend + prior −2.09 < 0); E.Le Fée → Wirtz alone is unaffordable |
| E.Le Fée → Groß | +4.861 / +0.584 | unaffordable: needs £0.3m more bank; funded by Justin → Amass the funding move fails (adj +0.540 < bar 1.5), by Isak → Mateta it fails as above, by Tavernier → Anthony it fails (blend + prior −4.19 < 0) |
| E.Le Fée → Anthony | adj +1.351 / -0.189 | fails after the band-low drop: blend < bar 1.5 (C4/C12) |
| Van Hecke → Jacquet | adj +1.908 / -0.319 alone | beside Tavernier → Groß it makes that move fail (−0.12); alone it is below Van Hecke → Muharemović |

E.Le Fée is the squad's largest hole (EP 0 in GW16, return date unknown) and every repair found is unaffordable on its own or needs a funding sale that fails its bar. With 4 free transfers left it is the first thing to re-test at GW17.

## Captaincy

`objective` prints a `captain band-low top 5` line, so that ranking replaces the undiscounted one:

`captain band-low top 5 (GW16 EP − band-low drop; differs, so it replaces the ranking above): Haaland 6.685 (drop 0.000) 0.94, Groß 5.308 (drop 0.142) 0.95, Gibbs-White 5.239 (drop 0.000) 0.95, Hill 4.916 (drop 0.570) 0.95, Gabriel 4.879 (drop 0.000) 0.95`

Captain Haaland 6.685, 1.377 clear of Groß 5.308: outside the 0.5 band, no tie-break. Vice Groß 5.308 over Gibbs-White 5.239 (gap 0.069, both p_start 0.95, so the higher EP stands).

## Squad

| Slot | Player | Club | Pos | Price | EP6 | GW16 EP |
|---|---|---|---|---:|---:|---:|
| 1 | Trafford | LEE | GKP | 5.2 | 22.61 | 3.903 |
| 2 | Hill | BOU | DEF | 5.9 | 28.97 | 5.486 |
| 3 | De Cuyper | BHA | DEF | 5.7 | 26.69 | 5.362 |
| 4 | Silva (in) | BOU | DEF | 5.2 | 26.93 | 5.125 |
| 5 | Gabriel | ARS | DEF | 8.3 | 29.47 | 4.879 |
| 6 | Groß (in, VC) | BHA | MID | 6.3 | 29.06 | 5.451 |
| 7 | Gibbs-White | NFO | MID | 8.0 | 29.88 | 5.239 |
| 8 | Gomez | BHA | MID | 5.0 | 25.36 | 4.694 |
| 9 | Barnes | NEW | MID | 6.5 | 27.63 | 4.567 |
| 10 | Haaland (C) | MCI | FWD | 15.8 | 36.36 | 6.685 |
| 11 | Isak | LIV | FWD | 9.3 | 28.69 | 4.434 |
| 12 | Kinsky | TOT | GKP | 4.5 | 19.95 | 3.170 |
| 13 | Barry | EVE | FWD | 5.7 | 25.28 | 4.075 |
| 14 | Justin | LEE | DEF | 4.6 | 22.14 | 3.228 |
| 15 | E.Le Fée | SUN | MID | 5.6 | 12.21 | 0.000 |

Prices are bootstrap now_cost; the budget is graded on selling prices from the sell file. Clubs: BHA 3 (De Cuyper, Groß, Gomez), BOU 2, LEE 2, one each elsewhere. Formation 4-4-2. Bank £0.4m; team value £100.5m (selling prices + bank).

Accepted banded weeks for held players (they start on EP order whatever the band): Hill BOU v COV (GW16) and v IPS (GW21); De Cuyper BHA v IPS (GW16); Haaland MCI v HUL (GW16); Isak LIV at HUL (GW17) and v COV (GW19); Trafford and Justin LEE at HUL (GW18); Gabriel ARS v IPS (GW19) and at HUL (GW21); Gibbs-White NFO v HUL (GW20).

Analyst escalations weighed: E.Le Fée is scored at 0 and benched last. Van Hecke (75% illness, p_start 0.70) is sold. Justin (75% knock, p_start 0.72) sits third on the bench. Calvert-Lewin, B.Fernandes, Wirtz, Mbeumo and Saka are not bought; Wirtz appears only in unaffordable or failing pairs, so his xA share flag decides nothing.

Gate ids: 385,60,115,566,4,124,480,127,453,411,379,496,249,332,542

Provisional chip plan: none — all four set-1 chips are played (wildcard GW8, 3xc GW9, bboost GW12, freehit GW14). Set 2 opens at GW20: `chip freehit GW20–38: … verdict: opens GW20`, `chip bboost GW20–38: … verdict: opens GW20`; nothing is earmarked yet.

Bench check: E.Le Fée (slot 15, p_start 0.00)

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
| S8 | 7 | standing | honoured as the tie-break it was accepted as: `tie-break group: Tavernier winner Groß (decided by blend)` leaves Groß v Ødegaard (+3.063 v +2.566) open to this row, and the steadier club is Arsenal, but Tavernier → Ødegaard breaks the transfer rule in every plan that contains it (alone a further move passes; with Van Hecke → Silva blend + prior −0.03 < 0; with Van Hecke → Jacquet −0.22; with Muharemović unaffordable), so Groß stands; captain Haaland 6.685 leads Groß 5.308 by 1.377, outside 0.5; EP6 delta of the row −0.498 (plan +4.247 with Ødegaard against +4.745) |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: the only moves within 0.5 that pass share one sold player (Tavernier → Groß v Ødegaard; Van Hecke → Jacquet +1.908 v Silva +1.889), so no choice of which player to sell is inside its band; EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |
| S12 | 13 | withdrawn | retracted by S13 |
| S13 | 13 | followed | withdraws S12 |
| S14 | 13 | followed | Mbeumo sold for Gibbs-White (£7.8m v his £7.7m sale), +2.048 blend / +0.568 prior-only against bar 1.5 as objective prints it, +1.906 / +0.426 after the NFO v HUL band-low drop; it is the greedy reference, so the plan is the same without this row: EP6 delta 0.00; not taken: Wirtz, Mbeumo → Wirtz −1.241 / +1.006 fails the free gate (blend + prior −0.23 < 0) |
| S15 | 13 | standing | honoured this week: Tavernier (sold_own_form and sold_points_form both hold) is sold for Groß, £0.1m cheaper than his £6.4m sale and with bought_points_form holding, marginal +2.856 / −2.784 after the band-low drop against bar 1.5 as objective prints it; every condition adjustment is 0.0 (tracked), so no lower out-of-form bar was used; objective reaches the move unaided, EP6 delta of the row 0.00 |
| S16 | 13 | standing | the every-move part is in force through objective: base bar 1.5 on every row; Van Hecke → Silva passes at +1.681 only because of it (it would miss the earlier 2.0); the lower out-of-form bar is not numbered yet: sold_own_form, sold_club_form and sold_points_form print 0.0 (tracked); stays standing until objective carries that number, never set by hand here; EP6 delta of the row 0.00 |

Malformed: none

## STATE

```yaml
# free_transfers_banked = FTs available at the GW17 deadline: 5 live at GW16 (sell file, relayed) − 2 used + 1 accrued = 4 (objective: FT next 4).
# team_value 100.5 = selling-price sum 100.1 + bank 0.4, the sell file's budget; the two sales (6.4 + 5.1) pay exactly for the two buys (6.3 + 5.2).
gw: 16
team_id: 8455344
team_value: 100.5
bank: 0.4
free_transfers_banked: 4
chip: null
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
  - {chip: bboost, gw: 12}
  - {chip: freehit, gw: 14}
transfers_made:
  - {out: Tavernier, in: Groß, cost: 0}
  - {out: Van Hecke, in: Silva, cost: 0}
chip_plan: []
picks:
  - {id: 385, name: Trafford, position: 1, captain: false, vice: false}
  - {id: 60, name: Hill, position: 2, captain: false, vice: false}
  - {id: 115, name: De Cuyper, position: 3, captain: false, vice: false}
  - {id: 566, name: Silva, position: 4, captain: false, vice: false}
  - {id: 4, name: Gabriel, position: 5, captain: false, vice: false}
  - {id: 124, name: Groß, position: 6, captain: false, vice: true}
  - {id: 480, name: Gibbs-White, position: 7, captain: false, vice: false}
  - {id: 127, name: Gomez, position: 8, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 9, captain: false, vice: false}
  - {id: 411, name: Haaland, position: 10, captain: true, vice: false}
  - {id: 379, name: Isak, position: 11, captain: false, vice: false}
  - {id: 496, name: Kinsky, position: 12, captain: false, vice: false}
  - {id: 249, name: Barry, position: 13, captain: false, vice: false}
  - {id: 332, name: Justin, position: 14, captain: false, vice: false}
  - {id: 542, name: E.Le Fée, position: 15, captain: false, vice: false}
```
