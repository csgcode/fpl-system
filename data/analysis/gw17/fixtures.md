# GW17 fixture analysis (window GW17–22)

Numbers: `fixtures-tables.md`, written by `fpl fixtures-rate --gw 17`. `±` = promoted-club band.

## Headline

- Best attacking run: ARS (ATT rank 1, Σλ_att 11.23), then LIV (10.53) and BRE (10.19).
- Best defensive run: ARS (CS rank 1, ΣP(CS) 2.23), then LEE (1.99) and LIV (1.97).
- Worst attacking run: HUL (ATT rank 20, 6.02). Worst defensive run: CRY (CS rank 20, 0.93).
- Worst combined run: COV (ATT rank 19, CS rank 17), the highest sum of the two ticker ranks; HUL (20, 15) and NEW (17, 18) are next.
- GW17 alone: attack ARS at CRY 1.91, BRE at IPS 1.88 ±, MCI at NEW 1.79; clean sheets LIV at HUL 0.38 ±, MCI at NEW 0.33, ARS at CRY 0.31.
- Largest swings, GW20–22 against GW17–19: BRE turns hard (Δ Σλ_att -1.31), EVE (+0.76) and AVL (+0.75) turn easy.
- No blank or double gameweeks in GW17–22.

## What changed

Largest rating moves since GW16, and the round 16 match behind each (`*` = clipped).

| Club | Move | Now (rating rank) | Round 16 match |
|---|---|---|---|
| ARS | DEFW +0.04 | 0.77 (1) | MUN(H): xGA 2.85, impDEFW 1.80* |
| FUL | DEFW +0.04 | 1.03 (11) | LEE(A): xGA 3.93, impDEFW 1.80* |
| MUN | DEFW -0.04 | 1.12 (17) | ARS(A): xGA 1.18, impDEFW 0.60 |
| MUN | ATT +0.03 | 1.10 (7) | ARS(A): xG 2.85, impATT 1.80* |
| LEE | ATT +0.03 | 1.01 (10) | FUL(H): xG 3.93, impATT 1.80* |
| EVE | DEFW +0.03 | 1.09 (15) | NFO(A): xGA 2.66, impDEFW 1.80* |
| IPS | DEFW +0.03 | 1.25 (20) | BHA(A): xGA 3.25, impDEFW 1.80* |

- ARS stay DEFW rating rank 1 after one bad home match; their CS rank 1 run is unaffected.
- MUN's better defensive reading is one match; DEFW 1.12 still gives CS rank 16.
- MCI slipped on attack (ATT 1.28, -0.02) after HUL(H) impATT 1.04, and stay ATT rating rank 1.

## Corrections applied

- **C12 (active) — applied.** The ±15pp band is read two-sided on every `±` row: on P(CS), and on the attacking terms of the club facing a promoted club. No central λ_att was reduced because of the band. The rows are in the `## Promoted band` table of `fixtures-tables.md`. The GW16 retro found the attacking half consistent and asked for no change of size. The largest-term audit stays blocked until C17 ships.
- **C4 (revised — see C12) — not applied separately.**
- **C5 (retired — satisfied) — no action.**

## Promoted clubs

All ratings below are an ASSUMPTION, uncertainty HIGH: they start from assumed GW1 priors.

| Club | ATT (rating rank) | DEFW (rating rank) | DEFW prior | Round 16 |
|---|---|---|---:|---|
| IPS | 0.82 (18) | 1.25 (20) | 1.26 | BHA(A): impATT 1.05, impDEFW 1.80* |
| COV | 0.76 (19) | 1.14 (18) | 1.30 | BOU(A): impATT 0.94, impDEFW 1.05 |
| HUL | 0.76 (19) | 1.08 (14) | 1.36 | MCI(A): impATT 0.55*, impDEFW 1.02 |

- The clubs are not interchangeable: IPS are the weakest defence in the league on rating, HUL are mid-table on DEFW.
- The band stays on all 32 banded rows; no retro correction has released it.
- Selection rule for C4/C12: the optimizer's band-low test (agents/squad-optimizer.md § Promoted-club band).

## FDR vs model

Every club with a gap of 5 or more places against ATT rank or CS rank. A positive gap means the model rates the run easier than FDR does.

| Club | FDR rank | ATT rank | CS rank | Why they differ |
|---|---:|---:|---:|---|
| LEE | 13 | 10 | 2 | Own defence: DEFW 0.79, rating rank 2. FDR describes the opponent only |
| TOT | 16 | 16 | 5 | Own defence: DEFW 0.82, rating rank 3; the attack (ATT 0.88) agrees with FDR |
| MCI | 11 | 4 | 4 | Own strength: ATT rating rank 1, DEFW rating rank 4, behind FDR 4 trips to LEE and BHA |
| CRY | 20 | 13 | 20 | ATT 0.98 (rating rank 12) lifts the attack; the defence, DEFW 1.24, agrees with FDR |
| FUL | 19 | 18 | 12 | Mid-table defence (DEFW 1.03) against modest attacks: TOT(H) 0.30, NEW(A) 0.25, AVL(H) 0.25 |
| NFO | 12 | 9 | 6 | Own defence: DEFW 0.94, rating rank 6; HUL(H) 0.39 ± and FUL(H) 0.34 |
| SUN | 14 | 12 | 8 | HUL(H) 0.36 ± and COV(H) 0.36 ± carry the clean-sheet sum |
| COV | 10 | 19 | 17 | Own weakness on both sides (ATT 0.76, DEFW 1.14); FDR ignores it |
| MUN | 8 | 8 | 16 | Own defence: DEFW 1.12, rating rank 17; the attack agrees with FDR |
| BRE | 6 | 3 | 13 | Own defence: DEFW 1.09, rating rank 15; the attack is better than FDR |
| AVL | 5 | 11 | 10 | FDR 3 for LEE(H), but LEE have DEFW rating rank 2; own ATT 1.01 is mid-table |
| EVE | 9 | 14 | 14 | Own ATT 0.91 and DEFW 1.09; LEE(A) is 0.96 for attack |
| BOU | 4 | 5 | 9 | Four away matches of six hold P(CS) down: BHA(A) 0.18, NFO(A) 0.21 |
| CHE | 2 | 6 | 7 | Own DEFW 1.03 (rating rank 11); FDR 2 for CRY(A), model P(CS) 0.21 |

