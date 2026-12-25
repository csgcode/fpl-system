# GW17 red-team review

Reviewed: data/decisions/gw17/squad-proposal.md (Isak → Calvert-Lewin, E.Le Fée → Wirtz; captain Haaland, vice Calvert-Lewin; chip none).
Every figure below is from my own `objective --gw 17 --sell-file data/executor/gw17/sell-prices.json --moves …` runs (model 818bf3ed, sell basis relayed, `my-team` read 2026-12-25 21:40 UTC), unless a line says it is a what-if.

## Verdict: APPROVE

No HIGH finding. The proposal keeps the transfer rule and every hard constraint, and its `objective` block reproduces line for line (0 of its lines differ from a fresh run). Three MED findings are accepted risks, not changes. Two of them are the points the optimizer asked to have weighed: the plan choice (M2) and the Calvert-Lewin rate (M1).

## Findings

### HIGH

None.

### MED

**M1 — Isak → Calvert-Lewin gains only on the model's weighting of the last three matches. The plan still gains on every reading.**

- The move reads +5.359 blend / −4.006 prior-only and passes the free gate on blend + prior +1.353. Under checklist item 7 a negative prior-only gain on a passing free move is not a finding on its own.
- What drives the blend: Calvert-Lewin's model xG per 90 is 0.841, against 0.656 for his season unweighted (10.13 xG in 1389 minutes) and 0.507 on prior-only. The model weighs recent matches with a half-life of three (the user's override, docs/ep-model.md §2), and his last three rounds ran at 1.34 xG+xA per 90. The share check agrees the rate is high: implied share of Leeds' xG 0.57 against 0.39 taken.
- What-if, mine, in a scratch copy of the analysis files (nothing under data/ changed): Calvert-Lewin's xG per 90 set to 0.611 and Isak's to 0.592, each the unweighted season rate blended with the prior at the model's own weight. `objective` then reads the move at −1.407 blend and the plan at adj +2.372, because E.Le Fée → Wirtz keeps its +3.779.

| Reading | Isak → Calvert-Lewin | Plan |
|---|---:|---:|
| Model (three-match half-life) | +5.359 | +9.138 |
| What-if: unweighted season rates | −1.407 | +2.372 |
| Prior-only | −4.006 | +0.966 |

- The sale is what pays for Wirtz: E.Le Fée → Wirtz alone is `cannot afford — bank after -2.1`, and no other affordable move fills the dead E.Le Fée slot above its bar. So the two moves stand or fall together, and together they are positive on all three readings.
- Support for the direction, from the GW16 retro's condition lines: players flagged `bought_form` beat their EP by +1.17 a round (n 8), players flagged `sold_own_form` missed theirs by −0.66 (n 31). The samples are small.
- No change asked. Record as an accepted risk: if Calvert-Lewin's last three matches are a run and not a level, the move itself loses about 1.4 EP6 and the plan gains about 2.4, not 9.1.

**M2 — Plan choice: the proposed two-move plan stands over the three-move plan.**

Both verdicts reproduce: proposed adj +9.138 / +0.966 (bank 0.5, 3 free transfers left); alternative Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Maddison adj +9.264 / +4.177 (bank 0.1, 2 left). I also tried Isak → Calvert-Lewin, Barry → Thiago, E.Le Fée → Wirtz: `cannot afford — bank after -1.8`.

Why the proposed plan stands:

- The blend gap is 0.126 over six gameweeks for one more free transfer.
- The alternative's third move clears its bar by 0.175, on a player with 565 minutes, a HIGH tag and an `xA EP>club` flag. A flag in that direction says the gain is more likely overstated than understated.
- Bank £0.1m does not survive tonight's price changes. Calvert-Lewin (472,812 transfers in this gameweek) and Thiago (331,657 in) have each risen £0.1m already this gameweek, and Isak (329,108 out) has fallen £0.1m; a further fall takes his selling price from £9.1m to £9.0m. Any two of those three leave the alternative unaffordable. The proposed plan stays affordable after all of them (L5).
- The alternative's prior-only lead of 3.211 comes mostly from Barry → Thiago (+4.199 prior-only), which rests on last season: prior xG per 90 Thiago 0.552 against Barry 0.401. This season, unweighted, Barry leads: 0.63 xG per 90 (9.35 in 1332 minutes) against Thiago's 0.52 (6.27 in 1084).

What speaks for the alternative: the squad was at the cap of 5 free transfers at GW16 and holds 4 now, so a third transfer costs little. If the user weighs prior-only above the points above, the alternative is `--moves 379:346,249:106,542:515`, applied before tonight's price change. The optimizer's backlog row on ranking two passing plans is already in docs/backlog.md; I added none for it.

**M3 — Four gameweeks in twelve days, and no start probability allows for it.**

- Kickoffs: GW17 26–27 Dec, GW18 29–30 Dec, GW19 1–3 Jan, GW20 5–7 Jan. Every squad row carries the same `p_start_gw` in all six weeks (0.93 to 0.95). fixtures.md says the ratings carry no rest or rotation adjustment.
- Most exposed: Calvert-Lewin (knock cleared on 17 Dec, capped at 0.75 last week, now 0.94 in all four matches, and the vice-captain); Gomez (minutes 79, 66, 79, 78, 90, 79 over rounds 11–16); Justin (61 minutes in round 16).
- The effect is on both sides of every comparison, so it does not change the ranking of the plans. It makes the predicted totals for GW17–20 (58.256 for GW17) too high by an amount the model cannot state.
- Cover is in place: all four bench players start for their clubs (0.93 to 0.95), no slot is dead after the plan, the late team-news pass starts this gameweek, and the GW18 cycle runs within three days with 3 free transfers.
- No change asked. Backlog row appended (see end).

