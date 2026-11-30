# GW13 Final (2026/27)

Deadline **2026-12-01T18:30:00Z**. Built from
data/decisions/gw13/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw13/review.md (verdict APPROVE, no HIGH finding; MED F1, F2,
F3; LOW F4–F8; no required changes). The previous final is
data/decisions/gw12/final.md.

**One free transfer: Mbeumo → Gibbs-White, hit 0. 4 free transfers at the
GW14 deadline. Chip: none (`chip: null`). 3-4-3, Haaland (C), Isak (V).
Predicted GW13 XI 55.474 with the captain doubled.**

## Freshness gate

`fpl flags --gw 13` refreshed at 2026-11-30 19:51:55 UTC on the proposal's
`Gate ids:` line (the 15 post-transfer squad ids, including transfer-in
Gibbs-White 480), against baseline
`data/raw/gw13/.archive/bootstrap-20261130T193519_942947Z.json` (age 0.3h).
Exit 0. Delta: `data/raw/gw13/flags-delta-20261130T195155_209941Z.json`.

| Result | Detail |
|---|---|
| **PASS** | 0 of 15 gate ids changed. 14 status `a` (Van Hecke, Gibbs-White, Haaland, Isak carry cleared 100% flags); E.Le Fée `i`, 0%, "Knee injury - Expected back 13 Dec" (unchanged against the baseline). Pool (informational): 0 changed. |

## Entry state

`fpl my-team --gw 13` (session live): free transfers 4, made 0; selling-price
sum 99.4; bank 0.5; budget 99.9. Equals the proposal's `team_value` 99.9;
copied unchanged. Free-transfer forecast check: f 4, transfers 1, no chip →
min(5, 4 − 1 + 1) = 4, equal to the proposal's `free_transfers_banked`.
The GW12 final.md forecast 4 for this deadline; my-team shows 4. Chips:
freehit available; wildcard, 3xc and bboost played.

## Squad — predicted points (calibration record)

`GW13 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW13` =
`p_start_gw[0]` from `data/analysis/gw13/players-{pos}.json` (model
64ad9c9c), copied as written there. Price = selling price from the sell file
data/executor/gw13/sell-prices.json (Gibbs-White: purchase price 7.8); sum
99.5 + bank 0.4 = 99.9.

| Slot | Pos | Player | Id | Club | Price | GW13 EP | EP6 | p_start GW13 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Kinsky | 496 | TOT | 4.5 | 3.557 | 19.73 | 0.95 | XI |
| 2 | DEF | Van Hecke | 112 | TOT | 5.1 | 4.746 | 25.49 | 0.95 | XI |
| 3 | DEF | Gabriel | 4 | ARS | 8.0 | 4.458 | 28.52 | 0.95 | XI |
| 4 | DEF | Hill | 60 | BOU | 5.6 | 4.156 | 26.39 | 0.95 | XI |
| 5 | MID | Tavernier | 68 | BOU | 6.4 | 4.867 | 29.27 | 0.95 | XI |
| 6 | MID | Gibbs-White | 480 | NFO | 7.8 | 4.86 | 28.86 | 0.95 | XI (bought) |
| 7 | MID | Barnes | 453 | NEW | 6.0 | 4.479 | 24.82 | 0.95 | XI |
| 8 | MID | Gomez | 127 | BHA | 5.0 | 3.693 | 23.62 | 0.95 | XI |
| 9 | FWD | Haaland | 411 | MCI | 15.6 | 5.513 | 35.55 | 0.94 | XI · Captain |
| 10 | FWD | Isak | 379 | LIV | 9.2 | 5.206 | 29.91 | 0.93 | XI · Vice |
| 11 | FWD | Barry | 249 | EVE | 5.6 | 4.426 | 26.55 | 0.94 | XI |
| 12 | GKP | Trafford | 385 | LEE | 5.0 | 3.464 | 22.55 | 0.95 | Bench GK |
| 13 | DEF | Justin | 332 | LEE | 4.5 | 3.342 | 24.7 | 0.95 | Bench 1 |
| 14 | DEF | De Cuyper | 115 | BHA | 5.5 | 3.413 | 24.54 | 0.95 | Bench 2 |
| 15 | MID | E.Le Fée | 542 | SUN | 5.7 | 0.0 | 15.39 | 0.0 | Bench 3 (dead GW13–14) |
| | | **Total** | | | **99.5** + bank 0.4 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: BHA 2, BOU 2, LEE 2, TOT 2; ARS, NFO,
NEW, MCI, LIV, EVE, SUN 1 each. No club at 3.

## Starting XI — 3-4-3

