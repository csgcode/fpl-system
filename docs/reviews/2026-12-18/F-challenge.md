# Stream F — challenge of reports A–E (written 2026-12-18)

Method: read all five reports; four workers re-derived the numbers the biggest recommendations rest on (files under `/private/tmp/claude-501/s/935378556514/scratchpad/review/F/w1` … `w4`); I ran the gate checks myself (`F/shade.py`, `F/bt-k300.json`). Repo untouched. Verdict words: CONFIRMED = re-derived; PLAUSIBLE = reasoning holds, unchecked; WEAK = hindsight, small sample, selection or a missed confound; WRONG = the data says otherwise.

## 1. The short version

- The team is a sound expected-points side at top 1.7%. Since the wildcard it has scored like the top 100 once chips are removed (margin over the field +15.8 a round, GW8–15, both). The season deficit is a GW1–7 event.
- The three loudest recommendations do not survive checking: "add a second premium", "stop paying for the bench" and "remove the prior veto". The first two are contradicted by the top-100 data itself; the third targets a rule the owner already replaced on 30 Nov, and the replacement is the one part of the rule the data supports.
- The claim that predictions are "compressed" is wrong. Among likely starters, a one-point difference in EP is worth one point on the pitch (slope 0.98). The ~60 a round cap is what this model's information is worth, not a display artefact.
- The backtest gate really does pass a deliberately wrong change. Verified two ways.
- Summed, the reports' "expected effects" come to +4 to +7 points a round. That is the whole gap to the top 100. Most of them count the same GW1–7 points. A realistic total for everything worth doing is +1 to +2 a round, uncertain.

## 2. Verdicts

### Report A (forensics)

| Finding | Verdict | Why |
|---|---|---|
| Per-round points, rank, captain, bench tables | CONFIRMED | B's scrape and W2's reconciliation (3,015 of 3,015 manager-weeks) agree |
| 1. XI EP never above 60.4; one premium, rich bench is the structural cause of no 90+ weeks | cap CONFIRMED, cause WRONG | Top 100 and control hold 1.07 players at £10m+ and spend £21.2–21.6m on the bench; we hold 1.00 and spend £20.1m (W2, GW4–13, chip weeks out). 90+ weeks come from spread, not structure: at a 63 mean and SD 16, P(≥90) is about 4–7% a round |
| 2. Weak opening squad cost 40–70 | PLAUSIBLE, size WEAK | Deficit vs control in GW1–7 is real (−81 chip-neutral, z −3.6). The "+11 a round" yardstick is the wildcard squad in hindsight, and the report calls the +67 both an upper and a lower bound; ignoring the transfers the old squad would have made makes it an upper bound |
| 3. Bench points 168; "25–35 recoverable" | count CONFIRMED, estimate WEAK | The 20–30% share is a guess. Groups leave 149. Difference is 19 points in 15 rounds |
| 4. Captaincy EP-sound, loss is variance | CONFIRMED | D reproduces: EP top-1 88, price top-1 86 |
| 5. Triple Captain −11 vs best week | WEAK | One event, hindsight. The real defect is no chip-window view (backlog row 99) |
| 6. GW5 move never sent, +13 | CONFIRMED, already fixed | Collector and executor both run `auth-check` now (W4 item 10) |
| 7. Defender over-prediction GW11–15 | WEAK | −0.34 (SE 0.22) in my re-run; one slice picked from many after the fact |
| 8. Early-substitution misses −32.7 | PLAUSIBLE | Not re-derived; C says C19 rests on a misread |
| 9. Promoted-club attack under-predicted | PLAUSIBLE | Not re-derived |
| 10. Prior veto cost +18 (Calafiori→Silva) | WEAK | That move was also under the bar; see C below |
| Rejections "net correct" | CONFIRMED | W1: the weeks where the veto alone changed the decision net about −4 |

### Report B (top 100 and control)

