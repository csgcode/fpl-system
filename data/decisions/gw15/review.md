# GW15 Review (red-team, A5)

Reviewed: data/decisions/gw15/squad-proposal.md (first run). Plan: no
transfer, no chip, captain Haaland, vice Barnes, 4 free transfers held
(5 at the GW16 deadline).

**Verdict: APPROVE** — no HIGH finding.

## What was recomputed

| Check | Result |
|---|---|
| `objective --gw 15 --sell-file … --moves none --top 25` | reproduces the proposal line for line: baseline 341.310 / 327.648; only Kinsky → Tzolakis and Van Hecke → Silva pass the free gate; exit 1 with `further free move passes: Kinsky → Tzolakis` |
| Owned squad | sell file's 15 elements = GW13 `picks:`; GW14 picks file shows `active_chip: freehit` |
| Budget | Σ selling prices 100.1 (summed from the sell file) + bank 0.4 = 100.5 = STATE `team_value`; bank not added twice |
| Counts | 2 GKP / 5 DEF / 5 MID / 3 FWD; no club above 2 (TOT, LEE, BHA, BOU two each) |
| XI | 4-3-3, valid; slots 1–11 and bench 12 (GK) in strict order; one captain, one vice, both in the XI |
| Band-low, Tzolakis | fixtures.json HUL rows all `band: true`, p_cs 0.29 / 0.12 / 0.19 / 0.24 / 0.23 / 0.19, p_start_gw 0.95: drops 0.570 ×5 + 0.456 = 3.306; move −1.679 / −3.282, fails |
| Band-low, Silva | BOU banded once (GW16 COV H, p_cs 0.39): drop 0.570; move +0.997 / −1.299, below bar 1.5, fails |
| Band-low, captain and vice | Haaland: FWD, MCI v CHE not banded, 5.902. Barnes: IPS (A) banded, drop 1 × 0.15 × 0.95 = 0.143 → 5.154, still second ahead of Gibbs-White 4.891. Order unchanged |
| Flags | bootstrap fetched 2026-12-11 13:52 UTC; 14 of 15 `a`; E.Le Fée `i`, chance 0, "Expected back 13 Dec" |
| Suggestions ledger | closed rows identical to the GW14 final.md ledger (diffed); open set S8, S10, S15, S16, all `standing` with GW 7 / 12 / 13 / 13 unchanged; no row above S16 in data/suggestions.md |

## Findings

### MED-1 — the no-transfer result rests on a one-sided reading of the band-low test (item 7)
Van Hecke → Silva is +1.567 / −0.729 on `objective` and fails only after
Silva's 0.570 drop (+0.997 < bar 1.5). The rule subtracts the incoming
player's drop and not the outgoing player's. Van Hecke has his own banded
week (GW15, HUL A): 4 × 0.15 × 0.88 = 0.528. Netted, the move is
+1.525 / −0.771: blend above bar 1.5 and blend + prior +0.754, a pass.
The proposal follows the spec as written, so this is not a HIGH and no
revision is asked for. The margin is 0.025 EP6 either way and the
prior-only gain is negative, so the cost of holding is small. Accepted
risk: a move the model rates +1.5 is declined on a rule choice. Logged to
the backlog (A5, WORKFLOW).

Kinsky → Tzolakis is not affected: 3.306 of drop against Kinsky's 0.570
(GW15) leaves it far below the bar on any reading.

### MED-2 — dead bench slot 15 with four free transfers idle (item 1)
E.Le Fée is flagged `i`, chance 0, back 13 Dec, the day SUN play. The
analyst's p_start 0.40 for GW15 looks high against a 0% flag; his GW15 EP
of 1.780 is likely overstated. It changes nothing this week: he is slot
15, and a lower GW15 figure only raises the gain of selling him. The one
sale that passes its bar, E.Le Fée → Groß (+2.656 / +0.081), is £0.4m
short, and every paying sale fails its own marginal (reproduced: Trafford →
Tzolakis blend + prior −0.72, Hill → Silva −0.43). Live outfield cover is
Tavernier (0.88) and Justin (0.92). Accepted risk for GW15; re-test the
Groß move first at GW16 (it is also the largest template gap, MED-3).

