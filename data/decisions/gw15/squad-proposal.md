# GW15 Squad Proposal (2026/27)

Weekly cycle, first run. **No transfer.** No chip. Captain Haaland, vice
Barnes. Four free transfers are held and none is used; 5 at the GW16
deadline (the cap).

`objective` passes two free moves, Kinsky → Tzolakis and Van Hecke → Silva.
Both fail the C4/C12 band-low test, which `objective` does not apply, so
neither is made. `objective --moves none` therefore prints `verdict: FAIL`
(exit 1). That verdict is expected here and is explained in Step 4; the
red-team and the finalizer should read it together with the band-low tables.

## Money and free transfers (live account, relayed)

From the sell file data/executor/gw15/sell-prices.json, passed to every
`objective` call as `--sell-file`; no price was copied by hand.

| Item | Before | After |
|---|---|---|
| Selling-price sum | 100.1 | 100.1 |
| Bank | 0.4 | 0.4 |
| Budget (team_value) | 100.5 | 100.5 |
| Free transfers | 4 | 4 left this week, 5 at the GW16 deadline |

The GW14 final.md forecast 1 free transfer after the free hit week. The
account shows 4 (`my-team` read 2026-12-11 13:53 UTC), so the free hit kept
the banked count. The finalizer logs that reading (agents/finalizer.md §2).

## Squad source — owned squad after the free hit

GW14 played `chip: freehit`. `objective`'s first line confirms it reads the
owned squad from the GW13 final.md and the chips from GW14:

```
objective gw15 — horizon GW15–GW20; squad from data/decisions/gw13/final.md (gw14 played freehit; chips and free transfers from data/decisions/gw14/final.md)
sell basis: relayed (Σ sell 100.1 + bank 0.4 = 100.5); sell file data/executor/gw15/sell-prices.json (my-team read 2026-12-11 13:53 UTC, free transfers 4)
```

The 15 elements in the sell file are the GW13 picks.

## Verification — objective (verbatim)

`uv run python -m fpl objective --gw 15 --sell-file data/executor/gw15/sell-prices.json --moves none`

