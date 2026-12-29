# GW18 red-team review

Reviewed: data/decisions/gw18/squad-proposal.md (first optimizer run: no transfer, 4 free transfers carried; captain Haaland, vice Calvert-Lewin; chip none; XI 4-4-2 with Justin in for De Cuyper under C20).
Every figure below is from my own `objective --gw 18 --sell-file data/executor/gw18/sell-prices.json --moves …` runs (model 818bf3ed, sell basis relayed, `my-team` read 2026-12-29 14:29 UTC), from data/analysis/gw18/players-*.json, or from data/raw/gw18/bootstrap.json (fetched 2026-12-29 14:28 UTC).

## Verdict: APPROVE

No HIGH finding. Banking is the only plan the transfer rule allows this week: no single move passes its gate, every multi-move plan fails the verdict on the sale that pays for the buy, and the plan door is CLOSED. The proposal's `objective` block reproduces line for line. Two MED findings are accepted risks for final.md, not changes.

## Findings

### HIGH

None.

### MED

**M1 — C20 benches De Cuyper for Justin, and the lineup then leans on one banded clean sheet.**

- The rule is applied as written. `objective` prints `boundary pairs within 0.25: De Cuyper 4.208 (DefCon 0.012) | Justin 4.082 (0.129)`; the gap is 0.126 and Justin has the higher DefCon share. I recomputed the shares from `terms.defcon / ep_total6`: Justin 3.00 / 23.18 = 0.129, De Cuyper 0.31 / 26.76 = 0.012, Wirtz 0.44 / 28.05 = 0.016. Benching De Cuyper and not Wirtz is the better of the two lineups C20 allows (57.964 against 57.932).
- What the swap costs and adds:

| Point | Evidence |
|---|---|
| EP given up | 0.126 this week (58.090 → 57.964) |
| Justin's GW18 EP rests on a banded row | Leeds at Hull, P(CS) 0.38 ±. At the low end of the band his week reads 4.082 − 4 × 0.15 × 0.94 = 3.518, which is 0.690 below De Cuyper and outside the 0.25 band. De Cuyper's match (Brighton at Tottenham) carries no band |
| Three Leeds players now start | Trafford, Justin and Calvert-Lewin. Trafford and Justin depend on the same clean sheet, so one Hull goal costs both |
| Ownership | De Cuyper is owned by 56.4% of managers, the second highest in the game, and scored 10 in GW17. Justin is owned by 3.2%. If De Cuyper scores well from the bench, most rivals gain and we do not |
| Against De Cuyper | The analyst's unadjusted `xA EP>club` flag (implied 0.17, season 0.11), so his 4.208 is more likely high than low |

- Not HIGH: the band-low test does not apply to a held player's starting place (checklist item 8), and C20 is an active correction the optimizer must follow. De Cuyper is first outfield substitute, so he plays if any outfield starter gets no minutes.
- No change asked. Record in final.md as an accepted risk, with the ownership figure, so the differential is a recorded choice and not a side effect.
- Backlog row appended: C20 and the band-low test never meet, so the tie-break can start a player whose lead in floor is smaller than his banded clean-sheet exposure.

**M2 — The plan `objective` recommends is left unused, and that is the right call under the rule.**

- Reproduced: `recommended plan: Gabriel → Van Hecke, Barry → Isak … --moves 4:112,249:379`, adj +7.361 / +4.045, `plan rule: PASS`, `verdict: FAIL: Gabriel → Van Hecke … adj -0.435 / -3.142 fails the free gate`, exit 1. `plan door: CLOSED — under the cut, net +0.494 is less than 1.5 above the +0.000 of the default's best`. A plan with `verdict: FAIL` and a closed door may not be proposed, so the optimizer was right not to propose it.
- I looked for a plan with moves that passes the verdict and found none. Every move in a passing plan needs its own marginal of 1.5 or more, and a sale that only frees money has a marginal near its single-move value. The full table (`--top 1639`) has no single above adj +1.125, and the best that sells anyone but Justin is Wirtz → Maddison at adj +0.598. I re-ran the three-move plan and linked pairs 2 and 4: each fails the verdict as the proposal quotes.
- The `--moves none` run prints `plan rule: FAIL — no transfer made while a plan of up to 3 moves passes` beside `verdict: PASS`, exit 0. The plan rule is not the verdict (docs/ep-model.md §7), so this is not a finding against banking.
- Why waiting costs little: the GW18 XI with the plan reads 58.772 against 58.090, so about 0.7 EP is given up this week, and the same plan is priced again at GW19 with 4 free transfers.
- Why the closed door is believable: Isak was sold for Calvert-Lewin last week at EP6 29.01 against 33.91. This week he reads 33.51 against Calvert-Lewin's 31.41, a rise of 4.50 after one match (Liverpool at Hull, xG 2.91), and he carries the analyst's MED tag. A plan that buys back the player sold a week earlier, on one match of new evidence, is the kind of plan the 10% cut is there to stop.
- No change asked. Record as an accepted risk: if Isak's new level holds, banking gives up about 0.7 EP in GW18.

