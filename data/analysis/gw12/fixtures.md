# GW12 fixture analysis (window GW12–17)

Source: `uv run python -m fpl fixtures-rate --gw 12` → `data/analysis/gw12/fixtures.json`,
`data/analysis/gw12/fixtures-tables.md`. 11 rounds, 110 matches; clipped 147 of 440
implied ratings (round 11: 18 of 40); league xG per match home 1.64, away 1.35,
total 2.99 vs base 2.87 (+4.2%). Every number below is quoted from those outputs.

## Headline

- **Best attacking run:** MCI — ATT rank 1, Σλ_att 11.25 (ARS(A) 1.23, LEE(H) 1.71,
  BRE(A) 1.77, CHE(H) 2.22, HUL(H) 2.34 ±, NEW(A) 1.98). The back half is the
  prize: GW15–17 are MCI's three highest rows. Next: BHA ATT rank 2, Σ 10.24.
- **Best defensive run:** ARS — CS rank 1, ΣP(CS) 2.05, every row 0.29–0.39 with
  no promoted-club dependence. LIV CS rank 2 (1.98), BOU CS rank 3 (1.90).
- **Worst combined run:** HUL — ATT rank 20 (Σ 6.00) and CS rank 20 (Σ 1.04), all
  six rows banded. CRY's defence is next worst (CS rank 19, Σ 1.05) despite
  ATT rank 9.
- **Largest swings (GW15–17 minus GW12–14):** MCI +1.83 λ_att / +0.25 P(CS);
  ARS +1.17 / +0.05; BOU −0.98 / −0.04; AVL −0.95 / −0.03; BHA +0.82 / +0.20;
  BRE +0.81 / +0.22; MUN −0.78 / −0.21.
- **Blanks / doubles:** none in GW12–17; unscheduled fixtures 0.

## What changed

Rating moves since GW11 are small (max |Δ| 0.05); each was driven by one round-11
match, most of them clipped.

| Club | Rating | Now | Δ gw11 | Driver (round 11) |
|---|---|---:|---:|---|
| AVL | DEFW | 1.04 | -0.05 | SUN(H): xGA 0.25, impDEFW 0.55* |
| BHA | DEFW | 0.97 | +0.05 | HUL(A): xGA 1.83, impDEFW 1.80* |
| CHE | ATT | 1.07 | -0.04 | LEE(H): xG 0.64, impATT 0.55* |
| CHE | DEFW | 1.09 | +0.04 | LEE(H): xGA 2.77, impDEFW 1.80* |
| MUN | ATT | 1.02 | -0.04 | LIV(A): xG 0.64, impATT 0.57 |
| SUN | ATT | 0.94 | -0.04 | AVL(A): xG 0.25, impATT 0.55* |
| NEW | ATT | 0.88 | +0.04 | ARS(H): xG 1.70, impATT 1.58 |
| BRE | DEFW | 1.01 | -0.04 | EVE(H): xGA 0.24, impDEFW 0.55* |
| LEE | DEFW | 0.84 | -0.04 | CHE(A): xGA 0.64, impDEFW 0.55* |
| BOU | DEFW | 0.89 | +0.04 | NFO(H): xGA 2.00, impDEFW 1.63 |
| NFO | DEFW | 0.88 | +0.04 | BOU(A): xGA 2.89, impDEFW 1.66 |

Smaller moves of note: LIV ATT +0.03 (MUN(H) xG 4.35, impATT 1.80*), LEE ATT +0.03
(CHE(A) xG 2.77, 1.80*), BOU ATT +0.03 (NFO(H) xG 2.89, 1.80*), BRE ATT +0.03
(EVE(H) xG 2.56, 1.66), MUN DEFW +0.03 (LIV(A) xGA 4.35, 1.80*), HUL DEFW +0.03
(BHA(H) xGA 2.24, 1.80*).

GW11 scheduled checks, resolved:
- MCI easy / TOT hard from GW14 (GW11 window): the swing window has rolled to
  GW15–17 vs GW12–14. MCI still turns easy, now +1.83 (from GW15). TOT no longer
  turns hard in this window: Δ Σλ_att +0.12, Δ ΣP(CS) −0.08 — its hard GW14
  ARS(H) row (0.93 / 0.28) now sits in the first half.
- CRY DEFW: holds — 1.27, +0.02, DEFW rating rank 20 after COV(A) xGA 2.06,
  impDEFW 1.80*.
- MUN ATT / AVL DEFW: both reversed in round 11 — MUN ATT 1.02 (−0.04), AVL DEFW
  1.04 (−0.05). The r10 one-match moves did not persist.