```
objective gw15 — horizon GW15–GW20; squad from data/decisions/gw13/final.md (gw14 played freehit; chips and free transfers from data/decisions/gw14/final.md)
sell basis: relayed (Σ sell 100.1 + bank 0.4 = 100.5); sell file data/executor/gw15/sell-prices.json (my-team read 2026-12-11 13:53 UTC, free transfers 4)
transfer bar: base 1.5; conditions: ft_held 0.0 (tracked), sold_own_form 0.0 (tracked), sold_club_form 0.0 (tracked), sold_points_form 0.0 (tracked), bought_form 0.0 (tracked), bought_club_form 0.0 (tracked), bought_points_form 0.0 (tracked)
  ft_held: 4 free transfers held (≥ 3)
baseline: blend 341.310 prior 327.648
legal single moves: 1722 (pool 440); top 10 by blend:
  1 | Trafford → Tzolakis | +1.627 | -2.346 | bank 0.8 | p4₃ 0.50 | ret5 3/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend + prior −0.72 < 0)
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  2 | Kinsky → Tzolakis | +1.627 | +0.024 | bank 0.2 | p4₃ 0.50 | ret5 3/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | passes free gate
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  3 | Van Hecke → Silva | +1.567 | -0.729 | bank 0.3 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | passes free gate
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
  4 | Van Hecke → Jacquet | +1.472 | -0.046 | bank 0.3 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
  5 | Van Hecke → Muharemović | +1.116 | -0.465 | bank 0.2 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
      bought_club_form: Muharemović's club LEE xG for − against +0.80 per match over GW12–GW14 (3 matches) ≥ +0.50
  6 | Tavernier → Groß | +1.087 | -1.229 | bank 0.5 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.14 < 0)
  7 | Van Hecke → Branthwaite | +1.034 | -0.751 | bank 0.0 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
  8 | Van Hecke → Murillo | +1.010 | -0.252 | bank 0.0 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
      bought_points_form: Murillo actual − EP +1.72 a round over GW12–GW14 ≥ +1.00
  9 | Hill → Silva | +0.923 | -1.306 | bank 0.8 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.38 < 0)
  10 | Hill → Jacquet | +0.684 | -0.970 | bank 0.8 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.29 < 0)
plan: none — blend +0.000 prior +0.000; bank 0.4; transfers 0 (free 4, hits 0); FT next 5
after plan, best single: Kinsky → Tzolakis +1.627 / +0.024 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): passes free gate
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
reference (greedy): Kinsky → Tzolakis +1.627 / +0.024 (bar 1.5 (ft_held 0.0, bought_points_form 0.0)), Van Hecke → Silva +1.567 / -0.729 (bar 1.5 (ft_held 0.0, sold_points_form 0.0)) — blend +3.194 prior -0.705
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
tie-break move: none within 0.5
tie-break: none in band
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | E.Le Fée → Groß + Trafford → Tzolakis | +4.283 | -2.265 | bank 0.0 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_points_form 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  2 | E.Le Fée → Groß + Hill → Silva | +3.579 | -1.271 | bank 0.0 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
  3 | Justin → Silva + Trafford → Tzolakis | +3.445 | -3.279 | bank 0.1 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_points_form 0.0)
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  4 | E.Le Fée → Groß + Van Hecke → Elvedi | +2.823 | -0.341 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
      bought_club_form: Elvedi's club LEE xG for − against +0.80 per match over GW12–GW14 (3 matches) ≥ +0.50
      bought_points_form: Elvedi actual − EP +1.42 a round over GW12–GW14 ≥ +1.00
  5 | E.Le Fée → Groß + Justin → O'Shea | +2.539 | -0.802 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£0.3m | Justin → Silva | +1.818 | -0.933 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
  2 | +£0.3m | Justin → Jacquet | +1.579 | -0.597 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
  3 | +£0.4m | E.Le Fée → Groß | +2.656 | +0.081 | bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) | n/a: sold_own_form
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
verdict: FAIL: further free move passes: Kinsky → Tzolakis +1.627 / +0.024 (bar 1.5 (ft_held 0.0, bought_points_form 0.0)); plan gain +0.000 below the blend-only greedy reference +3.194
GW15 XI 3-4-3 56.041: Kinsky, Gabriel, De Cuyper, Van Hecke, Barnes, Gibbs-White, Gomez, Tavernier, Haaland, Isak, Barry; captain top 5: Haaland 5.902 0.94, Barnes 5.297 0.95, Gibbs-White 4.891 0.95, Gabriel 4.798 0.95, De Cuyper 4.766 0.95
boundary pairs within 0.25: Tavernier 3.710 (DefCon 0.047) | Hill 3.645 (0.290)
bench: Trafford 3.310, Hill 3.645, Justin 3.408, E.Le Fée 1.780 (p 0.40 — dead)
chip freehit GW20–38: GW20 +3.424 / +2.250 — verdict: opens GW20
chip bboost GW20–38: GW20 +14.507 / +14.566 — verdict: opens GW20
```

The `baseline:` line is in the swap-pass run below
(`baseline: blend 341.310 prior 327.648`).

## Step 1 — budget skeleton

Two premiums above £9m, both kept: Haaland (sells 15.6, EP6 33.43) and Isak
(sells 9.2, EP6 28.96). No sale of either appears in the top 25 single moves.
A third premium cannot be bought with bank 0.4 without two more sales, and
no enabling sale passes its bar (see the linked pairs in Step 4).

## Step 2 — XI fill by raw EP

`objective`'s GW15 XI is 3-4-3, 56.041 with the captain doubled: Kinsky;
Gabriel, De Cuyper, Van Hecke; Barnes, Gibbs-White, Gomez, Tavernier;
Haaland, Isak, Barry.

Boundary (C20): `objective` prints one pair within 0.25,
`Tavernier 3.710 (DefCon 0.047) | Hill 3.645 (0.290)`, gap 0.065. Inside the
band the higher DefCon share starts, so **Hill starts and Tavernier is first
on the bench**. The XI becomes 4-3-3 and the predicted GW15 total
56.041 − 3.710 + 3.645 = 55.976.

The keepers are outside the band: Kinsky 3.578 against Trafford 3.310, gap
0.268. Kinsky starts.

Final bank 0.4, inside the £0.5m limit.

## Step 3 — bench

Rotating keeper pair, as since the GW8 wildcard: the higher GW EP starts
(Kinsky this week).

