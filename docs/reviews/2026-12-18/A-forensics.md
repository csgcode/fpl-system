# Stream A — results forensics, GW1–15 (2026/27)

Scope: rounds GW1–15 (completed). GW16 deadline is 2026-12-19 11:00 UTC (`data/raw/gw16/bootstrap.json` events[16]); its transfers (Tavernier→Groß, Van Hecke→Silva) have no outcome yet.
Workers' files, scripts and full tables: `/private/tmp/claude-501/s/935378556514/scratchpad/review/A/w1` (per-GW, captain, bench, structure), `.../A/w2` (transfers, FTs, rejected moves), `.../A/w3` (chips), `.../A/w4` (prediction quality). Every per-round points recomputation (XI base × multiplier − hits) equals entry-history `points` in all 15 rounds (w1 check column).

## Headline

- 946 points, overall rank 198,299 of 11,438,986 (top 1.7%); peak 77,342 after GW14 (top 0.7%). Source: `data/raw/gw16/entry-history-8455344.json`, bootstrap `total_players`.
- +156 vs the GW average over 15 rounds (63.1/GW vs 52.7). Below average in GW1 (−10), GW2 (−2), GW6 (−14), GW15 (−9).
- Shape: GW1–6 345 pts vs average 357 (−12); GW7–14 +177 vs average; GW15 −9 (rank 77k→198k).
- No GW reached 90+ except GW8 (94, wildcard week). 60+ in 8 of 15 rounds.
- Zero hits all season. All four set-1 chips are already played (WC GW8, TC GW9, BB GW12, FH GW14) — nothing expires at the GW19 deadline. Set 2 (all four chips) opens GW20.
- There were no double or blank gameweeks in GW1–19 (`data/raw/gw16/fixtures.json`: every club one fixture every round), so no chip could be timed to one.

## Findings ranked by points impact

