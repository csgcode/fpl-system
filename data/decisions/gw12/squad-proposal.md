# GW12 Squad Proposal (2026/27)

First optimizer run of the GW12 cycle. Deadline 2026-11-27T18:30:00Z. Squad
from the STATE block of data/decisions/gw11/final.md; analysis files built by
model 64ad9c9c.

| Item | Decision |
|---|---|
| Transfers | none: no move passes the transfer rule; free transfer banked, 4 at the GW13 deadline |
| Chip | **Bench Boost (`chip: bboost`)**: GW12 is the best scored week for it (bench EP 15.539) |
| Captain / vice | Isak (C) 4.925, Haaland (V) 4.844 |
| XI | 5-3-2: Trafford; Justin, De Cuyper, Gabriel, Hill, Van Hecke; Mbeumo, Tavernier, E.Le Fée; Isak, Haaland |
| Bench | Kinsky; Gomez, Barry, Barnes |
| Predicted GW12 | 70.927 for all 15 with the captain doubled (XI part 55.195, bench part 15.732) |
| Money | bank 0.5, team_value 99.9 (selling-price sum 99.4 + bank 0.5, equal to the live `my-team` budget relayed at 13:29 UTC) |

## Money and free transfers (live account, relayed)

`auth-check` failed at 13:15 UTC and passed at 13:29 UTC on 2026-11-27. The
orchestrator then relayed the authenticated read: 3 free transfers,
selling-price sum 99.4, bank 0.5, budget 99.9. The optimizer never runs
`my-team`, so the per-player `--sell` list is a reconstruction: purchase
prices on record (GW11 proposal, GW11 executor record for De Cuyper) and the
half-rise rule against the gw12 bootstrap.

| Player | Bought | Now | Sell |
|---|---|---|---|
| Haaland | 15.5 | 15.7 | 15.6 |
| Isak | 9.0 | 9.4 | 9.2 |
| Gabriel | 8.0 | 8.1 | 8.0 |
| Mbeumo | 8.0 | 7.8 | 7.8 |
| Tavernier | 6.0 | 6.8 | 6.4 |
| Barnes | 6.1 | 6.0 | 6.0 |
| E.Le Fée | 5.7 | 5.7 | 5.7 |
| Barry | 5.5 | 5.7 | 5.6 |
| Hill | 5.5 | 5.7 | 5.6 |
| De Cuyper | 5.5 | 5.6 | 5.5 |
| Van Hecke | 4.9 | 5.2 | 5.0 |
| Gomez | 5.0 | 5.1 | 5.0 |
| Trafford | 5.0 | 5.1 | 5.0 |
| Justin | 4.5 | 4.5 | 4.5 |
| Kinsky | 4.5 | 4.5 | 4.5 |

