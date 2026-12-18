# Stream B — our team against the overall top 100 and a rank-10k control group (GW1–15)

Season 2026/27. GW1–15 are played; GW16 (deadline 19 Dec 11:00 UTC) is not, so other managers' GW16 picks are not public and are excluded.

## Data and method

| Item | Value |
|---|---|
| Top 100 | overall league 314, standings pages 1–2: ranks 1–99 (tied ranks), totals 1,053–1,100 |
| Control | standings pages 200–201: ranks 9,770–9,977, every total = 1,002 (page 201 is one tie) |
| Us | entry 8455344, total 946, overall rank 198,299 after GW15 |
| Per manager | history, transfers, picks GW1–15 (17 files each). 201 entries, 3,478 requests, 0 errors, no throttling |
| Player points | event-live GW1–15; prices from the repo's pre-deadline bootstraps data/raw/gw{M} |
| Reconciliation | 3,015 of 3,015 manager-GWs: Σ picks multiplier × live points = history gross points. The public picks are post-auto-sub and already move the armband to the vice when the captain played 0 minutes |
| Privacy | entry ids and ranks only; no manager or team names saved |

Raw data: `/private/tmp/claude-501/s/935378556514/scratchpad/review/raw-B/`. Full tables: `review/B/a1/sections-1-5.md` (points, captaincy, chips, transfers, structure) and `review/B/a2/sections-6-7.md` (ownership, template, decomposition), with every CSV beside them. Scripts: `review/B/scripts/`.

Reading the two groups: the top 100 after 15 weeks is selected on points, so part of its lead is luck. The control (≈ rank 10k) shows good play without the extreme luck. A difference between us and **both** groups is called skill-like (systematic). A difference that only the top 100 shows over the control is called luck-like.

## 1. Points gap

| | Top 100 | Control | Us |
|---|---|---|---|
| Gross points GW1–15 (mean) | 1,062.7 | 1,002.7 | 946 |
| Hit cost (mean) | 0.48 | 0.72 | 0 |
| GWs ≥ 60 (mean / median) | 10.4 / 10 | 9.1 / 9 | 8 |
| GWs ≥ 90 (mean / median) | 2.5 / 2 | 1.9 / 2 | 1 |

Per-GW gap (our gross minus the group mean) and running total:

| GW | Top-100 mean | Control mean | Us | Us − top 100 | Running | Us − control | Running |
|---|---|---|---|---|---|---|---|
| 1 | 69.5 | 64.8 | 40 | −29.5 | −29.5 | −24.8 | −24.8 |
| 2 | 114.8 | 112.8 | 79 | −35.8 | −65.3 | −33.8 | −58.6 |
| 3 | 57.9 | 53.2 | 55 | −2.9 | −68.1 | +1.8 | −56.7 |
| 4 | 97.0 | 93.3 | 69 | −28.0 | −96.1 | −24.3 | −81.1 |
| 5 | 56.6 | 51.6 | 58 | +1.4 | −94.7 | +6.4 | −74.7 |
| 6 | 78.7 | 77.2 | 44 | −34.7 | −129.4 | −33.2 | −107.9 |
| 7 | 81.6 | 75.7 | 80 | −1.6 | −131.0 | +4.3 | −103.6 |
| 8 (our WC) | 58.5 | 52.6 | 94 | +35.5 | −95.5 | +41.4 | −62.2 |
| 9 (our TC) | 71.4 | 67.5 | 60 | −11.4 | −106.9 | −7.5 | −69.7 |
| 10 | 78.8 | 70.7 | 82 | +3.2 | −103.7 | +11.3 | −58.4 |
| 11 | 40.3 | 38.4 | 47 | +6.7 | −97.0 | +8.6 | −49.7 |
| 12 (our BB) | 63.2 | 57.9 | 71 | +7.8 | −89.2 | +13.1 | −36.6 |
| 13 | 56.6 | 53.6 | 63 | +6.4 | −82.8 | +9.4 | −27.2 |
| 14 (our FH) | 64.5 | 61.7 | 58 | −6.5 | −89.3 | −3.7 | −30.9 |
| 15 | 73.4 | 71.8 | 46 | −27.4 | −116.7 | −25.8 | −56.7 |

| Period | Us − top 100 | Us − control |
|---|---|---|
| GW1–7 (pre-wildcard squad) | **−131.0** (−18.7 per GW) | **−103.6** (−14.8 per GW) |
| GW8–14 (after our wildcard) | **+41.8** (+6.0 per GW) | **+72.7** (+10.4 per GW) |
| GW15 | −27.4 | −25.8 |

The whole season deficit was built in GW1–7: four weeks (GW1, 2, 4, 6) each cost about 30 points. From our wildcard in GW8 to GW14 we beat both groups every week but GW9 and GW14. Overall rank: 7.09M (GW1) → 77k (GW14) → 198k (GW15).

