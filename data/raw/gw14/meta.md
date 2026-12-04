GW: 14
Deadline: 2026-12-05 11:00:00+00:00
Fetched at: 2026-12-04 14:29:22.431849+00:00
Previous GW: 13 finished=true data_checked=true
Commands run:
- auth-import --curl-file curl-request → local
- auth-check --gw 14 → auth read (no cache note printed)
- bootstrap --gw 14 → (fetched)
- event-live --gw 14 --round 13 → (fetched)
- fixtures --gw 14 → (fetched)
- summaries --gw 14 --missing-past → (2 fetched, 0 cached)
- store sync --gw 14 → local
- entry --gw 14 --team-id 8455344 → (fetched)
- picks --gw 14 --team-id 8455344 --event 13 → (fetched)
- entry-history --gw 14 --team-id 8455344 → (fetched)
- slim-csv --gw 14 → local
- auth-check --gw 14 → auth read (no cache note printed)
Coverage: players 677, no_pl_history 140, missing_past 0
Anomalies: none; top-level keys match data/raw/gw13/bootstrap.json
Errors: none
team_id: 8455344
auth: PASS — authenticated session works
sell file: data/executor/gw14/sell-prices.json
