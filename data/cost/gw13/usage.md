# GW13 — Claude Code usage

## 1. Window

| Field | Value |
|---|---|
| Gameweek | 13 |
| Session | `64e19ebf-3262-4803-8782-df53e05f5a5a` |
| Transcripts root | `~/.claude/projects/-Users-gokul-Dev-Personal-fpl-system` |
| Start (inclusive, UTC) | 2026-11-30T19:34:46Z |
| End (exclusive, UTC) | 2026-11-30T20:32:42Z |
| Claude Code versions | 2.1.332 |
| Models | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5 |

## 2. Totals

| Metric | Value |
|---|---|
| API calls | 143 |
| Agent threads (incl. orchestrator) | 14 |
| Tool calls | 142 |
| First → last call | 2026-11-30T19:34:50.496Z → 2026-11-30T20:31:45.781Z |
| Wall-clock minutes | 56.9 |
| Active minutes (gaps capped at 5) | 25.5 |
| Input tokens (uncached) | 314 |
| Cache write 5m / 1h | 1,242,028 / 106,696 |
| Cache read | 12,855,763 |
| Output tokens | 188,402 |
| of which thinking | 71,382 |
| Peak context (one call) | 140,485 |
| Cache hit ratio | 0.905 |
| Cost $ (input / cache write / cache read / output) | 0.00 / 6.86 / 2.34 / 4.36 |
| **Cost $ total** | **13.56** |
| Uncached-equivalent $ | 64.21 |
| Saved by caching $ | 50.65 |

## 3. By model

| Model | Calls | Input | Cache write | Cache read | Output | Cost $ |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 21 | 42 | 251,202 | 1,994,941 | 38,643 | 4.46 |
| claude-haiku-5-5 | 20 | 40 | 298,788 | 1,226,239 | 9,401 | 0.05 |
| claude-opus-5-5 | 102 | 232 | 798,734 | 9,634,583 | 140,358 | 9.05 |

## 4. By stage

| Stage | Agents | Models | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|
| orchestrator | 1 | claude-opus-5-5 | 36 | 56.9 | 137,534 | 19,287 | 2.02 |
| data-collector | 1 | claude-haiku-5-5 | 8 | 0.6 | 83,413 | 4,195 | 0.02 |
| retro-analyst | 1 | claude-opus-5-5 | 6 | 2.2 | 106,632 | 14,925 | 0.83 |
| fixture-analyst | 1 | claude-opus-5-5 | 8 | 1.8 | 111,949 | 12,211 | 0.83 |
| squad-optimizer | 1 | claude-fable-5-2 | 11 | 4.0 | 135,592 | 22,831 | 2.48 |
| red-team-reviewer | 1 | claude-fable-5-2 | 10 | 3.2 | 135,523 | 15,812 | 1.98 |
| finalizer | 1 | claude-opus-5-5 | 16 | 1.4 | 114,565 | 8,975 | 1.05 |
| plan-builder | 1 | claude-haiku-5-5 | 3 | 0.1 | 75,301 | 1,182 | 0.01 |
| team-executor | 2 | claude-haiku-5-5 | 9 | 37.4 | 80,533 | 4,024 | 0.02 |
| other | 4 | claude-opus-5-5 | 36 | 3.9 | 140,485 | 84,960 | 4.32 |

## 5. By agent

Spawn order; the orchestrator first.