## Swings

GW20–22 against GW17–19.

- Club BRE turns hard from GW20 (Δ Σλ_att -1.31, Δ ΣP(CS) -0.22): ARS(A), BHA(H), EVE(A) after IPS(A), COV(A), CRY(H).
- Club EVE turns easy from GW20 (+0.76, +0.09): AVL(H), COV(A), BRE(H).
- Club AVL turns easy from GW20 (+0.75, +0.08): EVE(A), MUN(H), FUL(A).
- Club CHE turns hard from GW20 (-0.59, -0.17). By fixture the drop is GW22 LEE(A) 1.15; GW20 1.80 and GW21 1.68 stay strong.
- Club MCI turns hard from GW20 (-0.48, -0.19). The low point is GW20 LEE(A) 1.34; GW21 NFO(H) is 1.85.

## Blanks and doubles

- Blanks GW17–22: none. Doubles GW17–22: none. Unscheduled fixtures: 0.
- Set-1 chips expire at the GW19 deadline, with no double gameweek before it. No double in the window supports an early set-2 chip either.

## Uncertainty flags

- Promoted clubs (IPS, COV, HUL): HIGH; band kept on every row.
- Clipping: TOT 13 clips; CHE, AVL and IPS 12 each, over 16 matches. Round 16 clipped 10 of 40 implied ratings, so single-match moves for ARS, FUL, LEE, EVE, IPS and MUN's attack understate the raw match.
- Level of scoring: league xG 3.07 per match against base 2.87 (+6.8%), mostly at home (1.70). Absolute λ may read low and P(CS) high; club order is not affected.
- Samples: every club has 16 matches. 21 player-rounds (1.22 xG) were recovered from event-live.
- Congestion: the GW19 deadline is 1 January, so GW17–19 fall close together. Kickoff dates are not in this agent's inputs; the ratings carry no rest or rotation adjustment.
- Cups: no cup or European fixture data in this agent's inputs; later fixtures could move for cup ties.

## Scheduled checks

- GW18: check ARS DEFW 0.77 (rating rank 1) after r17 CRY(A); r16 MUN(H) was impDEFW 1.80*.
- GW18: check MUN DEFW 1.12 (rating rank 17) after r17 NFO(H); one good match (ARS(A) 0.60) drove the -0.04.
- GW18: confirm BRE turns hard from GW20 (Δ Σλ_att -1.31) after r17 IPS(A).
- GW18: confirm EVE and AVL turn easy from GW20 (Δ Σλ_att +0.76 and +0.75) after r17 SUN(H) and LEE(H).
- GW18: check LEE DEFW 0.79 (rating rank 2) after r17 AVL(A); CS rank 2 (Σ 1.99) rests on it.
- GW18: GW17 banded rows LIV v HUL (A) 0.38 ±, CHE v COV (A) 0.30 ±, BRE v IPS (A) 0.25 ±; in the GW17 retro, check C12 on both halves (largest term unauditable until C17).
- GW18: GW19 is the last set-1 week; re-read ARS v IPS (H) 0.43 ±, LIV v COV (H) 0.43 ±, SUN v HUL (H) 0.36 ± before any set-1 chip decision.
- GW18: re-check blanks and doubles once GW23 enters the window (set-2 chip planning).

### GW17 resolution of last week's checks

- LIV turns easy from GW19 — partly confirmed: COV(H) 2.00 ± and CRY(H) 2.18 are the peaks, with SUN(A) 1.52 between them. ATT 1.14 (-0.01, level rating rank 4) after r16 TOT(H) impATT 1.09.
- MCI turns hard from GW19 — confirmed, smaller: GW19 TOT(H) 1.62, GW20 LEE(A) 1.34, then GW21 NFO(H) 1.85. ATT 1.28 (-0.02) after r16 HUL(H) impATT 1.04. A GW19–20 captaincy plan on MCI faces both low rows.
- BRE DEFW — 1.09 (+0.00, rating rank 15) after r16 NEW(H) impDEFW 1.25; the P(CS) drop stands (GW20 0.14, GW21 0.19).
- CRY DEFW — 1.24 (-0.02, rating rank 19) after r16 SUN(A) impDEFW 0.97; still CS rank 20 (Σ 0.93).
- CHE ATT — 1.09 (-0.01) after r16 AVL(H) impATT 0.98; GW17–21 λ_att holds at 1.65–1.81, GW22 LEE(A) falls to 1.15.
- GW16 banded rows — GW16 retro C12: attacking half consistent (BHA at home to IPS; Haaland against HUL). xG conceded: MCI 0.41, BOU 1.24, BHA 1.39. Largest term unauditable until C17.
- GW19 set-1 rows — ARS v IPS (H) 0.43 ± (was 0.45), LIV v COV (H) 0.43 ± (was 0.44), SUN v HUL (H) 0.36 ± (was 0.35).
- Blanks and doubles with GW22 in the window — none.