- SUN ATT: reversed — 0.94 (−0.04) after AVL(A) xG 0.25, impATT 0.55*.
- C12 audit of GW11 banded rows: the GW11 retro reports it unauditable until C17
  ships; nothing further for A2 to do.

## Corrections applied

- **C12 — A2 — active (untested).** The promoted-club ±15pp band is two-sided.
  Defensive side: every promoted-band row with P(CS) ≥ 0.30 is listed in the
  `## Promoted band` table of `fixtures-tables.md` (banded rows: 34 in total).
  All 11 of those rows: GW12 LEE v COV (H) 0.43; GW16 MCI v HUL (H) 0.42;
  GW14 BOU v HUL (H) 0.41; GW16 BOU v COV (H) 0.41; GW15 TOT v HUL (A) 0.38;
  GW17 LIV v HUL (A) 0.38; GW14 LEE v IPS (H) 0.37; GW13 NFO v HUL (A) 0.36;
  GW14 MUN v COV (H) 0.32; GW16 BHA v IPS (H) 0.32; GW15 AVL v COV (A) 0.30.
  Each carries ±15pp. Attacking side: the same band applies to the non-promoted
  side's λ_att in every ± row, and the band never shrinks the central estimate.
  The ± rows with λ_att ≥ 1.70 in the Detail tables: GW12 CRY v HUL (H) 1.86,
  LEE v COV (H) 1.71; GW14 BOU v HUL (H) 2.07, LEE v IPS (H) 1.96, MUN v COV (H)
  1.71; GW16 MCI v HUL (H) 2.34, BHA v IPS (H) 2.21, BOU v COV (H) 1.96;
  GW17 BRE v IPS (A) 1.78, LIV v HUL (A) 1.76. Downstream (A3/A4) should read
  these as central estimates with wide error, in both directions.
- **C4 — A2 — revised, see C12.** Its prohibition stands for defensive terms only:
  a promoted-club fixture must never be a selected player's single largest
  defensive EP term. GW12 rows most exposed: LEE v COV (H) 0.43 ± (def score 10 in Detail GW12), so a LEE defender/GK bought for GW12 hits this rule
  directly; BOU (GW14 HUL, GW16 COV) and MCI (GW16 HUL) defenders are exposed later
  in the window.

## Promoted clubs

IPS, COV and HUL ratings are an ASSUMPTION with uncertainty HIGH. The promoted-club
band stays on their rows until a retro correction releases it; releasing it is not
A2's decision.

| Club | ATT prior | ATT | ATT rating rank | DEFW prior | DEFW | DEFW rating rank | n |
|---|---:|---:|---:|---:|---:|---:|---:|
| IPS | 0.70 | 0.89 | 15 | 1.26 | 1.25 | 19 | 11 |
| COV | 0.68 | 0.75 | 19 | 1.30 | 1.09 | 14 | 11 |
| HUL | 0.62 | 0.75 | 19 | 1.36 | 1.15 | 17 | 11 |

All three attacks have risen above prior; COV and HUL defences have improved
well beyond the GW1 assumption (DEFW 1.09 and 1.15 against 1.30 and 1.36), while
IPS's defence sits at its prior. 34 rows in the window are banded.

## FDR vs model

Clubs whose FDR rank is ≥5 places from ATT rank or CS rank (FDR rank 1 = easiest).

