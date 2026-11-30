# GW13 Squad Proposal (2026/27)

Weekly cycle. One free transfer: **Mbeumo → Gibbs-White**. No chip. Captain
Haaland, vice Isak. Three free transfers are kept; 4 at the GW14 deadline.

## Money and free transfers (live account, relayed)

From the sell file data/executor/gw13/sell-prices.json, passed to every
`objective` call as `--sell-file`; no price was copied by hand.

| Item | Before | After |
|---|---|---|
| Selling-price sum | 99.4 | 99.5 |
| Bank | 0.5 | 0.4 |
| Budget (team_value) | 99.9 | 99.9 |
| Free transfers | 4 | 3 left this week, 4 at the GW14 deadline |

Mbeumo sells at 7.7 (bought at 8.0); Gibbs-White costs 7.8.

## Verification — objective (verbatim)

`uv run python -m fpl objective --gw 13 --sell-file data/executor/gw13/sell-prices.json --moves 427:480`

```
objective gw13 — horizon GW13–GW18; squad from data/decisions/gw12/final.md
sell basis: relayed (Σ sell 99.4 + bank 0.5 = 99.9); sell file data/executor/gw13/sell-prices.json (my-team read 2026-11-30 19:35 UTC, free transfers 4)
transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), sold_own_form 0.0 (tracked), sold_club_form 0.0 (tracked), sold_points_form 0.0 (tracked), bought_form 0.0 (tracked), bought_club_form 0.0 (tracked), bought_points_form 0.0 (tracked)
  ft_held: 4 free transfers held (≥ 3)
plan: Mbeumo → Gibbs-White — blend +2.048 prior +0.568; bank 0.4; transfers 1 (free 4, hits 0); FT next 4
  move Mbeumo → Gibbs-White: +2.048 / +0.568 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0): passes free gate
      sold_club_form: Mbeumo's club MUN xG for − against -1.02 per match over GW10–GW12 (3 matches) ≤ -0.50
      sold_points_form: Mbeumo actual − EP -3.40 a round over GW10–GW12 ≤ -1.00
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
after plan, best single: De Cuyper → Silva +0.992 / -0.489 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0): fails (blend < 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0))
      sold_own_form: De Cuyper DefCon/90 2.07 over GW10–GW12 (261 min) v model 3.95: ratio 0.52 < 0.6
      sold_points_form: De Cuyper actual − EP -1.46 a round over GW10–GW12 ≤ -1.00
      bought_club_form: Silva's club BOU xG for − against +0.70 per match over GW10–GW12 (3 matches) ≥ +0.50
reference (greedy): Mbeumo → Gibbs-White +2.048 / +0.568 (bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0)) — blend +2.048 prior +0.568
      sold_club_form: Mbeumo's club MUN xG for − against -1.02 per match over GW10–GW12 (3 matches) ≤ -0.50
      sold_points_form: Mbeumo actual − EP -3.40 a round over GW10–GW12 ≤ -1.00
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
tie-break move: none within 0.5
tie-break: none in band
verdict: PASS — Mbeumo → Gibbs-White against bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0)
GW13 XI 3-4-3 55.474: Kinsky, Van Hecke, Gabriel, Hill, Tavernier, Gibbs-White, Barnes, Gomez, Haaland, Isak, Barry; captain top 5: Haaland 5.513 0.94, Isak 5.206 0.93, Tavernier 4.867 0.95, Gibbs-White 4.860 0.95, Van Hecke 4.746 0.95
boundary pairs within 0.25: Kinsky 3.557 (DefCon 0.000) | Trafford 3.464 (0.000)
bench: Trafford 3.464, De Cuyper 3.413, Justin 3.342, E.Le Fée 0.000 (p 0.00 — dead)
chip freehit GW2–19: GW13 +3.065 / +2.465, GW14 +3.458 / +2.643, GW15 +2.003 / +1.359, GW16 +1.949 / +0.220, GW17 +1.632 / +0.919, GW18 +1.710 / +0.977 — verdict: not expiring (window ends after GW18)
  freehit squad GW13: --moves 385:111,4:259,60:306,115:356,332:472,127:162,427:426,542:480 (cost 99.8, captain B.Fernandes)
```

Banking instead (`--moves none`):

