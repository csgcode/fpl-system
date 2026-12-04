# GW14 Red-Team Review

Input: data/decisions/gw14/squad-proposal.md (Free Hit, eight one-week moves,
captain Haaland, vice B.Fernandes).

**Verdict: APPROVE** — no HIGH finding. Five MED findings follow; two of them
need an action from the user or the orchestrator before the deadline or before
the GW15 cycle, and are marked so.

Every figure below was re-run with `objective` against the sell file
data/executor/gw14/sell-prices.json, or read from the gw14 bootstrap and
players files. The proposal's pasted `objective` output reproduces exactly.

## Actions outside the proposal

| When | Who | Action |
|---|---|---|
| Before approving the transfer id | user | Read the game's rules page on what happens to saved free transfers after a Free Hit (finding 1). One minute; it settles the only unpriced risk in the plan. |
| Today, before tonight's price change | user / executor | Approve and apply. Bank after the plan is 0.1 with eight buys, two of which already rose this gameweek (finding 3). |
| Before the GW15 data collector runs | orchestrator, with the user | Land the fix that makes `objective` and `plan` skip a free hit week's `picks:` when they look up the owned squad (finding 2). No command-line flag gets round it. |

## Findings

### 1. MED — Banked free transfers: the risk is real, unpriced, and not avoidable by waiting

The orchestrator's question: is GW14 still the best week once the possible
loss of three banked free transfers is counted, against spending them down
first and playing the chip in GW15–19?

**Waiting does not lower the exposure.** Spending free transfers down needs
moves that pass their bar. One does (Van Hecke → Silva, +1.941 / −0.026). After
it the best single is Kinsky → Tzolakis at +0.227 against bar 1.5. One move a
week is replaced by the weekly accrual, so the count at each later deadline is:

| Play the chip in | Free transfers held that week | Lost if the chip resets to 1 |
|---|---|---|
| GW14 | 4 | 3 |
| GW15, after Van Hecke → Silva in GW14 | 4 − 1 + 1 = 4 | 3 |
| GW15, nothing made in GW14 | 5 (cap) | 4 |
| GW16–19, one passing move a week | 4 | 3 |

Only moves below the bar would bring the count down, and each of those costs
expected points by the system's own rule. So the exposure in every later week
is the same as GW14's or worse. The choice of week is not changed by the risk.

**What the risk does change is whether the chip is worth playing at all.**

| Quantity | Blend | Prior-only |
|---|---|---|
| Free hit in GW14 | +2.896 | +2.859 |
| Free hit in GW14 after the C4/C12 band-low drop | +1.613 | +1.576 |
| Best plan without the chip (Van Hecke → Silva, six weeks) | +1.941 | −0.026 |
| Free hit, then Silva in GW15 if it still passes (0 to +0.667 / −0.545) | +2.896 to +3.563 | +2.314 to +2.859 |
| Chip's net worth over never playing it | about +1.0 to +1.6 | about +2.3 to +2.9 |

Three banked transfers are worth less than three times the 1.5 bar: only one
move a week has passed lately, the count is one short of the cap (so further
banking is wasted anyway), and one transfer plus the weekly accrual covers a
normal week. Their value is burst capacity for a week with several passing
moves, as GW6 was. A fair range is 1 to 2.5 expected points for the three.

- If the bank is kept (what `objective` assumes, and what the published rules
  of recent seasons said — from memory, not checked for 2026/27), the chip is
  a clear gain.
- If the bank resets to 1, the chip is close to break-even on blend and may be
  slightly negative.

The one observation this season (wildcard played holding 1, 1 left) fits both
readings. Because the answer decides between "clear gain" and "roughly nothing",
the user should check the rule text before approving. If it says the bank
resets, the fallback is `chip: null` with Van Hecke → Silva, which the proposal
already grades (PASS, bar 1.5).

The proposal discloses the risk and STATE carries the CLAUDE.md forecast of 1,
which is correct. It does not show the table above; final.md should record
"3 banked free transfers at risk, unpriced" as an accepted risk.

### 2. MED — STATE is right for GW14; GW15 cannot run on it without a code change

The proposed STATE must carry the free hit 15 in `picks:`, because `plan`
turns `picks:` into the GW14 POST. There is no better STATE to write: the
block is strict-parsed and has no field for "owned squad". So this is not a
defect in the proposal. It is a defect waiting in the GW15 cycle. Traced in
the code:

| GW15 step | What happens with gw14 final.md as written | Safe? |
|---|---|---|
| `objective --sell-file …` | refuses: the sell file lists the owned 15, STATE lists the free hit 15 (`--sell-file must cover all 15 squad ids`) | stops, loudly |
| `objective` with no sell file (session expired) | grades the free hit 15 as the owned squad, bank 0.1, labelled only `STATE team_value — unverified` | **silent wrong baseline** |
| `objective --from-final data/decisions/gw13/final.md` | right squad, but gw13's `chips_used` has no free hit, so the chip line would score the free hit as unplayed and could print `play now` | misleading |
| `plan`, GW15 makes no transfer | picks-diff shows eight transfers that reverse the free hit; `make-transfers` sees every one as done and prints "already applied" | harmless, but plan.json records eight transfers and their hit cost that never happen |
| `plan`, GW15 buys a free hit player (Van Hecke → Silva, the live candidate) | Silva is in both `picks:` blocks, so the real transfer is missing from the diff; `make-transfers` prints "already applied" and buys nobody; `set-lineup` then refuses because Silva is not owned | **the transfer is silently skipped**; caught only at the lineup step |
| `plan`, GW15 makes any other transfer | `make-transfers` refuses: "transfers look partially applied" | stops, loudly |
| `plan --prev-final data/decisions/gw13/final.md` | refuses: the previous STATE must be for gw14 (`expected_gw`) | no workaround |

