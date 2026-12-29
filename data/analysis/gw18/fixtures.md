# GW18 fixture analysis (window GW18–23)

Numbers: `data/analysis/gw18/fixtures-tables.md`, written by `fpl fixtures-rate`. `±` marks a row involving a promoted club.

## Headline

- **Best attacking run:** LIV, ATT rank 1 (Σλ_att 10.90), peaks CRY(H) GW21 2.18 and COV(H) GW19 2.04 ±. Next: ARS (10.54), then BOU (10.17).
- **Best defensive run:** ARS, CS rank 1 (Σ P(CS) 2.16), GW18 FUL(A) 0.36, GW19 IPS(H) 0.44 ±. Next: LEE (2.03), then LIV (1.86).
- **Both ends:** ARS (ATT rank 2, CS rank 1) and LIV (ATT rank 1, CS rank 3).
- **Worst combined run:** IPS (ATT rank 17, CS rank 19). HUL is ATT rank 20 and CRY is CS rank 20.
- **Largest swings (GW21–23 minus GW18–20):** CHE Δ Σλ_att -0.93, AVL +0.92, ARS -0.88, NFO -0.83 with Δ ΣP(CS) -0.41.
- **GW18 alone:** highest λ_att are MCI at EVE 1.88, BOU at CRY 1.82, CHE at IPS 1.77 ±. Highest P(CS) are LEE at HUL 0.38 ± and ARS at FUL 0.36.
- **Blanks and doubles:** none in GW18–23.

## What changed

Largest rating moves since GW17, with the round 17 match behind each.

| Club | Move | Round 17 match |
|---|---|---|
| LIV | DEFW +0.04 to 0.88 | HUL(A), xGA 1.57, impDEFW 1.64 |
| BHA | ATT +0.03 to 1.18 (rating rank 2) | FUL(A), xG 3.49, impATT 1.80* |
| MUN | ATT -0.03 to 1.07 | NFO(H), xG 0.62, impATT 0.55* |
| FUL | DEFW +0.03 to 1.06 | BHA(H), xGA 3.49, impDEFW 1.80* |
| HUL | DEFW +0.03 to 1.11 | LIV(H), xGA 2.91, impDEFW 1.80* |
| IPS | DEFW -0.03 to 1.22 | BRE(H), xGA 1.04, impDEFW 0.65 |

`*` = clipped, so the match was more extreme than the rating records. A higher DEFW is a weaker defence.

LIV moved both ways: ATT +0.02 to 1.16 (HUL(A), impATT 1.61) while the defence slipped.

**Form gaps of 0.10 or more:** none, for ATT or for DEFW.

## Corrections applied

- **C12 (active, addressed to A2) — applied.** The ±15pp band is two-sided: it covers P(CS) and the non-promoted side's attacking terms. No central λ_att against a promoted club was reduced because of the band. The rows it bears on for clean sheets are in the `## Promoted band` table of `fixtures-tables.md`. The GW17 retro found no new evidence, and the largest-term check stays unauditable until C17 ships.
- **C4 — revised, see C12.** Not applied separately.
- **C5 — retired, satisfied.** No action.
- The GW17 retro issued no new corrections.

## Promoted clubs

Each rating below is an ASSUMPTION with uncertainty HIGH. The band stays on their rows: no retro correction has released it.

| Club | ATT (prior) | DEFW (prior) | Uncertainty |
|---|---|---|---|
| IPS | 0.82 (0.70) | 1.22 (1.26) | HIGH |
| HUL | 0.78 (0.62) | 1.11 (1.36) | HIGH |
| COV | 0.77 (0.68) | 1.14 (1.30) | HIGH |

For squad selection the optimizer's band-low test applies: agents/squad-optimizer.md § Promoted-club band.

## FDR vs model

Every club 5 or more places away on ATT rank or CS rank.

| Club | FDR rank | ATT rank | CS rank | Why they differ |
|---|---:|---:|---:|---|
| CHE | 1 | 7 | 10 | FDR sees soft opponents; CHE's own ratings are mid-table (ATT rank 7, DEFW rank 11) |
| HUL | 5 | 20 | 14 | Kind opponents, but ATT 0.78 (rating rank 19) |
| ARS | 6 | 2 | 1 | FDR ignores own strength: DEFW 0.76 is rating rank 1 |
| BRE | 7 | 4 | 13 | Attack holds up; DEFW 1.09 (rating rank 14) costs clean sheets |
| LEE | 8 | 11 | 2 | DEFW 0.81 (rating rank 2) that FDR does not credit |
| TOT | 9 | 16 | 4 | DEFW 0.81 (rating rank 2) with ATT 0.88 (rating rank 15) |
| COV | 10 | 19 | 15 | ATT 0.77 (rating rank 20) wastes average fixtures |
| BHA | 11 | 5 | 11 | ATT 1.18 (rating rank 2) outweighs the opponents |
| IPS | 13 | 17 | 19 | DEFW 1.22 (rating rank 19) |
| MCI | 15 | 6 | 5 | ATT rating rank 1 and DEFW rating rank 4 outweigh a hard schedule |
| MUN | 16 | 9 | 18 | Attack is better than the schedule suggests; the defence is not |
| NFO | 17 | 10 | 6 | DEFW 0.92 (rating rank 6), plus FUL(H) and HUL(H) in GW19–20 |
| CRY | 18 | 12 | 20 | ATT 0.96 is mid-table; DEFW 1.22 (rating rank 19) matches the poor CS rank |
| EVE | 19 | 14 | 17 | FDR rates the run harder than the λ_att rows do |
| NEW | 20 | 15 | 16 | ATT 0.88 (rating rank 15) keeps it low, but not last as FDR has it |