```
plan: none — blend +0.000 prior +0.000; bank 0.5; transfers 0 (free 4, hits 0); FT next 5
verdict: FAIL: further free move passes: Mbeumo → Gibbs-White +2.048 / +0.568 (bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0)); plan gain +0.000 below the blend-only greedy reference +2.048
```

## Step 1 — budget skeleton

Two premiums above £9m, both kept: Haaland (15.7, EP6 35.55) and Isak (9.4,
EP6 29.91). No sale of either appears in the top 10 single moves below.

A third premium was tested. Mbeumo → B.Fernandes (11.6) has a marginal of
+6.210 / +6.494, but it cannot be afforded without a second sale, and the
best one fails the transfer rule on its own marginal:

```
plan: Mbeumo → B.Fernandes, Gabriel → Elvedi — blend +2.455 prior +1.385; bank 0.1; transfers 2 (free 4, hits 0); FT next 3
  move Mbeumo → B.Fernandes: +6.210 / +6.494 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0): passes free gate
  move Gabriel → Elvedi: -3.755 / -5.058 — bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): fails (blend + prior −8.81 < 0)
verdict: FAIL: Gabriel → Elvedi -3.755 / -5.058 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0), blend + prior ≥ 0)
```

As one plan the pair scores above the single move on both readings (+2.455 /
+1.385 against +2.048 / +0.568), but the rule judges each move's marginal,
so it is not taken. The gap between the pair reading and the per-move rule
is already an open backlog row (GW12 ORCH TOOL, two-move search).

## Step 2 — XI fill by raw EP

`objective`'s GW13 XI after the move, 3-4-3, 55.474 with the captain
doubled: Kinsky; Van Hecke, Gabriel, Hill; Tavernier, Gibbs-White, Barnes,
Gomez; Haaland, Isak, Barry.

Boundary (C20): `objective` prints one pair within 0.25, the keepers,
`Kinsky 3.557 (DefCon 0.000) | Trafford 3.464 (0.000)`. Neither has a DefCon
share, so EP order stands and Kinsky starts. No outfield boundary pair is
within 0.25 (Gomez 3.693 against De Cuyper 3.413).

Final bank 0.4, inside the £0.5m limit.

## Step 3 — bench

Rotating keeper pair, as since the GW8 wildcard: the higher GW EP starts
(Kinsky this week, gap 0.093).

Outfield bench on GW13 EP: De Cuyper 3.413, Justin 3.342, E.Le Fée 0.000.
De Cuyper and Justin are within 0.25, so C8 orders them on DefCon share of
EP6 (`terms.defcon / ep_total6`): Justin 3.84 of 24.70 against De Cuyper
0.40 of 24.54. Justin goes first. The analyst also reports Brighton's back
line weakened for GW13. E.Le Fée is last: injured, p_start 0.00 for GW13–14.

Bench: 12 Trafford · 13 Justin · 14 De Cuyper · 15 E.Le Fée.

## Step 4 — swap pass (audit trail)

`uv run python -m fpl objective --gw 13 --sell-file data/executor/gw13/sell-prices.json`
(baseline squad, before the move):

