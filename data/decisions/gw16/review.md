# GW16 red-team review

Reviewed: data/decisions/gw16/squad-proposal.md (Tavernier → Groß, Van Hecke → Silva; captain Haaland, vice Groß; chip none).
Every figure below is from my own `objective --gw 16 --sell-file data/executor/gw16/sell-prices.json --moves …` runs (model 818bf3ed, sell basis relayed).

## Verdict: APPROVE

No HIGH finding. The proposal keeps the written transfer rule and every hard constraint. Two things need the user's eye before the transfers are approved: the ruling on the plan choice, and finding M2 (a three-move plan the rule blocks that scores far higher on both readings).

## Ruling on the plan choice

### The optimizer's claims, checked

All six verdict lines in the proposal reproduce exactly. `objective --moves` exits 1 for every plan, `--moves none` included.

| Plan | adj blend / prior | Each move's marginal | Further free move | `objective` verdict |
|---|---|---|---|---|
| A: Tavernier → Groß, Van Hecke → Silva (proposed) | +4.745 / −3.496 | Groß +2.856 / −2.784 passes (blend + prior +0.07); Silva +1.681 / −0.737 passes | none (Isak → Mateta fails, −2.09) | FAIL: below reference +5.550 |
| B: Van Hecke → Muharemović alone | +2.866 / −0.258 | passes | none (Tavernier → Groß +2.684 / −2.711 fails, −0.03) | FAIL: below reference +5.550 |
| Reference: Tavernier → Groß, Van Hecke → Muharemović | +5.550 / −2.969 | Groß +2.684 / −2.711 fails (−0.03) | none | FAIL: Groß fails the free gate |
| Tavernier → Groß alone | +3.063 / −2.758 | passes (+0.31) | Van Hecke → Muharemović passes | FAIL |
| Van Hecke → Silva alone | +1.889 / −0.712 | passes | Tavernier → Groß passes | FAIL |
| none | 0 / 0 | — | Tavernier → Groß passes | FAIL |

The defect is as the optimizer describes: the greedy reference takes Tavernier → Groß first (passes alone), then Van Hecke → Muharemović, and never re-checks the first move, which then fails by 0.03. No plan can both keep the rule and come within 0.05 of that reference. The exit 1 is a tool defect (backlog row already appended by A4), not a fault in the proposal. The finalizer should read the rule from the per-move lines and the `after plan, best single` line, not from the exit code, this week.

### Which plan the rule supports

The written rule has two parts: every move's marginal passes its gate, and no further free move passes. Plans A and B both keep both parts. The reference does not. The rule gives no order between A and B.

**Ruling: plan A stands as the rule-keeping plan. Plan B is the fallback. The reference is not available without the user setting aside a 0.03 miss.**

The numbers that decide it:

- A is +1.879 adj blend above B (+4.745 against +2.866), and +0.99 in GW16 alone (XI 62.510 against 61.521). Blend is the model's best estimate. Free transfers are not scarce: 5 held, A leaves 4.
- `fpl conditions --gw 16` finds no sign that the model misjudges out-of-form players: sold_own_form flagged minus rest −0.08 (SE 0.21), sold_points_form +0.07 (SE 0.21), bought_points_form −0.01 (SE 0.23). So there is no evidence that blend over-reacts to Tavernier's dip or Groß's run. Blend stands as printed.
- Against A: prior-only is −3.496 against −0.258. A minus B is +1.879 blend / −3.238 prior.

What is weak in A, stated plainly (finding M1): the Groß move sits on the gate in every plan — blend + prior +0.31 alone, +0.07 beside Silva, −0.03 beside Muharemović. Silva is bought in place of the better single replacement (Muharemović +2.866 against Silva +1.889 alone) because that swap moves the Groß gate by 0.10. Most of Silva's deficit is the band-low haircut, not expected points: raw blend A +5.757 against reference +5.992, 0.235 apart.

If the user holds that a move this close to the gate does not "clearly improve EP", B is the plan: one clear move, 5 free transfers kept, Groß re-judged at GW17.

## Findings

### HIGH

None.

### MED

**M1 — Plan A passes on two thin margins, and the defender is chosen to make the midfielder pass.**
Groß clears blend + prior by 0.07; Silva clears the 1.5 bar by 0.181 after a 1.140 band-low drop (BOU v COV GW16, v IPS GW21). Both pass, so by checklist item 7 neither is a finding for size. The finding is the dependence: change the defender and the Groß move flips. Accepted risk if A goes ahead; alternative is plan B.

**M2 — A three-move plan scores far above A on both readings. The rule blocks it. User decision.**

| Plan | adj blend / prior | Bank | FT next | GW16 XI | Bench |
|---|---|---|---|---|---|
| A (proposed) | +4.745 / −3.496 | 0.4 | 4 | 62.510 | Barry, Justin (p 0.72), E.Le Fée (dead) |
| P3: E.Le Fée → Groß, Van Hecke → O'Nien, Barry → Mateta | +8.514 / +2.664 | 0.1 | 3 | 62.693 | O'Nien 4.523, Isak 4.434, Justin |

