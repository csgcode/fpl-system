# User suggestions

Non-binding steers from the user to the squad-optimizer: a transfer to
consider, a player to hold or avoid, a chip timing, a structure or target to
move toward. The optimizer weighs each row against expected points and may
follow, defer or reject it, or keep a long-horizon steer open as `standing`
and honour it every cycle. Every disposition carries an EP6 delta or the rule
the suggestion breaks; the hard constraints and transfer rule in CLAUDE.md
are never overridden; a row never drives a POST on its own — decisions still
flow through `picks:`.

The disposition ledger lives in `## Suggestions` of
data/decisions/gw{N}/final.md. A row here is considered every cycle until the
ledger closes it, and ignored after that.

## Writing a row

Append a row; never edit or delete one. To retract, append a row whose
Suggestion cell is exactly `withdraw S<n>`; it fires the cycle it is first
read, whatever its From/Until GW. Rows are read once per cycle, at the
squad-optimizer's first run; a row added after that waits for the next
gameweek. A cell must not contain `|`, a newline or a triple backtick. A
malformed row (wrong column count, reused S#) is listed as malformed and not
disposed; re-append it under a new S#.

| Column | Content |
|---|---|
| S# | id, next unused number; never reused |
| Date | ISO date the row was written; provenance only |
| From GW | first GW to consider; blank = the next deadline |
| Until GW | last GW to consider, inclusive; blank = open until the ledger closes it |
| Suggestion | one sentence; `withdraw S<n>` closes an earlier row |

The table must stay the last thing in this file so appends land in it.

## Rows

| S# | Date | From GW | Until GW | Suggestion |
|---|---|---|---|---|
| S1 | 2026-09-11 |  |  | Ndiaye and Anderson are a weak midfield pair: Anderson is a defensive mid with a low ceiling and Ndiaye may not get enough minutes in a stacked midfield; move long-term to players who consistently score big |
| S2 | 2026-09-11 |  |  | Aim for 65+ expected points per GW for the team as a long-term target |
| S3 | 2026-10-09 | 6 |  | Sell Ndiaye now even if the move falls below the usual EP threshold: he starts but returns little (xG 0.38, xA 0.58 over GW1-5; data/analysis/gw6/research-ndiaye.md) |
| S4 | 2026-10-09 | 6 |  | Sell Anderson now even if the move falls below the usual EP threshold: 15 points from 5 starts, no bonus, lowest points per £m among regular-starting MIDs at £5.5-8.5m (data/analysis/gw6/research-anderson.md) |
| S5 | 2026-10-09 | 6 |  | Sell Scott: thigh injury, out for at least GW6-12 (data/analysis/gw6/research-scott.md); put the funds into consistent high scorers |
| S6 | 2026-10-09 | 6 | 8 | Overhaul the squad toward consistent high scorers, aiming at 60 EP per GW (captain included) averaged over GW6-8; research puts the reachable figure near 57 with 3 free transfers and 59 with a GW6 wildcard, so get as close as possible and pick wildcard timing (GW6 or GW8) on the fresh EP (data/analysis/gw6/research-target.md) |
| S7 | 2026-10-09 | 7 |  | Plan to move away from players whose price is falling (currently Richards, Mbeumo, Ndiaye, Thiago, Anderson, Shaw), selling before further drops shrink their selling price, and prefer that move when the EP difference against a rival transfer is small |
| S8 | 2026-10-16 | 7 |  | Spend transfers only on reliable high scorers in the Haaland mould (nailed starters at consistent clubs who return most weeks), not on okay players at inconsistent clubs: the GW6 buys Le Fée, Groß and Schade fit that weaker profile and the team scored well below expectation, so when two moves are close on EP prefer the player with the steadier points record and the more consistent club |
| S9 | 2026-11-20 |  |  | withdraw S7 |
| S10 | 2026-11-20 | 12 |  | Between two moves that both pass the transfer rule and are within 0.5 EP6 of each other, prefer the one that sells a player whose net transfers this gameweek are at or below −10% of his owners, to protect team value; this is a money tie-break only, not a judgement of the player (docs/plans/price-adjusted-gain.md) |
| S11 | 2026-11-20 | 12 | 12 | Re-evaluate the remaining Set-1 chips (Free Hit, Bench Boost) in the GW12 cycle, whatever GW11 scores: score every gameweek GW12–19 for each chip (Bench Boost by the bench's expected points that week; Free Hit by how much a one-week squad would gain over our own XI, e.g. blank or double gameweeks), show the per-gameweek table, and set chip_plan to the best window for each; GW11 form is context only, the choice rests on expected points |
| S12 | 2026-11-27 | 13 |  | Look for undervalued players that the one-swap-at-a-time search misses: each cycle list the five best EP6-per-£m players outside the squad at each position (expected points only, never price or ownership trends), then test with `objective --moves` the pairs where selling for one of them frees money for an upgrade elsewhere, and report the best such pair's EP6 gain even when neither move alone passes the 2.0 free-transfer bar |
| S13 | 2026-11-30 |  |  | withdraw S12 |
| S14 | 2026-11-30 | 13 |  | Sell Mbeumo, ideally for Wirtz or the best in-form MID at a similar price: Mbeumo scored 6 points in rounds 8-11 with 1.06 xG+xA across those four, while Wirtz scored 27 points in rounds 10-11 with 1.90 xG+xA; take the move if it clears the form-adjusted transfer bar (S16) |
| S15 | 2026-11-30 | 13 |  | When an owned player B and a cheaper player A have about the same EP6, A is in form with good underlying numbers and B is falling out of form, sell B for A and judge the move against the lower out-of-form transfer bar (S16), keeping the money saved in the bank |
| S16 | 2026-11-30 | 13 |  | Lower the free-transfer bar from 2.0 EP6 by X points for every move, and further, to a lower bar of Y EP6 (Y below 2.0 minus X), when the player sold is out of form on underlying numbers or plays for a badly performing club, so weak players are not kept only because a swap falls short of the bar; X and Y are set by a backtest of past gameweeks and applied through objective, not by hand |
