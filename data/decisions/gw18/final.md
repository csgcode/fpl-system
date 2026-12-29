# GW18 Final (2026/27)

Deadline **2026-12-29T18:00:00Z**. Built from
data/decisions/gw18/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw18/review.md (verdict APPROVE, no HIGH finding; M1 and M2;
L1 to L5; no revision loop). The previous final is
data/decisions/gw17/final.md.

**No transfer, no hit, no chip. 4-4-2, Haaland (C), Calvert-Lewin (V).
Predicted GW18 XI 57.964 with Haaland's points doubled. Three free transfers
held, none used; 4 at the GW19 deadline.**

## Freshness gate

`fpl flags --gw 18` refreshed at 2026-12-29 14:49:16 UTC on the proposal's
`Gate ids:` line (the 15 squad ids; no transfer in), against baseline
`data/raw/gw18/.archive/bootstrap-20261229T142833_874014Z.json` (age 0.3h).
Exit 0. Delta: `data/raw/gw18/flags-delta-20261229T144916_798783Z.json`.

| Result | Detail |
|---|---|
| **PASS** | `gate: 0 of 15 ids changed`. All 15 status `a`, no news text. Justin, Wirtz, Gibbs-White, Haaland and Calvert-Lewin carry cleared 100% flags. Pool (informational): 3 changed (Lindelöf, Jensen, Emersonn), none held. |

## Entry state

`fpl my-team --gw 18` (session live): free transfers 3, made 0; selling-price
sum 100.2; bank 0.5; budget 100.7. Equals the proposal's `team_value` 100.7;
copied unchanged. The 15 elements are the GW17 `picks:`. Chips: wildcard, 3xc,
bboost and freehit all played (set 1 complete).

Free-transfer forecast check: f 3, transfers 0, chip null → min(5, 3 − 0 + 1)
= 4; the proposal's `free_transfers_banked` is 4. Passes. The GW17 final.md
forecast 3 for this deadline; my-team shows 3. No discrepancy.

## Squad — predicted points (calibration record)

`GW18 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW18` =
`p_start_gw[0]` from `data/analysis/gw18/players-{pos}.json` (model
818bf3ed), copied as written there. Price = selling price from my-team; sum
100.2 + bank 0.5 = 100.7.

| Slot | Pos | Player | Id | Club | Price | GW18 EP | EP6 | p_start GW18 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Trafford | 385 | LEE | 5.1 | 3.927 | 22.84 | 0.95 | XI |
| 2 | DEF | Silva | 566 | BOU | 5.2 | 4.756 | 28.65 | 0.95 | XI |
| 3 | DEF | Hill | 60 | BOU | 5.7 | 4.426 | 26.9 | 0.95 | XI |
| 4 | DEF | Gabriel | 4 | ARS | 8.2 | 4.368 | 26.37 | 0.95 | XI |
| 5 | DEF | Justin | 332 | LEE | 4.5 | 4.082 | 23.18 | 0.94 | XI (C20) |
| 6 | MID | Wirtz | 366 | LIV | 8.1 | 4.24 | 28.05 | 0.9 | XI |
| 7 | MID | Gibbs-White | 480 | NFO | 7.8 | 4.98 | 30.19 | 0.95 | XI |
| 8 | MID | Groß | 124 | BHA | 6.3 | 4.348 | 28.71 | 0.95 | XI |
| 9 | MID | Barnes | 453 | NEW | 6.4 | 4.732 | 27.99 | 0.95 | XI |
| 10 | FWD | Haaland | 411 | MCI | 15.7 | 6.394 | 35.81 | 0.94 | XI · Captain |
| 11 | FWD | Calvert-Lewin | 346 | LEE | 6.5 | 5.317 | 31.41 | 0.94 | XI · Vice |
| 12 | GKP | Kinsky | 496 | TOT | 4.5 | 3.441 | 21.15 | 0.95 | Bench GK |
| 13 | DEF | De Cuyper | 115 | BHA | 5.6 | 4.208 | 26.76 | 0.95 | Bench 1 |
| 14 | MID | Gomez | 127 | BHA | 5.0 | 3.749 | 24.42 | 0.95 | Bench 2 (C8) |
| 15 | FWD | Barry | 249 | EVE | 5.6 | 3.908 | 24.2 | 0.94 | Bench 3 |
| | | **Total** | | | **100.2** + bank 0.5 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: LEE 3 (Trafford, Justin, Calvert-Lewin);
BHA 3 (Groß, De Cuyper, Gomez); BOU 2; ARS, LIV, NFO, NEW, MCI, TOT, EVE 1
each. No club above 3.