```
legal single moves: 1738 (pool 435); top 10 by blend:
  1 | Mbeumo → Gibbs-White | +2.048 | +0.568 | bank 0.4 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0) | passes free gate
      sold_club_form: Mbeumo's club MUN xG for − against -1.02 per match over GW10–GW12 (3 matches) ≤ -0.50
      sold_points_form: Mbeumo actual − EP -3.40 a round over GW10–GW12 ≤ -1.00
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
  2 | De Cuyper → Silva | +0.992 | -0.489 | bank 0.9 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0))
      sold_own_form: De Cuyper DefCon/90 2.07 over GW10–GW12 (261 min) v model 3.95: ratio 0.52 < 0.6
      sold_points_form: De Cuyper actual − EP -1.46 a round over GW10–GW12 ≤ -1.00
      bought_club_form: Silva's club BOU xG for − against +0.70 per match over GW10–GW12 (3 matches) ≥ +0.50
  3 | Van Hecke → Silva | +0.587 | -1.282 | bank 0.5 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.69 < 0)
      bought_club_form: Silva's club BOU xG for − against +0.70 per match over GW10–GW12 (3 matches) ≥ +0.50
  4 | Barnes → Groß | +0.482 | -2.531 | bank 0.1 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0) | fails (blend + prior −2.05 < 0)
      bought_form: Groß xG+xA/90 0.87 over GW10–GW12 (270 min) v model 0.45: ratio 1.94 ≥ 1.5
      bought_club_form: Groß's club BHA xG for − against +0.89 per match over GW10–GW12 (3 matches) ≥ +0.50
  5 | De Cuyper → Murillo | +0.267 | -0.950 | bank 0.5 | p4₃ - | ret5 1/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0) | fails (blend + prior −0.68 < 0)
      sold_own_form: De Cuyper DefCon/90 2.07 over GW10–GW12 (261 min) v model 3.95: ratio 0.52 < 0.6
      sold_points_form: De Cuyper actual − EP -1.46 a round over GW10–GW12 ≤ -1.00
  6 | Kinsky → Tzolakis | +0.212 | -0.152 | bank 0.3 | p4₃ 0.39 | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, bought_points_form 0.0))
      bought_points_form: Tzolakis actual − EP +2.24 a round over GW10–GW12 ≥ +1.00
  7 | Hill → Silva | +0.093 | -2.147 | bank 1.0 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −2.05 < 0)
      bought_club_form: Silva's club BOU xG for − against +0.70 per match over GW10–GW12 (3 matches) ≥ +0.50
  8 | De Cuyper → Muharemović | -0.033 | -0.561 | bank 0.8 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0, bought_points_form 0.0) | fails (blend + prior −0.59 < 0)
      sold_own_form: De Cuyper DefCon/90 2.07 over GW10–GW12 (261 min) v model 3.95: ratio 0.52 < 0.6
      sold_points_form: De Cuyper actual − EP -1.46 a round over GW10–GW12 ≤ -1.00
      bought_club_form: Muharemović's club LEE xG for − against +1.86 per match over GW10–GW12 (3 matches) ≥ +0.50
      bought_points_form: Muharemović actual − EP +2.32 a round over GW10–GW12 ≥ +1.00
  9 | Kinsky → Sels | -0.076 | -0.029 | bank 0.0 | p4₃ 0.31 | ret5 0/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.11 < 0)
  10 | Kinsky → Arrizabalaga | -0.100 | -0.152 | bank 0.1 | p4₃ 0.02 | ret5 0/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.25 < 0)
      bought_club_form: Arrizabalaga's club ARS xG for − against +0.56 per match over GW10–GW12 (3 matches) ≥ +0.50
```

Tie-break lines, from the baseline run and the plan run:

```
tie-break move: none within 0.5
tie-break: none in band
```

No `tie-break group:` line is printed.

Linked pairs and bank unlock (printed only, never graded), from the plan run:

