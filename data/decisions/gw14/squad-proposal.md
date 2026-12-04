# GW14 Squad Proposal (2026/27)

Weekly cycle. **Free Hit played** (`chip: freehit`): `objective`'s verdict is
`expiring, play now`, and the free hit squad passes the expiring-chip gate.
Eight one-week transfers, no hit. Captain Haaland, vice B.Fernandes. No
permanent transfer is made; the owned squad returns for GW15.

Two things the reader should know before approving:

- **Free transfers at risk.** 4 free transfers are held. `objective` prints
  `FT unchanged (4)` for the free hit week; CLAUDE.md § Chips says to forecast
  1, because whether a chip keeps a banked count of 2 or more has not been
  observed yet. STATE carries the CLAUDE.md forecast, 1. If the count does
  reset, the free hit costs 3 banked transfers that no figure below prices.
  The alternative that keeps them is the single move Van Hecke → Silva (see
  Rejected alternatives).
- **The owned squad comes back in GW15.** The `picks:` block below is the
  one-week free hit 15. Nothing in the tooling restores the owned 15 for the
  next cycle (backlog row appended).

## Money and free transfers (live account, relayed)

From the sell file data/executor/gw14/sell-prices.json, passed to every
`objective` call as `--sell-file`; no price was copied by hand.

| Item | Owned squad | Free hit squad (GW14 only) |
|---|---|---|
| Selling-price sum / squad cost | 99.5 | 99.8 |
| Bank | 0.4 | 0.1 |
| Budget (team_value) | 99.9 | 99.9 |
| Free transfers | 4 | none used; forecast 1 at the GW15 deadline (CLAUDE.md), `objective` prints 4 |

## Verification — objective (verbatim)

`uv run python -m fpl objective --gw 14 --sell-file data/executor/gw14/sell-prices.json --chip freehit --moves 496:111,4:259,112:303,115:334,332:566,127:426,542:613,249:346`

```
objective gw14 — horizon GW14–GW14; squad from data/decisions/gw13/final.md
sell basis: relayed (Σ sell 99.5 + bank 0.4 = 99.9); sell file data/executor/gw14/sell-prices.json (my-team read 2026-12-04 14:29 UTC, free transfers 4)
baseline: blend 57.545 prior 55.699
plan: Kinsky → Steele, Gabriel → Diop, Van Hecke → Kipré, De Cuyper → Muharemović, Justin → Silva, Gomez → B.Fernandes, E.Le Fée → Ahoka, Barry → Calvert-Lewin — blend +2.896 prior +2.859; bank 0.1; transfers 8 under freehit (FT unchanged (4)); expiring-chip gate: > 0 over the greedy plan
  move Kinsky → Steele: -0.019 / -0.002 — chip package
  move Gabriel → Diop: -5.585 / -7.102 — chip package
  move Van Hecke → Kipré: -0.694 / -1.316 — chip package
  move De Cuyper → Muharemović: +0.609 / -0.759 — chip package
  move Justin → Silva: +1.429 / -2.525 — chip package
  move Gomez → B.Fernandes: +7.283 / +8.017 — chip package
  move E.Le Fée → Ahoka: -0.772 / -0.144 — chip package
  move Barry → Calvert-Lewin: -0.081 / +4.301 — chip package
after plan, best single: none legal
reference (greedy): Van Hecke → Silva +1.941 / -0.026 (bar 1.5 (ft_held 0.0, bought_points_form 0.0)) — blend +1.274 prior +0.519
verdict: PASS
GW14 XI 3-4-3 60.441: Trafford, Silva, Hill, Muharemović, B.Fernandes, Tavernier, Gibbs-White, Barnes, Haaland, Calvert-Lewin, Isak; captain top 5: B.Fernandes 5.845 0.95, Haaland 5.763 0.94, Calvert-Lewin 5.069 0.94, Isak 5.055 0.94, Silva 4.973 0.95
boundary pairs within 0.25: none
bench: Steele 0.131 (p 0.04 — dead), Ahoka 3.669, Diop 2.462, Kipré 0.054 (p 0.02 — dead)
chip freehit GW2–19: GW14 +2.896 / +2.859, GW15 +2.074 / +1.396, GW16 +1.232 / -0.266, GW17 +1.442 / +1.320, GW18 +1.393 / +1.345, GW19 +1.838 / +1.973 — verdict: expiring, play now (GW14 +2.896 / +2.859)
  freehit squad GW14: --moves 496:111,4:259,112:303,115:334,332:566,127:426,542:613,249:346 (cost 99.8, captain B.Fernandes)
```

