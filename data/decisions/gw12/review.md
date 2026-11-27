# GW12 Review (red-team)

Reviewed: data/decisions/gw12/squad-proposal.md (first optimizer run) against
data/analysis/gw12/*, data/raw/gw12/players-slim.csv, data/retro/gw11.md,
data/decisions/gw11/final.md and data/suggestions.md. Model 64ad9c9c.

**Verdict: APPROVE** — no HIGH finding. Five MED and four LOW, listed below;
the MED items go into final.md as accepted risks.

## Independent recomputation

| Check | Result |
|---|---|
| Squad shape | 2 GKP, 5 DEF, 5 MID, 3 FWD; XI 5-3-2 (1 GK, 5 DEF, 3 MID, 2 FWD) valid |
| Club counts | BHA 2, BOU 2, LEE 2, TOT 2, seven clubs at 1; max 3 respected |
| Budget | no transfer; selling-price sum 99.4 + bank 0.5 = 99.9 = STATE `team_value` = live `my-team` budget relayed by the orchestrator (3 free transfers, also matching). Bank is not added twice. Bank after plan 0.5, above the 0.2 line, so no price-rise fallback is needed |
| Flags | all 15 status `a`, no news text, no chance below 100 in players-slim.csv |
| p_start | every squad player 0.93–0.95 in `p_start_gw[0]`; no starter under 0.85, no dead bench slot |
| Per-GW best XI and bench from `ep_gw` | reproduced exactly: bench EP GW12 15.539, GW13 13.745, GW14 14.478, GW15 14.859, GW16 14.250, GW17 14.818; all 15 with captain GW12 70.927 |
| Captain ranking | Isak 4.925, Haaland 4.844, Justin 4.820, De Cuyper 4.718, Mbeumo 4.703 — matches |
| Chip windows (bootstrap `chips`) | bboost set 1 GW1–19, freehit set 1 GW2–19; neither used; `chip: bboost` is legal for GW12 |
| Closed ledger rows S1–S6 | byte-identical to the GW11 final.md ledger |

## Findings

### F1 — MED — Bench Boost in GW12 rests on an edge inside the model's noise, with GW18–19 unscored

The arithmetic is right, and GW12 is the highest of the six scored weeks. The
edge is small: 0.68 over GW15 and 1.79 over the worst week, against a
per-player mean absolute error of 1.5 points a round. The honest reading is
that the chip is worth about 14 to 15.5 points in any week of the window and
the model cannot rank the weeks.

I tried to find a reason to hold it and did not find one:

| Reason to hold | Assessment |
|---|---|
| A double gameweek before GW19 | None: data/raw/gw12/fixtures.json has 10 matches and 20 clubs in each of GW18 and GW19 |
| GW18 or GW19 could score higher | Unlikely for the bench. GW19: Kinsky and Van Hecke are at MCI, Barnes at CHE — three of the four likely bench players have their hardest row. GW18: TOT v BHA (H), NEW v NFO (H) are ordinary rows. Deadlines 26 Dec, 29 Dec and 1 Jan are three rounds in seven days, the heaviest rotation stretch of the window |
| Use spare free transfers to build a better bench first | Free transfers do pile up (4 at GW13, 5 at GW14, and one is lost at each deadline after that if unused), so the transfers would cost nothing. But the two weak slots are Kinsky (3.0–3.6) and Barnes (3.7–4.3); the upgrades in reach add about 1 to 1.5 EP in one week (Kinsky → Tzolakis +0.244 over six weeks; Barnes → Gibbs-White is 1.3 over the bank). That is the same size as GW12's edge over the later weeks, so it does not beat playing now |
| GW12 rests on the banded LEE v COV row | It does not: both LEE players are in the XI, and the 15.539 is Kinsky, Gomez, Van Hecke, Barnes |

Reasons to play now hold: all four bench players have started 11 of 11 with
no flag; GW12 is the first match of the congested run, so rotation risk is
lowest this week and rises in GW13–14; a held chip can only lose value to an
injury on the bench. Bench points in the last four rounds were 19, 17, 22
and 21 (retro), all stranded.

Accepted risk for final.md: the choice of week is a judgement between
near-equal weeks, with no `objective` reading and no spec gate, and GW18–19
were not scored.

Note for the orchestrator: `bboost` rides the lineup POST, which needs no
user approval. Name the chip in the report to the user before the executor
runs. Unlike a wildcard, it can be cancelled on the website until the
deadline.

### F2 — MED — C12 check: complies with the rule as the retro wrote it; the stricter paraphrase cannot be met by any started defender

The retro text (gw2.md C12, revising C4) forbids a promoted-club fixture
being "a selected player's largest EP term", and the GW10 review tested it
against the largest term of any kind (Gabriel: clean sheet 1.90 v appearance
1.90). On that reading both players pass in GW12: clean-sheet term 1.634
against appearance 1.90. Over six weeks the COV row is 1.634 of 7.18
clean-sheet points and 24.85 (Justin) or 22.79 (Trafford) EP.

The proposal's "fails as worded" uses the GW12 fixtures.md paraphrase,
"largest *defensive* EP term". A clean-sheet term at P(CS) 0.2 or more is
always larger than DefCon or saves, so that wording would ban starting any
defender or goalkeeper against a promoted club. That is not what the
correction was written to stop: it was written to stop a player being chosen
because of an assumed promoted-club rating.

Tested against that purpose, nothing here rests on the band:

| Decision | At the low end of the band (P(CS) 0.28, term 1.06) |
|---|---|
| Buy | none: both held since the GW8 wildcard |
| Trafford over Kinsky | 3.54 v 3.29, unchanged |
| Justin in the XI | 4.25: inside the boundary group (Barry 4.432, Gomez 4.304, Van Hecke 4.239). Under Bench Boost all 15 score, so no points depend on it |
| Captain or vice | neither; the proposal passes Justin over for vice for this reason |
| Bench Boost figure | no LEE player in the 15.539 |

Decision: **the proposal complies.** No change required. Accepted risk for
final.md: Trafford's and Justin's GW12 figures each carry ±0.57 from the COV
band. Wording defect → backlog row appended.

### F3 — LOW — Captain Isak over Haaland by 0.081

Checklist item 8 asks for the highest undiscounted single-GW EP. Isak is
that pick, so no tie-break is needed to justify him, and the S8 measures the
proposal quotes point the same way (ret5 4/5 v 2/5, P(≥4) 0.432 v 0.391,
EVE (A) λ 1.58 v ARS (A) λ 1.23). The proposal does not weight EP by the
uncertainty tag (Isak MED, Haaland LOW), which is correct. Both at p_start
0.93–0.94. Vice Haaland is the second-highest EP.

The gap of 0.081 is noise and Haaland is 75.6% owned against Isak's 28.7%,
so this captain is a differential against most managers. That is a
rank-variance fact, not a reason to depart from the highest-EP rule.

### F4 — MED — Free Hit earmark GW14 names a week the chip cannot be played in under the present gate

The `chip_plan` row is legal (a forecast inside the window) and answers S11's
"set chip_plan to the best window". But the proposal itself says the 6.0 gate
will not be met in any scored week (+1.1 to +2.4, indicative hand
arithmetic), so the row is an earmark for a play that will not happen and
the chip expires at the GW19 deadline.

Two points for the user, not for a revision:

- The gate question needs an answer by the GW13 cycle, because the best
  indicative week (GW14) is two deadlines away. The optimizer's backlog row
  covers the rule change; the orchestrator should raise it with the user now.
- If the gate is relaxed for an expiring chip, GW14 is not clearly the right
  week. The Free Hit is also the only cover for an injury pile-up in the
  three-rounds-in-seven-days run (GW17–19), and that cover is lost once it is
  played. A gain of +2.4 against +1.1 to +1.5 elsewhere, from a hand-built
  one-week squad, is a weak reason to give that up. Bench Boost in GW12 does
  not block it: one chip per gameweek, different weeks.

Accepted risk for final.md: Free Hit likely to expire unused unless the user
changes the rule.

### F5 — LOW — C20 puts Van Hecke in the XI over Barry at a cost of 0.193 EP if the chip does not apply

Compliant: gap 0.193 inside the 0.25 band, DefCon share 0.164 v 0.006. Under
Bench Boost the XI/bench split changes no points. It matters only if the
chip fails to apply, where the expected cost is 0.193.

The rule is applied unevenly inside the same band: E.Le Fée 4.528 (share
0.069) v Gomez 4.304 (0.105) is also inside 0.25 with the bench player
holding the higher share, and the proposal keeps E.Le Fée "on EP". C20 as
written sets no minimum share difference. No change asked for, since no
points depend on it this week; the retro should say whether a share gap of
0.036 triggers the rule.

### F6 — LOW — Mbeumo's 21-minute exit in round 11 is unexplained

Status `a`, no news, p_start 0.93, 11 of 11 starts. If it was an injury the
flag has not been posted. He is not captain or vice, and no sale passes
(→ Gibbs-White +0.129 / −0.858). The finalizer's freshness gate covers a
late flag. Under Bench Boost there is no auto-sub: a non-player scores 0
with nobody to replace him, for any of the 15.

### F7 — MED — Template exposure (deliberate)

Players over 30% owned that we do not hold: Rogers 54.5%, Groß 49.8%,
Calafiori 47.6%, Raya 43.2% (flagged, 50%), N.Jackson 37.1%, Cherki 30.1%.
Held: Haaland 75.6%, De Cuyper 50.8%, Tavernier 34.2%. Groß is the one the
model also likes on blend (Barnes → Groß +1.012) and rejects on prior-only
(−2.021, C14) for the second week running. A Rogers or Groß haul costs rank
against about half the field. Accepted as deliberate: no route to either
passes the transfer rule.

### F8 — LOW — Free transfers reach the cap of 5 at the GW14 deadline

3 now, 4 at GW13, 5 at GW14; each unused transfer after that is lost. Not a
GW12 issue, and banking is right when no move passes. The GW13 and GW14
cycles should treat the fixture swings from GW15 (MCI, ARS, BRE, BHA easier;
BOU, MUN harder — we hold Hill, Tavernier and Mbeumo) as the place to spend
them, and the window does not decay beyond what those transfers can fix.

### F9 — LOW — Per-player selling prices are reconstructed

The 15 rows sum to the live 99.4, but single rows could be 0.1 out. Nobody
is sold, so nothing depends on a row. The optimizer's backlog row covers the
`sell basis: relayed` label.

## Checklist summary

| # | Item | Result |
|---|---|---|
| 1 | Minutes risk | none under 0.85; no dead bench (F6 noted) |
| 2 | Flags | none on the 15 |
| 3 | Constraints | pass on recomputation |
| 4 | Concentration | no club's attack carries more than 2 of our players |
| 5 | Template | F7, deliberate |
| 6 | Fixture myopia | F8; 4–5 free transfers in hand |
| 7 | Hits | none taken; every positive-blend single flips sign on prior-only |
| 8 | Captaincy | highest single-GW EP (F3) |
| 9 | Recency | no move made; Hill's 14 and Barnes's 7 drive nothing |
| 10 | Chip path | wildcard GW8 and 3xc GW9 used, bboost now (F1), freehit at risk of expiry (F4) |
| 11 | Price risk | no buy; Mbeumo net-sold 5.4% of owners, under S10's 10% line and no passing sale |
| 12 | Suggestions | pass — below |

### Item 12 — suggestions

Marker: through S11. Open set recomputed: S8 (standing), S10 (From GW 12),
S11 (From 12, Until 12); S7 was standing until the S9 withdraw row.

| S# | Proposal | Check |
|---|---|---|
| S1–S6 | closed, carried | identical to the GW11 ledger |
| S7 | withdrawn, GW 12 | correct: S9 fires, status first set this cycle |
| S8 | standing, GW 7 | GW kept from the previous ledger; reason says how the plan honours it (captain tie, agreeing with EP) |
| S9 | followed, `withdraws S7` | matches the optimizer spec's withdraw rule |
| S10 | standing, GW 12 | first cycle in window; reason says why it decides nothing this week |
| S11 | followed, GW 12 | table reproduced exactly from `ep_gw`; the unscored GW18–19 is named as not taken, as the ledger rule for a part-done steer requires |

No open S# lacks a row, no closed row is altered, no row has From GW above
12, no deferral exists.

## Accepted risks to carry into final.md

1. Bench Boost week chosen on a 0.7–1.8 EP edge inside model noise; GW18–19 unscored (F1).
2. Trafford and Justin GW12 EP each ±0.57 on the banded LEE v COV row (F2).
3. Free Hit likely to expire unused under the 6.0 gate; user decision needed by the GW13 cycle (F4).
4. Template: no Rogers, Groß, Calafiori, Raya, N.Jackson or Cherki (F7).
5. Isak captain is a differential against Haaland's 75.6% ownership on a 0.081 EP edge (F3).

## Backlog

One row appended to docs/backlog.md (A5, WORKFLOW): the three wordings of the
C4/C12 promoted-club rule.
