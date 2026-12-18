# Stream C — process and decision policy audit (GW1–16, written 2026-12-18)

Supporting files (worker output, spot-checked, not fully re-derived):

- /private/tmp/claude-501/s/935378556514/scratchpad/review/C/w1-trail.md — decision trail tables GW1–16
- /private/tmp/claude-501/s/935378556514/scratchpad/review/C/w2-outcomes.md — rejected and made moves against actual points, captain and bench hindsight (scripts beside it)
- /private/tmp/claude-501/s/935378556514/scratchpad/review/C/w3-redteam.md — every review file, graded
- /private/tmp/claude-501/s/935378556514/scratchpad/review/C/w4-loop-info.md — retro corrections, backlog, information sources

## 0. Where the team stands (facts)

| Measure | Value |
|---|---|
| Points after round 15 | 946 (63.1 a round) |
| Field average | 790 (52.7 a round); we are +10.4 a round |
| Overall rank | 198,299 of 11.4m (top 1.7%); best 77,342 after round 14 |
| Rounds ≥ 60 / ≥ 90 | 8 of 15 / 1 of 15 (GW8, 94, wildcard week) |
| Sum of each week's highest score | 1,921 (128 a round) |
| Model's predicted total | 863 (57.6 a round); never above 60.4 in a non-chip week |
| Hits taken | 0 |
| Transfers made outside chips | 10 in 15 deadlines; 4 free transfers held into GW17 |
| Points left on the bench | 168 in 14 non-Bench-Boost rounds (12.0 a round) |

"Mediocre" is not what the record shows: the process is a sound top-2% expected-value machine. It is not built to finish first, and nothing in it tries to.

## 1. Objective: expected value over six gameweeks, against the goal of rank 1

**The one number that matters.** Take the model's own best XI each round with no budget and no club limit (top EP goalkeeper, 3 DEF, 4 MID, 3 FWD, best EP captain). Over rounds 1–15 it predicted 59.5 a round and scored 61.7. Our real team scored 63.1. The GW4 ledger says the same thing in the system's own words: "unconstrained model ceiling 62.8 EP per GW". The model's top 20 players average 4.7 predicted and about 4.7 actual; its highest single-player prediction is about 6.

So a 60+ average and regular 90+ weeks are outside what this model can aim at even with unlimited money. No transfer rule, bar or chip gate changes that. The ceiling is the model's ability to tell a 10-point player from a 4-point one, not the process around it. (Model internals are another stream's; I only report what the decision records show.)

**What the rules exclude, counted:**

- Typical best single move on offer: +1.5 to +3 EP over six gameweeks, i.e. 0.25 to 0.5 points a week. The optimizer and reviewer spend most of their effort arguing over 0.03 to 0.2 EP margins (GW16: a move passing by 0.07, another failing by 0.03).
- Predicted gain against actual six-round outcome over 71 made-or-rejected moves: Pearson +0.22, Spearman +0.26. The ranking has weak signal; the third decimal has none.
- Captain: highest-EP pick in 14 of 15 rounds; that pick was our best scorer in 3 of 15. Captain raw points averaged 6.7. Haaland was captain in 13 of 15 rounds and never scored above 13.
- No differential is ever taken on purpose. Template exposure was "flagged" by the reviewer in all 16 weeks and changed nothing in any.

**The trade-off, plainly.** Expected-value play is the right way to maximise total points and it reliably holds a top 1–3% rank. Finishing first among 11.4m is a tail event: the winner is always someone whose variance paid off. To raise the chance of a top finish from behind you must hold different players from the managers ahead (captain, two or three squad slots, chip weeks) and accept a lower expected rank. The evidence supports two statements and no more: (a) the current objective cannot produce rank 1 except by luck; (b) deliberately taking variance will lower the expected finish while widening both tails. Whether to trade expected rank for a small chance of a very high one is the owner's choice. From 198k at round 15 the chance of rank 1 is negligible under either policy; a realistic stretch is top 10k–50k, and the gap to the leader is for the benchmark stream to state.