Six-week baseline of the owned squad (no chip, no moves):

```
baseline: blend 343.346 prior 331.774
```

Without the chip, the greedy plan (`--moves 112:566`):

```
plan: Van Hecke → Silva — blend +1.941 prior -0.026; bank 0.3; transfers 1 (free 4, hits 0); FT next 4
  move Van Hecke → Silva: +1.941 / -0.026 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): passes free gate
after plan, best single: Kinsky → Tzolakis +0.227 / -0.002 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): fails (blend < 1.5 (ft_held 0.0, bought_points_form 0.0))
verdict: PASS — Van Hecke → Silva against bar 1.5 (ft_held 0.0, bought_points_form 0.0)
GW14 XI 4-3-3 58.819: Trafford, Silva, Hill, Gabriel, Justin, Tavernier, Gibbs-White, Barnes, Haaland, Isak, Barry; captain top 5: Haaland 5.763 0.94, Isak 5.055 0.94, Silva 4.973 0.95, Hill 4.910 0.95, Gabriel 4.865 0.95
```

Banking (`--moves none`):

```
plan: none — blend +0.000 prior +0.000; bank 0.4; transfers 0 (free 4, hits 0); FT next 5
verdict: FAIL: further free move passes: Van Hecke → Silva +1.941 / -0.026 (bar 1.5 (ft_held 0.0, bought_points_form 0.0)); plan gain +0.000 below the blend-only greedy reference +1.941
```

## Step 1 — budget skeleton

Owned premiums above £9m: Haaland (EP6 35.33) and Isak (EP6 30.46). Neither
sale appears in the top 10 single moves. For GW14 the free hit adds a third,
B.Fernandes (11.6, GW14 EP 5.845, EP6 31.25): Gomez → B.Fernandes is the
package's largest term, +7.283 / +8.017, paid for by moving Gabriel (8.0) to
a £3.8m bench slot (−5.585 / −7.102). The pair nets +1.698 / +0.915 for the
week. As a permanent move B.Fernandes stays out of reach: `bank unlock`
prints Gibbs-White → B.Fernandes at +£3.4m (+2.003 / +5.260).

## Step 2 — XI fill by raw EP

Free hit XI as `objective` prints it, 3-4-3: Trafford; Silva, Hill,
Muharemović; B.Fernandes, Tavernier, Gibbs-White, Barnes; Haaland,
Calvert-Lewin, Isak. `boundary pairs within 0.25: none`.

Clubs: LEE 3 (Trafford, Muharemović, Calvert-Lewin), BOU 3 (Hill, Silva,
Tavernier), IPS 2 (Diop, Kipré); no club above 3. Squad 2/5/5/3. Bank 0.1.

No tested variant of the squad with a playing second keeper or a playing
fourth defender is affordable (dropping Kinsky → Steele leaves the bank at
−0.5, dropping Van Hecke → Kipré at −1.2).

## Step 3 — bench

Keeper: for this week one playing keeper (Trafford, p_start 0.95) and a
£3.9m non-playing second (Steele, 0.04). The rotating pair returns with the
owned squad in GW15. Accepted risk: a late Trafford absence leaves no
keeper.

Outfield bench on GW14 EP: Ahoka 3.669 (p_start 0.90), Diop 2.462 (0.95),
Kipré 0.054 (0.02). One outfield absence in the XI is covered by Ahoka, a
second by Diop; a third is not covered.

Bench: 12 Steele · 13 Ahoka · 14 Diop · 15 Kipré.

## Step 4 — swap pass (audit trail)