## 2. Captaincy

| | Top 100 | Control | Us |
|---|---|---|---|
| Armband extra points, season (incl. triple captain) | 122.6 | 117.2 | 102 |
| Triple captain extra | 10.6 (93 played) | 9.7 (93 played) | 2 (Haaland GW9) |

The crowd captain is Haaland in most weeks (modal choice in 10 of 15 GWs; share 74–100% in 9 of those, 33% in GW6). We matched the top-100 modal captain in 9 of 15 GWs. The 6 weeks we did not:

| GW | Ours (base pts) | Top-100 modal (base pts, share) | Base difference |
|---|---|---|---|
| 1 | Haaland 2 | B.Fernandes 2 (63%) | 0 |
| 2 | Haaland 13 | B.Fernandes 23 (88%) | −10 |
| 4 | Haaland 9 | Palmer 5 (69%) | +4 |
| 10 | Gabriel 8 | Haaland 2 (74%) | +6 |
| 12 | Isak 2 | Calvert-Lewin 7 (56%) | −5 |
| 14 | Haaland 6 | Calvert-Lewin 13 (43%) | −7 |

Net −12 base points from the non-modal weeks, and −8.6 / −7.7 from the triple captain. Triple-captain timing in both groups: GW3 (51% top 100, 54% control; Haaland 9) and GW7 (33% / 27%; Haaland 13). Ours in GW9 returned 2.

## 3. Chips

Set-1 window read from the bootstrap `chips` array: wildcard and free hit GW2–19, bench boost and triple captain GW1–19.

| Chip | Top 100: when (managers) | Control: when | Us | Return: top 100 / control / us |
|---|---|---|---|---|
| Wildcard | GW4 58, GW3 11, GW9 11 (93 played) | GW4 53, GW3 11, GW9 7 (88) | GW8 | next-3-GW pts vs group: +0.9 / +0.6 / −0.5 (vs control +4.2) |
| Free hit | GW3 25, GW14 25, GW13 9 (81) | GW14 22, GW3 18, GW13 8 (72) | GW14 | gain over previous squad: 22.9 / 18.9 / 10 |
| Bench boost | GW1 55, GW2 14, GW10 14 (100) | GW1 55, GW2 18, GW10 10 (97) | GW12 | bench points: 21.1 / 18.4 / 19 |
| Triple captain | GW3 51, GW7 33 (93) | GW3 54, GW7 27 (93) | GW9 | extra: 10.6 / 9.7 / 2 |

| Set-1 chips left after GW15 | Top 100 | Control | Us |
|---|---|---|---|
| Mean | 0.33 | 0.50 | 0 |
| Managers with none left | 70 | 56 | — |

Both groups converged on the same calendar: bench boost GW1, wildcard GW4, triple captain GW3 or GW7, free hit GW3 or GW14. Our wildcard came four weeks later than the crowd's and our triple captain two weeks after the last crowd week. Approximations: free-hit gain rebuilds the previous week's submitted XI and applies a standard auto-sub rule; wildcard return is relative only.

## 4. Transfers

| | Top 100 | Control | Us |
|---|---|---|---|
| Hits taken (mean, season) | 0.12 | 0.18 | 0 |
| Hit cost (mean, season) | 0.48 | 0.72 | 0 |
| Transfers outside chip weeks (history) | 10.8 | 11.7 | 8 |
| All transfers incl. WC/FH (transfer log) | 40.6 | 45.6 | 24 |
| Share of non-chip GW2–15 with 0 transfers | 41% | 38% | 50% |
| Played a wildcard by GW15 | 93% | 88% | yes (GW8) |

Neither group takes hits: the top 100 has paid 0.5 points in hits all season. They make about three more non-chip transfers than us and bank less often. We held 5 free transfers going into GW16.

## 5. Squad structure (£m, GW-accurate prices from the repo bootstraps)

| GW | MID top 100 / control / us | DEF top 100 / us | £10m+ players top 100 / control / us | Bench top 100 / us | Team value top 100 / control / us |
|---|---|---|---|---|---|
| 1 | 38.4 / 38.1 / 33.5 | 25.5 / 28.5 | 1.56 / 1.73 / 1 | 19.3 / 18.0 | 100.0 / 100.0 / 100.0 |
| 4 | 36.1 / 36.4 / 32.2 | 25.0 / 28.4 | 1.06 / 1.14 / 1 | 19.3 / 19.7 | 100.7 / 100.7 / 99.6 |
| 8 | 36.4 / 36.6 / 30.9 | 25.9 / 28.8 | 1.06 / 1.04 / 1 | 20.1 / 19.7 | 102.7 / 102.7 / 99.7 |
| 12 | 36.5 / 36.3 / 31.4 | 27.1 / 29.1 | 1.11 / 1.00 / 1 | 24.5 / 21.3 | 104.3 / 104.1 / 101.4 |
| 15 | 36.7 / 36.1 / 32.1 | 27.5 / 29.6 | 1.29 / 1.17 / 1 | 22.0 / 22.4 | 104.9 / 104.3 / 102.7 |

