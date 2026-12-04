# GW14 Final (2026/27)

Deadline **2026-12-05T11:00:00Z**. Built from
data/decisions/gw14/squad-proposal.md (first optimizer run of the cycle) and
data/decisions/gw14/review.md (verdict APPROVE, no HIGH finding; MED F1–F5;
LOW F6–F8; no revision loop). The previous final is
data/decisions/gw13/final.md.

**Free Hit played (`chip: freehit`): eight one-week transfers, hit 0. 3-4-3,
Haaland (C), B.Fernandes (V). Predicted GW14 XI 60.359 with Haaland's points
doubled. The owned squad (data/decisions/gw13/final.md `picks:`) returns for
GW15.**

Timing: Silva and Muharemović have each risen once this gameweek and are
still rising. Apply the transfers before tonight's price change. The bank
after the plan is 0.1, so one more rise leaves 0.0 and two break the plan
(fallback under Accepted risks, F3).

## Freshness gate

`fpl flags --gw 14` refreshed at 2026-12-04 14:53:49 UTC on the proposal's
`Gate ids:` line (the 15 free hit squad ids, including the eight
transfers in: 111, 259, 303, 334, 566, 426, 613, 346), against baseline
`data/raw/gw14/.archive/bootstrap-20261204T142922_431849Z.json` (age 0.4h).
Exit 0. Delta: `data/raw/gw14/flags-delta-20261204T145349_118142Z.json`.

| Result | Detail |
|---|---|
| **PASS** | 0 of 15 gate ids changed. All 15 status `a`, no news; B.Fernandes, Gibbs-White, Haaland, Calvert-Lewin and Isak carry cleared 100% flags. Pool (informational): 4 changed (Furlong, Zubimendi, Gittens, Palacios), none in the squad. |

## Entry state

`fpl my-team --gw 14` (session live): free transfers 4, made 0;
selling-price sum 99.5; bank 0.4; budget 99.9. Equals the proposal's
`team_value` 99.9; copied unchanged. Chips: freehit available; wildcard, 3xc
and bboost played.

Free-transfer forecast check: f 4, transfers 8, chip freehit → the forecast
must be 1 (CLAUDE.md § Chips); the proposal's `free_transfers_banked` is 1.
The GW13 final.md forecast 4 for this deadline; my-team shows 4. GW13 played
no chip, so no free-transfer evidence row is due.

`bank: 0.1` in STATE is the free hit week's bank (free hit squad cost 99.8).
The owned squad's bank stays 0.4.

## Squad — predicted points (calibration record)

`GW14 EP` = `ep_gw[0]`, `EP6` = `ep_total6`, `p_start GW14` =
`p_start_gw[0]` from `data/analysis/gw14/players-{pos}.json` (model
64ad9c9c), copied as written there. Price = selling price from the sell file
data/executor/gw14/sell-prices.json for held players, purchase price for the
eight bought; sum 99.8 + bank 0.1 = 99.9.

| Slot | Pos | Player | Id | Club | Price | GW14 EP | EP6 | p_start GW14 | Role |
|---:|---|---|---:|---|---:|---:|---:|---:|---|
| 1 | GKP | Trafford | 385 | LEE | 5.0 | 3.975 | 22.87 | 0.95 | XI |
| 2 | DEF | Silva | 566 | BOU | 5.2 | 4.973 | 26.55 | 0.95 | XI (in) |
| 3 | DEF | Hill | 60 | BOU | 5.6 | 4.91 | 26.47 | 0.95 | XI |
| 4 | DEF | Muharemović | 334 | LEE | 5.3 | 4.822 | 26.28 | 0.95 | XI (in) |
| 5 | MID | B.Fernandes | 426 | MUN | 11.6 | 5.845 | 31.25 | 0.95 | XI · Vice (in) |
| 6 | MID | Tavernier | 68 | BOU | 6.4 | 4.811 | 26.46 | 0.85 | XI |
| 7 | MID | Gibbs-White | 480 | NFO | 7.8 | 4.802 | 29.33 | 0.95 | XI |
| 8 | MID | Barnes | 453 | NEW | 6.1 | 4.571 | 26.33 | 0.95 | XI |
| 9 | FWD | Haaland | 411 | MCI | 15.6 | 5.763 | 35.33 | 0.94 | XI · Captain |
| 10 | FWD | Calvert-Lewin | 346 | LEE | 6.1 | 5.069 | 26.32 | 0.94 | XI (in) |
| 11 | FWD | Isak | 379 | LIV | 9.2 | 5.055 | 30.46 | 0.94 | XI |
| 12 | GKP | Steele | 111 | BHA | 3.9 | 0.131 | 0.84 | 0.04 | Bench GK (in, dead) |
| 13 | MID | Ahoka | 613 | SUN | 4.4 | 3.669 | 22.36 | 0.9 | Bench 1 (in) |
| 14 | DEF | Diop | 259 | IPS | 3.8 | 2.462 | 15.24 | 0.95 | Bench 2 (in) |
| 15 | DEF | Kipré | 303 | IPS | 3.8 | 0.054 | 0.34 | 0.02 | Bench 3 (in, dead) |
| | | **Total** | | | **99.8** + bank 0.1 | | | | |

