# GW16 Final (2026/27)

Deadline **2026-12-19T11:00:00Z**. Built from
data/decisions/gw16/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw16/review.md (verdict APPROVE, no HIGH finding; M1 to M4;
L1 to L6; no revision loop). The previous final is
data/decisions/gw15/final.md. The user reviewed the red-team's alternatives
(Van Hecke → Muharemović alone; the three-move plan E.Le Fée → Groß,
Van Hecke → O'Nien, Barry → Mateta, which breaks the transfer rule) and chose
the proposed plan as written.

**Two free transfers: Tavernier → Groß, Van Hecke → Silva. No hit, no chip.
4-4-2, Haaland (C), Groß (V). Predicted GW16 XI 62.510 with Haaland's points
doubled. Five free transfers held; 4 at the GW17 deadline.**

## Freshness gate

`fpl flags --gw 16` refreshed at 2026-12-18 09:53:06 UTC on the proposal's
`Gate ids:` line (the 15 squad ids after the plan, Groß and Silva included),
against baseline
`data/raw/gw16/.archive/bootstrap-20261218T091852_573822Z.json` (age 0.6h).
Exit 0. Delta: `data/raw/gw16/flags-delta-20261218T095306_168450Z.json`.

| Result | Detail |
|---|---|
| **PASS** | `gate: 0 of 15 ids changed`. 13 of 15 status `a`; Justin `d`, 75%, "Knock - 75% chance of playing" (unchanged, priced at p_start 0.72); E.Le Fée `i`, 0%, "Knee injury - Unknown return date" (unchanged, priced at p_start 0.00). Gibbs-White, Haaland and Isak carry cleared 100% flags. Pool (informational): 0 changed. |

## Entry state

`fpl my-team --gw 16` (session live): free transfers 5, made 0;
selling-price sum 100.1; bank 0.4; budget 100.5. Equals the proposal's
`team_value` 100.5; copied unchanged. The 15 elements are the GW15 `picks:`.
Chips: wildcard, 3xc, bboost and freehit all played (set 1 complete).

Free-transfer forecast check: f 5, transfers 2, chip null → min(5, 5 − 2 + 1)
= 4; the proposal's `free_transfers_banked` is 4. Passes. The GW15 final.md
forecast 5 for this deadline; my-team shows 5. No discrepancy.

## Squad — predicted points (calibration record)

`GW16 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW16` =
`p_start_gw[0]` from `data/analysis/gw16/players-{pos}.json` (model
818bf3ed), copied as written there. Price = selling price from my-team (equal
to the sell file data/executor/gw16/sell-prices.json) for held players, and
bootstrap now_cost for the two buys; sum 100.1 + bank 0.4 = 100.5.

| Slot | Pos | Player | Id | Club | Price | GW16 EP | EP6 | p_start GW16 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Trafford | 385 | LEE | 5.1 | 3.903 | 22.61 | 0.95 | XI |
| 2 | DEF | Hill | 60 | BOU | 5.7 | 5.486 | 28.97 | 0.95 | XI |
| 3 | DEF | De Cuyper | 115 | BHA | 5.6 | 5.362 | 26.69 | 0.95 | XI |
| 4 | DEF | Silva | 566 | BOU | 5.2 | 5.125 | 26.93 | 0.95 | XI (in) |
| 5 | DEF | Gabriel | 4 | ARS | 8.1 | 4.879 | 29.47 | 0.95 | XI |
| 6 | MID | Groß | 124 | BHA | 6.3 | 5.451 | 29.06 | 0.95 | XI (in) · Vice |
| 7 | MID | Gibbs-White | 480 | NFO | 7.9 | 5.239 | 29.88 | 0.95 | XI |
| 8 | MID | Gomez | 127 | BHA | 5.0 | 4.694 | 25.36 | 0.95 | XI |
| 9 | MID | Barnes | 453 | NEW | 6.3 | 4.567 | 27.63 | 0.95 | XI |
| 10 | FWD | Haaland | 411 | MCI | 15.6 | 6.685 | 36.36 | 0.94 | XI · Captain |
| 11 | FWD | Isak | 379 | LIV | 9.1 | 4.434 | 28.69 | 0.94 | XI |
| 12 | GKP | Kinsky | 496 | TOT | 4.5 | 3.17 | 19.95 | 0.95 | Bench GK |
| 13 | FWD | Barry | 249 | EVE | 5.6 | 4.075 | 25.28 | 0.94 | Bench 1 |
| 14 | DEF | Justin | 332 | LEE | 4.5 | 3.228 | 22.14 | 0.72 | Bench 2 |
| 15 | MID | E.Le Fée | 542 | SUN | 5.6 | 0.0 | 12.21 | 0.0 | Bench 3 (dead) |
| | | **Total** | | | **100.1** + bank 0.4 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: BHA 3 (De Cuyper, Groß, Gomez); BOU 2,
LEE 2; ARS, NFO, NEW, MCI, LIV, TOT, EVE, SUN 1 each. No club above 3.

## Starting XI — 4-4-2

Trafford; Hill, De Cuyper, Silva, Gabriel; Groß, Gibbs-White, Gomez, Barnes;
Haaland, Isak. EP order; `objective` prints `boundary pairs within 0.25:
none` (Barnes 4.567 against Barry 4.075), so C20 decides nothing. Predicted
GW16 XI 62.510, Haaland's points doubled.

Keepers are outside the band (Trafford 3.903 v Kinsky 3.170, gap 0.733):
Trafford starts.

## Captain and vice

- **Captain Haaland** (MCI v HUL), GW16 EP 6.685, band-low drop 0.000.
- **Vice Groß** (BHA v IPS), 5.451; 5.308 after a 0.142 band-low drop.

`objective`'s band-low ranking replaces the plain one this week: Haaland
6.685, Groß 5.308, Gibbs-White 5.239, Hill 4.916, Gabriel 4.879. Haaland leads
by 1.377, outside the 0.5 band. Groß leads Gibbs-White by 0.069, both
p_start 0.95, so the higher EP stands.

## Bench order

12 Kinsky (GK) · 13 Barry 4.075 · 14 Justin 3.228 (75% knock, p_start 0.72) ·
15 E.Le Fée 0.0 (p_start 0.00, dead). Barry and Justin are 0.847 apart,
outside the C8 band, so EP order stands.

## Transfers

| Out | Sell | In | Buy | Hit |
|---|---:|---|---:|---:|
| Tavernier (68) | 6.4 | Groß (124) | 6.3 | 0 |
| Van Hecke (112) | 5.1 | Silva (566) | 5.2 | 0 |

Sales 11.5 = buys 11.5; bank stays 0.4. Free transfers: 5 held, 2 used, 4 at
the GW17 deadline. Hit 0.

Transfer rule, read from `objective`'s per-move lines (plan
`--moves 68:124,112:566`, adj blend +4.745 / prior −3.496):