`uv run python -m fpl objective --gw 14 --sell-file data/executor/gw14/sell-prices.json`
(owned squad, six-week horizon):

```
transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), sold_own_form 0.0 (tracked), sold_club_form 0.0 (tracked), sold_points_form 0.0 (tracked), bought_form 0.0 (tracked), bought_club_form 0.0 (tracked), bought_points_form 0.0 (tracked)
  ft_held: 4 free transfers held (≥ 3)
legal single moves: 1708 (pool 436); top 10 by blend:
  1 | Van Hecke → Silva | +1.941 | -0.026 | bank 0.3 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | passes free gate
      bought_points_form: Silva actual − EP +2.74 a round over GW11–GW13 ≥ +1.00
  2 | Van Hecke → Muharemović | +1.627 | +0.394 | bank 0.2 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | passes free gate
      bought_club_form: Muharemović's club LEE xG for − against +1.28 per match over GW11–GW13 (3 matches) ≥ +0.50
  3 | Van Hecke → Jacquet | +0.954 | +0.203 | bank 0.3 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend < 1.5 (ft_held 0.0, bought_club_form 0.0))
      bought_club_form: Jacquet's club LIV xG for − against +2.20 per match over GW11–GW13 (3 matches) ≥ +0.50
  4 | Van Hecke → Murillo | +0.742 | -0.496 | bank 0.0 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0) | fails (blend < 1.5 (ft_held 0.0))
  5 | Van Hecke → Elvedi | +0.725 | +0.245 | bank 1.0 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend < 1.5 (ft_held 0.0, bought_club_form 0.0))
      bought_club_form: Elvedi's club LEE xG for − against +1.28 per match over GW11–GW13 (3 matches) ≥ +0.50
  6 | De Cuyper → Silva | +0.640 | -0.827 | bank 0.7 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0) | fails (blend + prior −0.19 < 0)
      sold_points_form: De Cuyper actual − EP -1.58 a round over GW11–GW13 ≤ -1.00
      bought_points_form: Silva actual − EP +2.74 a round over GW11–GW13 ≥ +1.00
  7 | Van Hecke → Branthwaite | +0.416 | -0.238 | bank 0.0 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0) | fails (blend < 1.5 (ft_held 0.0))
  8 | De Cuyper → Muharemović | +0.326 | -0.459 | bank 0.6 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0) | fails (blend + prior −0.13 < 0)
      sold_points_form: De Cuyper actual − EP -1.58 a round over GW11–GW13 ≤ -1.00
      bought_club_form: Muharemović's club LEE xG for − against +1.28 per match over GW11–GW13 (3 matches) ≥ +0.50
  9 | Kinsky → Tzolakis | +0.227 | -0.002 | bank 0.2 | p4₃ 0.43 | ret5 2/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, bought_points_form 0.0))
      bought_points_form: Tzolakis actual − EP +1.12 a round over GW11–GW13 ≥ +1.00
  10 | Justin → Elvedi | +0.130 | -1.001 | bank 0.4 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, bought_club_form 0.0) | fails (blend + prior −0.87 < 0)
      bought_club_form: Elvedi's club LEE xG for − against +1.28 per match over GW11–GW13 (3 matches) ≥ +0.50
```

Tie-break lines:

```
tie-break move: Van Hecke → Silva +1.941 v Van Hecke → Muharemović +1.627 — winner Van Hecke → Silva (ret5 4/5 v 2/5)
tie-break group: Van Hecke winner Silva (decided by blend)
```

Linked pairs and bank unlock (printed only, never graded):