## Starting XI — 4-4-2

Trafford; Silva, Hill, Gabriel, Justin; Wirtz, Gibbs-White, Groß, Barnes;
Haaland, Calvert-Lewin. Predicted GW18 XI 57.964, Haaland's points doubled.

`objective`'s XI by EP is 58.090 with De Cuyper in and Justin out. De Cuyper
4.208 and Justin 4.082 are within 0.25, so C20 starts the higher DefCon share
(Justin 0.129, De Cuyper 0.012). Cost this week: 0.126 EP.

Keepers: Trafford 3.927 v Kinsky 3.441, outside the C8 band; Trafford starts.

## Captain and vice

- **Captain Haaland**, GW18 EP 6.394, 1.077 clear of the next: outside the 0.5
  band.
- **Vice Calvert-Lewin**, 5.317, ahead of Gibbs-White 4.980. Inside 0.5, both
  with p_start of 0.85 or more, so the higher EP is vice.

## Bench order

12 Kinsky (GK) 3.441 · 13 De Cuyper 4.208 · 14 Gomez 3.749 · 15 Barry 3.908.
Barry and Gomez are within 0.25, so C8 puts the higher DefCon share first
(Gomez 0.094, Barry 0.005). No slot is dead.

## Transfers

None. Hit 0. Bank stays 0.5. Free transfers: 3 held, 0 used, 4 at the GW19
deadline.

`objective --moves none`: `verdict: PASS`; `reference (greedy): bank — no move
passes its gate`. The recommended plan (Gabriel → Van Hecke, Barry → Isak, adj
+7.361 / +4.045) has `verdict: FAIL`, because Gabriel → Van Hecke fails the
free gate on its own (adj −0.435 / −3.142), and `plan door: CLOSED`.

## Chips

`chip: null`. All four set-1 chips are played (wildcard GW8, 3xc GW9, bboost
GW12, freehit GW14); set 2 opens at GW20. No chip can be played this week.

Provisional chip plan: 3xc GW34 and bboost GW36, the fallback weeks in
`objective`'s `chip-window` lines. Freehit and wildcard of set 2 are not
earmarked.

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| M1 | MED | C20 starts Justin for De Cuyper at a cost of 0.126 EP. De Cuyper is owned by 56.4% of managers, the second highest in the game, and Justin by 3.2%: if De Cuyper scores well from the bench, most rivals gain and we do not. Justin's match (Leeds at Hull) has a banded P(CS) of 0.38; at the low end he reads 3.518, 0.690 below De Cuyper. Three Leeds players start, and Trafford and Justin depend on the same clean sheet. | A recorded choice: C20 is an active correction applied as written, and the band-low test does not cover a held player's starting place. De Cuyper's EP carries an `xA EP>club` flag, so it is more likely high than low. He is first outfield substitute. The rule gap is in docs/backlog.md. |
| M2 | MED | The recommended plan (Gabriel → Van Hecke, Barry → Isak, adj +7.361 / +4.045) is not made; about 0.7 EP given up in GW18 if Isak's level holds. | Verdict FAIL and door CLOSED, so the rule does not allow it. With 10% off the bought EP its net is +0.494. It is priced again at GW19 with 4 free transfers. |
| L1 | LOW | Wirtz starts at p_start 0.90 after an unexplained benching in GW17. | Above the 0.85 line; first player for the late team-news pass to check. |
| L3 | LOW | Barry, Gibbs-White and Wirtz are being sold heavily; up to £0.2m of selling price at risk. | Price is not a reason to sell. |
| L4 | LOW | Three days to the GW19 deadline; no start chance allows for it. | It affects every comparison equally. All three outfield substitutes start for their clubs, and 4 free transfers are held for GW19. |

## Rationale summary

- No single move passes its gate, and every multi-move plan tried fails the
  verdict on the sale that pays for the buy. Banking is the only plan the
  transfer rule allows.
- Four free transfers carried into GW19, where the Isak plan is priced again.
- C20 starts Justin for De Cuyper; C8 puts Gomez ahead of Barry.
- Haaland captain by 1.077; Calvert-Lewin vice.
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
