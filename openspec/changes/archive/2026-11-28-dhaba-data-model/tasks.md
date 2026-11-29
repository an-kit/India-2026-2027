# Tasks

## 1. Schema file

- [x] 1.1 Write `db/dhaba_schema.sql` with corridors, segments, exits, trips and trip_segments per design.md, and verify it parses by applying it to a throwaway local or temporary schema (`CREATE SCHEMA tmp_check`) and dropping it
- [x] 1.2 Add stops, stop_exits, verifications, the `stop_freshness` view and the `trip_stops` view, and verify every constraint in specs/stop-catalog with a short SQL check script (`db/checks.sql`) whose rejected inserts fail and accepted inserts succeed
- [x] 1.3 Move the seed files from `_import/` to `db/` and verify `seed_columbus_chicago.sql` runs after the schema in the same temporary schema without edits

## 2. Apply to staging

- [x] 2.1 Write a small apply script (`db/apply.py`) that connects to `dhaba-staging` with an IAM token for `postgres` and runs one file per transaction, and verify it with a read-only `SELECT version()`
- [x] 2.2 Apply `dhaba_schema.sql` then `seed_columbus_chicago.sql` to `dhaba-staging` after the user approves, and verify 2 corridors, 3 segments, 1 trip and 3 trip_segments exist
- [x] 2.3 Run `db/checks.sql` against staging inside a transaction that is rolled back, and verify all checks pass with no rows left behind

## 3. Documentation

- [x] 3.1 Add `db/README.md` covering apply order, the IAM-token connection and the weekly candidates purge, and verify the documented commands run as written

## Workflow follow-up

- Archive the change after the user has reviewed the applied schema.