```
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | E.Le Fée → Groß + Van Hecke → Elvedi | +2.125 | +0.555 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_club_form 0.0)
  2 | Justin → Silva + Van Hecke → Elvedi | +2.006 | -0.958 | bank 0.3 | bars 1.5 (ft_held 0.0, bought_points_form 0.0) / 1.5 (ft_held 0.0, bought_club_form 0.0)
  3 | E.Le Fée → Groß + Hill → Silva | +1.649 | -1.593 | bank 0.0 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_points_form 0.0)
  4 | Gomez → Groß + Van Hecke → Thomas | +1.523 | -0.804 | bank 0.1 | bars 1.5 (ft_held 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0)
  5 | E.Le Fée → Groß + Kinsky → Dubravka | +1.452 | +0.321 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_club_form 0.0)
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£1.0m | Gomez → Groß | +1.948 | -0.205 | bar 1.5 (ft_held 0.0, sold_points_form 0.0)
  2 | +£1.0m | Van Hecke → Virgil | +1.583 | +2.874 | bar 1.5 (ft_held 0.0, bought_club_form 0.0)
  3 | +£3.4m | Gibbs-White → B.Fernandes | +2.003 | +5.260 | bar 1.5 (ft_held 0.0, sold_club_form 0.0)
```

(The evidence lines under each linked-pair and bank-unlock row are left out
here; the conditions are named on the rows.)

E.Le Fée evidence, from linked pair 1: `sold_own_form: E.Le Fée xG+xA/90
0.14 over GW11–GW13 (158 min) v model 0.45: ratio 0.31 < 0.6`,
`sold_club_form: … SUN xG for − against -1.15 per match`, `sold_points_form:
… -1.74 a round`. All three sold-form conditions hold and each adjustment is
0.0, so his bar is 1.5 and no single sale of him is in the top 10.

Open suggestions name no specific move this week. S15's shape (sell an
out-of-form player for a cheaper one of about the same EP6) is row 6 above,
De Cuyper → Silva, +0.640 / −0.827, which fails.

One permanent move passes its bar: Van Hecke → Silva. It is not made,
because a free hit week takes no permanent transfer, and the free hit beats
it (§ Chips). Of its +1.941 blend, +1.274 is GW14 alone (the `reference
(greedy)` line of the free hit run), leaving +0.667 for GW15–19; next cycle
grades it afresh.

### C4/C12 band-low test — free hit transfers in, GW14

Banded GW14 fixtures among the incoming players: LEE v IPS (H) p_cs 0.40,
BOU v HUL (H) 0.38, MUN v COV (H) 0.31, IPS v LEE (A) 0.13. Bench players
score 0 in the objective, so only incoming XI players carry a drop.

| Player | Pos | Fixture | p_cs | p_start_gw[0] | Drop = cs_pts × min(0.15, p_cs) × p_start |
|---|---|---|---|---|---|
| Silva | DEF | HUL (H) | 0.38 | 0.95 | 4 × 0.15 × 0.95 = 0.570 |
| Muharemović | DEF | IPS (H) | 0.40 | 0.95 | 0.570 |
| B.Fernandes | MID | COV (H) | 0.31 | 0.95 | 1 × 0.15 × 0.95 = 0.143 |
| Calvert-Lewin | FWD | IPS (H) | 0.40 | 0.94 | 0 |

Sum 1.283. Free hit after the drop: +1.613 blend / +1.576 prior-only. The
greedy plan's GW14 reading takes the same test for Silva: +1.274 − 0.570 =
+0.704 blend, +0.519 − 0.570 = −0.051 prior-only. The free hit still beats
the greedy plan by more than 0 on blend (+0.909) and by at least 0 on
prior-only (+1.627). It passes C4/C12 under the expiring-chip gate.

### Held players in banded weeks (accepted risk)

Held players start on EP order whatever the band: Trafford GW14 (IPS H),
Hill and Tavernier GW14 (HUL H).

## Squad (free hit, GW14 only)

Price = selling price from the sell file for held players, purchase price
for players bought. EP6 = `ep_total6`; GW14 = `ep_gw[0]`; p = `p_start_gw[0]`.