| Finding | Verdict | Why |
|---|---|---|
| Totals, per-GW gaps, decomposition −56.7 vs control | CONFIRMED | W2 reproduced the −25.5 players figure exactly |
| "Whole deficit built in GW1–7, then we beat both groups" | WEAK as stated | Chip timing inflates both halves: groups' chips sit in GW1–7, ours in GW8–14. Chip-neutral vs control: −81 (GW1–7), +57 (GW8–14), −26 (GW15). The post-wildcard lead is one week: GW8 alone is +41.5; GW9–15 is −10.6 vs control and −35.8 vs top 100. GW8–15 is not distinguishable from zero (t +0.55) |
| Survivorship makes the groups look front-loaded | checked, small | Chip-neutral, the control's margin is only ~1 a round bigger in GW1–7 |
| "305 points missed from breakout players" | WRONG as a size | List chosen from season top scorers. The symmetric count is about −25 to −37 for the season: −67 in GW1–7, +42 in GW8–15 |
| Late wildcard cost −35 / −23 | WEAK | Same GW5–7 points as the line above; one week of the delay was the owner's own veto |
| Captaincy −15 vs control | WEAK | −8 is one Triple Captain week; the rest is three weeks |
| "XI that never needs the bench" −17 | WEAK | 1 auto-sub vs 3.6. Whose starters miss games is mostly luck; no evidence the groups plan it |
| One premium, bench money | WRONG as a difference | See A1 |
| £6m less on midfield in the XI, more on DEF (+£2.5m) and FWD (+£3m) | CONFIRMED, effect unknown | Real and steady (1.25 SD). No evidence it costs points: our defenders were our best picks, and £9m+ midfielders were over-predicted by 1.5 a line this season (n 28) |
| 31% template vs 60% | CONFIRMED | Means we already carry more spread than the top 100 |

### Report C (process)