```
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | Mbeumo → B.Fernandes + Gabriel → Elvedi | +2.455 | +1.385 | bank 0.1 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      sold_club_form: Mbeumo's club MUN xG for − against -1.02 per match over GW10–GW12 (3 matches) ≤ -0.50
      sold_points_form: Mbeumo actual − EP -3.40 a round over GW10–GW12 ≤ -1.00
      sold_points_form: Gabriel actual − EP -1.81 a round over GW10–GW12 ≤ -1.00
      bought_form: Elvedi DefCon/90 14.67 over GW10–GW12 (270 min) v model 9.00: ratio 1.63 ≥ 1.5
      bought_club_form: Elvedi's club LEE xG for − against +1.86 per match over GW10–GW12 (3 matches) ≥ +0.50
      bought_points_form: Elvedi actual − EP +2.97 a round over GW10–GW12 ≥ +1.00
  2 | Gomez → Gibbs-White + Gabriel → Silva | +2.254 | -1.908 | bank 0.6 | bars 1.5 (ft_held 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
      sold_points_form: Gabriel actual − EP -1.81 a round over GW10–GW12 ≤ -1.00
      bought_club_form: Silva's club BOU xG for − against +0.70 per match over GW10–GW12 (3 matches) ≥ +0.50
  3 | E.Le Fée → Gibbs-White + Gabriel → Silva | +2.114 | -1.474 | bank 1.3 | bars 1.5 (ft_held 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
      sold_points_form: Gabriel actual − EP -1.81 a round over GW10–GW12 ≤ -1.00
      bought_club_form: Silva's club BOU xG for − against +0.70 per match over GW10–GW12 (3 matches) ≥ +0.50
  4 | Barnes → Gibbs-White + Mbeumo → Groß | +2.100 | -2.037 | bank 0.0 | bars 1.5 (ft_held 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
      sold_club_form: Mbeumo's club MUN xG for − against -1.02 per match over GW10–GW12 (3 matches) ≤ -0.50
      sold_points_form: Mbeumo actual − EP -3.40 a round over GW10–GW12 ≤ -1.00
      bought_form: Groß xG+xA/90 0.87 over GW10–GW12 (270 min) v model 0.45: ratio 1.94 ≥ 1.5
      bought_club_form: Groß's club BHA xG for − against +0.89 per match over GW10–GW12 (3 matches) ≥ +0.50
  5 | E.Le Fée → Gibbs-White + De Cuyper → Diop | +2.093 | +1.558 | bank 0.1 | bars 1.5 (ft_held 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
      sold_own_form: De Cuyper DefCon/90 2.07 over GW10–GW12 (261 min) v model 3.95: ratio 0.52 < 0.6
      sold_points_form: De Cuyper actual − EP -1.46 a round over GW10–GW12 ≤ -1.00
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£1.3m | Barnes → Gibbs-White | +3.458 | +0.610 | bar 1.5 (ft_held 0.0, bought_points_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
  2 | +£1.6m | E.Le Fée → Gibbs-White | +4.147 | +3.336 | bar 1.5 (ft_held 0.0, bought_points_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
  3 | +£2.3m | Gomez → Gibbs-White | +4.287 | +2.748 | bar 1.5 (ft_held 0.0, bought_points_form 0.0)
      bought_points_form: Gibbs-White actual − EP +2.28 a round over GW10–GW12 ≥ +1.00
```

Moves named by an open suggestion or tested as alternatives:

```
plan: Mbeumo → Wirtz — blend -1.241 prior +1.006; bank 0.6; transfers 1 (free 4, hits 0); FT next 4
  move Mbeumo → Wirtz: -1.241 / +1.006 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): fails (blend + prior −0.23 < 0)

plan: Mbeumo → Gibbs-White, De Cuyper → Silva — blend +3.040 prior +0.079; bank 0.8; transfers 2 (free 4, hits 0); FT next 3
  move Mbeumo → Gibbs-White: +2.048 / +0.568 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0): passes free gate
  move De Cuyper → Silva: +0.992 / -0.489 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0): fails (blend < 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_club_form 0.0))
after plan, best single: E.Le Fée → Groß +0.868 / +0.286 — bar 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0): fails (blend < 1.5 (ft_held 0.0, bought_form 0.0, bought_club_form 0.0))

plan: E.Le Fée → Gibbs-White, De Cuyper → Diop — blend +2.093 prior +1.558; bank 0.1; transfers 2 (free 4, hits 0); FT next 3
  move E.Le Fée → Gibbs-White: +4.147 / +3.336 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): passes free gate
  move De Cuyper → Diop: -2.054 / -1.778 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0): fails (blend + prior −3.83 < 0)
```

After the plan the best remaining single is De Cuyper → Silva, +0.992 /
−0.489, which fails bar 1.5. No further move passes, so the other three free
transfers are kept.

### C4/C12 band-low test — Gibbs-White (transfer in)

Nottingham Forest have one banded week in GW13–18: GW13, HUL (A).

| GW | Fixture | p_cs | p_start_gw | Drop = 1 × min(0.15, p_cs) × p_start |
|---|---|---|---|---|
| 13 | HUL (A) | 0.36 | 0.95 | 0.143 |

Mbeumo → Gibbs-White after the drop: +1.906 blend / +0.426 prior-only.
Blend is at or above bar 1.5 and blend + prior-only is above 0. The move
passes C4/C12.

### C14 — prior-only sign

The move is positive on both readings (+2.048 / +0.568). No hit is taken.

### Held players in banded weeks (accepted risk)

