# Stream E — external knowledge: how elite FPL managers and quantitative FPL systems work

Prepared 2026-12-18. Four web-research workers (notes in `review/E/w1-solvers.md`, `w2-elite-rank.md`, `w3-season.md`, `w4-data.md`), then the claims that matter most were re-fetched and checked by the stream lead. "Checked" below means the lead read the primary page; "worker" means it rests on a worker's reading (sometimes a search snippet); "inference" means no source says it.

Two worker claims were corrected on cross-check:
- The open-source solver *can* choose chip weeks itself (`allowed_chip_gws` + `chip_limits`), not only take fixed weeks.
- The GW19 deadline in the July PL article (13:30 GMT Sat 2 Jan) is superseded: the 15 Dec PL article and the live bootstrap both say 18:30 UTC Fri 1 Jan 2027.

---

## 1. Quantitative practice

### Solver settings published by the two main solver authors

| Setting | Sertalp Çay, FPL-Optimization-Tools (open source, HiGHS MILP) | FPL Review solver |
|---|---|---|
| Horizon | example 4 GW | Transfer depth 6 |
| Time decay per future GW | example 0.9 | default 0.85, recommended 0.80–0.95 |
| Free-transfer value | flat `ft_value` 1.5, **or** state-dependent `ft_value_list` {2: 2.0, 3: 1.6, 4: 1.3, 5: 1.1} — rolling 1→2 FT is worth most, each further banked FT worth less | FT value 1.75 ("low = greedier"); separate "burn FT value" |
| Hit cost | 4 | 4 |
| Bench weights | GK 0.03; subs 0.21 / 0.06 / 0.002 | sub GK 0.03; subs 0.30 / 0.10 / 0.03; vice-captain 0.05 |
| Money in bank | `itb_value` 0.08 per £1m; `itb_loss_per_transfer` 0.05 | Bank value 0.10 per £1m (not in next GW or FH GW) |
| Chips | fixed weeks (`use_wc` etc.) **or** let the MILP choose inside `allowed_chip_gws` with `chip_limits`; `no_chip_gws` | added as constraints by the user |
| Waiting for team news | — | "Future info value" (default 0): bonus for keeping this GW's transfer until news is out |
| Robustness | `randomized` + `randomization_strength` add noise to EV | Sensitivity analysis, below |

Sources (checked): https://raw.githubusercontent.com/sertalpbilal/FPL-Optimization-Tools/main/data/README.md (undated, read 2026-12-18); https://docs.fplreview.com/the-model/solvers/settings/ (undated, worker-read).