Outfield bench on GW15 EP: Tavernier 3.710, Justin 3.408, E.Le Fée 1.780.
No pair is within 0.25 (Tavernier and Justin are 0.302 apart), so C8 does
not apply and EP order stands. E.Le Fée is last: expected back 13 Dec,
p_start 0.40 for GW15.

Bench: 12 Trafford · 13 Tavernier · 14 Justin · 15 E.Le Fée.

## Step 4 — swap pass (audit trail)

`uv run python -m fpl objective --gw 15 --sell-file data/executor/gw15/sell-prices.json`

```
baseline: blend 341.310 prior 327.648
legal single moves: 1722 (pool 440); top 10 by blend:
  1 | Trafford → Tzolakis | +1.627 | -2.346 | bank 0.8 | p4₃ 0.50 | ret5 3/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | fails (blend + prior −0.72 < 0)
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  2 | Kinsky → Tzolakis | +1.627 | +0.024 | bank 0.2 | p4₃ 0.50 | ret5 3/5 | bar 1.5 (ft_held 0.0, bought_points_form 0.0) | passes free gate
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  3 | Van Hecke → Silva | +1.567 | -0.729 | bank 0.3 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | passes free gate
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
  4 | Van Hecke → Jacquet | +1.472 | -0.046 | bank 0.3 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
  5 | Van Hecke → Muharemović | +1.116 | -0.465 | bank 0.2 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
      bought_club_form: Muharemović's club LEE xG for − against +0.80 per match over GW12–GW14 (3 matches) ≥ +0.50
  6 | Tavernier → Groß | +1.087 | -1.229 | bank 0.5 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.14 < 0)
  7 | Van Hecke → Branthwaite | +1.034 | -0.751 | bank 0.0 | p4₃ - | ret5 2/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
  8 | Van Hecke → Murillo | +1.010 | -0.252 | bank 0.0 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0) | fails (blend < 1.5 (ft_held 0.0, sold_points_form 0.0, bought_points_form 0.0))
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
      bought_points_form: Murillo actual − EP +1.72 a round over GW12–GW14 ≥ +1.00
  9 | Hill → Silva | +0.923 | -1.306 | bank 0.8 | p4₃ - | ret5 3/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.38 < 0)
  10 | Hill → Jacquet | +0.684 | -0.970 | bank 0.8 | p4₃ - | ret5 4/5 | bar 1.5 (ft_held 0.0) | fails (blend + prior −0.29 < 0)
tie-break move: none within 0.5
```

No `tie-break group:` line is printed. Moves ranked 11–25 (`--top 25`) all
fail on `objective`'s own gate; the best is Justin → Elvedi +0.668 / −0.679.

`objective`'s gate passes two moves, and they are its greedy reference:

`uv run python -m fpl objective --gw 15 --sell-file data/executor/gw15/sell-prices.json --moves 496:572,112:566`

```
plan: Kinsky → Tzolakis, Van Hecke → Silva — blend +3.194 prior -0.705; bank 0.1; transfers 2 (free 4, hits 0); FT next 3
  move Kinsky → Tzolakis: +1.627 / +0.024 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): passes free gate
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  move Van Hecke → Silva: +1.567 / -0.729 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): passes free gate
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
after plan, best single: Tavernier → Groß +1.216 / -1.273 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.06 < 0)
reference (greedy): Kinsky → Tzolakis +1.627 / +0.024 (bar 1.5 (ft_held 0.0, bought_points_form 0.0)), Van Hecke → Silva +1.567 / -0.729 (bar 1.5 (ft_held 0.0, sold_points_form 0.0)) — blend +3.194 prior -0.705
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
tie-break move: none within 0.5
tie-break: none in band
verdict: PASS — Kinsky → Tzolakis against bar 1.5 (ft_held 0.0, bought_points_form 0.0); Van Hecke → Silva against bar 1.5 (ft_held 0.0, sold_points_form 0.0)
```

### C4/C12 band-low test — Tzolakis (transfer in)

Hull are a promoted club: every week of GW15–20 is banded.
Drop = 4 × min(0.15, p_cs) × p_start_gw.