Kinsky; Van Hecke, Gabriel, Hill; Tavernier, Gibbs-White, Barnes, Gomez;
Haaland, Isak, Barry. XI EP 55.474 with the captain doubled (`objective`).
C20 boundary: Kinsky 3.557 over Trafford 3.464, neither with a DefCon share,
so EP order stands. No outfield pair within 0.25 (Gomez 3.693 v De Cuyper
3.413).

## Captain and vice

- **Captain Haaland** (MCI, LEE H), GW13 EP 5.513 — the highest single-GW EP
  in the XI.
- **Vice Isak** (LIV, SUN H), 5.206 — second. The pair is within 0.5 and both
  at p_start ≥ 0.85; the S8 measures split (ret5 2/5 v 3/5, P(≥4) 0.478 v
  0.470), so EP decides.

## Bench order

12 Trafford (GK) · 13 Justin 3.342 · 14 De Cuyper 3.413 · 15 E.Le Fée 0.0.
Justin before De Cuyper inside C8's 0.25 band on DefCon share of EP6 (3.84
of 24.70 v 0.40 of 24.54). E.Le Fée last: injured, p_start 0 for GW13–14.

## Transfers

| Out | In | Sell / buy | Blend / prior-only | Bar | Hit |
|---|---|---|---|---|---|
| Mbeumo (427, MUN) | Gibbs-White (480, NFO) | 7.7 / 7.8 | +2.048 / +0.568 | 1.5 — passes free gate | 0 |

Free transfers: 4 held, 1 used, 3 kept; with 1 accrued, 4 at the GW14
deadline. Bank 0.5 → 0.4. After the move the best remaining single (De
Cuyper → Silva +0.992 / −0.489) fails bar 1.5. Band-low check on
Gibbs-White's GW13 at HUL (A): +1.906 / +0.426 after the 0.143 drop, still
passes.

## Chips

`chip: null` — no chip played. Set 1 left: Free Hit (bootstrap window
GW2–19). `objective --chip freehit` on its GW13 squad: +2.317 / +1.956 over
the greedy plan against the 6.0 chip gate — fails; verdict `not expiring`
(window ends after GW18 of the horizon). Per-week readings: GW13 +3.065,
GW14 +3.458, GW15 +2.003, GW16 +1.949, GW17 +1.632, GW18 +1.710.

Provisional chip plan (forecast, mirrored in `chip_plan:`): freehit GW14
(best scored week). The GW14 cycle is the first to score GW19, when the chip
reads as expiring and `objective`'s verdict names play or hold.

Used in set 1: wildcard GW8, 3xc GW9, bboost GW12.

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| F1 | MED | The sale passes its bar only on the analyst's guessed Mbeumo p_start (0.80 GW13, 0.88 GW14–18). At 0.92 for GW14–18 the move fails (+1.204 / −0.248). If Mbeumo starts GW13 and plays 90', the sale was worth about +0.6 EP6 and a free transfer went on a near-level swap. | The discount rests on real evidence (21' exit round 11, 45' sub round 12, both unflagged; C21). Waiting costs about 0.75 EP in GW13 plus price-fall risk; four free transfers are held. MUN xG difference −1.02 a match GW10–12, MUN fixtures turn hard from GW16, and S14 asks for the sale. |
| F2 | MED | Mbeumo (427) is outside the freshness-gate ids, so the sale rests on the 30 November snapshot. | FPL news can only add a flag to him, which strengthens the sale; no field reports "fit and starting", so gating 427 would not catch the F1 case. |
| F3 | MED | One dead bench slot (E.Le Fée, p_start 0) for GW13 and GW14; one XI absence is covered, a second is not. | No fix passes the rule: E.Le Fée → Groß +0.868 / +0.286 is below bar 1.5; E.Le Fée → Gibbs-White needs £1.6m and every paying sale fails on its own marginal. Revisit at GW14 with the Free Hit decision. |

LOW (no change): F4 linked pair Mbeumo → B.Fernandes + Gabriel → Elvedi
correctly rejected; F5 Haaland captain on the highest undiscounted EP; F6
Gibbs-White is not a recency buy (model rates not lifted by round 12); F7
keeper and bench order follow C20 and C8 on small margins; F8 template
players not held by EP choice — make the transfer before the next overnight
price change once approved (a £0.1m Gibbs-White rise still fits, bank 0.3).

## Rationale summary

- One free move: Mbeumo → Gibbs-White is the only single that passes the
  transfer rule (+2.048 / +0.568 against bar 1.5); banking all four fails
  the verdict because this move passes.
- The other three free transfers are kept: no further move passes its bar.
- Premiums Haaland and Isak kept; a third premium (B.Fernandes) needs a
  second sale that fails on its own marginal.
- Free Hit not played: +2.317 / +1.956 over the greedy plan, below the 6.0
  chip gate; earmarked GW14, provisional.
- Captain Haaland on the highest single-GW EP; S8 measures split.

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