Held players start on EP order whatever the band. Banded weeks in the
window: Hill and Tavernier GW14 (HUL H) and GW16 (COV H); Trafford and
Justin GW14 (IPS H) and GW18 (HUL A); Van Hecke and Kinsky GW15 (HUL A);
Barnes GW15 (IPS A); Haaland GW16 (HUL H); De Cuyper and Gomez GW16 (IPS H);
Isak GW17 (HUL A).

## Squad

Price = selling price from the sell file (Gibbs-White: purchase price);
EP6 = `ep_total6`; GW13 = `ep_gw[0]`; p = `p_start_gw[0]`.

| Pos | Player | Club | Price | p GW13 | GW13 EP | EP6 | Role |
|---|---|---|---|---|---|---|---|
| GKP | Kinsky | TOT | 4.5 | 0.95 | 3.557 | 19.73 | XI |
| GKP | Trafford | LEE | 5.0 | 0.95 | 3.464 | 22.55 | bench 12 |
| DEF | Van Hecke | TOT | 5.1 | 0.95 | 4.746 | 25.49 | XI |
| DEF | Gabriel | ARS | 8.0 | 0.95 | 4.458 | 28.52 | XI |
| DEF | Hill | BOU | 5.6 | 0.95 | 4.156 | 26.39 | XI |
| DEF | Justin | LEE | 4.5 | 0.95 | 3.342 | 24.70 | bench 13 |
| DEF | De Cuyper | BHA | 5.5 | 0.95 | 3.413 | 24.54 | bench 14 |
| MID | Tavernier | BOU | 6.4 | 0.95 | 4.867 | 29.27 | XI |
| MID | Gibbs-White | NFO | 7.8 | 0.95 | 4.860 | 28.86 | XI (bought) |
| MID | Barnes | NEW | 6.0 | 0.95 | 4.479 | 24.82 | XI |
| MID | Gomez | BHA | 5.0 | 0.95 | 3.693 | 23.62 | XI |
| MID | E.Le Fée | SUN | 5.7 | 0.00 | 0.000 | 15.39 | bench 15 (dead GW13–14) |
| FWD | Haaland | MCI | 15.6 | 0.94 | 5.513 | 35.55 | XI, captain |
| FWD | Isak | LIV | 9.2 | 0.93 | 5.206 | 29.91 | XI, vice |
| FWD | Barry | EVE | 5.6 | 0.94 | 4.426 | 26.55 | XI |

Objective after the move: baseline 341.228 / 332.147 plus +2.048 / +0.568.

## Starting XI — 3-4-3

Kinsky; Van Hecke, Gabriel, Hill; Tavernier, Gibbs-White, Barnes, Gomez;
Haaland (C), Isak (V), Barry. Predicted GW13 points: 55.474 with the captain
doubled.

## Captaincy

