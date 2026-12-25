# GW17 Final (2026/27)

Deadline **2026-12-26T11:00:00Z**. Built from
data/decisions/gw17/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw17/review.md (verdict APPROVE, no HIGH finding; M1 to M3;
L1 to L5; no revision loop). The previous final is
data/decisions/gw16/final.md.

**Two free transfers: Isak → Calvert-Lewin, E.Le Fée → Wirtz. No hit, no chip.
4-4-2, Haaland (C), Calvert-Lewin (V). Predicted GW17 XI 58.256 with Haaland's
points doubled. Four free transfers held; 3 at the GW18 deadline.**

## Freshness gate

`fpl flags --gw 17` refreshed at 2026-12-25 22:04:50 UTC on the proposal's
`Gate ids:` line (the 15 squad ids after the plan, Calvert-Lewin and Wirtz
included), against baseline
`data/raw/gw17/.archive/bootstrap-20261225T213913_022122Z.json` (age 0.4h).
Exit 0. Delta: `data/raw/gw17/flags-delta-20261225T220450_964150Z.json`.

| Result | Detail |
|---|---|
| **PASS** | `gate: 0 of 15 ids changed`. All 15 status `a`, no news text. Wirtz, Gibbs-White, Haaland, Calvert-Lewin and Justin carry cleared 100% flags. Pool (informational): 0 changed. |

## Entry state

`fpl my-team --gw 17` (session live): free transfers 4, made 0; selling-price
sum 100.2; bank 0.4; budget 100.6. Equals the proposal's `team_value` 100.6;
copied unchanged. The 15 elements are the GW16 `picks:`. Chips: wildcard, 3xc,
bboost and freehit all played (set 1 complete).

Free-transfer forecast check: f 4, transfers 2, chip null → min(5, 4 − 2 + 1)
= 3; the proposal's `free_transfers_banked` is 3. Passes. The GW16 final.md
forecast 4 for this deadline; my-team shows 4. No discrepancy.

## Squad — predicted points (calibration record)

`GW17 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW17` =
`p_start_gw[0]` from `data/analysis/gw17/players-{pos}.json` (model
818bf3ed), copied as written there. Price = selling price from my-team for
held players, and bootstrap now_cost for the two buys; sum 100.1 + bank 0.5 =
100.6.

| Slot | Pos | Player | Id | Club | Price | GW17 EP | EP6 | p_start GW17 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Trafford | 385 | LEE | 5.1 | 3.58 | 22.27 | 0.95 | XI |
| 2 | DEF | Silva | 566 | BOU | 5.2 | 4.716 | 29.74 | 0.95 | XI |
| 3 | DEF | De Cuyper | 115 | BHA | 5.6 | 4.647 | 26.8 | 0.95 | XI |
| 4 | DEF | Hill | 60 | BOU | 5.7 | 4.42 | 27.04 | 0.95 | XI |
| 5 | DEF | Gabriel | 4 | ARS | 8.1 | 4.303 | 27.54 | 0.95 | XI (C20) |
| 6 | MID | Wirtz | 366 | LIV | 8.1 | 4.786 | 29.25 | 0.95 | XI (in) |
| 7 | MID | Gibbs-White | 480 | NFO | 7.9 | 4.724 | 28.42 | 0.95 | XI |
| 8 | MID | Groß | 124 | BHA | 6.3 | 4.655 | 27.9 | 0.95 | XI |
| 9 | MID | Gomez | 127 | BHA | 5.0 | 4.397 | 26.34 | 0.95 | XI |
| 10 | FWD | Haaland | 411 | MCI | 15.7 | 6.288 | 36.47 | 0.94 | XI · Captain |
| 11 | FWD | Calvert-Lewin | 346 | LEE | 6.5 | 5.452 | 33.91 | 0.94 | XI (in) · Vice |
| 12 | GKP | Kinsky | 496 | TOT | 4.5 | 3.436 | 20.6 | 0.95 | Bench GK |
| 13 | MID | Barnes | 453 | NEW | 6.3 | 4.473 | 27.87 | 0.95 | Bench 1 |
| 14 | FWD | Barry | 249 | EVE | 5.6 | 4.134 | 24.05 | 0.94 | Bench 2 |
| 15 | DEF | Justin | 332 | LEE | 4.5 | 3.583 | 22.87 | 0.93 | Bench 3 |
| | | **Total** | | | **100.1** + bank 0.5 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: LEE 3 (Trafford, Calvert-Lewin, Justin);
BHA 3 (De Cuyper, Groß, Gomez); BOU 2; ARS, LIV, NFO, MCI, TOT, NEW, EVE 1
each. No club above 3.

## Starting XI — 4-4-2

