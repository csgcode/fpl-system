# GW15 fixture analysis (window GW15–20)

Source: `uv run python -m fpl fixtures-rate --gw 15` — 14 rounds, 140 matches;
clipped 172 of 560 implied ratings (round 14: 11 of 40); league xG per match
home 1.65, away 1.34, total 2.99 vs base 2.87 (+4.3%). All numbers below are
quoted from `fixtures-tables.md`.

## Headline

- Best attacking run: ARS, ATT rank 1, Σλ_att 11.38 (BOU(H) 1.64, MUN(H) 2.11,
  CRY(A) 1.93, FUL(A) 1.54, IPS(H) 2.25 ±, BRE(H) 1.91). MCI ATT rank 2 (10.82),
  BRE ATT rank 3 (10.45).
- Best defensive run: ARS, CS rank 1, ΣP(CS) 2.19. LIV CS rank 2 (2.09), LEE
  CS rank 3 (1.96).
- Weakest runs: HUL ATT rank 20 (Σ 5.82, every row banded); CRY CS rank 20
  (Σ 0.92). Low on both tickers: IPS ATT rank 16 / CS rank 19, COV ATT rank 19
  / CS rank 17.
- Largest swings (GW18–20 minus GW15–17): MCI −1.32 Σλ_att / −0.09 ΣP(CS);
  CHE +0.88 / +0.09; BOU +0.85 / −0.12; BHA −0.67 / −0.15; LIV +0.62 / −0.05.
- Blanks: none. Doubles: none. Unscheduled fixtures: 0. GW20 is now in the
  window.

## What changed

Every rating moved by 0.04 or less this week. The largest moves and the
round-14 match behind each:

| Club | Rating | Now | Δ gw14 | Round 14 match | r14 xG / xGA | r14 implied |
|---|---|---:|---:|---|---|---|
| CHE | ATT | 1.10 | +0.04 | LIV(H) | xG 2.91 | impATT 1.80* |
| CHE | DEFW | 1.02 | -0.04 | LIV(H) | xGA 0.65 | impDEFW 0.55* |
| EVE | ATT | 0.96 | +0.04 | FUL(H) | xG 2.64 | impATT 1.68 |
| LIV | ATT | 1.14 | -0.04 | CHE(A) | xG 0.65 | impATT 0.55* |
| FUL | DEFW | 1.00 | +0.04 | EVE(A) | xGA 2.64 | impDEFW 1.80* |
| IPS | DEFW | 1.26 | -0.04 | LEE(A) | xGA 1.14 | impDEFW 0.70 |
| ARS | ATT | 1.16 | -0.03 | TOT(A) | xG 0.92 | impATT 0.71 |
| ARS | DEFW | 0.72 | +0.03 | TOT(A) | xGA 1.52 | impDEFW 1.19 |
| BRE | ATT | 1.15 | +0.03 | MCI(H) | xG 2.23 | impATT 1.80* |
| CRY | ATT | 0.99 | -0.03 | AVL(A) | xG 0.62 | impATT 0.55* |
| AVL | DEFW | 1.02 | -0.03 | CRY(H) | xGA 0.62 | impDEFW 0.55* |
| EVE | DEFW | 1.05 | +0.03 | FUL(H) | xGA 1.63 | impDEFW 1.63 |

LIV ATT 1.14 now shares ATT rating rank 4 with BOU; ARS DEFW 0.72 stays DEFW
rating rank 1.

## Corrections applied

- C4 (A2) — revised, see C12. Carried; applied only through C12.
- C5 (A2, A4) — retired — satisfied. No action.
- C12 (A2) — active (GW14 retro: "consistent — attacking side above
  prediction against promoted clubs … and BOU's defence below at home to HUL";
  largest term unauditable until C17). Applied this week as follows:
  - The band is two-sided: every promoted-club fixture carries `band` in
    fixtures.json and `±` in both the attack and defence tickers, so attacking
    terms against IPS, HUL and COV are flagged as well as P(CS).
  - Central estimates are not shrunk: every λ_att and P(CS) quoted here is the
    command's central value; the band is never subtracted from them in this file.
  - Banded rows: 34. The full list of banded rows with P(CS) ≥ 0.30 is the
    `## Promoted band` table in `fixtures-tables.md`: ARS v IPS (H) GW19 0.45,
    LIV v COV (H) GW19 0.42, MCI v HUL (H) GW16 0.41, BOU v COV (H) GW16 0.39,
    LEE v HUL (A) GW18 0.39, TOT v HUL (A) GW15 0.38, NFO v HUL (H) GW20 0.38,
    LIV v HUL (A) GW17 0.36, BHA v IPS (H) GW16 0.35, SUN v HUL (H) GW19 0.35,
    AVL v COV (A) GW15 0.30, CHE v COV (A) GW17 0.30.
  - Selection rule: the optimizer's band-low test (agents/squad-optimizer.md
    § Promoted-club band) — not restated here.

