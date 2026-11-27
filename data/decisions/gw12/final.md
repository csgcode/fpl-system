# GW12 Final (2026/27)

Deadline **2026-11-27T18:30:00Z**. Built from
data/decisions/gw12/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw12/review.md (verdict APPROVE, no HIGH finding; MED F1, F2,
F4, F7; LOW F3, F5, F6, F8, F9). The previous final is
data/decisions/gw11/final.md.

**No transfers, hit 0. 4 free transfers at the GW13 deadline. Chip: Bench
Boost (`bboost`). 5-3-2, Isak (C), Haaland (V). Predicted GW12 70.927 for all
15 with the captain doubled (XI 55.195, bench 15.732).**

## Freshness gate

`fpl flags --gw 12` refreshed at 2026-11-27 13:33:24 UTC on the proposal's
`Gate ids:` line (the 15 squad ids; no transfer-in), against baseline
`data/raw/gw12/.archive/bootstrap-20261127T131435_519967Z.json` (age 0.3h).
Exit 0. Delta: `data/raw/gw12/flags-delta-20261127T133324_592513Z.json`.

| Result | Detail |
|---|---|
| **PASS** | 0 of 15 gate ids changed. All 15 status `a`; Van Hecke, Haaland and Isak carry cleared 100% flags. Pool (informational): 0 changed. |

## Entry state

`fpl my-team --gw 12` (session live): free transfers 3, made 0; bank 0.5;
budget 99.9. Equals the proposal's `team_value` 99.9; copied unchanged.
Chips: bboost and freehit available; wildcard played GW8, 3xc played GW9.

## Squad — predicted points (calibration record)

`GW12 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW12` =
`p_start_gw[0]` from `data/analysis/gw12/players-{pos}.json` (model
64ad9c9c), copied as written there. Price = the proposal's reconstructed
selling price; sum 99.4 + bank 0.5 = 99.9. Under Bench Boost all 15 score.

| Slot | Pos | Player | Id | Club | Price | GW12 EP | EP6 | p_start GW12 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Trafford | 385 | LEE | 5.0 | 4.106 | 22.79 | 0.95 | XI |
| 2 | DEF | Justin | 332 | LEE | 4.5 | 4.82 | 24.85 | 0.95 | XI |
| 3 | DEF | De Cuyper | 115 | BHA | 5.5 | 4.718 | 25.05 | 0.95 | XI |
| 4 | DEF | Gabriel | 4 | ARS | 8.0 | 4.419 | 28.4 | 0.95 | XI |
| 5 | DEF | Hill | 60 | BOU | 5.6 | 4.357 | 26.73 | 0.95 | XI |
| 6 | DEF | Van Hecke | 112 | TOT | 5.0 | 4.239 | 25.69 | 0.95 | XI |
| 7 | MID | Mbeumo | 427 | MUN | 7.8 | 4.703 | 27.31 | 0.93 | XI |
| 8 | MID | Tavernier | 68 | BOU | 6.4 | 4.611 | 28.51 | 0.95 | XI |
| 9 | MID | E.Le Fée | 542 | SUN | 5.7 | 4.528 | 27.79 | 0.95 | XI |
| 10 | FWD | Isak | 379 | LIV | 9.2 | 4.925 | 29.91 | 0.93 | XI · Captain |
| 11 | FWD | Haaland | 411 | MCI | 15.6 | 4.844 | 35.11 | 0.94 | XI · Vice |
| 12 | GKP | Kinsky | 496 | TOT | 4.5 | 3.29 | 19.89 | 0.95 | Bench GK |
| 13 | MID | Gomez | 127 | BHA | 5.0 | 4.304 | 24.16 | 0.95 | Bench 1 |
| 14 | FWD | Barry | 249 | EVE | 5.6 | 4.432 | 27.09 | 0.94 | Bench 2 |
| 15 | MID | Barnes | 453 | NEW | 6.0 | 3.706 | 23.68 | 0.95 | Bench 3 |
| | | **Total** | | | **99.4** + bank 0.5 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: BHA 2, BOU 2, LEE 2, TOT 2; ARS, MUN,
MCI, LIV, SUN, NEW, EVE 1 each. No club at 3.

## Starting XI — 5-3-2

Trafford; Justin, De Cuyper, Gabriel, Hill, Van Hecke; Mbeumo, Tavernier,
E.Le Fée; Isak, Haaland. XI EP 55.195 with the captain doubled.
C20 boundary: Van Hecke 4.239 (DefCon share 0.164) starts over Barry 4.432
(0.006), cost 0.193 against `objective`'s 4-3-3 (55.388); E.Le Fée keeps his
place over Gomez on EP. Under Bench Boost all 15 score, so the split changes
no points this week.

## Captain and vice