### LOW

**L1 — Wirtz starts at the squad's lowest start chance.** `p_start_gw[0]` is 0.90 after his first non-start in 17 rounds (19 minutes in GW17, no flag, no reason known). It is above the 0.85 line, so it is not a minutes finding. He keeps his place over De Cuyper on a gap of 0.032 EP and DefCon shares of 0.016 against 0.012, which is the near-zero-share case backlog row 153 already describes. De Cuyper covers a Wirtz absence but not a short substitute appearance. This is the first player for the late team-news pass to check.

**L2 — Players owned by more than 30% and not held.** All four score below the player we hold in their place, so not holding them is consistent with EP.

| Player | Owned | GW18 EP | EP6 | Ours |
|---|---:|---:|---:|---|
| Rogers (CHE, MID, £8.1m) | 44.0% | 3.87 | 22.47 | Wirtz 4.24 / 28.05 at the same price |
| Raya (ARS, GKP) | 42.5% | 3.54 | 21.24 | Trafford 3.93 / 22.84 |
| João Pedro (CHE, FWD) | 35.3% | 3.26 | 22.64 | flagged d/75, p_start 0.55; Barry 3.91 / 24.20 |
| Calafiori (ARS, DEF) | 34.2% | 2.21 | 12.64 | p_start 0.62 |

Chelsea play at Ipswich this week (λ_att 1.77 ±), so Rogers and João Pedro are the rank risk. Held and started: Haaland 79.3%, Groß 48.8%, Wirtz 34.0%, Gabriel 31.1%, Calvert-Lewin 30.8%. De Cuyper 56.4% is held and benched (M1).

**L3 — Price falls on held players.** Net transfers this gameweek as a share of owners: Barry −15.9%, Gibbs-White −11.6% (already down £0.1m this gameweek), Wirtz −5.7%. A fall costs £0.1m of selling price on Barry (£5.6m → £5.5m) and on Wirtz (£8.1m → £8.0m); Gibbs-White loses nothing until a second fall. The recommended plan leaves bank £0.1m, so one Barry fall still leaves it affordable at GW19, and Isak (−16.2%, down £0.1m already) is more likely to get cheaper. Price is not a reason to sell under this system's rules; named for the GW19 cycle only. No transfer is made, so there is nothing to time.

**L4 — Congestion.** The GW19 deadline is 1 Jan 18:30 UTC, three days after this one, and no start chance allows for it (GW17 review M3, still open). It affects every comparison equally. Cover: all three outfield substitutes start for their clubs (0.95, 0.95, 0.94), and 4 free transfers are held for GW19.

**L5 — Fixture turns inside the window.** Forest turn hard from GW21 (Gibbs-White: Δ Σλ_att −0.83) and Arsenal's GW23 is Man City away (Gabriel 3.49 that week). Both fall while 4 or 5 free transfers are held, so nothing is stranded.

## Checklist

