# GW15 Final (2026/27)

Deadline **2026-12-12T13:30:00Z**. Built from
data/decisions/gw15/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw15/review.md (verdict APPROVE, no HIGH finding; MED-1 to
MED-3; LOW-1 to LOW-3; no revision loop). The previous final is
data/decisions/gw14/final.md (a free hit week); the owned squad comes from
data/decisions/gw13/final.md.

**No transfer, no chip. 4-3-3, Haaland (C), Barnes (V). Predicted GW15 XI
55.976 with Haaland's points doubled. Four free transfers held; 5 at the GW16
deadline (the cap).**

## Freshness gate

`fpl flags --gw 15` refreshed at 2026-12-11 14:47:01 UTC on the proposal's
`Gate ids:` line (the 15 owned squad ids; no transfer in), against baseline
`data/raw/gw15/.archive/bootstrap-20261211T135259_301492Z.json` (age 0.9h).
Exit 0. Delta: `data/raw/gw15/flags-delta-20261211T144701_337735Z.json`.

| Result | Detail |
|---|---|
| **PASS** | 0 of 15 gate ids changed. 14 of 15 status `a`; E.Le Fée `i`, chance 0%, "Knee injury - Expected back 13 Dec" (unchanged, already priced at p_start 0.4). Van Hecke, Gibbs-White, Haaland and Isak carry cleared 100% flags. Pool (informational): 7 changed (Lacroix, Furlong, Martinez, Saka, Zubimendi, Diarra, Brobbey), none in the squad. |

## Entry state

`fpl my-team --gw 15` (session live): free transfers 4, made 0;
selling-price sum 100.1; bank 0.4; budget 100.5. Equals the proposal's
`team_value` 100.5; copied unchanged. The 15 elements are the GW13 `picks:`
(the owned squad after the GW14 free hit). Chips: wildcard, 3xc, bboost and
freehit all played (set 1 complete).

Free-transfer forecast check: f 4, transfers 0, chip null → min(5, 4 − 0 + 1)
= 5; the proposal's `free_transfers_banked` is 5. Passes.

Free-transfer evidence: the GW14 final.md forecast 1 for this deadline
(CLAUDE.md § Chips, after a free hit); my-team shows 4. GW14 played
`freehit` holding 4 (GW13 final.md `free_transfers_banked: 4`, none consumed by
the chip). So the free hit kept the banked count, with no accrual for the chip
week. Logged as a DATA row in docs/backlog.md (GW15, A7).

## Squad — predicted points (calibration record)