No path sends a wrong POST: every write checks the live squad first. But two
paths go wrong quietly, and the likeliest GW15 move is one of them. The
optimizer's backlog row proposes the fix; it must land between the GW14
decision commit and the GW15 data collector, not wait for a later triage. If
it has not landed, GW15 transfers are applied by hand on the website and the
optimizer is told in its brief to take the squad from gw13 final.md and
`chips_used` from gw14.

Also for final.md: `bank: 0.1` in STATE is the free hit week's bank. The owned
squad's bank stays 0.4. The comment line in the STATE block says so; keep it.

### 3. MED — Bank 0.1 with eight buys, and no fallback named

Recomputed: seven held players sell for 55.7, eight buys cost 44.1 at today's
prices, total 99.8 against a budget of 99.9. Bank 0.1.

Silva (net +96,700 transfers this gameweek) and Muharemović (net +112,700)
have each already risen once this gameweek. One more rise leaves bank 0.0; two
break the plan. The deadline is 11:00 UTC on 5 December, so one overnight
price change falls before it.

- Apply today, before the change. The transfer id covers prices, so a rise
  between dry-run and apply refuses the approval rather than overspending.
- Fallback if the plan no longer fits: **Muharemović → Elvedi** (LEE, £4.5m,
  p_start 0.94, GW14 EP 4.68 against 4.82). Re-run:
  `--chip freehit --moves 496:111,4:259,112:303,115:598,332:566,127:426,542:613,249:346`
  → +2.756 / +2.783, bank 0.9, verdict PASS. Cost 0.140 blend.
- Smaller fallback for a single 0.1 shortfall: Ahoka → Slater (HUL, £4.5m)
  does not help, it costs 0.1 more. Use Elvedi.

### 4. MED — "No affordable squad with a playing second keeper" is wrong

The proposal says no tested variant with a playing second keeper is
affordable. One is:

`--chip freehit --moves 4:259,112:303,115:598,332:566,127:426,542:613,249:346`
(keep Kinsky, Elvedi in place of Muharemović; seven moves)

```
plan: … — blend +2.756 prior +2.783; bank 0.3; transfers 7 under freehit; expiring-chip gate: > 0 over the greedy plan
verdict: PASS
bench: Kinsky 3.153, Ahoka 3.669, Diop 2.462, Kipré 0.054 (p 0.02 — dead)
```

| | Proposal | Variant |
|---|---|---|
| Blend / prior-only | +2.896 / +2.859 | +2.756 / +2.783 |
| Bank | 0.1 | 0.3 |
| Second keeper | Steele, p_start 0.04 | Kinsky, GW14 EP 3.153 |
| Uncertainty of the changed defender | Muharemović LOW | Elvedi MED |

`objective` scores the bench at zero, so it sees only the 0.140 loss. The
keeper cover is worth roughly (1 − 0.95) × 3.2 ≈ 0.16 if Trafford misses out,
which cancels the loss, and the variant also survives two price rises. The two
squads are within noise of each other; the proposal's is not wrong, but the
"cannot afford" sentence should not be carried into final.md, and the variant
is the better choice if the transfers cannot be applied before tonight's
price change.

### 5. MED — "Ahead on both readings" compares the wrong pair; one ordering was not tested

The Chips section compares the free hit (+2.896 / +2.859, one week) with Van
Hecke → Silva (+1.941 / −0.026, six weeks) and says the free hit is ahead on
both, "and Silva can still be bought in GW15". Two gaps:

- Silva in GW15 is not banked. Of his +1.941, +1.274 is GW14. The remaining
  +0.667 for GW15–19 is below the 1.5 bar; whether the move passes next week
  depends on what GW20 adds.
- The other ordering — Silva now, free hit in GW15 — is not in Rejected
  alternatives.