| # | Item | Result |
|---|---|---|
| 1 | Minutes | No starter below 0.85 (lowest Wirtz 0.90, L1). No dead bench slot: Kinsky 0.95, De Cuyper 0.95, Gomez 0.95, Barry 0.94. `Bench check: none` is right |
| 2 | Flags | All 15 status `a`, no news text; the only dated flags are cleared 100% ones. Bootstrap fetched 14:28 UTC today |
| 3 | Constraints | Selling prices sum to 100.2; + bank 0.5 = 100.7 = STATE `team_value`, bank not added twice. 2 GKP / 5 DEF / 5 MID / 3 FWD. Clubs: LEE 3, BHA 3, BOU 2, seven clubs with 1. XI 4-4-2 is valid; slot 12 is the keeper; one captain and one vice, both in the XI. Free transfers 3 − 0 + 1 = 4. Bank £0.5m, so no fallback transfer is owed. `fpl final-check --proposal` passes P1 to P3 |
| 4 | Concentration | No more than two players rest on one club's attack. Three Leeds starters, two on one banded clean sheet (M1) |
| 5 | Template | L2; De Cuyper benched (M1) |
| 6 | Fixture decay | L5 |
| 7 | Transfer rule | No move made. `week weights:` line equal to the proposal's. `verdict: PASS` for `--moves none`; `after plan, best single: Justin → Andersen … fails`. `## Plan search` quotes the search, recommended-plan and door lines as my run prints them. Door CLOSED and not used (M2). No hit, so no prior-only reproduction is owed |
| 8 | Captaincy | Haaland 6.394 is the highest single-gameweek EP in the XI, 1.077 clear. No `captain band-low top 5` line is printed. Vice Calvert-Lewin 5.317 leads Gibbs-White 4.980; both have p_start_gw[0] ≥ 0.85 |
| 9 | Recency | No buy. The C20 swap follows DefCon share, not last week's scores. The plan turned down is the one that leans on one recent match (M2) |
| 10 | Chips | Bootstrap windows: set 2 of all four chips runs GW20–38. Entry history shows wildcard GW8, 3xc GW9, bboost GW12, freehit GW14, as STATE says. `chip: null` is the only option. Both `chip-window` lines quoted verbatim: `opens GW20: hold — no double worth it`, fallbacks GW34 and GW36, which `chip_plan` takes as provisional, one chip per gameweek. No far week is used as a reason; no `no gameweek yet` match |
| 11 | Price | L3 |
| 12 | Suggestions | Marker `through S16` equals the file's last row. Open set by my count: S8, S10, S15, S16, each `standing` with its GW unchanged from the GW17 ledger (7, 12, 13, 13) and a reason that says how the plan honours it. The twelve closed rows are copied verbatim. No deferred, expired or early row. Figures checked: Barry → Abraham adj −0.359 / −0.662 is the best Barry sale; Gabriel → Van Hecke −0.481 / −3.130; Wirtz → Maddison +0.598 / +0.888; Wirtz → Szoboszlai +0.339 / −1.237 |
| 13 | Form columns | Not cited. Every "form" in the proposal is one of `objective`'s tracked bar conditions |

Proposal figures I checked and found right: XI 58.090 − 0.126 = 57.964; bench gaps 0.300, 0.159 and 0.459; keeper gap 0.486; Haaland → Isak single −4.030 / −4.371; the first 86 rows of the full table are Justin sales, one of them (Maatsen) at +0.065; Isak costs £3.0m more than Barry's sale plus the bank.

## For final.md: accepted risks

| Id | Severity | Risk |
|---|---|---|
| M1 | MED | C20 starts Justin (3.2% owned, banded clean sheet at Hull) for De Cuyper (56.4% owned) at a cost of 0.126 EP; three Leeds starters |
| M2 | MED | The recommended plan (Gabriel → Van Hecke, Barry → Isak, adj +7.361 / +4.045) is not made: verdict FAIL, door CLOSED; about 0.7 EP given up in GW18 if Isak's level holds |
| L1 | LOW | Wirtz starts at p_start 0.90 after an unexplained benching |
| L3 | LOW | Barry, Gibbs-White and Wirtz are being sold heavily; up to £0.2m of selling price at risk |
| L4 | LOW | Three days to the GW19 deadline; no start chance allows for it |

## Backlog

One row appended to docs/backlog.md (A5, WORKFLOW): C20 against the band-low test at the XI boundary. The optimizer's row on the band-low credit for sold players who are in no scored XI (row 289) already covers the Justin rows at the top of the single-move table.