- We spend about £4–6m less on midfield and £2–3.5m more on defence than both groups in every week (largest gap: MID GW8, 2.9 top-100 standard deviations).
- Team value: +£4.9m (top 100), +£4.3m (control), +£2.7m (us). Our value stood still until GW8.
- Formation: top 100 plays 3-4-3 50%, 3-5-2 23%, 4-4-2 15%, 4-3-3 9%, 5-3-2 2%. Control 3-4-3 61%. Us 3-4-3 47%, 3-5-2 20%, 4-3-3 20%, 5-3-2 7%.
- Auto-subs over 15 GWs: top 100 3.6, control 3.9, us 1. Bench points left unused: top 100 149, control 149, us 168.

## 6. Ownership

Of the 20 most-owned top-100 players each week (300 player-weeks) we owned 84 (5.6 per week); 83 of the control's 300.

Per-player points gap, exact decomposition (Σ over GWs of (our effective multiplier − group mean multiplier) × player points; the rows sum to the whole gap):

| Player | Us − top 100 | Us − control | GWs we owned | Mean top-100 squad ownership |
|---|---|---|---|---|
| João Pedro | −48.2 | −47.8 | 0 | 50% |
| Groß | −47.6 | −47.2 | 2 | 76% |
| B.Fernandes (−28.6 of it captaincy) | −47.5 | −39.0 | 1 | 26% |
| N.Jackson | −42.3 | −41.9 | 0 | 41% |
| Rogers | −39.6 | −43.5 | 0 | 61% |
| Konsa | −38.5 | −39.4 | 0 | 54% |
| De Cuyper | −36.6 | −39.3 | 4 | 59% |
| Calafiori | −36.3 | −43.8 | 3 | 62% |
| Palmer | −30.3 | −29.7 | 0 | 46% |
| Muharemović | −29.9 | −23.2 | 1 | 55% |
| Gabriel | +61.7 | +71.9 | 14 | 21% |
| Hill | +52.4 | +53.8 | 8 | 6% |
| Tavernier | +44.7 | +50.1 | 14 | 39% |
| Haaland (+26.5 captaincy) | +34.4 | +31.7 | 15 | 94% |
| Mbeumo | +32.0 | +31.0 | 12 | 19% |

(GWs owned are as of GW15; the GW16 decision sold Tavernier and bought Groß and Silva.)

Early adoption of the season's top-20 scorers:

| Player (pts GW1–15) | Top-100 majority from GW | Control majority from GW | Our first GW | Points in top-100-majority weeks we did not own him |
|---|---|---|---|---|
| Groß (92) | 3 | 3 | 6 (2 GWs only) | 66 |
| De Cuyper (91) | 4 | 4 | 11 | 60 |
| Rogers (74) | 4 | 4 | never | 52 |
| Muharemović (79) | 5 | 12 | 14 | 52 |
| N.Jackson (81) | 9 | 9 | never | 47 |
| Wirtz (82) | 12 | 13 | never | 22 |
| Verbruggen (82) | 1 | 1 | never | 6 |

305 points in total from top-20 scorers in weeks the top-100 majority held them and we did not. Five of these players became majority-owned in GW3–5, the weeks of the crowd's wildcard and first free hit. We found strong players the crowd did not hold: Gabriel, Hill, Tavernier, Mbeumo, Le Fée, Tarkowski, Trafford, Barnes.

## 7. Template and differentials

Each XI slot classed by the squad ownership of that player in the reference group that week: template ≥ 50%, mid 10–50%, differential < 10%.

| Group (classed against) | Template: XI share / points share / pts per slot | Mid | Differential |
|---|---|---|---|
| Top 100 (top 100) | 60% / 69% / 7.2 | 31% / 25% / 5.0 | 9% / 6% / 4.4 |
| Control (control) | 60% / 68% / 6.7 | 32% / 26% / 4.9 | 8% / 6% / 4.4 |
| Us (top 100) | 31% / 42% / 7.6 | 34% / 31% / 5.1 | 36% / 27% / 4.3 |
| Us (control) | 23% / 31% / 7.7 | 36% / 33% / 5.2 | 42% / 36% / 4.8 |

Both groups field about 60% template; we field about half that and four times their differential share. In every group, ours included, a template slot scored about 7.2–7.7 points and a differential slot about 4.3–4.8.

Where the top 100's +60 over the control came from (by the player's ownership in the control): template −14.4, mid +38.9, differential +35.5. Biggest single players: Barry +12.8, Gabriel +10.2, Raya +8.8, B.Fernandes +8.5, Wirtz +7.7. The top 100 beat the control on less-owned picks that hit, not on structure.