`GW15 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW15` =
`p_start_gw[0]` from `data/analysis/gw15/players-{pos}.json` (model
818bf3ed), copied as written there. Price = selling price from the sell file
data/executor/gw15/sell-prices.json (equal to my-team's `sell` column); sum
100.1 + bank 0.4 = 100.5.

| Slot | Pos | Player | Id | Club | Price | GW15 EP | EP6 | p_start GW15 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Kinsky | 496 | TOT | 4.5 | 3.578 | 19.65 | 0.95 | XI |
| 2 | DEF | Gabriel | 4 | ARS | 8.1 | 4.798 | 30.37 | 0.95 | XI |
| 3 | DEF | De Cuyper | 115 | BHA | 5.6 | 4.766 | 27.46 | 0.95 | XI |
| 4 | DEF | Van Hecke | 112 | TOT | 5.1 | 4.07 | 21.66 | 0.88 | XI |
| 5 | DEF | Hill | 60 | BOU | 5.6 | 3.645 | 25.14 | 0.95 | XI (C20) |
| 6 | MID | Barnes | 453 | NEW | 6.2 | 5.297 | 29.37 | 0.95 | XI · Vice |
| 7 | MID | Gibbs-White | 480 | NFO | 7.9 | 4.891 | 31.46 | 0.95 | XI |
| 8 | MID | Gomez | 127 | BHA | 5.0 | 4.23 | 24.77 | 0.95 | XI |
| 9 | FWD | Haaland | 411 | MCI | 15.6 | 5.902 | 33.43 | 0.94 | XI · Captain |
| 10 | FWD | Isak | 379 | LIV | 9.2 | 4.573 | 28.96 | 0.94 | XI |
| 11 | FWD | Barry | 249 | EVE | 5.6 | 4.324 | 26.63 | 0.94 | XI |
| 12 | GKP | Trafford | 385 | LEE | 5.1 | 3.31 | 21.44 | 0.95 | Bench GK |
| 13 | MID | Tavernier | 68 | BOU | 6.5 | 3.71 | 25.95 | 0.88 | Bench 1 |
| 14 | DEF | Justin | 332 | LEE | 4.5 | 3.408 | 23.47 | 0.92 | Bench 2 |
| 15 | MID | E.Le Fée | 542 | SUN | 5.6 | 1.78 | 21.55 | 0.4 | Bench 3 (dead GW15) |
| | | **Total** | | | **100.1** + bank 0.4 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: TOT, BHA, BOU, LEE 2 each; ARS, NEW,
NFO, MCI, LIV, EVE, SUN 1 each. No club above 3.

## Starting XI — 4-3-3

Kinsky; Gabriel, De Cuyper, Van Hecke, Hill; Barnes, Gibbs-White, Gomez;
Haaland, Isak, Barry. `objective` prints a 3-4-3 XI of 56.041 with Tavernier
in; C20 puts Hill in instead (boundary pair Tavernier 3.710, DefCon share
0.047, against Hill 3.645, 0.290, gap 0.065 inside 0.25, so the higher DefCon
share starts). Predicted GW15 XI 56.041 − 3.710 + 3.645 = 55.976.

Keepers are outside the band (Kinsky 3.578 v Trafford 3.310, gap 0.268):
Kinsky starts.

## Captain and vice

- **Captain Haaland** (MCI v CHE), GW15 EP 5.902.
- **Vice Barnes** (NEW, IPS away), 5.297.

Haaland leads by 0.605, outside the 0.5 band. Band-low ranking gives the same
order: Haaland is not banded; Barnes drops 0.143 (IPS away) to 5.154 and stays
ahead of Gibbs-White 4.891.

## Bench order

12 Trafford (GK) · 13 Tavernier 3.71 · 14 Justin 3.408 · 15 E.Le Fée 1.78.
Tavernier and Justin are 0.302 apart, outside the C8 band, so EP order stands.
E.Le Fée (p_start 0.4, back 13 Dec) is a dead slot this week (MED-2).

## Transfers

None. Hit 0. Free transfers: 4 held, 0 used, 5 at the GW16 deadline (the
cap), so a GW16 with no move forfeits that week's accrual (LOW-1).

`objective`'s gate passes two free moves, Kinsky → Tzolakis (+1.627 / +0.024)
and Van Hecke → Silva (+1.567 / −0.729). Both fail the C4/C12 band-low test:
Tzolakis −1.679 / −3.282 after a 3.306 drop over six banded HUL weeks; Silva
+0.997 / −1.299 after a 0.570 drop (GW16 COV home), below bar 1.5. So
`objective --moves none` exits 1 with `further free move passes: Kinsky →
Tzolakis`; that verdict does not apply the band-low test (backlog row GW15,
A4, TOOL). The red-team reproduced both tests.

## Chips

`chip: null`. All four set-1 chips are played (wildcard GW8, 3xc GW9, bboost
GW12, freehit GW14); the bootstrap `chips` array opens set 2 at GW20, and
`objective` prints `opens GW20` for freehit (GW20 +3.424 / +2.250) and bboost
(GW20 +14.507 / +14.566). No chip can be played this week.

Provisional chip plan: none (`chip_plan: []`). Only one set-2 week is scored
so far, so no earmark is set on one reading.

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| MED-1 | MED | Van Hecke → Silva is declined on the incoming-only band-low rule. Netting Van Hecke's own banded week (GW15 HUL away, drop 0.528) gives +1.525 / −0.771, which would pass bar 1.5. | The proposal follows the spec as written. The margin is 0.025 EP6 either way and the prior-only gain is negative, so the cost of holding is small. The rule choice is logged to the backlog (GW15, A5, WORKFLOW). |
| MED-2 | MED | Slot 15 is dead in GW15 (E.Le Fée, `i`, 0%, back 13 Dec) while four free transfers sit idle. His GW15 EP 1.78 at p_start 0.4 is likely overstated, which changes nothing here. | The one sale that passes its bar, E.Le Fée → Groß (+2.656 / +0.081), is £0.4m short, and every sale that would pay for it fails its own marginal. Live outfield cover is Tavernier (0.88) and Justin (0.92). Re-test Groß first at GW16. |
| MED-3 | MED | Template exposure: Groß (47.8%), Raya, Rogers, Calafiori, Wirtz, N.Jackson and Evanilson are not held. | Only the Groß gap costs expected points (MED-2); the rest sit below the owned players on EP. |
| LOW-1 | LOW | Free transfers reach the cap of 5 at GW16; a GW16 with no move forfeits that week's accrual. | Not a reason to move this week; each GW16 move still has to pass its bar. |
| LOW-2 | LOW | Van Hecke (0.88) plays the last match of the round (HUL away, Monday), so an auto-sub for him depends on Tavernier or Justin having played. | No starter is below 0.85; bench order follows EP outside the C8 band. |
| LOW-3 | LOW | Price falls on held players (Isak −£0.1m; Tavernier and E.Le Fée net sellers). | Monitoring only, never a reason to sell; no buy is made. |

## Rationale summary

- No transfer: the only two moves `objective` passes both fail the C4/C12
  band-low test; no other single passes its bar, and the one affordable-only-
  with-a-pair upgrade (E.Le Fée → Groß) has no paying sale that passes.
- Four free transfers carried; 5 at the GW16 deadline, with Groß the first
  move to re-test.
- Haaland captain on a 0.605 lead; Barnes vice.
- Hill starts over Tavernier on C20 (DefCon share inside the 0.25 band).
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
