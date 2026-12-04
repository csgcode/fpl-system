# GW14 fixture analysis (window GW14–19)

Numbers come from `fpl fixtures-rate --gw 14` and `data/analysis/gw14/fixtures-tables.md`
(13 rounds, 130 matches; league xG per match home 1.63, away 1.36, total 2.99 vs
base 2.87, +4.2%).

## Headline

- **Best attacking run:** MCI, ATT rank 1, Σλ_att 11.22 — BRE(A) 1.79, CHE(H) 2.07,
  HUL(H) 2.15 ±, NEW(A) 1.89, EVE(A) 1.72, TOT(H) 1.60. ARS is ATT rank 2 at 11.02,
  BRE ATT rank 3 at 10.62.
- **Best defensive run:** ARS, CS rank 1, ΣP(CS) 2.34 — every week between 0.34 and
  0.46, ending IPS(H) 0.46 ±. LIV CS rank 2 at 2.09, LEE CS rank 3 at 2.06.
- **Worst combined run:** no club sits bottom on both tickers. HUL is ATT rank 20
  (Σ 5.92) and CS rank 15 (1.18); IPS is CS rank 20 (0.83) and ATT rank 16 (7.01);
  COV is rank 18 on both (6.65 / 1.04). All three are promoted, so every row is banded.
  The worst non-promoted run is CRY: CS rank 19 (0.88), ATT rank 11.
- **Largest swings (GW17–19 minus GW14–16):** CHE +1.00 λ_att / +0.25 P(CS) turns easy;
  AVL −1.09 / −0.13 turns hard. BRE +0.96, LIV +0.81, ARS +0.76 turn easy on attack;
  MCI −0.80 turns harder on attack while its P(CS) holds (+0.05).
- **Blanks / doubles:** none in GW14–19; unscheduled fixtures 0.

## What changed

Every rating moved by 0.05 or less after round 13; the frame is stable.

| Club | Rating | Δ | Driving match (r13) |
|---|---|---:|---|
| NFO | DEFW 0.91 | +0.05 | HUL(A): xGA 1.95, impDEFW 1.80* (clipped) |
| MCI | ATT 1.27 | −0.04 | LEE(H): xG 1.03, impATT 0.65 |
| BRE | DEFW 1.06 | +0.03 | ARS(H): xGA 2.92, impDEFW 1.72 |
| AVL | DEFW 1.05 | +0.03 | EVE(H): xGA 2.06, impDEFW 1.65 |
| SUN | DEFW 1.02 | +0.03 | LIV(A): xGA 2.71, impDEFW 1.49 |
| CRY | DEFW 1.26 | −0.03 | CHE(A): xGA 1.86, impDEFW 0.88 |
| FUL | DEFW 0.96 | −0.03 | TOT(A): xGA 0.49, impDEFW 0.55* |
| ARS | ATT 1.19 | +0.03 | BRE(A): xG 2.92, impATT 1.80* |
| LIV | ATT 1.18 | +0.03 | SUN(H): xG 2.71, impATT 1.73 |
| EVE | ATT 0.92 | +0.03 | AVL(A): xG 2.06, impATT 1.63 |
| NEW | ATT 0.90 | +0.03 | MUN(H): xG 1.97, impATT 1.47 |
| HUL | ATT 0.79 | +0.03 | NFO(H): xG 1.95, impATT 1.27 |
| LEE | ATT 1.01 | −0.03 | MCI(A): xG 0.50, impATT 0.55* |
| NFO | ATT 1.00 | −0.03 | HUL(A): xG 1.07, impATT 0.59 |

MCI's −0.04 comes from an implied ATT of 0.65, against 0.95–1.79 in the other twelve
rounds; it keeps ATT rating rank 1 (1.27).

## Corrections applied

