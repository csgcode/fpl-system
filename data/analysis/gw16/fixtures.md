# GW16 fixture analysis (window GW16–21)

Numbers from `uv run python -m fpl fixtures-rate --gw 16` and
`data/analysis/gw16/fixtures-tables.md`. Model and formula: docs/ep-model.md §6.

Command summary: 15 rounds, 150 matches, 482 summaries, 29 player-rounds
(1.28 xG) recovered from event-live; clipped 182 of 600 implied ratings
(round 15: 10 of 40); league xG per match home 1.68, away 1.37, total 3.05 vs
base 2.87 (+6.3%); window gw16–21: 120 rows, blanks: none, doubles: none,
unscheduled fixtures: 0.

## Headline

- **Best attacking run: ARS** — Attack ticker ATT rank 1, Σ 11.53: MUN(H) 2.11,
  CRY(A) 1.98, FUL(A) 1.55, IPS(H) 2.22 ±, BRE(H) 1.98, HUL(A) 1.69 ±. MCI
  (ATT rank 2, Σ 10.80) and BOU (ATT rank 3, Σ 10.56) follow.
- **Best defensive run: ARS** — Defence ticker CS rank 1, Σ 2.25 (P(CS) 0.33–0.45
  every week). LIV (CS rank 2, Σ 2.13) and MCI (CS rank 3, Σ 2.02) follow.
- **Worst combined run: the three promoted clubs.** IPS (ATT rank 16, CS rank
  19), COV (ATT rank 18, CS rank 18) and HUL (ATT rank 20, CS rank 17) are the
  only clubs in the bottom five of both tickers. CRY holds CS rank 20 (Σ 0.84)
  on a mid-table ATT rank 13.
- **Largest swings (GW19–21 minus GW16–18):** LIV attack +1.20 (turns easy from
  GW19); MCI attack −0.88 (turns hard from GW19); BRE −0.53 attack and −0.26
  P(CS); BHA +0.47 attack but −0.24 P(CS); SUN −0.53 attack.
- **Blanks and doubles:** none in GW16–21; no unscheduled fixtures.
- GW16 itself: the rows with λ_att above 2.00 are MCI v HUL(H) 2.16 ±, BHA v
  IPS(H) 2.12 ±, ARS v MUN(H) 2.11 and BOU v COV(H) 2.04 ±; three of them are
  banded.

## What changed

Every rating move since GW15 is small: every |Δ| is 0.04 or less. The moves of
0.02 or more, with the round-15 match that drove each:

| Club | Rating | Now | Δ gw15 | Driving r15 match (implied-ratings table) |
|---|---|---:|---:|---|
| IPS | DEFW | 1.22 | -0.04 | NEW(H): xGA 0.76, impDEFW 0.86 |
| EVE | ATT | 0.93 | -0.03 | BHA(A): xG 0.74, impATT 0.56 |
| BOU | DEFW | 0.95 | +0.03 | ARS(A): xGA 3.71, impDEFW 1.80* |
| NFO | DEFW | 0.96 | +0.03 | SUN(A): xGA 2.26, impDEFW 1.80* |
| BHA | DEFW | 0.92 | -0.03 | EVE(H): xGA 0.74, impDEFW 0.59 |
| NEW | DEFW | 1.07 | -0.03 | IPS(A): xGA 0.76, impDEFW 0.71 |
| ARS | ATT | 1.18 | +0.02 | BOU(H): xG 3.71, impATT 1.80* |
| MUN | ATT | 1.07 | +0.02 | CRY(A): xG 2.78, impATT 1.80* |
| AVL | ATT | 1.00 | +0.02 | COV(A): xG 3.30, impATT 1.80* |
| NFO | ATT | 1.02 | +0.02 | SUN(A): xG 2.08, impATT 1.53 |
| SUN | ATT | 0.91 | +0.02 | NFO(H): xG 2.26, impATT 1.47 |
| SUN | DEFW | 1.02 | +0.02 | NFO(H): xGA 2.08, impDEFW 1.70 |
| COV | ATT | 0.75 | -0.02 | AVL(H): xG 0.87, impATT 0.59 |
| COV | DEFW | 1.15 | +0.02 | AVL(H): xGA 3.30, impDEFW 1.80* |
| IPS | ATT | 0.81 | -0.02 | NEW(H): xG 0.76, impATT 0.55* |
| NEW | ATT | 0.87 | -0.02 | IPS(A): xG 1.13, impATT 0.67 |
| MCI | DEFW | 0.85 | -0.02 | CHE(H): xGA 1.52, impDEFW 0.83 |
| MUN | DEFW | 1.16 | -0.02 | CRY(A): xGA 1.89, impDEFW 1.08 |
| AVL | DEFW | 1.00 | -0.02 | COV(A): xGA 0.87, impDEFW 0.83 |
| TOT | DEFW | 0.82 | +0.02 | HUL(A): xGA 1.36, impDEFW 1.42 |