## 8. What separates the groups (points over GW1–15, mean per manager)

Season gap split into parts that add up exactly (gross points; hits shown separately):

| Part | Us − top 100 | Us − control | Top 100 − control | Reading |
|---|---|---|---|---|
| Players fielded (XI as picked) | −75.5 | −25.5 | +50.0 | ours: skill-like; top-100 edge: mostly luck-like |
| Auto-sub points | −18.6 | −17.2 | +1.4 | skill-like / structural (see below) |
| Captaincy (armband extra incl. TC) | −20.5 | −15.2 | +5.3 | mixed: TC −8.6 / −7.7, two-to-three missed weeks |
| Bench boost | −2.1 | +1.1 | +3.2 | no real difference |
| **Gross gap** | **−116.7** | **−56.7** | **+60.0** | |
| Hits | +0.5 | +0.7 | +0.2 | none |
| **Net gap** | **−116.2** | **−56.0** | **+59.8** | |

Ranked differences between us and both groups (largest first):

1. **Missing the early-season breakout players (skill-like, both groups).** Players fielded plus auto-subs: −94 vs top 100, −43 vs control. The losses are concentrated in players both groups bought in GW3–5 and we held late or never (Groß, De Cuyper, Rogers, Konsa, Calafiori, João Pedro, N.Jackson, Muharemović). Most of the season deficit (−131 / −104) was built in GW1–7.
2. **Late wildcard (skill-like, both groups).** Both groups wildcarded in GW4 (58% / 53%); we did in GW8. GW5–7 cost us −35 vs top 100 and −23 vs control. After our wildcard we outscored both groups by 6 and 10 points a week until GW14.
3. **Captaincy and the triple captain (mixed).** −20.5 / −15.2. The triple captain alone is −8.6 / −7.7: the crowd played it in GW3 or GW7, ours was GW9 (Haaland 2). Weekly captaincy follows the crowd most weeks; the rest is three weeks (GW2, 12, 14). Small sample, largely luck.
4. **An XI that never needs the bench (structural, both groups).** We had 1 auto-sub against 3.6–3.9 and left 168 bench points unused against 149. The groups start riskier, higher-ceiling players and let the bench cover; we start safe minutes. Worth −17 to −19 points from auto-subs alone. Partly luck in whose starters miss matches.
5. **Weaker free hit (mixed).** +10 against +22.9 / +18.9 for the same week (GW14 was a common free hit week in both groups).
6. **Structure and money (skill-like, both groups, value not directly scored).** £4–6m less in midfield, more in defence, one £10m+ player; team value £2.2m below the top 100 and £1.6m below the control.
7. **Template versus differential (descriptive, both groups).** We field 31% template against 60%. This overlaps with item 1 rather than adding to it.

What separates the top 100 from the control (+60, mostly luck-like): +50 from players fielded, of which +74 came from mid- and low-owned picks that hit and −14 from template players. Everything else is small: captaincy +5, bench boost +3, hits 0. The control is the fairer benchmark. Against it, our −57 is −43 from players (mostly GW1–7), −15 from captaincy and +1 from chips and hits.

## Notes for the owner's decision

- The owner's standing preference is that analysts judge players on underlying data, not on ownership or transfer trends. This report gives top-manager ownership as evidence only.
- **Fits that preference:** use top-manager ownership only to check the model afterwards. When a player is held by most of the top 100 and our EP ranks him low, the retro looks at why. This uses ownership for monitoring only, which the preference already allows.
- **Conflicts with that preference:** using ownership in decisions, for example a template-coverage term in the EP or the transfer bar, or a cap on the share of differentials in the XI. Our players-fielded gap against the control is −43. The data suggests play closer to the template would have recovered part of it, but not how much. This is the owner's call.
- Separate from ownership, the data points to three things the process could change: chip timing (crowd wildcard GW4 and triple captain GW3/7 against our GW8/GW9); how quickly the model reacts to early-season breakout players; and the start-safe XI policy (1 auto-sub in 15 weeks).

## Unverified or approximate

- Free-hit and wildcard returns are counterfactual estimates (see §3).
- Prices are each GW's pre-deadline now_cost, not each manager's selling price.
- The control is one tied band at 1,002 points (ranks 9,770–9,977), not exactly rank 10,000.
- GW16 is not included.
- Spot-checked independently: group totals, armband sums (122.55 / 117.21 / 102), our 60+ / 90+ counts, the triple captain (Haaland GW9, 2 points), auto-sub counts, and three top-1 picks reconstructions. Analysis worker A2 reported 30 mismatches of +4 points each; these are exactly the 30 hit weeks (12 + 18), because it compared against net points. They are not data errors.