| C# | Status (gw13 retro) | Application this gameweek |
|---|---|---|
| C4 | revised — see C12 | Carried through C12; its prohibition stands for defensive terms only. |
| C5 | retired — satisfied | Nothing to apply. |
| C12 | active — untested | The band is two-sided: every promoted-club row carries `±` on both λ_att and P(CS) in the tickers and detail tables (banded rows: 36). The central attacking estimate of a club facing a promoted side is not shrunk — e.g. BHA v IPS (H) GW16 λ_att 2.26, MCI v HUL (H) GW16 2.15, ARS v IPS (H) GW19 2.38 are the model's figures as printed. The full list of band rows with P(CS) ≥ 0.30 is the `## Promoted band` table in `fixtures-tables.md`: GW19 ARS v IPS (H) 0.46; GW19 LIV v COV (H) 0.44; GW16 MCI v HUL (H) 0.41; GW14 LEE v IPS (H) 0.40; GW16 BOU v COV (H) 0.39; GW14 BOU v HUL (H) 0.38; GW15 TOT at HUL (A) 0.37; GW17 LIV at HUL (A) 0.37; GW18 LEE at HUL (A) 0.37; GW16 BHA v IPS (H) 0.35; GW19 SUN v HUL (H) 0.34; GW14 MUN v COV (H) 0.31. Whether any of these may carry a selected player's largest defensive term is the optimizer's band-low test (agents/squad-optimizer.md § Promoted-club band). |

## Promoted clubs

IPS, HUL and COV ratings are an ASSUMPTION, uncertainty HIGH, and stay banded until a
retro correction releases them.

| Club | ATT (rank) | DEFW (rank) | Δ ATT / Δ DEFW | Note |
|---|---|---|---|---|
| IPS | 0.85 (17) | 1.30 (20) | −0.02 / +0.02 | DEFW rating rank 20; r13 COV(A) impDEFW 1.80*; clips 9. |
| HUL | 0.79 (19) | 1.10 (15) | +0.03 / −0.02 | Defence well inside its 1.36 prior; attack ATT rating rank 19. |
| COV | 0.76 (20) | 1.13 (17) | +0.02 / +0.00 | ATT rating rank 20; DEFW held at 1.13 after r13 IPS(H) impDEFW 1.16. |

The band applies to both sides of every row involving these clubs. Selection on
banded rows follows the optimizer's band-low test (agents/squad-optimizer.md
§ Promoted-club band).

## FDR vs model

FDR grades only the opponent; the model also carries the club's own ATT and DEFW and
rates opponents on this season's xG. Clubs with FDR rank 5 or more places from ATT
rank or CS rank:

| Club | FDR rank | ATT rank | CS rank | Why they differ |
|---|---:|---:|---:|---|
| MCI | 11 | 1 | 4 | FDR 3.17 (BRE(A) and CHE(H) are FDR 4) ignores MCI's own ATT 1.27 (rating rank 1) and DEFW 0.85 (rank 5). FDR−ATT +10, FDR−CS +7. |
| TOT | 19 | 19 | 8 | FDR−CS +11: TOT DEFW 0.82 is rating rank 3, so its clean-sheet odds hold up against a hard-graded run; HUL (A) GW15 0.37 ± is banded. |
| BRE | 2 | 3 | 10 | FDR−CS −8: easy-graded run but BRE DEFW 1.06 (rating rank 13); MCI(H) GW14 P(CS) 0.17. |
| SUN | 5 | 12 | 9 | FDR−ATT −7: easy grading, but SUN ATT 0.90 (rating rank 14). |
| EVE | 8 | 15 | 13 | FDR−ATT −7, FDR−CS −5: EVE ATT 0.92 (rank 13) and DEFW 1.02 (rank 10) are both mid-to-weak. |
| MUN | 9 | 9 | 16 | FDR−CS −7: MUN DEFW 1.17 (rating rank 18); ARS(A) GW16 P(CS) 0.12, BHA(A) GW19 0.13. |
| LIV | 7 | 6 | 2 | FDR−CS +5: LIV DEFW 0.82 (rating rank 3); two banded rows, HUL(A) GW17 0.37 ± and COV(H) GW19 0.44 ±. |
| CHE | 12 | 7 | 12 | FDR−ATT +5: CHE ATT 1.06 (rank 7) and two banded away rows, COV(A) GW17 1.59 ± and IPS(A) GW18 1.83 ±. |
| CRY | 16 | 11 | 19 | FDR−ATT +5: MUN(H) GW15 λ_att 1.84 against a MUN DEFW of 1.17 that FDR does not see. |
| HUL | 20 | 20 | 15 | FDR−CS +5: HUL DEFW 1.10 (rank 15) is better than its FDR implies. Promoted: every row banded. |