Top 5 among the XI by single-GW EP (`objective`'s captain line):

| # | Player | GW13 EP | p_start_gw[0] | Gap to #1 |
|---|---|---|---|---|
| 1 | Haaland | 5.513 | 0.94 | — |
| 2 | Isak | 5.206 | 0.93 | 0.307 |
| 3 | Tavernier | 4.867 | 0.95 | 0.646 |
| 4 | Gibbs-White | 4.860 | 0.95 | 0.653 |
| 5 | Van Hecke | 4.746 | 0.95 | 0.767 |

Haaland and Isak are within 0.5 and both at p_start ≥ 0.85, so the spec's
tie-break does not separate them. S8 (steadier record) does not either: its
measures split: ret5 favours Isak (3/5 v Haaland 2/5), GW13 P(≥4) favours
Haaland (0.478 v Isak 0.470). The higher EP decides: **captain Haaland, vice Isak**.

Band-low ranking: only Gibbs-White has a banded GW13 fixture among the five
(4.860 − 0.143 = 4.717, fifth behind Van Hecke). The top two are unchanged,
so the undiscounted ranking stands.

## Bench order

12 Trafford (GK) · 13 Justin 3.342 · 14 De Cuyper 3.413 · 15 E.Le Fée 0.000
(Step 3).

Bench check: E.Le Fée (slot 15, 0.00)

## Transfers

Mbeumo (MUN, sells 7.7) → Gibbs-White (NFO, costs 7.8). Free, no hit.
+2.048 blend / +0.568 prior-only against bar 1.5 (ft_held 0.0,
sold_club_form 0.0, sold_points_form 0.0, bought_points_form 0.0).

- Mbeumo: 21' exit in round 11 and a 45' substitute appearance in round 12,
  no flag; p_start 0.80 for GW13 and 0.88 after, which the analyst calls a
  guess. `objective`'s evidence: MUN xG for − against −1.02 per match over
  GW10–12; his points −3.40 a round against EP over the same rounds.
- Gibbs-White: five straight 90' starts, penalties, p_start 0.95; not named
  by the MID share check. Per-GW EP 4.860, 4.747, 4.567, 4.986, 4.853,
  4.850: flat across the window, so this is not a one-fixture move.
- Clubs after the move: no club has more than 2 players.

Three free transfers stay unused; with 1 accrued, 4 at the GW14 deadline.

Gate ids: 496,385,112,4,60,332,115,68,480,453,127,542,411,379,249

(The 15 post-transfer squad ids; 480 is the transfer in. Mbeumo, 427, is
not in the list: a change in his news before the deadline would not reopen
the decision to sell him.)

## Chips

Used in set 1: wildcard GW8, 3xc GW9, bboost GW12. Left: Free Hit.

```
chip freehit GW2–19: GW13 +3.065 / +2.465, GW14 +3.458 / +2.643, GW15 +2.003 / +1.359, GW16 +1.949 / +0.220, GW17 +1.632 / +0.919, GW18 +1.710 / +0.977 — verdict: not expiring (window ends after GW18)
  freehit squad GW13: --moves 385:111,4:259,60:306,115:356,332:472,127:162,427:426,542:480 (cost 99.8, captain B.Fernandes)
```

Verdict `not expiring`, so the 6.0 chip gate applies. Graded with
`objective --chip freehit --moves 385:111,4:259,60:306,115:356,332:472,127:162,427:426,542:480`:

```
baseline: blend 54.726 prior 53.361
plan: Trafford → Steele, Gabriel → Diop, Hill → Greaves, De Cuyper → Virgil, Justin → Murillo, Gomez → Andrey Santos, Mbeumo → B.Fernandes, E.Le Fée → Gibbs-White — blend +3.065 prior +2.465; bank 0.1; transfers 8 under freehit (FT unchanged (4)); chip gate: ≥ 6.0 over the greedy plan
verdict: FAIL: freehit fails the chip gate: +2.317 / +1.956 over the greedy plan (need blend ≥ 6.0, prior ≥ 0)
```

**chip: null.** The Free Hit is not played.

Provisional chip plan: freehit GW14 (best scored week, +3.458 / +2.643, provisional).

Notes on the earmark:
- GW19, the window's last week, is outside this horizon and unscored. From
  the GW14 cycle the horizon reaches GW19, the chip becomes `expiring`, and
  `objective`'s verdict that week names play or hold.
- E.Le Fée is out for GW13–14, which is part of why GW14 reads highest.
- If the Free Hit is played in GW14, Gibbs-White's GW14 is not used. That is
  the one week of the six where Mbeumo's EP is higher (4.984 v 4.747), so
  the move does not depend on it.

## Rejected alternatives

| Alternative | objective reading (blend / prior-only) | Why not |
|---|---|---|
| Bank all four free transfers | +0.000 / +0.000 | verdict FAIL: Mbeumo → Gibbs-White passes its bar |
| Mbeumo → Wirtz (S14) | −1.241 / +1.006 | fails the free gate (blend + prior −0.23 < 0) |
| Mbeumo → B.Fernandes + Gabriel → Elvedi | +2.455 / +1.385 as a pair | Gabriel → Elvedi marginal −3.755 / −5.058 fails |
| E.Le Fée → Gibbs-White | +4.147 / +3.336 | needs £1.6m more bank; the paying sale De Cuyper → Diop −2.054 / −1.778 fails |
| Add De Cuyper → Silva | +0.992 / −0.489 | blend below bar 1.5 |
| Barnes → Groß | +0.482 / −2.531 | blend + prior −2.05 < 0 |
| Kinsky → Tzolakis | +0.212 / −0.152 | blend below bar 1.5 |
| E.Le Fée → Groß (with De Cuyper → Silva also made) | +0.868 / +0.286 | blend below bar 1.5; he is a bench slot until GW15 |
| Free Hit GW13 | +2.317 / +1.956 over the greedy plan | chip gate 6.0 |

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
| S8 | 7 | standing | honoured as the tie-break it was accepted as: objective prints `tie-break move: none within 0.5`, so no buy is inside its band; the one buy, Gibbs-White (ret5 2/5), leads the steadier Wirtz (ret5 4/5) by 3.289 blend EP6 (Mbeumo → Wirtz −1.241 / +1.006 fails), outside 0.5; captain tie Haaland 5.513 v Isak 5.206 inside 0.5: its measures split (ret5 2/5 v 3/5, GW13 P(≥4) 0.478 v 0.470), so EP decides; EP6 delta of the row 0.00 |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: one move passes the transfer rule (Mbeumo → Gibbs-White +2.048 / +0.568) and objective prints `tie-break move: none within 0.5`; EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |
| S12 | 13 | withdrawn | retracted by S13 |
| S13 | 13 | followed | withdraws S12 |
| S14 | 13 | followed | Mbeumo sold for Gibbs-White (£7.8m v his £7.7m sale), +2.048 blend / +0.568 prior-only against bar 1.5 as objective prints it, +1.906 / +0.426 after the NFO v HUL band-low drop; it is the greedy reference, so the plan is the same without this row: EP6 delta 0.00; not taken: Wirtz, Mbeumo → Wirtz −1.241 / +1.006 fails the free gate (blend + prior −0.23 < 0) |
| S15 | 13 | standing | accepted as policy inside the transfer rule: each move is judged against the bar objective prints for it, sold-form and bought-form conditions listed; no move of this shape passes this week: De Cuyper → Silva (£0.5m cheaper, sold_own_form and sold_points_form hold) +0.992 / −0.489 fails bar 1.5, De Cuyper → Murillo +0.267 / −0.950 fails; every condition adjustment is 0.0 (tracked), so no lower out-of-form bar exists yet; EP6 delta of the row 0.00 |
| S16 | 13 | standing | the every-move part is in force through objective: base bar 1.5 against the earlier 2.0, and Mbeumo → Gibbs-White +2.048 / +0.568 was judged against it; the lower out-of-form bar is not numbered yet: sold_own_form, sold_club_form and sold_points_form print 0.0 (tracked); stays standing until objective carries that number, never set by hand here; EP6 delta of the row 0.00 (+2.048 also clears 2.0) |

Malformed: none

## STATE

```yaml
# free_transfers_banked = FTs available at the GW14 deadline: 4 live at GW13 (sell file, relayed) − 1 used + 1 accrued (objective: FT next 4).
# team_value 99.9 = selling-price sum 99.5 + bank 0.4; the sell file's budget (99.4 + 0.5) is unchanged by the move.
gw: 13
team_id: 8455344
team_value: 99.9
bank: 0.4
free_transfers_banked: 4
chip: null
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
  - {chip: bboost, gw: 12}
transfers_made:
  - {out: Mbeumo, in: Gibbs-White, cost: 0}
chip_plan:
  - {chip: freehit, gw: 14, status: provisional}
picks:
  - {id: 496, name: Kinsky, position: 1, captain: false, vice: false}
  - {id: 112, name: Van Hecke, position: 2, captain: false, vice: false}
  - {id: 4, name: Gabriel, position: 3, captain: false, vice: false}
  - {id: 60, name: Hill, position: 4, captain: false, vice: false}
  - {id: 68, name: Tavernier, position: 5, captain: false, vice: false}
  - {id: 480, name: Gibbs-White, position: 6, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 7, captain: false, vice: false}
  - {id: 127, name: Gomez, position: 8, captain: false, vice: false}
  - {id: 411, name: Haaland, position: 9, captain: true, vice: false}
  - {id: 379, name: Isak, position: 10, captain: false, vice: true}
  - {id: 249, name: Barry, position: 11, captain: false, vice: false}
  - {id: 385, name: Trafford, position: 12, captain: false, vice: false}
  - {id: 332, name: Justin, position: 13, captain: false, vice: false}
  - {id: 115, name: De Cuyper, position: 14, captain: false, vice: false}
  - {id: 542, name: E.Le Fée, position: 15, captain: false, vice: false}
```