2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: LEE 3, BOU 3, IPS 2; BHA, MUN, NFO,
NEW, SUN, MCI, LIV 1 each. No club above 3.

Owned players parked for the week, back in GW15: Kinsky, Gabriel, Van Hecke,
De Cuyper, Justin, Gomez, E.Le Fée, Barry.

## Starting XI — 3-4-3

Trafford; Silva, Hill, Muharemović; B.Fernandes, Tavernier, Gibbs-White,
Barnes; Haaland, Calvert-Lewin, Isak. `objective` prints XI EP 60.441 with
B.Fernandes's points doubled; with Haaland as captain the same XI reads
60.441 − 5.845 + 5.763 = 60.359. `boundary pairs within 0.25: none`.

## Captain and vice

- **Captain Haaland** (MCI, BRE away), GW14 EP 5.763.
- **Vice B.Fernandes** (MUN, COV home), 5.845.

Undiscounted, B.Fernandes leads by 0.082: inside 0.5, both at p_start ≥ 0.85.
After the C4/C12 band-low drop (B.Fernandes 0.143 for the COV home clean-sheet
point; Haaland not banded) Haaland leads 5.763 to 5.702, so the band-low
ranking decides. S8's measures split (ret5 2/5 each; GW14 P(≥4) 0.552 v 0.506
for B.Fernandes; club form favours MCI).

## Bench order

12 Steele (GK) · 13 Ahoka 3.669 · 14 Diop 2.462 · 15 Kipré 0.054.
Steele (0.04) and Kipré (0.02) are dead slots by design. Two outfield absences
in the XI are covered (Ahoka, then Diop); a third is not, and a keeper absence
is not (F4).

## Transfers (free hit — GW14 only)

| Out (sells) | In (costs) | Hit |
|---|---|---|
| Kinsky (496) 4.5 | Steele (111) 3.9 | 0 |
| Gabriel (4) 8.0 | Diop (259) 3.8 | 0 |
| Van Hecke (112) 5.1 | Kipré (303) 3.8 | 0 |
| De Cuyper (115) 5.5 | Muharemović (334) 5.3 | 0 |
| Justin (332) 4.5 | Silva (566) 5.2 | 0 |
| Gomez (127) 5.0 | B.Fernandes (426) 11.6 | 0 |
| E.Le Fée (542) 5.6 | Ahoka (613) 4.4 | 0 |
| Barry (249) 5.6 | Calvert-Lewin (346) 6.1 | 0 |

Sells 43.8, buys 44.1, bank 0.4 → 0.1. The pairing is `objective`'s; under a
free hit only the 15 matter. Free transfers: 4 held, none consumed by the
free hit; forecast 1 at the GW15 deadline (CLAUDE.md § Chips), while
`objective` prints `FT unchanged (4)`.

## Chips

`chip: freehit` — bootstrap window GW2–19 (set 1), not in `chips_used`, no
free hit in GW13, one chip this week. `objective` verdict `expiring, play now`:
per-week readings GW14 +2.896 / +2.859, GW15 +2.074 / +1.396, GW16 +1.232 /
−0.266, GW17 +1.442 / +1.320, GW18 +1.393 / +1.345, GW19 +1.838 / +1.973;
GW14 is best on both readings. Graded under the expiring-chip gate against the
greedy plan's GW14 (Van Hecke → Silva, +1.274 / +0.519): margin +1.622 /
+2.340, PASS; +0.909 / +1.627 after the band-low drop of 1.283.

Used in set 1: wildcard GW8, 3xc GW9, bboost GW12, freehit GW14 (this week).
No set-1 chip is left after this week. Provisional chip plan: none
(`chip_plan: []`); set 2 opens at GW20 and its earmarks are set once the
horizon reaches it.

## Accepted risks