## Promoted clubs

All three ratings are an ASSUMPTION, uncertainty HIGH. The band stays on
their rows until a retro correction releases it; that is not A2's decision.

| Club | ATT prior | ATT | ATT rating rank | DEFW prior | DEFW | DEFW rating rank | n | clips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| IPS | 0.70 | 0.83 | 18 | 1.26 | 1.26 | 20 | 14 | 10 |
| HUL | 0.62 | 0.78 | 19 | 1.36 | 1.08 | 15 | 14 | 7 |
| COV | 0.68 | 0.77 | 20 | 1.30 | 1.13 | 17 | 14 | 6 |

- HUL and COV defences now rate better than their priors (DEFW 1.08 rank 15,
  1.13 rank 17), ahead of MUN (1.18, rank 18) and CRY (1.25, rank 19). IPS is
  DEFW rating rank 20.
- All three attacks have risen above their priors but still hold ATT rating
  ranks 18–20.
- With 14 matches each, the prior weight (k 4.0 attack, 3.0 defence for
  promoted clubs) is now small against the data; the remaining uncertainty is
  the C12 inflated-totals reading, which the band carries.

## FDR vs model

FDR rank 1 = easiest run. The FDR ranks opponents only; the model's tickers
also include the club's own ATT or DEFW, which explains most gaps.

| Club | FDR rank | ATT rank | CS rank | Gap | Reason |
|---|---:|---:|---:|---|---|
| TOT | 20 | 17 | 6 | FDR−CS +14 | TOT's own DEFW 0.80 (rating rank 3) lifts every clean-sheet row; FDR scores only the opponents. |
| CRY | 18 | 10 | 20 | FDR−ATT +8 | Model rates CRY's opponents' defences weaker than FDR does: MUN DEFW 1.18 (rank 18), BRE 1.07 (rank 14); GW15 MUN(H) λ 1.80. |
| BRE | 4 | 3 | 11 | FDR−CS −7 | BRE's own DEFW 1.07 (rating rank 14) caps its P(CS) despite easy opponents. |
| MCI | 8 | 2 | 4 | FDR−ATT +6 | MCI's own ATT 1.29 (rating rank 1) outweighs a mid-table opponent set. |
| LEE | 9 | 11 | 3 | FDR−CS +6 | LEE's own DEFW 0.79 (rating rank 2) drives clean-sheet odds. |
| NFO | 3 | 8 | 5 | FDR−ATT −5 | Easy opponents, but NFO's own ATT 1.00 (rating rank 9) is middling. |
| SUN | 7 | 12 | 9 | FDR−ATT −5 | SUN's own ATT 0.89 (rating rank 14) limits output against easy opponents. |
| EVE | 10 | 15 | 14 | FDR−ATT −5 | EVE's own ATT 0.96 (rating rank 13); faces NFO (DEFW rank 7) and LEE (DEFW rank 2). |
| FUL | 13 | 18 | 12 | FDR−ATT −5 | FUL's own ATT 0.88 (rating rank 16); faces LEE, ARS and TOT, DEFW ranks 2, 1 and 3. |

## Swings

- MCI turns hard from GW18 (Σλ_att −1.32, ΣP(CS) −0.09): CHE(H) 2.03,
  HUL(H) 2.15 ±, NEW(A) 1.89, then EVE(A) 1.80, TOT(H) 1.59, LEE(A) 1.36.
- BOU turns easy from GW18 in attack (+0.85) but harder in defence (−0.12):
  ARS(A) 1.09 in GW15; CRY(A) 1.90 and AVL(H) 1.79 in GW18–19.
- CHE turns easy from GW18 (+0.88, +0.09): IPS(A) 1.84 ±, NEW(H) 1.86,
  CRY(A) 1.83, after MCI(A) 1.27 in GW15.