Trafford; Silva, De Cuyper, Hill, Gabriel; Wirtz, Gibbs-White, Groß, Gomez;
Haaland, Calvert-Lewin. Predicted GW17 XI 58.256, Haaland's points doubled.

`objective`'s XI by EP is 3-5-2 at 58.426 with Barnes in and Gabriel out.
Barnes 4.473 and Gabriel 4.303 are within 0.25, so C20 starts the higher
DefCon share (Gabriel 0.140, Barnes 0.009). Cost this week: 0.170 EP.

Keepers: Trafford 3.580 v Kinsky 3.436, level DefCon shares, so EP order
stands and Trafford starts.

## Captain and vice

- **Captain Haaland**, GW17 EP 6.288, band-low drop 0.000.
- **Vice Calvert-Lewin**, 5.452, band-low drop 0.000.

`objective`'s band-low ranking replaces the plain one: Haaland 6.288,
Calvert-Lewin 5.452, Gibbs-White 4.724, Silva 4.716, Groß 4.655. Haaland leads
by 0.836, outside the 0.5 band.

## Bench order

12 Kinsky (GK) 3.436 · 13 Barnes 4.473 · 14 Barry 4.134 · 15 Justin 3.583. EP
order; no outfield pair is inside the C8 band and no slot is dead.

## Transfers

| Out | Sell | In | Buy | Hit |
|---|---:|---|---:|---:|
| Isak (379) | 9.1 | Calvert-Lewin (346) | 6.5 | 0 |
| E.Le Fée (542) | 5.6 | Wirtz (366) | 8.1 | 0 |

Sales 14.7, buys 14.6; bank 0.4 → 0.5. Free transfers: 4 held, 2 used, 3 at
the GW18 deadline. Hit 0.

Transfer rule, from `objective` (plan `--moves 379:346,542:366`, adj blend
+9.138 / prior +0.966, `verdict: PASS`; the plan is the greedy reference):

- `move Isak → Calvert-Lewin: +5.359 / -4.006, drop 0.000, adj +5.359 / -4.006 — bar 1.5 (ft_held 0.0, sold_own_form 0.0, sold_points_form 0.0, bought_form 0.0, bought_club_form 0.0, bought_points_form 0.0): passes free gate`
- `move E.Le Fée → Wirtz: +3.857 / +5.050, drop 0.078, adj +3.779 / +4.972 — bar 1.5 (ft_held 0.0): passes free gate; n/a: sold_own_form`
- `after plan, best single: Justin → Thiaw +0.033 / -1.178, drop -0.558, adj +0.591 / -0.620 — bar 1.5 (ft_held 0.0): fails (blend + prior −0.03 < 0)`

## Chips

`chip: null`. All four set-1 chips are played (wildcard GW8, 3xc GW9, bboost
GW12, freehit GW14). `objective` prints `opens GW20` for freehit (GW20 +4.910
/ +1.389) and bboost (GW20 +13.872 / +12.868). No chip can be played this
week.

Provisional chip plan: none (`chip_plan: []`).

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| M1 | MED | Isak → Calvert-Lewin gains only on the model's three-match weighting (+5.359 blend, −4.006 prior-only; the reviewer's unweighted what-if reads −1.407). Calvert-Lewin's rate carries the `xG EP>club` flag. | The move passes the free gate. It pays for Wirtz, and the two together are positive on every reading the reviewer took: +9.138, +2.372, +0.966. |
| M2 | MED | A three-move plan (Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison) also passes, at +9.264 / +4.177: 0.126 better on blend and 3.211 better on prior-only. | It costs one more free transfer, its third move clears its bar by 0.175 on a flagged, HIGH-tagged player, and it leaves £0.1m in the bank, which a price change could break. |
| M3 | MED | Four gameweeks in twelve days, and no start probability allows for it. The predicted totals for GW17–20 are too high by an unknown amount. | It affects both sides of every comparison. Cover: four bench players who start for their clubs, the late team-news pass, and a GW18 cycle with 3 free transfers. |
| L1 | LOW | C20 fields Gabriel for Barnes at a cost of 0.170 EP. | Rule applied as written; Barnes is first outfield substitute. |
| L5 | LOW | Prices may move overnight. | The plan stays affordable in the reviewer's worst case (bank £0.1m). Approve and apply before the price change. |

## Rationale summary

- Isak's £9.1m sale buys Calvert-Lewin and pays for Wirtz, who fills the dead
  E.Le Fée slot carried from GW16. Both moves pass bar 1.5; no further free
  move passes.
- The two-move plan is preferred to the three-move plan that also passes: the
  blend gap is 0.126 for one more free transfer.
- Three free transfers carried into GW18.
- Haaland captain by 0.836; Calvert-Lewin vice.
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