### LOW

- **L1 — The C20 swap costs 0.170 EP this week by rule.** Gabriel (4.303, DefCon share 0.140) starts for Barnes (4.473, share 0.009); the pair is inside 0.25, so the rule applies, and choosing Barnes over Gomez (share 0.091) as the one to bench is the consistent reading. Barnes is first outfield substitute. Not recency in either direction: his 18 points in round 16 came from 0.47 xG and 0.26 xA.
- **L2 — The vice-captain rests on the flagged rate.** On the M1 what-if Calvert-Lewin's GW17 EP is 4.684, below Wirtz 4.786, Gibbs-White 4.724 and Silva 4.716. The pick follows `objective`'s band-low ranking as the spec requires, and the vice counts only if Haaland does not play.
- **L3 — Template players not held (over 30% owned):** Raya 42.7%, Rogers 42.5%, Calafiori 37.4%, Tavernier 32.6%. None is a captaincy-size asset. The plan raises cover: Wirtz 37.2% comes in, and Calvert-Lewin 29.7% replaces Isak 21.9%.
- **L4 — Club concentration is unchanged from GW16.** Brighton have three in the XI (De Cuyper, Groß, Gomez), two of them reliant on Brighton scoring. Leeds are at the limit of three, one of them an attacker; the proposal states the block on further Leeds buys.
- **L5 — Prices.** The bank after the plan is £0.5m, so no fallback transfer is required. Worst case overnight (Calvert-Lewin and Wirtz each up £0.1m, Isak and E.Le Fée each selling £0.1m lower): 0.4 + 9.0 + 5.5 − 6.6 − 8.2 = £0.1m, still affordable. Approve and apply tonight, before the price change, not at the 11:00 UTC deadline. Gibbs-White is held at fall risk (152,235 out against 24,491 in; a £0.1m fall takes his selling price from £7.9m to £7.8m); no passing move sells him (Gibbs-White → Wirtz adj +0.693 fails its bar).

## Checklist record

| # | Item | Result |
|---|---|---|
| 1 | Minutes | XI all 0.93 or above in GW17; bench all start for their clubs; no dead slot after the plan. Congestion: M3 |
| 2 | Flags | All 15 status `a`; no news text on any; bootstrap fetched 2026-12-25 21:39 UTC. Calvert-Lewin and Justin cleared 17 Dec |
| 3 | Constraints | Recomputed. Selling prices 100.2 − 9.1 − 5.6 + 6.5 + 8.1 = 100.1; bank 0.4 + 14.7 − 14.6 = 0.5; team value 100.6, bank not added twice. 2 GKP, 5 DEF, 5 MID, 3 FWD. Clubs: LEE 3, BHA 3, BOU 2, others 1. XI 4-4-2 valid; one captain and one vice, both in the XI. XI + captain 58.256 re-added by hand. `final-check --proposal` passes P1–P3 |
| 4 | Concentration | L4 |
| 5 | Template | L3 |
| 6 | After the window | No cliff in GW23–28 for LEE, BHA, BOU or LIV on the fixture list; 3 free transfers carried |
| 7 | Transfer rule | No hit. Both moves pass their bars as printed (1.5): +5.359 with blend + prior +1.353; +3.779 with +8.751. After the plan the best single (Justin → Thiaw) fails. `tie-break move: none within 0.5`. M1, M2 |
| 8 | Captaincy | Haaland 6.288 is the highest undiscounted GW17 EP, 0.836 clear. The proposal quotes each move's `drop` and `adj` and the `captain band-low top 5` line verbatim; no hand-computed drop. L2 |
| 9 | Recency | M1 for Calvert-Lewin (recent underlying numbers, not points). Wirtz: 16 of 16 starts, no share flag, gains on both readings |
| 10 | Chips | All four set-1 chips are played (GW8, GW9, GW12, GW14). Set 2 opens at GW20; both `chip` lines read `opens GW20`, none expiring. The plan keeps Haaland and a bench of four starters |
| 11 | Price | L5 |
| 12 | Suggestions | Open set recomputed: S8, S10, S15, S16, all `standing`, each with its GW unchanged (7, 12, 13, 13) and a reason that says how the plan honours it. Closed rows S1–S7, S9, S11–S14 are identical to the GW16 ledger. No row has From GW above 17; none expired; marker `through S16` matches the file. S15's "keep the money in the bank" is named as not taken, with the reason |

## Accepted risks if the proposal is finalised

1. Calvert-Lewin's rate: the Isak sale gains on the model's three-match weighting only (M1). The plan gains on every reading, by 9.1, 2.4 or 1.0.
2. The three-move alternative is 3.211 better on prior-only and is not taken (M2).
3. Start probabilities take no account of four gameweeks in twelve days (M3); the late pass and the bench are the cover.
4. C20 fields Gabriel for Barnes at a cost of 0.170 EP (L1).
5. Banded weeks as the proposal lists them: Wirtz at Hull (GW17) and v Coventry (GW19), move drop 0.078.

## Backlog

Two rows appended to docs/backlog.md (A5): the congestion gap in `p_start_gw` (WORKFLOW), and the missing unweighted reading for a move that buys a player with an `EP>club` flag (TOOL).