| Spawned | Agent | Stage | Tier → model | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|---|
| - | orchestrator | orchestrator | main → claude-opus-5-5 | 36 | 56.9 | 137,534 | 19,287 | 2.02 |
| 2026-11-30T19:35:06.033Z | GW13 data collector + auth check | data-collector | haiku → claude-haiku-5-5 | 8 | 0.6 | 83,413 | 4,195 | 0.02 |
| 2026-11-30T19:35:48.898Z | GW12 retro analyst | retro-analyst | opus → claude-opus-5-5 | 6 | 2.2 | 106,632 | 14,925 | 0.83 |
| 2026-11-30T19:38:09.694Z | GW13 fixture analyst | fixture-analyst | opus → claude-opus-5-5 | 8 | 1.8 | 111,949 | 12,211 | 0.83 |
| 2026-11-30T19:40:02.095Z | GW13 player analyst GKP | other | opus → claude-opus-5-5 | 7 | 1.4 | 96,385 | 10,933 | 0.70 |
| 2026-11-30T19:40:05.039Z | GW13 player analyst DEF | other | opus → claude-opus-5-5 | 12 | 3.7 | 129,822 | 26,188 | 1.31 |
| 2026-11-30T19:40:08.189Z | GW13 player analyst MID | other | opus → claude-opus-5-5 | 7 | 3.9 | 140,485 | 28,458 | 1.30 |
| 2026-11-30T19:40:11.048Z | GW13 player analyst FWD | other | opus → claude-opus-5-5 | 10 | 2.8 | 110,759 | 19,381 | 1.00 |
| 2026-11-30T19:44:14.562Z | GW13 squad optimizer | squad-optimizer | fable → claude-fable-5-2 | 11 | 4.0 | 135,592 | 22,831 | 2.48 |
| 2026-11-30T19:48:27.883Z | GW13 red-team review | red-team-reviewer | fable → claude-fable-5-2 | 10 | 3.2 | 135,523 | 15,812 | 1.98 |
| 2026-11-30T19:51:46.637Z | GW13 finalizer | finalizer | opus → claude-opus-5-5 | 16 | 1.4 | 114,565 | 8,975 | 1.05 |
| 2026-11-30T19:53:22.561Z | GW13 plan builder | plan-builder | haiku → claude-haiku-5-5 | 3 | 0.1 | 75,301 | 1,182 | 0.01 |
| 2026-11-30T19:54:04.576Z | GW13 executor dry-run | team-executor | haiku → claude-haiku-5-5 | 4 | 0.4 | 80,533 | 1,911 | 0.01 |
| 2026-11-30T20:31:04.440Z | GW13 executor apply transfers | team-executor | haiku → claude-haiku-5-5 | 5 | 0.3 | 79,481 | 2,113 | 0.01 |

## 6. Prompts in window

| Time | Kind | Text |
|---|---|---|
| 2026-11-30T19:34:46Z | human | Check the auth first, auth updated in curl-request. ONce auth is ok kick off next GW cycle. |
| 2026-11-30T19:41:45Z | notification | <task-notification> <task-id>a2e333bc05ab1e6b8</task-id> <tool-use-id>toolu_01CP2FL6eQQKpyNotY2ei6US</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-30T19:43:02Z | notification | <task-notification> <task-id>afbeb6dc318e3e65c</task-id> <tool-use-id>toolu_01UyZEesnRvrycyD8TzmBBMr</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-30T19:43:58Z | notification | <task-notification> <task-id>a5b71b10be2440752</task-id> <tool-use-id>toolu_01Ey1dhkeP1Wt62vuXA4MR4T</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-30T19:54:39Z | notification | <task-notification> <task-id>ab8429c85c5072482</task-id> <tool-use-id>toolu_01H7Pm4hP6MvMetrgvL5Nu3W</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-30T20:30:55Z | human | Commit and do the transfers |

## 7. Pricing and method

Anthropic list price, USD per 1M tokens, as of 2026-11-06.

| Model | Input | Output | Cache write 5m | Cache write 1h | Cache read |
|---|---|---|---|---|---|
| claude-fable-5 | 10.0 | 50.0 | 12.5 | 20.0 | 1.0 |
| claude-fable-5-1 | 10.0 | 50.0 | 12.5 | 20.0 | 0.25 |
| claude-fable-5-2 | 8.0 | 40.0 | 10.0 | 16.0 | 0.2 |
| claude-haiku-4-5 | 1.0 | 5.0 | 1.25 | 2.0 | 0.1 |
| claude-haiku-5-5 | 0.1 | 0.5 | 0.125 | 0.2 | 0.01 |
| claude-opus-5 | 5.0 | 25.0 | 6.25 | 10.0 | 0.5 |
| claude-opus-5-5 | 4.0 | 20.0 | 5.0 | 8.0 | 0.2 |
| claude-sonnet-5 | 2.0 | 10.0 | 2.5 | 4.0 | 0.2 |
| claude-sonnet-5-5 | 2.0 | 10.0 | 2.5 | 4.0 | 0.1 |
| claude-haiku-5-5 (prompt > 100,000 tokens) | 0.5 | 2.5 | 0.625 | 1.0 | 0.05 |

- A call's prompt is its input + cache read + cache write tokens; a call over a model's long-prompt threshold pays that row's rates on every token.
- Costs are API list-price equivalents; a subscription is not billed at these rates.
- One row per API call (message id). Claude Code writes one transcript line per content block; output tokens are the max across a call's lines.
- Subagent calls belong to the window in which the orchestrator spawned them.
- `/compact` summarisation calls are not logged in transcripts and are not counted.
- Cache hit ratio = cache read ÷ (input + cache read + cache write).
- Uncached-equivalent prices every context token at the input rate; the difference is what prompt caching saved.