Notes:
- Bottom of DEFW swapped: CRY 1.26 is now DEFW rating rank 20 and IPS 1.22 rank
  19 (GW15: IPS 1.26 rank 20, CRY 1.25 rank 19), on IPS's r15 impDEFW 0.86
  against NEW.
- BOU's DEFW move (+0.03) comes from one clipped reading (ARS(A) xGA 3.71,
  impDEFW 1.80*); BOU stays DEFW rating rank 7.

## Corrections applied

Corrections addressed to A2 in the GW15 retro status table:

- **C4 — revised — see C12.** Not applied on its own; its prohibition on a
  promoted-club fixture being a selected player's largest EP term survives
  inside C12 for defensive terms only, and that test belongs to the optimizer
  (agents/squad-optimizer.md § Promoted-club band (C4/C12)).
- **C12 — active.** Applied as follows this gameweek:
  - The band is two-sided: every row involving IPS, HUL or COV carries `±` on
    both the attacking λ and the P(CS), for the promoted club and for its
    opponent (34 banded rows in GW16–21).
  - Central estimates are left exactly as `fixtures-rate` printed them; the
    band does not shrink any attacking λ of a player facing a promoted club
    (e.g. MCI v HUL(H) λ_att 2.16 ± stands at its printed value).
  - The full list of banded rows with P(CS) ≥ 0.30 is the `## Promoted band`
    table in `fixtures-tables.md`. All its rows: GW19 ARS v IPS (H) 0.45; GW19
    LIV v COV (H) 0.44; GW16 MCI v HUL (H) 0.42; GW21 ARS v HUL (A) 0.42; GW16
    BOU v COV (H) 0.39; GW17 LIV v HUL (A) 0.38; GW18 LEE v HUL (A) 0.38; GW20
    NFO v HUL (H) 0.38; GW16 BHA v IPS (H) 0.37; GW21 BOU v IPS (H) 0.36; GW19
    SUN v HUL (H) 0.35; GW17 CHE v COV (A) 0.30; GW20 IPS v COV (H) 0.30; GW21
    EVE v COV (A) 0.30.
  - GW15 evidence (retro): defensive half consistent (TOT's clean sheet at
    HUL(A) failed; HUL r15 xG 1.36, TOT impDEFW 1.42); attacking half not seen.
    The largest-term check stays unauditable until C17 ships.

## Promoted clubs

All three promoted clubs' ratings are an ASSUMPTION with uncertainty HIGH. The
band stays on every row involving them until a retro correction releases it;
releasing it is not A2's decision. The selection rule is the optimizer's
band-low test (agents/squad-optimizer.md § Promoted-club band (C4/C12)).

| Club | ATT prior | ATT | ATT rating rank | Δ | DEFW prior | DEFW | DEFW rating rank | Δ | clips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| IPS | 0.70 | 0.81 | 18 | -0.02 | 1.26 | 1.22 | 19 | -0.04 | 11 |
| HUL | 0.62 | 0.77 | 19 | -0.01 | 1.36 | 1.08 | 15 | +0.00 | 7 |
| COV | 0.68 | 0.75 | 20 | -0.02 | 1.30 | 1.15 | 17 | +0.02 | 7 |

- HUL's DEFW (1.08, rank 15) sits furthest from its prior (1.36); the
  promoted-club defence k of 3.0 lets 15 matches carry it. HUL has Attack
  ticker ATT rank 20 (Σ 5.70); its ATT rating rank is 19, COV's is 20.
- IPS concedes most of the three (DEFW 1.22, rank 19); r15's 0.76 xGA v NEW is
  its first sub-1.00 reading since r9.