| Ordering | Blend | Prior-only |
|---|---|---|
| Free hit GW14, Silva later only if it passes | +2.896 to +3.563 | +2.314 to +2.859 |
| Silva GW14, free hit GW15 (+2.074 / +1.396 as read today; Silva's GW15 EP is 3.52 away at Arsenal, so the reading barely shrinks) | about +3.8 to +4.0 | about +1.4 |

Blend prefers the second ordering by 0.3 to 1.1; prior-only prefers the
proposal's by 0.9 to 1.5. Neither dominates, the GW15 reading is a forecast a
week further out, and the free-transfer exposure is the same in both (finding
1). The proposal's choice stands, and it follows the `expiring, play now`
verdict as the spec requires. final.md should state the comparison as it is,
not "ahead on both readings".

### 6. LOW — Analyst caveats do not move the decision

| Caveat | Check | Effect on the free hit |
|---|---|---|
| Thomas-Asante EP understated | GW14 EP 1.98 at p_start 0.60 (COV away at MUN); the third forward slot is Calvert-Lewin at 5.069 | none: he would need about 2.5 times his attack EP to enter the XI |
| Ahoka flagged by the share check, 4 starts | the flag is "EP below club share": his attack EP is under-, not overstated. EP 3.669 is mostly defensive contributions (14, 16, 9, 19 in rounds 10–13, 90 minutes in the last three) | none on the +2.896: he is on the bench, scored at zero. He matters only as first substitute |
| Osula, Marmoush optimistic | GW14 EP 3.79 and 2.90; neither in the squad nor in any rejected alternative | none this week. They may sit in the later-week free hit squads, which would make the GW15–19 readings too high, not too low — that supports playing now |

### 7. LOW — Minutes and bench

- Tavernier p_start 0.85 after 28 minutes off the bench in round 13 with no
  flag. The analyst cannot tell rotation from a tactical drop. He is held, so
  starting him costs nothing; Ahoka (0.90) covers him. Accepted risk.
- Steele (0.04) and Kipré (0.02) are dead bench slots by design. Two outfield
  absences are covered (Ahoka, Diop); a keeper absence is not (finding 4).
- No status flag or news on any of the 15 in the gw14 bootstrap (fetched
  14:29 UTC, 4 December). E.Le Fée (injured, back 13 December) is parked.

### 8. LOW — Clean-sheet concentration against promoted clubs

Trafford, Muharemović and Calvert-Lewin (LEE v IPS, home) and Hill, Silva and
Tavernier (BOU v HUL, home): five of the XI depend on two home clean sheets
against promoted clubs. No club exceeds three and no single attack carries
more than two players, so the checklist's concentration test is met. The
proposal's band-low test already takes 1.283 off for this (recomputed: 0.570 +
0.570 + 0.1425 + 0), leaving +1.613 / +1.576 and a margin over the greedy plan
of +0.909 / +1.627. Thin, but above zero, which is what the expiring-chip gate
asks.

## Checklist

| # | Item | Result |
|---|---|---|
| 1 | Minutes | no XI player below 0.85; Tavernier at 0.85 (finding 7); two dead bench slots, deliberate |
| 2 | Flags | none on the 15; bootstrap under 24h old |
| 3 | Constraints | 2/5/5/3; LEE 3, BOU 3, IPS 2, others 1; 3-4-3 valid; cost 99.8 ≤ team_value 99.9, bank not added twice; captain and vice in the XI; bank 0.1 < 0.2 → fallback named in finding 3 |
| 4 | Concentration | passes (finding 8) |
| 5 | Template | not held above 30%: Groß 48.3, Rogers 48.2, Calafiori 43.5, Raya 42.6, N.Jackson 35.3, Evanilson 31.5 — unchanged from the owned squad. De Cuyper (51.5%) is parked but was on the owned bench this week anyway (GW14 EP 3.681), so the free hit adds no template exposure. Haaland (76.4%) is captain |
| 6 | Fixture myopia | the free hit changes nothing after GW14. The owned squad returns with Van Hecke its weakest starter and E.Le Fée at p_start 0.50 in GW15; with one free transfer forecast, one fix a week |
| 7 | Free moves and hits | no permanent move, no hit. Chip graded under the expiring-chip gate: +1.622 / +2.340 over the greedy plan's GW14, PASS, reproduced |
| 8 | Captaincy | B.Fernandes 5.845 leads Haaland 5.763 undiscounted, inside 0.5, both p_start ≥ 0.85. Band-low: B.Fernandes 5.845 − 1 × 0.15 × 0.95 = 5.7025, Haaland 5.763 (BRE away, not banded). Haaland captain is justified |
| 9 | Recency | none: Silva and Muharemović enter on GW14 EP; Silva's `bought_points_form` adjustment is 0.0 |
| 10 | Chip path | last set-1 chip; verdict `expiring, play now` followed; window GW2–19 from the bootstrap, not used, no free hit in GW13, one chip this week |
| 11 | Price | finding 3 |
| 12 | Suggestions | open set recomputed: S8, S10, S15, S16 standing, GW unchanged from the gw13 ledger (7, 12, 13, 13), each reason says how this plan honours it; the twelve closed rows are verbatim; no row dropped through S16; `final-check` P1–P3 PASS |

## Accepted risks to carry into final.md

1. Three banked free transfers may be lost; no figure prices them (finding 1).
2. The GW15 cycle depends on a code fix landing first (finding 2).
3. Bank 0.1; fallback Muharemović → Elvedi (finding 3).
4. No playing second keeper (finding 4).
5. Tavernier's GW14 start (finding 7).
6. Five XI players on two clean sheets against promoted clubs (finding 8).

## Backlog

One row appended to docs/backlog.md (A5, TOOL): the two GW15 paths that go
wrong quietly after a free hit, and the two flags that do not work round it.