The list sums to 99.4 and, with bank 0.5, to 99.9: both equal the relayed
figures, so `sell basis: relayed` holds for the totals (99.6 was relayed a
week ago; the rise is Isak, Tavernier, Hill and Kinsky each gaining 0.1 of
selling price, less Mbeumo's fall). Single rows could each be off by 0.1
while the sum matches; no player is sold, so no decision below depends on
one.

`--sell 411:15.6,379:9.2,4:8.0,427:7.8,68:6.4,453:6.0,115:5.5,542:5.7,249:5.6,60:5.6,112:5.0,127:5.0,385:5.0,332:4.5,496:4.5 --bank 0.5 --free-transfers 3`

## Verification — objective (verbatim)

`uv run python -m fpl objective --gw 12 --sell <list above> --bank 0.5 --free-transfers 3 --top 40`
(rows 11–40 cut: 11–36 are Kinsky → another goalkeeper at −0.126 / −0.174,
37 Hill → Silva −0.134 / −2.309, 38 De Cuyper → Muharemović −0.309 / −0.758,
39 Justin → Elvedi −0.343 / −1.472, 40 Barnes → McAtee −0.366 / +0.701):

```
objective gw12 — horizon GW12–GW17; squad from data/decisions/gw11/final.md
sell basis: relayed (Σ sell 99.4 + bank 0.5 = 99.9)
baseline: blend 344.452 prior 334.208
legal single moves: 1729 (pool 433); top 40 by blend:
  1 | Barnes → Groß | +1.012 | -2.021 | bank 0.2 | p4₃ - | ret5 3/5 | fails (prior sign flip)
  2 | Van Hecke → Silva | +0.337 | -1.136 | bank 0.4 | p4₃ - | ret5 4/5 | fails (prior sign flip)
  3 | Kinsky → Tzolakis | +0.244 | -0.174 | bank 0.3 | p4₃ 0.45 | ret5 2/5 | fails (prior sign flip)
  4 | De Cuyper → Silva | +0.228 | -0.841 | bank 0.9 | p4₃ - | ret5 4/5 | fails (prior sign flip)
  5 | Barnes → Rayan | +0.172 | -1.814 | bank 0.2 | p4₃ - | ret5 1/5 | fails (prior sign flip)
  6 | Mbeumo → Gibbs-White | +0.129 | -0.858 | bank 0.5 | p4₃ - | ret5 1/5 | fails (prior sign flip)
  7 | Kinsky → Sels | -0.074 | -0.027 | bank 0.0 | p4₃ 0.31 | ret5 0/5 | fails (prior sign flip)
  8 | Kinsky → Arrizabalaga | -0.126 | -0.174 | bank 0.1 | p4₃ 0.10 | ret5 0/5 | fails (prior sign flip)
  9 | Kinsky → Meslier | -0.126 | -0.174 | bank 0.1 | p4₃ 0.01 | ret5 0/5 | fails (prior sign flip)
  10 | Kinsky → Martinez | -0.126 | -0.174 | bank 0.1 | p4₃ 0.32 | ret5 1/5 | fails (prior sign flip)
plan: none — blend +0.000 prior +0.000; bank 0.5; transfers 0 (free 3, hits 0); FT next 4
after plan, best single: Barnes → Groß +1.012 / -2.021 — fails (prior sign flip)
reference (greedy): bank — no move passes its gate
tie-break move: none within 0.5
verdict: none — pass --moves OUT:IN,... (or --moves none to bank) to grade a plan
GW12 XI 4-3-3 55.388: Trafford, Justin, De Cuyper, Gabriel, Hill, Mbeumo, Tavernier, E.Le Fée, Isak, Haaland, Barry; captain top 5: Isak 4.925 0.93, Haaland 4.844 0.94, Justin 4.820 0.95, De Cuyper 4.718 0.95, Mbeumo 4.703 0.93
boundary pairs within 0.25: Gabriel 4.419 (DefCon 0.175) | Gomez 4.304 (0.105) ; Gabriel 4.419 (DefCon 0.175) | Van Hecke 4.239 (0.164) ; Hill 4.357 (DefCon 0.271) | Gomez 4.304 (0.105) ; Hill 4.357 (DefCon 0.271) | Van Hecke 4.239 (0.164) ; E.Le Fée 4.528 (DefCon 0.069) | Gomez 4.304 (0.105) ; Barry 4.432 (DefCon 0.006) | Gomez 4.304 (0.105) ; Barry 4.432 (DefCon 0.006) | Van Hecke 4.239 (0.164)
bench: Kinsky 3.290, Gomez 4.304, Van Hecke 4.239, Barnes 3.706
```

Graded with `--moves none`:

```
plan: none — blend +0.000 prior +0.000; bank 0.5; transfers 0 (free 3, hits 0); FT next 4
after plan, best single: Barnes → Groß +1.012 / -2.021 — fails (prior sign flip)
reference (greedy): bank — no move passes its gate
tie-break move: none within 0.5
tie-break: none in band
verdict: PASS
```

## Step 1 — budget skeleton

Weekly cycle; the skeleton is the GW8 wildcard squad. Two slots above £9m,
each tested with `--moves`:

| Premium | Split tested | blend | prior | Verdict |
|---|---|---|---|---|
| Haaland (sell 15.6, EP6 35.11, pool #1 FWD) | Haaland → N.Jackson | −14.068 | −13.474 | FAIL |
| Isak (sell 9.2, EP6 29.91, pool #2 FWD) | Isak → Calvert-Lewin | −3.592 | −2.727 | FAIL |
| Isak, with the money spent | Isak → Calvert-Lewin, Barnes → Gibbs-White | −0.685 | −1.820 | FAIL (legs −3.573 / −2.727 and +2.907 / +0.907) |

Neither premium is challenged. B.Fernandes (11.6, EP6 30.41, GW12 p_start
0.72, share-check flagged) is not affordable without selling Isak or Haaland.
Bank 0.5, at the ≤ 0.5 limit.

## Step 2 — XI fill by raw EP

`objective`'s GW12 XI is 4-3-3, 55.388 with the captain doubled. Club counts:
BHA 2, BOU 2, LEE 2, TOT 2; ARS, MUN, MCI, LIV, SUN, NEW, EVE 1 each.

XI/bench boundary (C20). `objective` prints seven pairs inside 0.25. Gabriel
(share 0.175) and Hill (0.271) hold a higher DefCon share than Gomez (0.105)
and Van Hecke (0.164), so they start. Barry 4.432 has a share of 0.006
against Van Hecke 4.239 at 0.164 (gap 0.193): C20 starts Van Hecke. E.Le Fée
4.528 (0.069) v Gomez 4.304 (0.105) is the widest gap in the band (0.224)
with the two shares 0.036 apart; E.Le Fée keeps the place on EP. Result:
5-3-2, XI EP 55.195 with the captain doubled (55.388 − 0.193). Under Bench
Boost all 15 score, so the boundary costs nothing this week; it matters only
if the chip is not applied.

## Step 3 — bench

One playing goalkeeper (Trafford, EP6 22.79, pool #1) with a £4.5m
non-rotating backup (Kinsky, 19.89); best Kinsky sale is → Tzolakis +0.244 /
−0.174, fails. Outfield bench by GW12 EP: Barry 4.432, Gomez 4.304, Barnes
3.706. Barry v Gomez is inside C8's 0.25 band (0.128); Gomez has the higher
DefCon share (0.105 v 0.006), so Gomez sits first. All four bench players
are at p_start 0.94–0.95.

## Step 4 — swap pass (audit trail)

Legal single moves: 1729 (pool 433); top 10 in the verbatim block. No single
passes the free gate: six are positive on blend and every one of them flips
sign on prior-only (C14). `tie-break move: none within 0.5`; no
`tie-break group:` line is printed because no move passes.

Plans graded with `--moves`:

| Plan | blend | prior | Verdict |
|---|---|---|---|
| none (bank) | +0.000 | +0.000 | PASS |
| Barnes → Groß | +1.012 | −2.021 | FAIL (prior sign flip) |
| Mbeumo → Gibbs-White | +0.129 | −0.858 | FAIL (prior sign flip) |
| Isak → Calvert-Lewin | −3.592 | −2.727 | FAIL |
| Haaland → N.Jackson | −14.068 | −13.474 | FAIL |
| Isak → Calvert-Lewin, Barnes → Gibbs-White | −0.685 | −1.820 | FAIL (Isak leg −3.573 / −2.727) |

Barnes → Gibbs-White is +2.907 / +0.907 as a marginal but needs 1.8 against a
bank of 0.5; the only funding leg tested loses more than it buys. No hit is
in range: a paid move needs +6.0 gross.

No open suggestion names a move. Fixture swings from GW15 (MCI, ARS, BRE, BHA
easier; BOU, AVL, MUN harder) are inside the six-week totals already; with 4
free transfers at GW13 and 5 at GW14 (the cap), GW13's check of those swings
is the point to spend them.

Analyst escalations:

| Item | Effect on this proposal |
|---|---|
| C12, LEE v COV (H) P(CS) 0.43 ± | See the C12 check below. Both LEE players are held, not bought. |
| Share-check flags (Osula, Kostoulas, Marmoush, McAtee) | None owned or bought. |
| B.Fernandes illness, p_start 0.72 | Not owned, not affordable. |
| Mbeumo off at 21' in round 11, unflagged (C19) | Held at p_start 0.93; Mbeumo → Gibbs-White +0.129 / −0.858 fails. Not captained. |
| Raya, Tarkowski, Costinha | None owned. |

### C12 check — LEE v COV in GW12

players-*.json hold six-week term totals only, so the GW12 terms are derived:
clean-sheet term = P(CS) × 4 × p_start = 0.43 × 4 × 0.95 = 1.634 for both
(the six-week total 7.18 × 0.43 / 1.89 gives the same figure).

| Player | GW12 EP | COV clean-sheet term | Next defensive term (six-week total / 6) | Largest term of any kind |
|---|---|---|---|---|
| Trafford | 4.106 | 1.634 | saves 0.73 | appearance 1.90 |
| Justin | 4.820 | 1.634 | DefCon 0.68 | appearance 1.90 |

**Result: the check fails as worded.** The COV clean sheet is the largest
defensive term for both players in GW12, and 0.43 is also the highest of
LEE's six clean-sheet rows in the window. It is not the largest term of any
kind (appearance is). With the ±15pp band the term runs 1.06 to 2.20, so
each GW12 figure carries ±0.57.

What rests on it: no transfer (both were already owned and no LEE player is
bought). Trafford over Kinsky holds at the low end of the band (3.54 v 3.29).
Justin at the low end (4.25) would drop into the boundary group with Gomez
and Van Hecke; under Bench Boost all 15 score, so the order does not matter.
Justin is third in the captain ranking and is not captain or vice.

## Squad

Price = selling price (table above); EP6 = `ep_total6`; GW12 = `ep_gw[0]`;
p = `p_start_gw[0]`.

| Pos | Player | Club | Price | p GW12 | GW12 EP | EP6 | Role |
|---|---|---|---|---|---|---|---|
| GKP | Trafford | LEE | 5.0 | 0.95 | 4.106 | 22.79 | XI |
| GKP | Kinsky | TOT | 4.5 | 0.95 | 3.290 | 19.89 | bench 12 |
| DEF | Justin | LEE | 4.5 | 0.95 | 4.820 | 24.85 | XI |
| DEF | De Cuyper | BHA | 5.5 | 0.95 | 4.718 | 25.05 | XI |
| DEF | Gabriel | ARS | 8.0 | 0.95 | 4.419 | 28.40 | XI |
| DEF | Hill | BOU | 5.6 | 0.95 | 4.357 | 26.73 | XI |
| DEF | Van Hecke | TOT | 5.0 | 0.95 | 4.239 | 25.69 | XI |
| MID | Mbeumo | MUN | 7.8 | 0.93 | 4.703 | 27.31 | XI |
| MID | Tavernier | BOU | 6.4 | 0.95 | 4.611 | 28.51 | XI |
| MID | E.Le Fée | SUN | 5.7 | 0.95 | 4.528 | 27.79 | XI |
| MID | Gomez | BHA | 5.0 | 0.95 | 4.304 | 24.16 | bench 13 |
| MID | Barnes | NEW | 6.0 | 0.95 | 3.706 | 23.68 | bench 15 |
| FWD | Isak | LIV | 9.2 | 0.93 | 4.925 | 29.91 | XI, captain |
| FWD | Haaland | MCI | 15.6 | 0.94 | 4.844 | 35.11 | XI, vice |
| FWD | Barry | EVE | 5.6 | 0.94 | 4.432 | 27.09 | bench 14 |

Objective: 344.452 blend / 334.208 prior-only (baseline; no move).

## Starting XI — 5-3-2

Trafford; Justin, De Cuyper, Gabriel, Hill, Van Hecke; Mbeumo, Tavernier,
E.Le Fée; Isak (C), Haaland (V). XI EP 55.195 with the captain doubled.

## Captaincy

Top 5 among the XI by single-GW EP (`objective`'s captain line):

| # | Player | GW12 EP | p_start_gw[0] | Gap to #1 |
|---|---|---|---|---|
| 1 | Isak | 4.925 | 0.93 | — |
| 2 | Haaland | 4.844 | 0.94 | 0.081 |
| 3 | Justin | 4.820 | 0.95 | 0.105 |
| 4 | De Cuyper | 4.718 | 0.95 | 0.207 |
| 5 | Mbeumo | 4.703 | 0.93 | 0.222 |

All five are inside 0.5 and all at p_start ≥ 0.85, so the spec's tie-break
does not separate them and the tie is open to S8 (steadier record). Isak v
Haaland: ret5 4/5 v 2/5, GW12 P(≥4) 0.432 v 0.391, fixture EVE (A) λ 1.58 v
ARS (A) λ 1.23; Haaland has the LOW tag, Isak MED. Two of three S8 measures
and the EP agree: **captain Isak**. Justin's 4.820 rests on the banded COV
row (±0.57), so he is passed over for the vice; **vice Haaland**. The field
is flat this week: the captain's edge over #2 is 0.081.

## Bench order

12 Kinsky (GK) · 13 Gomez 4.304 · 14 Barry 4.432 · 15 Barnes 3.706 (Step 3).

Bench check: none

## Transfers

None. One free transfer banked; 4 at the GW13 deadline.

Gate ids: 385,496,4,112,115,60,332,542,68,427,127,453,411,379,249

## Chips

Available (bootstrap `chips`, set 1): bboost GW1–19, freehit GW2–19.
Wildcard played GW8, 3xc GW9. One chip per gameweek. S11 asks for both
windows to be re-scored this cycle.

`objective` reads a free hit for GW N only and has no Bench Boost reading
(backlog, GW10 row). The table below is therefore arithmetic on `ep_gw` from
the players files, not an `objective` output: Bench Boost = the four players
left out of our best XI that week; Free Hit = the best one-week squad found
(budget 99.9, bench filled at the cheapest price per position, 3 per club)
minus our own XI with captain. The Free Hit column is indicative.

| GW | Own XI + captain | Bench (left out of the best XI) | Bench Boost gain | Free Hit gain (indicative) |
|---|---|---|---|---|
| 12 | 55.388 | Kinsky, Gomez, Van Hecke, Barnes | **15.539** | +1.178 |
| 13 | 55.968 | Trafford, De Cuyper, Gomez, Justin | 13.745 | +1.480 |
| 14 | 58.762 | Kinsky, Van Hecke, De Cuyper, Gomez | 14.478 | **+2.405** |
| 15 | 57.257 | Trafford, Hill, Tavernier, Justin | 14.859 | +1.541 |
| 16 | 60.773 | Kinsky, Van Hecke, Mbeumo, Barnes | 14.250 | +1.501 |
| 17 | 56.304 | Kinsky, De Cuyper, Gomez, Barnes | 14.818 | +1.090 |
| 18 | not scored | — | not scored | not scored |
| 19 | not scored | — | not scored | not scored |

GW18 and GW19 are outside the six-week EP horizon. data/raw/gw12/fixtures.json
shows 10 matches and 20 clubs in every round GW12–19: no blank, no double,
nothing unscheduled.

**Bench Boost: play it now.** GW12 is the highest of the six scored weeks
(15.539; next GW15 14.859, a 0.68 gap). All four bench players are at p_start
0.94–0.95 with no flag. Nothing later offers more: there is no double to wait
for, GW13–14 and GW18–19 sit in short-turnaround runs (deadlines 1 and 5
Dec, 29 Dec and 1 Jan) where rotation is more likely,
and a chip held to GW19 can only be lost to an injury on the bench. The gap
to the other weeks is small, so this is a choice between near-equal weeks
settled by taking the certain one. The spec sets no gate for this chip; the
decision rests on the table above and is for the red-team to challenge.

**Free Hit: not played.** Graded for GW12 with
`objective --chip freehit --moves 4:334,453:480,127:124`:

```
plan: Gabriel → Muharemović, Barnes → Gibbs-White, Gomez → Groß — blend +1.178 prior +0.544; bank 0.2; transfers 3 under freehit (FT unchanged (3)); chip gate: ≥ 6.0 over the greedy plan
verdict: FAIL: freehit fails the chip gate: +1.178 / +0.544 over the greedy plan (need blend ≥ 6.0, prior ≥ 0)
```

No scored week comes near the 6.0 gate: the squad already holds most of each
week's best players. The best window is GW14 (+2.405: Silva, B.Fernandes and
Calvert-Lewin for one week). On the present gate the Free Hit will expire
unused at GW19, when any positive gain would beat nothing. That is a rule
question for the user (backlog row appended), not one this proposal may
settle.

Provisional chip plan: bboost GW12 (played this week); freehit GW14 (best scored window, provisional, to be re-graded with `objective --chip freehit` that week).

## Rejected alternatives

| Alternative | Figure | Why not |
|---|---|---|
| Barnes → Groß | +1.012 / −2.021 | prior sign flip (C14); blend under 2.0 |
| Mbeumo → Gibbs-White | +0.129 / −0.858 | prior sign flip |
| Isak → Calvert-Lewin to fund Barnes → Gibbs-White | −0.685 / −1.820 | Isak leg −3.573 / −2.727 |
| Free Hit GW12 | +1.178 / +0.544 | chip gate 6.0 |
| Bench Boost held to GW15 or GW19 | 14.859 (GW15); GW19 not scored | 0.68 below GW12, with injury and rotation risk added |
| Haaland captain | 4.844 v 4.925 | lower EP at ARS (A); ret5 2/5 v 4/5 |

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