- **Captain Isak** (LIV), GW12 EP 4.925 — the highest single-GW EP in the XI;
  0.081 clear of Haaland. S8 measures agree (ret5 4/5 v 2/5, P(≥4) 0.432 v
  0.391).
- **Vice Haaland** (MCI), 4.844 — second-highest. Justin (4.820) passed over
  because his figure rests on the banded LEE v COV row (±0.57).

## Bench order

12 Kinsky (GK) · 13 Gomez 4.304 · 14 Barry 4.432 · 15 Barnes 3.706.
Gomez before Barry inside C8's 0.25 band on DefCon share (0.105 v 0.006).
All four at p_start 0.94–0.95. Under Bench Boost there are no auto-subs.

## Transfers

None; hit 0. 3 free transfers unused; 4 at the GW13 deadline. No single move
passes the transfer rule (`--moves none`: `verdict: PASS`); every positive
blend single flips sign on prior-only (best Barnes → Groß +1.012 / −2.021).

## Chips

`chip: bboost` — Bench Boost played this gameweek. Bootstrap `chips`: bboost
set 1 GW1–19, unused, so legal for GW12. Bench Boost gain by week from
`ep_gw`: GW12 15.539, GW13 13.745, GW14 14.478, GW15 14.859, GW16 14.250,
GW17 14.818; GW18–19 outside the horizon. `bboost` rides the set-lineup POST
and can be cancelled on the website until the deadline.

Free Hit not played: GW12 reading +1.178 / +0.544 over the greedy plan
against the 6.0 chip gate — fails. Wildcard played GW8, 3xc GW9.

Provisional chip plan (forecast, mirrored in `chip_plan:`): freehit GW14
(best indicative window +2.405; to be re-graded with `objective --chip
freehit` that week).

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| F1 | MED | Bench Boost week chosen on a 0.7–1.8 EP edge over the other scored weeks, inside model noise; no `objective` reading and no spec gate; GW18–19 not scored. | No double gameweek before GW19; GW12 is the first round of the congested run, so rotation risk is lowest now; all four bench players 11/11 starts and unflagged; a held chip can only lose value to a bench injury. |
| F2 | MED | Trafford's and Justin's GW12 EP each carry ±0.57 from the banded LEE v COV clean-sheet row (P(CS) 0.43 ± 15pp). | Complies with C12 as the retro wrote it (clean-sheet term 1.634 below appearance 1.90); both held since GW8, neither captain nor vice; no LEE player in the Bench Boost figure. |
| F4 | MED | Free Hit likely to expire unused at GW19: no scored week comes near the 6.0 chip gate (+1.1 to +2.4, indicative), so the GW14 earmark may never be played. | Rule question for the user, needed by the GW13 cycle (backlog row appended by the optimizer). The earmark is a forecast only. |
| F7 | MED | Template exposure: Rogers 54.5%, Groß 49.8%, Calafiori 47.6%, Raya 43.2%, N.Jackson 37.1%, Cherki 30.1% not held. | Deliberate: no route to any of them passes the transfer rule (Barnes → Groß fails prior-only for the second week). |

LOW (no change): F3 Isak captain over Haaland (75.6% owned) on a 0.081 edge —
a differential; F5 C20 applied unevenly inside the band (Van Hecke over
Barry, E.Le Fée over Gomez), no points depend on it under Bench Boost; F6
Mbeumo's unexplained 21-minute exit in round 11 (freshness gate shows no
flag); F8 free transfers reach the cap of 5 at GW14 — spend them on the
GW15 fixture swings; F9 per-player selling prices reconstructed (sum matches
the live 99.4).

## Rationale summary

- Bank the free transfer: no single or multi-move plan passes the transfer
  rule; no hit is in range (a paid move needs +6.0 gross).
- Premiums kept: Haaland → N.Jackson −14.068 / −13.474; Isak →
  Calvert-Lewin −3.592 / −2.727, and still fails when it funds Barnes →
  Gibbs-White.
- Bench Boost now: GW12 is the best of the six scored weeks (15.539), with
  a full-strength, unflagged bench at the start of a congested run (S11).
- Captain Isak on the highest single-GW EP, agreed by the S8 measures.
- Analyst escalations (share-check flags on Osula, Kostoulas, Marmoush,
  McAtee; B.Fernandes illness; Raya, Tarkowski, Costinha) touch no owned
  player.

## Suggestions

Read data/suggestions.md through S11