- Promoted v promoted in the window: only GW20 IPS v COV (H) — λ_att 1.43 ± /
  1.22 ±, P(CS) 0.30 ± / 0.24 ±.

## FDR vs model

Clubs whose FDR rank is 5 or more places from their ATT rank or CS rank:

| Club | FDR rank | ATT rank | CS rank | Gap | Why they differ |
|---|---:|---:|---:|---|---|
| TOT | 19 | 19 | 6 | FDR−CS +13 | FDR rates the opponents (LIV, BOU, BHA, MCI, FUL, LEE) hard; the model's CS reading rests on TOT's own DEFW 0.82 (rating rank 3), which FDR ignores. P(CS) 0.29–0.34 in GW17, 18, 20, 21. |
| FUL | 18 | 17 | 10 | FDR−CS +8 | FDR mean 3.50 counts ARS and NFO as hard, but most opponents' attacks are mid or weak (TOT ATT 0.86, NEW 0.87, LEE 0.98) and FUL's DEFW 0.99 is rank 9; GW20 TOT(H) 0.32. |
| COV | 10 | 18 | 18 | FDR−ATT −8, FDR−CS −8 | FDR (3.00) sees average opponents; the model adds COV's own weak ratings (ATT 0.75 rank 20, DEFW 1.15 rank 17). Promoted: ASSUMPTION, banded. |
| CHE | 2 | 4 | 9 | FDR−CS −7 | Opponents are easy by FDR (2.33), but CHE's own DEFW 1.03 (rank 12) caps P(CS): AVL(H) 0.25, CRY(A) 0.20. Attack agrees with FDR within 2. |
| BRE | 7 | 6 | 12 | FDR−CS −5 | BRE's own DEFW 1.09 (rank 16) pulls P(CS) down, and GW20 ARS(A) 0.14 / GW21 BHA(H) 0.19 sit in the window. |
| EVE | 9 | 14 | 13 | FDR−ATT −5 | FDR (3.00) sees a middling run; EVE's own ATT 0.93 (rank 13, Δ −0.03) drags λ_att to 1.00–1.46 in GW16–20. |

## Swings

Top 5 rows of the Swings table (Δ = GW19–21 minus GW16–18):

- **LIV turns easy from GW19** (Δ Σλ_att +1.20, Δ ΣP(CS) +0.03): COV(H) 2.04 ±,
  SUN(A) 1.56, CRY(H) 2.23 after TOT(H) 1.45, HUL(A) 1.65 ±, AVL(A) 1.53.
- **MCI turns hard from GW19** (Δ Σλ_att −0.88, Δ ΣP(CS) −0.06): TOT(H) 1.64,
  LEE(A) 1.40, then NFO(H) 1.92, after HUL(H) 2.16 ±, NEW(A) 1.85, EVE(A) 1.83.
  The hard stretch is GW19–20; GW21 recovers.
- **BRE turns hard from GW20** (Δ Σλ_att −0.53, Δ ΣP(CS) −0.26): GW19 CRY(H)
  2.21 first, then ARS(A) 1.11 / P(CS) 0.14 and BHA(H)
  1.62 / 0.19. Defence already slips at GW19 (CRY(H) 0.23).
- **BHA turns easy from GW19 in attack, hard in defence** (Δ Σλ_att +0.47,
  Δ ΣP(CS) −0.24): MUN(H) 2.02, BOU(H) 1.65, BRE(A) 1.64 against P(CS) 0.27,
  0.24, 0.20. GW16 IPS(H) 2.12 ± / 0.37 ± comes before the turn.
- **SUN turns hard from GW19** (Δ Σλ_att −0.53, Δ ΣP(CS) +0.06): HUL(H) 1.51 ±,
  LIV(H) 1.16, CHE(A) 1.25, after CRY(H) 1.77, EVE(A) 1.28, MUN(A) 1.40.

## Blanks and doubles

- GW16–21: blanks none, doubles none, unscheduled fixtures 0.
- GW21 entered the window this week and is single-fixture for all 20 clubs.
- Chip planning: GW19 is the last set-1 week (window from the bootstrap
  `chips` array; set 1 expires at the GW19 deadline). Its high-P(CS) rows:
  ARS v IPS (H) 0.45 ±, LIV v COV (H) 0.44 ±, MCI v TOT (H) 0.38, LEE v EVE (H)
  0.37, SUN v HUL (H) 0.35 ±. No double gameweek exists to anchor a set-2
  Bench Boost or Triple Captain in GW20–21.

