# GW13 Review (red-team)

Reviewed: data/decisions/gw13/squad-proposal.md (first optimizer run) against
data/analysis/gw13/*, data/raw/gw13/players-slim.csv, data/retro/gw12.md,
data/decisions/gw12/final.md, data/suggestions.md and the sell file
data/executor/gw13/sell-prices.json. Model 64ad9c9c. Every `objective` figure
quoted below was re-run for this review.

**Verdict: APPROVE** — no HIGH finding. Three MED and five LOW, listed below;
the MED items go into final.md as accepted risks.

## Independent recomputation

| Check | Result |
|---|---|
| Squad shape | 2 GKP, 5 DEF, 5 MID, 3 FWD; XI 3-4-3 (1 GK, 3 DEF, 4 MID, 3 FWD) valid; one captain, one vice, both in the XI |
| Club counts | BHA 2, BOU 2, LEE 2, TOT 2, seven clubs at 1 (MUN leaves, NFO enters); max 3 respected |
| Budget | sell file: selling-price sum 99.4 + bank 0.5 = 99.9. Mbeumo sells 7.7 (bought 8.0), Gibbs-White costs 7.8 (bootstrap `now_cost`): sum 99.5, bank 0.4, `team_value` 99.9. Bank is not added twice. Bank after plan 0.4, above the 0.2 line, so no price-rise fallback is needed |
| Free transfers | sell file 4; 4 − 1 + 1 = 4 at the GW14 deadline, as STATE says |
| Flags | 14 of the post-transfer 15 are status `a` with no news; E.Le Fée is `d`, 25%, knee (news 29 Nov), and is on bench slot 15 at p_start 0. Gibbs-White `a`, 100 |
| p_start | every starter 0.93–0.95 in `p_start_gw[0]`; none under 0.85 |
| `objective --moves 427:480` | reproduced exactly: +2.048 / +0.568 against bar 1.5, verdict PASS, baseline 341.228 / 332.147, XI 55.474, captain line, bench line, free-hit line |
| Mbeumo → Wirtz | reproduced: −1.241 / +1.006, fails |
| Pair Mbeumo → B.Fernandes + Gabriel → Elvedi | reproduced: +2.455 / +1.385; Gabriel → Elvedi marginal −3.755 / −5.058 fails |
| Band-low, Gibbs-White GW13 at HUL (A) | 1 × min(0.15, 0.36) × 0.95 = 0.143; +1.906 / +0.426, still at or above bar 1.5 |
| Closed ledger rows S1–S7, S9, S11 | byte-identical to the GW12 final.md ledger |

## Findings

### F1 — MED — The sale passes its bar only on the analyst's guessed start probability for Mbeumo

The move is a minutes call and nothing else. On per-90 rates the model has
Mbeumo slightly ahead (xG+xA per 90: 0.59 against Gibbs-White 0.51). With
equal start probability their six-week EP is level (about 28.8 each). The
whole +2.048 comes from p_start 0.80 in GW13 and 0.88 in GW14–18, which the
analyst labels a guess.

Re-scored on scratch copies of the analysis files, changing only Mbeumo's
row:

| Mbeumo p_start GW13 / GW14–18 | blend / prior-only | Against bar 1.5 |
|---|---|---|
| 0.70 / 0.88 | +2.562 / +1.064 | passes |
| 0.80 / 0.88 (proposal) | +2.048 / +0.568 | passes |
| 0.88 / 0.88 | +1.637 / +0.171 | passes |
| 0.80 / 0.92 | +1.204 / −0.248 | fails |
| 0.90 / 0.92 | +0.690 / −0.744 | fails |
| 0.92 / 0.92 | +0.587 / −0.843 | fails |

The pass depends on the later-week figure: 0.88 passes, 0.92 fails. A change
of 0.04 in a guessed number flips the decision.

Why this is MED and not HIGH:

- The evidence behind the discount is real. He started round 11 and came off
  at 21', then did not start round 12 and played 45' as a substitute, both
  unflagged. C21 requires p_start below 0.93 after a broken streak.
- 0.88 is a coherent average. If he starts GW13 (0.80) and returns to about
  0.93, and otherwise runs near 0.65, the average is about 0.87. The 0.92
  row needs him to be near-certain to start later even in the case where he
  misses GW13.
- Waiting a week to see whether he starts costs about 0.75 EP in GW13
  (4.860 against 4.112) and risks a price fall on a player already selling
  below his purchase price. Four free transfers are held, so the transfer
  spent is not scarce.
- The independent readings agree in direction: MUN xG difference −1.02 a
  match over GW10–12, MUN fixtures turn hard from GW16 (fixtures.md), his
  returns 0 in 5, and the user's S14 asks for the sale.

Accepted risk for final.md: if Mbeumo starts GW13 and plays 90', the sale
was worth about +0.6 EP6, below the bar, and a free transfer was spent on a
near-level swap.

### F2 — MED — Mbeumo is outside the freshness-gate ids, so the decision is not re-tested before the deadline

The gate list is the post-transfer 15, as the spec defines it. The gap is
smaller than it looks: FPL news on Mbeumo can only add a flag, which lowers
his start probability and strengthens the sale. No FPL field would report
"fit and starting", so adding id 427 to the gate would not catch the case in
F1. No change required. Accepted risk: the sale rests on the 30 November
snapshot.

### F3 — MED — One dead bench slot (E.Le Fée) for GW13 and GW14

Slot 15, p_start 0 for two weeks, 0.5 in GW15. Two live outfield
substitutes remain (Justin, De Cuyper), so one absence in the XI is covered
and a second is not. No fix passes the rule: E.Le Fée → Groß +0.868 / +0.286
is below bar 1.5; E.Le Fée → Gibbs-White (+4.147 / +3.336) needs £1.6m and
every sale that pays for it fails on its own marginal. Accepted risk; revisit
at GW14 with the Free Hit decision.

### F4 — LOW — Linked pair correctly rejected, on either reading

As one plan the pair beats the single by +0.407 blend / +0.817 prior-only
and costs a second free transfer. Read as "what does the second transfer
add", +0.407 is below bar 1.5, so the pair loses to the single even without
the per-move marginal rule. It would also leave bank 0.1, sell Gabriel just
before ARS turn easy (GW16) and buy a MUN player just before MUN turn hard.
Not a finding against the proposal.

### F5 — LOW — Captain Haaland is the highest undiscounted GW13 EP

Haaland 5.513 (LEE H) against Isak 5.206 (SUN H), both p_start ≥ 0.85,
neither fixture banded. Inside 0.5 the spec tie-break does not separate
them, so EP order stands. The S8 reading is fairly reported as split
(returns 2/5 against 3/5; P(≥4) 0.478 against 0.470).

### F6 — LOW — Gibbs-White is not a recency buy, though the timing invites the question

Round 12 was 13 points and two goals from 1.01 xG. The model rate is not
lifted by it: xg90 0.325 and xa90 0.185 against a season 0.34 and 0.24, and
0.28 xG per 90 before round 12. Returns 2 in 5, the same as B.Fernandes. He
is first on penalties. Four of his six fixtures are away. The
`bought_points_form` flag is tracked only and moves no bar.

### F7 — LOW — Goalkeeper and bench order follow the rules as written

Kinsky (FUL H) 3.557 against Trafford (MCI A) 3.464: gap 0.093, neither has
a DefCon share, so C20 leaves EP order. Justin ahead of De Cuyper: gap
0.071, inside C8's 0.25; DefCon share of EP6 0.155 against 0.016, so Justin
first is the rule's answer. Both margins are far inside model error; cost if
wrong is small.

### F8 — LOW — Template players not held, and timing of the POST

Not held above 30% ownership: Rogers 53.7% (EP6 24.48), Groß 49.6% (25.65),
Calafiori 47.4% (23.22), Raya 42.6% (20.71), N.Jackson 36.8% (24.69). Each
scores below the player holding that slot, so the exposure is deliberate.
De Cuyper (51.2%) is owned and benched on EP.

Price: Mbeumo's selling price equals his current price, so a fall costs
£0.1m; Gibbs-White may rise after round 12. Once approved, make the transfer
before the next overnight price change. A £0.1m rise still fits (bank 0.3).

## Checklist items with no finding

- Concentration (4): no club has more than two players; no attack has more
  than two.
- Fixture decay (6): the squad's weak run is MUN from GW16, which the sale
  removes; four free transfers remain.
- Hits (7): none taken.
- Chips (10): only the Free Hit is left in set 1. `objective` prints `not
  expiring`; GW13 reads +2.317 / +1.956 over the greedy plan against the 6.0
  gate, so `chip: null` is right. The GW14 earmark is provisional and the
  GW14 cycle is the first to score GW19. The buy does not rest on GW14, the
  one week Mbeumo scores higher.
- Suggestions (12): open set recomputed through S16. Every S1–S16 has a row;
  no row has From GW above 13. S8 (GW 7) and S10 (GW 12) keep their GW. S12
  is closed as withdrawn by S13. S14 `followed` with EP6 delta 0.00
  reproduces (the move is the greedy reference) and names Wirtz as not
  taken. S15 and S16 `standing` each say how the plan honours them. No
  deferred row.

## Required changes

None. Carry F1, F2 and F3 into final.md as accepted risks.