## 2. Conservatism: each rule, how often it blocked, was it right

Outcome figures are in-minus-out actual points over rounds N..N+5 (truncated at 15). Samples are small, the same players recur, and rejected "in" players are top-ranked while "out" players are our weakest, so positive means partly reflect selection. Treat direction, not size.

| Rule | How often it bit | Outcome after | Verdict |
|---|---|---|---|
| Free-move bar (2.0 to GW12, 1.5 from GW13) | Blocked 5 top-5 moves with blend 1.0–bar and nothing else against them | 4 of 5 positive, mean +10.6 | Too high when transfers are piling up. Held 3, 3, 4, 4, 4, 5 at GW11–16 while the bar stayed put |
| Prior-only test (last season's rates must not disagree) | 37 top-5 moves with positive blend; 7 of them cleared the bar and were stopped by this alone | 25 of 37 positive, mean +6.5; the 7: mean +13.6, 5 positive | Wrong more often than right, and it contradicts the owner's standing preference for current-season data. By GW16 there are 15 rounds of this season |
| Other blocks on moves that passed both readings (one-transfer limit, tie-break, hand-applied band test) | 10 | 7 positive, mean +11.7 | Mostly cost points |
| −4 hit gate (6.0) | 7 hit candidates with gross 2–6 refused; no hit all season | mean gross −4.3, so about −8 net | Right. Keep |
| Made moves, for comparison | 8 | 7 positive, mean +11.75 | When the system moves, it moves well |
| Band-low drop (promoted-club pessimism) | GW15: blocked Kinsky → Tzolakis and Van Hecke → Silva by hand; GW14: flipped the captain from B.Fernandes to Haaland | Tzolakis +10 in round 15; Silva bought a week later anyway; captain flip −20 | A one-sided haircut (only the low end of the band is priced, never the high end). Three uses, three losses. Not expected-value play |
| Per-move marginal rule (each move must pass alone) | GW16: a three-move plan at +8.5 blend / +2.7 prior-only lost to the chosen two-move plan at +4.7 / −3.5 because the money-freeing sale fails alone. Backlog rows 58, 68, 141 describe the same blockage since GW8 | GW16 not played yet | Structural defect: the rule cannot see plans, only single swaps. It also made the tool unable to pass any plan in GW16 (row 140) |
| 6.0 chip gate | Blocked the free hit every week GW10–13; then the expiring-chip rule played it at +2.9 | see §3 | Irrelevant as strategy |
| One-revision cap | Never binding (2 REVISE verdicts in 18 reviews) | — | No effect |

**Delay costs that can be named:** GW5 plan never applied because the login had expired (+13 over six rounds, and it pushed three buys back a week). Mbeumo → Gibbs-White was on the table at GW9, GW11, GW12 and made at GW13 (waiting cost +12 to +17). Van Hecke → Silva was rejected at GW9, 12, 13, 14, 15 and made at GW16. Of 13 free transfers accrued, 10 were used; the count reached the cap of 5 at GW16. E.Le Fée sat dead on the bench GW13–16 because every repair was £0.3–1.6m short and the rule would not pass a money-freeing sale.

## 3. Chips

All four set-1 chips are spent (wildcard GW8, Triple Captain GW9, Bench Boost GW12, Free Hit GW14). Nothing expires at GW19. Set 2 opens GW20.

| Chip | How decided | Predicted | Actual |
|---|---|---|---|
| Wildcard GW8 | Optimizer wanted it at GW7 (+14.0 blend edge, reviewer approved); the user vetoed, then delegated at GW8; four proposals that week; passed its gate by a margin "worth about 0.06 of Isak's p_start" | +8.3 EP6 | Week scored 94; eight ins outscored eight outs 246 to 99 over GW8–13 |
| Triple Captain GW9 | Earmark moved GW3 → GW5 → GW9 on differences of 0.1–0.2 EP; played on an ordinary single fixture at 6.1 EP because "no double to wait for" | +6.1 | +2 |
| Bench Boost GW12 | User row S11 forced the review; played because GW12 bench EP was 0.68 above the next week, a hand-built table (no tool reading then) | 15.7 | 19 |
| Free Hit GW14 | Failed the 6.0 gate every week; played under the new expiring-chip rule at +2.9 | +2.9 | about +10 (approximate) |

There is no chip strategy. There is a weekly gate and a six-week window. Nothing looks past six gameweeks (backlog row 99); doubles and blanks are scored only once they are inside the window. The Triple Captain went on a 6-point expectation, which is roughly what any week offers. Two of the four chips were only reviewed because the user intervened. For set 2 (GW20–38), where doubles and blanks normally appear, this needs a season-long plan.

## 4. Captaincy

Rule: highest single-gameweek EP in the XI; inside 0.5 EP prefer p_start ≥ 0.85; band-low ranking replaces it when it differs. In practice: Haaland 13 of 15 rounds, Gabriel GW10, Isak GW12 (picked on a 0.081 EP edge; scored 2, Haaland 9). The armband added 102 points in 15 rounds. Against always picking the #2 option it gained +31; against the raw #1 it lost 20, all at GW14 from the band-low flip.

Alternatives considered: the reviewer proposed a different captain once in 18 reviews (GW10, on a rule reading; it would have cost 6). Its spec forbids any argument from ceiling, form, ownership or match-up. Near-ties are settled by EP differences well inside the model's noise, or by the S8 "steadier record" steer. Penalty order is noted in analyst notes but the model has no penalty term. Nothing estimates the chance of a big score, which is what a captain choice should rest on.

## 5. Red-team

- 18 review files, 167 findings (4 HIGH, 63 MED, 100 LOW). 2 REVISE verdicts (GW5, GW8).
- Decision changed in 2 weeks, transfers only. GW5's change was never applied (expired login). GW8's swap (Calafiori and Kinsky for Silva and Suzuki) was about neutral to slightly negative. Captain, XI, bench order and chip were never changed by a review.
- 14 of 167 findings proposed a different decision; 9 were offered as options and none taken.
- Independence: early on it was real (GW3 hand-rebuilt prior rates, which became the prior-only test; GW5 found a bug in the optimizer's own script; GW16 found the three-move plan the tool cannot see). From GW9 it re-runs the same `objective` command on the same inputs and confirms the quotes. Its spec now lists what "is not a finding": thin margins, negative prior-only, the tie-break winner, any captain argument except highest EP. HIGH is defined only for bookkeeping defects.
- Its largest real effect was a rule (C14), not a decision. It likely saved about 45 points by stopping a GW4 hit; that rule now also blocks good free moves (§2).
- Cost: about 11% of a cycle ($1.7–2.9).

Verdict: a compliance checker with occasional flashes of an adversary. It is checking a deterministic printout against itself.

## 6. Retro loop

- 21 corrections, all issued in GW1–4 and GW7. The last eight retros (GW8–15) issued none. Miss classes GW2–15: 95 "variance", 51 minutes, 6 model, 0 information.
- Four code corrections (C10, C13, C17, C19) have been "active — unshipped" for 11–13 cycles. C2 and C8 say "revisit at GW4"; neither was. C19 rests on a misread. C20 (start the higher DefCon share inside 0.25 EP) cost about 5 points at GW10 and its record is never tallied.
- Corrections that did change behaviour: C14 (two readings), C11 (chip keys), C12 (promoted band, in code), C21 (start-streak rule; minutes error narrowed).
- The retro is forbidden to compute counterfactuals, so it has never judged a decision: not banking, not the bar, not a rejected move, not the captain policy, not the bench. Backlog row 106 (GW10) asks for this and is open. Bench points (168) and captain shortfall are written off as variance every week.
- Its "persists three or more gameweeks" rule cannot fire because it does not see the series: pool bias was positive in all 15 rounds, yet each retro wrote "one round only" (rows 101, 108 open).
- Transfer-bar conditions: all six show no effect (±0.08, SE about 0.2); `ft_held` has n = 1. All model gates fail; last run at GW11.
- Backlog: 50 open of 141; 30 older than six gameweeks. Costing points now: 106, 37 (bench scored at zero), 5 (substitute appearances ignored, since GW3), 140, 141, 58, 68, 73 (flag changes at the freshness gate not re-priced), 99.

The loop measures prediction error and polishes rules. It does not learn whether decisions were right.

## 7. Information the process never sees

Only the FPL API is read. No agent has web access.

| Source | Status |
|---|---|
| FPL `news`, `status`, `chance_of_playing` | used |
| Press conferences, club team news | never |
| Predicted line-ups | never |
| Confirmed line-ups (an hour before kick-off; only useful for the first match of a round) | never |
| Penalty and set-piece order | read into notes; no term in the model; about three hand overrides a week |
| European and cup fixtures, congestion, rotation | never (fixture analyst passes it to the player analyst, whose files never mention it) |
| Bookmaker odds (goalscorer, clean sheet) | never |
| Manager changes, new signings | never, beyond minutes patterns |
| Rival and top-manager ownership | never in decisions |
| Price-change prediction | never (phase-2 backlog) |
| Doubles and blanks | detected from fixtures only inside six gameweeks |
| Yellow-card suspension risk | never |

p_start values are set for every one of about 500 players from the minutes record and the FPL news line. Start/no-start is well calibrated (≥ 0.9 band: 166.6 expected, 174 actual). 41 rows say "ramp is a guess". The points lost to minutes come from late news and early withdrawals, neither of which the process sources or measures.

## 8. Timing

The cycle runs about 21 hours before the deadline (median; GW16 25.1 hours, range 2.1 to 25.1). The freshness gate runs once, at that moment, and nothing runs afterwards. Friday press conferences for a Saturday deadline usually fall after the run. Calafiori (GW8, 22 minutes), Tavernier (GW13, 28 minutes) and Van Hecke (GW15, 0 minutes) all passed the gate clean; whether their benchings were knowable before the deadline is unverified. Two operational failures: GW5 never applied; GW8 took four failed login checks and went in 2.1 hours before the deadline. The free-transfer forecast in STATE was wrong after both chip weeks (GW8 said 2, live 1; GW14 said 1, live 4).

## 9. Orchestration quality

- Tiers are sensible. The "other" bucket (four player analysts, opus) is the largest cost: $5.86 of $15.17 at GW15, most of it restating minutes for about 500 players of whom perhaps 60 are ever candidates.
- The optimizer on the top tier mostly pastes `objective` output and disposes suggestion rows; the search itself is a greedy single-swap table. The expensive model is spent where the code has already decided.
- LLM arithmetic that drove decisions: the GW15 band-low test by hand (blocked two moves, now code), the GW12 Bench Boost table by hand, GW5's home-made simulation (caught), GW3's move passed on a non-spec "auto-sub cover" figure.
- Judgement with no evidence: mid-band p_start values and return ramps; the band's ±15 points.
- Steps that cost without changing decisions: red-team items 5, 6, 9, 11 (disclosure every week); the suggestions ledger re-affirmed each cycle; the seven tracked bar conditions printed on every row with adjustment 0.
- The user has asked for less conservatism repeatedly (S3, S4, S6, S8, S14–S16). The process answered with tracking lines set to 0 and a bar cut from 2.0 to 1.5. The one time the user overrode the system on a decision (GW7 wildcard veto), the system's plan was delayed a week.

## 10. Ranked changes

Points effects are judgements unless a source is named. No decision backtest exists, so none of these can be gated the way model changes are.

| # | Change | Evidence | Expected effect | Cost / risk | Owner decision? |
|---|---|---|---|---|---|
| 1 | State the objective: expected points (hold top 1–2%) or accept variance for a higher finish; set a reachable target | §1: model ceiling 62 a round; no deliberate differential all season | Sets everything below | None | **Yes** |
| 2 | Judge whole plans, not single swaps: search two- and three-move plans, pass a plan on its total gain | GW16 three-move plan +8.5 / +2.7 against chosen +4.7 / −3.5; rows 58, 68, 140, 141 | About +4 EP6 in GW16 alone; perhaps 0.5–1 point a week | Code change with tests; larger search | Plain improvement |
| 3 | Remove the prior-only veto on free moves (keep it for hits) | 25 of 37 blocked moves positive, mean +6.5; conflicts with the current-season preference | Judgement: +0.5–1 point a week | More moves on recent form; could chase noise | Confirm with owner (rule came from retro C14) |
| 4 | Let the bar fall with transfers held: near zero at 3 or more, since a spare transfer has almost no option value | 3–5 held for six straight deadlines; near-bar rejects 4 of 5 positive; made moves 7 of 8 positive | Judgement: +0.5 point a week | `conditions` shows no proven effect (n = 1). Not an "expiry-driven move", but close to the owner's stated dislike | **Yes** |
| 5 | Drop the one-sided band-low drop, or price both ends | Three uses, three losses (about −30 raw incl. the captain flip) | Small, positive | None | Plain improvement |
| 6 | Captain on chance of a big score, with a penalty-taker term and, if allowed, goalscorer odds; decide separately whether to go against the crowd when behind | §4: armband is 102 of 946 points; top-EP pick best scorer 3 of 15 | The largest single lever; size unknown | Needs model work (other stream); differential captain raises variance | Method: improvement. Differential: **yes** |
| 7 | Second short pass near the deadline (flags, team news, captain, bench order), and give the player analyst web team news and predicted line-ups | §7, §8: run is 21 hours early; three benchings passed the gate | Judgement: 1–2 points a week | Needs a session near the deadline; web search is in-session, no paid API; changes the "FPL API only" habit | **Yes** (availability and sources) |
| 8 | Season-long chip plan for set 2: map likely doubles and blanks GW20–38, hold Triple Captain and Bench Boost for doubles, retire the weekly 6.0 gate as the deciding rule | §3: Triple Captain +2 on an ordinary week; row 99 | Judgement: 15–30 points over the half-season | Fixture announcements arrive late | Plain improvement |
| 9 | Stop paying for the bench: score squad structure so money sits in the XI; retire C20 | 12 bench points a round; row 37; C20 cost 5 at GW10 | Judgement: 1–2 points a week if half is recovered | Thinner cover for non-starts | Plain improvement, design with the model stream |
| 10 | Retro judges decisions: weekly table of rejected against held, captain, bench, banking (the w2 scripts are a prototype); show the bias series; ship or delete C10, C13, C17, C19 | §6: no correction since GW7; row 106 | Indirect: lets 2–5 be measured | Small code change | Plain improvement |
| 11 | Red-team: either give it a real brief (own plan search, a captain alternative every week, football findings may be HIGH, may challenge thresholds) or replace it with the code check and save the spend | §5: 2 decision changes in 18 reviews | Small directly | More revision loops | Plain improvement |
| 12 | Keep the hit gate | 7 refused hits averaged about −8 net | Avoids loss | — | No change |
| 13 | Trim analyst scope to realistic candidates; move the optimizer's pasting to code | §9 | Cost only | Missing an emerging player if the cut is crude | Plain improvement |

## What is unverified

- The leader's pace and the real gap (benchmark stream).
- All hindsight means: small, overlapping, selection-biased samples; no significance claimed.
- Counterfactual for the wildcard; the free-hit +10 is approximate.
- Whether the three late benchings were knowable before the deadline.
- Point estimates in §10 are judgement. No decision backtest exists.
- Worker tables were spot-checked against entry history, chips, commit times and the GW15/16 files, not re-derived in full.