**GW18 rows where FDR and `λ_att form` disagree (line at 1.44):**

- NEW v NFO (H): FDR 2, `λ_att form` 1.35 (season λ_att 1.25). NFO's defence is better than its FDR.
- AVL v LIV (H): FDR 4, `λ_att form` 1.55 (season λ_att 1.37).

The form figures are a reading only; expected points do not use them.

## Swings

The table compares GW21–23 with GW18–20, so each turn is dated GW21.

- NFO turns hard from GW21 (Δ Σλ_att -0.83, Δ ΣP(CS) -0.41): MCI(A) 1.13, BOU(H) 1.55, CHE(A) 1.44, after FUL(H) 1.70 and HUL(H) 1.78 ±.
- AVL turns easy from GW21 (+0.92, +0.20): MUN(H) 1.73, FUL(A) 1.42, IPS(H) 1.90 ±.
- CHE turns hard from GW21 (-0.93, -0.05): SUN(H) 1.68 is still good; the drop is LEE(A) 1.17 in GW22.
- ARS turns hard from GW21 (-0.88, -0.10): HUL(A) 1.70 ± and NEW(H) 1.88 hold up; the drop is MCI(A) 1.25 in GW23.
- LIV turns easy from GW21 (+0.78, -0.06): CRY(H) 2.18, MUN(A) 1.71, EVE(H) 1.95. GW19 COV(H) 2.04 ± is already a peak.

## Blanks and doubles

- Blanks: none. Doubles: none. Unscheduled fixtures: 0.
- For chip planning: no double gameweek is available to a set-1 chip, which expires at the GW19 deadline, and none is visible for set 2 through GW23.

## Uncertainty flags

- **Promoted clubs:** IPS, HUL, COV — HIGH; 32 banded rows in the window.
- **Samples:** none thin; all clubs have n = 17.
- **Heavy clipping:** 202 of 680 implied ratings are clipped. Clubs with 12 or more: AVL 13, TOT 13, CHE 12, NFO 12, CRY 12, FUL 12, IPS 12. Their ratings understate how far single matches swung.
- **Scoring level:** league xG per match is 3.05 against a base of 2.87 (+6.3%), so λ may run slightly low and P(CS) slightly high across all clubs.
- **Congestion:** the GW18 deadline is 29 Dec and the GW19 deadline 1 Jan, so rotation risk is raised for every club. The ratings do not model it; it belongs in the start probabilities.
- **Cups and Europe:** not in this agent's inputs, so not assessed.

## Scheduled checks

- GW19: last set-1 week; re-read ARS v IPS (H) 0.44 ±, LIV v COV (H) 0.41 ±, SUN v HUL (H) 0.35 ± before any set-1 chip decision.
- GW19: check LIV DEFW 0.88 (+0.04, rating rank 5) after r18 AVL(A); a second poor match lowers the COV(H) reading.
- GW19: check BHA ATT 1.18 (rating rank 2) after r18 TOT(A); r17 was impATT 1.80*.
- GW19: check MUN ATT 1.07 (-0.03) after r18 SUN(H); r17 was impATT 0.55*.
- GW19: check LEE DEFW 0.81 (rating rank 2) after r18 HUL(A); CS rank 2 (Σ 2.03) rests on it.
- GW19: GW18 banded rows LEE v HUL (A) 0.38 ±, BRE v COV (A) 0.28 ±, CHE v IPS (A) 0.27 ±; in the GW18 retro, check C12 on both halves (largest term unauditable until C17).
- GW19: confirm NFO turns hard and AVL turns easy from GW21 (Δ Σλ_att -0.83 and +0.92) after r18 NEW(A) and LIV(H).
- GW19: re-check blanks and doubles once GW24 enters the window (set-2 chip planning).

### GW18 resolution of last week's checks

- ARS DEFW — 0.76 (-0.01), still rating rank 1, after r17 CRY(A) impDEFW 0.55*.
- MUN DEFW — 1.11 (-0.01, rating rank 16) after r17 NFO(H) impDEFW 0.89; small further improvement.
- BRE turns hard from GW20 — partly: GW20 ARS(A) 1.12 is a one-week dip, then 1.59, 1.61 and 1.90. ATT 1.11 (-0.02) after r17 IPS(A) impATT 0.62.
- EVE and AVL turn easy from GW20 — AVL confirmed (1.46, 1.73, 1.42, 1.90 ±). EVE confirmed for GW20–22 only (1.35, 1.38 ±, 1.53), then LIV(A) 1.07.
- LEE DEFW — 0.81 (+0.02), rating rank 2 level with TOT, after r17 AVL(A) impDEFW 1.12; CS rank 2 stands.
- GW17 banded rows — the GW17 retro had no new C12 evidence. xG conceded: LIV 1.57, CHE 1.33, BRE 1.27. xG for: LIV 2.91, CHE 1.99, BRE 1.04.
- GW19 set-1 rows — ARS v IPS (H) 0.44 ± (was 0.43), LIV v COV (H) 0.41 ± (was 0.43), SUN v HUL (H) 0.35 ± (was 0.36).
- Blanks and doubles with GW23 in the window — none.