## Swings

- CHE turns easy from GW16: LIV(H) 1.34 and MCI(A) 1.20 give way to AVL(H) 1.71,
  COV(A) 1.59 ±, IPS(A) 1.83 ±, NEW(H) 1.83 (Δ +1.00 λ_att, +0.25 P(CS)).
- AVL turns hard from GW16: CRY(H) 1.88 and COV(A) 1.46 ±, then CHE(A) 1.37, LEE(H) 1.21,
  LIV(H) 1.22, BOU(A) 1.19 (Δ −1.09, −0.13).
- BRE turns easy from GW16: MCI(H) 1.47 and FUL(A) 1.43, then NEW(H) 1.93,
  IPS(A) 1.94 ±, COV(A) 1.68 ±, CRY(H) 2.17 (Δ +0.96, +0.09).
- LIV turns easy from GW17: HUL(A) 1.73 ±, AVL(A) 1.65, COV(H) 2.05 ± (Δ +0.81, +0.13).
- MCI turns hard (attack) from GW17: CHE(H) 2.07 and HUL(H) 2.15 ± in GW15–16, then
  NEW(A) 1.89, EVE(A) 1.72, TOT(H) 1.60 (Δ −0.80 λ_att; P(CS) +0.05).

## Blanks and doubles

None in GW14–19; no unscheduled fixtures. A chip aimed at a blank or double has
nothing to target inside this window.

## Uncertainty flags

- **Promoted clubs:** IPS, HUL, COV — 36 banded rows, HIGH uncertainty both ways (C12).
- **Clipping:** 161 of 520 implied ratings clipped (round 13: 8 of 40). TOT carries 12
  clips; CHE, NFO, AVL and SUN 10 each; their ratings lean on the prior more than
  the raw xG suggests.
- **League scoring:** league xG per match 2.99 runs +4.2% above the 2.87 base, so λ
  values sit slightly low against this season's scoring.
- **Samples:** every club n = 13; no thin samples.
- **Congestion / cups:** GW17–19 fall in the holiday period; my inputs carry no cup
  draw or kickoff spacing, so rotation risk from congestion is not rated here — the
  player analyst owns it.

## Scheduled checks

- GW15: confirm CHE and BRE turn easy and AVL turns hard from GW16, after round 14 (CHE v LIV, BRE v MCI, AVL v CRY), before transfers aimed at GW16–18.
- GW15: check MCI ATT 1.27 (Δ −0.04 on r13 LEE(H) impATT 0.65) after r14 BRE(A) — a second low implied ATT would move the captaincy anchor.
- GW15: check NFO DEFW 0.91 (Δ +0.05 on r13 HUL(A) impDEFW 1.80*) after r14 BHA(H).
- GW15: check the bottom of the DEFW table — IPS 1.30 (rank 20), CRY 1.26 (rank 19) — after r14 IPS at LEE (A) and CRY at AVL (A).
- GW15: GW14 banded clean-sheet rows LEE v IPS (H) 0.40 ±, BOU v HUL (H) 0.38 ±, MUN v COV (H) 0.31 ±; in the GW14 retro, check whether any was a selected player's largest defensive EP term (C12; unauditable until C17).
- GW15: re-check blanks and doubles once GW20 enters the window (set-2 chip planning; set 1 expires at the GW19 deadline).