| GW | Fixture | p_cs | p_start_gw | Drop |
|---|---|---|---|---|
| 15 | TOT (H) | 0.29 | 0.95 | 0.570 |
| 16 | MCI (A) | 0.12 | 0.95 | 0.456 |
| 17 | LIV (H) | 0.19 | 0.95 | 0.570 |
| 18 | LEE (H) | 0.24 | 0.95 | 0.570 |
| 19 | SUN (A) | 0.23 | 0.95 | 0.570 |
| 20 | NFO (A) | 0.19 | 0.95 | 0.570 |
| Sum | | | | 3.306 |

Kinsky → Tzolakis after the drop: −1.679 blend / −3.282 prior-only. Blend is
below bar 1.5 and blend + prior-only is below 0. **The move fails C4/C12.**
One banded week alone (0.570) already takes the blend gain to +1.057, below
the bar, so the result does not depend on how many weeks he would start.

### C4/C12 band-low test — Silva (transfer in)

Bournemouth have one banded week in GW15–20: GW16, COV (H).

| GW | Fixture | p_cs | p_start_gw | Drop |
|---|---|---|---|---|
| 16 | COV (H) | 0.39 | 0.95 | 0.570 |

Van Hecke → Silva after the drop: +0.997 blend / −1.299 prior-only. Blend is
below bar 1.5 and blend + prior-only is −0.302. **The move fails C4/C12.**

The rule subtracts the incoming player's drop only. Van Hecke has a banded
week of his own (GW15, HUL A), which the rule does not net off; that is a
choice of the rule, noted here for the reviewer.

### Result

Both moves that pass `objective`'s gate fail the transfer rule once the
band-low drop is taken off. No other single passes `objective`'s gate
(rank 4, Van Hecke → Jacquet, +1.472 / −0.046, is below bar 1.5 before any
drop, and Liverpool have two banded weeks). **Plan: no transfer; all four
free transfers are kept.**

`objective --moves none` exits 1 with `further free move passes: Kinsky →
Tzolakis` because it does not know the band-low test. This is logged as a
backlog row (GW15, A4, TOOL).

### Linked pairs and bank unlock (printed only, never graded)

```
linked pairs: top 5 by blend, one per two sales — the first buy is unaffordable alone, the second sale pays for it; gains score the pair as one plan, while the gate judges each move's marginal against its bar
  1 | E.Le Fée → Groß + Trafford → Tzolakis | +4.283 | -2.265 | bank 0.0 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_points_form 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  2 | E.Le Fée → Groß + Hill → Silva | +3.579 | -1.271 | bank 0.0 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
  3 | Justin → Silva + Trafford → Tzolakis | +3.445 | -3.279 | bank 0.1 | bars 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, bought_points_form 0.0)
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
      bought_points_form: Tzolakis actual − EP +1.47 a round over GW12–GW14 ≥ +1.00
  4 | E.Le Fée → Groß + Van Hecke → Elvedi | +2.823 | -0.341 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, sold_points_form 0.0, bought_club_form 0.0, bought_points_form 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
      sold_points_form: Van Hecke actual − EP -1.17 a round over GW12–GW14 ≤ -1.00
      bought_club_form: Elvedi's club LEE xG for − against +0.80 per match over GW12–GW14 (3 matches) ≥ +0.50
      bought_points_form: Elvedi actual − EP +1.42 a round over GW12–GW14 ≥ +1.00
  5 | E.Le Fée → Groß + Justin → O'Shea | +2.539 | -0.802 | bank 0.2 | bars 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) / 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
bank unlock: smallest extra bank that lets an unaffordable single pass its bar (blend ≥ bar, blend + prior ≥ 0)
  1 | +£0.3m | Justin → Silva | +1.818 | -0.933 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
  2 | +£0.3m | Justin → Jacquet | +1.579 | -0.597 | bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0)
      sold_own_form: Justin DefCon/90 4.29 over GW12–GW14 (210 min) v model 7.26: ratio 0.59 < 0.6
      sold_points_form: Justin actual − EP -1.95 a round over GW12–GW14 ≤ -1.00
  3 | +£0.4m | E.Le Fée → Groß | +2.656 | +0.081 | bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0) | n/a: sold_own_form
      sold_club_form: E.Le Fée's club SUN xG for − against -0.97 per match over GW12–GW14 (3 matches) ≤ -0.50
      sold_points_form: E.Le Fée actual − EP -1.18 a round over GW12–GW14 ≤ -1.00
```

E.Le Fée → Groß (+2.656 / +0.081) passes its bar but costs £0.4m more than
the bank holds. Each sale that would pay for it fails on its own marginal:

```
plan: E.Le Fée → Groß, Trafford → Tzolakis — blend +4.283 prior -2.265; bank 0.0; transfers 2 (free 4, hits 0); FT next 3
  move E.Le Fée → Groß: +2.656 / +0.081 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0): passes free gate; n/a: sold_own_form
  move Trafford → Tzolakis: +1.627 / -2.346 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): fails (blend + prior −0.72 < 0)
after plan, best single: Hill → Silva +0.923 / -1.352 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.43 < 0)
verdict: FAIL: Trafford → Tzolakis +1.627 / -2.346 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0, bought_points_form 0.0), blend + prior ≥ 0)

plan: E.Le Fée → Groß, Hill → Silva — blend +3.579 prior -1.271; bank 0.0; transfers 2 (free 4, hits 0); FT next 3
  move E.Le Fée → Groß: +2.656 / +0.035 — bar 1.5 (ft_held 0.0, sold_club_form 0.0, sold_points_form 0.0): passes free gate; n/a: sold_own_form
  move Hill → Silva: +0.923 / -1.352 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.43 < 0)
after plan, best single: Trafford → Tzolakis +1.627 / -2.346 — bar 1.5 (ft_held 0.0, bought_points_form 0.0): fails (blend + prior −0.72 < 0)
verdict: FAIL: Hill → Silva +0.923 / -1.352 fails the free gate (blend ≥ bar 1.5 (ft_held 0.0), blend + prior ≥ 0)
```

`--moves 542:124,112:566` refuses: `cannot afford — bank after -0.5`.
The rule judges each move's marginal, so no pair is taken.

### C14 — prior-only sign

No hit is taken. Van Hecke → Silva is negative on prior-only (−0.729) before
the band-low drop.

### Held players in banded weeks (accepted risk)

Held players start on EP order whatever the band. Banded weeks in the
window: Kinsky and Van Hecke GW15 (HUL A); Barnes GW15 (IPS A); Hill and
Tavernier GW16 (COV H); Haaland GW16 (HUL H); De Cuyper and Gomez GW16
(IPS H); Isak GW17 (HUL A) and GW19 (COV H); Trafford and Justin GW18
(HUL A); Gabriel GW19 (IPS H); E.Le Fée GW19 (HUL H); Gibbs-White GW20
(HUL H).

### Analyst escalations

None changes a decision.

| Escalation | Effect on this proposal |
|---|---|
| Virgil 50% knee, p_start 0.45 GW15 | not owned; EP6 23.23 at £6.5m, in no top-25 move |
| Gakpo understated if he starts GW15 | not owned; EP6 14.32 at £7.0m; a GW15 start adds about 2 EP, far short of any MID he would replace |
| Osula EP6 possibly generous (share check xG EP>club) | not owned; EP6 20.97 is already below Barry 26.63, so a cut only widens the gap |
| Thomas-Asante EP6 about 1–2 low | not owned; EP6 9.76 plus 2 stays far below Barry 26.63 |

## Squad

Price = selling price from the sell file; EP6 = `ep_total6`;
GW15 = `ep_gw[0]`; p = `p_start_gw[0]`.

| Pos | Player | Club | Price | p GW15 | GW15 EP | EP6 | Role |
|---|---|---|---|---|---|---|---|
| GKP | Kinsky | TOT | 4.5 | 0.95 | 3.578 | 19.65 | XI |
| GKP | Trafford | LEE | 5.1 | 0.95 | 3.310 | 21.44 | bench 12 |
| DEF | Gabriel | ARS | 8.1 | 0.95 | 4.798 | 30.37 | XI |
| DEF | De Cuyper | BHA | 5.6 | 0.95 | 4.766 | 27.46 | XI |
| DEF | Van Hecke | TOT | 5.1 | 0.88 | 4.070 | 21.66 | XI |
| DEF | Hill | BOU | 5.6 | 0.95 | 3.645 | 25.14 | XI (C20) |
| DEF | Justin | LEE | 4.5 | 0.92 | 3.408 | 23.47 | bench 14 |
| MID | Barnes | NEW | 6.2 | 0.95 | 5.297 | 29.37 | XI, vice |
| MID | Gibbs-White | NFO | 7.9 | 0.95 | 4.891 | 31.46 | XI |
| MID | Gomez | BHA | 5.0 | 0.95 | 4.230 | 24.77 | XI |
| MID | Tavernier | BOU | 6.5 | 0.88 | 3.710 | 25.95 | bench 13 |
| MID | E.Le Fée | SUN | 5.6 | 0.40 | 1.780 | 21.55 | bench 15 (dead GW15) |
| FWD | Haaland | MCI | 15.6 | 0.94 | 5.902 | 33.43 | XI, captain |
| FWD | Isak | LIV | 9.2 | 0.94 | 4.573 | 28.96 | XI |
| FWD | Barry | EVE | 5.6 | 0.94 | 4.324 | 26.63 | XI |

