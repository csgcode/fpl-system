# GW13 fixture analysis (window GW13–18)

Numbers from `uv run python -m fpl fixtures-rate --gw 13` and
`data/analysis/gw13/fixtures-tables.md` (12 rounds, 120 matches; league xG per
match: home 1.63, away 1.36, total 2.99 vs base 2.87 (+4.2%)).

## Headline

- **Best attacking run:** MCI, ATT rank 1, Σλ_att 11.63 — LEE(H) 1.67, BRE(A) 1.79,
  CHE(H) 2.16, HUL(H) 2.26 ±, NEW(A) 1.97, EVE(A) 1.78. BOU (ATT rank 2, 10.21) and
  ARS (ATT rank 3, 10.10) follow.
- **Best defensive run:** ARS, CS rank 1, ΣP(CS) 2.16 — every row 0.31–0.40, none
  banded. LIV (CS rank 2, 1.99) and NFO (CS rank 3, 1.86) follow.
- **Worst combined run:** HUL — ATT rank 20 (5.71) and CS rank 18 (1.11), the only
  club in the bottom three of both tickers. CRY is CS rank 20 (0.87; every row
  0.12–0.17) but ATT rank 12.
- **Largest swings (GW16–18 vs GW13–15):** BRE turns easy (+1.36 Σλ_att, +0.24
  ΣP(CS)); MUN turns hard (−1.26, −0.13); AVL turns hard (−1.03, −0.22); ARS turns
  easy in attack (+1.12, +0.06).
- **Blanks / doubles:** none in GW13–18; 0 unscheduled fixtures.
- GW13 standouts: CHE v CRY (H) λ_att 2.11; LIV v SUN (H) P(CS) 0.36; TOT v FUL (H)
  P(CS) 0.38; NFO at HUL (A) P(CS) 0.36 ± (banded).

## What changed

Rating moves after round 12 are small: no |Δ| above 0.04.

| Club | Rating | Now | Δ gw12 | Driving r12 match (implied) |
|---|---|---:|---:|---|
| BRE | ATT | 1.11 | +0.04 | MUN(A): xG 2.43, impATT 1.80* |
| COV | DEFW | 1.13 | +0.04 | LEE(A): xGA 2.81, impDEFW 1.72 |
| ARS | ATT | 1.16 | +0.03 | MCI(H): xG 2.02, impATT 1.64 |
| MUN | ATT | 1.05 | +0.03 | BRE(H): xG 2.45, impATT 1.61 |
| CRY | ATT | 1.02 | −0.03 | HUL(H): xG 1.14, impATT 0.55* |
| HUL | DEFW | 1.12 | −0.03 | CRY(A): xGA 1.14, impDEFW 0.65 |
| IPS | DEFW | 1.28 | +0.03 | AVL(H): xGA 2.23, impDEFW 1.71 |

Round 12 clipped 6 of 40 implied ratings (season: 153 of 480).

## Corrections applied

- **C4 — revised, see C12.** No separate application; C12 carries it. C4's
  prohibition on a promoted-club fixture being a selected player's largest EP
  term stands for defensive terms only (per C12).
- **C5 — retired (satisfied).** Not applied.
- **C12 — active, untested.** The ±15pp band applies two-sided: to P(CS) and to
  the non-promoted side's attacking terms on every row marked `±` in the tickers
  and detail tables. The central λ_att on banded rows is left as the command
  printed it, never shrunk — e.g. MCI v HUL (H) GW16 λ_att 2.26, BHA v IPS (H)
  GW16 2.27, LEE v IPS (H) GW14 2.05, BOU v HUL (H) GW14 2.04, BOU v COV (H) GW16
  2.05. The banded clean-sheet rows at P(CS) ≥ 0.30 are listed in full in the
  `## Promoted band` table of `fixtures-tables.md` (34 banded rows in all); a
  selected player whose largest defensive EP term is one of those rows breaks
  C12. Whether the GW12 banded row LEE v COV (H) was such a term stays
  unauditable until C17 ships (GW12 retro: Trafford +2.89, Justin +1.18,
  defensive side above prediction).

## Promoted clubs

IPS, HUL and COV ratings are an ASSUMPTION, uncertainty HIGH. The band stays on
their rows until a retro correction releases it; that is not A2's decision.
Selection against banded rows follows the optimizer's band-low test
(agents/squad-optimizer.md § Promoted-club band).

| Club | ATT (prior) | ATT rating rank | DEFW (prior) | DEFW rating rank | Note |
|---|---|---:|---|---:|---|
| IPS | 0.87 (0.70) | 16 | 1.28 (1.26) | 19 | DEFW worsened +0.03 on r12 AVL(H); CS rank 19 |
| HUL | 0.76 (0.62) | 19 | 1.12 (1.36) | 15 | DEFW now better than its prior and better than NEW and MUN; ATT rank 19, ticker ATT rank 20 |
| COV | 0.74 (0.68) | 20 | 1.13 (1.30) | 16 | DEFW +0.04 on r12 LEE(A) (xGA 2.81) |

All three have 12 matches, so C4's "3+ played fixtures" condition is met; the
band stays regardless until a retro releases it.

## FDR vs model

Clubs with FDR rank ≥ 5 places from ATT rank or CS rank. FDR rates the opponent
only; the model also rates the club's own attack (ATT) and defence (DEFW) from xG.