| # | Finding | Points | Kind | Source |
|---|---|---:|---|---|
| 1 | Squad EP ceiling too low for 60+/90+ weeks. Predicted XI total (captain ×2 included) never exceeded 60.4 (range 51.7–60.4). The XI beat EP by +7/GW, yet averaged 63. A 90+ week needs ~30 pts of luck on top of EP every time. Structure: exactly one £10m+ player (Haaland) every week except the free hit; £18–21m on the bench, £14–17m of it outfield (~15% of budget) | not derivable from our records; structural cause of the missing 90s | systematic | w4 per-round table; w1 per_gw.csv |
| 2 | Weak opening squad. GW1–6 −12 vs average; the GW8 wildcard squad then out-scored the pre-wildcard squad held still by +67 over GW8–13 (≈ +11/GW, chip bonuses removed). GW1 40 pts (rank 7.09M) | est. 40–70 (+11/GW gap × the 4–6 weeks before GW7's upturn; upper bound, the wildcard used 7 GWs of data) | systematic (one-off decision, not variance) | w3 §4; entry-history |
| 3 | Points left on the bench: 168 (11.2/GW), plus 19 counted under Bench Boost. Hindsight lineup loss (best legal XI from our 15 minus our XI, base pts) 114 excl. GW12, ≈7.6/GW, every week ≥2. Only one auto-sub all season | hindsight 114; recoverable share unverified (est. 20–30% → 25–35) | mostly variance per week, but the bench's size (£15.5m outfield) is a recurring choice | w1 |
| 4 | Captaincy: hindsight loss 108 (26 of it the TC week). Captain was our top XI scorer in only 2/15 rounds. But the highest-EP alternative would have scored +1–2 net over the season, and Haaland was the most-captained player in every round, so the template armband cost no rank. Differential armbands: GW10 Gabriel 8 vs Haaland 2 (+6), GW12 Isak 2 vs Haaland 9 (−7) | vs EP alternatives ≈ 0; vs hindsight 108 | variance | w1; w4; bootstrap `most_captained` |
| 5 | Triple Captain GW9 on Haaland (single fixture) returned +2. Chosen on a 0.092 EP edge over the best window week ("no double to wait for", gw9/final.md). With the captain we actually used, GW2/GW7 would have given +13 | −11 vs best week (hindsight) | mostly variance; marginal-edge timing | w3 §1 |
| 6 | GW5 planned transfer Ndiaye→E.Le Fée never POSTed: expired auth, deadline missed (CORRECTION in gw5/final.md) | +13 over 6 rounds lost (raw bought−sold) | process failure, fixable | w2 §2 |
| 7 | Recent regression in GK/DEF returns: our GK/DEF Σ error +69.3 (GW1–10) → −21.9 (GW11–15). League-wide, likely-starting defenders flipped from under- to over-predicted (+0.23 → −0.40, SE 0.17) in GW11–15; no retro has flagged it. XI vs EP: +13.3/GW (GW2–10) → −4.3/GW (GW11–15) | ≈ −21 over GW11–15 vs EP, ~all of it finishing (−21.0) | GW-level variance so far; the defender shift is a candidate systematic error | w4 |
| 8 | Starters subbed off early (correction C19): 9 of 165 owned-XI appearances <60', Σ −32.7 vs EP, recurring in GW4, 6, 8, 11, 12, 13, 15. Backlog row 108 open since GW5 | −32.7 vs EP (not all recoverable) | systematic, recurring | w4 §5 |
| 9 | Promoted-club effects recur: our GK/DEF vs COV/HUL/IPS −10.7 over 20 appearances; attackers vs promoted clubs beat EP by +0.62/appearance league-wide (+0.97 in GW11–15), ours +41.1 over 16 | under-buying attackers vs promoted sides: not quantified | systematic, growing | w4 §5 |
| 10 | Prior-only veto blocked Calafiori→Silva in GW9 and GW10 (prior −0.09 / −0.30) | +18 over 6 rounds (one move, counted once) | systematic rule, but see negative finding below | w2 §3 |

## Per-GW table

| GW | Pts | Avg | ±Avg | Overall rank | Value | Chip | Armband (base) | Best XI captain (base) | Cap loss | Bench pts | Lineup loss | XI EP→actual |
|---|---:|---:|---:|---:|---:|---|---|---|---:|---:|---:|---|
| 1 | 40 | 50 | −10 | 7,094,513 | 100.0 | | Haaland 2 | Ndiaye 9 | 7 | 4 | 3 | 54.7→40 |
| 2 | 79 | 81 | −2 | 6,163,114 | 99.9 | | Haaland 13 | same | 0 | 14 | 13 | 51.7→79 |
| 3 | 55 | 51 | +4 | 5,635,925 | 99.9 | | Haaland 9 | Tavernier 10 | 1 | 13 | 11 | 56.5→55 |
| 4 | 69 | 69 | 0 | 5,362,185 | 99.6 | | Haaland 9 | Raya 14 | 5 | 7 | 5 | 55.2→69 |
| 5 | 58 | 48 | +10 | 4,367,291 | 99.8 | | Haaland 6 | Tarkowski 14 | 8 | 8 | 3 | 55.5→58 |
| 6 | 44 | 58 | −14 | 5,544,586 | 99.7 | | Haaland 6 | Mbeumo 8 | 2 | 11 | 9 | 56.2→44 |
| 7 | 80 | 59 | +21 | 4,106,307 | 99.8 | | Haaland 13 | same | 0 | 2 | 2 | 54.9→80 |
| 8 | 94 | 45 | +49 | 1,325,502 | 99.7 | WC | Haaland 8 | Gabriel 17 | 9 | 19 | 5 | 55.1→94 |
| 9 | 60 | 47 | +13 | 1,114,461 | 100.0 | TC | Haaland 2 (×3) | Van Hecke 15 | 26 | 17 | 10 | 55.5→58* |
| 10 | 82 | 55 | +27 | 589,601 | 100.4 | | Gabriel 8 | Barry 16 | 8 | 22 | 14 | 59.0→82 |
| 11 | 47 | 35 | +12 | 403,909 | 100.8 | | Haaland 2 | Hill 14 | 12 | 21 | 16 | 58.4→47 |
| 12 | 71 | 46 | +25 | 182,973 | 101.4 | BB | Isak 2 | Tavernier 10 | 8 | 0 (19 counted) | n/a | 55.2→52* |
| 13 | 63 | 43 | +20 | 98,120 | 101.8 | | Haaland 8 | Barnes 15 | 7 | 6 | 5 | 55.5→63 |
| 14 | 58 | 48 | +10 | 77,342 | 102.4 | FH | Haaland 6 | B.Fernandes 16 | 10 | 7 | 3 | 60.4→58 |
| 15 | 46 | 55 | −9 | 198,299 | 102.7 | | Haaland 6 | Gomez 11 | 5 | 17 | 15 | 56.0→44* |
| Σ | 946 | 790 | +156 | | | | 100 base | | 108 | 168 (+19) | 114 | 784.7→883 (GW2–15) |

Value = entry-history `value` (market, £m). XI EP→actual from the calibration ledgers (captain ×2 both sides); * ledger differs from official points by the TC third multiple (GW9 +2), the BB bench (GW12 +19) and the GW15 auto-sub (+2). Hits: 0 every round.

## Decomposition

| Lever | Our outcome | Comparison | Gap | Verdict |
|---|---:|---|---:|---|
| Captaincy | 100 base armband pts | highest-EP alternative 102; hindsight best-in-XI | ≈ −2 vs EP alt; −108 vs hindsight | EP-sound; variance |
| Bench / lineup | 168 bench pts; 1 auto-sub (+2) | best legal XI from our 15 | −114 (hindsight, excl. GW12) | per-week variance on a structurally rich bench |
| Transfers made (8, all free) | bought − sold +12 (1 GW) / +60 (3) / +94 (6) | sold players kept | +94 | good: 7 of 8 positive; only Anderson→Schade (−16) lost |
| Rejected top single per round (8 rounds) | not made | realised bought − sold | −3 / −30 / −1 | rejections net correct (Barnes→Groß twice saved 22+18); Calafiori→Silva GW9 veto cost +18 |
| Held FTs | 8 used of 12 accrued (GW2–15); 0 moves in 6 of 12 ordinary rounds; 5 FTs (cap) into GW16 | cap | 0 wasted so far | optionality unused, no measured loss |
| Missed execution | GW5 move never POSTed (auth) | planned move | −13 (6 rounds) | process failure |
| Wildcard GW8 | 396 GW8–13 (chip bonuses removed) | pre-WC squad held still: 329 | +67 (lower bound) | strong |
| Triple Captain GW9 | +2 | same armband in GW2/GW7: +13; hindsight GW8 Gabriel +17 | −11 / −15 | rank 13 of 15 weeks; marginal-edge pick |
| Bench Boost GW12 | +19 | best week GW10: +22 | −3 | fine |
| Free Hit GW14 | 58 vs owned squad 48 | — | +10 | positive; played as "expiring", no blank/double |
| Squad structure | 1 premium (£10m+), £18–21m bench, £14–17m outfield bench | — | n/a | systematic; see finding 1 |

## Prediction quality (w4)

- Our XI beat its EP by +98 pts over GW2–15 (784.7 → 883). No selection bias: owned XI players beat same-position same-EP players by +0.46/player (SE 0.37, n.s.); no winner's curse by EP rank.
- League-wide bias stable (+0.175 → +0.185); minutes Brier flat 0.10–0.13 all season, no learning visible.
- Repeat misses (|err|>3 ≥2 rounds): Haaland 8, Tavernier 8, Gabriel 7, Mbeumo 7 — none sign-consistent (binomial p ≥ 0.22) → variance. Largest over-predictions: Thiago −12.8 (6 apps), Mbeumo −10.7 (12), Isak −7.3 (8); 60–80% unconverted xG/xA.
- Missed hauls: 75 top-5 scorers we did not own; only 9 rated above an owned XI player at the same position; 46 were starters rated low. Chasing hauls is not the lever; raising the XI ceiling is.
- Season residual +83.6 = +166.6 from single events (≥6 pt errors, all positive) − 83.0 broad. Matches the league baseline — how FPL scoring works.
- Learning loop blocked: corrections C10, C13, C17, C19 open since GW3–5; retros repeatedly record key tests as "untestable". MID/FWD league-wide positive bias in 13 of 15 rounds (p 0.007) never got a correction (rotation-band players; noise for likely starters).

## Luck vs skill (strict)

Variance (do not act on outcome alone):
- Captain blanks (Haaland 2 in GW1, 9, 11; Isak 2 in GW12): armband was the EP-best or within noise and the field's choice.
- TC return (+2): bad outcome; the EP edge for GW9 was real but tiny. The decision rule (play a marginal-edge week) is a policy question, not a forecasting error.
- GW11–15 XI shortfall vs EP: −21.0 of −21.4 is finishing.
- Weekly bench/lineup losses.

Systematic (recur; not luck):
- One-premium, bench-heavy structure every week → EP ceiling ≤60.4; no lever produces 90+ weeks except big luck.
- Early-substitution misses (C19) in 7 rounds, open since GW5.
- Promoted-club attack under-prediction, growing.
- Defender over-prediction GW11–15 (unflagged).
- Weak GW1 squad (one decision, but its cost ran six rounds).
- Execution fragility: GW5 deadline missed on expired auth.
- Very low transfer activity (8 moves in 15 rounds, zero hits). Measured loss from the top rejected moves is ≈ 0, so this is not yet proven costly — but it is a recurring choice that caps upside.

Negative findings (things that look fine): transfers made (+94 over 6 rounds), rejected moves net correct, no FT wasted to the cap, no hits wasted, wildcard (+67), free hit (+10), bench boost (−3 vs best), no selection bias, captaincy EP-sound, no chip expiring unplayed.

## Top changes that would have added the most points this season

| Rank | Change | Est. points | Derivation |
|---|---|---:|---|
| 1 | A GW1 squad closer to the GW8 wildcard squad's quality | 40–70 | WC squad out-scored the old squad by +11/GW (w3 §4, chip-free); applied to GW1–6 where we ran −12 vs average. Upper bound: the WC used 7 rounds of data. |
| 2 | Raise the XI ceiling: move bench money (outfield bench £14–17m) into a second premium / captaincy option | unverified; hindsight lineup loss 114 is the pool it draws from; est. 25–35 | 20–30% of the hindsight lineup loss; the other streams' top-100 structure comparison should size this properly |
| 3 | Triple Captain policy: hold for a larger edge / higher-ceiling target | ≈ 11 (hindsight) | same armband's best week +13 vs +2 achieved (w3 §1); EV gain small ex ante |
| 4 | Reliable execution (auth pre-flight days before deadline) | 13 | GW5 lost move, raw bought − sold over 6 rounds (w2) |
| 5 | Model fixes: early-sub minutes (C19) and promoted-club attack/defence | ≤ 33 + unquantified | Σ EP error on our early-subbed starters −32.7 (w4); only part recoverable through different selection |

Not on the list because the data says it would not have helped: different captains by EP (+1–2), taking the rejected top singles (−1 over 6 rounds net), chasing missed hauls (only 9 of 75 were model-preferred).

## Unverified / caveats

- GW1 picks not cached; GW1 squad reconstructed from gw1/final.md tables + GW2 plan (totals check OK).
- GW15 picks file already post-auto-sub; the API's sub record (Van Hecke→Tavernier) is used.
- Captain/lineup "hindsight" figures are ceilings, not achievable targets. Finding 1–2 points estimates are derived, not measured.
- Chip counterfactuals use simple auto-sub logic and ignore free transfers the non-chip path would have used (WC figure is a lower bound).
- GW4/5 proposals lack `objective` output; GW12 bar assumed 2.0; rejected-move windows truncated at GW15.
- Squad-structure prices from each round's cached pre-deadline bootstrap.
- My spot checks: per-GW points/avg/bench/captain base (own script, matched w1); Thiaw→Van Hecke +3/+24/+24 and Barnes→Groß −3/−22 (matched w2); GW15 XI EP 55.98→44 (matched ledger). Chip and w4 numbers not independently re-computed beyond these.
