# Design

## Context

`dhaba_schema.sql` was lost, so this design rebuilds it from the seed files and `dhaba-handoff.md`. See proposal.md for why. Fixed by the seed files: `corridors(code unique)`, `segments(name resolvable, corridor_id, start_label, end_label, start_mile, end_mile, region)`, `exits(id integer, segment_id, exit_number, mile_marker, lat, lng, unique(segment_id, exit_number))`, `trips(name unique)`, `trip_segments(trip_id, seq, segment_id, reversed)`, and `candidates` as written in the seed SQL (its `exit_id INT` references `exits(id)`). Target is Aurora PostgreSQL 17 (`dhaba-staging`, us-east-2), reached over IAM auth.

## Goals / Non-Goals

**Goals:**
- A schema the two seed files run against without edits.
- Constraints that enforce the spec (uniqueness, allowed values, price level 1 to 3).

**Non-Goals:**
- Changing `seed_candidates.py` (it needs an IAM-token connection change, handled separately).
- Production deployment, app users and roles, API or Lambda code.

## Decisions

- **Integer identity keys** (`INT GENERATED ALWAYS AS IDENTITY`) on corridors, segments, exits, stops, trips, verifications. Required for exits by `candidates.exit_id INT`; kept uniform elsewhere. Alternative UUIDs rejected: no benefit for one writer.
- **`exit_number TEXT`, `mile_marker INT`**: lettered exits like `49B` keep their text, the integer drives range filtering and ordering. `lat`/`lng` are `NUMERIC(9,6)` to match `candidates`.
- **Corridors**: `code TEXT UNIQUE`, `country TEXT CHECK (country IN ('US','CA'))`. Segments: `name TEXT UNIQUE`, miles as `INT`, `region TEXT`. Distances are miles only; kilometers are a display concern.
- **Trips**: `trips.name UNIQUE`; `trip_segments` primary key `(trip_id, seq)`, `reversed BOOLEAN NOT NULL DEFAULT FALSE`.
- **Stops**: `google_place_id TEXT UNIQUE NOT NULL`, `category` as a `CHECK` over the four labels (stored as snake_case values: `dhaba_in_truck_stop`, `standalone_dhaba`, `highway_indian`, `counter`), booleans for truck/RV parking, open late, thali, veg only, chai, `languages TEXT[]`, `price_level SMALLINT CHECK (BETWEEN 1 AND 3)`, `country` with the same check, plus user-authored `nickname` and `note`. A `CHECK` was chosen over a Postgres enum so values can be changed without `ALTER TYPE`.
- **Links and freshness**: `stop_exits(stop_id, exit_id)` with a composite primary key. `verifications(id, stop_id, verified_at timestamptz, result CHECK IN ('open','closed'), note)`. View `stop_freshness` gives the latest `open` time per stop.
- **`trip_stops` view** joins trips, trip_segments, exits and stop_exits, ordering by `seq` then by mile marker ascending or descending according to `reversed`.
- **Candidates** are copied verbatim from the seed SQL; the seed file owns that DDL (`CREATE TABLE IF NOT EXISTS`), so the schema file must not redefine it.
- **Apply order**: schema, then `seed_columbus_chicago.sql`. Applied once, in one transaction per file, as the `postgres` IAM user on staging only.

## Risks / Trade-offs

- [Reconstruction may differ from the lost original] → The user reviews this change before anything is applied; staging data is synthetic or re-seedable.
- [Stops hold no coordinates or names from Google, so the app cannot place a pin without a live Places call] → Matches the handoff rule that only `google_place_id` is stored permanently; pins come from the exit or a live fetch. Flagged for review: if the user wants a stored pin, the rule needs an explicit exception.
- [Using the `postgres` master user for DDL] → Acceptable on staging for the initial apply; create a limited app user before any Lambda connects.
- [Express cluster has no VPC isolation] → Data is public map information; access is IAM-only.

## Open Questions

- Should stops have user-authored coordinates for a map pin? Current answer: no, per the handoff rule. Revisit when the PWA map is designed.