**Sensitivity analysis** (FPL Review docs, checked, undated, https://docs.fplreview.com/the-model/solvers/sensitivity-analysis/): run 20–100 solves on perturbed inputs — noise on team/player ratings, on expected minutes (nailed players stable, uncertain ones vary more) and on the solver's own settings (FT value, decay, bank value). Each run awards 3/2/1 to its top three first-GW moves; totals rank the moves; the top N are re-scored without noise. "A move that appears only in the regular noiseless solve may be marginal and sensitive to small changes." For wildcard/free-hit solves the output is how often each player appears in the best plans.

### How published projection models are built
- **OpenFPL** (Groos, arXiv 2508.09992, submitted 29 Jul 2025, worker-read; MIT-licensed code): per-position XGBoost + random-forest ensembles (median of 50 models), rolling 1/3/5/10/38-match windows of FPL + Understat data, team strength from rolling xG/xGA/PPDA, **no bookmaker odds**. Its authors say minutes are its weak point (it only has FPL availability flags and past minutes, so it cannot tell start from bench from rest). Against FPL Review on GWs 32–38 of 2024/25: FPL Review better on zero/blank outcomes, OpenFPL better on mid-range and hauls. One-GW error only; no season-points comparison.
- **FPL Review** (worker-read docs): projections carry `xMins` per GW and an "Elite%" ownership column; the solver adds noise to expected minutes in sensitivity runs — minutes are modelled as uncertain, not as a fixed start probability.
- Bonus-point modelling and Elo/Dixon-Coles team ratings: no primary documentation found for any public provider. **Unconfirmed.**

### Measured gain of a solver over heuristic selection
- Ramezani & Dinh, arXiv 2505.02170 (v1 4 May 2025, v4 26 Nov 2026; checked): one static squad chosen on GWs 1–26 of 2023/24, scored on GWs 27–38. Joint 15-man MILP 743 pts vs a two-stage heuristic (fixed £83.5m starters / £16.5m bench split) 643 — about +8 pts/GW. This is squad selection against a weak heuristic, **not** multi-period transfer planning.
- No source found that measures a multi-period MILP against a greedy or threshold transfer rule over a season. **No published number exists that we could find.**
- Inference: the published solver settings sit in a narrow band (horizon 4–6, decay 0.85–0.9, FT value 1.5–1.75 or state-dependent). The gain is in solving all GWs, transfers, bench and chips jointly, and in the robustness loop — not in exotic parameter values.

### AI-managed teams this season (checked, theoutpost.ai 25 Nov 2026 citing Reuters 24 Nov 2026)
- https://theoutpost.ai/news-story/fantasy-football-s-ai-managers-now-match-average-humans-but-the-elite-still-pull-away-34089/
- Scoreline.ai / Fantasy Football Hub's purpose-built model finished 67,829th of 13M+ in 2025/26 (top 0.5%).
- Seven chatbot teams averaged 499 pts over GW1–8 of 2026/27 vs the human average 502; about 75 pts behind the top 1,000's average.
- Chatbots matched top managers on transfer discipline but lost on **captaincy** and **points left on the bench**.
- Daniel Groos: the hardest question is whether a player actually plays. The 2023/24 champion: "Where you need human input is the expected minutes for players."
- The top 1,000 own more of the popular picks than the average manager.
- Caveat: small sample (seven teams, eight GWs, one firm).

---

## 2. What consistently elite managers say drives results

Evidence here is thinner than for the quantitative questions: interviews of named repeat-elite managers were not reached.

- **Consistency is the skill signal.** FFScout Career Hall of Fame (2022, snippet): one manager never outside the top 20k in seven seasons; the top five had three finishes outside the top 10k in five seasons. FantasyFootballGeek (2022, snippet): 15 managers top 10k three seasons running.
- **Even the best miss.** FFScout "The Great and The Good", 29 May 2026 (worker-read): of the well-known managers in 2025/26, manager A narrowly missed an 11th top-10k; managers B, C and D missed the top 10k; manager E finished rank 1,828.
- **Minutes and captaincy** are named by experts as where points are won or lost (Reuters, 24 Nov 2026, above).
- **Template vs differential — they disagree.**
  - Manager F, an FFScout writer (FFScout, 24 Mar 2021): following the template gives a top-100k finish but rarely a top finish; differentiate only with reasons. The most-captained player was the best armband pick in only 5 of 29 GWs; "blocking" a high-ownership captain is mainly for protecting a top-100 or mini-league position.
  - Manager G's anti-template "No Haaland, No Salah" season finished 387k in 2025/26 (FFScout, 29 May 2026).
  - Reuters 2026: the top 1,000 hold more template players than the average manager.
- **Hits — mixed.** In 2025/26 managers A and D took four hits each and did well; manager F took four and did badly (FFScout, 29 May 2026).
- **Team value / early moves.** Manager A: early transfers to beat price rises, team value £105.9m (same source). Not universal advice.
- **Chips.** Managers H and I planned chips well ahead; manager D banked transfers and gained 25 pts from four final-day transfers (same source).
- **Recent winners.** The rank 1 manager of 2024/25 (2,810 pts, never previously top 500k; first wildcard GW12, top 10 by GW18) and the rank 1 manager of 2025/26 (first season, won by 38, top 1k from GW15, led from GW29; PL 24 May 2026, checked).

---

## 3. Risk, effective ownership and rank

- **Effective ownership (EO)** = % starting + % captaining (+ % triple-captaining); 0–300%. Above 100%, owning but not captaining a player loses rank when he scores (FFScout, 24 Mar 2021).
- **How much is luck** (FPL Review, "Top 10k — How achievable", 3 Feb 2021, checked: https://fplr-docs-6ktts.kinsta.page/articles/top-10k/):
  - Of 2019/20 top-10k managers who played 2018/19, about 6.5% had also been top 10k in 2018/19.
  - A manager top 10k in each of the past 4+ seasons had only about a 30% chance of doing it again.
  - Managers ranked by FPL Review's skill (EV) model: the top 100 by skill finished top 10k only 58% of the time; the next 1,000 46.7%; the next 10,000 23.6%.
  - Three top-10k finishes in a row is about as consistent with a top-100k manager as with a top-100 one.
- PLOS ONE, O'Brien et al. 2021 (https://pmc.ncbi.nlm.nih.gov/articles/PMC7928501, worker-read): performance correlates across seasons — real skill plus considerable luck.
- **Chasing from behind** (FFScout "Is your rank target realistic", 6 Apr 2024, checked): with 7 GWs left in 2023/24, closing 40 pts from 50k to 10k needs 5.7 pts/GW above the 10k pace; the author judges steady erosion "very unlikely" and big swing weeks from differentials more realistic. Inference: variance-seeking pays only when the gap is large *and* few GWs remain; with 22 GWs left it is a trade of expected points for spread, and spends rank as often as it buys it.
- **Is rank 1 realistic?** No process can target it. Inference from the figures above: the most skilled ~100 managers in the world reach the top 10k little more than half the time; the last two champions were a first-season player and a manager never before top 500k. Serious quantitative players target expected points and, through them, the probability of a top-10k (stretch: top-1k) finish.

---

## 4. 2026/27 specifically

| Fact | Source, date | Confidence |
|---|---|---|
| Two chip sets (WC, FH, TC, BB each), one chip per GW, set 1 cannot carry over, set 2 from GW20 | PL 20 Jul 2026, checked: https://www.premierleague.com/en/news/4679879/whats-happening-with-fpl-chips-in-202627 | High |
| Set-1 deadline = GW19 deadline, **18:30 GMT Fri 1 Jan 2027** | PL 15 Dec 2026 (checked) + live bootstrap (`2027-01-01T18:30:00Z`). The July article's "13:30 GMT Sat 2 Jan" is superseded | High |
| Bootstrap chip windows: WC/FH set 1 GW2–19, BB/TC set 1 GW1–19, all set 2 GW20–38 | live bootstrap, read 2026-12-18 | High |
| A first Free Hit in GW19 blocks the second Free Hit in GW20 | PL 20 Jul 2026, checked | High |
| Free transfers bankable to 5; no mid-season top-up this season (2025/26's was an AFCON one-off) | PL 31 Jul 2026, worker-read: https://www.premierleague.com/en/news/4679873/all-you-need-to-know-about-changes-to-fpl-for-202627 | High |
| DefCon unchanged: DEF 10 CBIT, MID/FWD 12 CBIRT, 2 pts, max 2 per match | PL 20 Jul 2026, worker-read | High |
| BPS: tackled −1 removed; CBI 1-per-2 → 1-per-3; GK save changes (out-of-box save value cut, big-chance save +1) | FFScout 21 Jul 2026, worker-read; PL says only "tweaked"; another outlet gives different GK values | Medium (the GK save detail is low) |
| Official price-change predictor in-game (refresh 15 min, changes at 00:00 UK, about £0.3m max move per GW) | PL 2026/27 article, worker-read | High |
| GW16–19 deadlines: 19 Dec 11:00Z, 26 Dec 11:00Z, 29 Dec 18:00Z, 1 Jan 18:30Z; GW20 5 Jan 18:00Z | live bootstrap | High |
| **No blank or double GW expected before ~mid-March**; expected blanks GW30 (EFL Cup final) and GW33 (FA Cup semis), doubles GW32/35/36, GW37 blank only in an unlikely cup-plus-Europa clash | FFScout 9 Nov 2026, checked: https://www.fantasyfootballscout.co.uk/2026/11/09/when-are-the-fpl-blank-and-double-gameweeks-in-2026-27 | High as a forecast; no confirmed DGW/BGW through GW24 found |
| Postponements affecting GW16–24 | none found | Unconfirmed (searches thin for December) |

**Community chip advice for the rest of set 1** (all dated this season):
- PL "The Scout", 15 Dec 2026 (checked, https://www.premierleague.com/en/news/4362085):
  - Triple Captain Haaland v Hull (H) in GW16, "probably the best one to use".
  - With all four chips left: Wildcard GW17 → Bench Boost GW18 (all three promoted sides at home) → Free Hit GW19.
  - Free Hit GW18 suits Chelsea, Bournemouth, Brentford, Leeds; GW19 suits Arsenal, Brentford, Brighton, Liverpool, Forest at home.
- Rotowire 11 Dec 2026 (worker-read; season inferred, not named):
  - TC Haaland GW16, alternative Wirtz v Coventry GW19.
  - FH GW16 if not owning Haaland.
  - BB GW17 (backup GW16).
  - WC GW15 or GW18.
- The False9 6 Dec 2026: WC15, TC16, FH18, BB19. Internally inconsistent; low confidence.
- Consensus: TC Haaland GW16. Bench Boost in GW17 or GW18, since there are no doubles before the reset. Free Hit split across GW16/18/19.
- Not found: this season's chip pieces from FPL Review, LiveFPL, manager C, YouTube.

---

## 5. Data sources a system could add

| Source | What | Cost | Access | Terms / status |
|---|---|---|---|---|
| FPL bootstrap-static | `penalties_order`, `corners_and_indirect_freekicks_order`, `direct_freekicks_order`, `expected_goals/assists/goal_involvements/goals_conceded`, `defensive_contribution`, `starts` | free | JSON | Fields confirmed present; how fully the order fields are filled is unchecked (the first sampled row was null) |
| Official FPL price predictor | price-change forecast | free, logged in | web only | 2026/27 feature; thresholds unpublished |
| FFScout set-piece table | takers, all 20 clubs | partly login-gated | HTML | last updated 16 Nov 2026 |
| FFScout / FF Hub predicted XIs, team news | line-ups, injuries | FF Hub paid (about £19–£110/yr tiers, snippet) | HTML only | no API |
| Rotowire EPL line-ups | predicted/confirmed XIs | free to view | partner API is commercial | redistribution without STATS LLC consent prohibited |
| Sportmonks expected line-ups | predicted XIs | paid | REST API | vendor claim |
| FPL Review | projections incl. xMins per GW | Patreon (price not found) | CSV export (Pos, ID, Name, BV, SV, Team, GW_xMins, GW_Pts, Elite%) and CSV upload | ask before automating |
| OpenFPL | open projection model | free | code + weights, MIT | inputs FPL API + Understat + vaastav |
| open-fpl-solver (Solio) / FPL-Optimization-Tools | MILP solver | free | Python, Apache-2.0 | reads projection CSVs |
| Understat | xG/xA/shots | free | JSON embedded in HTML (no official API) | showed a maintenance notice on 2026-12-18 |
| FBref | basic stats only | free | — | Opta advanced data removed around 20 Jan 2026 |
| vaastav/Fantasy-Premier-League | historical FPL CSVs | free | GitHub | now updated three times a season; its `xP` column contains post-match information |
| The Odds API | match odds | free 500 credits/month; paid from $30 | REST | soccer anytime-goalscorer props **not confirmed** |
| X (Twitter) API | press-conference news | pay-per-use | API | free read tier effectively gone since about Feb 2026 |

---

## 6. Points benchmarks

**This season** (live bootstrap, read 2026-12-18; average of all 11.4M entries per GW):

| GW | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Average | 50 | 81 | 51 | 69 | 48 | 58 | 59 | 45 | 47 | 55 | 35 | 46 | 43 | 48 | 55 |
| Highest | 131 | 161 | 119 | 151 | 126 | 131 | 122 | 120 | 122 | 139 | 106 | 115 | 111 | 122 | 145 |

Mean 52.7 per GW. The average manager scored 60+ in 2 of 15 GWs.

**Elite pace (2023/24, LiveFPL figures via FFScout 6 Apr 2024, checked):**
- After GW31: leader 2,110 (68/GW); 1k 1,992 (64.3); 10k 1,947 (62.8); 100k 1,884 (60.8); 500k 1,810 (58.4).
- Per-GW gaps in GW30–31: top-10k average 60–61 against an overall average of 46–47, so about +14 in those weeks.

**Season totals:**
- Top 10k ≈ 2,300–2,450 (60–65/GW), average manager ≈ 1,900–1,950 (FPLOracle, undated; GiveMeSport 2024 — low confidence).
- Winners: 2,810 in 2024/25; about 2,470 in 2015.
- The 2025/26 winning total and cut-offs were not found.

**How often elite managers score 60+ and 90+:** no source publishes this. Inference from this season's averages plus the roughly +10 to +14 margin of the top 10k:
- A top-10k manager clears 60 in roughly half to two-thirds of GWs.
- 90+ is a few-times-a-season event, concentrated in high-scoring rounds (this season GW2, average 81) and chip or double weeks.
- To measure it properly, read per-GW points of real top-10k/top-100 entries from the FPL API (`entry/{id}/history`), which the top-100 stream is already scraping.

---

## What an elite system does that a heuristic EP pipeline typically does not

1. **Solves the whole horizon jointly.** One MILP chooses this week's and future weeks' transfers, XI, captain, bench and chip weeks together, instead of scoring single moves against a threshold. A move that is weak alone but sets up next week's move gets chosen.
2. **Values a free transfer by state.** Rolling from 1 to 2 FTs is worth most; the 4th and 5th banked FT are worth little, so a full bank pushes toward using them (`ft_value_list` 2.0 / 1.6 / 1.3 / 1.1). A flat bar plus "never lose an FT to the cap" logic is the heuristic version.
3. **Tests decisions for robustness.** It re-solves 20–100 times on noisy ratings, minutes and settings and acts on moves that win across draws, not on the single noiseless optimum. This is the main defence against acting on projection noise.
4. **Treats minutes as the first-order uncertainty.** It projects expected minutes per GW, varies them in the robustness runs, and keeps a human or news layer for rotation and injury. Experts and the Reuters chatbot study agree this, together with captaincy, is where models lose.
5. **Weights the bench explicitly.** Sub weights are about 0.2–0.3 for the first sub and near zero for the third; bench points left behind are a named failure of AI teams.
6. **Values money in the bank and team value** at about 0.08–0.10 pts per £1m, so price rises and falls enter decisions as a small, explicit term.
7. **Puts chips inside the optimisation.** Chip weeks are candidate decisions over their windows, with expiry as a constraint, not a per-week gate. The best chip week is chosen against all other weeks.
8. **Uses better inputs where they exist:** projected minutes from predicted XIs and press conferences, set-piece order, and (for some providers) market odds. A purely internal model has none of these.
9. **Knows its ownership context.** It reads effective ownership (top-10k or elite ownership) to judge captaincy and differential risk, mostly as a tie-break or when protecting or chasing a rank late in the season.

---

## Realistic targets

- **Rank 1 is not a process target.** The top 100 managers by skill reach the top 10k only about 55–58% of the time. Recent champions were a first-season player (2025/26) and a manager never previously top 500k (2024/25).
- **Points pace that is elite:** about 62–64 pts/GW over a season (top 10k ≈ 2,350–2,450); top 1k about 64–65/GW; winners 68–74/GW.
- **This season the average is 52.7/GW**, so elite pace means beating the average by about 10–12 pts/GW on average.
- **"Mostly 60+" equals top-10k pace.** Even top-10k managers fall below 60 in a third to half of GWs (inference). **"A few 90+"** is realistic only through chip, double or exceptionally high-scoring weeks.
- **Measurable target for a quantitative system:**
  - Expected points vs the GW average: +10/GW sustained is top-10k form.
  - Probability of a top-10k finish from the current position.
  - Captain points vs the elite-EO captain.
  - Bench points lost.
  - Calibration of minutes predictions.

## Unconfirmed or not found
- Any measured multi-period MILP vs heuristic season gain.
- Bonus-point and team-rating methods of public projection providers.
- 2025/26 winning total and top-10k/1k cut-offs.
- Published frequency of 60+/90+ GWs for elite managers.
- Postponements or new DGW/BGW in GW16–24 after 9 Nov 2026.
- Exact 2026/27 GK save BPS values.
- How fully the bootstrap set-piece order fields are populated.
- Whether The Odds API covers EPL anytime-goalscorer markets.
- Interviews of named repeat-elite managers on captaincy vs minutes vs early moves.
- This season's chip guidance from FPL Review, LiveFPL, manager C.