Objective: baseline 341.310 / 327.648, plan +0.000 / +0.000.

## Starting XI — 4-3-3

Kinsky; Gabriel, De Cuyper, Van Hecke, Hill; Barnes, Gibbs-White, Gomez;
Haaland (C), Isak, Barry. Predicted GW15 points: 55.976 with the captain
doubled (`objective`'s 56.041 less the C20 swap, Tavernier 3.710 → Hill
3.645).

## Captaincy

Top 5 among the XI by single-GW EP (`objective`'s captain line):

| # | Player | GW15 EP | p_start_gw[0] | Gap to #1 |
|---|---|---|---|---|
| 1 | Haaland | 5.902 | 0.94 | — |
| 2 | Barnes | 5.297 | 0.95 | 0.605 |
| 3 | Gibbs-White | 4.891 | 0.95 | 1.011 |
| 4 | Gabriel | 4.798 | 0.95 | 1.104 |
| 5 | De Cuyper | 4.766 | 0.95 | 1.136 |

Haaland leads by 0.605, outside the 0.5 tie band, so the higher EP decides:
**captain Haaland, vice Barnes**.

Band-low ranking: among the five only Barnes has a banded GW15 fixture
(IPS A, p_cs 0.24, p_start 0.95; drop 1 × 0.15 × 0.95 = 0.143, so 5.154).
He stays second, ahead of Gibbs-White 4.891. The order is unchanged, so the
undiscounted ranking stands.

## Bench order

12 Trafford (GK) · 13 Tavernier 3.710 · 14 Justin 3.408 · 15 E.Le Fée 1.780
(Step 3).

Bench check: E.Le Fée (slot 15, 0.40)

## Transfers

None. Free transfers: 4 held, 0 used, 5 at the GW16 deadline. Five is the
cap, so a free transfer not used in GW16 adds nothing further; that is not
a reason to move this week, and each GW16 move still has to pass its bar.

Gate ids: 496,385,4,115,112,60,332,453,480,127,68,542,411,379,249

## Chips

All four set-1 chips are played: wildcard GW8, 3xc GW9, bboost GW12,
freehit GW14 (`chips_used`; the bootstrap `chips` array closes set 1 at
GW19 and opens set 2 at GW20). `objective` prints only the set-2 windows:

```
chip freehit GW20–38: GW20 +3.424 / +2.250 — verdict: opens GW20
chip bboost GW20–38: GW20 +14.507 / +14.566 — verdict: opens GW20
```

**chip: null.** No chip can be played in GW15.

Provisional chip plan: no set-1 chip remains, so there is nothing to
earmark. Set 2 opens at GW20, where only one week is scored so far; no
earmark is made on one reading.

## Rejected alternatives

| Alternative | objective (blend / prior-only) | Why not |
|---|---|---|
| Kinsky → Tzolakis | +1.627 / +0.024, bar 1.5 | fails C4/C12: −1.679 / −3.282 after a 3.306 band-low drop |
| Van Hecke → Silva | +1.567 / −0.729, bar 1.5 | fails C4/C12: +0.997 / −1.299 after a 0.570 band-low drop |
| Both (greedy reference) | +3.194 / −0.705 | each move fails C4/C12 |
| Van Hecke → Jacquet | +1.472 / −0.046 | blend below bar 1.5 |
| Trafford → Tzolakis | +1.627 / −2.346 | blend + prior −0.72 below 0 |
| Tavernier → Groß | +1.087 / −1.229 | blend + prior −0.14 below 0 |
| E.Le Fée → Groß | +2.656 / +0.081 | not affordable (needs £0.4m more); no paying sale passes its bar |
| Start Tavernier over Hill | +0.065 GW15 EP | C20: inside 0.25 the higher DefCon share starts (0.290 v 0.047) |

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
| S8 | 7 | standing | honoured as the tie-break it was accepted as: objective prints `tie-break move: none within 0.5` and no buy is made, so no buy is inside its band; the two moves objective passes, Kinsky → Tzolakis (ret5 3/5) and Van Hecke → Silva (ret5 3/5), have different outgoing players and both fail C4/C12; captain Haaland 5.902 leads Barnes 5.297 by 0.605, outside 0.5; EP6 delta of the row 0.00 |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: Kinsky → Tzolakis +1.627 and Van Hecke → Silva +1.567 are within 0.5 on objective's gate, but with 4 free transfers they are not alternatives, and both fail the transfer rule after the band-low drop (−1.679 / −3.282 and +0.997 / −1.299), so no sale is made; EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |
| S12 | 13 | withdrawn | retracted by S13 |
| S13 | 13 | followed | withdraws S12 |
| S14 | 13 | followed | Mbeumo sold for Gibbs-White (£7.8m v his £7.7m sale), +2.048 blend / +0.568 prior-only against bar 1.5 as objective prints it, +1.906 / +0.426 after the NFO v HUL band-low drop; it is the greedy reference, so the plan is the same without this row: EP6 delta 0.00; not taken: Wirtz, Mbeumo → Wirtz −1.241 / +1.006 fails the free gate (blend + prior −0.23 < 0) |
| S15 | 13 | standing | accepted as policy inside the transfer rule: each move is judged against the bar objective prints for it; no move of this shape passes this week: Hill → Silva (£0.4m cheaper, no form condition holds) +0.923 / −1.306 fails (blend + prior −0.38 < 0), and Van Hecke → Silva (sold_points_form holds, £0.1m dearer) +1.567 / −0.729 fails after the band-low drop (+0.997 < bar 1.5); every condition adjustment is 0.0 (tracked), so no lower out-of-form bar exists yet; EP6 delta of the row 0.00 |
| S16 | 13 | standing | the every-move part is in force through objective: base bar 1.5 against the earlier 2.0, and Kinsky → Tzolakis +1.627 and Van Hecke → Silva +1.567 pass objective's gate only because of it, though both then fail C4/C12; the lower out-of-form bar is not numbered yet: sold_own_form, sold_club_form and sold_points_form print 0.0 (tracked); stays standing until objective carries that number, never set by hand here; EP6 delta of the row 0.00 |

Malformed: none

## STATE

```yaml
# free_transfers_banked = FTs available at the GW16 deadline: 4 live at GW15 (sell file, relayed) − 0 used + 1 accrued, capped at 5 (objective: FT next 5).
# team_value 100.5 = selling-price sum 100.1 + bank 0.4, the sell file's budget. Squad = the owned squad (GW13 picks); GW14 was a free hit week.
gw: 15
team_id: 8455344
team_value: 100.5
bank: 0.4
free_transfers_banked: 5
chip: null
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
  - {chip: bboost, gw: 12}
  - {chip: freehit, gw: 14}
transfers_made: []
chip_plan: []
picks:
  - {id: 496, name: Kinsky, position: 1, captain: false, vice: false}
  - {id: 4, name: Gabriel, position: 2, captain: false, vice: false}
  - {id: 115, name: De Cuyper, position: 3, captain: false, vice: false}
  - {id: 112, name: Van Hecke, position: 4, captain: false, vice: false}
  - {id: 60, name: Hill, position: 5, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 6, captain: false, vice: true}
  - {id: 480, name: Gibbs-White, position: 7, captain: false, vice: false}
  - {id: 127, name: Gomez, position: 8, captain: false, vice: false}
  - {id: 411, name: Haaland, position: 9, captain: true, vice: false}
  - {id: 379, name: Isak, position: 10, captain: false, vice: false}
  - {id: 249, name: Barry, position: 11, captain: false, vice: false}
  - {id: 385, name: Trafford, position: 12, captain: false, vice: false}
  - {id: 68, name: Tavernier, position: 13, captain: false, vice: false}
  - {id: 332, name: Justin, position: 14, captain: false, vice: false}
  - {id: 542, name: E.Le Fée, position: 15, captain: false, vice: false}
```