- BHA turns hard from GW18 (−0.67, −0.15): IPS(H) 2.19 ± in GW16, then
  TOT(A) 1.20 in GW18.
- LIV turns easy from GW18 in attack (+0.62, −0.05): COV(H) 1.98 ± in GW19.

## Blanks and doubles

- GW15–20: no blank gameweeks, no double gameweeks, 0 unscheduled fixtures.
- Set-1 chips expire at the GW19 deadline (18:30 UTC, 1 Jan 2027). No
  DGW/BGW lever in GW15–19. GW19 rows with att score 10: ARS v IPS (H)
  λ_att 2.25 / P(CS) 0.45 ±, BRE v CRY (H) 2.21, BHA v MUN (H) 2.05, LIV v
  COV (H) 1.98 / 0.42 ±. Both GW19 rows with P(CS) ≥ 0.40 are banded.
- Set 2 (GW20–38): GW20 is single fixtures for every club.

## Uncertainty flags

- Promoted clubs IPS, HUL, COV: ASSUMPTION, HIGH; 34 banded rows.
- Heavy clipping: 172 of 560 implied ratings clipped (round 14: 11 of 40).
  Clip counts of 11 or more: TOT 13, CHE 12, AVL 11. TOT's DEFW 0.80 and CHE's swings rest
  on many 0.55*/1.80* readings.
- League xG per match is 2.99 against the base 2.87 (+4.3%); every λ is scaled
  by the base, so absolute λ values may run low across the board while ranks
  are unaffected.
- Large drift from prior: MUN DEFW 1.18 vs prior 0.87; CHE ATT 1.10 vs 1.37;
  BHA ATT 1.13 vs 0.90; LEE DEFW 0.79 vs 1.03; TOT DEFW 0.80 vs 0.98.
- Congested schedule: GW16–19 run through the festive period up to the GW19
  deadline on 1 Jan 2027; rotation risk sits with the player analyst. Cup and
  European involvement are not in this command's inputs.

## Scheduled checks

- GW16: confirm MCI turns hard from GW18 (Σλ_att −1.32) after round 15 MCI v CHE (H), before any GW18–20 captaincy plan.
- GW16: check CHE ATT 1.10 (Δ +0.04 on r14 LIV(H) impATT 1.80*) after r15 at MCI (A); CHE's easy GW16–20 run rests on it.
- GW16: check LIV ATT 1.14 (Δ −0.04 on r14 CHE(A) impATT 0.55*) after r15 LEE(H).
- GW16: check MUN DEFW 1.18 (rating rank 18, prior 0.87) after r15 at CRY (A).
- GW16: GW15 banded clean-sheet rows TOT v HUL (A) 0.38 ± and AVL v COV (A) 0.30 ±; in the GW15 retro, check whether either was a selected player's largest defensive EP term (C12; unauditable until C17).
- GW16: GW19 is the last set-1 week and both its high-CS rows (ARS v IPS 0.45 ±, LIV v COV 0.42 ±) are banded; re-read them before any set-1 Bench Boost earmark.
- GW16: re-check blanks and doubles once GW21 enters the window (set-2 chip planning).

### GW15 resolution of last week's checks

- CHE, BRE easy / AVL hard from GW16 — confirmed. CHE GW16–20 λ_att 1.73–1.86;
  BRE GW16–19 1.95, 1.93 ±, 1.73 ±, 2.21 (then ARS(A) 1.10 in GW20); AVL
  GW16–20 1.33, 1.19, 1.27, 1.20, 1.37.
- MCI ATT — 1.29 (Δ +0.02) after r14 BRE(A) impATT 1.80*; no second low
  reading, the captaincy anchor holds (ATT rating rank 1).
- NFO DEFW — 0.93 (Δ +0.02) after r14 BHA(H) impDEFW 1.30; DEFW rating rank 7.
- Bottom of DEFW — IPS 1.26 (rank 20, Δ −0.04, r14 LEE(A) impDEFW 0.70);
  CRY 1.25 (rank 19, Δ −0.01, r14 AVL(A) impDEFW 1.29).
- GW14 banded rows — GW14 retro C12: "consistent"; BOU's defence below
  prediction at home to HUL; largest term unauditable until C17.
- Blanks/doubles with GW20 in window — none.