| Club | FDR rank | ATT rank | CS rank | Why they differ |
|---|---:|---:|---:|---|
| MCI | 14 | 1 | 6 | Own ATT 1.31 (rating rank 1). FDR rates CHE, BRE(A), NEW(A) hard; the model rates those defences leaky (DEFW 1.07, 1.03, 1.13). |
| EVE | 4 | 16 | 13 | FDR ignores EVE's own ATT 0.89 (rank 14) and DEFW 1.02 (rank 11); NFO(A) has DEFW 0.86 (rank 5). |
| MUN | 3 | 9 | 15 | Own DEFW 1.17 (rank 18) sinks CS; ARS(A) GW16 λ_att 0.96. |
| TOT | 17 | 18 | 5 | Own DEFW 0.82 (rank 2); FDR's hard opponents (ARS, LIV, BOU, BHA) are hard in attack, not for TOT's clean sheets; HUL(A) GW15 0.38 ±. |
| BHA | 2 | 7 | 8 | Away to NFO (DEFW 0.86) and TOT (0.82) blunts attack; BOU(A) (ATT 1.18, rank 2) GW13 P(CS) 0.18. |
| CHE | 7 | 4 | 14 | Own DEFW 1.07 (rank 14); MCI(A) GW15 P(CS) 0.12. |
| FUL | 19 | 19 | 12 | Own DEFW 0.99 (rank 9) and weak opposing attacks: TOT(A) 0.26, EVE(A) 0.26. |
| CRY | 18 | 12 | 20 | Attack faces leaky defences — MUN(H) GW15 λ_att 1.84 (MUN DEFW 1.17); own DEFW 1.29 (rank 20) keeps CS last. |
| NFO | 9 | 8 | 3 | Own DEFW 0.86 (rank 5); HUL(A) GW13 0.36 ±. |
| LEE | 10 | 10 | 4 | Own DEFW 0.83 (rank 3); IPS(H) GW14 0.38 ± and HUL(A) GW18 0.38 ±. |
| ARS | 6 | 3 | 1 | Own DEFW 0.69 (rank 1). |
| LIV | 1 | 6 | 2 | Opponents LEE (DEFW 0.83, rank 3) and TOT (0.82, rank 2) defend better than FDR implies. |

## Swings

Top 5 rows of the Swings table (Δ = GW16–18 minus GW13–15):

- BRE turns easy from GW16 (+1.36 Σλ_att, +0.24 ΣP(CS)): NEW(H) 1.93, IPS(A)
  1.89 ±, COV(A) 1.67 ± after ARS(H) 1.18, MCI(H) 1.49.
- MUN turns hard from GW16 (−1.26, −0.13): ARS(A) 0.96, NFO(H) 1.39 after
  COV(H) 1.83 ±, CRY(A) 1.80.
- AVL turns hard from GW16 (−1.03, −0.22): CHE(A) 1.37, LEE(H) 1.23, LIV(H) 1.23
  after CRY(H) 1.91.
- ARS turns easy from GW16 (+1.12, +0.06): MUN(H) 2.09, CRY(A) 1.99 after
  TOT(A) 1.27.
- NEW turns hard from GW16 (−0.87, −0.18): BRE(A) 1.19, MCI(H) 1.17, NFO(H)
  1.15.

## Blanks and doubles

- GW13–18: no blanks, no doubles, 0 unscheduled fixtures. Every club plays once
  each gameweek. Nothing in this window favours a Bench Boost or Free Hit on
  fixture count; set-1 chips expire at the GW19 deadline.

## Uncertainty flags

- Promoted clubs IPS, HUL, COV: ASSUMPTION, uncertainty HIGH; ± band on every
  row involving them (C12, two-sided).
- Thin samples: none — every club has n = 12.
- Clipping: 153 of 480 implied ratings clipped this season (round 12: 6 of 40).
  Clubs with 10 or more clips: TOT 11, AVL 10, CHE 10, SUN 10.
- League scoring runs +4.2% above base (2.99 vs 2.87 xG per match).
- Congestion and cup involvement: kickoff dates and cup fixtures are not in
  A2's inputs. GW13–18 likely runs through December; minutes risk from
  congestion belongs to the player analyst (`players --kickoffs`).

### Last gameweek's scheduled checks, resolved

- MCI, ARS, BRE, BHA turn easy; BOU, AVL, MUN turn hard from GW15: the window now
  splits at GW16. BRE (+1.36) and ARS (+1.12) confirmed easy; MUN (−1.26) and AVL
  (−1.03) confirmed hard. MCI (+0.39, +0.20) and BHA (+0.51, +0.16) only mildly
  easier. BOU no longer turns hard (+0.51, +0.10).
- CHE after r12 NFO(A) (impATT 0.89, impDEFW 0.96): DEFW 1.09 → 1.07, ATT
  1.07 → 1.06. Both held; no reversal.
- AVL DEFW after r12 IPS(A) (impDEFW 0.76): 1.04 → 1.02. BHA DEFW after r12
  NEW(H) (impDEFW 0.76): 0.97 → 0.95. Both held and edged further down.
- CRY DEFW after r12 HUL(H) (xGA 1.30, impDEFW 1.58): 1.27 → 1.29, still DEFW
  rating rank 20 — leaky even against a promoted attack.
- LEE v COV (H) GW12 banded row: the GW12 retro could not audit the largest
  term (C17 unshipped); C12 stays untested.

## Scheduled checks

- GW14: confirm BRE and ARS turn easy and MUN, AVL, NEW turn hard from GW16 after round 13, before transfers aimed at GW16–18.
- GW14: check BOU after r13 BHA(H) — last week's turn-hard from GW15 did not hold (now +0.51, +0.10).
- GW14: check whether COV DEFW (1.13, +0.04) holds after r13 IPS(H); it moved on r12 LEE(A) impDEFW 1.72.
- GW14: check CRY DEFW (1.29, rating rank 20) after r13 CHE(A).
- GW14: GW13 banded clean-sheet row NFO at HUL (A) 0.36 ±; in the GW13 retro, check whether it was a selected player's largest defensive EP term (C12; unauditable until C17).