| Finding | Verdict | Why |
|---|---|---|
| §1 best-XI cap 59.5 predicted, 61.7 scored | CONFIRMED (62.2 on my worker's pool) | And GW3–15, the code-predicted rounds: 59.7 predicted, 59.6 scored |
| "The ceiling is the model's ability to tell a 10 from a 4" | PLAUSIBLE | Slope ~1 means no rescaling helps; only new information does |
| Move gain vs outcome r = 0.22; third decimals are noise | PLAUSIBLE | Fits W1: the blend beats random swaps (median 88th percentile) but 0.03–0.2 margins carry nothing |
| Prior-only test "wrong more often than right; remove" (25 of 37, +6.5) | WRONG | Arithmetic reproduces, inference fails. 30 of 37 were also under the bar; Silva is the buy in 13. The veto alone stopped 6 moves in 3 weeks; taking them nets about −4. And the rule is no longer in force: since GW13 the test is blend + prior ≥ 0 (owner's choice, 30 Nov). That form separates sharply: moves failing it netted −0.1 (n 18), moves with a mildly negative prior that pass it +12.2 (n 20), p ≈ 0.001 |
| Bar too high when transfers are banked (4 of 5, +10.6) | WEAK | n 5, three sold players. Random affordable swaps for those same players were 68% positive, mean +6.6. Moves above the bar beat moves below it by +5.6 (p 0.06): the bar is doing its job |
| "Other blocks" 7 of 10 positive | WEAK | Five are one-transfer alternatives to a move that was made and scored +20 |
| Made moves 7 of 8 positive | CONFIRMED, n 8 | Median 83rd percentile against random swaps |
| Hit gate right | PLAUSIBLE | n 7 |
| Band-low "three uses, three losses, one-sided" | WEAK / partly WRONG | n 3. It is netted on both sides of a move and can raise a gain (W4 item 5). It prices only the low end of the band, which is true |
| Per-move rule cannot pass a plan where one sale funds two buys | CONFIRMED | Backlog rows 140, 141 open; linked pairs are printed, never graded. E.Le Fée dead on the bench GW13–16 is the live cost |
| No chip plan beyond six weeks; no Triple Captain reading in code | CONFIRMED | W4 items 4, 7 (row 99 open) |
| Retro: no correction since GW7; four code corrections unshipped; never judges decisions | CONFIRMED | W4 item 8; row 106 open |
| Only the FPL API is read; run is ~22h before the deadline | CONFIRMED | W4 items 11, 12 |
| Free-transfer forecast wrong after chip weeks | CONFIRMED, already fixed | Commit dd4f6ed |
| Red-team changed 2 decisions in 18 reviews | PLAUSIBLE | Not re-derived |
| §10 effect sizes (+0.5–1, +1–2 a week, 15–30) | WEAK | Labelled judgement; they overlap and sum to more than the gap |

### Report D (model)

| Finding | Verdict | Why |
|---|---|---|
| EP beats every simple baseline | PLAUSIBLE | Not re-run; consistent with W1 and W3 |
| "Top-50 spread 0.50 vs 3.64 actual, so the model treats them as interchangeable" | WRONG | Outcome spread is mostly match noise. Calibration slope: 0.98 for p_start ≥ 0.8 (CI 0.74–1.22); 0.78 in the top 50 (CI 0.25–1.31). Deciles line up (decile 10: EP 4.81, actual 4.74). If anything the top is slightly over-spread |
| Likely-starter rank correlation 0.19; top-15 MID slope about 0 | CONFIRMED (top-15 MID −0.19, SE 0.65) | The honest weak spot: the model cannot order the best midfielders |
| "Reacts 4.2 rounds late to breakouts" | WEAK | Breakouts are picked in hindsight. On new entrants to a position top 10, EP has the fewest false alarms (64% vs 70% ep_next, 73% form) and the most points over the next four rounds (15.0 vs 14.1, 13.6). Faster is not better |
| 69 injured lines with p_start > 0 | CONFIRMED, small | 39.3 EP for 10 points, none started. One was in our 15; six had p_start ≥ 0.5. Spec says set 0; no code rule enforces it (W4 item 14) |
| Rate overrides help MAE only by predicting low | PLAUSIBLE | Fits the gate finding |
| Gate passes a deliberately wrong change | CONFIRMED | (1) DefCon × 0.6 recomputed from D's per-line file: ΔMAE −0.0121, CI [−0.0146, −0.0096], 13 of 13, bias +0.189 → +0.236 (limit 0.239), every position ≤ 0: passes all five rules; MSE worse (+0.0068). (2) My own placebo from the ledgers: multiply every prediction by 0.975. ΔMAE −0.0119, 13 of 13, bias within slack: passes all five; MSE worse. CLI baseline matches (n 5,981, MAE 1.529, blend_k 300 −0.0026, 11 of 13) |
| Round 13 refuses the drift check | CONFIRMED | Ran it. The decision-time copy is in `data/raw/gw13/.archive/` and in commit 7e639b7 |
| Bonus constant per start; penalty order unused in EP; mean-only downstream | CONFIRMED | W4 items 2–4 |
| "Turn on effective minutes + prior shrink 900" | WEAK | ΔMSE −0.0108 on 6.018 (0.2%); top-50 CI includes 0; D's own table says no knob moves the ranking (Spearman changes < 0.01, top-11 points within noise). Prior shrink is a hardcoded constant, not a config field |
| Base goal rate 6.3% low | PLAUSIBLE | Unverified by D and by me |
| Half-life 3 neutral | PLAUSIBLE | Owner override; leave |

### Report E (external)

| Finding | Verdict | Why |
|---|---|---|
| Solver settings (free-transfer value 1.5–1.75 flat, or 2.0 / 1.6 / 1.3 / 1.1 by transfers held) | PLAUSIBLE | Primary pages read by E; not re-fetched (no network here) |
| No published measure of a multi-period solver against a threshold rule | PLAUSIBLE | Absence claim |
| Top-100-by-skill managers reach the top 10k ~58% of the time | PLAUSIBLE | Single 2021 source |
| "Elite pace 62–64 a round" | WEAK for this season | This season's rank-10k pace is 66.8 gross |
| No double or blank before mid-March | PLAUSIBLE | Forecast dated 9 Nov |
| AI teams lose on captaincy and bench | WEAK | Seven teams, eight rounds |

Counts: CONFIRMED 21 · PLAUSIBLE 14 · WEAK 17 · WRONG 5 (one row can carry two words; counted by its lead word).

## 3. The questions

**Is the ~60 cap real or a compression artefact?** Real. Compression would show as a slope above 1; it is 0.98 among likely starters and below 1 at the top. Stretching the predictions changes no ranking and no decision. The cap moves only with information the model lacks (who takes penalties, fixture-dependent bonus, late team news). Second premium / thinner bench: no evidence it raises points. The groups do not do it; a premium plus a £4.5–5.0m starter scored 8.39 a round against 8.45 for two £7.0–8.9m players (difference −0.07, SE 1.6); the second premium on offer, B.Fernandes, returned 3.64 against 5.51 predicted. It changes shape only.

**How much of the proposal list addresses a live problem?** The GW1–7 deficit (−81 of the −50 chip-neutral season gap vs control) is not live: prior weight for a regular has fallen from ~62% at GW4 to ~31% now, the sign veto is gone, the bar is 1.5. But "the wildcard fixed it" is also too strong: GW9–15 is −11 vs control, flat within noise. Live problems: plans that need a funding sale (row 141), no chip-window view for set 2, a run 22 hours before the deadline with no team news, a gate that cannot judge anything, a retro that cannot judge decisions. The same early-season problem returns next August unless written down.

**One cause or several?** One: last season's rates dominated in GW1–8, through three doors (prior weight in EP, the sign veto, the 2.0 bar and a wildcard gated on the same numbers). The calendar and the 30 Nov changes closed most of it. No single change is worth making now for it: general faster adaptation makes the top 50 worse (blend_k 300 wins 2 of 13 rounds there) and chases more false alarms. The narrow residue is players whose prior says nothing (new starters, role changes): the history-scaled blend already built and switched off, to be judged at GW19 under a repaired gate. For next season: a written GW1–6 policy (wildcard window GW4–6, prior weight) decided in the summer.

**Removing the prior test and lowering the bar: base rate and owner preference.** Prior test: fails as argued above; keep blend + prior ≥ 0. It does not conflict with "current season over prior": the owner chose this exact form over a veto, and the blend is already season-led. Bar by transfers held: evidence does not survive (n 5, at the base rate). It is not an expiry-driven move, so it does not break that preference, but the owner already asked for a −0.25 on this factor, was shown no evidence, and set it to 0 with "every adjustment needs evidence". C brings none new. The only fresh argument is E's solver convention (a fourth or fifth banked transfer is worth 1.1–1.3, not 1.5), which is practice, not data, and supports about −0.2 to −0.4, not "near zero".

**The gate.** Verified. What it should measure: squared error of the mean (the quantity every downstream sum uses), reported on the whole pool and judged on a slice fixed before the match (each round's top 50 by baseline EP, or p_start ≥ 0.8 and price ≥ £6.5m), with the paired clustered CI replacing the "win M−1 of M rounds" rule, and a bias rule that forbids moving away from zero. How not to build a gate that passes what is preferred: (1) freeze metric, slice and thresholds in a commit before any candidate is run on it; (2) the gate must first fail placebo changes: every prediction × 0.9 and × 1.1, DefCon × 0.6, and added random noise; a gate that passes any of them is not adopted; (3) candidates named in advance (the manifest already does this); (4) rounds 16–19 are not looked at until the frozen gate runs at GW19; (5) keep MAE as a printed column so the change in verdicts is visible. Expect an honest squared-error gate to pass almost nothing on 13–17 rounds: hauls dominate the variance. That is the true state of the evidence, and the override file remains the owner's route.

**Multi-period solver?** Not justified. Prediction is the binding limit: single-move gains correlate 0.22 with outcomes, the optimiser and reviewer argue over margins the model cannot resolve, and no published figure shows a solver beating a threshold rule over a season. The one measured optimiser defect is narrow (two- and three-move plans with a funding sale); enumerating those plans in `objective` fixes it at a fraction of the cost.

**Honest target, and what variance buys.** Rank 1 is not reachable by any policy: the leader is 154 ahead with 23 rounds left. Top 10k is 56 points ahead and its pace this season is ~67 a round; our weekly gap to that group has an SD of ~19, so 23 rounds carry an SD of ~90. With no edge over the control that is roughly a 15–25% chance of top 10k (rough: the cut-off itself drifts up); each +1 a round of real edge adds about 8–10 percentage points. Deliberate variance: raising spread by 10% moves that chance by about 2 points; paying 1 point a round for it loses about 5. We already field 31% template against the groups' 60%, so the spread is there. Target: finish inside the top 50k, stretch top 10k; weekly measure = margin over the round average (now +10.4; +15.8 since GW8, equal to the top 100 chip-neutral). "Mostly 60+" is met in 8 of 15 rounds; the rank-10k group manages 9.1. "A few 90+": the rank-10k group has 1.9 in 15 rounds, nearly all in rounds where the average was 69+ or a chip was played; expect about one more for us before May, without any change.

## 4. Double counting to strike

The GW1–7 points appear as A2 (40–70), B's breakouts (−94 / −43) and late wildcard (−35 / −23), C's veto and delay costs, and D's lag (37–59 per player). They are one quantity: about −67 vs control in players fielded, by B's exact split, and −81 with captain and bench. The bench appears as A3, B4 (auto-subs) and C9. The Triple Captain appears in A5, B2 and C3.

## 5. Actions

### (a) Plain fixes — no owner call

| # | Item | Evidence | Effect | Effort | Risk |
|---|---|---|---|---|---|
| a1 | Restore gw13's decision-time bootstrap from `.archive` / commit 7e639b7; make the send-time save stop replacing the decision copy | CONFIRMED | Unblocks every gate run on rounds ≥ 13 | S | Record correction commit needed; gw16's decision copy sits only in the git-ignored archive |
| a2 | `ep` validation: refuse or warn on p_start > 0 for status i/s/u/n or 0% chance unless `back_gw` says he is back | CONFIRMED | Small (39 EP of fiction in 13 rounds, one squad row) | S, with tests | A returning player wrongly zeroed; the back_gw exception covers it |
| a3 | Ship or delete corrections C10, C13, C17, C19; close C2/C8 "revisit" notes | CONFIRMED stale | Hygiene | S | None |
| a4 | Calibrate prints the per-round and per-position bias series (rows 101, 108) and the decision table of made / rejected moves (row 106), with the random-swap base rate from `F/w1/check.py` beside it | CONFIRMED gap | Makes groups (b) and (c) measurable | M | None; read-only reporting |
| a5 | Write the GW1–6 policy question into the backlog for the summer | reasoning | Next season | S | None |

### (b) Through a test or the gate first

| # | Item | Test | Evidence | Expected effect | Effort | Risk |
|---|---|---|---|---|---|---|
| b1 | Re-base the gate as in §3 | Placebo suite must fail; freeze before GW19 | CONFIRMED defect | Indirect; stops a wrong change shipping | M | Passes nothing for a while |
| b2 | Grade two- and three-move plans with a funding sale as one plan | Replay GW8–16 decisions: count plans that newly pass and their realised in-minus-out against the random-swap base rate; unit tests on rows 140, 141 | CONFIRMED defect, effect unmeasured | Perhaps +0.3–0.5 a round; low confidence | M | More moves on thin margins; keep the bar and blend + prior ≥ 0 on the plan total |
| b3 | Chip-window view for set 2: Triple Captain and Bench Boost readings across GW20–38 fixtures as they are announced | Unit tests; dry run on set 1 (would it have named GW2/3/7?) | CONFIRMED gap | 5–15 over the half-season; low confidence | M | Doubles announced late |
| b4 | Penalty-taker term and fixture-dependent bonus, each a config field, off | Frozen gate at GW19; watch top-15 MID slope | PLAUSIBLE; aimed at the one confirmed weak spot | Unknown | M each | Penalty xG not separable in stored data |
| b5 | History-scaled blend (built, off) and effective minutes | Frozen gate at GW19 | WEAK so far | ~0 on current evidence | S | None while off |

### (c) Owner decisions

1. **Objective.** Either keep maximising expected points with "top 50k, stretch top 10k" as the stated target, or deliberately add spread to chase a higher finish. Recommend the first. Cost of the first: rank 1 is given up in words (it is already gone in fact). Cost of the second: about 1 point a round for about +2 points of top-10k chance, net negative.
2. **Late pass with team news.** Either add a short second pass a few hours before each deadline (flags, in-session web search for press-conference team news, captain and bench only), or keep one run ~22 hours out on the FPL API alone. Recommend adding it, starting GW17: three deadlines in seven days is when rotation bites. Cost of adding: a session near each deadline and a second source to trust. Cost of not: unmeasured; three benchings passed the gate clean this season.
3. **Bar when transfers are banked.** Either keep the flat 1.5 until the decision table (a4) shows evidence, or adopt the solver convention now (about 1.3 at four held, 1.1–1.2 at five). Recommend keeping it flat: the data on hand says the bar discriminates, and b2 removes the reason transfers pile up. Cost of keeping: possibly a few unused transfers. Cost of adopting: reverses the owner's own evidence rule on a sample of five.
4. **Gate change.** Either approve replacing the five MAE rules with the frozen squared-error gate before the GW19 run, or keep the current gate. Recommend approving. Cost of approving: fewer passes, more decisions left to explicit override. Cost of keeping: the next change to pass may be one that only shades predictions down.

### Do NOT do, despite a report recommending it

- Add a second £10m+ player or strip the bench (A top-change 2, C9).
- Remove the blend + prior ≥ 0 condition (C3).
- Drop the bar to near zero at three or more transfers held (C4).
- Lower blend_k or otherwise speed up adaptation across the board (D4 as worded).
- Any ownership or template term in EP, the bar or captaincy; differential captains (B notes, C6 second half). Conflicts with the standing preference and buys nothing at this rank gap.
- Build the multi-period solver now (E's list, phase 2).
- Drop the band-low drop on three events (C5). Tally it in a4 instead.
- Change Triple Captain policy on one +2 week (A top-change 3); b3 is the fix.
- Act on the GW11–15 defender slice (A7) or the early-substitution total (A8) before a4 shows a series.
- Paid data feeds (E §5).

## 6. Timing

Before the GW17 deadline (26 Dec 11:00 UTC): owner decision 2 (late pass), because GW17–19 fall inside seven days; a2 if a build session is free (small, tested, lands between cycles). Before the GW19 gate run (~1 Jan): a1, b1 and owner decision 4. Before GW20 (5 Jan, set 2 opens): b3. Everything else can wait; none of it is worth disturbing a cycle for.

## 7. Not checked

- E's sources (no network). D's club blind spots, base goal rate, bonus conditional means and the mechanical p_start comparison. A's early-substitution and promoted-club figures. C's red-team grading and the −8 on refused hits.
- Whether the three late benchings were knowable before the deadline.
- The top-10k probability is a back-of-envelope normal estimate, not a simulation.
- W3 left tables and scripts, no prose report; I read its outputs directly.