- `move Tavernier → Groß: +2.728 / -2.911, drop -0.128, adj +2.856 / -2.784 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0): passes free gate`
- `move Van Hecke → Silva: +2.821 / +0.403, drop 1.140, adj +1.681 / -0.737 — bar 1.5 (ft_held 0.0, sold_points_form 0.0): passes free gate`
- `after plan, best single: Isak → Mateta +1.374 / -3.463, drop 0.000, adj +1.374 / -3.463 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_points_form 0.0): fails (blend + prior −2.09 < 0)`

Both marginals pass and no further free move passes, so the written rule
holds. `objective --moves` still exits 1 (`verdict: FAIL: plan gain +4.745
below the blend-only greedy reference +5.550`): it does so for every plan this
week, `--moves none` included, because the greedy reference itself fails the
free gate (Tavernier → Groß −0.03 beside Muharemović). This is a tool defect,
confirmed by the red-team (M4) and already in docs/backlog.md; it is not a
fault in the plan.

## Chips

`chip: null`. All four set-1 chips are played (wildcard GW8, 3xc GW9, bboost
GW12, freehit GW14). The bootstrap `chips` array opens set 2 at GW20;
`objective` prints `opens GW20` for freehit (GW20 +4.404 / +1.869) and
bboost (GW20 +13.706 / +13.516). No chip can be played this week.

Provisional chip plan: none (`chip_plan: []`).

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| M1 | MED | Two thin margins: Tavernier → Groß clears blend + prior by 0.07 only beside Silva (−0.03 beside Muharemović); Silva clears bar 1.5 by 0.181 after a 1.140 band-low drop. The defender choice is what lets the Groß move pass. | Both moves pass the written rule as printed. Plan A is +1.879 adj blend above the fallback (Van Hecke → Muharemović alone), and `fpl conditions` gives no sign that blend misjudges out-of-form players. The user chose A. |
| M2 | MED | A three-move plan (E.Le Fée → Groß, Van Hecke → O'Nien, Barry → Mateta) scores +8.514 / +2.664, well above A on both readings, but its money-freeing move fails its marginal (−0.226 / −0.912), so it breaks the transfer rule. A partly closes the door on it. | The rule blocks it (docs/ep-model.md §7: the money-freeing move must pass on its own). The user reviewed it and chose A. |
| M3 | MED | Bench cover is thin: E.Le Fée is dead (p_start 0.00, unknown return), Justin 75% (p_start 0.72); Barry is the only reliable outfield substitute. | Every repair of E.Le Fée is unaffordable alone or needs a funding sale that fails its bar. First thing to re-test at GW17 with 4 free transfers. |
| M4 | MED | `objective --moves` exits 1 for the chosen plan; this week carries no PASS line. | Tool defect: the greedy reference fails its own free gate, so every plan exits 1. The rule is read from the per-move lines, which hold. Already logged to the backlog. |
| L3 | LOW | Groß is up £0.8m this season; Tavernier costs £6.9m to buy back. | POST early once approved. Bank after the plan is £0.4m. |

## Rationale summary

- Tavernier → Groß (S15 shape: sold_own_form and sold_points_form hold for
  Tavernier, bought_points_form for Groß) and Van Hecke → Silva (Van Hecke
  75% illness, sold_points_form holds). Both pass bar 1.5 after the band-low
  drop; no further free move passes.
- Plan A chosen over Van Hecke → Muharemović alone (+4.745 against +2.866
  adj blend; +0.99 in GW16 alone), at the cost of a worse prior-only reading
  (−3.496 against −0.258).
- Four free transfers carried into GW17; E.Le Fée's dead slot is the first
  re-test.
- Haaland captain on a 1.377 band-low lead; Groß vice.
- No chip: set 1 is complete and set 2 opens at GW20.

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