P3 marginals: E.Le Fée → Groß +3.931 / +0.099 passes; Barry → Mateta +3.689 / +2.992 passes; Van Hecke → O'Nien −0.226 / −0.912 fails. Van Hecke → O'Nien frees £1.2m and that money is what makes the other two moves affordable, but the rule judges it against the plan with it undone, which cannot be afforded. docs/ep-model.md §7 says this is intended: the money-freeing move must pass on its own. So P3 breaks the written rule and I do not rule for it. It is +3.769 blend and +6.160 prior above A, removes the dead bench slot, keeps Tavernier, and its prior-only gain is positive.

`objective` does not surface it: Barry → Mateta alone needs £0.4m more, E.Le Fée → Groß £0.3m more, and the linked-pair search covers two moves, not one sale paying for two buys.

A partly closes the door on it. After A, Groß is already owned in Tavernier's slot and Van Hecke's sale is spent; the nearest repair then is A plus Justin → O'Nien and Barry → Mateta (+8.828 / −1.390, four transfers, three of four marginals fail). If the user wants P3, it must be chosen instead of A, before A's transfers are approved. Checks on P3's parts: Mateta p_start 0.93 (three straight starts since his ban, pens first), uncertainty MED, bought on both readings so not a recency pick; O'Nien p_start 0.95, 90 minutes in each of rounds 10–15, uncertainty HIGH, SUN club form −0.69; clubs BHA 3, all others ≤ 2; bank £0.1m, so one overnight rise in Groß or Mateta is survivable and two are not.

**M3 — Bench cover is thin and A does not repair it.**
E.Le Fée is p_start 0.00 with no return date (slot 15, dead). Justin is 75% (knock, news 17 Dec), p_start 0.72. Barry is the only reliable outfield substitute. Every repair of E.Le Fée is unaffordable alone (E.Le Fée → Groß needs £0.3m more) or fails its bar (E.Le Fée → Anthony +1.351). A takes Groß into Tavernier's slot, where he is worth +2.856 / −2.784; in E.Le Fée's slot he is worth +4.861 / +0.584. Accepted risk under A; M2 is the repair.

**M4 — `objective` exits 1 for the proposed plan.**
Confirmed as a tool defect (see ruling). Recorded so the finalizer does not treat the exit code as a rule failure, and so the user sees that this week's plan carries no PASS line.

### LOW

- L1 Concentration: Hill and Silva are both BOU defenders with the same two banded home fixtures (COV GW16, IPS GW21); the retro's C12 notes non-promoted defences below prediction against promoted clubs. BHA has three (De Cuyper, Groß, Gomez), two of them on its attack.
- L2 Template: not held above 30% — Raya 42.5, Rogers 41.3, Calafiori 40.3, Wirtz 36.6, Evanilson 31.9, N.Jackson 31.5. A sells Tavernier (37.2%) and buys Groß (48.9%), so net template cover rises.
- L3 Price: Tavernier sells at £6.4m and costs £6.9m to buy back, so the sale is costly to reverse. Groß is up £0.8m this season; POST early if approved. Bank after A is £0.4m, so no fallback is needed.
- L4 Recency: the Groß case rests wholly on blend (prior −2.784). It passes the gate, so not a finding by item 7; the conditions re-test gives no reason to distrust blend.
- L5 Chips: all four set-1 chips are played; set 2 opens GW20. A dead E.Le Fée slot would cut a GW20 Bench Boost (printed +13.706). Nothing is foreclosed.
- L6 Horizon: nothing visible after GW21 that 4 free transfers cannot fix.

## Checklist record

1. Minutes: all XI p_start ≥ 0.94. Bench: see M3.
2. Flags: Van Hecke 75% (sold), Justin 75% (bench 3), E.Le Fée injured. No flag missed; none stale against the raw data.
3. Constraints recomputed: sales 6.4 + 5.1 = 11.5, buys 6.3 + 5.2 = 11.5, bank 0.4; team_value 100.1 + 0.4 = 100.5, bank not added twice. 2 GKP, 5 DEF, 5 MID, 3 FWD. Clubs: BHA 3, BOU 2, LEE 2, others 1. XI 4-4-2 valid. Free transfers 5 − 2 + 1 = 4.
4. Concentration: L1.
5. Template: L2.
6. Myopia: L6.
7. Transfer rule: both moves pass as printed; no hit. See ruling and M1.
8. Captain: Haaland 6.685, highest on both the plain and band-low rankings, 1.377 clear. Vice Groß 5.308 over Gibbs-White 5.239 on the band-low line, quoted correctly. Drops quoted match `objective`.
9. Recency: L4.
10. Chips: L5.
11. Price: L3.
12. Suggestions: open set S8, S10, S15, S16, all present, all `standing` with GW unchanged (7, 12, 13, 13). Closed rows are verbatim against the GW15 final.md (diff shows only the four standing rows rewritten). S8's Ødegaard claim reproduces (Tavernier → Ødegaard beside Silva fails, blend + prior −0.03; plan +4.247). Each standing reason says how the plan honours it. No finding.

## Accepted risks if plan A is finalised

- Groß move on the gate (+0.07); Silva 0.181 above the bar after the band-low drop (M1).
- Dead bench slot E.Le Fée and Justin at 0.72 (M3).
- P3 not taken (M2), unless the user chooses it.
- No `objective` PASS line this week (M4).