## Uncertainty flags

- **Promoted clubs (IPS, HUL, COV):** ASSUMPTION, uncertainty HIGH; 34 banded
  rows in the window (C12, two-sided).
- **Heavy clipping:** 182 of 600 implied ratings clipped season-to-date
  (round 15: 10 of 40). Clubs with 11 or more clips: TOT 13, CHE 12, AVL 12,
  CRY 11, NFO 11, IPS 11. CHE's ATT (1.10 against prior 1.37) is built largely
  from alternating 1.80* and 0.55* readings.
- **League scoring above base:** league xG per match 3.05 vs base 2.87
  (+6.3%); P(CS) values across the window may read slightly high if this
  persists, since λ uses the fixed bases 1.54 / 1.33.
- **Recovered data:** 29 player-rounds (1.28 xG) were recovered from
  event-live rather than summaries.
- **Thin samples:** none — every club has n = 15.
- **Congested schedule:** GW16–21 spans the festive period (GW19 deadline
  1 Jan 2027); short turnarounds raise rotation risk for every club. Kickoff
  dates were not read here (raw fixtures are out of A2's inputs); the player
  analyst's `players --kickoffs` covers dated returns.
- **Cup involvement:** not visible in A2's inputs; the player analyst weighs
  European and domestic cup minutes for the clubs involved.

## Scheduled checks

- GW17: confirm LIV turns easy from GW19 (Δ Σλ_att +1.20) after r16 TOT(H); LIV ATT 1.15 (rating rank 3).
- GW17: confirm MCI turns hard from GW19 (Δ Σλ_att −0.88) after r16 HUL(H), before any GW19–20 captaincy plan.
- GW17: check BRE DEFW 1.09 (rating rank 16) after r16 NEW(H); BRE's GW19–21 P(CS) drop (−0.26) rests on it.
- GW17: check CRY DEFW 1.26 (rating rank 20) after r16 at SUN(A); CRY holds CS rank 20 (Σ 0.84).
- GW17: check CHE ATT 1.10 (clip-heavy) after r16 AVL(H); CHE's GW16–21 λ_att 1.68–1.84 rests on it.
- GW17: GW16 banded rows MCI v HUL (H) 0.42 ±, BOU v COV (H) 0.39 ±, BHA v IPS (H) 0.37 ±; in the GW16 retro, check C12 on both halves (unauditable largest term until C17).
- GW17: GW19 is the last set-1 week; re-read ARS v IPS (H) 0.45 ±, LIV v COV (H) 0.44 ±, SUN v HUL (H) 0.35 ± before any set-1 chip earmark.
- GW17: re-check blanks and doubles once GW22 enters the window (set-2 chip planning).

### GW16 resolution of last week's checks

- MCI turns hard — partly confirmed, moved: MCI ATT 1.30 (Δ +0.01) after r15
  CHE(H) impATT 1.80*; the turn now starts at GW19 (Δ Σλ_att −0.88; TOT(H)
  1.64, LEE(A) 1.40), with GW18 EVE(A) 1.83 still strong and GW21 NFO(H) 1.92
  recovering.
- CHE ATT — 1.10 (Δ +0.00) after r15 MCI(A) impATT 1.43; the easy run holds
  (GW16–21 λ_att 1.69, 1.68 ±, 1.78 ±, 1.81, 1.84, 1.73).
- LIV ATT — 1.15 (Δ +0.01) after r15 LEE(H) impATT 1.58; rating rank 3.
- MUN DEFW — 1.16 (Δ −0.02, rating rank 18) after r15 CRY(A) impDEFW 1.08.
- GW15 banded rows — GW15 retro C12: defensive half consistent (TOT at HUL(A)
  conceded 1.36 xG, impDEFW 1.42); attacking half not seen; largest term
  unauditable until C17.
- GW19 set-1 rows — re-read: ARS v IPS (H) 0.45 ±, LIV v COV (H) 0.44 ± (was
  0.42 ±), both still banded.
- Blanks/doubles with GW21 in window — none.