| Review id | Severity | Risk | Why accepted |
|---|---|---|---|
| F1 | MED | 3 banked free transfers at risk, unpriced. If a free hit resets the count to 1, the chip costs 3 transfers no figure here prices; the review values them at 1 to 2.5 EP, which takes the chip from a clear gain to about break-even on blend. | Waiting does not lower the exposure: every later week holds 4 (or 5) unless moves below the bar are made. The orchestrator checked published rules: the Premier League's official explainer (2024/25 changes) and Fantasy Football Scout's 2026/27 guide both say banked free transfers are kept when a Free Hit or Wildcard is played; one secondary guide says a reset to 1. STATE keeps the CLAUDE.md forecast of 1; the GW15 finalizer's my-team check records the actual count. |
| F2 | MED | GW15 depends on a code fix. STATE `picks:` is the one-week free hit 15, and `objective` and `plan` read the owned squad from it. With no sell file, `objective` would grade the free hit 15 as the owned squad; a GW15 buy of a free hit player (Silva) would be missing from the picks-diff and skipped as "already applied". | STATE has no field for the owned squad, so there is no better block to write. Backlog rows by A4 and A5 describe the fix; it must land between this decision commit and the GW15 data collector. If it has not, GW15 transfers are applied by hand and the optimizer takes the squad from data/decisions/gw13/final.md and `chips_used` from this file. |
| F3 | MED | Bank 0.1 with eight buys; one price rise leaves 0.0, two break the plan. | Apply before tonight's price change; the transfer id covers prices, so a rise between dry-run and apply refuses rather than overspends. Fallback if the plan no longer fits: Muharemović → Elvedi (LEE, £4.5m, GW14 EP 4.68): `--chip freehit --moves 496:111,4:259,112:303,115:598,332:566,127:426,542:613,249:346` → +2.756 / +2.783, bank 0.9, PASS, cost 0.140 blend. |
| F4 | MED | No playing second keeper (Steele, p_start 0.04); a late Trafford absence leaves no keeper. A variant with one is affordable: keep Kinsky, Elvedi for Muharemović (seven moves, +2.756 / +2.783, bank 0.3, Kinsky GW14 EP 3.153 on the bench). | The two squads are within noise: the variant loses 0.140 blend, which the keeper cover (about 0.16) cancels. The proposal's squad stands; the variant is the better choice if the transfers cannot be applied before tonight's price change, since it survives two rises. |
| F5 | MED | The ordering comparison. Free hit in GW14, then Silva later only if he still passes: +2.896 to +3.563 blend / +2.314 to +2.859 prior-only. Silva in GW14, free hit in GW15: about +3.8 to +4.0 / about +1.4. Blend prefers Silva first by 0.3 to 1.1; prior-only prefers the free hit first by 0.9 to 1.5. | Neither ordering dominates, the GW15 reading is a forecast a week further out, and the free-transfer exposure is the same in both (F1). The plan follows `objective`'s `expiring, play now` verdict. Silva in GW15 is not banked: of his +1.941, +1.274 is GW14 alone. |
| F7 | LOW | Tavernier's GW14 start (p_start 0.85 after 28 minutes off the bench in round 13, no flag). | Held, so starting him costs nothing; Ahoka (0.90) covers him. |
| F8 | LOW | Clean-sheet concentration: five of the XI (Trafford, Muharemović, Calvert-Lewin for LEE v IPS; Hill, Silva, Tavernier for BOU v HUL, both home) depend on two clean sheets against promoted clubs. | No club above 3; the band-low test already takes 1.283 off, leaving a margin of +0.909 / +1.627 over the greedy plan, above the expiring-chip gate's zero. |

LOW F6 (no change): the analyst caveats (Thomas-Asante understated, Ahoka's
share flag, Osula and Marmoush optimistic) do not move the decision.

## Rationale summary

- Free Hit played in GW14: set 1's last chip expires at GW19, and GW14 is its
  best scored week on both readings (+2.896 / +2.859); it passes the
  expiring-chip gate, also after the band-low drop.
- No permanent transfer: one permanent move passes its bar (Van Hecke → Silva
  +1.941 / −0.026), but most of it is GW14, which the free hit already takes.
  It is graded afresh in GW15.
- B.Fernandes is in for the week only, funded by parking Gabriel on a £3.8m
  bench slot; as a permanent move he needs +£3.4m.
- Captain Haaland on the band-low ranking; vice B.Fernandes.
- The owned squad (GW13 `picks:`, bank 0.4) returns for GW15; the tooling to
  restore it is the F2 fix.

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