| Club | FDR rank | ATT rank | CS rank | Why they differ |
|---|---:|---:|---:|---|
| MCI | 19 | 1 | 6 | FDR punishes ARS(A), CHE(H), BRE(A); the model is driven by MCI's own ATT 1.32 (rating rank 1) and lands HUL(H) 2.34 ± in GW16. FDR badly understates MCI attack. |
| EVE | 4 | 16 | 13 | FDR sees soft opponents; EVE's own ATT 0.91 (rank 14) and DEFW 1.03 (rank 12) cap λ and P(CS). |
| AVL | 1 | 12 | 10 | Easiest FDR run, but AVL's own ATT 0.94 (rank 12) and DEFW 1.04 (rank 13) are middling; GW16 CHE(A) 1.36 / 0.18, GW17 LEE(H) 1.22. |
| ARS | 11 | 3 | 1 | FDR counts MCI, BRE, BOU as hard; ARS DEFW 0.70 (rank 1) keeps every P(CS) ≥ 0.29. |
| CHE | 5 | 8 | 15 | CHE DEFW has drifted to 1.09 (rank 14) from prior 0.90; GW15 MCI(A) 0.11. FDR overrates CHE clean sheets. |
| MUN | 7 | 11 | 16 | MUN DEFW 1.15 (rank 17) against prior 0.87; GW15 CRY(A) 0.16, GW16 ARS(A) 0.14. |
| IPS | 9 | 15 | 18 | Promoted; own ATT 0.89 / DEFW 1.25 (ranks 15 / 19). All rows banded. |
| BOU | 12 | 5 | 3 | Own ATT 1.17 (rank 2) and DEFW 0.89 (rank 7); two banded home games (HUL GW14, COV GW16). |
| TOT | 10 | 18 | 5 | Split club: DEFW 0.84 (rank 2) gives good P(CS), ATT 0.86 (rank 18) gives poor λ_att. FDR blends both. |
| NFO | 13 | 6 | 7 | NFO ATT 1.03 / DEFW 0.88 now beat their priors (0.92 / 1.00); FDR still prices NFO as an average side's opponents. |
| BRE | 14 | 7 | 12 | BRE ATT 1.07 (rank 6); GW16 NEW(H) 1.86, GW17 IPS(A) 1.78 ±. |
| CRY | 15 | 9 | 19 | Attack (rank 8 rating, HUL(H) 1.86 ±, MUN(H) 1.86) better than FDR says; FDR−CS −4 sits under threshold. |
| BHA | 2 | 2 | 8 | Attack agrees; defence DEFW 0.97 (rank 8) and GW13 BOU(A) 0.17, GW14 NFO(A) 0.21 drag CS rank. |
| FUL | 17 | 17 | 11 | FDR overrates opponent attacks: TOT (ATT rank 18), EVE (rank 14) give FUL P(CS) 0.27 / 0.25. |
| SUN | 8 | 13 | 9 | SUN ATT 0.94 (rank 12) and GW13 LIV(A) 1.06 pull attack below FDR. |

## Swings

Top 5 rows of the Swings table (Δ = GW15–17 minus GW12–14):

- MCI turns easy from GW15 (Δ Σλ_att +1.83, Δ ΣP(CS) +0.25).
- ARS turns easy from GW15 (+1.17 / +0.05) — attack only; defence is already top.
- BRE turns easy from GW15 (+0.81 / +0.22).
- BHA turns easy from GW15 (+0.82 / +0.20).
- BOU turns hard from GW15 (−0.98 / −0.04) — GW15 ARS(A) 1.09 / 0.21.

Also hard from GW15: AVL (−0.95 / −0.03) and MUN (−0.78 / −0.21, GW16 ARS(A)
0.95 / 0.14).

## Blanks and doubles

None in GW12–17: blanks none, doubles none, unscheduled fixtures 0. No chip
trigger from fixture structure in this window.

## Uncertainty flags

- Promoted clubs IPS, COV, HUL: ASSUMPTION, uncertainty HIGH; 34 banded rows,
  ±15pp two-sided per C12.
- Heavy clipping: 147 of 440 implied ratings clipped (round 11: 18 of 40). Clip counts of
  10 or more: TOT 11, CHE 10, AVL 10. Several round-11 moves (AVL, BHA, CHE,
  SUN, BRE, LEE DEFW/ATT) rest on a clipped match.
- League scoring 2.99 xG per match vs base 2.87 (+4.2%): λ for every row is on
  the base, so attack terms may run slightly low across the board.
- Prior still carries weight at n = 11 (k 5.7 attack / 4.0 defence); clubs far
  from prior (BHA ATT 1.15 vs 0.90, CHE ATT 1.07 vs 1.37, CRY DEFW 1.27 vs 0.97,
  MUN DEFW 1.15 vs 0.87, LEE DEFW 0.84 vs 1.03) can still move.
- Congested schedules / cup involvement: not visible in A2's inputs (the window
  runs through December); not assessed.

## Scheduled checks

- GW13: confirm MCI, ARS, BRE, BHA turn easy and BOU, AVL, MUN turn hard from GW15 after round 12, before transfers aimed at GW15–17.
- GW13: check whether CHE DEFW (1.09, +0.04) and CHE ATT (1.07, −0.04) hold after r12 NFO(A); both moved on clipped r11 LEE(H).
- GW13: check whether AVL DEFW (1.04, −0.05) holds after r12 IPS(A) and BHA DEFW (0.97, +0.05) after r12 NEW(H); both moved on one clipped match.
- GW13: check CRY DEFW (1.27, rating rank 20) after r12 HUL(H) — a promoted opponent, so a clean sheet there is weak evidence.
- GW13: GW12 banded clean-sheet row LEE v COV (H) 0.43 ±; in the GW12 retro, check whether it was a selected player's largest defensive EP term (C12; unauditable until C17).