### MED-3 — template exposure (item 5)
Held above 30%: Haaland 77.2, De Cuyper 52.6, Tavernier 37.2. Not held:

| Player | Owned % | GW15 EP | EP6 | Reading |
|---|---|---|---|---|
| Groß | 47.8 | 4.62 | 27.02 | best unowned case; blocked by £0.4m (MED-2) |
| Raya | 42.6 | 3.49 | 21.50 | Kinsky 3.58 / Trafford 21.44 match him for less |
| Rogers | 42.1 | 3.54 | 24.13 | below every owned starting MID on EP6 |
| Calafiori | 41.2 | 2.21 | 14.09 | p_start 0.60 |
| Wirtz | 34.3 | 4.17 | 26.24 | below Gibbs-White 31.46 and Barnes 29.37 |
| N.Jackson | 32.6 | 4.01 | 22.95 | below Barry 26.63 |
| Evanilson | 31.1 | 3.40 | 23.31 | below Barry 26.63 |

Only the Groß gap costs expected points. The rest are deliberate and
supported by EP.

### LOW-1 — one unused free transfer is lost from GW16 (item 6)
Free transfers reach the cap of 5 at the GW16 deadline, so a GW16 with no
move forfeits that week's accrual. The proposal states this and rightly
does not move for that reason. No decay risk after the window: five free
transfers are in hand.

### LOW-2 — starters near the minutes line (item 1)
No starter is below 0.85. Van Hecke is 0.88 (hooked at half-time in
round 13, 90' in round 14) and plays the banded HUL (A) fixture on Monday
night, the last match of the round, so an auto-sub for him depends on
Tavernier or Justin having played. Bench order 13 Tavernier, 14 Justin
follows EP with the pair 0.302 apart, outside the C8 band.

### LOW-3 — price on holds (item 11)
Monitoring only, never a reason to sell: Isak fell £0.1m this gameweek
(132,579 out v 61,830 in); Tavernier 146,944 out v 47,160 in; E.Le Fée
sells at 5.6 against a 5.7 purchase with 17,603 out. No buy is made, so
there is no timing question and no fallback transfer to name (bank 0.4).

### No finding
- Item 2: no missed or stale flag among the 15.
- Item 3: constraints hold (table above).
- Item 4: no club supplies more than two players.
- Item 8: Haaland 5.902 leads Barnes 5.297 by 0.605, outside the 0.5
  band; band-low ranking gives the same order.
- Item 9: no pick is made, so none rests on last week's haul. The C20
  swap (Hill 3.645, DefCon share 0.290, over Tavernier 3.710, 0.047, gap
  0.065) follows the correction as written.
- Item 10: all four set-1 chips are played (wildcard 8, 3xc 9, bboost 12,
  freehit 14); bootstrap `chips` opens set 2 at GW20; `objective` prints
  `opens GW20` for both lines, no `expiring` verdict; `chip: null` is
  right.
- Item 12: ledger complete and consistent; each `standing` reason says how
  this plan honours it.

## For the finalizer
- `objective --moves none` exits 1 this week. The FAIL names Kinsky →
  Tzolakis, which fails C4/C12 by 3.306; read the verdict with the
  band-low tables, as the proposal says. Backlog row GW15 / A4 / TOOL
  covers the tool gap.
- Accepted risks to carry into final.md: MED-1 (Van Hecke → Silva declined
  on the incoming-only band rule), MED-2 (slot 15 dead in GW15), MED-3
  (Groß not held).
- The account held 4 free transfers after the free hit week against the
  forecast of 1; log that reading (agents/finalizer.md §2).