| S# | GW | Status | Reason |
|---|---|---|---|
| S1 | 6 | followed | both halves now complete: Ndiaye → Groß and Anderson → Schade inside the +14.449 blend / +5.210 prior-only triple; Ndiaye's marginal +2.503 / +0.665 and Anderson's +2.488 / +0.757 each clear the 2.0 gate on their own, so the steer broke no tie and the optimizer reached it unaided; EP6 delta of the row itself 0.00. The GW5 ledger's "Ndiaye half completed" was false in fact (never POSTed) and is superseded here |
| S2 | 4 | rejected | unreachable: unconstrained model ceiling 62.8 EP per GW (376.98 over GW4–9 incl. captain, no budget or club cap); this plan 55.2 GW4, 56.4 per GW mean; a reachable restatement (share of ceiling, or rank-relative) can be re-appended under a new S# |
| S3 | 6 | followed | Ndiaye → Groß made; marginal +2.503 blend / +0.665 prior against the plan without this sale (Scott + Anderson → E.Le Fée + Schade, +11.946 / +4.545), so the below-threshold clause was not needed |
| S4 | 6 | followed | Anderson → Schade made; marginal +2.488 blend / +0.757 prior against the plan without this sale (Scott + Ndiaye → E.Le Fée + Groß, +11.961 / +4.453); clears the gate on both readings, below-threshold clause not needed |
| S5 | 6 | followed | Scott → E.Le Fée made; EP6 0.00 for GW6–11 (status i, 0%); marginal +2.503 / +0.675 against the plan without this sale (Ndiaye + Anderson → E.Le Fée + Schade, +11.946 / +4.535) |
| S6 | 8 | followed | wildcard played at GW8, the timing the row left open (GW6 or GW8): the package +8.304 blend / +8.078 prior-only clears the chip gate against bank (+0.000); EP per GW over GW8–13 rises from 54.68 to 56.06 (336.354 / 6, captain included); the user's earlier hold today was withdrawn by the delegation quoted in this proposal; not taken: 60 per GW stays unreachable — the best package found on the post-Saka files is 56.06 |
| S7 | 12 | withdrawn | retracted by S9 |
| S8 | 7 | standing | honoured: no transfer is made, so no buy is at stake; it settles the captain tie, Isak 4.925 v Haaland 4.844 inside 0.5 single-GW EP with both at p_start 0.93 or above, toward Isak (ret5 4/5 v 2/5, GW12 P(≥4) 0.432 v 0.391), the same way as the EP; objective prints `tie-break move: none within 0.5`; EP6 delta of the row 0.00 |
| S9 | 12 | followed | withdraws S7 |
| S10 | 12 | standing | accepted as a money tie-break; nothing for it to decide this week: no move passes the transfer rule (best single Barnes → Groß +1.012 / −2.021 fails) and no owned player is net-sold at 10% of owners or more (largest Mbeumo −5.4%, Barry −3.7%, Haaland −3.0%); EP6 delta of the row 0.00 |
| S11 | 12 | followed | per-gameweek table in the Chips section: Bench Boost gain 15.539 in GW12 against 13.745 to 14.859 in GW13–17, so it is played now (chip bboost); Free Hit gain +1.090 to +2.405, best GW14, so chip_plan moves from GW16 to GW14 and it is not played (GW12 objective reading +1.178 / +0.544 against the 6.0 chip gate); not taken: GW18 and GW19 are outside the six-week EP horizon and are not scored, though fixtures show no blank or double there |

Malformed: none

## STATE

```yaml
# free_transfers_banked = FTs available at the GW13 deadline: 3 live at GW12 (my-team, relayed) − 0 used + 1 accrued (objective: FT next 4).
# team_value 99.9 = selling-price sum 99.4 + bank 0.5 = the live my-team budget relayed on 2026-11-27 (99.6 a week earlier; prices rose).
gw: 12
team_id: 8455344
team_value: 99.9
bank: 0.5
free_transfers_banked: 4
chip: bboost
chips_used:
  - {chip: wildcard, gw: 8}
  - {chip: 3xc, gw: 9}
transfers_made: []
chip_plan:
  - {chip: freehit, gw: 14, status: provisional}
picks:
  - {id: 385, name: Trafford, position: 1, captain: false, vice: false}
  - {id: 332, name: Justin, position: 2, captain: false, vice: false}
  - {id: 115, name: De Cuyper, position: 3, captain: false, vice: false}
  - {id: 4, name: Gabriel, position: 4, captain: false, vice: false}
  - {id: 60, name: Hill, position: 5, captain: false, vice: false}
  - {id: 112, name: Van Hecke, position: 6, captain: false, vice: false}
  - {id: 427, name: Mbeumo, position: 7, captain: false, vice: false}
  - {id: 68, name: Tavernier, position: 8, captain: false, vice: false}
  - {id: 542, name: E.Le Fée, position: 9, captain: false, vice: false}
  - {id: 379, name: Isak, position: 10, captain: true, vice: false}
  - {id: 411, name: Haaland, position: 11, captain: false, vice: true}
  - {id: 496, name: Kinsky, position: 12, captain: false, vice: false}
  - {id: 127, name: Gomez, position: 13, captain: false, vice: false}
  - {id: 249, name: Barry, position: 14, captain: false, vice: false}
  - {id: 453, name: Barnes, position: 15, captain: false, vice: false}
```