| Pos | Player | Club | Price | p GW14 | GW14 EP | EP6 | Role |
|---|---|---|---|---|---|---|---|
| GKP | Trafford | LEE | 5.0 | 0.95 | 3.975 | 22.87 | XI |
| GKP | Steele | BHA | 3.9 | 0.04 | 0.131 | 0.84 | bench 12 (in, dead) |
| DEF | Silva | BOU | 5.2 | 0.95 | 4.973 | 26.55 | XI (in) |
| DEF | Hill | BOU | 5.6 | 0.95 | 4.910 | 26.47 | XI |
| DEF | Muharemović | LEE | 5.3 | 0.95 | 4.822 | 26.28 | XI (in) |
| DEF | Diop | IPS | 3.8 | 0.95 | 2.462 | 15.24 | bench 14 (in) |
| DEF | Kipré | IPS | 3.8 | 0.02 | 0.054 | 0.34 | bench 15 (in, dead) |
| MID | B.Fernandes | MUN | 11.6 | 0.95 | 5.845 | 31.25 | XI, vice (in) |
| MID | Tavernier | BOU | 6.4 | 0.85 | 4.811 | 26.46 | XI |
| MID | Gibbs-White | NFO | 7.8 | 0.95 | 4.802 | 29.33 | XI |
| MID | Barnes | NEW | 6.1 | 0.95 | 4.571 | 26.33 | XI |
| MID | Ahoka | SUN | 4.4 | 0.90 | 3.669 | 22.36 | bench 13 (in) |
| FWD | Haaland | MCI | 15.6 | 0.94 | 5.763 | 35.33 | XI, captain |
| FWD | Calvert-Lewin | LEE | 6.1 | 0.94 | 5.069 | 26.32 | XI (in) |
| FWD | Isak | LIV | 9.2 | 0.94 | 5.055 | 30.46 | XI |

Owned players parked for the week, back in GW15: Kinsky, Gabriel, Van Hecke,
De Cuyper, Justin, Gomez, E.Le Fée, Barry.

## Starting XI — 3-4-3

Trafford; Silva, Hill, Muharemović; B.Fernandes (V), Tavernier, Gibbs-White,
Barnes; Haaland (C), Calvert-Lewin, Isak.

Predicted GW14 points: `objective` prints 60.441 with B.Fernandes as
captain. With Haaland as captain (§ Captaincy) the same XI reads 60.441 −
5.845 + 5.763 = 60.359.

## Captaincy

