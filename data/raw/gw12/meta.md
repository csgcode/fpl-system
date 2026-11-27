GW: 12
Deadline: 2026-11-27 18:30:00+00:00
Fetched at: 2026-11-27 13:14:35.519967+00:00
Previous GW: 11 finished=true data_checked=true
Commands run:
- bootstrap --gw 12 → (fetched)
- event-live --gw 12 --round 11 → (fetched)
- fixtures --gw 12 → (fetched)
- summaries --gw 12 --missing-past → (2 fetched, 0 cached)
- store sync --gw 12 → local
- entry --gw 12 --team-id 8455344 → (fetched)
- picks --gw 12 --team-id 8455344 --event 11 → (fetched)
- entry-history --gw 12 --team-id 8455344 → (fetched)
- slim-csv --gw 12 → local
- auth-check --gw 12 → FAIL
Coverage: players 674, no_pl_history 138, missing_past 0
Anomalies: top-level key diff vs data/raw/gw11/bootstrap.json: none
Errors: none
team_id: 8455344
auth: FAIL — session expired and refresh failed (no refresh token in the credentials; re-capture while logged in, see docs/api-write.md)