Top 5 among the XI by single-GW EP (`objective`'s captain line), and after
the GW14 band-low drop:

| # | Player | GW14 EP | p_start_gw[0] | Band-low drop | EP after drop |
|---|---|---|---|---|---|
| 1 | B.Fernandes | 5.845 | 0.95 | 0.143 (COV H) | 5.702 |
| 2 | Haaland | 5.763 | 0.94 | 0 (BRE A, not banded) | 5.763 |
| 3 | Calvert-Lewin | 5.069 | 0.94 | 0 (FWD) | 5.069 |
| 4 | Isak | 5.055 | 0.94 | 0 (CHE A, not banded) | 5.055 |
| 5 | Silva | 4.973 | 0.95 | 0.570 (HUL H) | 4.403 |

Undiscounted, B.Fernandes leads Haaland by 0.082: inside 0.5, both at
p_start ≥ 0.85, so the spec's tie-break does not separate them. The band-low
ranking differs from the undiscounted one (Haaland 5.763 above B.Fernandes
5.702), so it replaces it: **captain Haaland, vice B.Fernandes**. Gap to #2
after the drop 0.061; to #3, Calvert-Lewin, 0.694.

S8 (steadier record) does not change this: ret5 is 2/5 for both, and GW14
P(≥4) favours B.Fernandes (0.552 v 0.506) while the club reading favours
Haaland (MUN carried `sold_club_form` −1.02 last cycle). Its measures split.

## Bench order

12 Steele (GK) · 13 Ahoka 3.669 · 14 Diop 2.462 · 15 Kipré 0.054.

Bench check: Steele (slot 12, 0.04), Kipré (slot 15, 0.02)

## Transfers (free hit — GW14 only, all free)

| Out (sells) | In (costs) |
|---|---|
| Kinsky (4.5) | Steele (3.9) |
| Gabriel (8.0) | Diop (3.8) |
| Van Hecke (5.1) | Kipré (3.8) |
| De Cuyper (5.5) | Muharemović (5.3) |
| Justin (4.5) | Silva (5.2) |
| Gomez (5.0) | B.Fernandes (11.6) |
| E.Le Fée (5.6) | Ahoka (4.4) |
| Barry (5.6) | Calvert-Lewin (6.1) |

Sells 43.8, buys 44.1, bank 0.4 → 0.1. The pairing is `objective`'s; under a
free hit only the 15 matter.

Analyst caveats checked against this squad:
- Thomas-Asante (EP understated), Osula and Marmoush (EP above xG share),
  Mbeumo, Solanke, Timber, Konsa, Mukiele, Tarkowski: none is in the squad.
  Thomas-Asante's understated EP could only raise a free hit squad that
  included him; it does not lower this one.
- Tavernier (benched midweek in round 13, p_start 0.85) is held and starts
  on EP order; Ahoka is first cover.
- Arsenal's unclear defensive rotation: Gabriel (p_start 0.95) is parked
  this week, which removes that exposure.

Gate ids: 385,111,566,60,334,259,303,426,68,480,453,613,411,346,379

(The 15 free hit squad ids; the eight transfers in are 111, 259, 303, 334,
566, 426, 613, 346.)

## Chips

Used in set 1: wildcard GW8, 3xc GW9, bboost GW12. Left: Free Hit, which
expires at the GW19 deadline.

```
chip freehit GW2–19: GW14 +2.896 / +2.859, GW15 +2.074 / +1.396, GW16 +1.232 / -0.266, GW17 +1.442 / +1.320, GW18 +1.393 / +1.345, GW19 +1.838 / +1.973 — verdict: expiring, play now (GW14 +2.896 / +2.859)
```

Verdict `expiring, play now`: every week the chip has left is scored and
GW14 is the best on both readings. Graded under the expiring-chip gate
(§ Verification): free hit +2.896 / +2.859 against the greedy plan's GW14
+1.274 / +0.519, a margin of +1.622 blend / +2.340 prior-only; verdict PASS.
After the band-low test the margin is +0.909 / +1.627.

Against the greedy plan over all six weeks: the free hit adds +2.896 /
+2.859 in GW14 and leaves the owned squad as it is; Van Hecke → Silva adds
+1.941 / −0.026 over GW14–19. The free hit is ahead on both readings, and
Silva can still be bought in GW15.

**chip: freehit.**

Chip rules: one chip this gameweek; no free hit was played in GW13.

Provisional chip plan: none — no set-1 chip is left after this week. Set 2
opens at GW20; its earmarks are set once the horizon reaches it.

## Rejected alternatives

| Alternative | objective reading (blend / prior-only) | Why not |
|---|---|---|
| No chip, Van Hecke → Silva | +1.941 / −0.026 over six weeks; GW14 +1.274 / +0.519 | passes its bar, but the free hit beats it in GW14 and the chip otherwise expires at a lower reading |
| No chip, bank all four | +0.000 / +0.000 | verdict FAIL: Van Hecke → Silva passes |
| Hold the free hit for GW15 | +2.074 / +1.396 | below GW14 on both readings |
| Hold the free hit for GW19 | +1.838 / +1.973 | below GW14 on both readings |
| Van Hecke → Muharemović | +1.627 / +0.394 | loses the tie-break to Silva (ret5 2/5 v 4/5) |
| De Cuyper → Silva (S15 shape) | +0.640 / −0.827 | blend + prior −0.19 < 0 |
| E.Le Fée → Groß + Van Hecke → Elvedi | +2.125 / +0.555 as a pair | printed only; Van Hecke → Elvedi alone +0.725 fails bar 1.5 |
| Free hit squad with a playing second keeper | not gradable | cannot afford: bank −0.5 |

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
| S8 | 7 | standing | honoured as the tie-break it was accepted as: `tie-break move: Van Hecke → Silva +1.941 v Van Hecke → Muharemović +1.627 — winner Van Hecke → Silva (ret5 4/5 v 2/5)` already takes the steadier buy, and no permanent buy is made in a free hit week; captain tie B.Fernandes 5.845 v Haaland 5.763 inside 0.5: its measures split (ret5 2/5 each, GW14 P(≥4) 0.552 v 0.506, club form favours MCI), so the band-low ranking decides for Haaland; EP6 delta of the row 0.00 |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: the free hit takes no permanent transfer, and the two passing moves share one sale (Van Hecke), so it cannot choose between sales; EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |
| S12 | 13 | withdrawn | retracted by S13 |
| S13 | 13 | followed | withdraws S12 |
| S14 | 13 | followed | Mbeumo sold for Gibbs-White (£7.8m v his £7.7m sale), +2.048 blend / +0.568 prior-only against bar 1.5 as objective prints it, +1.906 / +0.426 after the NFO v HUL band-low drop; it is the greedy reference, so the plan is the same without this row: EP6 delta 0.00; not taken: Wirtz, Mbeumo → Wirtz −1.241 / +1.006 fails the free gate (blend + prior −0.23 < 0) |
| S15 | 13 | standing | accepted as policy inside the transfer rule: each move is judged against the bar objective prints for it; no move of this shape passes this week: De Cuyper → Silva (£0.3m cheaper, sold_points_form and bought_points_form hold) +0.640 / −0.827 fails (blend + prior −0.19 < 0); every condition adjustment is 0.0 (tracked), so no lower out-of-form bar exists yet; EP6 delta of the row 0.00 |
| S16 | 13 | standing | the every-move part is in force through objective: base bar 1.5 against the earlier 2.0, and Van Hecke → Silva +1.941 / −0.026 passes only because of it (below 2.0), though the free hit takes its place this week; the lower out-of-form bar is not numbered yet: sold_own_form, sold_club_form and sold_points_form print 0.0 (tracked); stays standing until objective carries that number, never set by hand here; EP6 delta of the row 0.00 |

Malformed: none

## STATE

```yaml
# chip: freehit — picks are the one-week free hit squad. The owned squad returns for GW15: the GW13 picks (data/decisions/gw13/final.md).
# free_transfers_banked = CLAUDE.md § Chips forecast after a free hit week: 1. objective prints "FT unchanged (4)"; 4 were held (sell file, relayed), none used.
# team_value 99.9 = selling-price sum 99.5 + bank 0.4, the sell file's budget. bank 0.1 = what the free hit squad (cost 99.8) leaves; the owned squad's bank is 0.4.
gw: 14
team_id: 8455344
team_value: 99.9
bank: 0.1
free_transfers_banked: 1
chip: freehit
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
  - {chip: bboost, gw: 12}
transfers_made:
  - {out: Kinsky, in: Steele, cost: 0}
  - {out: Gabriel, in: Diop, cost: 0}
  - {out: Van Hecke, in: Kipré, cost: 0}
  - {out: De Cuyper, in: Muharemović, cost: 0}
  - {out: Justin, in: Silva, cost: 0}
  - {out: Gomez, in: B.Fernandes, cost: 0}
  - {out: E.Le Fée, in: Ahoka, cost: 0}
  - {out: Barry, in: Calvert-Lewin, cost: 0}
chip_plan: []
picks:
  - {id: 385, name: Trafford, position: 1, captain: false, vice: false}
  - {id: 566, name: Silva, position: 2, captain: false, vice: false}
  - {id: 60, name: Hill, position: 3, captain: false, vice: false}
  - {id: 334, name: Muharemović, position: 4, captain: false, vice: false}
  - {id: 426, name: B.Fernandes, position: 5, captain: false, vice: true}
  - {id: 68, name: Tavernier, position: 6, captain: false, vice: false}
  - {id: 480, name: Gibbs-White, position: 7, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 8, captain: false, vice: false}
  - {id: 411, name: Haaland, position: 9, captain: true, vice: false}
  - {id: 346, name: Calvert-Lewin, position: 10, captain: false, vice: false}
  - {id: 379, name: Isak, position: 11, captain: false, vice: false}
  - {id: 111, name: Steele, position: 12, captain: false, vice: false}
  - {id: 613, name: Ahoka, position: 13, captain: false, vice: false}
  - {id: 259, name: Diop, position: 14, captain: false, vice: false}
  - {id: 303, name: Kipré, position: 15, captain: false, vice: false}
```
